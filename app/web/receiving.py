"""Receiving: photograph the invoice, confirm the matches, stock goes up."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import PurePosixPath

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from sqlalchemy.orm import Session
from starlette.datastructures import FormData

from app.access import OrgContext, get_scoped, select_scoped
from app.access.permissions import VIEW_COSTS
from app.billing import invoices_read_today
from app.catalog import active_stock
from app.costing import cost_changes_from
from app.db import get_db
from app.entitlements import usage_limit
from app.extract.invoice import SUPPORTED_MEDIA
from app.jobs import enqueue
from app.models import Document, DocumentLine, DocumentStatus, ItemLocation, Location, Tenant, User
from app.orchestration.extraction_quality import correction_stats
from app.orchestration.receiving import (
    ADD_ITEMS,
    AlreadyApplied,
    LineDecision,
    LineProblems,
    NewLineItem,
    UploadRejected,
    add_page,
    apply_document,
    parsed_line,
    record_correction,
    save_upload,
)
from app.orchestration.views import tenant_currency
from app.security import (
    require_permission,
    require_tenant,
    require_user,
    require_verified,
    require_writable,
)
from app.storage import StorageError, get_storage
from app.throttle import client_ip, upload_wait, wait_words
from app.transform.receiving import propose_item
from app.units import UNITS, UNITS_BY_DIMENSION, UnitError, from_base, to_base
from app.web.inputs import posted_form, upload_bytes
from app.web.templating import templates

log = logging.getLogger(__name__)
router = APIRouter()


def _owned(db: Session, org: OrgContext, document_id: int) -> Document:
    document = get_scoped(db, org, Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="document not found")
    return document


def _field(form: FormData, name: str) -> str:
    """A text field's value; a file posted under a text field's name counts as empty."""
    value = form.get(name)
    return value if isinstance(value, str) else ""


def _cents(raw: object) -> int | None:
    """A price typed as 12.50 or 12,50; blank means the reviewer left the reader's figure alone."""
    text = str(raw or "").strip().replace(",", ".").lstrip("$")
    if not text:
        return None
    try:
        return int((Decimal(text) * 100).to_integral_value())
    except (InvalidOperation, ValueError):
        return None


@router.get("/app/receiving", response_class=HTMLResponse)
def receiving_index(
    request: Request,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_tenant),
    org: OrgContext = Depends(require_permission("receiving.record")),
):
    documents = list(
        db.scalars(select_scoped(org, Document).order_by(Document.uploaded_at.desc()).limit(50))
    )
    locations = list(db.scalars(select_scoped(org, Location).where(Location.is_active.is_(True))))
    return templates.TemplateResponse(
        request,
        "app/receiving.html",
        {
            "title": "Receiving",
            "tenant": tenant,
            "documents": documents,
            "locations": locations,
            "quality": correction_stats(db, org),
        },
    )


def read_later(db: Session, org: OrgContext, document: Document) -> bool:
    """Queue the photo to be read; asking again while it waits queues it once. Beyond the
    business's daily reading cap it is left for entry by hand (RCV-FR-14, S9)."""
    read_today = invoices_read_today(db, org)
    tenant = get_scoped(db, org, Tenant, org.tenant_id)
    if tenant is None:
        raise ValueError(f"tenant {org.tenant_id} not found")
    # A usage limit with a real cost is the plan's (E-09), not a setting.
    cap = usage_limit(tenant, "invoice_extractions_per_day")
    if cap is not None and read_today >= cap:
        document.status = DocumentStatus.NEEDS_REVIEW
        document.error = (
            "Today's limit for reading invoices is reached. Receive this delivery by hand "
            "under Deliveries, or read it again tomorrow."
        )
        return False
    enqueue(
        db,
        org,
        "extract_document",
        {"document_id": document.id},
        dedupe_key=f"document:{document.id}",
    )
    return True


@router.post("/app/receiving")
def upload_invoice(
    request: Request,
    location_id: int = Form(...),
    kind: str = Form("invoice"),
    photo: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_writable),
    user: User = Depends(require_user),
    org: OrgContext = Depends(require_permission("receiving.record")),
    _verified: User = Depends(require_verified),
):
    """The photos of one invoice, in order: the first is the document, the rest its pages."""
    location = get_scoped(db, org, Location, location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="location not found")
    wait = upload_wait(db, org.tenant_id, client_ip(request))
    if wait is not None:
        return RedirectResponse(f"/app/receiving?error={wait_words(wait)}", status_code=303)

    first, *rest = photo
    try:
        document = save_upload(
            db,
            org,
            location.id,
            first.filename or "invoice.jpg",
            upload_bytes(first),
            first.content_type or "image/jpeg",
            uploaded_by=user.id,
            kind=kind,
        )
        if rest and document.status is not DocumentStatus.APPLIED:
            _add_pages(db, org, document, rest)
    except UploadRejected as exc:
        db.rollback()
        return RedirectResponse(f"/app/receiving?error={exc}", status_code=303)
    # Reading takes seconds and calls out: a job does it, off the request (T1.20, SCL-03).
    if document.status is DocumentStatus.UPLOADED:
        read_later(db, org, document)
    db.commit()
    return RedirectResponse(f"/app/receiving/{document.id}", status_code=303)


