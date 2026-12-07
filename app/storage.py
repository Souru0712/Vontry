"""Where kept files live: a directory in development, the application database deployed.

The database stores a key such as "3/<sha256>.jpg", never a filesystem path, so the same row
works wherever the file itself is kept.
"""

from __future__ import annotations

import logging
import os
import shutil
import threading
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from typing import Protocol

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import get_settings

log = logging.getLogger(__name__)


class StorageError(RuntimeError):
    """A stored file could not be written, read, or reached."""


class Storage(Protocol):
    def put(self, key: str, data: bytes, content_type: str) -> None: ...

    def get(self, key: str) -> bytes: ...

    def delete(self, key: str) -> None: ...

    def delete_prefix(self, prefix: str) -> int: ...

    def check(self) -> None: ...


def _folder(prefix: str) -> str:
    """A prefix that names one folder of keys, such as "3/": never everything, never a parent."""
    parts = prefix.split("/")
    if (
        not prefix.endswith("/")
        or prefix.startswith("/")
        or any(p in ("", "..") for p in parts[:-1])
    ):
        raise StorageError(f"refusing to delete under {prefix!r}: not one folder of keys")
    return prefix


class LocalStorage:
    """A directory. Deployed, it has to be a mounted persistent volume or a redeploy empties it."""

    def __init__(self, root: str | Path):
        self.root = Path(root)

    def _path(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if self.root.resolve() not in path.parents:
            raise StorageError(f"storage key {key!r} escapes the upload directory")
        return path

    def put(self, key: str, data: bytes, content_type: str) -> None:
        path = self._path(key)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        except OSError as exc:
            raise StorageError(f"could not write {key}: {exc}") from exc

    def get(self, key: str) -> bytes:
        try:
            return self._path(key).read_bytes()
        except OSError as exc:
            raise StorageError(f"could not read {key}: {exc}") from exc

    def delete(self, key: str) -> None:
        """Remove a file; one already gone is not an error."""
        try:
            self._path(key).unlink(missing_ok=True)
        except OSError as exc:
            raise StorageError(f"could not delete {key}: {exc}") from exc

    def delete_prefix(self, prefix: str) -> int:
        """Remove every file under a folder of keys; how many were there."""
        folder = self._path(_folder(prefix).rstrip("/"))
        if not folder.is_dir():
            return 0
        try:
            count = sum(1 for path in folder.rglob("*") if path.is_file())
            shutil.rmtree(folder)
        except OSError as exc:
            raise StorageError(f"could not delete under {prefix}: {exc}") from exc
        return count

    def check(self) -> None:
        # One probe per worker: web processes sharing a volume must not delete each other's.
        probe = self._path(f".readyz-{os.getpid()}-{threading.get_ident()}")
        try:
            probe.parent.mkdir(parents=True, exist_ok=True)
            probe.write_bytes(b"ok")
            readback = probe.read_bytes()
            probe.unlink()
        except OSError as exc:
            raise StorageError(f"upload directory {self.root} is not writable: {exc}") from exc
        if readback != b"ok":
            raise StorageError(f"upload directory {self.root} did not return what was written")


class S3Storage:
    """Any S3-compatible bucket. Credentials fall back to boto3's own chain when not given."""

    def __init__(self, bucket: str, prefix: str = "", client=None, **client_options: str):
        self.bucket = bucket
        self.prefix = prefix.strip("/")
        if client is None:
            import boto3

            client = boto3.client(
                "s3", **{name: value for name, value in client_options.items() if value}
            )
        self.client = client

    def _key(self, key: str) -> str:
        return f"{self.prefix}/{key}" if self.prefix else key

    def put(self, key: str, data: bytes, content_type: str) -> None:
        try:
            self.client.put_object(
                Bucket=self.bucket, Key=self._key(key), Body=data, ContentType=content_type
            )
        except Exception as exc:
            raise StorageError(f"could not upload {self._key(key)}: {exc}") from exc

    def get(self, key: str) -> bytes:
        try:
            return self.client.get_object(Bucket=self.bucket, Key=self._key(key))["Body"].read()
        except Exception as exc:
            raise StorageError(f"could not download {self._key(key)}: {exc}") from exc

    def delete(self, key: str) -> None:
        try:
            self.client.delete_object(Bucket=self.bucket, Key=self._key(key))
        except Exception as exc:
            raise StorageError(f"could not delete {self._key(key)}: {exc}") from exc

    def delete_prefix(self, prefix: str) -> int:
        """Remove every object under a folder of keys, a listing page at a time."""
        full = self._key(_folder(prefix))
        count, token = 0, None
        try:
            while True:
                page = self.client.list_objects_v2(
                    Bucket=self.bucket,
                    Prefix=full,
                    **({"ContinuationToken": token} if token else {}),
                )
                keys = [{"Key": item["Key"]} for item in page.get("Contents", [])]
                if keys:
                    done = self.client.delete_objects(
                        Bucket=self.bucket, Delete={"Objects": keys, "Quiet": True}
                    )
                    if done.get("Errors"):
                        raise StorageError(f"could not delete under {full}: {done['Errors'][0]}")
                    count += len(keys)
                if not page.get("IsTruncated"):
                    return count
                token = page["NextContinuationToken"]
        except StorageError:
            raise
        except Exception as exc:
            raise StorageError(f"could not delete under {full}: {exc}") from exc

    def check(self) -> None:
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except Exception as exc:
            raise StorageError(f"bucket {self.bucket} is not reachable: {exc}") from exc


class DatabaseStorage:
    """Rows of `stored_files` (ADR-0024): every process sees them and backups keep them.

    Each call is its own short transaction, like a write to a disk or a bucket: it is not undone
    when the caller's transaction rolls back.
    """

    def __init__(self, sessions: Callable[[], Session] | None = None):
        if sessions is None:
            from app.db import SessionLocal

            sessions = SessionLocal
        self.sessions = sessions

    def put(self, key: str, data: bytes, content_type: str) -> None:
        from app.models import StoredFile

        for attempt in (1, 2):
            row = StoredFile(key=key, content=data, content_type=content_type, byte_size=len(data))
            try:
                with self.sessions() as db:
                    db.merge(row)
                    db.commit()
                return
            except IntegrityError:
                # Another process stored the same key between the lookup and the insert.
                if attempt == 2:
                    raise StorageError(f"could not store {key}: written concurrently") from None
            except SQLAlchemyError as exc:
                raise StorageError(f"could not store {key}: {exc}") from exc

    def get(self, key: str) -> bytes:
        from app.models import StoredFile

        try:
            with self.sessions() as db:
                content = db.scalar(select(StoredFile.content).where(StoredFile.key == key))
        except SQLAlchemyError as exc:
            raise StorageError(f"could not read {key}: {exc}") from exc
        if content is None:
            raise StorageError(f"no stored file {key}")
        return bytes(content)

    def delete(self, key: str) -> None:
        """Remove a file; one already gone is not an error."""
        from app.models import StoredFile

        try:
            with self.sessions() as db:
                db.execute(delete(StoredFile).where(StoredFile.key == key))
                db.commit()
        except SQLAlchemyError as exc:
            raise StorageError(f"could not delete {key}: {exc}") from exc

    def delete_prefix(self, prefix: str) -> int:
        """Remove every file whose key starts with a folder of keys."""
        from app.models import StoredFile

        folder = _folder(prefix)
        try:
            with self.sessions() as db:
                result = db.execute(
                    delete(StoredFile).where(StoredFile.key.startswith(folder, autoescape=True))
                )
                db.commit()
        except SQLAlchemyError as exc:
            raise StorageError(f"could not delete under {prefix}: {exc}") from exc
        return int(getattr(result, "rowcount", 0) or 0)

    def check(self) -> None:
        from app.models import StoredFile

        try:
            with self.sessions() as db:
                db.execute(select(StoredFile.key).limit(1))
        except SQLAlchemyError as exc:
            raise StorageError(f"stored files are not reachable: {exc}") from exc


@lru_cache
def get_storage() -> Storage:
    settings = get_settings()
    if settings.storage_backend == "database":
        return DatabaseStorage()
    if settings.storage_backend == "s3":
        return S3Storage(
            settings.s3_bucket,
            settings.s3_prefix,
            endpoint_url=settings.s3_endpoint_url,
            region_name=settings.s3_region,
            aws_access_key_id=settings.s3_access_key_id,
            aws_secret_access_key=settings.s3_secret_access_key,
        )
    return LocalStorage(settings.upload_dir)
