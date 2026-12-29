# Vontry — project instructions for Claude Code

Vontry is a multi-tenant inventory and operations SaaS for independent food-service
businesses, built on this Python/FastAPI codebase (formerly StockPulse). The product was named
InventoryOS until 2026-11-26 (C-55): the repository, stored codes (`inventoryos_pos`), internal
`stockpulse` identifiers and historical records keep the old names. These instructions govern
implementation sessions; the detail lives in `docs/`.

## Read before working
1. `docs/roadmap/README.md` — governance and handoff.
2. The task's entry in `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md` (status index at the top).
3. For any domain change: its module in `docs/product/PRODUCT_SPECIFICATION.md`, workflows in
   `BUSINESS_WORKFLOWS.md`, rules DR-01..36 in `DOMAIN_MODEL.md`, criteria in
   `PRODUCT_ACCEPTANCE_CRITERIA.md`. `docs/product/PRODUCT_DECISIONS.md` wins any conflict.
4. For any technical choice: `docs/adr/README.md` (index of architecture decision records
   ADR-0001..0023, one per approved implementation decision ID-01..ID-23).

## How to work
- One task at a time, only if its dependencies are Completed. Small, reviewable commits.
- `main` is protected (ruleset "Protect main": required CI checks, no force push, no deletion,
  no bypass; a branch need not be up to date, C-97). Never push to `main` directly: push a branch, open a pull request,
  and merge only when every check is green and the owner approves. The repository is public.
- Read the requirement before coding; no unrelated refactoring; preserve working behaviour.
- Add or update tests with every change; run the full suite; CI must be green on SQLite and Postgres.
- Record completion: task status in the index + an entry in `docs/EXECUTION-LOG.md`.
- Update any affected doc in the same change. Technical decisions → a new ADR in `docs/adr/` from
  `0000-template.md`, added to its index (the docs checker enforces the index and one ADR per ID).
- Never change product scope silently: stop, record the finding, propose a decision.
- Contract notices (C-84, `docs/RUNBOOKS.md` §7): when a change touches a plan's price, the Terms or
  Privacy text, `SUBPROCESSORS` or a feature a plan relies on, or the owner mentions a security
  incident, a privacy request, a charge query, a breach notice, a complaint or a legal demand, tell
  the owner in that turn which notice to send, to whom and by when, or the deadline to answer
  (before the pages are published, say that none is owed yet). The owner relies on this reminder.

## Architecture rules (do not break)
- Only the ledger posting service writes stock movements and balances (DR-01..07):
  `post_transaction()` / `reverse_transaction()` in `app/ledger/posting.py` (ADR-0040); nothing
  else names the ledger models (a test enforces it). A nightly job (`app/ledger/verify.py`,
  ADR-0045) checks balance = Σ movements = Σ daily totals (ADR-0100) and
  raises `balance_drift`; it never corrects either figure. A manual movement (an adjustment, waste) posts with
  `refuse_below_zero=True`: below zero only with `adjustment.override_negative` and a reason
  (DR-08). Adjustments go through `app/adjustments.py` (ADR-0046); history is read through
  `app/ledger/history.py`. A count session (`app/counts.py`, ADR-0047) compares each line
  with `balance_at()` its own `counted_at` and posts through `post_count_lines()` under the
  lock. Screens read the balance itself (`ItemLocation.qty_base`, DM-16, ADR-0099): a count
  posts through `post_count()`, a new item's quantity through `post_opening()`, a receipt as a
  `receipt`; nothing assigns a quantity outside the posting service (a test enforces it).
  Square's counts never change stock (C-34).
  `inventory_counts` and `inventory_events` are frozen history (DM-7): nothing creates them.
- A movement names its batch, and a batch holds the sum of its movements (DR-15, ADR-0056):
  `batch_remaining()`; nothing stores a remaining quantity, and a batch is never deleted. A
  decrease posted without a batch is split by the posting service across the item's batches
  in its `batch_order` (FEFO or FIFO), marked inferred; what no batch holds leaves undated. A
  dated receipt receives into its own batch; stock on the shelf is dated, or a wrong date
  removed, through `app/batches.py` (`date_stock()`, `undate_batch()`), as a net-zero
  `batch_assignment`. Tests date stock through `tests/batch_helpers.py`, never a bare
  `StockBatch`.
  A batch is counted on its own through `count_batch()` (an explicit `count_variance` on it);
  stock of a batch-tracked item that no batch holds raises `batch_shortfall` (DR-13,
  ADR-0057).
