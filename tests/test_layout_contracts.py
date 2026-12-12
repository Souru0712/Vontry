"""FE-4 (ADR-0106; FRONTEND_ARCHITECTURE_PLAN §3.3, §4, §8.3): the layout contract, enforced.

Every page extends the layout of its area; each layout extends `layouts/_document.html` and
includes only its own partials and the shared ones; pages include no chrome; and every response
names the surface that rendered it (`data-surface`), which matches its URL. FE-1 recorded the
state before: one `base.html` that chose its header by whether the route passed a business. The
pages that showed the wrong header now show their area's: the "Not on your plan" page (N-1,
C-81 D-2), the founder's business page (N-2, D-2) and the console's other pages (N-12, C-93).
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.access.permissions import ALL_PERMISSIONS, role_permissions
from app.db import SessionLocal
from app.main import app
from app.models import Membership, SubscriptionStatus, Tenant, User
from app.security import hash_password
from tests.test_async_correctness import api_routes
from tests.test_audit import corner  # noqa: F401  (the fixture, by name)
from tests.test_founder import _open, founder  # noqa: F401
from tests.test_isolation import CASES, PATH_ROWS, world  # noqa: F401

TEMPLATES = Path(__file__).resolve().parent.parent / "app" / "web" / "templates"
EXTENDS = re.compile(r"{%-?\s*extends\s+\"([^\"]+)\"")
INCLUDE = re.compile(r"{%-?\s*include\s+\"([^\"]+)\"")
AREAS = {"app", "auth", "marketing", "founder"}
# The partial folders each layout may reach. Sign-in keeps the public site's header (plan §4.2).
PARTIALS = {
    "layouts/_document.html": {"shared"},
    "layouts/marketing.html": {"shared", "marketing"},
    "layouts/auth.html": {"shared", "marketing"},
    "layouts/app.html": {"shared", "app"},
    "layouts/founder.html": {"shared", "founder"},
}
MARKETING = {"/", "/pricing", "/terms", "/privacy", "/subprocessors", "/support"}
SURFACE = re.compile(r'<body data-surface="([a-z]*)">')
# The application's navigation as base.html built it until FE-4: (href, label, permission).
NAV = [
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
]


def templates() -> dict[str, str]:
    return {
        path.relative_to(TEMPLATES).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(TEMPLATES.rglob("*.html"))
    }


def parent(text: str) -> str | None:
    found = EXTENDS.findall(text)
    assert len(found) <= 1, "more than one extends"
    return found[0] if found else None


def expected_parent(name: str) -> str | None:
    """Pages extend their area's layout; the layouts (and base.html, legacy until FE-7) extend
    the document; partials, components, page partials and emails extend nothing."""
    folder, _, file = name.rpartition("/")
    if folder in {"email", "components"} or folder.startswith("partials") or file.startswith("_"):
        return None
    if name == "base.html" or folder == "layouts":
        return "layouts/_document.html"
    assert folder in AREAS, f"{name}: a template outside the known areas; give it its rule here"
    return f"layouts/{folder}.html"


def test_every_template_extends_the_layout_of_its_area():
    wrong = {}
    for name, text in templates().items():
        if parent(text) != expected_parent(name):
            wrong[name] = (parent(text), expected_parent(name))
    assert wrong == {}


def test_nothing_extends_the_legacy_base_template():
    assert [name for name, text in templates().items() if parent(text) == "base.html"] == []


def reached(layout: str) -> set[str]:
    """Every template a layout includes, itself or through its partials."""
    seen: set[str] = set()
    todo = [layout]
    while todo:
        for included in INCLUDE.findall((TEMPLATES / todo.pop()).read_text(encoding="utf-8")):
            if included not in seen:
                seen.add(included)
                todo.append(included)
    return seen


def test_layouts_include_only_their_own_partials_and_the_shared_ones():
    assert set(PARTIALS) == {n for n in templates() if n.startswith("layouts/")}, "a new layout"
    wrong = {
        layout: sorted(
            name
            for name in reached(layout)
            if name.split("/")[0] != "partials" or name.split("/")[1] not in allowed
        )
        for layout, allowed in PARTIALS.items()
    }
    assert {layout: names for layout, names in wrong.items() if names} == {}
    assert "partials/shared/session_notices.html" in reached("layouts/founder.html")


def test_only_layouts_reach_the_chrome():
    """A page includes only its own area's page partials (app/_*.html); chrome comes from the
    layout it extends."""
    wrong = {}
    for name, text in templates().items():
        if name.startswith(("layouts/", "partials/")) or name == "base.html":
            continue
        bad = [n for n in INCLUDE.findall(text) if not re.fullmatch(r"app/_[\w]+\.html", n)]
        if bad:
            wrong[name] = bad
    assert wrong == {}


def test_the_navigation_names_only_real_permissions():
    assert {permission for _href, _label, permission in NAV if permission} <= ALL_PERMISSIONS


def surface(path: str) -> str:
    if path.startswith(("/app", "/billing")):
        return "app"
    if path.startswith("/founder"):
        return "founder"
    return "marketing" if path in MARKETING else "auth"


def chrome(html: str) -> str:
    """Which header a page shows: the landing page's, the founder's, the application's or the
    public site's."""
    head = html.split("</header>", 1)[0]
    if 'class="site-head"' in head:
        return "landing"
    if 'href="/founder/health"' in head:
        return "founder"
    if 'action="/logout"' in head:
        return "app"
    if 'href="/signup">Start free</a>' in head:
        return "public"
    return "none"


