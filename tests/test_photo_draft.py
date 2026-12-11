"""The photo draft to the owner's purpose (T4.18, C-71, C-72): a scanned invoice becomes a draft
the person only verifies: its products (a new one made from its line), its quantities, and what
physically arrived against what was invoiced."""

from __future__ import annotations

import contextlib
import json
from datetime import UTC, datetime
from decimal import Decimal
from html.parser import HTMLParser

import pytest
from fastapi.testclient import TestClient

from app.access import OrgContext
from app.access.permissions import role_permissions
from app.config import get_settings
from app.db import Base, SessionLocal, engine
from app.extract.invoice import MAX_PAGES, ClaudeInvoiceExtractor, ExtractionError, StubExtractor
from app.main import app
from app.models import (
    AuditEvent,
    Document,
    DocumentStatus,
    ExceptionRecord,
    ExtractionCorrection,
    InventoryItem,
    InventoryTransaction,
    ItemLocation,
    LineStatus,
    Location,
    ReceivingLine,
    StockAlias,
    Tenant,
    TrackMode,
)
from app.orchestration.receiving import (
    LineDecision,
    LineProblems,
    NewLineItem,
    UploadRejected,
    add_page,
    apply_document,
    expire_photos,
    parse_document,
    save_upload,
)
from app.storage import StorageError, get_storage
from app.units import Dimension
from tests.accounts import confirm_email
from tests.ledger_helpers import opened
from tests.sample_files import jpeg

NOW = datetime(2026, 12, 4, 9, tzinfo=UTC)

MUSHIPAN = {
    "raw_text": "KORIYAMA CHEESE MUSHIPAN COCOA 24/2.82 Z",
    "product_name": "KORIYAMA CHEESE MUSHIPAN COCOA 24/2.82 Z",
    "quantity": 2,
    "unit": "CS",
    "pack_size": None,
    "unit_price_cents": 2400,
    "line_total_cents": 4800,
    "expiry_date": None,
}
RAMEN = {
    "raw_text": "NSS CUP RAMEN BISTRO SICHUAN CHKN 6/3.1Z",
    "product_name": "NSS CUP RAMEN BISTRO SICHUAN CHKN 6/3.1Z",
    "quantity": 10,
    "unit": "EA",
    "pack_size": None,
    "unit_price_cents": 150,
    "line_total_cents": 1500,
    "expiry_date": None,
}


def invoice(*lines: dict, total: int | None = None) -> dict:
    return {
        "supplier": "JFC",
        "invoice_number": "T-1",
        "invoice_date": "2026-12-03",
        "currency": "USD",
        "total_cents": total,
        "lines": list(lines),
    }


def org_of(tenant) -> OrgContext:
    return OrgContext.system(tenant.id)


def read(db, tenant, location, payload: dict, label: str = "invoice") -> Document:
    document = save_upload(
        db, org_of(tenant), location.id, "invoice.jpg", jpeg(label), "image/jpeg"
    )
    parse_document(db, org_of(tenant), document.id, StubExtractor(payload))
    db.commit()
    return document


def only_line(document: Document):
    (line,) = document.lines
    return line


def new_item(line, name: str = "Mushipan cocoa", unit: str = "each", pack: str | None = "24"):
    return LineDecision(
        line.id,
        None,
        None,
        new_item=NewLineItem(name, unit, Decimal(pack) if pack else None),
    )


@pytest.fixture
def ramen(db, tenant, location):
    item = ItemLocation(
        tenant_id=tenant.id,
        location_id=location.id,
        slug="cup-ramen",
        name="NSS CUP RAMEN BISTRO SICHUAN CHKN",
        dimension=Dimension.COUNT,
        stock_unit="each",
        track_mode=TrackMode.MANUAL,
        qty_base=Decimal("0"),
        receive_unit="each",
    )
    db.add(item)
    opened(db, item)
    db.commit()
    return item


# --- a new item from its line (RCV-FR-04) --------------------------------------------------------


