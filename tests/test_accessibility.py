"""T4.13: accessibility of every page the app serves (UX-01, UX-03, UX-06; WCAG 2.1 AA).

Each HTML page, rendered for an Owner of a business with one of everything, is checked for what
a screen reader and a keyboard need: a page language, one page heading, a name for every form
field, button and link, alt text on images, and unique ids. The checks need no browser; the
manual keyboard and screen-reader pass on Employee workflows is recorded in GATE_REVIEWS.
"""

from __future__ import annotations

from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import Membership, Tenant, User
from app.security import hash_password
from app.web.templating import templates
from tests.test_async_correctness import api_routes
from tests.test_audit import corner  # noqa: F401  (the fixture, by name)
from tests.test_founder import _open, founder  # noqa: F401
from tests.test_isolation import CASES, PATH_ROWS, world  # noqa: F401  (the fixture, by name)

FIELDS = {"input", "select", "textarea"}
UNLABELLED_TYPES = {"hidden", "submit", "button", "reset", "image"}
REPEATS = 2  # a page's two copies of one action (top and bottom) are fine; a row's are not


class Page(HTMLParser):
    """Collects what the checks look at, with the text inside each element that needs a name."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.h1 = 0
        self.ids: list[str] = []
        self.labels_for: set[str] = set()
        self.fields: list[dict] = []
        self.images: list[dict] = []
        self.named: list[dict] = []  # buttons and links, with their text
        self.pills: list[dict] = []  # status pills: colour must come with words (UX-06)
        self._label_depth = 0
        self._open: list[dict] = []

    def handle_starttag(self, tag, attrs):
        a = {key: (value or "") for key, value in attrs}
        if tag == "html":
            self.lang = a.get("lang")
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "h1":
            self.h1 += 1
        if tag == "label":
            self._label_depth += 1
            if a.get("for"):
                self.labels_for.add(a["for"])
        if tag in FIELDS and a.get("type", "text") not in UNLABELLED_TYPES:
            self.fields.append(a | {"_tag": tag, "_in_label": self._label_depth > 0})
        if tag == "img":
            self.images.append(a)
        if tag in ("button", "a"):
            entry = a | {"_tag": tag, "_text": ""}
            self.named.append(entry)
            self._open.append(entry)
        if tag == "span" and "pill" in a.get("class", "").split():
            entry = a | {"_tag": "pill", "_text": ""}
            self.pills.append(entry)
            self._open.append(entry)
        if tag == "input" and a.get("type") in ("submit", "button") and not a.get("value"):
            self.named.append(a | {"_tag": "input", "_text": ""})

    def handle_endtag(self, tag):
        if tag == "label" and self._label_depth:
            self._label_depth -= 1
        if (
            tag in ("button", "a", "span")
            and self._open
            and self._open[-1]["_tag"]
            in (
                tag,
                "pill" if tag == "span" else tag,
            )
        ):
            self._open.pop()

    def handle_data(self, data):
        for entry in self._open:
            entry["_text"] += data


def problems(html: str) -> list[str]:
    page = Page()
    page.feed(html)
    found = []
    if not page.lang:
        found.append("the page has no language (<html lang>)")
    if page.h1 != 1:
        found.append(f"{page.h1} page headings (<h1>), not one")
    duplicates = {i for i in page.ids if page.ids.count(i) > 1}
    if duplicates:
        found.append(f"ids used twice: {sorted(duplicates)}")
    for field in page.fields:
        named = (
            field["_in_label"]
            or field.get("aria-label")
            or field.get("aria-labelledby")
            or (field.get("id") and field["id"] in page.labels_for)
            or field.get("title")
        )
        if not named:
            found.append(f"a {field['_tag']} named {field.get('name', '?')!r} has no label")
    for image in page.images:
        if "alt" not in image:
            found.append(f"an image without alt text: {image.get('src', '?')}")
    for entry in page.named:
        if not (entry["_text"].strip() or entry.get("aria-label") or entry.get("title")):
            found.append(
                f"a {entry['_tag']} with no name: {entry.get('href') or entry.get('name') or '?'}"
            )
    for pill in page.pills:
        if not pill["_text"].strip():
            found.append(f"a status pill with colour and no words: {pill.get('class')}")
    # The keyboard pass (T4.13): a list of rows each with its own "Void" or "Save" reads as the
    # same button over and over; each names its row (aria-label), so a screen reader can tell.
    buttons = [
        " ".join((entry.get("aria-label") or entry["_text"]).split())
        for entry in page.named
        if entry["_tag"] in ("button", "input")
    ]
    repeated = sorted({name for name in buttons if buttons.count(name) > REPEATS})
    if repeated:
        found.append(f"buttons that share one name more than {REPEATS} times: {repeated}")
    return found


def audit(client, ids) -> tuple[int, dict[str, list[str]]]:
    report = {}
    checked = 0
    for route in api_routes(app.routes):
        if "GET" not in route.methods or route.path.startswith(("/founder", "/static")):
            continue
        try:
            url = route.path.format(**{name: ids[row] for name, row in PATH_ROWS.items()})
        except KeyError:
            continue
        case = CASES.get(("GET", route.path), lambda ids: {})(ids)
        response = client.get(url, follow_redirects=False, **case)
        if response.status_code != 200 or "text/html" not in response.headers.get(
            "content-type", ""
        ):
            continue
        checked += 1
        found = problems(response.text)
        if found:
            report[route.path] = found
    return checked, report


def _report(report: dict[str, list[str]]) -> str:
    return "\n".join(f"{path}: {issue}" for path, issues in report.items() for issue in issues)


def test_every_page_an_employee_sees_meets_the_checks(world):
    """UX-01: the Employee's own screens (the floor, waste, counts, receiving) as they see them."""
    _client, mine, _theirs = world
    with SessionLocal() as db:
        tenant_id = db.get(Membership, mine["membership"]).tenant_id
        user = User(
            email="eve@rosewood.test",
            password_hash=hash_password("a-good-password"),
            email_verified_at=datetime.now(UTC),
        )
        db.add(user)
        db.flush()
        db.add(Membership(tenant_id=tenant_id, user_id=user.id, role="employee"))
        db.commit()
    with TestClient(app) as employee:
        employee.post("/login", data={"email": "eve@rosewood.test", "password": "a-good-password"})
        checked, report = audit(employee, mine)
    assert checked >= 10, f"only {checked} pages were checked"
    assert report == {}, _report(report)


