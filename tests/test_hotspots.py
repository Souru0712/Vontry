"""The load test's hotspot fixes (T4.14) read less and give the same answers.

A small business seeded through the load builder has the shape of a real one: POS sales
consumed through recipes, deliveries, counts and waste over several days.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from starlette.testclient import TestClient

from app.access import OrgContext
from app.costing import costs_of_sizes, version_cost
from app.ledger.history import item_moves
from app.main import app
from app.models import Location, ProductVariation, Recipe
from app.orchestration import views
from app.providers import registry
from app.providers.simulated import SimulatedSquare
from app.recipes import effective_version, effective_versions
from app.security import hash_password
from app.transform.reorder import USAGE_TYPES
from load import run
from load.business import Pipeline, build_business
from load.profile import Size

PASSWORD = "hotspot-password"
SMALL = Size("full", items=24, products=4, lines_per_day=30, days=10, managers=1, employees=1)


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
        yield db, OrgContext.system(entry["tenant_id"]), entry
    finally:
        registry.adapters.clear()
        registry.adapters.update(before)


def _middle(db, org):
    """A window over the middle of the history: movements before, in and after it."""
    place = db.scalars(select(Location).where(Location.tenant_id == org.tenant_id)).one()
    now = datetime.now(UTC)
    return {place.id: (now - timedelta(days=7), now - timedelta(days=3))}


def test_a_type_filter_keeps_those_movements_and_their_reversals(shop):
    db, org, _entry = shop
    windows = _middle(db, org)
    every = item_moves(db, org, windows)
    used = item_moves(db, org, windows, USAGE_TYPES)
    assert used == [m for m in every if m.movement_type in USAGE_TYPES]
    assert used and len(used) < len(every)


def test_versions_in_effect_read_together_match_one_at_a_time(shop):
    db, org, _entry = shop
    recipes = list(db.scalars(select(Recipe).where(Recipe.tenant_id == org.tenant_id)))
    for at in (None, datetime.now(UTC) - timedelta(days=5)):
        together = effective_versions(db, org, recipes, at)
        alone = {r.id: effective_version(db, org, r, at) for r in recipes}
        assert {k: v.id for k, v in together.items()} == {
            k: v.id for k, v in alone.items() if v is not None
        }


def test_sizes_costed_together_match_each_recipe_costed_alone(shop):
    db, org, entry = shop
    sizes = list(
        db.scalars(select(ProductVariation).where(ProductVariation.tenant_id == org.tenant_id))
    )
    recipes = {
        r.product_variation_id: r
        for r in db.scalars(select(Recipe).where(Recipe.tenant_id == org.tenant_id))
    }
    for sized in costs_of_sizes(db, org, sizes, entry["location_id"]):
        version = effective_version(db, org, recipes[sized.variation.id])
        assert sized.cost == version_cost(db, org, version, entry["location_id"])
        assert sized.cost is not None and sized.cost.per_yield_cents > 0


def _counting(monkeypatch, module, name):
    calls = []
    real = getattr(module, name)

    def counted(*args, **kwargs):
        calls.append(args)
        return real(*args, **kwargs)

    monkeypatch.setattr(module, name, counted)
    return calls


def test_the_report_page_reads_the_window_once_and_the_dashboard_its_velocity_once(
    shop, monkeypatch
):
    db, org, entry = shop
    import app.reports as reports

    user = run.VirtualUser(TestClient(app), entry, "manager", entry["users"]["owner"][0], seed=1)
    user.sign_in(PASSWORD)  # an Owner lands on the dashboard: counted from here
    report_reads = _counting(monkeypatch, reports, "totals")
    usage_reads = _counting(monkeypatch, views, "day_sums")
    report = next(s for s in run.MANAGER_STEPS if s.name == "reports 90 days")
    sample, status = user.run(report)
    assert sample.ok, status
    assert len(report_reads) == 1
    dashboard = next(s for s in run.MANAGER_STEPS if s.name == "dashboard")
    sample, status = user.run(dashboard)
    assert sample.ok, status
    assert len(usage_reads) == 1
    assert set(report_reads[0][2]) == {entry["location_id"]}  # one window per location
