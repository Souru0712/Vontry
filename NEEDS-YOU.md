# Needs you

Everything left in the build that I cannot do, in the order that unblocks the most. Phase A is
finished — all of it, verified — so everything below is Phase B onwards.

Last updated: 2026-09-20, after the landing-page comps and the app redesign.

---

## Where the build stands

| Phase | State |
|---|---|
| **A — zero-account engineering** | ✅ done, 535 tests on SQLite, whole suite also run on Postgres |
| **B — external integrations** | ⏳ blocked on accounts and credentials: everything in this file |
| **C — deployment** | ◐ built and proven on a local Postgres + Docker replica; needs a host |
| **D — the real-customer simulation** | ⏳ needs B and C; the script is at the bottom of this file |

Phase A, item by item, as you listed it:

1. Invoice receiving → Square adjustment — **superseded 2026-11-05 (C-34, T0.08): write-back is
   off until R1.1.** Vontry writes nothing to Square; receiving and counts change Vontry
   only, and the push functions refuse to run while `SQUARE_WRITE_BACK` is off. In R1.1 they come
   back through the outbox, still sending a delivery as an adjustment and only an observation as a
   count. Until T1.18, Square's next sync still replaces the count of an item Square tracks.
2. PostgreSQL compatibility — ✅ driver installed, every migration runs, enum drops, FK-safe
   deletes; the whole suite passes on Postgres.
3. Scheduler isolation — ✅ never embedded when deployed, plus a Postgres advisory leader lock;
   two schedulers were started and only one ran jobs, and the standby took over in ~5s.
4. Persistent invoice-photo storage — ✅ photos live behind a storage key on a volume or in S3;
   survived a container restart and a full `compose down` + `up`.
5. Entitlement data model + trial lifecycle — ✅ one checker, enforced on 16 writing routes.
6. Stripe webhook lifecycle — ✅ created, updated, deleted, paused, resumed, payment failed and
   succeeded, all idempotent and safe against out-of-order delivery.
7. Plain-text email templates — ✅ every email renders its own `.txt`; the filler body is gone.

---

## 0. The customer demo

`uv run python scripts/demo.py`, then http://localhost:8000/login: `maya@rosewood.example`
(Complete, on Square) or `lena@juniper.example` (Standalone), password `rosewood-demo`. The demo
register at http://localhost:8001 rings up Square sales live. Walk-through: `docs/DEMO.md`.

## 1. Square sandbox → production (your Phase B, item 8)

**Start here. It unblocks the largest part of the product.**

Where: https://developer.squareup.com/apps → your application → **Sandbox** credentials.

Put these in `.env` yourself. Don't paste secrets into chat — I read `.env` from disk, and it is
git-ignored.

```env
SQUARE_ENV=sandbox
SQUARE_APP_ID=sandbox-sq0idb-...
SQUARE_APP_SECRET=sandbox-sq0csb-...
SQUARE_WEBHOOK_SIGNATURE_KEY=...
```

In the Square dashboard, for the **sandbox** application:

- [ ] OAuth redirect URL: `{APP_BASE_URL}/connect/square/callback`
- [ ] Webhook notification URL: `{APP_BASE_URL}/webhooks/square`
- [ ] Webhook events: `order.created`, `order.updated`, `order.fulfillment.updated`,
      `catalog.version.updated`, `oauth.authorization.revoked`
- [ ] The webhook **signature key** into `SQUARE_WEBHOOK_SIGNATURE_KEY`
- [ ] A sandbox seller with one location and a few inventory-tracked items

**Then I run:** connect, catalog import, a sandbox sale, the webhook landing, a delivery received,
and the hourly reconciliation putting a missed webhook right.

Production comes after sandbox passes: production app id and secret, `SQUARE_ENV=production`, its
own webhook subscription and signature key, redirect URL on the real domain.

## 2. A public URL for webhooks

Square, Stripe and Resend (bounces) all have to reach the app. Either:

- **ngrok**: `ngrok http 8000`, then set `APP_BASE_URL` to the https URL it prints. It changes each
  restart unless you pay for a reserved domain.
