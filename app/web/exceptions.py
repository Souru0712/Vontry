"""The exceptions screen (T1.19; REC-FR-11..16, WF-27): what needs a person, and acting on it."""

from __future__ import annotations

from collections.abc import Iterable

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.access import OrgContext
from app.db import get_db
from app.exceptions import ExceptionView, NotFound, acknowledge, dismiss, listing
from app.models import Tenant
from app.orchestration.views import tenant_currency
from app.security import require_permission, require_tenant, require_writable
from app.throttle import client_ip
from app.transform.exceptions import ExceptionRuleError
from app.web.flash import flash, pop_flash
from app.web.templating import templates

router = APIRouter()

# The kinds fixed on a page other than their own record's: that page, and the permission it asks
# for. Fixing clears the condition; the next evaluation resolves it.
FIX_PAGES = {
    "out_of_stock": ("/app/receiving", "receiving.record"),
    "low_stock": ("/app/reorder", "reorder.view"),
    "stale_count": ("/app", "inventory.view"),
    "negative_balance": ("/app", "inventory.view"),
    "batch_shortfall": ("/app", "inventory.view"),
    "waste_risk": ("/app/expiring", "inventory.view"),
    "batch_expired_unresolved": ("/app/expiring", "inventory.view"),
    "sync_failure": ("/app/connection", "pos.manage"),
    "pos_reconciliation_mismatch": ("/app/connection/history", "pos.manage"),
}


def fix_links(org: OrgContext, views: Iterable[ExceptionView]) -> dict[int, str]:
    """Where each exception is fixed (REC-FR-15), by its id: its kind's page, else its own record.
    Only pages org's role can open; an exception with none is left out, and shows no link."""
    links = {}
    for view in views:
        path, permission = FIX_PAGES.get(view.type, (None, ""))
        link = path if path and org.can(permission) else view.link
        if link:
            links[view.id] = link
    return links


@router.get("/app/exceptions", response_class=HTMLResponse)
def exceptions_page(
    request: Request,
    status: str = "open",
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_tenant),
    org: OrgContext = Depends(require_permission("exception.view")),
):
    closed = status == "closed"
    rows = listing(db, org, closed=closed)
    return templates.TemplateResponse(
        request,
        "app/exceptions.html",
        {
            "title": "Exceptions",
            "tenant": tenant,
            "rows": rows,
            "closed": closed,
            "fix_links": fix_links(org, rows),
            "currency": tenant_currency(db, org),
            "message": pop_flash(request),
        },
    )


def _act(request: Request, done: str, action) -> RedirectResponse:
    try:
        action()
    except NotFound as exc:
        raise HTTPException(status_code=404, detail="exception not found") from exc
    except ExceptionRuleError as exc:
        flash(request, str(exc), "error")
        return RedirectResponse("/app/exceptions", status_code=303)
    flash(request, done)
    return RedirectResponse("/app/exceptions", status_code=303)


@router.post("/app/exceptions/{exception_id}/acknowledge")
def acknowledge_exception(
    exception_id: int,
    request: Request,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_writable),
    org: OrgContext = Depends(require_permission("exception.resolve")),
):
    """Say someone is on it. It stays on the list until fixed or dismissed."""

    def act() -> None:
        acknowledge(db, org, exception_id, ip=client_ip(request))
        db.commit()

    return _act(request, "Acknowledged. It stays here until it is fixed or dismissed.", act)


@router.post("/app/exceptions/{exception_id}/dismiss")
def dismiss_exception(
    exception_id: int,
    request: Request,
    reason: str = Form(""),
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_writable),
    org: OrgContext = Depends(require_permission("exception.resolve")),
):
    """Close it without a fix, saying why (AC-REC-08). No quantity changes."""

    def act() -> None:
        dismiss(db, org, exception_id, reason, ip=client_ip(request))
        db.commit()

    return _act(request, "Dismissed.", act)
