"""Links that open sign-up (C-127, T4.19).

A business starts with a consultation. Once a plan is agreed, the founder makes a link for one
email address and one plan (`/founder/signup-links`, or `app.cli signup-link`) and sends it
themselves. It works once, for seven days, and only the token's hash is stored.

A row lives only while its link could still be used: signing up, withdrawing and expiry delete it,
so the address of someone who never became a customer is not kept. Links belong to no business yet,
so this module reads them directly, as `app/plans.py` reads plans.
"""

from __future__ import annotations

import hashlib
import logging
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any, cast

from sqlalchemy import Delete, delete, select
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import SignupLink
from app.plans import sellable
from app.security import email_taken
from app.transform.team import TeamRuleError, invitee_email

log = logging.getLogger(__name__)

LIFETIME = timedelta(days=7)


class LinkRefused(ValueError):
    """A link that cannot be made; the message says why."""


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _deleted(db: Session, statement: Delete) -> int:
    return cast(CursorResult[Any], db.execute(statement)).rowcount


def make_link(
    db: Session, email: str, plan_code: str, *, by_user_id: int | None = None
) -> tuple[SignupLink, str]:
    """A new link and its address, which is shown once and never stored. An earlier link for the
    same email address stops working. `by_user_id` is None from the server's command line."""
    try:
        email = invitee_email(email)
    except TeamRuleError as exc:
        raise LinkRefused(str(exc)) from exc
    plan = sellable(db, plan_code)
    if plan is None:
        raise LinkRefused("Pick a plan.")
    if email_taken(db, email):
        raise LinkRefused("That email address already has an account.")
    db.execute(delete(SignupLink).where(SignupLink.email == email))
    now = datetime.now(UTC)
    token = secrets.token_urlsafe(32)
    link = SignupLink(
        email=email,
        plan_id=plan.id,
        token_hash=_hash(token),
        created_at=now,
        expires_at=now + LIFETIME,
    )
    db.add(link)
    db.flush()
    log.info("sign-up link %s made for %s by user %s", link.id, plan.code, by_user_id or "cli")
    return link, f"{get_settings().app_base_url.rstrip('/')}/signup?token={token}"


def live_link(db: Session, token: str) -> SignupLink | None:
    """The link a token opens, or None: unknown, used, withdrawn and expired look the same."""
    if not token:
        return None
    return db.scalars(
        select(SignupLink).where(
            SignupLink.token_hash == _hash(token), SignupLink.expires_at > datetime.now(UTC)
        )
    ).first()


def open_links(db: Session) -> list[SignupLink]:
    """Links that still work, newest first."""
    return list(
        db.scalars(
            select(SignupLink)
            .where(SignupLink.expires_at > datetime.now(UTC))
            .order_by(SignupLink.id.desc())
        )
    )


def spend(db: Session, link_id: int) -> bool:
    """Use a link up, or withdraw it. False when it is gone already: of two sign-ups with one link
    at the same moment, the second waits for the first and is refused."""
    return _deleted(db, delete(SignupLink).where(SignupLink.id == link_id)) == 1


def delete_expired(db: Session) -> int:
    return _deleted(db, delete(SignupLink).where(SignupLink.expires_at <= datetime.now(UTC)))
