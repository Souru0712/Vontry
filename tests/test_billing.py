"""Stripe's events applied to an account: every state in the lifecycle, in the wrong order too."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.db import Base, SessionLocal, engine
from app.entitlements import Access, access, allows, location_allowance
from app.main import app
from app.models import SubscriptionStatus, Tenant
from app.orchestration.stripe_events import handle_event
from app.orchestration.subscriptions import expire_due_trials
from app.plans import plan_by_code, plan_for_price, plan_of

STANDALONE_PRICE, COMPLETE_PRICE = "price_standalone", "price_complete"
NOW = datetime(2026, 9, 17, 12, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def prices(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "stripe_secret_key", "sk_test_x", raising=False)
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_x", raising=False)
    return settings


def price_catalogue(session) -> None:
    """The catalogue with each plan naming its Stripe price, as T4.02's setup will."""
    plan_by_code(session, "standalone").provider_price_ref = STANDALONE_PRICE
    plan_by_code(session, "complete").provider_price_ref = COMPLETE_PRICE
    session.commit()


@pytest.fixture(autouse=True)
def catalogue(db):
    price_catalogue(db)


def stamp(moment: datetime) -> int:
    return int(moment.timestamp())


def subscription(plan_price: str, status: str = "active", **fields) -> dict:
    return {
        "id": fields.pop("id", "sub_1"),
        "customer": fields.pop("customer", "cus_1"),
        "status": status,
        "current_period_start": stamp(NOW),
        "current_period_end": stamp(NOW + timedelta(days=30)),
        "items": {"data": [{"price": {"id": plan_price}}]},
        **fields,
    }


def event(kind: str, obj: dict, created: datetime = NOW) -> dict:
    return {"id": f"evt_{kind}", "type": kind, "created": stamp(created), "data": {"object": obj}}


# --- prices are ours, not the browser's ----------------------------------------------------------


def test_each_plan_names_its_provider_price_and_back(db):
    """The price lives at Stripe; the plan row only names it (E-01, DR-36)."""
    assert plan_by_code(db, "standalone").provider_price_ref == STANDALONE_PRICE
    assert plan_for_price(db, COMPLETE_PRICE).code == "complete"
    assert plan_by_code(db, "enterprise") is None


def test_a_price_we_do_not_sell_is_not_turned_into_a_plan(db):
    assert plan_for_price(db, "price_somebody_elses") is None


def test_the_checkout_form_cannot_name_its_own_price(db, tenant, client_for):
    """A posted plan is a key into our table, never a price id we would pass to Stripe."""
    client = client_for(SubscriptionStatus.TRIALING)
    response = client.post("/billing/checkout", data={"plan": COMPLETE_PRICE})
    assert response.status_code == 400


# --- the lifecycle, event by event ---------------------------------------------------------------


def test_checkout_completing_records_who_they_are(db, tenant):
    result = handle_event(
        db,
        event(
            "checkout.session.completed",
            {
                "id": "cs_1",
                "customer": "cus_1",
                "subscription": "sub_1",
                "client_reference_id": str(tenant.id),
                "metadata": {"tenant_id": str(tenant.id), "plan": "standalone"},
            },
        ),
    )
    db.commit()

    assert result["tenant_id"] == tenant.id
    assert tenant.stripe_customer_id == "cus_1"
    assert tenant.stripe_subscription_id == "sub_1"
    assert tenant.subscription_status is SubscriptionStatus.ACTIVE
    assert plan_of(tenant).code == "standalone"


def test_a_created_subscription_grants_the_plan_it_paid_for(db, tenant):
    # AC-SAAS-05: checkout to active.
    tenant.stripe_customer_id = "cus_1"
    db.commit()

    handle_event(db, event("customer.subscription.created", subscription(COMPLETE_PRICE)))
    db.commit()

    assert tenant.subscription_status is SubscriptionStatus.ACTIVE
    assert plan_of(tenant).code == "complete"
    assert tenant.current_period_end == NOW + timedelta(days=30)
    assert location_allowance(tenant) is None


def test_an_upgrade_in_stripe_is_an_upgrade_here(db, tenant):
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(db, event("customer.subscription.created", subscription(STANDALONE_PRICE)))
    db.commit()
    assert location_allowance(tenant) == 1

    handle_event(
        db,
        event(
            "customer.subscription.updated",
            subscription(COMPLETE_PRICE),
            created=NOW + timedelta(minutes=1),
        ),
    )
    db.commit()
    assert plan_of(tenant).code == "complete" and location_allowance(tenant) is None