def _add_pages(db: Session, org: OrgContext, document: Document, files: list[UploadFile]) -> None:
    """Pages added to an invoice not yet received; it is read again whole when one is new."""
    added = [
        add_page(
            db,
            org,
            document.id,
            upload.filename or "page.jpg",
            upload_bytes(upload),
            upload.content_type or "image/jpeg",
        )
        for upload in files
    ]
    if any(page is not None for page in added):
        document.status = DocumentStatus.UPLOADED
        document.error = None


@router.post("/app/receiving/{document_id}/pages")
def add_pages(
    request: Request,
    document_id: int,
    photo: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_writable),
    org: OrgContext = Depends(require_permission("receiving.record")),
    _verified: User = Depends(require_verified),
):
    """Another page of the same invoice (PD-67, C-72); the invoice is read again as one."""
    document = _owned(db, org, document_id)
    if document.status is DocumentStatus.APPLIED:
        return RedirectResponse(
            f"/app/receiving/{document.id}?error=already_applied", status_code=303
        )
    wait = upload_wait(db, org.tenant_id, client_ip(request))
    if wait is not None:
        return RedirectResponse(
            f"/app/receiving/{document.id}?error={wait_words(wait)}", status_code=303
        )
    try:
        _add_pages(db, org, document, photo)
    except UploadRejected as exc:
        db.rollback()
        return RedirectResponse(f"/app/receiving/{document.id}?error={exc}", status_code=303)
    if document.status is DocumentStatus.UPLOADED:
        read_later(db, org, document)
    db.commit()
    return RedirectResponse(f"/app/receiving/{document.id}", status_code=303)


@dataclass
class ReviewRow:
    """One invoice line on the draft as the reviewer sees it (C-71): the item, and invoiced,
    arrived and accepted in that item's unit."""

    line: DocumentLine
    choice: str  # "" (not matched), "new" (make it from the line) or an item's id
    unit: str  # what the quantities are typed in
    invoiced: str
    arrived: str
    accepted: str
    reason: str
    checked: bool
    new_name: str
    new_unit: str
    new_pack: str
    problem: str | None = None

    @property
    def unit_label(self) -> str:
        return UNITS[self.unit].label if self.unit in UNITS else ""

    @property
    def new_unit_label(self) -> str:
        return UNITS[self.new_unit].label if self.new_unit in UNITS else ""


# The units a new item can be counted or measured in, by what it is.
UNIT_CHOICES = [
    (dimension.value.title(), [(unit.code, unit.label) for unit in units])
    for dimension, units in UNITS_BY_DIMENSION.items()
]


@router.get("/app/receiving/{document_id}", response_class=HTMLResponse)
def review_document(
    document_id: int,
    request: Request,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_tenant),
    org: OrgContext = Depends(require_permission("receiving.record")),
):
    return _review_page(request, db, org, tenant, _owned(db, org, document_id))


def _review_page(
    request: Request,
    db: Session,
    org: OrgContext,
    tenant: Tenant,
    document: Document,
    entered: FormData | None = None,
    problems: dict[int, str] | None = None,
) -> HTMLResponse:
    """The draft, or the received record; after a refused apply, what was typed, with each
    line's problem beside it."""
    items = list(
        db.scalars(active_stock(org).where(ItemLocation.location_id == document.location_id))
    )
    settings = {item.item_location_id: item for item in items}
    lines = sorted(document.lines, key=lambda line: line.line_no)
    pending = document.status is not DocumentStatus.APPLIED
    by_id = {item.id: item for item in items}
    rows = [
        _row(line, settings, by_id, org.can(ADD_ITEMS) and pending, entered if pending else None)
        for line in lines
    ]
    for row in rows:
        row.problem = (problems or {}).get(row.line.id)
    totals = [line.line_total_cents for line in lines if line.line_total_cents is not None]
    return templates.TemplateResponse(
        request,
        "app/receiving_review.html",
        {
            "title": f"Invoice {document.invoice_number or document.id}",
            "tenant": tenant,
            "document": document,
            "rows": rows,
            "item_list": sorted(items, key=lambda item: item.name),
            "unit_choices": UNIT_CHOICES,
            "can_add_items": org.can(ADD_ITEMS),
            "pages": 1 + len(document.more_pages),
            "new_items": sum(1 for row in rows if pending and row.choice == "new" and row.checked),
            "to_choose": sum(1 for row in rows if pending and not row.checked),
            "lines_total_cents": sum(totals) if totals else None,
            "problems": problems or {},
            "cost_changes": (
                cost_changes_from(db, org, document.id)
                if org.can(VIEW_COSTS) and document.status is DocumentStatus.APPLIED
                else []
            ),
            "currency": tenant_currency(db, org),
        },
        status_code=422 if problems else 200,
    )


