"""Inventory items defined once per business, with per-location settings (T1.13, C-38, ID-10).

Stock is held on an item location (DM-16, ADR-0099): one item at one location, its quantity the
ledger's balance. A setting may be made with its item's fields; whenever a session flushes one
without an item, this module links it to its item (found by slug and dimension, or created).
Queries that filter or sort on item fields go through the item, using the helpers at the bottom.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Select, event, select
from sqlalchemy.orm import Session

# The module, not its names: app.access imports the models, which import this module last, so
# a process that starts from app.access (the command line does) finds it half-loaded here.
import app.access as access
from app.models import InventoryCategory, InventoryItem, ItemLocation

if TYPE_CHECKING:
    from app.access import OrgContext
from app.transform.items import base_unit, item_slug, item_type


def category_named(
    session: Session | None, tenant_id: int, name: str | None
) -> InventoryCategory | None:
    """The business's category with this name in any case, created if it has none; an
    archived one comes back into use. None for a blank name."""
    name = " ".join((name or "").split())[:120]
    if not name:
        return None
    if session is None:
        raise RuntimeError("add the item to a session before naming its category")
    wanted = name.casefold()
    for pending in session.new:
        if (
            isinstance(pending, InventoryCategory)
            and pending.tenant_id == tenant_id
            and pending.name.casefold() == wanted
        ):
            return pending
    with session.no_autoflush:
        found = next(
            (
                category
                for category in session.scalars(
                    select(InventoryCategory).where(InventoryCategory.tenant_id == tenant_id)
                )
                if category.name.casefold() == wanted
            ),
            None,
        )
    if found is not None:
        found.archived_at = None
        return found
    category = InventoryCategory(tenant_id=tenant_id, name=name)
    session.add(category)
    return category


def _item_values(stock: ItemLocation) -> dict:
    return {
        "name": stock.name,
        "dimension": stock.dimension,
        "base_unit": base_unit(stock.dimension),
        "display_unit": stock.stock_unit,
        "tracks_expiry": stock.tracks_expiry,
        # Perishable stock is what is kept in dated batches until T2.06 says more.
        "tracks_batches": bool(stock.tracks_expiry),
    }


def _lookup(
    session: Session, tenant_id: int, slug: str, pending: dict[tuple[int, str], InventoryItem]
) -> InventoryItem | None:
    """An item with this slug: one created earlier in this flush, or one already stored."""
    return (
        pending.get((tenant_id, slug))
        or session.scalars(
            select(InventoryItem).where(
                InventoryItem.tenant_id == tenant_id, InventoryItem.slug == slug
            )
        ).first()
    )


def _find_item(
    session: Session, stock: ItemLocation, pending: dict[tuple[int, str], InventoryItem]
) -> InventoryItem:
    """The business's item for this setting, created if it has none (DM-5 rules)."""
    existing = _lookup(session, stock.tenant_id, stock.slug, pending)
    slug = item_slug(stock.slug, stock.dimension, existing.dimension if existing else None)
    found = existing if slug == stock.slug else _lookup(session, stock.tenant_id, slug, pending)
    if found is not None:
        return found
    item = InventoryItem(
        tenant_id=stock.tenant_id,
        slug=slug,
        item_type=item_type(stock.retail_per_base_cents),
        **_item_values(stock),
    )
    session.add(item)
    item.category_ref = category_named(session, stock.tenant_id, stock.category)
    pending[(stock.tenant_id, slug)] = item
    return item


def mirror(session: Session, flush_context: object, instances: object) -> None:
    """Before a flush: link each new setting made with its item's fields to that item."""
    pending: dict[tuple[int, str], InventoryItem] = {}
    with session.no_autoflush:
        for setting in [obj for obj in session.new if isinstance(obj, ItemLocation)]:
            if setting.inventory_item is not None or setting.inventory_item_id is not None:
                continue
            setting.inventory_item = _find_item(session, setting, pending)


event.listen(Session, "before_flush", mirror)


# --- reading the split tables -------------------------------------------------------------------


def inventory_items(db: Session, org: OrgContext) -> list[InventoryItem]:
    """The business's items, by name. Definitions are business-wide (C-38)."""
    return list(db.scalars(access.select_scoped(org, InventoryItem).order_by(InventoryItem.name)))


def item_locations(db: Session, org: OrgContext, inventory_item_id: int) -> list[ItemLocation]:
    """An item's settings at the locations org may see."""
    return list(
        db.scalars(
            access.select_scoped(org, ItemLocation)
            .where(ItemLocation.inventory_item_id == inventory_item_id)
            .order_by(ItemLocation.location_id)
        )
    )


def active_stock(org: OrgContext) -> Select[ItemLocation]:
    """Location settings whose item and whose setting are active, within org (DM-16 step 4:
    the setting is the row stock is held on)."""
    return (
        access.select_scoped(org, ItemLocation)
        .join(InventoryItem, InventoryItem.id == ItemLocation.inventory_item_id)
        .where(ItemLocation.is_active.is_(True), InventoryItem.is_active.is_(True))
    )


def by_item_name(query: Select[ItemLocation]) -> Select[ItemLocation]:
    """An active_stock() query in item-name order."""
    return query.order_by(InventoryItem.name)
