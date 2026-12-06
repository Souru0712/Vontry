"""Trace every R1 acceptance criterion to its evidence (T4.17, gate R-01).

A criterion verified by an automated test (A) needs a test that names it: `ac_rcv_06` in a test's
name, or `AC-RCV-06` in its docstring or a comment. A manual one (M) needs a mention in the gate
reviews or the execution log; A+M needs both. A mention is only located, not judged: the gate
review says whether each manual check was met. Prints every R1 criterion without its evidence
and exits 1 if there is any.

    python scripts/trace_criteria.py            # the gaps only
    python scripts/trace_criteria.py --all      # every criterion and where its evidence is
    python scripts/trace_criteria.py --tests    # only criteria a test should name (the suite)
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CRITERIA = ROOT / "docs" / "product" / "PRODUCT_ACCEPTANCE_CRITERIA.md"
TESTS = ROOT / "tests"
# Where a manual check is recorded with its evidence.
RECORDS = (ROOT / "docs" / "roadmap" / "GATE_REVIEWS.md", ROOT / "docs" / "EXECUTION-LOG.md")
ROW = re.compile(r"^\| (AC-[A-Z]+-\d+) \| (R1[^|]*?) \| (.+) \| ([^|]+) \|\s*$")


@dataclass
class Criterion:
    id: str
    text: str
    verify: str
    tests: list[str] = field(default_factory=list)
    records: list[str] = field(default_factory=list)

    @property
    def needs_test(self) -> bool:
        return self.verify.startswith("A")

    @property
    def needs_record(self) -> bool:
        return "M" in self.verify

    @property
    def gaps(self) -> list[str]:
        missing = []
        if self.needs_test and not self.tests:
            missing.append("no test names it")
        if self.needs_record and not self.records:
            missing.append("no recorded manual check")
        return missing


def criteria() -> list[Criterion]:
    found = []
    for line in CRITERIA.read_text(encoding="utf-8").splitlines():
        match = ROW.match(line)
        if match and match.group(2).strip() == "R1":
            found.append(Criterion(match.group(1), match.group(3), match.group(4).strip()))
    return found


def pattern(criterion_id: str) -> re.Pattern[str]:
    """AC-RCV-6 must not match AC-RCV-06 or AC-RCV-60; `ac_rcv_06` and `ac_rcv_05_and_06` in a
    test's name match AC-RCV-06."""
    _, area, number = criterion_id.split("-")
    earlier = r"(?:\d+[-_]and[-_])*"
    return re.compile(rf"(?<![a-z0-9])ac[-_]{area}[-_]{earlier}{number}(?!\d)", re.IGNORECASE)


def trace(items: list[Criterion]) -> None:
    tests = {path: path.read_text(encoding="utf-8") for path in sorted(TESTS.rglob("test_*.py"))}
    records = {path: path.read_text(encoding="utf-8") for path in RECORDS}
    for item in items:
        rule = pattern(item.id)
        item.tests = [str(p.relative_to(ROOT)) for p, text in tests.items() if rule.search(text)]
        item.records = [
            str(p.relative_to(ROOT)) for p, text in records.items() if rule.search(text)
        ]


def main(argv: list[str]) -> int:
    items = criteria()
    trace(items)
    if "--tests" in argv:
        for item in items:
            item.records = item.records or ["(manual: not checked)"]
    missing = [item for item in items if item.gaps]
    for item in items if "--all" in argv else missing:
        where = "; ".join(item.gaps) or ", ".join(item.tests + item.records)
        print(f"{item.id} [{item.verify}] {where}")
    print(f"{len(items)} R1 criteria, {len(missing)} without their evidence")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
