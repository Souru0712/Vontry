"""Every exception leads to where it is fixed, on both screens, and only to a page the person's
role can open (CMD-FR-01, REC-FR-15, AC-CMD-01, ADR-0049)."""

import re
from datetime import date, timedelta
from html import unescape

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.access import OrgContext
from app.access.permissions import ROLE_PERMISSIONS, role_permissions
from app.counts import post_count, record_line, start_count
from app.exceptions import listing, record_exception
from app.items import NewItem, create_item
from app.main import app
from app.models import ItemLocation, Membership, User
from app.receivings import add_line, post_receiving, start_receiving
from app.security import hash_password
from app.suppliers import SupplierFields, add_supplier_item, create_supplier, record_price
from app.transform.exceptions import Finding
from app.web import dashboard

PASSWORD = "a-good-password"  # noqa: S105 (the test accounts', as in conftest)
DAY = date.today() - timedelta(days=2)
FIX = re.compile(r'<a class="btn small(?: secondary)?" href="([^"]+)">([^<]+)</a>')


@pytest.fixture
def problems(db, tenant, location, monkeypatch):
    """One open exception of each kind that leads to a page of its own, by the page it leads to."""
    monkeypatch.setattr(dashboard, "ATTENTION_SHOWN", 50)  # the dashboard lists them all
    org = OrgContext(tenant_id=tenant.id, permissions=role_permissions("owner"))

    def item(name, quantity):
        return create_item(
            db,
            org,
            NewItem(
                name=name,
                location_ids=[location.id],
                dimension="count",
                display_unit="each",
                quantity=quantity,
                cost_per_unit="5.00",
            ),
        )

    avocados, turkey = item("Avocados", "0"), item("Sliced turkey", "100")

    delivery = start_receiving(db, org, location_id=location.id)
    short = {"invoiced": "24", "arrived": "18", "accepted": "18"}
    add_line(db, org, delivery.id, inventory_item_id=avocados.id, **short)
    post_receiving(db, org, delivery.id)

    roaster = create_supplier(db, org, SupplierFields(name="Empire Coffee Roasters"))
    beans = add_supplier_item(
        db,
        org,
        roaster.id,
        inventory_item_id=avocados.id,
        purchase_unit="case",
        pack_quantity="6",
        price="10.00",
    )
    record_price(db, org, beans.id, 1260)

    count = start_count(db, org, location_id=location.id, scope="full")
    record_line(db, org, count.id, turkey.id, [("10", "each")])
    post_count(db, org, count.id)

    stocked = db.scalars(
        select(ItemLocation).where(ItemLocation.inventory_item_id == avocados.id)
    ).one()
    here = f"{location.id}:"
    for kind, subject_type, subject_id in (
        ("unmapped_product", "pos_item", here + "SQ-VAR-9"),
        ("unmapped_product", "pos_modifier", "SQ-MOD-4"),
        ("sales_missing", "location_day", here + DAY.isoformat()),
        ("sales_source_overlap", "location_day", here + DAY.isoformat()),
        ("pos_reconciliation_mismatch", "location_day", here + DAY.isoformat()),
        ("missing_cost", "item_location", f"{avocados.id}:{location.id}"),
        ("out_of_stock", "stock_item", str(stocked.id)),
        ("sync_failure", "provider_connection", "1"),
    ):
        record_exception(
            db, org, Finding(kind, subject_type, subject_id, f"{kind} on {subject_type}")
        )
    db.commit()
    return {
        "Review the delivery": f"/app/deliveries/{delivery.id}",
        "Review the invoice line": f"/app/suppliers/{roaster.id}",
        "Map the product": "/app/mappings",
        "Enter the day's sales": f"/app/sales/daily?location={location.id}&day={DAY}",
        "Review the count": f"/app/counts/{count.id}",
        "Enter the cost": f"/app/catalog/{avocados.id}",
        "Receive it, or count it": "/app/receiving",
        "Check the connection": "/app/connection",
        "Sync again": "/app/connection/history",
    }, f"/app/catalog/{avocados.id}"


