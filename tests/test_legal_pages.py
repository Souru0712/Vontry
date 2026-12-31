"""T4.12: the legal and support pages are reachable signed out, linked, and say what is true."""

import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.access.permissions import ROLE_PERMISSIONS
from app.config import get_settings
from app.exports import KEEP as EXPORT_KEPT
from app.exports import TABLES
from app.main import app
from app.models import AuditEvent, Tenant, User
from app.plans import public_plans
from app.support import LONGEST, SHORTEST
from app.transform.photos import KEEP_AFTER_RECEIVED, KEEP_UNRECEIVED
from app.web.marketing import LEGAL, SUBPROCESSORS
from tests.browser import signup_token

PAGES = ("/terms", "/privacy", "/subprocessors", "/support")


def flat(html: str) -> str:
    """The page with its wrapped prose on one line."""
    return " ".join(html.split())


def links(html: str, inside: str) -> set[str]:
    block = re.search(rf"<{inside}\b.*?</{inside}>", html, re.S)
    assert block, f"no <{inside}>"
    return {href for href in re.findall(r'href="([^"]+)"', block.group(0))}


def footer(html: str) -> str | None:
    found = re.search(r"<footer\b.*?</footer>", html, re.S)
    return found and found.group(0)


def test_every_public_page_has_the_landing_pages_footer_and_its_links_open(db):
    """One footer for the public site (owner, 2026-12-27), and each of its links opens signed out."""
    with TestClient(app) as client:
        shown = {page: footer(client.get(page).text) for page in ("/", "/pricing", *PAGES)}
        assert shown["/"] and set(shown.values()) == {shown["/"]}
        found = links(shown["/"], "footer")
        assert {"/pricing", "/login", *PAGES} <= found
        for href in found - {h for h in found if h.startswith("mailto:")}:
            assert client.get(href).status_code == 200, href


@pytest.mark.parametrize("page", ["/login", "/signup?token=old", "/password/forgot"])
def test_signing_in_has_no_footer(db, page):
    """Owner, 2026-12-27. What the form needs it links itself: the Terms and Privacy Policy here
    below, and the support address on the two-step code's page (tests/test_mfa.py)."""
    with TestClient(app) as client:
        response = client.get(page)
    assert response.status_code == 200 and footer(response.text) is None


def test_the_landing_page_offers_a_consultation_in_its_header(db):
    with TestClient(app) as client:
        assert {"/consultation", "/login"} <= links(client.get("/").text, "header")


def test_signing_up_names_the_terms_and_the_privacy_policy(db):
    with TestClient(app) as client:
        form = links(client.get(f"/signup?token={signup_token('new@corner.test')}").text, "form")
    assert {"/terms", "/privacy"} <= form


SIGN_UP = {"business_name": "Corner Cafe", "email": "owner@corner.test", "password": "a-good-pass"}


def test_signing_up_asks_for_an_unticked_box(db):
    """C-85: the person agrees by ticking it; nothing ticks it for them."""
    with TestClient(app) as client:
        page = client.get(f"/signup?token={signup_token('new@corner.test')}").text
    form = re.search(r"<form\b.*?</form>", page, re.S).group(0)
    box = re.search(r'<input type="checkbox" name="accept_terms"[^>]*>', form)
    assert box and "required" in box.group(0) and "checked" not in box.group(0)


def test_signing_up_without_agreeing_creates_nothing(db):
    """The server refuses, whatever the browser let through (C-85)."""
    with TestClient(app) as client:
        response = client.post("/signup", data=SIGN_UP)
    assert response.status_code == 400
    assert "Tick the box to agree to the Terms of Service" in response.text
    assert 'value="Corner Cafe"' in response.text  # what they typed is kept
    assert db.scalars(select(Tenant)).all() == [] and db.scalars(select(User)).all() == []


def test_signing_up_records_who_accepted_which_terms(db):
    """The business's history keeps the proof: the person, the Terms' date, the time, the address."""
    with TestClient(app, client=("203.0.113.9", 50000)) as client:
        client.post("/signup", data={"accept_terms": "on", **SIGN_UP})
    tenant = db.scalars(select(Tenant)).one()
    user = db.scalars(select(User)).one()
    event = db.scalars(select(AuditEvent).where(AuditEvent.action == "legal.terms_accepted")).one()
    assert (event.tenant_id, event.actor_user_id, event.actor_kind) == (tenant.id, user.id, "user")
    assert f"Accepted the Terms of Service of {LEGAL.updated}" in event.summary
    assert event.ip == "203.0.113.9" and event.at is not None


def test_the_list_names_every_outside_service_the_code_calls(db):
    """Payments, email, invoice reading, the POS, error reports, hosting, DNS and support mail.
    Square is the business's own provider, read at its direction, so its row says so."""
    named = {item.name.split(" (")[0] for item in SUBPROCESSORS}
    assert named == {
        "Stripe",
        "Resend",
        "Anthropic",
        "Square",
        "Sentry",
        "Render",
        "Cloudflare",
        "Google",
    }
    assert "Square (your point-of-sale provider, if you connect it)" in {
        item.name for item in SUBPROCESSORS
    }
    with TestClient(app) as client:
        page = client.get("/subprocessors").text
    for item in SUBPROCESSORS:
        assert item.name in page


