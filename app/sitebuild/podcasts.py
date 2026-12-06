"""The Publisher's podcast feeds (RSS 2.0 + iTunes + Podcasting 2.0), read like any podcast app reads them, and its
WebVTT transcripts. Addresses from a feed are used only when they are web addresses."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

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
            keywords=_text(item, "itunes:keywords"), transcript=vtt, image=_web(_attr(item, "itunes:image", "href"))))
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
