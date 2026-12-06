"""Files uploaded through the admin, kept under data/media/YYYY/MM/ and written in stored text as
/__media__/YYYY/MM/name. A picture is checked, shrunk and re-encoded, so it is never published byte-for-byte as
uploaded. A PDF (a bulletin, a form, a service text) is kept as it is; nothing else is accepted."""
from __future__ import annotations

import io
import os
import secrets
import time
from pathlib import Path
from typing import Callable

from PIL import Image, ImageOps, UnidentifiedImageError

from .store import MEDIA, slugify

MAX_BYTES = 15 * 1024 * 1024
MAX_PDF_BYTES = 25 * 1024 * 1024
MAX_PIXELS = 60_000_000
LONGEST_SIDE = 1800
FORMATS = ("JPEG", "PNG", "MPO", "WEBP", "GIF")


def save(media: Path, raw: bytes, name: str) -> str:
    """Stores a picture or a PDF and returns how it is written in stored text. ValueError says what is wrong with
    the file, in words for the person who uploaded it."""
    if not raw:
        raise ValueError("The file is empty.")
    if raw.startswith(b"%PDF-"):
        if len(raw) > MAX_PDF_BYTES:
            raise ValueError("That PDF is larger than 25 MB.")
        return _keep(media, name, ".pdf", lambda tmp: tmp.write_bytes(raw))
    if len(raw) > MAX_BYTES:
        raise ValueError("That picture is larger than 15 MB.")
    try:
        picture = Image.open(io.BytesIO(raw))
        if picture.format not in FORMATS:
            raise ValueError(f"{picture.format} pictures aren't supported. Use a JPEG or PNG.")
        if picture.width * picture.height > MAX_PIXELS:
            raise ValueError("That picture is far larger than needed.")
        picture.load()
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
        raise ValueError("That file isn't a picture or a PDF I can read.") from None
    # a small PNG with transparency (a logo, an icon) stays a PNG; everything else becomes a JPEG
    as_png = picture.format == "PNG" and picture.mode in ("RGBA", "LA", "P") and picture.width <= 1200
    picture = ImageOps.exif_transpose(picture)
    picture.thumbnail((LONGEST_SIDE, LONGEST_SIDE), Image.Resampling.LANCZOS)
    if as_png:
        return _keep(media, name, ".png", lambda tmp: picture.save(tmp, "PNG", optimize=True))
    return _keep(media, name, ".jpg", lambda tmp: picture.convert("RGB").save(
        tmp, "JPEG", quality=82, optimize=True, progressive=True))


def _keep(media: Path, name: str, extension: str, write: Callable[[Path], object]) -> str:
    """Writes the file under this month's folder with a name of our own making, and returns its reference."""
    month = time.strftime("%Y/%m")
    stem = slugify(Path(name or "").stem)[:50] or "file"
    target = media / month / f"{stem}-{secrets.token_hex(3)}{extension}"
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f".{target.name}.tmp")
    write(tmp)
    os.replace(tmp, target)
    target.chmod(0o644)
    return f"{MEDIA}{month}/{target.name}"
