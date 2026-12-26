"""The customer demo: a Complete business on Square and a Standalone one, through the real services.

Rosewood Coffee (Complete) enters Main Street's sales by hand until it connects Square two weeks
ago, and its Harbor Kiosk by hand throughout; Juniper Café (Standalone) is one location entered by
hand. Every record is written by the service a screen would use; Square is the caller's `DemoPos`.
"""

from __future__ import annotations

import logging
import math
import random
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_DOWN, Decimal
from typing import Any, Protocol
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.access import OrgContext, select_scoped
from app.batches import date_stock
from app.business_settings import save_alerts, save_defaults, save_schedule
from app.catalog import active_stock
from app.connections import connect
from app.consumption import consume_sale
from app.costs import set_cost
from app.counts import count_items, post_count, record_line, start_count
from app.daily_sales import save_day
from app.entitlements import start_trial
from app.items import NewItem, create_item, update_item, update_levels
from app.ledger.posting import batch_remaining
from app.location_days import close_day
from app.mappings import map_modifier, map_product
from app.models import (
    ExternalLocation,
    ExternalModifier,
    ExternalProduct,
    ItemLocation,
    Location,
    Membership,
    SalesTransaction,
    StockBatch,
    Tenant,
    User,
)
from app.onboarding import answer_payments, opening_count
from app.orchestration.alerts import evaluate_and_store
from app.orchestration.health import record_snapshot
from app.orchestration.subscriptions import start_subscription
from app.order_ingestion import ingest_orders, reconcile_orders
from app.plans import COMPLETE, STANDALONE, plan_by_code
from app.pos_catalog import refresh_catalog, track_location
from app.production import record_run
from app.products import NewVariation, create_product, save_modifier, update_product
from app.providers import registry
from app.providers.base import PosAdapter
from app.receivings import add_line, post_receiving, start_receiving
from app.recipes import NewLine, Owner, save_recipe
from app.sales_modes import switch
from app.security import hash_password
from app.suppliers import SupplierFields, add_supplier_item, create_supplier, record_price
from app.team import accept, invite
from app.transform.batches import FEFO
from app.transform.business_days import business_date
from app.units import get_unit, to_base
from app.usage import Use, new_token, record_usage
from app.waste import dispose_batch, ensure_reasons, reasons, record_waste

log = logging.getLogger(__name__)

ZONE = "America/New_York"
# The demo's published login, printed by scripts/demo.py: not a secret.
PASSWORD = "rosewood-demo"  # noqa: S105
MAIN, KIOSK = "main", "kiosk"  # level profiles: which reorder points, pars and daily means
WEEKDAY_FACTOR = (0.86, 0.9, 0.95, 1.0, 1.1, 1.28, 1.15)  # Monday first
SQUARE_FROM = 14  # Main Street moved to Square on the first Tuesday at most this many days ago


class DemoPos(PosAdapter, Protocol):
    """The demo's Square: the adapter contract, and what a register would write into it."""

    def set_merchant(
        self,
        merchant_id: str,
        *,
        name: str,
        locations: list[dict[str, str]],
        products: list[dict[str, Any]],
        modifiers: list[dict[str, str]],
        spare: bool = False,
    ) -> None: ...

    def add_order(
        self, location_id: str, at: datetime, lines: list[dict[str, Any]], *, state: str = ...
    ) -> str: ...

    def refund(
        self, order_id: str, line_uid: str, qty: int, amount_cents: int, at: datetime
    ) -> None: ...

    def batched(self) -> AbstractContextManager[None]: ...


@dataclass(frozen=True)
class ItemSpec:
    name: str
    category: str
    kind: str
    unit: str
    cost: str | None  # dollars per display unit; None: nothing known yet
    supplier: str | None
    pack: tuple[str, str, str] | None  # purchase unit, quantity, unit
    shelf_days: int | None
    main: tuple[str, str] | None  # reorder point, par
    kiosk: tuple[str, str] | None = None
    from_day: int | None = None  # days before today it arrives; None: from the start


# fmt: off
SUPPLIERS = {
    "Empire Coffee Roasters": ("Dana Whitfield", "(718) 555-0142", "orders@empireroasters.example", "portal", ("tue",), "2", "150"),
    "Hudson Valley Dairy": ("Luis Ortega", "(845) 555-0177", "dispatch@hudsondairy.example", "phone", ("mon", "tue", "thu", "fri"), "1", "100"),
    "Metro Restaurant Supply": ("Priya Nair", "(212) 555-0119", "sales@metrosupply.example", "email", ("wed",), "3", "250"),
    "Greenmarket Produce": ("Tom Reyes", "(718) 555-0163", "tom@greenmarket.example", "phone", ("mon", "thu"), "1", "75"),
    "Bread & Co. Wholesale": ("Ana Kowalski", "(718) 555-0108", "wholesale@breadandco.example", "email", ("mon", "tue", "wed", "thu", "fri", "sat"), "1", "60"),
}
# Which weekdays each supplier delivers to each location (Monday is 0).
DELIVERIES = {
    MAIN: {"Empire Coffee Roasters": (1,), "Hudson Valley Dairy": (0, 3), "Metro Restaurant Supply": (2,),
           "Greenmarket Produce": (0, 3), "Bread & Co. Wholesale": (0, 2, 4)},
    KIOSK: {"Empire Coffee Roasters": (1,), "Hudson Valley Dairy": (1, 4), "Metro Restaurant Supply": (2,),
            "Bread & Co. Wholesale": (1, 3, 5)},
}

