# Workflow UX audit (redesign Phase 4)

Date 2026-12-15. Read-only: no template, style, route, test or configuration was changed to
write it. It feeds the [design handoff](../roadmap/DESIGN_HANDOFF.md) for the visual redesign
([REDESIGN_BRIEF](../roadmap/REDESIGN_BRIEF.md), approved as C-90).

The [repository audit](UI_REDESIGN_REPOSITORY_AUDIT.md) asked how the frontend is built. This
audit asks one question of each workflow: **can the person finish the task quickly, confidently
and without mistakes?**

## How it was done

- **Evidence base [RUN].** Every page as each kind of person sees it, at commit `c155e96` (PR
  #84's head: FE-6 waves C–F and FE-7, the structure the redesign's step 1 starts from, C-92).
  It was captured by the parity harness (`tests/test_ui_parity.py`) with the real fonts loaded:
  - 127 pages: anonymous 12, Owner 72, Employee 38, founder 5;
  - each as a desktop (1280 px) and a phone (375 px) screenshot, plus the HTML the server sent;
  - in `var/design/handoff/parity/handoff-c155e96/<person>/<slug>.{desktop,phone}.png` (not in
    Git; `var/` is ignored).
  The data is the isolation test's two-business world, so lists are short and some figures are
  fixtures (`<date>` masks, plans without prices).
- **Who did what.** Five delegated read-only reviews, two workflows each, then a lead review:
  - **Re-checked against the code or a capture before inclusion:** REC-02, REC-03, RCV-01,
    INV-01, FLR-01, WST-06, EXP-04, MKT-01, SET-01, SET-04, SET-05, SET-06, ONB-03, DSH-01 and
    RCV-02. RCV-02's blank render could not be confirmed (see its row).
  - Other rows are the reviewers' readings of the cited files.
- **Limits.**
  - No real person was observed: pilots will test what this predicts.
  - Some pages were judged from their templates only, as each section says.
  - Screen readers are out of scope until after launch (C-91).
  - Tables in the capture hold one or two rows, so density problems are inferred from the
    markup.

| Tag | Meaning |
|---|---|
| **[RUN]** | Seen in a capture (file named) |
| **[CODE]** | Read in the template or route cited |
| **[DOC]** | Taken from a requirement, decision or workflow cited |
| **[OBS]** | Inference, not verified |

**Severity:**
- **High:** blocks the task or risks wrong data.
- **Medium:** slows or confuses.
- **Low:** polish.

**Kind:**
- **Visual, Copy, Navigation, Component:** inside the redesign.
- **Product scope:** needs its own decision (brief §1.2).
- **Defect:** a bug to fix outside the design.

---

## 1. Summary

### 1.1 Findings by workflow

| # | Workflow | WF | Findings | High | Redesign step (B-8) |
|---|---|---|---|---|---|
| 1 | Sign-up and onboarding | WF-01, WF-02 | 13 | 1 | 2 First run |
| 2 | Floor operations, Employee day | WF-23, WF-09, WF-11, WF-16 | 15 | 3 | 3 Floor |
| 3 | Receiving | WF-07, WF-08, WF-04 | 12 | 5 | 4 Receiving |
| 4 | Inventory management | WF-02, WF-03, WF-05, WF-13 | 13 | 3 | 2 (items), 5 (stock), Menu |
| 5 | Waste and adjustments | WF-18, WF-10, WF-26 | 11 | 2 | 3 Floor |
| 6 | Expiration | WF-14 | 12 | 3 | 3 Floor |
| 7 | Reordering | WF-20, WF-21 | 9 | 4 | 5 Owner |
| 8 | Reconciliation | WF-19, WF-27, WF-15, WF-28 | 14 | 4 | 3 (counts), 5 (exceptions) |
| 9 | Owner dashboard and analytics | WF-24 | 12 | 2 | 5 Owner |
| 10 | Marketing and settings | — | 21 | 5 | 6 Marketing, 7 Settings |
| | **Total** | | **132** | **32** | |

### 1.2 What recurs across workflows (the design system's work)

These ten patterns account for most findings. Solving each once, as a component or a rule, fixes
it on every page. That is why the handoff asks for the design system before any screen.

| # | Pattern | Findings | What the design system needs |
|---|---|---|---|
| P1 | **Navigation hides the work.** One flat strip of 20 links (Owner) or 15–17 (Employee) that scrolls sideways on a phone. "Inventory" opens the dashboard. Receiving and Deliveries are two links for one job. The POS connection cannot be reached from Settings | FLR-01, FLR-02, ONB-12, RCV-01, INV-01, ROR-09, SET-01, SET-03 | B-4 as approved: grouped navigation and the phone bar (Today, Receive, Count, Waste, More); one Receive area (B-5); Connections under Settings |
| P2 | **Tables lose their actions on a phone.** The action column (Dispose, the fix button, Save, Remove, Count) is the last column and scrolls off screen | REC-01, EXP-02, DSH-07, ROR-05, RCV-02, RCV-07, SET-04, INV-04 | A table variant whose rows become stacked cards below 720 px, with the action as a full-width button |
| P3 | **"Fix it" does not lead anywhere.** Seven exception kinds have no fix link, three link to the dashboard the person is on, and low-stock lands on the whole reorder list. Today's alerts are not links | REC-02, REC-03, ROR-08, FLR-03 | Every needs-attention row is a link to the record that fixes it (brief §4.5) |
| P4 | **Consequences unsaid.** Posting a delivery or a count does not say what will change. Removing a member, disconnecting Square and archiving a location happen on one tap with no confirmation | RCV-04, REC-06, FLR-08, EXP-05, SET-04, SET-05, SET-06, WST-10 | A "confirm with its consequence" pattern that works without JavaScript, as the deletion page already does; a destructive button style distinct from secondary |
| P5 | **The task is not first.** Setup cards, tuning forms, reader statistics or stat cards come before the list the person came for | DSH-01, ONB-05, ROR-01, RCV-08, EXP-03, WST-11, INV-05, SET-02 | The brief's screen order (header, needs attention, the work, history) enforced by the page layout |
| P6 | **Quantities and items are hard to enter.** No − / + control (B-7). Whole-catalogue selects with no search (UX-07). Free-text units (UX-08) | FLR-06, FLR-11, WST-01, WST-03, RCV-07, INV-03, INV-08, EXP-08 | The − / + quantity component; an item picker with search that works without JavaScript; a unit select |
| P7 | **One thing, several names.** Receive / Accept / Post / Apply; Stock on hand / Inventory value / Stock value; three names for a POS mismatch | RCV-05, DSH-05, REC-09, EXP-11, ONB-01 | A copy pass against PRODUCT_GLOSSARY in each step, with one verb per action |
| P8 | **Headers differ page to page.** Some pages use `page_header`, others a bare `<h1>` and their own back link | DSH-02, INV-13, REC-13, SET-08 | One header: title, location, one primary action, one back-link form |
| P9 | **Internal text leaks.** Email addresses as people, underscores in states, field keys in the audit, plan flags printed raw | FLR-04, ONB-11, RCV-05, SET-09 | Display names (`member_names()` exists) and labels for every state and key |
| P10 | **Colour says the wrong thing or too little.** Field borders 1.44:1 (WCAG 1.4.11 needs 3:1). "100%" coverage in vermilion reads as a warning. Vermilion is both the action and the problem | EXP-09, MKT-06; the colour comparison's F1–F3 | The refined tokens (handoff §2.4) |

### 1.3 Defects found (outside the design; each its own small fix)

| # | Defect | Evidence | Why it matters |
|---|---|---|---|
| D-1 | Expiring's "today" is UTC's date, not the location's business date | [CODE] `app/web/dashboard.py:271` (`datetime.now(UTC).date()`); used by `expiring.html:45` and `:225` (`min=` of the date field) | Breaks the "Today is `business_date()`" rule (ADR-0027). Near midnight a lot shows the wrong day left, and the date field refuses or allows the wrong day |
| D-2 | Exception fix links missing or wrong | [CODE] `app/web/exceptions.py:23-33`: 7 kinds have no link; `stale_count`, `negative_balance` and `batch_shortfall` link to `/app`; `pos_reconciliation_mismatch` ("Sync again") links to the sync history, which has no sync button | The dashboard's main promise, "each linking to its record" (ADR-0049), fails for most kinds |
| D-3 | Remove from team, Disconnect Square and Archive location post on one tap | [CODE] `team.html:71-72`, `connection.html:38`, `locations.html:52`: no `data-confirm`, no confirm step | A mis-tap ends a person's sessions or stops sales arriving |
| D-4 | The live landing page claims write-back to Square | [CODE] `marketing/landing.html:101`, `:108`, `:138`; meta text `:5`, `:9` | Contradicts C-34 and the Terms. Fixed 2026-12-27 (RD-6, C-125) |
| D-5 | The checkout hand-off prints "30 days" | [CODE] `auth/to_checkout.html:6` | The trial length is a setting (ADR-0091). Fixed 2026-12-29 (RD-2, C-126): it names no number |
| D-6 | *To verify:* the invoice review's line table renders blank in the Employee phone capture | [RUN] `employee/app~receiving~2.phone.png` (the desktop capture shows the row) | It is probably the capture (the table is below the first screen), but if it is real, an Employee cannot receive from a phone. Check it during PR #84's invoice-review reload check |

D-2 and D-3 could also be done inside redesign steps 5 and 7. Step 7 may follow the first customer
(B-8), so D-3 is better fixed before it.

### 1.4 Product scope raised (not for the design; listed so nobody builds them by accident)

| Raised by | Idea | Why it is scope |
|---|---|---|
| FLR-05 | A blind count (hide the expected figure) | Changes what WF-09 shows; a counting-method decision |
| REC-06 | The count's variance total before posting | Computes a variance before the post: new read path |
| REC (recs) | A "needs review" queue linking count lines to exceptions | A new record or view |
| INV-03, WST-01 | Favourite items | Stored favourites are new data. A "recent" group read from existing entries is visual |
| INV-08 | More recipe rows without saving a version per row | Changes save behaviour |
| FLR-13 | Employees enter sales by default | PD-37 decided Manager and above, with the Owner's switch |
| WST-06 | An Employee override below zero | DR-08 |
| ROR-06 | Placing or logging an order from Reorder | WF-06, R1.1 (C-29, B-6) |
| EXP-07 | Markdown actions | R2 (WF-14) |
| DSH-09 | One page per report | New routes |
| SET-13 | Showing the two-step banner less often | Changes when a security prompt appears |

### 1.5 What the redesign must keep

Each workflow lists its own. Across all of them:
- Honest wording: "Nothing here changes a quantity", "nothing is in stock until it is posted",
  "Sales since then may be missing, not zero", "estimated at today's costs".
- Previews before anything is applied to the past: sales source, reprocessing, recipe
  backdating.
- Money only for `inventory.view_costs`, everywhere checked.
- Per-item saves that survive an interrupted count.
- Colour plus words on every status pill (UX-06).
- Named controls (`aria-label`s naming the row), from T4.13.
- The deletion page's pattern: password, window, export link, "Keep the business".

---

## 2. Sign-up and onboarding (WF-01, WF-02; ONB)

**Who and objective.** An Owner creates a workspace and reaches a first counted stock. An
invited Employee sets a password and lands on `/app/floor`.

**Path today.**
1. `/signup`: business name, email, password, terms, "Create workspace".
2. A plan chosen on `/pricing` passes through `auth/to_checkout.html`, which submits itself to
   Stripe. Without a plan the person lands on `/app` (`app/web/auth.py:124-130`).
3. `/app` stacks the unverified-email notice, the two-step banner, step 0 ("How do you take
   payments today?") and the 9–10-step "Getting set up" checklist above the dashboard
   (`dashboard.html:7-33`).
4. A Standalone owner goes from there to: a location, items (import or quick add), the opening
   count. About 6 pages to a first count, each started from the checklist again.
5. An Employee accepts an invitation (one page, a password) and lands on `/app/floor`.

| ID | Aspect | Finding | Evidence | Sev | Kind |
|---|---|---|---|---|---|
| ONB-01 | Consistency | The sign-up subtitle says "then connect Square", although the product runs without a POS and the next screen asks how they take payments | [CODE] `signup.html:8`; [DOC] brief §2.2 | Medium | Copy |
| ONB-02 | Friction | Sign-up never says what happens next: an email to confirm, the trial, whether a card is needed | [CODE] `signup.html`, `auth.py:121` | Medium | Copy |
| ONB-03 | Consistency | Pricing says "30 days free, no card"; choosing a plan goes straight to Stripe Checkout. Whether Checkout asks for a card is not said on either page. "30" is typed in, not read from the setting (D-5) | [CODE] `to_checkout.html:6`, `pricing.html:5`, `auth.py:124-130` | Medium | Copy (the owner confirms what Checkout asks) |
| ONB-04 | Friction | The hand-off page submits itself by script, so "Skip for now" is barely readable; no "taking you to Stripe" state | [CODE] `to_checkout.html:12-14` | Medium | Visual |
| ONB-05 | Hierarchy | On a first run the page title and actions sit about 800 px down, below notices, step 0 and the checklist (same as DSH-01) | [RUN] `owner/app@location=2.desktop.png`; [CODE] `dashboard.html:7-35` | High | Visual |
| ONB-06 | Friction | Step 0 decides how sales arrive but is a separate card outside the checklist, with an always-visible "Which POS?" field and a small Continue | [CODE] `dashboard.html:7-16` | Medium | Component |
| ONB-07 | Hierarchy | The checklist has no "next" step: every open row looks equal, Skip is as prominent as the step, and done steps are struck through as if cancelled | [CODE] `dashboard.html:23-32` | Medium | Component |
| ONB-08 | Friction | Steps do not return to the checklist (the opening count and quick add end with "← Dashboard"). "Count your stock" comes after Alerts and Recipes | [CODE] `app/onboarding.py` (`checklist()`), `opening_count.html:6` | Medium | Navigation |
| ONB-09 | Accessibility | The opening count is a three-column table at 375 px with `size=7` inputs and no 44 px sizing; the checklist's Skip buttons are small | [CODE] `opening_count.html:21-35`, `dashboard.html:29` | Medium | Component |
| ONB-10 | Copy | The verification notice says it is needed "to read invoices and connect your POS"; a Standalone owner cannot tell whether it concerns them, and inviting the team silently needs it | [CODE] `partials/shared/session_notices.html:6-12`, `team.html:35` | Medium | Copy |
| ONB-11 | Hierarchy | On a shared device the Employee's first screen leads with "Who's working?" as a vermilion button, above the tasks, listing email addresses | [RUN] `employee/app~floor.phone.png`; [CODE] `floor.html:9-19` | Medium | Visual |
| ONB-12 | Friction | The Employee's phone gets the sideways strip of 15 links (P1) | [RUN] `employee/app~floor.phone.png`; [DOC] brief §2.3 | Medium | Navigation |
| ONB-13 | Consistency | The password rule is a hint on sign-up but only a browser message elsewhere; no show-password; the two-step field says "6-digit code" but accepts a recovery code without saying so | [CODE] `signup.html:19`, `mfa_challenge.html:10` | Low | Copy |

**Recommendations** (ONB-01 to ONB-09 and ONB-13 were answered in RD-2, 2026-12-29; ONB-04 by a choice in place of a
page that sends itself, C-126. ONB-10 and ONB-12 were in RD-1; ONB-11 waits for RD-3).
- **ONB-01–03:** one honest sign-up line: the trial length read from the setting, whether a card is
  needed, with or without a POS. Use the same words on pricing, sign-up and the hand-off.
- **ONB-04:** a visible "Taking you to Stripe…" state and a Skip that says what skipping means.
  Without JavaScript the button still works.
- **ONB-05–07:**
  - The first-run header is the title plus one "Next: …" card for the first open step, with the
    list collapsed beneath it.
  - Step 0 becomes step 1 of the same list.
  - The POS-name field appears only for "a POS you don't support".
- **ONB-08:** each step ends with a link back to "Getting set up" (brief §4.5: the next step is a
  link).
- **ONB-09:** count rows as stacked cards on a phone, with 44 px fields and the − / + component.
- **ONB-10:** "Confirm your email to invite your team and read invoices", as a quiet banner.
- **ONB-11, ONB-12:**
  - Tasks come first on Today; the person picker becomes "Working as: Eve · Change".
  - Names come from `member_names()`.
  - The phone bar replaces the strip (B-4).

**Keep.**
- Short auth pages with one action each.
- "Nothing is added until you have seen every row" on import.
- Every step skippable and computed from records.
- Login errors that reveal nothing.

---

## 3. Floor operations and the Employee's day (WF-23, WF-09, WF-11, WF-16, daily sales; FLR)

**Who and objective.** An Employee (or Manager) on a 375 px phone or a shared tablet runs the
day: see what needs attention, receive, make a batch, log waste, count, and enter usage and
sales.
- WF-23 asks for every task within two taps of home, no costs, a "who is working" picker and
  large targets [DOC].
- Usage and daily sales have no Employee capture: Employees lack `sales.record` by default
  (PD-37). Those two pages were judged from templates.

**Path today.**
1. **Today** (`/app/floor`): the person picker on shared devices, "Needs attention", then up to
   five task tiles (Receive, Make a batch, Log waste, Expiring, Count) (`app/web/floor.py:37-45`).
2. **Count:** Counts, then the start form (a scope and three selects), then the session. One form
   and Save per item, then Post count. About 4 taps plus one per item.
3. **Production:** pick an item, then the proposal page. "Times the recipe" needs its own Update.
   Then "Record it". At least 4 taps.
4. **Usage and daily sales:** row forms and a table of size fields (Manager flows by default).

| ID | Aspect | Finding | Evidence | Sev | Kind |
|---|---|---|---|---|---|
| FLR-01 | Hierarchy | 15 links in a strip that scrolls sideways at 375 px. Only Today, Inventory, Items, Products and a clipped "Sca" show; Receiving, Counts and Waste are off screen. Managerial pages (Products, Reorder, Suppliers, Exceptions) are in it | [RUN] `employee/app~floor.phone.png`; [CODE] `partials/app/nav.html:4-24`, `surfaces/app.css:62` | High | Navigation |
| FLR-02 | Hierarchy | Receiving and Deliveries are two links; Today's "Receive a delivery" opens `/app/deliveries`, not the photo route | [CODE] `floor.py:38`, `nav.html:9-10` | Medium | Navigation |
| FLR-03 | Hierarchy | Today leads with the picker. "Needs attention" is a bare list: not links, no severity, no "N expiring today", no action. WF-23 puts alerts on top and expiry first | [RUN] `employee/app~floor.phone.png`; [CODE] `floor.html:20-25`, `floor.py:75`; [DOC] WF-23 step 2 | High | Visual |
| FLR-04 | Copy | The picker lists email addresses as people; a silent default can name the wrong person on a record | [RUN] same; [CODE] `floor.html:12-15` | Medium | Copy |
| FLR-05 | Friction | Each count item is a card about 330 px tall (Counted, Unit, Reason, Save); 20 items is a long scroll and "0 of N" progress is only at the bottom. The expected figure shows before counting | [RUN] `employee/app~counts~2.phone.png`; [CODE] `count_session.html:23-58` | High | Component (hiding the expected figure is Product scope, §1.4) |
| FLR-06 | Friction | Count fields are bare text with no − / + (B-7). Unit and Reason selects give three controls where one is usually needed; a packaged item has four fields | [RUN] same (protein bars card); [CODE] `count_session.html:30-47`; [DOC] UX-08 | Medium | Component |
| FLR-07 | Friction | "Start a count" shows the Category, Area and Item selects together, each "Pick one", though only the one matching the scope applies | [RUN] `employee/app~counts.phone.png`; [CODE] `counts.html:19-36` | Medium | Visual |
| FLR-08 | Friction | "Post count" ("cannot be undone") looks like "Save count"; nothing warns that items are uncounted, and 0 of 2 can be posted | [RUN] `employee/app~counts~2.phone.png`; [CODE] `count_session.html:57-61` | Medium | Visual |
| FLR-09 | Friction | Production's multiplier updates through its own GET form: change it, press "Record it", and the change is ignored. "Made" can be left empty; short inputs show as small text | [CODE] `production.html:25-30`, `:50-53`, `:62` | Medium | Component |
| FLR-10 | Copy | The empty state tells an Employee to "Give one a recipe on its page", which they cannot do | [CODE] `production.html:63`; `permissions.py` (`_EMPLOYEE`) | Low | Copy |
| FLR-11 | Friction | Usage takes a free-text unit ("empty: its own") per row; the required reason is last | [CODE] `usage.html:15-30`; [DOC] UX-08 | Medium | Component |
| FLR-12 | Friction | Daily sales is one narrow field per size in a long table, no running total; "Mark closed" with a required reason sits under Save | [CODE] `sales_daily.html:36-66` | Medium | Component |
| FLR-13 | Navigation | The Owner's switch that lets Employees enter sales lives on the Sales page; WF-23 lists the day's sales as an Employee close task, but the default tiles hide it | [CODE] `sales_daily.html:69-77`, `floor.py:43-44`; [DOC] WF-23, PD-37 | Medium | Navigation (the default is Product scope) |
| FLR-14 | Accessibility | Scan works only with JavaScript; its result buttons wrap; Scan is fifth in the strip, clipped | [RUN] `employee/app~scan.phone.png`; [CODE] `scan.html:227-232` | Low | Navigation |
| FLR-15 | Visual | After "Save count" the page reloads; the only feedback is a small pill on the item | [CODE] `count_session.html:22`, `:28` | Low | Visual |

**Recommendations.**
- **FLR-01, FLR-02:** the phone bar (Today, Receive, Count, Waste, More). Expiring, Production
  and Scan go on Today; managerial pages go under More. Receive is one entry.
- **FLR-03, FLR-04:**
  - Today is alert-first: rows are links, ordered by urgency, with a line such as "N expiring
    today".
  - The picker becomes "Working as: Name · Change", showing names, not emails.
- **FLR-05, FLR-06, FLR-08:**
  - Compact count rows: name, one field with − / +, the unit select only when the item has more
    than one display unit, and the reason after a difference.
  - A sticky "N of M counted" bar holds "Post count", styled as the final, consequential action,
    with a warning when items are uncounted.
- **FLR-07:** show only the selector that matches the scope.
- **FLR-09, FLR-11, FLR-12:**
  - The multiplier and the yield in one form, with the planned yield as the value of "Made".
  - A unit select in place of free text.
  - A running total on daily sales.
- **FLR-10:** "Ask a Manager to add a recipe".

**Keep.**
- The tiles, each with a title and a one-line hint, 88 px high.
- The 48 px picker controls.
- The per-item save that loses nothing when a count is interrupted.
- No costs for Employees.
- Scan's "Nothing changes until you confirm it".
- The printable label after production.

---

## 4. Receiving (WF-07, WF-08, WF-04; RCV)

**Who and objective.** An Owner or Employee (who holds `receiving.record` and `receiving.post`,
PD-19) turns what is on the truck into stock correctly, flags what is wrong, and knows what
changed.

**Path today.**
1. **Photo:** `/app/receiving` (location, kind, files, "Upload and read"). The review page reloads
   every 4 s while reading. Per line: tick, item, Invoiced, Arrived, Kept, reason, best-before.
   Then "Receive ticked lines".
2. **By hand:** `/app/deliveries`, "Start a delivery", then one "Add the line" form per item, then
   "Post the delivery".
3. **Scanner:** `/app/scan`: scan, Receive, a quantity, Confirm. One item per screen.

Both paper paths take at least three pages; a 10-line delivery by hand is about 12 submits.

| ID | Aspect | Finding | Evidence | Sev | Kind |
|---|---|---|---|---|---|
| RCV-01 | Friction | Two nav links for one job; only a grey line on Deliveries points to Receiving, Receiving never mentions the by-hand route, and the scanner is a third, unmentioned route | [CODE] `deliveries.html:5`, `receiving.html:7`, `nav.html:9-10` | High | Navigation |
| RCV-02 | Friction | The review table has 8 columns in a sideways-scrolling box on a phone. In the Employee phone capture the box renders blank (D-6: to verify on a device) | [CODE] `receiving_review.html:229-232`, `components.css:15`; [RUN] `employee/app~receiving~2.phone.png` | High | Component |
| RCV-03 | Hierarchy | A mismatch is only red text under the item and a list at the top: no row state, no computed "short 2", "same" placeholders hide equal values, unmatched lines mixed in with matched ones | [CODE] `receiving_review.html:195-201`, `:292`, `:301-307`; [DOC] brief §7 rows 12, 15 | High | Component |
| RCV-04 | Copy | What posting does is small grey text under the button: not how many lines, which items, how much, or that it is permanent (a posted line is corrected only by reversal). Unticked lines are dropped silently | [CODE] `receiving_review.html:208`, `:332-338`, `delivery.html:66`; [DOC] brief §7 row 8, ADR-0062 | High | Copy |
| RCV-05 | Consistency | Receive/Kept on the review, Accepted/Post on a delivery, "applied", "needs review", "uploaded" and underscores in the lists; deliveries named "Delivery 7" | [CODE] `receiving_review.html:232`, `delivery.html:13`, `:66`, `deliveries.html:11-12`, `receiving.html:92-93` | Medium | Copy |
| RCV-06 | Friction | Drafts save per line but nothing says "saved, finish later"; invoice drafts and delivery drafts live in two lists; the review has no Save (RCV-FR-08) | [CODE] `delivery.html:7`, `:62`, `receiving_review.html:214` | Medium | Component |
| RCV-07 | Friction | By hand: 9 fields per line, free-text unit, an unsearchable select of the whole catalogue; a 900 px stack on a phone, and the draft table clips to three columns | [CODE] `delivery.html:46-62`; [RUN] `owner/app~deliveries~2.phone.png` | High | Component |
| RCV-08 | Hierarchy | `/app/receiving` opens with "How well the reader is doing" statistics; recent deliveries come last with no "needs action" summary | [CODE] `receiving.html:13-37`, `:73` | Medium | Visual |
| RCV-09 | Component | The upload card is three stacked native controls; nothing says a phone opens the camera | [CODE] `receiving.html:44-70`; [RUN] `employee/app~receiving.phone.png` | Medium | Component |
| RCV-10 | Component | "+ New item from this line" is an option inside the item select (clipped), with its fields in a closed `<details>` | [CODE] `receiving_review.html:259`, `:270-290`; [RUN] `owner/app~receiving~2.desktop.png` | Medium | Component |
| RCV-11 | Navigation | The scanner's receive (quantity, Confirm, "Received X. Now Y on hand") is good but tied to no delivery or supplier | [CODE] `scan.html:270-315` | Low | Navigation |
| RCV-12 | Hierarchy | A supplier's page puts a 12-field form above what they sell and their deliveries; deliveries show no matched or differing state | [CODE] `supplier.html:11-29`, `:99-109` | Medium | Visual |

**Recommendations.**
- **RCV-01, RCV-09:**
  - Receive is one tab with the photo and by-hand entries side by side (B-5), each saying when to
    use it: "Have the paper? Photograph it" and "No paper? Enter it".
  - The by-hand card links the scanner.
- **RCV-02, RCV-03:**
  - On a phone, review lines are cards.
  - Unmatched lines come first under "No match found".
  - Each row reads "Matches" or "Short 2" / "Over 1" in colour and words (UX-06). The colour of a
    differing row is F1 in the handoff.
  - Invoiced and Arrived are always shown as numbers.
- **RCV-04:** above "Post delivery": "N lines add to stock, M new items, K left out. Posting is
  permanent."
- **RCV-05:** one vocabulary: Invoiced, Arrived, Kept; one verb, "Post delivery"; "Delivery from
  <supplier>, <date>"; no underscores.
- **RCV-06:** the Pending tab holds both kinds of draft, with "Saved as a draft" copy. Autosave
  would be a new write path, so it is scope.
- **RCV-07:** the − / + component, a searchable item field, the unit defaulted from the item, and
  the optional fields collapsed.
- **RCV-08:** reader statistics move to the foot of the page, for the Owner only.
- **RCV-10:** "New item" becomes a visible button on the unmatched row.
- **RCV-12:** the supplier's edit form is collapsed; their last three deliveries are shown with
  status (B-5).

**Against the owner's notes (brief §7).**
- **Met today:** rows 8, 9, 10, 11, 13 and 14; row 15 partly (a select option).
- **B-5 must supply:** rows 1, 2 (the arc, behind `inventory.view_costs`), 12, 15 (the grouping)
  and 18.
- **Not part of it:** rows 3–6, 16 and 17.

**Keep.**
- Per-line `aria-label`s and `aria-describedby` for each problem.
- "The lines add up to / the invoice says", for cost viewers.
- "What this delivery changed in costs".
- The draft banner "nothing is in stock until it is posted".
- The idempotent post ("already received").

---

## 5. Inventory management (WF-02, WF-03, WF-05, WF-13; INV)

**Who and objective.** An Owner or Manager defines items, products and recipes and checks what
is on hand; Employees read. Item, product and recipe screens were judged from templates.

**Path today.**
1. "Inventory" (`/app`) is the dashboard; its Stock table is the last block.
2. "Items" (`/app/catalog`): an 8-control filter, then the items table.
3. An item's page (281 lines of template): details, locations, cost, packages, conversions,
   barcodes and deactivate, all on one page.
4. A recipe: Products, a product, a size's recipe, Edit, then Apply to past sales. That is 4–5
   pages.

| ID | Aspect | Finding | Evidence | Sev | Kind |
|---|---|---|---|---|---|
| INV-01 | Consistency | "Inventory" (the dashboard) and "Items" both list items with On hand and read as duplicates; the stock table sits about 2,000 px down on a phone | [CODE] `nav.html:6-7`, `dashboard.html:177-191`, `catalog.html:57-70`; [RUN] `owner/app@location=2.phone.png` | High | Navigation |
| INV-02 | Friction | The Items filter has 8 controls, about a screen and a half on a phone before any result; Supplier is free text | [CODE] `catalog.html:15-47`; [RUN] `owner/app~catalog@category=3.phone.png` | Medium | Component |
| INV-03 | Friction | Search is a box plus Show; the dashboard's stock table has none; no recent or favourite items (UX-07) | [CODE] `catalog.html:16-19`; [DOC] UX-07 | Medium | Component |
| INV-04 | Visual | Six columns; "Where" is a comma list; low and expiring pills in an unlabelled last column; no per-location on-hand, no value for cost viewers | [CODE] `catalog.html:57-70` | Medium | Visual |
| INV-05 | Hierarchy | The item page is one long scroll with every section at equal weight; history and "Adjust stock" are one small text line | [CODE] `catalog_item.html:67-70`, `:20-281` | High | Navigation |
| INV-06 | Consistency | Units are entered three ways (grouped "Counted in", the package unit, conversions grouped by raw dimension); add-item asks "Delivered as" and "Pack size", which repeat the Packages section | [CODE] `catalog_item.html:35-47`, `:224-229`, `:255-258`, `item_form.html:80-92`; [DOC] UX-08 | Medium | Component |
| INV-07 | Copy | A conversion is four fields across a sentence; "needs a conversion" on a package and the recipe-save error do not link to the form that fixes it | [CODE] `catalog_item.html:195-215`, `:249-266`, `recipe_edit.html:11`; [DOC] UX-05 | Medium | Copy |
| INV-08 | Friction | The recipe editor shows three blank rows; more means save, then edit again, which makes a version each time; each row is an unsearchable item select plus three fields | [CODE] `app/web/recipes.py:62` (`BLANK_ROWS = 3`), `recipe_edit.html:21-33` | High | Component (more rows per save is Product scope) |
| INV-09 | Visual | A recipe's version and start date are one grey line; Save gives no preview of when it takes effect; the versions table is at the bottom | [CODE] `recipe.html:7`, `:15-17`, `:78-92`, `recipe_edit.html:46-48` | Medium | Visual |
| INV-10 | Navigation | A recipe starts far from its item; "Sold without a recipe" on Products is the best path; finished goods have no entry point but the item type | [CODE] `catalog_item.html:15`, `product.html:29`, `products.html:46-56` | Medium | Navigation |
| INV-11 | Component | Product sizes are one row each (name, price, On sale, Save, Recipe, cost) that wraps unpredictably on a phone; no unsaved-change cue | [CODE] `product.html:20-34` | Medium | Component |
| INV-12 | Visual | Without costs, the item page shows no Cost heading and no hint that costs exist (correct gating) | [CODE] `catalog_item.html:152` | Low | Visual |
| INV-13 | Consistency | Items, Products and Categories use `page_header`; the item, history and recipe pages use their own back link and `<h1>` (P8) | [CODE] `catalog.html:9`, `catalog_item.html:7-12`, `stock_history.html:5-6` | Low | Visual |

**Recommendations.**
- **INV-01:** "Inventory" is stock at a location (the stock table as its first block); "Items" is
  the definitions; the dashboard is Today's job. Each page's lede says which.
- **INV-02, INV-03:**
  - Filters go behind a disclosure; search is always visible, and works without JavaScript.
  - Favourites are Product scope.
- **INV-04:** on-hand per location as stacked lines, one Status column, Value for cost viewers.
- **INV-05:**
  - Anchored sections on the item page (Stock, Details, Units, Cost).
  - History and Adjust become buttons by the title.
- **INV-06, INV-07:**
  - One unit-picker component, and one "Units and conversions" section with an example row.
  - "Needs a conversion" links to the form that fixes it.
- **INV-08:** the − / + component for amounts, and a searchable item field. More rows per save is
  Product scope.
- **INV-09:** a strip at the top, "Version N, in use since <date>", and "Takes effect: now /
  <date>" beside Save.
- **INV-10:** a Recipe action on item and size rows.

**Keep.**
- The "deactivated, never deleted" wording.
- The versions table with its "in use" pill.
- The "+ = an ingredient has no cost" convention.
- The "Sold without a recipe" list.
- Cost gating.

---

## 6. Waste and adjustments (WF-18, WF-10, WF-26; WST)

**Who and objective.** An Employee logs waste in seconds on a phone. A Manager adjusts stock,
voids waste, and reads the waste log.

**Path today.**
1. Waste (`/app/waste`): a list of every product size and item, then a form (How much, Unit,
   Why, Which batch, Note), then "Log waste".
2. After posting: back to the list, with "Waste logged. You can void it for 30 minutes." and a
   "Your recent waste" table.
3. Adjust: Items, an item, then the small "Adjust stock" link (3 pages from the navigation).

| ID | Aspect | Finding | Evidence | Sev | Kind |
|---|---|---|---|---|---|
| WST-01 | Friction | The picker is every active item and size with no search and nothing recent first; a 100-item business scrolls a long way (PERF-05 asks ≤ 3 taps) | [CODE] `waste.html:55-68`, `app/web/waste.py:77-95`; [DOC] UX-07, PERF-05 | High | Component |
| WST-02 | Friction | The reason is a select of about 12 ("Choose a reason"): two taps for the commonest reasons | [CODE] `waste.html:36-42`; [RUN] `employee/app~waste@item=3&location=2.phone.png` | Medium | Component |
| WST-03 | Friction | How much is a bare decimal field; Unit is a separate select below; no − / + (B-7) | [CODE] `waste.html:21-32`; [RUN] same | Medium | Component |
| WST-04 | Visual | "Which batch" always shows ("the one that expires soonest") though the default is almost always right | [CODE] `waste.html:44-52` | Low | Visual |
| WST-05 | Copy | Nothing about what is on hand before posting; after posting the notice does not repeat what was logged or what is left | [CODE] `waste.py:208-211`, `waste.html:75-97` | Medium | Copy |
| WST-06 | Copy | Below-zero refusal: "That is more than the recorded stock. Count it first, or ask a Manager." It names no item, quantity or stock. It arrives after a redirect at the top of the page, and what was typed is lost | [CODE] `waste.py:193-200`, `waste.html:6`; [DOC] UX-05, DR-08 | High | Copy |
| WST-07 | Copy | On an adjustment, someone without the override is not told who can allow it | [CODE] `stock_adjust.html:12`, `:40-46`, `app/adjustments.py:73-76` | Medium | Copy |
| WST-08 | Component | Voiding differs by place: a bare Void in the recent table for 30 minutes; in the log a typed reason beside each row; after 30 minutes an Employee sees no Void and no reason why | [CODE] `waste.html:86-92`, `waste_log.html:63-71`; [DOC] WF-18, WF-26 | Medium | Component |
| WST-09 | Navigation | Adjust is three pages deep and its "use those instead" pointers are not links | [CODE] `catalog_item.html:67`, `stock_adjust.html:6-8` | Medium | Navigation |
| WST-10 | Component | Add/Remove is a select defaulting to Remove; "Post adjustment" gives no "now N → after M" | [CODE] `stock_adjust.html:13-20`, `:49` | Medium | Component |
| WST-11 | Visual | The waste log opens with six filters; its summary cards come after the entries | [CODE] `waste_log.html:9-131` | Low | Visual |

**Recommendations.**
- **WST-01:** search and a "Recent" group at the top, read from the entries already shown.
  Stored favourites are Product scope.
- **WST-02:** the top reasons as 44 px radio chips, the rest under "More reasons". Plain radios
  work without JavaScript.
- **WST-03:** the − / + component, with the unit beside it.
- **WST-04:** the batch select only under "Choose a batch".
- **WST-05:**
  - Before posting: "On hand: N <unit>".
  - After posting: "Logged 3 each of X (spoilage). N left. Void until HH:MM."
  - Cost only with `inventory.view_costs`.
- **WST-06:** name the item, the quantity and the stock, keep what was typed, and show the
  message by the field. No Employee override (DR-08).
- **WST-07:** "Ask a Manager".
- **WST-08:** one Void control everywhere, opening one confirm step; the reason is asked after 30
  minutes; the 30-minute rule is stated in words.
- **WST-09:** Adjust on the item row and the history header; the pointers become links.
- **WST-10:** large Add and Remove choices, and "Now N → after M".
- **WST-11:** summary first.

**Keep.**
- Reasons required and kept by name.
- "Your recent waste" on the same page.
- "Voided. The stock is back."
- Void `aria-label`s that name the quantity and time.
- "Found short at counts".
- The adjustment form keeping its values on error.

---

## 7. Expiration (WF-14; EXP)

**Who and objective.** A Manager or Employee (who can dispose, date stock and remove a date)
sees what expires, uses it first, throws away what is past date, and dates stock that has none.

**Path today.**
1. Today's "Expiring" tile (no count on it).
2. `/app/expiring`: three stat cards, then the lots table (Item, Best before, On shelf, Won't
   sell in time, At cost, Do this, Dispose and Remove), a coverage card, "Date stock already on
   the shelf", and settings.
3. Dispose: one tap, a browser confirm, back to the page.

| ID | Aspect | Finding | Evidence | Sev | Kind |
|---|---|---|---|---|---|
| EXP-01 | Hierarchy | Lots are sorted by status then date but never grouped Today / Tomorrow / Later; urgency is a pill and a small "in 9 days" | [CODE] `expiring.html:92-98`, `:114-120`; [RUN] `employee/app~expiring@location=2.phone.png` | High | Visual |
| EXP-02 | Friction | On a phone the table shows Item, Best before, On shelf and "Won't sell…"; the action (Do this, Dispose, Remove) is off screen | [RUN] same; [CODE] `expiring.html:67-141`, `components.css:15` | High | Component |
| EXP-03 | Hierarchy | Three stat cards with long labels fill the first phone screen before any lot | [RUN] same; [CODE] `expiring.html:31-47` | Medium | Visual |
| EXP-04 | Consistency | "Today" here is UTC's date (D-1) | [CODE] `app/web/dashboard.py:271`, `expiring.html:45`, `:225` | Medium | Defect |
| EXP-05 | Component | Dispose and Remove are equal small secondary buttons side by side. The confirm is the browser's (JavaScript), names no item or quantity, and without JavaScript the form posts at once | [CODE] `expiring.html:127-136`, `components/actions.html:22-28` | High | Component |
| EXP-06 | Copy | "Disposed…" and "Dated…" notices name no item or quantity and link to no record | [CODE] `expiring.html:7`, `:15` | Medium | Copy |
| EXP-07 | Copy | The "Do this" pill names an action but is not a button; "Front & mark down" implies markdown (R2) | [CODE] `expiring.html:114-123`; [DOC] WF-14 | Medium | Copy |
| EXP-08 | Component | "Date stock already on the shelf" is a long form near the bottom, with a select of every item; there is no "Date it" on an undated row | [RUN] same; [CODE] `expiring.html:208-233` | Medium | Component |
| EXP-09 | Visual | Coverage "100%" is vermilion, which reads as a warning but means good; undated items offer only "Never expires" | [RUN] same; [CODE] `expiring.html:153`, `:172-201` | Low | Visual |
| EXP-10 | Navigation | A batch's page opens with a count form and has no Dispose; its six-column movement table clips at 375 px | [RUN] `employee/app~expiring~batches~2.phone.png`; [CODE] `batch.html:29-36`, `:45` | Medium | Navigation |
| EXP-11 | Copy | "Best before", "use by" and "sell by" for one idea; lot dates without a year | [CODE] `batch.html:13`, `expiring.html:73`, `:93` | Low | Copy |
| EXP-12 | Visual | For expired lots "On shelf" and "Won't sell" repeat one figure | [CODE] `expiring.html:100-106` | Low | Visual |

**Recommendations.**
- **EXP-01, EXP-02:**
  - Group lots as Today, Tomorrow, This week and Later, over the same sort.
  - On a phone each lot is a card: item, date, quantity, then its action.
- **EXP-03:** one summary line, with the lots first.
- **EXP-05, EXP-06:**
  - Dispose is styled as destructive and separate from Remove date.
  - The confirm step names the item and quantity, and works without JavaScript.
  - The notice afterwards says "Disposed 6 each of X, logged as waste" and links to the record.
- **EXP-07:** wording that matches R1's actions (use first, dispose, count).
- **EXP-08:** "Date it" on each undated line, keeping the form as a fallback.
- **EXP-09, EXP-11:** a calm colour for good states, and one date word.
- **EXP-10:** Dispose on the batch page, and a compact movement list.

**Keep.**
- Ordering by urgency, then date.
- Pills in colour plus text.
- "The stock level does not change" when dating.
- "Never expires", which keeps coverage honest.
- The batch's full movement history and its label card.
- Lot-named `aria-label`s on Dispose and Remove.

---

## 8. Reordering (WF-20, WF-21; ROR)

**Who and objective.** An Owner or Manager (`reorder.view`) knows what to order, from whom, how
much, and by when.

**Path today.**
1. A low-stock exception's "Reorder it" opens the whole `/app/reorder`. Out of stock opens
   `/app/receiving`.
2. Reorder: a three-field tuning form, then one table per supplier.
3. Acting means calling or emailing the supplier from memory, or the CSV.

| ID | Aspect | Finding | Evidence | Sev | Kind |
|---|---|---|---|---|---|
| ROR-01 | Hierarchy | The tuning form comes first; the list is below; "Order by <date>" is small muted text on the group and repeated on every row | [CODE] `reorder.html:85-95`, `:106-107`, `:118` | High | Visual |
| ROR-02 | Copy | "Why this number" prints the whole formula; whether it comes from sales or from counts is a muted note at the bottom of the cell | [CODE] `reorder.html:127-135`, `app/transform/reorder.py:136-153` | High | Copy |
| ROR-03 | Navigation | "No supplier set" has no way to set one; "set a reorder point or record use" links nowhere | [RUN] `owner/app~reorder@location=2.desktop.png`; [CODE] `reorder.html:106`, `:125` | High | Navigation |
| ROR-04 | Component | "Count first" replaces the quantity as a pill, with no link to count the item | [CODE] `reorder.html:123`, `:128`; [DOC] AC-ROR-03 | Medium | Component |
| ROR-05 | Friction | On a phone the five-column table clips ("Count fir…"); the item cell stacks four lines of small text | [RUN] `employee/app~reorder@location=2.phone.png` | High | Component |
| ROR-06 | Friction | The list ends at "Nothing is ordered for you"; the supplier's phone, email and ordering method are on another page; the CSV needs `data.export` | [CODE] `reorder.html:77-82`, `supplier.html:13-21` | Medium | Visual (placing an order is Product scope, R1.1) |
| ROR-07 | Navigation | The dashboard's stock table has its own Order and Reorder-at columns with no link to Reorder | [CODE] `dashboard.html:185-208` | Medium | Navigation |
| ROR-08 | Navigation | The low-stock link carries neither the item nor the location (D-2) | [CODE] `app/web/exceptions.py:23-26` | Medium | Navigation |
| ROR-09 | Navigation | Reorder and Suppliers sit in the strip's clipped end; B-4 must say which group holds Reorder | [CODE] `nav.html:20-21`; [DOC] brief §4.3 (Review) | Low | Navigation |

**Recommendations.**
- **ROR-01:** the list first. Each supplier is a block: name, "Order by <date>", number of items,
  then rows of "Order N" with packs. The tuning form becomes a collapsed "Adjust assumptions".
- **ROR-02:** a tag first ("Based on sales", or "Based on counts: sales incomplete"), with the
  formula one tap away (AC-ROR-02).
- **ROR-03:** the group heading links to the supplier; "Set a supplier on the item" links to the
  item.
- **ROR-04:** "Count" links to that item's count.
- **ROR-05:** cards on a phone: item, order quantity, basis tag.
- **ROR-06:** the supplier's phone, email and ordering method on its block. Anything that places
  or logs an order is WF-06, R1.1.
- **ROR-07, ROR-08:** dashboard rows and low-stock exceptions link to the supplier group, with
  the item as a link parameter.

**Keep.**
- "Nothing is ordered for you" (AC-ROR-05).
- Whole packs ("N × case").
- "Count first" for negative or never-counted stock.
- Suppliers soonest first.
- The honest "sales are incomplete" note.
- The CSV.

---

## 9. Reconciliation (WF-19, WF-27, WF-15 reconciliation, WF-28; REC)

**Who and objective.** An Owner or Manager finds out what is wrong with counts, stock or POS
totals, sees what it costs, fixes the cause or dismisses it with a reason, and sees it close.
Mappings, reports and the remaining pages were judged from templates.

**Path today.**
1. Counts: a five-field start form, a card per item, then Post.
2. The posted count shows stat cards and a variance table.
3. Exceptions, from the dashboard or `/app/exceptions`: a fix button, or dismiss with a reason.
4. For a POS: the dashboard's sales status, then the connection, sync history, mappings and
   the reprocessing preview.

| ID | Aspect | Finding | Evidence | Sev | Kind |
|---|---|---|---|---|---|
| REC-01 | Friction | On a phone the exceptions table shows Severity and What; the fix button, Acknowledge and the dismiss field are off screen | [RUN] `owner/app~exceptions.phone.png`; [CODE] `exceptions.html:21-60` | High | Component |
| REC-02 | Navigation | Seven kinds (`count_variance_high`, `unmapped_product`, `receiving_discrepancy`, `missing_cost`, `sales_missing`, `conversion_missing`, `sales_source_overlap`) have a fix label but no link: grey text on the list, the list itself from the dashboard (D-2) | [CODE] `app/web/exceptions.py:23-33`, `exceptions.html:47`, `dashboard.html:93` | High | Navigation |
| REC-03 | Navigation | "Count the item" (`stale_count`, `negative_balance`, `batch_shortfall`) links to `/app`; "Sync again" links to sync history, which has no sync button (D-2) | [CODE] `app/web/exceptions.py:23-33` | High | Navigation |
| REC-04 | Copy | After posting, "To review" and its pills are not links, no next step is offered, and the thresholds ($25 or 20 %) are not stated | [CODE] `count_session.html:70-90`, `app/transform/counts.py:84-98` | Medium | Copy |
| REC-05 | Visual | The posted variance table gives a zero row the weight of a $40 short; not sorted by money; the sign is only in text | [CODE] `count_session.html:78-90` | Medium | Visual |
| REC-06 | Copy | "Post count" says it cannot be undone but not how many items differ; the variance appears only afterwards | [CODE] `count_session.html:56-62` | High | Copy (a pre-post total is Product scope) |
| REC-07 | Component | The start form asks for Category, Area and Item whatever the scope (same as FLR-07) | [RUN] `owner/app~counts.desktop.png`; [CODE] `counts.html:13-37` | Medium | Component |
| REC-08 | Visual | Dismiss (with its required reason) sits beside Fix with equal weight; resolution shows only as grey text in a "Closed" view | [CODE] `exceptions.html:10-12`, `:50-58` | Medium | Visual |
| REC-09 | Copy | One condition, three names: "POS totals differ", "Sync again", "Sync failed"; "Square" in one place, "POS" in another | [CODE] `app/transform/exceptions.py:44-47`, `_sales_status.html:6-25` | Medium | Copy |
| REC-10 | Visual | Sales status: critical and stale are notices, failing and behind are small red text, ok is muted; one paragraph per location in the header | [CODE] `_sales_status.html:5-27` | Medium | Visual |
| REC-11 | Component | Mapping is a select and Save per row; "Reprocess its sales" appears only afterwards; tables have no `table-wrap` | [CODE] `mappings.html:14-40` | Medium | Component |
| REC-12 | Component | The reprocess preview is a good pattern, but Preview and Reprocess are separate steps that can drift if the date changes | [CODE] `mapping_reprocess.html:11-30` | Low | Component |
| REC-13 | Consistency | Connection and sync history use bare tables and a bare `<h1>`; "← Inventory" goes to `/app` | [CODE] `connection.html:5-8`, `sync_history.html:5-12` | Low | Visual |
| REC-14 | Accessibility | The dismiss field has a placeholder and an `aria-label` but no visible label, in a narrow cell with two buttons | [CODE] `exceptions.html:51-57` | Low | Component |

**Recommendations.**
- **REC-01:** on a phone each exception is a card: severity, label and subject, location, money
  at stake, a full-width fix button, and "Dismiss" as a disclosure.
- **REC-02, REC-03:** every kind's fix lands on its record: the count, `/app/mappings`, the
  delivery, the item, `/app/sales/daily`. "Count the item" opens a count of that item if a
  route accepts one; if not, the entry point is scope.
- **REC-04, REC-05:**
  - The posted count leads with the lines to review, sorted by money, signed, and linked to
    their exceptions.
  - The thresholds are stated.
- **REC-07:** only the selector that matches the scope.
- **REC-08, REC-14:**
  - Dismiss is secondary, its reason a labelled disclosure.
  - A closed section shows how each exception ended: fixed, resolved on its own, or dismissed
    with a reason.
- **REC-09, REC-10:**
  - One name per condition.
  - The provider is named.
  - Stale and failing get the same notice as critical.
  - Every location's feed is shown in one block.
- **REC-11–REC-13:** wrapped tables, `page_header`, and Reprocess in the row where the mapping is
  saved.

**Keep.**
- "Nothing here changes a quantity".
- The reprocessing preview.
- "Sales since then may be missing, not zero".
- Money gated on every exception and count figure.
- Per-item count cards with their "counted" pill.

---

## 10. Owner dashboard and analytics (WF-24; DSH)

**Who and objective.** An Owner opens the app and knows whether anything is wrong, what it
costs, and where to go.

**Path today.**
1. `/app`: the onboarding card, step 0, the title with the sales status and three buttons, a
   completeness warning, "Needs attention", the period form, six stat cards, then a 10-column
   stock table with a count field per row.
2. Reports (one period form, about nine tables), the weekly summary, valuation, health and
   promotions.
3. Sales import and its review.
4. Exports.

| ID | Aspect | Finding | Evidence | Sev | Kind |
|---|---|---|---|---|---|
| DSH-01 | Hierarchy | The page does not answer "is anything wrong" first: Needs attention starts about 940 px down on desktop, further on a phone (with ONB-05) | [RUN] `owner/app@location=2.desktop.png`, `.phone.png`; [CODE] `dashboard.html:7-34`, `:69-95` | High | Visual |
| DSH-02 | Consistency | The `<h1>` is the business name without a location; the actions are Sync now, Receive delivery and Add item with no primary; `page_header` not used | [CODE] `dashboard.html:49-64`; [DOC] brief §4.5 | Medium | Visual |
| DSH-03 | Component | The period form is a full card: four stacked fields on a phone; the dates show whatever the period is; nothing applies until Show | [RUN] `owner/app@location=2.phone.png`; [CODE] `dashboard.html:97-123` | Medium | Component |
| DSH-04 | Visual | Six equal stat cards; a zero has the weight of "May expire unsold $19.20"; one per row on a phone | [RUN] same; [CODE] `dashboard.html:125-171` | Medium | Visual |
| DSH-05 | Copy | One figure, several names: Stock on hand / Inventory value / Stock value; Count variance / Found short / over; May expire unsold / Money at risk / At risk; Needs attention / Open exceptions | [CODE] `dashboard.html:127`, `:152`, `valuation.html:6`, `report.html:7`, `:17`, `reports.html:132` | Medium | Copy |
| DSH-06 | Copy | Dimension cards show a bare "count" pill and a number without saying what is counted | [RUN] `owner/app@location=2.desktop.png`; [CODE] `dashboard.html:163-169` | Medium | Copy |
| DSH-07 | Component | The stock table's 10 columns: on a phone Status, Cover, Value and the count field are off screen | [RUN] `owner/app@location=2.phone.png`; [CODE] `dashboard.html:182-235` | High | Component |
| DSH-08 | Copy | Incomplete sales are flagged in a notice and two column headers, not on the stat cards that depend on them, and never with how many days are missing | [CODE] `dashboard.html:66`, `:186-187`, `_sales_status.html:23-25` | Medium | Copy |
| DSH-09 | Navigation | Reports is one long page of about nine wide tables with no contents | [CODE] `reports.html:41-171` | Medium | Navigation (one page per report is Product scope) |
| DSH-10 | Copy | Estimates are labelled on margins and expiry in reports but not on the dashboard's "May expire unsold" or on Promotions' "at risk" | [CODE] `reports.html:89`, `:150`, `dashboard.html:135-160` | Medium | Copy |
| DSH-11 | Visual | Valuation's "items without a cost" is a red run-on list that becomes the page when there are many | [CODE] `valuation.html:32-34` | Low | Visual |
| DSH-12 | Consistency | Health has no link from the dashboard; the sales-import review uses a bare `<h1>` unlike its list page | [CODE] `health.html`, `sales_import_review.html:5-8` | Low | Navigation |

**Recommendations.**
- **DSH-01, DSH-02:**
  - Directly under a `page_header` come Needs attention and the period's money. The header holds
    the business, the location and one primary action.
  - Setup collapses to one "Getting set up" strip.
  - Sync now becomes secondary.
- **DSH-03:** one row: a segmented Today / 7 days / 30 days, with "Custom" opening the dates.
- **DSH-04:** at most three lead figures (money at stake, waste, expiring), the rest smaller; two
  columns on a phone.
- **DSH-05, DSH-10:** one name per figure across the dashboard, reports, the weekly email and CSV
  titles; "estimated" wherever today's costs are used.
- **DSH-06:** words: "Items counted by each".
- **DSH-07:** stacked rows on a phone: item, on hand against reorder point, status, the count
  field and Save, at 44 px.
- **DSH-08:** "2 days of sales missing" beside each affected figure.
- **DSH-09:** a contents list at the top of Reports.

**Keep.**
- Needs attention ordered by severity, with "money at stake" gated.
- "In each location's own business days".
- "Covered N of M expected days" and the origin labels.
- "Estimated at today's costs".
- "On hand is the ledger balance".
- A CSV link on every report table.
- The sales-import preview and "importing again changes nothing".

---

## 11. Marketing and settings (MKT, SET)

**Who and objective.**
- **Marketing:** a visitor decides whether to try Vontry, or checks the legal and support pages.
  B-3 replaces the landing page with the v3 comps and rewrites its copy, so the landing findings
  are what that design must fix.
- **Settings:** an Owner finds and changes one setting, and does the dangerous things (deletion,
  disconnecting, removing someone) without mistakes.
- Sub-processors, privacy, support and the 402 page were judged from templates.

**Path today (settings).**
- `/app/settings` is one scrolling page: email preferences, the business form, password, two-step
  sign-in, sessions, history, export, deletion and billing.
- It links out to the business settings, alerts, locations, team, subscription, audit, exports,
  deletion and two-step pages.
- The POS connection, sync history and mappings are not linked from it.

| ID | Aspect | Finding | Evidence | Sev | Kind |
|---|---|---|---|---|---|
| MKT-01 | Consistency | The landing page claims write-back: "Square stays the source of truth", "Write back", "push corrections back" (D-4) | [CODE] `marketing/landing.html:101`, `:108`, `:138`; [DOC] C-34, brief §2.2 | High | Copy |
| MKT-02 | Copy | The meta and share text still say "connects to Square", "keeps Square in step" | [CODE] `landing.html:5`, `:9` | Medium | Copy |
| MKT-03 | Copy | In the capture both plans read "Price announced at launch" (the test data sets no price). The page must be designed for both states; prices come from the catalogue (DR-36) | [RUN] `anonymous/pricing.desktop.png`; [CODE] `pricing.html:14` | Low | Copy |
| MKT-04 | Navigation | The header has Pricing, Log in and Start free only; Support and legal are footer-only; the phone landing page is about 7,100 px long | [CODE] `partials/marketing/nav.html`; [RUN] `anonymous/index.phone.png` | Medium | Navigation |
| MKT-05 | Copy | Nothing helps a visitor choose between Standalone and Complete (a café with a POS and one site cannot tell) | [RUN] `anonymous/pricing.desktop.png`; [CODE] `pricing.html:15`, `:29-33` | Medium | Copy |
| MKT-06 | Visual | Pricing, FAQ and legal text is small and muted; muted on paper passes AA by 0.06 | [DOC] brief §2.1 | Low | Visual |
| MKT-07 | Component | Terms (342 lines) and privacy (203) are single cards of small text with no contents; the "Draft, not in effect" banner reads as the contract just ticked | [CODE] `terms.html:5-9`; legal text is T4.12's | Medium | Component |
| MKT-08 | Copy | Support is email only; its "do it yourself" links open `/app` pages a visitor cannot reach | [CODE] `support.html:13-19` | Low | Copy |
| SET-01 | Navigation | Connection, sync history and mappings are not linked from Settings; reconnecting or disconnecting means finding the dashboard's status line | [CODE] `settings.html` (no `/app/connection`); links only in `dashboard.html`, `_sales_status.html`, `mappings.html` | High | Navigation |
| SET-02 | Hierarchy | `/app/settings` mixes the person's settings (email, password, two-step, sessions) with the business's (name, history, export, deletion, billing) in one 2,500 px column with no sub-navigation | [RUN] `owner/app~settings.desktop.png`; [CODE] `settings.html:14-16` | High | Navigation |
| SET-03 | Navigation | Two business forms: the Settings page has one, and `/app/settings/business` points back to it | [CODE] `settings.html:44-61`, `business_settings.html:9` | Medium | Navigation |
| SET-04 | Component | "Remove from team" is a small secondary button inside "Change", with no confirmation and no word that the person's sessions end; off screen on a phone (D-3) | [CODE] `team.html:71-72`; [RUN] `owner/app~team.phone.png` | High | Component |
| SET-05 | Component | "Disconnect Square" is a small secondary button with no confirmation; its consequence is explained beneath it (D-3) | [CODE] `connection.html:38`, `:45` | High | Component |
| SET-06 | Component | Archive location is one tap in a row, equal to Restore, with no consequence beside it (D-3) | [CODE] `locations.html:52` | Medium | Component |
| SET-07 | Visual | The deletion card has no heading and sits between "Your data" and Billing; Billing, opened often, is last | [RUN] `owner/app~settings.desktop.png`; [CODE] `settings.html:104-111` | Medium | Visual |
| SET-08 | Consistency | Back links read "← Your settings", "← Settings", "← Inventory"; headers vary (P8) | [CODE] `alert_settings.html:8`, `mfa.html:6`, `connection.html:7`, `location_form.html:7` | Low | Component |
| SET-09 | Copy | Plan flags printed raw (`flag.replace("_", " ")`), audit rows show field keys, the 402 page prints the refusal verbatim and offers "See the plans" to a role that cannot buy | [CODE] `subscription.html:41`, `audit.html:43`, `not_entitled.html:7-9` | Medium | Copy |
| SET-10 | Copy | Billing success's next step is vague and links to the dashboard | [CODE] `billing_success.html:9-10` | Low | Copy |
| SET-11 | Component | Sales source: Preview, then "Switch from <date>" is a good safeguard, but two submits of different weight and a dense bullet block | [CODE] `sales_source.html:10-47` | Low | Component |
| SET-12 | Visual | Alert settings puts three inputs in one row at 375 px [OBS]; the read-only "who receives what" table looks editable | [CODE] `alert_settings.html:16-23`, `:29` | Low | Visual |
| SET-13 | Visual | Turning two-step off is a plain card equal to "New recovery codes"; the "Turn it on" banner shows on every page | [CODE] `mfa.html:30-52`, `session_notices.html:15-20` | Low | Visual (its frequency is Product scope) |

**Recommendations** (MKT-01 to MKT-08 were answered in RD-6, 2026-12-27).
- **MKT-01, MKT-02:** the new landing copy describes Connected and Standalone, reads from the POS,
  and writes nothing back; the meta text likewise (B-3).
- **MKT-03, MKT-05:** prices from the catalogue, a line on which plan suits whom, and whether a
  card is needed.
- **MKT-04, MKT-07, MKT-08:** Support and legal reachable from a phone menu; a contents list on
  long legal pages with their text unchanged (T4.12); a short "common questions" block on
  Support.
- **SET-01–SET-03:** a Settings hub grouped as You, Business, Connections (POS, sync history,
  mappings), Billing and data, and a Danger zone, each a card with one line and a link. The
  business form lives in one place.
- **SET-04–SET-06:**
  - Dangerous actions sit in a labelled block, with a confirm step that states the consequence
    and works without JavaScript, as the deletion page does.
  - The team becomes a card list on a phone.
- **SET-07, SET-08:** Billing before the Danger zone; one header and one "← Settings".
- **SET-09, SET-10:**
  - Human labels for plan features and audit fields.
  - The 402 page names the plan needed and who can change it.
  - Billing success links to the real next step.

**Keep.**
- The deletion page.
- Preview-then-switch for the sales source.
- The audit's "Nothing here can be edited or removed" and its filters.
- "Shown only this time" on recovery codes.
- "Never send a password" on Support.
- The sub-processors table with its notice period.
- Plans read from the catalogue.
- The read-only and verification banners.