def _row(
    line: DocumentLine,
    settings: dict[int, ItemLocation],
    items: dict[int, ItemLocation],
    can_add: bool,
    entered: FormData | None,
) -> ReviewRow:
    """`can_add` only while the delivery is a draft; `entered` only after a refused apply."""
    matched = settings.get(line.item_location_id or 0)
    proposal = propose_item(parsed_line(line))
    if entered is None:
        if matched is not None:
            choice, unit = str(matched.id), matched.stock_unit
            invoiced = line.received_qty_base
            checked = line.status.value in ("matched", "applied")
        elif can_add:
            # Nothing in the catalog looks like it: the draft proposes the item for the
            # reviewer to verify (C-71), as it does a match.
            choice, unit, invoiced, checked = "new", proposal.unit, proposal.qty_base, True
        else:
            choice, unit, invoiced, checked = "", "", None, False
        return ReviewRow(
            line=line,
            choice=choice,
            unit=unit,
            invoiced=_shown(invoiced, unit),
            arrived=_shown(line.arrived_qty_base, unit),
            accepted=_shown(line.accepted_qty_base, unit),
            reason=line.reject_reason or "",
            checked=checked,
            new_name=proposal.name,
            new_unit=proposal.unit,
            new_pack=_shown(proposal.pack_size, "each") if proposal.pack_size else "",
        )
    prefix = f"line_{line.id}"
    choice = _field(entered, f"{prefix}_item")
    new_unit = _field(entered, f"{prefix}_unit") or proposal.unit
    picked = items.get(int(choice)) if choice.isdigit() else None
    unit = new_unit if choice == "new" else (picked.stock_unit if picked else "")
    return ReviewRow(
        line=line,
        choice=choice,
        unit=unit,
        invoiced=_field(entered, f"{prefix}_qty"),
        arrived=_field(entered, f"{prefix}_arrived"),
        accepted=_field(entered, f"{prefix}_accepted"),
        reason=_field(entered, f"{prefix}_reason"),
        checked=entered.get(f"{prefix}_action") == "apply",
        new_name=_field(entered, f"{prefix}_name"),
        new_unit=new_unit,
        new_pack=_field(entered, f"{prefix}_pack"),
    )


def _shown(qty_base: Decimal | None, unit: str) -> str:
    """A quantity to type over: 48, not 48.0000."""
    if qty_base is None or unit not in UNITS:
        return ""
    return format(from_base(qty_base, unit).quantize(Decimal("0.001")).normalize(), "f")


