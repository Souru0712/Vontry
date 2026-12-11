# Load test (T4.14)

This test is the evidence that PERF-01..07 hold at A-03's design headroom (SCL-01, R-14). The
scripts live in `load/` (ADR-0097), and `tests/test_load.py` keeps them working. A run goes
against a non-production database only: the seed refuses production, and refuses to run while
email or Stripe is configured.

## What a run is

| Part | What it does |
|---|---|
| **Full businesses** | A-03's maximum: 1,000 items (three in four weighed), 15 people (Owner, 2 Managers, 12 Employees) and 150 products in two sizes, each size with a five-line recipe. 90 days of history: 1,500 Square order lines a day (orders of 1 to 3 lines, a few products selling most), deliveries Monday and Thursday, a category counted every Wednesday, six wastes a day. Everything is posted by the real services: the order ingestion reads the orders from a simulated Square in the seed process, and the `consume_sale` jobs consume them. Each business ends with an open full count (1,000 lines), a draft delivery and its Square connection let go. |
| **Light businesses** | 60 items, 3 people, no history. They bring the business count up to the run's target, 500 at headroom. |
| **Virtual users** | Each one signs in through `/login` as one seeded person (4 per full business, 2 per light one), then opens that role's screens with an average of 10 s between them. |
| **Webhook sender** | Posts signed `order.updated` events at the peak order rate for the number of businesses seeded (only when `LOAD_SQUARE_WEBHOOK_KEY` is set). |

What each role opens:

| Role | Screen | Target |
|---|---|---|
| Owner or Manager | Dashboard | PERF-02 |
| Owner or Manager | Item list | PERF-01 |
| Owner or Manager | Counts, the open full count | PERF-01 |
| Owner or Manager | Deliveries, the draft delivery | PERF-01 |
| Owner or Manager | Waste with an item chosen | PERF-01 |
| Owner or Manager | Reports over 90 days | PERF-03 |
| Employee | Floor | PERF-01 |
| Employee | Waste with an item chosen | PERF-01 |
| Employee | Waste saved, including the page that confirms it | PERF-05 |
| Employee | The open count, the draft delivery | PERF-01 |

How each target is judged:

- p95 of its requests on the full businesses, timed after the ramp, with 1 % errors or fewer.
- **PERF-04** (an order is in stock within 5 minutes) is judged by whether one job runner
  consumes sales faster than they arrive at the headroom peak (500 × 1,500 lines ÷ 1.6 lines
  an order × 15 % in an hour ≈ 19.5 sales a second). `load.consume` measures that rate beside
  the database and the run takes it as `--capacity`. The seed also reports a rate, but its clock
  counts the hours the computer slept and the round trips from the host to the container.
- **PERF-06** (an invoice is read within 60 s) is judged by the invoice trial (T4.15).

The request profile is PD-65's proposal, decided as proposed (C-69, 2026-12-02).

## Recorded run (Postgres, the compose replica)

Run these from the repository root in PowerShell, with Docker Desktop running.

1. Start a fresh database in a compose project of its own, `vontry-load`. Without `-p`,
   compose uses the file's `stockpulse` project, whose volumes hold the old replica's data, and
   `down -v` would delete them. `down -v` deletes the load project's database and photos:
   `$env:SECRET_KEY = "<32+ chars>"; $env:ENCRYPTION_KEY = "<a Fernet key>"`, then
   `docker compose -p vontry-load down -v`, then `docker compose -p vontry-load up -d db`.
   To keep an earlier seed instead, make another database beside it
   (`docker compose -p vontry-load exec db createdb -U stockpulse <name>`), seed into it, and
   pass `-e DATABASE_URL=postgresql+psycopg://stockpulse:stockpulse@db:5432/<name>` to the web
   and scheduler containers in step 3.
2. Seed from the host into the replica's database. Use the same `ENCRYPTION_KEY`, with email
   and Stripe off. The 2026-12-08 seed took about 7 hours per full business while the computer
   stayed awake (before the consumption fixes below, which shorten it) and about 4 s per light
   one; a sleeping computer pauses it, so keep it awake:
   `$env:DATABASE_URL = "postgresql+psycopg://stockpulse:stockpulse@127.0.0.1:5433/stockpulse"`
   (`127.0.0.1`, not `localhost`: compose publishes the ports on IPv4 only, and on Windows each
   new connection to `localhost` first waits about 30 s on `::1`, which the run would measure.)
   `$env:SMTP_HOST = ""; $env:STRIPE_SECRET_KEY = ""; $env:LOAD_PASSWORD = "<any>"`
   `uv run python -m load.seed --full 2 --light 498`