- Waste is recorded only by `app/waste.py` (ADR-0058): an event (reason name kept as it was)
  posts `waste` movements keyed `waste:<id>`, a product through its recipe in effect
  (`resolve_variation()`); below zero refused without the override (DR-08). The logger voids
  for 30 minutes, afterwards `waste.void` with a reason. The log and report read the ledger
  only (`logged()`, `found_short()`, DR-33): never sum events or lines. Expired lots are
  disposed through `dispose_batch()`; opt-in `dispose_expired()` writes off expired prepared
  batches in the evaluation job, never while a location's sales are pending (ADR-0059).
- Production runs are recorded only by `app/production.py` (ADR-0060): one `production`
  transaction keyed `production_order:<id>` takes the item's recipe inputs (batches inferred
  by the ledger) and puts the actual yield into a new dated batch; output cost = inputs ÷
  actual yield (unknown if an input has no cost), set as the item's cost; short inputs go
  below zero with `negative_balance` (PD-15).
- Suppliers and supplier items are written only by `app/suppliers.py` (ADR-0061): deactivated,
  never deleted; packs convert through the item's units; `record_price()` raises
  `price_variance` at 10 % or more.
- Deliveries are received through `app/receivings.py` (ADR-0062): a draft receiving posts
  exactly once (conditional status change, `AlreadyPosted`), each accepted line its own
  `receipt` keyed `receiving_line:<id>`; discrepancies open `receiving_discrepancy`; a posted
  line is corrected by reversal and a new line, never edited. An invoice photo is a draft to
  verify (C-71, ADR-0101): its pages after the first are `document_pages` (read every page:
  `page_keys()`), a line may make its item through `create_item()` (`item.edit`), and invoiced,
  arrived and kept are checked before anything is written, discrepancies by `record_invoice()`.
  A counted item is received in single pieces unless its own case is a group the notation
  prints (`case_readings()`, C-73).
- An item's current cost changes only through `app/costs.py` (ADR-0048): `set_cost()` appends
  to `item_cost_history` (append-only) and mirrors `item_locations.cost_per_base_cents`; a hand
  change is `override_cost()` (audited). A test fails on any other assignment. Past figures
  read the movement's snapshot, never today's cost (AC-ANL-01); stock value comes from
  `value_stock()` (Σ max(held, 0) × cost, its basis stated, items without a cost listed).
- The dashboard (`/app`, ADR-0049) reads only exceptions and the ledger: needs attention is
  `needs_attention()` (open exceptions, severity then money at stake, each linking to its
  record); money over a period is `period_money()` in each location's business days. Its
  data goes through `without_costs()` for a role without `inventory.view_costs`.
- Every query goes through the scoped data-access layer (tenant + location) (C-33, ADR-0026):
  routes take `org: OrgContext = Depends(require_org)`, services take `org`, queries use
  `select_scoped`/`get_scoped`/`update_scoped`; a lookup across organizations is a named function
  in `app/access/system.py`. A test fails on raw queries in `app/web` and `app/orchestration`.
  A new route that takes an identifier needs a case in `tests/test_isolation.py` (a test fails
  until it has one); an optional `?location=` goes through `location_filter`.
- On a shared floor device (an Employee account) the member picked on `/app/floor` is the
  request's actor (`floor_person()` in `require_org()`, ADR-0073); the account keeps its own
  permissions. Never let another role pick, or pick someone without an active membership.
- A person reaches a business only through an active membership (ADR-0028): the request's
  business is the session's membership; users have no business column (DM-16). Users are
  global; a business reaches its people through `members(db, org)`.
- Team changes go through `app/team.py` (rules in `app/transform/team.py`, ADR-0033): a
  business always keeps one active Owner (DR-27), only `owner.manage` touches an Owner, and
  removing a member revokes the membership and its sessions.
- Anything that needs a person is an exception (`app/exceptions.py`, ADR-0043), the only writer
  of `exceptions`: `record_exception()` for a problem seen as an event (it adds to the open
  one), `apply_findings()` for an evaluation (opens, refreshes, auto-resolves its own types).
  People close one only by fixing its cause or dismissing it with a reason; financial types
  and every amount stay hidden from a role without `inventory.view_costs`. `alerts` is frozen
  history (DM-8): nothing creates an `Alert` (a test enforces both).
