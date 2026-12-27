"""What a customer has paid for, decided in one place.

The pricing page is marketing; this module is the product. Every entitlement question - can they
change stock, add another location, use a capability beyond the core - is answered here, so no
route ever asks about a plan on its own (SAAS-B-09).

The shape is: account -> subscription status -> access, and account -> plan -> entitlement set
(app/plans.py, ADR-0089). Core operations need only an active subscription and are never gated
by plan (E-05, C-41); the entitlement set holds the location allowance, the capability flags
beyond the core and the usage limits, all as data.
"""

from __future__ import annotations

import enum
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import exists, select
from sqlalchemy.orm import object_session

from app.config import get_settings
from app.models import ProviderConnection, SubscriptionStatus, Tenant
from app.plans import plan_of

log = logging.getLogger(__name__)


def trial_days() -> int:
    """How long a trial runs, on the plan the business chose and without a card (C-44)."""
    return get_settings().trial_days


def grace_days() -> int:
    """Full access after a payment fails, while Stripe retries the card (C-44, SAAS-B-06)."""
    return get_settings().grace_days


class Access(str, enum.Enum):
    """How much of the product is open right now, whatever plan it is."""

    FULL = "full"
    # Everything stays visible and Square keeps syncing, but nothing can be changed.
    READ_ONLY = "read_only"


@dataclass(frozen=True)
class EntitlementSet:
    """One business's entitlements, read from its plan (E-02)."""

    plan: str
    plan_name: str
    allowed_modes: frozenset[str]
    max_locations: int | None  # None means as many as they have
    capability_flags: frozenset[str]
    limits: Mapping[str, int]


# What it means when an operation is refused. Capability flags beyond the core are named by the
# plan catalogue; one without a sentence here is refused with the generic one.
DENIAL_REASONS = {
    "inventory_write": "Your subscription has lapsed, so stock cannot be changed. Everything is still here to read.",
    "add_location": "Your plan covers no more locations. Archive one, or change plan to add another.",
    "notifications": "Your subscription has lapsed, so alerts and the weekly report are paused.",
}

# Subscription-level questions: answered by access alone, whatever the plan (E-05).
WRITING = {"inventory_write", "add_location"}
SUBSCRIPTION = WRITING | {"notifications"}


class NotEntitled(PermissionError):
    """The account cannot do this. Carries the sentence a person should be shown."""

    def __init__(self, capability: str):
        self.capability = capability
        super().__init__(DENIAL_REASONS.get(capability, "That is not part of your plan."))


def entitlements(tenant: Tenant) -> EntitlementSet:
    """The business's entitlement set, from its plan in the catalogue."""
    plan = plan_of(tenant)
    granted = plan.entitlement
    return EntitlementSet(
        plan=plan.code,
        plan_name=plan.name,
        allowed_modes=frozenset(granted.allowed_modes or ()),
        max_locations=granted.max_locations,
        capability_flags=frozenset(granted.capability_flags or ()),
        limits=dict(granted.limits or {}),
    )


def trial_days_left(tenant: Tenant, now: datetime | None = None) -> int | None:
    """Whole days remaining, or None when this is not a trial."""
    if tenant.subscription_status is not SubscriptionStatus.TRIALING:
        return None
    ends = tenant.trial_ends_at
    if ends is None:
        return None
    now = now or datetime.now(UTC)
    return max(0, (ends - now).days + (1 if (ends - now).seconds else 0))


def grace_ends(tenant: Tenant) -> datetime | None:
    """When a failed payment stops being forgiven."""
    since = tenant.past_due_since
    return since + timedelta(days=grace_days()) if since else None


def access(tenant: Tenant, now: datetime | None = None) -> Access:
    """Full access or read-only, computed from the dates rather than from a stale flag.

    The status column is kept current by Stripe and by the nightly job, but a trial that ran out
    an hour ago must close on its own, without waiting for either.
    """
    now = now or datetime.now(UTC)
    status = tenant.subscription_status

    if status is SubscriptionStatus.ACTIVE:
        return Access.FULL
    if status is SubscriptionStatus.TRIALING:
        ends = tenant.trial_ends_at
        return Access.FULL if ends is None or now < ends else Access.READ_ONLY
    if status is SubscriptionStatus.PAST_DUE:
        # Stripe is still retrying the card; the shop keeps working while it does.
        until = grace_ends(tenant)
        return Access.FULL if until is None or now < until else Access.READ_ONLY
    # expired, canceled, paused
    return Access.READ_ONLY


def has_live_subscription(tenant: Tenant) -> bool:
    """Whether Stripe still holds a subscription for this business that can charge it or start
    again: active, on Stripe's trial, past due, unpaid or paused. Its card and plan change in
    Stripe's portal; a second checkout would bill the business twice.

    The id alone does not say so: a cancelled subscription keeps its id here. Vontry's own trial
    never has one, so an expired status beside an id is Stripe's trial closed by the nightly job
    before Stripe's event came, or a status we do not know: not over until Stripe says so.
    """
    return (
        bool(tenant.stripe_subscription_id)
        and tenant.subscription_status is not SubscriptionStatus.CANCELED
    )