def test_touch_screens_get_44px_controls():
    """UX-03: controls on a touch screen are at least 44px tall."""
    css = (Path(__file__).resolve().parent.parent / "app/web/templates/base.html").read_text(
        encoding="utf-8"
    )
    rule = css[css.index("@media (pointer: coarse)") :]
    rule = rule[: rule.index("}\n  }") + 1]
    assert "min-height: 44px" in rule and ".btn" in rule and "input" in rule


def test_every_page_an_owner_sees_meets_the_checks(world):
    client, mine, _theirs = world
    checked, report = audit(client, mine)
    assert checked >= 40, f"only {checked} pages were checked"
    assert report == {}, _report(report)


def test_every_page_of_the_founder_console_meets_the_checks(founder):  # noqa: F811
    """FE-1 (ADR-0106): the console was left out of the audit above; its pages join it before
    FE-4 moves them to their own layout."""
    pages = {"/founder/verify": founder.get("/founder/verify")}
    _open(founder)
    with SessionLocal() as db:
        business = db.scalars(select(Tenant).where(Tenant.name == "Corner Cafe")).one().id
    for path in (
        "/founder",
        "/founder?q=Corner",
        "/founder/health",
        f"/founder/tenants/{business}",
    ):
        pages[path] = founder.get(path)
    assert {path: r.status_code for path, r in pages.items()} == dict.fromkeys(pages, 200)
    report = {path: found for path, r in pages.items() if (found := problems(r.text))}
    assert report == {}, _report(report)


def test_messages_after_an_action_are_announced():
    """The keyboard pass (T4.13): a saved or refused action's message is a status or an alert,
    so a screen reader reads it on the page that follows."""
    root = Path(__file__).resolve().parent.parent / "app/web/templates"
    unannounced = [
        str(path.relative_to(root))
        for path in root.rglob("*.html")
        for line in path.read_text(encoding="utf-8").splitlines()
        if '{% if message %}<div class="notice' in line and "role=" not in line
    ]
    assert unannounced == []
    # The component pages move onto in FE-6 (ADR-0106) announces them the same way.
    flash = templates.env.from_string(
        '{% import "components/feedback.html" as feedback %}{{ feedback.flash(message) }}'
    )
    for kind, role in (("error", "alert"), ("ok", "status")):
        html = flash.render(message=SimpleNamespace(kind=kind, message="Saved"))
        assert f'role="{role}"' in html and ">Saved</div>" in html


def test_fields_show_where_the_keyboard_is():
    """The keyboard pass (T4.13): a field's focus ring is not taken away without another."""
    css = (Path(__file__).resolve().parent.parent / "app/web/templates/base.html").read_text(
        encoding="utf-8"
    )
    assert "input:focus-visible, select:focus-visible, textarea:focus-visible" in css