- A change to settings, locations, the team, a connection, the plan, a mapping, a product or a
  recipe
  calls `record_audit()` (`app/audit.py`, ADR-0035) in the same change. Audit events are
  append-only: nothing else names `AuditEvent` (a test enforces it).
- Every product route takes `org: OrgContext = Depends(require_permission("key"))` with a key
  from `app/access/permissions.py` (ADR-0029; a test fails for a route without one). Money in a
  page sits behind `can(request, "inventory.view_costs")`; JSON for a role without it goes
  through `without_costs`.
- Sessions are rows (ADR-0030): the cookie holds only a token. Every POST form carries
  `{{ csrf_field(request) }}` and JavaScript posts send `X-CSRF-Token` (a test checks the
  templates); logout is a POST. Tests post like a browser through `tests/browser.py`.
- A person with two-step sign-in is signed in only after a code (`/login/code`, `app/mfa.py`,
  ADR-0034): no other path may call `login_user` for them on a password alone. Secrets kept at
  rest are encrypted through `app/crypto.py` (`ENCRYPTION_KEY`).
- An action that costs AI or connects outside (POS, invoice and photo reading, invitations)
  also takes `Depends(require_verified)` (ADR-0031). Emailed links open a page whose button posts.
- A form that guesses at a secret or sends email on request is throttled through
  `app/throttle.py` (`locked_for`, `hit`, `clear`; ADR-0032); a refusal reveals nothing more
  than a success would.
- Provider-specific (Square) code only in `app/providers/`; core works with no POS (DR-29).
  Only the POS seams import it (`app/orchestration/sync.py`, `app/web/webhooks.py`);
  `tests/test_standalone.py` runs every R1 workflow with no POS and enforces both (ADR-0074). New POS work goes through the adapter
  contract (`app/providers/base.py`, `adapter_for(code)`, ADR-0075) and its normalized types.
- POS connections are written only by `app/connections.py` (ADR-0076): one active connection
  per merchant across businesses, tokens through `credentials()` (refreshed, encrypted), a
  provider's 401 or revocation webhook → `mark_revoked()` (critical `sync_failure`, Owners
  emailed); `disconnect()` revokes at the provider, keeps history and emails the Owners. Both
  set `ended_at`; `connect()` clears it.
- What a POS reports is written only by `app/pos_catalog.py` (ADR-0077): external locations,
  products (per variation) and modifiers, unique per (connection, external id), never deleted
  while connected (unlisted → inactive). The sync never creates a location: a POS location is tracked by one of
  the business's locations (`provider_location_id`) through `track_location()`. The catalog is
  read only through the adapter by `refresh_catalog()`: a catalog event or the hourly
  `queue_catalog_refresh` queues it as a job, and `run_sync` ("Sync now", connecting) forces it.
  The legacy sync is gone (T3.12, ADR-0085): nothing writes `sold_items`, POS daily totals
  (the demo seed apart) or POS-counted stock items, and Square's counts are never read; a test
  enforces it.
- POS mappings are written only by `app/mappings.py` (ADR-0078): one active mapping per
  external product or modifier, a change supersedes it; new POS sales take their size from it
  (`mapped_variations()`). Past sales change only by a previewed reprocessing job
  (`reprocess_mapping`: `remap_lines()` then `reprocess_sale()`), from the last count of what
  the size uses, at most 30 days back (PD-17).
- POS orders arrive through `app/order_ingestion.py` (ADR-0079), the only writer of
  `external_orders`, their lines and `order_cursors`: the `ingest_orders` job reads changed
  orders from the cursor (less an overlap) through the adapter; a completed order at a tracked
  location is one sale via `record_pos_order()`, a line per uid, so a resend is a revision.
  Business dates from the cursor's `lines_from` are order lines; earlier days keep their daily
  totals.
- Provider webhooks are stored once by event id before anything acts on them, only through
  `app/webhook_events.py` (ADR-0080); the route answers at once: order and catalog events queue
  `ingest_orders` / `refresh_catalog`, which mark their events processed when they succeed.
- What was copied from a POS is deleted 30 days after its connection ended, unless the business
  reconnects (C-82, ADR-0107; `POS_COPIES_KEPT`, which the legal pages read): the daily
  `queue_pos_copy_deletions` queues `delete_pos_copies` → `delete_copies()`, and each owning
  module deletes its own rows (`forget_catalog()`, `forget_orders()`, `webhook_events.forget()`).
  A product or modifier a mapping names keeps only its ids, inactive, until a reconnect's catalog
  read fills it in. Sales, stock, mappings and `provider_location_id` stay. A new table of what a
  POS reports joins `delete_copies()`.
