# ADR-0112: The dependency audit accepts one Pillow finding until 13.1.0

- **Status:** Accepted, 2026-12-24 (owner: "Accept for now")
- **Decision ID:** none (applies the rule of T0.03: an accepted finding needs `--ignore-vuln` and an
  ADR with a fix date)
- **Tasks:** none (T0.03, S-11)

## Context

CVE-2026-137940 (GHSA-rr9w-vmjp-9cg9, moderate, CVSS 5.7) was published on 2026-12-22 against Pillow
13.0.0 and earlier. Dividing, or taking the remainder, with `ImageMath` on a 32-bit integer image can
crash the process when a pixel is the lowest integer and the divisor is -1. Such an image can come
from a crafted TIFF. It gives nobody access to data.

No release has the fix. It was merged into Pillow on 2026-11-27, and 13.1.0 is planned for 2027-01-02.
Until then the required Dependency audit check fails on every change to code.

Vontry is not exposed: neither the app nor any installed package but Pillow itself names `ImageMath`,
and a TIFF is not an accepted upload (`detect_media_type()`).

## Decision

The audit runs with `--ignore-vuln CVE-2026-137940`. Review by **2027-01-09**: update Pillow to the
release with the fix and drop the exception in the same change.

## Alternatives considered

- **Wait for 13.1.0.** Safe, but no code could be merged for at least nine days, security fixes
  included, over a function nothing calls.
- **Install Pillow from its main branch.** An unreleased build, without the wheels and hashes the lock
  relies on.
- **Make the audit optional.** It would hide every other finding too.

## Consequences

- Any other finding, in Pillow or elsewhere, still fails the job.
- `tests/test_dependency_audit.py` holds the reasons: it fails if the app names `ImageMath`, if a
  finding is ignored without an ADR, or if the lock leaves Pillow 13.0.0 while the exception stands.
  Dependabot's update to 13.1.0 will therefore fail until the exception is dropped with it.
- Built.
