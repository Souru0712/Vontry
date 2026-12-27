"""C-122: a refusal or a failure says what happened on a page of Vontry's own, and only to a
browser asking for a page. Statuses, permission checks and the JSON a script gets are unchanged."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import SubscriptionStatus, Tenant
from tests.test_audit import corner, member  # noqa: F401
from tests.test_isolation import world  # noqa: F401
from tests.test_observability import access_line, logs  # noqa: F401

PAGE = {"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"}


def main_of(html: str) -> str:
    return re.search(r"<main\b.*?</main>", html, re.S).group(0)


def surface(html: str) -> str:
    return re.search(r'<body data-surface="(\w+)"', html).group(1)


def test_a_page_the_role_does_not_include_says_so_and_whom_to_ask(corner):  # noqa: F811
    _owner, clients = corner
    employee = member(clients, "eve@corner.test", "employee")

    page = employee.get("/app/reports", headers=PAGE)
    assert page.status_code == 403 and surface(page.text) == "app"
    said = main_of(page.text)
    assert "Not open to your role" in said and "<h1>You can&rsquo;t open this page</h1>" in said
    assert "Your role at Corner Cafe doesn&rsquo;t include it." in said
    assert "ask an Owner or Administrator" in said
    assert '<a class="btn secondary" href="/app/floor">Back to Today</a>' in said
    assert "aria-current" not in page.text, "the menus do not lead there"

    script = employee.get("/app/reports")
    assert (script.status_code, script.json()) == (
        403,
        {"detail": "Your role does not allow this."},
    )


def test_a_refused_change_tells_an_owner_the_plans_and_anyone_else_whom_to_ask(corner):  # noqa: F811
    owner, clients = corner
    manager = member(clients, "max@corner.test", "administrator")
    with SessionLocal() as db:
        tenant = db.scalars(select(Tenant)).one()
        tenant.subscription_status = SubscriptionStatus.CANCELED
        tenant.trial_ends_at = datetime.now(UTC) - timedelta(days=1)
        db.commit()
    for person, sees_plans in ((owner, True), (manager, False)):
        page = person.post("/app/settings/business", data={"business_name": "Renamed"})
        assert page.status_code == 402
        said = main_of(page.text)
        assert "<h1>Your change was not saved</h1>" in said and "still here to read" in said
        assert ('href="/pricing"' in said) is sees_plans
        assert ("Ask an Owner to subscribe." in said) is not sees_plans
        assert 'href="/app">Back to inventory</a>' in said


def test_an_address_that_finds_nothing_keeps_the_person_in_the_application(world):  # noqa: F811
    """The same page for a record that never was and for one in another business (C-33)."""
    client, _mine, theirs = world
    pages = [client.get(f"/app/catalog/{n}", headers=PAGE) for n in (999_999, theirs["item"])]
    for page in pages:
        assert page.status_code == 404 and surface(page.text) == "app"
        assert "<h1>We can&rsquo;t find that page</h1>" in main_of(page.text)
        assert ">Back to Today</a>" in main_of(page.text)
    assert main_of(pages[0].text) == main_of(pages[1].text)
    assert client.get("/app/catalog/999999").json() == {"detail": "item not found"}


def test_an_address_that_matches_no_page_gets_a_page_that_stands_alone(corner):  # noqa: F811
    owner, _ = corner
    with TestClient(app) as visitor:
        for person in (owner, visitor):
            page = person.get("/no-such-page", headers=PAGE)
            assert page.status_code == 404 and surface(page.text) == "standalone"
            assert '<a class="go" href="/">Go to Vontry</a>' in main_of(page.text)
            assert "<header" not in page.text
    # The founder console does not say that it exists (ADR-0094).
    assert main_of(owner.get("/founder", headers=PAGE).text) == main_of(page.text)


@pytest.fixture
def broken(monkeypatch):
    def fail(*_args):
        raise RuntimeError("the shelf fell down")

    monkeypatch.setattr("app.web.marketing.public_plans", fail)


def test_a_failure_shows_a_reference_that_finds_it_in_the_logs(broken, db, logs):  # noqa: F811
    with TestClient(app, raise_server_exceptions=False) as visitor:
        page = visitor.get("/pricing", headers=PAGE)
        script = visitor.get("/pricing")
    assert page.status_code == 500 and surface(page.text) == "standalone"
    said = main_of(page.text)
    assert "Something went wrong." in said and "Check whether it was saved" in said
    assert "shelf" not in page.text
    given = re.search(r"Reference <span>(\w{4}-\w{4})</span>", said).group(1)
    request_id = page.headers["x-request-id"]
    assert given.replace("-", "").lower() == request_id[:8]
    line = access_line(logs(), "/pricing")
    assert (line["request_id"], line["status"]) == (request_id, 500)
    assert "script-src 'self' 'nonce-" in page.headers["content-security-policy"]
    assert (script.status_code, script.text) == (500, "Internal Server Error")


def test_a_failure_still_reaches_the_log_and_sentry(broken, db):
    """The page answers the person; the error itself goes on up."""
    with TestClient(app) as visitor, pytest.raises(RuntimeError, match="shelf"):
        visitor.get("/pricing", headers=PAGE)


def test_a_failure_in_the_error_page_itself_falls_back_to_plain_words(broken, db, monkeypatch):
    def fail(*_args, **_kwargs):
        raise RuntimeError("templates too")

    monkeypatch.setattr("app.web.errors.templates.TemplateResponse", fail)
    with TestClient(app, raise_server_exceptions=False) as visitor:
        page = visitor.get("/pricing", headers=PAGE)
    assert (page.status_code, page.text) == (500, "Internal Server Error")
