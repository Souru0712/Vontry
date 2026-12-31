"""The founder console (T4.07, ADR-0094; ADM-FR-16, SAAS-S-03, SEC-19).

Not a product route: it reaches across businesses, so it answers 404 to anyone who is not a
founder, asks a founder for a fresh two-step code before showing anything, and writes every action
on a business into that business's own audit history (`app/support.py`).
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.access import OrgContext, select_scoped
from app.access.system import find_tenants, integrity, last_beat, tenant_by_id
from app.db import get_db
from app.entitlements import entitlements, state
from app.models import ExceptionRecord, Job, Location, SupportSession, SyncRun, User, UserSession
from app.plans import public_plans
from app.security import require_user
from app.signup_links import LIFETIME, LinkRefused, make_link, open_links, spend
from app.support import (
    SupportRefused,
    console_open,
    end_support,
    is_founder,
    open_console,
    retry_job,
    start_support,
)
from app.throttle import MFA_ACCOUNT, clear, client_ip, hit, locked_for
from app.transform.integrity import SCHEDULER, breaches, heartbeat_breach
from app.web.templating import templates

router = APIRouter()
PAGE = "/founder"


def require_founder(user: User = Depends(require_user)) -> User:
    """A founder, or a page that does not exist."""
    if not is_founder(user):
        raise HTTPException(status_code=404, detail="Not Found")
    return user


def require_console(request: Request, founder: User = Depends(require_founder)) -> User:
    """A founder whose console is open on this session; otherwise the code page."""
    if not console_open(request.state.auth_session):
        raise HTTPException(status_code=303, headers={"Location": PAGE + "/verify"})
    return founder


def _auth(request: Request) -> UserSession:
    return request.state.auth_session


@router.get(PAGE + "/verify", response_class=HTMLResponse)
def verify_page(request: Request, founder: User = Depends(require_founder)):
    return templates.TemplateResponse(request, "founder/verify.html", {"title": "Founder console"})


@router.post(PAGE + "/verify")
def verify(
    request: Request,
    code: str = Form(""),
    db: Session = Depends(get_db),
    founder: User = Depends(require_founder),
):
    subject = f"founder:{founder.id}"
    if locked_for(db, MFA_ACCOUNT, subject):
        error = "Too many attempts. Wait a few minutes and try again."
    elif open_console(db, _auth(request), founder, code):
        clear(db, MFA_ACCOUNT, subject)
        db.commit()
        return RedirectResponse(PAGE, status_code=303)
    else:
        hit(db, MFA_ACCOUNT, subject)
        error = "That code is not right."
    db.commit()
    return templates.TemplateResponse(
        request,
        "founder/verify.html",
        {"title": "Founder console", "error": error},
        status_code=400,
    )


@router.get(PAGE, response_class=HTMLResponse)
def console(
    request: Request,
    q: str = "",
    db: Session = Depends(get_db),
    founder: User = Depends(require_console),
):
    return templates.TemplateResponse(
        request,
        "founder/console.html",
        {"title": "Founder console", "q": q, "found": find_tenants(db, q) if q.strip() else []},
    )


@router.get(PAGE + "/health", response_class=HTMLResponse)
def health_page(
    request: Request,
    db: Session = Depends(get_db),
    founder: User = Depends(require_console),
):
    """Every live business's integrity figures, the ones crossing a threshold first (OBS-05/06)."""
    now = datetime.now(UTC)
    rows = [(health, breaches(health, now)) for health in integrity(db, now)]
    rows.sort(key=lambda row: (not row[1], row[0].tenant_id))
    return templates.TemplateResponse(
        request,
        "founder/health.html",
        {
            "title": "Founder console: health",
            "rows": rows,
            "scheduler": heartbeat_breach(last_beat(db, SCHEDULER), now),
            "now": now,
        },
    )


def _links_page(request: Request, db: Session, status_code: int = 200, **shown: object):
    """The form and the links that still work; `made` and `address` right after making one."""
    return templates.TemplateResponse(
        request,
        "founder/signup_links.html",
        {
            "title": "Founder console: sign-up links",
            "plans": public_plans(db),
            "links": open_links(db),
            "days": LIFETIME.days,
            **shown,
        },
        status_code=status_code,
    )


