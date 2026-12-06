"""HTML that came from elsewhere (the editor, podcast show notes), cleaned down to a safe set of tags.

The cleaning is done by nh3 (the ammonia sanitizer): scripts, styles, forms, frames, event handlers and javascript:
links are removed, and of inline styles only text-align survives, so the site's own look applies.
"""
from __future__ import annotations

import html as _html
import re
from typing import Callable

import nh3

TAGS = {"p", "br", "h2", "h3", "h4", "h5", "ul", "ol", "li", "strong", "b", "em", "i", "u", "s", "a", "img",
        "blockquote", "figure", "figcaption", "hr", "table", "thead", "tbody", "tr", "th", "td", "div", "span",
        "sup", "sub"}
DROPPED_WITH_CONTENT = {"script", "style", "iframe", "object", "embed", "form", "button", "select", "textarea",
                        "noscript", "svg", "math", "video", "audio", "canvas", "template", "title"}
ATTRIBUTES = {"*": {"style"}, "a": {"href", "title"}, "img": {"src", "alt", "width", "height"},
              "td": {"colspan", "rowspan"}, "th": {"colspan", "rowspan"}}
SCHEMES = {"https", "http", "mailto", "tel", "sms"}

# blocks with nothing in them, left behind by editors and pasted text
_EMPTY = re.compile(r"<(div|p)[^>]*>(?:\s|&nbsp;|\xa0|<br>)*</\1>")


def html(src: str | None, rewrite: Callable[[str], str] | None = None) -> str:
    """rewrite(url) -> url changes where links and pictures point."""
    out = nh3.clean(
        src or "", tags=TAGS, clean_content_tags=DROPPED_WITH_CONTENT, attributes=ATTRIBUTES,
        allowed_classes={tag: {"center"} for tag in TAGS}, filter_style_properties={"text-align"},
        url_schemes=SCHEMES, link_rel="noopener", set_tag_attribute_values={"img": {"loading": "lazy"}},
        attribute_filter=(lambda tag, attr, value: rewrite(value) if attr in ("href", "src") else value)
        if rewrite else None)
    return _EMPTY.sub("", out).strip()


def text(src: str | None, limit: int = 0) -> str:
    """The words alone, on one line; cut at a word with an ellipsis when longer than limit."""
    words = _html.unescape(nh3.clean(str(src or "").replace("<", " <"), tags=set()))
    line = " ".join(words.split())
    if limit and len(line) > limit:
        line = line[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return line
