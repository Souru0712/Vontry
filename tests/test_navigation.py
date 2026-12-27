"""RD-1 (DESIGN_SCREEN_SPECS §1.1; C-110, C-120): the grouped navigation. Every link of the old strip
is still there for whoever holds its permission, the phone reaches each one from the bar or More, and
every page of the application marks one link, its own or the one it belongs to."""

from __future__ import annotations

import pytest

from app.access.permissions import ALL_PERMISSIONS, role_permissions
from app.main import app
from app.web.navigation import GROUPS, build
from tests.test_async_correctness import api_routes

# The strip as it was until RD-1: (href, label, permission).
STRIP = {
    ("/app/floor", "Today", "inventory.view"),
    ("/app", "Inventory", "inventory.view"),
    ("/app/catalog", "Items", "inventory.view"),
    ("/app/products", "Products", "recipe.view"),
    ("/app/scan", "Scan", "inventory.view"),
    ("/app/receiving", "Receiving", "receiving.record"),
    ("/app/deliveries", "Deliveries", "receiving.record"),
    ("/app/counts", "Counts", "inventory.view"),
    ("/app/expiring", "Expiring", "inventory.view"),
    ("/app/sales/daily", "Sales", "sales.record"),
    ("/app/sales/import", "Import", "sales.import"),
    ("/app/usage", "Usage", "sales.record"),
    ("/app/production", "Production", "production.record"),
    ("/app/waste", "Waste", "waste.record"),
    ("/app/exceptions", "Exceptions", "exception.view"),
    ("/app/promotions", "Promotions", "reports.financial"),
    ("/app/reorder", "Reorder", "reorder.view"),
    ("/app/suppliers", "Suppliers", "reorder.view"),
    ("/app/reports", "Reports", "reports.operational"),
    ("/app/settings", "Settings", None),
}
GROUPED = {
    "Today": ["Today"],
    "Stock": ["Inventory", "Counts", "Expiring", "Items", "Scan"],
    "Receiving": ["Receiving", "Deliveries", "Suppliers"],
    "Use": ["Sales", "Import", "Usage", "Production", "Waste"],
    "Menu": ["Products"],
    "Review": ["Exceptions", "Reorder", "Promotions", "Reports"],
    "Settings": ["Settings"],
}
# Which link a page with no link of its own marks (C-120).
BELONGS = {
    "/app/audit": "Settings",
    "/app/catalog/categories": "Items",
    "/app/catalog/new": "Items",
    "/app/catalog/{inventory_item_id}": "Items",
    "/app/catalog/{inventory_item_id}/adjust": "Items",
    "/app/catalog/{inventory_item_id}/history": "Items",
    "/app/catalog/{inventory_item_id}/recipes": "Items",
    "/app/connection": "Settings",
    "/app/connection/history": "Settings",
    "/app/counts/{count_id}": "Counts",
    "/app/deliveries/{receiving_id}": "Deliveries",
    "/app/expiring/batches/{batch_id}": "Expiring",
    "/app/exports": "Settings",
    "/app/health": "Reports",
    "/app/items/import": "Items",
    "/app/items/import/{digest}": "Items",
    "/app/items/new": "Items",
    "/app/items/quick-add": "Items",
    "/app/locations": "Settings",
    "/app/locations/new": "Settings",
    "/app/locations/{location_id}": "Settings",
    "/app/locations/{location_id}/sales-source": "Settings",
    "/app/mappings": "Settings",
    "/app/mappings/products/{external_product_id}/reprocess": "Settings",
    "/app/onboarding/count": "Counts",
    "/app/products/new": "Products",
    "/app/products/{product_id}": "Products",
    "/app/receiving/{document_id}": "Receiving",
    "/app/recipes/{kind}/{owner_id}": "Products",
    "/app/recipes/{kind}/{owner_id}/apply": "Products",
    "/app/recipes/{kind}/{owner_id}/edit": "Products",
    "/app/report": "Reports",
    "/app/sales/import/{import_id}": "Import",
    "/app/settings/alerts": "Settings",
    "/app/settings/business": "Settings",
    "/app/settings/deletion": "Settings",
    "/app/settings/mfa": "Settings",
    "/app/subscription": "Settings",
    "/app/suppliers/{supplier_id}": "Suppliers",
    "/app/team": "Settings",
    "/app/valuation": "Reports",
    "/app/waste/log": "Waste",
    "/billing/success": "Settings",
}
# Addresses that answer with a file, a picture or data, so no page marks anything there.
NOT_PAGES = {
    "/app/exports/{export_id}/download",
    "/app/items/import/template.csv",
    "/app/receiving/{document_id}/image",
    "/app/reorder.csv",
    "/app/reports.csv",
    "/app/scan/codes/{stock_item_id}",
    "/app/scan/lookup",
}


