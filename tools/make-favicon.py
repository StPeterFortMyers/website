#!/usr/bin/env python3
"""Make the website's favicon: the Church Studio's cross, white on the site's blue (Fr. Hans and Jason, 2026-12-08).

The same cross as the Studio's own icon (white on gold), so the website and the Studio look like one family; here on
the website's blue. One drawing (the shape below, on a 64-unit square) gives every file, so they always match:

    content/stpeter/assets/favicon.svg           modern browsers, sharp at any size
    content/stpeter/assets/favicon-48.png        browsers that don't take SVG icons
    content/stpeter/assets/apple-touch-icon.png  phones' home screens (180 px)
    content/stpeter/assets/favicon.ico           the classic /favicon.ico (16, 32, 48 px), copied to the site's root

Run it again after changing a shape or a color:  python tools/make-favicon.py   (needs Pillow: pip install pillow)
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "content" / "stpeter" / "assets"
TOP, BOTTOM = "#2a62bd", "#102a56"          # the site's --blue-bright and --blue-deep (site.css)
WHITE = "#ffffff"
RADIUS = 14                                 # the rounded square's corners, of 64
# The Studio's cross (its path on a 32-unit square, set in its icon at translate(5 5) scale(.6875)), on 64 units.
STUDIO_CROSS = [(9, 3), (23, 3), (20, 8), (20, 12), (24, 12), (29, 9), (29, 23), (24, 20), (20, 20), (20, 24), (23, 29),
                (9, 29), (12, 24), (12, 20), (8, 20), (3, 23), (3, 9), (8, 12), (12, 12), (12, 8)]
CROSS = [[(round((5 + x * .6875) * 2, 3), round((5 + y * .6875) * 2, 3)) for x, y in STUDIO_CROSS]]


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
