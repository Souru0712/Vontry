"""Stripe's events applied to an account: every state in the lifecycle, in the wrong order too."""

import json
import sys
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.access import OrgContext
from app.access.system import integrity
from app.config import get_settings
from app.db import Base, SessionLocal, engine, is_postgres
from app.deletion import run_deletion
from app.entitlements import Access, access, allows, location_allowance
from app.main import app
from app.models import AuditEvent, ExceptionRecord, Location, SubscriptionStatus, Tenant
from app.orchestration.stripe_events import handle_event
from app.orchestration.subscriptions import expire_due_trials, lock_business
from app.plans import plan_by_code, plan_for_price, plan_of
from app.transform.integrity import breaches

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
    """Stands in for the stripe package: records what was asked of it, verifies nothing. It keeps
    the Checkout pages it opened (`pages`) and the subscriptions a test puts at Stripe
    (`subscriptions`), and says what each is now."""

    class StripeError(Exception):
        """stripe.StripeError: what the library raises when Stripe refuses or cannot be reached."""

        def __init__(self, message: str = "", code: str | None = None):
            super().__init__(message)
            self.code = code

    def __init__(self):
        self.api_key = None
        self.created: dict = {}
        self.pages: dict[str, dict] = {}
        self.subscriptions: dict[str, dict] = {}
        self.cancelled: list[str] = []
        outer = self

        def held(kind: dict, key: str) -> dict:
            if key not in kind:
                raise outer.StripeError(f"No such object: {key}", code="resource_missing")
            return kind[key]

        class Session:
            @staticmethod
            def create(**kwargs):
                outer.created = kwargs
                key = f"cs_{len(outer.pages) + 1}"
                url = f"https://checkout.stripe.test/{key}"
                outer.pages[key] = {"id": key, "status": "open", "subscription": None}
                return type("S", (), {"id": key, "url": url})()

            @staticmethod
            def retrieve(key, expand):
                assert expand == ["subscription"]
                page = held(outer.pages, key)
                return page | {"subscription": outer.subscriptions.get(page["subscription"])}

            @staticmethod
            def expire(key):
                if held(outer.pages, key)["status"] != "open":
                    raise outer.StripeError("Only Checkout Sessions with a status of open can be")
                outer.pages[key]["status"] = "expired"

        class Subscription:
            @staticmethod
            def retrieve(key):
                return held(outer.subscriptions, key)

            @staticmethod
            def cancel(key):
                held(outer.subscriptions, key)["status"] = "canceled"
                outer.cancelled.append(key)

        self.Subscription = Subscription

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


def _stripe_says(status: str, minutes: int = 0, kind: str = "updated", **fields) -> dict:
    """Stripe holds the subscription so, and one event of it reaches the signed-up business, named
    as checkout names it."""
    with SessionLocal() as db:
        named = {"tenant_id": str(db.query(Tenant).one().id)}
        payload = subscription(COMPLETE_PRICE, status, metadata=named, **fields)
        sys.modules["stripe"].subscriptions[payload["id"]] = payload
        created = NOW + timedelta(minutes=minutes)
        result = handle_event(db, event(f"customer.subscription.{kind}", payload, created))
        db.commit()
        return result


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


def _standing() -> tuple:
    """What a business may do, and why."""
    with SessionLocal() as db:
        t = db.query(Tenant).one()
        dates = (t.trial_ends_at, t.past_due_since, t.current_period_end, t.subscription_ends_at)
        return t.subscription_status, access(t, NOW), plan_of(t).code, dates


