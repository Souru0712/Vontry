"""A person's own account is erased at their request; the business's records stay (C-78)."""

from datetime import UTC, datetime

from sqlalchemy import select

from app.access import OrgContext
from app.access.system import user_by_email
from app.audit import record_audit
from app.cli import main
from app.crypto import encrypt
from app.db import SessionLocal
from app.forget import placeholder
from app.models import AuditEvent, EmailLog, Membership, Tenant, User
from app.notify.email import suppress, suppression
from tests.test_audit import OWNER, browser, corner, member, user_id  # noqa: F401

LEE = "lee@example.test"


def test_a_member_is_refused_until_their_business_removes_them(corner, capsys):  # noqa: F811
    _, clients = corner
    member(clients, LEE, "manager")
    assert main(["forget-person", "--email", LEE]) == 1
    assert "still a member of Corner Cafe" in capsys.readouterr().out
    with SessionLocal() as db:
        assert user_by_email(db, LEE).is_active


def test_an_unknown_address_changes_nothing(corner, capsys):  # noqa: F811
    assert main(["forget-person", "--email", "nobody@example.test"]) == 1
    assert "no account uses that address" in capsys.readouterr().out


def test_a_removed_member_is_erased_and_named_a_former_member(corner, capsys):  # noqa: F811
    owner, clients = corner
    member(clients, LEE, "manager")
    lee = user_id(LEE)
    with SessionLocal() as db:
        tenant = db.scalars(select(Tenant)).one()
        person = db.get(User, lee)
        person.mfa_secret_enc, person.mfa_enabled_at = encrypt("totp"), datetime.now(UTC)
        record_audit(
            db,
            OrgContext.system(tenant.id),
            "settings.business",
            "Changed the opening hours",
            subject_type="tenant",
            actor_user_id=lee,
        )
        db.add(EmailLog(tenant_id=tenant.id, to_email=LEE, subject="Invitation", kind="invite"))
        suppress(db, LEE, "bounced")
        membership = db.scalars(select(Membership).where(Membership.user_id == lee)).one()
        db.commit()
    owner.post(f"/app/team/{membership.id}/remove")

    assert main(["forget-person", "--email", LEE]) == 0
    assert f"user {lee} erased; recorded in 1 businesses' history" in capsys.readouterr().out

    with SessionLocal() as db:
        person = db.get(User, lee)
        assert person.email == placeholder(lee) and not person.is_active
        assert person.mfa_secret_enc is None and person.password_hash == "!"
        assert LEE not in db.scalars(select(EmailLog.to_email)).all()
        assert suppression(db, LEE) is None
        (erased,) = db.scalars(
            select(AuditEvent).where(AuditEvent.action == "team.member_forgotten")
        ).all()
        assert erased.actor_kind == "system" and erased.subject_id == lee

    stranger = browser()
    clients.append(stranger)
    tried = stranger.post(
        "/login", data={"email": LEE, "password": OWNER["password"]}, follow_redirects=False
    )
    assert tried.status_code != 303  # the old password opens nothing

    history = owner.get("/app/audit").text
    assert "Changed the opening hours" in history and "A former member" in history
    assert "forgotten.invalid" not in history
    assert "Erased a former member" in history
    # The business's own record of removing them keeps what it said (the privacy page).
    assert f"Removed {LEE}" in history

    newcomer = browser()
    clients.append(newcomer)
    newcomer.post(
        "/signup",
        data={
            "accept_terms": "on",
            "business_name": "Lee's Place",
            "email": LEE,
            "password": "another-good-password",
        },
    )
    with SessionLocal() as db:
        assert user_by_email(db, LEE).id != lee  # the address is free again
