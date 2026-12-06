"""Secrets kept encrypted at rest with the application key ring (ENCRYPTION_KEY, Fernet).

`ENCRYPTION_KEY` holds one key, or several separated by commas, newest first (C-75, ADR-0102):
the newest encrypts and any of them decrypts, so a key is replaced without losing what it
encrypted: add the new key in front, run `rotate_stored_secrets()` (`python -m app.cli
rotate-encryption`), then remove the old key.
"""

from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from sqlalchemy.orm import Session

from app.config import get_settings


class CryptoUnavailable(RuntimeError):
    """No key to encrypt with, or a stored value none of the keys can open."""


def ring(value: str) -> list[str]:
    """The keys in a setting's value, newest first."""
    return [key.strip() for key in value.split(",") if key.strip()]


def _fernet() -> MultiFernet:
    keys = ring(get_settings().encryption_key)
    if not keys:
        raise CryptoUnavailable("ENCRYPTION_KEY is not set")
    return MultiFernet([Fernet(key.encode()) for key in keys])


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    try:
        return _fernet().decrypt(value.encode()).decode()
    except InvalidToken as exc:
        raise CryptoUnavailable(
            "a stored secret could not be decrypted; was its key removed from ENCRYPTION_KEY?"
        ) from exc


def rotate(value: str) -> str:
    """The same secret, encrypted under the newest key."""
    try:
        return _fernet().rotate(value.encode()).decode()
    except InvalidToken as exc:
        raise CryptoUnavailable(
            "a stored secret could not be decrypted; was its key removed from ENCRYPTION_KEY?"
        ) from exc


def rotate_stored_secrets(db: Session) -> dict[str, int]:
    """Re-encrypt every stored secret under the newest key: POS tokens and two-step sign-in
    secrets. All or nothing: one secret no key opens raises, and the caller rolls back."""
    from app.access.system import connections_with_tokens, users_with_two_step

    counts = {"pos_tokens": 0, "two_step_secrets": 0}
    for connection in connections_with_tokens(db):
        for field in ("access_token_enc", "refresh_token_enc"):
            stored = getattr(connection, field)
            if stored:
                try:
                    setattr(connection, field, rotate(stored))
                except CryptoUnavailable as exc:
                    raise CryptoUnavailable(f"connection {connection.id}: {exc}") from exc
                counts["pos_tokens"] += 1
    for user in users_with_two_step(db):
        try:
            user.mfa_secret_enc = rotate(user.mfa_secret_enc or "")
        except CryptoUnavailable as exc:
            raise CryptoUnavailable(f"user {user.id}: {exc}") from exc
        counts["two_step_secrets"] += 1
    return counts