- POS refunds are sales returns (`record_pos_refund()`, ADR-0081): linked to the sale and its
  lines, never restocking (DR-26); a completed order voided at the POS goes through
  `void_sale()`; net sales money is read through `sales_money()`.
- POS reads recover themselves (ADR-0082): an hourly two-hour re-read, and `reconcile_orders`
  comparing the POS's completed orders and lines per closed business day with ours
  (`pos_reconciliation_mismatch`, recovered and cleared by the next match). A failed read is a
  failed sync run plus `sync_failure`, never raised inside the job; the next success clears it.
- Whether sales are arriving is `sales_status()` (ADR-0083), per location: Connected shows its
  connection's health (rules in `app/transform/integration_health.py`, stale after 2 h);
  Standalone shows the last day with sales and the missing days. The dashboard reads it.
- A location changes where its sales come from only through `cut_over()` (via
  `app/sales_modes.py`, ADR-0084): from a cutover date the chosen source alone counts, the old
  source's sales from then are voided, earlier days untouched; a chosen start is `fixed_from`.
  A switch never reaches back past the location's last count (`last_count_at()`, C-53).
- Every choice that needs the owner is logged as an OPEN `PD-nn` in PRODUCT_DECISIONS §3 and
  cited under "Decisions for the owner" in the task's execution-log entry.
- Pure business rules in `app/transform/` (no ORM, no I/O).
- Items are defined once per business (`inventory_items`) with per-location settings
  (`item_locations`) (C-38, ADR-0036, ADR-0037). Stock is held on the setting (DM-16,
  ADR-0099; `stock_items` is gone): its item's name, category, dimension, unit and expiry read
  and write through it to the item, and its quantity is the ledger's balance. A setting made
  with item fields finds or makes its item at flush (`app/catalog.py`); queries on item fields
  join the item, through `active_stock` and `by_item_name`.
  Item and category changes go through `app/items.py` (screens at `/app/catalog`, ADR-0038):
  items are deactivated and categories archived or merged, never deleted (DR-24).
- A quantity someone enters in a unit or package goes through the resolver
  (`app/transform/conversions.py` via `entered_base` in `app/items.py`, ADR-0039): across
  weight, volume and count only an item's own conversion converts; never assume a density.
- "Today" at a location is `business_date(now, location.timezone, location.business_day_cutoff_hour)`
  (`app/transform/business_days.py`, ADR-0027), never UTC's date.
- Schema (ADR-0025): instants are `UTCDateTime` (aware UTC; naive values refused); every foreign
  key is `ref()` (RESTRICT) or `owned_by()` (CASCADE, parts of a parent only), or `earlier()`
  for a self-reference in an append-only table (ADR-0040); CHECKs are named.
- Plans and entitlements are data (`app/plans.py`, ADR-0089): a business's plan names its
  provider price and an entitlement set (modes, max locations, capability flags, limits);
  every check goes through `allows()`, `location_allowance()` or `usage_limit()` in
  `app/entitlements.py`. The core is never gated by plan (C-41, E-05); nothing reads the
  legacy `tenants.plan` column. The subscription follows the business (`app/billing.py`,
  ADR-0090): a confirmed cutover or a location change queues `sync_subscription`, which
  moves the plan (narrowest that fits, at a cutover) and the per-location quantity, at
  Stripe once subscribed. Plans' prices are set with `app.cli plans`, never typed in.
  A business has one subscription: checkout refuses another while `has_live_subscription()`
  (`app/entitlements.py`) holds. The stored id alone does not say so: a cancelled one keeps it.
- A route that writes depends on `require_writable` (a read-only business is refused,
  AC-SAAS-07), or is listed with its reason in `OPEN_WHEN_READ_ONLY` in
  `tests/test_lifecycle.py` (a test fails otherwise). Trial and grace lengths are the
  `TRIAL_DAYS` and `GRACE_DAYS` settings (ADR-0091).
- A full data export is `app/exports.py` (ADR-0092): a job writes one CSV per table in
  `TABLES` plus every invoice file; a new table of business records joins `TABLES`.
  Secret columns never leave; money columns only for someone who sees costs; only the
  asker downloads, for three days, then the file is deleted.
