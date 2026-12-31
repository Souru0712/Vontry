"""Public pages: the part that has to sell before anything else matters.

The plans, their names, how each is billed and its price come from the plan catalogue (T4.02,
ADR-0090), never from here: a plan's price is the provider's, copied when it is set (E-01). What
this module adds is copy, chosen by what a plan's entitlements allow, so a new plan in the
catalogue shows without a code change (E-03).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.entitlements import has_live_subscription
from app.exports import KEEP as EXPORT_KEPT
from app.models import BillingPlan, Tenant, User
from app.plans import public_plans, sellable
from app.security import current_user, require_org, require_tenant
from app.support import LONGEST, SHORTEST
from app.transform.photos import KEEP_AFTER_RECEIVED, KEEP_UNRECEIVED
from app.transform.retention import POS_COPIES_KEPT
from app.web.templating import money, templates

router = APIRouter()

# The complete core, on every plan (PRICING_AND_PACKAGING §4, E-05).
CORE = (
    "Stock in counts, weights and volumes, per location",
    "Recipes and their costs, with every version kept",
    "Deliveries received, invoices read from a photo",
    "Counts, waste, batches and expiry dates",
    "Reorder suggestions and the core reports",
    "Staff roles, an audit trail, and your data exported any time",
)
# What each sales mode adds (PRICING_AND_PACKAGING §3).
BY_MODE = {
    "connected": (
        "Square sales take their ingredients out of stock on their own",
        "Refunds and voids handled; sales checked against Square daily",
        "Connection health on the dashboard",
    ),
    "standalone": (
        "Daily sales entered by hand or imported from a file",
        "Missing days flagged; usage worked out between counts",
    ),
}
# Whom each sales mode suits, so a visitor can tell the plans apart (MKT-05).
SUITS = {
    "connected": "For a business that sells through Square.",
    "standalone": "For a business with another POS, or with none.",
}
INTERVALS = {"month": "month", "year": "year", "week": "week", "day": "day"}


@dataclass(frozen=True)
class PlanCard:
    code: str
    name: str
    price: str | None  # None until the plan names a provider price
    per: str
    suits: str
    reach: str
    features: tuple[str, ...]


def card(plan: BillingPlan) -> PlanCard:
    granted = plan.entitlement
    modes = set(granted.allowed_modes or ())
    shown = "connected" if "connected" in modes else "standalone"
    interval = INTERVALS.get(plan.display_interval or "month", plan.display_interval or "month")
    per_location = plan.billing_basis == "per_location"
    limit = granted.max_locations
    return PlanCard(
        code=plan.code,
        name=plan.name,
        price=(
            money(plan.display_amount_cents, plan.display_currency or "USD")
            if plan.display_amount_cents is not None
            else None
        ),
        per=f"per location a {interval}" if per_location else f"a {interval}",
        suits=SUITS[shown],
        reach=(
            "As many locations as you connect"
            if limit is None
            else f"{limit} location{'' if limit == 1 else 's'}"
        ),
        features=BY_MODE[shown],
    )


@router.get("/", response_class=HTMLResponse)
def landing(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request,
        "marketing/landing.html",
        {
            "plans": [card(plan) for plan in public_plans(db)],
            "title": "Vontry",
            "trial_days": get_settings().trial_days,
        },
    )


def business_to_subscribe(request: Request, db: Session, user: User | None) -> Tenant | None:
    """The business whose plan the visitor may choose, when they are a signed-in member who may.
    They pay from here: the app's subscription and settings pages send them to this page (found
    in the T4.04 run)."""
    if user is None:
        return None
    try:
        org = require_org(request, user, db)
        return require_tenant(org, db) if org.can("subscription.manage") else None
    except HTTPException:
        return None  # signed in, but no business to subscribe


@router.get("/pricing", response_class=HTMLResponse)
def pricing(
    request: Request, db: Session = Depends(get_db), user: User | None = Depends(current_user)
):
    business = business_to_subscribe(request, db, user)
    subscribed = business is not None and has_live_subscription(business)
    settings = get_settings()
    return templates.TemplateResponse(
        request,
        "marketing/pricing.html",
        {
            "plans": [card(plan) for plan in public_plans(db)],
            "core": CORE,
            "title": "Pricing",
            "trial_days": settings.trial_days,
            "retention_days": settings.retention_days,
            "can_choose": business is not None and not subscribed,
            # One subscription a business: its plan and card change from the plan page.
            "subscribed": subscribed,
        },
    )


# What the booking email asks for, so the first conversation starts from an answer (C-127).
BOOKING_ASKS = (
    "Business name:",
    "How many locations:",
    "How we take sales today (Square, another POS, or none):",
    "What goes wrong with our stock now:",
    "Times that suit us:",
)


def booking_email(plan: BillingPlan | None) -> str:
    """A mailto link that opens the visitor's own email, begun for them. The site itself takes
    nothing: a form or a booking service would be new personal data or a new sub-processor."""
    subject = f"A consultation about {plan.name}" if plan else "A consultation"
    body = "\r\n\r\n".join(BOOKING_ASKS)
    return f"mailto:{get_settings().support_email}?subject={quote(subject)}&body={quote(body)}"


@router.get("/consultation", response_class=HTMLResponse)
def consultation(request: Request, plan: str = "", db: Session = Depends(get_db)):
    """How a business starts (C-127); the plan is the one whose button brought the visitor."""
    asked = sellable(db, plan)
    return templates.TemplateResponse(
        request,
        "marketing/consultation.html",
        {
            "title": "Book a consultation",
            "plan": asked,
            "booking_email": booking_email(asked),
            "trial_days": get_settings().trial_days,
        },
    )


@dataclass(frozen=True)
class LegalTerms:
    company: str
    entity: str
    notice_address: str  # the registered agent's business address service: mailed notices
    governing_law: str
    venue: str
    liability_months: int
    liability_floor_usd: int
    updated: str
    # Periods the contract promises; nothing in the code acts on them, so they live here rather
    # than in settings. Periods the code does act on come from settings and the services.
    price_notice_days: int
    terms_notice_days: int
    feature_notice_days: int
    subprocessor_notice_days: int
    breach_notice_hours: int
    backup_days: int
    charge_query_days: int
    cure_days: int
    termination_notice_days: int
    dispute_talk_days: int
    claim_limit_years: int
    request_response_days: int
    min_member_age: int
    provider_log_days: int
    # C-82: what Vontry copied from Square is deleted this long after a disconnect. Not built yet:
    # the deletion job takes it from here when it is.
    square_delete_days: int
    support_email_months: int


# How long support access may last (ADR-0094), as the pages promise it.
SUPPORT_MINUTES = (SHORTEST // timedelta(minutes=1), LONGEST // timedelta(minutes=1))

# The business terms the owner set for the drafts (C-68, 2026-12-02) and the periods of the counsel
# draft of 2026-12-08 (C-84). Each notice and deadline they create is in RUNBOOKS §7. The wording is
# published without an attorney's review (C-86).
LEGAL = LegalTerms(
    company="Synchro Labs LLC",
    entity="a New York limited liability company",
    notice_address="418 Broadway, Ste R, Albany, NY 12207",
    governing_law="New York",
    venue="New York County, New York",
    liability_months=12,
    liability_floor_usd=100,
    updated="10 December 2026",
    price_notice_days=30,
    terms_notice_days=30,
    feature_notice_days=30,
    subprocessor_notice_days=15,
    breach_notice_hours=72,
    backup_days=7,
    charge_query_days=60,
    cure_days=15,
    termination_notice_days=30,
    dispute_talk_days=30,
    claim_limit_years=1,
    request_response_days=45,
    min_member_age=13,
    provider_log_days=90,
    square_delete_days=POS_COPIES_KEPT // timedelta(days=1),
    support_email_months=24,
)


@router.get("/terms", response_class=HTMLResponse)
def terms(request: Request):
    settings = get_settings()
    return templates.TemplateResponse(
        request,
        "marketing/terms.html",
        {
            "title": "Terms of Service",
            "trial_days": settings.trial_days,
            "grace_days": settings.grace_days,
            "retention_days": settings.retention_days,
            "window_days": settings.deletion_window_days,
            "export_days": EXPORT_KEPT.days,
            "support_minutes": SUPPORT_MINUTES,
            "legal": LEGAL,
        },
    )


@router.get("/privacy", response_class=HTMLResponse)
def privacy(request: Request):
    settings = get_settings()
    return templates.TemplateResponse(
        request,
        "marketing/privacy.html",
        {
            "title": "Privacy Policy",
            "legal": LEGAL,
            "window_days": settings.deletion_window_days,
            "retention_days": settings.retention_days,
            # C-48 and PD-63, as the photo sweep applies them.
            "photo_days": KEEP_AFTER_RECEIVED.days,
            "unreceived_photo_days": KEEP_UNRECEIVED.days,
            "support_minutes": SUPPORT_MINUTES,
        },
    )


@dataclass(frozen=True)
class Subprocessor:
    name: str
    purpose: str
    data: str
    location: str
    when: str


# Every outside service that handles a customer's data (SAAS-D-06, T4.12). A new integration adds
# its row here; tests/test_legal_pages.py holds the list to the services the code calls.
SUBPROCESSORS = (
    Subprocessor(
        "Render",
        "Hosting: the application, its database and its backups",
        "Everything stored in Vontry",
        "United States (Virginia)",
        "Always",
    ),
    Subprocessor(
        "Resend",
        "Sending email: confirmations, invitations, sign-in help, alerts and reports",
        "The recipient's email address and the message",
        "United States",
        "Always",
    ),
    Subprocessor(
        "Sentry",
        "Error reports, so we can fix what breaks",
        "Technical details of the error, with personal data removed",
        "United States",
        "Always",
    ),
    Subprocessor(
        "Stripe",
        "Subscriptions and card payments",
        "The billing email and the payment details entered at checkout; card numbers are held "
        "by Stripe, never by Vontry",
        "United States",
        "When the business subscribes",
    ),
    Subprocessor(
        "Anthropic",
        "Reading the invoice and packaging photos you upload",
        "The photo and what is read from it; kept by Anthropic for a limited time and not used to "
        "train models",
        "United States",
        "Only when a photo is uploaded to be read",
    ),
    # Not a sub-processor (the business's own provider, read at its direction); listed so the
    # business sees where its data comes from.
    Subprocessor(
        "Square (your point-of-sale provider, if you connect it)",
        "Your point-of-sale system: Vontry reads its locations, catalog and orders",
        "What your Square account holds about those",
        "United States",
        "Only if you connect Square",
    ),
    Subprocessor(
        "Cloudflare",
        "Our domain's DNS, and forwarding email sent to our support address",
        "The messages you send to support",
        "Global network",
        "When you email support",
    ),
    # Called by no code: it holds what Cloudflare forwards to the support address.
    Subprocessor(
        "Google",
        "Our support mailbox (Gmail): receives and stores email sent to our support address",
        "The messages you send to support and your email address",
        "United States and other countries where Google keeps data",
        "When you email support",
    ),
)


@router.get("/subprocessors", response_class=HTMLResponse)
def subprocessors(request: Request):
    return templates.TemplateResponse(
        request,
        "marketing/subprocessors.html",
        {"title": "Sub-processors", "subprocessors": SUBPROCESSORS, "legal": LEGAL},
    )


@router.get("/support", response_class=HTMLResponse)
def support(request: Request):
    return templates.TemplateResponse(request, "marketing/support.html", {"title": "Support"})
