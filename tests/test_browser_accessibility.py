"""T4.13 (C-64): axe-core in a real browser on every page an Owner and an Employee see.

tests/test_accessibility.py checks the HTML without a browser. This sees what only a browser can:
colour contrast as rendered, ARIA in use, landmarks, focusable hidden content. WCAG 2.1 AA rules.
Needs Playwright's Chromium, so it runs in its own CI job: `pytest -m browser`.
"""

from __future__ import annotations

import socket
import threading
import time
from datetime import UTC, datetime
from urllib.parse import urlencode

import pytest
import uvicorn
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, sync_playwright

from app.db import SessionLocal
from app.main import app
from app.models import Membership, User
from app.security import hash_password
from tests.test_async_correctness import api_routes
from tests.test_isolation import CASES, PATH_ROWS, world  # noqa: F401  (the fixture, by name)

pytestmark = pytest.mark.browser

WCAG_21_AA = {"runOnly": {"type": "tag", "values": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]}}


@pytest.fixture
def live(world):  # noqa: F811
    """The app on a free local port, over the same test database the fixtures filled."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    assert server.started, "the app did not start"
    yield f"http://127.0.0.1:{port}", world
    server.should_exit = True
    thread.join(10)


def urls(ids: dict) -> list[str]:
    """Every GET page the route table has, filled with the business's own ids."""
    found = []
    for route in api_routes(app.routes):
        if "GET" not in route.methods or route.path.startswith(("/founder", "/static")):
            continue
        try:
            path = route.path.format(**{name: ids[row] for name, row in PATH_ROWS.items()})
        except KeyError:
            continue
        params = CASES.get(("GET", route.path), lambda ids: {})(ids).get("params")
        found.append(path + (f"?{urlencode(params)}" if params else ""))
    return found


def sign_in(page: Page, base: str, email: str, password: str) -> None:
    page.goto(f"{base}/login")
    page.fill("#email", email)
    page.fill("#password", password)
    page.click("button[type=submit]")
    page.wait_for_load_state()


def audit(page: Page, base: str, paths: list[str]) -> tuple[int, list[str]]:
    axe, checked, found = Axe(), 0, []
    for path in paths:
        try:
            response = page.goto(base + path)
        except PlaywrightError as exc:
            if "Download is starting" in str(exc):
                continue  # a CSV or a file, not a page
            raise
        if (
            response is None
            or response.status != 200
            or "text/html" not in (response.headers.get("content-type") or "")
            or response.url != base + path
        ):
            continue  # not a page this person sees: a redirect, a file, a refusal
        checked += 1
        wide = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        if wide > 0:
            found.append(f"{path}: {wide} px wider than the screen")
        for rule in axe.run(page, options=WCAG_21_AA).response["violations"]:
            node = rule["nodes"][0]
            found.append(
                f"{path}: {rule['id']} ({rule['impact']}, {len(rule['nodes'])}x) "
                f"{node['target']} {node.get('failureSummary', '').splitlines()[-1:]}"
            )
    return checked, found


def employee(ids: dict) -> tuple[str, str]:
    with SessionLocal() as db:
        tenant_id = db.get(Membership, ids["membership"]).tenant_id
        user = User(
            email="eve@rosewood.test",
            password_hash=hash_password("a-good-password"),
            email_verified_at=datetime.now(UTC),
        )
        db.add(user)
        db.flush()
        db.add(Membership(tenant_id=tenant_id, user_id=user.id, role="employee"))
        db.commit()
    return "eve@rosewood.test", "a-good-password"


DESKTOP = {"width": 1280, "height": 900}
PHONE = {"width": 375, "height": 812}


@pytest.mark.parametrize("size", [DESKTOP, PHONE], ids=["desktop", "phone"])
@pytest.mark.parametrize("role", ["owner", "employee"])
def test_every_page_passes_axe_and_fits_the_screen(live, role, size):
    """On a desktop and at a phone's width (RD-1), where the header, the bar at the foot and every
    wide table are laid out differently. A page wider than the screen would scroll sideways."""
    base, (_client, mine, _theirs) = live
    email, password = (
        ("owner@rosewood.test", "a-good-password") if role == "owner" else employee(mine)
    )
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            # Still: a page is judged as it stands, and tests/test_browser_motion.py has the motion.
            page = browser.new_context(viewport=size, reduced_motion="reduce").new_page()
            sign_in(page, base, email, password)
            checked, found = audit(page, base, urls(mine))
            assert checked >= 10, f"only {checked} pages were checked"
            assert found == [], "\n".join(found)
        finally:
            browser.close()


# What the landing page's sections must share, measured as drawn: the first left edge and the last
# right edge of each, against the hero's text and the stock card; and what must not be there.
LANDING_LAYOUT = """() => {
  const box = s => document.querySelector(s).getBoundingClientRect();
  const all = [...document.querySelectorAll('main *')];
  const name = e => e.className || e.tagName;
  const off = (s, side, edge) => Math.abs(box(s)[side] - edge) > 1 ? [`${s} ${side}`] : [];
  const left = box('.d1').left, right = box('.mk-card').right;
  // The header ends in "Book a consultation", or below 900 px in the menu.
  const last = [...document.querySelectorAll('.head-actions > *')]
    .map(e => e.getBoundingClientRect()).filter(b => b.width).at(-1).right;
  return {
    misaligned: [
      ...['.site-head .mk-mark', '.trust-lead', '.facts', '.dims-head .h2', '.bento', '.recv .shot',
          '.dates .recv-side',
          '.loop-head .h2', '.scale', '.price-head .h2', '.plans', '.site-foot .mk-mark']
        .flatMap(s => off(s, 'left', left)),
      ...['.facts', '.bento', '.recv-side', '.dates .mk-card', '.scale', '.plans']
        .flatMap(s => off(s, 'right', right)),
      ...(Math.abs(last - right) > 1 ? ['the header right'] : []),
    ],
    turned: all.filter(e => getComputedStyle(e).transform !== 'none'
      || getComputedStyle(e).rotate !== 'none').map(name),
    laid_over: all.filter(e => getComputedStyle(e).position === 'absolute'
      && e.className !== 'hero-glow').map(name),
    cut_off: all.filter(e => e.clientWidth > 0 && e.scrollWidth > e.clientWidth + 1
      && !e.matches('.hero')).map(name),
    wider_than_screen: document.documentElement.scrollWidth > innerWidth,
  };
}"""


def test_the_landing_page_lines_up_and_passes_axe(live):
    """A visitor's first page, which nobody signed in is shown: its sections share two edges, and
    nothing on it is slanted, laid over something else or cut off, from a small phone up."""
    base, _world = live
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for width in (320, 375, 768, 1081, 1280, 1920):
                page = browser.new_context(
                    viewport={"width": width, "height": 900}, reduced_motion="reduce"
                ).new_page()
                checked, found = audit(page, base, ["/"])
                assert (checked, found) == (1, []), f"{width} px: {found}"
                assert page.evaluate(LANDING_LAYOUT) == {
                    "misaligned": [],
                    "turned": [],
                    "laid_over": [],
                    "cut_off": [],
                    "wider_than_screen": False,
                }, f"{width} px"
        finally:
            browser.close()
