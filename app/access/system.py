"""The only queries that cross organizations, each named for the one job that needs it (C-33).

Signing in, routing a provider's webhook or a Stripe event to its account, and the scheduler's
per-organization loops start before any OrgContext exists. Everything they find is then worked
on through an OrgContext for that one organization.
"""

from __future__ import annotations

from collections.abc import Collection
from datetime import UTC, datetime, timedelta
from typing import Any, cast

from sqlalchemy import Delete, Select, delete, func, or_, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from app.db import Base
from app.models import (
    AuthToken,
    DataExport,
    Document,
    EmailLog,
    ExceptionRecord,
    FounderAlert,
    Heartbeat,
    Invitation,
    Job,
    Membership,
    ProviderConnection,
    SubscriptionStatus,
    SupportSession,
    SyncRun,
    SyncStatus,
    Tenant,
    User,
    UserSession,
    WebhookEvent,
)
from app.transform.integrity import EVENT_STALE, BusinessHealth


def user_by_email(db: Session, email: str) -> User | None:
    """The account an email signs in to."""
    return db.scalars(select(User).where(User.email == email.strip().lower())).first()


def invitation_by_token_hash(db: Session, token_hash: str) -> Invitation | None:
    """The invitation an emailed link names. Crosses organizations: the person following the
    link has no membership yet, so nothing else can say which business it is for."""
    return db.scalars(select(Invitation).where(Invitation.token_hash == token_hash)).first()


def memberships_of(db: Session, user_id: int) -> list[tuple[Membership, str]]:
    """The businesses a person may act for, oldest membership first, each with its name.

    Crosses organizations by nature: it is how a signed-in person picks one (SAAS-A-09).
    """
    rows = db.execute(
        select(Membership, Tenant.name)
        .join(Tenant, Tenant.id == Membership.tenant_id)
        .where(Membership.user_id == user_id, Membership.status == "active")
        .order_by(Membership.id)
    )
    return [(membership, name) for membership, name in rows]


def businesses_ever_joined(db: Session, user_id: int) -> list[int]:
    """Every business a person ever had a membership in, active or not, for recording that
    their account was erased (C-78)."""
    return list(
        db.scalars(
            select(Membership.tenant_id)
            .where(Membership.user_id == user_id)
            .distinct()
            .order_by(Membership.tenant_id)
        )
    )


def redact_email_log(db: Session, address: str, replacement: str) -> int:
    """Replace an address in every business's log of sent email (C-78)."""
    result = db.execute(
        update(EmailLog)
        .where(func.lower(EmailLog.to_email) == address.strip().lower())
        .values(to_email=replacement)
    )
    return int(getattr(result, "rowcount", 0) or 0)


def connection_for_merchant(
    db: Session, provider: str, merchant_id: str
) -> ProviderConnection | None:
    """The active connection a provider's webhook names by merchant: one at most (ADR-0076)."""
    return db.scalars(
        select(ProviderConnection).where(
            ProviderConnection.provider == provider,
            ProviderConnection.merchant_id == merchant_id,
            ProviderConnection.status == "active",
        )
    ).first()


def connected_tenant_ids(db: Session) -> list[int]:
    """Organizations with an active provider connection, for the scheduled sync."""
    return list(
        db.scalars(
            select(ProviderConnection.tenant_id).where(ProviderConnection.status == "active")
        )
    )


def connections_with_tokens(db: Session) -> list[ProviderConnection]:
    """Every connection holding an encrypted token, whatever its business or status, for
    re-encrypting under a new key (C-75)."""
    return list(
        db.scalars(
            select(ProviderConnection)
            .where(
                or_(
                    ProviderConnection.access_token_enc.is_not(None),
                    ProviderConnection.refresh_token_enc.is_not(None),
                )
            )
            .order_by(ProviderConnection.id)
        )
    )


def ended_connections(db: Session, ended_by: datetime) -> list[ProviderConnection]:
    """Connections, of any business, that ended by the given moment and still hold what was copied
    from the POS, for the deletion sweep (C-82, ADR-0107)."""
    return list(
        db.scalars(
            select(ProviderConnection)
            .where(
                ProviderConnection.status != "active",
                ProviderConnection.ended_at <= ended_by,
                ProviderConnection.copies_deleted_at.is_(None),
            )
            .order_by(ProviderConnection.id)
        )
    )


def users_with_two_step(db: Session) -> list[User]:
    """Every account holding a two-step sign-in secret, for re-encrypting it (C-75)."""
    return list(db.scalars(select(User).where(User.mfa_secret_enc.is_not(None)).order_by(User.id)))


def subscribed_tenants(db: Session) -> list[Tenant]:
    """Every organization, for the nightly and weekly jobs. A lapsed one stays read-only and
    keeps being evaluated (E-07); what it may receive is decided by `allows()`."""
    return list(db.scalars(select(Tenant).order_by(Tenant.id)))


