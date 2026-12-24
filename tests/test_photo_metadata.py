"""A photo keeps its picture and loses what the camera wrote about it (ADR-0111, SEC-13)."""

import io

import pytest
from PIL import Image, PngImagePlugin

from app.access import OrgContext
from app.extract.images import prepare_for_model
from app.extract.metadata import ORIENTATION, DamagedPhoto, without_metadata
from app.orchestration.receiving import UploadRejected, save_upload
from app.storage import get_storage
from tests.sample_files import pdf

GPS = 0x8825
MAKE, SERIAL = "PHONEMAKER", "SERIAL-0042"
XMP = b"<x:xmpmeta xmlns:x='adobe:ns:meta/'>GPSLatitude 40.7</x:xmpmeta>"
PRIVATE = (MAKE.encode(), SERIAL.encode(), b"GPSLatitude", b"written by hand", b"GPS-TRAILER")


def camera_photo(kind: str = "JPEG", size=(1200, 900), way: int = 1, **options) -> bytes:
    """A photo as a phone saves it: where, on what device, and which way up, beside the picture."""
    image = Image.effect_noise(size, 60).convert("RGB")
    exif = Image.Exif()
    exif[0x010F], exif[0xA431], exif[ORIENTATION] = MAKE, SERIAL, way
    exif.get_ifd(GPS).update({1: "N", 2: (40.0, 42.0, 46.0), 3: "W", 4: (74.0, 0.0, 21.0)})
    if kind == "PNG":
        notes = PngImagePlugin.PngInfo()
        notes.add_text("Comment", "written by hand")
        notes.add_itxt("XML:com.adobe.xmp", XMP.decode())
        options["pnginfo"] = notes
    else:
        options["xmp"] = XMP
    if kind == "JPEG":
        options["comment"] = b"written by hand"
    buffer = io.BytesIO()
    image.save(buffer, format=kind, exif=exif, **options)
    return buffer.getvalue()


def told(content: bytes) -> dict:
    with Image.open(io.BytesIO(content)) as image:
        return dict(image.getexif()) | {"gps": dict(image.getexif().get_ifd(GPS))}


def pixels(content: bytes) -> bytes:
    with Image.open(io.BytesIO(content)) as image:
        return image.convert("RGB").tobytes()


@pytest.mark.parametrize(
    ("kind", "options"),
    [
        ("JPEG", {}),
        ("JPEG", {"progressive": True}),
        ("JPEG", {"icc_profile": b"a colour profile" * 9}),
        ("PNG", {}),
        ("WEBP", {}),
        ("WEBP", {"lossless": True}),
    ],
)
@pytest.mark.parametrize("way", [1, 6])
def test_the_picture_stays_exactly_and_the_cameras_notes_go(kind, options, way):
    original = camera_photo(kind, way=way, **options)
    assert told(original)["gps"] and any(mark in original for mark in PRIVATE), "the test is real"

    kept = without_metadata(original, f"image/{kind.lower()}")

    assert pixels(kept) == pixels(original)
    assert told(kept) == ({ORIENTATION: way} if way != 1 else {}) | {"gps": {}}
    assert not [mark for mark in PRIVATE if mark in kept]
    assert without_metadata(kept, f"image/{kind.lower()}") == kept


def test_what_a_phone_appends_after_the_picture_goes_too():
    """A second picture or a clip, each with its own metadata."""
    original = camera_photo()
    kept = without_metadata(original + camera_photo() + b"GPS-TRAILER", "image/jpeg")
    assert kept == without_metadata(original, "image/jpeg")


@pytest.mark.parametrize("size", [(4000, 3000), (1200, 900), (300, 200)])
@pytest.mark.parametrize("quality", [30, 95])
def test_no_photo_goes_out_with_the_cameras_notes_whatever_its_size(size, quality):
    """A small one went as it came: re-encoding it would have made it bigger."""
    sent, media_type = prepare_for_model(camera_photo(size=size, quality=quality), "image/jpeg")
    assert media_type == "image/jpeg" and told(sent) == {"gps": {}}
    assert not [mark for mark in PRIVATE if mark in sent]


@pytest.mark.parametrize("marker", [0xE0, 0xE2, 0xEE, 0xEF, 0xF3, 0xFE])
def test_a_jpegs_notes_go_whatever_part_they_are_in(marker):
    """What is kept is what draws the picture, not whatever is not known to be a note."""
    original = camera_photo(way=1)
    note = b"SERIAL-0042 somewhere"
    part = bytes((0xFF, marker)) + (len(note) + 2).to_bytes(2, "big") + note
    kept = without_metadata(original[:2] + part + original[2:], "image/jpeg")
    assert note not in kept and pixels(kept) == pixels(original)


def test_a_photo_cut_short_keeps_what_there_is_of_it():
    original = camera_photo()
    kept = without_metadata(original[: len(original) // 2], "image/jpeg")
    assert not [mark for mark in PRIVATE if mark in kept]
    assert Image.open(io.BytesIO(kept)).size == (1200, 900)


@pytest.mark.parametrize("media_type", ["image/jpeg", "image/png", "image/webp"])
def test_a_file_that_does_not_hold_together_is_refused(media_type):
    whole = camera_photo(media_type.removeprefix("image/").upper())
    with pytest.raises(DamagedPhoto):
        without_metadata(whole[:40], media_type)
    with pytest.raises(DamagedPhoto):
        without_metadata(b"not a photo", media_type)


def test_a_pdf_is_left_as_it_is():
    assert without_metadata(pdf(), "application/pdf") == pdf()


def test_an_uploaded_invoice_is_stored_without_them_and_known_again(db, tenant, location):
    org, photo = OrgContext.system(tenant.id), camera_photo(way=6)
    document = save_upload(db, org, location.id, "invoice.jpg", photo, "image/jpeg")

    stored = get_storage().get(document.storage_key)
    assert told(stored) == {ORIENTATION: 6, "gps": {}} and pixels(stored) == pixels(photo)
    assert document.byte_size == len(stored)
    again = save_upload(db, org, location.id, "invoice.jpg", photo, "image/jpeg")
    assert again.id == document.id, "the same file is the same document"


def test_a_damaged_upload_is_refused_with_what_to_do(db, tenant, location):
    whole = camera_photo("PNG")
    cut, org = whole[: len(whole) // 2], OrgContext.system(tenant.id)
    with pytest.raises(UploadRejected, match="take it again"):
        save_upload(db, org, location.id, "a.png", cut, "image/png")