ITEMS = [
    ItemSpec("Espresso beans", "Coffee", "raw", "lb", "11.50", "Empire Coffee Roasters", ("5 lb bag", "5", "lb"), None, ("25", "70"), ("8", "26")),
    ItemSpec("House drip beans", "Coffee", "raw", "lb", "9.25", "Empire Coffee Roasters", ("5 lb bag", "5", "lb"), None, ("12", "35"), ("5", "15")),
    ItemSpec("Cold brew coarse grind", "Coffee", "raw", "lb", "8.75", "Empire Coffee Roasters", ("5 lb bag", "5", "lb"), None, ("5", "15")),
    ItemSpec("Cold brew concentrate", "Coffee", "prepared", "gal", "10.94", None, None, 7, ("1.5", "4")),
    ItemSpec("Chai concentrate", "Tea", "raw", "floz", "0.17", "Metro Restaurant Supply", ("carton", "32", "floz"), 30, ("250", "800"), ("120", "400")),
    ItemSpec("Matcha powder", "Tea", "raw", "oz", "2.10", "Metro Restaurant Supply", ("1 lb tin", "16", "oz"), None, ("8", "24")),
    ItemSpec("Earl Grey tea bags", "Tea", "raw", "each", "0.18", "Metro Restaurant Supply", ("box of 100", "100", "each"), None, ("40", "150"), ("20", "60")),
    ItemSpec("Whole milk", "Dairy", "raw", "gal", "4.10", "Hudson Valley Dairy", ("case (4 gal)", "4", "gal"), 12, ("25", "70"), ("6", "18")),
    ItemSpec("Oat milk", "Dairy", "raw", "floz", "0.13", "Hudson Valley Dairy", ("case (6 cartons)", "192", "floz"), 45, ("250", "800"), ("100", "320")),
    ItemSpec("Butter", "Dairy", "raw", "lb", "4.80", "Hudson Valley Dairy", ("case (18 lb)", "18", "lb"), 60, ("10", "30")),
    ItemSpec("Eggs", "Dairy", "raw", "each", "0.32", "Hudson Valley Dairy", ("flat of 30", "30", "each"), 28, ("40", "120")),
    ItemSpec("Cream cheese", "Dairy", "raw", "lb", "3.60", "Hudson Valley Dairy", ("3 lb tub", "3", "lb"), 30, ("8", "26"), ("3", "9")),
    ItemSpec("Cheddar slices", "Dairy", "raw", "lb", "5.20", "Hudson Valley Dairy", ("5 lb pack", "5", "lb"), 30, ("3", "10")),
    ItemSpec("Sliced turkey", "Deli", "raw", "lb", "7.90", "Hudson Valley Dairy", ("6 lb pack", "6", "lb"), 10, ("6", "18")),
    ItemSpec("All-purpose flour", "Bakery", "raw", "lb", "0.62", "Metro Restaurant Supply", ("50 lb bag", "50", "lb"), None, ("25", "80")),
    ItemSpec("Granulated sugar", "Bakery", "raw", "lb", "0.78", "Metro Restaurant Supply", ("25 lb bag", "25", "lb"), None, ("10", "30")),
    ItemSpec("Brown sugar", "Bakery", "raw", "lb", "1.05", "Metro Restaurant Supply", ("25 lb bag", "25", "lb"), None, ("8", "25")),
    ItemSpec("Chocolate chips", "Bakery", "raw", "lb", "4.40", "Metro Restaurant Supply", ("10 lb case", "10", "lb"), None, ("10", "30")),
    ItemSpec("Blueberries", "Produce", "raw", "lb", "4.25", "Greenmarket Produce", ("flat (3 lb)", "3", "lb"), 10, ("2", "7")),
    ItemSpec("Croissants (bake-off)", "Bakery", "resale", "each", "1.15", "Bread & Co. Wholesale", ("case of 30", "30", "each"), 60, ("50", "150"), ("15", "50")),
    ItemSpec("Bagels", "Bakery", "resale", "each", "0.55", "Bread & Co. Wholesale", ("dozen", "12", "each"), 5, ("30", "100"), ("10", "34")),
    ItemSpec("Sourdough slices", "Bakery", "raw", "each", "0.30", "Bread & Co. Wholesale", ("loaf (14 slices)", "14", "each"), 6, ("70", "224")),
    ItemSpec("Avocados", "Produce", "raw", "each", "1.35", "Greenmarket Produce", ("box of 12", "12", "each"), 6, ("8", "30")),
    ItemSpec("Tomatoes", "Produce", "raw", "lb", "2.40", "Greenmarket Produce", ("case (5 lb)", "5", "lb"), 9, ("2", "8")),
    ItemSpec("Baby spinach", "Produce", "raw", "lb", "5.50", "Greenmarket Produce", ("case (2 lb)", "2", "lb"), 8, ("1", "3")),
    ItemSpec("Vanilla syrup", "Syrups", "raw", "floz", "0.30", "Metro Restaurant Supply", ("750 ml bottle", "25.36", "floz"), None, ("25", "100")),
    # Par is a week of lattes: Metro comes on Wednesdays only, so a launch on a Wednesday has one
    # delivery in its week (a smaller par left the demo built on a Tuesday below zero).
    ItemSpec("Maple sauce", "Syrups", "raw", "floz", None, "Metro Restaurant Supply", ("64 oz bottle", "64", "floz"), None, ("32", "256"), from_day=6),
    ItemSpec("Hot cups 12 oz", "Packaging", "packaging", "each", "0.11", "Metro Restaurant Supply", ("case of 1000", "1000", "each"), None, ("500", "1500"), ("150", "500")),
    ItemSpec("Hot cups 16 oz", "Packaging", "packaging", "each", "0.13", "Metro Restaurant Supply", ("case of 1000", "1000", "each"), None, ("500", "1500"), ("150", "500")),
    ItemSpec("Hot cup lids", "Packaging", "packaging", "each", "0.05", "Metro Restaurant Supply", ("case of 1000", "1000", "each"), None, ("1000", "3000"), ("300", "1000")),
    ItemSpec("Cup sleeves", "Packaging", "packaging", "each", "0.04", "Metro Restaurant Supply", ("case of 1000", "1000", "each"), None, ("1000", "3000"), ("300", "1000")),
    ItemSpec("Cold cups 16 oz", "Packaging", "packaging", "each", "0.12", "Metro Restaurant Supply", ("case of 1000", "1000", "each"), None, ("150", "500")),
    ItemSpec("Cold cup lids", "Packaging", "packaging", "each", "0.05", "Metro Restaurant Supply", ("case of 1000", "1000", "each"), None, ("150", "500")),
    ItemSpec("Pastry bags", "Packaging", "packaging", "each", "0.03", "Metro Restaurant Supply", ("pack of 500", "500", "each"), None, ("500", "1500"), ("100", "300")),
    ItemSpec("To-go boxes", "Packaging", "packaging", "each", "0.22", "Metro Restaurant Supply", ("case of 200", "200", "each"), None, ("100", "300")),
    ItemSpec("Chocolate chip cookies", "Bakery", "prepared", "each", None, None, None, 4, ("6", "34")),
    ItemSpec("Blueberry muffins", "Bakery", "prepared", "each", None, None, None, 3, ("4", "26")),
]
STORAGE = {"Dairy": "Walk-in cooler", "Deli": "Walk-in cooler", "Produce": "Walk-in cooler",
           "Coffee": "Bar", "Tea": "Bar", "Syrups": "Bar", "Bakery": "Dry storage", "Packaging": "Back room"}

# What the business makes: yield, then (item, quantity, unit).
PREPARED = {
    "Cold brew concentrate": ("2", "gal", [("Cold brew coarse grind", "2.5", "lb")]),
    "Chocolate chip cookies": ("24", "each", [("All-purpose flour", "2.2", "lb"), ("Butter", "1", "lb"),
        ("Brown sugar", "0.9", "lb"), ("Granulated sugar", "0.5", "lb"), ("Eggs", "4", "each"), ("Chocolate chips", "1.5", "lb")]),
    "Blueberry muffins": ("12", "each", [("All-purpose flour", "1.3", "lb"), ("Granulated sugar", "0.6", "lb"),
        ("Butter", "0.5", "lb"), ("Eggs", "3", "each"), ("Whole milk", "8", "floz"), ("Blueberries", "0.75", "lb")]),
}

HOT12 = [("Hot cups 12 oz", "1", "each"), ("Hot cup lids", "1", "each"), ("Cup sleeves", "1", "each")]
HOT16 = [("Hot cups 16 oz", "1", "each"), ("Hot cup lids", "1", "each"), ("Cup sleeves", "1", "each")]
COLD16 = [("Cold cups 16 oz", "1", "each"), ("Cold cup lids", "1", "each")]
BAG = [("Pastry bags", "1", "each")]
BOX = [("To-go boxes", "1", "each")]