def test_a_downgrade_takes_the_extra_locations_back(db, tenant):
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(db, event("customer.subscription.created", subscription(COMPLETE_PRICE)))
    handle_event(
        db,
        event(
            "customer.subscription.updated",
            subscription(STANDALONE_PRICE),
            created=NOW + timedelta(minutes=1),
        ),
    )
    db.commit()

    assert plan_of(tenant).code == "standalone"
    assert location_allowance(tenant) == 1
    assert access(tenant, NOW) is Access.FULL, "a downgrade is still a paying customer"


def test_a_failed_payment_starts_the_grace_period(db, tenant):
    # AC-SAAS-05: failed payment, grace.
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(db, event("customer.subscription.created", subscription(STANDALONE_PRICE)))
    db.commit()

    handle_event(
        db,
        event(
            "invoice.payment_failed",
            {"id": "in_1", "customer": "cus_1", "subscription": "sub_1"},
            created=NOW + timedelta(days=1),
        ),
    )
    db.commit()

    assert tenant.subscription_status is SubscriptionStatus.PAST_DUE
    assert tenant.past_due_since is not None
    assert access(tenant, NOW + timedelta(days=2)) is Access.FULL
    assert access(tenant, NOW + timedelta(days=9)) is Access.READ_ONLY


def test_a_subscription_reported_past_due_keeps_its_plan_and_starts_the_grace(db, tenant):
    """Stripe can say past_due on the subscription itself, not only through a failed invoice."""
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(db, event("customer.subscription.created", subscription(STANDALONE_PRICE)))
    result = handle_event(
        db,
        event(
            "customer.subscription.updated",
            subscription(COMPLETE_PRICE, "past_due"),
            created=NOW + timedelta(days=1),
        ),
    )
    db.commit()

    assert result["plan"] == "complete" and result["status"] == "past_due"
    assert plan_of(tenant).code == "complete"
    assert tenant.subscription_status is SubscriptionStatus.PAST_DUE
    assert tenant.past_due_since is not None


def test_a_retry_that_works_puts_them_back(db, tenant):
    # AC-SAAS-05: back to full access.
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(db, event("customer.subscription.created", subscription(STANDALONE_PRICE)))
    handle_event(
        db, event("invoice.payment_failed", {"customer": "cus_1"}, created=NOW + timedelta(days=1))
    )
    db.commit()

    handle_event(
        db,
        event(
            "invoice.payment_succeeded",
            {
                "customer": "cus_1",
                "period_start": stamp(NOW),
                "period_end": stamp(NOW + timedelta(days=30)),
            },
            created=NOW + timedelta(days=2),
        ),
    )
    db.commit()

    assert tenant.subscription_status is SubscriptionStatus.ACTIVE
    assert tenant.past_due_since is None


def test_pausing_a_subscription_makes_the_account_read_only(db, tenant):
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(db, event("customer.subscription.created", subscription(COMPLETE_PRICE)))
    db.commit()

    handle_event(
        db,
        event(
            "customer.subscription.paused",
            subscription(COMPLETE_PRICE, "paused"),
            created=NOW + timedelta(days=1),
        ),
    )
    db.commit()

    assert tenant.subscription_status is SubscriptionStatus.PAUSED
    assert access(tenant, NOW) is Access.READ_ONLY


def test_resuming_it_gives_the_plan_back(db, tenant):
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(db, event("customer.subscription.created", subscription(COMPLETE_PRICE)))
    handle_event(
        db,
        event(
            "customer.subscription.paused",
            subscription(COMPLETE_PRICE, "paused"),
            created=NOW + timedelta(days=1),
        ),
    )
    handle_event(
        db,
        event(
            "customer.subscription.resumed",
            subscription(COMPLETE_PRICE),
            created=NOW + timedelta(days=2),
        ),
    )
    db.commit()

    assert tenant.subscription_status is SubscriptionStatus.ACTIVE
    assert access(tenant, NOW) is Access.FULL


