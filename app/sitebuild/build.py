"""Build the whole parish website into out/site/.

    /                          home, for the first-time visitor (home.json + the calendar)
    /calendar/                 the coming weeks from the parish calendar
    /podcasts/                 every show; /podcasts/<show>/ and /podcasts/<show>/<episode>/ keep the Publisher's paths
    /podcasts/live/            the live stream (the Publisher's status.json) and the coming services
    /newsletter/               every issue of the past year, newest first
    /bulletins/                this week's Sunday bulletins, then the past year's (decision 0064), once one is posted
    /give/, /contact/          giving and reaching the parish (home.json)
    /<slug>/                   each newsletter issue and parish page

Pages are written to a new folder that is swapped in at the end, so a failed build never leaves half a site.
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import shutil
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dateutil.relativedelta import relativedelta

from . import __version__, live, pages, podcasts, schedule
from .config import Config
from .fetch import Fetcher
from .links import Links
from .store import MEDIA, Store

_KEY = re.compile(r"[a-z0-9][a-z0-9-]{0,80}")  # a page's or issue's address (as the store checks its file names)
_ADDRESS = re.compile(r"[a-z0-9][a-z0-9-]*(?:/[a-z0-9][a-z0-9-]*)*")   # a path on the site, for home.json moved
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
_PDF = re.compile(r"/__media__/bulletins/[A-Za-z0-9][A-Za-z0-9._/-]*\.pdf")      # a bulletin's file, as the Studio names it
EDITIONS = ("sunday", "feast", "holy-week")    # church-studio decision 0018
OPTIONAL = ("give", "contact")                 # pages that exist once home.json has their words
RESERVED = {"podcasts", "newsletter", "bulletins", "calendar", "assets", "media", "feeds", "live", *OPTIONAL}


class Site:
    """Everything the pages are made from: the parish's words, and what gather() reads from its sources."""

    def __init__(self, cfg: Config, now: datetime | None = None):
        self.cfg = cfg
        self.now = (now or datetime.now(timezone.utc)).astimezone(cfg.tz)
        self.today = self.now.date()
        self.fetcher = Fetcher(cfg.cache)
        if not (cfg.content / "home.json").is_file():
            raise FileNotFoundError(f"No home.json in {cfg.content}: set [site] content in site.toml.")
        self.content = json.loads((cfg.content / "home.json").read_text(encoding="utf-8"))
        self.store = Store(cfg.data, cfg.parish)
        _apply_settings(self.content.get("home", {}), self.store.settings())
        self.own = {p["slug"]: p for p in self.content.get("pages", [])}    # pages made of home.json sections
        self.pages: dict[str, dict] = {}         # parish pages from the store
        self.issues: list[dict] = []             # newsletter issues on the website, newest first
        self.retired: list[str] = []             # slugs of issues too old for the website
        self.withdrawn: list[str] = []           # slugs taken down: their addresses answer 410 (decision 0058)
        self.moved: dict[str, str] = {}          # old address → new one, both checked: they go into .htaccess
        for old, new in self.content.get("moved", {}).items():
            old, new = str(old).strip("/"), str(new).strip("/")
            if _ADDRESS.fullmatch(old) and _ADDRESS.fullmatch(new):
                self.moved[old] = new
            else:
                self.fetcher.problems.append(f"home.json moved: {old!r} → {new!r} may only use small letters, "
                                             "numbers, dashes and slashes; left out")
        self.notices: list[dict] = []            # announcements for the home page
        self.bulletins: list[dict] = []          # bulletins on the website, newest first (decision 0064)
        self.shows: list[podcasts.Show] = []
        self.live = live.Live()
        self.days: list[schedule.Day] = []       # the calendar's days, from the first of this month
        self.links = Links(cfg.root, self.has_page)

    def has_page(self, slug: str) -> bool:
        if slug in OPTIONAL:
            return bool(self.content.get(slug))
        return (slug in self.own or slug in self.pages or any(i["slug"] == slug for i in self.issues)
                or slug in self.bishops)

    @property
    def bishops(self) -> dict[str, dict]:
        """Our bishops' own pages, at about/<slug>/ (Fr. Hans, 2026-12-15): those in home.json with a biography,
        while the About page is there to hold them."""
        if "about" not in self.own:
            return {}
        people = (self.content.get("home", {}).get("hierarchs") or {}).get("people") or []
        return {f"about/{p['slug']}": p for p in people
                if p.get("bio") and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(p.get("slug") or ""))}

    def _good(self, item: dict, kind: str) -> bool:
        """Is the item's slug a safe address: small letters, numbers and dashes only? Anything else (a space, a
        capital, ../) is left off the website and reported: it would break the web server's rules (.htaccess) for
        the whole site, or write outside the built site."""
        slug = item.get("slug")
        if isinstance(slug, str) and _KEY.fullmatch(slug):
            return True
        self.fetcher.problems.append(f"{kind} “{item.get('title') or '(no title)'}”: its slug {slug!r} may only use "
                                     "small letters, numbers and dashes; left off the website")
        return False

    def _free(self, slug: str | None) -> bool:
        """Can a stored page or issue have this address? Not when the site itself uses it."""
        return bool(slug) and slug not in RESERVED and slug not in self.own and slug not in self.moved

    @property
    def week(self) -> list[schedule.Day]:
        return [d for d in self.days if self.today <= d.date < self.today + timedelta(days=7)]

    def gather(self) -> None:
        cfg, fetcher = self.cfg, self.fetcher
        for url in cfg.feeds:
            body = fetcher.get(url, max_age=300)
            try:
                if body:
                    self.shows.append(podcasts.parse(body, url))
            except (ValueError, SyntaxError) as exc:     # ET.ParseError is a SyntaxError
                fetcher.problem(url, exc)
                fetcher.missing.append(url)              # a feed that can't be read is as good as missing
                continue
            if body and url.endswith(".xml"):
                # Decision 0054: the JSON copy beside the feed adds each episode's files (class notes) and video.
                # Optional: a show without one, or a JSON copy that can't be read, is built as before, unreported.
                said, lacking = len(fetcher.problems), len(fetcher.missing)
                podcasts.add_extras(self.shows[-1], fetcher.json(url[:-4] + ".json", max_age=300))
                del fetcher.problems[said:], fetcher.missing[lacking:]

        # Decision 0058: an item taken down is marked "withdrawn" (not deleted): it leaves the website, and its
        # address answers "gone" (410), because publishing never deletes the page already on the web host.
        stored = [(kind, item) for kind in ("pages", "newsletters") for item in self.store.all(kind)]
        self.withdrawn = sorted({i["slug"] for _, i in stored if i.get("status") == "withdrawn"
                                 and isinstance(i.get("slug"), str) and _KEY.fullmatch(i["slug"])})
        self.pages = {p["slug"]: p for p in self.store.all("pages")
                      if p.get("status") not in ("draft", "withdrawn") and self._good(p, "page")
                      and self._free(p.get("slug"))}
        # only the last year is on the website; older issues stay in stpeter-content and their addresses lead to
        # the newsletter page
        cutoff = (self.today.replace(day=1) - relativedelta(months=max(1, cfg.newsletter_months))).isoformat()
        for issue in self.store.all("newsletters"):
            if issue.get("status") != "published" or not self._good(issue, "newsletter") \
                    or not self._free(issue.get("slug")):
                continue
            if (issue.get("date") or "") >= cutoff:
                self.issues.append(issue)
            else:
                self.retired.append(issue["slug"])
        self.notices = self.store.current_announcements(self.today, home_only=True)
        self.bulletins = self._bulletins()

        def title_of(video_id: str) -> str:      # from YouTube's public oEmbed: no key, no cookie
            found = fetcher.json("https://www.youtube.com/oembed?format=json&url="
                                 f"https://www.youtube.com/watch?v={video_id}", max_age=86400)
            return str(found.get("title") or "") if isinstance(found, dict) else ""

        self.live = live.read(fetcher.json(cfg.live_status, max_age=60), title_of if cfg.video_titles else None,
                              cfg.time_format, cfg.live_status)

        ics = fetcher.text(cfg.calendar_ics, max_age=900)
        if ics:
            # from the first of the month two before this one (Fr. Hans, 2026-12-15: two months back, a year ahead;
            # what has passed is shown too) to the end of the last month the Calendar shows
            first = self.now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            first -= relativedelta(months=cfg.calendar_months_back)
            reach = schedule.reach(first.date(), cfg.calendar_months_back + cfg.calendar_months)
            found = schedule.events(ics, first, reach, cfg.tz)
            self.days = schedule.by_day(found, cfg.time_format, cfg.calendar_exclude,
                                        (first.date(), first.date() + timedelta(days=reach - 1)))

    def _bulletins(self) -> list[dict]:
        """Decision 0064: the bulletins Fr. Hans blessed and the Studio posted (status "published"), from this week
        back to bulletin_months ago, newest first. Each keeps only the files that are really in media/, with their
        sizes; one with no file at all is left out and reported."""
        cutoff = (self.today.replace(day=1) - relativedelta(months=max(1, self.cfg.bulletin_months))).isoformat()
        found = []
        for entry in self.store.all("bulletins"):
            day = entry.get("date") if isinstance(entry.get("date"), str) else ""
            if entry.get("status") != "published" or not _DAY.fullmatch(day) or day < cutoff:
                continue
            files = []
            for key, label in (("color", "Read"), ("grayscale", "Print"), ("large_print", "Large print")):
                value = entry.get(key)
                if not value:
                    continue
                path = self._media_file(value)
                if path is None:
                    self.fetcher.problems.append(f"bulletin {day}: its {key} file {value!r} isn't in media/; left out")
                    continue
                files.append({"kind": key, "label": label, "url": self.links.media(value), "bytes": path.stat().st_size})
            if not files:
                self.fetcher.problems.append(f"bulletin {day}: none of its PDFs are in media/; left off the website")
                continue
            found.append({"date": day, "title": str(entry.get("title") or "").strip() or "Sunday bulletin",
                          "commemorations": str(entry.get("commemorations") or "").strip(),
                          "edition": entry.get("edition") if entry.get("edition") in EDITIONS else "sunday",
                          "files": files})
        return found

    def _media_file(self, value: object) -> Path | None:
        """The PDF a bulletin names (/__media__/bulletins/…pdf), when it is a plain path inside media/ and there."""
        if not isinstance(value, str) or not _PDF.fullmatch(value) or ".." in value:
            return None
        path = self.cfg.media / value.removeprefix(MEDIA)
        return path if path.is_file() else None

    def transcript(self, episode: podcasts.Episode) -> list[str]:
        vtt = self.fetcher.text(episode.transcript, max_age=7 * 86400)
        return podcasts.paragraphs(vtt) if vtt else []


