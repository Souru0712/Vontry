"""One load-test business at a given size, built through the real services (T4.14, ADR-0097).

A full business has A-03's maximum: 1,000 items, 15 people, 1,500 POS order lines a day for 90
days, each sale using five recipe lines, read from a simulated Square by the real order
ingestion and consumed by the real job. Deliveries, weekly counts and waste run on their days.
It ends with an open full count and a draft delivery for the screens to load, and its Square
connection let go, so a load server never calls Square with a made-up token.
"""

from __future__ import annotations

import logging
import random
import time as clock
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_DOWN, Decimal
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app import jobs
from app.access import OrgContext, select_scoped
from app.catalog import active_stock
from app.connections import connect, disconnect
from app.costs import set_cost
from app.counts import count_items, post_count, record_line, start_count
from app.entitlements import start_trial
from app.items import NewItem, create_item
from app.mappings import map_product
from app.models import (
    ExternalLocation,
    ExternalProduct,
    ItemLocation,
    Location,
    Membership,
    Tenant,
    User,
)
from app.onboarding import answer_payments, opening_count
from app.orchestration.alerts import evaluate_and_store
from app.orchestration.health import record_snapshot
from app.orchestration.subscriptions import start_subscription
from app.order_ingestion import ingest_orders
from app.plans import COMPLETE, STANDALONE, plan_by_code
from app.pos_catalog import refresh_catalog, track_location
from app.products import NewVariation, create_product
from app.providers.simulated import SimulatedSquare
from app.receivings import add_line, post_receiving, start_receiving
from app.recipes import NewLine, Owner, save_recipe
from app.team import accept, invite
from app.transform.business_days import business_date
from app.units import get_unit, to_base
from app.waste import ensure_reasons, reasons, record_waste
from load.profile import BASKET, RECIPE_LINES, Size

log = logging.getLogger(__name__)

ZONE = "America/New_York"
DOMAIN = "load.test"  # reserved: nothing is ever delivered there
CATEGORIES = (
    "Dairy",
    "Produce",
    "Dry goods",
    "Meat",
    "Bakery",
    "Frozen",
    "Beverages",
    "Sauces",
    "Packaging",
    "Cleaning",
)
SIZES = (("Regular", 450), ("Large", 575))  # name, price in cents
WASTE_REASONS = ("spoilage", "damaged", "spilled", "preparation")
DELIVERY_DAYS = (0, 3)  # Monday and Thursday
COUNT_DAY = 2  # Wednesday: one category a week
WASTE_PER_DAY = 6
DRAFT_LINES = 30


@dataclass
class Pipeline:
    """How fast the real ingestion and consumption ran while building history (PERF-04)."""

    orders: int = 0
    ingest_seconds: float = 0.0
    sales: int = 0
    consume_seconds: float = 0.0
    # Per day of history (summed over businesses): whether consuming slows as the ledger grows.
    by_day: dict[int, list[float]] = field(default_factory=dict)

    @property
    def capacity(self) -> float | None:
        """Sales consumed per second by one job runner."""
        return self.sales / self.consume_seconds if self.consume_seconds else None

    def add_day(self, n: int, sales: int, seconds: float) -> None:
        self.sales += sales
        self.consume_seconds += seconds
        day = self.by_day.setdefault(n, [0.0, 0.0])
        day[0] += sales
        day[1] += seconds

    def week(self, days: list[int]) -> float | None:
        sales = sum(self.by_day[n][0] for n in days)
        seconds = sum(self.by_day[n][1] for n in days)
        return round(sales / seconds, 2) if seconds else None

    def as_dict(self) -> dict[str, Any]:
        days = sorted(self.by_day)
        return {
            "orders": self.orders,
            "ingest_seconds": round(self.ingest_seconds, 3),
            "sales": self.sales,
            "consume_seconds": round(self.consume_seconds, 3),
            "capacity": None if self.capacity is None else round(self.capacity, 2),
            "capacity_first_week": self.week(days[:7]),
            "capacity_last_week": self.week(days[-7:]),
        }


def tag(size: Size, index: int) -> str:
    return f"{size.name[0]}{index:04d}"