HEADER = {"app": "app", "founder": "founder", "auth": "public", "marketing": "public"}


def expected(path: str) -> tuple[str, str]:
    return surface(path), "landing" if path == "/" else HEADER[surface(path)]


def shown(html: str) -> tuple[str | None, str]:
    found = SURFACE.findall(html)
    return (found[0] if len(found) == 1 else None), chrome(html)


def test_each_page_an_owner_opens_states_the_surface_and_header_of_its_area(world):
    client, mine, _theirs = world
    seen = {}
    for route in api_routes(app.routes):
        if "GET" not in route.methods or route.path.startswith(("/founder", "/static")):
            continue
        try:
            url = route.path.format(**{name: mine[row] for name, row in PATH_ROWS.items()})
        except KeyError:
            continue
        case = CASES.get(("GET", route.path), lambda ids: {})(mine)
        response = client.get(url, follow_redirects=False, **case)
        if response.status_code == 200 and "text/html" in response.headers.get("content-type", ""):
            seen[route.path] = shown(response.text)
    assert len(seen) >= 50, f"only {len(seen)} pages"
    wrong = {path: got for path, got in seen.items() if got != expected(path)}
    assert wrong == {}


def test_each_page_a_visitor_opens_states_the_surface_and_header_of_its_area(db):
    seen = {}
    with TestClient(app) as visitor:
        for route in api_routes(app.routes):
            if "GET" not in route.methods or "{" in route.path:
                continue
            response = visitor.get(route.path, follow_redirects=False)
            if response.status_code == 200 and "text/html" in response.headers.get(
                "content-type", ""
            ):
                seen[route.path] = shown(response.text)
    assert set(MARKETING) | {"/login", "/signup"} <= set(seen), sorted(seen)
    wrong = {path: got for path, got in seen.items() if got != expected(path)}
    assert wrong == {}


def test_the_not_on_your_plan_page_has_the_application_header(corner):  # noqa: F811
    """N-1 (C-81 D-2): a read-only business's member asks to change something and gets the 402
    page with the application's header and Log out; with no business in its context, the
    business's own notices stay hidden there, as before."""
    owner, _clients = corner
    with SessionLocal() as db:
        tenant = db.scalars(select(Tenant).where(Tenant.name == "Corner Cafe")).one()
        tenant.subscription_status = SubscriptionStatus.CANCELED
        tenant.trial_ends_at = datetime.now(UTC) - timedelta(days=1)
        db.commit()
    assert "Subscribe" in owner.get("/app/settings").text  # the notice an app page shows
    response = owner.post("/app/settings/business", data={"business_name": "Renamed"})
    assert response.status_code == 402
    assert "Not on your plan" in response.text
    assert shown(response.text) == ("app", "app")
    assert "Subscribe" not in response.text


def test_every_founder_page_has_the_founder_header(founder):  # noqa: F811
    """N-2 and N-12 (C-81 D-2, C-93): Console, Health and Log out on all four pages; the
    business page shows no application navigation and none of that business's notices."""
    _open(founder)
    with SessionLocal() as db:
        business = db.scalars(select(Tenant).where(Tenant.name == "Corner Cafe")).one()
        business.deletion_due_at = datetime.now(UTC) + timedelta(days=20)
        business_id = business.id
        db.commit()
    for path in (
        "/founder",
        "/founder/health",
        "/founder/verify",
        f"/founder/tenants/{business_id}",
    ):
        html = founder.get(path).text
        head = html.split("</header>", 1)[0].split("<header", 1)[1]
        assert shown(html) == ("founder", "founder"), path
        assert re.findall(r'<a [^>]*href="([^"]+)"', head) == ["/", "/founder", "/founder/health"]
        assert 'action="/logout"' in head, path
        assert "will be deleted on" not in html, path


def test_the_application_navigation_keeps_its_order_labels_and_checks(world):
    """One list (partials/app/nav.html) gives each role the links base.html gave it."""
    client, mine, _theirs = world
    with SessionLocal() as db:
        tenant_id = db.get(Membership, mine["membership"]).tenant_id
        user = User(
            email="eve@rosewood.test",
            password_hash=hash_password("a-good-password"),
            email_verified_at=datetime.now(UTC),
        )
        db.add(user)
        db.flush()
        db.add(Membership(tenant_id=tenant_id, user_id=user.id, role="employee"))
        db.commit()
    with TestClient(app) as employee:
        employee.post("/login", data={"email": "eve@rosewood.test", "password": "a-good-password"})
        for person, role in ((client, "owner"), (employee, "employee")):
            nav = person.get("/app/floor").text.split("</header>", 1)[0].split("<nav>", 1)[1]
            links = re.findall(r'<a href="(/app[^"]*)"[^>]*>([^<]+)</a>', nav)
            granted = role_permissions(role)
            assert links == [(h, label) for h, label, p in NAV if p is None or p in granted], role
            assert re.findall(r'aria-current="page">([^<]+)<', nav) == ["Today"], role
