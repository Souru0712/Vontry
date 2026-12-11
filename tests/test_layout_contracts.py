"""FE-1 (ADR-0106): which layout every template extends, and which header each page shows, recorded
as they are today: one `base.html` that picks its chrome by whether the route passed a business.

These are a record, not the target. FE-4 replaces them with the contract of the four layouts
(C-81): each area extends its own layout and every page states its surface. The pages recorded
below as showing the wrong header are the defects FE-4 corrects: the "Not on your plan" page
(N-1, D-2), the founder's business page (N-2, D-2) and the console's other pages (N-12, PD-77).
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import SubscriptionStatus, Tenant
from tests.test_async_correctness import api_routes
from tests.test_audit import corner  # noqa: F401  (the fixture, by name)
from tests.test_founder import _open, founder  # noqa: F401
from tests.test_isolation import CASES, PATH_ROWS, world  # noqa: F401

TEMPLATES = Path(__file__).resolve().parent.parent / "app" / "web" / "templates"
EXTENDS = re.compile(r"{%-?\s*extends\s+\"([^\"]+)\"")
AREAS = {"app", "auth", "marketing", "founder"}


def parent(template: Path) -> str | None:
    found = EXTENDS.findall(template.read_text(encoding="utf-8"))
    assert len(found) <= 1, f"{template}: more than one extends"
    return found[0] if found else None


def expected_parent(name: str) -> str | None:
    """Today: every page extends base.html; the landing page, page partials, emails and the
    component macros (FE-5, imported, never extended or extending) stand alone."""
    folder, file = (name.split("/", 1) + [""])[:2] if "/" in name else ("", name)
    if name == "base.html" or folder in {"email", "components"} or file.startswith("_"):
        return None
    if name == "marketing/landing.html":
        return None
    assert folder in AREAS, f"{name}: a template outside the known areas; give it its rule here"
    return "base.html"


def test_every_template_extends_the_layout_of_its_area():
    wrong = {}
    for template in sorted(TEMPLATES.rglob("*.html")):
        name = template.relative_to(TEMPLATES).as_posix()
        if parent(template) != expected_parent(name):
            wrong[name] = (parent(template), expected_parent(name))
    assert wrong == {}


def chrome(html: str) -> str:
    """Which header a page shows: the landing page's, the application's or the public one."""
    head = html.split("</header>", 1)[0]
    if 'class="site-head"' in head:
        return "landing"
    if 'action="/logout"' in head:
        return "app"
    if 'href="/signup">Start free</a>' in head:
        return "public"
    return "none"


def expected_chrome(path: str) -> str:
    if path == "/":
        return "landing"
    return "app" if path.startswith(("/app", "/billing")) else "public"


def test_each_page_an_owner_opens_shows_the_header_of_its_area(world):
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
            seen[route.path] = chrome(response.text)
    assert len(seen) >= 50, f"only {len(seen)} pages"
    wrong = {path: got for path, got in seen.items() if got != expected_chrome(path)}
    assert wrong == {}


def test_a_visitor_sees_the_public_header_and_the_landing_page_its_own(db):
    with TestClient(app) as visitor:
        for path in ("/", "/pricing", "/terms", "/privacy", "/subprocessors", "/support", "/login"):
            assert chrome(visitor.get(path).text) == expected_chrome(path), path


def test_recorded_defect_the_not_on_your_plan_page_shows_the_public_header(corner):  # noqa: F811
    """N-1: a read-only business's member asks to change something and gets the 402 page with
    the visitor's header (Start free, no Log out). FE-4 gives it the application's (C-81 D-2)."""
    owner, _clients = corner
    with SessionLocal() as db:
        tenant = db.scalars(select(Tenant).where(Tenant.name == "Corner Cafe")).one()
        tenant.subscription_status = SubscriptionStatus.CANCELED
        tenant.trial_ends_at = datetime.now(UTC) - timedelta(days=1)
        db.commit()
    response = owner.post("/app/settings/business", data={"business_name": "Renamed"})
    assert response.status_code == 402
    assert "Not on your plan" in response.text
    assert chrome(response.text) == "public"


def test_recorded_defect_the_founder_console_mixes_headers(founder):  # noqa: F811
    """N-2 and N-12: the business page shows the application's header (and that business's
    banners); the console's other pages show the visitor's. FE-4 gives all of them the founder
    layout's header (C-81 D-2; PD-77 for the three others)."""
    _open(founder)
    with SessionLocal() as db:
        business = db.scalars(select(Tenant).where(Tenant.name == "Corner Cafe")).one().id
    seen = {
        path: chrome(founder.get(path).text)
        for path in (
            "/founder",
            "/founder/health",
            "/founder/verify",
            f"/founder/tenants/{business}",
        )
    }
    assert seen == {
        "/founder": "public",
        "/founder/health": "public",
        "/founder/verify": "public",
        f"/founder/tenants/{business}": "app",
    }
