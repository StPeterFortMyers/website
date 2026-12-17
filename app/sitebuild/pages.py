"""The pages of the site, rendered from the templates. Everything a template prints is escaped unless it went
through `inline` (the parish's words, with **bold** and links) or `rich` (HTML, cleaned by sanitize)."""
from __future__ import annotations

import calendar
import hashlib
import json
import re
from itertools import groupby
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Iterator

from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup

from . import __version__, dates, live, podcasts, sanitize, schedule
from .store import MEDIA

if TYPE_CHECKING:
    from .build import Site

TEMPLATES = Path(__file__).parent / "templates"
STATIC = Path(__file__).parent / "static"
HOME_SECTIONS = ["week", "cards", "listen", "visit"]


def asset_version() -> str:
    """Changes when the styles or script change, so browsers fetch them again."""
    digest = hashlib.sha256()
    for file in sorted(STATIC.iterdir()):
        digest.update(file.read_bytes())
    return digest.hexdigest()[:10]


def series_schema(show: podcasts.Show, page: str, parish: dict) -> dict:
    """What search engines read on a show's page: this site's page is the show's home, wherever the feed and
    audio are kept; the feed is where apps get it."""
    found = {"@context": "https://schema.org", "@type": "PodcastSeries", "name": show.title, "url": page,
             "description": sanitize.text(show.description, 500), "publisher": parish}
    if show.feed_url:
        found["webFeed"] = show.feed_url
    if show.image:
        found["image"] = show.image
    if show.author:
        found["author"] = {"@type": "Person", "name": show.author}
    return found


def episode_schema(show: podcasts.Show, ep: podcasts.Episode, page: str, show_page: str, parish: dict) -> dict:
    audio = {"@type": "AudioObject", "contentUrl": ep.audio, "encodingFormat": "audio/mpeg"}
    if ep.duration:
        audio["duration"] = f"PT{ep.duration // 3600}H{ep.duration // 60 % 60}M{ep.duration % 60}S"
    found = {"@context": "https://schema.org", "@type": "PodcastEpisode", "name": ep.title, "url": page,
             "datePublished": ep.date.date().isoformat(), "description": sanitize.text(ep.html, 500),
             "associatedMedia": audio, "publisher": parish,
             "partOfSeries": {"@type": "PodcastSeries", "name": show.title, "url": show_page}}
    if ep.number:
        found["episodeNumber"] = ep.number
    if ep.image or show.image:
        found["image"] = ep.image or show.image
    return found


def kib(n: int) -> str:
    """A file's size in binary units, as the parish writes them: 240 KiB, 1.3 MiB (decision 0064)."""
    if not n:
        return ""
    if n < 1024 * 1024:
        return f"{max(1, round(n / 1024))} KiB"
    return f"{n / 1024 / 1024:.1f} MiB"


def next_sunday(today: date) -> date:
    """Today, on a Sunday; otherwise the coming Sunday."""
    return today + timedelta(days=(6 - today.weekday()) % 7)


def bulletin_weeks(bulletins: list[dict], today: date) -> tuple[list[dict], list[tuple[str, list[dict]]]]:
    """Decision 0064: the bulletins dated today or later, soonest first, and the ones before, newest first by month."""
    coming = sorted((b for b in bulletins if b["date"] >= today.isoformat()), key=lambda b: b["date"])
    past = [b for b in bulletins if b["date"] < today.isoformat()]          # already newest first
    months = [(name, list(group)) for name, group in groupby(past, lambda b: f"{date.fromisoformat(b['date']):%B %Y}")]
    return coming, months


