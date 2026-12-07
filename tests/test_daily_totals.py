"""Daily movement totals (T4.14, PD-66, ADR-0100) give every report the figures its movements give.

A business seeded through the load builder, plus what the seed never does: waste logged past its
date and then voided, a count that finds more than recorded, an item without a cost, and the same
items counted on two days. Each figure is worked out both ways: from the totals as the app does
now, and from every movement as it did before.
"""

from __future__ import annotations

import importlib.util
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import select, update
from starlette.testclient import TestClient

from app.access import OrgContext
from app.counts import count_items, post_count, record_line, start_count
from app.items import NewItem, create_item
from app.ledger import daily
from app.ledger.history import item_moves
from app.ledger.verify import drifts
from app.main import app
from app.models import (
    ItemLocation,
    Location,
    MovementDay,
    WasteEvent,
    WasteReason,
)
from app.orchestration.views import consumption as usage_by_day
from app.orchestration.views import stock_ids
from app.providers import registry
from app.providers.simulated import SimulatedSquare
from app.reports import (
    _windows,
    consumption_report,
    count_usage_report,
    expiry_report,
    variance_report,
)
from app.security import hash_password
from app.transform.analytics import (
    Count,
    Moved,
    Timed,
    consumption,
    count_intervals,
    count_variance,
    expiry_losses,
)
from app.transform.business_days import business_date, business_day_start
from app.transform.dashboard import DateRange
from app.transform.reorder import USAGE_TYPES, Move, Observation, observations
from app.waste import ensure_reasons, reasons, record_waste, void_waste
from load.business import Pipeline, build_business
from load.profile import Size

PASSWORD = "daily-totals-password"
SMALL = Size("full", items=24, products=4, lines_per_day=30, days=10, managers=1, employees=1)
MIGRATION = Path("migrations/versions/e7a2c9d4b1f8_movement_days.py")


@pytest.fixture
def shop(db, tmp_path):
    before = dict(registry.adapters)
    square = SimulatedSquare(tmp_path / "square.json")
    registry.register(square)
    try:
        with square.batched():
            entry = build_business(
                db,
                index=1,
                size=SMALL,
                now=datetime.now(UTC),
                password_hash=hash_password(PASSWORD),
                pos=square,
                pipeline=Pipeline(),
            )
        org = OrgContext.system(entry["tenant_id"])
        _extras(db, org, entry)
        yield db, org, entry
    finally:
        registry.adapters.clear()
        registry.adapters.update(before)


def _ago(days_back: int, hour: int) -> datetime:
    return (datetime.now(UTC) - timedelta(days=days_back)).replace(hour=hour, minute=5)


def _extras(db, org, entry) -> None:
    location_id = entry["location_id"]
    ensure_reasons(db, org)
    codes = {r.code: r.id for r in reasons(db, org)}
    item = entry["items"][0]
    # Waste past its date, then voided: a reversal that must net out under "waste", expired.
    event = record_waste(
        db,
        org,
        location_id=location_id,
        reason_id=codes["expiration"],
        quantity="40",
        unit="g",
        inventory_item_id=item,
        now=_ago(4, 15),
    )
    record_waste(
        db,
        org,
        location_id=location_id,
        reason_id=codes["expiration"],
        quantity="25",
        unit="g",
        inventory_item_id=entry["items"][1],
        now=_ago(3, 15),
    )
    void_waste(db, org, event.id, reason="logged twice", now=_ago(4, 15) + timedelta(minutes=5))
    # An item without a cost, wasted: consumption is marked uncosted.
    bare = create_item(
        db,
        org,
        NewItem(
            name="Uncosted thing",
            location_ids=[location_id],
            dimension="count",
            display_unit="each",
            quantity="10",
        ),
    )
    record_waste(
        db,
        org,
        location_id=location_id,
        reason_id=codes["damaged"],
        quantity="2",
        inventory_item_id=bare.id,
        now=_ago(2, 11),
    )
    # The same category counted on two days: once short, once over.
    category = db.scalars(
        select(ItemLocation.inventory_item_id).where(ItemLocation.location_id == location_id)
    ).first()
    from app.models import InventoryItem

    category_id = db.get(InventoryItem, category).category_id
    for days_back, change in ((6, Decimal("-0.9")), (2, Decimal("1.2"))):
        when = _ago(days_back, 8)
        session = start_count(
            db,
            org,
            location_id=location_id,
            scope="category",
            scope_ref=str(category_id),
            now=when,
        )
        for row in count_items(db, org, session):
            held = Decimal(row.stock.qty_base) / 1000  # base mg -> g for weighed items
            unit = row.item.display_unit
            counted = held * change if unit == "g" else Decimal(row.stock.qty_base) + 1
            record_line(
                db,
                org,
                session.id,
                row.item.id,
                [(str(abs(counted).quantize(Decimal("1"))), unit)],
                now=when,
            )
        post_count(db, org, session.id, now=when + timedelta(minutes=20))
    db.commit()


