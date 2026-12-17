"""Settings: data/site.toml (see site.example.toml). Nothing secret lives there; the SSH key for publishing is a
file under secrets/, never in git and never in this file."""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

# The project folder: /work in the container, the repository when run straight from a checkout.
WORK = Path(os.environ.get("SITE_WORK") or Path(__file__).resolve().parents[2])


@dataclass
class Config:
    url: str                                    # where the built site lives, e.g. https://batt.org/stpeter-beta
    content: Path                               # home.json and the site's own pictures
    data: Path                                  # site.toml, cache/ (and content/, media/ without parish_content)
    out: Path                                   # the built site, in out/site/
    feeds: list[str] = field(default_factory=list)
    live_status: str = ""                       # the Publisher's live/status.json
    live_channel: str = ""                      # the YouTube channel, for "all services"
    video_titles: bool = True                   # name recent services through YouTube's public oEmbed
    calendar_ics: str = ""                      # the parish calendar's public iCal address
    calendar_exclude: list[str] = field(default_factory=list)
    # The Calendar shows this month, the 2 before it and the 24 after it, whole (Fr. Hans, 2026-12-15). Set here, not
    # in site.toml, so an older months_ahead in the production settings doesn't override it.
    calendar_months: int = 24
    calendar_months_back: int = 2
    timezone: str = "America/New_York"
    time_format: str = "12h"                    # "12h" (9:30 am) or "24h" (09:30)
    noindex: bool = True                        # a beta: keep search engines away
    newsletter_months: int = 12                 # older issues stay in stpeter-content but leave the website
    bulletin_months: int = 12                   # the same for past bulletins (decision 0064)
    publish_host: str = ""
    publish_port: int = 22
    publish_user: str = ""
    publish_dir: str = ""
    publish_key: Path = WORK / "secrets" / "ssh" / "site_ed25519"
    publish_known_hosts: Path = WORK / "secrets" / "ssh" / "known_hosts"
    publish_production: bool = False            # the live site: publishing needs --production and the domain typed
    podcast_data: str = ""                      # where the podcast's files now live: their old addresses move there
    podcast_path: str = "/podcasts"             # where the podcast pages are on this site (and the old files were)
    parish: Path | None = None                  # the parish's content repository (decision 0051); else data/content/

    @property
    def root(self) -> str:
        """The path every link starts with: "" at a domain's top, "/stpeter-beta" in a folder."""
        return urlsplit(self.url).path.rstrip("/")

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)

    @property
    def media(self) -> Path:
        """Pictures and files that newsletters and pages use."""
        return self.parish / "media" if self.parish else self.data / "media"

    @property
    def cache(self) -> Path:
        return self.data / "cache"

    @property
    def site(self) -> Path:
        return self.out / "site"


def load(path: Path | None = None) -> Config:
    path = path or Path(os.environ.get("SITE_CONFIG") or WORK / "data" / "site.toml")
    raw = tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    site, sources, cal, pub = (raw.get(k, {}) for k in ("site", "sources", "calendar", "publish"))
    base = path.parent                           # the data folder; a relative path in site.toml starts here

    def folder(value: str | None, default: Path) -> Path:
        return (base / value).resolve() if value else default

    return Config(
        url=(site.get("url") or "http://127.0.0.1:18790").rstrip("/"),
        content=folder(site.get("content"), WORK / "content"),
        data=base,
        parish=folder(site.get("parish_content"), None),
        out=folder(site.get("out"), WORK / "out"),
        feeds=list(sources.get("feeds") or []),
        live_status=sources.get("live_status", ""),
        live_channel=sources.get("live_channel", ""),
        video_titles=bool(sources.get("video_titles", True)),
        calendar_ics=cal.get("ics", ""),
        calendar_exclude=list(cal.get("exclude") or []),
        timezone=site.get("timezone", "America/New_York"),
        time_format=site.get("time_format", "12h"),
        noindex=bool(site.get("noindex", True)),
        newsletter_months=int(site.get("newsletter_months", 12)),
        bulletin_months=int(site.get("bulletin_months", 12)),
        publish_host=pub.get("host", ""),
        publish_port=int(pub.get("port", 22)),
        publish_user=pub.get("user", ""),
        publish_dir=(pub.get("dir") or "").rstrip("/"),
        publish_key=folder(pub.get("key"), Config.publish_key),
        publish_known_hosts=folder(pub.get("known_hosts"), Config.publish_known_hosts),
        publish_production=bool(pub.get("production", False)),
        podcast_data=(sources.get("podcast_data") or "").rstrip("/"),
        podcast_path="/" + (sources.get("podcast_path") or "/podcasts").strip("/"),
    )
