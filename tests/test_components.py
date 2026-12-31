"""FE-5 (ADR-0106): the component library in app/web/templates/components/.

Each macro is checked against a piece of markup a page wrote by hand before FE-6: the hand markup
and the macro call render to the same HTML for the same values, character for character once
whitespace is collapsed, so moving a page onto a macro changed nothing on screen. Since FE-6 the
page holds the case's own macro call in place of the markup.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
from jinja2 import nodes
from markupsafe import Markup

from app.access.permissions import PERMISSIONS
from app.web.templating import templates

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "app" / "web" / "templates"
STATIC_CSS = ROOT / "app" / "web" / "static" / "css"
COMPONENTS = TEMPLATES / "components"
MODULES = ("actions", "forms", "feedback", "data", "structure", "icons", "legal_page")
IMPORTS = "".join(f'{{% import "components/{m}.html" as {m} %}}' for m in MODULES)
TOKEN = "a-session-form-token"
REQUEST = NS(session={"csrf": TOKEN})


def squeeze(html: str) -> str:
    """Whitespace collapsed, and none kept between tags."""
    return re.sub(r">\s+<", "><", re.sub(r"\s+", " ", html)).strip()


def render(source: str, values: dict) -> str:
    return templates.env.from_string(source).render({"request": REQUEST, **values})


DRAWINGS = {
    "info": '<circle cx="10" cy="10" r="7.2"/><path d="M10 9v4.6"/>'
    '<circle cx="10" cy="6.6" r=".6" fill="currentColor"/>',
    "ok": '<path d="M4.5 10.5l3.5 3.5L15.5 6"/>',
    "error": '<path d="M10 2.2L17.8 10 10 17.8 2.2 10Z"/><path d="M10 6.6v4.2"/>'
    '<circle cx="10" cy="13.3" r=".6" fill="currentColor"/>',
    "back": '<path d="M16 10H4.5"/><path d="M9 5.5L4.5 10 9 14.5"/>',
    "warn": '<path d="M10 3.2L17.6 16.5H2.4Z"/><path d="M10 8.2v3.6"/>'
    '<circle cx="10" cy="14" r=".6" fill="currentColor"/>',
    "chevron": '<path d="M8 5l5 5-5 5"/>',
    "minus": '<path d="M4.5 10h11"/>',
    "plus": '<path d="M4.5 10h11M10 4.5v11"/>',
    "close": '<path d="M5.5 5.5l9 9"/><path d="M14.5 5.5l-9 9"/>',
}


def icon_markup(name: str, size: int = 18) -> str:
    return (
        f'<svg class="icon" width="{size}" height="{size}" viewBox="0 0 20 20" aria-hidden="true"'
        ' focusable="false" fill="none" stroke="currentColor" stroke-width="1.5"'
        f' stroke-linecap="round" stroke-linejoin="round">{DRAWINGS[name]}</svg>'
    )


def _at(path: str) -> NS:
    """A request for this page by someone whose role allows everything."""
    return NS(session={"csrf": TOKEN}, url=NS(path=path), state=NS(permissions=set(PERMISSIONS)))


def _supporting() -> NS:
    until = datetime(2026, 12, 27, 20, 40, tzinfo=UTC)
    return NS(session={"csrf": TOKEN}, state=NS(support=NS(expires_at=until)))


@dataclass(frozen=True)
class Case:
    macro: str  # module.name
    page: str  # the template the markup is taken from
    markup: str  # as that page writes it
    call: str  # the same thing through the macro
    values: list[dict] = field(default_factory=lambda: [{}])


EXPIRING = NS(name="Oat milk & cream")
BATCH = NS(id=7, expires_on=date(2026, 12, 9))
DRAFT = (
    '<div class="pub-draft"><div class="notice warn">'
    + icon_markup("warn")
    + '<div class="body">Draft &mdash; not in effect until it is published.</div></div></div>'
)
CONTENTS = (
    '<ol class="pub-index"><li><a href="#who">Who we are</a></li>'
    '<li><a href="#data">Yours &amp; ours</a></li></ol>'
)

CASES = [
    Case(
        "actions.button",
        "app/alert_settings.html",
        '<button class="btn" type="submit">Save</button>',
        '{{ actions.button("Save") }}',
    ),
    Case(
        "actions.button",
        "app/supplier.html",
        '<button class="btn secondary" type="submit">Save</button>',
        '{{ actions.button("Save", "secondary") }}',
    ),
    Case(
        "actions.button",
        "app/count_session.html",
        '<button class="btn" type="submit" data-confirm="Post this count? Differences become'
        ' stock movements.">Post count</button>',
        '{{ actions.button("Post count", attrs={"data-confirm": "Post this count? Differences'
        ' become stock movements."}) }}',
    ),
    Case(
        "actions.button",
        "app/expiring.html",
        '<button class="btn small secondary" type="submit" title="Log what this lot holds as'
        ' waste" aria-label="Dispose of the {{ item.name }} dated'
        " {{ p.batch.expires_on.strftime('%d %b %Y') }}\">Dispose</button>",
        '{{ actions.button("Dispose", "secondary", "small", attrs={"title": "Log what this lot'
        ' holds as waste", "aria-label": "Dispose of the " ~ item.name ~ " dated "'
        " ~ p.batch.expires_on.strftime('%d %b %Y')}) }}",
        [{"item": EXPIRING, "p": NS(batch=BATCH)}],
    ),
    Case(
        "actions.link_button",
        "app/dashboard.html",
        '<a class="btn small secondary" href="/app/catalog/new">Add item</a>',
        '{{ actions.link_button("/app/catalog/new", "Add item", "secondary", "small") }}',
    ),
    Case(
        "actions.link_button",
        "app/connection.html",
        '<a class="btn small" href="/connect/square">{% if connection %}Reconnect{% else %}Connect'
        "{% endif %} {{ provider }}</a>",
        '{{ actions.link_button("/connect/square", ("Reconnect" if connection else "Connect")'
        ' ~ " " ~ provider, size="small") }}',
        [{"connection": None, "provider": "Square"}, {"connection": 1, "provider": "Square"}],
    ),
    Case(
        "actions.post_form",
        "app/expiring.html",
        """<form method="post" action="/app/expiring/{{ p.batch.id }}/dispose"
              data-confirm="Throw away what this lot still holds? It is logged as waste.">{{ csrf_field(request) }}
          <button class="btn small secondary" type="submit" title="Log what this lot holds as waste" aria-label="Dispose of the {{ item.name }} dated {{ p.batch.expires_on.strftime('%d %b %Y') }}">Dispose</button>
        </form>""",
        """{% call actions.post_form(request, "/app/expiring/" ~ p.batch.id ~ "/dispose",
              confirm="Throw away what this lot still holds? It is logged as waste.") %}
        {{ actions.button("Dispose", "secondary", "small", attrs={"title": "Log what this lot holds as waste", "aria-label": "Dispose of the " ~ item.name ~ " dated " ~ p.batch.expires_on.strftime('%d %b %Y')}) }}
        {% endcall %}""",
        [{"item": EXPIRING, "p": NS(batch=BATCH)}],
    ),
    Case(
        "actions.post_form",
        "app/mappings.html",
        """<form method="post" action="/app/mappings/modifiers/{{ external.id }}" class="inline-form">{{ csrf_field(request) }}
          <select name="modifier_id" aria-label="Modifier for {{ external.name }}">
            <option value="">Not mapped</option>
            {% for m in own_modifiers %}<option value="{{ m.id }}"{% if target and target.id == m.id %} selected{% endif %}>{{ m.name }}</option>{% endfor %}
          </select>
          <button class="btn small secondary" type="submit">Save</button>
        </form>""",
        """{% call actions.post_form(request, "/app/mappings/modifiers/" ~ external.id, classes="inline-form") %}
          <select name="modifier_id" aria-label="Modifier for {{ external.name }}">
            <option value="">Not mapped</option>
            {% for m in own_modifiers %}<option value="{{ m.id }}"{% if target and target.id == m.id %} selected{% endif %}>{{ m.name }}</option>{% endfor %}
          </select>
          {{ actions.button("Save", "secondary", "small") }}
        {% endcall %}""",
        [
            {
                "external": NS(id=3, name="Extra shot"),
                "own_modifiers": [NS(id=1, name="Oat"), NS(id=2, name="Shot")],
                "target": NS(id=2),
            }
        ],
    ),
    Case(
        "forms.field",
        "founder/signup_links.html",
        """<div class="field">
      <label for="email">Their email address</label>
      <input id="email" name="email" type="email" value="{{ email or '' }}" required{% if not made %} autofocus{% endif %} class="input" autocomplete="off"{% if error %} aria-invalid="true"{% endif %}>
    </div>""",
        """{{ forms.field("Their email address", "email", type="email", value=email or "", required=true,
              autofocus=not made, attrs={"class": "input", "autocomplete": "off",
              "aria-invalid": "true" if error else none}) }}""",
        [{"email": None}, {"email": 'a"b@example.test', "error": "No.", "made": True}],
    ),
    Case(
        "forms.password_field",
        "auth/accept_invitation.html",
        """<div class="field">
          <label for="password">Choose a password</label>
          <div class="reveal"><input id="password" name="password" type="password" class="input" autocomplete="new-password" minlength="{{ min_password }}" aria-describedby="password-rule"{% if error %} aria-invalid="true"{% endif %} required autofocus><button type="button" aria-controls="password" aria-label="Show password" hidden>Show</button></div>
          <p class="hint" id="password-rule">At least {{ min_password }} characters.</p>
        </div>""",
        """{{ forms.password_field("Choose a password", autocomplete="new-password",
              minlength=min_password, autofocus=true, invalid=error) }}""",
        [{"min_password": 10}, {"min_password": 10, "error": "Too short."}],
    ),
    Case(
        "forms.password_field",
        "auth/accept_invitation.html",
        """<div class="field">
          <label for="password">Your Vontry password</label>
          <div class="reveal"><input id="password" name="password" type="password" class="input" autocomplete="current-password" required autofocus><button type="button" aria-controls="password" aria-label="Show password" hidden>Show</button></div>
        </div>""",
        """{{ forms.password_field("Your Vontry password", autofocus=true, invalid=error) }}""",
    ),
    Case(
        "forms.quantity_field",
        "app/opening_count.html",
        """<div class="qty"><button class="step" type="button" aria-label="One less: Oat milk counted" data-step="-1" hidden>"""
        + icon_markup("minus", 16)
        + """</button><label class="box"><input id="qty_{{ item.id }}" name="qty_{{ item.id }}" value="{{ typed[0] }}" aria-label="Oat milk counted"{% if wrong %} aria-invalid="true" aria-describedby="why_7"{% endif %} inputmode="decimal" autocomplete="off">{% if not item.packages %}<span class="unit">L</span>{% endif %}</label><button class="step" type="button" aria-label="One more: Oat milk counted" data-step="1" hidden>"""
        + icon_markup("plus", 16)
        + """</button></div>{% if item.packages %}<select class="input select" name="unit_7" aria-label="Unit for Oat milk counted"><option value="">L</option><option value="case"{% if typed[1] == "case" %} selected{% endif %}>case</option></select>{% endif %}""",
        """{{ forms.quantity_field("qty_" ~ item.id, item.name ~ " counted", item.display_unit|unit,
              value=typed[0], packages=item.packages, unit_name="unit_" ~ item.id, chosen=typed[1],
              invalid=wrong, described_by=("why_" ~ item.id) if wrong else none) }}""",
        [
            {"item": NS(id=7, name="Oat milk", display_unit="l", packages=[]), "typed": ("", "")},
            {
                "item": NS(id=7, name="Oat milk", display_unit="l", packages=[NS(name="case")]),
                "typed": ("two", "case"),
                "wrong": True,
            },
        ],
    ),
    Case(
        "forms.select_field",
        "app/alert_settings.html",
        """<div class="field"><label for="digest_hour">Send the alert email</label>
      <select id="digest_hour" name="digest_hour"><option value=""{% if settings.digest_hour is none %} selected{% endif %}>As soon as something is found</option>{% for h in range(24) %}<option value="{{ h }}"{% if settings.digest_hour == h %} selected{% endif %}>Once a day at {{ "%02d:00"|format(h) }}</option>{% endfor %}</select>
    </div>""",
        """{% call forms.select_field("Send the alert email", "digest_hour") %}<option value=""{% if settings.digest_hour is none %} selected{% endif %}>As soon as something is found</option>{% for h in range(24) %}<option value="{{ h }}"{% if settings.digest_hour == h %} selected{% endif %}>Once a day at {{ "%02d:00"|format(h) }}</option>{% endfor %}{% endcall %}""",
        [{"settings": NS(digest_hour=None)}, {"settings": NS(digest_hour=7)}],
    ),
    Case(
        "forms.textarea_field",
        "app/supplier.html",
        """<div class="field"><label for="notes">Notes</label><textarea id="notes" name="notes"{% if not manage %} disabled{% endif %}>{{ supplier.notes or '' }}</textarea></div>""",
        """{{ forms.textarea_field("Notes", "notes", value=supplier.notes or '',
              disabled=not manage) }}""",
        [
            {"manage": True, "supplier": NS(notes="Calls <before> 9")},
            {"manage": False, "supplier": NS(notes=None)},
        ],
    ),
    Case(
        "forms.textarea_field",
        "app/catalog_item.html",
        """<div class="field">
    <label for="notes">Notes</label>
    <textarea id="notes" name="notes" rows="2">{{ item.notes or '' }}</textarea>
  </div>""",
        """{{ forms.textarea_field("Notes", "notes", value=item.notes or '', rows=2) }}""",
        [{"item": NS(notes="Keep cold")}],
    ),
    Case(
        "forms.checkbox",
        "app/catalog.html",
        '<label class="small"><input type="checkbox" name="low" value="1"{% if filters.low %}'
        " checked{% endif %}> Low stock</label>",
        '{{ forms.checkbox("Low stock", "low", "1", checked=filters.low) }}',
        [{"filters": NS(low=True)}, {"filters": NS(low=False)}],
    ),
    Case(
        "forms.fieldset",
        "app/supplier.html",
        """<fieldset class="field"><legend>Delivery days</legend>{% for day in weekdays %}<label class="small u-mr-2"><input type="checkbox" name="delivery_days" value="{{ day }}"{% if day in chosen_days %} checked{% endif %}{% if not manage %} disabled{% endif %}> {{ day|capitalize }}</label>{% endfor %}</fieldset>""",
        """{% call forms.fieldset("Delivery days") %}{% for day in weekdays %}<label class="small u-mr-2"><input type="checkbox" name="delivery_days" value="{{ day }}"{% if day in chosen_days %} checked{% endif %}{% if not manage %} disabled{% endif %}> {{ day|capitalize }}</label>{% endfor %}{% endcall %}""",
        [{"weekdays": ["mon", "tue"], "chosen_days": ["tue"], "manage": False}],
    ),
    Case(
        "feedback.notice",
        "app/exports.html",
        '{% if message %}<div class="notice" role="status">'
        + icon_markup("info")
        + '<div class="body">{{ message }}</div></div>{% endif %}',
        '{% if message %}{% call feedback.notice(role="status") %}{{ message }}{% endcall %}'
        "{% endif %}",
        [{"message": "Your export is being prepared."}, {"message": None}],
    ),
    Case(
        "feedback.notice",
        "app/batch.html",
        '<div class="notice error">'
        + icon_markup("error")
        + '<div class="body">Enter the quantity you counted, zero or more.</div></div>',
        '{% call feedback.notice("error") %}Enter the quantity you counted, zero or more.'
        "{% endcall %}",
    ),
    Case(
        "feedback.flash",
        "app/alert_settings.html",
        '{% if message %}{% if message.kind == \'error\' %}<div class="notice error" role="alert">'
        + icon_markup("error")
        + '{% else %}<div class="notice ok" role="status">'
        + icon_markup("ok")
        + '{% endif %}<div class="body">{{ message.message }}</div></div>{% endif %}',
        "{{ feedback.flash(message) }}",
        [
            {"message": None},
            {"message": NS(kind="ok", message="Saved.")},
            {"message": NS(kind="error", message="Enter <a> number.")},
        ],
    ),
    Case(
        "feedback.banner",
        "partials/shared/session_notices.html",
        '<div class="notice banner">'
        + icon_markup("info")
        + '<div class="body">Vontry support, read-only, until {{ request.state.support.expires_at'
        '|local("%H:%M %Z") }}.</div><div class="act">{{ leave }}</div></div>',
        "{% call feedback.banner(action=leave) %}Vontry support, read-only, until"
        ' {{ request.state.support.expires_at|local("%H:%M %Z") }}.{% endcall %}',
        [{"leave": "a button", "request": _supporting()}],
    ),
    Case(
        "feedback.status_pill",
        "app/catalog.html",
        '<span class="pill expired">inactive</span>',
        '{{ feedback.status_pill("expired", "inactive") }}',
    ),
    Case(
        "feedback.empty_state",
        "app/reports.html",
        '<p class="muted">Nothing left stock in this period.</p>',
        '{{ feedback.empty_state("Nothing left stock in this period.") }}',
    ),
    Case(
        "data.data_table",
        "app/alert_settings.html",
        """<div class="table-wrap">
