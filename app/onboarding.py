"""Onboarding (T2.20; SAAS §5, CMD-FR-11, WF-01).

The checklist: each step is done when the business has what the step makes, read from its own
records, so it never disagrees with the product and a step done any other way counts too. A step
can be skipped and taken back up. The payments question comes first (step 0 in SAAS §5): it records
how the business takes payments and routes the rest.
The opening count gives every item at a location its starting quantity on one screen. Onboarding
never blocks anything: a partly set-up business works, and the dashboard shows what is left.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import Numeric, cast
from sqlalchemy.orm import Session

from app.access import OrgContext, get_scoped, members, select_scoped
from app.audit import has_event, record_audit
from app.items import entered_base
from app.ledger.posting import has_moved, post_count, post_opening
from app.models import (
    InventoryItem,
    Invitation,
    ItemLocation,
    Location,
    Onboarding,
    ProductMapping,
    ProviderConnection,
    Receiving,
    Recipe,
    SalesSource,
    StockCount,
    Supplier,
)
from app.transform.items import ItemRuleError
from app.transform.onboarding import (
    ANSWERS,
    OnboardingRuleError,
    check_answer,
    path,
    skipped,
    with_skip,
)

log = logging.getLogger(__name__)
PAYMENTS = "payments"  # the first step's key: answered, never skipped


class NotFound(LookupError):
    """No such location for this business."""


class CountRefused(OnboardingRuleError):
    """A quantity in the opening count that cannot be read, and the item it was typed for."""

    def __init__(self, item: InventoryItem, reason: str) -> None:
        super().__init__(f"{item.name}: {reason}")
        self.item_id = item.id
        self.reason = reason


@dataclass(frozen=True)
class Step:
    key: str
    title: str
    hint: str
    link: str
    done: bool
    skipped: bool = False
    action: str = ""  # the button that does it, when the title is too long or too vague for one
    said: str = ""  # what was answered, shown in place of "Done"
    verified: bool = False  # it waits for the person's email to be confirmed (SAAS-A-02)

    @property
    def open(self) -> bool:
        return not (self.done or self.skipped)


@dataclass(frozen=True)
class Progress:
    """Getting set up, as the dashboard's card and the end of each step's page show it."""

    steps: list[Step]

    @property
    def next(self) -> Step | None:
        """The first step neither done nor skipped."""
        return next((step for step in self.steps if step.open), None)

    @property
    def number(self) -> int:
        """The next step's place in the list, from 1."""
        return next((n for n, step in enumerate(self.steps, 1) if step.open), 0)

    @property
    def done(self) -> int:
        return sum(1 for step in self.steps if step.done)

    @property
    def skipped(self) -> int:
        return sum(1 for step in self.steps if step.skipped)


def onboarding_for(db: Session, org: OrgContext) -> Onboarding:
    """The business's onboarding row, made the first time it is read."""
    row = db.scalars(select_scoped(org, Onboarding)).first()
    if row is None:
        row = Onboarding(tenant_id=org.tenant_id, skipped="")
        db.add(row)
        db.flush()
    return row


def _any(db: Session, query) -> bool:
    return db.scalars(query.limit(1)).first() is not None