def test_a_line_nothing_matches_becomes_a_new_item_and_is_received(db, tenant, location):
    document = read(db, tenant, location, invoice(MUSHIPAN))
    line = only_line(document)
    assert line.status is LineStatus.UNMATCHED

    result = apply_document(db, org_of(tenant), document.id, [new_item(line)], now=NOW)
    db.commit()

    assert result["applied"] == 1
    item = db.query(InventoryItem).filter_by(name="Mushipan cocoa").one()
    stock = db.query(ItemLocation).filter_by(inventory_item_id=item.id).one()
    assert stock.location_id == location.id
    # Two cases of 24, read from the line's own notation, counted in pieces.
    assert stock.qty_base == Decimal("48")
    assert stock.pack_size_base == Decimal("24")
    # $48.00 for 48 pieces.
    assert stock.cost_per_base_cents == Decimal("100")
    assert line.item_location_id == stock.item_location_id
    assert db.query(AuditEvent).filter_by(action="item.created").count() == 1
    # Not a misreading: nothing in the catalog could have matched it.
    assert db.query(ExtractionCorrection).filter_by(field="product_match").count() == 0


def test_the_next_invoice_matches_the_new_item_on_its_own(db, tenant, location):
    first = read(db, tenant, location, invoice(MUSHIPAN), "first")
    apply_document(db, org_of(tenant), first.id, [new_item(only_line(first))], now=NOW)
    db.commit()

    second = read(db, tenant, location, invoice(MUSHIPAN), "second")

    line = only_line(second)
    assert line.status is LineStatus.MATCHED
    assert line.received_qty_base == Decimal("48")
    assert db.query(StockAlias).count() == 1


def test_making_an_item_needs_item_rights(db, tenant, location):
    """PD-19 lets whoever receives post; making catalog items stays with `item.edit`."""
    document = read(db, tenant, location, invoice(MUSHIPAN))
    employee = OrgContext(tenant_id=tenant.id, permissions=role_permissions("employee"))

    with pytest.raises(LineProblems, match="needs item rights"):
        apply_document(db, employee, document.id, [new_item(only_line(document))], now=NOW)

    db.rollback()
    assert db.query(InventoryItem).count() == 0
    assert db.get(Document, document.id).status is not DocumentStatus.APPLIED


def test_a_new_item_cannot_take_a_name_already_in_the_catalog(db, tenant, location, ramen):
    document = read(db, tenant, location, invoice(MUSHIPAN))

    with pytest.raises(LineProblems, match="already an item called"):
        apply_document(
            db,
            org_of(tenant),
            document.id,
            [new_item(only_line(document), name="nss cup ramen bistro sichuan chkn")],
            now=NOW,
        )


def test_two_lines_cannot_make_the_same_item(db, tenant, location):
    document = read(db, tenant, location, invoice(MUSHIPAN, RAMEN))
    first, second = sorted(document.lines, key=lambda line: line.line_no)

    with pytest.raises(LineProblems) as refused:
        apply_document(
            db,
            org_of(tenant),
            document.id,
            [new_item(first, name="Snack"), new_item(second, name="snack", pack=None)],
            now=NOW,
        )
    assert list(refused.value.problems) == [second.id]


# --- what one piece is (PD-68, C-73) ------------------------------------------------------------

YAKULT = {
    "raw_text": "YAKULT BEVERAGE 10/5PK/2.70 FZ",
    "product_name": "YAKULT BEVERAGE 10/5PK/2.70 FZ",
    "quantity": 1,
    "unit": "CS",
    "pack_size": None,
    "unit_price_cents": 2700,
    "line_total_cents": 2700,
    "expiry_date": None,
}


def yakult(line, pack: str | None, shown: Decimal | None = None) -> LineDecision:
    """`shown` is the quantity the page filled in, sent back as the reviewer left it."""
    return LineDecision(
        line.id,
        None,
        shown,
        new_item=NewLineItem("Yakult", "each", Decimal(pack) if pack else None),
    )


def stock_of(db, name: str) -> ItemLocation:
    item = db.query(InventoryItem).filter_by(name=name).one()
    return db.query(ItemLocation).filter_by(inventory_item_id=item.id).one()


