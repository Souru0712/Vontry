# Visual redesign brief (before the first customer)

Date 2026-12-11. **Approved 2026-12-11** with all eight recommended decisions (C-90, PD-84;
[§9](#9-decisions-for-the-owner)). No template, style, route, test or configuration was
changed to write it.

**Amended 2026-12-15 (C-94, C-96):** B-1's colour is reopened and the owner has chosen deep blue,
in a deep-slate / blue-grey register (C-96). Its palette is refined on Vontry screens and approved
before the design system (PD-89); the typefaces and the mark's form stay
([§3](#3-brand-direction-proposed)). **Amended 2026-12-24 (C-117):** the counted o replaces the mark's
square and dot; the typefaces stay.

Why it exists: the owner decided that the redesign comes before the first customer and the
production environment comes last (C-89). The [frontend architecture plan](FRONTEND_ARCHITECTURE_PLAN.md)
(Track F, C-80, C-81) builds the structure: layouts, components and tokens. It leaves out the
visual redesign itself: brand, information architecture and copy ([plan §1.1](FRONTEND_ARCHITECTURE_PLAN.md#11-scope)).
This brief describes that redesign so that it can be approved and then split into tasks.

Inputs:
- the owner's notes, `vision.md` at the repository root (not in Git);
- the landing comps in `var/design/comps/v3/` and the earlier sets beside them (not in Git:
  `var/` is ignored, `.gitignore:18`);
- the [Phase 1 audit](../audit/UI_REDESIGN_REPOSITORY_AUDIT.md) and the Track F plan;
- the product documents in [`docs/product/`](../product/README.md).

## How to read this brief

| Tag | Meaning |
|---|---|
| **[RUN]** | Verified by running code: a script, a computation, a request |
| **[CODE]** | Verified by reading the source cited |
| **[DOC]** | Taken from a product decision, requirement or ADR cited |
| **[OBS]** | Reasonable inference, not verified |
| **Proposed** | Put forward for approval |
| **B-n** | A decision the owner needs to make ([§9](#9-decisions-for-the-owner)) |

---

## 1. Purpose and constraints

### 1.1 What the redesign changes

- How the four surfaces look: the marketing site, the business application, sign-in and the
  founder console.
- How the application is organised: the navigation, and how a workflow's screens lead into each
  other.
- The words on the screens, and the landing page's copy.

It is built after FE-6 and FE-7 (C-89, C-92), on Track F's pieces. Brand values live in one tokens file and
components in macros, so the redesign "changes one macro and one stylesheet instead of 80
pages" ([plan §5](FRONTEND_ARCHITECTURE_PLAN.md)).

### 1.2 What it does not change

- **No new workflow, record, write path, permission or integration.** Each screen keeps its
  routes, form fields, form actions, services and permission checks. Anything that needs one of
  these is product scope and gets its own decision. [§7](#7-the-owners-notes-mapped-to-r1) marks
  each such item in the owner's notes.
- **Purchase orders stay out.** They are WF-06, in R1.1 (C-29). Making receiving look better
  does not authorise them. The redesign adds no "Ordered" column, no "Add order" button and no
  order states ([§7](#7-the-owners-notes-mapped-to-r1), B-6).
- **No new toolchain:** server-rendered Jinja, plain CSS, no framework, no build step, no new
  dependency (C-80; [plan §1.2](FRONTEND_ARCHITECTURE_PLAN.md#12-principles)).
- **Not in this brief:** transactional email (a separate decision, plan §1.1), where the
  marketing site is hosted, and the legal text of the Terms and Privacy pages (T4.12's).

### 1.3 Rules every redesigned page keeps [CODE]

These are the invariants the tests enforce today ([audit §8.2](../audit/UI_REDESIGN_REPOSITORY_AUDIT.md#82-ui-invariants-enforced-by-tests-a-redesign-must-keep-them-code)):

- `{{ csrf_field(request) }}` in every POST form; logout is a POST.
- A nonce on every inline script; no inline handlers or `javascript:` URLs.
- Money only behind `can(request, "inventory.view_costs")`.
- Controls shown only when `can(...)` allows them.
- Instants through the `local` filter.
- No earlier product name (C-55).
- The read-only, deletion, verification, two-step and support banners.
- Employees land on `/app/floor`; a shared device acts as the member picked.

The redesign also keeps the UX requirements [DOC]:
- WCAG 2.1 AA with axe green on every page (UX-01).
- Mobile-first Employee workflows at 375 px (UX-02).
- Touch targets of 44 px or more (UX-03).
- Glossary terms, with no implementation jargon (UX-04).
- Errors that say what happened and what to do (UX-05).
- Status shown by colour plus words, never colour alone (UX-06).
- Search where items are chosen (UX-07).
- Units shown the way the business counts them (UX-08).

A test that reads copy is updated in the same change as the copy, and still asserts as much as
it did. No test is weakened (C-81).

---

## 2. What exists today

### 2.1 One visual system already [CODE]

The application and the landing page already share one palette: ink `#15140F`, paper
`#F5F2EB`, vermilion `#C24326`, forest `#3B5D4A`. Both use Inter Tight for headings, Inter for
body text and IBM Plex Mono for labels and figures. The two sets of tokens use different names
and the two type scales are unrelated ([audit §5.2, §5.3](../audit/UI_REDESIGN_REPOSITORY_AUDIT.md#52-design-tokens-code)).
FE-3 merges the tokens. The brand mark (an ink square with a vermilion dot, beside "Vontry")
is the same on both (`landing.html:20`, `base.html:244`).

The v3 comps keep that system and add an art direction (`var/design/comps/v3/SPEC.md`):
- "quiet premium neutral" paper, with two ink-dark frames;
- a "precision instrument" theme: calibrated readings, printed evidence, tabular figures;
- one vermilion accent per frame, forest for anything confirmed;
- frames 1 (hero) and 4 (dates) are photography slots, composed in CSS for now (NEEDS-YOU §7).

Contrast of the system's text pairs [RUN] (WCAG ratio; AA needs 4.5:1 for body text):

| Text on background | Ratio |
|---|---|
| Vermilion on paper | 4.55 |
| Vermilion on white surface (`#FFFDF8`) | 5.01 |
| Button text (`#FFF6F2`) on vermilion | 4.78 |
| Muted (`#6C6757`) on paper | 5.06 |
| Muted on bone (`#EBE6DA`) | 4.54 |
| Forest on paper | 6.59 |

All pass AA, but vermilion on paper and muted on bone pass by less than 0.1. Any lighter tint
of those would fail, which matters if the redesign adds tinted backgrounds.

### 2.2 The v3 comps' copy is out of date [CODE] [DOC]

The comps were made in September, under the StockPulse name. Their layout and art direction
can be reused; several of their claims no longer describe the product:

| In the comps | Today |
|---|---|
| "StockPulse" | The product is Vontry (C-55); `tests/test_brand.py` refuses the old names |
| "Inventory intelligence for Square businesses" | Vontry works with or without a POS (PRODUCT_VISION §2, principle 3); Standalone is in R1 (C-29) |
| "Then $29 a month", "$59 Pro" | The landing page reads each plan's price from the plan catalogue (`landing.html:246`); prices are set with `app.cli plans`, never typed into copy |
| "Square is told +24, not now 48" | Nothing is written to Square in R1 (C-34) |
| "Start 30 days free" | Matches today's default trial (`app/config.py:103`, `trial_days = 30`), but the length is a setting (ADR-0091); copy should read it |

### 2.3 Navigation today [CODE]

- **One flat bar**, filtered by permission (`base.html:252-266`). An Owner sees 20 links:
  Today, Inventory, Items, Products, Scan, Receiving, Deliveries, Counts, Expiring, Sales,
  Import, Usage, Production, Waste, Exceptions, Promotions, Reorder, Suppliers, Reports,
  Settings. Below 720 px the bar becomes a strip that scrolls sideways ([audit §3.5](../audit/UI_REDESIGN_REPOSITORY_AUDIT.md#35-navigation-code)).
- **An Employee sees 15 links, or 17** (`app/access/permissions.py:60-67`). Usage and Sales
  are added when the Owner lets Employees enter sales (`app/security.py:221-224`, PD-37). On a
  375 px phone that is a long sideways strip for the people who use the app most.
- **Track F's FE-4** turns the bar into one list of links, labels and permissions. Regrouping it
  afterwards is a change to that list, not to the 79 pages.

### 2.4 Receiving today [CODE] [DOC]

| Screen | What it does |
|---|---|
| `/app/receiving` (`receiving.html`) | Upload an invoice photo; how well the reader is doing; recent deliveries with their status (`:70-90`) |
| Invoice review (`receiving_review.html`) | Per line: Invoiced, Arrived, Kept (`:128`). An unmatched line can make its item ("+ New item", `:155`; C-72, RCV-FR-04). Each line's problem is shown (`:188`) and listed in the alert (`:94`). The page refreshes while the invoice is read (`:36-37`). What the delivery changed in costs appears only with `inventory.view_costs` (`:14`, `:44`) |
| `/app/deliveries` (`deliveries.html`) | Receive by hand, without an invoice photo (`:5`; RCV-FR-01); the deliveries list with each one's status |
| Delivery (`delivery.html`) | Per line: Invoiced, Arrived, Accepted, and Price for someone who sees costs (`:12`) |
| Supplier (`supplier.html`) | What they sell us; their deliveries with Received, Invoice and Total (`:96-102`) |
| Item history (`stock_history.html`) | Every movement of one item at one location: Day, What, Change, Balance after, Who, Why, filtered by type, date and person (`:35`, `:49`; INV-FR-20) |

Behind these, per the decisions and ADRs:
- A draft receiving posts exactly once, and each accepted line becomes its own `receipt` at once
  (ADR-0062; RCV-FR-09, RCV-FR-10).
- Uploading an invoice changes nothing until a person posts it (RCV-FR-13).
- Short, over and refused lines open `receiving_discrepancy` (RCV-FR-07, AC-RCV-06).
- A draft can be saved and finished later (RCV-FR-08).

---

## 3. Brand direction (Proposed)

> **Amended by C-94 (2026-12-15).** The palette is reopened. Vermilion is no longer the brand
> colour or the primary action. Claude Design compares three cool directions (deep slate blue,
> muted olive, desaturated steel blue) on Vontry screens, and the owner chooses one (PD-88).
>
> **Amended by C-96 (2026-12-15).** The owner has chosen deep blue, in a deep-slate / blue-grey
> register; olive and steel are no longer designed. Claude Design refines its palette on Vontry
> screens and the owner approves one refinement (PD-89). The conventions below beyond colour are
> principles and preferences, not fixed styling: hairline rules stay the preferred convention but
> are not mandatory (borders, surface separation and whitespace may be explored where they
> improve usability); every screen keeps one clearly identifiable primary action, while other
> actions may be prominent where task importance and frequency call for it, and secondary and
> contextual actions stay accessible. Its treatment is no longer a vermilion pill.
> Amber stays for warnings and crimson for critical errors. The typefaces, the mark's form and the
> conventions below that are not colour stand. Below, read "vermilion" as the chosen direction's
> action colour, and "forest" and "amber" as the success and warning roles.

- **Keep the locked system** (B-1): the palette, the three typefaces, the mark and the
  precision-instrument theme. The app and the landing page already share it, and FE-3 puts it in
  one tokens file. A new brand would need brand work before any screen could change.
- **Carry the comps' conventions into the app:**
  - IBM Plex Mono with tabular figures for anything machine-printed or counted: quantities,
    dates, codes, invoice numbers;
  - hairline rules instead of heavy boxes;
  - one primary action per screen, as a vermilion pill;
  - forest for confirmed, matched or healthy;
  - amber (`--warn`) for "look at this";
  - vermilion for "act on this".
  Every status also carries words (UX-06).
- **Tinted backgrounds** are checked for contrast before use ([§2.1](#21-one-visual-system-already-code)).
- **Motion:** none in the application. On the marketing site only, and only under
  `prefers-reduced-motion: no-preference` [OBS: the comps imply parallax and float-up; neither
  is built].
- **Photography** for the hero and dates frames: B-2.

---

## 4. Information architecture (Proposed)

### 4.1 Surfaces

The four layouts of Track F: marketing, application, sign-in, founder (ADR-0106). The founder
console is never seen by a customer, so it is restyled last (B-8).

### 4.2 Marketing site

The sections the page is to cover, with copy that matches today's product (B-3). Since C-124
(2026-12-27) they go on today's layout, not v3's:

1. Hero.
2. How stock is held: the ledger.
3. Receiving: the invoice photo as a draft to check (C-71).
4. Dates: batches and expiry.
5. With or without a POS: Connected and Standalone. This replaces "Square", which claimed
   write-back (C-34). *As built, the opening text and the plan cards say it (C-125).*
6. Pricing, read from the plan catalogue.

The legal and support pages keep their text (T4.12) and take the marketing layout.

### 4.3 Application navigation, by role (B-4)

The routes and their permission checks stay as they are; only where the links sit changes.

| Group | Links (today's pages) |
|---|---|
| Today | `/app/floor` |
| Stock | Inventory, Counts, Expiring, Items |
| Receiving | Receiving and Deliveries as one area ([§4.4](#44-receiving-area)), Suppliers |
| Use | Sales, Import, Usage, Production, Waste |
| Menu | Products (with their recipes) |
| Review | Exceptions, Reorder, Promotions, Reports |
| Settings | Settings and the pages reached from it |

- **On a phone (Employees, and anyone below 720 px):** a bottom bar with Today, Receive, Count
  and Waste, plus a More menu holding everything else the person may open. Those four are what
  WF-23 (an Employee's daily routine) asks of them most [OBS: the bar's choice of four needs
  confirming with the first pilot].
- **On a desktop:** the groups as a side or top navigation, with each group's links under it.

### 4.4 Receiving area

One area with three tabs, over today's pages and records (B-5):

1. **Pending:** draft deliveries and invoices waiting for review, with a summary. For someone
   who sees costs, the month's received value is drawn as an arc from the 1st to the last day.
   That figure is the `receipt` movements' value over the period, already computed for the
   dashboard (`app/orchestration/dashboard.py:52-62`). It is labelled "received at invoice
   cost", because Vontry does not record payments (PRODUCT_VISION §10: not an accounting
   system).
2. **Receive:** photo or by hand. The two existing entries stay as they are, side by side.
3. **Suppliers:** each supplier with its latest three deliveries and a link to the rest, using
   the supplier page's existing list.

### 4.5 Screen pattern

Every application screen follows one order:
1. A header: title, location, and the one primary action.
2. Needs attention: the open exceptions that concern the screen, as the floor page and the
   dashboard already show them (`needs_attention()`, ADR-0049). [OBS: filtering them by screen
   is a read of existing exceptions, to confirm while planning step 1.]
3. The work: the form or list.
4. History: the recent records, and a link to the rest.

A workflow's next step is a link at the end of the step before it ([§7](#7-the-owners-notes-mapped-to-r1),
row 19).

---

## 5. Copy principles (Proposed)

- **Glossary words only (UX-04).** Examples: "Kept" stays "Kept"; nothing says "SKU" or
  "transaction".
- **Errors say what happened and what to do (UX-05).**
- **Every claim maps to something the product does today.** This is the v3 rule, kept. No
  invented metrics, logos or testimonials. Prices and the trial length are read from the plan
  catalogue and the settings.
- **Honest numbers (PRODUCT_VISION §2, principle 4).** An estimate says so: "estimated at
  today's costs".
- **The v3 banned words stay banned:** unleash, elevate, seamless, next-gen, revolutionise,
  transformative.
- **One name: Vontry (C-55).**
- **The owner approves the copy of each step** in its pull request.

---

## 6. Which screens first (Proposed, B-8)

The redesign goes in steps, each one pull request after FE-7. Step 1 is the foundation, and
every page takes it at once.

| Step | Screens | Why this order |
|---|---|---|
| 1 Foundation | Tokens (brand and semantic), the component macros, the four layouts, navigation by role | Every later step stands on it; Track F makes it one stylesheet, the macros and one navigation list |
| 2 First run | Sign-up, onboarding checklist, opening count, quick add and item import | What a first customer meets before anything else; timed in the onboarding sessions (AC-SAAS-09, AC-SAAS-10) |
| 3 Floor | Today, counts, waste, production, expiring, usage, daily sales, scan | Employees' daily screens, mobile-first (UX-02, UX-03); the pilot's daily experience |
| 4 Receiving | The receiving area, invoice review, deliveries, suppliers | The workflow the owner's notes focus on ([§7](#7-the-owners-notes-mapped-to-r1)) |
| 5 Owner | Dashboard, exceptions, reorder, reports, valuation, promotions | The most-read Owner pages; money gated throughout |
| 6 Marketing | Landing (v3), pricing, legal and support pages' layout | The first impression; independent of the app's steps |
| 7 Settings and founder | Settings and administration; the founder console | Seen least by a customer; the founder console by no customer |

Steps 2 to 6 need only step 1 and can go in any order. Step 7 can follow the first customer
(B-8).

---

## 7. The owner's notes mapped to R1

Each idea in `vision.md`: what exists in R1 today, what the redesign does with it, and whether
it is a visual change or product scope that needs its own decision.

| # | The owner's idea | In R1 today | In the redesign | Kind |
|---|---|---|---|---|
| 1 | Receiving summarises pending deliveries | Draft receivings and invoices awaiting review are listed with their status (`receiving.html:70-90`, `deliveries.html`; RCV-FR-08) | The Pending tab ([§4.4](#44-receiving-area)) | Visual |
| 2 | The amount spent this month, as an arc from the 1st to the last day | The receipts' value over a period (`app/orchestration/dashboard.py:52-62`) | An arc on Pending, behind `inventory.view_costs`, labelled as received value | Visual over an existing figure |
| 3 | Purchase orders imported from vendor websites through their cookies | Nothing; no requirement in any release | Not part of it | **Out of scope.** It would mean holding a business's session with another service. Not proposed; it would need its own decision and a security review |
| 4 | "Add order": a manual order of items with − and + quantities and a vendor | Purchase orders are WF-06, R1.1 (C-29). Reorder suggestions place no order (`app/reorder.py:1-5`; ROR-FR-08, AC-ROR-05) | Not part of it | **R1.1 product scope** (B-6) |
| 5 | Orders logged by person, role, date, vendor, amount; Cancel, Modify, Complete/Paid | WF-06's states are draft, submitted, partially received, received, closed, or cancelled (`BUSINESS_WORKFLOWS.md`, WF-06), in R1.1. No release records payment (PRODUCT_VISION §10) | Not part of it | **R1.1** for the order; **out of scope** for "Paid" (B-6) |
| 6 | Orders covering several vendors lack proof of each purchase | WF-06 gives a purchase order one supplier | Not part of it | Settled by WF-06's design when it is built |
| 7 | Reminders from "add order" or from low-stock alerts | Low-stock exceptions (`app/transform/exceptions.py:59`; WF-20) and reorder suggestions grouped by supplier (`reorder.html`; WF-21) | Reorder becomes the "what to order" list by supplier, linking to each supplier; turning it into an order is WF-06 | Visual; the order itself R1.1 |
| 8 | Marking a delivery complete updates stock at once | Posting turns each accepted line into a `receipt` at once (ADR-0062, RCV-FR-09) | One "Post delivery" action that says what it will change | Visual |
| 9 | Pending orders summarised, with "view full details" | The deliveries list and each delivery's page | Pending rows link to the full delivery or invoice | Visual |
| 10 | A vendors tab: each vendor's invoices latest first, three shown and "load more" | The supplier page lists its deliveries (`supplier.html:96-102`) | The Suppliers tab: three per supplier, and a link to the supplier page for the rest. That needs no new data endpoint [OBS] | Visual |
| 11 | Check the delivery against what was expected; by hand or by photo | Invoiced, Arrived and Kept per line (`receiving_review.html:128`; C-71, C-72, RCV-FR-05); photo or by hand (RCV-FR-01, RCV-FR-03) | Keep the three quantities. "Ordered" appears only once purchase orders exist (PRODUCT_GLOSSARY: ordered, invoiced, arrived, accepted) | Visual; "Ordered" R1.1 |
| 12 | Rows turn green when they match, red when they do not | Each line's problem is shown and listed (`receiving_review.html:94`, `:188`) | Row state in colour **and** words: "Matches" in forest; "Short 2" or "Over 1" in amber (UX-06; C-94, was vermilion) | Visual |
| 13 | Undercounts edited on the form; extras sent back | Arrived and Kept per line; what is not kept is refused and recorded as a discrepancy (RCV-FR-07). A return after posting is RCV-FR-15, in R1.1 | Copy explains Kept as what goes on the shelf | Visual and copy |
| 14 | A loading state while the pages are read | The review page says the invoice is being read and refreshes itself (`receiving_review.html:36-37`) | A clearer progress state; behaviour unchanged | Visual |
| 15 | A "No match found" section where lines can quickly become new items | An unmatched line needs a choice, including a new item (RCV-FR-04; `receiving_review.html:155`; C-72) | Unmatched lines grouped first, in their own section | Visual (regrouping existing lines) |
| 16 | A changed invoice wording no longer matches and makes duplicates | Matches are learned per supplier code and name (RCV-FR-04) | Not part of it | **Matching behaviour**, not visual; a receiving backlog item if pilots show it |
| 17 | An inventory ledger: every change with time, person, role and location | Per item and location, with who and why and filters (`stock_history.html:35-49`; INV-FR-20). The ledger records the person (`app/ledger/history.py:35`), not their role at the time [CODE] | Redesign the item history | Visual. **A business-wide log is a new read-only screen** (B-6); the role at the time is not stored |
| 18 | Quantities with −, the value, and + (tap the value to type it) | Plain number fields | A quantity component: − and + buttons beside a typed field, still usable without JavaScript (B-7) | Visual (a component) |
| 19 | The flows for Sales, Waste, Expiration, Reordering and Reconciliation | Each exists in R1: WF-15 with consumption (ADR-0055) and reconciliation (ADR-0082); WF-18 (ADR-0058); WF-14 with disposal (ADR-0059); WF-21 (ADR-0066); WF-19 with counts and adjustments (ADR-0046, ADR-0047) | Each flow's screens linked in its order; the dashboard's needs attention as the way in | Visual and navigation |

**Decisions that product scope would need, none of them opened by this brief:**
- **Purchase orders before R1.1:** a new decision amending C-29 to move WF-06 into R1. That
  brings its states, the "Ordered" quantity, the PO-linked part of receiving (RCV-FR-08) and
  the price check against the PO (RCV-FR-06).
- **Rows 3 and 5 ("Paid"):** not in any release.
- **Row 16:** a change to matching.
- **Row 17's business-wide log:** a new route, with its own permission and isolation test
  (`tests/test_isolation.py`).

---

## 8. How it becomes tasks

- **After FE-6 and FE-7, from this brief once approved (C-89, C-92).** The owner names the task IDs, as for
  Track F (C-81 D-4). *Named 2026-12-15 (C-95): RD-6a and RD-6b for Phase 6, RD-1 to RD-7 for
  the steps of [§6](#6-which-screens-first-proposed-b-8), each with its screen sheets in
  [DESIGN_SCREEN_SPECS](DESIGN_SCREEN_SPECS.md).*
- **One step of [§6](#6-which-screens-first-proposed-b-8) per pull request,** each revertible.
  In each pull request:
  - every visual difference is listed with before and after screenshots from the parity
    harness (`tests/test_ui_parity.py`) and reviewed, as D-5 does for FE-6;
  - the copy changes are listed, for the owner's approval.
- **The gate for every step:**
  - axe green;
  - Employee pages checked at 375 px;
  - the [§1.3](#13-rules-every-redesigned-page-keeps-code) rules held;
  - copy-reading tests updated with the copy, keeping what they assert;
  - `python scripts/check_docs.py` clean;
  - an execution-log entry.
- **The first customer is onboarded once steps 1 to 6 are merged** (C-89, B-8).
- **Then T4.09 is built, last** (C-89).

---

## 9. Decisions for the owner

| # | Decision | Recommendation |
|---|---|---|
| B-1 | Keep the locked visual system (palette, Inter Tight / Inter / IBM Plex Mono, the mark, the precision-instrument theme) and refine it, or commission a new brand first | Keep: the app and the landing page already share it, and a new brand would hold every screen until it is done. **Approved (C-90); colour reopened 2026-12-15 by C-94 (PD-88); deep blue chosen by C-96, its palette approved under PD-89; the mark changed 2026-12-24 by C-117** |
| B-2 | The hero and dates frames: real photographs (shot on a phone against a dark wall, at the comps' crop and grade) or the CSS-composed versions | Composed now; photographs swapped in whenever they exist, since nothing else waits on them |
| B-3 | The v3 comps replace the live landing page, with the copy rewritten against today's product ([§2.2](#22-the-v3-comps-copy-is-out-of-date-code-doc)) | Yes: the layout stands, and the copy must change anyway. **Amended 2026-12-27 by C-124:** today's layout stays; the copy still changes |
| B-4 | Navigation by role: groups as in [§4.3](#43-application-navigation-by-role-b-4), a bottom bar on phones (Today, Receive, Count, Waste, More), grouped navigation on desktops | Yes: same routes and checks; the 15 to 20 links stop being one strip |
| B-5 | The receiving area ([§4.4](#44-receiving-area)): Pending, Receive, Suppliers; the received-value arc for those who see costs; rows marked in colour and words; unmatched lines first | Yes: all over today's records and pages |
| B-6 | The owner's ideas that are product scope ([§7](#7-the-owners-notes-mapped-to-r1)): (a) purchase orders (rows 4, 5, 11's "Ordered"); (b) vendor-website import by cookies; (c) a "Paid" status; (d) a business-wide movement log | (a) stays in R1.1 (C-29), unless the owner moves WF-06 by its own decision; (b) and (c) not planned; (d) a separate small task beside the redesign, not inside it |
| B-7 | The − / + quantity component on count, receiving, waste and production fields | Yes: it works as a plain number field without JavaScript, and its buttons are 44 px |
| B-8 | The steps and their order ([§6](#6-which-screens-first-proposed-b-8)); "merged" for C-89 means steps 1 to 6, and step 7 may follow the first customer | Yes: the founder console and the least-seen settings should not hold up a pilot |
