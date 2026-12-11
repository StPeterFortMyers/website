"""The Publisher's podcast feeds (RSS 2.0 + iTunes + Podcasting 2.0), read like any podcast app reads them, and its
WebVTT transcripts. Addresses from a feed are used only when they are web addresses."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

# a YouTube video's address: watch?v=, youtu.be/, /live/ or /shorts/; group 1 is its id
_YOUTUBE = re.compile(r"https://(?:(?:www|m)\.youtube\.com/(?:watch\?(?:[^#]*&)?v=|live/|shorts/)|youtu\.be/)"
                      r"([A-Za-z0-9_-]{6,20})(?![A-Za-z0-9_-])")
NS = {"itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd", "content": "http://purl.org/rss/1.0/modules/content/",
      "podcast": "https://podcastindex.org/namespace/1.0", "atom": "http://www.w3.org/2005/Atom"}


@dataclass
class Episode:
    title: str
    slug: str
    link: str                                   # its page at the Publisher (the canonical address)
    date: datetime
    audio: str
    duration: int                               # seconds
    number: str
    html: str                                   # show notes, not yet cleaned
    keywords: str
    transcript: str                             # a WebVTT address, or ""
    image: str
    guid: str = ""                              # the RSS guid; the JSON copy's item id
    files: list[dict] = field(default_factory=list)   # from the JSON copy (decision 0054): url, title, kind, size
    video: str = ""                             # from the JSON copy: the episode's video

    @property
    def embed(self) -> str:
        """The video's YouTube player (decision 0057), or "" when the video isn't on YouTube. youtube-nocookie, as on
        the Live page: nothing of YouTube's loads until the visitor presses Watch. enablejsapi lets Listen pause it."""
        found = _YOUTUBE.match(self.video)
        return (f"https://www.youtube-nocookie.com/embed/{found[1]}?autoplay=1&rel=0&playsinline=1&enablejsapi=1"
                if found else "")


@dataclass
class Show:
    title: str
    slug: str
    link: str
    description: str
    image: str
    feed_url: str
    author: str = ""
    episodes: list[Episode] = field(default_factory=list)
    files_heading: str = ""                     # from the JSON copy: e.g. "Class notes"
    watch: list[dict] = field(default_factory=list)   # from the JSON copy: the show's playlist, label and url

    @property
    def noun(self) -> str:
        """What one episode is called in buttons: "class" for the classes, else "episode"."""
        return "class" if "class" in self.title.lower() else "episode"


def parse(xml: bytes, feed_url: str = "") -> Show:
    """Raises ValueError (ET.ParseError is one) when xml isn't an RSS feed."""
    channel = ET.fromstring(xml).find("channel")
    if channel is None:
        raise ValueError("not an RSS feed")
    title, link = _text(channel, "title"), _web(_text(channel, "link"))
    show = Show(title=title, slug=_slug(link, title), link=link, description=_text(channel, "description"),
                image=_web(_attr(channel, "itunes:image", "href") or _text(channel, "image/url")),
                feed_url=feed_url or _web(_attr(channel, "atom:link", "href")), author=_text(channel, "itunes:author"))
    taken: set[str] = set()
    for item in channel.findall("item"):
        audio = _web(_attr(item, "enclosure", "url"))
        try:
            when = parsedate_to_datetime(_text(item, "pubDate"))
        except (TypeError, ValueError):
            continue
        if not audio or when.tzinfo is None:
            continue
        title, link = _text(item, "title"), _web(_text(item, "link"))
        slug = base = _slug(link, title)
        n = 2
        while slug in taken:                     # two episodes never share a page
            slug, n = f"{base}-{n}", n + 1
        taken.add(slug)
        vtt = next((t.get("url", "") for t in item.findall("podcast:transcript", NS) if t.get("type") == "text/vtt"), "")
        show.episodes.append(Episode(
            title=title, slug=slug, link=link, date=when, audio=audio, duration=_seconds(_text(item, "itunes:duration")),
            number=_text(item, "itunes:episode") or _text(item, "podcast:episode"),
            html=_text(item, "content:encoded") or _text(item, "description"),
            keywords=_text(item, "itunes:keywords"), transcript=vtt, image=_web(_attr(item, "itunes:image", "href")),
            guid=_text(item, "guid")))
    show.episodes.sort(key=lambda e: e.date, reverse=True)
    return show


