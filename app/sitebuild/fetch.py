"""Read the public sources over HTTPS, with a small cache.

Each address is kept in data/cache/ with the time it was fetched. A copy younger than its max age is used as is; an
older one is fetched again. A failed fetch is tried once more after a moment. If the source still can't be reached,
the last good copy is used and the problem is noted. Where there is no copy (GitHub's runs start with an empty
cache), the address is listed in `missing`, and publishing the live site refuses a build whose calendar, live status
or feeds are missing (publish.check_sources), so a source that is down never blanks the website.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from . import __version__

USER_AGENT = f"SemantronSite/{__version__} (+https://semantron.app)"
MAX_BYTES = 64 * 1024 * 1024


class Fetcher:
    def __init__(self, cache: Path, timeout: float = 20):
        self.cache = cache
        self.timeout = timeout
        self.problems: list[str] = []            # what couldn't be read, for the build report
        self.missing: list[str] = []             # addresses that gave nothing usable, not even an older copy
        self.came_back: dict[str, tuple[int, str, bytes]] = {}   # url → status, content type, first bytes
        self.tries, self.retry_after, self.wait = 2, 3.0, time.sleep

    def get(self, url: str, max_age: float) -> bytes | None:
        """The body of url, from the cache when fresh enough. None if it was never fetched and can't be now."""
        if not url:
            return None
        parts = urlsplit(url)
        if parts.scheme == "file":               # tests and local copies
            path = Path(urllib.request.url2pathname(parts.path))
            if path.is_file():
                return path.read_bytes()
            self.missing.append(url)
            return self._problem(url, "no such file")
        if parts.scheme not in ("https", "http"):
            return self._problem(url, "not a web address")
        key = hashlib.sha256(url.encode()).hexdigest()[:24]
        body_file, meta_file = self.cache / f"{key}.body", self.cache / f"{key}.json"
        try:
            fetched = json.loads(meta_file.read_text())["at"] if body_file.is_file() else 0
        except (OSError, ValueError, KeyError):
            fetched = 0
        if time.time() - fetched < max_age:
            return body_file.read_bytes()
        for attempt in range(self.tries):
            try:
                request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(request, timeout=self.timeout) as response:  # noqa: S310 - scheme checked
                    body = response.read(MAX_BYTES + 1)
                    self.came_back[url] = (response.status, response.headers.get("Content-Type", ""), body[:4096])
                if len(body) > MAX_BYTES:
                    raise ValueError("larger than 64 MB")
                break
            except (urllib.error.URLError, OSError, ValueError) as exc:
                if attempt + 1 < self.tries:         # a moment's hiccup at the source: try once more
                    self.wait(self.retry_after)
                    continue
                self._problem(url, exc)
                if body_file.is_file():
                    return body_file.read_bytes()
                self.missing.append(url)
                return None
        self.cache.mkdir(parents=True, exist_ok=True)
        tmp = body_file.with_suffix(".tmp")
        tmp.write_bytes(body)
        tmp.replace(body_file)
        meta_file.write_text(json.dumps({"url": url, "at": time.time(), "bytes": len(body)}))
        return body

    def text(self, url: str, max_age: float) -> str | None:
        body = self.get(url, max_age)
        return None if body is None else body.decode("utf-8", "replace")

    def json(self, url: str, max_age: float):
        body = self.get(url, max_age)
        if body is None:
            return None
        try:
            return json.loads(body)
        except ValueError:
            self.missing.append(url)
            return self._problem(url, "not JSON")

    def problem(self, url: str, what) -> None:
        """Notes that url couldn't be used, saying what came back when it wasn't what was asked for."""
        self.problems.append(f"{url}: {what}{self.what_came_back(url)}")

    _problem = problem

    def what_came_back(self, url: str) -> str:
        """", but a web page came back (…)" when a feed or JSON address answered with HTML, such as a block or
        challenge page in front of the source; otherwise nothing."""
        status, kind, head = self.came_back.get(url, (0, "", b""))
        text = head.decode("utf-8", "replace").lstrip().lower()
        if "html" not in kind.lower() and not text.startswith(("<!doctype html", "<html")):
            return ""
        title = re.search(r"<title[^>]*>(.*?)</title>", head.decode("utf-8", "replace"), re.S | re.I)
        said = f"status {status}" + (f", titled “{' '.join(html.unescape(title.group(1)).split())[:80]}”" if title else "")
        return f"; a web page came back instead ({said}): something in front of the source may be blocking the build"
