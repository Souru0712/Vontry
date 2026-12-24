"""Invoice photo pipeline: store -> extract -> match -> review -> apply."""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy.orm import Session

from app.access import OrgContext, get_scoped, select_scoped, update_scoped
from app.access.system import kept_photos
from app.batches import new_batch
from app.catalog import active_stock
from app.config import get_settings
from app.costs import set_cost
from app.extract.images import detect_media_type
from app.extract.invoice import (
    MAX_PAGES,
    STORED_SUFFIX,
    SUPPORTED_MEDIA,
    ExtractionError,
    Extractor,
    get_extractor,
)
from app.extract.metadata import DamagedPhoto, without_metadata
from app.items import NewItem, create_item
from app.ledger.posting import post_transaction
from app.models import (
    Document,
    DocumentLine,
    DocumentPage,
    DocumentStatus,
    ExtractionCorrection,
    InventoryItem,
    ItemLocation,
    LineStatus,
    ProductIdentifier,
    StockAlias,
)
from app.receivings import InvoiceLine, record_invoice
from app.storage import StorageError, get_storage
from app.transform.items import ItemRuleError
from app.transform.ledger import Line, places
from app.transform.photos import KEEP_AFTER_RECEIVED, photo_delete_at
from app.transform.receiving import (
    Candidate,
    MatchResult,
    ParsedLine,
    build_alias_index,
    line_cost_per_base,
    match_document,
    normalize_name,
    propose_item,
)
from app.transform.receivings import ReceivingRuleError, check_quantities
from app.units import UNITS

log = logging.getLogger(__name__)

ZERO = Decimal("0")


class UploadRejected(ValueError):
    pass


class AlreadyApplied(ValueError):
    """The delivery was received already, perhaps a moment ago by another request (AC-RCV-05)."""


class LineProblems(ValueError):
    """Lines the reviewer has to fix before the delivery is received; nothing was kept."""

    def __init__(self, problems: dict[int, str]):
        super().__init__("; ".join(problems.values()))
        self.problems = problems


ADD_ITEMS = "item.edit"


@dataclass(frozen=True)
class NewLineItem:
    """A catalog item to make from a line nothing matched (RCV-FR-04), as the reviewer left it."""

    name: str
    unit: str
    pack_size: Decimal | None = None  # in `unit`: what one case holds


@dataclass
class LineDecision:
    line_id: int
    stock_item_id: int | None
    # Invoiced, in the item's base unit; None keeps the reader's figure.
    qty_base: Decimal | None
    apply: bool = True
    # One date for the whole line: 48 bottles from one delivery share a best-before.
    expires_on: date | None = None
    # What the line actually cost, when the reviewer corrects the reader.
    line_total_cents: int | None = None
    # What physically arrived and what was kept (RCV-FR-05): each defaults to the one before.
    arrived: Decimal | None = None
    accepted: Decimal | None = None
    reject_reason: str = ""
    # Make this item from the line instead of matching one (needs item rights).
    new_item: NewLineItem | None = None


# What a reviewer can change, and what each correction is called in the statistics.
CORRECTION_FIELDS = ("product_match", "quantity", "cost", "expiry", "supplier", "invoice_number")


def record_correction(
    db: Session,
    document: Document,
    field: str,
    ai_value: object,
    corrected_value: object,
    line_id: int | None = None,
    user_id: int | None = None,
) -> ExtractionCorrection | None:
    """Keep one change the reviewer made, if it really is a change."""
    before, after = _as_text(ai_value), _as_text(corrected_value)
    if before == after:
        return None
    correction = ExtractionCorrection(
        tenant_id=document.tenant_id,
        document_id=document.id,
        document_line_id=line_id,
        field=field,
        ai_value=before,
        corrected_value=after,
        corrected_by=user_id,
    )
    db.add(correction)
    db.flush()
    return correction


def _as_text(value: object) -> str | None:
    if value is None or value == "":
        return None
    if isinstance(value, Decimal):
        # 24 and 24.0000 are the same quantity, and not a correction; and no exponent notation.
        return format(value.normalize(), "f")
    return str(value)[:300]


