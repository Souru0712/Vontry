"""Daily movement totals (T4.14, PD-66, ADR-0100): one row per item, location, business day,
movement type and expired flag, holding the sum of those movements.

The posting service keeps them in the same transaction as every posting, under the items'
balance locks (`record()`); `rebuild()` recomputes them from the movements. A report over a long
period reads these rows rather than every movement (SCL-04). Each row keeps its movements'
quantities and their values as each was posted, rounded to whole cents movement by movement and
split by sign, so every report figure is the one the movements give (AC-ANL-01, -03). A reversal
counts under the type it undid. A business day is its location's (ADR-0027), so a change to a
location's time zone or cutoff rebuilds that location's rows.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import delete, func, insert
from sqlalchemy.orm import Session, aliased

from app.access import OrgContext, select_scoped
from app.ledger.history import ItemMove, item_moves
from app.models import (
    InventoryMovement,
    InventoryTransaction,
    Location,
    MovementDay,
    StockBalance,
    WasteEvent,
    WasteReason,
)
from app.transform.analytics import Total
from app.transform.business_days import business_date, business_day_end, business_day_start
from app.transform.dashboard import movement_value_cents
from app.transform.reorder import PART_COUNTS

PLACES = Decimal("0.0001")  # app.db.QUANTUM: what a stored quantity or cost is rounded to
EXPIRED_REASON = "expiration"  # the waste reason code for stock past its date (WST-FR-02)
WASTE_SOURCE = "waste_event"
DAY_TOTAL = "day_total"  # the kind given to a day's summed movements read as one
BATCH = 2000

Key = tuple[int, int, date, str, bool]  # location, item, business day, type, expired


@dataclass
class _Sum:
    movements: int = 0
    qty_e4: int = 0
    short_cents: int = 0
    over_cents: int = 0
    uncosted: int = 0

    def add(self, qty: Decimal, cost: Decimal) -> None:
        # As stored (app.db.Qty rounds to four places), so the value is the one a report reads.
        stored_qty = Decimal(str(qty)).quantize(PLACES)
        stored_cost = Decimal(str(cost)).quantize(PLACES)
        cents = movement_value_cents(stored_qty, stored_cost)
        self.movements += 1
        self.qty_e4 += int(stored_qty.scaleb(4))
        if cents < 0:
            self.short_cents += cents
        else:
            self.over_cents += cents
        if stored_cost == 0:
            self.uncosted += 1


def _zones(db: Session, org: OrgContext, location_ids: Iterable[int]) -> dict[int, tuple[str, int]]:
    return {
        place.id: (place.timezone, place.business_day_cutoff_hour)
        for place in db.scalars(
            select_scoped(org, Location).where(Location.id.in_(sorted(set(location_ids))))
        )
    }


def _expired_events(
    db: Session, org: OrgContext, event_ids: Iterable[int] | None = None
) -> set[str]:
    """Waste events logged as past their date, as the source ids their postings carry."""
    query = (
        select_scoped(org, WasteEvent)
        .with_only_columns(WasteEvent.id)
        .join(WasteReason, WasteReason.id == WasteEvent.reason_id)
        .where(WasteReason.code == EXPIRED_REASON)
    )
    if event_ids is not None:
        query = query.where(WasteEvent.id.in_(sorted(set(event_ids))))
    return {str(event_id) for event_id in db.scalars(query)}


def record(
    db: Session,
    org: OrgContext,
    transaction: InventoryTransaction,
    movements: Sequence[InventoryMovement],
) -> None:
    """Add a posting's movements to their days. The posting service calls it while it holds the
    items' balance locks, so two postings never change one row at once."""
    if not movements:
        return
    zones = _zones(db, org, (m.location_id for m in movements))
    undone: dict[int, str] = {}
    for m in movements:
        if m.reverses_movement_id is not None and m.reverses_movement_id not in undone:
            # A reversal is built from the movements it undoes, which are already in the
            # session: no read (and SQLite would scan the tenant's whole ledger for an IN list).
            original = db.get(InventoryMovement, m.reverses_movement_id)
            if original is not None and original.tenant_id == org.tenant_id:
                undone[m.reverses_movement_id] = original.movement_type
    expired = (
        transaction.source_type == WASTE_SOURCE
        and transaction.source_id.isdigit()
        and bool(_expired_events(db, org, [int(transaction.source_id)]))
    )
    sums: dict[Key, _Sum] = defaultdict(_Sum)
    for m in movements:
        zone, cutoff = zones[m.location_id]
        kind = (
            undone.get(m.reverses_movement_id, m.movement_type)
            if m.reverses_movement_id is not None
            else m.movement_type
        )
        day = business_date(m.occurred_at, zone, cutoff)
        sums[(m.location_id, m.inventory_item_id, day, kind, expired)].add(
            m.qty_base, m.unit_cost_snapshot
        )
    # One read for every day this posting adds to, not one a key.
    existing = {
        (r.location_id, r.inventory_item_id, r.business_date, r.movement_type, r.expired): r
        for r in db.scalars(
            select_scoped(org, MovementDay).where(
                MovementDay.location_id.in_({key[0] for key in sums}),
                MovementDay.inventory_item_id.in_({key[1] for key in sums}),
                MovementDay.business_date.in_({key[2] for key in sums}),
            )
        )
    }
    for key, found in sums.items():
        row = existing.get(key)
        if row is None:
            location_id, item_id, day, kind, is_expired = key
            db.add(
                MovementDay(
                    location_id=location_id,
                    inventory_item_id=item_id,
                    business_date=day,
                    movement_type=kind,
                    expired=is_expired,
                    tenant_id=org.tenant_id,
                    movements=found.movements,
                    qty_e4=found.qty_e4,
                    short_cents=found.short_cents,
                    over_cents=found.over_cents,
                    uncosted=found.uncosted,
                )
            )
        else:
            row.movements += found.movements
            row.qty_e4 += found.qty_e4
            row.short_cents += found.short_cents
            row.over_cents += found.over_cents
            row.uncosted += found.uncosted


