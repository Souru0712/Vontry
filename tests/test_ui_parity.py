"""FE-1 (ADR-0106): the UI parity harness. Every page as each kind of person sees it, captured as
the HTML the server sent and as screenshots at a phone's and a desktop's width, then compared
with an earlier capture. Structural frontend stages must show no difference (C-81).

Deselected by default (marker `parity`, C-81 D-8); needs Playwright's Chromium, like the axe check.

    UI_PARITY_LABEL=before uv run pytest -m parity tests/test_ui_parity.py -k capture
    ...change templates or stylesheets...
    UI_PARITY_LABEL=after uv run pytest -m parity tests/test_ui_parity.py -k capture
    UI_PARITY_BASE=before UI_PARITY_HEAD=after uv run pytest -m parity tests/test_ui_parity.py -k compare

Captures go to var/parity/<label>/ (ignored by git; UI_PARITY_DIR moves them). The comparison
writes var/parity/<base>-vs-<head>/report.md and a difference image per changed screenshot, and
fails if anything differs. To capture a commit that predates this harness, copy this file and
tests/parity.py into a worktree of it and point UI_PARITY_DIR here.

The clock is not frozen (that would need a new dependency): instants, dates and relative times
are masked in the HTML and in the page before each screenshot (tests/parity.py). The web fonts are
blocked, so a capture from before Vontry served its own (ADR-0111) compares with one from after.
"""

from __future__ import annotations

import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, sync_playwright
from sqlalchemy import select

from app.config import get_settings
from app.db import SessionLocal
from app.models import Membership, User
from tests.browser import signup_token
from tests.parity import MASK_SCRIPT, UNREADABLE, browser_masks, compare, page_slug, report
from tests.test_browser_accessibility import employee, live, sign_in, urls  # noqa: F401
from tests.test_isolation import world  # noqa: F401  (the fixture, by name)

pytestmark = pytest.mark.parity

ROOT = Path(__file__).resolve().parent.parent
WIDTHS = {"desktop": (1280, 800), "phone": (375, 812)}
FOUNDER = {
    "business_name": "Vontry HQ",
    "email": "founder@vontry.test",
    "password": "a-founder-password",
}
FONTS = re.compile(r"https://fonts\.(googleapis|gstatic)\.com/.*|https?://[^/]+/static/fonts/.*")
# Software rasterising on one thread, without GPU or LCD text: the same page gives the same pixels
# run after run (without these, antialiased edges vary by a few levels between runs).
DETERMINISTIC = [
    "--disable-gpu",
    "--disable-gpu-rasterization",
    "--num-raster-threads=1",
    "--disable-lcd-text",
    "--font-render-hinting=none",
    "--force-color-profile=srgb",
    "--force-device-scale-factor=1",
    "--disable-partial-raster",
    "--disable-skia-runtime-opts",
    "--disable-threaded-animation",
    "--disable-threaded-scrolling",
    "--disable-checker-imaging",
]


def _folder() -> Path:
    return Path(os.environ.get("UI_PARITY_DIR") or ROOT / "var" / "parity")


def _commit() -> str:
    """The checked-out commit, read from .git without running git."""
    git = ROOT / ".git"
    if git.is_file():  # a worktree: .git names the real folder
        git = Path(git.read_text(encoding="utf-8").split(":", 1)[1].strip())
    head = (git / "HEAD").read_text(encoding="utf-8").strip()
    if not head.startswith("ref: "):
        return head
    ref = head[5:]
    common = git / "commondir"
    base = (git / common.read_text(encoding="utf-8").strip()).resolve() if common.exists() else git
    for folder in (git, base):
        if (folder / ref).exists():
            return (folder / ref).read_text(encoding="utf-8").strip()
    packed = base / "packed-refs"
    for line in packed.read_text(encoding="utf-8").splitlines() if packed.exists() else []:
        if line.endswith(" " + ref):
            return line.split()[0]
    return "unknown"