# Product, category, made ahead?, then sizes: (size, price, recipe, mean a day at Main, at the kiosk).
MENU = [
    ("Latte", "Espresso drinks", False, [
        ("12 oz", "4.75", [("Espresso beans", "18", "g"), ("Whole milk", "9", "floz"), *HOT12], 38, 15),
        ("16 oz", "5.45", [("Espresso beans", "18", "g"), ("Whole milk", "12", "floz"), *HOT16], 52, 20),
        ("16 oz oat milk", "6.15", [("Espresso beans", "18", "g"), ("Oat milk", "12", "floz"), *HOT16], 12, 5)]),
    ("Cappuccino", "Espresso drinks", False, [
        ("12 oz", "4.50", [("Espresso beans", "18", "g"), ("Whole milk", "6", "floz"), *HOT12], 24, 0)]),
    ("Americano", "Espresso drinks", False, [
        ("12 oz", "3.75", [("Espresso beans", "18", "g"), *HOT12], 14, 6),
        ("16 oz", "4.25", [("Espresso beans", "27", "g"), *HOT16], 11, 5)]),
    ("Drip coffee", "Coffee", False, [
        ("12 oz", "2.95", [("House drip beans", "20", "g"), *HOT12], 33, 16),
        ("16 oz", "3.45", [("House drip beans", "26", "g"), *HOT16], 28, 12)]),
    ("Cold brew", "Coffee", True, [
        ("16 oz", "4.95", [("Cold brew concentrate", "4", "floz"), *COLD16], 24, 0)]),
    ("Chai latte", "Tea", False, [
        ("12 oz", "4.95", [("Chai concentrate", "5", "floz"), ("Whole milk", "5", "floz"), *HOT12], 6, 3),
        ("16 oz", "5.65", [("Chai concentrate", "7", "floz"), ("Whole milk", "7", "floz"), *HOT16], 8, 4)]),
    ("Iced matcha latte", "Tea", False, [
        ("16 oz", "5.95", [("Matcha powder", "4", "g"), ("Whole milk", "12", "floz"), ("Vanilla syrup", "0.5", "floz"), *COLD16], 11, 0)]),
    ("Hot tea", "Tea", False, [("12 oz", "3.25", [("Earl Grey tea bags", "1", "each"), *HOT12], 9, 4)]),
    ("Croissant", "Pastry", False, [("Each", "3.95", [("Croissants (bake-off)", "1", "each"), *BAG], 34, 14)]),
    ("Chocolate chip cookie", "Pastry", True, [("Each", "2.95", [("Chocolate chip cookies", "1", "each"), *BAG], 28, 0)]),
    ("Blueberry muffin", "Pastry", True, [("Each", "3.75", [("Blueberry muffins", "1", "each"), *BAG], 21, 0)]),
    ("Bagel with cream cheese", "Food", False, [("Each", "4.25", [("Bagels", "1", "each"), ("Cream cheese", "2", "oz"), *BAG], 24, 11)]),
    ("Turkey & cheddar sandwich", "Food", False, [("Each", "10.95", [("Sourdough slices", "2", "each"), ("Sliced turkey", "3", "oz"),
        ("Cheddar slices", "1.5", "oz"), ("Tomatoes", "1", "oz"), ("Baby spinach", "0.5", "oz"), *BOX], 14, 0)]),
    ("Avocado toast", "Food", False, [("Each", "11.50", [("Sourdough slices", "2", "each"), ("Avocados", "0.5", "each"),
        ("Tomatoes", "1", "oz"), *BOX], 11, 0)]),
    ("Maple latte", "Seasonal", False, [("16 oz", "6.25", [("Espresso beans", "18", "g"), ("Whole milk", "12", "floz"),
        ("Maple sauce", "1.5", "floz"), *HOT16], 15, 0)]),
]
# fmt: on
SEASONAL_FROM = 6  # the maple latte launched this many days ago
RECIPE_CHANGE = 21  # the 16 oz latte went from 18 g to 20 g of espresso this many days ago
PRICE_RISE = 18  # the roaster's prices rose 12.6% from the first delivery this many days ago
SHORT_DELIVERY = 3  # the last produce delivery at least this many days ago came in short
PARTY_BATCHES = 4  # extra cookie batches baked for an order cancelled the last day it was open
CERTAIN = {"Croissant", "Chocolate chip cookie", "Blueberry muffin", "Bagel with cream cheese"}
# Shelf prices of what is sold as it is, so Promotions can price a markdown.
RETAIL = {
    "Croissants (bake-off)": "3.95",
    "Bagels": "2.50",
    "Chocolate chip cookies": "2.95",
    "Blueberry muffins": "3.75",
}


@dataclass(frozen=True)
class PlaceSpec:
    key: str
    name: str
    address: str
    open_days: int  # Monday is bit 0
    levels: str  # MAIN or KIOSK
    volume: float  # share of its profile's daily means
    bakes: bool
    worker: str  # the Employee who works it
    count_weekday: int
    count_every: int  # days between full counts: 7 or 14
    square: bool = False  # takes its sales from Square from SQUARE_FROM on
    stock_scale: float = 1.0  # its reorder points and pars against its profile's


@dataclass(frozen=True)
class BusinessSpec:
    name: str
    plan: str
    owner: str
    manager: str | None
    places: tuple[PlaceSpec, ...]
    # The seasonal latte, the recipe change, the short delivery, the dropped tray, the turkey a
    # count could not find.
    stories: bool
    merchant: str | None = None  # its Square merchant when a location takes Square sales
    party_order: bool = False  # left with the cookies of a cancelled order, so there is a markdown


ROSEWOOD = BusinessSpec(
    "Rosewood Coffee",
    COMPLETE,
    "maya@rosewood.example",
    "jordan@rosewood.example",
    (
        PlaceSpec(
            "main",
            "Main Street",
            "214 Main Street, Brooklyn, NY 11201",
            127,
            MAIN,
            1.0,
            True,
            "sam@rosewood.example",
            0,
            7,
            square=True,
        ),
        PlaceSpec(
            "kiosk",
            "Harbor Kiosk",
            "Pier 6 Market Hall, Brooklyn, NY 11201",
            126,  # closed Mondays
            KIOSK,
            1.0,
            False,
            "alex@rosewood.example",
            1,
            14,
        ),
    ),
    stories=True,
    merchant="MLR-ROSEWOOD",
)
JUNIPER = BusinessSpec(
    "Juniper Café",
    STANDALONE,
    "lena@juniper.example",
    None,
    (
        PlaceSpec(
            "main",
            "Juniper Café",
            "88 Wilson Avenue, Brooklyn, NY 11237",
            63,  # closed Sundays
            MAIN,
            0.85,
            True,
            "theo@juniper.example",
            0,
            7,
            stock_scale=0.7,
        ),
    ),
    stories=False,
    party_order=True,
)
BUSINESSES = (ROSEWOOD, JUNIPER)
OWNER_EMAIL = ROSEWOOD.owner
SPARE_MERCHANT = "MLR-SPARE"  # what a live "Connect Square" in the demo gets
TIN = ("SQ-COOKIE-TIN", "SQ-COOKIE-TIN-EACH", "Cookie gift tin", 1800)  # new, never mapped
SQUARE_MODIFIERS = {"SQ-MOD-EXTRA-SHOT": "Extra shot", "SQ-MOD-VANILLA": "Vanilla"}


