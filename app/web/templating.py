"""Shared Jinja environment and display filters."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from functools import cache
from pathlib import Path

from fastapi.templating import Jinja2Templates
from jinja2 import pass_context
from jinja2.runtime import Context
from markupsafe import Markup

from app.config import get_settings
from app.entitlements import allows
from app.entitlements import state as entitlement_state
from app.transform.business_days import local_time
from app.units import (
    UNITS,
    UNITS_BY_DIMENSION,
    Dimension,
    format_amount,
    format_approx,
    format_change,
    format_qty,
    from_base,
    to_base,
)
from app.web.csrf import csrf_field, csrf_token
from app.web.navigation import current_business, navigation

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
STATIC_DIR = Path(__file__).resolve().parent / "static"


@dataclass(frozen=True)
class PublicSettings:
    """The only settings a template can reach. The full Settings object carries the Stripe,
    Square and storage secrets; a template must never be able to print them (S11)."""

    app_base_url: str
    support_email: str


def public_settings() -> PublicSettings:
    settings = get_settings()
    return PublicSettings(
        app_base_url=settings.app_base_url,
        support_email=settings.support_email,
    )


templates = Jinja2Templates(directory=str(TEMPLATE_DIR))


def versioned(root: Path, path: str) -> str:
    """`/static/<path>?v=<12 hex of its SHA-256>`; a path outside `root` or missing raises."""
    file = (root / path).resolve()
    if not file.is_relative_to(root.resolve()) or not file.is_file():
        raise FileNotFoundError(f"no static file {path!r} under {root}")
    return f"/static/{path}?v={hashlib.sha256(file.read_bytes()).hexdigest()[:12]}"


@cache
def asset_url(path: str) -> str:
    """BE-1 (ADR-0106): a URL that changes with the file, so no page meets stale CSS (N-6)."""
    return versioned(STATIC_DIR, path)


def money(cents: int | Decimal | None, currency: str = "USD") -> str:
    if cents is None:
        return "-"
    symbol = {"USD": "$", "GBP": "£", "EUR": "€"}.get(currency, "")
    return f"{symbol}{Decimal(cents) / 100:,.2f}"


def unit_label(code: str) -> str:
    """How a unit reads ("L" for "l"); a package name reads as itself."""
    return UNITS[code].label if code in UNITS else code


def num(value: Decimal | None) -> str:
    """An exact amount without trailing zeros: 6, 22712.4707, 0.5."""
    return "" if value is None else f"{Decimal(value).normalize():f}"


def qty(qty_base: Decimal | None, unit_code: str) -> str:
    return "-" if qty_base is None else format_qty(qty_base, unit_code)


def approx(qty_base: Decimal | None, unit_code: str) -> str:
    return "-" if qty_base is None else format_approx(qty_base, unit_code)


def amount(qty_base: Decimal | None, unit_code: str) -> str:
    """A quantity inside a sentence; see units.format_amount."""
    return "-" if qty_base is None else format_amount(qty_base, unit_code)


def approx_amount(qty_base: Decimal | None, unit_code: str) -> str:
    return "-" if qty_base is None else format_amount(qty_base, unit_code, approx=True)


def plain(qty_base: Decimal | None, unit_code: str) -> str:
    return "" if qty_base is None else str(from_base(qty_base, unit_code))


def change(qty_base: Decimal | None, unit_code: str) -> str:
    """A signed change: '+2 kg', '-3'; see units.format_change."""
    return "-" if qty_base is None else format_change(qty_base, unit_code)


def unit_cost(cost_per_base_cents: Decimal | None, unit_code: str, currency: str = "USD") -> str:
    """A cost per base unit as money per one display unit: '$4.50 / L'."""
    if not cost_per_base_cents:
        return "-"
    per = Decimal(cost_per_base_cents) * to_base("1", unit_code)
    return f"{money(per, currency)} / {unit_label(unit_code)}"


def signed_money(cents: int | None, currency: str = "USD") -> str:
    """'-$40.00' rather than '$-40.00'."""
    if cents is None:
        return "-"
    return ("-" if cents < 0 else "") + money(abs(cents), currency)


@pass_context
def local(context: Context, value: datetime | None, fmt: str = "%d %b %Y %H:%M %Z") -> str:
    """An instant in the business's own zone (C-57): the request's, else UTC."""
    if value is None:
        return ""
    request = context.get("request")
    zone = context.get("tz") or getattr(getattr(request, "state", None), "tz", None)
    return local_time(value, zone or "UTC", fmt)


def headings(text: str) -> list[tuple[str, str]]:
    """The id and the words of each h2 in a page's text: its table of contents."""
    return [(i, Markup(name)) for i, name in re.findall(r'<h2 id="([\w-]+)">(.*?)</h2>', text)]  # noqa: S704


templates.env.filters["headings"] = headings
templates.env.filters["money"] = money
templates.env.filters["local"] = local
templates.env.filters["num"] = num
templates.env.filters["unit"] = unit_label
templates.env.filters["qty"] = qty
templates.env.filters["plain"] = plain
templates.env.filters["approx"] = approx
templates.env.filters["amount"] = amount
templates.env.filters["approx_amount"] = approx_amount
templates.env.filters["change"] = change
templates.env.filters["signed_money"] = signed_money
templates.env.filters["unit_cost"] = unit_cost


def can(request, key: str) -> bool:
    """What the signed-in member's role allows, for menus and cost columns (set per request)."""
    return key in getattr(request.state, "permissions", ())


templates.env.globals.update(
    asset_url=asset_url,
    current_business=current_business,
    can=can,
    csrf_field=csrf_field,
    csrf_token=csrf_token,
    navigation=navigation,
    settings=public_settings(),
    public=public_settings(),
    # Every signed-in page can say where the account stands, without each route passing it.
    subscription=entitlement_state,
    entitled=allows,
    Dimension=Dimension,
    UNITS=UNITS,
    UNITS_BY_DIMENSION=UNITS_BY_DIMENSION,
)