@pytest.mark.parametrize("ended", [("incomplete_expired", "updated"), ("canceled", "deleted")])
@pytest.mark.parametrize("before", ["trialing", "expired", "canceled"])
def test_a_declined_first_payment_changes_nothing(client_for, stripe, before, ended):
    """C-123 (PD-100): access follows a payment, not an attempt. A lapsed business stays read-only
    and a trial keeps its days, while Stripe waits for the payment and once it gives up."""
    client = client_for(SubscriptionStatus.TRIALING, "standalone", customer="cus_1")
    if before == "expired":
        with SessionLocal() as db:
            db.query(Tenant).one().subscription_status = SubscriptionStatus.EXPIRED
            db.commit()
    elif before == "canceled":
        _stripe_says("active", id="sub_0")
        _stripe_says("canceled", minutes=1, kind="deleted", id="sub_0")
    was = _standing()
    assert was[:2] == (
        SubscriptionStatus(before),
        Access.FULL if before == "trialing" else Access.READ_ONLY,
    )

    _stripe_says("incomplete", minutes=2, kind="created", id="sub_1")
    with SessionLocal() as db:
        declined = {"customer": "cus_1", "subscription": "sub_1"}
        failed = event("invoice.payment_failed", declined, NOW + timedelta(minutes=2))
        assert "ignored" in handle_event(db, failed)
        db.commit()
    assert _standing() == was
    _may_subscribe(client, stripe)

    status, kind = ended
    _stripe_says(status, minutes=3, kind=kind, id="sub_1")
    assert _standing() == was
    _may_subscribe(client, stripe)


@pytest.mark.parametrize("before", [None, "canceled"])
def test_a_card_accepted_after_a_decline_starts_the_subscription(client_for, stripe, before):
    client = client_for(SubscriptionStatus.TRIALING)
    if before:
        _stripe_says("active")
        _stripe_says(before)
    _stripe_says("incomplete", minutes=1, kind="created", id="sub_2")
    _may_subscribe(client, stripe)

    _stripe_says("active", minutes=2, id="sub_2")
    assert _standing()[:2] == (SubscriptionStatus.ACTIVE, Access.FULL)
    stripe.created = {}
    _sent_to_the_plan_page(client, stripe)


def test_a_checkout_whose_payment_is_still_on_its_way_waits_for_it(client_for, stripe):
    """A bank debit completes the page days before the money moves: Stripe calls it `unpaid`."""
    client_for(SubscriptionStatus.EXPIRED)
    with SessionLocal() as db:
        bought = checkout_completed(db.query(Tenant).one()) | {"payment_status": "unpaid"}
        handle_event(db, event("checkout.session.completed", bought))
        db.commit()
        assert db.query(Tenant).one().stripe_customer_id == "cus_1"
    assert _standing()[:2] == (SubscriptionStatus.EXPIRED, Access.READ_ONLY)

    _stripe_says("active", minutes=1)
    assert _standing()[:2] == (SubscriptionStatus.ACTIVE, Access.FULL)


def test_a_paid_subscriptions_first_event_arriving_last_does_not_undo_it(client_for, stripe):
    # AC-SAAS-06: out of order.
    """Stripe makes it `incomplete` and pays it in the same second."""
    client_for(SubscriptionStatus.TRIALING)
    _stripe_says("active")
    _stripe_says("incomplete", kind="created")
    assert _standing()[:2] == (SubscriptionStatus.ACTIVE, Access.FULL)


def test_a_subscription_heard_of_only_once_it_is_over_is_not_brought_to_life(client_for, stripe):
    # AC-SAAS-06: out of order.
    client_for(SubscriptionStatus.EXPIRED)
    _stripe_says("canceled", minutes=2, kind="deleted")
    with SessionLocal() as db:
        named = {"tenant_id": str(db.query(Tenant).one().id)}
        late = subscription(COMPLETE_PRICE, "active", metadata=named)
        result = handle_event(db, event("customer.subscription.updated", late, NOW))
        db.commit()
    assert result["ignored"] == "another subscription"
    assert _standing()[:2] == (SubscriptionStatus.EXPIRED, Access.READ_ONLY)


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


# --- a second subscription, when there is one all the same (ADR-0113) ----------------------------


@pytest.fixture
def paying_twice(client_for, stripe):
    """A business whose own subscription is sub_2, with sub_1 live beside it."""
    client = client_for(SubscriptionStatus.TRIALING)
    _stripe_says("active", kind="created", id="sub_2", customer="cus_2")
    _stripe_says("active", minutes=1, kind="created", id="sub_1", customer="cus_1")
    return client


