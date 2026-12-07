"""ENCRYPTION_KEY as a key ring: a key is replaced without losing what it encrypted (C-75)."""

import pytest
from cryptography.fernet import Fernet

from app.cli import main
from app.config import get_settings
from app.crypto import CryptoUnavailable, decrypt, encrypt
from app.models import ProviderConnection, User
from app.security import hash_password

OLD, NEW = Fernet.generate_key().decode(), Fernet.generate_key().decode()


@pytest.fixture
def keys(monkeypatch):
    def use(*ring: str) -> None:
        monkeypatch.setattr(get_settings(), "encryption_key", ",".join(ring))

    return use


@pytest.fixture
def stored(db, tenant, keys):
    """A connection's tokens and a person's two-step secret, encrypted under the old key."""
    keys(OLD)
    connection = ProviderConnection(
        tenant_id=tenant.id,
        merchant_id="M1",
        access_token_enc=encrypt("access"),
        refresh_token_enc=encrypt("refresh"),
    )
    person = User(
        email="two@step.test", password_hash=hash_password("pw"), mfa_secret_enc=encrypt("totp")
    )
    db.add_all([connection, person])
    db.commit()
    return connection, person


def test_the_newest_key_encrypts_and_any_key_decrypts(keys):
    keys(OLD)
    under_old = encrypt("secret")
    keys(NEW, OLD)
    under_new = encrypt("secret")
    assert decrypt(under_old) == decrypt(under_new) == "secret"
    keys(NEW)
    assert decrypt(under_new) == "secret"
    with pytest.raises(CryptoUnavailable):
        decrypt(under_old)


def test_rotating_moves_every_stored_secret_to_the_newest_key(db, stored, keys, capsys):
    connection, person = stored
    keys(NEW, OLD)
    assert main(["rotate-encryption"]) == 0
    assert "2 POS tokens and 1 two-step sign-in secrets" in capsys.readouterr().out

    db.expire_all()
    keys(NEW)  # the old key removed: everything still opens
    assert decrypt(db.get(ProviderConnection, connection.id).access_token_enc) == "access"
    assert decrypt(db.get(ProviderConnection, connection.id).refresh_token_enc) == "refresh"
    assert decrypt(db.get(User, person.id).mfa_secret_enc) == "totp"
    assert main(["rotate-encryption"]) == 0  # safe to run again


def test_a_secret_no_key_opens_changes_nothing(db, stored, keys, capsys):
    connection, person = stored
    before = db.get(User, person.id).mfa_secret_enc
    keys(NEW)  # the old key dropped too early
    assert main(["rotate-encryption"]) == 1
    assert f"nothing changed: connection {connection.id}" in capsys.readouterr().out
    db.expire_all()
    assert db.get(User, person.id).mfa_secret_enc == before
    keys(OLD)
    assert decrypt(db.get(ProviderConnection, connection.id).access_token_enc) == "access"
