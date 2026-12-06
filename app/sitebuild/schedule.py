"""The parish calendar's public iCal feed (the calendar is the source of truth for services): the coming days'
services and events, and each day's commemorations (its all-day events)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from dateutil.rrule import rrulestr

from . import dates


@dataclass(frozen=True)
class Event:
    start: datetime                             # in the parish's time zone
    all_day: bool
    title: str
    location: str = ""


@dataclass(frozen=True)
class Service:
    time: str
    title: str
    location: str = ""
    start: datetime | None = None             # when it begins, in the parish's time zone


@dataclass
class Day:
    date: date
    feasts: list[str] = field(default_factory=list)
    services: list[Service] = field(default_factory=list)


def events(ics: str, start: datetime, days: int, tz: ZoneInfo) -> list[Event]:
    """What happens between start and start + days, in order. Repeats are followed, with their skipped and changed
    days; cancelled events are left out; one event whose rule can't be followed is skipped, not fatal."""
    end = start + timedelta(days=days)
    first_day, last_day = start.astimezone(tz).date(), end.astimezone(tz).date()
    masters, changed = _read(ics, tz)
    out: list[Event] = []

    def add(ev: dict, at: datetime) -> None:
        local = at.astimezone(tz)
        inside = first_day <= local.date() < last_day if ev["all_day"] else start <= at < end
        if inside and ev.get("status") != "CANCELLED":
            out.append(Event(local, ev["all_day"], ev.get("title", ""), ev.get("location", "")))

    for ev in masters:
        if "rrule" not in ev:
            add(ev, ev["start"])
            continue
        try:
            rule = rrulestr("RRULE:" + _until_in_utc(ev["rrule"], ev["start"]), dtstart=ev["start"])
        except (ValueError, TypeError):
            continue
        skipped = {x.astimezone(timezone.utc) for x in ev["exdates"]}
        for at in rule.between(start - timedelta(days=1), end, inc=True):
            utc = at.astimezone(timezone.utc)
            if utc not in skipped and (ev.get("uid"), utc) not in changed:
                add(ev, at)
    for ev in changed.values():                 # one occurrence moved or renamed: the changed copy stands in
        add(ev, ev["start"])
    out.sort(key=lambda e: (e.start.date(), not e.all_day, e.start))
    return out


def by_day(items: list[Event], time_format: str = "12h", exclude: list[str] | None = None) -> list[Day]:
    """The events grouped into days, without those whose title matches one of the exclude patterns."""
    patterns = [re.compile(p, re.I) for p in exclude or []]
    days: dict[date, Day] = {}
    for ev in items:
        if any(p.search(ev.title) for p in patterns):
            continue
        day = days.setdefault(ev.start.date(), Day(ev.start.date()))
        if ev.all_day:
            day.feasts.append(_soften(ev.title))
        else:
            day.services.append(Service(dates.clock(ev.start, time_format), _soften(ev.title), ev.location, ev.start))
    return [days[d] for d in sorted(days)]


def _read(ics: str, tz: ZoneInfo) -> tuple[list[dict], dict[tuple, dict]]:
    """(events, changed occurrences keyed by (uid, original start in UTC))."""
    masters: list[dict] = []
    changed: dict[tuple, dict] = {}
    ev: dict | None = None
    for line in _unfold(ics):
        if line == "BEGIN:VEVENT":
            ev = {"exdates": [], "all_day": False}
        elif line == "END:VEVENT":
            if ev and "start" in ev:
                if "original" in ev:
                    changed[(ev.get("uid"), ev["original"].astimezone(timezone.utc))] = ev
                else:
                    masters.append(ev)
            ev = None
        elif ev is not None:
            head, _, value = line.partition(":")
            name, *params = head.split(";")
            params = {k.upper(): v for k, _, v in (p.partition("=") for p in params)}
            try:
                match name.upper():
                    case "DTSTART":
                        ev["start"], ev["all_day"] = _when(value, params, tz)
                    case "RECURRENCE-ID":
                        ev["original"] = _when(value, params, tz)[0]
                    case "EXDATE":
                        ev["exdates"] += [_when(v, params, tz)[0] for v in value.split(",")]
                    case "SUMMARY":
                        ev["title"] = _unescape(value)
                    case "LOCATION":
                        ev["location"] = _unescape(value)
                    case "UID":
                        ev["uid"] = value
                    case "RRULE":
                        ev["rrule"] = value
                    case "STATUS":
                        ev["status"] = value.upper()
            except (ValueError, KeyError):       # a date or time zone that can't be read: leave that line out
                continue
    return masters, changed


def _unfold(text: str) -> list[str]:
    """iCal wraps long lines; a line starting with a space continues the one before."""
    lines: list[str] = []
    for raw in text.replace("\r\n", "\n").split("\n"):
        if raw[:1] in (" ", "\t") and lines:
            lines[-1] += raw[1:]
        elif raw:
            lines.append(raw)
    return lines


def _unescape(value: str) -> str:
    return re.sub(r"\\([\\,;nN])", lambda m: "\n" if m.group(1) in "nN" else m.group(1), value).strip()


def _when(value: str, params: dict, tz: ZoneInfo) -> tuple[datetime, bool]:
    """(an aware datetime, whether it is a whole day)."""
    if params.get("VALUE") == "DATE" or re.fullmatch(r"\d{8}", value):
        return datetime.strptime(value[:8], "%Y%m%d").replace(tzinfo=tz), True
    if value.endswith("Z"):
        return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc), False
    zone = ZoneInfo(params["TZID"]) if params.get("TZID") else tz
    return datetime.strptime(value, "%Y%m%dT%H%M%S").replace(tzinfo=zone), False


def _until_in_utc(rule: str, start: datetime) -> str:
    """The standard wants UNTIL in UTC when the event has a time zone, but calendars also write a plain date
    (UNTIL=20261231) or a local time. Turn either into UTC so the rule can be followed."""
    def fix(m: re.Match) -> str:
        value = m.group(1)
        if value.endswith("Z"):
            return m.group(0)
        if len(value) == 8:
            local = datetime.strptime(value, "%Y%m%d").replace(hour=23, minute=59, second=59, tzinfo=start.tzinfo)
        else:
            local = datetime.strptime(value, "%Y%m%dT%H%M%S").replace(tzinfo=start.tzinfo)
        return f"UNTIL={local.astimezone(timezone.utc):%Y%m%dT%H%M%SZ}"
    return re.sub(r"UNTIL=([0-9TZ]+)", fix, rule)


_SMALL = {"of", "the", "and", "in", "at", "to", "a", "an", "for", "on", "by", "with", "from"}
_KEPT = {"II", "III", "IV", "VI", "AMEN", "USA", "FL"}


def _soften(title: str) -> str:
    """Calendar titles are often in capitals ("ST. NICHOLAS THE WONDERWORKER"): soften shouting words for the web."""
    out = []
    for i, word in enumerate(title.split()):
        letters = re.sub(r"[^A-Za-z']", "", word)
        if len(letters) >= 2 and letters.isupper() and letters not in _KEPT:
            word = word.lower()
            if not (i and letters.lower() in _SMALL):
                word = re.sub(r"[a-z]", lambda m: m.group(0).upper(), word, count=1)
        out.append(word)
    return " ".join(out)