def _business() -> tuple:
    """The subscription and the customer a business follows, and its state."""
    with SessionLocal() as db:
        tenant = db.query(Tenant).one()
        return tenant.stripe_subscription_id, tenant.stripe_customer_id, tenant.subscription_status


def _open_seconds() -> list[ExceptionRecord]:
    with SessionLocal() as db:
        kept = db.query(ExceptionRecord).filter_by(type="second_subscription", status="open")
        return kept.all()


SUB_1 = ("sub_1", "cus_1", SubscriptionStatus.ACTIVE)
SUB_2 = ("sub_2", "cus_2", SubscriptionStatus.ACTIVE)


@pytest.mark.parametrize(
    "status, kind",
    [
        ("canceled", "deleted"),
        ("canceled", "updated"),
        ("paused", "paused"),
        ("past_due", "updated"),
        ("unpaid", "updated"),
        ("incomplete", "created"),
        ("active", "updated"),
        ("active", "resumed"),
    ],
)
def test_another_subscriptions_events_never_change_a_paying_business(paying_twice, status, kind):
    cheaper = {"data": [{"id": "si_1", "quantity": 7, "price": {"id": STANDALONE_PRICE}}]}
    result = _stripe_says(status, minutes=2, kind=kind, id="sub_1", customer="cus_1", items=cheaper)

    assert result["ignored"] == "another subscription"
    assert _business() == SUB_2
    with SessionLocal() as db:
        tenant = db.query(Tenant).one()
        assert plan_of(tenant).code == "complete" and tenant.billed_quantity is None
        assert tenant.past_due_since is None and tenant.subscription_ends_at is None
        assert access(tenant, NOW) is Access.FULL


def test_another_subscriptions_checkout_does_not_take_over_a_live_one(paying_twice):
    """The session names a customer too: the portal must go on opening for the one followed."""
    with SessionLocal() as db:
        tenant = db.query(Tenant).one()
        paid = event("checkout.session.completed", checkout_completed(tenant))
        assert handle_event(db, paid)["ignored"] == "another subscription"
        db.commit()
    assert _business() == SUB_2


def test_a_second_subscription_is_shown_until_it_is_over(paying_twice):
    (shown,) = _open_seconds()
    assert (shown.severity, shown.subject_id) == ("critical", "sub_1")
    assert "sub_1 (active), beside sub_2" in shown.title and "paying twice" in shown.title
    assert "Two subscriptions" in paying_twice.get("/app/exceptions").text
    with SessionLocal() as db:
        (health,) = integrity(db, NOW)
        assert "a second Stripe subscription may be charging it" in breaches(health, NOW)

    _stripe_says("active", minutes=2, id="sub_1")
    assert len(_open_seconds()) == 1, "said once, however many events come"

    _stripe_says("canceled", minutes=3, kind="deleted", id="sub_1")
    assert _open_seconds() == []
    with SessionLocal() as db:
        (health,) = integrity(db, NOW)
        assert breaches(health, NOW) == []


@pytest.mark.parametrize("status", ["incomplete", "incomplete_expired", "canceled"])
def test_a_second_subscription_that_charges_nobody_raises_nothing(client_for, stripe, status):
    client_for(SubscriptionStatus.TRIALING)
    _stripe_says("active", kind="created", id="sub_2", customer="cus_2")
    _stripe_says(status, minutes=1, id="sub_1", customer="cus_1")
    assert _business() == SUB_2 and _open_seconds() == []


