"""C-124 (ADR-0114): the landing page's motion in a real browser (`pytest -m browser`).

The promise is that the motion adds to the approved page and never changes it: once played it is
the same page to the pixel, and someone without motion or without the script sees it at once.
"""

from __future__ import annotations

import io

import pytest
from axe_playwright_python.sync_playwright import Axe
from PIL import Image, ImageChops
from playwright.sync_api import Browser, Page, Route, sync_playwright

from tests.test_browser_accessibility import WCAG_21_AA, live, world  # noqa: F401  (fixtures)

pytestmark = pytest.mark.browser

SCRIPT = "**/js/landing-motion.js*"
STILL = """() => !document.querySelector('[data-state]') && document.getAnimations().length === 0"""
# Every part of the page shows: none faded, moved or scaled.
WHOLE = """() => [...document.querySelectorAll('header *, main *, footer *')].filter(e => {
  const s = getComputedStyle(e);
  return s.opacity !== '1' || s.scale !== 'none' || s.transform !== 'none';
}).map(e => e.className || e.tagName)"""
# What the page's parts moved by, by themselves: what a late typeface moves is counted apart, up to
# the second frame after the typefaces are in.
SHIFT = """async () => {
  window.shift = {typefaces: 0, motion: 0};
  const frame = () => new Promise(requestAnimationFrame);
  await document.fonts.ready; await frame(); await frame();
  const drawn = performance.now();
  new PerformanceObserver(list => list.getEntries().forEach(e => {
    window.shift[e.startTime > drawn ? 'motion' : 'typefaces'] += e.value;
  })).observe({type: 'layout-shift', buffered: true});
}"""


@pytest.fixture
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


def visit(browser: Browser, base: str, width: int, *, motion: bool = True, script: bool = True):
    page = browser.new_context(
        viewport={"width": width, "height": 900},
        reduced_motion="no-preference" if motion else "reduce",
    ).new_page()
    page.set_default_timeout(15_000)
    if not script:
        page.route(SCRIPT, lambda route: route.abort())
    page.goto(base + "/")
    return page


def walk(page: Page) -> None:
    """Down the page as a visitor goes, half a screen at a time, then until all of it is still.
    Nothing lasts longer than five seconds (WCAG 2.2.2)."""
    for top in range(0, page.evaluate("document.documentElement.scrollHeight"), 450):
        page.evaluate("top => scrollTo({top, behavior: 'instant'})", top)
        page.wait_for_timeout(60)
    page.wait_for_function(STILL, timeout=5_000)


def picture(page: Page) -> Image.Image:
    page.evaluate("scrollTo({top: 0, behavior: 'instant'})")
    page.evaluate("document.fonts.ready")
    page.wait_for_function("() => !document.querySelector('.site-nav [aria-current]')")
    page.wait_for_function(STILL)
    return Image.open(io.BytesIO(page.screenshot(full_page=True))).convert("RGB")


@pytest.mark.parametrize("width", [320, 375, 768, 1081, 1280, 1920])
def test_once_played_the_page_is_the_still_page_to_the_pixel(live, browser, width):  # noqa: F811
    base, _world = live
    still = picture(visit(browser, base, width, motion=False))
    page = visit(browser, base, width)
    said: list[str] = []
    page.on("console", lambda message: said.append(message.text))
    page.on("pageerror", lambda error: said.append(str(error)))
    page.evaluate(SHIFT)
    assert page.evaluate("document.documentElement.classList.contains('motion')")
    assert page.evaluate("document.querySelectorAll('[data-state]').length") > 10
    walk(page)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert page.evaluate("window.shift.motion") < 0.01
    played = picture(page)
    assert played.size == still.size
    assert ImageChops.difference(played, still).getbbox() is None
    assert said == []
    violations = Axe().run(page, options=WCAG_21_AA).response["violations"]
    assert [rule["id"] for rule in violations] == []


@pytest.mark.parametrize("without", ["motion", "script"])
def test_without_motion_or_script_everything_is_there_at_once(live, browser, without):  # noqa: F811
    base, _world = live
    page = visit(browser, base, 1280, motion=without != "motion", script=without != "script")
    assert page.evaluate(STILL)
    assert page.evaluate(WHOLE) == []
    assert page.inner_text(".callout .res") == "24\u00a0000 ml"
    if without == "script":
        still = picture(visit(browser, base, 1280, motion=False))
        assert ImageChops.difference(picture(page), still).getbbox() is None


