"""How fast one job runner consumes sales (PERF-04), measured beside the database.

    python -m load.consume --tenant 2 --sales 300

Run it where the scheduler runs (inside its container on the compose replica), so the time is
the database's and not a host's port forwarding. It undoes a business's latest sales, then
times `consume_sale()` on each, and rolls everything back: nothing it does is kept.
"""

from __future__ import annotations

import argparse
import sys
import time
from dataclasses import dataclass

from sqlalchemy import event

from load.seed import refuse_unsafe


@dataclass(frozen=True)
class Rate:
    sales: int
    seconds: float
    queries: int

    @property
    def per_second(self) -> float:
        return self.sales / self.seconds if self.seconds else 0.0

    def __str__(self) -> str:
        each = self.seconds / self.sales * 1000 if self.sales else 0.0
        return (
            f"{self.sales} sales consumed in {self.seconds:.1f} s: {each:.0f} ms and "
            f"{self.queries / max(1, self.sales):.0f} queries each, {self.per_second:.1f} sales/s"
        )


def measure(tenant_id: int, sales: int) -> Rate:
    """Consume the business's latest sales again, timed, and roll back."""
    from app.access import OrgContext, select_scoped
    from app.consumption import _undo, consume_sale
    from app.db import SessionLocal, engine
    from app.models import SalesTransaction

    org = OrgContext.system(tenant_id)
    counted = [0]

    def count(*_args: object) -> None:
        counted[0] += 1

    db = SessionLocal()
    try:
        chosen = list(
            db.scalars(
                select_scoped(org, SalesTransaction)
                .order_by(SalesTransaction.id.desc())
                .limit(sales)
            )
        )
        for sale in chosen:
            _undo(db, org, sale, "load measurement")
            for line in sale.lines:
                line.consumption_status = "pending"
        db.flush()
        event.listen(engine, "before_cursor_execute", count)
        started = time.perf_counter()
        try:
            for sale in chosen:
                consume_sale(db, org, sale.id)
            db.flush()
        finally:
            event.remove(engine, "before_cursor_execute", count)
        return Rate(len(chosen), time.perf_counter() - started, counted[0])
    finally:
        db.rollback()
        db.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Time sale consumption (PERF-04), rolled back.")
    parser.add_argument("--tenant", type=int, required=True, help="a full business's id")
    parser.add_argument("--sales", type=int, default=300)
    args = parser.parse_args(argv)
    refuse_unsafe()
    rate = measure(args.tenant, args.sales)
    if not rate.sales:
        raise SystemExit(f"business {args.tenant} has no sales to consume")
    sys.stdout.write(f"{rate}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
