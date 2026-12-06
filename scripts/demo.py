"""The customer demo: two businesses in var/demo.db, a simulated Square, served on this computer.

    uv run python scripts/demo.py               build once a day, then serve on port 8000
    uv run python scripts/demo.py --fresh       build again now (undoes anything clicked)
    uv run python scripts/demo.py --build-only  build without serving

Rosewood Coffee (Vontry Complete, Main Street on Square): maya@rosewood.example (Owner),
jordan@ (Manager), sam@ and alex@ (Employees). Juniper Café (Vontry Standalone):
lena@juniper.example (Owner), theo@ (Employee). Every password is rosewood-demo.

The demo register on the next port (8001) rings up Square orders at Main Street; Vontry reads
them within a minute. Nothing leaves this computer: no email, payments, error reports, or Square.
"""

from __future__ import annotations

import argparse
import html
import os
import sys
import threading
from datetime import UTC, date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

ROOT = Path(__file__).resolve().parent.parent
DEMO_DB = ROOT / "var" / "demo.db"
SQUARE_STORE = ROOT / "var" / "demo-square.json"
BUILT = ROOT / "var" / "demo.built"
# The demo's own key: its database holds no real secret, and .env's key stays untouched.
DEMO_ENCRYPTION_KEY = "mpgANamrGAhfGUWgUDWpXefa5Zl-rs_ZyOBnOaaLGc8="
_square: Any = None


def configure(port: int) -> None:
    """Point the app at the demo; settings are read once, so before any app import."""
    os.environ.update(
        DATABASE_URL=f"sqlite:///{DEMO_DB.as_posix()}",
        APP_BASE_URL=f"http://localhost:{port}",
        ENCRYPTION_KEY=DEMO_ENCRYPTION_KEY,
        STORAGE_BACKEND="database",
        RUN_SCHEDULER_IN_WEB="true",
        ORDERS_INTERVAL_MINUTES="1",
        SMTP_HOST="",
        STRIPE_SECRET_KEY="",
        STRIPE_WEBHOOK_SECRET="",
        SENTRY_DSN="",
        FOUNDER_EMAILS="",
    )
    sys.path.insert(0, str(ROOT))
    from app.config import get_settings

    settings = get_settings()
    # .env may hold real accounts: refuse to run unless the overrides took.
    if settings.smtp_host or settings.stripe_secret_key or settings.sentry_dsn:
        raise SystemExit("refusing to run the demo: email, Stripe or Sentry is still configured")
    if not settings.database_url.endswith("var/demo.db"):
        raise SystemExit(f"refusing to run the demo against {settings.database_url}")
    square()


def square() -> Any:
    """The simulated Square, registered in the real one's place: nothing reaches Square."""
    global _square
    if _square is None:
        from app.config import get_settings
        from app.providers import registry
        from app.providers.simulated import SimulatedSquare

        _square = SimulatedSquare(SQUARE_STORE, get_settings().app_base_url)
        registry.register(_square)
    return _square


def build() -> None:
    global _square
    from app import jobs
    from app.db import engine, init_db, session_scope
    from app.demo_business import build as build_demo

    engine.dispose()
    for path in (DEMO_DB, SQUARE_STORE, BUILT):
        path.unlink(missing_ok=True)
    _square = None
    DEMO_DB.parent.mkdir(exist_ok=True)
    print("Building the demo businesses (about four minutes)...")
    init_db()
    with session_scope() as db:
        built = build_demo(db, pos=square())
    while jobs.drain(limit=500)["done"]:
        pass
    BUILT.write_text(date.today().isoformat(), encoding="utf-8")
    for demo in built:
        print(f"Built {demo.days} days of {demo.business}: log in as {demo.owner_email}")


# --- the demo register --------------------------------------------------------------------------


def _register_page(message: str = "") -> str:
    from app.demo_business import ROSEWOOD

    pos = square()
    merchant = pos.merchant(ROSEWOOD.merchant)
    location = merchant["locations"][0]
    groups: dict[str, list[dict[str, Any]]] = {}
    for product in merchant["products"]:
        groups.setdefault(product.get("category") or "Other", []).append(product)
    rows = []
    for category, products in groups.items():
        rows.append(f"<h2>{html.escape(category)}</h2><div class='grid'>")
        for p in products:
            label = html.escape(f"{p['name']} · {p['size']}")
            rows.append(
                f"<label class='item'><span>{label}</span><span class='price'>"
                f"${p['price'] / 100:.2f}</span><input type='number' min='0' max='20' value='0' "
                f"name='{html.escape(p['variation'])}' aria-label='{label}'></label>"
            )
        rows.append("</div>")
    recent = []
    for order_id, order in pos.recent(location["id"]):
        at = datetime.fromisoformat(order["occurred_at"]).astimezone()
        items = ", ".join(f"{line['qty']} × {line['name']}" for line in order["lines"])
        recent.append(
            f"<li><b>{at:%H:%M}</b> {html.escape(items)} <small>{html.escape(order_id)}</small></li>"
        )
    notice = f"<p class='notice'>{html.escape(message)}</p>" if message else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Demo register</title><style>
