"""FE-4 (ADR-0106; FRONTEND_ARCHITECTURE_PLAN §3.3, §4, §8.3): the layout contract, enforced.

Every page extends the layout of its area; each layout extends `layouts/_document.html` and
includes only its own partials and the shared ones; pages include no chrome; and every response
names the surface that rendered it (`data-surface`), which matches its URL. FE-1 recorded the
state before: one `base.html` that chose its header by whether the route passed a business. The
pages that showed the wrong header now show their area's: the page of a refused change (N-1,
C-81 D-2), the founder's business page (N-2, D-2) and the console's other pages (N-12, C-93).
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.access.permissions import role_permissions
from app.db import SessionLocal
from app.main import app
from app.models import Membership, SubscriptionStatus, Tenant, User
from app.security import hash_password
from app.web.navigation import build
from tests.test_async_correctness import api_routes
from tests.test_audit import corner  # noqa: F401  (the fixture, by name)
from tests.test_founder import _open, founder  # noqa: F401
from tests.test_isolation import CASES, PATH_ROWS, world  # noqa: F401

TEMPLATES = Path(__file__).resolve().parent.parent / "app" / "web" / "templates"
EXTENDS = re.compile(r"{%-?\s*extends\s+\"([^\"]+)\"")
INCLUDE = re.compile(r"{%-?\s*include\s+\"([^\"]+)\"")
AREAS = {"app", "auth", "marketing", "founder"}
# The partial folders each layout may reach.
PARTIALS = {
    "layouts/_document.html": {"shared"},
    "layouts/marketing.html": {"shared", "marketing"},
    "layouts/auth.html": {"shared", "auth"},
    "layouts/app.html": {"shared", "app"},
    "layouts/founder.html": {"shared", "founder"},
    "layouts/standalone.html": {"shared"},
}
# Errors where no header can be relied on; the other error pages are the application's.
STANDALONE = {"errors/404_alone.html", "errors/500.html"}
MARKETING = {"/", "/pricing", "/terms", "/privacy", "/subprocessors", "/support"}
SURFACE = re.compile(r'<body data-surface="([a-z]*)">')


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
    """Pages extend their area's layout; the layouts extend the document (base.html went in
    FE-7); partials, components, page partials and emails extend nothing."""
    if name in STANDALONE:
        return "layouts/standalone.html"
    folder, _, file = name.rpartition("/")
    if folder == "errors":
        return "layouts/app.html"
    if folder in {"email", "components"} or folder.startswith("partials") or file.startswith("_"):
        return None
    if folder == "layouts":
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
        if name.startswith(("layouts/", "partials/")):
            continue
        bad = [n for n in INCLUDE.findall(text) if not re.fullmatch(r"app/_[\w]+\.html", n)]
        if bad:
            wrong[name] = bad
    assert wrong == {}


def surface(path: str) -> str:
    if path.startswith(("/app", "/billing")):
        return "app"
    if path.startswith("/founder"):
        return "founder"
    return "marketing" if path in MARKETING else "auth"


def chrome(html: str) -> str:
    """Which header a page shows: the landing page's, signing in's, the founder's, the
    application's or the public site's."""
    head = html.split("</header>", 1)[0]
    if 'class="auth-header"' in head:
        return "auth"
    if 'class="site-head"' in head:
        return "landing"
    if 'href="/founder/health"' in head:
        return "founder"
    if 'action="/logout"' in head:
        return "app"
    if 'href="/signup">Start free</a>' in head:
        return "public"
    return "none"


HEADER = {"app": "app", "founder": "founder", "auth": "auth", "marketing": "public"}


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


def test_the_page_of_a_refused_change_has_the_application_header(corner):  # noqa: F811
    """N-1 (C-81 D-2): a read-only business's member asks to change something and gets the 402
    page with the application's header and Log out; with no business in its context, the
    business's own banners stay hidden there, as before. Its words are C-122's (AC: only an Owner
    is shown the plans)."""
    owner, _clients = corner
    with SessionLocal() as db:
        tenant = db.scalars(select(Tenant).where(Tenant.name == "Corner Cafe")).one()
        tenant.subscription_status = SubscriptionStatus.CANCELED
        tenant.trial_ends_at = datetime.now(UTC) - timedelta(days=1)
        db.commit()
    assert "Subscribe" in owner.get("/app/settings").text  # the notice an app page shows
    response = owner.post("/app/settings/business", data={"business_name": "Renamed"})
    assert response.status_code == 402
    assert "<h1>Your change was not saved</h1>" in response.text
    assert shown(response.text) == ("app", "app")
    assert "Subscribe" not in response.text
    assert ">See the plans</a>" in response.text
    assert "Ask an Owner to subscribe." not in response.text
    assert "aria-current" not in response.text, "the page refused is not one the menus lead to"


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


def test_the_header_and_the_phone_show_each_role_its_own_navigation(world):
    """One list (app/web/navigation.py, tested in tests/test_navigation.py) reaches the page: the
    groups and the current group's pages in the header, the bar and More at its foot."""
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
            html = person.get("/app/catalog").text
            nav = build("/app/catalog", role_permissions(role))
            header, rest = html.split("</header>", 1)
            groups, second = header.split('<nav class="sub" aria-label="Stock">')
            link = re.compile(
                r'<a href="(/app[^"]*)"(?: aria-current="(\w+)")?>(?:<svg.*?</svg>)?'
                r"(?:<span>)?([^<]+)<",
                re.S,
            )
            assert link.findall(groups) == [
                (g.href, "true" if g.current else "", g.label) for g in nav.groups
            ], role
            assert link.findall(second) == [
                (n.href, n.current or "", n.label) for n in nav.group.links
            ], role
            bar, more = rest.split('<div class="more-sheet"')
            assert link.findall(bar.split('<nav class="phone-bar"')[1]) == [
                (n.href, n.current or "", n.label) for n in nav.bar
            ], role
            assert link.findall(more) == [
                (n.href, n.current or "", n.label) for g in nav.more for n in g.links
            ], role
            assert 'href="/app/catalog" aria-current="page">Items<' in second
            assert more.count('action="/logout"') == header.count('action="/logout"') == 1
