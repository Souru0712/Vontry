# ADR-0101: The photo draft: several pages, new items from lines, invoiced, arrived and kept

- **Status:** Accepted, 2026-12-04 (owner: "Yes, before launch", PD-70 option A, C-72; pieces
  per C-73)
- **Decision ID:** none (implements C-71 and C-72 under T4.18: RCV-FR-03..05, -07, AC-RCV-06,
  PD-67 (A))
- **Tasks:** T4.18

## Context

The owner's purpose for scanning (C-71): the invoice becomes a draft in the business's own items,
and the person only verifies three things. The products are right, the quantities are right, and
what physically arrived matches the invoice. The T4.15 trial on four real invoices showed four
gaps in the photo path (ADR-0062, T2.11-b):

- a line nothing in the catalog matched could only be matched or left out (RCV-FR-04 asks for
  "create item" too), so a first invoice of over a hundred products needed every item made by
  hand first;
- the draft had one quantity a line, and applying it set invoiced = arrived = accepted, so a short
  or damaged delivery could not be recorded against the invoice (AC-RCV-06 held only on
  Deliveries);
- a document held one photo, so a 5-page invoice was 5 drafts, and its total, printed on the last
  page, matched none of them (PD-67);
- pieces when a case holds smaller packs (PD-68, answered as C-73).

## Decision

1. **New items from lines.** A line's draft may make a new item instead of matching one. The draft
   proposes it from the line's own wording (`propose_item()` in `app/transform/receiving.py`).
   The name is the printed name less its pack notation. A line in a weight or volume unit is
   measured in that unit. Anything else is counted in pieces, with the case its notation prints
   (`24/2.82 Z` is a case of 24). The reviewer can change the name, unit and case. Applying makes
   the item through `create_item()` (audited `item.created`), stocked at the delivery's location,
   and learns the line's wording, so the supplier's next invoice matches on its own. Making an item
   needs `item.edit`; PD-19 lets anyone who receives post, but not change the catalog. A line
   nothing matched is proposed as a new item, ticked, for the reviewer to verify, as a match is
   (C-71).
2. **Invoiced, arrived and kept.** Each line takes an arrived and an accepted ("kept") quantity
   beside the invoiced one. Each defaults to the one before (RCV-FR-05), so a delivery as
   invoiced needs nothing typed. `apply_document()` checks every line against `check_quantities()`
   before it writes anything. If a line breaks a rule (kept more than arrived, turned away with no
   reason), it raises `LineProblems`, and the page comes back with what was typed and each line's
   problem. What was kept posts. The cost per unit is the invoice's price over what it invoiced.
   `record_invoice()` records all three quantities and the reason on the receiving line. It opens
   `receiving_discrepancy` for anything short, over or turned away (AC-RCV-06). A line turned away
   whole posts nothing and links to no transaction. `document_lines` keeps arrived, accepted and
   the reason, so a received invoice shows all three.
3. **Several pages, one invoice.** `document_pages` holds the pages after the first; the document
   keeps page one, so every earlier record stays a one-page invoice. Pages come in the upload or
   later through "add a page", at most `MAX_PAGES` (8). The same photo is never added twice, and
   pages are never added once the delivery is received. The reader sends every page in one
   request, in order. It gets 16,000 output tokens a page, up to 64,000. A reply cut off at that
   limit is refused rather than drafted short. Pages are served, exported, expired and erased with
   the first. The daily cap still counts readings, which are now invoices (PD-67 A).
4. **Single pieces, unless the business counts a group (C-73).** A counted item received by
   the case counts single pieces: every level of the notation multiplied (`10/5PK/2.70 FZ` is
   50). The item's own pieces per case counts instead when it is one of the case's readings,
   a run of the notation's levels from either end (`case_readings()`: 10, 5 or 50 for
   `10/5PK`); one the notation does not print is another supplier's case and is ignored. On
   the draft a new item's case is the reviewer's, and the quantity the page showed follows it
   unless the reviewer typed another; the next invoice reads the same way.

## Alternatives considered

- **Make items in a separate step before receiving:** the owner's purpose is that the person does
  not record products one by one; a first invoice is exactly when that hurts.
- **Every page as a row of `document_pages`, page one included:** cleaner, but needs a backfill
  and changes every reader of `documents.storage_key`. Page one stays on the document.
- **Merge one-page drafts that share a supplier and number (PD-67 B):** the reader would still
  read each page alone, and a misread supplier on one page would split the invoice.
- **Let an Employee make items when receiving:** widens `item.edit` silently. Their unmatched
  lines stay unticked for someone with item rights.

## Consequences

- Built 2026-12-04: the migration `a4c7e2f9b6d1` (additive), the review page, the routes
  (`POST /app/receiving/{id}/pages`, `?page=` on the image), and the tests in
  `tests/test_photo_draft.py`. A first invoice with an empty catalog is received in one pass.
- A counted item whose own case was set for another reason and happens to equal one of a
  notation's readings counts by it: the draft shows the quantity for the reviewer to verify.
- A new reader of a document's photo must read every page: `page_keys()` in
  `app/orchestration/receiving.py`, or `more_pages` beside `storage_key`.
- On hand-entered deliveries, discrepancy text now reads round amounts as numbers ("short 10
  each", not "1E+1").