- **Or the staging deploy**, once you pick a host (section 5).

The Square signature check rebuilds what Square signed from `APP_BASE_URL`, so it has to match the
notification URL exactly: https, no trailing slash.

## 3. Email provider and sending domain (your Phase B, item 9)

**Pick a provider.** My recommendation is Postmark for transactional mail — best deliverability of
the cheap options, and bounce webhooks that are simple to consume. Resend is the easiest to set up;
SES is cheapest at volume and the most work.

**Chosen: Resend, sending from `vontry.app` (verified 2026-11-26).**

- [x] Provider account
- [x] Sending domain added there (`vontry.app` itself, the owner's choice over a subdomain)
- [x] **SPF**: a TXT record on the sending domain, contents from the provider
      (typically `v=spf1 include:<provider> ~all`)
- [x] **DKIM**: the CNAME or TXT records they give you, one per selector
- [x] **DMARC**: TXT at `_dmarc.yourdomain.com`, starting at
      `v=DMARC1; p=none; rua=mailto:you@yourdomain.com`, tightened to `p=quarantine` once the
      reports come back clean
- [x] Into `.env`: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`
- [x] From-addresses on that domain: `SMTP_FROM`, and optionally one per kind of email
      (`SMTP_FROM_ACCOUNT`, `SMTP_FROM_ALERTS`, `SMTP_FROM_REPORTS`; blank uses `SMTP_FROM`)
- [x] `SUPPORT_EMAIL`: the Reply-To on every email, an inbox you read. Set to
      `support@vontry.app`, forwarded to your Gmail by a Cloudflare Email Routing rule (a test
      from Resend was forwarded and arrived, 2026-11-27 00:33 UTC).
      Resend's own receiving stays off: its MX would take the root from Cloudflare; a subdomain
      if Vontry ever reads mail itself
- [x] Delivery test (owner: "completed with the 2 test emails", 2026-11-27): the weekly summary
      straight to Gmail (AC-ANL-07) and a test forwarded through `support@vontry.app`. Outlook
      was not tried; worth one send before the first customer on an Outlook address

- [x] **Bounce and complaint webhook** (built, ADR-0088; set up 2026-11-27 on the ngrok URL,
      tested end to end). **At deploy:** move the Resend endpoint to the production URL, as
      for Square. The steps, for reference: in Resend → Webhooks, add an endpoint
      `https://<APP_BASE_URL>/webhooks/resend` for the events `email.bounced` and
      `email.complained`, then paste its signing secret (`whsec_...`) into `.env` as
      `RESEND_WEBHOOK_SECRET` and restart. It needs a public URL (section 2). From then on a hard
      bounce or a spam complaint stops mail to that address without you acting; until then an
      address is suppressed only by hand (`python -m app.cli email --suppress <address>`).
      Clearing one (`--allow <address>`) clears only Vontry's list: remove it in Resend too.

Without `SMTP_HOST`, email is written to the log instead of sent.

## 3b. The founder console (T4.07)

- [ ] On a new server, make your own account's sign-up link first (sign-up opens only from a link since
      T4.19): `python -m app.cli signup-link --email <your address> --plan complete`
- [ ] Turn on two-step sign-in on your own account (Settings → Two-step sign-in)
- [ ] Put that account's email in `.env` as `FOUNDER_EMAILS` (comma-separate more than one) and
      restart. Then `/founder` asks for a fresh code and opens for 30 minutes; entering a
      business as support is read-only, needs a reason, and shows in its history (PD-60)

## 3c. The accessibility pass (T4.13)

The automated audit passes on every page. What it cannot judge is a real person using it:

- [x] Keyboard only, on the demo in a desktop browser (2026-12-02): waste logged, a count run
      and posted, a delivery received and posted, a day's sales corrected, all by Tab, arrows
      and Enter; four fixes made (see the execution log). Worth repeating once on a phone with a
      Bluetooth keyboard if you have one, but not required
