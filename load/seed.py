"""Seed the load-test businesses into DATABASE_URL through the real services (T4.14).

    LOAD_PASSWORD=<any> uv run python -m load.seed --full 2 --light 48

Full businesses carry A-03's maximum and 90 days of POS history; light ones fill the
organization count. Square is simulated in this process only. Refuses production, a configured
email or Stripe account, and a database that already holds load businesses. Writes the manifest
`load.run` reads, with the job runner's measured consumption rate (PERF-04).
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import tempfile
import time
from dataclasses import asdict, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from load.profile import FULL, HEADROOM_ORGS, LIGHT, Size

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "var" / "load" / "manifest.json"
# The tables each stage fills, printed so a short stage shows at once.
STAGES = (
    "tenants",
    "users",
    "inventory_items",
    "external_orders",
    "sales_transactions",
    "sales_transaction_lines",
    "inventory_transactions",
    "inventory_movements",
)


def refuse_unsafe() -> None:
    """Load data goes only into a throwaway, non-production database with email and Stripe off."""
    from app.config import get_settings

    settings = get_settings()
    if settings.app_env == "production":
        raise SystemExit("refusing to seed load data: APP_ENV is production")
    if settings.smtp_host or settings.stripe_secret_key:
        raise SystemExit("refusing to seed load data: unset SMTP_HOST and STRIPE_SECRET_KEY first")


def table_rows() -> dict[str, int]:
    """Rows per table, to check each stage and to state the ledger's size in the results."""
    from sqlalchemy import func, select

    from app.db import Base, SessionLocal

    with SessionLocal() as db:
        return {
            table.name: int(db.scalar(select(func.count()).select_from(table)) or 0)
            for table in Base.metadata.sorted_tables
        }


def seed(
    full: Size, full_count: int, light: Size, light_count: int, password: str
) -> dict[str, Any]:
    from app.access.system import user_by_email
    from app.db import SessionLocal, init_db
    from app.providers import registry
    from app.providers.simulated import SimulatedSquare
    from app.security import hash_password
    from load.business import Pipeline, address, build_business

    init_db()
    with SessionLocal() as db:
        if user_by_email(db, address(full, 1, "owner")) is not None:
            raise SystemExit("this database already holds load businesses: seed a fresh one")
    password_hash = hash_password(password)  # once: bcrypt per person would take minutes
    pipeline = Pipeline()
    now = datetime.now(UTC)
    tenants = []
    before = dict(registry.adapters)
    with tempfile.TemporaryDirectory() as scratch:
        square = SimulatedSquare(Path(scratch) / "square.json")
        registry.register(square)
        try:
            with square.batched():
                plan = [(full, n) for n in range(1, full_count + 1)]
                plan += [(light, n) for n in range(1, light_count + 1)]
                for done, (size, index) in enumerate(plan, 1):
                    started = time.perf_counter()
                    with SessionLocal() as db:
                        tenants.append(
                            build_business(
                                db,
                                index=index,
                                size=size,
                                now=now,
                                password_hash=password_hash,
                                pos=square,
                                pipeline=pipeline,
                            )
                        )
                    print(
                        f"[{done}/{len(plan)}] {size.name} business {index}: "
                        f"{time.perf_counter() - started:.0f} s",
                        flush=True,
                    )
        finally:
            registry.adapters.clear()
            registry.adapters.update(before)
    return {"created_at": now.isoformat(), "tenants": tenants, "pipeline": pipeline.as_dict()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Seed load-test businesses (T4.14).")
    parser.add_argument("--full", type=int, default=1, help="businesses at A-03's maximum")
    parser.add_argument(
        "--light", type=int, default=0, help=f"small ones (headroom is {HEADROOM_ORGS} in all)"
    )
    parser.add_argument(
        "--days", type=int, default=FULL.days, help="days of history per full business"
    )
    parser.add_argument("--items", type=int, default=FULL.items, help="items per full business")
    parser.add_argument("--lines", type=int, default=FULL.lines_per_day, help="order lines a day")
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    args = parser.parse_args(argv)
    password = os.environ.get("LOAD_PASSWORD", "")
    if not password:
        raise SystemExit("set LOAD_PASSWORD: every load user signs in with it")
    logging.basicConfig(level=logging.WARNING, stream=sys.stderr)
    sys.path.insert(0, str(ROOT))
    refuse_unsafe()
    full = replace(FULL, days=args.days, items=args.items, lines_per_day=args.lines)
    started = time.perf_counter()
    manifest = seed(full, args.full, LIGHT, args.light, password)
    rows = table_rows()
    from app.config import get_settings

    url = get_settings().database_url
    manifest.update(
        database=url.split("@")[-1] if "@" in url else url,  # never the password
        sizes={"full": asdict(full), "light": asdict(LIGHT)},
        counts={"full": args.full, "light": args.light},
        rows=rows,
        seconds=round(time.perf_counter() - started),
    )
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Seeded {len(manifest['tenants'])} businesses in {manifest['seconds']} s")
    print(f"Pipeline: {manifest['pipeline']}")
    for name in STAGES:
        if name in rows:
            print(f"  {name}: {rows[name]}")
    print(f"Manifest: {args.manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
