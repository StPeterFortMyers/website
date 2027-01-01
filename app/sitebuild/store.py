"""The parish's own content, kept as files in stpeter-content (decision 0051; data/content/ before it):

    newsletters/<slug>.json   an issue: title, date, status and its parts (or, for an issue kept as one piece, html)
    announcements/<id>.json   an announcement, shown in issues (and on the home page) between two dates
    pages/<slug>.json         a parish page (Our Story, Worship, …)
    settings.json             the home page basics that change now and then (Sunday times, notes, pictures)

Every write goes to a temporary file first and is then renamed, so a reader never sees half a file.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import time
from datetime import date
from pathlib import Path

KINDS = ("newsletters", "announcements", "pages")
MEDIA = "/__media__/"                           # how an uploaded picture is written inside stored text
_KEY = re.compile(r"[a-z0-9][a-z0-9-]{0,80}")
_SORT = {"newsletters": "date", "announcements": "show_from", "pages": "title"}


def write_json(path: Path, obj: object, private: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    if private:
        tmp.chmod(0o600)
    os.replace(tmp, path)


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


class Store:
    def __init__(self, data: Path, parish: Path | None = None):
        """parish: the parish's content repository (decision 0051), laid out like data/content/ with media/ inside."""
        self.data = data
        self.unreadable: dict[Path, str] = {}    # files that are there but can't be read, and why
        self.root = parish or data / "content"
        self.media = parish / "media" if parish else data / "media"

    def _file(self, kind: str, key: str) -> Path | None:
        """Where an item lives; None for a key that isn't small letters, numbers and dashes."""
        if kind not in KINDS:
            raise ValueError(f"unknown kind: {kind}")
        return self.root / kind / f"{key}.json" if _KEY.fullmatch(key or "") else None

    def _read(self, path: Path) -> dict | None:
        """One file's item. A file that can't be read is noted in `unreadable`: it would otherwise leave the website
        without a word (publishing the live site refuses: publish.check_content)."""
        try:
            found = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            at = f"line {exc.lineno}, column {exc.colno}: {exc.msg}" if isinstance(exc, json.JSONDecodeError) \
                else type(exc).__name__
            self.unreadable[path] = at
            return None
        if not isinstance(found, dict):
            self.unreadable[path] = "not an item in { }"
            return None
        return found

    def all(self, kind: str) -> list[dict]:
        """Every item: newsletters and announcements newest first, pages by title."""
        if kind not in KINDS:
            raise ValueError(f"unknown kind: {kind}")
        items = [i for i in map(self._read, (self.root / kind).glob("*.json")) if i is not None]
        items.sort(key=lambda i: (i.get(_SORT[kind]) or "", i.get("title") or ""), reverse=kind != "pages")
        return items

    def get(self, kind: str, key: str) -> dict | None:
        path = self._file(kind, key)
        return read_json(path) if path else None

    def put(self, kind: str, item: dict) -> dict:
        path = self._file(kind, item.get("id" if kind == "announcements" else "slug") or "")
        if path is None:
            raise ValueError("That address can only use small letters, numbers and dashes.")
        item["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        write_json(path, item)
        return item

    def delete(self, kind: str, key: str) -> None:
        """Moves the item to data/content/.trash/ rather than deleting it: it can be brought back."""
        path = self._file(kind, key)
        if path and path.is_file():
            trash = self.root / ".trash" / kind
            trash.mkdir(parents=True, exist_ok=True)
            shutil.move(path, trash / f"{key}-{int(time.time())}.json")

    # ------------------------------------------------------------ settings (home page basics)
    def settings(self) -> dict:
        path = self.root / "settings.json"
        return (self._read(path) if path.is_file() else None) or {}

    def save_settings(self, settings: dict) -> None:
        write_json(self.root / "settings.json", settings)

    # ------------------------------------------------------------ announcements
    @staticmethod
    def is_current(announcement: dict, on: date) -> bool:
        start, end, day = announcement.get("show_from") or "", announcement.get("show_until") or "", on.isoformat()
        return (not start or start <= day) and (not end or day <= end)

    def current_announcements(self, on: date, home_only: bool = False) -> list[dict]:
        found = [a for a in self.all("announcements") if self.is_current(a, on) and (a.get("on_home") or not home_only)]
        found.sort(key=lambda a: (a.get("order", 50), a.get("title", "")))
        return found

    # ------------------------------------------------------------ newsletters
    def new_issue(self, name: str, on: date, services_html: str = "") -> dict:
        """A draft that starts with the week's services and the announcements that are current."""
        base = f"{slugify(name)}-{on:%B}-{on.day}-{on.year}".lower()
        slug, n = base, 2
        while self.get("newsletters", slug):
            slug, n = f"{base}-{n}", n + 1
        return self.put("newsletters", {
            "slug": slug, "title": f"{name} {on:%B} {on.day}, {on.year}", "date": on.isoformat(), "status": "draft",
            "kind": "issue",
            "parts": {"feast_heading": "", "feast_image": "", "feast_html": "", "services_html": services_html,
                      "announcements": [a["id"] for a in self.current_announcements(on)],
                      "readings_html": "", "extra_html": ""}})

    def freeze(self, issue: dict) -> None:
        """On publishing, keep the announcements as they read that day, so later edits don't rewrite old issues."""
        parts = issue.setdefault("parts", {})
        found = (self.get("announcements", key) for key in parts.get("announcements") or [])
        parts["frozen"] = [{k: a.get(k, "") for k in ("id", "title", "html", "image")} for a in found if a]