@pytest.mark.parametrize("dismissed", [False, True])
@pytest.mark.parametrize("kind", ["deleted", "updated"])
def test_the_one_still_paid_is_followed_when_the_businesss_own_ends(paying_twice, kind, dismissed):
    """Whoever sorts it out may cancel either one: the business that still pays keeps working."""
    if dismissed:
        shown = _open_seconds()[0].id
        paying_twice.post(f"/app/exceptions/{shown}/dismiss", data={"reason": "We know"})
        assert _open_seconds() == []
    result = _stripe_says("canceled", minutes=2, kind=kind, id="sub_2", customer="cus_2")

    assert result["status"] == "active"
    assert _business() == SUB_1
    assert _open_seconds() == []
    with SessionLocal() as db:
        assert access(db.query(Tenant).one(), NOW) is Access.FULL
        followed = db.query(AuditEvent).filter_by(action="billing.subscription_followed").one()
        assert (followed.before, followed.after) == (
            {"subscription": "sub_2"},
            {"subscription": "sub_1"},
        )


def test_the_business_ends_when_its_last_subscription_does(paying_twice):
    _stripe_says("canceled", minutes=2, kind="deleted", id="sub_1", customer="cus_1")
    _stripe_says("canceled", minutes=3, kind="deleted", id="sub_2", customer="cus_2")
    assert _business() == ("sub_2", "cus_2", SubscriptionStatus.CANCELED)


def test_a_new_subscription_after_a_cancelled_one_is_taken(client_for, stripe):
    client_for(SubscriptionStatus.TRIALING)
    _stripe_says("active", id="sub_1", customer="cus_1")
    _stripe_says("canceled", minutes=1, kind="deleted", id="sub_1", customer="cus_1")
    _stripe_says("active", minutes=2, kind="created", id="sub_2", customer="cus_2")
    assert _business() == SUB_2 and _open_seconds() == []


def test_a_new_subscription_is_taken_when_the_old_ones_end_arrives_last(client_for, stripe):
    # AC-SAAS-06: out of order.
    client_for(SubscriptionStatus.TRIALING)
    _stripe_says("active", id="sub_1", customer="cus_1")
    _stripe_says("active", minutes=2, kind="created", id="sub_2", customer="cus_2")
    _stripe_says("canceled", minutes=1, kind="deleted", id="sub_1", customer="cus_1")
    assert _business() == SUB_2 and _open_seconds() == []


def test_a_new_subscription_older_than_the_old_ones_end_is_taken(client_for, stripe):
    # AC-SAAS-06: out of order.
    """Paid before the other was cancelled, heard of afterwards: Stripe says what it is now."""
    client_for(SubscriptionStatus.TRIALING)
    _stripe_says("active", id="sub_1", customer="cus_1")
    _stripe_says("canceled", minutes=2, kind="deleted", id="sub_1", customer="cus_1")
    result = _stripe_says("active", minutes=1, kind="created", id="sub_2", customer="cus_2")
    assert result["status"] == "active" and _business() == SUB_2


def test_a_dead_subscriptions_late_event_brings_nothing_back(client_for, stripe):
    # AC-SAAS-06: out of order.
    """An old event says `active`; Stripe says it is over, and is believed."""
    client_for(SubscriptionStatus.TRIALING)
    _stripe_says("active", id="sub_2", customer="cus_2")
    _stripe_says("canceled", minutes=9, kind="deleted", id="sub_2", customer="cus_2")
    over = subscription(COMPLETE_PRICE, "canceled", id="sub_1", customer="cus_1")
    stripe.subscriptions["sub_1"] = over
    with SessionLocal() as db:
        named = {"tenant_id": str(db.query(Tenant).one().id)}
        late = over | {"status": "active", "metadata": named}
        result = handle_event(db, event("customer.subscription.updated", late, NOW))
        db.commit()
    assert result["ignored"] == "another subscription"
    assert _business() == ("sub_2", "cus_2", SubscriptionStatus.CANCELED)


def test_an_event_stripe_cannot_explain_yet_is_not_lost(paying_twice, stripe):
    """Stripe is away when asked: the webhook fails, nothing is written, and Stripe sends it again."""

    def unreachable(key):
        raise stripe.StripeError("Network error")

    stripe.Subscription.retrieve = staticmethod(unreachable)
    with pytest.raises(stripe.StripeError):
        _stripe_says("canceled", minutes=2, kind="deleted", id="sub_2", customer="cus_2")
    assert _business() == SUB_2