def save_upload(
    db: Session,
    org: OrgContext,
    location_id: int,
    filename: str,
    content: bytes,
    content_type: str,
    uploaded_by: int | None = None,
    kind: str = "invoice",
) -> Document:
    """Store the photo as the receiving record, deduplicated by content hash.

    `content_type` is what the browser claimed. It is only logged: what is stored, and later
    served, is decided by the bytes themselves (S3, S12).
    """
    media_type, digest, content = _checked(org, filename, content, content_type)
    existing = db.scalars(
        select_scoped(org, Document).where(Document.sha256 == digest).order_by(Document.id.desc())
    ).first()
    # A photo already deleted (C-48) is uploaded afresh, unless its delivery was received.
    if existing and (
        existing.photo_deleted_at is None or existing.status is DocumentStatus.APPLIED
    ):
        log.info("tenant %s re-uploaded document %s", org.tenant_id, existing.id)
        return existing

    key = _store(org, digest, media_type, content)
    document = Document(
        tenant_id=org.tenant_id,
        location_id=location_id,
        uploaded_by=uploaded_by,
        kind=kind,
        storage_key=key,
        content_type=media_type,
        sha256=digest,
        byte_size=len(content),
    )
    db.add(document)
    db.flush()
    return document


def add_page(
    db: Session,
    org: OrgContext,
    document_id: int,
    filename: str,
    content: bytes,
    content_type: str,
) -> DocumentPage | None:
    """The next page of a several-page invoice (PD-67, C-72), read with the others as one.
    A page the invoice already has is not added twice; None then."""
    document = get_scoped(db, org, Document, document_id)
    if document is None:
        raise ValueError(f"document {document_id} not found")
    if document.status is DocumentStatus.APPLIED:
        raise UploadRejected("this delivery is received already; its pages cannot change")
    if document.photo_deleted_at is not None:
        raise UploadRejected("this invoice's photos are no longer kept; upload it again whole")
    media_type, digest, content = _checked(org, filename, content, content_type)
    if digest in {document.sha256, *(page.sha256 for page in document.more_pages)}:
        return None
    if len(document.more_pages) + 1 >= MAX_PAGES:
        raise UploadRejected(f"an invoice can have up to {MAX_PAGES} pages")
    page = DocumentPage(
        tenant_id=org.tenant_id,
        page_no=len(document.more_pages) + 2,
        storage_key=_store(org, digest, media_type, content),
        content_type=media_type,
        sha256=digest,
        byte_size=len(content),
    )
    document.more_pages.append(page)
    db.flush()
    return page


def page_keys(document: Document) -> list[str]:
    """Where each page of the invoice is stored, in order; the document holds page one."""
    return [document.storage_key, *(page.storage_key for page in document.more_pages)]


def _checked(
    org: OrgContext, filename: str, content: bytes, content_type: str
) -> tuple[str, str, bytes]:
    """The upload's real type, from its bytes, its hash as it was sent (so the same file is known
    again) and what is kept of it: the photo without the camera's metadata. Refused when it is
    not a photo or PDF this reads, or is too large."""
    settings = get_settings()
    limit = settings.max_upload_mb * 1024 * 1024
    if not content:
        raise UploadRejected("the uploaded file is empty")
    if len(content) > limit:
        raise UploadRejected(f"file is larger than the {settings.max_upload_mb} MB limit")

    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_MEDIA:
        raise UploadRejected(
            f"{suffix or 'that file type'} cannot be read; use {', '.join(sorted(SUPPORTED_MEDIA))}"
        )
    media_type = detect_media_type(content)
    if media_type is None:
        raise UploadRejected(
            f"that file is not a readable photo or PDF; use {', '.join(sorted(SUPPORTED_MEDIA))}"
        )
    if media_type != content_type:
        log.info(
            "tenant %s upload %r was sent as %s but is %s",
            org.tenant_id,
            filename,
            content_type,
            media_type,
        )
    try:
        kept = without_metadata(content, media_type)
    except DamagedPhoto:
        raise UploadRejected("that photo is damaged; take it again") from None
    return media_type, hashlib.sha256(content).hexdigest(), kept


def _store(org: OrgContext, digest: str, media_type: str, content: bytes) -> str:
    key = f"{org.tenant_id}/{digest}{STORED_SUFFIX[media_type]}"
    try:
        get_storage().put(key, content, media_type)
    except StorageError:
        log.exception("could not store an upload for tenant %s", org.tenant_id)
        raise UploadRejected("the photo could not be saved; please try again") from None
    return key