@router.get(PAGE + "/signup-links", response_class=HTMLResponse)
def signup_links_page(
    request: Request, db: Session = Depends(get_db), founder: User = Depends(require_console)
):
    return _links_page(request, db)


@router.post(PAGE + "/signup-links")
def make_signup_link(
    request: Request,
    email: str = Form(""),
    plan: str = Form(""),
    db: Session = Depends(get_db),
    founder: User = Depends(require_console),
):
    """Answered with the page itself, not a redirect: the address is shown once and never kept."""
    try:
        made, address = make_link(db, email, plan, by_user_id=founder.id)
    except LinkRefused as exc:
        return _links_page(request, db, 400, error=str(exc), email=email, chosen=plan)
    db.commit()
    return _links_page(request, db, made=made, address=address)


@router.post(PAGE + "/signup-links/{link_id}/withdraw")
def withdraw_signup_link(
    link_id: int, db: Session = Depends(get_db), founder: User = Depends(require_console)
):
    """Gone already (used, expired, withdrawn twice) is what was asked for, so never an error."""
    spend(db, link_id)
    db.commit()
    return RedirectResponse(PAGE + "/signup-links", status_code=303)


@router.get(PAGE + "/tenants/{tenant_id}", response_class=HTMLResponse)
def tenant_page(
    request: Request,
    tenant_id: int,
    db: Session = Depends(get_db),
    founder: User = Depends(require_console),
):
    tenant = tenant_by_id(db, tenant_id)
    if tenant is None:
        raise HTTPException(status_code=404, detail="Not Found")
    org = OrgContext.system(tenant.id)
    jobs = list(db.scalars(select_scoped(org, Job).order_by(Job.id.desc()).limit(20)))
    return templates.TemplateResponse(
        request,
        "founder/tenant.html",
        {
            "title": f"Founder console: {tenant.name}",
            "tenant": tenant,
            "account": state(tenant),
            "granted": entitlements(tenant),
            "locations": list(db.scalars(select_scoped(org, Location).order_by(Location.id))),
            "jobs": jobs,
            "syncs": list(
                db.scalars(select_scoped(org, SyncRun).order_by(SyncRun.id.desc()).limit(10))
            ),
            "problems": list(
                db.scalars(
                    select_scoped(org, ExceptionRecord).where(
                        ExceptionRecord.status == "open",
                        ExceptionRecord.type.in_(("sync_failure", "job_failed")),
                    )
                )
            ),
            "visits": list(
                db.scalars(
                    select_scoped(org, SupportSession).order_by(SupportSession.id.desc()).limit(10)
                )
            ),
            "now": datetime.now(UTC),
        },
    )


@router.post(PAGE + "/tenants/{tenant_id}/jobs/{job_id}/retry")
def retry(
    request: Request,
    tenant_id: int,
    job_id: int,
    db: Session = Depends(get_db),
    founder: User = Depends(require_console),
):
    if not retry_job(db, founder, tenant_id, job_id, ip=client_ip(request)):
        raise HTTPException(status_code=404, detail="no failed job like that")
    db.commit()
    return RedirectResponse(f"{PAGE}/tenants/{tenant_id}", status_code=303)


@router.post(PAGE + "/tenants/{tenant_id}/support")
def enter(
    request: Request,
    tenant_id: int,
    reason: str = Form(""),
    minutes: int = Form(30),
    db: Session = Depends(get_db),
    founder: User = Depends(require_console),
):
    try:
        start_support(
            db, _auth(request), founder, tenant_id, reason, minutes, ip=client_ip(request)
        )
    except SupportRefused as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    db.commit()
    return RedirectResponse("/app", status_code=303)


@router.post(PAGE + "/support/end")
def leave(
    request: Request,
    db: Session = Depends(get_db),
    founder: User = Depends(require_founder),
):
    end_support(db, _auth(request), founder, ip=client_ip(request))
    db.commit()
    return RedirectResponse(PAGE, status_code=303)