def run(cfg: Config, now: datetime | None = None) -> dict:
    """Builds the site and returns what it found: pages, shows, newsletters, problems."""
    if cfg.parish and not any((cfg.parish / kind).is_dir() for kind in ("newsletters", "pages")):
        raise SystemExit(f"parish_content is {cfg.parish}, but it holds no newsletters/ or pages/: is the content "
                         "repository cloned there? Not building, so no page is lost.")
    site = Site(cfg, now)
    site.gather()
    cfg.out.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".build-", dir=cfg.out))
    try:
        paths = []
        for path, text in pages.Pages(site).all():
            target = staging / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
            paths.append(path)
        report = {"version": __version__, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "pages": len(paths), "shows": [{"title": s.title, "episodes": len(s.episodes)} for s in site.shows],
                  "newsletters": len(site.issues), "bulletins": len(site.bulletins), "parish_pages": len(site.pages),
                  "problems": site.fetcher.problems}
        _add_files(site, staging, paths, report)
        stamp = fingerprint(staging)
        report["fingerprint"] = stamp
        _stamp(staging, stamp)
        _swap(staging, cfg.site)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return {"pages": len(paths), "shows": len(site.shows), "newsletters": len(site.issues),
            "problems": list(site.fetcher.problems), "missing": list(site.fetcher.missing), "fingerprint": stamp}


