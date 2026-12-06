# ADR-0098: A real-browser accessibility check with Playwright and axe-core

- **Status:** Accepted, 2026-11-29 (owner approved PD-61, recorded as C-64)
- **Decision ID:** none (follows C-64)
- **Tasks:** T4.13

## Context

`tests/test_accessibility.py` audits every page's HTML without a browser: a language, one
heading, named fields and controls, image alt text, unique ids, pills with words. It cannot see
what only a rendered page shows: colour contrast as computed, landmarks and ARIA as the browser
exposes them, hidden content that can still take focus. UX-01 asks for WCAG 2.1 AA.

## Decision

- Development dependencies only, never in the image (`uv export --no-dev`): `playwright` and
  `axe-playwright-python`, which bundles axe-core (Pamela Fox's project, MIT, depends only on
  Playwright), pinned to 0.1.8 rather than a release days old.
- `tests/test_browser_accessibility.py` starts the app on a free local port over the test
  database, signs in through `/login` as an Owner and then an Employee of the same business as the
  HTML audit, opens every GET page the route table has (redirects, refusals and downloads skipped)
  and runs axe with the WCAG 2.0/2.1 A and AA rules. Any violation fails, with its rule, impact,
  node count, first target and axe's summary.
- It is marked `browser` and deselected by default (`addopts = "-m 'not browser'"`), so the
  suites that forbid skips are unchanged; a CI job of its own installs Chromium and runs
  `pytest -m browser tests/test_browser_accessibility.py`.

## Alternatives considered

- **Vendoring `axe.min.js`** and injecting it with Playwright alone: the same engine, but a
  half-megabyte file to keep up to date by hand instead of through the lock and Dependabot.
- **A Node toolchain** (`@axe-core/playwright`): a second package manager in a Python project.

## Consequences

- First run: every page failed `color-contrast` twice, both from the shared stylesheet. The
  header nav's link colour outranked `.btn`, putting grey on the accent (1.11:1), and
  `.notice a { color: inherit }` put ink on it (3.62:1) in the two-step prompt. Buttons keep their
  own colours in both places now (#FFF6F2 on the accent, about 4.8:1). Both people's pages pass.
- About a minute per run; Chromium is cached in `%LOCALAPPDATA%\ms-playwright` locally.
- The owner adds the job to the required checks of the "Protect main" ruleset.
