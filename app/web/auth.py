"""Signup, login, logout, and switching between the businesses a person belongs to."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.access import OrgContext
from app.access.system import memberships_of, user_by_email
from app.audit import record_audit
from app.db import get_db
from app.entitlements import start_trial, trial_days
from app.mfa import start_challenge
from app.models import BillingPlan, Membership, Tenant, User
from app.plans import DEFAULT_PLAN, plan_by_code, sellable
from app.security import (
    MIN_PASSWORD_LENGTH,
    choose_membership,
    email_taken,
    hash_password,
    landing,
    login_user,
    logout_user,
    require_user,
    revoke_sessions,
    verify_password,
)
from app.throttle import LOGIN_ACCOUNT, LOGIN_IP, clear, client_ip, hit, locked_for, retry_after
from app.web.accounts import send_link
from app.web.marketing import LEGAL
from app.web.templating import templates

router = APIRouter()

TOO_MANY = "Too many attempts. Wait a few minutes and try again, or reset your password."
UNAGREED = "Tick the box to agree to the Terms of Service before creating the workspace."


def _signup_page(request: Request, plan: BillingPlan | None, status_code: int = 200, **typed: str):
    """The form; after a refusal, `error` says why, `wrong` names the field and the rest is kept."""
    return templates.TemplateResponse(
        request,
        "auth/signup.html",
        {
            "title": "Start free",
            "plan": plan,
            "trial_days": trial_days(),
            "min_password": MIN_PASSWORD_LENGTH,
            **typed,
        },
        status_code=status_code,
    )


@router.get("/signup", response_class=HTMLResponse)
def signup_form(request: Request, plan: str = "", db: Session = Depends(get_db)):
    return _signup_page(request, sellable(db, plan))


@router.post("/signup")
def signup(
    request: Request,
    business_name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    plan: str = Form(""),
    accept_terms: str = Form(""),
    db: Session = Depends(get_db),
):
    email = email.strip().lower()
    chosen = sellable(db, plan)
    wrong = problem = ""
    if accept_terms != "on":  # C-85; the form's `required` alone is not relied on
        wrong, problem = "accept_terms", UNAGREED
    elif len(password) < MIN_PASSWORD_LENGTH:
        wrong = "password"
        problem = f"Use at least {MIN_PASSWORD_LENGTH} characters for your password."
    elif email_taken(db, email):
        wrong, problem = "email", "That email already has an account. Log in instead."
    if problem:
        return _signup_page(
            request,
            chosen,
            400,
            error=problem,
            wrong=wrong,
            business_name=business_name,
            email=email,
            agreed=accept_terms,
        )

    # The trial is of the plan they picked, or the default plan (PD-56).
    tenant = start_trial(
        Tenant(
            name=business_name.strip() or "My business",
            billing_plan=chosen or plan_by_code(db, DEFAULT_PLAN),
        )
    )
    db.add(tenant)
    db.flush()
    user = User(email=email, password_hash=hash_password(password))
    db.add(user)
    db.flush()
    # Whoever creates a business owns it (WF-01).
    db.add(Membership(tenant_id=tenant.id, user_id=user.id, role="owner"))
    # The proof of agreement (C-85): who accepted which Terms, when, and from where.
    record_audit(
        db,
        OrgContext(tenant_id=tenant.id, user_id=user.id),
        "legal.terms_accepted",
        f"Accepted the Terms of Service of {LEGAL.updated} and confirmed authority to bind "
        f"{tenant.name}",
        subject_type="tenant",
        subject_id=tenant.id,
        ip=client_ip(request),
    )
    login_user(request, db, user)
    db.flush()
    send_link(db, user, "verify_email")
    db.commit()
    # Someone who picked a plan on the way in may pay for it now or start the trial without a card;
    # everyone else starts their trial in the app. The account exists either way, so nothing is
    # orphaned in Stripe and nobody types their details twice.
    if chosen is not None:
        return templates.TemplateResponse(
            request, "auth/to_checkout.html", {"title": "One more step", "plan": chosen}
        )
    return RedirectResponse("/app", status_code=303)


@router.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return templates.TemplateResponse(request, "auth/login.html", {"title": "Log in"})


@router.post("/login")
def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    ip = client_ip(request)
    waits = [locked_for(db, LOGIN_ACCOUNT, email), locked_for(db, LOGIN_IP, ip)]
    wait = max((w for w in waits if w is not None), default=None)
    if wait is not None:
        # The same answer whether or not the account exists, so it reveals nothing (SAAS-A-03).
        return templates.TemplateResponse(
            request,
            "auth/login.html",
            {"title": "Log in", "error": TOO_MANY, "email": email},
            status_code=429,
            headers=retry_after(wait),
        )
    user = user_by_email(db, email)
    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        hit(db, LOGIN_ACCOUNT, email)
        hit(db, LOGIN_IP, ip)
        db.commit()
        return templates.TemplateResponse(
            request,
            "auth/login.html",
            {"title": "Log in", "error": "Email or password is not right.", "email": email},
            status_code=401,
        )
    if user.mfa_enabled_at is not None:
        # Half signed in: whatever this browser held before ends, and a code finishes it
        # (SAAS-A-07). The account's count clears only then.
        logout_user(request, db)
        start_challenge(request, user)
        db.commit()
        return RedirectResponse("/login/code", status_code=303)
    # The account's count starts again; the address's does not, or one good login from an
    # attacker's own account would wipe the guesses made at everyone else's.
    clear(db, LOGIN_ACCOUNT, email)
    login_user(request, db, user)
    db.commit()
    return RedirectResponse(landing(db, user), status_code=303)


@router.post("/logout")
def logout(request: Request, db: Session = Depends(get_db)):
    """A POST, so a link or an image on another page cannot sign anyone out (S4)."""
    logout_user(request, db)
    db.commit()
    return RedirectResponse("/", status_code=303)


@router.post("/app/sessions/end-all")
def log_out_everywhere(
    request: Request, db: Session = Depends(get_db), user: User = Depends(require_user)
):
    """End every session this person has, on every device, this one included (SAAS-A-04)."""
    revoke_sessions(db, user.id)
    request.session.clear()
    db.commit()
    return RedirectResponse("/login", status_code=303)


@router.post("/app/organizations/switch")
def switch_business(
    request: Request,
    membership_id: int = Form(...),
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    """Act for another business this person belongs to (SAAS-A-09); every page follows."""
    if not any(membership.id == membership_id for membership, _ in memberships_of(db, user.id)):
        raise HTTPException(status_code=404, detail="business not found")
    choose_membership(request, db, membership_id)
    return RedirectResponse("/app", status_code=303)