def candidates_for(db: Session, org: OrgContext, location_id: int) -> list[Candidate]:
    aliases: dict[int, list[str]] = {}
    for alias in db.scalars(select_scoped(org, StockAlias)):
        aliases.setdefault(alias.item_location_id, []).append(alias.alias)

    codes: dict[int, list[tuple[str, str]]] = {}
    for row in db.scalars(select_scoped(org, ProductIdentifier)):
        codes.setdefault(row.item_location_id, []).append(
            (row.identifier_type.value.upper(), row.value)
        )

    return [
        Candidate(
            stock_item_id=item.id,
            name=item.name,
            dimension=item.dimension,
            stock_unit=item.stock_unit,
            receive_unit=item.receive_unit or "each",
            # A scanned barcode is stronger evidence than a merchant's own SKU, so try it first.
            codes=tuple(
                sorted(codes.get(item.item_location_id or 0, ()), key=lambda code: code[0] == "SKU")
            ),
            category=item.category,
            pack_size_base=Decimal(item.pack_size_base)
            if item.pack_size_base is not None
            else None,
            aliases=tuple(aliases.get(item.item_location_id or 0, ())),
        )
        for item in db.scalars(active_stock(org).where(ItemLocation.location_id == location_id))
    ]


def alias_index(db: Session, org: OrgContext) -> dict[str, int]:
    return build_alias_index(
        [
            (alias.alias, alias.item_location_id)
            for alias in db.scalars(select_scoped(org, StockAlias))
        ]
    )


def expire_photos(db: Session, now: datetime) -> int:
    """Delete the invoice photos whose keeping time is over (C-48); their lines stay."""
    storage = get_storage()
    deleted = 0
    for document in kept_photos(db, now - KEEP_AFTER_RECEIVED):
        if photo_delete_at(document.uploaded_at, document.applied_at) > now:
            continue
        try:
            for key in page_keys(document):
                storage.delete(key)
        except StorageError as exc:
            # Kept for the next sweep, which tries again.
            log.error("could not delete the photo of document %s: %s", document.id, exc)
            continue
        document.photo_deleted_at = now
        deleted += 1
    db.flush()
    return deleted


def parse_document(
    db: Session, org: OrgContext, document_id: int, extractor: Extractor | None = None
) -> Document:
    """Read the photo and match every line against this location's stock."""
    document = get_scoped(db, org, Document, document_id)
    if document is None:
        raise ValueError(f"document {document_id} not found")
    if document.status is DocumentStatus.APPLIED:
        # Its lines are the receiving record the stock batches point at; re-reading would erase it.
        raise ValueError(f"document {document_id} is already applied and cannot be re-read")

    if document.photo_deleted_at is not None:
        raise ExtractionError("The photo is no longer kept, so it cannot be read again.")

    extractor = extractor or get_extractor()
    storage = get_storage()
    pages: list[tuple[bytes, str]] = []
    for key in page_keys(document):
        try:
            pages.append((storage.get(key), key))
        except StorageError as exc:
            document.status = DocumentStatus.FAILED
            document.error = "The photo could not be read back from storage."
            db.flush()
            log.error("document %s photo unreadable at %s: %s", document_id, key, exc)
            raise ExtractionError(document.error) from exc
    try:
        # Every page in one reading: one invoice, one draft, one total (PD-67, C-72).
        extract = extractor.extract_pages(pages)
    except ExtractionError as exc:
        document.status = DocumentStatus.FAILED
        document.error = str(exc)
        db.flush()
        log.error("extraction failed for document %s: %s", document_id, exc)
        raise

    document.supplier = extract.supplier
    document.invoice_number = extract.invoice_number
    document.invoice_date = extract.invoice_date
    document.total_cents = extract.total_cents
    document.currency = extract.currency or document.currency
    document.extractor = extract.extractor
    document.raw_extract_json = _dump(extract.raw)
    if extract.usage:
        document.extract_usage = _dump(_add_usage(document.extract_usage, extract.usage))

    for stale in list(document.lines):
        db.delete(stale)
    db.flush()

    results = match_document(
        extract.lines,
        candidates_for(db, org, document.location_id),
        alias_index(db, org),
    )
    for result in results:
        document.lines.append(_to_row(document, result))

    document.status = DocumentStatus.PARSED if results else DocumentStatus.NEEDS_REVIEW
    if any(not result.is_auto for result in results) or not results:
        document.status = DocumentStatus.NEEDS_REVIEW
    db.flush()
    return document