3. Serve it with the webhook key and the worker count the host will have, plus the scheduler
   (add `-e DATABASE_URL=...` to both when the seed went into another database):
   `docker compose -p vontry-load run -d --service-ports -e SQUARE_WEBHOOK_SIGNATURE_KEY=load-key -e WEB_CONCURRENCY=2 web`
   `docker compose -p vontry-load run -d scheduler`
4. Measure consumption beside the database (the image carries `app/` only, so mount `load/`):
   `docker compose -p vontry-load run --rm -v ${PWD}/load:/app/load scheduler python -m load.consume --tenant <a full business's id>`
5. Drive it, ideally from a second computer, since 1,000 threads compete with the server for
   the CPU. The notification URL is the server's `APP_BASE_URL` (the compose file's) plus the
   path, which the webhooks are signed over:
   `$env:LOAD_SQUARE_WEBHOOK_KEY = "load-key"`
   `uv run python -m load.run --base-url http://127.0.0.1:8080 --notification-url http://localhost:8080/webhooks/square --ramp 120 --duration 600 --capacity <sales/s from step 4>`
6. Copy the printed Markdown into Results below, with the machine, the worker count and the
   CPU seen.

A quick run on this computer instead uses SQLite: point `DATABASE_URL` at a scratch file, seed
`--full 1 --light 9`, and serve with `uvicorn`. The numbers are indicative only, because SQLite
blocks every writer while any read is running.

## Results

### 2026-11-29: local SQLite, indicative (not the recorded run)

Machine: the owner's Windows laptop. One uvicorn worker, no scheduler, SQLite. The seed and the
driver ran on the same computer.

**Small business** (40 days × 60 lines a day, about 12,000 movements). Driver: 40 s with 6
virtual users and 1 s think time, while a full seed ran alongside. No errors. p95 times:

| Screen | p95 |
|---|---|
| Item list | 88 ms |
| Delivery | 0.8 s |
| Count session | 1.1 s |
| Waste screen | 1.6 s |
| Waste saved | 1.6 s |
| Dashboard | 2.1 s |
| Reports over 90 days | 12 s |

The webhook took 2.4 s, and the cause is SQLite: its write waited for the report's long read.
On this one machine, the job runner consumed 18 sales a second.

**Full business:** see the next entry.

### Hotspots found and fixed (2026-11-29)

Measured in-process, against a snapshot of the full-size seed: one business at A-03's maximum
after 29 days, about 210,000 movements. Old code is HEAD, run from a temporary worktree; new
code is the working tree. Each time is the best of three, on the same copy of the database:

| Screen | Before | After | Target |
|---|---|---|---|
| Reports over 90 days | 144 s | 16.6 s | 5 s (PERF-03) |
| Dashboard | 4.8 s | 1.3 s | 1.5 s (PERF-02) |
| Count session, 1,000 lines | 1.4 s | 0.31 s | 0.8 s (PERF-01) |
| Waste screen | 0.41 s | 0.12-0.31 s | 0.8 s |
| Item list, deliveries, floor | under 0.2 s | unchanged | 0.8 s |

What was slow, and what changed:

| Hotspot | Fix |
|---|---|
| `item_moves()` built a full ORM object for every movement in the window (`app/ledger/history.py`) | Reads plain columns. A caller that wants only some movement types gets only those, and the reversals of them. |
| The report page read the same window once per section, five times | Read once (`period_ledger()` in `app/reports.py`) and passed to every section as `ledger=`. Cost of sales reuses the consumption figures the page already has. |
| Opening balances for count-based usage and reorder summed every movement before the window, which grows forever (SCL-04) | The balance projection less what moved since (`balances_before()`). A caller that already holds the window's movements passes them, and only what moved after the window is read. |
| `unmapped_units()` loaded every POS sale line the business ever had, on every dashboard view of a Connected business: 3.8 s of the 4.8 s | Reads only the lines with no size, two columns each. |
| The dashboard worked out velocity twice: for the rows, and again inside `proposals_for()` and `expiry_positions()` | Worked out once and passed to both. |
| Recipe versions were looked up one recipe at a time: the completeness note, the margins, items in effect, recipes using an item | `effective_versions()` reads every recipe's versions and lines in two queries. `sizes_with_recipe()` serves the two completeness notes. |
| Margins costed product by product, each size with its own cost lookups | `costs_of_sizes()` costs every size at once, with one `unit_costs()` call over every item used. |
| Lines read one at a time: sale lines in cost of sales, receiving lines, the count screen's packages (1,000 queries), the waste screen's products | Read in one query each: joined columns or eager loads. |

