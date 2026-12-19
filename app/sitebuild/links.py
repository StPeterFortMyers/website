"""Addresses on the site.

The parish's words name pages by what they are, not where they live: "@home", "@calendar", "@newsletter",
"@podcasts", "@live", "@give", "@contact", "@prayers", "@show:<slug>", "@page:<slug>" (with an optional "#part"), "#part" of the home page, or a
full address. Text may use **bold** and [label](link); everything else in it is escaped.
"""
from __future__ import annotations

import html
import re
from typing import Callable

from markupsafe import Markup

from .store import MEDIA

_INLINE = re.compile(r"\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)\s]+)\)")
_FIXED = {"": "/", "@home": "/", "@calendar": "/calendar/", "@newsletter": "/newsletter/", "@podcasts": "/podcasts/",
          "@live": "/podcasts/live/", "@give": "/give/", "@contact": "/contact/",
          "@prayers": "/prayers/"}
_OUTSIDE = ("https://", "http://", "tel:", "sms:", "mailto:")


class Links:
    def __init__(self, root: str, has_page: Callable[[str], bool]):
        self.root = root                         # "" or "/stpeter-beta"
        self.has_page = has_page                 # is this slug a page or newsletter issue on the site?

    def url(self, target: str | None) -> str:
        t = (target or "").strip()
        if t in _FIXED:
            return self.root + _FIXED[t]
        if t.startswith("@show:"):
            return f"{self.root}/podcasts/{t[6:]}/"
        if t.startswith("@page:"):
            slug, _, part = t[6:].partition("#")
            return f"{self.root}/{slug}/" + (f"#{part}" if part else "")
        if t.startswith("#"):
            return f"{self.root}/{t}"
        return t if t.startswith(_OUTSIDE) else "#"

    def exists(self, target: str | None) -> bool:
        """False only for a link to a page the site doesn't have: a @page:, or @give, @contact and @prayers before
        the parish has filled them in."""
        t = target or ""
        if t in ("@give", "@contact", "@prayers"):
            return self.has_page(t[1:])
        return not t.startswith("@page:") or self.has_page(t[6:].partition("#")[0])

    def inline(self, text: str | None) -> Markup:
        def markup(m: re.Match) -> str:
            if m.group(1) is not None:
                return f"<strong>{html.escape(m.group(1))}</strong>"
            return f'<a href="{html.escape(self.url(m.group(3)))}">{html.escape(m.group(2))}</a>'

        out, at = [], 0
        text = text or ""
        for m in _INLINE.finditer(text):
            out += [html.escape(text[at:m.start()]), markup(m)]
            at = m.end()
        return Markup("".join(out) + html.escape(text[at:]))

    def media(self, text: str | None) -> str:
        """Uploaded pictures are stored as /__media__/…; on the site they live under <root>/media/."""
        return (text or "").replace(MEDIA, f"{self.root}/media/")

    def local(self, url: str) -> str:
        """A link or picture inside stored text: one that starts with / is on this site, wherever the site lives."""
        return self.root + url if url.startswith("/") and not url.startswith(("//", MEDIA)) else url