def test_a_case_of_packs_is_counted_in_single_pieces(db, tenant, location):
    """The owner (C-73): businesses rarely sell by the group, so a piece is one bottle."""
    document = read(db, tenant, location, invoice(YAKULT))
    line = only_line(document)

    apply_document(db, org_of(tenant), document.id, [yakult(line, "50", Decimal("50"))], now=NOW)
    db.commit()

    stock = stock_of(db, "Yakult")
    assert stock.qty_base == Decimal("50")
    assert stock.pack_size_base == Decimal("50")


def test_a_business_that_sells_the_pack_says_so_and_the_quantity_follows(db, tenant, location):
    first = read(db, tenant, location, invoice(YAKULT), "first")
    line = only_line(first)

    # The page showed 50; the reviewer made the case 10 packs and left the 50 as it was.
    apply_document(db, org_of(tenant), first.id, [yakult(line, "10", Decimal("50"))], now=NOW)
    db.commit()

    stock = stock_of(db, "Yakult")
    assert stock.qty_base == Decimal("10")
    assert stock.pack_size_base == Decimal("10")
    # $27.00 for 10 packs.
    assert stock.cost_per_base_cents == Decimal("270")

    second = read(db, tenant, location, invoice(YAKULT), "second")
    assert only_line(second).received_qty_base == Decimal("10")


def test_a_quantity_the_reviewer_typed_stays_whatever_the_case(db, tenant, location):
    document = read(db, tenant, location, invoice(YAKULT))
    line = only_line(document)

    apply_document(db, org_of(tenant), document.id, [yakult(line, "10", Decimal("20"))], now=NOW)
    db.commit()

    assert stock_of(db, "Yakult").qty_base == Decimal("20")


# --- invoiced, arrived and kept (RCV-FR-05/07, AC-RCV-06) ------------------------------------


def test_ac_rcv_06_on_the_photo_path(db, tenant, location, ramen):
    """A line invoiced 10, arrived 9, accepted 8 posts +8 and records short 1 and rejected 1."""
    document = read(db, tenant, location, invoice(RAMEN))
    line = only_line(document)

    apply_document(
        db,
        org_of(tenant),
        document.id,
        [
            LineDecision(
                line.id,
                ramen.id,
                Decimal("10"),
                arrived=Decimal("9"),
                accepted=Decimal("8"),
                reject_reason="crushed",
            )
        ],
        now=NOW,
    )
    db.commit()

    assert ramen.qty_base == Decimal("8")
    received = db.query(ReceivingLine).one()
    assert (received.invoiced_qty, received.arrived_qty, received.accepted_qty) == (
        Decimal("10"),
        Decimal("9"),
        Decimal("8"),
    )
    assert received.reject_reason == "crushed"
    assert (line.arrived_qty_base, line.accepted_qty_base) == (Decimal("9"), Decimal("8"))
    found = db.query(ExceptionRecord).filter_by(type="receiving_discrepancy").one()
    assert "short 1 each" in found.title
    assert "rejected 1 each (crushed)" in found.title


def test_the_invoices_price_is_for_what_it_invoiced(db, tenant, location, ramen):
    """$15.00 for 10: a piece cost $1.50 whether 10 or 8 of them arrived."""
    document = read(db, tenant, location, invoice(RAMEN))
    line = only_line(document)

    apply_document(
        db,
        org_of(tenant),
        document.id,
        [LineDecision(line.id, ramen.id, None, arrived=Decimal("8"))],
        now=NOW,
    )
    db.commit()

    assert ramen.cost_per_base_cents == Decimal("150")
    assert ramen.qty_base == Decimal("8")


def test_turning_part_away_needs_a_reason_and_nothing_is_received(db, tenant, location, ramen):
    document = read(db, tenant, location, invoice(RAMEN))
    line = only_line(document)
    before = db.query(InventoryTransaction).count()

    with pytest.raises(LineProblems, match="Say why"):
        apply_document(
            db,
            org_of(tenant),
            document.id,
            [LineDecision(line.id, ramen.id, None, accepted=Decimal("9"))],
            now=NOW,
        )

    db.rollback()
    assert db.query(InventoryTransaction).count() == before
    assert db.get(Document, document.id).status is not DocumentStatus.APPLIED