# Publishing skips the copy when the live site already is this build (Jason, 2026-12-15): the fingerprint of every
# file that is published goes into sitemap.xml, which publishing reads anyway, so a run with nothing new ends after
# one web request, without signing in to the web host.
FINGERPRINT = re.compile(r"<!-- fingerprint: ([0-9a-f]{64}) -->")
UNPUBLISHED = {"build.json", "sitemap.xml"}       # not copied (build.json), or holding the fingerprint (sitemap)


def fingerprint(site: Path) -> str:
    """One SHA-256 over the name and bytes of every published file, in a fixed order."""
    h = hashlib.sha256()
    for path in sorted(p for p in site.rglob("*") if p.is_file()):
        name = path.relative_to(site).as_posix()
        if name in UNPUBLISHED:
            continue
        h.update(name.encode() + b"\0" + path.read_bytes() + b"\0")
    return h.hexdigest()


def _stamp(site: Path, stamp: str) -> None:
    sitemap = site / "sitemap.xml"
    if sitemap.is_file():
        sitemap.write_text(sitemap.read_text(encoding="utf-8") + f"<!-- fingerprint: {stamp} -->\n", encoding="utf-8")


def fingerprint_in(sitemap: str | None) -> str:
    found = FINGERPRINT.search(sitemap or "")
    return found.group(1) if found else ""