def _text(el: ET.Element, path: str) -> str:
    return (el.findtext(path, "", NS) or "").strip()


def _attr(el: ET.Element, path: str, name: str) -> str:
    found = el.find(path, NS)
    return found.get(name, "") if found is not None else ""


def _web(url: str) -> str:
    return url if url.startswith(("https://", "http://")) else ""


def _slug(link: str, fallback: str) -> str:
    """The last part of the page address the Publisher gives a show or episode, so the site keeps its paths."""
    part = urlsplit(link).path.rstrip("/").rsplit("/", 1)[-1]
    if re.fullmatch(r"[a-z0-9][a-z0-9-]*", part):
        return part
    return re.sub(r"[^a-z0-9]+", "-", fallback.lower()).strip("-") or "item"


def _seconds(value: str) -> int:
    """itunes:duration is seconds ("580") or a clock ("9:40", "2:00:24")."""
    try:
        total = 0
        for part in value.split(":"):
            total = total * 60 + int(part)
        return total
    except ValueError:
        return 0


def duration(seconds: int) -> str:
    hours, rest = divmod(int(seconds or 0), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def paragraphs(vtt: str, target: int = 650) -> list[str]:
    """A WebVTT transcript as readable paragraphs: cue text joined, split at sentence ends near target characters."""
    cues: list[str] = []
    for block in re.split(r"\r?\n\r?\n", vtt):
        lines = [ln for ln in block.splitlines() if ln.strip()]
        if not lines or lines[0].startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        timing = next((i for i, ln in enumerate(lines[:2]) if "-->" in ln), -1)
        cues.append(" ".join(re.sub(r"<[^>]+>", "", ln).strip() for ln in lines[timing + 1:]))
    out, current = [], ""
    for sentence in re.split(r"(?<=[.!?])\s+", " ".join(" ".join(cues).split())):
        current = f"{current} {sentence}".strip()
        if len(current) >= target:
            out.append(current)
            current = ""
    if current:
        out.append(current)
    return out


KINDS = {"application/pdf": "PDF", "application/epub+zip": "EPUB", "application/msword": "Word",
         "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "Word",
         "application/vnd.oasis.opendocument.text": "OpenDocument", "application/rtf": "RTF"}


def add_extras(show: Show, data: object) -> int:
    """The JSON copy of the feed (Semantron's podcast-json.v1): the page-only extras of decision 0054, the episodes'
    files and videos and the show's files heading and playlist. Matched by id; only https addresses are kept.
    Returns how many episodes gained something. Anything unexpected is skipped, never fatal."""
    if not isinstance(data, dict):
        return 0
    ext = data.get("_semantron") if isinstance(data.get("_semantron"), dict) else {}
    show.files_heading = str(ext.get("files_heading") or "").strip()
    show.watch = [{"label": str(w.get("label") or "YouTube").strip(), "url": w["url"]}
                  for w in ext.get("watch") or [] if isinstance(w, dict) and _https(w.get("url"))]
    by_id = {e.guid: e for e in show.episodes if e.guid}
    gained = 0
    for item in data.get("items") or []:
        if not isinstance(item, dict) or str(item.get("id") or "") not in by_id:
            continue
        ep, extra = by_id[str(item["id"])], item.get("_semantron") or {}
        if not isinstance(extra, dict):
            continue
        ep.files = [{"url": f["url"], "title": str(f.get("title") or "").strip() or "Download",
                     "kind": KINDS.get(str(f.get("mime_type") or ""), _extension(f["url"])),
                     "size": f.get("size_in_bytes") if isinstance(f.get("size_in_bytes"), int) else 0}
                    for f in extra.get("files") or [] if isinstance(f, dict) and _https(f.get("url"))]
        ep.video = extra["video"] if _https(extra.get("video")) else ""
        gained += bool(ep.files or ep.video)
    return gained


def _https(url: object) -> bool:
    return isinstance(url, str) and url.startswith("https://") and len(url) > len("https://")


def _extension(url: str) -> str:
    name = urlsplit(url).path.rsplit("/", 1)[-1]
    return name.rsplit(".", 1)[-1].upper() if "." in name else "File"


def size(n: int) -> str:
    """A file's size for people: 240 KB, 1.3 MB."""
    if not n:
        return ""
    if n < 1024 * 1024:
        return f"{max(1, round(n / 1024))} KB"
    return f"{n / 1024 / 1024:.1f} MB"
