"""The founder console and audited support access (T4.07, ADR-0094; ADM-FR-16, SAAS-T-10, SEC-19).

The founder is a person whose email is in `FOUNDER_EMAILS` and who has two-step sign-in. Signing
in is not enough: the console opens only after a fresh code on its own page, for 30 minutes on
that session (separate admin authentication). From there the founder can find a business, see
its subscription, jobs and sync health, retry a failed job, and enter it as support: with a
reason, for at most an hour, read-only (PD-60). Entering, leaving and retrying are written to the
business's own audit history as Vontry support; support access ends by itself at its time.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.access import OrgContext
from app.access.permissions import role_permissions
from app.access.system import requeue_job, support_session_by_id, tenant_by_id
from app.audit import record_audit
from app.config import get_settings
from app.mfa import check_code
from app.models import SupportSession, User, UserSession

log = logging.getLogger(__name__)

CONSOLE_FOR = timedelta(minutes=30)
LONGEST = timedelta(minutes=60)
SHORTEST = timedelta(minutes=5)
# What support sees inside a business: everything a Read-only member sees, nothing it changes.
SUPPORT_PERMISSIONS = role_permissions("read_only")


class SupportRefused(ValueError):
    """A support action the rules refuse; the message says why."""


def founder_emails() -> set[str]:
    return {
        email.strip().lower() for email in get_settings().founder_emails.split(",") if email.strip()
    }


def is_founder(user: User | None) -> bool:
    """A founder: listed, active, and protected by two-step sign-in."""
    return (
        user is not None
        and user.is_active
        and user.mfa_enabled_at is not None
        and user.email.lower() in founder_emails()
    )


def console_open(auth: UserSession, now: datetime | None = None) -> bool:
    now = now or datetime.now(UTC)
    return auth.founder_until is not None and now < auth.founder_until


def open_console(db: Session, auth: UserSession, user: User, code: str) -> bool:
    """A fresh two-step code opens the console on this session for 30 minutes."""
    if not is_founder(user) or not check_code(db, user, code.strip()):
        return False
    auth.founder_until = datetime.now(UTC) + CONSOLE_FOR
    db.flush()
    log.info("founder console opened by user %s", user.id)
    return True


def _audit(
    db: Session, tenant_id: int, founder: User, action: str, summary: str, **fields: object
) -> None:
    record_audit(
        db,
        OrgContext.system(tenant_id),
        action,
        summary,
        subject_type="tenant",
        subject_id=tenant_id,
        actor_user_id=founder.id,
        actor_kind="support",
        **fields,  # type: ignore[arg-type]
    )


def start_support(
    db: Session,
    auth: UserSession,
    founder: User,
    tenant_id: int,
    reason: str,
    minutes: int,
    *,
    ip: str | None = None,
) -> SupportSession:
    """Enter a business as support: a reason, a time limit, written to its history."""
    reason = reason.strip()
    if not reason:
        raise SupportRefused("Say why you need to enter the business.")
    if len(reason) > 300:
        raise SupportRefused("Keep the reason under 300 characters.")
    length = timedelta(minutes=minutes)
    if not SHORTEST <= length <= LONGEST:
        raise SupportRefused("Support access lasts between 5 and 60 minutes.")
    tenant = tenant_by_id(db, tenant_id)
    if tenant is None or tenant.deleted_at is not None:
        raise SupportRefused("No such business.")
    now = datetime.now(UTC)
    row = SupportSession(
        tenant_id=tenant.id,
        founder_user_id=founder.id,
        reason=reason,
        started_at=now,
        expires_at=now + length,
    )
    db.add(row)
    db.flush()
    auth.support_session_id = row.id
    _audit(
        db,
        tenant.id,
        founder,
        "support.access_started",
        f"Vontry support entered the business, read-only, until {row.expires_at:%H:%M} UTC: {reason}",
        after={"until": row.expires_at.isoformat(), "reason": reason},
        ip=ip,
    )
    return row


def end_support(db: Session, auth: UserSession, founder: User, *, ip: str | None = None) -> bool:
    """Leave the business now; False when not inside one."""
    row = support_session_by_id(db, auth.support_session_id) if auth.support_session_id else None
    auth.support_session_id = None
    if row is None or row.ended_at is not None:
        db.flush()
        return False
    row.ended_at = datetime.now(UTC)
    db.flush()
    _audit(
        db,
        row.tenant_id,
        founder,
        "support.access_ended",
        "Vontry support left the business",
        ip=ip,
    )
    return True


def active_support(
    db: Session, auth: UserSession, user: User, now: datetime | None = None
) -> SupportSession | None:
    """The support access this session is using, when it still may; an expired one ends here."""
    if auth.support_session_id is None:
        return None
    now = now or datetime.now(UTC)
    row = support_session_by_id(db, auth.support_session_id)
    if row is not None and row.ended_at is None and now >= row.expires_at:
        row.ended_at = row.expires_at
        _audit(
            db,
            row.tenant_id,
            user,
            "support.access_ended",
            "Vontry support access ended at its time limit",
        )
    usable = (
        row is not None
        and row.ended_at is None
        and row.founder_user_id == user.id
        and is_founder(user)
    )
    if not usable:
        auth.support_session_id = None
        # Kept even when the request itself only reads: the end belongs in the history.
        db.commit()
        return None
    return row


def support_context(row: SupportSession, founder: User) -> OrgContext:
    """The scope a support session acts in: the whole business, read-only."""
    return OrgContext(tenant_id=row.tenant_id, user_id=founder.id, permissions=SUPPORT_PERMISSIONS)


def retry_job(
    db: Session, founder: User, tenant_id: int, job_id: int, *, ip: str | None = None
) -> bool:
    """Run a failed job again, written to the business's history; False when it is not dead."""
    job = requeue_job(db, tenant_id, job_id)
    if job is None:
        return False
    _audit(
        db,
        tenant_id,
        founder,
        "support.job_retried",
        f"Vontry support ran a failed job again: {job.kind}",
        after={"job": job.id, "kind": job.kind},
        ip=ip,
    )
    return True
