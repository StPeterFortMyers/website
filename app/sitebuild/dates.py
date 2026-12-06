"""Dates and times as the website shows them, written out by hand: strftime's "%-d" (a day without its leading
zero) exists on Linux but not on Windows, and the site must build the same on any computer."""
from __future__ import annotations

from datetime import date, datetime, time


def clock(t: datetime | time, style: str = "12h") -> str:
    """9:30 am, or 09:30 when the site is set to "24h"."""
    if style == "24h":
        return f"{t.hour:02d}:{t.minute:02d}"
    return f"{t.hour % 12 or 12}:{t.minute:02d} {'am' if t.hour < 12 else 'pm'}"


def long(d: date) -> str:
    """December 6, 2026"""
    return f"{d:%B} {d.day}, {d.year}"


def short(d: date) -> str:
    """Dec 6, 2026"""
    return f"{d:%b} {d.day}, {d.year}"


def day(d: date) -> str:
    """Sun Dec 6"""
    return f"{d:%a %b} {d.day}"


def parse(value: str | None) -> date | None:
    """The date at the start of "2026-12-06" or "2026-12-06T13:15:01"; None when there isn't one."""
    try:
        return date.fromisoformat((value or "")[:10])
    except ValueError:
        return None