def rebuild(db: Session, org: OrgContext, location_ids: Iterable[int] | None = None) -> int:
    """Recompute the daily totals of every location (or the ones given) from the movements
    themselves; returns how many rows were written. For a location whose time zone or cutoff
    changed, and to repair what verification finds."""
    places = {p.id: p for p in db.scalars(select_scoped(org, Location))}
    wanted = sorted(set(places) if location_ids is None else set(location_ids) & set(places))
    if not wanted:
        return 0
    db.execute(
        delete(MovementDay).where(
            MovementDay.tenant_id == org.tenant_id, MovementDay.location_id.in_(wanted)
        )
    )
    expired = _expired_events(db, org)
    original = aliased(InventoryMovement)
    rows = db.execute(
        select_scoped(org, InventoryMovement)
        .with_only_columns(
            InventoryMovement.location_id,
            InventoryMovement.inventory_item_id,
            InventoryMovement.occurred_at,
            InventoryMovement.movement_type,
            original.movement_type,
            InventoryMovement.qty_base,
            InventoryMovement.unit_cost_snapshot,
            InventoryTransaction.source_type,
            InventoryTransaction.source_id,
        )
        .join(InventoryTransaction, InventoryTransaction.id == InventoryMovement.transaction_id)
        .outerjoin(original, original.id == InventoryMovement.reverses_movement_id)
        .where(InventoryMovement.location_id.in_(wanted))
        .execution_options(yield_per=BATCH)
    )
    sums: dict[Key, _Sum] = defaultdict(_Sum)
    for location_id, item_id, at, kind, undid, qty, cost, source_type, source_id in rows:
        place = places[location_id]
        day = business_date(at, place.timezone, place.business_day_cutoff_hour)
        is_expired = source_type == WASTE_SOURCE and source_id in expired
        sums[(location_id, item_id, day, undid or kind, is_expired)].add(qty, cost)
    values = [
        {
            "location_id": location_id,
            "inventory_item_id": item_id,
            "business_date": day,
            "movement_type": kind,
            "expired": is_expired,
            "tenant_id": org.tenant_id,
            "movements": found.movements,
            "qty_e4": found.qty_e4,
            "short_cents": found.short_cents,
            "over_cents": found.over_cents,
            "uncosted": found.uncosted,
        }
        for (location_id, item_id, day, kind, is_expired), found in sums.items()
    ]
    for start in range(0, len(values), BATCH):
        db.execute(insert(MovementDay), values[start : start + BATCH])
    db.flush()
    return len(values)


def _qty(qty_e4: object) -> Decimal:
    return Decimal(int(str(qty_e4))).scaleb(-4)