- A business is deleted only by `app/deletion.py` (ADR-0093): an Owner's request or the end
  of retention, after a cancellable window; the job erases every file under its folders
  (`file_prefixes()`: a new kind of file goes under `<tenant>/` or `exports/<tenant>/`) and
  every row with its `tenant_id` through `erase_business()`, and keeps an emptied tombstone row. It is the one sanctioned
  removal of ledger and audit rows.
- The founder console (`/founder`, ADR-0094) answers 404 to anyone but a `FOUNDER_EMAILS`
  account with two-step sign-in and a fresh code on the session. Support access is the only
  way into another business: `app/support.py`, read-only, time-boxed, recorded in its history
  as `actor_kind="support"`; `require_org()` resolves it before any membership.
- Business-integrity figures are `integrity()` (ADR-0095), thresholds in
  `app/transform/integrity.py`; founders are emailed hourly by `app/founder_alerts.py`;
  the scheduler writes a heartbeat that `/readyz` reports without failing readiness.
- No prices in domain code (DR-36); no per-customer or per-segment code (C-30).
- Instants in pages and emails go through the `local` filter (C-57): the business's zone
  (`app/zones.py`, set per request in `require_org()`; emails pass `tz`); never print UTC.
- Secrets at rest use the `ENCRYPTION_KEY` ring (`app/crypto.py`, C-75, ADR-0102): a new kind
  of encrypted secret joins `rotate_stored_secrets()`. A request larger than any upload is refused
  before it is read (`app/web/body_limit.py`); an upload route reads files with `upload_bytes()`
  and calls `upload_wait()` first (C-76, ADR-0103). A person's own account is erased only by
  `forget_person()` (`app/forget.py`, C-78, ADR-0104): an inactive account is an erased one, named
  "A former member" (`member_names()`); a new place that stores a person's address joins it.
- Frontend (ADR-0106, Track F):
  - Each page extends its area's layout in `templates/layouts/`. The chrome lives in
    `partials/`, and repeated markup in the `components/` macros, which carry no access logic:
    the page makes the permission checks.
  - Style lives in `app/web/static/css/`, each rule in its cascade layer. No template outside
    `email/` writes a `style=""`, a `<style>` block or a literal colour; colours and font stacks
    are written only in `tokens/brand.css`. Tests hold all of this at zero.
  - Spacing, widths and type sizes come from the token scales, through `l-` primitives and `u-`
    utilities. Every such class needs a rule (a test checks).
  - A script writes its own markup and never calls a macro.
  - The six public pages share one header, footer and margin (`surfaces/public.css`). They claim only
    what the product does (C-34, C-125; `tests/test_public_pages.py`), and read the trial's length from
    the settings. A legal page is laid out by `components/legal_page.html`, whose contents list is made from
    the text's own h2 ids, so a new heading needs an id.
  - A page a setup step leads to passes `setup_return` (`setup_progress()`, `app/onboarding.py`), and the
    layout ends it with the next step (RD-2, C-126). A refused form keeps what was typed, but never a
    password. A quantity to count is `forms.quantity_field`, a password `forms.password_field`.
  - Only the landing page moves (C-124, ADR-0114): timing in `surfaces/landing-motion.css`, all of it
    inside `prefers-reduced-motion: no-preference`; `js/landing-motion.js` only starts a part. Motion
    says how a part arrives, never where it ends, and never counts up a price.
  - The application's links are data (`app/web/navigation.py`, RD-1): the header, the phone bar and
    More read it, and a page with no link of its own is listed under the link it marks (a test
    fails for a page that marks nothing).
  - A page not yet redesigned keeps its old spacing inside `.legacy` (`surfaces/legacy.css`);
    `NOT_REDESIGNED` in `tests/test_style_rules.py` lists them and only shrinks (RD-7 deletes both).
  - A person's page load that is refused, missing or failed gets a page (`app/web/errors.py`,
    C-122), a script JSON, with the same status. Refuse a role with `NotInRole`; an error page
    reads only what the request already holds, never the database.
- Personal data that need not leave does not (ADR-0111). A page loads nothing from another host:
  a typeface is a file in `app/web/static/fonts/` with its licence, declared in `tokens/fonts.css`.
  Error reports carry no local variables, and every string passes `redact()`. A photo is stored or
  sent only through `without_metadata()` (`app/extract/metadata.py`). A name in a POS order comes
  from the catalog copy, never from what was typed at the till.
