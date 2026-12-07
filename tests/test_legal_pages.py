"""T4.12: the legal and support pages are reachable signed out, linked, and say what is true."""

import re

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.transform.photos import KEEP_AFTER_RECEIVED, KEEP_UNRECEIVED
from app.web.marketing import SUBPROCESSORS

PAGES = ("/terms", "/privacy", "/subprocessors", "/support")


def links(html: str, inside: str) -> set[str]:
    block = re.search(rf"<{inside}\b.*?</{inside}>", html, re.S)
    assert block, f"no <{inside}>"
    return {href for href in re.findall(r'href="([^"]+)"', block.group(0))}


@pytest.mark.parametrize("page", ["/", "/pricing", "/login"])
def test_every_footer_link_opens_signed_out(db, page):
    with TestClient(app) as client:
        found = links(client.get(page).text, "footer")
        assert set(PAGES) - {"/terms", "/privacy"} <= found and {"/terms", "/privacy"} <= found
        for href in found - {h for h in found if h.startswith("mailto:")}:
            assert client.get(href).status_code == 200, href


def test_signing_up_names_the_terms_and_the_privacy_policy(db):
    with TestClient(app) as client:
        form = links(client.get("/signup").text, "form")
    assert {"/terms", "/privacy"} <= form


def test_the_list_names_every_outside_service_the_code_calls(db):
    """Payments, email, invoice reading, the POS, error reports, hosting, DNS and support mail."""
    named = {item.name for item in SUBPROCESSORS}
    assert named == {"Stripe", "Resend", "Anthropic", "Square", "Sentry", "Render", "Cloudflare"}
    with TestClient(app) as client:
        page = client.get("/subprocessors").text
    for item in SUBPROCESSORS:
        assert item.name in page


def test_the_policies_describe_the_product_as_built(db):
    """No write-back to the POS (C-34); the numbers are the settings that act (T4.03, T4.06)."""
    settings = get_settings()
    with TestClient(app) as client:
        terms, privacy = client.get("/terms").text, client.get("/privacy").text
    for page in (terms, privacy):
        assert "write corrected counts" not in page
        assert "never changes" in page
    assert f"{settings.trial_days}-day free trial" in terms
    assert f"full access for {settings.grace_days} days" in terms
    assert f"read-only for {settings.retention_days} days" in privacy
    assert f"After {settings.deletion_window_days} days" in privacy
    # The photo sweep's own rule (C-48, PD-63), not a copy of it.
    assert f"plus {KEEP_AFTER_RECEIVED.days} days" in privacy
    assert f"{KEEP_UNRECEIVED.days} days after upload if it never is" in privacy
    assert 'href="/subprocessors"' in privacy


def test_support_says_we_never_ask_for_a_password(db):
    with TestClient(app) as client:
        page = client.get("/support").text
    assert "never ask for your password" in page
    assert f"mailto:{get_settings().support_email}" in page


def test_the_drafts_carry_the_owners_business_terms(db):
    """C-68: New York law, liability capped at 12 months of fees, no refunds, US businesses only,
    and no setup fee (none is sold)."""
    from app.web.marketing import LEGAL

    with TestClient(app) as client:
        terms, privacy = client.get("/terms").text, client.get("/privacy").text
    terms, privacy = " ".join(terms.split()), " ".join(privacy.split())  # the prose wraps
    assert LEGAL.company in terms and LEGAL.company in privacy
    assert "laws of the State of New York" in terms
    assert "in the 12 months before the claim" in terms
    assert "Payments are not refunded" in terms
    assert "businesses in the United States" in terms
    assert "Setup fee" not in terms
    assert "do not sell personal information" in privacy
    assert "one cookie" in privacy