def checklist(db: Session, org: OrgContext) -> list[Step]:
    """SAAS §5 steps 2 to 10, each with where to do it; the count follows the items (C-114)."""
    state = db.scalars(select_scoped(org, Onboarding)).first()  # read only: a page never writes
    answer = state.payment_answer if state else None
    away = skipped(state.skipped if state else "")
    connected = path(answer) == "connected"
    linked = _any(
        db, select_scoped(org, ProviderConnection).where(ProviderConnection.status == "active")
    )
    if connected and linked:
        sales = Step(
            "sales",
            "Connect your POS",
            "Square is connected. Choose which location takes its sales.",
            "/app/connection",
            # Done once a location takes Square's sales (SAAS §5 step 7).
            _any(
                db, select_scoped(org, Location).where(Location.provider_location_id.is_not(None))
            ),
            action="Choose the location",
        )
    elif connected:
        sales = Step(
            "sales",
            "Connect your POS",
            "Square then sends each sale as it happens.",
            "/connect/square",
            False,
            action="Connect Square",
            verified=True,
        )
    else:
        entered = linked or _any(db, select_scoped(org, SalesSource))
        sales = (
            Step(
                "sales",
                "Choose how sales arrive",
                "Import the sales file your POS exports.",
                "/app/sales/import",
                entered,
                action="Import sales",
            )
            if answer == "pos_unsupported"
            else Step(
                "sales",
                "Choose how sales arrive",
                "Enter each day's sales, or import a sales file.",
                "/app/sales/daily",
                entered,
                action="Enter sales",
            )
        )
    mapping = Step(
        "mapping",
        "Map your Square products",
        "Link each one to your product sizes, so its sales use their recipes.",
        "/app/mappings",
        _any(db, select_scoped(org, ProductMapping).where(ProductMapping.status == "active")),
        action="Map products",
    )
    people = len(members(db, org))
    steps = [
        Step(
            "location",
            "Set up your location",
            "Its name, time zone and when its day ends.",
            "/app/locations",
            _any(db, select_scoped(org, Location)),
        ),
        Step(
            "items",
            "Add your items",
            "From a file, or a few at a time.",
            "/app/items/import",
            _any(db, select_scoped(org, InventoryItem)),
        ),
        Step(
            "count",
            "Count your stock",
            "Where every item starts: count what is on the shelf.",
            "/app/onboarding/count",
            (state is not None and state.opening_counted_at is not None)
            or _any(db, select_scoped(org, StockCount).where(StockCount.status == "posted")),
        ),
        Step(
            "suppliers",
            "Add your suppliers",
            "Who you buy from, and when they deliver.",
            "/app/suppliers",
            _any(db, select_scoped(org, Supplier)),
        ),
        Step(
            "recipes",
            "Create recipes for your top sellers",
            "What each product uses, so a sale takes it out of stock.",
            "/app/products",
            _any(db, select_scoped(org, Recipe)),
            action="Create recipes",
        ),
        sales,
        *([mapping] if connected else []),
        Step(
            "alerts",
            "Set your alerts",
            "Reorder points, expiry warnings and when the alert email goes out.",
            "/app/settings/alerts",
            has_event(db, org, ("settings.alerts_changed", "settings.expiry_changed"))
            or _any(
                db,
                select_scoped(org, ItemLocation).where(
                    cast(ItemLocation.reorder_point_base, Numeric) > 0
                ),
            ),
        ),
        Step(
            "receiving",
            "Receive a delivery",
            "Photograph an invoice, or enter it by hand.",
            "/app/deliveries",
            _any(db, select_scoped(org, Receiving).where(Receiving.status == "posted")),
        ),
        Step(
            "team",
            "Invite your team",
            "Each person signs in with their own account and role.",
            "/app/team",
            people > 1 or _any(db, select_scoped(org, Invitation)),
            verified=True,
        ),
    ]
    return [replace(step, skipped=step.key in away and not step.done) for step in steps]


def setup_progress(db: Session, org: OrgContext) -> Progress | None:
    """The whole of Getting set up, the payments question first; None for someone who does not run
    the business's settings, and once every step is done or skipped."""
    if not org.can("settings.manage"):
        return None
    state = db.scalars(select_scoped(org, Onboarding)).first()
    answer = state.payment_answer if state else None
    question = Step(
        PAYMENTS,
        "How do you take payments today?",
        "It decides how your sales reach Vontry.",
        "/app",
        answer is not None,
        said=(state.pos_name if state and state.pos_name else "No POS") if answer else "",
    )
    progress = Progress([question, *checklist(db, org)])
    return progress if progress.next else None


