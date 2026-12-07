"""Uploads are capped before they are read and limited per business and address (C-76, S-08, S-17)."""

import asyncio
import io

import pytest
from starlette.datastructures import UploadFile

from app import throttle
from app.config import get_settings
from app.db import SessionLocal
from app.models import Document
from app.throttle import Rule
from app.web import body_limit
from app.web.inputs import upload_bytes
from tests.sample_files import jpeg
from tests.test_receiving_web import client, location_id, upload  # noqa: F401

MB = 1024 * 1024


def test_the_cap_is_a_full_invoice_of_photos_and_its_fields():
    assert body_limit.body_cap() == 8 * get_settings().max_upload_mb * MB + MB


def test_a_request_declaring_more_than_the_cap_is_refused_unread(client, location_id, monkeypatch):  # noqa: F811
    monkeypatch.setattr(body_limit, "body_cap", lambda: 64 * 1024)
    refused = upload(
        client, location_id, "big.jpg", jpeg("big") + b"\0" * (100 * 1024), "image/jpeg"
    )
    assert refused.status_code == 413 and refused.text == "That upload is too large."
    assert refused.headers["x-content-type-options"] == "nosniff"  # inside the security headers
    with SessionLocal() as db:
        assert db.query(Document).count() == 0
    fits = upload(client, location_id, "small.jpg", jpeg("small"), "image/jpeg")
    assert fits.status_code == 303


def test_a_body_without_a_length_is_refused_once_it_passes_the_cap(client, monkeypatch):  # noqa: F811
    monkeypatch.setattr(body_limit, "body_cap", lambda: 64 * 1024)
    pieces = (b"x" * 16 * 1024 for _ in range(100))  # sent chunked: no Content-Length
    response = client.post(
        "/app/receiving", content=pieces, headers={"content-type": "application/octet-stream"}
    )
    assert response.status_code == 413


def test_reading_stops_at_the_piece_that_passes_the_cap(monkeypatch):
    monkeypatch.setattr(body_limit, "body_cap", lambda: 64 * 1024)
    pulled = 0
    sent: list[dict] = []

    async def receive():
        nonlocal pulled
        pulled += 1
        return {"type": "http.request", "body": b"x" * 16 * 1024, "more_body": True}

    async def send(message):
        sent.append(message)

    async def reads_everything(scope, receive, send):  # as a form parser does
        while (await receive()).get("more_body"):
            pass

    limited = body_limit.BodyLimit(reads_everything)
    asyncio.run(limited({"type": "http", "headers": []}, receive, send))
    assert sent[0]["status"] == 413
    assert pulled == 5  # four 16 KB pieces fit in 64 KB; the fifth passes it


def test_an_uploaded_file_is_read_no_further_than_one_byte_past_its_limit(monkeypatch):
    monkeypatch.setattr(get_settings(), "max_upload_mb", 1)
    file = UploadFile(io.BytesIO(b"\0" * (3 * MB)), filename="big.csv")
    assert len(upload_bytes(file)) == MB + 1


@pytest.fixture
def tight(monkeypatch):
    """Two uploads an hour per business, many per address."""
    monkeypatch.setattr(
        throttle,
        "UPLOAD_BUSINESS",
        Rule("upload-business", 2, throttle.HOUR, throttle.HOUR, throttle.HOUR),
    )


def test_a_business_past_its_uploads_is_told_when_to_try_again(client, location_id, tight):  # noqa: F811
    for name in ("one", "two"):
        assert (
            "error="
            not in upload(client, location_id, f"{name}.jpg", jpeg(name), "image/jpeg").headers[
                "location"
            ]
        )
    refused = upload(client, location_id, "three.jpg", jpeg("three"), "image/jpeg")
    assert "too%20many%20uploads" in refused.headers["location"]
    page = client.get(refused.headers["location"]).text
    assert "too many uploads in the last hour; try again in 60 minutes" in page
    with SessionLocal() as db:
        assert db.query(Document).count() == 2


def test_a_refused_file_still_counts(client, location_id, tight):  # noqa: F811
    for _ in range(2):
        upload(
            client, location_id, "page.html", b"<html></html>", "text/html"
        )  # refused: not a photo
    refused = upload(client, location_id, "real.jpg", jpeg("real"), "image/jpeg")
    assert "too%20many%20uploads" in refused.headers["location"]


def test_the_date_reader_answers_429_past_the_limit(client, tight):  # noqa: F811
    for name in ("one", "two"):
        client.post("/app/scan/expiry", files={"photo": (f"{name}.jpg", jpeg(name), "image/jpeg")})
    refused = client.post(
        "/app/scan/expiry", files={"photo": ("three.jpg", jpeg("three"), "image/jpeg")}
    )
    assert refused.status_code == 429 and "Retry-After" in refused.headers