def _rows(db, tenant_id):
    return sorted(
        (
            r.location_id,
            r.inventory_item_id,
            r.business_date,
            r.movement_type,
            r.expired,
            r.movements,
            r.qty_e4,
            r.short_cents,
            r.over_cents,
            r.uncosted,
        )
        for r in db.scalars(select(MovementDay).where(MovementDay.tenant_id == tenant_id))
    )


def _old_moved(db, org, windows):
    """Every movement as the reports read them before (the T4.14 hotspot fixes)."""
    expired = {
        str(event_id)
        for event_id in db.scalars(
            select(WasteEvent.id)
            .join(WasteReason, WasteReason.id == WasteEvent.reason_id)
            .where(WasteEvent.tenant_id == org.tenant_id, WasteReason.code == "expiration")
        )
    }
    return [
        Moved(
            m.location_id,
            m.inventory_item_id,
            m.movement_type,
            m.qty_base,
            m.unit_cost,
            m.source_type == "waste_event" and m.source_id in expired,
        )
        for m in item_moves(db, org, windows)
    ]


def _period(entry):
    last = date.fromisoformat(entry["last_day"]) + timedelta(days=1)
    return DateRange("custom", last - timedelta(days=12), last)


def test_kept_totals_are_what_a_rebuild_from_the_movements_gives(shop):
    db, org, entry = shop
    kept = _rows(db, org.tenant_id)
    assert kept and any(row[4] for row in kept), "expired waste is kept apart"
    assert any(row[7] < 0 for row in kept) and any(row[8] > 0 for row in kept)
    assert any(row[9] for row in kept), "a movement without a cost is counted"
    daily.rebuild(db, org)
    assert _rows(db, org.tenant_id) == kept


def test_every_report_figure_matches_its_movements(shop):
    db, org, entry = shop
    now = datetime.now(UTC)
    period = _period(entry)
    moved = _old_moved(db, org, _windows(db, org, period, now, None))
    assert consumption_report(db, org, period, now=now) == consumption(moved)
    assert variance_report(db, org, period, now=now) == count_variance(moved)
    found = expiry_report(db, org, period, now=now)
    assert found == expiry_losses(moved, found.at_risk)
    assert found.lost, "the expired waste that was not voided is a loss"
    used = consumption_report(db, org, period, now=now)
    assert used.uncosted and used.rows


def test_count_based_usage_matches_reading_every_movement(shop):
    db, org, entry = shop
    now = datetime.now(UTC)
    period = _period(entry)
    windows = _windows(db, org, period, now, None)
    place = db.get(Location, entry["location_id"])
    zone, cutoff = place.timezone, place.business_day_cutoff_hour
    ((location_id, (start, _end)),) = windows.items()
    # Before: what each item held when the window opened, summed from all its history.
    opening: dict[tuple[int, int], Decimal] = {}
    for m in item_moves(db, org, {location_id: (datetime(2000, 1, 1, tzinfo=UTC), start)}):
        if m.occurred_at < start:
            key = (m.location_id, m.inventory_item_id)
            opening[key] = opening.get(key, Decimal(0)) + m.qty_base
    by_item: dict[tuple[int, int], list] = {}
    for m in item_moves(db, org, windows):
        by_item.setdefault((m.location_id, m.inventory_item_id), []).append(m)
    from app.counts import counted_lines

    sessions = counted_lines(db, org, windows)
    expected = {}
    for key in set(by_item) | set(sessions):
        moves = [
            Move(
                m.occurred_at,
                business_date(m.occurred_at, zone, cutoff),
                m.transaction_id,
                m.kind,
                m.source_type,
                m.movement_type,
                m.qty_base,
            )
            for m in by_item.get(key, [])
        ]
        seen = observations(
            opening.get(key, Decimal(0)),
            moves,
            [
                Observation(at, business_date(at, zone, cutoff), qty)
                for at, qty in sessions.get(key, [])
            ],
        )
        intervals = count_intervals(
            [Timed(m.at, m.movement_type, m.qty_base) for m in moves],
            [Count(o.at, o.day, o.qty_base) for o in seen],
        )
        if intervals:
            expected[key] = intervals
    assert expected, "items counted twice have usage between the counts"
    assert count_usage_report(db, org, period, now=now) == expected