def test_cancelling_ends_it_and_keeps_everything_readable(db, tenant):
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(db, event("customer.subscription.created", subscription(COMPLETE_PRICE)))
    db.commit()

    handle_event(
        db,
        event(
            "customer.subscription.deleted",
            subscription(COMPLETE_PRICE, "canceled"),
            created=NOW + timedelta(days=40),
        ),
    )
    db.commit()

    assert tenant.subscription_status is SubscriptionStatus.CANCELED
    assert access(tenant, NOW + timedelta(days=41)) is Access.READ_ONLY
    assert allows(tenant, "inventory_write", NOW) is False


# --- retries and wrong order ----------------------------------------------------------------------


def test_the_same_event_twice_changes_nothing_the_second_time(db, tenant):
    # AC-SAAS-06: twice.
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    payload = event("customer.subscription.created", subscription(COMPLETE_PRICE))

    handle_event(db, payload)
    db.commit()
    first = (tenant.subscription_status, tenant.plan_id, tenant.current_period_end)

    handle_event(db, payload)
    db.commit()
    assert (tenant.subscription_status, tenant.plan_id, tenant.current_period_end) == first


def test_an_older_event_arriving_late_cannot_undo_a_newer_one(db, tenant):
    # AC-SAAS-06: out of order.
    """Stripe does not promise order. A stale `updated` must not revive a cancelled account."""
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(db, event("customer.subscription.created", subscription(COMPLETE_PRICE)))
    handle_event(
        db,
        event(
            "customer.subscription.deleted",
            subscription(COMPLETE_PRICE, "canceled"),
            created=NOW + timedelta(days=40),
        ),
    )
    db.commit()

    result = handle_event(
        db,
        event(
            "customer.subscription.updated",
            subscription(COMPLETE_PRICE),
            created=NOW + timedelta(days=39),
        ),
    )
    db.commit()

    assert result["ignored"] == "stale event"
    assert tenant.subscription_status is SubscriptionStatus.CANCELED


# --- what the T4.04 test-mode run sent ----------------------------------------------------------

TRIAL_END = NOW + timedelta(days=30)


def current_api_subscription(status: str = "trialing", tenant: Tenant | None = None) -> dict:
    """Stripe API 2025-03-31 onwards: the period is on the item, not the subscription. The
    checkout puts the business's id in its metadata."""
    return {
        "id": "sub_1",
        "metadata": {"tenant_id": str(tenant.id), "plan": "standalone"} if tenant else {},
        "customer": "cus_1",
        "status": status,
        "trial_end": stamp(TRIAL_END),
        "items": {
            "data": [
                {
                    "id": "si_1",
                    "quantity": 1,
                    "price": {"id": STANDALONE_PRICE},
                    "current_period_start": stamp(NOW),
                    "current_period_end": stamp(TRIAL_END),
                }
            ]
        },
    }


def checkout_completed(tenant: Tenant) -> dict:
    return {
        "id": "cs_1",
        "customer": "cus_1",
        "subscription": "sub_1",
        "client_reference_id": str(tenant.id),
        "metadata": {"tenant_id": str(tenant.id), "plan": "standalone"},
    }


def test_the_period_is_read_from_the_item_on_the_current_api(db, tenant):
    tenant.stripe_customer_id = "cus_1"
    db.commit()

    handle_event(db, event("customer.subscription.created", current_api_subscription()))
    db.commit()

    assert tenant.subscription_status is SubscriptionStatus.TRIALING
    assert tenant.current_period_end == TRIAL_END


def test_a_paid_invoice_renews_to_its_lines_period_not_the_moment_it_was_made(db, tenant):
    # AC-SAAS-05: renewal.
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(db, event("customer.subscription.created", current_api_subscription("active")))
    renewed = TRIAL_END + timedelta(days=30)

    handle_event(
        db,
        event(
            "invoice.payment_succeeded",
            {
                "customer": "cus_1",
                "period_start": stamp(TRIAL_END),
                "period_end": stamp(TRIAL_END),
                "lines": {"data": [{"period": {"start": stamp(TRIAL_END), "end": stamp(renewed)}}]},
            },
            created=TRIAL_END,
        ),
    )
    db.commit()

    assert tenant.current_period_start == TRIAL_END
    assert tenant.current_period_end == renewed


def test_checkout_arriving_after_the_subscription_keeps_its_trial(db, tenant):
    # AC-SAAS-06: out of order.
    """Both come in the same second, in either order: the session must not turn a trial into
    a paid period or wipe the period the subscription's own event set."""
    handle_event(
        db, event("customer.subscription.created", current_api_subscription(tenant=tenant))
    )
    handle_event(db, event("checkout.session.completed", checkout_completed(tenant)))
    db.commit()

    assert tenant.subscription_status is SubscriptionStatus.TRIALING
    assert tenant.current_period_end == TRIAL_END
    assert tenant.stripe_customer_id == "cus_1"


