"""RD-6: the public pages in a real browser (`pytest -m browser`): axe on each, from a small phone
up, and the menu a phone shows in place of the header's links."""

from __future__ import annotations

import pytest
from playwright.sync_api import sync_playwright

from tests.test_browser_accessibility import audit, live, world  # noqa: F401  (fixtures)
from tests.test_public_pages import PAGES

pytestmark = pytest.mark.browser

# Nothing reaches past the screen, except inside a menu that is closed.
PAST_THE_EDGE = """() => [...document.querySelectorAll('header *, main *, footer *')].filter(e => {
  const box = e.getBoundingClientRect();
  return box.width && box.right > innerWidth + 1 && !e.closest('details:not([open]), .hero-glow');
}).map(e => e.className || e.tagName)"""


@pytest.fixture
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


@pytest.mark.parametrize("width", [320, 375, 901, 1280])
def test_every_public_page_passes_axe_and_fits_the_screen(live, browser, width):  # noqa: F811
    base, _world = live
    page = browser.new_context(
        viewport={"width": width, "height": 800}, reduced_motion="reduce"
    ).new_page()
    checked, found = audit(page, base, list(PAGES))
    assert (checked, found) == (len(PAGES), [])
    for path in PAGES:
        page.goto(base + path)
        assert page.evaluate(PAST_THE_EDGE) == [], path


def test_the_phones_menu_opens_and_closes(live, browser):  # noqa: F811
    base, _world = live
    page = browser.new_context(
        viewport={"width": 375, "height": 812}, reduced_motion="reduce"
    ).new_page()
    page.goto(base + "/")
    is_open = "document.querySelector('.site-menu').open"
    page.click(".site-menu summary")
    assert page.evaluate(is_open)
    assert page.evaluate(PAST_THE_EDGE) == []
    page.keyboard.press("Escape")
    assert not page.evaluate(is_open)
    assert page.evaluate("document.activeElement.tagName") == "SUMMARY"
    page.click(".site-menu summary")
    page.click(".site-menu a:text-is('Dates')")
    assert not page.evaluate(is_open)
    # The section comes to rest below the header, its label included.
    label, header = page.evaluate(
        "() => ['#dates .lbl', '.site-head'].map(s => document.querySelector(s)"
        ".getBoundingClientRect()).map((box, i) => i ? box.bottom : box.top)"
    )
    assert header < label < 400
    page.goto(base + "/support")
    page.click(".site-menu summary")
    page.click(".site-menu a:text-is('Receiving')")
    page.wait_for_url(base + "/#receiving")
