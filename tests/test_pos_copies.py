"""Square's copies deleted 30 days after a disconnect, the business's own records kept (C-82,
ADR-0107)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app import connections, pos_catalog
from app.connections import connect, copies_due_at, delete_copies, disconnect, email_owners
from app.ledger.posting import balance
from app.models import (
    AuditEvent,
    ExternalLocation,
    ExternalModifier,
    ExternalOrder,
    ExternalOrderLine,
    ExternalProduct,
    Location,
    OrderCursor,
    ProductMapping,
    ProviderConnection,
    WebhookEvent,
)
from app.orchestration import scheduler
from app.order_ingestion import ingest_orders
from app.providers.base import Catalog, Credentials, NormalizedModifier, NormalizedProduct
from app.transform.retention import POS_COPIES_KEPT
from app.web.marketing import LEGAL
from tests.test_order_ingestion import NOW, _jobs, _sales, latte, order, shop  # noqa: F401

KEPT = (ExternalLocation, ExternalProduct, ExternalModifier, ExternalOrder, OrderCursor)


class Revoker:
    def revoke(self, _credentials):
        return None


@pytest.fixture
def copied(db, tenant, location, shop, monkeypatch):
    """A Square shop that has read its catalog, a location, an order and a webhook event."""
    org, pos, connection, milk, _shot = shop
    db.add_all(
        [
            ExternalLocation(
                tenant_id=tenant.id,
                connection_id=connection.id,
                external_location_id="SQ-1",
                name="Main Street",
                address="1 Main Street",
            ),
            ExternalProduct(
                tenant_id=tenant.id,
                connection_id=connection.id,
                external_item_id="ITEM-TEA",
                external_variation_id="VAR-TEA",
                name="Tea",
                variation_name="Pot",
                price_cents=300,
            ),
            WebhookEvent(
                provider="square",
                event_id="evt-1",
                event_type="order.updated",
                tenant_id=tenant.id,
                received_at=NOW - timedelta(hours=1),
                status="processed",
            ),
        ]
    )
    db.commit()
    pos.orders = [order("o-1", latte("A", 2, "MOD-ICE"))]
    ingest_orders(db, org, NOW)
    db.commit()
    _jobs()
    db.expire_all()
    monkeypatch.setattr(connections, "adapter_for", lambda _provider: Revoker())
    monkeypatch.setattr(connections, "_held", lambda _c: Credentials("a", None, None, "M-1"))
    sent: list[tuple[str, str, str]] = []

    def capture(_db, _tenant_id, to_email, _subject, _html, kind, text):
        sent.append((to_email, kind, text))
        return True

    monkeypatch.setattr(connections, "send_email", capture)
    return org, pos, connection, milk, sent


def ended_long_ago(db, connection: ProviderConnection) -> None:
    connection.ended_at = datetime.now(UTC) - POS_COPIES_KEPT - timedelta(hours=1)
    db.commit()


def counts(db) -> dict[str, int]:
    return {model.__tablename__: len(db.scalars(select(model)).all()) for model in KEPT} | {
        "external_order_lines": len(db.scalars(select(ExternalOrderLine)).all()),
        "webhook_events": len(db.scalars(select(WebhookEvent)).all()),
    }


def test_c_82_disconnecting_tells_the_owners_when_the_copies_go_and_deletes_nothing_yet(db, copied):
    org, _pos, connection, _milk, sent = copied
    before = counts(db)
    assert before["external_orders"] == 1 and before["order_cursors"] == 1

    disconnect(db, org, "square")
    db.commit()
    assert connection.ended_at is not None
    due = copies_due_at(connection)
    assert due == connection.ended_at + POS_COPIES_KEPT
    _jobs()
    [(to, kind, text)] = sent
    assert (to, kind) == ("owner@rosewood.test", "connection_disconnected")
    assert f"will be deleted on {due:%d %b %Y}" in text
    assert "unless you reconnect" in text
    db.expire_all()
    assert email_owners(db, org, connection.id) == 0, "once per disconnect"

    scheduler.queue_pos_copy_deletions()
    _jobs()
    assert delete_copies(db, org, connection.id) == {}, "not due for 30 days"
    db.expire_all()
    assert counts(db) == before


def test_c_82_thirty_days_on_the_copies_go_and_the_business_records_stay(db, location, copied):
    org, _pos, connection, milk, _sent = copied
    disconnect(db, org, "square")
    db.commit()
    _jobs()
    [sale] = _sales(db, "order:o-1")
    held = balance(db, org, location.id, milk.id)
    mappings = [
        (m.id, m.status, m.product_variation_id) for m in db.scalars(select(ProductMapping))
    ]

    ended_long_ago(db, connection)
    scheduler.queue_pos_copy_deletions()
    _jobs()
    db.expire_all()

    assert counts(db) == {
        "external_locations": 0,
        "external_products": 1,  # the mapped latte, as its ids alone
        "external_modifiers": 1,  # the mapped light ice, likewise
        "external_orders": 0,
        "order_cursors": 0,
        "external_order_lines": 0,
        "webhook_events": 0,
    }
    latte_row = db.scalars(select(ExternalProduct)).one()
    assert (latte_row.external_variation_id, latte_row.name, latte_row.variation_name) == (
        "VAR-LATTE",
        "",
        "",
    )
    assert (latte_row.price_cents, latte_row.category, latte_row.active) == (None, None, False)
    ice = db.scalars(select(ExternalModifier)).one()
    assert (ice.external_modifier_id, ice.name, ice.list_name, ice.active) == (
        "MOD-ICE",
        "",
        "",
        False,
    )

    # The business's own records: its sale, its stock, its mappings and its location's Square id.
    assert [s.id for s in _sales(db, "order:o-1")] == [sale.id]
    assert balance(db, org, location.id, milk.id) == held
    assert [
        (m.id, m.status, m.product_variation_id) for m in db.scalars(select(ProductMapping))
    ] == mappings
    assert db.get(Location, location.id).provider_location_id == "SQ-1"

    connection = db.get(ProviderConnection, connection.id)
    assert connection.copies_deleted_at is not None
    [event] = db.scalars(
        select(AuditEvent).where(AuditEvent.action == "connection.copies_deleted")
    ).all()
    assert event.after["orders"] == 1 and event.after["locations"] == 1
    assert event.after["products"] == 1 and event.after["products_kept_as_ids"] == 1

    # Repeated, it finds nothing to do.
    scheduler.queue_pos_copy_deletions()
    assert delete_copies(db, org, connection.id, datetime.now(UTC) + timedelta(days=99)) == {}


def test_c_82_reconnecting_within_the_thirty_days_cancels_the_deletion(db, copied):
    org, _pos, connection, _milk, _sent = copied
    disconnect(db, org, "square")
    db.commit()
    before = counts(db)

    connect(db, org, "square", Credentials("a2", "r2", NOW + timedelta(days=30), "M-1"))
    db.commit()
    assert (connection.ended_at, copies_due_at(connection)) == (None, None)
    later = datetime.now(UTC) + POS_COPIES_KEPT + timedelta(days=1)
    assert delete_copies(db, org, connection.id, later) == {}
    scheduler.queue_pos_copy_deletions()
    _jobs()
    db.expire_all()
    assert counts(db) == before


def test_c_82_a_reconnect_after_the_deletion_fills_the_ids_in_and_the_mappings_hold(
    db, location, copied
):
    org, pos, connection, milk, _sent = copied
    disconnect(db, org, "square")
    db.commit()
    _jobs()
    ended_long_ago(db, connection)
    scheduler.queue_pos_copy_deletions()
    _jobs()
    db.expire_all()
    latte_id = db.scalars(select(ExternalProduct.id)).one()

    connection = connect(db, org, "square", Credentials("a2", "r2", None, "M-1"))
    pos_catalog.store_catalog(
        db,
        org,
        connection,
        Catalog(
            products=(
                NormalizedProduct("ITEM-LATTE", "VAR-LATTE", "Latte", "12 oz", None, True, 450),
            ),
            modifiers=(NormalizedModifier("MOD-ICE", "Drink", "Light ice"),),
        ),
    )
    db.commit()
    refilled = db.get(ExternalProduct, latte_id)
    assert (refilled.name, refilled.price_cents, refilled.active) == ("Latte", 450, True)
    mapping = db.scalars(
        select(ProductMapping).where(ProductMapping.external_product_id == latte_id)
    ).one()
    assert mapping.status == "active", "no re-mapping"

    # A first read after it: a new cursor 7 days back, and a new order sells the mapped size.
    later = NOW + timedelta(minutes=30)
    pos.orders = [order("o-2", latte("B", 1), at=later)]
    before = balance(db, org, location.id, milk.id)
    ingest_orders(db, org, later)
    db.commit()
    _jobs()
    db.expire_all()
    [sale] = _sales(db, "order:o-2")
    assert [ln.product_variation_id for ln in sale.lines] == [mapping.product_variation_id]
    assert balance(db, org, location.id, milk.id) == before - 200
    cursor = db.scalars(select(OrderCursor)).one()
    assert (later.date() - cursor.lines_from).days <= 7


def test_c_82_a_revocation_starts_the_same_clock_and_its_email_gives_the_date(db, copied):
    org, _pos, connection, _milk, sent = copied
    connections.mark_revoked(db, org, connection)
    db.commit()
    due = copies_due_at(connection)
    assert due == connection.ended_at + POS_COPIES_KEPT
    _jobs()
    [(_to, kind, text)] = sent
    assert kind == "connection_revoked"
    assert f"will be deleted on {due:%d %b %Y}" in text

    # Thirty days on, the copies go, and the tokens kept for an operator to restore go too.
    ended_long_ago(db, connection)
    assert delete_copies(db, org, connection.id)["orders"] == 1
    db.commit()
    assert (connection.access_token_enc, connection.refresh_token_enc) == (None, None)


def test_the_pages_promise_the_period_the_deletion_keeps():
    assert LEGAL.square_delete_days == POS_COPIES_KEPT.days == 30


def test_c_82_with_another_square_account_connected_only_the_old_ones_events_go(db, copied):
    org, _pos, connection, _milk, _sent = copied
    disconnect(db, org, "square")
    db.commit()
    ended_long_ago(db, connection)
    db.add(
        WebhookEvent(
            provider="square",
            event_id="evt-0",
            event_type="order.updated",
            tenant_id=connection.tenant_id,
            received_at=connection.ended_at - timedelta(hours=1),
            status="processed",
        )
    )
    connect(db, org, "square", Credentials("b", "rb", None, "M-2"))
    db.commit()

    assert delete_copies(db, org, connection.id)["webhook_events"] == 1
    db.commit()
    assert [e.event_id for e in db.scalars(select(WebhookEvent))] == ["evt-1"]