def test_a_subscription_event_a_second_older_than_checkout_still_applies(db, tenant):
    """The session says nothing about the subscription's state, so it makes nothing stale."""
    handle_event(
        db,
        event(
            "checkout.session.completed",
            checkout_completed(tenant),
            created=NOW + timedelta(seconds=1),
        ),
    )
    result = handle_event(
        db, event("customer.subscription.created", current_api_subscription(tenant=tenant))
    )
    db.commit()

    assert result["status"] == "trialing"
    assert tenant.subscription_status is SubscriptionStatus.TRIALING
    assert tenant.trial_ends_at == TRIAL_END


def test_the_last_failed_retry_arriving_after_the_cancellation_reopens_nothing(db, tenant):
    # AC-SAAS-06: out of order.
    """Stripe cancels and fails its last retry in the same second; the failure came second."""
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(db, event("customer.subscription.created", current_api_subscription("active")))
    first_failure = NOW + timedelta(days=30)
    handle_event(db, event("invoice.payment_failed", {"customer": "cus_1"}, created=first_failure))
    ended = NOW + timedelta(days=51)
    handle_event(
        db, event("customer.subscription.deleted", current_api_subscription("canceled"), ended)
    )

    result = handle_event(
        db,
        event(
            "invoice.payment_failed",
            {"customer": "cus_1", "parent": {"subscription_details": {"subscription": "sub_1"}}},
            created=ended,
        ),
    )
    db.commit()

    assert result["ignored"] == "subscription ended"
    assert tenant.subscription_status is SubscriptionStatus.CANCELED
    assert access(tenant, ended + timedelta(hours=1)) is Access.READ_ONLY, "no new grace"


def test_an_invoice_of_another_subscription_changes_nothing(db, tenant):
    """After resubscribing, the old subscription's invoices are history."""
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(
        db, event("customer.subscription.created", subscription(STANDALONE_PRICE, id="sub_2"))
    )

    result = handle_event(
        db,
        event(
            "invoice.payment_failed",
            {"customer": "cus_1", "parent": {"subscription_details": {"subscription": "sub_1"}}},
            created=NOW + timedelta(days=1),
        ),
    )
    db.commit()

    assert result["ignored"] == "another subscription's invoice"
    assert tenant.subscription_status is SubscriptionStatus.ACTIVE


def test_a_cancellation_at_the_period_end_keeps_it_paid_and_says_when_it_ends(db, tenant):
    """The Customer Portal cancels at the period's end: active until `cancel_at`, no renewal."""
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(db, event("customer.subscription.created", current_api_subscription("active")))

    cancelled = current_api_subscription("active") | {"cancel_at": stamp(TRIAL_END)}
    handle_event(db, event("customer.subscription.updated", cancelled, NOW + timedelta(days=1)))
    db.commit()
    assert tenant.subscription_status is SubscriptionStatus.ACTIVE
    assert tenant.subscription_ends_at == TRIAL_END
    assert access(tenant, NOW + timedelta(days=2)) is Access.FULL

    resumed = current_api_subscription("active")
    handle_event(db, event("customer.subscription.updated", resumed, NOW + timedelta(days=2)))
    db.commit()
    assert tenant.subscription_ends_at is None, "resuming in the portal takes the end back"

    older_api = current_api_subscription("active") | {"cancel_at_period_end": True}
    handle_event(db, event("customer.subscription.updated", older_api, NOW + timedelta(days=3)))
    handle_event(
        db,
        event(
            "customer.subscription.deleted",
            current_api_subscription("canceled"),
            TRIAL_END,
        ),
    )
    db.commit()
    assert tenant.subscription_status is SubscriptionStatus.CANCELED
    assert tenant.subscription_ends_at is None


def test_the_plan_page_says_a_cancelled_subscription_ends_not_renews(client_for, stripe):
    client = client_for(SubscriptionStatus.ACTIVE, "standalone", customer="cus_1")
    with SessionLocal() as db:
        tenant = db.query(Tenant).one()
        tenant.current_period_end = tenant.subscription_ends_at = TRIAL_END
        db.commit()

    for page in ("/app/subscription", "/app/settings"):
        text = client.get(page).text
        assert "Cancelled: ends " + TRIAL_END.strftime("%d %b %Y") in text, page
        assert "Renews" not in text, page


