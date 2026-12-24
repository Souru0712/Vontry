"""Take out of a photo what the camera wrote about it, without touching a pixel (ADR-0111).

A phone writes where and when a photo was taken, and on what device, beside the picture. Vontry
needs the picture only, so this runs before a photo is stored or sent to be read. It copies the
file part by part, keeping the parts that draw the image; nothing is decoded, so the picture is
exactly the one taken. Which way up the camera was held is kept: the photo is sideways without it.
"""

from __future__ import annotations

import io
import re
import zlib

from PIL import Image

ORIENTATION = 0x0112
# The next marker in a JPEG. Inside the picture's own data FF is followed by 00 or a restart mark.
_JPEG_MARKER = re.compile(rb"\xff+([^\x00\xff\xd0-\xd7])")
_END, _SCAN, _EXIF = 0xD9, 0xDA, 0xE1
# The frame, its tables and its scans; and the application parts that say how to draw them, each
# known by how it starts. Anything else, known or not, is left behind.
_JPEG_PICTURE = frozenset(range(0xC0, 0xD0)) | frozenset(range(0xDA, 0xE0))
_JPEG_DRAWING = {0xE0: b"JFIF\x00", 0xE2: b"ICC_PROFILE\x00", 0xEE: b"Adobe"}
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_PNG_KEPT = frozenset(
    (b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS")
    + (b"gAMA", b"cHRM", b"sRGB", b"iCCP", b"sBIT", b"bKGD", b"pHYs")
)
_WEBP_KEPT = frozenset((b"VP8X", b"VP8 ", b"VP8L", b"ALPH", b"ANIM", b"ANMF", b"ICCP"))
_WEBP_EXIF, _WEBP_XMP = 0x08, 0x04  # flags in VP8X saying which parts follow


class DamagedPhoto(ValueError):
    """The file does not hold together, so what is in it cannot be told apart."""


def without_metadata(content: bytes, media_type: str) -> bytes:
    """The same photo with the camera's notes gone. PDFs and GIFs, which no camera writes, pass."""
    clean = {"image/jpeg": _jpeg, "image/png": _png, "image/webp": _webp}.get(media_type)
    if clean is None:
        return content
    try:
        return clean(content, _turned(content))
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as exc:
        raise DamagedPhoto(f"the photo cannot be read: {exc}") from exc


def _turned(content: bytes) -> bytes:
    """An Exif block saying only how the camera was held; empty when it was held upright."""
    with Image.open(io.BytesIO(content)) as image:
        way = image.getexif().get(ORIENTATION)
    if way not in range(2, 9):
        return b""
    exif = Image.Exif()
    exif[ORIENTATION] = way
    return exif.tobytes().removeprefix(b"Exif\x00\x00")


def _jpeg(content: bytes, turned: bytes) -> bytes:
    out = bytearray(content[:2])
    if turned:
        block = b"Exif\x00\x00" + turned
        out += bytes((0xFF, _EXIF)) + (len(block) + 2).to_bytes(2, "big") + block
    at, in_picture = 2, False
    while True:
        found = _JPEG_MARKER.search(content, at)
        if in_picture:
            out += content[at : found.start() if found else len(content)]
        if found is None:
            return bytes(out)  # cut short in transfer: what there is of the picture
        marker, start = found[1][0], found.end()
        if marker == _END:
            # Phones append a second picture or a clip after the end, with its own metadata.
            return bytes(out) + bytes((0xFF, _END))
        end = start + int.from_bytes(content[start : start + 2], "big")
        if end < start + 2 or end > len(content):
            raise DamagedPhoto("a part of it runs past its end")
        part = content[start:end]
        if _kept_in_jpeg(marker, part[2:]):
            out += bytes((0xFF, marker)) + part
        at, in_picture = end, marker == _SCAN


def _kept_in_jpeg(marker: int, body: bytes) -> bool:
    if marker in _JPEG_DRAWING:
        return body.startswith(_JPEG_DRAWING[marker])
    return marker in _JPEG_PICTURE


def _png(content: bytes, turned: bytes) -> bytes:
    out, at = bytearray(_PNG_SIGNATURE), len(_PNG_SIGNATURE)
    while at < len(content):
        size, kind = int.from_bytes(content[at : at + 4], "big"), content[at + 4 : at + 8]
        end = at + 12 + size
        if end > len(content):
            raise DamagedPhoto("a part of it runs past its end")
        if kind in _PNG_KEPT:
            out += content[at:end]
        if kind == b"IHDR" and turned:
            block = b"eXIf" + turned
            out += len(turned).to_bytes(4, "big") + block + zlib.crc32(block).to_bytes(4, "big")
        if kind == b"IEND":
            break
        at = end
    return bytes(out)


def _webp(content: bytes, turned: bytes) -> bytes:
    out, at = bytearray(), 12
    last = 8 + int.from_bytes(content[4:8], "little")
    while at < min(last, len(content)):
        kind, size = content[at : at + 4], int.from_bytes(content[at + 4 : at + 8], "little")
        end = at + 8 + size + size % 2
        if at + 8 + size > len(content):
            raise DamagedPhoto("a part of it runs past its end")
        if kind in _WEBP_KEPT:
            part = bytearray(content[at:end])
            if kind == b"VP8X":
                part[8] &= ~(_WEBP_EXIF | _WEBP_XMP) & 0xFF
                part[8] |= _WEBP_EXIF if turned else 0
            out += part
        at = end
    if turned:
        out += b"EXIF" + len(turned).to_bytes(4, "little") + turned + b"\x00" * (len(turned) % 2)
    return b"RIFF" + (len(out) + 4).to_bytes(4, "little") + b"WEBP" + bytes(out)
