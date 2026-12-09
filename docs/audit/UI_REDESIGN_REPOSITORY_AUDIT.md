# Vontry — repository audit before the UI/UX redesign (Phase 1)

Date 2026-12-09. **Read-only.** No application code, template, style, configuration, dependency,
schema or API was changed; this file is the only addition. Audited: branch `stage4` at `346b997`
(the owner's uncommitted edits to six documents were left as they were and are not part of this
audit's evidence).

Outcome (2026-12-09): the owner kept the server-rendered architecture (C-80) and approved the
[frontend architecture plan](../roadmap/FRONTEND_ARCHITECTURE_PLAN.md) (C-81). Question 8 in
§10 is answered: this report is linked from the [audit index](README.md#8-later-audits).

Purpose: establish what exists before a redesign that separates a **marketing website** from the
**business application** inside one repository, keeping the backend and its behaviour.

## How findings are tagged

Same convention as the earlier audits in this folder ([00-INDEX](00-INDEX.md)), plus one tag.

| Tag | Meaning |
|---|---|
| **[RUN]** | Verified by executing code: importing the app, a script over the source, the test suite |
| **[CODE]** | Verified by reading the source cited |
| **[OBS]** | Reasonable observation or inference; not executed |
| **[INV]** | Potential issue that needs further investigation or an owner decision |

Code is cited as `path:line`. Counts come from scripts run over the tracked files (`git ls-files`),
not from estimates.

---

## 1. Current repository structure

### 1.1 Layout [RUN]

```
Vontry/                          pyproject name "stockpulse" (C-55 keeps old internal names)
├── app/                         198 .py files, 46,489 lines
│   ├── main.py                  FastAPI app: middleware, 43 routers, /static, 2 error handlers
│   ├── config.py                Settings (pydantic-settings, env vars), require_deployable()
│   ├── db.py                    engine, Base, Qty/UTCDateTime types, get_db, migrations, LeaderLock
│   ├── models.py                all 86 ORM tables in one module (2,665 lines)
│   ├── *.py (61 files)          domain services: the sole writers (ledger, receivings, waste, …)
│   ├── access/                  OrgContext, roles → permissions, scoped queries, cross-tenant lookups
│   ├── ledger/                  posting, daily totals, history, nightly verification
│   ├── transform/               45 pure modules (no ORM, no I/O), 6,489 lines
│   ├── orchestration/           scheduler, receiving pipeline, alerts, reporting, Stripe events, …
│   ├── providers/               POS adapter contract, square/, simulated (demo)
│   ├── extract/                 Anthropic invoice and expiry-date readers, image preparation
│   ├── notify/                  SMTP email, Resend webhook verification
│   └── web/                     51 modules: 43 routers, middleware, templating (10,524 lines)
│       ├── templates/           103 files, 6,776 lines (see §3.3)
│       └── static/              landing.css, vendor/zxing.min.js — the only static files
├── migrations/                  Alembic env + 79 revisions, single head a4c7e2f9b6d1
├── tests/                       131 .py files, 32,425 lines; 1,652 tests + 1 browser test
├── docs/                        168 Markdown files
│   ├── product/                 14 specification documents (PRODUCT_DECISIONS wins conflicts)
│   ├── roadmap/                 17 planning documents, task breakdown, gate reviews
│   ├── adr/                     ADR-0001 … ADR-0105, template, index
│   ├── audit/                   two earlier audits (2026-11-04) + probes; this file
│   └── EXECUTION-LOG, RUNBOOKS, DEMO, LOAD_TEST
├── scripts/                     check_docs, check_lock_matches, demo, trace_criteria, Square sandbox tools
├── load/                        load-test seed and runner (T4.14)
├── .github/                     ci.yml (7 jobs), dependabot.yml
├── Dockerfile, compose.yaml, render.yaml, alembic.ini
├── pyproject.toml, uv.lock, .python-version (3.12)
└── README.md, CLAUDE.md, NEEDS-YOU.md, .env.example, skills-lock.json
```

Present on this machine but not in Git (ignored or excluded) [RUN]: `.env`, `.env.bak`,
`stockpulse.db` (667 KB) and `stockpulse.db.bak-20260910-192545`, `stockpulse.egg-info/`, `var/`
(uploads, demo database), `LEGAL-HANDOFF.md` (in `.git/info/exclude`), `.agents/`, `.claude/`;
`vision.md` is untracked.

### 1.2 Entry points [CODE]

| Process | Command | Code |
|---|---|---|
| Web | `uvicorn app.main:app` (Dockerfile `CMD`) | `app/main.py` |
| Scheduler | `python -m app.cli scheduler` (render.yaml worker, compose `scheduler`) | `app/cli.py`, `app/orchestration/scheduler.py` |
| Operator CLI | `python -m app.cli …` (plans, migrations, secrets rotation, …) | `app/cli.py` (795 lines) |
| Demo | `uv run python scripts/demo.py` → `var/demo.db` | `app/demo_business.py`, `app/providers/simulated.py` |
| Load test | `python -m load.seed`, `python -m load.run` | `load/` |

In development the web process also runs the scheduler (`settings.embedded_scheduler`,
`app/main.py:87`); deployed, it runs only in the scheduler process.

### 1.3 Configuration and environment [CODE]

- All settings are environment variables read by `Settings` in `app/config.py` (52 fields);
  `.env` is read except under `APP_ENV=test`. Startup refuses SQLite or placeholder secrets when
  deployed (`require_deployable`, `app/main.py:79`).
- `.env.example` documents most settings but omits `S3_*`, `ORDERS_INTERVAL_MINUTES`,
  `RECONCILIATION_INTERVAL_HOURS` and `RUN_SCHEDULER_IN_WEB`, which `config.py` reads.
- Templates can reach only `PublicSettings` (`app_base_url`, `support_email`;
  `app/web/templating.py:36`); a test enforces it.

### 1.4 Build and deployment [CODE]

| File | What it does |
|---|---|
| `Dockerfile` | `python:3.12-slim`; installs exactly `uv.lock` (hash-checked) without dev deps; non-root user; one image, two roles |
| `render.yaml` | Staging on Render: web service, scheduler worker, Postgres 16; storage in the database (ADR-0024); deploys `main` when checks pass |
| `compose.yaml` | Local production replica: Postgres 16, web, scheduler, named volumes |
| `.github/workflows/ci.yml` | Docs contract + SQLite suite; axe in Chromium; standalone (no POS) suite; PostgreSQL 16 suite (no skips); ruff + mypy; pip-audit; Docker build whose versions must match `uv.lock` |
| `.github/dependabot.yml` | Weekly dependency, action and image updates |

There is **no frontend build step**: no Node, no bundler, no CSS preprocessor, no asset
fingerprinting. Static files are served as-is from `/static` (`app/main.py:116`).

---

## 2. Technology stack and dependencies

### 2.1 Stack [RUN] (versions installed in `.venv` from `uv.lock`)

| Concern | Technology |
|---|---|
| Language | Python 3.12 (`requires-python >= 3.11`); HTML/Jinja; vanilla JavaScript in 3 templates |
| Package manager | uv (`uv.lock`, `[tool.uv] package = false`: never packaged) |
| Web framework | FastAPI 0.162 on Starlette 1.10, uvicorn 0.54 |
| Rendering | Server-side Jinja2 3.1 via `Jinja2Templates` (`app/web/templating.py`) |
| Frontend framework | **None.** No SPA, no HTMX (approved by ADR-0007 but not adopted), no Alpine |
| Styling | Hand-written CSS: an inline `<style>` block in `base.html`, `static/landing.css`, inline `style=""` |
| UI component library | **None** |
| Icons, charts | None (no SVG icon set, no chart library, no `<canvas>`) |
| Client libraries | ZXing (vendored `static/vendor/zxing.min.js`, 336 KB) for camera barcode reading |
| Fonts | Google Fonts: Inter, Inter Tight, IBM Plex Mono (third-party request on every page) |
| ORM / migrations | SQLAlchemy 2.1, Alembic 1.20 |
| Databases | PostgreSQL 16 (deployed, CI); SQLite (dev, fast tests) |
| Jobs | APScheduler 3.11 driving a database-backed job queue (`app/jobs.py`) |
| Auth | Server-side session rows + signed cookie (Starlette `SessionMiddleware`), bcrypt, TOTP (pyotp) + QR (segno) |
| Crypto | `cryptography` Fernet / MultiFernet key ring (`app/crypto.py`) |
| HTTP client | httpx 0.28 (Square) |
| Integrations | `stripe`, `anthropic` 2.6, `boto3` (S3-compatible storage), `sentry-sdk`, `smtplib`, Pillow |
| Tests | pytest 8+, pytest-asyncio, FastAPI `TestClient`, Playwright + axe-playwright-python (browser job) |
| Quality | ruff (incl. bandit rules), mypy (strict for `transform`, `access`, `ledger`), pip-audit in CI |

### 2.2 Dependency policy [CODE]

New dependencies require the owner's approval (CLAUDE.md; ADR-0023 lists the pre-approved set:
TOTP library, an XLSX reader, vendored HTMX, Playwright, axe, ruff, mypy, pip-audit). Any frontend
toolchain (Node, a CSS framework, a component library) would be a new dependency.

---

## 3. Frontend architecture

### 3.1 Shape [CODE]

A classic server-rendered multi-page application. Every screen is a FastAPI route that queries
through the services and returns `templates.TemplateResponse(...)`. Interaction is HTML forms
posting to the same origin, followed by a **303 redirect** (Post/Redirect/Get) — 174 such
redirects in `app/web/` [RUN].

```mermaid
flowchart LR
  B[Browser] -->|GET page| R[FastAPI route in app/web]
  B -->|POST form + csrf_token| R
  R -->|require_permission / require_org| S[security.py + access/]
  R --> SV[domain services app/*.py]
  SV --> T[transform/ pure rules]
  SV --> L[ledger/ posting]
  SV --> DB[(PostgreSQL / SQLite)]
  R -->|TemplateResponse| J[Jinja templates]
  R -->|303 + flash in session| B
  SV -->|enqueue| Q[(jobs table)]
  Q --> SCH[scheduler process]
```

### 3.2 Routing [RUN]

The app was imported and its route table walked: **222 routes** in 43 routers, all mounted flat
in `app/main.py:118-160` (no prefixes; each route spells its full path).

| Area | Prefix | Routes | Auth |
|---|---|---|---|
| Marketing / legal | `/`, `/pricing`, `/terms`, `/privacy`, `/subprocessors`, `/support` | 6 | Public |
| Authentication | `/signup`, `/login`, `/login/code`, `/logout`, `/password/*`, `/verify-email`, `/invitations/accept` | 15 | Public / session |
| Business application | `/app/**` | 183 | Session + permission key |
| Billing | `/billing/*` | 4 | Permission; webhook by Stripe signature |
| POS connect | `/connect/square`, `/connect/square/callback` | 2 | `pos.manage` |
| Founder console | `/founder/**` | 8 | Founder email + fresh two-step code; 404 otherwise |
| Webhooks | `/webhooks/square`, `/webhooks/resend` | 2 | Provider signature |
| Operations | `/healthz`, `/readyz` | 2 | Public |

`/app/**` by sub-area (routes): catalog 25, settings 16, sales 11, items 10, locations 9,
expiring 8, products 8, scan 7, receiving 7, deliveries 7, suppliers 7, waste 6, counts 5,
mappings 5, promotions 5, recipes 5, team 5, connection 4, onboarding 4, exceptions 3,
exports 3, production 3, and 1–2 each for floor, health, modifiers, reorder, report, reports,
usage, valuation, audit, subscription, sync, sessions, organizations, verify-email.
Appendix A lists every page (GET) route with its template and permission.

Route module and URL do not line up [CODE]: `app/web/dashboard.py` serves `/app`, all eight
`/app/expiring/**` routes, `/app/items/{id}/count`, `/app/items/{id}/thresholds`, `/app/report`,
`/app/sync` and the Square OAuth pair `/connect/square*`; `web/health.py` serves `/app/reorder`;
`web/locations.py` serves `POST /app/settings/business`; `web/valuation.py`, `web/stock.py` and
`web/costing.py` serve routes under `/app/catalog/{id}/…`.

### 3.3 Templates and layouts [RUN]

| Folder | Files | Layout | Purpose |
|---|---|---|---|
| `base.html` | 1 | — | The **only** page layout: head, fonts, the app's entire CSS, header/nav, banners, footer, confirm script |
| `app/` | 64 | `base.html` (62); 2 partials | Business application screens |
| `auth/` | 8 | `base.html` | Sign-up, login, two-step code, reset, verify, invitation, Stripe hand-off |
| `marketing/` | 6 | `landing.html` standalone; 5 extend `base.html` | Landing, pricing, terms, privacy, sub-processors, support |
| `founder/` | 4 | `base.html` | Founder console |
| `email/` | 20 | standalone (10 HTML + 10 text pairs) | Transactional and report email |

Reuse inside templates is minimal [RUN]: 79 templates extend `base.html`; one `{% include %}`
(`app/_sales_status.html` in the dashboard); six macros, all local to one template
(`base.html` nav, `item_form.html`, `reports.html` ×2, `team.html` ×2). There is no shared
component/macro library: tables, forms, cards and notices are written out by hand in each page.
`app/_health_block.html` is not referenced anywhere [RUN].

### 3.4 The marketing / application boundary [CODE]

```mermaid
flowchart TB
  subgraph Marketing_landing["landing.html + static/landing.css"]
    L["/ (own header, nav, footer, 1680px container, rem/clamp type)"]
  end
  subgraph Base_layout["base.html (inline CSS, 1180px container)"]
    P["/pricing /terms /privacy /subprocessors /support"]
    A["auth/*: /signup /login /login/code /password/* /verify-email"]
    APP["app/*: every /app screen"]
    F["founder/*"]
  end
  subgraph Email["email/* (inline styles, pre-redesign palette)"]
    E[10 messages]
  end
  L -->|Sign in / Start| A
  P --> A
  A -->|"landing(): Employee to /app/floor, others to /app"| APP
```

- The only real separation is the landing page. The other public pages and all auth pages use the
  application layout, so moving from `/` to `/pricing` changes header, navigation, container width
  and type scale.
- `base.html` chooses its chrome by whether the route put `tenant` in the template context
  (`base.html:246`): application navigation if present, public links (Pricing, Log in, Start
  free) otherwise. It also reads `request.state.permissions`, `businesses`, `email_verified`,
  `mfa_prompt`, `support` and `tz`, which `require_org()` sets (`app/security.py`). This is an
  implicit contract: 63 route contexts pass `tenant` explicitly; none was found missing it.

### 3.5 Navigation [CODE]

One horizontal bar (`base.html:252-266`), filtered by permission: for an Owner, 20 links —
Today, Inventory, Items, Products, Scan, Receiving, Deliveries, Counts, Expiring, Sales, Import,
Usage, Production, Waste, Exceptions, Promotions, Reorder, Suppliers, Reports, Settings — plus a
business switcher and Log out. Below 720px it becomes a horizontally scrolling strip. Health,
Valuation, Report, Locations, Team, Audit, Mappings, Connection, Exports and Subscription are
reached from Settings or the dashboard. Active state is `a.here` + `aria-current="page"`.

### 3.6 State, data flow and client-side code [CODE]

| Concern | Implementation |
|---|---|
| Client state | None beyond the page. Server session (row + signed cookie) holds identity, membership choice, CSRF token and one-shot flash |
| Messages after an action | `flash()` into the session (125 calls), read by 24 routes; 44 template notices keyed on query parameters (`?verified=1`, `?verification=sent`) |
| Confirmations | `data-confirm` on a form + one delegated listener in `base.html:340` calling `window.confirm` (4 uses). No modal or `<dialog>` anywhere |
| API communication | Form posts. JSON only for the scanner: `fetch` in `app/scan.html` to `/app/scan/lookup|link|receive|count|expiry` with `X-CSRF-Token` (7 JSON responses in `web/scanning.py`), plus `/readyz` |
| Other JavaScript | `receiving_review.html` reloads every 4 s while an invoice is read; `auth/to_checkout.html` auto-submits to Stripe; `scan.html` holds 390 lines of inline JS (camera, ZXing, vibrate) |
| Progressive disclosure | 4 `<details>` elements |

### 3.7 Authentication flows (as the UI experiences them) [CODE]

1. **Sign-up** `/signup` → business + Owner created → verification email → optional Stripe
   checkout hand-off (`auth/to_checkout.html`) → `/app` with onboarding checklist.
2. **Sign-in** `/login` → if two-step is on, `/login/code` (no other path signs them in) →
   `landing()` (`app/security.py:305`): Employee → `/app/floor`, everyone else → `/app`.
3. **Shared floor device**: an Employee account picks the acting member on `/app/floor`.
4. **Email verification** gates AI and outside connections (`require_verified`); `base.html`
   shows a resend banner until done.
5. **Password reset**, **invitations** (`/invitations/accept`), **log out everywhere**, **switch
   business** (multi-membership), **founder** verification and read-only **support sessions**.
6. **Read-only business** (trial ended, unpaid): every page shows the subscription banner; write
   routes are refused (`require_writable`).

### 3.8 Styling architecture and assets

See §5. Assets: one CSS file, one vendored JS library, data-URI favicon and grain texture, no
images, no icon set, Google-hosted fonts.

---

## 4. Backend architecture

The backend is a **modular monolith** with strict, test-enforced write rules. It is not a target
of this redesign; this section records what a new frontend must call and must not bypass.

### 4.1 Layers [RUN — import graph built over `app/`]

```mermaid
flowchart TB
  WEB["web/ routers + middleware"] --> SEC["security.py, access/ (OrgContext, scoped queries)"]
  WEB --> SVC["domain services app/*.py (the only writers)"]
  WEB --> ORCH["orchestration/ (scheduler, pipelines, views)"]
  ORCH --> SVC
  SVC --> LED["ledger/ posting, daily totals, history, verify"]
  SVC --> TR["transform/ pure rules"]
  SVC --> PROV["providers/ adapter contract"]
  PROV --> SQ["providers/square"]
  SVC --> EXT["extract/ (Anthropic)"]
  SVC --> NOT["notify/ (SMTP, Resend)"]
  SVC --> M["models.py + db.py"]
  LED --> M
```

- `transform/` imports no I/O library (no SQLAlchemy, httpx, FastAPI, SDKs) [RUN]; it imports
  only `app.units`, itself pure.
- Highest fan-in: `app.models` (112 importers), `app.access` (98), `app.db` (54),
  `app.security` (46), `app.config` (42), `app.web.templating` (41).
- **One import cycle** [RUN]: `app.models` → `app.catalog` → `app.access` → `app.models`, made
  to work by importing `app.catalog` at the bottom of `models.py` (`app/models.py:2665`,
  `# noqa: E402`) and by `app/catalog.py:16-18` importing the `app.access` module rather than
  its names. Fragile to reordering.
- Presentation is coupled to the ORM: 40 of 51 `web/` modules import `app.models` at module
  level; 36 call `db.commit()` — routes own the transaction, services flush. No raw `select(` in `web/`.

### 4.2 Business logic organisation [CODE]

Each domain has one service module that is the only writer of its tables, each guarded by a
test. The full rules are in `CLAUDE.md`; the ones a redesign touches most:

| Domain | Service (sole writer) | Notes |
|---|---|---|
| Stock movements, balances | `ledger/posting.py` (`post_transaction`, `reverse_transaction`) | Balance = Σ movements, verified nightly (`ledger/verify.py`) |
| Counts | `counts.py`, `post_count()`, `post_opening()` | Compared with `balance_at()` the line's own time |
| Adjustments | `adjustments.py` | Below zero only with `adjustment.override_negative` + reason |
| Batches / FEFO | `batches.py`, `batch_remaining()` | Nothing stores a remaining quantity |
| Waste | `waste.py` | 30-minute self-void, then `waste.void` + reason |
| Production | `production.py` | |
| Receiving | `receivings.py` (manual), `orchestration/receiving.py` (photo pipeline) | Posts exactly once |
| Costs | `costs.py` (`set_cost`, `override_cost`), `costing.py` | Past figures use snapshot cost |
| Items / categories | `items.py`, `catalog.py`, `item_import.py` | Deactivated, never deleted |
| Products / recipes | `products.py`, `recipes.py` (versioned), `recipe_reprocess.py` | |
| Sales | `sales.py` (`record_sale`), `daily_sales.py`, `sales_import.py`, `usage.py`, `order_ingestion.py`, `sales_modes.py` | One source of record per location-day |
| Exceptions | `exceptions.py` | The "needs attention" list |
| Team, settings, audit | `team.py`, `business_settings.py`, `audit.py` | Audit append-only |
| Plans / billing | `plans.py`, `entitlements.py`, `billing.py`, `orchestration/stripe_events.py` | Core never gated by plan |
| Export / deletion | `exports.py`, `deletion.py`, `forget.py` | |

### 4.3 Data model and migrations [RUN]

- **86 tables** in `app/models.py`; 74 carry `tenant_id`. Global tables: `users`, `sessions`,
  `auth_tokens`, `recovery_codes`, `tenants`, `plans`, `entitlements`, `throttles`,
  `email_suppressions`, `stored_files`, `founder_alerts`, `heartbeats`.
- Frozen history tables that nothing may write again: `alerts` (DM-8), `inventory_counts`,
  `inventory_events` (DM-7), `sold_items`, `stock_balances` [CODE].
- **79 Alembic revisions**, single head `a4c7e2f9b6d1`. Custom column types: `Qty` (exact
  decimal) and `UTCDateTime` (aware UTC only) in `app/db.py`.

### 4.4 Authentication and authorisation [CODE]

- Sessions are database rows; the cookie carries only a token (`app/security.py:49-104`).
  Passwords bcrypt. Two-step sign-in TOTP + recovery codes (`app/mfa.py`, `web/mfa.py`).
- Five roles — `owner`, `administrator`, `manager`, `employee`, `read_only` — mapped to 39
  permission keys (`app/access/permissions.py`). Every product route declares
  `require_permission("key")`; templates hide controls with `can(request, key)`; money is shown
  only with `inventory.view_costs`.
- Tenancy: `require_org()` resolves the membership (or a founder's support session); queries use
  `select_scoped` / `get_scoped`; a test fails on raw queries in `web/` and `orchestration/`.
- Middleware, outermost first (`app/main.py:95-112`): `RequestContext` → `SecurityHeaders` (CSP
  with per-request nonce, HSTS, nosniff, frame deny) → `Admission` (DB pool gate) → `BodyLimit`
  → `SessionMiddleware` → `CSRFProtect`.
- Throttling for credential and email forms (`app/throttle.py`).

### 4.5 Background jobs [CODE]

- Queue: `jobs` table; `enqueue(...)` with dedupe keys; at-least-once; retries with back-off
  (`app/jobs.py`, `app/transform/jobs.py`). **15 job kinds**: evaluate_exceptions,
  send_alert_digest, send_weekly_report, extract_document, verify_ledger, consume_sale,
  connection_revoked_email, reprocess_mapping, reprocess_recipe, sync_subscription, export_data,
  delete_business, ingest_orders, refresh_catalog, reconcile_orders.
- Scheduler (`app/orchestration/scheduler.py:273-390`): queue runner, evaluations, order
  ingestion (5 min), reconciliation (6 h), catalog refresh (60 min), due reports, trial closing,
  heartbeat (1 min), founder alerts, retention deletions, export expiry, invoice-photo expiry,
  throttle pruning, ledger verification, health snapshots. One active scheduler under a Postgres
  advisory lock (`LeaderLock`, `app/db.py:228`).
- UI consequence: invoice reading, exports, recipe/mapping reprocessing and POS reads are
  asynchronous; screens poll or show status (e.g. the 4-second reload on invoice review).

### 4.6 Files [CODE]

`app/storage.py`: `LocalStorage`, `S3Storage`, `DatabaseStorage` (Render staging) behind one
protocol. Upload type is detected from bytes; requests larger than any upload are refused before
reading (`web/body_limit.py`); `upload_bytes()` caps reads. Invoice photos expire on a schedule.

### 4.7 Notifications [CODE]

Email only (no SMS, push or in-app inbox). `app/notify/email.py` renders an HTML + text pair
from `templates/email/` and sends over SMTP with per-kind senders; bounces and complaints arrive
by the Resend webhook (`/webhooks/resend`, `app/notify/resend.py`) and become suppressions.
Ten message types (§3.3). The dashboard's "needs attention" list is the in-app counterpart.

### 4.8 Subscription and billing [CODE]

Plans and entitlements are data (`app/plans.py`, `app/entitlements.py`); prices are set by
`app.cli plans`. Stripe Checkout and Customer Portal (`web/billing.py`), webhook →
`orchestration/stripe_events.py`. Trial (`TRIAL_DAYS`, 30) and grace (`GRACE_DAYS`, 7). A feature
outside the plan renders `app/not_entitled.html` with status 402 (`app/main.py:163`).

---

## 5. Existing design and styling architecture

### 5.1 Where styles live [RUN]

| Source | Scope | Size |
|---|---|---|
| `<style>` in `base.html:13-238` | The entire app, auth, founder and four of five marketing pages | 81 classes |
| `app/web/static/landing.css` | Landing page only ("Self-contained: this page does not use base.html") | 299 lines, 95 classes |
| `<style>` in `app/scan.html` | Scanner page | 13 classes |
| `style="…"` attributes | 603 across templates; most in `receiving_review` (38), `dashboard` (33), `settings` (31), `weekly_report` email (26), `catalog_item` (22) | — |
| Email templates | Inline styles only | 10 HTML files |

Because the app's stylesheet is inline, it is re-sent with every page and cannot be cached
separately [OBS]. CSP keeps `style-src 'unsafe-inline'` because of the inline styles
(`app/web/headers.py:9-25`).

### 5.2 Design tokens [CODE]

The redesign commit `22ee0b5` (2026-09-19) aligned the app with the landing palette; the email
templates were not included.

| Role | App (`base.html` `:root`) | Landing (`landing.css` `:root`) | Email (inline) |
|---|---|---|---|
| Text | `--ink #15140F`, `--ink-2 #26241D` | `--ink #15140F`, `--graphite #3A372E` | `#14211c` |
| Page background | `--bg #F5F2EB` | `--paper #F5F2EB`, `--bone #EBE6DA` | `#f7faf8` |
| Surface | `--card #FFFDF8`, `--sunk #EFEADD` | `--white #FFFDF8` | `#fff`, `#f2f6f4` |
| Muted text | `--muted #6C6757` | `--muted #6C6757`, `--muted-dk`, `--body-dk` | `#5d6f67` |
| Borders | `--line #DCD5C5`, `--line-soft #E7E1D3` | `--line #DCD5C5`, `--line-dk #37342C` | `#dbe4df` |
| Brand accent | `--accent #C24326`, `--accent-dark #A9381F`, `--accent-wash` | `--accent #C24326`, `--accent-ink`; hover hard-coded `#A9381F` | green `#1f6f4a` |
| Status | `--green`, `--warn`, `--danger` + `-wash` variants | `--green` only | `#12855f` |
| Radius | `--r-sm 6px`, `--r 10px`, `--r-lg 14px`, `--r-pill` | `--r-chip 2px`, `--r-panel 10px`, `--r-pill` | 12px, 8px literals |
| Shadow | `--shadow-sm`, `--shadow`, `--shadow-lg` (warm-tinted) | none | none |
| Spacing | **no tokens**; px literals | `--pad`, `--sec` (clamp) | literals |
| Z-index | `--z-head 40` | — | — |

Same hex values, different token names (`--bg`/`--paper`, `--card`/`--white`); hard-coded
colours remain inside rules (`#FBF8F0` row hover, `#CEC5B0` field hover, dimension pill tints,
`#FFF6F2` button text).

### 5.3 Typography [CODE]

Inter (body), Inter Tight (headings, figures), IBM Plex Mono (labels, table headers). App:
16px/1.55 body; `h1` clamp(28px, 3.4vw, 38px); `h2` 22px; `h3` 17px; label 13px; table 14px;
`th` and `.stat-label` 11px mono uppercase, tracking .16em; `.stat` 28px; health score 52/72px.
Landing: rem and clamp scale (`.d1` up to 6.1rem, `.h2` up to 3rem). Two unrelated scales.

### 5.4 Components (class conventions in `base.html`) [RUN — usage counted across templates]

| Component | Classes | Uses | Notes |
|---|---|---|---|
| Button | `.btn`, `.btn.secondary`, `.btn.small` | 203 | Pill-shaped; accent fill; `[disabled]`/`.is-disabled` |
| Card | `.card` | 185 | Paper surface, soft border |
| Field | `.field` > `label` + `input/select/textarea` | 209 | Inputs full-width by default |
| Row | `.row` (flex, children `1 1 160px`) | 52 | The only form layout helper |
| Grid | `.grid.cols-3`, `.grid.cols-4` | 7 | `cols-2` used by `pricing.html` but **not defined** (renders one column) |
| Table | `table` inside `.table-wrap` | 81 tables / 60 wraps | Mono uppercase headers, tabular figures |
| Notice | `.notice.ok/.error/.warn` | 118 | Flash and inline messages |
| Status pill | `.pill.<status>` | 49 | Status class is often a data value: `pill {{ row.status }}` |
| Stat | `.stat`, `.stat-label` | 53 | KPI tiles |
| Text utilities | `.small` (631), `.muted` (307), `.lede`, `.num`, `.visually-hidden` | — | |
| Navigation | `header.site nav a`, `.here` | — | §3.5 |
| Floor tiles | `.floor-tasks`, `.floor-task` | — | Employee home |
| Modal / dialog / tabs / dropdown / toast | — | 0 | Not present |

Defined in neither `base.html` nor `scan.html` but used [RUN]: `inline-form` (9 templates),
`badge` (3), `danger` (2), `pick-list` (2), `attention`, `floor-person`, `dimension-head`,
`recipe-card`, `recipe-row`, `sales-status`, `cols-2`.

Defined but with no producer found [RUN + CODE]: the order-status pills `pending_payment`,
`allocated`, `paid`, `packed`, `picked_up`, `cancelled`, `released`, `refunded`
(`base.html:127-131`) — no Python value produces them; they match the snack-box module removed in
T0.05 [OBS]. `.is-disabled` is unused.

Class-name collisions between the two stylesheets [RUN]: `.pill` (a status badge in the app, the
primary CTA button on the landing page), `.card`, `.small`, `.num`, `.wrap`.

### 5.5 Responsive behaviour and accessibility [CODE]

- Breakpoints: app 720px (header/nav), 760px (health grid), 480px (floor tiles); landing 1240,
  1080, 760px; `pointer: coarse` raises every control to 44px (UX-03).
- `prefers-reduced-motion` honoured in both stylesheets; skip link; visible focus ring
  (`:focus-visible`, accent outline); `aria-current` on nav; 81 `aria-*` and 36 `role=`
  attributes.
- axe (WCAG 2.1 AA) runs in Chromium on every Owner and Employee page in CI
  (`tests/test_browser_accessibility.py`); `tests/test_accessibility.py` checks headings,
  announced messages, focus and the 44px rule by reading `base.html` itself
  (`tests/test_accessibility.py:184`).

---

## 6. Integrations and external services [CODE]

| Service | Purpose | Code | Notes |
|---|---|---|---|
| **Square** | OAuth connect, catalog, orders, refunds, webhooks, optional inventory write-back | `app/providers/square/` (adapter, client, normalize, oauth, webhooks); seams `app/orchestration/sync.py`, `app/web/webhooks.py`; connections `app/connections.py` | Scopes `MERCHANT_PROFILE_READ, ITEMS_READ, ORDERS_READ`; `SQUARE_WRITE_BACK` off by default; Square's counts never change stock |
| POS adapter contract | Provider-neutral types | `app/providers/base.py`, `adapter_for()` | `providers/simulated.py` for the demo |
| **Anthropic** | Invoice reading, printed expiry dates | `app/extract/invoice.py` (`ClaudeInvoiceExtractor`), `app/extract/expiry.py` | Model from `EXTRACTOR_MODEL`; stub extractors without a key; `require_verified` gate |
| **Stripe** | Checkout, portal, subscription sync, webhook | `app/billing.py`, `app/web/billing.py`, `app/orchestration/stripe_events.py`, `subscriptions.py` | |
| **SMTP** (Resend in staging) | All email | `app/notify/email.py` | Per-kind senders |
| **Resend** webhook | Bounces/complaints → suppressions | `app/notify/resend.py`, `app/web/email_webhooks.py` | Signed (Svix-style) |
| **S3-compatible** storage | Uploads, exports | `app/storage.py` (`S3Storage`) | Or local disk, or Postgres |
| **Sentry** | Errors, optional traces | `app/monitoring.py` (scrubbing) | |
| **Render** | Staging hosting | `render.yaml` | |
| **Google Fonts** | Web fonts on every page | `base.html:10-12`, `landing.css:2`, CSP in `web/headers.py` | Not listed on `/subprocessors` (§7, R-18) |
| ZXing | Barcode decoding in the browser | `static/vendor/zxing.min.js` | Vendored; no network |

Webhooks are stored once by event id before acting (`app/webhook_events.py`) and processed by
jobs.

---

## 7. Technical debt and architectural risks

Ordered by relevance to the redesign.

| # | Finding | Tag |
|---|---|---|
| R-01 | **Approved decisions forbid the likely redesign shape.** ADR-0007 (ID-07, C-43) keeps server-rendered Jinja and allows only vendored HTMX for floor screens; [TARGET_ARCHITECTURE §7](../roadmap/TARGET_ARCHITECTURE.md) says "No SPA framework, no CSS framework swap". A separate frontend project, a JS framework or a CSS framework needs an owner decision and a superseding ADR before Phase 2 design work; new dependencies need approval (ADR-0023). | [CODE] [INV] |
| R-02 | **No API for a decoupled frontend.** Pages are HTML from routes that call services directly; only the scanner speaks JSON (7 responses). Messages travel via session flash and query parameters. A client-rendered frontend would require a JSON API for ~180 `/app` routes, re-implementing permission/cost filtering (`without_costs`), CSRF and the PRG flows. The roadmap plans only `POST /api/v1/sales` (R1.1) and a public API later. | [CODE] |
| R-03 | **Design system is not separable today.** The app's tokens and components live inline in `base.html`; landing has its own file with different token names; emails use the pre-redesign green palette with each of the 10 files repeating its own wrapper. | [RUN] |
| R-04 | **Class collisions** (`.pill`, `.card`, `.small`, `.num`, `.wrap`) between app and landing CSS: merging stylesheets naively will restyle one side. | [RUN] |
| R-05 | **603 inline `style=""` attributes** — spacing and layout decisions scattered through templates; also why CSP must allow inline styles. | [RUN] |
| R-06 | **Undefined classes** in use (`inline-form`, `badge`, `danger`, `pick-list`, …, `cols-2`): either dead hooks or intended styles never written; `pricing.html` grid is affected. | [RUN] [INV] |
| R-07 | **Dead styles/templates**: snack-box order-status pills (`base.html:127-131`), `.is-disabled`, `app/_health_block.html` (unreferenced). Not deleted. | [RUN] [OBS] |
| R-08 | **Implicit layout contract**: chrome depends on `tenant` in context plus six `request.state` values set in `require_org()`. Marketing, auth, app and founder share one layout. | [CODE] |
| R-09 | **Router files don't follow URLs** (§3.2): `web/dashboard.py` (623 lines, 38 internal imports — the highest fan-out in `app/` after `main.py`) mixes dashboard, expiry, item count, thresholds, report, sync and Square OAuth. An IA redesign must map by route, not by file. | [RUN] |
| R-10 | **Navigation scale**: 20 top-level links for an Owner; overlapping concepts (Receiving vs Deliveries; Sales vs Import vs Usage; Report vs Reports vs Health vs Valuation; `/app/health` inventory health vs `/founder/health` vs `/healthz`). | [CODE] [OBS] |
| R-11 | **Tests are coupled to markup and copy**: 389 lines in 74 test files read response text; `test_accessibility.py:184` parses `base.html` for the coarse-pointer CSS. Redesign changes will fail tests that must be updated deliberately, not weakened. | [RUN] |
| R-12 | **Import cycle** `models → catalog → access → models` held together by a bottom-of-file import (`app/models.py:2665`). Restructuring modules can break start-up. | [RUN] |
| R-13 | **ORM in the presentation layer**: 40 of 51 web modules import `app.models`; 36 commit. Fine for SSR; it means a template's data is whatever the route assembled, with no view-model layer to reuse. | [RUN] |
| R-14 | **Documentation drift**: README "Layout" lists `app/load/` (does not exist) and `notify/` as SMTP only; "Deliberately not built" still says "no role-based permissions" and "no multi-provider abstraction" (both exist). TARGET_ARCHITECTURE §7 places the design system in `app/web/static/` (it is inline in `base.html`). `.env.example` misses four settings (§1.3). | [CODE] |
| R-15 | **Naming spread**: `stockpulse` (package, Docker user, compose project, DB file), `inventoryos` (Render services, CI image tag, stored code), Vontry (product). Deliberate (C-55) but relevant to any restructuring. Route parameter `/app/scan/codes/{stock_item_id}` names a table removed by ADR-0099. | [CODE] |
| R-16 | **No asset pipeline**: no fingerprinting or cache-busting for `/static`; adding a frontend toolchain adds Node to the Dockerfile and CI. | [CODE] |
| R-17 | **No coverage measurement** configured (no pytest-cov), no visual regression tests, no tests for the 390 lines of scanner JavaScript. | [CODE] |
| R-18 | **Google Fonts** loaded on every page (visitor IP to Google) but Google is not on the sub-processor list; also a render-blocking third-party request. Needs a privacy/legal look; self-hosting is the usual fix. | [INV] |
| R-19 | **Local artefacts** outside Git: `stockpulse.db` + 2026-09-10 backup, stale `stockpulse.egg-info/` (project is never packaged), `.env.bak`. Not deleted. | [RUN] |
| R-20 | Frozen history tables (`alerts`, `inventory_counts`, `inventory_events`, `sold_items`, `stock_balances`) remain in the schema; a redesign must not surface them as live data. | [CODE] |
| R-21 | Large single modules (`models.py` 2,665 lines, `demo_business.py` 1,301, `sales.py` 1,023, `items.py` 987). Not a redesign issue. | [RUN] |
| R-22 | **One test fails locally, twice in a row**: `tests/test_load.py:170` drives three virtual users for 0.3 s and expects at least one screen sample; on this Windows machine none completes inside the window (`AssertionError: the others went on to open their screens`). Timing-dependent; whether it passes in CI was not checked (no `gh` here). Not changed. | [RUN] [INV] |

No `TODO`/`FIXME`/`XXX`/`HACK` markers exist in `app/`, `tests/`, `scripts/` or `load/` [RUN].

---

## 8. Existing functionality that must be preserved

### 8.1 User-facing workflows → screens → services → outside services [CODE]

| Workflow | Screens (routes) | Services / jobs | Outside |
|---|---|---|---|
| Sign-up, trial, verify, subscribe | `/signup`, `/verify-email`, `/billing/*`, `/app/subscription` | `security.py`, `billing.py`, `stripe_events.py` | Stripe, email |
| Sign-in, two-step, reset, invitation, switch business | `/login`, `/login/code`, `/password/*`, `/invitations/accept`, `/app/organizations/switch` | `security.py`, `mfa.py`, `team.py` | email |
| Onboarding checklist, opening count | `/app` checklist, `/app/onboarding/*` | `onboarding.py`, `counts.py` | |
| Dashboard: needs attention, money, sales status | `/app` | `orchestration/dashboard.py`, `exceptions.py`, `sales_status.py` | |
| Employee floor home | `/app/floor` | `floor_person()` | |
| Items, categories, units, packages, levels, cost | `/app/catalog/**`, `/app/items/import`, `/app/items/quick-add` | `items.py`, `catalog.py`, `item_import.py`, `costs.py` | |
| Counts (session, batch, opening) | `/app/counts/**`, `/app/expiring/batches/*/count` | `counts.py`, `batches.py`, ledger | |
| Adjustments, stock history | `/app/catalog/{id}/adjust`, `/history` | `adjustments.py`, `ledger/history.py` | |
| Receiving from an invoice photo | `/app/receiving/**` | `orchestration/receiving.py`, job `extract_document`, `receivings.py` | Anthropic |
| Manual deliveries | `/app/deliveries/**` | `receivings.py` | |
| Barcode scanning (count, receive, link, read date) | `/app/scan/**` | `orchestration/scanning.py`, `extract/expiry.py` | Anthropic, camera |
| Expiry, batches, FEFO, disposal | `/app/expiring/**` | `batches.py`, `waste.py` | |
| Waste log and report | `/app/waste/**` | `waste.py` | |
| Production | `/app/production/**` | `production.py` | |
| Products, variations, modifiers, recipes | `/app/products/**`, `/app/modifiers/*`, `/app/recipes/**` | `products.py`, `recipes.py`, job `reprocess_recipe` | |
| POS: connect, locations, mappings, sync | `/connect/square*`, `/app/connection/**`, `/app/mappings/**`, `/app/sync` | `connections.py`, `pos_catalog.py`, `mappings.py`, `order_ingestion.py`; jobs `ingest_orders`, `refresh_catalog`, `reconcile_orders`, `reprocess_mapping`, `consume_sale` | Square |
| Sales without a POS | `/app/sales/daily/**`, `/app/sales/import/**`, `/app/usage` | `daily_sales.py`, `sales_import.py`, `usage.py`, `location_days.py` | |
| Sales source switch | `/app/locations/{id}/sales-source` | `sales_modes.py` (`cut_over`) | Stripe (plan sync) |
| Exceptions | `/app/exceptions/**` | `exceptions.py`, job `evaluate_exceptions` | email digest |
| Reorder, suppliers | `/app/reorder`, `/app/suppliers/**` | `reorder.py`, `suppliers.py` | |
| Reports, valuation, health, promotions | `/app/reports`, `/app/report`, `/app/valuation`, `/app/health`, `/app/promotions` | `reports.py`, `costing.py`, `orchestration/health.py`, `promotions.py` | weekly email |
| Settings: business, alerts, locations, team, security, email | `/app/settings/**`, `/app/locations/**`, `/app/team/**` | `business_settings.py`, `team.py`, `audit.py` | email |
| Audit, export, deletion | `/app/audit`, `/app/exports/**`, `/app/settings/deletion` | `audit.py`, `exports.py`, `deletion.py` | storage |
| Founder console, support access | `/founder/**` | `support.py`, `integrity()` | |
| Public site | `/`, `/pricing`, `/terms`, `/privacy`, `/subprocessors`, `/support` | `plans.public_plans()` | |
| Email | 10 messages | `notify/email.py`, jobs | SMTP, Resend |

### 8.2 UI invariants enforced by tests (a redesign must keep them) [CODE]

- Every POST form carries `{{ csrf_field(request) }}`; JavaScript posts send `X-CSRF-Token`;
  logout is a POST.
- Inline `<script>` needs `nonce="{{ request.state.csp_nonce }}"`; no inline event handlers or
  `javascript:` URLs; scripts only from the same origin (CSP).
- Templates see only `PublicSettings`; never the full settings.
- Money only behind `can(request, "inventory.view_costs")`; JSON through `without_costs`.
- Instants through the `local` filter in the business's zone, never UTC.
- Controls appear only when `can(...)` allows; routes still enforce permissions.
- No earlier product name in any template, email or string (`tests/test_brand.py`).
- WCAG 2.1 AA (axe) on every Owner and Employee page; 44px touch targets; announced messages;
  visible focus.
- Read-only, deletion-pending, unverified-email, two-step prompt and support-session banners.
- Upload size limits and upload waits; `data-confirm` confirmations.
- Employees land on `/app/floor`; a shared device acts as the picked member.

---

## 9. Initial observations and recommendations for Phase 2

Recommendations only; nothing here is implemented.

1. **Decide the frontend approach first (owner decision, ADR).** Two viable paths:
   - *Keep SSR, restructure inside it* (consistent with ADR-0007): separate layouts
     (`layouts/marketing`, `layouts/app`, `layouts/auth`), a Jinja macro component library, one
     external, cacheable token + component stylesheet shared by both surfaces, optional HTMX for
     floor screens. Lowest risk: every service, permission, CSRF/CSP rule and most tests keep
     working.
   - *Separate frontend project* (SPA/SSR framework): requires superseding ADR-0007, approving a
     Node toolchain, and building a JSON API for the app's workflows (R-02) — a backend project
     in its own right.
   The audit's evidence favours the first unless a product need (offline, rich client state)
   justifies the second. [OBS]
2. **Extract tokens before restyling**: one token set (colour, type, radius, shadow, spacing,
   z-index) replacing the three diverging ones, including emails. Resolve the `.pill` collision.
3. **Inventory pages, not files**: use Appendix A as the screen list for IA work; regroup the
   20-link navigation around workflows (stock, receiving, sales, reports, settings).
4. **Make the layout contract explicit**: pass a layout/area flag instead of inferring the app
   chrome from `tenant`.
5. **Plan test updates as part of each redesign step** (R-11), keeping axe and the template
   rules green; consider adding coverage reporting.
6. **Clean-ups to propose separately** (each needs approval): dead pills and orphan template,
   undefined classes, README/TARGET_ARCHITECTURE drift, `.env.example` gaps, Google Fonts
   self-hosting, local artefacts.

---

## 10. Unresolved questions

1. Does "one frontend project" mean a separate JS application, or a restructured template layer
   inside this FastAPI app? (Decides R-01/R-02.)
2. Is a JSON API for the business application in scope, or must the backend stay as is?
3. Should the marketing site stay in this deployment, or be hosted separately (static/CDN) while
   sharing the brand tokens?
4. Are transactional emails part of the redesign?
5. Is the current brand (ink, paper, vermilion; Inter/Inter Tight/IBM Plex Mono) the brand to
   keep, or is a new identity coming?
6. Should `vision.md`'s receiving ideas (purchase orders, ordered-vs-delivered table, spend arc)
   be treated as redesign input? Purchase orders are listed under "Deliberately not built"
   (README) and would be a product-scope change.
7. Do the dead pills and `_health_block.html` have a planned use?
8. May this report be linked from the audit index (`docs/audit/README.md`) and the execution
   log? Left unlinked to keep this phase to a single new file.

---

## 11. Verification and limitations

| Check | Result |
|---|---|
| Route table | App imported under `APP_ENV=test`; 222 routes walked with their permission keys and templates [RUN] |
| Import graph | AST over `app/`: one cycle, layer edges, fan-in/out [RUN] |
| CSS | Classes defined in `base.html`, `scan.html`, `landing.css` diffed against classes used in templates [RUN] |
| Schema | `Base.metadata` inspected: 86 tables; `alembic heads`: one head [RUN] |
| Test suite (SQLite, Windows 11, this machine) | 1,652 tests: **1,614 passed, 37 skipped, 1 failed** (browser test deselected) [RUN]. The failure, `tests/test_load.py::test_a_busy_server_refusing_some_sign_ins_is_reported_not_thrown_away`, reproduced in two runs (R-22) |
| Docs contract | `python scripts/check_docs.py` (link check covers this file) |

Limitations: no external service was exercised; the PostgreSQL suite and the browser (axe) job
were not run; no screenshots or visual review of rendered pages; dynamic class names
(`pill {{ status }}`) can hide real uses of classes reported as unused; JavaScript was read, not
executed.

---

## Appendix A — Page (GET) routes [RUN]

Template shown where the route renders one directly; permission is the `require_permission` key
(blank: public or session-only).

| Path | Router | Template | Permission |
|---|---|---|---|
| `/` | marketing | marketing/landing.html | |
| `/pricing`, `/terms`, `/privacy`, `/subprocessors`, `/support` | marketing | marketing/*.html | |
| `/signup`, `/login` | auth | auth/signup.html, auth/login.html | |
| `/login/code` | mfa | auth/mfa_challenge.html | |
| `/password/forgot`, `/password/reset` | accounts | auth/forgot_password.html, auth/reset_password.html | |
| `/verify-email` | accounts | auth/verify_email.html | |
| `/invitations/accept` | team | auth/accept_invitation.html | |
| `/app` | dashboard | app/dashboard.html | inventory.view |
| `/app/floor` | floor | app/floor.html | inventory.view |
| `/app/catalog` | catalog | app/catalog.html | inventory.view |
| `/app/catalog/new` | catalog | app/item_form.html | item.edit |
| `/app/catalog/{id}` | catalog | app/catalog_item.html | inventory.view |
| `/app/catalog/categories` | catalog | app/categories.html | item.edit |
| `/app/catalog/{id}/adjust` | stock | app/stock_adjust.html | adjustment.create |
| `/app/catalog/{id}/history` | stock | app/stock_history.html | inventory.view |
| `/app/catalog/{id}/recipes` | costing | app/item_recipes.html | inventory.view_costs |
| `/app/items/import`, `/app/items/import/{digest}` | item_import | app/item_import.html, app/item_import_rows.html | item.edit |
| `/app/items/quick-add` | item_import | app/item_quick_add.html | item.edit |
| `/app/counts`, `/app/counts/{id}` | counts | app/counts.html, app/count_session.html | inventory.view |
| `/app/onboarding/count` | onboarding | app/opening_count.html | count.record |
| `/app/expiring` | dashboard | app/expiring.html | inventory.view |
| `/app/expiring/batches/{id}` | dashboard | app/batch.html | inventory.view |
| `/app/receiving`, `/app/receiving/{id}` | receiving | app/receiving.html, app/receiving_review.html | receiving.record |
| `/app/deliveries`, `/app/deliveries/{id}` | deliveries | app/deliveries.html, app/delivery.html | receiving.record |
| `/app/scan` | scanning | app/scan.html | inventory.view |
| `/app/waste` | waste | app/waste.html | waste.record |
| `/app/waste/log` | waste | app/waste_log.html | reports.operational |
| `/app/production` | production | app/production.html | production.record |
| `/app/products`, `/app/products/{id}` | products | app/products.html, app/product.html | recipe.view |
| `/app/products/new` | products | app/product_form.html | product.edit |
| `/app/recipes/{kind}/{owner_id}` | recipes | app/recipe.html | recipe.view |
| `/app/recipes/{kind}/{owner_id}/edit`, `/apply` | recipes | app/recipe_edit.html, app/recipe_apply.html | recipe.edit |
| `/app/sales/daily` | daily_sales | app/sales_daily.html | sales.record |
| `/app/sales/import`, `/app/sales/import/{id}` | sales_import | app/sales_import.html, app/sales_import_review.html | sales.import |
| `/app/usage` | usage | app/usage.html | sales.record |
| `/app/exceptions` | exceptions | app/exceptions.html | exception.view |
| `/app/reorder` | health | app/reorder.html | reorder.view |
| `/app/suppliers`, `/app/suppliers/{id}` | suppliers | app/suppliers.html, app/supplier.html | reorder.view |
| `/app/reports` | reports | app/reports.html | reports.operational |
| `/app/report` | dashboard | app/report.html | reports.financial |
| `/app/valuation` | valuation | app/valuation.html | reports.financial |
| `/app/health` | health | app/health.html | reports.operational |
| `/app/promotions` | promotions | app/promotions.html | reports.financial |
| `/app/settings` | settings | app/settings.html | (session) |
| `/app/settings/business` | business_settings | app/business_settings.html | settings.manage |
| `/app/settings/alerts` | business_settings | app/alert_settings.html | alerts.configure |
| `/app/settings/mfa` | mfa | app/mfa.html | (session) |
| `/app/settings/deletion` | deletion | app/deletion.html | account.delete |
| `/app/locations`, `/new`, `/{id}` | locations | app/locations.html, app/location_form.html | location.manage |
| `/app/locations/{id}/sales-source` | sales_modes | app/sales_source.html | subscription.manage |
| `/app/team` | team | app/team.html | team.manage |
| `/app/connection`, `/app/connection/history` | connections | app/connection.html, app/sync_history.html | pos.manage |
| `/app/mappings`, `/app/mappings/products/{id}/reprocess` | mappings | app/mappings.html, app/mapping_reprocess.html | mapping.manage |
| `/app/exports` | exports | app/exports.html | data.export |
| `/app/audit` | audit | app/audit.html | audit.view |
| `/app/subscription` | billing | app/subscription.html | subscription.view |
| `/billing/success` | billing | app/billing_success.html | subscription.manage |
| `/founder`, `/founder/health`, `/founder/tenants/{id}`, `/founder/verify` | founder | founder/*.html | founder only |

Non-page GET routes: `/app/scan/lookup`, `/app/scan/codes/{id}` (JSON), `/app/reorder.csv`,
`/app/reports.csv`, `/app/items/import/template.csv`, `/app/exports/{id}/download`,
`/app/receiving/{id}/image`, `/app/items/new` (redirect), `/connect/square*` (OAuth redirects),
`/healthz`, `/readyz`.