def test_the_policies_describe_the_product_as_built(db):
    """No write-back to the POS (C-34); the numbers are the settings that act (T4.03, T4.06)."""
    settings = get_settings()
    with TestClient(app) as client:
        terms, privacy = client.get("/terms").text, client.get("/privacy").text
    terms, privacy = flat(terms), flat(privacy)
    for page in (terms, privacy):
        assert "write corrected counts" not in page
        assert "never changes" in page
    assert f"{settings.trial_days}-day free trial" in terms
    assert f"full access for {settings.grace_days} days" in terms
    assert f"read-only for {settings.retention_days} days" in terms
    assert f"read-only for {settings.retention_days} days" in privacy
    assert f"cancel the deletion within {settings.deletion_window_days} days" in terms
    assert f"cancel within {settings.deletion_window_days} days" in privacy
    # The photo sweep's own rule (C-48, PD-63), not a copy of it.
    assert f"deleted {KEEP_AFTER_RECEIVED.days} days after their delivery is received" in privacy
    assert f"{KEEP_UNRECEIVED.days} days after upload if it never is" in privacy
    # The export's download window (ADR-0092) and support access's bounds (ADR-0094).
    assert f"downloaded for {EXPORT_KEPT.days} days" in terms
    minutes = f"{SHORTEST.seconds // 60} to {LONGEST.seconds // 60} minutes"
    assert minutes in terms and minutes in privacy
    assert 'href="/subprocessors"' in privacy


def test_the_pages_bill_the_plans_as_built(db):
    """Complete is billed per POS-connected location, Standalone per business (ADR-0089)."""
    basis = {plan.code: plan.billing_basis for plan in public_plans(db)}
    assert basis == {"complete": "per_location", "standalone": "per_business"}
    with TestClient(app) as client:
        terms = flat(client.get("/terms").text)
    assert "priced per location connected to a point-of-sale system" in terms
    assert "the &ldquo;Standalone&rdquo; plan is priced per business" in terms
    assert "renews automatically every month until you cancel" in terms


def test_the_pages_name_the_roles_that_see_the_history(db):
    """The history of who changed what is `audit.view`; the pages name the roles that hold it."""
    holders = {role for role, keys in ROLE_PERMISSIONS.items() if "audit.view" in keys}
    assert holders == {"owner", "administrator", "manager"}
    with TestClient(app) as client:
        terms, privacy = flat(client.get("/terms").text), flat(client.get("/privacy").text)
    assert "Owners, Administrators and Managers" in terms
    assert "Owners, Administrators and Managers can see the history" in privacy


def test_the_pages_say_the_history_keeps_where_a_change_came_from(db):
    """The history records the caller's address (`audit_events.ip`), and the export carries it."""
    assert "ip" in AuditEvent.__table__.columns and "audit_events" in TABLES
    with TestClient(app) as client:
        terms, privacy = flat(client.get("/terms").text), flat(client.get("/privacy").text)
    assert "including the IP address each change came from" in terms
    assert "including the IP address each change came from" in privacy
    assert "do not store them" not in privacy


def test_the_pages_give_where_mailed_notices_go(db):
    """Terms 21.1 and 22 and the Privacy Policy's contact give the registered agent's address, the
    owner's choice for notices by mail (2026-12-11)."""
    with TestClient(app) as client:
        terms = flat(client.get("/terms").text)
        privacy = flat(client.get("/privacy").text)
    assert terms.count(LEGAL.notice_address) == 2
    assert LEGAL.notice_address in privacy


def test_open_choices_stay_marked_while_the_pages_are_drafts(db):
    """Every choice still the owner's, and every promise not built yet (C-82), is highlighted, and
    no page loses its draft banner while one is open (T4.12; with no attorney's review, C-86, the
    banner says only that the page is not in effect yet)."""
    with TestClient(app) as client:
        pages = {path: client.get(path).text for path in ("/terms", "/privacy", "/subprocessors")}
    for path, html in pages.items():
        unmarked = re.sub(r"<mark>.*?</mark>", "", html, flags=re.S)
        table = re.search(r"<table>.*?</table>", unmarked, re.S)
        prose = unmarked.replace(table.group(0), "") if table else unmarked
        for marker in ("[OWNER", "[Not built yet"):
            assert marker not in prose, f"{path}: {marker} outside <mark>"
            if marker in html:
                assert "not in effect until it is published" in html, path


def test_support_says_we_never_ask_for_a_password(db):
    with TestClient(app) as client:
        page = client.get("/support").text
    assert "never ask for your password" in page
    assert f"mailto:{get_settings().support_email}" in page


def test_the_drafts_carry_the_owners_business_terms(db):
    """C-68: New York law, liability capped at 12 months of fees, no refunds, US businesses only,
    and no setup fee (none is sold). C-83: a refund only when we end the service or the law
    requires one, never for cancelling over a change. C-84: the cap is measured from the event,
    with a $100 minimum."""
    with TestClient(app) as client:
        terms, privacy = flat(client.get("/terms").text), flat(client.get("/privacy").text)
    assert LEGAL.company in terms and LEGAL.company in privacy
    assert "laws of the State of New York" in terms
    assert "in the 12 months before the event that gave rise to the liability" in terms
    assert f"${LEGAL.liability_floor_usd}" in terms and LEGAL.liability_floor_usd == 100
    assert "Payments are not refunded" in terms
    assert "refund the unused part of a period you have paid for if (a) we end these terms" in terms
    assert "or (b) the law requires a refund" in terms
    assert "cancel because of it" not in terms
    assert "businesses in the United States" in terms
    assert "Setup fee" not in terms
    assert "do not sell personal information" in privacy
    assert "one cookie" in privacy
    assert f"deleted {LEGAL.support_email_months} months after the conversation ends" in privacy