def _to_row(document: Document, result: MatchResult) -> DocumentLine:
    line: ParsedLine = result.line
    return DocumentLine(
        tenant_id=document.tenant_id,
        line_no=line.line_no,
        raw_text=line.raw_text[:500],
        parsed_name=line.name[:300],
        parsed_qty=line.qty,
        parsed_unit=line.unit,
        parsed_pack_size=line.pack_size,
        unit_price_cents=line.unit_price_cents,
        line_total_cents=line.line_total_cents,
        expires_on=line.expires_on,
        item_location_id=result.stock_item_id,  # the matcher's candidates are settings
        match_confidence=result.confidence,
        match_reason=(result.problem or result.reason)[:200],
        received_qty_base=result.received_qty_base,
        status=LineStatus.MATCHED if result.is_auto else LineStatus.UNMATCHED,
    )


@dataclass
class _Planned:
    """A line the reviewer receives, checked before anything is written."""

    line: DocumentLine
    decision: LineDecision
    item: ItemLocation | None  # None: made from the line (RCV-FR-04)
    invoiced: Decimal
    arrived: Decimal
    accepted: Decimal


def apply_document(
    db: Session,
    org: OrgContext,
    document_id: int,
    decisions: list[LineDecision],
    now: datetime | None = None,
    user_id: int | None = None,
) -> dict:
    """Receive the delivery: one receipt posting for every accepted line (DR-25), an item made
    for each line the reviewer adds to the catalog (RCV-FR-04), what arrived and what was kept
    recorded beside what was invoiced (RCV-FR-05/07), plus the lots' dates, the latest costs
    and the supplier's wording.

    Lines to fix raise LineProblems before anything is written; one found while making an item
    raises it after, and the caller rolls back.
    """
    now = now or datetime.now(UTC)
    document = get_scoped(db, org, Document, document_id)
    if document is None:
        raise ValueError(f"document {document_id} not found")
    items = {item.id: item for item in db.scalars(select_scoped(org, ItemLocation))}
    planned, skipped, unmatched = _plan(db, org, document, items, decisions)

    # Claim the document before anything else: the status changes only if it is not applied
    # yet (DR-07). A second request waits on this row, then finds it applied and stops here,
    # so a double click or two people at once receive the delivery once (AC-RCV-05).
    claim = db.execute(
        update_scoped(org, Document)
        .where(Document.id == document.id, Document.status != DocumentStatus.APPLIED)
        .values(status=DocumentStatus.APPLIED, applied_at=now)
        .execution_options(synchronize_session=False)
    )
    if int(getattr(claim, "rowcount", 0) or 0) != 1:
        raise AlreadyApplied(f"document {document_id} has already been applied")

    for line in skipped:
        line.status = LineStatus.SKIPPED
    for line in unmatched:
        line.status = LineStatus.UNMATCHED

    applied = 0
    batches = 0
    movements: list[Line] = []
    received: list[InvoiceLine] = []
    for plan in planned:
        line, decision = plan.line, plan.decision
        # What the reader produced, before the reviewer's answers overwrite any of it.
        was_item, was_qty = line.item_location_id, line.received_qty_base
        was_expiry, was_total = line.expires_on, line.line_total_cents
        if plan.item is not None:
            item = plan.item
            record_correction(
                db, document, "product_match", was_item, item.item_location_id, line.id, user_id
            )
        elif decision.new_item is not None:
            # Not a misreading: nothing in the catalog could have matched it.
            item = _make_item(db, org, document, line, decision.new_item)
            was_qty = propose_item(parsed_line(line)).qty_base
        else:
            raise RuntimeError(f"line {line.id} has no item to receive into")
        if item.inventory_item_id is None:
            raise RuntimeError(f"line {line.id} has no item to receive into")
        record_correction(db, document, "quantity", was_qty, plan.invoiced, line.id, user_id)
        if decision.line_total_cents is not None:
            record_correction(
                db, document, "cost", was_total, decision.line_total_cents, line.id, user_id
            )
            line.line_total_cents = decision.line_total_cents

        # The invoice's price is for what it invoiced, whatever arrived of it.
        cost = line_cost_per_base(
            line.line_total_cents,
            None if decision.line_total_cents is not None else line.unit_price_cents,
            line.parsed_qty,
            plan.invoiced,
        )
        if cost is not None and cost >= ZERO:
            # The latest price paid is what replacing this stock costs, which is what waste costs.
            set_cost(
                db,
                org,
                location_id=item.location_id,
                inventory_item_id=item.inventory_item_id,
                cost=cost,
                source_type="receipt",
                source_id=str(document.id),
                effective_at=now,
            )
        expires_on = decision.expires_on if decision.expires_on is not None else line.expires_on
        record_correction(db, document, "expiry", was_expiry, expires_on, line.id, user_id)
        if plan.accepted > ZERO:
            batch = None
            if expires_on is not None:
                # A dated delivery is its own batch, and the receipt fills it (BAT-FR-01, AC-BAT-01).
                batch = new_batch(
                    db,
                    org,
                    item,
                    plan.accepted,
                    expires_on,
                    source="receipt",
                    date_type="best_before",
                    cost_per_base_cents=cost,
                    document_line_id=line.id,
                    received_at=now,
                )
                batches += 1
            movements.append(
                Line(
                    item.location_id,
                    item.inventory_item_id,
                    "receipt",
                    plan.accepted,
                    # What this delivery cost; the item's current cost when the invoice did not say.
                    unit_cost=cost if cost is not None and cost >= ZERO else None,
                    batch_id=batch.id if batch is not None else None,
                )
            )

        line.item_location_id = item.item_location_id
        line.received_qty_base = plan.invoiced
        line.arrived_qty_base = plan.arrived
        line.accepted_qty_base = plan.accepted
        line.reject_reason = decision.reject_reason.strip()[:200] or None
        line.expires_on = expires_on
        line.status = LineStatus.APPLIED
        # A line made into an item teaches its wording too: the next invoice matches on its own.
        _learn_alias(db, org, document, line, item.item_location_id)
        received.append(
            InvoiceLine(
                document_line=line,
                stock=item,
                invoiced=plan.invoiced,
                arrived=plan.arrived,
                accepted=plan.accepted,
                reject_reason=line.reject_reason or "",
                cost=cost,
                cost_changed=decision.line_total_cents is not None,
            )
        )
        applied += 1

    posting = None
    if movements:
        supplier = document.supplier or "supplier"
        posting = post_transaction(
            db,
            org,
            kind="receipt",
            source_type="document",
            source_id=str(document.id),
            idempotency_key=f"receipt:document:{document.id}",
            lines=movements,
            occurred_at=now,
            reason=f"Received from {supplier}, invoice {document.invoice_number or document.id}",
        )
    # The row was changed in SQL above; the loaded copy follows it.
    document.status = DocumentStatus.APPLIED
    document.applied_at = now
    db.flush()
    # Its receiving record: the delivery appears with the others, prices checked and anything
    # short, over or turned away recorded (T2.11-b, T4.18).
    record_invoice(
        db, org, document, received, posting.id if posting is not None else None, now=now
    )

    # Nothing is sent to Square (C-34): a delivery changes Vontry stock only.
    return {
        "applied": applied,
        "batches": batches,
        "document_id": document.id,
    }