def test_a_status_stripe_invents_is_treated_as_lapsed_not_as_paid(db, tenant):
    tenant.stripe_customer_id = "cus_1"
    db.commit()
    handle_event(
        db, event("customer.subscription.updated", subscription(COMPLETE_PRICE, "something_new"))
    )
    db.commit()

    assert access(tenant, NOW) is Access.READ_ONLY, "unknown means read-only, never free"


def test_an_event_for_an_account_we_do_not_know_is_dropped(db):
    assert handle_event(
        db, event("customer.subscription.created", subscription(COMPLETE_PRICE))
    ) == {"ignored": "unknown account"}


def test_an_event_we_do_not_handle_is_left_alone(db, tenant):
    assert handle_event(db, event("customer.created", {"id": "cus_1"})) == {
        "ignored": "customer.created"
    }


# --- the endpoints --------------------------------------------------------------------------------


class FakeStripe:
    """Stands in for the stripe package: records what was asked of it, verifies nothing."""

    class StripeError(Exception):
        """stripe.StripeError: what the library raises when Stripe refuses or cannot be reached."""

    def __init__(self):
        self.api_key = None
        self.created: dict = {}
        outer = self

        class Session:
            @staticmethod
            def create(**kwargs):
                outer.created = kwargs
                return type("S", (), {"url": "https://checkout.stripe.test/session"})()

        class Portal:
            @staticmethod
            def create(**kwargs):
                outer.created = kwargs
                return type("S", (), {"url": "https://billing.stripe.test/portal"})()

        self.checkout = type("C", (), {"Session": Session})
        self.billing_portal = type("B", (), {"Session": Portal})
        self.Webhook = type(
            "W",
            (),
            {
                # A stripe-python 16 event is not a dict: the app must not read it as one.
                "construct_event": staticmethod(lambda payload, signature, secret: object())
            },
        )


@pytest.fixture
def stripe(monkeypatch):
    fake = FakeStripe()
    monkeypatch.setitem(__import__("sys").modules, "stripe", fake)
    return fake


@pytest.fixture
def client_for(monkeypatch):
    def build(status: SubscriptionStatus, plan: str = "complete", customer: str | None = None):
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
        with SessionLocal() as session:
            price_catalogue(session)
        test_client = TestClient(app)
        test_client.__enter__()
        test_client.post(
            "/signup",
            data={
                "accept_terms": "on",
                "business_name": "Rosewood",
                "email": "owner@rosewood.test",
                "password": "a-good-password",
            },
        )
        with SessionLocal() as db:
            tenant = db.query(Tenant).one()
            tenant.subscription_status = status
            tenant.billing_plan = plan_by_code(db, plan)
            tenant.stripe_customer_id = customer
            db.commit()
        return test_client

    return build