`tests/test_hotspots.py` checks that each change gives the old answers:

- opening balances against summing all history;
- the type filter against filtering afterwards;
- batched versions and costs against one at a time;
- the report page reading its window once, and the dashboard its velocity once.

### Daily movement totals: the full business (2026-11-29, PD-66 → C-67, ADR-0100)

The full seed finished:
- one business at A-03's maximum over 90 days;
- 84,479 sales and 660,034 movements;
- 9 light businesses.

The job runner consumed 16.9 sales/s in the first week and 12.1 in the last, so it slowed as the
sales table grew; that was the revision lookup fixed below. Its overall rate (2.6/s) counts hours
the computer slept.

Every page on that business, in-process on SQLite (best of three):

| Screen | Before the T4.14 fixes | Now | Target |
|---|---|---|---|
| Reports over 90 days | 144 s, on a third of the period | 1.7 s | 5 s (PERF-03) |
| Dashboard | 4.8 s | 0.61 s | 1.5 s (PERF-02) |
| Count session, 1,000 lines | 1.4 s | 0.17-0.21 s | 0.8 s (PERF-01) |
| Waste screen | 0.41 s | 0.05-0.30 s | 0.8 s |
| Item list, counts, deliveries, delivery, floor | under 0.2 s | under 0.12 s | 0.8 s |

What changed after the first round:

- **Daily totals:** reports over a period read them, summed in SQL: about 50,000 rows for the
  whole 90 days, not 660,000 movements. Count-based usage reads movements only on count days, for
  the items counted twice or more. Velocity reads closed days from the totals.
- **Index on movements:** `inventory_movements (tenant_id, location_id, occurred_at)`. Every read
  of a location's window used to scan its whole history, because the existing index leads with
  the item.
- **Index on sales:** `sales_transactions (tenant_id, sales_source_id, source_reference)`. Every
  consumption looks up a sale's revisions, and SQLite scanned all the business's sales. Posting
  went from about 110 to 84 ms per sale reposted (a reversal and a consumption).
- **Reversal types:** reading the type a reversal undid with `id IN (...)` made SQLite scan the
  ledger. The type is now taken from the session at posting, and joined when reading. Keeping
  the totals adds no measurable time to a posting.
- **Daily sales:** `daily_sales()` reads columns in one query. It used to load each sale's lines
  separately, 5,700 queries for a week on the dashboard.

The migration (both indexes, and the backfill of all 660,034 movements) took about 11 s.

On this one computer, consumption runs at about 24 sales/s: 84 ms per repost covers a reversal
and a consumption, so a consumption alone is roughly 42 ms. That is the PERF-04 capacity
estimate against 19.5 needed; the recorded run measures it on Postgres.

### 2026-12-08: the recorded run on Postgres (the compose replica)

**Machine:** the owner's Windows laptop, 16 logical CPUs, Docker Desktop giving its containers
all 16 and 6.7 GB. Postgres 16, the web app and the scheduler each in a container; the seed and
the driver on the same computer, so the driver's 1,000 threads shared the CPU with the server.

**Seeded:** 500 businesses (2 full, 498 light): 1,524 people, 31,880 items, 168,724 Square orders
read by the real ingestion and consumed by the real jobs, 1,349,125 movements (each full business
about 660,000). The seed ran 76 hours: about 15 of work, the rest paused while the computer slept.

**First run** (2 web workers, the code as it was): the server broke down within two minutes.
936 requests failed with `QueuePool limit of size 5 overflow 10 reached`, page times reached
minutes, 521 of 1,004 sign-ins failed, and one worker kept 15 connections "idle in transaction"
and went on failing queued requests for minutes after the run stopped. FastAPI runs each sync
dependency and the route as separate calls into its threadpool, and a request holds its database
connection from its first query to its last. With more requests in flight than connections,
threads wait for a connection while the requests holding the connections wait for a thread.

