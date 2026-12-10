"""ADR-0024 and C-48: kept files in the database, and invoice photos deleted on time."""

from __future__ import annotations

import io
import zipfile
from datetime import UTC, datetime, timedelta

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.access import OrgContext
from app.access.permissions import role_permissions
from app.config import Settings, get_settings
from app.db import Base, SessionLocal, engine
from app.exports import build, request_export
from app.extract.invoice import ExtractionError, StubExtractor
from app.main import app
from app.models import Document, DocumentStatus, Location, Membership, StoredFile, Tenant, User
from app.orchestration.receiving import expire_photos, parse_document, save_upload
from app.orchestration.scheduler import expire_invoice_photos
from app.storage import DatabaseStorage, StorageError, get_storage
from app.transform.photos import KEEP_AFTER_RECEIVED, KEEP_UNRECEIVED, photo_delete_at
from tests.accounts import confirm_email
from tests.sample_files import jpeg

T0 = datetime(2026, 11, 2, 9, 0, tzinfo=UTC)


@pytest.fixture
def database_files(monkeypatch):
    """Every get_storage() caller uses the database store, as Render does."""
    monkeypatch.setattr(get_settings(), "storage_backend", "database")
    get_storage.cache_clear()
    yield get_storage()
    get_storage.cache_clear()


def _upload(db, tenant, location, name: str) -> Document:
    document = save_upload(
        db, OrgContext.system(tenant.id), location.id, f"{name}.jpg", jpeg(name), "image/jpeg"
    )
    db.commit()
    return document


# --- the store ------------------------------------------------------------------------------------


def test_the_database_store_round_trips_replaces_and_deletes(db):
    storage = DatabaseStorage()
    storage.check()
    storage.put("1/a.jpg", b"photo", "image/jpeg")
    assert storage.get("1/a.jpg") == b"photo"

    storage.put("1/a.jpg", b"photo, again", "image/jpeg")
    assert storage.get("1/a.jpg") == b"photo, again"
    row = db.get(StoredFile, "1/a.jpg")
    assert (row.content_type, row.byte_size) == ("image/jpeg", len(b"photo, again"))

    storage.delete("1/a.jpg")
    storage.delete("1/a.jpg")  # already gone is not an error
    with pytest.raises(StorageError, match="no stored file 1/a.jpg"):
        storage.get("1/a.jpg")


def test_an_unreachable_database_is_a_storage_error(tmp_path):
    unreachable = create_engine(f"sqlite:///{(tmp_path / 'missing' / 'x.db').as_posix()}")
    storage = DatabaseStorage(sessionmaker(bind=unreachable))
    with pytest.raises(StorageError, match="not reachable"):
        storage.check()
    with pytest.raises(StorageError, match="could not store"):
        storage.put("1/a.jpg", b"photo", "image/jpeg")


def test_storage_backend_database_is_deployable_and_chosen(database_files):
    assert isinstance(database_files, DatabaseStorage)
    production = {
        "app_env": "production",
        "app_base_url": "https://vontry.app",
        "secret_key": "s" * 32,
        "encryption_key": Fernet.generate_key().decode(),
        "database_url": "postgresql://vontry@db/vontry",
    }
    assert Settings(**production, storage_backend="database").deployment_problems() == []
    problems = Settings(**production, storage_backend="disk").deployment_problems()
    assert problems == ["STORAGE_BACKEND 'disk' is not one of database, local, s3"]


def test_an_upload_is_read_back_from_the_database_by_another_session(
    db, tenant, location, database_files
):
    document = _upload(db, tenant, location, "a-delivery-note")
    with SessionLocal() as other:
        assert other.get(StoredFile, document.storage_key).content == jpeg("a-delivery-note")
    parse_document(db, OrgContext.system(tenant.id), document.id, StubExtractor({"lines": []}))
    assert document.status is not DocumentStatus.FAILED


# --- C-48: when a photo goes ----------------------------------------------------------------------


def test_a_photo_goes_a_week_after_receiving_else_thirty_days_after_upload():
    received = T0 + timedelta(days=2)
    assert photo_delete_at(T0, received) == received + KEEP_AFTER_RECEIVED == T0 + timedelta(9)
    assert photo_delete_at(T0, None) == T0 + KEEP_UNRECEIVED == T0 + timedelta(30)


