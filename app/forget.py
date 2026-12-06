"""A person's own request to have their account erased (C-78, ADR-0104).

Run by a founder (`python -m app.cli forget-person --email`) once the person has confirmed the
request from the account's own address. Refused while they still belong to a business: that
business removes them first. Erases what Vontry holds about the person themself: the address,
the password, two-step sign-in, recovery codes, pending links, sessions, the address in the log
of sent email and any suppression of it. The account's row stays, emptied and inactive, so every
record pointing at it still resolves; screens name it "A former member". What a business
recorded about the person (its history, its invitations) stays the business's.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.access import OrgContext
from app.access.system import (
    businesses_ever_joined,
    memberships_of,
    redact_email_log,
    user_by_email,
)
from app.audit import record_audit
from app.mfa import disable
from app.models import AuthToken, EmailSuppression
from app.security import revoke_sessions

log = logging.getLogger(__name__)

# Never a valid password hash, so nothing signs in with it (`verify_password` answers False).
NO_PASSWORD = "!"  # noqa: S105 (a marker, not a secret)


class ForgetRefused(Exception):
    """No such account, or the person still belongs to a business."""


@dataclass(frozen=True)
class Forgotten:
    user_id: int
    businesses: int
    emails_redacted: int


def placeholder(user_id: int) -> str:
    """The address an erased account keeps: unique, and never deliverable (RFC 2606)."""
    return f"forgotten-{user_id}@forgotten.invalid"


def forget_person(db: Session, email: str) -> Forgotten:
    user = user_by_email(db, email)
    if user is None or not user.is_active:
        raise ForgetRefused("no account uses that address")
    still = memberships_of(db, user.id)
    if still:
        names = ", ".join(name for _, name in still)
        raise ForgetRefused(f"still a member of {names}: the business removes them first")

    address = user.email
    disable(db, user)
    revoke_sessions(db, user.id)
    db.execute(delete(AuthToken).where(AuthToken.user_id == user.id))
    db.execute(delete(EmailSuppression).where(EmailSuppression.email == address.lower()))
    redacted = redact_email_log(db, address, placeholder(user.id))
    user.email = placeholder(user.id)
    user.password_hash = NO_PASSWORD
    user.is_active = False
    user.email_verified_at = None
    user.wants_stock_alerts = user.wants_expiry_alerts = user.wants_weekly_report = False

    businesses = businesses_ever_joined(db, user.id)
    for tenant_id in businesses:
        record_audit(
            db,
            OrgContext.system(tenant_id),
            "team.member_forgotten",
            "Erased a former member's account at their request; their records stay, "
            "named as a former member",
            subject_type="user",
            subject_id=user.id,
        )
    log.info("user %s erased at their request (%s businesses)", user.id, len(businesses))
    return Forgotten(user.id, len(businesses), redacted)
