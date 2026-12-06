"""T1.13-a, DM-16: inventory items once per business, stock held on a setting per location
(C-38, ID-10, DM-5, ADR-0099)."""

import argparse
from decimal import Decimal

from sqlalchemy import func, select

from app.access import OrgContext
from app.catalog import inventory_items, item_locations
from app.cli import cmd_demo
from app.db import Base, SessionLocal, engine
from app.models import InventoryItem, ItemLocation, Location, Tenant, TrackMode
from app.transform.items import item_slug, item_type
from app.units import Dimension


def _location(db, tenant: Tenant, name: str) -> Location:
    location = Location(tenant_id=tenant.id, name=name, timezone="UTC")
    db.add(location)
    db.flush()
    return location


def _stock(db, location: Location, slug: str, **fields) -> ItemLocation:
    row = ItemLocation(
        tenant_id=location.tenant_id,
        location_id=location.id,
        slug=slug,
        name=fields.pop("name", slug.title()),
        dimension=fields.pop("dimension", Dimension.VOLUME),
        stock_unit=fields.pop("stock_unit", "l"),
        track_mode=TrackMode.MANUAL,
        **fields,
    )
    db.add(row)
    db.flush()
    return row


# --- a saved setting always stands for one item at one location --------------------------------


def test_a_new_setting_gets_its_item(db, tenant, location):
    milk = _stock(db, location, "milk", reorder_point_base=Decimal("2000"), tracks_expiry=True)
    db.commit()
    item, setting = milk.inventory_item, milk.item_location
    assert (item.slug, item.name, item.dimension, item.base_unit, item.display_unit) == (
        "milk",
        "Milk",
        Dimension.VOLUME,
        "ml",
        "l",
    )
    assert item.item_type == "raw" and item.tracks_expiry and item.tracks_batches
    assert (setting.location_id, setting.reorder_point_base) == (location.id, Decimal("2000"))
    assert setting.inventory_item_id == item.id


def test_the_same_item_at_two_locations_is_one_item_with_two_settings(db, tenant, location):
    harbor = _location(db, tenant, "Harbor")
    here = _stock(db, location, "milk")
    there = _stock(db, harbor, "milk", reorder_point_base=Decimal("500"))
    db.commit()
    assert here.inventory_item_id == there.inventory_item_id
    assert here.item_location_id != there.item_location_id
    assert db.scalar(select(func.count()).select_from(InventoryItem)) == 1
    assert {s.reorder_point_base for s in db.scalars(select(ItemLocation))} == {
        Decimal("0"),
        Decimal("500"),
    }


def test_items_added_together_at_two_locations_are_still_one_item(db, tenant, location):
    """The Square sync adds a product at every location in one flush."""
    harbor = _location(db, tenant, "Harbor")
    for place in (location, harbor):
        db.add(
            ItemLocation(
                tenant_id=tenant.id,
                location_id=place.id,
                slug="oat-bar",
                name="Oat bar",
                dimension=Dimension.COUNT,
                stock_unit="each",
            )
        )
    db.commit()
    assert db.scalar(select(func.count()).select_from(InventoryItem)) == 1
    assert db.scalar(select(func.count()).select_from(ItemLocation)) == 2


def test_a_slug_measured_differently_elsewhere_becomes_its_own_item(db, tenant, location):
    harbor = _location(db, tenant, "Harbor")
    by_weight = _stock(db, location, "flour", dimension=Dimension.WEIGHT, stock_unit="kg")
    by_count = _stock(db, harbor, "flour", dimension=Dimension.COUNT, stock_unit="each")
    db.commit()
    assert by_weight.inventory_item.slug == "flour"
    assert by_count.inventory_item.slug == "flour-count"
    assert by_count.inventory_item.base_unit == "each"


def test_changes_through_a_setting_reach_its_item(db, tenant, location):
    milk = _stock(db, location, "milk")
    db.commit()
    milk.name, milk.category, milk.tracks_expiry = "Whole milk", "Dairy", True
    milk.reorder_point_base, milk.par_level_base, milk.is_active = Decimal("3000"), None, False
    db.commit()
    item, setting = milk.inventory_item, milk.item_location
    assert (item.name, item.category, item.tracks_expiry, item.tracks_batches) == (
        "Whole milk",
        "Dairy",
        True,
        True,
    )
    assert (setting.reorder_point_base, setting.is_active) == (Decimal("3000"), False)