def test_a_received_deliverys_photo_is_deleted_seven_days_after(
    db, tenant, location, database_files
):
    document = _upload(db, tenant, location, "received")
    document.uploaded_at = T0
    document.status, document.applied_at = DocumentStatus.APPLIED, T0 + timedelta(days=1)
    db.commit()

    assert expire_photos(db, T0 + timedelta(days=8) - timedelta(minutes=1)) == 0
    assert database_files.get(document.storage_key)

    assert expire_photos(db, T0 + timedelta(days=8)) == 1
    db.commit()
    assert document.photo_deleted_at == T0 + timedelta(days=8)
    with pytest.raises(StorageError):
        database_files.get(document.storage_key)
    assert expire_photos(db, T0 + timedelta(days=9)) == 0  # deleted once


def test_a_photo_never_received_is_deleted_thirty_days_after_upload(
    db, tenant, location, database_files
):
    document = _upload(db, tenant, location, "never-received")
    document.uploaded_at = T0
    db.commit()

    assert expire_photos(db, T0 + timedelta(days=30) - timedelta(minutes=1)) == 0
    assert expire_photos(db, T0 + timedelta(days=30)) == 1
    db.commit()
    assert document.status is DocumentStatus.UPLOADED  # the record itself stays


def test_the_scheduled_sweep_deletes_due_photos_of_every_business(db, tenant, location):
    document = _upload(db, tenant, location, "old-note")
    document.uploaded_at = datetime.now(UTC) - KEEP_UNRECEIVED - timedelta(hours=1)
    db.commit()

    expire_invoice_photos()

    db.expire_all()
    assert db.get(Document, document.id).photo_deleted_at is not None


# --- C-48: after a photo is gone ------------------------------------------------------------------


def test_a_deleted_photo_cannot_be_read_again(db, tenant, location, database_files):
    document = _upload(db, tenant, location, "to-reread")
    document.photo_deleted_at = T0
    db.commit()
    with pytest.raises(ExtractionError, match="no longer kept"):
        parse_document(db, OrgContext.system(tenant.id), document.id, StubExtractor({"lines": []}))
    assert document.status is DocumentStatus.UPLOADED


def test_uploading_a_deleted_photo_again(db, tenant, location, database_files):
    unreceived = _upload(db, tenant, location, "same-photo")
    unreceived.photo_deleted_at = T0
    db.commit()
    fresh = _upload(db, tenant, location, "same-photo")
    assert fresh.id != unreceived.id
    assert database_files.get(fresh.storage_key) == jpeg("same-photo")

    fresh.status, fresh.applied_at, fresh.photo_deleted_at = DocumentStatus.APPLIED, T0, T0
    db.commit()
    # Its delivery was received: the record already exists, so the upload is that record.
    assert _upload(db, tenant, location, "same-photo").id == fresh.id


def test_the_export_leaves_out_deleted_photos_without_calling_them_missing(
    db, tenant, location, database_files
):
    kept = _upload(db, tenant, location, "kept-photo")
    gone = _upload(db, tenant, location, "gone-photo")
    gone.photo_deleted_at = T0
    owner = db.scalars(
        select(User)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.tenant_id == tenant.id)
    ).one()
    org = OrgContext(tenant_id=tenant.id, user_id=owner.id, permissions=role_permissions("owner"))
    row = request_export(db, org, owner.id)
    db.commit()

    row = build(db, org, row.id)
    db.commit()
    archive = zipfile.ZipFile(io.BytesIO(database_files.get(row.storage_key)))
    names = set(archive.namelist())
    assert f"invoices/{kept.id}.jpg" in names
    assert f"invoices/{gone.id}.jpg" not in names
    readme = archive.read("README.txt").decode()
    assert "could not be read" not in readme
    assert "received plus 7 days" in readme


@pytest.fixture
def client(database_files):
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as test_client:
        yield test_client


def test_the_review_page_says_a_deleted_photo_is_no_longer_kept(client):
    client.post(
        "/signup",
        data={
            "accept_terms": "on",
            "business_name": "Rosewood",
            "email": "o@rosewood.test",
            "password": "a-good-password",
        },
    )
    confirm_email("o@rosewood.test")
    with SessionLocal() as db:
        tenant = db.query(Tenant).one()
        db.add(Location(tenant_id=tenant.id, provider="demo", provider_location_id="l", name="M"))
        db.commit()
        location_id = db.query(Location).one().id
    response = client.post(
        "/app/receiving",
        data={"location_id": location_id},
        files={"photo": ("note.jpg", jpeg("web note"), "image/jpeg")},
        follow_redirects=False,
    )
    assert response.status_code == 303
    with SessionLocal() as db:
        document = db.query(Document).one()
        image = f"/app/receiving/{document.id}/image"
        assert client.get(image).content == jpeg("web note")  # served from the database
        document.photo_deleted_at = T0
        db.commit()

    page = client.get(f"/app/receiving/{document.id}").text
    assert "The photo is no longer kept" in page
    assert image not in page
    assert "Read it again" not in page
    assert client.get(image).status_code == 404