@dataclass
class Demo:
    tenant_id: int
    business: str
    owner_email: str
    password: str
    days: int


def _slug(text: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in text.upper()).strip("-")


class _Builder:
    def __init__(
        self,
        db: Session,
        now: datetime,
        days: int,
        spec: BusinessSpec,
        seed: int,
        pos: DemoPos | None,
        square_days: int = SQUARE_FROM,
    ):
        self.db, self.now, self.days, self.spec = db, now, days, spec
        self.pos = pos if spec.merchant else None
        self.rng = random.Random(seed)  # noqa: S311 - a repeatable simulation, not security
        self.zone = ZoneInfo(ZONE)
        self.today = business_date(now, ZONE, 0)
        self.first = self.today - timedelta(days=days)
        self.items: dict[str, int] = {}
        self.specs = {item.name: item for item in ITEMS if self.offered(item.name)}
        self.places: dict[str, int] = {}
        self.sizes: dict[tuple[str, str], int] = {}
        self.square_sizes: dict[str, tuple[str, str]] = {}
        self.modifiers: dict[str, int] = {}
        self.supplier_ids: dict[str, int] = {}
        self.supplier_items: dict[str, int] = {}
        self.workers: dict[str, OrgContext] = {}
        self.waste_reasons: dict[str, int] = {}
        days_list = [self.first + timedelta(days=n) for n in range(days)]
        self.price_rise_day = next(
            (d for d in days_list if self.ago(d) <= PRICE_RISE and d.weekday() == 1), self.today
        )
        produce = [
            d
            for d in days_list
            if self.ago(d) >= SHORT_DELIVERY
            and d.weekday() in DELIVERIES[MAIN]["Greenmarket Produce"]
            and d not in holidays(d.year)
        ]
        self.short_delivery_day = produce[-1] if produce else self.today
        main = spec.places[0]
        opened = [
            d for d in days_list if d not in holidays(d.year) and main.open_days >> d.weekday() & 1
        ]
        self.last_open_day = opened[-1]
        self.last_count_day = max(
            (d for d in opened[1:] if d.weekday() == main.count_weekday), default=None
        )
        self.square_day = next(
            (d for d in days_list if self.ago(d) <= square_days and d.weekday() == 1), None
        )

    # --- helpers ----------------------------------------------------------------------------

    def offered(self, name: str) -> bool:
        """Only the business with the stories sells the seasonal latte."""
        return self.spec.stories or name not in ("Maple latte", "Maple sauce")

    def at(self, day: date, hour: int, minute: int = 0) -> datetime:
        return datetime.combine(day, time(hour, minute), self.zone).astimezone(UTC)

    def ago(self, day: date) -> int:
        return (self.today - day).days

    def on_hand(self, org: OrgContext, place: PlaceSpec) -> dict[int, Decimal]:
        rows = self.db.scalars(
            active_stock(org).where(ItemLocation.location_id == self.places[place.key])
        )
        return {
            row.inventory_item_id: Decimal(row.qty_base)
            for row in rows
            if row.inventory_item_id is not None
        }

    def base(self, quantity: str, unit: str) -> Decimal:
        return to_base(quantity, unit)

    def display(self, base: Decimal, unit: str) -> str:
        # Down, so a count never finds stock that no batch holds.
        value = (base / to_base("1", unit)).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
        # Plain digits, as a person types them: never 1.01E+3.
        return f"{value.normalize():f}" if value == value.to_integral_value() else str(value)

    def stocked(self, item: ItemSpec, place: PlaceSpec) -> tuple[str, str] | None:
        levels = item.main if place.levels == MAIN else item.kiosk
        if levels is None or place.stock_scale == 1.0:
            return levels
        step = Decimal("1") if item.unit == "each" else Decimal("0.1")
        scaled = [
            (Decimal(level) * Decimal(str(place.stock_scale))).quantize(step) for level in levels
        ]
        return str(scaled[0].normalize()), str(scaled[1].normalize())

    def on_square(self, place: PlaceSpec, day: date) -> bool:
        return (
            self.pos is not None
            and place.square
            and self.square_day is not None
            and day >= self.square_day
        )

    def square_location(self, place: PlaceSpec) -> str:
        return f"L-{_slug(self.spec.name)}-{place.key.upper()}"

    def means(self, place: PlaceSpec) -> list[tuple[str, str, str, int]]:
        """What the place sells: product, size, price and its daily mean."""
        found = []
        for product, _category, _ahead, sizes in MENU:
            if not self.offered(product):
                continue
            for size, price, _recipe, at_main, at_kiosk in sizes:
                mean = at_main if place.levels == MAIN else at_kiosk
                if mean:
                    found.append((product, size, price, mean))
        return found

    # --- setup ------------------------------------------------------------------------------

    def business(self) -> OrgContext:
        start = self.at(self.first, 6)
        tenant = start_trial(
            Tenant(name=self.spec.name, billing_plan=plan_by_code(self.db, self.spec.plan)),
            now=start,
        )
        self.db.add(tenant)
        self.db.flush()
        start_subscription(
            self.db,
            tenant,
            self.spec.plan,
            period_start=self.at(self.today.replace(day=1), 0),
            period_end=self.at(self.today.replace(day=1) + timedelta(days=32), 0),
        )
        owner = self._user(tenant.id, self.spec.owner, start)
        membership = Membership(tenant_id=tenant.id, user_id=owner.id, role="owner")
        self.db.add(membership)
        for place in self.spec.places:
            row = Location(
                tenant_id=tenant.id,
                name=place.name,
                address=place.address,
                timezone=ZONE,
                open_days=place.open_days,
            )
            self.db.add(row)
            self.db.flush()
            self.places[place.key] = row.id
        self.db.flush()
        org = OrgContext.for_membership(membership)
        self.owner_org = self.manager_org = org
        team: list[tuple[str, str, str | None]] = []
        if self.spec.manager:
            team.append((self.spec.manager, "manager", None))
        team += [(place.worker, "employee", place.key) for place in self.spec.places]
        for email, role, place_key in team:
            invitation, _token = invite(
                self.db,
                org,
                owner,
                email,
                role,
                place_key is None,
                [self.places[place_key]] if place_key else [],
            )
            joined = OrgContext.for_membership(
                accept(self.db, invitation, self._user(tenant.id, email, start))
            )
            if place_key is None:
                self.manager_org = joined
            else:
                self.workers[place_key] = joined
        save_defaults(self.db, org, unit_system="us", production_mode="made_to_order")
        save_schedule(self.db, org, day=0, hour=8)
        save_alerts(
            self.db,
            org,
            expiry_alert_days="1",
            digest_hour="7",
            count_review="25",
            count_review_percent="20",
            adjustment_review="50",
        )
        answer_payments(self.db, org, answer="pos_supported" if self.pos else "none")
        ensure_reasons(self.db, org)
        self.waste_reasons = {r.code: r.id for r in reasons(self.db, org)}
        return org

    def _user(self, tenant_id: int, email: str, when: datetime) -> User:
        user = User(
            email=email,
            password_hash=hash_password(PASSWORD),
            email_verified_at=when,
            created_at=when,
        )
        self.db.add(user)
        self.db.flush()
        return user

    def catalog(self, org: OrgContext) -> None:
        start = self.at(self.first, 6)
        for name, (contact, phone, email, method, days, lead, minimum) in SUPPLIERS.items():
            supplier = create_supplier(
                self.db,
                org,
                SupplierFields(
                    name=name,
                    contact_name=contact,
                    phone=phone,
                    email=email,
                    ordering_method=method,
                    delivery_days=days,
                    lead_time_days=lead,
                    minimum_order=minimum,
                ),
            )
            self.supplier_ids[name] = supplier.id
        for spec in self.specs.values():
            places = [p for p in self.spec.places if self.stocked(spec, p)]
            if not places:
                continue
            reorder, par = self.stocked(spec, places[0]) or ("0", "")
            item = create_item(
                self.db,
                org,
                NewItem(
                    name=spec.name,
                    location_ids=[self.places[p.key] for p in places],
                    dimension=get_unit(spec.unit).dimension.value,
                    display_unit=spec.unit,
                    item_type=spec.kind,
                    category=spec.category,
                    reorder_point=reorder,
                    par_level=par,
                    supplier=spec.supplier or "",
                    lead_time_days=SUPPLIERS[spec.supplier][5] if spec.supplier else "1",
                    retail_price=RETAIL.get(spec.name, ""),
                ),
            )
            self.items[spec.name] = item.id
            if spec.shelf_days:
                update_item(
                    self.db,
                    org,
                    item.id,
                    name=spec.name,
                    item_type=spec.kind,
                    category=spec.category,
                    dimension=get_unit(spec.unit).dimension.value,
                    display_unit=spec.unit,
                    notes="",
                    shelf_life_days=str(spec.shelf_days),
                    tracks_expiry=True,
                    batch_order=FEFO,
                )
            for place in places:
                levels = self.stocked(spec, place)
                if levels is None:
                    continue
                setting = self.db.scalars(
                    select_scoped(org, ItemLocation).where(
                        ItemLocation.inventory_item_id == item.id,
                        ItemLocation.location_id == self.places[place.key],
                    )
                ).one()
                update_levels(
                    self.db,
                    org,
                    item.id,
                    setting.id,
                    reorder_point=levels[0],
                    par_level=levels[1],
                    min_level="",
                    storage_area=STORAGE[spec.category],
                    active=True,
                )
                if spec.cost is not None:
                    set_cost(
                        self.db,
                        org,
                        location_id=self.places[place.key],
                        inventory_item_id=item.id,
                        cost=(Decimal(spec.cost) * 100 / to_base("1", spec.unit)).quantize(
                            Decimal("0.0001")
                        ),
                        source_type="opening",
                        effective_at=start,
                    )
            if spec.supplier and spec.pack:
                purchase, quantity, unit = spec.pack
                supplier_item = add_supplier_item(
                    self.db,
                    org,
                    self.supplier_ids[spec.supplier],
                    inventory_item_id=item.id,
                    purchase_unit=purchase,
                    pack_quantity=quantity,
                    pack_unit=unit,
                    code=f"{spec.supplier[:3].upper()}-{len(self.supplier_items) + 101}",
                    preferred=True,
                )
                self.supplier_items[spec.name] = supplier_item.id
                opening_price = self.pack_price(spec, self.first)
                if opening_price is not None:
                    record_price(
                        self.db, org, supplier_item.id, int(Decimal(opening_price) * 100), at=start
                    )
        for name, (quantity, unit, inputs) in PREPARED.items():
            if name not in self.items:
                continue
            version = save_recipe(
                self.db,
                org,
                Owner("item", self.items[name]),
                [NewLine(self.items[i], q, u) for i, q, u in inputs],
                yield_quantity=quantity,
                yield_unit=unit,
                from_the_start=True,
            )
            if version is None:
                raise RuntimeError(f"demo recipe for {name} was not saved")
        for product_name, category, ahead, sizes in MENU:
            if not self.offered(product_name):
                continue
            product = create_product(
                self.db,
                org,
                name=product_name,
                category=category,
                variations=[NewVariation(size, price) for size, price, *_rest in sizes],
            )
            if ahead:
                update_product(
                    self.db,
                    org,
                    product.id,
                    name=product_name,
                    category=category,
                    production_mode="made_ahead",
                )
            by_name = {v.name: v.id for v in product.variations}
            for size, _price, recipe, _main, _kiosk in sizes:
                self.sizes[(product_name, size)] = by_name[size]
                self._recipe(org, (product_name, size), recipe, None)
        for name, group, ingredient, quantity, unit in (
            ("Extra shot", "Espresso", "Espresso beans", "18", "g"),
            ("Vanilla", "Syrups", "Vanilla syrup", "0.5", "floz"),
        ):
            modifier = save_modifier(
                self.db, org, name=name, group=group, effect="add", scale_factor=""
            )
            self.modifiers[name] = modifier.id
            save_recipe(
                self.db,
                org,
                Owner("modifier", modifier.id),
                [NewLine(self.items[ingredient], quantity, unit)],
                from_the_start=True,
            )

    def _recipe(
        self,
        org: OrgContext,
        size: tuple[str, str],
        recipe: list[tuple[str, str, str]],
        effective: datetime | None,
    ) -> None:
        version = save_recipe(
            self.db,
            org,
            Owner("variation", self.sizes[size]),
            [NewLine(self.items[i], q, u) for i, q, u in recipe],
            effective_from=effective,
            from_the_start=effective is None,
        )
        if version is None:
            raise RuntimeError(f"demo recipe for {size} was not saved")

    def opening(self, org: OrgContext) -> None:
        for place in self.spec.places:
            entries = {}
            for spec in self.specs.values():
                levels = self.stocked(spec, place)
                if levels is None or spec.from_day is not None:
                    continue
                if spec.kind == "prepared":
                    quantity = "3" if spec.unit == "gal" else ""
                else:
                    quantity = levels[1]
                if quantity:
                    entries[self.items[spec.name]] = (quantity, spec.unit)
            opening_count(
                self.db,
                org,
                location_id=self.places[place.key],
                entries=entries,
                now=self.at(self.first, 6, 30),
            )
            # What was on the shelf that morning carried its labels' dates.
            for row in self.db.scalars(
                active_stock(org).where(ItemLocation.location_id == self.places[place.key])
            ):
                spec = self.specs[row.name]
                if spec.shelf_days and Decimal(row.qty_base) > 0:
                    date_stock(
                        self.db,
                        org,
                        row,
                        Decimal(row.qty_base),
                        self.first + timedelta(days=max(1, spec.shelf_days // 2)),
                        now=self.at(self.first, 6, 35),
                    )

    # --- Square -----------------------------------------------------------------------------

    def square_catalog(self) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
        """The merchant's Square locations and items, as the business set them up there."""
        square_places = [p for p in self.spec.places if p.square]
        locations = [
            {
                "id": self.square_location(p),
                "name": f"{self.spec.name} - {p.name}",
                "timezone": ZONE,
                "address": p.address,
            }
            for p in square_places
        ]
        products: list[dict[str, Any]] = []
        for product, size, price, _mean in self.means(square_places[0]):
            variation = f"SQ-{_slug(product)}-{_slug(size)}"
            self.square_sizes[variation] = (product, size)
            products.append(
                {
                    "item": f"SQ-{_slug(product)}",
                    "variation": variation,
                    "name": product,
                    "size": size,
                    "category": next(c for p, c, _a, _s in MENU if p == product),
                    "price": int(Decimal(price) * 100),
                }
            )
        item, variation, name, price_cents = TIN
        products.append(
            {
                "item": item,
                "variation": variation,
                "name": name,
                "size": "Each",
                "category": "Seasonal",
                "price": price_cents,
            }
        )
        return locations, products

    def connect_square(self, place: PlaceSpec, day: date) -> None:
        """The day the business connected Square and moved this location's sales to it."""
        assert self.pos is not None and self.spec.merchant is not None  # noqa: S101
        org = self.owner_org
        when = self.at(day, 5, 30)
        connection = connect(self.db, org, "square", self.pos.exchange_code(self.spec.merchant))
        refresh_catalog(self.db, org, now=when, force=True)
        external = self.db.scalars(
            select_scoped(org, ExternalLocation).where(
                ExternalLocation.connection_id == connection.id,
                ExternalLocation.external_location_id == self.square_location(place),
            )
        ).one()
        track_location(self.db, org, external.id, self.places[place.key])
        for product in self.db.scalars(
            select_scoped(org, ExternalProduct).where(
                ExternalProduct.connection_id == connection.id
            )
        ):
            size = self.square_sizes.get(product.external_variation_id)
            if size is not None:
                map_product(self.db, org, product.id, self.sizes[size])
        for modifier in self.db.scalars(
            select_scoped(org, ExternalModifier).where(
                ExternalModifier.connection_id == connection.id
            )
        ):
            map_modifier(self.db, org, modifier.id, self.modifiers[modifier.name])
        switch(self.db, org, self.places[place.key], "pos_adapter", "square", day)

    def ring_up(self, place: PlaceSpec, day: date, sold: dict[tuple[str, str], int]) -> None:
        """The day's sales as Square orders of one to three items, busiest in the morning."""
        assert self.pos is not None  # noqa: S101
        prices = {(p, s): int(Decimal(price) * 100) for p, s, price, _m in self.means(place)}
        units = [size for size, count in sold.items() for _ in range(count)]
        self.rng.shuffle(units)
        opens, closes = self.at(day, 6, 30), self.at(day, 19, 30)
        if day == self.today:
            closes = min(closes, self.now - timedelta(minutes=5))
        location = self.square_location(place)
        refund_today = self.spec.stories and self.ago(day) in (4, 9)
        while units:
            take = self.rng.choices((1, 2, 3), (55, 30, 15))[0]
            basket, units = units[:take], units[take:]
            at = opens + (closes - opens) * self.rng.betavariate(2, 3)
            lines: list[dict[str, Any]] = []
            for (product, size), count in sorted({s: basket.count(s) for s in basket}.items()):
                modifiers = []
                if count == 1 and product in ("Latte", "Americano", "Cappuccino"):
                    if self.rng.random() < 0.12:
                        modifiers.append(["SQ-MOD-EXTRA-SHOT", "Extra shot"])
                    if product == "Latte" and self.rng.random() < 0.08:
                        modifiers.append(["SQ-MOD-VANILLA", "Vanilla"])
                lines.append(
                    {
                        "variation": f"SQ-{_slug(product)}-{_slug(size)}",
                        "name": f"{product}, {size}",
                        "qty": count,
                        "gross": prices[(product, size)] * count,
                        "modifiers": modifiers,
                    }
                )
            order_id = self.pos.add_order(location, at, lines)
            if refund_today and lines[0]["name"].startswith("Latte"):
                # A customer sent back a drink: Square refunds it; nothing goes back on the shelf.
                self.pos.refund(
                    order_id, f"{order_id}-1", 1, lines[0]["gross"] // lines[0]["qty"], at
                )
                refund_today = False
        if self.spec.stories and self.ago(day) <= 3 and day < self.today:
            for _ in range(self.rng.randint(1, 3)):
                at = opens + (closes - opens) * self.rng.random()
                self.pos.add_order(
                    location,
                    at,
                    [{"variation": TIN[1], "name": TIN[2], "qty": 1, "gross": TIN[3]}],
                )

    def take_square_orders(self, now: datetime) -> None:
        """What the scheduler does: read the orders, then let each sale take its recipe."""
        org = self.owner_org
        before = (
            self.db.scalar(
                select_scoped(org, SalesTransaction).with_only_columns(
                    func.max(SalesTransaction.id)
                )
            )
            or 0
        )
        ingest_orders(self.db, org, now=now)
        for sale in self.db.scalars(
            select_scoped(org, SalesTransaction)
            .where(SalesTransaction.id > before)
            .order_by(SalesTransaction.id)
        ):
            consume_sale(self.db, org, sale.id)

    # --- one day ----------------------------------------------------------------------------

    def day(self, day: date, *, whole: bool = True) -> None:
        """A business day; only its morning, and Square's sales so far, when it is today."""
        weekday = day.weekday()
        for place in self.spec.places:
            if not place.open_days >> weekday & 1:
                continue
            if day in holidays(day.year):
                # On Square a closed day is a day without orders; by hand it is marked closed.
                if whole and not self.on_square(place, day):
                    close_day(
                        self.db,
                        self.owner_org,
                        self.places[place.key],
                        day,
                        holidays(day.year)[day],
                    )
                continue
            if place.square and day == self.square_day and self.pos is not None:
                self.connect_square(place, day)
            self.throw_out_expired(place, day)
            counting = weekday == place.count_weekday and day > self.first
            if counting and (place.count_every == 7 or self.ago(day) % 14 < 7):
                self.count(place, day)
            self.deliveries(place, day)
            if place.bakes:
                self.production(place, day)
            if whole:
                self.staff_use(place, day)
                self.sales(place, day)
            elif self.on_square(place, day):
                self.sales(place, day)
        if any(self.on_square(p, day) for p in self.spec.places):
            self.take_square_orders(self.at(day, 23, 40) if whole else self.now)
            if whole:
                reconcile_orders(self.db, self.owner_org, now=self.at(day, 23, 50))
        if not whole:
            return
        if self.ago(day) % 7 == 0 or self.ago(day) <= 2:
            evaluate_and_store(self.db, self.owner_org, now=self.at(day, 22))
        record_snapshot(self.db, self.owner_org, now=self.at(day, 23))
        self.db.flush()

    def throw_out_expired(self, place: PlaceSpec, day: date) -> None:
        worker = self.workers[place.key]
        stock_ids = [
            row.item_location_id
            for row in self.db.scalars(
                active_stock(worker).where(ItemLocation.location_id == self.places[place.key])
            )
        ]
        batches = list(
            self.db.scalars(
                select_scoped(worker, StockBatch).where(
                    StockBatch.item_location_id.in_(stock_ids),
                    StockBatch.expires_on < day,
                    StockBatch.expires_on >= day - timedelta(days=10),
                )
            )
        )
        held = batch_remaining(self.db, worker, [batch.id for batch in batches])
        for batch in batches:
            if held.get(batch.id, Decimal(0)) > 0:
                dispose_batch(
                    self.db,
                    worker,
                    batch.id,
                    note="Past its date, thrown out at opening",
                    now=self.at(day, 6, 15),
                )

    def deliveries(self, place: PlaceSpec, day: date) -> None:
        org = self.manager_org
        stock = self.on_hand(org, place)
        yesterday = day - timedelta(days=1)
        first = place is self.spec.places[0]
        for supplier, weekdays in DELIVERIES[place.levels].items():
            # The seasonal sauce came on a special order the day the latte launched.
            special = first and self.spec.stories and self.ago(day) == SEASONAL_FROM
            # A delivery due on a holiday comes the day after.
            moved = yesterday in holidays(yesterday.year) and yesterday.weekday() in weekdays
            if day.weekday() not in weekdays and not special and not moved:
                continue
            lines = []
            for spec in self.specs.values():
                levels = self.stocked(spec, place)
                if spec.supplier != supplier or levels is None or spec.pack is None:
                    continue
                if day.weekday() not in weekdays and not moved and spec.from_day is None:
                    continue
                if spec.from_day is not None and self.ago(day) > spec.from_day:
                    continue
                par = self.base(levels[1], spec.unit)
                held = stock.get(self.items[spec.name], Decimal(0))
                if held >= par * Decimal("0.9"):
                    continue
                pack = self.base(spec.pack[1], spec.pack[2])
                packs = max(1, math.ceil((par - held) / pack))
                lines.append((spec, packs))
            if not lines:
                continue
            receiving = start_receiving(
                self.db,
                org,
                location_id=self.places[place.key],
                supplier_id=self.supplier_ids[supplier],
                now=self.at(day, 7, 10 if first else 40),
            )
            for spec, packs in lines:
                expires = day + timedelta(days=spec.shelf_days) if spec.shelf_days else None
                short = self.spec.stories and first and day == self.short_delivery_day
                if short and spec.name == "Avocados":
                    # A delivery billed in full arrived six avocados short.
                    billed = packs * int(spec.pack[1] if spec.pack else "1")
                    add_line(
                        self.db,
                        org,
                        receiving.id,
                        inventory_item_id=self.items[spec.name],
                        accepted=str(billed - 6),
                        unit="each",
                        invoiced=str(billed),
                        arrived=str(billed - 6),
                        unit_price=str(Decimal(spec.cost or "0").quantize(Decimal("0.01"))),
                        supplier_item_id=self.supplier_items[spec.name],
                        expires_on=expires,
                    )
                    continue
                add_line(
                    self.db,
                    org,
                    receiving.id,
                    inventory_item_id=self.items[spec.name],
                    accepted=str(packs),
                    unit_price=self.pack_price(spec, day),
                    supplier_item_id=self.supplier_items[spec.name],
                    expires_on=expires,
                )
            post_receiving(self.db, org, receiving.id, now=self.at(day, 7, 30 if first else 55))

    def pack_price(self, spec: ItemSpec, day: date) -> str | None:
        if spec.cost is None or spec.pack is None:
            return None
        units = self.base(spec.pack[1], spec.pack[2]) / to_base("1", spec.unit)
        price = Decimal(spec.cost) * units
        if spec.supplier == "Empire Coffee Roasters" and day >= self.price_rise_day:
            price *= Decimal("1.126") if spec.name == "Espresso beans" else Decimal("1.04")
        if spec.supplier == "Hudson Valley Dairy" and self.ago(day) <= 30:
            price *= Decimal("1.03")
        return str(price.quantize(Decimal("0.01")))

    def production(self, place: PlaceSpec, day: date) -> None:
        org = self.manager_org
        stock = self.on_hand(org, place)
        when = self.at(day, 7, 45)
        for name, target in (("Chocolate chip cookies", 34), ("Blueberry muffins", 26)):
            yield_each = int(PREPARED[name][0])
            held = stock.get(self.items[name], Decimal(0))
            batches = max(0, math.ceil((target * place.volume - float(held)) / yield_each))
            party = (
                self.spec.party_order
                and day == self.last_open_day
                and name == "Chocolate chip cookies"
            )
            if party:
                batches += PARTY_BATCHES
            if batches == 0:
                continue
            made = batches * yield_each - (1 if self.rng.random() < 0.25 else 0)
            record_run(
                self.db,
                org,
                location_id=self.places[place.key],
                inventory_item_id=self.items[name],
                multiplier=Decimal(batches),
                actual_yield=str(made),
                yield_unit="each",
                note="Extra for a party order, cancelled that afternoon" if party else None,
                now=when,
            )
        brew = stock.get(self.items["Cold brew concentrate"], Decimal(0))
        if brew < self.base("2.5", "gal"):
            record_run(
                self.db,
                org,
                location_id=self.places[place.key],
                inventory_item_id=self.items["Cold brew concentrate"],
                multiplier=Decimal(1),
                actual_yield="1.9" if self.rng.random() < 0.3 else "2",
                yield_unit="gal",
                now=when,
            )

    def staff_use(self, place: PlaceSpec, day: date) -> None:
        if self.rng.random() > 0.45:
            return
        record_usage(
            self.db,
            self.workers[place.key],
            location_id=self.places[place.key],
            uses=[
                Use(self.items["Espresso beans"], str(self.rng.choice([36, 54, 72])), "g"),
                Use(self.items["Whole milk"], str(self.rng.choice([16, 24, 32])), "floz"),
            ],
            reason="staff_meal",
            note="Staff drinks",
            token=new_token(),
            now=self.at(day, 14, 15),
        )

    def sales(self, place: PlaceSpec, day: date) -> None:
        worker = self.workers[place.key]
        partial = day == self.today
        if not partial:
            self.incidents(place, day)
        stock = self.on_hand(worker, place)
        growth = 1 + 0.0025 * (day - self.first).days
        weather = self.rng.gauss(1, 0.06)
        share = 1.0
        if partial:
            opens, closes = self.at(day, 6, 30), self.at(day, 19, 30)
            share = max(0.0, min(1.0, (self.now - opens) / (closes - opens)))
        sold: dict[tuple[str, str], int] = {}
        leftovers: list[tuple[str, int]] = []
        for product, size, _price, mean in self.means(place):
            if product == "Maple latte" and self.ago(day) > SEASONAL_FROM:
                continue
            if product == "Latte" and size == "16 oz" and self.spec.stories:
                mean -= 6 if self.ago(day) <= SEASONAL_FROM else 0
            expected = (
                mean * place.volume * WEEKDAY_FACTOR[day.weekday()] * growth * weather * share
            )
            units = max(0, round(self.rng.gauss(expected, expected * 0.12)))
            if product in CERTAIN:
                recipe = next(r for s, _p, r, _m, _k in self.sizes_of(product) if s == size)
                item = self.items[recipe[0][0]]
                available = int(stock.get(item, Decimal(0)))
                units = min(units, max(available, 0))
                leftovers.append((recipe[0][0], available - units))
            if units:
                sold[(product, size)] = units
        if self.on_square(place, day):
            if not partial:
                self.end_of_day_waste(place, day, leftovers)
            self.ring_up(place, day, sold)
            return
        self.end_of_day_waste(place, day, leftovers)
        save_day(
            self.db,
            worker,
            location_id=self.places[place.key],
            day=day,
            quantities={self.sizes[size]: Decimal(units) for size, units in sold.items()},
        )

    def sizes_of(self, product: str) -> list[tuple[str, str, list[tuple[str, str, str]], int, int]]:
        return next(sizes for name, _c, _a, sizes in MENU if name == product)

    def end_of_day_waste(
        self, place: PlaceSpec, day: date, leftovers: list[tuple[str, int]]
    ) -> None:
        when = self.at(day, 19, 30)
        for name, left in leftovers:
            if name not in ("Chocolate chip cookies", "Blueberry muffins", "Croissants (bake-off)"):
                continue
            wasted = min(left, self.rng.choice([0, 0, 1, 1, 2, 3]))
            if wasted > 0:
                record_waste(
                    self.db,
                    self.workers[place.key],
                    location_id=self.places[place.key],
                    reason_id=self.waste_reasons["expiration"],
                    quantity=str(wasted),
                    inventory_item_id=self.items[name],
                    note="End of day, unsold",
                    now=when,
                )

    def incidents(self, place: PlaceSpec, day: date) -> None:
        worker = self.workers[place.key]
        if self.rng.random() < 0.3:
            record_waste(
                self.db,
                worker,
                location_id=self.places[place.key],
                reason_id=self.waste_reasons["remake"],
                quantity="1",
                product_variation_id=self.sizes[("Latte", "16 oz")],
                note="Wrong milk",
                now=self.at(day, 10, 20),
            )
        if self.spec.stories and place.bakes and self.ago(day) == 10:
            record_waste(
                self.db,
                worker,
                location_id=self.places[place.key],
                reason_id=self.waste_reasons["damaged"],
                quantity="6",
                inventory_item_id=self.items["Blueberry muffins"],
                note="Tray dropped coming out of the oven",
                now=self.at(day, 8, 5),
            )

    def count(self, place: PlaceSpec, day: date) -> None:
        org = self.manager_org
        when = self.at(day, 6, 30)
        count = start_count(
            self.db, org, location_id=self.places[place.key], scope="full", now=when
        )
        # The last full count at the main location could not find some of the turkey.
        missing = self.spec.stories and place is self.spec.places[0] and day == self.last_count_day
        for row in count_items(self.db, org, count):
            spec = self.specs[row.item.name]
            held = Decimal(row.stock.qty_base)
            counted, reason = held, None
            if spec.category == "Dairy" and spec.unit != "each":
                counted, reason = (
                    held * Decimal(str(1 - self.rng.uniform(0.005, 0.025))),
                    "spillage",
                )
            elif spec.category == "Coffee" and spec.kind == "raw":
                counted, reason = (
                    held * Decimal(str(1 - self.rng.uniform(0.002, 0.012))),
                    "spillage",
                )
            elif missing and spec.name == "Sliced turkey":
                counted, reason = held * Decimal("0.7"), "unknown"
            # One or two off a full shelf; off a nearly empty one that would be a review of its own.
            elif spec.unit == "each" and spec.kind == "resale" and held > 10:
                if self.rng.random() < 0.5:
                    counted, reason = held - self.rng.choice([1, 2]), "unrecorded_waste"
            counted = max(counted, Decimal(0))
            record_line(
                self.db,
                org,
                count.id,
                row.item.id,
                [(self.display(counted, spec.unit), spec.unit)],
                reason=reason if counted != held else None,
                now=when,
            )
        post_count(self.db, org, count.id, now=self.at(day, 6, 50))

    # --- the timeline -----------------------------------------------------------------------

    def run(self) -> int:
        org = self.business()
        self.catalog(org)
        if self.pos is not None and self.spec.merchant is not None:
            locations, products = self.square_catalog()
            self.pos.set_merchant(
                self.spec.merchant,
                name=self.spec.name,
                locations=locations,
                products=products,
                modifiers=[
                    {"id": k, "list": "Add-ons", "name": v} for k, v in SQUARE_MODIFIERS.items()
                ],
            )
        self.opening(org)
        for n in range(self.days):
            day = self.first + timedelta(days=n)
            if self.spec.stories and day == self.today - timedelta(days=RECIPE_CHANGE):
                latte16 = next(s for s in MENU[0][3] if s[0] == "16 oz")[2]
                changed = [("Espresso beans", "20", "g"), *latte16[1:]]
                self._recipe(org, ("Latte", "16 oz"), changed, self.at(day, 5))
            self.day(day)
        if self.now.astimezone(self.zone).hour >= 8:
            self.day(self.today, whole=False)
        elif any(self.on_square(p, self.today) for p in self.spec.places):
            self.take_square_orders(self.now)  # Square was read a minute ago, as the job does
        evaluate_and_store(self.db, org, now=self.now)
        record_snapshot(self.db, org, now=self.now)
        return org.tenant_id


def holidays(year: int) -> dict[date, str]:
    """US holidays a café closes on."""

    def nth(month: int, weekday: int, n: int) -> date:
        first = date(year, month, 1)
        return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))

    return {
        date(year, 1, 1): "New Year's Day",
        date(year, 7, 4): "Independence Day",
        nth(11, 3, 4): "Thanksgiving",
        date(year, 12, 25): "Christmas Day",
    }


