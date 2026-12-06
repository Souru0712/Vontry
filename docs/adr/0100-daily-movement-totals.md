# ADR-0100: Daily movement totals, kept by the posting service, for reports over long periods

- **Status:** Accepted, 2026-11-29 (owner: "Yes, build them", PD-66 option A)
- **Decision ID:** none (implements PD-66 / C-67 under T4.14: PERF-03, SCL-04)
- **Tasks:** T4.14

## Context

PERF-03 gives a 90-day report 5 seconds at A-03's headroom. The load test's full business has
1,000 items, 1,500 POS order lines a day and 90 days of history: about 660,000 movements. After
the first hotspot fixes (ADR-0097), the report page still read every movement in its period.
Measured on SQLite, that took 16.6 s for a third of the period, so no tuning of that read could
reach 5 s. SCL-04 already says history reports read snapshots, never a tenant's whole ledger.

Every figure the period reports work out is a sum of per-movement values: quantity, value at the
movement's own cost rounded to whole cents, short or over by the movement's sign, and whether it
had a cost. Each sum is keyed by item, location and type, with a reversal counted under the type
it undid and waste flagged when logged past its date. Count-based usage is the exception: it
needs each movement's instant relative to each count.

## Decision

`movement_days`, a ledger projection written only by `app/ledger`. It has one row per location,
item, business day (the location's, ADR-0027), movement type (a reversal under the type it undid)
and expired flag. Each row holds:

| Column | What it holds |
|---|---|
| `movements` | How many movements |
| `qty_e4` | Their quantity in base units × 10,000, a whole number, so SQL sums are exact on SQLite too |
| `short_cents`, `over_cents` | Each movement's value rounded to whole cents, summed by its sign |
| `uncosted` | How many movements had no cost |

How it is kept:

- **Upkeep:** `post_transaction()` calls `daily.record()` after writing the movements, under the
  same balance locks, so two postings never change one row at once.
- **Rebuild:** `daily.rebuild()` recomputes rows from the movements. It runs when a location's
  time zone or cutoff changes, and can repair.
- **Verification:** the nightly job also checks that each item's daily totals add up to its
  movements, and reports a drift without correcting it.
- **Migration:** the migration backfills the table with SQL, like every data migration here.

Who reads it:

- **Period reports:** consumption, count variance, expiry losses and cost of sales read
  `daily.totals()` over each location's business days. One read per page (`period_ledger()`).
- **Count-based usage:** in the reports and in reorder, `around_counts()` reads movements only on
  the days an item was counted, for the items counted twice or more. The days between come from
  the daily totals, summed by type and placed at each day's first instant. Count days are found
  from the totals' count-variance rows and from the session lines.
- **Opening balances:** `balances_before_days()` is the balance projection less what moved from
  that day on.
- **Velocity:** reads closed days from the totals and today from the movements, so a movement
  later today is not counted yet.

Two indexes the measurements showed were missing come with it:
- `inventory_movements (tenant_id, location_id, occurred_at)`: the item-first index cannot seek
  on time for a whole location.
- `sales_transactions (tenant_id, sales_source_id, source_reference)`: every consumption looks
  up a sale's revisions, and SQLite otherwise scanned all of the business's sales.

## Alternatives considered

- **(B) Long ranges as a background report:** a screen change, and the job would still read
  every movement.
- **(C) Accept the miss for launch:** at 21 businesses it would hold, but the cost grows with
  each business's own history, not with the number of businesses.
- **A nightly job instead of upkeep at posting:** a backdated posting would leave a closed day
  stale until the next run, and reports would have to merge raw movements for open days. Upkeep
  adds no measurable time to a posting (83 ms against 84 ms per sale reposted).
- **Sums in SQL over the movements themselves:** SQLite keeps quantities as text and would add
  them as floats. Rounding per movement in SQL would also have to match Python's exactly, on two
  databases.

## Consequences

- Measured on the full business (660,034 movements, SQLite, one worker):

  | Screen | Before | Now | Target |
  |---|---|---|---|
  | 90-day report | 144 s for a third of the period | 1.7 s | 5 s |
  | Dashboard | 4.8 s | 0.6 s | 1.5 s |
  | 1,000-line count | 1.4 s | 0.2 s | 0.8 s |

  The migration backfilled all of it in about 11 s.
- `tests/test_daily_totals.py` holds the totals to the movements: upkeep against a rebuild, the
  migration's backfill against upkeep, and every period figure and count-based usage against the
  old reading of every movement. It also checks velocity, a time-zone change, and a drift that
  verification reports.
- The usage page (`app/usage.py`) still reads movements, because it splits sales from usage
  records by source and the totals do not keep the source. It runs over a range the user picks,
  and is not on PERF-01's list.
- `history.balances_before()` is gone; nothing read it once the reports moved.
- ADR-0099's later steps change the posting service. The upkeep reads only movements and
  `stock_balances`, never `stock_items`.
