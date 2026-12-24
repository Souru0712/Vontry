"""A finding the dependency audit is told to ignore stays justified, and goes with its fix."""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Each accepted finding, with the locked package and version it was accepted at.
ACCEPTED = {"CVE-2026-137940": ("pillow", "13.0.0")}


def test_only_recorded_findings_are_ignored():
    workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    commands = "\n".join(x for x in workflow.splitlines() if not x.lstrip().startswith("#"))
    ignored = re.findall(r"--ignore-vuln[ =](\S+)", commands)
    assert sorted(ignored) == sorted(ACCEPTED)
    decisions = [p.read_text(encoding="utf-8") for p in (ROOT / "docs/adr").glob("[0-9]*.md")]
    for finding in ignored:
        assert any(finding in text for text in decisions), f"{finding} is ignored without an ADR"


def test_an_accepted_finding_goes_when_its_package_is_updated():
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    locked = {package["name"]: package.get("version") for package in lock["package"]}
    for finding, (name, version) in ACCEPTED.items():
        assert locked[name] == version, (
            f"{name} is now {locked[name]}: drop {finding} from ci.yml and ACCEPTED if that has the "
            "fix, or accept it again in its ADR"
        )


def test_the_app_does_not_use_imagemath():
    # Why CVE-2026-137940 could be accepted (ADR-0112).
    users = [
        str(path.relative_to(ROOT))
        for folder in ("app", "scripts", "load")
        for path in (ROOT / folder).rglob("*.py")
        if "ImageMath" in path.read_text(encoding="utf-8")
    ]
    assert users == []
