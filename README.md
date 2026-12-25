# Vontry

Inventory and operations for independent cafés, juice bars and other small food businesses.

Vontry ties every change in stock to what caused it: a delivery, a sale, a production run, waste
or a count. An owner can see what they have, what they used, what it cost, what they lost and what
to buy next. It works with Square, or with no point of sale at all.

> **Status: not launched.** The first release is built and tested, but nothing is deployed and there
> are no customers yet. Square and Stripe have been run end to end in their sandboxes only. What is
> left: a visual redesign, hosting with backups and monitoring, legal review and a first pilot
> ([gate review](docs/roadmap/GATE_REVIEWS.md),
> [task index](docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md#index)).

## See it

The demo builds two Brooklyn cafés with eight weeks of history, through the same code the screens
use. Install [uv](https://docs.astral.sh/uv/) first.

```bash
uv sync
uv run python scripts/demo.py
```

The first start each day takes about four minutes. Then open http://localhost:8000/login. Every
password is `rosewood-demo`.

| Login | Business | Shows |
|---|---|---|
| `lena@juniper.example` | Juniper Café, no POS | an Owner; daily sales entered by hand |
| `maya@rosewood.example` | Rosewood Coffee, on Square | an Owner; two locations, one of them on Square |
| `sam@rosewood.example` | Rosewood Coffee | an Employee; the floor screen, no money |

Square is simulated: ring up a sale at http://localhost:8001 and watch stock move. Email, Stripe and
error reports are off. [docs/DEMO.md](docs/DEMO.md) is a full walk-through.

## How it works

```
deliveries ──┐
production ──┤
waste ───────┼──► ledger ──► balances, batches ──► exceptions, reorder, reports
counts ──────┤       ▲
adjustments ─┘       │
              recipe in effect at the time of the sale
                     ▲
sales: Square orders · daily entry · CSV import
```

The engine is the same for every business. Only the source of sales differs:

| Mode | Where sales come from |
|---|---|
| **Connected** | Square, order by order |
| **Standalone** | daily totals entered by hand, or a CSV file |

Each location has one source of sales per business day, so no sale is counted twice. A location can
switch modes from a chosen date and keeps its history.

## What it does

| Area | What is built |
|---|---|
| **Items and units** | Items by count, weight or volume; packages and conversions; categories; CSV import |
| **Receiving** | Deliveries by hand, by barcode, or from an invoice photo; discrepancies and price changes flagged |
| **Batches and expiry** | Dated batches used earliest expiry first (or first in, first out); an expiry queue |
| **Recipes and costing** | Versioned recipes, prepared items, modifiers; cost and margin per size |
| **Production** | Runs that use ingredients and make a dated batch, costed on the actual yield |
| **Sales** | Square orders, refunds and voids; daily entry; CSV import; missing days flagged |
| **Waste and usage** | Items or whole products, with a reason; the log and its cost |
| **Counts** | Sessions on a phone; each line compared with the balance when it was counted |
| **Exceptions** | One list of what needs a person, ranked by severity and money at stake |
| **Reordering** | Suggested quantities with the figures behind them; CSV. It never orders anything |
| **Reports** | Consumption, waste, variance, margins, cost of sales, valuation; CSV; a weekly email |
| **Markdowns and health** | Rule-based markdown suggestions and a stock health score, each with its reasons |
| **Team and security** | Roles and permissions, two-step sign-in, revocable sessions, audit history |
| **Subscription** | Two plans through Stripe, a trial, read-only after a lapse, full export, deletion |

**Not built:** purchase orders, writing stock back to Square, other POS systems, transfers between
locations, demand forecasting, a public API, a native mobile app. Some are planned after launch, in
the [roadmap](docs/roadmap/MASTER_DEVELOPMENT_ROADMAP.md). Vontry is not a point of sale.

## Design rules

- **The ledger is the source of truth.** One service, `app/ledger/posting.py`, writes stock movements
  and balances, in one transaction, under row locks and an idempotency key. A mistake is reversed,
  never edited. A nightly job checks each balance against its movements and reports drift; it never
  corrects it.
- **Square never sets stock.** Vontry reads Square's catalog and orders. It ignores Square's
  inventory counts and writes nothing back.
- **The past does not change by itself.** A sale uses the recipe in effect when it happened, and each
  movement keeps its cost from that moment.
- **Unknowns are shown, not guessed.** An unmapped product or a missing cost becomes an exception or
  a listed gap. The sale is still recorded.
- **Businesses are isolated.** Every query goes through a layer scoped to the business and the
  person's locations. Tests fail on a query outside it, and on a new route with an identifier that
  has no isolation case.
- **The core works with no POS.** Square code lives in `app/providers/`, behind an adapter. A CI job
  runs every main workflow with no POS configured.

The reasons are in [docs/adr/](docs/adr/README.md), one record per decision.

## Reading photos

Claude reads two kinds of photo. A reading is a draft: stock changes only when a person saves it.

- **Invoices.** The photos or PDF become a draft delivery. Each line is matched to an item, its pack
  size is worked out in code (`app/transform/receiving.py`), and a person checks every line before
  it posts. In a trial on four real invoices (16 pages, 284 delivered lines), quantity, unit price
  and amount were read correctly on every line. Working out pieces per case was the harder part and
  led to fixes in that module.
- **Dates on packaging.** The model transcribes what is printed and `app/transform/dates.py` parses
  it. A clear date is filled in; an ambiguous one such as `10/11/26` is put to the person as a question.

Without `ANTHROPIC_API_KEY`, deliveries and dates are entered by hand and everything else works.
Photo metadata is removed before a photo is stored or sent. Invoice photos are deleted seven days
after the delivery is received, or 30 days after upload if it never is.

## Development

Python 3.11 or later (CI and the Docker image use 3.12), FastAPI, SQLAlchemy, Alembic, and
server-rendered Jinja templates with a little plain JavaScript. SQLite for development, PostgreSQL 16
when deployed.

```bash
uv sync
cp .env.example .env
uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Put the printed key in `.env` as `ENCRYPTION_KEY`, then:

```bash
uv run python -m app.cli migrate
uv run uvicorn app.main:app --reload
```

Sign up at http://localhost:8000/signup. With no SMTP server set, no email is sent, so confirm
your address by hand:

```bash
uv run python -m app.cli verify-email --email you@example.com
```

In development the web process also runs the scheduled jobs.

### Tests and checks

```bash
uv run pytest -q -n auto --dist loadgroup      # the suite, on every core; no network
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run python scripts/check_docs.py            # the documents agree with each other
uv run python scripts/trace_criteria.py        # each acceptance criterion has its evidence
```

The suite ignores your `.env`. To run it on Postgres, start the database from `compose.yaml` (see
[Deployment](#deployment)), create an empty `stockpulse_test` database in it, and use at most four
workers:

```bash
# 127.0.0.1, not localhost: on Windows, localhost first waits on ::1, where nothing is published
TEST_DATABASE_URL=postgresql+psycopg://stockpulse:stockpulse@127.0.0.1:5433/stockpulse_test \
  uv run pytest -q -n 4 --dist loadgroup
```

The accessibility check (axe, in Chromium) runs separately:

```bash
uv run playwright install chromium
uv run pytest -m browser tests/test_browser_accessibility.py
```

CI runs all of this on every pull request, with a dependency audit and a Docker build. A change to
documentation alone runs only the documentation checks.

### Layout

```
app/
  access/          the scoped data layer, permission keys, named cross-business lookups
  ledger/          posting, history, daily totals, nightly verification
  transform/       business rules as pure functions: no database, no I/O
  providers/       the POS adapter contract, Square, and the demo's simulated Square
  extract/         reading invoice and packaging photos
  orchestration/   scheduler, sync, Stripe events, alerts, weekly report
  notify/          email
  web/             routes, templates, stylesheets
  *.py             one service per area: receivings, recipes, sales, counts, waste, ...
  models.py        the schema
  jobs.py          the background job queue
  cli.py           operator commands
migrations/        Alembic revisions
load/              the load test
scripts/           demo, documentation checks, Square sandbox tools
docs/              product, decisions, roadmap, runbooks
```

Some internal names (`stockpulse`, `inventoryos`) come from earlier names of the product and are
kept on purpose.

### Migrations

The app upgrades the schema when it starts. On Postgres an advisory lock makes sure only one process
does it.

```bash
uv run alembic revision --autogenerate -m "add x"   # after changing app/models.py
uv run python -m app.cli migrate
```

Read an autogenerated revision before committing it. Alembic sees a rename as a drop and an add,
which loses data. `tests/test_migrations.py` compares the migrated schema with the models and runs
the downgrades.

### Operator commands

Run each with `uv run python -m app.cli <command>`; `--help` lists them all.

| Command | What it does |
|---|---|
| `scheduler` | run the scheduled and queued jobs (its own process when deployed) |
| `sync --tenant N` | read Square's catalog and changed orders now |
| `report --tenant N [--send]` | show the weekly report, or email it |
| `alerts --tenant N [--send]` | check stock and expiry now, or email the digest |
| `billing --tenant N` | what a business has paid for and what that allows |
| `pos-report --tenant N` | what has arrived from the POS |
| `extraction-quality --tenant N` | how often invoice readings are corrected by hand |
| `plans [--code C --price ID]` | list the plans, or set a plan's Stripe price |
| `rotate-encryption` | re-encrypt stored secrets with the newest key |

## Configuration

Settings are environment variables. [.env.example](.env.example) lists the usual ones;
`app/config.py` has every one with its default.

| Variable | Why it matters |
|---|---|
| `DATABASE_URL` | SQLite in development, Postgres when deployed (`postgres://` is accepted) |
| `SECRET_KEY` | signs the session cookie |
| `ENCRYPTION_KEY` | encrypts POS tokens and two-step sign-in secrets; several keys, newest first, while rotating ([runbook](docs/RUNBOOKS.md#2-rotate-a-secret)) |
| `APP_BASE_URL` | the public address; links, webhook signatures and secure cookies depend on it |
| `ANTHROPIC_API_KEY` | photo reading; blank means entry by hand |
| `SMTP_HOST` and the other `SMTP_` settings | email; blank means none is sent |
| `STORAGE_BACKEND` | `local`, `database` (Postgres) or `s3`, for photos, imports and exports |
| `FOUNDER_EMAILS` | who may open the founder console; blank means there is no console |
| `SENTRY_DSN` | error reports; blank means errors are only logged |

### Square

1. Create an application in the [Square Developer Dashboard](https://developer.squareup.com/apps).
2. Set its OAuth redirect URL to `{APP_BASE_URL}/connect/square/callback`.
3. Subscribe `{APP_BASE_URL}/webhooks/square` to `order.created`, `order.updated`,
   `order.fulfillment.updated`, `catalog.version.updated` and `oauth.authorization.revoked`.
4. Set `SQUARE_APP_ID`, `SQUARE_APP_SECRET`, `SQUARE_WEBHOOK_SIGNATURE_KEY` and `SQUARE_ENV`.

Vontry asks for read access only: `MERCHANT_PROFILE_READ`, `ITEMS_READ` and `ORDERS_READ`. Webhooks
need a public HTTPS address. Without them, orders still arrive: they are read every five minutes,
read again hourly, and compared with Square's completed orders for each closed day.
[SQUARE_SANDBOX_RUN.md](docs/roadmap/SQUARE_SANDBOX_RUN.md) has the full sandbox run.

### Stripe

Set `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET`, and send Stripe's checkout, subscription and
invoice payment events to `{APP_BASE_URL}/billing/webhook`. Prices live in Stripe and never in code;
link one to a plan with `app.cli plans`. Webhooks decide a subscription's state, not the success page.

A trial lasts 30 days. A failed payment keeps full access for 7 more. After that the business is
read-only: its data stays visible and exportable, and nothing can be changed.

## Deployment

One Docker image, two processes, one Postgres database.

| Process | Command | Copies |
|---|---|---|
| web | the image's default command | as many as traffic needs |
| scheduler | `python -m app.cli scheduler` | one works; any other stands by |

To run that setup on one machine:

```bash
export SECRET_KEY=$(uv run python -c "import secrets; print(secrets.token_hex(32))")
export ENCRYPTION_KEY=$(uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
docker compose up --build -d        # http://localhost:8080
```

Keep both keys: a new `ENCRYPTION_KEY` cannot read secrets stored under the old one.

- **Health.** `/healthz` says the process is up. `/readyz` returns 503 until the database, schema and
  storage are ready. It also shows whether the scheduler is running, without failing on it.
- **Refusals.** Staging and production do not start on SQLite, with a weak `SECRET_KEY`, or without a
  valid `ENCRYPTION_KEY`. Production also requires an `https` address.
- **Files.** With separate containers, use `STORAGE_BACKEND=database` or `s3`, or a volume that both
  processes share.
- **Logs.** JSON lines with request, business and user ids. No bodies, tokens or email addresses.

`render.yaml` describes a staging environment on Render. It has not been created.

**Load.** At 500 simulated businesses on one laptop, sales processing and webhooks met their targets
and page times did not, though every page met its target on its own. The run will be repeated on the
real host to size it ([results](docs/LOAD_TEST.md)).

## Documentation

| Read | For |
|---|---|
| [docs/product/](docs/product/README.md) | what the product is: vision, specification, decisions |
| [docs/adr/](docs/adr/README.md) | how it is built, and why |
| [docs/roadmap/](docs/roadmap/README.md) | the plan, task status and gate reviews |
| [docs/RUNBOOKS.md](docs/RUNBOOKS.md) | restores, key rotation, failed jobs, ledger drift, deletion requests |
| [docs/EXECUTION-LOG.md](docs/EXECUTION-LOG.md) | what was done, when, and how it was verified |
| [CLAUDE.md](CLAUDE.md) | the rules every change follows; much of this code is written with Claude Code |