def expired_exports(db: Session, now: datetime) -> list[DataExport]:
    """Every business's exports whose download time is over, for the nightly sweep (T4.05)."""
    return list(
        db.scalars(
            select(DataExport).where(DataExport.status == "ready", DataExport.expires_at <= now)
        )
    )


def kept_photos(db: Session, uploaded_before: datetime) -> list[Document]:
    """Every business's invoice photos still kept and uploaded before then, for C-48's sweep."""
    return list(
        db.scalars(
            select(Document)
            .where(Document.photo_deleted_at.is_(None), Document.uploaded_at <= uploaded_before)
            .order_by(Document.id)
        )
    )


def _deleted(db: Session, statement: Delete) -> int:
    return cast("CursorResult[Any]", db.execute(statement)).rowcount


def lapsed_tenants(db: Session) -> list[Tenant]:
    """Businesses without full access and with no deletion scheduled, for the retention sweep."""
    return list(
        db.scalars(
            select(Tenant).where(
                Tenant.deleted_at.is_(None),
                Tenant.deletion_due_at.is_(None),
                Tenant.subscription_status.in_(
                    [
                        SubscriptionStatus.EXPIRED,
                        SubscriptionStatus.CANCELED,
                        SubscriptionStatus.PAUSED,
                        SubscriptionStatus.PAST_DUE,
                    ]
                ),
            )
        )
    )


def erase_business(db: Session, tenant_id: int) -> dict[str, int]:
    """Delete every row a business owns, children before parents; the people whose only business
    it was go with it (SAAS-D-05). The business's own row is left for the caller to empty.

    Only `app/deletion.py` calls this, once a deletion has fallen due (T4.06, ADR-0093).
    """
    memberships = select(Membership.id).where(Membership.tenant_id == tenant_id)
    members = select(Membership.user_id).where(Membership.tenant_id == tenant_id)
    elsewhere = select(Membership.user_id).where(Membership.tenant_id != tenant_id)
    only_here = list(
        db.scalars(select(User.id).where(User.id.in_(members), User.id.not_in(elsewhere)))
    )
    counts: dict[str, int] = {}
    counts["sessions"] = _deleted(
        db,
        delete(UserSession).where(
            or_(UserSession.membership_id.in_(memberships), UserSession.user_id.in_(only_here))
        ),
    )
    counts["auth_tokens"] = _deleted(db, delete(AuthToken).where(AuthToken.user_id.in_(only_here)))
    # Sessions elsewhere that were using support access to this business let go of it (T4.07).
    visits = select(SupportSession.id).where(SupportSession.tenant_id == tenant_id)
    db.execute(
        update(UserSession)
        .where(UserSession.support_session_id.in_(visits))
        .values(support_session_id=None)
    )
    for table in reversed(Base.metadata.sorted_tables):
        if table.name in ("users", "tenants") or "tenant_id" not in table.c:
            continue
        counts[table.name] = _deleted(db, delete(table).where(table.c.tenant_id == tenant_id))
    counts["users"] = _deleted(db, delete(User).where(User.id.in_(only_here)))
    db.flush()
    return counts


def find_tenants(db: Session, query: str, limit: int = 25) -> list[Tenant]:
    """Businesses matching a name, an id, or a member's email, for the founder console (T4.07)."""
    text = query.strip()
    if not text:
        return []
    conditions: list[Any] = [Tenant.name.ilike(f"%{text}%")]
    if text.isdigit():
        conditions.append(Tenant.id == int(text))
    if "@" in text:
        members = (
            select(Membership.tenant_id)
            .join(User, User.id == Membership.user_id)
            .where(User.email.ilike(f"%{text}%"))
        )
        conditions.append(Tenant.id.in_(members))
    return list(db.scalars(select(Tenant).where(or_(*conditions)).order_by(Tenant.id).limit(limit)))


def support_session_by_id(db: Session, ident: int) -> SupportSession | None:
    """A support session by id, whatever business it is in (T4.07)."""
    return db.get(SupportSession, ident)


def requeue_job(db: Session, tenant_id: int, job_id: int) -> Job | None:
    """Run a dead job of this business again from the start; None when there is no such job."""
    job = db.scalars(
        select(Job).where(Job.id == job_id, Job.tenant_id == tenant_id, Job.status == "dead")
    ).first()
    if job is None:
        return None
    job.status, job.attempts, job.run_at = "pending", 0, datetime.now(UTC)
    job.locked_at = job.locked_by = None
    db.flush()
    return job