def answer_payments(
    db: Session, org: OrgContext, *, answer: str, pos_name: str = "", ip: str | None = None
) -> Onboarding:
    """Step 0: how the business takes payments today (WF-01). It routes the checklist and keeps
    the POS named (adapter demand) or the wish for one (Scenario C); the plan is not changed."""
    checked, name = check_answer(answer, pos_name)
    row = onboarding_for(db, org)
    was = {"answer": row.payment_answer, "pos": row.pos_name}
    row.payment_answer, row.pos_name = checked, name
    row.answered_at = row.updated_at = datetime.now(UTC)
    record_audit(
        db,
        org,
        "settings.onboarding_answered",
        f"Said how payments are taken: {ANSWERS[checked]}" + (f" ({name})" if name else ""),
        subject_type="tenant",
        subject_id=org.tenant_id,
        before=was,
        after={"answer": checked, "pos": name},
        ip=ip,
    )
    db.flush()
    log.info("tenant %s answered step 0: %s", org.tenant_id, checked)
    return row


def set_skipped(db: Session, org: OrgContext, step: str, skip: bool) -> Onboarding:
    """Skip a step, or take it back up (SAAS §5: any step can be skipped and resumed)."""
    row = onboarding_for(db, org)
    row.skipped = with_skip(row.skipped, step, skip)
    row.updated_at = datetime.now(UTC)
    db.flush()
    return row


@dataclass(frozen=True)
class Counted:
    item_id: int
    opened: bool  # posted as the item's opening balance (it had never moved)
    difference: Decimal  # for an item that had moved: counted minus recorded


def opening_count(
    db: Session,
    org: OrgContext,
    *,
    location_id: int,
    entries: dict[int, tuple[str, str]],
    now: datetime | None = None,
) -> list[Counted]:
    """The opening count (SAAS §5 step 10): each entered item's quantity at the location. An item
    that never moved there opens with it (`opening_balance`); one that has a history is counted
    against it (a count variance). Items left blank are left alone. The count's time is when
    reliable variance reporting starts."""
    place = get_scoped(db, org, Location, location_id)
    if place is None:
        raise NotFound(location_id)
    now = now or datetime.now(UTC)
    rows = {
        s.inventory_item_id: s
        for s in db.scalars(
            select_scoped(org, ItemLocation).where(ItemLocation.location_id == place.id)
        )
        if s.inventory_item_id is not None
    }
    items = {
        i.id: i
        for i in db.scalars(
            select_scoped(org, InventoryItem).where(InventoryItem.id.in_(list(entries)))
        )
    }
    done: list[Counted] = []
    session = uuid4().hex
    for item_id, (quantity, unit) in entries.items():
        item, stock = items.get(item_id), rows.get(item_id)
        if item is None or stock is None or not quantity.strip():
            continue
        try:
            counted = entered_base(item, quantity, unit)
        except ItemRuleError as exc:
            raise CountRefused(item, str(exc)) from exc
        if counted < 0:
            raise CountRefused(item, "a count cannot be below zero.")
        if not has_moved(db, org, place.id, item.id):
            post_opening(
                db,
                org,
                location_id=place.id,
                inventory_item_id=item.id,
                qty_base=counted,
                source_type="opening_count",
                source_id=session,
                occurred_at=now,
            )
            done.append(Counted(item.id, True, Decimal(0)))
        else:
            before = Decimal(stock.qty_base or 0)
            post_count(
                db,
                org,
                location_id=place.id,
                inventory_item_id=item.id,
                counted=counted,
                source_type="opening_count",
                source_id=session,
                idempotency_key=f"opening_count:{session}:{item.id}",
                occurred_at=now,
                reason="Opening count",
            )
            done.append(Counted(item.id, False, counted - before))
        stock.last_counted_at = now
    if done:
        onboarding_for(db, org).opening_counted_at = now
    db.flush()
    log.info("opening count of %d items at location %s", len(done), place.id)
    return done
