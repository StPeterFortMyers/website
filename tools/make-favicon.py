#!/usr/bin/env python3
"""Make the website's favicon: a white Orthodox cross on the site's blue (Fr. Hans, 2026-12-08).

The cross has three bars: the title board above, the arms, and the footrest below, which rises to the viewer's left.
One drawing (the shapes below, on a 64-unit square) gives every file, so they always match:

    content/stpeter/assets/favicon.svg           modern browsers, sharp at any size
    content/stpeter/assets/favicon-48.png        browsers that don't take SVG icons
    content/stpeter/assets/apple-touch-icon.png  phones' home screens (180 px)
    content/stpeter/assets/favicon.ico           the classic /favicon.ico (16, 32, 48 px), copied to the site's root

Run it again after changing a shape or a color:  python tools/make-favicon.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "content" / "stpeter" / "assets"
TOP, BOTTOM = "#2a62bd", "#102a56"          # the site's --blue-bright and --blue-deep (site.css)
WHITE = "#ffffff"
RADIUS = 14                                 # the rounded square's corners, of 64
# The cross, as polygons on a 64 x 64 square (x right, y down).
CROSS = [
    [(28.5, 6), (35.5, 6), (35.5, 58), (28.5, 58)],          # the upright
    [(22, 12.5), (42, 12.5), (42, 18), (22, 18)],             # the title board
    [(12, 22.5), (52, 22.5), (52, 29), (12, 29)],             # the arms
    [(19, 39.5), (45, 46.5), (45, 52), (19, 45)],             # the footrest: higher at the viewer's left
]


def svg() -> str:
    shapes = "".join(f'<polygon points="{" ".join(f"{x:g},{y:g}" for x, y in p)}"/>' for p in CROSS)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
            f'<defs><linearGradient id="b" x1="0" y1="0" x2="0" y2="1">'
            f'<stop offset="0" stop-color="{TOP}"/><stop offset="1" stop-color="{BOTTOM}"/></linearGradient></defs>'
            f'<rect width="64" height="64" rx="{RADIUS}" fill="url(#b)"/>'
            f'<g fill="{WHITE}">{shapes}</g></svg>\n')


def png(size: int, rounded: bool = True) -> Image.Image:
    k = 8                                   # draw large, then shrink: smooth edges
    big = size * k
    s = big / 64
    grad = Image.new("RGB", (1, 256))
    a, b = (int(TOP[i:i + 2], 16) for i in (1, 3, 5)), (int(BOTTOM[i:i + 2], 16) for i in (1, 3, 5))
    a, b = list(a), list(b)
    for y in range(256):
        grad.putpixel((0, y), tuple(round(a[c] + (b[c] - a[c]) * y / 255) for c in range(3)))
    im = grad.resize((big, big)).convert("RGBA")
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, big - 1, big - 1], radius=RADIUS * s if rounded else 0, fill=255)
    im.putalpha(mask)
    d = ImageDraw.Draw(im)
    for p in CROSS:
        d.polygon([(x * s, y * s) for x, y in p], fill=WHITE)
    return im.resize((size, size), Image.LANCZOS)


def main() -> None:
    (OUT / "favicon.svg").write_text(svg())
    png(48).save(OUT / "favicon-48.png", optimize=True)
    png(180, rounded=False).convert("RGB").save(OUT / "apple-touch-icon.png", optimize=True)   # phones round it
    png(64).save(OUT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    print("Made favicon.svg, favicon-48.png, apple-touch-icon.png and favicon.ico in", OUT)


if __name__ == "__main__":
    main()