def integrity(db: Session, now: datetime) -> list[BusinessHealth]:
    """Every live business's integrity figures, for the founder (T4.10, OBS-05)."""

    def per_tenant(query: Select[Any, Any]) -> dict[int, Any]:
        return {tenant_id: value for tenant_id, value in db.execute(query)}

    connected = set(
        db.scalars(
            select(ProviderConnection.tenant_id).where(ProviderConnection.status == "active")
        )
    )
    last_good = per_tenant(
        select(SyncRun.tenant_id, func.max(SyncRun.finished_at))
        .where(SyncRun.status == SyncStatus.SUCCESS)
        .group_by(SyncRun.tenant_id)
    )
    waiting = per_tenant(
        select(WebhookEvent.tenant_id, func.count())
        .where(
            WebhookEvent.status == "received",
            WebhookEvent.received_at < now - EVENT_STALE,
            WebhookEvent.tenant_id.is_not(None),
        )
        .group_by(WebhookEvent.tenant_id)
    )
    dead = per_tenant(
        select(Job.tenant_id, func.count()).where(Job.status == "dead").group_by(Job.tenant_id)
    )
    drift = per_tenant(
        select(ExceptionRecord.tenant_id, func.count())
        .where(ExceptionRecord.type == "balance_drift", ExceptionRecord.status == "open")
        .group_by(ExceptionRecord.tenant_id)
    )
    # Acknowledged ones too: only the founder can cancel and refund it (RUNBOOKS §8).
    second = per_tenant(
        select(ExceptionRecord.tenant_id, func.count())
        .where(
            ExceptionRecord.type == "second_subscription",
            ExceptionRecord.status.in_(("open", "acknowledged")),
        )
        .group_by(ExceptionRecord.tenant_id)
    )
    read = per_tenant(
        select(Job.tenant_id, func.count())
        .where(Job.kind == "extract_document", Job.created_at >= now - timedelta(hours=24))
        .group_by(Job.tenant_id)
    )
    return [
        BusinessHealth(
            tenant_id=tenant.id,
            name=tenant.name,
            connected=tenant.id in connected,
            last_good_sync=last_good.get(tenant.id),
            unprocessed_events=waiting.get(tenant.id, 0),
            dead_jobs=dead.get(tenant.id, 0),
            drift=drift.get(tenant.id, 0),
            invoices_today=read.get(tenant.id, 0),
            second_subscriptions=second.get(tenant.id, 0),
        )
        for tenant in db.scalars(
            select(Tenant).where(Tenant.deleted_at.is_(None)).order_by(Tenant.id)
        )
    ]


def beat(db: Session, name: str, now: datetime) -> None:
    """A background process says it is alive (T4.10, OBS-03)."""
    row = db.get(Heartbeat, name)
    if row is None:
        db.add(Heartbeat(name=name, beat_at=now))
    else:
        row.beat_at = now
    db.flush()


def last_beat(db: Session, name: str) -> datetime | None:
    row = db.get(Heartbeat, name)
    return row.beat_at if row is not None else None


def last_founder_alert(db: Session) -> FounderAlert | None:
    return db.scalars(select(FounderAlert).order_by(FounderAlert.id.desc())).first()


def record_founder_alert(db: Session, fingerprint: str, lines: str, now: datetime) -> None:
    db.add(FounderAlert(fingerprint=fingerprint, lines=lines, sent_at=now))
    db.flush()


def trialing_tenants(db: Session) -> list[Tenant]:
    """Every organization in its trial, so trials end on their date."""
    return list(
        db.scalars(select(Tenant).where(Tenant.subscription_status == SubscriptionStatus.TRIALING))
    )


def tenant_by_id(db: Session, tenant_id: int) -> Tenant | None:
    """The organization a Stripe event names by our own id."""
    return db.get(Tenant, tenant_id)


def tenant_by_stripe_id(
    db: Session, *, subscription_id: str = "", customer_id: str = ""
) -> Tenant | None:
    """The organization holding a Stripe subscription or customer id."""
    if subscription_id:
        return db.scalars(
            select(Tenant).where(Tenant.stripe_subscription_id == subscription_id)
        ).first()
    if customer_id:
        return db.scalars(select(Tenant).where(Tenant.stripe_customer_id == customer_id)).first()
    return None


def next_due_job(db: Session, now: datetime, served: Collection[int] = ()) -> Job | None:
    """The oldest job due to run, locked for this worker, from an organization not yet served
    this round, so one business's backlog cannot starve the others (SCL-03). Crosses
    organizations: the worker serves them all. Rows another worker holds are skipped."""
    query = select(Job).where(Job.status == "pending", Job.run_at <= now)
    if served:
        query = query.where(Job.tenant_id.not_in(sorted(served)))
    return db.scalars(
        query.order_by(Job.run_at, Job.id)
        .limit(1)
        .with_for_update(skip_locked=True)
        .execution_options(populate_existing=True)
    ).first()


def abandoned_jobs(db: Session, started_before: datetime) -> list[Job]:
    """Jobs left running by a worker that stopped mid-way, across organizations."""
    return list(
        db.scalars(
            select(Job)
            .where(Job.status == "running", Job.locked_at < started_before)
            .with_for_update(skip_locked=True)
        )
    )
