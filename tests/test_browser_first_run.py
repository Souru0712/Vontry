"""RD-2: the first-run screens in a real browser (`pytest -m browser`): the pages a signed-in walk
does not reach, on a phone and a desktop, and the two small scripts."""

from __future__ import annotations

from datetime import UTC, datetime

import pyotp
import pytest

from app import mfa
from app.access import OrgContext
from app.access.permissions import role_permissions
from app.config import get_settings
from app.db import SessionLocal
from app.models import Membership, User
from app.security import issue_token
from app.team import invite
from tests.browser import signup_token
from tests.test_browser_accessibility import audit, live, sign_in, world  # noqa: F401  (fixtures)
from tests.test_browser_public_pages import browser  # noqa: F401  (fixture)

pytestmark = pytest.mark.browser

SIGNING_IN = [
    "/signup?token=old",
    "/password/forgot",
    "/password/reset?token=old",
    "/verify-email?token=old",
    "/invitations/accept?token=old",
]


@pytest.mark.parametrize("width", [320, 375, 768, 1280])
def test_the_signing_in_pages_pass_axe_and_fit_the_screen(live, browser, width):  # noqa: F811
    base, _world = live
    page = browser.new_context(
        viewport={"width": width, "height": 800}, reduced_motion="reduce"
    ).new_page()
    assert audit(page, base, SIGNING_IN) == (len(SIGNING_IN), [])


def test_a_password_is_shown_while_asked_for_and_sent_as_one(live, browser):  # noqa: F811
    base, _world = live
    page = browser.new_page()
    page.goto(f"{base}/signup?token={signup_token('ana@example.test')}")
    kind = "document.querySelector('#password').type"
    page.fill("#password", "a-long-password")
    page.click("text=Show")
    assert page.evaluate(kind) == "text"
    assert page.locator(".reveal button").get_attribute("aria-label") == "Hide password"
    page.click("text=Hide")
    assert page.evaluate(kind) == "password"


def test_one_more_and_one_less_change_the_number_typed(live, browser):  # noqa: F811
    base, _world = live
    page = browser.new_page()
    sign_in(page, base, "owner@rosewood.test", "a-good-password")
    page.goto(f"{base}/app/onboarding/count")
    row = page.locator(".qty").first
    typed, less, more = row.locator("input"), *row.locator("button").all()
    more.click()
    assert typed.input_value() == "1"
    less.click()
    less.click()
    assert typed.input_value() == "0"  # never below zero
    typed.fill("2.35")
    more.click()
    assert typed.input_value() == "3.35"
    typed.fill("0.0625")
    more.click()
    assert typed.input_value() == "1.0625"  # nothing typed is rounded away
    typed.fill("two")
    more.click()
    assert typed.input_value() == "two"
    # Enter saves the count; it does not press a button beside the field.
    typed.fill("5")
    typed.press("Enter")
    page.wait_for_url(f"{base}/app")
    assert page.locator("text=Counted 1 item").count() == 1


FILE = b"Name,Unit,Quantity\nHoney,kg,4\nFlour,sacks,1\n"


@pytest.mark.parametrize("width", [320, 1280])
def test_the_rows_of_a_file_are_all_seen_before_importing(live, browser, width):  # noqa: F811
    base, _world = live
    page = browser.new_context(
        viewport={"width": width, "height": 800}, reduced_motion="reduce"
    ).new_page()
    sign_in(page, base, "owner@rosewood.test", "a-good-password")
    page.goto(f"{base}/app/items/import")
    page.set_input_files("#file", {"name": "items.csv", "mimeType": "text/csv", "buffer": FILE})
    page.click("text=Check the file")
    page.wait_for_selector("text=1 row ready, 1 with something to fix")
    for words in ("Honey", "Flour", "sacks is not a unit"):
        assert page.locator(f"text={words} >> visible=true").count() == 1, words
    assert audit(page, base, [page.url.removeprefix(base)]) == (1, [])


@pytest.mark.parametrize("width", [320, 1280])
def test_the_pages_an_emailed_link_or_a_code_opens(live, browser, width):  # noqa: F811
    """With links that work, so each page shows its form and not that the link is old."""
    base, (_client, mine, _theirs) = live
    sign_up = f"/signup?token={signup_token('ben@example.test')}"
    with SessionLocal() as db:
        owner = db.query(User).filter_by(email="owner@rosewood.test").one()
        tenant_id = db.get(Membership, mine["membership"]).tenant_id
        org = OrgContext(tenant_id=tenant_id, permissions=role_permissions("owner"))
        _row, token = invite(db, org, owner, "ana@example.test", "manager", True, [])
        links = {
            "sign up": sign_up,
            "invitation": f"/invitations/accept?token={token}",
            "confirm": f"/verify-email?token={issue_token(db, owner, 'verify_email')}",
            "reset": f"/password/reset?token={issue_token(db, owner, 'reset_password')}",
        }
        secret = mfa.enrolment_secret(db, owner)
        assert mfa.enable(db, owner, pyotp.TOTP(secret).now())
        db.commit()
    page = browser.new_context(
        viewport={"width": width, "height": 800}, reduced_motion="reduce"
    ).new_page()
    for name, path in links.items():
        assert audit(page, base, [path]) == (1, []), name
        assert page.locator("main form button[type=submit]").count() == 1, name
    sign_in(page, base, "owner@rosewood.test", "a-good-password")
    assert page.url == f"{base}/login/code"
    assert audit(page, base, ["/login/code"]) == (1, [])


@pytest.mark.parametrize("width", [320, 1280])
def test_the_founder_makes_a_sign_up_link_and_copies_it(live, browser, width, monkeypatch):  # noqa: F811
    """T4.19: the page fits a phone, and Copy puts the whole link on the clipboard."""
    base, _world = live
    monkeypatch.setattr(get_settings(), "founder_emails", "owner@rosewood.test", raising=False)
    monkeypatch.setattr("app.support.check_code", lambda db, user, code: "totp")
    context = browser.new_context(viewport={"width": width, "height": 800}, reduced_motion="reduce")
    context.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
    page = context.new_page()
    sign_in(page, base, "owner@rosewood.test", "a-good-password")
    with SessionLocal() as db:  # after signing in, so that no second code is asked for here
        owner = db.query(User).filter_by(email="owner@rosewood.test").one()
        owner.mfa_enabled_at = datetime.now(UTC)
        db.commit()
    page.goto(f"{base}/founder/verify")
    page.fill("#code", "123456")
    page.press("#code", "Enter")
    page.wait_for_url(f"{base}/founder")
    signup_token("a-rather-long-address@a-long-business-name.example")
    path = "/founder/signup-links"
    assert audit(page, base, [path]) == (1, [])
    page.fill("#email", "ana@example.test")
    page.select_option("#plan", "standalone")
    page.click("text=Make the link")
    page.click("text=Copy")
    page.wait_for_selector("text=Copied")
    copied = page.evaluate("navigator.clipboard.readText()")
    assert copied == page.input_value("#address") and "/signup?token=" in copied
    page.goto(copied.replace(get_settings().app_base_url, base))
    assert page.input_value("#email") == "ana@example.test"