def _add_files(site: Site, staging: Path, paths: list[str], report: dict) -> None:
    """Everything beside the pages: styles, pictures, and what the web server and search engines read."""
    cfg = site.cfg
    shutil.copytree(pages.STATIC, staging / "assets")
    if (cfg.content / "assets").is_dir():
        shutil.copytree(cfg.content / "assets", staging / "assets", dirs_exist_ok=True)
    if (staging / "assets" / "favicon.ico").is_file():          # browsers ask for /favicon.ico by themselves
        shutil.copy2(staging / "assets" / "favicon.ico", staging / "favicon.ico")
    if cfg.media.is_dir():
        shutil.copytree(cfg.media, staging / "media", ignore=shutil.ignore_patterns(".*"),
                        copy_function=_link_or_copy)
    if cfg.noindex:
        robots = "User-agent: *\nDisallow: /\n"
    else:
        robots = f"User-agent: *\nAllow: /\nSitemap: {cfg.url}/sitemap.xml\n"
        addresses = sorted(f"{cfg.url}/{p.removesuffix('index.html')}" for p in paths if p.endswith("index.html"))
        (staging / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"  <url><loc>{html.escape(a)}</loc></url>\n" for a in addresses) + "</urlset>\n",
            encoding="utf-8")
    (staging / "robots.txt").write_text(robots, encoding="utf-8")
    (staging / ".htaccess").write_text(
        f"Options -Indexes\nDirectoryIndex index.html index.php\nErrorDocument 404 {cfg.root}/404.html\n"
        f"ErrorDocument 410 {cfg.root}/404.html\n"
        + "".join(f"Redirect gone {cfg.root}/{slug}/\n" for slug in site.withdrawn if not site.has_page(slug))
        + "".join(f"Redirect 301 {cfg.root}/{slug}/ {cfg.root}/newsletter/\n" for slug in site.retired)
        + "".join(f"Redirect 301 {cfg.root}/{old}/ {cfg.root}/{new}/\n" for old, new in sorted(site.moved.items()))
        + ('<IfModule mod_headers.c>\n  Header set X-Robots-Tag "noindex, nofollow"\n</IfModule>\n'
           if cfg.noindex else ""), encoding="utf-8")
    if cfg.podcast_data:
        folder = staging / cfg.podcast_path.strip("/")
        folder.mkdir(parents=True, exist_ok=True)
        (folder / ".htaccess").write_text(podcast_htaccess(cfg.podcast_data), encoding="utf-8")
    (staging / "build.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    # everything published is readable by the web server, whatever the copied files' own permissions were
    staging.chmod(0o755)
    for path in staging.rglob("*"):
        path.chmod(0o755 if path.is_dir() else 0o644)


# The kinds of file the podcast kept under /podcasts/ before it moved (feeds, audio, artwork, transcripts,
# status.json, attachments). Pages are not in the list: this site serves those itself.
PODCAST_FILES = "xml|json|mp3|m4a|mp4|jpe?g|png|webp|gif|vtt|srt|pdf|epub|docx?|odt|rtf|txt|pptx?|odp|xlsx?|ods"


def podcast_htaccess(data_url: str) -> str:
    """/podcasts/.htaccess: the podcast's files moved for good to data_url (Semantron decision 0048), so old feed
    and audio addresses keep working; this site's own podcast pages are served from here as usual. There is no
    rule for everything else, on purpose."""
    data = data_url.rstrip("/")
    return (f"# Written by the St. Peter website build: the podcast's files live at {data}/ (Semantron decision 0048).\n"
            "# Old feed, audio, artwork, transcript and status addresses here move there for good (301).\n"
            "# Keep this for years: some podcast apps never update a feed address.\n"
            "Options -Indexes\n"
            "<IfModule mod_rewrite.c>\n"
            "  RewriteEngine On\n"
            f"  RewriteRule ^(.+\\.({PODCAST_FILES}))$ {data}/$1 [R=301,L,NE]\n"
            f"  RewriteRule ^embed/(.*)$ {data}/embed/$1 [R=302,L,NE]\n"
            "</IfModule>\n")


def _link_or_copy(src: str, dst: str) -> None:
    """Uploaded pictures never change once stored, so a hard link serves as a copy and costs nothing."""
    try:
        os.link(src, dst)
    except OSError:                              # another disk, or a file system without links
        shutil.copy2(src, dst)


def _swap(staging: Path, target: Path) -> None:
    """Put the new site in the old one's place. On Windows a folder can't be renamed while a file in it is
    being read (a browser fetching a page), so try again for a moment."""
    def rename(src: Path, dst: Path) -> None:
        for attempt in range(10):
            try:
                return src.rename(dst)
            except PermissionError:
                if attempt == 9:
                    raise
                time.sleep(0.3)

    old = target.with_name(".old-site")
    shutil.rmtree(old, ignore_errors=True)
    if target.exists():
        rename(target, old)
    rename(staging, target)
    shutil.rmtree(old, ignore_errors=True)


def _apply_settings(home: dict, settings: dict) -> None:
    """The home page basics in settings.json (stpeter-content) go over the words in home.json."""
    if settings.get("times_rows"):
        home.setdefault("times", {})["rows"] = settings["times_rows"]
    if settings.get("first_lines"):
        home.setdefault("first", {})["lines"] = settings["first_lines"]
    for key, section in (("times_note", "times"), ("first_note", "first"), ("place_note", "place")):
        if key in settings:
            home.setdefault(section, {})["note"] = settings[key]
    for key, section in (("hero_image", "hero"), ("pastor_image", "pastor")):
        if settings.get(key):
            home.setdefault(section, {})["image"] = settings[key]