def test_more_cannot_be_kept_than_arrived(db, tenant, location, ramen):
    document = read(db, tenant, location, invoice(RAMEN))

    with pytest.raises(LineProblems, match="More cannot be accepted"):
        apply_document(
            db,
            org_of(tenant),
            document.id,
            [
                LineDecision(
                    only_line(document).id,
                    ramen.id,
                    None,
                    arrived=Decimal("5"),
                    accepted=Decimal("6"),
                )
            ],
            now=NOW,
        )


def test_a_line_turned_away_whole_is_recorded_but_posts_nothing(db, tenant, location, ramen):
    document = read(db, tenant, location, invoice(RAMEN))

    apply_document(
        db,
        org_of(tenant),
        document.id,
        [
            LineDecision(
                only_line(document).id,
                ramen.id,
                None,
                accepted=Decimal("0"),
                reject_reason="wrong flavour",
            )
        ],
        now=NOW,
    )
    db.commit()

    assert ramen.qty_base == Decimal("0")
    assert db.query(InventoryTransaction).filter_by(kind="receipt").count() == 0
    received = db.query(ReceivingLine).one()
    assert received.accepted_qty == Decimal("0")
    assert received.transaction_id is None
    found = db.query(ExceptionRecord).filter_by(type="receiving_discrepancy").one()
    assert "rejected 10 each (wrong flavour)" in found.title


def test_a_delivery_as_invoiced_raises_no_discrepancy(db, tenant, location, ramen):
    document = read(db, tenant, location, invoice(RAMEN))

    apply_document(
        db,
        org_of(tenant),
        document.id,
        [LineDecision(only_line(document).id, ramen.id, None)],
        now=NOW,
    )
    db.commit()

    assert ramen.qty_base == Decimal("10")
    assert db.query(ExceptionRecord).filter_by(type="receiving_discrepancy").count() == 0


# --- several pages, one invoice (PD-67, C-72) ----------------------------------------------------


class Recording(StubExtractor):
    """Remembers the pages it was given."""

    def __init__(self, payload: dict):
        super().__init__(payload)
        self.pages: list[tuple[bytes, str]] = []

    def extract_pages(self, pages):
        self.pages = list(pages)
        return super().extract_pages(pages)


def test_an_invoice_of_three_pages_is_read_once_as_one(db, tenant, location):
    org = org_of(tenant)
    photos = [jpeg("page one"), jpeg("page two"), jpeg("page three")]
    document = save_upload(db, org, location.id, "1.jpg", photos[0], "image/jpeg")
    add_page(db, org, document.id, "2.jpg", photos[1], "image/jpeg")
    add_page(db, org, document.id, "3.jpg", photos[2], "image/jpeg")
    reader = Recording(invoice(MUSHIPAN, RAMEN, total=6300))

    parse_document(db, org, document.id, reader)

    assert [content for content, _ in reader.pages] == photos
    assert [page.page_no for page in document.more_pages] == [2, 3]
    assert len(document.lines) == 2
    assert document.total_cents == 6300


def test_the_same_page_is_not_added_twice(db, tenant, location):
    org = org_of(tenant)
    document = save_upload(db, org, location.id, "1.jpg", jpeg("one"), "image/jpeg")

    assert add_page(db, org, document.id, "1.jpg", jpeg("one"), "image/jpeg") is None
    assert add_page(db, org, document.id, "2.jpg", jpeg("two"), "image/jpeg") is not None
    assert add_page(db, org, document.id, "2.jpg", jpeg("two"), "image/jpeg") is None
    assert len(document.more_pages) == 1


def test_an_invoice_has_at_most_max_pages(db, tenant, location):
    org = org_of(tenant)
    document = save_upload(db, org, location.id, "1.jpg", jpeg("1"), "image/jpeg")
    for number in range(2, MAX_PAGES + 1):
        add_page(db, org, document.id, f"{number}.jpg", jpeg(str(number)), "image/jpeg")

    with pytest.raises(UploadRejected, match=f"up to {MAX_PAGES} pages"):
        add_page(db, org, document.id, "x.jpg", jpeg("one too many"), "image/jpeg")


