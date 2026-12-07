"""Every R1 criterion verified automatically is named by a test (gate R-01, scripts/trace_criteria.py)."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_every_automated_r1_criterion_is_named_by_a_test():
    # Fixed arguments: this interpreter and the repository's own script.
    result = subprocess.run(  # noqa: S603
        [sys.executable, str(ROOT / "scripts" / "trace_criteria.py"), "--tests"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=ROOT,
        timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