def _plan(
    db: Session,
    org: OrgContext,
    document: Document,
    items: dict[int, ItemLocation],
    decisions: list[LineDecision],
) -> tuple[list[_Planned], list[DocumentLine], list[DocumentLine]]:
    """Every decision checked against the rules, nothing written: the lines to receive, the
    ones left out, and the ones still without an item. LineProblems for any to fix."""
    lines = {line.id: line for line in document.lines}
    by_setting = {item.item_location_id: item for item in items.values()}
    taken = {item.name.strip().casefold() for item in db.scalars(select_scoped(org, InventoryItem))}
    planned: list[_Planned] = []
    skipped: list[DocumentLine] = []
    unmatched: list[DocumentLine] = []
    problems: dict[int, str] = {}
    for decision in decisions:
        line = lines.get(decision.line_id)
        if line is None:
            raise ValueError(f"line {decision.line_id} does not belong to document {document.id}")
        if not decision.apply:
            skipped.append(line)
            continue
        item: ItemLocation | None = None
        invoiced = decision.qty_base
        if decision.new_item is not None:
            problem = _new_item_problem(org, decision.new_item, taken)
            if problem:
                problems[line.id] = problem
                continue
            taken.add(decision.new_item.name.strip().casefold())
            proposal = propose_item(parsed_line(line))
            new = decision.new_item
            # The quantity shown follows the case: a reviewer who makes Yakult a case of 10
            # packs and leaves the 50 the page showed means 10 (C-73).
            if invoiced is None or (
                invoiced == proposal.qty_base and new.pack_size != proposal.pack_size
            ):
                invoiced = None
                as_made = propose_item(parsed_line(line), case=new.pack_size)
                if UNITS[as_made.unit].dimension is UNITS[new.unit].dimension:
                    invoiced = as_made.qty_base
        else:
            item = items.get(decision.stock_item_id or -1) or by_setting.get(
                line.item_location_id or 0
            )
            if item is None or item.inventory_item_id is None:
                unmatched.append(line)
                continue
            if invoiced is None:
                invoiced = line.received_qty_base
        if invoiced is None:
            problems[line.id] = "Enter how much the invoice says."
            continue
        invoiced = places(Decimal(invoiced))
        arrived = places(Decimal(decision.arrived)) if decision.arrived is not None else invoiced
        accepted = places(Decimal(decision.accepted)) if decision.accepted is not None else arrived
        try:
            check_quantities(invoiced, arrived, accepted, decision.reject_reason)
        except ReceivingRuleError as exc:
            problems[line.id] = str(exc)
            continue
        if invoiced <= ZERO and arrived <= ZERO:
            problems[line.id] = "Nothing invoiced or arrived: untick the line to leave it out."
            continue
        planned.append(_Planned(line, decision, item, invoiced, arrived, accepted))
    if problems:
        raise LineProblems(problems)
    return planned, skipped, unmatched