def test_choosing_a_plan_in_the_app_goes_to_stripe_with_our_price(client_for, stripe):
    client = client_for(SubscriptionStatus.TRIALING)
    response = client.post("/billing/checkout", data={"plan": "complete"}, follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"].startswith("https://checkout.stripe.test/")
    assert stripe.created["line_items"] == [{"price": COMPLETE_PRICE, "quantity": 1}]
    assert stripe.created["metadata"]["plan"] == "complete"
    assert stripe.created["mode"] == "subscription"


def test_checkout_requires_the_terms_and_states_the_renewal(client_for, stripe):
    """C-85: Stripe records the acceptance with the payment, beside the renewal terms; no amount
    is written in Vontry (DR-36)."""
    client = client_for(SubscriptionStatus.TRIALING)
    client.post("/billing/checkout", data={"plan": "complete"}, follow_redirects=False)

    assert stripe.created["consent_collection"] == {"terms_of_service": "required"}
    message = stripe.created["custom_text"]["submit"]["message"]
    assert "Renews automatically every month" in message and "until you cancel" in message
    assert "not refunded except as our Terms of Service say" in message
    assert "$" not in message and len(message) <= 1200  # Stripe's limit for the text


def test_a_visitor_who_picks_a_plan_signs_up_first_then_pays(stripe):
    """Account creation comes before checkout, so nothing is orphaned in Stripe."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        price_catalogue(session)
    with TestClient(app) as client:
        assert 'name="plan" value="standalone"' in client.get("/signup?plan=standalone").text
        assert 'name="plan" value=' not in client.get("/signup?plan=starter").text, (
            "a retired or unknown plan is not offered"
        )

        page = client.post(
            "/signup",
            data={
                "accept_terms": "on",
                "business_name": "Rosewood",
                "email": "o@rosewood.test",
                "password": "a-good-password",
                "plan": "standalone",
            },
        )
        assert page.status_code == 200
        assert 'action="/billing/checkout"' in page.text

        with SessionLocal() as db:
            tenant = db.query(Tenant).one()
        assert tenant.subscription_status is SubscriptionStatus.TRIALING, (
            "the trial starts either way"
        )


def test_a_business_on_its_trial_chooses_its_plan_on_the_pricing_page(client_for, stripe):
    """The subscription and settings pages send an Owner to /pricing; there they pay, not sign
    up again (found in the T4.04 run)."""
    owner = client_for(SubscriptionStatus.TRIALING, "standalone")
    page = owner.get("/pricing").text
    assert 'action="/billing/checkout"' in page
    assert 'name="plan" value="standalone"' in page
    assert "/signup?plan=" not in page

    with TestClient(app) as visitor:
        page = visitor.get("/pricing").text
    assert "/signup?plan=standalone" in page
    assert 'action="/billing/checkout"' not in page


# --- one subscription a business ------------------------------------------------------------------


def _stripe_says(status: str, minutes: int = 0, kind: str = "updated", **fields) -> None:
    """Apply one subscription event to the signed-up business, named as checkout names it."""
    with SessionLocal() as db:
        named = {"tenant_id": str(db.query(Tenant).one().id)}
        payload = subscription(COMPLETE_PRICE, status, metadata=named, **fields)
        created = NOW + timedelta(minutes=minutes)
        handle_event(db, event(f"customer.subscription.{kind}", payload, created))
        db.commit()


def _choose(client: TestClient):
    return client.post("/billing/checkout", data={"plan": "complete"}, follow_redirects=False)


def _sent_to_the_plan_page(client: TestClient, stripe: FakeStripe) -> None:
    """No second subscription, no way to ask for one, and the portal within reach."""
    response = _choose(client)
    assert (response.status_code, response.headers["location"]) == (303, "/app/subscription")
    assert stripe.created == {}, "nothing was asked of Stripe"
    pricing = client.get("/pricing").text
    assert 'href="/app/subscription"' in pricing
    assert 'action="/billing/checkout"' not in pricing and "/signup?plan=" not in pricing
    assert 'action="/billing/portal"' in client.get("/app/subscription").text


def _may_subscribe(client: TestClient, stripe: FakeStripe) -> None:
    pricing = client.get("/pricing").text
    assert 'action="/billing/checkout"' in pricing
    assert 'href="/app/subscription"' not in pricing
    assert _choose(client).headers["location"].startswith("https://checkout.stripe.test/")
    assert stripe.created["mode"] == "subscription"


@pytest.mark.parametrize(
    "status", ["trialing", "active", "past_due", "unpaid", "paused", "something_new"]
)
def test_a_live_subscription_is_changed_in_the_portal_never_bought_twice(
    client_for, stripe, status
):
    client = client_for(SubscriptionStatus.TRIALING)
    _stripe_says(status)
    _sent_to_the_plan_page(client, stripe)


def test_a_stripe_trial_the_nightly_job_closed_first_is_still_live(client_for, stripe):
    """Stripe bills at the trial's end; until its event comes the business reads as expired."""
    client = client_for(SubscriptionStatus.TRIALING)
    _stripe_says("trialing", trial_end=stamp(NOW + timedelta(days=30)))
    with SessionLocal() as db:
        assert expire_due_trials(db, NOW + timedelta(days=31))
        db.commit()
        assert db.query(Tenant).one().subscription_status is SubscriptionStatus.EXPIRED
    _sent_to_the_plan_page(client, stripe)


@pytest.mark.parametrize("status", [SubscriptionStatus.TRIALING, SubscriptionStatus.EXPIRED])
def test_vontrys_own_trial_running_or_over_can_subscribe(client_for, stripe, status):
    _may_subscribe(client_for(status), stripe)


@pytest.mark.parametrize(
    "status, kind",
    [("canceled", "deleted"), ("canceled", "updated"), ("incomplete_expired", "updated")],
)
def test_a_subscription_that_is_over_can_be_bought_again(client_for, stripe, status, kind):
    # AC-SAAS-05 and SAAS-B-08: the old id is kept, and does not stand in the way.
    client = client_for(SubscriptionStatus.TRIALING)
    _stripe_says("active")
    _stripe_says(status, minutes=1, kind=kind)
    with SessionLocal() as db:
        assert db.query(Tenant).one().stripe_subscription_id == "sub_1"
    _may_subscribe(client, stripe)


@pytest.mark.parametrize("before", [None, "canceled"])
def test_a_declined_first_payment_does_not_stop_another_try(client_for, stripe, before):
    """Stripe's `incomplete` is never charged on its own and is void after 23 hours."""
    client = client_for(SubscriptionStatus.TRIALING)
    if before:
        _stripe_says(before)
    _stripe_says("incomplete", minutes=1, kind="created", id="sub_2")
    _may_subscribe(client, stripe)

    _stripe_says("active", minutes=2, id="sub_2")
    stripe.created = {}
    _sent_to_the_plan_page(client, stripe)


def test_a_declined_second_try_does_not_hide_the_live_subscription(client_for, stripe):
    client = client_for(SubscriptionStatus.TRIALING)
    items = {"data": [{"id": "si_1", "quantity": 2, "price": {"id": COMPLETE_PRICE}}]}
    other = {"data": [{"id": "si_2", "quantity": 1, "price": {"id": COMPLETE_PRICE}}]}
    _stripe_says("active", items=items)
    _stripe_says("incomplete", minutes=1, kind="created", id="sub_2", items=other)
    with SessionLocal() as db:
        tenant = db.query(Tenant).one()
        assert tenant.stripe_subscription_id == "sub_1"
        assert (tenant.stripe_subscription_item_id, tenant.billed_quantity) == ("si_1", 2)
    _sent_to_the_plan_page(client, stripe)


def test_stripe_out_of_reach_is_a_clear_answer_not_an_error_page(client_for, stripe):
    client = client_for(SubscriptionStatus.TRIALING, "standalone")

    def unreachable(**kwargs):
        raise stripe.StripeError("Network error: name resolution failed")

    stripe.checkout.Session.create = staticmethod(unreachable)
    response = client.post("/billing/checkout", data={"plan": "standalone"})

    assert response.status_code == 503
    assert "Try again in a minute" in response.text


def test_the_portal_is_how_a_customer_cancels(client_for, stripe):
    client = client_for(SubscriptionStatus.ACTIVE, "standalone", customer="cus_1")
    response = client.post("/billing/portal", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"].startswith("https://billing.stripe.test/")
    assert stripe.created["customer"] == "cus_1"
    assert stripe.created["return_url"].endswith("/app/settings")


def test_settings_offers_the_portal_only_once_there_is_something_to_manage(client_for, stripe):
    with_subscription = client_for(SubscriptionStatus.ACTIVE, "standalone", customer="cus_1")
    assert "Manage or cancel subscription" in with_subscription.get("/app/settings").text

    on_trial = client_for(SubscriptionStatus.TRIALING)
    page = on_trial.get("/app/settings").text
    assert "Manage or cancel subscription" not in page and "See the plans" in page


def test_the_webhook_applies_the_event_and_only_with_a_signature(client_for, stripe):
    client = client_for(SubscriptionStatus.TRIALING)
    with SessionLocal() as db:
        tenant_id = db.query(Tenant).one().id

    payload = event(
        "checkout.session.completed",
        {
            "customer": "cus_1",
            "subscription": "sub_1",
            "metadata": {"tenant_id": str(tenant_id), "plan": "complete"},
        },
    )
    response = client.post(
        "/billing/webhook", content=json.dumps(payload), headers={"stripe-signature": "t=1,v1=x"}
    )
    assert response.status_code == 200
    with SessionLocal() as db:
        assert db.get(Tenant, tenant_id).subscription_status is SubscriptionStatus.ACTIVE

    def refuse(payload, signature, secret):
        raise ValueError("bad signature")

    stripe.Webhook.construct_event = staticmethod(refuse)
    assert (
        client.post(
            "/billing/webhook", content="{}", headers={"stripe-signature": "nope"}
        ).status_code
        == 400
    )