body{{font:16px/1.4 system-ui,sans-serif;margin:0;background:#f4f1ec;color:#1d1b18}}
main{{max-width:900px;margin:0 auto;padding:16px}} h1{{margin:.2em 0}} h2{{font-size:1rem;margin:1.2em 0 .4em}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:8px}}
.item{{display:grid;grid-template-columns:1fr auto;gap:4px 8px;background:#fff;border-radius:10px;padding:10px}}
.item input{{grid-column:1/3;font-size:1rem;padding:6px}} .price{{color:#6b645a}}
button{{font-size:1.1rem;padding:12px 28px;border:0;border-radius:999px;background:#b5442b;color:#fff;margin:16px 0;cursor:pointer}}
.notice{{background:#e6f2e6;padding:10px;border-radius:8px}} small{{color:#6b645a}} li{{margin:.3em 0}}
</style></head><body><main>
<h1>Demo register</h1>
<p>A simulated Square register at <b>{html.escape(location["name"])}</b>. Charge an order here and
Vontry reads it within a minute: open Main Street in Vontry to watch the stock it used go down.</p>
{notice}<form method="post" action="/charge">{"".join(rows)}<button type="submit">Charge</button></form>
<h2>Recent orders</h2><ul>{"".join(recent) or "<li>None yet.</li>"}</ul></main></body></html>"""


class _Register(BaseHTTPRequestHandler):
    def _send(self, body: str, status: int = 200) -> None:
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802 - the http.server name
        charged = parse_qs(urlsplit(self.path).query).get("charged", [""])[0]
        message = f"Charged {charged}. Vontry reads it within a minute." if charged else ""
        self._send(_register_page(message))

    def do_POST(self) -> None:  # noqa: N802 - the http.server name
        from app.demo_business import ROSEWOOD

        length = int(self.headers.get("Content-Length") or 0)
        wanted = parse_qs(self.rfile.read(length).decode("utf-8"))
        pos = square()
        merchant = pos.merchant(ROSEWOOD.merchant)
        lines = []
        for product in merchant["products"]:
            qty = int((wanted.get(product["variation"]) or ["0"])[0] or 0)
            if qty > 0:
                lines.append(
                    {
                        "variation": product["variation"],
                        "name": f"{product['name']}, {product['size']}",
                        "qty": qty,
                        "gross": product["price"] * qty,
                    }
                )
        if not lines:
            self._send(_register_page("Choose at least one item."))
            return
        order_id = pos.add_order(merchant["locations"][0]["id"], datetime.now(UTC), lines)
        # Back to the page, so reloading it never charges twice.
        self.send_response(303)
        self.send_header("Location", "/?" + urlencode({"charged": order_id}))
        self.end_headers()

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - the stdlib's name
        return


def serve_register(port: int) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", port), _Register)
    threading.Thread(target=server.serve_forever, daemon=True).start()


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and serve the customer demo.")
    parser.add_argument("--fresh", action="store_true", help="build again even if built today")
    parser.add_argument("--build-only", action="store_true", help="build, then stop")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # Juniper Café
    configure(args.port)
    built_today = (
        DEMO_DB.exists()
        and SQUARE_STORE.exists()
        and BUILT.exists()
        and BUILT.read_text(encoding="utf-8").strip() == date.today().isoformat()
    )
    if args.fresh or not built_today:
        build()
    if args.build_only:
        return 0
    import uvicorn

    serve_register(args.port + 1)
    print(f"Vontry:        http://localhost:{args.port}/login")
    print("  Complete (Square):  maya@rosewood.example / rosewood-demo")
    print("  Standalone:         lena@juniper.example / rosewood-demo")
    print(f"Demo register: http://localhost:{args.port + 1}  (Square orders at Main Street)")
    uvicorn.run("app.main:app", host="127.0.0.1", port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