WATCH = """() => { window.read = {};
  for (const e of document.querySelectorAll('[data-before]')) {
    const seen = window.read[e.className] = [];
    new MutationObserver(() => seen.push(e.textContent)).observe(e, {childList: true});
  } }"""


def test_the_demonstrations_count_to_the_pages_own_figures(live, browser):  # noqa: F811
    base, _world = live
    for width, counted in ((1280, True), (375, False)):
        page = visit(browser, base, width)
        page.evaluate(WATCH)
        walk(page)
        read = page.evaluate("window.read")
        assert read["cov low"][-1] == "2.1"
        assert read["mk-qty"][-2:] == ["18.6 L", "18.4 L"]
        # On a phone the conversion appears whole.
        assert read["res"] == (
            [f"{n}\u00a0000 ml" for n in ("\u00a06", "12", "18", "24")] if counted else []
        )


def test_the_keyboard_never_lands_on_something_hidden(live, browser):  # noqa: F811
    base, _world = live
    page = visit(browser, base, 1280)
    links = "document.querySelectorAll('main a')"
    hidden = f"""i => {{ const a = {links}[i]; a.focus({{preventScroll: true}});
      for (let e = a; e; e = e.parentElement)
        if (getComputedStyle(e).opacity !== '1') return a.textContent;
      return null; }}"""
    count = page.evaluate(f"{links}.length")
    assert count >= 6
    page.wait_for_timeout(1_000)  # the hero's own links have arrived
    assert [name for i in range(count) if (name := page.evaluate(hidden, i))] == []


def test_asking_for_less_motion_midway_finishes_the_page(live, browser):  # noqa: F811
    base, _world = live
    page = visit(browser, base, 1280)
    page.wait_for_timeout(700)
    page.emulate_media(reduced_motion="reduce")
    page.wait_for_function(STILL)
    assert page.evaluate(WHOLE) == []
    assert page.inner_text("[data-sells] .mk-qty") == "18.4 L"


def test_the_header_says_which_section_is_being_read(live, browser):  # noqa: F811
    base, _world = live
    page = visit(browser, base, 1280)
    current = "[...document.querySelectorAll('.site-nav [aria-current]')].map(a => a.textContent)"
    assert page.evaluate(current) == []
    for name in ("How it works", "Receiving", "Pricing"):
        page.click(f".site-nav a:text-is('{name}')")
        page.wait_for_function(f"() => {current}.join() === '{name}'")


@pytest.mark.parametrize("late", ["**/intertight*", "**/*.woff2"])
def test_a_late_typeface_does_not_add_a_line_to_the_headline(live, browser, late):  # noqa: F811
    """The headline is drawn in the next typeface until its own arrives. A wider one must not wrap
    it: the first screen would drop by a line, then jump back."""
    base, _world = live
    height = "document.querySelector('.d1').getBoundingClientRect().height"
    for width in (320, 375, 768, 1081, 1280, 1600, 1920):
        page = browser.new_context(viewport={"width": width, "height": 900}).new_page()
        page.goto(base + "/")
        page.evaluate("document.fonts.ready")
        drawn = page.evaluate(height)
        page.context.close()
        page = browser.new_context(viewport={"width": width, "height": 900}).new_page()
        page.route(late, lambda route: route.abort())
        page.goto(base + "/")
        assert page.evaluate(height) == drawn, f"{width} px"
        page.context.close()


@pytest.mark.parametrize("width", [320, 375, 768, 1081, 1280, 1920])
def test_typefaces_that_arrive_late_hardly_move_the_page(live, browser, width):  # noqa: F811
    """On a slow connection the page is drawn in the system's typeface first. 0.1 is where the Core
    Web Vitals stop calling a layout shift good; the system's typeface decides how near this comes."""
    base, _world = live
    page = browser.new_context(  # everything shown at once, so all that moves is counted
        viewport={"width": width, "height": 900}, reduced_motion="reduce"
    ).new_page()
    held: list[Route] = []
    page.route("**/*.woff2", lambda route: held.append(route))
    page.goto(base + "/", wait_until="domcontentloaded")
    page.wait_for_function(
        "() => performance.getEntriesByName('first-contentful-paint').length > 0"
    )
    assert held
    page.route("**/*.woff2", lambda route: route.continue_())
    for route in held:
        route.continue_()
    page.evaluate(SHIFT)
    page.wait_for_timeout(200)
    assert page.evaluate("document.fonts.check('500 16px \"Inter Tight\"')")
    assert page.evaluate("window.shift.typefaces") < 0.1