def _shoot(page: Page, base: str, paths: list[str], into: Path) -> int:
    """Save every page this person can open: the HTML as served, then one screenshot per width."""
    saved = 0
    for path in paths:
        page.set_viewport_size(dict(zip(("width", "height"), WIDTHS["desktop"], strict=True)))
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
        page.wait_for_load_state("load")
        name = page_slug(path)
        into.mkdir(parents=True, exist_ok=True)
        (into / f"{name}.html").write_text(response.text(), encoding="utf-8")
        page.evaluate(MASK_SCRIPT, browser_masks())
        page.mouse.move(0, 0)  # no hover state from the last click
        hidden = [page.locator(selector) for selector in UNREADABLE]
        for label, (width, height) in WIDTHS.items():
            page.set_viewport_size({"width": width, "height": height})
            page.screenshot(
                path=into / f"{name}.{label}.png",
                full_page=True,
                animations="disabled",
                mask=hidden,
            )
        saved += 1
    return saved


def _founder(monkeypatch) -> None:
    """The console as a founder sees it: listed, with two-step sign-in and a fresh code."""
    monkeypatch.setattr(get_settings(), "founder_emails", FOUNDER["email"], raising=False)
    monkeypatch.setattr(
        "app.support.check_code", lambda db, user, code: "totp" if code == "123456" else None
    )


def test_capture_every_page_for_each_person(live, monkeypatch):  # noqa: F811
    label = os.environ.get("UI_PARITY_LABEL")
    if not label:
        pytest.skip("set UI_PARITY_LABEL to name this capture")
    base, (_client, mine, _theirs) = live
    out = _folder() / label
    if out.exists() and any(out.iterdir()):
        pytest.fail(f"{out} already holds a capture; choose another label or remove it")
    paths = urls(mine)
    with SessionLocal() as db:
        business = db.get(Membership, mine["membership"]).tenant_id
    founder_paths = [
        "/founder/verify",
        "/founder",
        "/founder?q=Rosewood",
        "/founder/health",
        f"/founder/tenants/{business}",
    ]
    counts = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(args=DETERMINISTIC)
        try:
            for person, credentials in (
                ("anonymous", None),
                ("owner", ("owner@rosewood.test", "a-good-password")),
                ("employee", employee(mine)),
                ("founder", "founder"),
            ):
                context = browser.new_context(reduced_motion="reduce", locale="en-US")
                context.route(FONTS, lambda route: route.abort())
                page = context.new_page()
                if credentials == "founder":
                    _founder(monkeypatch)
                    page.goto(f"{base}/signup?token={signup_token(FOUNDER['email'])}")
                    for field in ("business_name", "password"):
                        page.fill(f"#{field}", FOUNDER[field])
                    page.check("input[name=accept_terms]")  # required since T4.12 (C-85)
                    page.click("button[type=submit]")
                    page.wait_for_load_state()
                    with SessionLocal() as db:
                        user = db.scalars(select(User).where(User.email == FOUNDER["email"])).one()
                        user.mfa_enabled_at = datetime.now(UTC)
                        db.commit()
                    page.goto(f"{base}/founder/verify")
                    page.fill("#code", "123456")
                    # Not the first submit button: an unconfirmed email adds a resend form above.
                    page.click("form[action='/founder/verify'] button[type=submit]")
                    page.wait_for_load_state()
                    targets = founder_paths
                else:
                    if credentials:
                        sign_in(page, base, *credentials)
                    targets = paths
                counts[person] = _shoot(page, base, targets, out / person)
                context.close()
            chromium = browser.version
        finally:
            browser.close()
    manifest = {
        "label": label,
        "commit": _commit(),
        "captured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "chromium": chromium,
        "pages": counts,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    assert counts["owner"] >= 40, counts
    assert counts["employee"] >= 10, counts
    assert counts["anonymous"] >= 5, counts
    assert counts["founder"] >= 4, counts


def test_compare_two_captures():
    base_label, head_label = os.environ.get("UI_PARITY_BASE"), os.environ.get("UI_PARITY_HEAD")
    if not (base_label and head_label):
        pytest.skip("set UI_PARITY_BASE and UI_PARITY_HEAD to the labels of two captures")
    folder = _folder()
    base, head = folder / base_label, folder / head_label
    assert base.is_dir() and head.is_dir(), f"no capture at {base} or {head}"
    out = folder / f"{base_label}-vs-{head_label}"
    found = compare(base, head, out)
    pages = len({p for p in base.rglob("*") if p.suffix in {".html", ".png"}})
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.md").write_text(report(base_label, head_label, found, pages), encoding="utf-8")
    assert found == [], f"{len(found)} difference(s); see {out / 'report.md'}"
