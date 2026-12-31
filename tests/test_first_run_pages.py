"""RD-2: the first-run screens, sign-up to the opening count (DESIGN_SCREEN_SPECS §2, C-108, C-114,
ONB-01..13): what each says, what it keeps after a refusal, and where it leads next."""

import re

import pytest
from fastapi.testclient import TestClient

from app.access import OrgContext
from app.access.permissions import role_permissions
from app.items import NewItem, add_package, create_item
from app.models import InventoryItem, User
from app.onboarding import answer_payments, set_skipped, setup_progress
from tests.browser import signup_token

OWNER = {"email": "owner@rosewood.test", "password": "a-good-password"}
SIGN_UP = {
    "business_name": "Juniper",
    "email": "new@juniper.test",
    "password": "a-long-password",
    "accept_terms": "on",
}
ORDER = [
    "payments",
    "location",
    "items",
    "count",
    "suppliers",
    "recipes",
    "sales",
    "alerts",
    "receiving",
    "team",
]


@pytest.fixture
def client(tenant):
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def org(tenant):
    return OrgContext(tenant_id=tenant.id, permissions=role_permissions("owner"))


def item(db, org, location, name, **values):
    made = create_item(
        db,
        org,
        NewItem(
            name=name,
            location_ids=[location.id],
            **{"dimension": "count", "display_unit": "each", **values},
        ),
    )
    db.commit()
    return made


def field(page: str, name: str) -> str:
    """An input or a select, as the page writes it."""
    return re.search(rf'<(input|select)\b[^>]*name="{name}"[^>]*>', page).group(0)


# --- signing up -----------------------------------------------------------------------------------


def test_signing_up_says_what_is_free_and_which_plan(client, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "trial_days", 21)
    token = signup_token("new@juniper.test", "standalone")
    page = client.get(f"/signup?token={token}").text
    assert "21 days free on Vontry Standalone. No card needed." in page


@pytest.mark.parametrize(
    ("wrong", "typed"),
    [
        ("accept_terms", {"accept_terms": ""}),
        ("password", {"password": "short"}),
    ],
)
def test_a_refused_sign_up_marks_the_field_and_keeps_the_rest(client, wrong, typed):
    page = client.post("/signup", data={**SIGN_UP, **typed})
    assert page.status_code == 400
    marked = re.findall(r'<input\b[^>]*aria-invalid="true"[^>]*>', page.text)
    assert len(marked) == 1 and f'name="{wrong}"' in marked[0]
    assert 'value="Juniper"' in field(page.text, "business_name")
    assert "checked" in field(page.text, "accept_terms") or wrong == "accept_terms"
    assert "value=" not in field(page.text, "password")


def test_an_address_that_got_an_account_since_its_link_was_made_is_told_to_log_in(client, db):
    """By an invitation, say. Nothing on the form would put it right, so no field is marked."""
    token = signup_token("new@juniper.test")
    db.add(User(email="new@juniper.test", password_hash="x"))  # noqa: S106 (no real password)
    db.commit()
    page = client.post("/signup", data={**SIGN_UP, "token": token})
    assert page.status_code == 400 and "already has an account. Log in instead." in page.text
    assert "aria-invalid" not in page.text


def test_picking_a_plan_offers_paying_now_or_later_and_sends_nobody_on(client):
    page = client.post("/signup", data={**SIGN_UP, "plan": "complete"}).text
    assert "Your trial of Vontry Complete has started" in page
    assert 'action="/billing/checkout"' in page and 'value="complete"' in page
    assert "nothing is charged until it ends" in page
    assert re.search(r'href="/app"[^>]*>Skip for now', page)
    assert ".submit(" not in page  # the person chooses; the page does not go to Stripe by itself


# --- getting set up -------------------------------------------------------------------------------


def test_the_steps_run_from_the_payments_question_to_the_team(db, location, org):
    progress = setup_progress(db, org)
    assert [step.key for step in progress.steps] == ORDER
    assert (progress.next.key, progress.number, progress.done) == ("payments", 1, 1)

    answer_payments(db, org, answer="pos_supported")
    steps = [step.key for step in setup_progress(db, org).steps]
    assert steps == [*ORDER[:7], "mapping", *ORDER[7:]]


def test_only_someone_who_runs_the_settings_is_set_up(db, location, tenant):
    manager = OrgContext(tenant_id=tenant.id, permissions=role_permissions("manager"))
    assert setup_progress(db, manager) is None


def test_the_card_goes_once_every_step_is_done_or_skipped(db, location, org, client):
    client.post("/login", data=OWNER)
    assert "Getting set up" in client.get("/app").text
    answer_payments(db, org, answer="none")
    for key in ORDER[2:]:
        set_skipped(db, org, key, True)
    db.commit()
    assert setup_progress(db, org) is None
    assert "Getting set up" not in client.get("/app").text


def test_the_card_asks_step_one_then_shows_the_next_step(db, location, client):
    client.post("/login", data=OWNER)
    first = client.get("/app").text
    assert first.index("<h1>") < first.index('id="setup-title"')
    assert "step 1 of 10" in first and 'name="answer"' in first and 'name="pos_name"' in first

    # An answer that lacks the POS's name comes back chosen.
    again = client.post("/app/onboarding/payments", data={"answer": "pos_unsupported"}).text
    assert "which POS" in again
    assert re.search(r'value="pos_unsupported" required checked', again)

    after = client.post("/app/onboarding/payments", data={"answer": "none"}).text
    assert "step 3 of 10" in after and 'href="/app/items/import">Add your items</a>' in after
    assert "Skip this step" in after