def test_something_with_a_shelf_price_is_resale():
    assert item_type(Decimal("249")) == "resale"
    assert item_type(None) == "raw"
    assert item_slug("milk", Dimension.VOLUME, None) == "milk"
    assert item_slug("milk", Dimension.VOLUME, Dimension.VOLUME) == "milk"
    assert item_slug("milk", Dimension.COUNT, Dimension.VOLUME) == "milk-count"


# --- DM-5 over the demo business ----------------------------------------------------------------


def test_every_demo_setting_is_one_item_at_one_location():
    """The demo makes settings, not stock rows (DM-16 step 4): one per item and location."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    args = argparse.Namespace(
        email="demo@stockpulse.local", password="demopassword", name="Rosewood Coffee", days=7
    )
    assert cmd_demo(args) == 0
    with SessionLocal() as db:
        settings = list(db.scalars(select(ItemLocation)))
        assert settings and all(s.inventory_item_id for s in settings)
        assert len({(s.location_id, s.inventory_item_id) for s in settings}) == len(settings)
        items = list(db.scalars(select(InventoryItem)))
        assert all(any(s.inventory_item_id == i.id for s in settings) for i in items)


# --- reading the split tables -------------------------------------------------------------------


def test_items_are_business_wide_and_settings_follow_the_location_scope(db, tenant, location):
    harbor = _location(db, tenant, "Harbor")
    _stock(db, location, "milk")
    _stock(db, harbor, "milk")
    other = Tenant(name="Juniper")
    db.add(other)
    db.flush()
    _stock(db, _location(db, other, "Juniper Main"), "milk")
    db.commit()

    everywhere = OrgContext(tenant_id=tenant.id)
    harbor_only = OrgContext(tenant_id=tenant.id, location_ids=frozenset({harbor.id}))
    (milk,) = inventory_items(db, everywhere)
    assert [i.id for i in inventory_items(db, harbor_only)] == [milk.id]
    assert len(item_locations(db, everywhere, milk.id)) == 2
    assert [s.location_id for s in item_locations(db, harbor_only, milk.id)] == [harbor.id]


def test_the_fields_only_stock_items_held_live_on_the_location_settings(db, tenant):
    """T4.16 steps 2 and 4 (ADR-0099): a setting is made with them and keeps a change."""
    place = _location(db, tenant, "Main")
    bar = _stock(
        db,
        place,
        "oat-bar",
        dimension=Dimension.COUNT,
        stock_unit="each",
        cost_per_base_cents=Decimal("125.5"),
        retail_per_base_cents=Decimal("249"),
        provider_variation_id="SQ-VAR-1",
        lead_time_days=5,
        supplier="Northside Supply",
        receive_unit="case",
        pack_size_base=Decimal("24"),
    )
    db.commit()
    setting = bar.item_location
    assert (setting.supplier, setting.receive_unit, setting.pack_size_base) == (
        "Northside Supply",
        "case",
        Decimal("24"),
    )
    assert (setting.track_mode, setting.provider_variation_id, setting.lead_time_days) == (
        TrackMode.MANUAL,
        "SQ-VAR-1",
        5,
    )
    assert setting.cost_per_base_cents == Decimal("125.5")
    assert setting.retail_per_base_cents == Decimal("249")

    bar.lead_time_days = 7
    bar.cost_per_base_cents = Decimal("130")
    db.commit()
    db.expire_all()
    bar = db.get(ItemLocation, bar.id)
    assert (bar.lead_time_days, bar.cost_per_base_cents) == (7, Decimal("130"))


def test_a_setting_reads_the_ledger_balance(db, tenant):
    """T4.16 step 4 (ADR-0099): ItemLocation.qty_base is stock_balances and follows each
    posting in the same session."""
    from datetime import date

    from tests.ledger_helpers import consumed_on, opened

    place = _location(db, tenant, "Main")
    milk = _stock(db, place, "milk", qty_base=Decimal("12000"))
    db.flush()
    setting = milk.item_location
    assert setting.qty_base == Decimal("0"), "nothing has moved yet"
    opened(db, milk)
    assert setting.qty_base == Decimal("12000")
    consumed_on(db, milk, date.today(), Decimal("500"))
    assert setting.qty_base == Decimal("11500")
    assert (setting.name, setting.slug, setting.item_location_id) == ("Milk", "milk", setting.id)
