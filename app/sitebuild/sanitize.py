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


# ---------------------------------------------------------------- the newsletter as the email draws it (0060)
# The Church Studio sends each issue's email drawing (parts.email_html). It keeps the email's own look: tables, the
# email's colours, borders and spacing (inline styles, filtered to these properties). Scripts, forms, frames and
# event handlers go as everywhere; its classes are renamed em-* so the site's own .wrap, .btn, .prose… can't touch it.

EMAIL_TAGS = TAGS | {"h1", "h6", "small", "center"}
_LAYOUT = {"style", "align", "class", "role", "title"}
EMAIL_ATTRIBUTES = {t: set(_LAYOUT) for t in EMAIL_TAGS}
EMAIL_ATTRIBUTES["a"] |= {"href"}
EMAIL_ATTRIBUTES["img"] |= {"src", "alt", "width", "height"}
for _t in ("table", "td", "th", "tr", "tbody"):
    EMAIL_ATTRIBUTES[_t] |= {"width", "height", "valign", "bgcolor", "cellpadding", "cellspacing", "border",
                             "colspan", "rowspan"}
EMAIL_STYLES = {"color", "background", "background-color", "background-image", "font", "font-family", "font-size", "font-style",
                "font-weight", "text-align", "text-decoration", "text-transform", "letter-spacing", "line-height",
                "vertical-align", "white-space", "display", "width", "max-width", "min-width", "height", "max-height",
                "margin", "margin-top", "margin-right", "margin-bottom", "margin-left", "padding", "padding-top",
                "padding-right", "padding-bottom", "padding-left", "border", "border-top", "border-right",
                "border-bottom", "border-left", "border-color", "border-style", "border-width", "border-radius",
                "border-collapse", "border-spacing", "list-style", "list-style-type", "box-sizing", "overflow"}
_LOADS = re.compile(r"url\(|expression\(|javascript:|@import", re.I)


def email(src: str | None, rewrite: Callable[[str], str] | None = None) -> str:
    """The Studio's email drawing of an issue, cleaned but keeping its look."""
    def attr(tag: str, name: str, value: str) -> str | None:
        if name in ("href", "src"):
            return rewrite(value) if rewrite else value
        if name == "class":
            return " ".join("em-" + re.sub(r"[^a-z0-9-]", "", c.lower()) for c in value.split()) or None
        if name == "style" and _LOADS.search(value):
            return None
        return value
    out = nh3.clean(
        src or "", tags=EMAIL_TAGS, clean_content_tags=DROPPED_WITH_CONTENT, attributes=EMAIL_ATTRIBUTES,
        filter_style_properties=EMAIL_STYLES, url_schemes=SCHEMES, link_rel="noopener", attribute_filter=attr,
        set_tag_attribute_values={"img": {"loading": "lazy"}})
    return out.strip()


def text(src: str | None, limit: int = 0) -> str:
    """The words alone, on one line; cut at a word with an ellipsis when longer than limit."""
    words = _html.unescape(nh3.clean(str(src or "").replace("<", " <"), tags=set()))
    line = " ".join(words.split())
    if limit and len(line) > limit:
        line = line[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return line