def allows(tenant: Tenant, capability: str, now: datetime | None = None) -> bool:
    """The one question every route asks.

    Changing stock, adding a location and receiving alerts need an active subscription; anything
    else is a capability flag of the business's plan. The location count itself is checked
    against `location_allowance()` where locations are added.
    """
    if capability in SUBSCRIPTION:
        return access(tenant, now) is Access.FULL
    return capability in entitlements(tenant).capability_flags


def require(tenant: Tenant, capability: str, now: datetime | None = None) -> None:
    """Raise NotEntitled, with the sentence to show, rather than returning a bare False."""
    if not allows(tenant, capability, now):
        raise NotEntitled(capability)


def location_allowance(tenant: Tenant) -> int | None:
    """How many locations this account may track. None means as many as they have."""
    return entitlements(tenant).max_locations


def usage_limit(tenant: Tenant, name: str) -> int | None:
    """A usage limit with a real cost (E-09), such as invoices read a day; None when unlimited."""
    return entitlements(tenant).limits.get(name)


def state(tenant: Tenant, now: datetime | None = None, *, owner: bool = True) -> dict:
    """Everything a page needs to say where the account stands, in one call.

    `owner` is whether the reader manages the subscription: the message then tells them what to do
    and `action` is the page that does it; anyone else reads who can, with no action (C-121).
    """
    now = now or datetime.now(UTC)
    current = access(tenant, now)
    days_left = trial_days_left(tenant, now)
    status = tenant.subscription_status
    granted = entitlements(tenant)
    message, action = _message(status, current, days_left, tenant, now, owner)
    return {
        "status": status.value,
        "plan": granted.plan,
        "plan_name": granted.plan_name,
        "max_locations": granted.max_locations,
        "access": current.value,
        "read_only": current is Access.READ_ONLY,
        "trial_days_left": days_left,
        "grace_ends_at": grace_ends(tenant),
        "message": message,
        "action": action if owner else None,
    }


SEE_THE_PLANS = {"label": "See the plans", "href": "/pricing"}
SUBSCRIBE = {"label": "Subscribe", "href": "/pricing"}
UPDATE_CARD = {"label": "Update your card", "href": "/app/subscription"}
SEE_YOUR_PLAN = {"label": "See your plan", "href": "/app/subscription"}


def _pos_connected(tenant: Tenant) -> bool:
    """Whether a POS still feeds this business, so "still syncing" is true of it (C-121)."""
    db = object_session(tenant)
    return db is not None and bool(
        db.scalar(
            select(
                exists().where(
                    ProviderConnection.tenant_id == tenant.id,
                    ProviderConnection.status == "active",
                )
            )
        )
    )


def _message(
    status: SubscriptionStatus,
    current: Access,
    days_left: int | None,
    tenant: Tenant,
    now: datetime,
    owner: bool,
) -> tuple[str | None, dict[str, str] | None]:
    """What to say at the top of the page and the page that puts it right, or nothing when
    everything is in order. The words are DESIGN_SCREEN_SPECS §1.3's."""
    if status is SubscriptionStatus.TRIALING and current is Access.FULL:
        if days_left is None or days_left > 7:
            return None, None
        return f"{days_left} day{'s' if days_left != 1 else ''} left of your trial.", SEE_THE_PLANS
    if status is SubscriptionStatus.PAST_DUE and current is Access.FULL:
        until = grace_ends(tenant)
        days = max(0, (until - now).days) if until else grace_days()
        within = (
            f"within {days} day{'s' if days != 1 else ''} to keep receiving and counting stock."
        )
        if owner:
            return f"Your last payment did not go through. Update your card {within}", UPDATE_CARD
        return (
            f"The last payment did not go through. An Owner needs to update the card {within}",
            None,
        )
    if current is not Access.READ_ONLY:
        return None, None
    if status is SubscriptionStatus.PAST_DUE:
        who = "Update your" if owner else "An Owner needs to update the"
        return (
            f"We could not take payment. {who} card to start receiving and counting again.",
            UPDATE_CARD,
        )
    here = f"Your inventory is still here{' and still syncing' if _pos_connected(tenant) else ''}"
    if status is SubscriptionStatus.PAUSED:
        ask = "" if owner else " Ask an Owner about it."
        return f"Your subscription is paused. {here}.{ask}", SEE_YOUR_PLAN
    over = "trial" if status is SubscriptionStatus.TRIALING else "subscription"
    who = "subscribe" if owner else "an Owner can subscribe"
    return f"Your {over} has ended. {here}; {who} to change it again.", SUBSCRIBE


def start_trial(tenant: Tenant, now: datetime | None = None) -> Tenant:
    """A new account tries its plan for trial_days() (PD-56: the plan it chose, not a bigger one)."""
    now = now or datetime.now(UTC)
    tenant.subscription_status = SubscriptionStatus.TRIALING
    tenant.trial_started_at = now
    tenant.trial_ends_at = now + timedelta(days=trial_days())
    return tenant