def month_grids(days: list, today: date, reach: int, back: int = 0) -> list[tuple[str, list[list[dict]]]]:
    """The Calendar page's month view: each month from `back` months before this one to the end of the calendar's
    reach (counted from today), as weeks of
    seven days, Sunday first. A day carries what the calendar has for it; days before today are past, and days
    after the reach are beyond it: the calendar hasn't been read that far, so they are shown as unknown, not empty."""
    by_date = {d.date: d for d in days}
    last = today + timedelta(days=max(reach, 1) - 1)
    grids, month = [], today.replace(day=1)
    for _ in range(back):
        month = (month - timedelta(days=1)).replace(day=1)
    while month <= last:
        weeks = calendar.Calendar(firstweekday=calendar.SUNDAY).monthdatescalendar(month.year, month.month)
        rows = [[{"date": d, "day": by_date.get(d), "in_month": d.month == month.month,
                  "past": d < today, "beyond": d > last} for d in week] for week in weeks]
        for row in rows:
            _lay_bars(row)
        grids.append((f"{month:%B %Y}", rows))
        month = (month + timedelta(days=32)).replace(day=1)
    return grids


def _lay_bars(week: list[dict]) -> None:
    """Events over several days (punch list, 2026-12-12) are drawn as one bar across their days in each week, as
    Google Calendar draws them. Each bar keeps its row (lane) for the whole week, so it lines up from day to day; a
    day gives each lane above its last bar an empty slot. A cell's "lanes" are, top to bottom, either None (an empty
    slot) or a bar: its span, whether this is the day the bar starts in the week (only that day draws it), how many
    days it covers there ("days"), and whether it carries on from before or after this week ("before", "after")."""
    runs: list[dict] = []
    for col, cell in enumerate(week):
        day = cell["day"] if cell["in_month"] else None
        for span in (day.spans if day else []):
            run = next((r for r in runs if r["span"] == span and r["end"] == col - 1), None)
            if run:
                run["end"] = col
            else:
                runs.append({"span": span, "start": col, "end": col})
    lanes: list[int] = []                    # the last column each lane is taken until
    for run in sorted(runs, key=lambda r: (r["start"], -(r["end"] - r["start"]), r["span"].title)):
        lane = next((i for i, until in enumerate(lanes) if until < run["start"]), len(lanes))
        if lane == len(lanes):
            lanes.append(run["end"])
        else:
            lanes[lane] = run["end"]
        run["lane"] = lane
    for cell in week:
        cell["lanes"] = []
    for run in runs:
        first, last = week[run["start"]]["date"], week[run["end"]]["date"]
        for col in range(run["start"], run["end"] + 1):
            slots = week[col]["lanes"]
            slots.extend([None] * (run["lane"] + 1 - len(slots)))
            slots[run["lane"]] = {"span": run["span"], "head": col == run["start"], "days": run["end"] - run["start"] + 1,
                                  "before": run["span"].first < first, "after": run["span"].last > last}