def test_a_received_invoice_takes_no_more_pages(db, tenant, location, ramen):
    document = read(db, tenant, location, invoice(RAMEN))
    apply_document(
        db,
        org_of(tenant),
        document.id,
        [LineDecision(only_line(document).id, ramen.id, None)],
        now=NOW,
    )

    with pytest.raises(UploadRejected, match="received already"):
        add_page(db, org_of(tenant), document.id, "2.jpg", jpeg("late"), "image/jpeg")


def test_every_page_is_deleted_when_the_photos_expire(db, tenant, location, ramen):
    org = org_of(tenant)
    document = save_upload(db, org, location.id, "1.jpg", jpeg("one"), "image/jpeg")
    page = add_page(db, org, document.id, "2.jpg", jpeg("two"), "image/jpeg")
    document.uploaded_at = datetime(2025, 1, 1, tzinfo=UTC)
    db.commit()

    assert expire_photos(db, NOW) == 1

    storage = get_storage()
    for key in (document.storage_key, page.storage_key):
        with pytest.raises(StorageError):
            storage.get(key)


# --- the reader ----------------------------------------------------------------------------------


class FakeAnthropic:
    def __init__(self, payload: dict, stop_reason: str = "end_turn"):
        self.payload, self.stop_reason, self.sent = payload, stop_reason, {}
        self.messages = self

    def stream(self, **kwargs):
        self.sent = kwargs
        content = [type("Block", (), {"type": "text", "text": json.dumps(self.payload)})()]
        usage = type("Usage", (), {"input_tokens": 5000, "output_tokens": 900})()
        response = type(
            "Response", (), {"content": content, "stop_reason": self.stop_reason, "usage": usage}
        )()
        return contextlib.nullcontext(
            type("Stream", (), {"get_final_message": lambda _self: response})()
        )


@pytest.fixture
def anthropic_client(monkeypatch):
    def build(payload: dict, stop_reason: str = "end_turn") -> FakeAnthropic:
        client = FakeAnthropic(payload, stop_reason)
        monkeypatch.setattr(get_settings(), "anthropic_api_key", "test-key", raising=False)
        monkeypatch.setattr("anthropic.Anthropic", lambda **kwargs: client)
        return client

    return build


def test_several_pages_go_in_one_request_in_order(anthropic_client):
    client = anthropic_client(invoice(MUSHIPAN))

    ClaudeInvoiceExtractor().extract_pages([(jpeg("a"), "1/a.jpg"), (jpeg("b"), "1/b.jpg")])

    content = client.sent["messages"][0]["content"]
    assert [block["type"] for block in content] == ["text", "image", "text", "image", "text"]
    assert content[0]["text"] == "Page 1 of 2:"
    assert content[2]["text"] == "Page 2 of 2:"
    assert "2 pages are one invoice" in content[4]["text"]
    assert "Several pages are one invoice" in client.sent["system"]
    # Room for every page's lines.
    assert client.sent["max_tokens"] == 32000


def test_a_reading_cut_off_before_its_last_line_is_refused(anthropic_client):
    """A draft missing the lines that did not fit would look complete."""
    anthropic_client(invoice(MUSHIPAN), stop_reason="max_tokens")

    with pytest.raises(ExtractionError, match="more lines than one reading can hold"):
        ClaudeInvoiceExtractor().extract(jpeg("long"), "1/long.jpg")


# --- the page: a first invoice received in one pass ----------------------------------------------


class Form(HTMLParser):
    """The apply form's fields as a browser would post them, left as the page fills them in."""

    def __init__(self):
        super().__init__()
        self.fields: dict[str, str] = {}
        self._select: str | None = None
        self._in_form = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self._in_form = "/apply" in (a.get("action") or "")
        if not self._in_form or "disabled" in a:
            return
        if tag == "input" and a.get("name"):
            if a.get("type") == "checkbox":
                if "checked" in a:
                    self.fields[a["name"]] = a.get("value") or "on"
            else:
                self.fields[a["name"]] = a.get("value") or ""
        elif tag == "select":
            self._select = a.get("name")
        elif tag == "option" and self._select and "selected" in a:
            self.fields[self._select] = a.get("value") or ""

    def handle_endtag(self, tag):
        if tag == "select":
            self._select = None
        elif tag == "form":
            self._in_form = False


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as test_client:
        test_client.post(
            "/signup",
            data={
                "accept_terms": "on",
                "business_name": "Corner",
                "email": "o@corner.test",
                "password": "a-good-password",
            },
        )
        confirm_email("o@corner.test")
        yield test_client


