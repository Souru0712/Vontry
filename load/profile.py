"""What "at design headroom" means for the load test, and how a run is scored (pure, no I/O).

Sizes come from A-03 and NFR §3a; the request rate and peak hour are PD-65's profile (C-69).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

# A-03: launch 21 organizations, headroom 500; per organization <= 1,000 items, <= 1,500 POS
# order lines a day, <= 15 users. NFR §3a sizes the ledger at ~5 recipe lines per order line.
HEADROOM_ORGS = 500
RECIPE_LINES = 5
REPORT_DAYS = 90  # PERF-03: reports over 90 days
# How many lines an order has, and how often (most orders are one drink).
BASKET: tuple[tuple[int, int], ...] = ((1, 55), (2, 30), (3, 15))

# PD-65, decided as proposed (C-69): at the busiest hour two people per business are using
# Vontry, each opening a screen every 10 seconds, and 15 % of a day's orders arrive in that hour.
PEAK_ACTIVE_PER_ORG = 2
THINK_SECONDS = 10.0
PEAK_HOUR_SHARE = 0.15
MAX_ERROR_RATE = 0.01

# p95 targets in seconds (NFR §3, at design headroom).
TARGETS: Mapping[str, float] = {
    "PERF-01": 0.8,  # operational screens: waste, count, receive, item list
    "PERF-02": 1.5,  # dashboard
    "PERF-03": 5.0,  # reports over 90 days
    "PERF-05": 2.0,  # waste saved, round trip
    "PERF-07": 2.0,  # webhook acknowledged
}
PERF_04_SECONDS = 300  # POS order completed -> consumption posted, webhook path


@dataclass(frozen=True)
class Size:
    """One business's volume; `full` is A-03's maximum, `light` fills the organization count."""

    name: str
    items: int
    products: int  # each sold in two sizes
    lines_per_day: int
    days: int
    managers: int
    employees: int

    @property
    def users(self) -> int:
        return 1 + self.managers + self.employees


FULL = Size(
    "full", items=1000, products=150, lines_per_day=1500, days=REPORT_DAYS, managers=2, employees=12
)
LIGHT = Size("light", items=60, products=10, lines_per_day=0, days=0, managers=1, employees=1)
SIZES: Mapping[str, Size] = {size.name: size for size in (FULL, LIGHT)}


def mean_basket() -> float:
    total = sum(weight for _lines, weight in BASKET)
    return sum(lines * weight for lines, weight in BASKET) / total


def peak_sales_per_second(
    orgs: int = HEADROOM_ORGS, lines_per_day: int = FULL.lines_per_day
) -> float:
    """Sales the job runner must consume each second in the busiest hour at headroom."""
    return orgs * lines_per_day / mean_basket() * PEAK_HOUR_SHARE / 3600


def headroom_users(orgs: int = HEADROOM_ORGS) -> int:
    """Virtual users that offer the peak request rate for `orgs` businesses."""
    return orgs * PEAK_ACTIVE_PER_ORG


def percentile(values: Sequence[float], p: float) -> float:
    """Nearest-rank percentile; NaN for no values."""
    if not values:
        return math.nan
    ranked = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(ranked)))
    return ranked[rank - 1]


@dataclass(frozen=True)
class Sample:
    step: str
    target: str
    size: str  # the business's size: only `full` businesses are scored
    seconds: float
    ok: bool


@dataclass(frozen=True)
class Summary:
    key: str
    count: int
    errors: int
    p50: float
    p95: float
    p99: float
    worst: float

    @property
    def error_rate(self) -> float:
        return self.errors / self.count if self.count else 0.0


def summarize(samples: Iterable[Sample], key: str) -> list[Summary]:
    """Latency per `step` or per `target`, over successful requests; errors counted apart."""
    groups: dict[str, list[Sample]] = {}
    for sample in samples:
        groups.setdefault(getattr(sample, key), []).append(sample)
    found = []
    for name, group in sorted(groups.items()):
        times = [s.seconds for s in group if s.ok]
        found.append(
            Summary(
                key=name,
                count=len(group),
                errors=sum(1 for s in group if not s.ok),
                p50=percentile(times, 50),
                p95=percentile(times, 95),
                p99=percentile(times, 99),
                worst=max(times) if times else math.nan,
            )
        )
    return found


@dataclass(frozen=True)
class Verdict:
    target: str
    limit: str
    measured: str
    passed: bool | None  # None: not measured by this run


def verdicts(
    samples: Sequence[Sample], capacity: float | None, orgs: int = HEADROOM_ORGS
) -> list[Verdict]:
    """PERF-01..07 against the full-size businesses' requests and the seed's job capacity."""
    scored = [s for s in samples if s.size == FULL.name]
    by_target = {summary.key: summary for summary in summarize(scored, "target")}
    found = []
    for target in sorted({*TARGETS, "PERF-04", "PERF-06"}):
        if target == "PERF-04":
            need = peak_sales_per_second(orgs)
            found.append(
                Verdict(
                    target,
                    f">= {need:.1f} sales/s consumed (peak hour at {orgs} businesses)",
                    "not measured" if capacity is None else f"{capacity:.1f} sales/s",
                    None if capacity is None else capacity >= need,
                )
            )
            continue
        if target == "PERF-06":
            found.append(
                Verdict(target, "<= 60 s, off the request path", "invoice trial (T4.15)", None)
            )
            continue
        summary = by_target.get(target)
        limit = f"p95 <= {TARGETS[target]:g} s, errors <= {MAX_ERROR_RATE:.0%}"
        if summary is None or summary.count == 0:
            found.append(Verdict(target, limit, "no requests", None))
            continue
        passed = summary.p95 <= TARGETS[target] and summary.error_rate <= MAX_ERROR_RATE
        found.append(
            Verdict(
                target,
                limit,
                f"p95 {summary.p95:.3f} s over {summary.count}, {summary.error_rate:.1%} errors",
                passed,
            )
        )
    return found