- Every response carries CSP and the other security headers (`app/web/headers.py`). Inline
  `<script>` tags need `nonce="{{ request.state.csp_nonce }}"`; no inline event handlers or
  `javascript:` URLs (a test enforces both). Templates see only `PublicSettings`, never secrets.
- Stylesheets are files in `app/web/static/css/` (FE-2, ADR-0106), linked through
  `asset_url()`, whose URL changes with the file's content (BE-1); templates hold no `<style>`
  block (`tests/test_style_rules.py`). A page's own sheet goes in `pages/`, via `{% block head %}`.
  Literal colours and font families only in `tokens/brand.css` (`tokens/fonts.css` says where a
  family's files are); every other sheet uses the roles
  in `tokens/semantic.css` (FE-3), and every token it uses must be defined (a test enforces both).
  A page extends the layout of its area in `templates/layouts/` (app, auth, marketing, founder),
  or `standalone.html` for an error with no session, whose chrome lives in `templates/partials/`; every rule sits in its cascade layer (FE-4; tests
  enforce both).
- Routes are plain `def` (FastAPI runs them in its threadpool); a route that needs the raw
  body or a dynamic form takes it from `app/web/inputs.py`. `async def` routes would run the
  synchronous database and API calls on the event loop and stall the worker (C8; a test enforces it).
  A request is let in only while its worker has a database connection for it
  (`app/web/admission.py`, ADR-0105; 503 after 10 s): request code uses the one session
  `get_db` gives it, never a second one beside it.
- Work that should not hold up a request, or that runs per business on a clock, is a job
  (`app/jobs.py`, ADR-0044): `enqueue(db, org, kind, payload, dedupe_key=...)`, drained by the
  scheduler process. Jobs run at least once, so a handler must be safe to repeat. A new kind
  goes in `app/transform/jobs.py` (its CHECK by migration) with a handler in `app/jobs.py`.
  Tests run the queue with `drain()`.
- Logs are JSON with `request_id`, `tenant_id`, `user_id` (`app/observability.py`). Never log
  bodies, cookies, query strings, tokens, passwords or email addresses (log ids instead); emails
  are masked as a last resort. A new scheduled job is registered through `scheduler._job`, and a
  per-tenant loop wraps each tenant in `log_context(tenant_id=...)`.
- An upload's type comes from its bytes (`detect_media_type`), never its name or Content-Type;
  uploads are served with an allow-listed type, `nosniff` and `Content-Disposition`.
- What a business sells is its own catalog (C-36, ADR-0050): `products`, `product_variations`
  (sizes, informational price) and `modifiers` (none, scale, add), changed only through
  `app/products.py` and never deleted. A POS catalog is mapped onto it (T3.03, T3.04); the
  Square sync writes the external catalog only. A price is money: behind
  `inventory.view_costs`.
- Recipes are versioned (ADR-0051): `recipes`, `recipe_versions`, `recipe_lines`, written only
  by `app/recipes.py` (`save_recipe()`). Versions and lines are append-only: an edit is the
  next version, effective now or later, never earlier, and anything that happened reads the
  version in effect at its own time (`effective_version()`, DR-16). A product size's version
  may start up to 30 days back (C-51, ADR-0087); past sales take it only through the previewed
  `app/recipe_reprocess.py` job. Lines convert through `entered_base` (DR-11); prepared items
  never form a circle (DR-17).
- Recipe costs come from `app/costing.py` (ADR-0052): computed when asked, at one location,
  from the version in effect and today's cost basis; a missing cost is listed, never zero,
  and a margin is "estimated at today's costs". Cost panels sit behind
  `inventory.view_costs`.
- What a sale used comes from one resolver (ADR-0054): `resolve()` in
  `app/transform/consumption.py`, loaded by `app/consumption.py` with every recipe version in
  effect at the sale's moment (`sale_moment()`). Scale modifiers leave packaging alone, add
  modifiers add their own recipe per item, and the product's production mode decides between a
  prepared item and what it is made of, never both (DR-18). What it cannot resolve is a gap,
  never a dropped sale.
- It leaves stock through `consume_sale()` (ADR-0055), a job `record_sale()` queues: one `sale`
  transaction keyed `sale:<id>:r<rev>` at the sale's location and moment; only a sale's
  latest revision, completed and counted, holds stock, and a correction reverses the one
  before. Gaps raise `unmapped_product`, uncosted use `missing_cost`. `reprocess_sale()`
  reverses and posts again (`:p<n>`). Sales recorded with `consume=False` (history) and lines
  from before T2.05 are never consumed.
- Daily sales by hand go through `app/daily_sales.py` (`save_day()`, ADR-0063): one manual
  transaction `day:<date>` per location and day, a changed day needs a reason (carried to the
  reversal), a POS day is refused; `sales_missing` for open hand-entry days with no sales.
  A member's permissions are `member_permissions()` (PD-37 adds `sales.record` for Employees).
  A day without sales is accounted for only through `app/location_days.py` (ADR-0086, C-54):
  saving nothing sold confirms `no_sales`; `close_day()` (with a reason) and `reopen_day()`
  never touch sales or the ledger. Coverage is covered ÷ expected days (`day_status()`).
- Reports read the ledger over each location's business days (ADR-0067): `app/reports.py`
  builds the windows, `app/transform/analytics.py` works out the figures per movement at its
  snapshot cost; never sum events, lines or today's costs for a past figure. A period's figures
  come from the daily movement totals (`movement_days`, ADR-0100, C-67), kept only by
  `app/ledger/daily.py` inside `post_transaction()` and checked nightly; a page reads them once
  (`period_ledger()`, passed as `ledger=`). Count-based usage reads movements only on count days
  (`around_counts()`), an opening balance is the projection less what moved since
  (`balances_before_days()`); never read a whole period's movements for a figure. Every report table
  exports through `/app/reports.csv` (ADR-0068) from the same report objects as its page.
  Where sales came from and Standalone coverage ("N of M open days", AC-SAL-08) are
  `sales_coverage_report()`; a figure from sales names its origins.
- Items come in from a file or the quick-add grid through `app/item_import.py` (ADR-0071), each
  row tried through `create_item()`; the onboarding checklist (`app/onboarding.py`) is computed
  from the business's records; only step 0's answer, skipped steps and the opening count's time
  are stored (`onboarding`, ADR-0072). The opening count opens never-moved items with
  `post_opening()` and counts the rest with `post_count()`.
- Business settings are written only by `app/business_settings.py` (ADR-0070), audited as
  `settings.*`, and read where they act (review thresholds, alert email hour, default production
  mode, units). A modifier's scale factor is dated (`modifier_scales`, append-only): a sale reads
  `scale_at()` at its own moment, never the modifier row's current factor.
- Velocity and reorder read ledger usage (ADR-0066): `consumption()` in
  `app/orchestration/views.py` sums sale, production and manual consumption per business day;
  `app/reorder.py` (`plan()`, rules in `app/transform/reorder.py`) falls back to use between two
  counts when sales are incomplete, says which, and never orders. `recipe_components` is gone.
- Ingredients used without a sale are recorded only by `app/usage.py` (ADR-0065): one `usage`
  transaction of `manual_consumption` keyed `usage:<form token>`, a reason required, below zero
  refused without the override (DR-08); `consumption()` keeps sales use and manual usage apart.
- Sales files are imported through `app/sales_import.py` (ADR-0064): CSV read by
  `app/transform/imports.py`, kept tenant-scoped, columns saved per header
  (`import_mappings`), names learned (`import_names`); one `file_import` transaction
  `import:<date>` per day, days another source owns skipped (DR-31).
- Every sale is a sales transaction (DR-30, ADR-0053), recorded only by `app/sales.py`
  (`record_sale()`), with its origin from its source (DR-34); everything that reads sales
  goes through `daily_sales()`. A location has one source of record per business date: a
  sale from another source is kept, never counted, and raises `sales_source_overlap`
  (DR-31). `sales_daily` was dropped at T2.05 (DM-7 contract).
- JuJu (`C:\Users\oscar\.vscode\JuJu`) and the snack-box project are separate repositories: never
  modify them from here.

## Commands
- Dependencies: `uv sync` installs exactly `uv.lock` into `.venv`. Change dependencies only in
  `pyproject.toml` and re-run `uv lock`; commit both. The project is never packaged (`[tool.uv]
  package = false`).
- Tests: `uv run pytest -q` from the repository root (or `.venv/Scripts/python.exe -m pytest -q`). The suite is hermetic: under
  `APP_ENV=test` settings ignore `.env`, and `tests/conftest.py` clears inherited settings variables.
- Faster: `uv run pytest -q -n auto --dist loadgroup` runs the suite on every core (pytest-xdist,
  ADR-0108). Tests are handed out one by one, so none may rely on another's order or state; a
  module whose fixture is expensive takes `pytest.mark.xdist_group`, and anything tests share (a
  port, a file outside their temporary folder) must be made per worker.
- Postgres run: set `TEST_DATABASE_URL` to an empty Postgres 16 database. Under `-n`, each worker
  creates and uses its own database beside it (`<name>_gw0`, …); use at most `-n 4` on a default
  server, as 16 workers exhaust its lock table.
- Accessibility in a browser (ADR-0098): `uv run playwright install chromium` once, then
  `uv run pytest -m browser tests/test_browser_accessibility.py`; the default run deselects it.
  The landing page's motion runs the same way: `tests/test_browser_motion.py`; so do all the public
  pages: `tests/test_browser_public_pages.py`, and the first-run screens: `tests/test_browser_first_run.py`.
  It reads each page as an Owner and an Employee, at 1280 and 375 px, and fails one wider than
  the screen. The scanner's camera flow runs the same way: `tests/test_browser_scanner.py` (fake camera).
- UI parity (FE-1, ADR-0106): `UI_PARITY_LABEL=<label> uv run pytest -m parity tests/test_ui_parity.py
  -k capture` saves every page's HTML and screenshots under `var/parity/<label>/`; capture the
  base commit, then the change, then `UI_PARITY_BASE=<a> UI_PARITY_HEAD=<b> uv run pytest -m parity
  tests/test_ui_parity.py -k compare` writes `var/parity/<a>-vs-<b>/report.md`. Never in CI.
- Lint and format: `uv run ruff check .` and `uv run ruff format .` (line length 100, bandit
  security rules on). Types: `uv run mypy`, strict for `app/transform/`, `app/access/` and
  the coming `app/ledger/`, gradual elsewhere. Settings in `pyproject.toml`. Keep formatting-only changes in their own
  commit and list it in `.git-blame-ignore-revs`.
- CI: `.github/workflows/ci.yml` runs the docs checker and the suite on SQLite, and the suite on
  PostgreSQL 16 (no skips allowed), plus lint and types (ruff, mypy), a dependency audit
  (pip-audit on the lock), axe in Chromium on every page (`-m browser`) and a Docker build whose
  installed versions must match `uv.lock`, on
  every push to `main` and every PR. A change made only of documentation (under `docs/` or
  Markdown at the root, no Python) runs the docs checker and the criteria trace and skips the
  other checks, which count as passed (C-97, ADR-0108); the suites run in parallel, SQLite on every core and Postgres on four.
  Dependabot proposes dependency, action and image updates weekly.
- Audit probes in `docs/audit/probes/` assert known defects; never add them to CI.
- Launch gate (T4.17): `python scripts/trace_criteria.py` traces every R1 acceptance criterion to
  a test or a recorded manual check (`--all` lists each one's evidence; `--tests`, run by
  `tests/test_criteria_trace.py`, fails when an automated criterion has no test naming it: name
  the criterion in the test, `test_ac_xxx_nn_...` or a comment). The founder's procedures are in
  `docs/RUNBOOKS.md`.
- Customer demo: `uv run python scripts/demo.py` builds Rosewood Coffee (Complete, Main Street on
  Square) and Juniper Café (Standalone) (`app/demo_business.py`) into `var/demo.db` through the
  real services, with a simulated Square (`app/providers/simulated.py`, ADR-0096) registered in
  the real one's place, and serves them with email, Stripe and Sentry off (`docs/DEMO.md`). A
  test builds three weeks of it.

- Load test (T4.14, ADR-0097): `uv run python -m load.seed` builds A-03-size businesses into
  `DATABASE_URL` through the services (never production; email and Stripe off), and
  `uv run python -m load.run --base-url ...` drives the screens and scores PERF-01..07 against
  PD-65's profile (`docs/LOAD_TEST.md`). `tests/test_load.py` keeps the scripts working.

## Documentation contract
- The master roadmap, task breakdown and data migration roadmap must agree. Before committing any
  change under `docs/`, run `python scripts/check_docs.py` (also in the suite as
  `tests/test_docs_contract.py`). It proves references and ordering, not that code is correct.

## Requires the owner's explicit approval
Anything marked OPEN or proposed; new dependencies; destructive migrations; pricing or plan
changes; security configuration; production deploys; stage-gate sign-off; changing owner
decisions (C-entries). **Never build native POS functionality.**