def address(size: Size, index: int, role: str, n: int = 0) -> str:
    """A load user's email: `manager2@f0001.load.test`."""
    return f"{role}{n or ''}@{tag(size, index)}.{DOMAIN}"


def drain_jobs() -> None:
    """Run every due job; a failed job is a seed defect, so it stops the seed."""
    while True:
        stats = jobs.drain(limit=1000)
        if stats["retried"] or stats["dead"]:
            raise RuntimeError(f"background jobs failed while seeding: {stats}")
        if not stats["done"]:
            return


@dataclass
class _Item:
    id: int
    unit: str
    category_id: int | None
    daily_use: Decimal = Decimal(0)  # in base units


@dataclass
class _Size:
    id: int
    square_id: str
    cents: int
    product: str
    name: str


class LoadBusiness:
    org: OrgContext
    tenant_id: int
    location_id: int
    team: dict[str, list[str]]
    reasons: dict[str, int]
    square_location: str

    def __init__(
        self,
        db: Session,
        *,
        index: int,
        size: Size,
        now: datetime,
        password_hash: str,
        pos: SimulatedSquare | None,
        pipeline: Pipeline,
        seed: int = 7,
    ):
        self.db, self.index, self.size, self.now = db, index, size, now
        self.password_hash, self.pos, self.pipeline = password_hash, pos, pipeline
        self.rng = random.Random(seed * 10_000 + index)  # noqa: S311 - a simulation
        self.zone = ZoneInfo(ZONE)
        self.today = business_date(now, ZONE, 0)
        self.first = self.today - timedelta(days=size.days)
        self.connected = pos is not None and size.lines_per_day > 0
        self.items: list[_Item] = []
        self.sizes: list[_Size] = []
        self.popularity: list[float] = []

    # --- helpers --------------------------------------------------------------------------------

    @property
    def tag(self) -> str:
        return tag(self.size, self.index)

    def email(self, role: str, n: int = 0) -> str:
        return address(self.size, self.index, role, n)

    def at(self, day: date, hour: int, minute: int = 0) -> datetime:
        return datetime.combine(day, time(hour, minute), self.zone).astimezone(UTC)

    def held(self) -> dict[int, Decimal]:
        rows = self.db.scalars(
            active_stock(self.org).where(ItemLocation.location_id == self.location_id)
        )
        return {
            row.inventory_item_id: Decimal(row.qty_base)
            for row in rows
            if row.inventory_item_id is not None
        }

    @staticmethod
    def display(base: Decimal, unit: str) -> str:
        # Down, so a count never finds more than the shelf holds.
        value = (base / to_base("1", unit)).quantize(Decimal("1"), rounding=ROUND_DOWN)
        return str(max(value, Decimal(0)))

    # --- the business ---------------------------------------------------------------------------

    def build(self) -> dict[str, Any]:
        """Create it, give it its history, leave it ready to load; commits each day (jobs read)."""
        started = clock.perf_counter()
        self.business()
        self.catalog()
        self.opening()
        self.db.commit()
        if self.connected:
            self.connect_pos()
            self.db.commit()
        for n in range(self.size.days):
            self.day(self.first + timedelta(days=n))
        entry = self.ready()
        log.info(
            "built %s business %s in %.0f s",
            self.size.name,
            self.tag,
            clock.perf_counter() - started,
        )
        return entry

    def business(self) -> None:
        start = self.at(self.first - timedelta(days=1), 6)
        plan = COMPLETE if self.connected else STANDALONE  # Square needs Complete
        tenant = start_trial(
            Tenant(
                name=f"Load {self.size.name} {self.index:04d}",
                billing_plan=plan_by_code(self.db, plan),
            ),
            now=start,
        )
        self.db.add(tenant)
        self.db.flush()
        # Paid up, so the business is writable however old its history is.
        start_subscription(
            self.db,
            tenant,
            plan,
            period_start=self.at(self.today - timedelta(days=1), 0),
            period_end=self.at(self.today + timedelta(days=31), 0),
        )
        owner = self._user(tenant.id, self.email("owner"), start)
        membership = Membership(tenant_id=tenant.id, user_id=owner.id, role="owner")
        self.db.add(membership)
        location = Location(
            tenant_id=tenant.id, name="Main", address="1 Load Street", timezone=ZONE
        )
        self.db.add(location)
        self.db.flush()
        self.tenant_id, self.location_id = tenant.id, location.id
        self.org = OrgContext.for_membership(membership)
        self.team: dict[str, list[str]] = {"owner": [owner.email], "manager": [], "employee": []}
        for role, count in (("manager", self.size.managers), ("employee", self.size.employees)):
            for n in range(1, count + 1):
                email = self.email(role, n)
                everywhere = role == "manager"
                invitation, _token = invite(
                    self.db,
                    self.org,
                    owner,
                    email,
                    role,
                    everywhere,
                    [] if everywhere else [location.id],
                )
                accept(self.db, invitation, self._user(tenant.id, email, start))
                self.team[role].append(email)
        answer_payments(self.db, self.org, answer="pos_supported" if self.connected else "none")
        ensure_reasons(self.db, self.org)
        self.reasons = {r.code: r.id for r in reasons(self.db, self.org)}

    def _user(self, tenant_id: int, email: str, when: datetime) -> User:
        user = User(
            email=email,
            password_hash=self.password_hash,
            email_verified_at=when,
            created_at=when,
        )
        self.db.add(user)
        self.db.flush()
        return user

    def catalog(self) -> None:
        """Items (three in four weighed), products in two sizes, five recipe lines each."""
        start = self.at(self.first - timedelta(days=1), 6, 5)
        for n in range(self.size.items):
            category = CATEGORIES[n % len(CATEGORIES)]
            unit = "each" if n % 4 == 3 else "g"
            item = create_item(
                self.db,
                self.org,
                NewItem(
                    name=f"{category} {n + 1:04d}",
                    location_ids=[self.location_id],
                    dimension=get_unit(unit).dimension.value,
                    display_unit=unit,
                    category=category,
                ),
            )
            per_unit = Decimal(self.rng.randint(1, 40)) / (100 if unit == "g" else 1)
            set_cost(
                self.db,
                self.org,
                location_id=self.location_id,
                inventory_item_id=item.id,
                cost=(per_unit * 100 / to_base("1", unit)).quantize(Decimal("0.0001")),
                source_type="opening",
                effective_at=start,
            )
            self.items.append(_Item(item.id, unit, item.category_id))
        weighed = [i for i in self.items if i.unit == "g"]
        uses: list[list[tuple[_Item, Decimal]]] = []
        for n in range(self.size.products):
            product = create_product(
                self.db,
                self.org,
                name=f"Product {n + 1:03d}",
                category=CATEGORIES[n % len(CATEGORIES)],
                variations=[NewVariation(name, f"{cents / 100:.2f}") for name, cents in SIZES],
            )
            by_name = {v.name: v.id for v in product.variations}
            base = self.rng.sample(weighed, min(RECIPE_LINES, len(weighed)))
            for scale, (size_name, cents) in enumerate(SIZES, 1):
                lines = [(item, Decimal(self.rng.randint(8, 30) * scale)) for item in base]
                version = save_recipe(
                    self.db,
                    self.org,
                    Owner("variation", by_name[size_name]),
                    [NewLine(item.id, str(grams), "g") for item, grams in lines],
                    from_the_start=True,
                )
                if version is None:
                    raise RuntimeError(f"recipe for product {n + 1} {size_name} was not saved")
                self.sizes.append(
                    _Size(
                        by_name[size_name],
                        f"SQ-{self.tag}-{n + 1:03d}-{scale}",
                        cents,
                        product.name,
                        size_name,
                    )
                )
                uses.append(lines)
        # A few products sell most (Zipf), as on any menu.
        self.popularity = [1 / (rank + 1) for rank in range(len(self.sizes))]
        total = sum(self.popularity) or 1.0
        for share, lines in zip(self.popularity, uses, strict=True):
            for used, grams in lines:
                used.daily_use += (
                    Decimal(str(share / total)) * self.size.lines_per_day * to_base(str(grams), "g")
                )

    def par(self, item: _Item) -> Decimal:
        """Five days of use, at least a kilogram (or two dozen); deliveries come every 3-4 days."""
        floor = to_base("1000", "g") if item.unit == "g" else to_base("24", "each")
        return max(floor, item.daily_use * 5)

    def opening(self) -> None:
        opening_count(
            self.db,
            self.org,
            location_id=self.location_id,
            entries={
                item.id: (self.display(self.par(item), item.unit), item.unit) for item in self.items
            },
            now=self.at(self.first - timedelta(days=1), 6, 30),
        )

    # --- Square ---------------------------------------------------------------------------------

    def connect_pos(self) -> None:
        """Connected the morning history starts: catalog read, location tracked, sizes mapped.
        Its first sale makes Square the location's source of record from that day (DR-31)."""
        assert self.pos is not None  # noqa: S101 - connected implies a POS
        merchant = f"LOAD-{self.tag}"
        self.square_location = f"{merchant}-MAIN"
        self.pos.set_merchant(
            merchant,
            name=f"Load {self.tag}",
            locations=[
                {
                    "id": self.square_location,
                    "name": "Main",
                    "timezone": ZONE,
                    "address": "1 Load Street",
                }
            ],
            products=[
                {
                    "item": size.square_id.rsplit("-", 1)[0],
                    "variation": size.square_id,
                    "name": size.product,
                    "size": size.name,
                    "category": None,
                    "price": size.cents,
                }
                for size in self.sizes
            ],
            modifiers=[],
        )
        when = self.at(self.first, 5, 30)
        connection = connect(self.db, self.org, "square", self.pos.exchange_code(merchant))
        refresh_catalog(self.db, self.org, now=when, force=True)
        external = self.db.scalars(
            select_scoped(self.org, ExternalLocation).where(
                ExternalLocation.connection_id == connection.id,
                ExternalLocation.external_location_id == self.square_location,
            )
        ).one()
        track_location(self.db, self.org, external.id, self.location_id)
        ours = {size.square_id: size.id for size in self.sizes}
        for product in self.db.scalars(
            select_scoped(self.org, ExternalProduct).where(
                ExternalProduct.connection_id == connection.id
            )
        ):
            map_product(self.db, self.org, product.id, ours[product.external_variation_id])

    def ring_up(self, day: date) -> int:
        """The day's order lines as orders of one to three lines, busiest at lunch."""
        assert self.pos is not None  # noqa: S101
        sizes, weights = [n for n, _w in BASKET], [w for _n, w in BASKET]
        opens, closes = self.at(day, 7), self.at(day, 20)
        left, orders = self.size.lines_per_day, 0
        while left > 0:
            take = min(left, self.rng.choices(sizes, weights)[0])
            left -= take
            chosen = self.rng.choices(self.sizes, self.popularity, k=take)
            at = opens + (closes - opens) * self.rng.betavariate(2, 3)
            self.pos.add_order(
                self.square_location,
                at,
                [
                    {
                        "variation": size.square_id,
                        "name": f"{size.product}, {size.name}",
                        "qty": 1,
                        "gross": size.cents,
                    }
                    for size in chosen
                ],
            )
            orders += 1
        return orders

    # --- a day ----------------------------------------------------------------------------------

    def day(self, day: date) -> None:
        if day.weekday() in DELIVERY_DAYS:
            self.deliver(day)
        if day.weekday() == COUNT_DAY:
            self.count(day)
        self.waste(day)
        self.db.commit()
        if not self.connected:
            return
        self.pipeline.orders += self.ring_up(day)
        started = clock.perf_counter()
        read = ingest_orders(self.db, self.org, now=self.at(day, 23, 40))
        self.db.commit()
        self.pipeline.ingest_seconds += clock.perf_counter() - started
        started = clock.perf_counter()
        drain_jobs()  # each new sale's consume_sale job, as the scheduler runs them
        self.pipeline.add_day(
            (day - self.first).days, read.get("sales", 0), clock.perf_counter() - started
        )

    def deliver(self, day: date) -> None:
        held = self.held()
        due = [
            (item, self.par(item) - held.get(item.id, Decimal(0)))
            for item in self.items
            if item.unit == "g" and held.get(item.id, Decimal(0)) < self.par(item) * Decimal("0.8")
        ]
        if not due:
            return
        receiving = start_receiving(
            self.db, self.org, location_id=self.location_id, now=self.at(day, 7, 10)
        )
        for item, short in due:
            kilos = max(Decimal(1), (short / to_base("1", "kg")).quantize(Decimal("1")))
            add_line(
                self.db,
                self.org,
                receiving.id,
                inventory_item_id=item.id,
                accepted=str(kilos),
                unit="kg",
                unit_price=f"{self.rng.randint(200, 2500) / 100:.2f}",
            )
        post_receiving(self.db, self.org, receiving.id, now=self.at(day, 7, 30))

    def count(self, day: date) -> None:
        week = (day - self.first).days // 7
        category = self.items[week % len(CATEGORIES)].category_id
        if category is None:
            raise RuntimeError(f"load item {self.items[week % len(CATEGORIES)].id} has no category")
        units = {item.id: item.unit for item in self.items}
        when = self.at(day, 6, 30)
        session = start_count(
            self.db,
            self.org,
            location_id=self.location_id,
            scope="category",
            scope_ref=str(category),
            now=when,
        )
        for row in count_items(self.db, self.org, session):
            unit = units[row.item.id]
            held = Decimal(row.stock.qty_base)
            counted = held
            if unit == "g" and held > 0:
                counted = held * Decimal(str(1 - self.rng.uniform(0.0, 0.02)))
            shown = self.display(counted, unit)
            record_line(
                self.db,
                self.org,
                session.id,
                row.item.id,
                [(shown, unit)],
                reason="spillage" if to_base(shown, unit) != held else None,
                now=when,
            )
        post_count(self.db, self.org, session.id, now=self.at(day, 6, 50))

    def waste(self, day: date) -> None:
        held = self.held()
        enough = to_base("100", "g")
        stocked = [i for i in self.items if i.unit == "g" and held.get(i.id, Decimal(0)) > enough]
        for n in range(min(WASTE_PER_DAY, len(stocked))):
            item = self.rng.choice(stocked)
            record_waste(
                self.db,
                self.org,
                location_id=self.location_id,
                reason_id=self.reasons[WASTE_REASONS[n % len(WASTE_REASONS)]],
                quantity="15",
                unit="g",
                inventory_item_id=item.id,
                now=self.at(day, 9 + n, 15),
            )

    # --- ready to load --------------------------------------------------------------------------

    def ready(self) -> dict[str, Any]:
        """An open full count and a draft delivery to open; exceptions and health as of now."""
        count = start_count(
            self.db, self.org, location_id=self.location_id, scope="full", now=self.now
        )
        draft = start_receiving(self.db, self.org, location_id=self.location_id, now=self.now)
        weighed = [i for i in self.items if i.unit == "g"]
        for item in weighed[:DRAFT_LINES]:
            add_line(
                self.db, self.org, draft.id, inventory_item_id=item.id, accepted="2", unit="kg"
            )
        evaluate_and_store(self.db, self.org, now=self.now)
        record_snapshot(self.db, self.org, now=self.now)
        if self.connected:
            disconnect(self.db, self.org, "square")
        self.db.commit()
        return {
            "tenant_id": self.tenant_id,
            "size": self.size.name,
            "location_id": self.location_id,
            "users": self.team,
            "items": [item.id for item in weighed[:50]],
            "waste_reason_id": self.reasons["spilled"],
            "count_id": count.id,
            "receiving_id": draft.id,
            "first_day": self.first.isoformat(),
            "last_day": (self.today - timedelta(days=1)).isoformat(),
        }


def build_business(
    db: Session,
    *,
    index: int,
    size: Size,
    now: datetime,
    password_hash: str,
    pos: SimulatedSquare | None,
    pipeline: Pipeline,
) -> dict[str, Any]:
    """One business through the services; returns its entry for the run's manifest."""
    return LoadBusiness(
        db,
        index=index,
        size=size,
        now=now,
        password_hash=password_hash,
        pos=pos,
        pipeline=pipeline,
    ).build()