@pytest.fixture
def shop(client) -> int:
    with SessionLocal() as session:
        tenant = session.query(Tenant).one()
        place = Location(
            tenant_id=tenant.id, provider="demo", provider_location_id="l", name="Shop"
        )
        session.add(place)
        session.commit()
        return place.id


def test_a_first_invoice_with_an_empty_catalog_is_received_in_one_pass(client, shop):
    """C-71: every line is proposed as an item to verify; receiving the draft as the page fills
    it in makes the catalog and raises stock, without making a single item by hand."""
    posted = client.post(
        "/app/receiving",
        data={"location_id": shop},
        files=[
            ("photo", ("1.jpg", jpeg("first page"), "image/jpeg")),
            ("photo", ("2.jpg", jpeg("second page"), "image/jpeg")),
        ],
        follow_redirects=False,
    )
    document_id = int(posted.headers["location"].rsplit("/", 1)[1])
    with SessionLocal() as session:
        document = session.get(Document, document_id)
        assert len(document.more_pages) == 1
        parse_document(
            session,
            OrgContext.system(document.tenant_id),
            document_id,
            StubExtractor(invoice(MUSHIPAN, RAMEN)),
        )
        session.commit()

    page = client.get(f"/app/receiving/{document_id}")
    assert "2 new items" in page.text
    assert client.get(f"/app/receiving/{document_id}/image?page=2").content == jpeg("second page")
    assert client.get(f"/app/receiving/{document_id}/image?page=3").status_code == 404
    form = Form()
    form.feed(page.text)

    received = client.post(
        f"/app/receiving/{document_id}/apply", data=form.fields, follow_redirects=False
    )

    assert received.status_code == 303
    with SessionLocal() as session:
        stock = {row.name: row.qty_base for row in session.query(ItemLocation)}
        assert stock == {
            "KORIYAMA CHEESE MUSHIPAN COCOA": Decimal("48"),
            "NSS CUP RAMEN BISTRO SICHUAN CHKN": Decimal("10"),
        }


def test_a_refused_draft_comes_back_with_what_was_typed(client, shop):
    posted = client.post(
        "/app/receiving",
        data={"location_id": shop},
        files={"photo": ("1.jpg", jpeg("one page"), "image/jpeg")},
        follow_redirects=False,
    )
    document_id = int(posted.headers["location"].rsplit("/", 1)[1])
    with SessionLocal() as session:
        parse_document(
            session,
            OrgContext.system(session.get(Document, document_id).tenant_id),
            document_id,
            StubExtractor(invoice(RAMEN)),
        )
        session.commit()
        line_id = session.get(Document, document_id).lines[0].id
    form = Form()
    form.feed(client.get(f"/app/receiving/{document_id}").text)
    form.fields[f"line_{line_id}_accepted"] = "7"

    refused = client.post(f"/app/receiving/{document_id}/apply", data=form.fields)

    assert refused.status_code == 422
    assert "Say why part of the delivery was not accepted." in refused.text
    assert 'value="7"' in refused.text
    # T4.13: the alert names the line, and each field its product, as a screen reader reads them.
    assert "<li>NSS CUP RAMEN BISTRO SICHUAN CHKN 6/3.1Z: Say why" in refused.text
    assert (
        'aria-label="NSS CUP RAMEN BISTRO SICHUAN CHKN 6/3.1Z: kept, blank if the same"'
        in refused.text
    )
    assert f'aria-describedby="line_{line_id}_problem"' in refused.text
    with SessionLocal() as session:
        assert session.query(InventoryItem).count() == 0
        assert session.get(Document, document_id).status is not DocumentStatus.APPLIED