- [ ] *After launch (C-91, 2026-12-11: T4.13 completed without it, as work of its own):* the
      same four with the screen reader on (VoiceOver on iPhone, TalkBack on Android): each
      field says what it is, each button what it does, each status in words
      (2026-12-06: the names those readers are given were checked on every Employee page and
      the gaps fixed; what is left is hearing them read aloud and moving through a page).
      FE-2 no longer waits for it (C-91); T4.12's template edits are merged too (C-88), and FE-2
      is done (2026-12-11).
      Step by step, with a results table to fill in: `docs/SCREEN_READER_PASS.md`
- [x] PD-61 approved (C-64): axe runs in Chromium on every page in CI and passes
- [x] The CI job "Accessibility in a browser (axe)" is a required check of the "Protect main"
      ruleset (2026-12-08, at your request; seven required checks)

## 3c-2. The load test on Postgres (T4.14)

The scripts are built and ran once on this computer's SQLite (indicative only; `docs/LOAD_TEST.md`).
The recorded run needs Postgres:

- [x] PD-65 decided as proposed (C-69, 2026-12-02): the request profile that counts as "headroom" (two people per business at the
      peak hour, a screen every 10 seconds, 15 % of a day's orders in that hour)
- [x] The recorded run on Postgres (2026-12-08, the compose replica on this laptop): sale
      consumption and webhooks pass; every screen meets its target on its own; at 500 businesses
      the laptop's server kept up 63 of the 100 pages a second the profile asks (`docs/LOAD_TEST.md`)
- [x] PD-66 decided (C-67): daily movement totals are built; on the full-size business the
      90-day report takes 1.7 s and the dashboard 0.6 s (SQLite, `docs/LOAD_TEST.md`)
- [x] **PD-76** decided (C-79, 2026-12-08): no host until a first customer, or a likely one, is
      lined up; then tell Claude, the production environment is built (T4.09) and this run is
      repeated on it, from another computer, to size it

## 3d. Monitoring outside the app (T4.10)

- [ ] Sentry: an alert rule on new issues, to your phone (the app already reports errors)
- [ ] An uptime monitor (UptimeRobot, Better Stack or the host's own) on `https://<domain>/readyz`
      every minute: alert when it is not 200, and when the JSON's `"scheduler"` is not `"ok"`
- [ ] `FOUNDER_EMAILS` set (section 3b): hourly emails about businesses crossing a threshold

## 3e. Legal pages (T4.12)

The pages exist and are linked (`/terms`, `/privacy`, `/subprocessors`, `/support`); the drafts
describe the product as built. What only you can do:

- [x] The business terms (C-68, 2026-12-02): Synchro Labs LLC, New York law and courts, liability
      capped at 12 months of fees, no refunds, US businesses only, no setup fee
- [ ] A lawyer's review of `/terms` and `/privacy` (both full drafts now). The handoff for the
      lawyer is `LEGAL-HANDOFF.md` at the repository root, kept out of git on purpose (it is for
      your LLC's own details): the company and product facts, the business terms, how data is
      handled, the outside services, 13 questions, and the four pages word for word. Fill in its
      "Owner to supply" table before sending it
- [ ] The sub-processor list: confirm it, with the production host chosen at T4.09
- [ ] Optional: a response time for support, if you want to promise one

## 3f. The launch gate (T4.17)

The gate-by-gate review is in `docs/roadmap/GATE_REVIEWS.md` (G-R1): not passed yet. What is
yours, besides the hosting, monitoring, legal and load-test items above:

- [x] PD-71..75 answered (2026-12-06, "Yes, as proposed" → C-74..C-78); the key ring, the upload
      cap and limits, and `forget-person` are built
- [x] Secret scanning and push protection on for the repository (C-74; turned on 2026-12-08 at
      your request: Settings → Advanced Security → Secret Protection, push protection beside it)
- [ ] Two onboarding sessions with someone other than you, timed: a Square-connected café (≤ 150
      items, top 10 recipes, opening count, under 45 minutes; AC-SAAS-09), and a business without
      a POS through receiving, waste, production and counts (AC-SAAS-10)
- [ ] One of your invoices through the app, start to finish: upload, review every line, apply
      (section 4 below, steps 1–3; AC-RCV-04's manual half)
- [ ] In Stripe test mode, a Standalone business with a subscription switched to Square at a
      cutover date: the plan moves to Complete with proration (AC-SAAS-11's manual half)
- [ ] The verification, password-reset and invitation emails received in real inboxes, one of
      them Outlook (R-06)
- [ ] Close two stale questions in `docs/roadmap/IMPLEMENTATION_DECISIONS.md` §3: Q-4 (new
      locations' business day starts at midnight, as built, or 04:00 as once proposed) and Q-5
      (answered by the rename)
- [ ] When everything in G-R1 is met: sign it off

## 4. Anthropic key, invoices, and packaging photos (your Phase B, item 10)

- [x] `ANTHROPIC_API_KEY` in `.env` (present 2026-12-03)
- [x] Credit on the Anthropic account (added 2026-12-03). Measured: 23¢ to 65¢ an invoice at
      Opus 5.5's rates that day.
- [ ] A monthly spending limit you are comfortable with, set in the Anthropic console
- [x] **3–5 real delivery notes** (2026-12-03: four read, two JFC and two Hadson, 16 pages; the
      results are in the execution log under T4.15). Produce suppliers' invoices later.
- [x] PD-69, the daily cap: kept at 40 readings a day (C-70, 2026-12-03).
- [x] PD-70: the photo draft built to your purpose before launch (C-72, 2026-12-04; T4.18):
      new items from invoice lines, invoiced, arrived and kept, several pages as one invoice.
- [x] PD-68, what one piece is in a case of packs: single pieces, unless the business sets the
      item's own case to a group the invoice prints (C-73, 2026-12-04; built in T4.18).
- [ ] On the 5-page JFC invoice, page 2: which line went back, the unagi sauce or the cream
      soda? The reader left out the unagi sauce.
- [ ] **A dozen real products photographed** for dates, covering: large obvious dates, tiny print,
      curved packaging, low contrast; the wordings `BEST BY`, `EXP`, `USE BY`, `SELL BY`; and the
      formats `10/24/26`, `24 OCT 2026`, and an ambiguous `10/11/26`.
- [ ] A `cases.json` beside the date photos saying what each one actually says:

```json
[
  {"file": "yoghurt.jpg", "expected": "2026-10-24", "note": "tiny print on a curved pot"},
  {"file": "milk.jpg", "expected": "2026-09-22", "prefer": "dmy", "note": "low contrast"},
  {"file": "lot-code-only.jpg", "expected": null, "note": "no date printed at all"}
]
```

**The invoice trial (T4.15)** runs on this machine, because staging waits for hosting (C-56); the
photos stay in `var/uploads/` and go nowhere but Anthropic (the disclosed sub-processor):

1. Start Vontry and its job runner, in two terminals: `uvicorn app.main:app` and
   `python -m app.cli scheduler` (the scheduler is what reads each photo).
2. Sign in to your own business (not the demo) and add the items those suppliers deliver, so the
   reader has something to match against.
3. For each invoice: **Receiving** (`/app/receiving`) → upload the photo → wait for the lines →
   fix every line that is wrong (item, quantity, cost, date) → apply. Fix everything, even small
   things: what you change is what gets measured.

Then I run both harnesses, the second with the model's rates per million tokens on that day:

```bash
python -m app.cli expiry-corpus var/date-photos --prefer mdy --write-failures
python -m app.cli extraction-quality --tenant 1 --input-price <USD> --output-price <USD>
```

The first says how many dates were read correctly with no question asked; the second says how much
of each invoice a person still had to fix, field by field, and what reading one cost. Those numbers
are what "the AI is good enough" means here, and none can be answered without your photographs.
The cost per invoice is what confirms PD-25's cap, today 40 readings a day per business.

## 5. Hosting (your Phase C, items 13–18)

**Deferred until a first customer is lined up (C-56, 2026-11-27), and built last, after the
redesign is merged (C-89, 2026-12-11).** Render, production and staging in one Blueprint, about $75 to $100 a month; what is left is in the T4.09 entry of `docs/EXECUTION-LOG.md` (2026-11-27).

Nothing here blocks local work; all of it blocks a real deploy.

- [ ] **Where it runs.** Anything that runs a container with a persistent Postgres: Fly.io, Render,
      Railway, or a VPS with the compose file as-is. No host-specific code either way.
- [ ] **Managed Postgres.** `DATABASE_URL` accepts the `postgres://` form hosts hand out.
- [ ] **Invoice photo storage.** A persistent volume at `UPLOAD_DIR`, or an S3-compatible bucket:
      `STORAGE_BACKEND=s3`, `S3_BUCKET`, `S3_ENDPOINT_URL`, `S3_REGION`, `S3_ACCESS_KEY_ID`,
      `S3_SECRET_ACCESS_KEY`.
- [ ] **A domain**, so `APP_BASE_URL` is https. Production refuses to start without it.
- [ ] **Sentry DSN** (optional): `SENTRY_DSN`. Errors are only logged without it.

Production secrets, generated per environment and never reused from dev:

```bash
python -c "import secrets;print(secrets.token_hex(32))"                                      # SECRET_KEY
python -c "from cryptography.fernet import Fernet;print(Fernet.generate_key().decode())"     # ENCRYPTION_KEY
```

- [ ] `SECRET_KEY` — session signing. Changing it logs everyone out.
- [ ] `ENCRYPTION_KEY` — encrypts Square tokens at rest. **Changing it orphans every stored token**
      and every merchant has to reconnect. Keep a copy somewhere you will not lose it.
- [ ] `APP_ENV=production`, `APP_BASE_URL=https://yourdomain`

## 6. Stripe (your Phase B, item 11)

The test-mode run is done (T4.04, 2026-11-27): checkout, renewal, failed payment, grace,
read-only, plan switch, cancel and resubscribe all pass, in the portal too, and seven
defects it found are fixed.

- [x] Stripe account, **test mode** first
- [x] Products and prices for Vontry Complete and Vontry Standalone ($99.00 a month each)
- [x] Each price set on its plan (`python -m app.cli plans --code ... --price price_...`)
- [x] `STRIPE_SECRET_KEY` (test key; the live key later)
- [x] Stripe CLI installed
- [x] Customer Portal: switching plans and cancelling (at the period's end) allowed; tested
- [ ] Later: the portal's cancellation survey; a unit label "location" on Complete's price so the
      portal reads "per location"
- [ ] When the live endpoint is created, subscribe it to exactly these events:
      `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated`,
      `customer.subscription.deleted`, `customer.subscription.paused`,
      `customer.subscription.resumed`, `invoice.payment_failed`, `invoice.payment_succeeded`
- [ ] The same run on staging before production (C-52)

To listen locally again (Git Bash):

```bash
stripe listen --forward-to localhost:8000/billing/webhook --events checkout.session.completed,customer.subscription.created,customer.subscription.updated,customer.subscription.deleted,customer.subscription.paused,customer.subscription.resumed,invoice.payment_failed,invoice.payment_succeeded
```

## 7. Two design calls

**a. Photography for the landing page.** The v3 comps are in `var/design/comps/v3`. Two frames are
photography slots, composed in CSS for now so the layout renders and reviews:

- [ ] **The hero** — a back-of-house shelf, shot dark, one carton in focus with its printed date.
- [ ] **The dates frame** — a macro crop of a dot-matrix best-before print on a carton.

Real photographs at the same crop and grade would lift both. Shooting them on a phone against a
dark wall is enough; nothing here needs a studio. Tell me to ship the composed versions instead and
I will — they hold up, they are just not photography.

- [ ] Also decide whether v3 replaces the live landing page, or stays a reference. The live page is
      already on the same design system, so applying v3 is copy and layout work, not a rebuild.

**b. One commit needs splitting, or not.** Commit `22ee0b5` carries my redesign *and* your
uncommitted snack-box work (`app/web/boxes.py`, `app/web/shop.py`, `app/config.py`,
`tests/test_snack_box_private.py` and four others) under a message that only describes the
redesign. Nothing is lost and the suite is green. Say the word and I will split it into two.

## 8. The first customer

- [x] **PD-83** decided (C-89, 2026-12-11): the redesign is merged before the first customer is
      onboarded, and the production environment (T4.09) is built last, after it
- [x] **PD-84** decided (C-90, 2026-12-11): the redesign brief
      (`docs/roadmap/REDESIGN_BRIEF.md`) approved with B-1..B-8 as recommended; purchase orders
      stay R1.1 unless you decide otherwise on their own
- [ ] Name the task IDs for the redesign's seven steps and the business-wide movement log
      (B-6 d), when FE-6 is near (C-81 D-4)
- [ ] One real business to run the $149 setup with, from the six types you listed
- [ ] Their Square account connected, their non-POS stock entered, recipes set

---

## Your decisions, already answered

In the code, in `app/entitlements.py`, as three constants:

- [x] **Trial: 30 days, on Pro.**
- [x] **Expired trial or subscription: read-only.** Everything stays visible and Square keeps
      syncing; receiving, counts and edits stop.
- [x] **Failed payment: 7-day grace**, then the same read-only state.

Change any of them by changing `TRIAL_DAYS`, `TRIAL_PLAN` or `GRACE_DAYS`.

---

## Phase D — the run that decides whether this is a product

Once sections 1, 3, 4 and 6 are in place, this is the one test worth doing. I can drive most of it;
the marked steps are yours because they need a phone, a real inbox, or a card.

| # | Step | Who | Checked by |
|---|---|---|---|
| 1 | New merchant signs up | me | trial starts, Pro, 30 days |
| 2 | Connect Square (sandbox seller) | **you** click approve | `app.cli billing`, connection shown on the dashboard |
| 3 | Existing catalog imports | me | items appear with SKUs and barcodes |
| 4 | Photograph a delivery note | **you** | the photo |
| 5 | AI extracts the lines | me | review screen populated |
| 6 | Correct one item | me | an `extraction_corrections` row with both values |
| 7 | Adjustment reaches Square | me | Square's count rises by what arrived, not to our total |
| 8 | Scan expiration dates | **you** photograph | batch created with its confidence |
| 9 | A Square sale arrives by webhook | me, in the sandbox | local count drops |
| 10 | Intelligence recalculates | me | low-stock and expiry alerts appear |
| 11 | **An alert email actually arrives** | me, you confirm the inbox | the email, not a log line |
| 12 | **The weekly report actually arrives** | me, you confirm | same |
| 13 | Health score updates | me | score and reasons move |
| 14 | Trial expires | me, by moving the date | read-only, sync continues |
| 15 | **Customer pays $29** | **you**, test card | `starter, active` |
| 16 | Starter restrictions apply | me | one location, no CSV, no custom thresholds |
| 17 | **Cancel through Stripe** | **you**, in the portal | `canceled, read_only`, data intact |

Steps 11 and 12 are the ones that have never been proven end to end, because nothing has sent a
real email yet. That is why the email provider is section 3 rather than last.

---

## Known about this machine

- Running the test suite from Windows against the published Postgres port (`localhost:5433`) hangs:
  Docker Desktop's port proxy stalls. Run it inside the network instead:

  ```bash
  docker compose run --rm --no-deps --user root -v "C:/Users/oscar/.vscode/POS-Inventory-Automation:/src" -w /src -e TEST_DATABASE_URL=postgresql+psycopg://stockpulse:stockpulse@db:5432/stockpulse_test web sh -c "pip install -q pytest pytest-asyncio pillow && python -m pytest -q"
  ```

- The local staging replica is at http://localhost:8080 (`docker compose up -d`), with its own
  Postgres and volumes. `docker compose down` keeps the data; `-v` wipes it.
- Docker Desktop once crashed over unreadable socket files in `%LOCALAPPDATA%\Docker\run`. The old
  folder was renamed to `run.stale-20260915172221` and can be deleted.
- The demo database has a test invoice applied to it from a UI check. Delete `stockpulse.db` and
  re-run `python -m app.cli demo` for a clean demo before a sales call.
