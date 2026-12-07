"""A simulated Square for the customer demo: one JSON file holds its merchants and their orders.

Only `scripts/demo.py`, the load seed (`load/seed.py`, ADR-0097) and their tests register it, in
Square's place and in their own process, so neither reaches Square. It answers through the adapter contract like the real adapter; the demo seed and
the demo register write orders into it as a Square register would.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from app.providers.base import (
    Catalog,
    Credentials,
    LineModifier,
    NormalizedEvent,
    NormalizedLocation,
    NormalizedModifier,
    NormalizedOrder,
    NormalizedOrderLine,
    NormalizedProduct,
    NormalizedRefund,
    OrderPage,
    RefundLine,
)

TOKEN_LIFE = timedelta(days=30)


def _stamp(moment: datetime) -> str:
    """UTC ISO text, so stored instants compare as strings."""
    return moment.astimezone(UTC).isoformat(timespec="seconds")


class SimulatedSquare:
    """Square as the demo needs it: merchants, locations, a catalog and orders, in a file."""

    provider = "square"

    def __init__(self, path: Path, base_url: str = "http://localhost:8000"):
        self.path, self.base_url = path, base_url.rstrip("/")
        self._lock = threading.RLock()
        self._data: dict[str, Any] = {"merchants": {}, "orders": {}, "next": 1}
        self._mtime: float | None = None
        self._batching = False
        if path.exists():
            self._load()

    # --- the store ------------------------------------------------------------------------------

    def _load(self) -> None:
        self._data = json.loads(self.path.read_text(encoding="utf-8"))
        self._mtime = self.path.stat().st_mtime

    def _fresh(self) -> None:
        """Read again when another process (the demo register's CLI) changed the file."""
        if self.path.exists() and self.path.stat().st_mtime != self._mtime:
            self._load()

    def _save(self) -> None:
        if self._batching:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        draft = self.path.with_suffix(".tmp")
        draft.write_text(json.dumps(self._data), encoding="utf-8")
        draft.replace(self.path)
        self._mtime = self.path.stat().st_mtime

    @contextmanager
    def batched(self) -> Iterator[None]:
        """Write the file once at the end, for the seed's thousands of orders."""
        with self._lock:
            self._batching = True
            try:
                yield
            finally:
                self._batching = False
                self._save()

    def set_merchant(
        self,
        merchant_id: str,
        *,
        name: str,
        locations: list[dict[str, str]],
        products: list[dict[str, Any]],
        modifiers: list[dict[str, str]],
        spare: bool = False,
    ) -> None:
        """A merchant's locations and catalog. The spare one answers a live "Connect Square"."""
        with self._lock:
            self._data["merchants"][merchant_id] = {
                "name": name,
                "locations": locations,
                "products": products,
                "modifiers": modifiers,
            }
            if spare:
                self._data["spare"] = merchant_id
            self._save()

    def merchant(self, merchant_id: str) -> Mapping[str, Any]:
        with self._lock:
            self._fresh()
            return self._data["merchants"][merchant_id]

    def add_order(
        self,
        location_id: str,
        at: datetime,
        lines: list[dict[str, Any]],
        *,
        state: str = "completed",
    ) -> str:
        """Ring up an order: lines of variation id, name, qty, gross cents and modifiers."""
        with self._lock:
            self._fresh()
            number = self._data["next"]
            self._data["next"] = number + 1
            order_id = f"DEMO-{number:07d}"
            self._data["orders"][order_id] = {
                "location": location_id,
                "version": 1,
                "state": state,
                "occurred_at": _stamp(at),
                "updated_at": _stamp(at),
                "lines": [
                    {**line, "uid": f"{order_id}-{index}"} for index, line in enumerate(lines, 1)
                ],
                "refunds": [],
            }
            self._save()
            return order_id

    def refund(
        self, order_id: str, line_uid: str, qty: int, amount_cents: int, at: datetime
    ) -> None:
        """Give money back on a line: the order's next version carries the refund."""
        with self._lock:
            self._fresh()
            order = self._data["orders"][order_id]
            order["refunds"].append(
                {
                    "id": f"{order_id}-R{len(order['refunds']) + 1}",
                    "line": line_uid,
                    "qty": qty,
                    "amount": amount_cents,
                    "at": _stamp(at),
                }
            )
            order["version"] += 1
            order["updated_at"] = _stamp(at)
            self._save()

    def recent(self, location_id: str, limit: int = 8) -> list[tuple[str, dict[str, Any]]]:
        with self._lock:
            self._fresh()
            found = [
                (k, o) for k, o in self._data["orders"].items() if o["location"] == location_id
            ]
            return sorted(found, key=lambda pair: pair[1]["occurred_at"], reverse=True)[:limit]

    # --- the adapter contract -------------------------------------------------------------------

    def authorize_url(self, state: str) -> str:
        code = self._data.get("spare") or next(iter(self._data["merchants"]), "demo")
        return f"{self.base_url}/connect/square/callback?" + urlencode(
            {"code": code, "state": state}
        )

    def exchange_code(self, code: str) -> Credentials:
        return Credentials(
            access_token=f"demo-access-{code}",
            refresh_token=f"demo-refresh-{code}",
            expires_at=datetime.now(UTC) + TOKEN_LIFE,
            external_merchant_id=code,
            scopes=("ORDERS_READ", "ITEMS_READ", "MERCHANT_PROFILE_READ"),
        )

    def refresh(self, credentials: Credentials) -> Credentials:
        return replace(credentials, expires_at=datetime.now(UTC) + TOKEN_LIFE)

    def revoke(self, credentials: Credentials) -> None:
        return None

    def list_locations(self, credentials: Credentials) -> list[NormalizedLocation]:
        found = self.merchant(credentials.external_merchant_id)["locations"]
        return [
            NormalizedLocation(p["id"], p["name"], p["timezone"], p.get("address")) for p in found
        ]

    def sync_catalog(self, credentials: Credentials, since: datetime | None = None) -> Catalog:
        found = self.merchant(credentials.external_merchant_id)
        return Catalog(
            products=tuple(
                NormalizedProduct(
                    external_item_id=p["item"],
                    external_variation_id=p["variation"],
                    name=p["name"],
                    variation_name=p["size"],
                    category=p.get("category"),
                    price_cents=p.get("price"),
                )
                for p in found["products"]
            ),
            modifiers=tuple(
                NormalizedModifier(m["id"], m["list"], m["name"]) for m in found["modifiers"]
            ),
        )

    def _orders(self, location_ids: list[str], field: str, start: str, end: str) -> OrderPage:
        with self._lock:
            self._fresh()
            rows = [
                (order_id, order)
                for order_id, order in self._data["orders"].items()
                if order["location"] in location_ids and start <= order[field] <= end
            ]
        rows.sort(key=lambda pair: pair[1][field])
        return OrderPage(tuple(_normalized(order_id, order) for order_id, order in rows))

    def fetch_orders(
        self,
        credentials: Credentials,
        location_ids: list[str],
        since: datetime,
        until: datetime,
        cursor: str | None = None,
    ) -> OrderPage:
        return self._orders(location_ids, "updated_at", _stamp(since), _stamp(until))

    def completed_orders(
        self, credentials: Credentials, location_ids: list[str], start: datetime, end: datetime
    ) -> OrderPage:
        page = self._orders(
            location_ids, "occurred_at", _stamp(start), _stamp(end - timedelta(seconds=1))
        )
        return OrderPage(tuple(o for o in page.orders if o.state == "completed"))

    def parse_webhook(
        self, raw: bytes, headers: Mapping[str, str], url: str
    ) -> NormalizedEvent | None:
        return None  # the demo's orders are read on the clock, as after a missed webhook


def _normalized(order_id: str, order: dict[str, Any]) -> NormalizedOrder:
    return NormalizedOrder(
        external_order_id=order_id,
        version=order["version"],
        state=order["state"],
        occurred_at=datetime.fromisoformat(order["occurred_at"]),
        external_location_id=order["location"],
        lines=tuple(
            NormalizedOrderLine(
                line_uid=line["uid"],
                external_variation_id=line["variation"],
                name=line["name"],
                qty=Decimal(str(line["qty"])),
                modifiers=tuple(LineModifier(m[0], m[1]) for m in line.get("modifiers", [])),
                gross_cents=line["gross"],
                net_cents=line["gross"],
            )
            for line in order["lines"]
        ),
        refunds=tuple(
            NormalizedRefund(
                external_refund_id=refund["id"],
                external_order_id=order_id,
                lines=(RefundLine(refund["line"], Decimal(refund["qty"])),),
                amount_cents=refund["amount"],
                occurred_at=datetime.fromisoformat(refund["at"]),
            )
            for refund in order["refunds"]
        ),
        updated_at=datetime.fromisoformat(order["updated_at"]),
    )
