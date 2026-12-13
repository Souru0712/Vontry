"""The scanner's camera flow in a real browser (Chromium's fake camera), from the owner's phone
check of 2026-12-13: one read is one action, so a barcode kept in view never resets a receive
half filled in, and Start camera works before the barcode library has arrived.

Needs Playwright's Chromium, so it runs in the browser CI job: `pytest -m browser`.
"""

from __future__ import annotations

import pytest
from PIL import Image, ImageDraw
from playwright.sync_api import Page, Route, sync_playwright

from tests.test_browser_accessibility import live, sign_in  # noqa: F401  (the fixture, by name)
from tests.test_isolation import world  # noqa: F401  (the fixture, by name)

pytestmark = pytest.mark.browser

CODE = "049000028911"  # a UPC-A with a valid check digit, linked to nothing in the test world
CAMERA = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]
LIBRARY = "**/static/vendor/zxing.min.js"

# The browser's own barcode reader, scripted: it sees CODE in every frame, as a camera held on
# a barcode does, and counts how often it is asked.
SCRIPTED_READER = f"""
window.__reads = 0;
window.BarcodeDetector = class {{
  static async getSupportedFormats() {{ return ["upc_a", "ean_13"]; }}
  async detect() {{ window.__reads += 1; return [{{ rawValue: "{CODE}", format: "upc_a" }}]; }}
}};
"""
NO_READER = "delete window.BarcodeDetector;"


def barcode_video(path) -> str:
    """CODE drawn as a UPC-A barcode, as a looping Y4M video for Chromium's fake camera."""
    left = ["0001101", "0011001", "0010011", "0111101", "0100011",
            "0110001", "0101111", "0111011", "0110111", "0001011"]  # fmt: skip
    right = ["".join("1" if bit == "0" else "0" for bit in pattern) for pattern in left]
    bits = (
        "101"
        + "".join(left[int(d)] for d in CODE[:6])
        + "01010"
        + "".join(right[int(d)] for d in CODE[6:])
        + "101"
    )
    width, height, module = 1280, 720, 6
    image = Image.new("L", (width, height), 255)
    draw = ImageDraw.Draw(image)
    x0 = (width - len(bits) * module) // 2
    for i, bit in enumerate(bits):
        if bit == "1":
            draw.rectangle([x0 + i * module, 200, x0 + (i + 1) * module - 1, 520], fill=0)
    grey = bytes([128]) * (width // 2 * height // 2)
    target = path / "barcode.y4m"
    with target.open("wb") as out:
        out.write(f"YUV4MPEG2 W{width} H{height} F15:1 Ip A1:1 C420jpeg\n".encode())
        for _ in range(15):
            out.write(b"FRAME\n" + image.tobytes() + grey + grey)
    return str(target)


def open_scanner(page: Page, base: str) -> list[str]:
    """Sign in, open the scanner, and return the list its lookups are recorded in."""
    lookups: list[str] = []
    page.on("request", lambda r: "/app/scan/lookup" in r.url and lookups.append(r.url))
    sign_in(page, base, "owner@rosewood.test", "a-good-password")
    page.goto(f"{base}/app/scan", wait_until="commit")
    page.wait_for_selector("#start:enabled")
    return lookups


def test_a_barcode_kept_in_view_does_not_reset_a_receive(live):  # noqa: F811
    base, _world = live
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=CAMERA)
        try:
            page = browser.new_context().new_page()
            page.add_init_script(SCRIPTED_READER)
            lookups = open_scanner(page, base)

            page.click("#start")
            page.wait_for_selector("#panel >> text=Not recognised")
            reads = page.evaluate("window.__reads")
            page.wait_for_timeout(3000)  # twice the old 1.5 s lock, the barcode still in view
            assert len(lookups) == 1
            assert page.evaluate("window.__reads") == reads, "the camera kept reading"

            page.click("#panel >> text=Link this code")
            page.wait_for_selector("#status >> text=Linked.")
            page.click("#panel >> text=Receive")
            page.fill("#qty", "3")
            page.wait_for_timeout(3000)
            assert page.input_value("#qty") == "3", "the receive was reset"
            assert len(lookups) == 1

            page.click("#panel >> text=Confirm")
            page.wait_for_selector("#panel >> text=Received")
            page.click("#panel >> text=Scan the next one")
            page.wait_for_selector("#panel .hit")  # the same barcode, read again: now known
            assert len(lookups) == 2
        finally:
            browser.close()


def test_a_misread_keeps_the_camera_reading(live):  # noqa: F811
    """A code whose check digit fails holds nothing: the next clean read replaces it."""
    base, _world = live
    bad = CODE[:-1] + str((int(CODE[-1]) + 1) % 10)
    reader = SCRIPTED_READER.replace(
        f'rawValue: "{CODE}"', f'rawValue: window.__reads < 3 ? "{bad}" : "{CODE}"'
    )
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=CAMERA)
        try:
            page = browser.new_context().new_page()
            page.add_init_script(reader)
            lookups = open_scanner(page, base)
            page.click("#start")
            page.wait_for_selector(f"#panel .code >> text={CODE}")
            assert len(lookups) == 2
            assert bad in lookups[0] and CODE in lookups[1]
        finally:
            browser.close()


def test_the_camera_starts_before_the_barcode_library_arrives(live, tmp_path):  # noqa: F811
    """No browser reader (as on an iPhone): the camera opens at once and reading starts when the
    library arrives, from a real barcode in the camera's picture."""
    base, _world = live
    held: list[Route] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            args=[*CAMERA, f"--use-file-for-fake-video-capture={barcode_video(tmp_path)}"]
        )
        try:
            page = browser.new_context().new_page()
            page.add_init_script(NO_READER)
            page.route(LIBRARY, lambda route: held.append(route))
            lookups = open_scanner(page, base)

            page.click("#start")
            page.wait_for_selector("#status >> text=Loading the barcode reader")
            assert lookups == []
            for _ in range(50):  # the request is held as soon as the parser reaches it
                if held:
                    break
                page.wait_for_timeout(100)
            held[0].continue_()
            page.wait_for_selector(f"#panel .code >> text={CODE}", timeout=20000)
            page.wait_for_timeout(3000)
            assert len(lookups) == 1, "the camera kept reading a barcode whose result was open"
        finally:
            browser.close()


def test_a_library_that_does_not_load_is_named(live):  # noqa: F811
    base, _world = live
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=CAMERA)
        try:
            page = browser.new_context().new_page()
            page.add_init_script(NO_READER)
            page.route(LIBRARY, lambda route: route.abort())
            open_scanner(page, base)
            page.click("#start")
            page.wait_for_selector("#status >> text=The barcode reader did not load.")
        finally:
            browser.close()