def links(groups) -> list[tuple[str, str]]:
    return [(link.href, link.label) for group in groups for link in group.links]


def current(groups) -> list[tuple[str, str, str]]:
    return [(g.label, n.label, n.current) for g in groups for n in g.links if n.current]


def test_the_groups_hold_every_link_of_the_old_strip_with_its_permission():
    held = {(n.href, n.label, n.permission) for group in GROUPS for n in group.links}
    assert held == STRIP
    assert {g.label: [n.label for n in g.links] for g in GROUPS} == GROUPED
    assert {p for _href, _label, p in STRIP if p} <= ALL_PERMISSIONS


@pytest.mark.parametrize(
    ("role", "count"),
    [("owner", 20), ("administrator", 20), ("manager", 20), ("employee", 15), ("read_only", 13)],
)
def test_a_role_reaches_the_links_it_had_from_the_header_and_from_the_phone(role, count):
    granted = role_permissions(role)
    nav = build("/app/floor", granted)
    may = {(href, label) for href, label, p in STRIP if p is None or p in granted}
    assert set(links(nav.groups)) == may and len(may) == count
    # The phone: the bar's addresses and More's, none twice and none missing.
    bar = [link.href for link in nav.bar]
    more = [href for href, _label in links(nav.more)]
    assert sorted(bar + more) == sorted(href for href, _label in may)
    assert all(group.links for group in (*nav.groups, *nav.more))  # never an empty group


def test_an_employee_who_enters_sales_gets_its_two_links():
    nav = build("/app/floor", role_permissions("employee") | {"sales.record"})
    use = next(group for group in nav.groups if group.label == "Use")
    assert [link.label for link in use.links] == ["Sales", "Usage", "Production", "Waste"]
    assert len(links(nav.groups)) == 17


def test_the_phone_bar_leaves_out_what_the_person_may_not_do():
    words = {
        role: [n.label for n in build("/app", role_permissions(role)).bar]
        for role in ("owner", "employee", "read_only")
    }
    assert words["owner"] == words["employee"] == ["Today", "Receive", "Count", "Waste"]
    assert words["read_only"] == ["Today", "Count"]


def test_a_groups_own_link_goes_to_its_first_page_the_person_may_open():
    def first(role: str) -> dict[str, str]:
        return {g.label: g.href for g in build(None, role_permissions(role)).groups}

    assert first("owner")["Use"] == "/app/sales/daily"
    assert first("employee")["Use"] == "/app/production"
    assert first("read_only")["Receiving"] == "/app/suppliers"
    assert "Use" not in first("read_only")


def test_every_page_marks_its_own_link_or_the_one_it_belongs_to():
    owner = role_permissions("owner")
    own = {href: label for href, label, _p in STRIP}
    paths = {
        route.path
        for route in api_routes(app.routes)
        if "GET" in route.methods and route.path.startswith(("/app", "/billing"))
    }
    assert paths == set(own) | set(BELONGS) | NOT_PAGES, "a new page: say which link it marks"
    for path in paths - NOT_PAGES:
        nav = build(path, owner)
        marks = current(nav.groups)
        assert len(marks) == 1, path
        _group, label, value = marks[0]
        assert (label, value) == ((own[path], "page") if path in own else (BELONGS[path], "true"))
        assert nav.group is not None and nav.group.current
        # On the phone it is marked once: in the bar, or in More with More itself marked.
        in_bar = [link for link in nav.bar if link.current]
        assert len(in_bar) + len(current(nav.more)) == 1, path
        assert nav.more_current is not bool(in_bar), path


def test_a_refused_change_or_a_missing_page_marks_nothing():
    nav = build(None, role_permissions("owner"))
    assert nav.group is None and not nav.more_current
    assert not current(nav.groups) and not [link for link in nav.bar if link.current]
    assert build("/application", role_permissions("owner")).group is None
