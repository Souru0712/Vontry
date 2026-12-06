# ADR-0099: The DM-16 contract: `stock_items` and `qty_base` removed, in five steps

- **Status:** Accepted, built 2026-12-02 (C-65 decided the scope; the owner's "Yes, start
  then" began it)
- **Decision ID:** none (implements DM-16 under C-65)
- **Tasks:** T4.16

## Context

C-65 (PD-62, owner, 2026-11-29: "(A) Full contract now") puts all of DM-16 before launch:
`users.tenant_id`, the legacy `tenants.plan`, and the `stock_items` compatibility layer with its
`qty_base` projection (ADR-0042). Measured on 2026-11-27: about 130 `StockItem` references in 30
app files and 50 test files, `qty_base` read in about 270 places and 27 templates. Eight tables
reference `stock_items.id`: `stock_batches`, `document_lines`, `product_identifiers`,
`promotions`, `stock_aliases`, and the frozen history `inventory_counts`, `inventory_events` and
`alerts` (DM-7, DM-8). `item_locations` already holds the per-location settings; what only
`stock_items` holds is the balance projection (`stock_balances` holds the same figure), the cost
mirror (ADR-0048), `track_mode`, `provider_variation_id`, `retail_per_base_cents`, `lead_time_days`
and columns no longer written (`last_synced_at`, `supplier`, `receive_unit`, `pack_size_base`,
the shadowed name, category, unit, reorder, par and active columns).

## Decision

Five steps, each its own commit with the whole suite green on SQLite and Postgres:

1. **Accounts:** drop `users.tenant_id` (a person reaches a business only through a membership,
   ADR-0028) and `tenants.plan` (plans are data, ADR-0089); fixtures stop setting them.
2. **The per-location row is `item_locations`:** it gains `track_mode`, `provider_variation_id`,
   `retail_per_base_cents`, `lead_time_days` and the current-cost mirror that `set_cost()` keeps
   (ADR-0048), backfilled from `stock_items`. The balance is read from `stock_balances` only.
3. **References move:** each of the eight tables gets `item_location_id`, backfilled through
   `stock_items.item_location_id` (one to one), then loses `stock_item_id`. History tables keep
   every row; nothing is dropped from them (DM-7, "never invent history").
4. **Readers move:** `stock_views()` builds its rows from `item_locations`, `inventory_items` and
   `stock_balances`, keeping the view's field names, so most templates are untouched; the posting
   service stops writing a projection (ADR-0042 superseded: `stock_balances` is the one figure,
   the nightly verification checks balance = sum of movements); every other `StockItem` reader
   moves to the catalog functions or the view; the tests that guard `qty_base` writers become a
   test that nothing names `stock_items`.
5. **Drop:** a migration removes `stock_items`, with a backup immediately before in production
   (G-R1); the migration test checks DM invariants before and after.

## Alternatives considered

- **(B) Only the accounts columns before launch** (recommended in PD-62): less risk now, a
  compatibility layer into R1.1. Not chosen by the owner.
- **One big migration:** a single change across about 80 files is not reviewable and cannot be
  bisected.

## Consequences

- Starts when the T4.14 hotspot fixes land: they hold the report, dashboard, costing, recipe,
  sales, count and reorder modules that steps 2 to 4 change.
- Size L. Steps 1 and 2 are additive or small; steps 3 and 5 are destructive (approved, C-65).
- CLAUDE.md's rules naming `qty_base`, `post_count()` and `stock_items` are rewritten at step 4.
- Built 2026-11-29: step 1 (migration `d1f4a8c3e6b2`; account emails are logged against the
  person's first membership) and step 2 (migration `f2b6d8a4c1e9`, after T4.14's
  `e7a2c9d4b1f8`; the five fields are `SplitField`s on `StockItem`, written to both rows, and
  the flush mirror copies them to a new setting).
- Built 2026-12-02: step 2b (migration `b5d9f3a7c2e4`): the supplier as typed, the receive
  unit, the pack size and the last count time are settings too, read by receiving, reorder
  and the item form; `last_synced_at` (the removed sync) goes with the table. Step 3
  (migration `a3c7e1f5b9d2`): the eight tables name `item_location_id`; code that still holds
  a `StockItem` passes its `item_location_id`, and `stock_of_setting()` /
  `settings_to_stock()` in `app/catalog.py` bridge back until step 4 removes their callers.
  Corrections recorded by receiving name the setting.
- Step 4's approach: `ItemLocation` stands in for `StockItem`. It accepts the old
  constructor's item fields (slug, name, category, dimension, unit, expiry), resolved to an
  `InventoryItem` by a flush hook as `mirror()` does now, and reads them back from its item;
  `qty_base` reads `stock_balances` through a view-only relationship. Code and tests then
  change mostly by class name; the posting service drops `_project()` (keeping
  `record_days()`), verification drops the stock-row comparison, writers of item fields
  write the item.
- Built 2026-12-02: step 4. `ItemLocation` reads its item's fields through `ItemField`s and its
  quantity from `stock_balances` (a view-only relationship, a lookup for a balance posted since);
  every reader and both creation paths use settings, so screens, forms and routes name settings.
  The posting service no longer projects a quantity, and verification compares the balance with
  the movements and the daily totals. Step 5 (migration `c8e2a4f6d1b3`): exceptions about a stock
  row name its setting, then `stock_items` is dropped; `StockItem`, `SplitField` and the step-3
  bridges are gone. The downgrade rebuilds the table from settings, items and balances.
- Tests that ran historical migrations against today's schema (the DM-6 backfill, the T1.18
  catch-up) and those of the removed projection were retired; `test_migrations` covers each
  migration at its own revision. Tests that set a quantity by hand open or count it through
  the ledger.
