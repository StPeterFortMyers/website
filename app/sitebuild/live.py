"""The Publisher's live-stream status (live/status.json, "live-status/1"): what is streaming or next, and the recent
services; since Semantron 0058 also what will be streamed this week (`streams`) and more past services (`recent`).
Only YouTube video ids, times, names and the thumbnail's own path are taken from it; every address is built here,
never copied from the file (decision 0061)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta, tzinfo
from typing import Callable
from urllib.parse import urljoin

from . import dates
from .schedule import Day, Service

_VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{6,20}")
_CLOCK = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b")       # the Publisher writes times as 17:30
_THUMB = re.compile(r"live/thumbs/[A-Za-z0-9_-]{6,20}\.jpg")    # Semantron's own copy of a replay's thumbnail
NEAR = timedelta(minutes=15)                                 # a calendar service and a stream this close are one
SPAN = timedelta(hours=3)                                    # how long one stream may run on into a next service


@dataclass
class Video:
    id: str
    title: str = ""
    label: str = ""                             # e.g. "Next · Friday, December 4, 9:00 am"
    start: datetime | None = None               # when it began (recent services)
    thumb: str = ""                             # its thumbnail on Semantron's host, or ""

    @property
    def watch(self) -> str:
        return f"https://www.youtube.com/watch?v={self.id}"

    @property
    def embed(self) -> str:                     # youtube-nocookie: YouTube's privacy-enhanced player
        return f"https://www.youtube-nocookie.com/embed/{self.id}?autoplay=1&rel=0&playsinline=1"


@dataclass
class Live:
    state: str = ""                             # "live" while a service is streaming
    featured: Video | None = None               # the stream that is live or comes next
    upcoming: bool = False                      # featured hasn't started yet
    note: str = ""
    recent: list[Video] = field(default_factory=list)
    streams: list[tuple[datetime, str]] | None = None   # (start, name) of what will be streamed; None: not known


def read(status: object, title_of: Callable[[str], str] | None = None, time_format: str = "12h",
         base: str = "") -> Live:
    """status is the parsed status.json (or None when it couldn't be read); title_of(video id) names a recent
    service; times in the label are shown the way the rest of the site shows them; base is status.json's own
    address, which a thumbnail's path is read against."""
    if not isinstance(status, dict):
        return Live()
    live = Live(state=str(status.get("state") or ""), note=str(status.get("then") or ""))
    hero = status.get("hero")
    if isinstance(hero, dict) and _VIDEO_ID.fullmatch(str(hero.get("video_id") or "")):
        live.featured = Video(hero["video_id"], str(hero.get("name") or hero.get("title") or ""),
                              _CLOCK.sub(lambda m: dates.clock(time(int(m[1]), int(m[2])), time_format),
                                         str(hero.get("label") or "")))
        live.upcoming = hero.get("kind") == "next"
    recent = status.get("recent")
    if isinstance(recent, list):                 # Semantron 0058: names, dates and thumbnails, no YouTube lookup
        for item in recent[:24]:
            if not isinstance(item, dict) or not _VIDEO_ID.fullmatch(str(item.get("video_id") or "")):
                continue
            thumb = str(item.get("thumb") or "")
            live.recent.append(Video(item["video_id"], _words(item.get("name") or item.get("title")),
                                     start=_when(item.get("start")),
                                     thumb=urljoin(base, "../" + thumb) if base and _THUMB.fullmatch(thumb) else ""))
    else:
        past = status.get("past")
        for video_id in past if isinstance(past, list) else []:
            if isinstance(video_id, str) and _VIDEO_ID.fullmatch(video_id):
                live.recent.append(Video(video_id, title_of(video_id) if title_of else ""))
    streams = status.get("streams")
    if isinstance(streams, list):
        live.streams = sorted((t, _words(s.get("name"))) for s in streams
                              if isinstance(s, dict) and (t := _when(s.get("start"))))
    return live


def _words(value: object) -> str:
    return " ".join(str(value or "").split())[:120]


def _pick(services: list[Service], t: datetime, name: str, taken: set[int]) -> list[Service]:
    """The calendar's services one stream carries: the one within NEAR of its start; and a later one that day, within
    SPAN, whose title is in the stream's name ("Orthros and Divine Liturgy" from 8:15 covers the 9:30 Liturgy)."""
    out = []
    first = next((s for s in services if s.start and id(s) not in taken and abs(s.start - t) <= NEAR), None)
    if first:
        out.append(first)
    said = _plain(name)
    for s in services:
        if s.start and id(s) not in taken and s is not first and t < s.start <= t + SPAN and _plain(s.title) \
                and _plain(s.title) in said:
            out.append(s)
    taken.update(id(s) for s in out)
    return out


def on_stream(days: list[Day], streams: list[tuple[datetime, str]], tz: tzinfo) -> set[str]:
    """The calendar's services that will be streamed, each as stream_key(service), so the pages can mark them (Fr.
    Hans, 2026-12-15). Only what Semantron knows: the coming 7 days."""
    by_date = {d.date: d for d in days}
    out: set[str] = set()
    for t, name in streams:
        day = by_date.get(t.astimezone(tz).date())
        if day:
            out.update(stream_key(s) for s in _pick(day.services, t, name, set()))
    return out


def stream_key(service: Service) -> str:
    return f"{service.start.isoformat() if service.start else ''} {service.title}"


def _plain(value: str) -> str:
    """Lower case, letters and digits only, single spaces: "DIVINE LITURGY" and "Divine Liturgy" are the same."""
    return " ".join(re.sub(r"[^0-9a-z]+", " ", (value or "").lower()).split())


def _when(value: object) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(value or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else None


def streamed(week: list[Day], streams: list[tuple[datetime, str]], tz: tzinfo, time_format: str = "12h",
             today: date | None = None) -> list[Day]:
    """The week's days with only the services that will be streamed (decision 0061): a calendar service within NEAR
    of a stream; a stream the calendar doesn't have, under Semantron's name. Commemorations stay on the days kept;
    events over several days are left out."""
    days = {d.date: replace(d, services=[], spans=[]) for d in week}
    taken: set[int] = set()
    for t, name in streams:
        local = t.astimezone(tz)
        day = days.get(local.date())
        if day is None:
            if today is None or not (today <= local.date() < today + timedelta(days=7)):
                continue
            day = days[local.date()] = Day(local.date())
        source = next((d for d in week if d.date == local.date()), None)
        found = _pick(source.services if source else [], t, name, taken)
        day.services.extend(found or [Service(dates.clock(local, time_format), name or "Live stream", start=local)])
    for day in days.values():
        day.services.sort(key=lambda s: s.start or datetime.min.replace(tzinfo=tz))
    return [days[d] for d in sorted(days) if days[d].services]
