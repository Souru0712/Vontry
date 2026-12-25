"""The customer demo builds through the real services, on a simulated Square, and adds up."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.access import OrgContext
from app.catalog import active_stock
from app.demo_business import OWNER_EMAIL, build, holidays
from app.jobs import drain
from app.ledger.verify import drifts
from app.models import (
    ExceptionRecord,
    ExternalOrder,
    Job,
    Location,
    Membership,
    ProductionOrder,
    ProviderConnection,
    Receiving,
    SalesTransaction,
    StockCount,
    Tenant,
    WasteEvent,
)
from app.orchestration.promotions import suggestions_for
from app.providers import registry
from app.providers.simulated import SimulatedSquare

# The module fixture takes minutes: under `-n --dist loadgroup` one worker runs every test here,
# so the demo is built once rather than once per worker.
pytestmark = pytest.mark.xdist_group("demo_business")


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    """Three weeks, the last week on Square, built once for the module."""
    from app.db import Base, SessionLocal, engine

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    before = dict(registry.adapters)
    square = SimulatedSquare(tmp_path_factory.mktemp("square") / "square.json")
    try:
        with SessionLocal() as db:
            built = build(db, now=datetime.now(UTC), days=21, pos=square, square_days=7)
            db.commit()
        drain()
        with SessionLocal() as db:
            yield db, {demo.business: demo for demo in built}, square
    finally:
        registry.adapters.clear()
        registry.adapters.update(before)


def _tenant(db, name):
    return db.scalars(select(Tenant).where(Tenant.name == name)).one()


def test_a_complete_business_and_a_standalone_one(demo):
    db, built, _square = demo
    assert built["Rosewood Coffee"].owner_email == OWNER_EMAIL
    rosewood, juniper = _tenant(db, "Rosewood Coffee"), _tenant(db, "Juniper Café")
    assert (rosewood.billing_plan.code, juniper.billing_plan.code) == ("complete", "standalone")
    roles = Counter(m.role for m in db.scalars(select(Membership)) if m.tenant_id == rosewood.id)
    assert roles == {"owner": 1, "manager": 1, "employee": 2}
    names = {p.name for p in db.scalars(select(Location)) if p.tenant_id == juniper.id}
    assert names == {"Juniper Café"}


def test_main_street_takes_its_sales_from_square(demo):
    db, _built, _square = demo
    rosewood = _tenant(db, "Rosewood Coffee")
    connection = db.scalars(
        select(ProviderConnection).where(ProviderConnection.tenant_id == rosewood.id)
    ).one()
    assert (connection.provider, connection.status) == ("square", "active")
    assert db.scalar(select(func.count()).select_from(ExternalOrder)) > 100
    origins = {
        (s.location_id, s.origin)
        for s in db.scalars(select(SalesTransaction))
        if s.tenant_id == rosewood.id
    }
    places = {p.name: p.id for p in db.scalars(select(Location))}
    assert (places["Main Street"], "pos_adapter") in origins
    assert (places["Main Street"], "manual") in origins  # by hand before it connected
    assert (places["Harbor Kiosk"], "pos_adapter") not in origins


def test_every_workflow_left_history(demo):
    db, _built, _square = demo
    for model in (Receiving, WasteEvent, StockCount, ProductionOrder, SalesTransaction):
        assert db.scalar(select(func.count()).select_from(model)), model.__tablename__


def test_the_ledgers_add_up_and_nothing_failed(demo):
    db, built, _square = demo
    for one in built.values():
        org = OrgContext.system(one.tenant_id)
        assert drifts(db, org) == []
        assert not [s for s in db.scalars(active_stock(org)) if Decimal(s.qty_base) < 0]
    assert not [j.kind for j in db.scalars(select(Job)) if j.status not in ("done", "pending")]


def test_the_stories_the_demo_tells_are_open(demo):
    db, built, _square = demo
    rosewood = built["Rosewood Coffee"].tenant_id
    open_types = {
        e.type
        for e in db.scalars(select(ExceptionRecord))
        if e.status == "open" and e.tenant_id == rosewood
    }
    assert {"price_variance", "receiving_discrepancy", "missing_cost", "unmapped_product"} <= (
        open_types
    )
    every = {e.type for e in db.scalars(select(ExceptionRecord)) if e.status == "open"}
    assert not every & {
        "negative_balance",
        "batch_shortfall",
        "balance_drift",
        "sync_failure",
        "pos_reconciliation_mismatch",
        "sales_source_overlap",
    }


def test_the_only_count_to_review_is_the_missing_turkey(demo):
    db, _built, _square = demo
    reviews = [
        e.title
        for e in db.scalars(select(ExceptionRecord))
        if e.type == "count_variance_high" and e.status == "open"
    ]
    assert len(reviews) == 1, reviews
    assert reviews[0].startswith("Sliced turkey at Main Street")


def test_the_cancelled_order_gives_promotions_a_markdown(demo):
    db, built, _square = demo
    org = OrgContext.system(built["Juniper Café"].tenant_id)
    cookies = [s for s in suggestions_for(db, org) if s.item.name == "Chocolate chip cookies"]
    assert len(cookies) == 1
    assert cookies[0].units_at_risk_base > 0
    assert cookies[0].suggested_price_cents < cookies[0].normal_price_cents


def test_a_live_order_reaches_the_ledger_through_the_job(demo):
    db, built, square = demo
    from app.order_ingestion import ingest_orders

    merchant = square.merchant("MLR-ROSEWOOD")
    latte = next(p for p in merchant["products"] if p["name"] == "Latte" and p["size"] == "16 oz")
    square.add_order(
        merchant["locations"][0]["id"],
        datetime.now(UTC),
        [{"variation": latte["variation"], "name": "Latte, 16 oz", "qty": 1, "gross": 545}],
    )
    before = db.scalar(select(func.count()).select_from(ExternalOrder))
    ingest_orders(db, OrgContext.system(built["Rosewood Coffee"].tenant_id))
    db.commit()
    assert db.scalar(select(func.count()).select_from(ExternalOrder)) == before + 1


def test_building_twice_is_refused(demo):
    db, _built, _square = demo
    with pytest.raises(RuntimeError, match="already exists"):
        build(db, days=7)


def test_a_cafe_closes_on_thanksgiving():
    assert holidays(2026)[date(2026, 11, 26)] == "Thanksgiving"
    assert holidays(2027)[date(2027, 11, 25)] == "Thanksgiving"
