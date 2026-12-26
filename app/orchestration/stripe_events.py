"""Stripe's side of the subscription, translated into ours.

Stripe is the record of what was paid; app/entitlements.py is the record of what that buys. This
module is the join between them, and the only place that reads a Stripe payload.

Every handler is safe to run twice, because Stripe retries, and events arrive out of order often
enough to matter: an older `updated` landing after a `deleted` would otherwise bring a canceled
subscription back to life.

A business follows one subscription, `tenant.stripe_subscription_id`. An event about another one
never changes it while its own is live: Stripe is asked what the other is now, and one that can
still charge is raised to a person, and followed if the business's own ends (ADR-0113).
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.access import OrgContext
from app.access.system import tenant_by_id, tenant_by_stripe_id
from app.audit import record_audit
from app.billing import other_subscriptions, plain, stripe_client
from app.entitlements import grace_days, has_live_subscription
from app.exceptions import apply_findings
from app.models import SubscriptionStatus, Tenant
from app.orchestration.subscriptions import (
    apply_location_limit,
    change_plan,
    end_subscription,
    lock_business,
    mark_past_due,
    start_subscription,
)
from app.plans import plan_by_code, plan_for_price, plan_of
from app.transform.exceptions import Finding

log = logging.getLogger(__name__)

# Stripe's subscription statuses, in our words. Anything unknown is treated as lapsed rather
# than as paid: the safe direction when we are unsure is read-only, not free Pro. `incomplete` is
# not here: a subscription still waiting for its first payment changes nothing (C-123).
STATUS_MAP = {
    "trialing": SubscriptionStatus.TRIALING,
    "active": SubscriptionStatus.ACTIVE,
    "past_due": SubscriptionStatus.PAST_DUE,
    "unpaid": SubscriptionStatus.PAST_DUE,
    "paused": SubscriptionStatus.PAUSED,
    "canceled": SubscriptionStatus.CANCELED,
    "incomplete_expired": SubscriptionStatus.CANCELED,
}

HANDLED = (
    "checkout.session.completed",
    "customer.subscription.created",
    "customer.subscription.updated",
    "customer.subscription.deleted",
    "customer.subscription.paused",
    "customer.subscription.resumed",
    "invoice.payment_failed",
    "invoice.payment_succeeded",
)


def _moment(value: Any) -> datetime | None:
    """Stripe sends seconds since the epoch."""
    if not value:
        return None
    try:
        return datetime.fromtimestamp(int(value), tz=UTC)
    except (TypeError, ValueError, OSError):
        return None


def _period(subscription: dict) -> tuple[datetime | None, datetime | None]:
    """The billing period: on the subscription's item since Stripe API 2025-03-31, on the
    subscription itself before (found in the T4.04 run)."""
    items = ((subscription.get("items") or {}).get("data")) or []
    item = items[0] if items else {}
    start = subscription.get("current_period_start") or item.get("current_period_start")
    end = subscription.get("current_period_end") or item.get("current_period_end")
    return _moment(start), _moment(end)


def _invoice_period(invoice: dict) -> tuple[datetime | None, datetime | None]:
    """The period an invoice pays for, from its lines. The invoice's own period_start and
    period_end are when it gathered items: for a subscription invoice, the moment it was made
    (found in the T4.04 run)."""
    lines = ((invoice.get("lines") or {}).get("data")) or []
    periods = [line.get("period") or {} for line in lines]
    dated = [period for period in periods if period.get("end")]
    if not dated:
        return None, None
    latest = max(dated, key=lambda period: int(period["end"]))
    return _moment(latest.get("start")), _moment(latest["end"])


def _subscription_plan(db: Session, subscription: dict) -> str | None:
    """The catalogue plan whose provider price the subscription is for (E-03)."""
    items = ((subscription.get("items") or {}).get("data")) or []
    for item in items:
        price = (item.get("price") or {}).get("id")
        plan = plan_for_price(db, price)
        if plan is not None:
            return plan.code
        if price:
            log.warning("stripe price %s is not one of ours", price)
    return None


def _tenant_for(db: Session, payload: dict, event: dict) -> Tenant | None:
    """Find the account an event belongs to: by reference first, then by the ids we stored."""
    metadata = payload.get("metadata") or {}
    reference = metadata.get("tenant_id") or payload.get("client_reference_id")
    if reference:
        tenant = tenant_by_id(db, int(reference))
        if tenant:
            return tenant

    for key, value in (
        ("subscription_id", payload.get("subscription") or payload.get("id")),
        ("customer_id", payload.get("customer")),
    ):
        if not value or not isinstance(value, str):
            continue
        tenant = tenant_by_stripe_id(db, **{key: value})
        if tenant:
            return tenant

    log.warning("stripe %s names no account we know", event.get("type"))
    return None


def _is_stale(tenant: Tenant, event: dict) -> bool:
    """Drop an event older than the last one applied to this account."""
    created = _moment(event.get("created"))
    seen = tenant.stripe_event_at
    if created is None or seen is None:
        return False
    return created < seen


def _mark_seen(tenant: Tenant, event: dict) -> None:
    created = _moment(event.get("created"))
    if created:
        tenant.stripe_event_at = created


def apply_subscription(db: Session, tenant: Tenant, subscription: dict) -> str:
    """Bring the account in line with one Stripe subscription object."""
    status = STATUS_MAP.get(subscription.get("status") or "", SubscriptionStatus.EXPIRED)
    plan = _subscription_plan(db, subscription) or plan_of(tenant).code
    period_start, period_end = _period(subscription)

    if status in (SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING):
        start_subscription(
            db,
            tenant,
            plan,
            subscription_id=subscription.get("id"),
            customer_id=subscription.get("customer"),
            period_start=period_start,
            period_end=period_end,
        )
        # A Stripe trial is still a trial: it ends when Stripe says, not 30 days from signup.
        if status is SubscriptionStatus.TRIALING:
            tenant.subscription_status = SubscriptionStatus.TRIALING
            tenant.trial_ends_at = _moment(subscription.get("trial_end")) or tenant.trial_ends_at
    elif status is SubscriptionStatus.PAST_DUE:
        change_plan(db, tenant, plan)
        tenant.current_period_end = period_end or tenant.current_period_end
        mark_past_due(db, tenant)
        if subscription.get("status") == "unpaid":
            # Stripe has stopped retrying the card: no grace is left, so read-only (SAAS §3).
            spent = datetime.now(UTC) - timedelta(days=grace_days())
            if tenant.past_due_since is None or tenant.past_due_since > spent:
                tenant.past_due_since = spent
    else:
        tenant.current_period_end = period_end or tenant.current_period_end
        end_subscription(db, tenant, status)

    # Cancelled in the portal: paid to the end, then over. Stripe API 2025+ sets `cancel_at`;
    # older versions `cancel_at_period_end`. Resuming clears both (found in the T4.04 run).
    ends = _moment(subscription.get("cancel_at"))
    if ends is None and subscription.get("cancel_at_period_end"):
        ends = period_end
    tenant.subscription_ends_at = ends if status not in ENDED else None
    _record_ids(tenant, subscription)
    apply_location_limit(db, tenant)
    db.flush()
    return status.value


def _record_ids(tenant: Tenant, subscription: dict) -> None:
    """Which Stripe subscription is the business's, whose customer it is and what it bills. The
    customer comes with it: without one the portal, the way to change a live one, cannot open."""
    tenant.stripe_subscription_id = subscription.get("id") or tenant.stripe_subscription_id
    tenant.stripe_customer_id = subscription.get("customer") or tenant.stripe_customer_id
    # The one item a plan is billed through, and how many units Stripe bills (T4.02).
    items = ((subscription.get("items") or {}).get("data")) or []
    if items:
        tenant.stripe_subscription_item_id = (
            items[0].get("id") or tenant.stripe_subscription_item_id
        )
        if items[0].get("quantity") is not None:
            tenant.billed_quantity = int(items[0]["quantity"])


def _plan_state(tenant: Tenant) -> dict:
    return {
        "plan": plan_of(tenant).code,
        "status": getattr(tenant.subscription_status, "value", tenant.subscription_status),
    }


ENDED = (SubscriptionStatus.CANCELED, SubscriptionStatus.PAUSED, SubscriptionStatus.EXPIRED)


def _invoice_subscription(invoice: dict) -> str | None:
    """The subscription an invoice bills: under `parent` since Stripe API 2025-03-31."""
    named = invoice.get("subscription")
    if not isinstance(named, str):
        details = ((invoice.get("parent") or {}).get("subscription_details")) or {}
        named = details.get("subscription")
    return named if isinstance(named, str) else None


def _invoice_ignored(tenant: Tenant, invoice: dict) -> str | None:
    """Why an invoice event must not touch the account, if it must not. Stripe's last retry fails
    in the same second it cancels, and its event may arrive after the cancellation: it must not
    reopen a grace period (found in the T4.04 run). Only the subscription's own events end or
    restart one. A declined first payment starts no grace: its subscription is not followed."""
    billed = _invoice_subscription(invoice)
    if billed and billed != tenant.stripe_subscription_id:
        return "another subscription's invoice"
    if tenant.subscription_status in ENDED:
        return "subscription ended"
    return None


def _subscription_named(kind: str, payload: dict) -> str | None:
    """The subscription a checkout or a subscription event is about."""
    if kind.startswith("customer.subscription."):
        named = payload.get("id")
    elif kind == "checkout.session.completed":
        named = payload.get("subscription")
        if isinstance(named, dict):
            named = named.get("id")
    else:
        return None
    return named if isinstance(named, str) else None


def is_over(subscription: dict) -> bool:
    """Whether a Stripe subscription has ended for good; a status we do not know has not."""
    return STATUS_MAP.get(subscription.get("status") or "") is SubscriptionStatus.CANCELED


def _never_began(tenant: Tenant, subscription: dict) -> bool:
    """Whether a subscription says nothing about the business (C-123): its first payment has not
    gone through, or it is over and the business never followed it. Access follows a payment, not
    an attempt: a declined card neither opens a lapsed business nor ends a trial."""
    if subscription.get("status") == "incomplete":
        return True
    return is_over(subscription) and subscription.get("id") != tenant.stripe_subscription_id


def _may_charge(subscription: dict) -> bool:
    """Whether it can still charge someone: not over, nor waiting for a first payment, which
    Stripe never takes on its own."""
    return not is_over(subscription) and subscription.get("status") != "incomplete"


def _now_at_stripe(subscription_id: str) -> dict | None:
    """The subscription as Stripe has it now, whatever order its events came in (SAAS-B-04). When
    Stripe cannot say, the event fails, and Stripe sends it again."""
    try:
        return plain(stripe_client().Subscription.retrieve(subscription_id))
    except Exception as exc:
        if getattr(exc, "code", None) != "resource_missing":
            raise
        return None


def _settle_others(db: Session, tenant: Tenant, named: str | None = None) -> bool:
    """Look again at the business's other subscriptions, `named` among them. Each that can still
    charge is raised to a person; but once the business has no live one of its own, the first of
    them becomes it. True when the business changed subscription."""
    org = OrgContext.system(tenant.id)
    ids = dict.fromkeys(other_subscriptions(db, org) + ([named] if named else []))
    found = [_now_at_stripe(other) for other in ids if other != tenant.stripe_subscription_id]
    others = [subscription for subscription in found if subscription and _may_charge(subscription)]
    taken = bool(others) and not has_live_subscription(tenant)
    if taken:
        ended = tenant.stripe_subscription_id
        apply_subscription(db, tenant, others.pop(0))
        record_audit(
            db,
            org,
            "billing.subscription_followed",
            "The other Stripe subscription became the business's own",
            subject_type="subscription",
            subject_id=tenant.id,
            before={"subscription": ended},
            after={"subscription": tenant.stripe_subscription_id},
        )
    findings = [
        Finding(
            type="second_subscription",
            subject_type="subscription",
            subject_id=other["id"],
            title=(
                f"Stripe has a second subscription for this business, {other['id']} "
                f"({other.get('status')}), beside {tenant.stripe_subscription_id}. "
                "The business may be paying twice."
            ),
        )
        for other in others
    ]
    apply_findings(db, org, findings, frozenset({"second_subscription"}))
    for finding in findings:
        log.warning("tenant %s has a second subscription %s", tenant.id, finding.subject_id)
    return taken


def _record_plan_change(db: Session, tenant: Tenant, was: dict) -> None:
    """Stripe acted, not a member: the product records it as the system (SEC-14)."""
    now = _plan_state(tenant)
    if now == was:
        return
    record_audit(
        db,
        OrgContext.system(tenant.id),
        "billing.subscription_changed",
        f"Plan {was['plan']} ({was['status']}) became {now['plan']} ({now['status']})",
        subject_type="subscription",
        subject_id=tenant.id,
        before=was,
        after=now,
    )


def handle_event(db: Session, event: dict) -> dict:
    """Apply one Stripe event. Returns what was done, for the log and for the tests."""
    kind = event.get("type") or ""
    payload = ((event.get("data") or {}).get("object")) or {}

    if kind not in HANDLED:
        return {"ignored": kind}

    tenant = _tenant_for(db, payload, event)
    if tenant is None:
        # Not an error worth retrying: Stripe will keep sending it either way.
        return {"ignored": "unknown account"}
    lock_business(db, tenant)
    was = _plan_state(tenant)
    stale = _is_stale(tenant, event)
    named = _subscription_named(kind, payload)
    if (
        named
        and named != tenant.stripe_subscription_id
        and (stale or has_live_subscription(tenant))
    ):
        # Another subscription's event, or one too old to say what a new subscription is now.
        taken = _settle_others(db, tenant, named)
        _record_plan_change(db, tenant, was)
        db.flush()
        log.info("stripe %s for tenant %s is about subscription %s", kind, tenant.id, named)
        if not taken:
            return {"ignored": "another subscription", "tenant_id": tenant.id}
        return {
            "tenant_id": tenant.id,
            "event": kind,
            "status": tenant.subscription_status.value,
            "plan": plan_of(tenant).code,
        }
    if stale:
        log.info("dropped a stale stripe %s for tenant %s", kind, tenant.id)
        return {"ignored": "stale event", "tenant_id": tenant.id}
    if kind.startswith("invoice."):
        ignored = _invoice_ignored(tenant, payload)
        if ignored:
            log.info("dropped stripe %s for tenant %s: %s", kind, tenant.id, ignored)
            return {"ignored": ignored, "tenant_id": tenant.id}

    stated = payload if kind.startswith("customer.subscription.") else payload.get("subscription")
    if isinstance(stated, dict) and _never_began(tenant, stated):
        if is_over(stated):
            # An older event of it, still to come, must not bring it to life: Stripe is asked.
            _mark_seen(tenant, event)
        db.flush()
        log.info("stripe %s for tenant %s: subscription never began", kind, tenant.id)
        return {"ignored": "a subscription that never began", "tenant_id": tenant.id}

    result: dict = {"tenant_id": tenant.id, "event": kind}
    # Whether this event says what the subscription now is; only those make older ones stale.
    states_subscription = True

    if kind == "checkout.session.completed":
        # The session carries who they are; the subscription events carry what they bought.
        tenant.stripe_customer_id = payload.get("customer") or tenant.stripe_customer_id
        subscription = payload.get("subscription")
        if isinstance(subscription, dict):
            result["status"] = apply_subscription(db, tenant, subscription)
        elif payload.get("payment_status") == "unpaid":
            # A bank debit still on its way: the subscription's own events say when it begins.
            states_subscription = False
            result["status"] = tenant.subscription_status.value
        else:
            states_subscription = False
            # Stripe sends the session and the subscription's own events in the same second, in
            # any order. When the subscription's event came first it said what it is (a trial,
            # its period): the session knows less and leaves it (found in the T4.04 run).
            applied = (
                isinstance(subscription, str) and subscription == tenant.stripe_subscription_id
            )
            if isinstance(subscription, str):
                tenant.stripe_subscription_id = subscription
            plan = (payload.get("metadata") or {}).get("plan")
            if not applied and plan and plan_by_code(db, plan) is not None:
                start_subscription(
                    db,
                    tenant,
                    plan,
                    subscription_id=tenant.stripe_subscription_id,
                    customer_id=tenant.stripe_customer_id,
                )
            result["status"] = tenant.subscription_status.value
        log.info("tenant %s completed checkout", tenant.id)

    elif kind.startswith("customer.subscription."):
        if kind.endswith(".deleted"):
            tenant.current_period_end = _period(payload)[1] or tenant.current_period_end
            tenant.subscription_ends_at = None
            end_subscription(db, tenant, SubscriptionStatus.CANCELED)
            result["status"] = SubscriptionStatus.CANCELED.value
        elif kind.endswith(".paused"):
            end_subscription(db, tenant, SubscriptionStatus.PAUSED)
            result["status"] = SubscriptionStatus.PAUSED.value
        else:
            # created, updated, resumed: the payload says what it now is.
            result["status"] = apply_subscription(db, tenant, payload)
        if not has_live_subscription(tenant) and _settle_others(db, tenant):
            result["status"] = tenant.subscription_status.value
        result["plan"] = plan_of(tenant).code

    elif kind == "invoice.payment_failed":
        # The grace period runs from when the payment actually failed, not from when we got
        # round to processing the event - a retry queue must not shorten anyone's week.
        mark_past_due(db, tenant, _moment(event.get("created")))
        result["status"] = SubscriptionStatus.PAST_DUE.value

    elif kind == "invoice.payment_succeeded":
        # A retry that worked. Only the subscription's own events may change the plan.
        if tenant.subscription_status is SubscriptionStatus.PAST_DUE:
            tenant.subscription_status = SubscriptionStatus.ACTIVE
            tenant.past_due_since = None
        period_start, period_end = _invoice_period(payload)
        tenant.current_period_start = period_start or tenant.current_period_start
        tenant.current_period_end = period_end or tenant.current_period_end
        result["status"] = tenant.subscription_status.value

    _record_plan_change(db, tenant, was)
    if states_subscription:
        _mark_seen(tenant, event)
    db.flush()
    log.info("stripe %s applied to tenant %s: %s", kind, tenant.id, result.get("status"))
    return result
