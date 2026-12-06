"""Read the public sources over HTTPS, with a small cache.

Each address is kept in data/cache/ with the time it was fetched. A copy younger than its max age is used as is; an
older one is fetched again. If the source can't be reached, the last good copy is used and the problem is noted, so
a hiccup at a source never empties the website.
"""
from __future__ import annotations

import hashlib
import json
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

    def get(self, url: str, max_age: float) -> bytes | None:
        """The body of url, from the cache when fresh enough. None if it was never fetched and can't be now."""
        if not url:
            return None
        parts = urlsplit(url)
        if parts.scheme == "file":               # tests and local copies
            path = Path(urllib.request.url2pathname(parts.path))
            return path.read_bytes() if path.is_file() else self._problem(url, "no such file")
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
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=self.timeout) as response:  # noqa: S310 - scheme checked above
                body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError("larger than 64 MB")
        except (urllib.error.URLError, OSError, ValueError) as exc:
            self._problem(url, exc)
            return body_file.read_bytes() if body_file.is_file() else None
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
            return self._problem(url, "not JSON")

    def _problem(self, url: str, what) -> None:
        self.problems.append(f"{url}: {what}")