def test_deleting_the_business_stops_both(paying_twice, stripe):
    with SessionLocal() as db:
        tenant = db.query(Tenant).one()
        tenant.deletion_reason, tenant.deletion_due_at = "owner", NOW
        db.commit()
        assert run_deletion(db, OrgContext.system(tenant.id), NOW + timedelta(days=1))
        db.commit()
    assert stripe.cancelled == ["sub_2", "sub_1"]


# --- one Checkout page open at a time (ADR-0113) --------------------------------------------------


def _statuses(stripe: FakeStripe) -> list[str]:
    return [page["status"] for page in stripe.pages.values()]


def test_opening_a_second_checkout_closes_the_first(client_for, stripe):
    client = client_for(SubscriptionStatus.TRIALING)
    assert _choose(client).headers["location"].endswith("/cs_1")
    assert _choose(client).headers["location"].endswith("/cs_2")
    assert _choose(client).headers["location"].endswith("/cs_3")
    assert _statuses(stripe) == ["expired", "expired", "open"], "only one can be paid"


@pytest.mark.parametrize("status", ["active", "trialing", "incomplete"])
def test_paid_but_not_yet_heard_of_is_not_sold_again(client_for, stripe, status):
    """The first page was completed and Stripe's webhook has not come (or the payment is still going
    through): the second try buys nothing."""
    client = client_for(SubscriptionStatus.TRIALING)
    _choose(client)
    stripe.pages["cs_1"] |= {"status": "complete", "subscription": "sub_1"}
    stripe.subscriptions["sub_1"] = subscription(COMPLETE_PRICE, status)

    response = _choose(client)
    assert (response.status_code, response.headers["location"]) == (303, "/billing/success")
    assert len(stripe.pages) == 1


def test_a_page_paid_long_ago_does_not_stop_resubscribing(client_for, stripe):
    # SAAS-B-08.
    client = client_for(SubscriptionStatus.TRIALING)
    _choose(client)
    stripe.pages["cs_1"] |= {"status": "complete", "subscription": "sub_1"}
    _stripe_says("active")
    _stripe_says("canceled", minutes=1, kind="deleted")
    assert _choose(client).headers["location"].endswith("/cs_2")


def test_a_page_stripe_no_longer_has_is_not_in_the_way(client_for, stripe):
    client = client_for(SubscriptionStatus.TRIALING)
    _choose(client)
    stripe.pages.clear()
    assert _choose(client).headers["location"].startswith("https://checkout.stripe.test/")


def test_no_second_page_opens_while_the_first_may_still_be_paid(client_for, stripe):
    """Paid between the look and the closing, or Stripe out of reach: try again, sell nothing."""
    client = client_for(SubscriptionStatus.TRIALING)
    _choose(client)

    def refused(key):
        raise stripe.StripeError("This Session cannot be expired")

    stripe.checkout.Session.expire = staticmethod(refused)
    response = _choose(client)
    assert response.status_code == 503 and "Try again in a minute" in response.text
    assert _statuses(stripe) == ["open"]


@pytest.mark.skipif(
    not is_postgres(), reason="two sessions locking rows at once is a Postgres property (ADR-0018)"
)
def test_checkouts_wait_for_each_other_and_stock_and_sales_wait_for_neither(db, tenant):
    lock_business(db, tenant)
    with SessionLocal() as other:
        other.execute(text("SET LOCAL lock_timeout = '500ms'"))
        other.add(Location(tenant_id=tenant.id, name="Pier", timezone="UTC"))
        other.commit()  # a row that names the business goes in meanwhile

        other.execute(text("SET LOCAL lock_timeout = '500ms'"))
        with pytest.raises(OperationalError):
            lock_business(other, other.get(Tenant, tenant.id))
        other.rollback()

        seen = other.get(Tenant, tenant.id)
        tenant.stripe_checkout_session_id = "cs_1"
        db.commit()
        lock_business(other, seen)
        assert seen.stripe_checkout_session_id == "cs_1", "read again once it has the row"
        other.rollback()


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