def build(
    db: Session,
    now: datetime | None = None,
    days: int = 56,
    seed: int = 7,
    pos: DemoPos | None = None,
    square_days: int = SQUARE_FROM,
) -> list[Demo]:
    """Create both demo businesses; the caller commits. Without `pos`, Main Street stays by hand."""
    if db.scalars(select(User).where(User.email == OWNER_EMAIL)).first():
        raise RuntimeError(f"{OWNER_EMAIL} already exists: build the demo into an empty database")
    now = now or datetime.now(UTC)
    built = []
    with pos.batched() if pos is not None else nullcontext():
        if pos is not None:
            registry.register(pos)
        for offset, spec in enumerate(BUSINESSES):
            builder = _Builder(db, now, days, spec, seed + offset, pos, square_days)
            tenant_id = builder.run()
            if pos is not None and spec is ROSEWOOD:
                # A live "Connect Square" gets a merchant of its own, never Rosewood's.
                locations, products = builder.square_catalog()
                pos.set_merchant(
                    SPARE_MERCHANT,
                    name="Demo merchant",
                    locations=[{**locations[0], "id": "L-SPARE"}],
                    products=products,
                    modifiers=[
                        {"id": k, "list": "Add-ons", "name": v} for k, v in SQUARE_MODIFIERS.items()
                    ],
                    spare=True,
                )
            built.append(Demo(tenant_id, spec.name, spec.owner, PASSWORD, days))
    return built