def test_a_step_that_needs_a_confirmed_email_says_so(db, location, org, client):
    item(db, org, location, "Lids", reorder_point="1")
    answer_payments(db, org, answer="pos_supported")
    for key in ("count", "suppliers", "recipes"):
        set_skipped(db, org, key, True)
    db.commit()
    client.post("/login", data=OWNER)
    assert 'href="/connect/square">Connect Square</a>' in _next(client.get("/app").text)
    db.query(User).filter_by(email=OWNER["email"]).one().email_verified_at = None
    db.commit()
    waiting = _next(client.get("/app").text)
    assert "Confirm your email first" in waiting and "/connect/square" not in waiting
    assert 'action="/app/verify-email/resend"' in waiting


def _next(page: str) -> str:
    return page.split('<div class="next">', 1)[1].split("<details>", 1)[0]


@pytest.mark.parametrize(
    "path",
    [
        "/app/locations",
        "/app/items/import",
        "/app/items/quick-add",
        "/app/onboarding/count",
        "/app/suppliers",
        "/app/products",
        "/app/sales/daily",
        "/app/sales/import",
        "/app/mappings",
        "/app/settings/alerts",
        "/app/deliveries",
        "/app/team",
    ],
)
def test_each_steps_page_ends_with_the_way_on(db, location, org, client, path):
    client.post("/login", data=OWNER)
    assert 'href="/app">Back to the steps</a>' in client.get(path).text  # step 1 is asked there
    answer_payments(db, org, answer="none")
    db.commit()
    page = client.get(path).text
    strip = page.split('class="setup-return"', 1)[1].split("</nav>", 1)[0]
    assert "2 of 10 done" in strip
    assert (
        "Back to the steps" if path.startswith("/app/items/") else "Next: Add your items"
    ) in strip


def test_back_from_paying_the_next_step_is_the_button(db, location, org, client):
    answer_payments(db, org, answer="none")
    db.commit()
    client.post("/login", data=OWNER)
    page = client.get("/billing/success").text
    assert "Next: Add your items" in page
    assert re.search(r'class="btn" href="/app/items/import"', page)


def test_after_paying_an_unconfirmed_email_is_sent_to_the_list_not_a_refusal(
    db, location, org, client
):
    answer_payments(db, org, answer="pos_supported")
    for key in ("items", "count", "suppliers", "recipes"):
        set_skipped(db, org, key, True)
    db.commit()
    client.post("/login", data=OWNER)
    assert 'href="/connect/square">Connect Square</a>' in client.get("/billing/success").text
    db.query(User).filter_by(email=OWNER["email"]).one().email_verified_at = None
    db.commit()
    page = client.get("/billing/success").text
    assert re.search(r'class="btn" href="/app"[^>]*>Continue</a>', page)
    assert "/connect/square" not in page.split("<h1", 1)[1].split("<footer", 1)[0]


# --- the opening count ----------------------------------------------------------------------------


def test_a_refused_count_keeps_everything_typed(db, location, org, client):
    milk = item(db, org, location, "Oat milk", dimension="volume", display_unit="l")
    add_package(db, org, milk.id, name="case", quantity="12", unit="l", purchase=True)
    lids = item(db, org, location, "Lids")
    db.commit()
    client.post("/login", data=OWNER)
    page = client.post(
        "/app/onboarding/count",
        data={
            "location_id": location.id,
            f"qty_{milk.id}": "2",
            f"unit_{milk.id}": "case",
            f"qty_{lids.id}": "two boxes",
        },
    )
    assert page.status_code == 400
    assert "Nothing is saved yet" in page.text
    assert "Lids: two boxes is not a quantity." in page.text
    assert 'value="2"' in field(page.text, f"qty_{milk.id}")
    assert '<option value="case" selected>' in page.text
    wrong = field(page.text, f"qty_{lids.id}")
    assert 'value="two boxes"' in wrong and 'aria-invalid="true"' in wrong
    assert f'id="why_{lids.id}"' in page.text and f'aria-describedby="why_{lids.id}"' in wrong


def test_the_count_groups_items_and_works_without_a_script(db, location, org, client):
    item(db, org, location, "Zest", category="Bakery")
    item(db, org, location, "Apples")
    item(db, org, location, "Milk", category="Dairy")
    client.post("/login", data=OWNER)
    page = client.get("/app/onboarding/count").text
    places = [
        page.index(f">{name}<") for name in ("Bakery", "Zest", "Dairy", "Milk", "No category")
    ]
    assert places == sorted(places) and page.index(">Apples<") > places[-1]
    # The buttons are the script's to show, and Enter saves whether or not it runs (C-108).
    steps = re.findall(r'<button class="step"[^>]*>', page)
    assert len(steps) == 6
    assert all('type="button"' in step and " hidden" in step for step in steps)


# --- typing items in ------------------------------------------------------------------------------


def test_a_refused_row_stays_in_the_grid_with_why(db, location, org, client):
    item(db, org, location, "Oat milk")
    client.post("/login", data=OWNER)
    page = client.post(
        "/app/items/quick-add",
        data={
            "location_id": location.id,
            "name_1": "Honey",
            "unit_1": "kg",
            "name_4": "Oat milk",
            "unit_4": "l",
            "qty_4": "3",
        },
    ).text
    assert "1 row could not be added" in page and "1 item added." in page
    assert 'value="Oat milk"' in field(page, "name_1") and 'value="3"' in field(page, "qty_1")
    assert "There is already an item called Oat milk." in page
    assert '<option value="l" selected>' in page
    assert "Honey" not in page
    assert db.query(InventoryItem).filter_by(name="Honey").count() == 1

    done = client.post(
        "/app/items/quick-add", data={"location_id": location.id, "name_1": "Sugar"}
    ).text
    assert "1 item added." in done and "See your items" in done