def totals(db: Session, org: OrgContext, spans: Mapping[int, tuple[date, date]]) -> list[Total]:
    """What moved of each item at each location over its business days (first and last both
    included), by type and expired flag: what a report's figures are worked out from."""
    found: list[Total] = []
    for location_id, (first, last) in spans.items():
        rows = db.execute(
            select_scoped(org, MovementDay)
            .with_only_columns(
                MovementDay.inventory_item_id,
                MovementDay.movement_type,
                MovementDay.expired,
                func.sum(MovementDay.qty_e4),
                func.sum(MovementDay.short_cents),
                func.sum(MovementDay.over_cents),
                func.sum(MovementDay.uncosted),
            )
            .where(
                MovementDay.location_id == location_id,
                MovementDay.business_date >= first,
                MovementDay.business_date <= last,
            )
            .group_by(MovementDay.inventory_item_id, MovementDay.movement_type, MovementDay.expired)
        ).tuples()
        found.extend(
            Total(
                location_id,
                item_id,
                kind,
                bool(expired),
                _qty(qty),
                int(short or 0),
                int(over or 0),
                int(uncosted or 0) > 0,
            )
            for item_id, kind, expired, qty, short, over, uncosted in rows
        )
    return found


def day_sums(
    db: Session,
    org: OrgContext,
    spans: Mapping[int, tuple[date, date]],
    movement_types: Iterable[str] | None = None,
    item_ids: Iterable[int] | None = None,
) -> list[tuple[int, int, date, str, Decimal]]:
    """What moved of each item each business day, by type: (location, item, day, type,
    quantity), for the given types and items only when given."""
    wanted = None if movement_types is None else sorted(set(movement_types))
    items = None if item_ids is None else sorted(set(item_ids))
    found: list[tuple[int, int, date, str, Decimal]] = []
    for location_id, (first, last) in spans.items():
        query = (
            select_scoped(org, MovementDay)
            .with_only_columns(
                MovementDay.inventory_item_id,
                MovementDay.business_date,
                MovementDay.movement_type,
                func.sum(MovementDay.qty_e4),
            )
            .where(
                MovementDay.location_id == location_id,
                MovementDay.business_date >= first,
                MovementDay.business_date <= last,
            )
            .group_by(
                MovementDay.inventory_item_id,
                MovementDay.business_date,
                MovementDay.movement_type,
            )
        )
        if wanted is not None:
            query = query.where(MovementDay.movement_type.in_(wanted))
        if items is not None:
            query = query.where(MovementDay.inventory_item_id.in_(items))
        found.extend(
            (location_id, item_id, day, kind, _qty(qty))
            for item_id, day, kind, qty in db.execute(query).tuples()
        )
    return found


def balances_before_days(
    db: Session, org: OrgContext, firsts: Mapping[int, date]
) -> dict[tuple[int, int], Decimal]:
    """What each item held at each location when the given business day began: the balance now
    (the projection, DR-03) less what moved from that day on."""
    result: dict[tuple[int, int], Decimal] = {}
    if not firsts:
        return result
    for location_id, item_id, qty in db.execute(
        select_scoped(org, StockBalance)
        .with_only_columns(
            StockBalance.location_id, StockBalance.inventory_item_id, StockBalance.qty_base
        )
        .where(StockBalance.location_id.in_(list(firsts)))
    ).tuples():
        result[(location_id, item_id)] = Decimal(qty)
    for location_id, first in firsts.items():
        for item_id, moved in db.execute(
            select_scoped(org, MovementDay)
            .with_only_columns(MovementDay.inventory_item_id, func.sum(MovementDay.qty_e4))
            .where(MovementDay.location_id == location_id, MovementDay.business_date >= first)
            .group_by(MovementDay.inventory_item_id)
        ).tuples():
            key = (location_id, item_id)
            result[key] = result.get(key, Decimal(0)) - _qty(moved)
    return result


def _count_days(
    db: Session, org: OrgContext, location_id: int, first: date, last: date
) -> set[date]:
    """Business days a count moved stock at the location: a count posts count variances."""
    return set(
        db.scalars(
            select_scoped(org, MovementDay)
            .with_only_columns(MovementDay.business_date)
            .where(
                MovementDay.location_id == location_id,
                MovementDay.business_date >= first,
                MovementDay.business_date <= last,
                MovementDay.movement_type == "count_variance",
            )
            .distinct()
        )
    )


