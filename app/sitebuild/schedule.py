"""The parish calendar's public iCal feed (the calendar is the source of truth for services): the coming days'
services and events, each day's commemorations (its all-day events), and events that run over several days."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from dateutil.rrule import rrulestr

from . import dates


def reach(today: date, months_ahead: int) -> int:
    """How many days the Calendar covers from today: to the end of the month that is `months_ahead` after this one,
    so every month it shows is whole (Fr. Hans, 2026-12-12: this month and three more)."""
    y, m = divmod(today.month - 1 + months_ahead + 1, 12)
    first_after = date(today.year + y, m + 1, 1)            # the first day past the last month shown
    return (first_after - today).days


def whole(ics: str) -> bool:
    """Is this a calendar from its first line to its last? (The clock asks the same: tools/cloudflare-rebuild/worker.js.)"""
    text = ics.lstrip("\ufeff").strip()
    return text.startswith("BEGIN:VCALENDAR") and text.endswith("END:VCALENDAR")


@dataclass(frozen=True)
class Event:
    start: datetime                             # in the parish's time zone
    all_day: bool
    title: str
    location: str = ""
    end: datetime | None = None                 # when it ends (for a whole-day event, the day after its last)

    @property
    def first(self) -> date:
        return self.start.date()

    @property
    def last(self) -> date:
        """The last day it is on. A whole-day event ends the day before its end; one with a time is on every day it
        touches only when it lasts a day or more, as Google Calendar shows it (a service ending after midnight stays on
        its own day)."""
        if self.end is None or self.end <= self.start:
            return self.first
        if self.all_day:
            return max(self.first, self.end.date() - timedelta(days=1))
        if self.end - self.start < timedelta(days=1):
            return self.first
        return (self.end - timedelta(microseconds=1)).date()


@dataclass(frozen=True)
class Service:
    time: str
    title: str
    location: str = ""
    start: datetime | None = None             # when it begins, in the parish's time zone


@dataclass(frozen=True)
class Span:
    """An event over several days (a retreat, a camp, a fast): shown on each of its days."""
    title: str
    first: date
    last: date
    all_day: bool
    starts: str = ""                            # its start time, for one with a time
    ends: str = ""                              # its end time, for one with a time
    location: str = ""

    def time(self, on: date) -> str:
        """The time shown beside it on a day: its start time on its first day; nothing after."""
        return self.starts if on == self.first and not self.all_day else ""

    def note(self, on: date) -> str:
        """through Sun Dec 20 · continues through Sun Dec 20 · until 1:00 pm · last day"""
        if on == self.last:
            return f"until {self.ends}" if self.ends else "last day"
        return ("through " if on == self.first else "continues through ") + dates.day(self.last)


@dataclass
class Day:
    date: date
    feasts: list[str] = field(default_factory=list)
    services: list[Service] = field(default_factory=list)
    spans: list[Span] = field(default_factory=list)


def events(ics: str, start: datetime, days: int, tz: ZoneInfo) -> list[Event]:
    """What happens between start and start + days, in order, with what began earlier and still runs. Repeats are
    followed, with their skipped and changed days; cancelled events are left out; one event whose rule can't be
    followed is skipped, not fatal."""
    end = start + timedelta(days=days)
    first_day, last_day = start.astimezone(tz).date(), end.astimezone(tz).date()
    masters, changed = _read(ics, tz)
    out: list[Event] = []

    def add(ev: dict, at: datetime) -> None:
        local = at.astimezone(tz)
        until = ev.get("end")
        if until is not None:
            until = (at + (until - ev["start"])).astimezone(tz)      # the same length for every repeat
        item = Event(local, ev["all_day"], ev.get("title", ""), ev.get("location", ""), until)
        if item.last > item.first:                                   # over several days: on the calendar if any is
            inside = item.first < last_day and item.last >= first_day
        else:
            inside = first_day <= local.date() < last_day if ev["all_day"] else start <= at < end
        if inside and ev.get("status") != "CANCELLED":
            out.append(item)

    for ev in masters:
        if "rrule" not in ev:
            add(ev, ev["start"])
            continue
        try:
            rule = rrulestr("RRULE:" + _until_in_utc(ev["rrule"], ev["start"]), dtstart=ev["start"])
        except (ValueError, TypeError):
            continue
        skipped = {x.astimezone(timezone.utc) for x in ev["exdates"]}
        length = ev["end"] - ev["start"] if ev.get("end") else timedelta(0)
        for at in rule.between(start - max(length, timedelta(0)) - timedelta(days=1), end, inc=True):
            utc = at.astimezone(timezone.utc)
            if utc not in skipped and (ev.get("uid"), utc) not in changed:
                add(ev, at)
    for ev in changed.values():                 # one occurrence moved or renamed: the changed copy stands in
        add(ev, ev["start"])
    # Google hands out events that start together in a different order each time. Settled by name here, or every build
    # would differ from the live site and be copied to the web host with nothing new in it (2026-12-27).
    out.sort(key=lambda e: (e.start.date(), not e.all_day, e.start, e.title, e.location, e.last))
    return out


def by_day(items: list[Event], time_format: str = "12h", exclude: list[str] | None = None,
           within: tuple[date, date] | None = None) -> list[Day]:
    """The events grouped into days, without those whose title matches one of the exclude patterns. An event over
    several days is on each of them (only those within the first and last day given, when they are)."""
    patterns = [re.compile(p, re.I) for p in exclude or []]
    days: dict[date, Day] = {}
    for ev in items:
        if any(p.search(ev.title) for p in patterns):
            continue
        if ev.last > ev.first:
            span = Span(_soften(ev.title), ev.first, ev.last, ev.all_day,
                        "" if ev.all_day else dates.clock(ev.start, time_format),
                        "" if ev.all_day or ev.end is None else dates.clock(ev.end, time_format), ev.location)
            on, stop = ev.first, ev.last
            if within:
                on, stop = max(on, within[0]), min(stop, within[1])
            while on <= stop:
                days.setdefault(on, Day(on)).spans.append(span)
                on += timedelta(days=1)
            continue
        day = days.setdefault(ev.start.date(), Day(ev.start.date()))
        if ev.all_day:
            day.feasts.append(_soften(ev.title))
        else:
            day.services.append(Service(dates.clock(ev.start, time_format), _soften(ev.title), ev.location, ev.start))
    for day in days.values():
        day.spans.sort(key=lambda s: (s.first, s.title))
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
                if "end" not in ev and ev.get("duration"):
                    ev["end"] = ev["start"] + ev["duration"]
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
                    case "DTEND":
                        ev["end"] = _when(value, params, tz)[0]
                    case "DURATION":
                        ev["duration"] = _duration(value)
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


def _duration(value: str) -> timedelta | None:
    """P3D, PT1H30M, P1W: the standard's way to give an event's length instead of its end."""
    m = re.fullmatch(r"\+?P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", value.strip())
    if not m:
        return None
    w, d, h, mi, s = (int(x or 0) for x in m.groups())
    return timedelta(weeks=w, days=d, hours=h, minutes=mi, seconds=s)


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