class Pages:
    def __init__(self, site: Site):
        self.site = site
        cfg, links, content = site.cfg, site.links, site.content
        env = self.env = Environment(loader=FileSystemLoader(TEMPLATES), autoescape=True, trim_blocks=True,
                                     lstrip_blocks=True)

        def as_date(value: datetime | date | str | None) -> date | None:
            if isinstance(value, datetime):
                return value.astimezone(cfg.tz).date()
            return value if isinstance(value, date) else dates.parse(value)

        def picture(value: str | None) -> str:
            """A picture named in the parish's words: in stpeter-content's media/, or one of the site's own."""
            if not value:
                return ""
            return links.media(value) if value.startswith(MEDIA) else f"{cfg.root}/assets/{value}"

        env.filters.update(
            inline=links.inline, href=links.url, day=dates.day, pic=picture, excerpt=sanitize.text, duration=podcasts.duration,
            filesize=podcasts.size, kib=kib,
            # Semantron decision 0055: ?download=1 asks its host to have the browser save the file, not open it
            saved=lambda url: f"{url}{'&' if '?' in url else '?'}download=1" if url else "",
            rich=lambda v: Markup(links.media(sanitize.html(v))),
            email=lambda v: Markup(links.media(sanitize.email(v, links.local))),       # decision 0060
            longdate=lambda v: dates.long(d) if (d := as_date(v)) else "",
            shortdate=lambda v: dates.short(d) if (d := as_date(v)) else "",
            isodate=lambda v: d.isoformat() if (d := as_date(v)) else "",
            # a past live stream's day in the parish's time zone: "Sunday", "December 13, 2026" (decision 0061)
            aired=lambda t: dates.long(t.astimezone(cfg.tz).date()) if isinstance(t, datetime) else "",
            airday=lambda t: f"{t.astimezone(cfg.tz):%A}" if isinstance(t, datetime) else "")
        chrome = content.get("site", {})
        # Cloudflare Web Analytics (decision 0053): only the live, indexed site counts, and only with a well-formed
        # site token in home.json (site.analytics.cloudflare). Empty means no script on any page.
        token = str((chrome.get("analytics") or {}).get("cloudflare") or "").strip()
        beacon = token if re.fullmatch(r"[0-9a-f]{32}", token) and not cfg.noindex else ""
        env.globals.update(beacon=beacon,
            root=cfg.root, site_url=cfg.url, noindex=cfg.noindex, version=__version__, v=asset_version(),
            today=site.today, sunday=next_sunday(site.today).isoformat(), has_bulletins=bool(site.bulletins),
            exists=links.exists, heads=content.get("heads", {}),
            newsletter=content.get("newsletter", {}), mark=picture(chrome.get("mark")),
            chrome=chrome, on_air=site.live.state == "live" and site.live.featured is not None,
            og_image=cfg.url.removesuffix(cfg.root) + picture(content.get("home", {}).get("hero", {}).get("image")))

    def all(self) -> Iterator[tuple[str, str]]:
        """Every page of the site as (its path inside the site, its HTML)."""
        site, page = self.site, self._page
        home = site.content.get("home", {})
        latest = next(((s, s.episodes[0]) for s in site.shows if s.episodes), None)
        shared = {"h": home, "week": site.week, "live": site.live, "latest": latest}

        sunday = next_sunday(site.today).isoformat()
        this_sunday = next((b for b in site.bulletins if b["date"] == sunday), None)
        yield "index.html", page("home.html", "/", "home", notices=site.notices, this_sunday=this_sunday,
                                 sections=home.get("sections") or HOME_SECTIONS, **shared)
        for slug, own in site.own.items():
            yield f"{slug}/index.html", page("sections.html", f"/{slug}/", slug, pg=own, **shared)
        # Each of our bishops on a page of our own, so no one is sent off the parish's website (Fr. Hans, 2026-12-15)
        bishops = list(site.bishops.items())
        for path, person in bishops:
            yield f"{path}/index.html", page("bishop.html", f"/{path}/", "about", b=person, about=site.own["about"],
                                             hier=home.get("hierarchs") or {},
                                             others=[p for q, p in bishops if q != path], **shared)
        for name in ("give", "contact"):
            if site.has_page(name):
                yield f"{name}/index.html", page(f"{name}.html", f"/{name}/", name, c=site.content[name], **shared)
        # Two months back and a year ahead, whole; the page shows one at a time with arrows and opens on this month
        # (Fr. Hans, 2026-12-12 and 2026-12-15). The list and the grid have the same months in the same order, so
        # both turn the same page.
        back = site.cfg.calendar_months_back
        grids = month_grids(site.days, site.today, schedule.reach(site.today, site.cfg.calendar_months), back)
        by_month = {name: list(days) for name, days in groupby(site.days, lambda d: f"{d.date:%B %Y}")}
        months = [(name, by_month.get(name, [])) for name, _ in grids] if site.days else []
        yield "calendar/index.html", page("calendar.html", "/calendar/", "calendar", months=months, grids=grids, now_mo=min(back, len(grids) - 1),
                                          ics=site.cfg.calendar_ics)

        follow = site.content.get("shows", {})   # where each show can be followed, by slug
        chrome = site.content.get("site", {})
        parish = {"@type": "Church", "name": chrome.get("full_name") or chrome.get("name", ""),
                  "url": f"{site.cfg.url}/"}
        yield "podcasts/index.html", page("podcasts.html", "/podcasts/", "listen", shows=site.shows, live=site.live,
                                          follows=follow)
        for show in site.shows:
            apps, show_page = follow.get(show.slug, {}), f"{site.cfg.url}/podcasts/{show.slug}/"
            yield (f"podcasts/{show.slug}/index.html",
                   page("show.html", f"/podcasts/{show.slug}/", "listen", show=show, apps=apps,
                        schema=series_schema(show, show_page, parish)))
            for i, episode in enumerate(show.episodes):
                yield (f"podcasts/{show.slug}/{episode.slug}/index.html",
                       page("episode.html", f"/podcasts/{show.slug}/{episode.slug}/", "listen", show=show, ep=episode,
                            apps=apps, schema=episode_schema(show, episode, f"{show_page}{episode.slug}/", show_page,
                                                             parish), transcript=site.transcript(episode), newer=show.episodes[i - 1] if i else None,
                            older=show.episodes[i + 1] if i + 1 < len(show.episodes) else None))
        # Decision 0061: what Semantron says will be streamed, when it knows; otherwise the calendar's week, as before
        streams = site.live.streams
        coming = (live.streamed(site.week, streams, site.cfg.tz, site.cfg.time_format, site.today)
                  if streams is not None else site.week)
        yield "podcasts/live/index.html", page("live.html", "/podcasts/live/", "live", live=site.live, week=coming,
                                               only_streams=streams is not None, status_url=site.cfg.live_status,
                                               channel=site.cfg.live_channel)

        if site.issues:
            bodies = [self.body(issue) for issue in site.issues]
            yield "newsletter/index.html", page("newsletter.html", "/newsletter/", "newsletter",
                                                issues=list(zip(site.issues, bodies)))
            # Every word of every issue, read by the newsletter page's search the first time someone types (punch
            # list F1); kept apart so the page itself stays light.
            yield "newsletter/search.json", json.dumps(
                {issue["slug"]: f"{issue.get('title', '')} {sanitize.text(body)}" for issue, body in zip(site.issues, bodies)},
                ensure_ascii=False, separators=(",", ":"))
            for i, issue in enumerate(site.issues):
                yield f"{issue['slug']}/index.html", self.article(
                    issue, "newsletter", bodies[i], newer=site.issues[i - 1] if i else None,
                    older=site.issues[i + 1] if i + 1 < len(site.issues) else None)
        if site.bulletins:
            coming, past = bulletin_weeks(site.bulletins, site.today)
            yield "bulletins/index.html", page("bulletins.html", "/bulletins/", "bulletins", coming=coming, past=past)
        for slug, parish_page in site.pages.items():
            yield f"{slug}/index.html", self.article(parish_page, "page")
        yield "404.html", page("404.html", "/404.html", "")

    def article(self, item: dict, kind: str, body: Markup | None = None, newer: dict | None = None,
                older: dict | None = None) -> str:
        """One newsletter issue (kind "newsletter") or one parish page ("page")."""
        return self._page("article.html", f"/{item['slug']}/", "newsletter" if kind == "newsletter" else item["slug"],
                          item=item, kind=kind, body=self.body(item) if body is None else body, newer=newer,
                          older=older)

    def body(self, item: dict) -> Markup:
        """A parish page is its own HTML; a newsletter issue is put together from its parts."""
        site, parts = self.site, item.get("parts")
        if parts is None:
            return Markup(site.links.media(sanitize.html(item.get("html"), site.links.local)))
        notices = parts.get("frozen")
        if notices is None:                      # not frozen when published: the announcements as they read now
            found = (site.store.get("announcements", key) for key in parts.get("announcements") or [])
            notices = [a for a in found if a]
        return Markup(self.env.get_template("partials/issue.html").render(p=parts, notices=notices))

    def _page(self, template: str, path: str, key: str, **context) -> str:
        """path is the page's address on the site; key says which menu entry is the current one."""
        return self.env.get_template(template).render(path=path, page_key=key, **context)