def test_velocity_reads_closed_days_from_totals_and_today_from_movements(shop):
    db, org, entry = shop
    since = date.fromisoformat(entry["first_day"])
    place = db.get(Location, entry["location_id"])
    stock = stock_ids(db, org)
    expected: dict[int, dict[date, Decimal]] = {}
    windows = {
        place.id: (
            business_day_start(since, place.timezone, place.business_day_cutoff_hour),
            datetime.now(UTC),
        )
    }
    for m in item_moves(db, org, windows, USAGE_TYPES):
        day = business_date(m.occurred_at, place.timezone, place.business_day_cutoff_hour)
        days_of = expected.setdefault(stock[(m.location_id, m.inventory_item_id)], {})
        days_of[day] = days_of.get(day, Decimal(0)) - m.qty_base
    assert expected
    assert usage_by_day(db, org, since) == expected


def test_the_migration_backfill_gives_the_kept_totals(shop, monkeypatch):
    db, org, _entry = shop
    kept = _rows(db, org.tenant_id)
    db.execute(MovementDay.__table__.delete())
    spec = importlib.util.spec_from_file_location("movement_days_migration", MIGRATION)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    monkeypatch.setattr(migration.op, "get_bind", lambda: db.connection(), raising=False)
    migration._backfill()
    assert _rows(db, org.tenant_id) == kept


def test_a_new_time_zone_moves_the_days_and_verification_sees_a_drift(shop):
    db, org, entry = shop
    before = _rows(db, org.tenant_id)
    owner = TestClient(app)
    owner.post("/login", data={"email": entry["users"]["owner"][0], "password": PASSWORD})
    place = db.get(Location, entry["location_id"])
    answer = owner.post(
        f"/app/locations/{place.id}",
        data={
            "name": place.name,
            "address": place.address or "",
            "timezone": "Pacific/Kiritimati",  # UTC+14: most days shift
            "currency": place.currency,
            "business_day_cutoff_hour": "4",
            "open_days": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
        },
        follow_redirects=False,
    )
    assert answer.status_code == 303
    db.expire_all()
    moved = _rows(db, org.tenant_id)
    assert moved != before
    daily.rebuild(db, org)
    assert _rows(db, org.tenant_id) == moved
    assert drifts(db, org) == []
    # A day's total that no longer adds up to the movements is reported, never changed.
    row = db.scalars(select(MovementDay).where(MovementDay.tenant_id == org.tenant_id)).first()
    db.execute(
        update(MovementDay)
        .where(
            MovementDay.location_id == row.location_id,
            MovementDay.inventory_item_id == row.inventory_item_id,
            MovementDay.business_date == row.business_date,
            MovementDay.movement_type == row.movement_type,
            MovementDay.expired == row.expired,
        )
        .values(qty_e4=row.qty_e4 + 10_000)
    )
    found = drifts(db, org)
    assert [(d.inventory_item_id, d.days - d.movements) for d in found] == [
        (row.inventory_item_id, Decimal(1))
    ]


def test_only_items_counted_twice_have_their_movements_read(shop, monkeypatch):
    db, org, entry = shop
    now = datetime.now(UTC)
    period = _period(entry)
    windows = _windows(db, org, period, now, None)
    calls: list[dict] = []
    real = daily.item_moves

    def spy(db_, org_, spans, *args, **kwargs):
        calls.append(dict(spans))
        return real(db_, org_, spans, *args, **kwargs)

    monkeypatch.setattr(daily, "item_moves", spy)
    count_usage_report(db, org, period, now=now)
    ((start, end),) = windows.values()
    assert calls, "movements are read on the days items were counted"
    # Each read is one business day, never the period.
    spans = [span[entry["location_id"]] for span in calls]
    assert all(last - first < timedelta(days=1) for first, last in spans)
    assert all((first, last) != (start, end) for first, last in spans)