**PERF-04 on Postgres:** the seed consumed about 3.6 sales a second from the host. Beside the
database (`load.consume`, rolled back), a consumption took 164 ms and 103 queries.

What changed:

| Hotspot | Fix |
|---|---|
| Requests starved the pool and the threads of each other | A request is let in only while its worker has a connection for it (`app/web/admission.py`, ADR-0105): 15 a worker, 3 of them kept for the providers' webhooks; the rest wait holding nothing, and after 10 s are answered 503 with `Retry-After` |
| Every sale loaded all 1,000 of its location's stock settings, each with its item and balance, to learn which items are stocked | Reads their ids only (`_post()` in `app/consumption.py`) |
| The posting service read each line's setting in full to check it is stocked | One read of ids for all the lines (`_check_stocked()`) |
| Batches, batch order and costs were read item by item | `held_by_pair()` and `costs_on()` read every item of a posting at once |
| Each movement was flushed on its own, and each day's total read on its own | One insert for a posting's movements; one read of its days' totals |
| Item names read for every line, even with nothing to name | Read only when there is a gap or a missing cost |

A consumption now takes 43 ms and 41 queries: **23.4 sales a second** (23.9 on a repeat), against
19.5 needed. The driver now reports failed sign-ins instead of discarding the run, and sends
webhooks on their schedule however slowly they are answered, stopping when the run ends: in the
second run, one at a time, they fell behind and most were sent after the users had stopped,
which made PERF-07 look like 9 ms.

**Third run** (6 web workers, everything above; `var/load/results-20261208-062050.md`):

| Target | Limit | Measured | Result |
|---|---|---|---|
| PERF-01 | p95 ≤ 0.8 s | p95 12.6 s over 176, 3.4 % errors | **miss** |
| PERF-02 | p95 ≤ 1.5 s | p95 15.8 s over 27 | **miss** |
| PERF-03 | p95 ≤ 5 s | p95 25.0 s over 12 | **miss** |
| PERF-04 | ≥ 19.5 sales/s | 23.4 sales/s | pass |
| PERF-05 | p95 ≤ 2 s | p95 22.9 s over 37, 5.4 % errors | **miss** |
| PERF-06 | ≤ 60 s | the invoice trial (T4.15) | not measured |
| PERF-07 | p95 ≤ 2 s | p95 0.59 s over 11,729, 0.1 % errors | pass |

The server kept up a steady 63 pages a second plus 19.5 webhooks a second, with no pool
timeouts; the profile asks for about 100 pages a second. Every page waited its turn: light
businesses' pages too (p95 10-12 s), and 48 of 1,004 sign-ins were answered "busy". The web
container used 7 CPUs and Postgres 3.6. The second run, with 2 workers, kept up about 39 pages
a second.

**Each page alone** (one person, the server otherwise idle, median of five):

| Screen | Full business | Light business | Target |
|---|---|---|---|
| Dashboard | 665 ms | 86 ms | 1.5 s |
| Reports over 90 days | 1,710 ms | 59 ms | 5 s |
| Count session, 1,000 lines | 416-422 ms | 42-53 ms | 0.8 s |
| Deliveries | 288 ms | 15 ms | 0.8 s |
| Waste screen | 123-149 ms | 29-55 ms | 0.8 s |
| Counts, item list, floor, delivery | 35-124 ms | 18-26 ms | 0.8 s |

So every screen meets its target on its own, at A-03's largest business; what misses at headroom
is the total: 1,000 people opening a page every 10 seconds need more CPU than this laptop gave the
server while it also drove the load. Two workers serve about 39 pages a second, enough for C-69's
peak at about 190 businesses (21 at launch). Each worker holds up to 15 connections, so one
Postgres (100) serves at most 5 workers beside the scheduler without a pooler. What to do about
the gap was the owner's decision: PD-76, decided as C-79 (2026-12-08), repeat this run on
T4.09's host when it is built and size the host from it.

### What is still open

- **The run on T4.09's host** (C-79), driven from a second computer: this one's driver shared
  the CPU. Its numbers size the production host.
- **PD-65:** decided as proposed (C-69).