def signed_in(db, tenant, role) -> TestClient:
    email = "owner@rosewood.test"
    if role != "owner":
        email = f"{role}@rosewood.test"
        user = User(email=email, password_hash=hash_password(PASSWORD))
        db.add(user)
        db.flush()
        db.add(Membership(tenant_id=tenant.id, user_id=user.id, role=role))
        db.commit()
    client = TestClient(app)
    client.__enter__()
    client.post("/login", data={"email": email, "password": PASSWORD})
    return client


def screens(client) -> dict[str, str]:
    """The list of exceptions on each of the two screens that show one."""
    home, page = client.get("/app"), client.get("/app/exceptions")
    assert (home.status_code, page.status_code) == (200, 200)
    attention = home.text[home.text.index('<ul class="attention-list') :]
    return {
        "dashboard": attention[: attention.index("</ul>")],
        "exceptions": page.text[page.text.index("<tbody>") : page.text.index("</tbody>")],
    }


def fixes(section: str) -> dict[str, str]:
    return {unescape(label): unescape(href) for href, label in FIX.findall(section)}


def test_ac_cmd_01_each_exception_leads_to_its_record_on_both_screens(db, tenant, problems):
    expected, _ = problems
    for name, section in screens(signed_in(db, tenant, "owner")).items():
        assert fixes(section) == expected, name
        # A kind with no page of its own says what to do, and pretends to no link.
        assert ">Keep one source</span>" in section, name


def test_the_subject_is_named_as_a_person_knows_it(db, tenant, problems):
    owner = OrgContext(tenant_id=tenant.id, permissions=role_permissions("owner"))
    names = {(v.type, v.subject_type): v.subject_name for v in listing(db, owner)}
    assert names["unmapped_product", "pos_item"] == "POS product"
    assert names["unmapped_product", "pos_modifier"] == "POS modifier"
    assert names["receiving_discrepancy", "receiving"].startswith("Delivery ")
    assert names["price_variance", "supplier_item"] == "Empire Coffee Roasters"
    assert names["sales_missing", "location_day"] == f"{DAY:%a %d %b}"


@pytest.mark.parametrize("role", sorted(ROLE_PERMISSIONS))
def test_no_role_is_shown_a_link_it_cannot_open(db, tenant, problems, role):
    client = signed_in(db, tenant, role)
    for name, section in screens(client).items():
        links = {unescape(href) for href in re.findall(r'href="([^"]+)"', section)}
        assert links, name
        for link in links:
            answer = client.get(link)
            assert answer.status_code == 200, f"{role} on the {name}: {link}"


@pytest.mark.parametrize(
    ("role", "without"),
    [
        ("manager", {"Check the connection", "Sync again"}),
        (
            "employee",
            {"Map the product", "Enter the day's sales", "Check the connection", "Sync again"},
        ),
        (
            "read_only",
            {
                "Review the delivery",
                "Map the product",
                "Enter the day's sales",
                "Check the connection",
                "Sync again",
            },
        ),
    ],
)
def test_a_role_that_cannot_open_the_page_reads_what_to_do_without_a_link(
    db, tenant, problems, role, without
):
    expected, item_page = problems
    # Money problems are not an Employee's to see at all (REC-FR-16).
    hidden = {"Review the invoice line", "Enter the cost"} if role == "employee" else set()
    linked = {k: v for k, v in expected.items() if k not in without | hidden}
    if role == "read_only":  # cannot receive, so the record itself
        linked["Receive it, or count it"] = item_page
    for name, section in screens(signed_in(db, tenant, role)).items():
        assert fixes(section) == linked, name
        text = unescape(section)
        assert all(f">{label}</span>" in text for label in without), name
        assert not any(label in text for label in hidden), name
