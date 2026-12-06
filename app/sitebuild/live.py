"""The Publisher's live-stream status (live/status.json, "live-status/1"): what is streaming or next, and the recent
services. Only YouTube video ids are taken from it; every address is built here, never copied from the file."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import time
from typing import Callable

from . import dates

_VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{6,20}")
_CLOCK = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b")       # the Publisher writes times as 17:30


@dataclass
class Video:
    id: str
    title: str = ""
    label: str = ""                             # e.g. "Next · Friday, December 4, 9:00 am"

    @property
    def watch(self) -> str:
        return f"https://www.youtube.com/watch?v={self.id}"

    @property
    def embed(self) -> str:                     # youtube-nocookie: no cookie until the visitor presses play
        return f"https://www.youtube-nocookie.com/embed/{self.id}?autoplay=1&rel=0&playsinline=1"


@dataclass
class Live:
    state: str = ""                             # "live" while a service is streaming
    featured: Video | None = None               # the stream that is live or comes next
    upcoming: bool = False                      # featured hasn't started yet
    note: str = ""
    recent: list[Video] = field(default_factory=list)


def read(status: object, title_of: Callable[[str], str] | None = None, time_format: str = "12h") -> Live:
    """status is the parsed status.json (or None when it couldn't be read); title_of(video id) names a recent
    service; times in the label are shown the way the rest of the site shows them."""
    if not isinstance(status, dict):
        return Live()
    live = Live(state=str(status.get("state") or ""), note=str(status.get("then") or ""))
    hero = status.get("hero")
    if isinstance(hero, dict) and _VIDEO_ID.fullmatch(str(hero.get("video_id") or "")):
        live.featured = Video(hero["video_id"], str(hero.get("name") or hero.get("title") or ""),
                              _CLOCK.sub(lambda m: dates.clock(time(int(m[1]), int(m[2])), time_format),
                                         str(hero.get("label") or "")))
        live.upcoming = hero.get("kind") == "next"
    past = status.get("past")
    for video_id in past if isinstance(past, list) else []:
        if isinstance(video_id, str) and _VIDEO_ID.fullmatch(video_id):
            live.recent.append(Video(video_id, title_of(video_id) if title_of else ""))
    return live