def around_counts(
    db: Session,
    org: OrgContext,
    windows: Mapping[int, tuple[datetime, datetime]],
    sessions: Mapping[tuple[int, int], Iterable[datetime]],
) -> dict[tuple[int, int], list[ItemMove]]:
    """For each item counted at two instants or more in its location's window (whole business
    days), its movements as count-based usage reads them, in the order stock moved (ADR-0100).

    A count is a count-session line (`sessions`, which keeps a count that matched and posted
    nothing) or a count posting (not a single batch's). Only the days a count happened are read
    movement by movement: the days the daily totals show a count variance, and the session days.
    On a day the item was counted its movements are themselves; every other day up to its last
    count is that day's movements summed by type, placed at the day's first instant, which lies
    on the same side of every count as the whole day does."""
    places = {p.id: p for p in db.scalars(select_scoped(org, Location))}
    result: dict[tuple[int, int], list[ItemMove]] = defaultdict(list)
    for location_id, (start, end) in windows.items():
        place = places[location_id]
        zone, cutoff = place.timezone, place.business_day_cutoff_hour
        first, last = business_date(start, zone, cutoff), business_date(end, zone, cutoff)
        instants: dict[int, set[datetime]] = defaultdict(set)
        for (where, item_id), found in sessions.items():
            if where == location_id:
                instants[item_id].update(found)
        session_days = {business_date(at, zone, cutoff) for at in set().union(*instants.values())}
        spans = {
            day: (
                max(start, business_day_start(day, zone, cutoff)),
                min(end, business_day_end(day, zone, cutoff)),
            )
            for day in session_days | _count_days(db, org, location_id, first, last)
        }
        # First the count postings alone, to know which items were counted twice.
        for day in sorted(spans):
            for move in item_moves(db, org, {location_id: spans[day]}, kinds=("count",)):
                if move.source_type not in PART_COUNTS:
                    instants[move.inventory_item_id].add(move.occurred_at)
        days = {
            item_id: {business_date(at, zone, cutoff) for at in found}
            for item_id, found in instants.items()
            if len(found) >= 2
        }
        if not days:
            continue
        # Then each count day's movements of the items counted that day, and no others.
        for day in sorted(spans):
            counted_that_day = [item_id for item_id, mine in days.items() if day in mine]
            if counted_that_day:
                result_moves = item_moves(
                    db, org, {location_id: spans[day]}, item_ids=counted_that_day
                )
                for move in result_moves:
                    result[(location_id, move.inventory_item_id)].append(move)
        until = max(max(found) for found in days.values())
        for _, item_id, day, kind, qty in day_sums(
            db, org, {location_id: (first, until)}, item_ids=days
        ):
            mine = days[item_id]
            if day in mine or day > max(mine) or not qty:
                continue
            result[(location_id, item_id)].append(
                ItemMove(
                    location_id,
                    item_id,
                    max(start, business_day_start(day, zone, cutoff)),
                    0,
                    DAY_TOTAL,
                    "",
                    kind,
                    qty,
                )
            )
    for moves in result.values():
        moves.sort(key=lambda move: move.occurred_at)
    return dict(result)


def summed(db: Session, org: OrgContext) -> dict[tuple[int, int], Decimal]:
    """What each item's daily totals add up to at each location, for verification."""
    return {
        (location_id, item_id): _qty(qty)
        for location_id, item_id, qty in db.execute(
            select_scoped(org, MovementDay)
            .with_only_columns(
                MovementDay.location_id,
                MovementDay.inventory_item_id,
                func.sum(MovementDay.qty_e4),
            )
            .group_by(MovementDay.location_id, MovementDay.inventory_item_id)
        ).tuples()
    }


def today_spans(
    places: Iterable[Location], first: date, now: datetime
) -> tuple[dict[int, tuple[date, date]], dict[int, tuple[datetime, datetime]]]:
    """From a business day to now at each location: the closed days, read from the daily
    totals, and today so far, read from the movements (a movement later today is not yet)."""
    closed: dict[int, tuple[date, date]] = {}
    current: dict[int, tuple[datetime, datetime]] = {}
    for place in places:
        today = business_date(now, place.timezone, place.business_day_cutoff_hour)
        if first < today:
            closed[place.id] = (first, today - timedelta(days=1))
        opened = business_day_start(
            max(first, today), place.timezone, place.business_day_cutoff_hour
        )
        if opened <= now:
            current[place.id] = (opened, now)
    return closed, current
