"""T4.19 (C-127): a business starts with a consultation, then signs up from a link of its own.

No public page opens sign-up; a founder's link opens it once, for one address and one plan, and the
trial starts when the workspace is made. AC-SAAS-01's sign-up is reached this way.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app import cli
from app.config import get_settings
from app.db import SessionLocal
from app.main import app
from app.models import BillingPlan, Membership, SignupLink, Tenant, User
from app.orchestration.scheduler import delete_expired_signup_links
from app.plans import plan_by_code
from app.signup_links import LinkRefused, live_link, make_link, open_links, spend
from tests.browser import signup_token
from tests.test_audit import corner  # noqa: F401  (the founder fixture needs it)
from tests.test_founder import _open, founder  # noqa: F401  (the fixture, by name)

EMAIL = "ana@juniper.test"
FORM = {"business_name": "Juniper", "password": "a-long-password", "accept_terms": "on"}
GONE = "That link no longer works"
PUBLIC = (
    "/",
    "/pricing",
    "/consultation",
    "/terms",
    "/privacy",
    "/subprocessors",
    "/support",
    "/login",
)


@pytest.fixture
def visitor(db):
    with TestClient(app) as client:
        yield client


def businesses() -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(Tenant))


# --- the public pages ----------------------------------------------------------------------------


def test_no_public_page_leads_to_sign_up_only_to_a_consultation(visitor):
    pages = {page: visitor.get(page).text for page in PUBLIC}
    assert [page for page, html in pages.items() if "/signup" in html] == []
    assert [page for page, html in pages.items() if 'href="/consultation' not in html] == []


def test_the_consultation_page_begins_the_visitors_own_email(visitor, monkeypatch):
    monkeypatch.setattr(get_settings(), "trial_days", 14)
    page = visitor.get("/consultation").text
    address = get_settings().support_email
    assert f'href="mailto:{address}?subject=A%20consultation&amp;body=Business%20name' in page
    assert f">{address}</a>" in page, "and as text, for someone without a mail program"
    assert "14 days free" in page
    main = page.split("<main", 1)[1].split("</main>", 1)[0]
    assert "<form" not in main and "<input" not in main, "the site itself takes nothing"


def test_a_plans_button_names_its_plan_in_the_email(visitor):
    page = visitor.get("/consultation?plan=standalone").text
    assert "You asked about Vontry Standalone" in page
    assert "subject=A%20consultation%20about%20Vontry%20Standalone" in page
    made_up = visitor.get("/consultation?plan=<b>gold</b>").text
    assert "You asked about" not in made_up and "gold" not in made_up


# --- signing up from a link ----------------------------------------------------------------------


def test_sign_up_without_a_link_goes_to_the_consultation(visitor):
    asked = visitor.get("/signup", follow_redirects=False)
    assert (asked.status_code, asked.headers["location"]) == (303, "/consultation")
    refused = visitor.post("/signup", data={**FORM, "email": EMAIL, "token": ""})
    assert refused.status_code == 400 and GONE in refused.text
    assert businesses() == 0


def test_a_link_opens_sign_up_for_its_address_and_plan_and_starts_the_trial(visitor):
    token = signup_token("  Ana@Juniper.test ", "standalone")
    page = visitor.get(f"/signup?token={token}").text
    assert "30 days free on Vontry Standalone" in page
    assert re.search(rf'<input[^>]*id="email"[^>]*value="{EMAIL}"[^>]*readonly', page)

    before = datetime.now(UTC)
    done = visitor.post(
        "/signup",
        # What the form says about who and which plan is not listened to.
        data={**FORM, "token": token, "email": "someone@else.test", "plan": "complete"},
    )
    assert done.status_code == 200 and "Your workspace is ready" in done.text
    with SessionLocal() as db:
        tenant = db.scalars(select(Tenant)).one()
        user = db.scalars(select(User)).one()
        assert tenant.billing_plan.code == "standalone"
        assert user.email == EMAIL and user.email_verified_at is None
        assert db.scalars(select(Membership)).one().role == "owner"
        # The 30 days count from now, not from when the link was made (C-127, C-44).
        assert timedelta(days=30) <= tenant.trial_ends_at - before < timedelta(days=30, minutes=1)
        assert db.scalars(select(SignupLink)).all() == [], "the address is not kept beside it"


def test_a_link_works_once(visitor):
    token = signup_token(EMAIL)
    assert "Your workspace is ready" in visitor.post("/signup", data={**FORM, "token": token}).text
    again = visitor.post("/signup", data={**FORM, "token": token})
    assert again.status_code == 400 and GONE in again.text
    assert GONE in visitor.get(f"/signup?token={token}").text
    assert businesses() == 1


def test_a_refused_form_does_not_use_the_link_up(visitor):
    token = signup_token(EMAIL)
    short = visitor.post("/signup", data={**FORM, "token": token, "password": "short"})
    assert short.status_code == 400 and 'value="Juniper"' in short.text
    assert f'name="token" value="{token}"' in short.text
    assert "Your workspace is ready" in visitor.post("/signup", data={**FORM, "token": token}).text


def test_used_withdrawn_expired_and_invented_links_say_the_same(visitor):
    used, withdrawn, expired = (signup_token(f"{n}@juniper.test") for n in ("a", "b", "c"))
    visitor.post("/signup", data={**FORM, "token": used})
    with SessionLocal() as db:
        spend(db, live_link(db, withdrawn).id)
        live_link(db, expired).expires_at = datetime.now(UTC) - timedelta(seconds=1)
        db.commit()
    said = {visitor.get(f"/signup?token={t}").text for t in (used, withdrawn, expired, "made-up")}
    assert len({re.sub(r'(nonce|value)="[^"]*"', "", page) for page in said}) == 1
    assert GONE in said.pop()


def test_of_two_sign_ups_with_one_link_at_once_the_second_makes_nothing(visitor, monkeypatch):
    """Both read the link while it is live; the delete decides which of them used it."""
    token = signup_token(EMAIL)

    def beaten_to_it(db, link_id):
        assert spend(db, link_id) is True
        return spend(db, link_id)

    monkeypatch.setattr("app.web.auth.spend", beaten_to_it)
    second = visitor.post("/signup", data={**FORM, "token": token})
    assert second.status_code == 400 and GONE in second.text
    assert businesses() == 0


# --- making one ----------------------------------------------------------------------------------


def test_only_the_tokens_hash_is_kept_and_a_new_link_replaces_the_earlier_one(db):
    first, second = signup_token(EMAIL), signup_token(EMAIL)
    row = db.scalars(select(SignupLink)).one()
    assert second not in (row.token_hash, row.email) and len(row.token_hash) == 64
    assert live_link(db, first) is None and live_link(db, second).id == row.id
    assert timedelta(days=6, hours=23) < row.expires_at - datetime.now(UTC) <= timedelta(days=7)


def test_a_link_is_refused_for_a_bad_address_an_account_or_a_plan_not_on_sale(db, tenant):
    db.scalars(select(BillingPlan).where(BillingPlan.code == "standalone")).one().active = False
    for email, plan, why in (
        ("not an address", "complete", "does not look right"),
        ("Owner@Rosewood.test", "complete", "already has an account"),
        (EMAIL, "standalone", "Pick a plan"),
        (EMAIL, "", "Pick a plan"),
    ):
        with pytest.raises(LinkRefused, match=why):
            make_link(db, email, plan)
    assert open_links(db) == []


def test_a_plan_retired_after_the_link_was_made_is_still_the_one_agreed(visitor):
    token = signup_token(EMAIL, "standalone")
    with SessionLocal() as db:
        plan_by_code(db, "standalone").active = False
        db.commit()
    visitor.post("/signup", data={**FORM, "token": token})
    with SessionLocal() as db:
        assert db.scalars(select(Tenant)).one().billing_plan.code == "standalone"


def test_expired_links_are_deleted_with_their_addresses(db):
    signup_token(EMAIL)
    signup_token("still@juniper.test")
    row = db.scalars(select(SignupLink).where(SignupLink.email == EMAIL)).one()
    row.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db.commit()
    assert [link.email for link in open_links(db)] == ["still@juniper.test"]
    delete_expired_signup_links()
    assert db.scalars(select(SignupLink.email)).all() == ["still@juniper.test"]


# --- the founder's page --------------------------------------------------------------------------


def test_the_founder_makes_sees_and_withdraws_a_link(founder, caplog):  # noqa: F811
    page = "/founder/signup-links"
    assert founder.get(page, follow_redirects=False).headers["location"] == "/founder/verify"
    assert founder.post(page, data={"email": EMAIL, "plan": "complete"}, follow_redirects=False)
    with SessionLocal() as db:
        assert open_links(db) == [], "making one needs the fresh code too"

    _open(founder)
    with caplog.at_level("INFO"):
        made = founder.post(page, data={"email": EMAIL, "plan": "standalone"}).text
    token = re.search(r'value="[^"]*/signup\?token=([\w-]+)"', made)[1]
    assert any("sign-up link" in r.message and "by user" in r.message for r in caplog.records)
    assert all(token not in r.getMessage() and EMAIL not in r.getMessage() for r in caplog.records)
    listed = founder.get(page).text
    assert EMAIL in listed and "Vontry Standalone" in listed
    assert token not in listed, "shown once"
    with SessionLocal() as db:
        link = live_link(db, token)
        assert link is not None
        link_id = link.id
    for _ in range(2):  # a second click is no error
        assert founder.post(f"{page}/{link_id}/withdraw").status_code == 200
    with TestClient(app) as customer:
        assert GONE in customer.get(f"/signup?token={token}").text


def test_a_link_the_founder_cannot_make_says_why_and_keeps_the_form(founder):  # noqa: F811
    _open(founder)
    refused = founder.post("/founder/signup-links", data={"email": EMAIL, "plan": "gold"})
    assert refused.status_code == 400 and "Pick a plan." in refused.text
    assert f'value="{EMAIL}"' in refused.text


def test_nobody_else_can_make_a_link(corner):  # noqa: F811
    owner, _clients = corner
    assert owner.get("/founder/signup-links").status_code == 404
    form = {"email": EMAIL, "plan": "complete"}
    assert owner.post("/founder/signup-links", data=form).status_code == 404
    assert owner.post("/founder/signup-links/1/withdraw").status_code == 404


def test_the_first_founder_account_starts_from_the_servers_command_line(visitor, capsys):
    assert cli.main(["signup-link", "--email", EMAIL, "--plan", "complete"]) == 0
    token = re.search(r"/signup\?token=([\w-]+)", capsys.readouterr().out)[1]
    assert "Your workspace is ready" in visitor.post("/signup", data={**FORM, "token": token}).text
    assert cli.main(["signup-link", "--email", EMAIL, "--plan", "complete"]) == 1
    assert "already has an account" in capsys.readouterr().out