def _new_item_problem(org: OrgContext, new: NewLineItem, taken: set[str]) -> str | None:
    if not org.can(ADD_ITEMS):
        return "Adding an item to the catalog needs item rights: match the line, or leave it out."
    name = new.name.strip()
    if not name:
        return "Name the new item."
    if new.unit not in UNITS:
        return "Pick how the new item is counted or measured."
    if name.casefold() in taken:
        return f"There is already an item called {name}: match the line to it."
    if new.pack_size is not None and new.pack_size <= ZERO:
        return "A case holds more than nothing: leave it blank or enter how many."
    return None


def _make_item(
    db: Session, org: OrgContext, document: Document, line: DocumentLine, new: NewLineItem
) -> ItemLocation:
    """The catalog item the reviewer made from the line, stocked where the delivery came."""
    try:
        made = create_item(
            db,
            org,
            NewItem(
                name=new.name,
                location_ids=[document.location_id],
                dimension=UNITS[new.unit].dimension.value,
                display_unit=new.unit,
                supplier=document.supplier or "",
                pack_size=format(new.pack_size.normalize(), "f") if new.pack_size else "",
            ),
        )
    except ItemRuleError as exc:
        raise LineProblems({line.id: str(exc)}) from exc
    return db.scalars(
        select_scoped(org, ItemLocation).where(
            ItemLocation.inventory_item_id == made.id,
            ItemLocation.location_id == document.location_id,
        )
    ).one()


def parsed_line(line: DocumentLine) -> ParsedLine:
    """The line as the reader read it, for proposing an item from it."""
    return ParsedLine(
        line_no=line.line_no,
        raw_text=line.raw_text,
        name=line.parsed_name,
        qty=Decimal(line.parsed_qty),
        unit=line.parsed_unit,
        pack_size=Decimal(line.parsed_pack_size) if line.parsed_pack_size is not None else None,
        unit_price_cents=line.unit_price_cents,
        line_total_cents=line.line_total_cents,
        expires_on=line.expires_on,
    )


def _learn_alias(
    db: Session,
    org: OrgContext,
    document: Document,
    line: DocumentLine,
    item_location_id: int | None,
) -> None:
    """Remember supplier wording so the next invoice matches without a human."""
    alias = normalize_name(line.parsed_name)
    if not alias or item_location_id is None:
        return
    existing = db.scalars(select_scoped(org, StockAlias).where(StockAlias.alias == alias)).first()
    if existing:
        existing.times_seen += 1
        existing.item_location_id = item_location_id
        return
    db.add(
        StockAlias(
            tenant_id=document.tenant_id,
            item_location_id=item_location_id,
            alias=alias,
            supplier=document.supplier,
        )
    )


def _dump(payload: dict) -> str:
    import json

    return json.dumps(payload, default=str)[:100000]


def _add_usage(stored: str | None, usage: dict[str, int]) -> dict[str, int]:
    """A re-read costs again, so the document carries what every reading of it used."""
    import json

    total = json.loads(stored) if stored else {}
    return {key: int(total.get(key, 0)) + int(count) for key, count in usage.items()}