@router.get("/app/receiving/{document_id}/image")
def document_image(
    document_id: int,
    page: int = 1,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_tenant),
    org: OrgContext = Depends(require_permission("receiving.record")),
):
    document = _owned(db, org, document_id)
    if document.photo_deleted_at is not None:
        raise HTTPException(status_code=404, detail="photo no longer kept")
    keys = [document.storage_key, *(more.storage_key for more in document.more_pages)]
    if not 1 <= page <= len(keys):
        raise HTTPException(status_code=404, detail="no such page")
    key = keys[page - 1]
    try:
        content = get_storage().get(key)
    except StorageError:
        log.exception("photo for document %s is missing from storage", document.id)
        raise HTTPException(status_code=404, detail="photo not found") from None
    # The type comes from the allow-list by stored suffix, never from what the uploader sent:
    # records stored before T0.06 kept the uploader's Content-Type, which could be text/html (S3).
    suffix = PurePosixPath(key).suffix.lower()
    media_type = SUPPORTED_MEDIA.get(suffix)
    disposition = "inline"
    if media_type is None:
        media_type, disposition = "application/octet-stream", "attachment"
    return Response(
        content,
        media_type=media_type,
        headers={
            "Cache-Control": "private, max-age=3600",
            "Content-Disposition": (
                f'{disposition}; filename="document-{document.id}'
                f'{"" if page == 1 else f"-{page}"}{suffix}"'
            ),
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/app/receiving/{document_id}/reparse")
def reparse(
    document_id: int,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_writable),
    org: OrgContext = Depends(require_permission("receiving.record")),
    _verified: User = Depends(require_verified),
):
    document = _owned(db, org, document_id)
    if document.status == DocumentStatus.APPLIED:
        return RedirectResponse(
            f"/app/receiving/{document.id}?error=already_applied", status_code=303
        )
    document.status = DocumentStatus.UPLOADED
    document.error = None
    read_later(db, org, document)
    db.commit()
    return RedirectResponse(f"/app/receiving/{document.id}", status_code=303)


@router.post("/app/receiving/{document_id}/apply")
def apply_receipt(
    document_id: int,
    request: Request,
    form: FormData = Depends(posted_form),
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(require_writable),
    user: User = Depends(require_user),
    org: OrgContext = Depends(require_permission("receiving.post")),
):
    """Receive the reviewed lines. The form posts one field group per line: the item (or a new
    one made from the line), invoiced, arrived and accepted, the reason for anything turned away,
    the line total and the best-before."""
    document = _owned(db, org, document_id)
    if document.status == DocumentStatus.APPLIED:
        return RedirectResponse(
            f"/app/receiving/{document.id}?error=already_applied", status_code=303
        )

    items = {item.id: item for item in db.scalars(select_scoped(org, ItemLocation))}
    decisions: list[LineDecision] = []
    problems: dict[int, str] = {}
    for line in document.lines:
        try:
            decisions.append(_decision(form, line, items, org.can("receiving.edit_costs")))
        except ValueError as exc:
            problems[line.id] = str(exc)
    if problems:
        return _review_page(request, db, org, tenant, document, form, problems)

    # The header the reader filled in is editable too: a wrong supplier teaches the wrong alias.
    supplier = _field(form, "supplier").strip() or None
    invoice_number = _field(form, "invoice_number").strip() or None
    record_correction(db, document, "supplier", document.supplier, supplier, user_id=user.id)
    record_correction(
        db, document, "invoice_number", document.invoice_number, invoice_number, user_id=user.id
    )
    document.supplier, document.invoice_number = supplier, invoice_number

    try:
        result = apply_document(db, org, document.id, decisions, user_id=user.id)
    except AlreadyApplied:
        # Another request received it between this page loading and now (AC-RCV-05).
        db.rollback()
        return RedirectResponse(
            f"/app/receiving/{document_id}?error=already_applied", status_code=303
        )
    except LineProblems as exc:
        db.rollback()
        return _review_page(
            request, db, org, tenant, _owned(db, org, document_id), form, exc.problems
        )
    db.commit()
    return RedirectResponse(
        f"/app/receiving/{document.id}?applied={result['applied']}&batches={result['batches']}",
        status_code=303,
    )


def _decision(
    form: FormData, line: DocumentLine, items: dict[int, ItemLocation], edit_costs: bool
) -> LineDecision:
    """What the reviewer decided for one line; ValueError for what they typed wrong."""
    prefix = f"line_{line.id}"
    if form.get(f"{prefix}_action") != "apply":
        return LineDecision(line.id, None, None, apply=False)
    choice = _field(form, f"{prefix}_item")
    new_item = None
    if choice == "new":
        unit = _field(form, f"{prefix}_unit")
        if unit not in UNITS:
            raise ValueError("Pick how the new item is counted or measured.")
        new_item = NewLineItem(
            name=_field(form, f"{prefix}_name").strip(),
            unit=unit,
            pack_size=_number(_field(form, f"{prefix}_pack"), "case size"),
        )
        stock_item_id = None
    else:
        item = items.get(int(choice)) if choice.isdigit() else None
        if item is None:
            # Not matched to anything: left out, as before (it stays on the draft unmatched).
            return LineDecision(line.id, None, None, apply=False)
        unit, stock_item_id = item.stock_unit, item.id

    raw_date = _field(form, f"{prefix}_expires").strip()
    try:
        expires_on = date.fromisoformat(raw_date) if raw_date else None
    except ValueError as exc:
        raise ValueError(f"{raw_date} is not a date.") from exc
    return LineDecision(
        line.id,
        stock_item_id,
        _base(_field(form, f"{prefix}_qty"), unit, "invoiced"),
        apply=True,
        expires_on=expires_on,
        # Only a role that may set costs changes what the invoice says a line cost.
        line_total_cents=_cents(form.get(f"{prefix}_total")) if edit_costs else None,
        arrived=_base(_field(form, f"{prefix}_arrived"), unit, "arrived"),
        accepted=_base(_field(form, f"{prefix}_accepted"), unit, "accepted"),
        reject_reason=_field(form, f"{prefix}_reason").strip(),
        new_item=new_item,
    )


def _number(raw: str, what: str) -> Decimal | None:
    text = raw.strip().replace(",", ".")
    if not text:
        return None
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"{raw.strip()} is not a {what}.") from exc


def _base(raw: str, unit: str, what: str) -> Decimal | None:
    """A quantity typed in the line's unit, in base units; blank leaves the default."""
    amount = _number(raw, f"{what} quantity")
    if amount is None:
        return None
    try:
        return to_base(amount, unit)
    except (UnitError, ValueError) as exc:
        raise ValueError(f"{raw.strip()} is not a {what} quantity.") from exc