<table>
  <thead><tr><th>Person</th><th>Role</th><th>Inventory alerts</th><th>Expiration alerts</th><th>Weekly summary</th></tr></thead>
  <tbody>{% for p in people %}<tr><td>{{ p.email }}</td><td class="small">{{ p.role|replace("_", " ")|capitalize }}</td><td class="small">{{ "Yes" if p.stock else "No" }}</td><td class="small">{{ "Yes" if p.expiry else "No" }}</td><td class="small">{{ "Yes" if p.weekly else "No" }}</td></tr>{% endfor %}</tbody>
</table>
</div>""",
        """{% call data.data_table() %}
  <thead><tr><th>Person</th><th>Role</th><th>Inventory alerts</th><th>Expiration alerts</th><th>Weekly summary</th></tr></thead>
  <tbody>{% for p in people %}<tr><td>{{ p.email }}</td><td class="small">{{ p.role|replace("_", " ")|capitalize }}</td><td class="small">{{ "Yes" if p.stock else "No" }}</td><td class="small">{{ "Yes" if p.expiry else "No" }}</td><td class="small">{{ "Yes" if p.weekly else "No" }}</td></tr>{% endfor %}</tbody>
{% endcall %}""",
        [{"people": [NS(email="o@x.test", role="owner", stock=True, expiry=False, weekly=True)]}],
    ),
    Case(
        "data.stat",
        "app/count_session.html",
        '<div class="card"><div class="stat-label">Items counted</div><div class="stat">'
        "{{ totals.lines }}</div></div>",
        '{{ data.stat("Items counted", totals.lines) }}',
        [{"totals": NS(lines=12)}],
    ),
    Case(
        "data.stat",
        "app/dashboard.html",
        """<div class="card">
    <div class="stat-label">Stock on hand</div>
    <div class="stat">{{ stock_value.total_cents|money(currency) }}</div>
    <div class="small muted">At {{ stock_value.basis }}{% if stock_value.without_cost %}; {{ stock_value.without_cost|length }} held without a cost{% endif %}.{% if can(request, "reports.financial") %} <a href="/app/valuation">Detail</a>{% endif %}</div>
  </div>""",
        """{% call data.stat("Stock on hand", stock_value.total_cents|money(currency)) %}
    <div class="small muted">At {{ stock_value.basis }}{% if stock_value.without_cost %}; {{ stock_value.without_cost|length }} held without a cost{% endif %}.{% if can(request, "reports.financial") %} <a href="/app/valuation">Detail</a>{% endif %}</div>
  {% endcall %}""",
        [
            {
                "stock_value": NS(total_cents=123456, basis="current cost", without_cost=[1]),
                "currency": "USD",
                "can": lambda request, key: True,
            }
        ],
    ),
    Case(
        "structure.page_header",
        "app/audit.html",
        '<div class="page-head"><div class="titles"><a class="back" href="/app/settings">'
        + icon_markup("back", 16)
        + """Settings</a><h1>Business history</h1><p class="where">Every change to {% if business_wide %}the business settings, locations, team, connections and plan{% else %}your locations{% endif %}: who made it, when, and what it was before. Nothing here can be edited or removed.</p></div></div>""",
        """{% set lede %}Every change to {% if business_wide %}the business settings, locations, team, connections and plan{% else %}your locations{% endif %}: who made it, when, and what it was before. Nothing here can be edited or removed.{% endset %}
{{ structure.page_header(request, "Business history", lede, "/app/settings", "Settings") }}""",
        [{"business_wide": wide, "request": _at("/app/audit")} for wide in (True, False)],
    ),
    Case(
        "structure.page_header",
        "app/product.html",
        '<div class="page-head"><div class="titles"><a class="back" href="/app/products">'
        + icon_markup("back", 16)
        + """Products</a><h1>{{ product.name }}{% if not product.is_active %} <span class="pill info">inactive</span>{% endif %}</h1></div></div>""",
        """{% set title %}{{ product.name }}{% if not product.is_active %} {{ feedback.status_pill("info", "inactive") }}{% endif %}{% endset %}
{{ structure.page_header(request, title, back_href="/app/products", back_label="Products") }}""",
        [
            {
                "product": NS(name="Flat <white>", is_active=False),
                "request": _at("/app/products/7"),
            }
        ],
    ),
    Case(
        "structure.page_header",
        "app/waste.html",
        '<div class="page-head"><div class="titles"><span class="eyebrow">Use · Waste</span>'
        "<h1>Waste</h1></div></div>",
        '{{ structure.page_header(request, "Waste") }}',
        [{"request": _at("/app/waste")}],
    ),
    Case(
        "structure.page_header",
        "app/counts.html",
        '<div class="page-head"><div class="titles"><span class="eyebrow">Stock · Counts</span>'
        '<h1>Counts</h1></div><div class="actions">'
        '<a class="btn secondary" href="/app/scan">Scan</a></div></div>',
        '{% call structure.page_header(request, "Counts") %}'
        '{{ actions.link_button("/app/scan", "Scan", "secondary") }}{% endcall %}',
        [{"request": _at("/app/counts")}],
    ),
    Case(
        "structure.plain_header",
        "auth/login.html",
        "<h1>Log in</h1>",
        '{{ structure.plain_header("Log in") }}',
    ),
    Case(
        "icons.icon",
        "partials/app/phone_nav.html",
        icon_markup("close", 20),
        '{{ icons.icon("close", 20) }}',
    ),
    Case(
        "legal_page.draft",
        "marketing/subprocessors.html",
        DRAFT,
        "{{ legal_page.draft() }}",
    ),
    Case(
        "legal_page.document",
        "marketing/privacy.html",
        '<div class="pub-head"><p class="pub-label">Legal</p><h1>Privacy Policy</h1>'
        '<p class="pub-lede">Last updated {{ legal.updated }}.</p></div>'
        + DRAFT
        + '<div class="pub-doc"><nav class="pub-contents" aria-label="Contents"><p>Contents</p>'
        + CONTENTS
        + '</nav><details class="disclosure"><summary>Contents<span class="chev">'
        + icon_markup("chevron", 16)
        + '</span></summary><nav aria-label="Contents">'
        + CONTENTS
        + '</nav></details><div class="pub-text">{{ text }}</div></div>',
        '{{ legal_page.document("Privacy Policy", legal.updated, text) }}',
        [
            {
                "legal": NS(updated="10 December 2026"),
                "text": Markup(
                    '<h2 id="who">Who we are</h2><p>Us.</p><h2 id="data">Yours &amp; ours</h2>'
                ),
            }
        ],
    ),
    Case(
        "structure.card",
        "app/counts.html",
        '<div class="card"><p class="u-m-0">No counts yet.</p></div>',
        '{% call structure.card() %}<p class="u-m-0">No counts yet.</p>{% endcall %}',
    ),
]


def _id(case: Case) -> str:
    return f"{case.macro}@{case.page}"


@pytest.mark.parametrize("case", CASES, ids=_id)
def test_the_markup_is_written_so_in_its_page(case):
    page = squeeze((TEMPLATES / case.page).read_text(encoding="utf-8"))
    assert squeeze(case.call) in page


@pytest.mark.parametrize("case", CASES, ids=_id)
def test_the_macro_writes_the_markup_it_replaces(case):
    for values in case.values:
        assert squeeze(render(IMPORTS + case.call, values)) == squeeze(
            render(case.markup, values)
        ), values


def macros() -> set[str]:
    found = set()
    for module in MODULES:
        source = (COMPONENTS / f"{module}.html").read_text(encoding="utf-8")
        tree = templates.env.parse(source)
        found |= {f"{module}.{macro.name}" for macro in tree.find_all(nodes.Macro)}
    return found


def test_every_macro_is_checked_against_a_page():
    assert macros() == {case.macro for case in CASES}
    assert sorted(p.stem for p in COMPONENTS.glob("*.html")) == sorted(MODULES)


@pytest.mark.parametrize("module", MODULES)
def test_components_hold_no_style_script_handler_or_access_check(module):
    text = (COMPONENTS / f"{module}.html").read_text(encoding="utf-8")
    source = re.sub(r"{#.*?#}", "", text, flags=re.DOTALL)  # the code, not its documentation
    assert "style=" not in text and "<style" not in text
    assert "<script" not in source and "javascript:" not in source
    assert not re.search(r"\son[a-z]+\s*=", source), "an inline handler (CSP)"
    assert "can(" not in source, "access checks stay in the page"
    assert "with context" not in source and "extends" not in source
    for tag in re.findall(r"<form\b[^>]*>", source):
        assert "{%" not in tag, "the CSRF test cannot read a form tag with statements in it"


def test_a_card_takes_the_classes_pages_give_it():
    made = render(IMPORTS + '{% call structure.card("l-measure-md") %}x{% endcall %}', {})
    assert made == '<div class="card l-measure-md">x</div>'
    call = '{% call structure.card("l-measure-md") %}'
    assert call in (TEMPLATES / "founder/console.html").read_text("utf-8")


def test_a_posted_form_carries_the_session_token_first():
    html = render(
        IMPORTS + '{% call actions.post_form(request, "/x", confirm="Sure?") %}'
        '{{ actions.button("Go") }}{% endcall %}',
        {},
    )
    tag = re.search(r'<form\b[^>]*\bmethod="post"[^>]*>', html)
    assert tag and tag.group(0) == '<form method="post" action="/x" data-confirm="Sure?">'
    assert html[tag.end() :].startswith(f'<input type="hidden" name="csrf_token" value="{TOKEN}">')


def test_values_are_escaped_and_empty_options_left_out():
    html = render(
        IMPORTS + '{{ actions.link_button(href, label) }}{{ actions.button("Go", attrs=a) }}',
        {"href": '/x?"y"', "label": "<b>", "a": {"aria-label": 'Say "hi"', "title": None}},
    )
    assert html == (
        '<a class="btn" href="/x?&#34;y&#34;">&lt;b&gt;</a>'
        '<button class="btn" type="submit" aria-label="Say &#34;hi&#34;">Go</button>'
    )


def test_every_field_names_its_control():
    html = render(
        IMPORTS
        + '{{ forms.field("Name", "name") }}{{ forms.field("Code", "code", id="c2") }}'
        + '{% call forms.select_field("Place", "location_id") %}{% endcall %}'
        + '{{ forms.textarea_field("Notes", "notes") }}',
        {},
    )
    labels = re.findall(r'<label for="([^"]+)">', html)
    ids = re.findall(r'<(?:input|select|textarea) id="([^"]+)"', html)
    assert labels == ids == ["name", "c2", "location_id", "notes"]
    assert 'name="code"' in html and "required" not in html and "autofocus" not in html


def test_messages_are_announced_by_their_kind():
    """UX-01, T4.13: an error is an alert, anything else a status, and the words are shown."""
    for kind, role in (("error", "alert"), ("ok", "status"), ("warn", "status")):
        html = render(IMPORTS + "{{ feedback.flash(m) }}", {"m": NS(kind=kind, message="Done")})
        assert f'role="{role}"' in html and ">Done</div>" in html
    assert render(IMPORTS + "{{ feedback.flash(none) }}", {}) == ""
    assert 'role="alert"' in render(
        IMPORTS + '{% call feedback.notice("error", "alert") %}x{% endcall %}', {}
    )


def test_a_gallery_of_every_component_for_review():
    """Not served: written to var/components.html with the application's stylesheet."""
    sheets = (  # layouts/_document.html's order
        "tokens/brand",
        "tokens/semantic",
        "base",
        "layout",
        "components",
        "surfaces/app",
        "utilities",
    )
    css = "<style>" + "".join((STATIC_CSS / f"{n}.css").read_text("utf-8") for n in sheets)
    css += "</style>"
    sections = []
    for case in CASES:
        html = render(IMPORTS + case.call, case.values[-1])
        source = case.call.replace("&", "&amp;").replace("<", "&lt;")
        sections.append(f"<h2>{case.macro}</h2><pre>{source}</pre>{html}")
    out = ROOT / "var" / "components.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(
        f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>Components</title>"
        f"{css}<style>pre {{ white-space: pre-wrap; }}</style></head><body><main class='wrap'><h1>Components (FE-5)</h1>"
        + "".join(sections)
        + "</main></body></html>",
        encoding="utf-8",
    )
    assert out.stat().st_size > 1000
