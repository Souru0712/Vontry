"""Small real files for upload tests: since T0.06 an upload is accepted by what its bytes are."""

import hashlib
import io

from PIL import Image


def _image(fmt: str, label: str) -> bytes:
    buffer = io.BytesIO()
    # The label is in the picture, so each is a distinct upload, stored byte for byte: what
    # follows a picture's end is not kept (ADR-0111).
    pixels = hashlib.sha384(label.encode()).digest()  # 48 bytes: 4 x 4 of three
    Image.frombytes("RGB", (4, 4), pixels).save(buffer, format=fmt)
    return buffer.getvalue()


def jpeg(label: str = "") -> bytes:
    return _image("JPEG", label)


def png(label: str = "") -> bytes:
    return _image("PNG", label)


def pdf(label: str = "") -> bytes:
    return b"%PDF-1.4\n1 0 obj <<>> endobj\ntrailer <<>>\n%%EOF\n" + label.encode()
