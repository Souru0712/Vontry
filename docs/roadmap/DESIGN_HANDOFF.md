# Design handoff (redesign Phase 5)

Date 2026-12-15. Revised to reflect the owner-selected deep-blue direction (C-96); palette and design-system details remain open. A package for the design work (Claude Design) and the owner. Read-only: no
template, style, route, test or configuration was changed to write it.

**Why it exists.** The approved [redesign brief](REDESIGN_BRIEF.md) (C-90) says what the redesign
changes. This handoff gives a designer what they need to design it without guessing:
- the product and its users;
- the identity decisions already made, the selected deep-blue direction, and the design-system work still open;
- the workflows, and what is wrong with them today
  ([WORKFLOW_UX_AUDIT](../audit/WORKFLOW_UX_AUDIT.md));
- the technical limits;
- the order in which screens are designed;
- what each screen does today, one sheet per screen
  ([DESIGN_SCREEN_SPECS](DESIGN_SCREEN_SPECS.md)).

**When it is used.** PR #84 (FE-6 waves C–F and FE-7) merged on 2026-12-15, so the design work
starts with Phase 6a (RD-6a) once this handoff is merged (C-92). Nothing is built before the
owner approves a step's design.

**How it flows.** Each phase and step has a task ID (C-95; the index in
[DEVELOPMENT_TASK_BREAKDOWN](DEVELOPMENT_TASK_BREAKDOWN.md)).
1. **RD-6a:** the selected deep-blue direction is developed on real Vontry screens. Claude Design may explore variations within that direction, not reopen unrelated brand directions (§2.5, §6.4).
2. The owner reviews and approves the deep-blue palette direction, including its supporting colours and accessibility evidence (PD-89).
3. **RD-6b:** the complete design system is specified in the approved deep-blue direction, and the owner approves it.
4. **RD-1 to RD-7:** screens are designed, step by step in the order of §6.1, each from its screen sheets.
5. The owner approves each step's screens and copy.
6. Claude Code checks feasibility (§7.4) and builds that step as one pull request (brief §8).

RD-6a and RD-6b are Phase 6, design only. RD-6 is step 6, the marketing pages.

Approved specifications are the source of truth for the build. A design that cannot be built as
specified comes back as a proposal, never as a silent change.

| Tag | Meaning |
|---|---|
| **[RUN]** | Verified by running code or measuring a capture |
| **[CODE]** | Read in the source cited |
| **[DOC]** | From a decision, requirement or ADR cited |
| **[OBS]** | Inference, not verified |

---

## 0. Three rules before anything else

1. **The identity keeps its type; the mark is the counted o; the selected brand direction is deep blue.**
   - The owner has selected a deep-blue visual direction (C-96): deep slate / blue-grey in character, communicating trust, precision and sophistication.
   - The warm orange/red direction is rejected. Vermilion is neither a brand colour nor a primary-action colour (C-94).
   - Kept from B-1: the three typefaces and the non-colour precision-instrument conventions (§2.1). The mark changed on 2026-12-24 (C-117): the o of "Vontry" is a solid dot, and the square is gone.
   - The direction is decided; its exact palette and the complete design system are not. RD-6a develops and validates the deep-blue palette. RD-6b establishes the system. Neither phase may reopen the brand direction without an explicit owner-approved decision.
2. **The application stays operationally simple.**
   - Vontry is an inventory operations tool used on a phone at the back door and on a laptop at the end of the week.
   - Readability, information density, task completion, accessibility and predictable interactions come before decoration.
   - The marketing site may be expressive; the application must remain focused on work. Specific visual treatments remain open unless explicitly approved (§2.6).
3. **The approved scope is authoritative.**
   - C-90 and its screen order (B-8, §6.1) decide what is designed and when.
   - Receiving compares **Invoiced, Arrived and Kept**. There are no purchase orders and no "Ordered" (WF-06 is R1.1, C-29, B-6).
   - No screen adds a workflow, a record, a write path, a permission or an integration (brief §1.2).

### 0.1 Design authority and creative freedom

This handoff separates approved product decisions, technical constraints, functional requirements and visual proposals.

1. **Approved decisions are binding.** Preserve the selected deep-blue brand direction, retained typefaces and mark form, product scope, workflows, permissions, terminology, approved navigation and other decisions explicitly marked as decided.
2. **Functional requirements are binding; visual solutions are not automatically binding.** A requirement to improve mobile usability, accessibility, information hierarchy or task completion does not prescribe one particular visual treatment.
3. **Existing visual conventions are references, not automatic requirements.** Claude Design may refine or replace surface treatments, borders, layouts, component appearances and responsive patterns unless an approved decision explicitly locks them.
4. **Unapproved design choices remain proposals.** Do not silently turn an audit recommendation, existing implementation detail, suggestion or designer preference into an approved decision.
5. **Explore before committing.** Where multiple visual or interaction solutions can satisfy a requirement, explore viable alternatives and explain the trade-offs.
6. **Do not change product behaviour or scope.** Any proposed change to workflows, records, fields, permissions, integrations or business rules must be presented separately for owner approval.

The owner is the final decision-maker. Claude Design recommends and specifies; it does not approve its own proposals.

---

## 1. Product identity

### 1.1 What Vontry is [DOC: PRODUCT_VISION §2, §10]

| | |
|---|---|
| Category | An inventory and operations platform for independent food-service businesses; not a stock-counting app |
| One line | Know what you have, what you used, what you lost and what to buy |
| Core value | Every movement of ingredients, products and supplies is tied to what caused it (receiving, production, sales, waste), so an owner knows what they have, what they should have, what it cost and where money is lost |
| Works with or without a POS | **Connected:** sales arrive from Square. **Standalone:** sales are entered by hand or imported. One product, one engine; nothing is ever written back to the POS (C-34) |
| What it is not | A POS, a payment processor, an accounting system, a customer-facing site. No design may imply any of them |

Principles a design must show, not just state:
- **Honest numbers.** An estimate says so ("estimated at today's costs"). Incomplete data is
  disclosed, never shown as verified. Missing sales are "missing", not zero.
- **Explainable.** A suggestion shows its inputs (reorder's "why this number").
- **Self-maintaining.** Prefer a photo, a scan or an import to typing.
- **A ledger, not a number.** Every change is a recorded movement with a person and a reason.
  Corrections are new records, never edits.

### 1.2 Who uses it [DOC: USER_ROLES_AND_PERMISSIONS §2, §6]

| Person | Device | What they do | Sees money? |
|---|---|---|---|
| **Owner** | Laptop at the week's end; phone in the shop | Everything: set-up, review, money, team, billing, deletion | Yes |
| **Administrator** | Laptop | Everything but billing, ownership and deletion | Yes |
| **Manager** | Phone and tablet on shift; laptop | Runs a location: counts, receiving, reorder, exceptions, adjustments | Yes |
| **Employee** | Phone (375 px), often a shared counter tablet signed in as one account | Receive, count, log waste, make batches, check expiry; sales and usage only if the Owner allows (PD-37) | **Never** |
| **Read-only** | Laptop | Views stock and reports | Per role |
| Founder (internal) | Laptop | The founder console; never seen by a customer | — |

On a shared device the Employee picks who is working (`/app/floor`). Records then carry that
person (ADR-0073). Under C-98 the pick lapses after a quiet spell, and logging waste or posting a
count takes the person's own PIN: the "Working as" line shows who is working, and the save step
confirms it (C-99: the lapse after 2 minutes ships in RD-3, the PIN in R1.1). With the PIN, picking
a name takes that person's PIN too; a device where nobody was picked is never asked (C-105): it works
as its own account, "Signed in as <name> · Pick who's working" (C-100, clarified 2026-12-21). The
prompt on Today to set a PIN shows only in a business with an active Employee account (C-115).

### 1.3 Customers [DOC: PRODUCT_VISION §5]

- Independent, mostly single-location juice bars, smoothie shops, cafés, coffee shops,
  bubble-tea shops and small kitchens.
- 2–15 staff; perishables received several times a week; shelf lives in days (bubble-tea
  toppings in hours).
- Today they keep stock in spreadsheets or not at all.
- Owners are operators, not analysts. Employees change often and get no training.

### 1.4 What the redesign must achieve

| Goal | Measure or source |
|---|---|
| A first customer can set up without help | Onboarding sessions timed (AC-SAAS-09, AC-SAAS-10); time to first value within 7 days (PRODUCT_VISION §9) |
| An Employee's daily tasks are fast on a phone | Every task within two taps of Today (WF-23); waste logged in ≤ 3 taps (PERF-05); 44 px targets (UX-03); 375 px first (UX-02) |
| An Owner sees what needs attention and what it costs first | The dashboard's needs attention (ADR-0049); audit DSH-01 |
| Nothing is posted by mistake | Consequences stated before posting; destructive actions confirmed (audit P4) |
| One look across the marketing site and the app | One token system (FE-3), B-1 |
| WCAG 2.1 AA everywhere | UX-01; axe green on every page (C-64) |

---

## 2. Design foundations

### 2.1 What stays, what is decided and what remains open (C-90 B-1, amended by C-94 and C-96) [DOC] [CODE]

| Element | Status |
|---|---|
| Type | **Kept.** **Inter Tight** for headings and display; **Inter** for body; **IBM Plex Mono** with tabular figures for anything machine-printed or counted (quantities, dates, codes, invoice numbers) |
| Mark | **The counted o** (C-117): the o of "Vontry" is a solid dot; the small form is a V with a smaller dot. Since RD-1 (2026-12-27) the application shows it (`partials/shared/brand_mark.html`). No filing or printed use until an attorney's search of the word is done |
| Brand direction | **Decided:** deep blue, with a deep-slate / blue-grey character. Do not reopen warm orange/red, vermilion, olive or an unrelated brand direction as competing options |
| Conventions | **Retained as principles, not fixed styling:** calibrated readings, clear evidence, legible hierarchy, status in colour and words. **Hairline rules** are the preferred convention, tied to Vontry's precise, restrained identity, but not mandatory: borders, surface separation, whitespace and other treatments may be explored where they improve usability. **One clearly identifiable primary action** on every screen (§6.5). Specific border, surface, density and action treatments remain open unless explicitly required elsewhere (C-96) |
| Exact palette | **Open for RD-6a:** exact primary blue, supporting/secondary/accent colours, neutral scale, surface hierarchy, link and focus colours, and logo treatment |
| Primary action | **Not vermilion** (C-94). Use a suitable role from the approved deep-blue palette; exact value and treatment remain open until RD-6a approval |
| Semantic colours | **Amber** for warnings ("look at this"); **crimson** for critical errors (expired, out of stock, failed, and every form error, a wrong PIN included: nothing was saved, C-103), distinct from the brand hue. Crimson also marks an action that removes or voids, on a destructive confirm's top edge and button only, never as the error box; blue is the intended action, ready (`.confirm-step.commit`) (C-112). Success and the stock-dimension colours (count, weight, volume) must be validated in the new palette |
| Motion | **Application:** no motion. **Marketing:** the landing page moves under `prefers-reduced-motion: no-preference` (C-124, ADR-0114); the other public pages do not |

### 2.2 The tokens as built (FE-3, ADR-0106) [CODE]

The tokens have two levels. Rules use only the semantic roles.
- **Primitives:** `app/web/static/css/tokens/brand.css` (99 lines), the only file with literal
  colours and font families.
- **Roles:** `tokens/semantic.css` (152 lines).

| Group | Roles today |
|---|---|
| Text | `--color-text`, `-secondary`, `-muted`, `-on-accent`, `-inverse`, `-on-dark` (+ secondary, muted) |
| Surfaces | `--color-bg`, `--color-bg-alt`, `--color-surface`, `-sunken`, `-hover`, glass variants |
| Borders | `--color-border`, `-subtle`, `-faint`, `-strong`, `-hover` |
| Action | `--color-accent`, `-hover`, `-wash`, `-glow`; `--color-focus`, `-glow` |
| Signals | `--color-success`, `-warning`, `-danger`, each with `-wash` and `-line`; `--color-info` (neutral) |
| Domain | `--color-dimension-count/weight/volume`; camera, landing "scene" and "invoice" roles |
| Type | `--font-body`, `--font-display`, `--font-mono`, `--font-code`; `--text-md` 16, `--text-lg` 17, `--text-xl` 18, `--text-figure` 1.25em |
| Space and size | `--space-1`…`--space-10` (4–64 px); `--radius-chip` 2, `-sm` 6, `-md` 10, `-lg` 14, `-pill`; `--shadow-sm/md/lg` (warm); `--measure-*` and `--column-*` widths |

**What the design system must add** [CODE]:
- **A type scale.** Rules still use literal sizes (14 px ×7, 13 px ×5, 18, 11, 17, 16, 15, and
  52 and 72 on the landing). There is no named scale beyond three steps.
- **States.** No roles for pressed or selected, nor a separate control outline; a disabled
  treatment beyond opacity.
- **Data.** No chart-series roles: the received-value arc (B-5) and any figure.
- **Merges.** Near-duplicate primitives kept only so FE-3 changed no pixel: `#15140F`/`#16150F`,
  `#EFEADD`/`#EFEBE0`, `#CEC5B0`/`#CFC8B6`. The redesign may merge them (comment in
  `brand.css`).

### 2.3 Measured contrast of today's palette [RUN]

WCAG 2.x ratios, computed from the primitives. Today's palette is being replaced (C-94), but these
failures are what any direction must avoid:

| Pair | Ratio | Needs | Result |
|---|---|---|---|
| Field border `--stone-200` on the white surface | **1.44** | 3.0 (SC 1.4.11) | **Fails** |
| Field border `--stone-200` on paper | **1.31** | 3.0 | **Fails** |
| Vermilion text on paper | 4.55 | 4.5 | Passes by 0.05 |
| Muted `--ink-500` on bone `--stone-100` | 4.54 | 4.5 | Passes by 0.04 |
| Ochre on its wash | 4.57 | 4.5 | Passes by 0.07 |
| Button text `--vermilion-25` on vermilion | 4.78 | 4.5 | Passes |
| Muted on paper | 5.06 | 4.5 | Passes |
| Brick on its wash | 5.80 | 4.5 | Passes |
| Forest on its wash | 6.30 | 4.5 | Passes |

- **Field borders.** Every input, select and textarea draws its only boundary in `--color-border`
  (`--stone-200`) (`app/web/static/css/base.css:47`). Axe does not test non-text contrast, so
  CI stays green while this fails UX-01.
- **Thin passes.** Any lighter tint of the three thin passes fails. A new palette needs margin,
  not a bare pass.

### 2.4 Refinements that carry into the deep-blue palette

`var/design/colour/colour-directions.html` applied a brand, semantic and surface framework to
today's palette on Vontry-like screens, with a live contrast table. Its values are for the warm
palette. Its rules carry over to the selected deep-blue palette:

| # | Rule | Status |
|---|---|---|
| F1 | One colour for the primary action only; differing rows in amber ("Check · short 2"); critical states in a crimson distinct from the brand | **Decided by C-94:** amber and crimson kept; the action colour comes from the chosen direction, not vermilion |
| F2 | A control-outline role at 3:1 or more for field boundaries; the light border stays for dividers and card edges | Required in every palette refinement (WCAG 1.4.11; §2.3) |
| F3 | Text on a tinted surface uses the scale's darker step | Required in every palette refinement |
| F4 | Literals live only in `tokens/brand.css`, rules use roles | Done by FE-3 |
| F5 | No information hue: pending, processing and info stay neutral | Keep |
| F6 | Dark mode later; the role layer already allows a theme block | Defer |

### 2.5 The selected deep-blue direction and palette work (C-94, C-96)

**Brand direction: selected.** Vontry is moving toward a deep-blue identity, preferably in a deep-slate / blue-grey register rather than a bright, generic corporate blue. The intended character is trustworthy, precise, composed and sophisticated. This is the direction Claude Design must develop.

The decision is about the brand direction, not a final set of hex values or a fully approved design system. RD-6a should explore a small number of coherent treatments **within the deep-blue direction** and show how each works in the product. These are palette refinements, not competing brand identities.

**Still open for RD-6a and RD-6b:**
- exact deep-blue hue, value, saturation and usage proportions;
- secondary and accent colours, including whether a restrained secondary hue is useful;
- neutral palette and the light/dark surface hierarchy;
- text, border, divider, link, focus and control-outline roles;
- semantic palette integration: amber warnings and crimson critical errors remain distinct from brand colours; success and count/weight/volume dimension colours need validation;
- logo/mark colour treatment on light, dark and accent surfaces;
- contrast margins for text, controls and focus, not merely threshold passes.

**RD-6a must show the selected direction in context:**
- brand and logo treatment;
- proposed primary, secondary and accent colours;
- neutral and surface palettes;
- semantic colours and domain/status indicators;
- dashboard and inventory table;
- buttons, forms, links, focus and status indicators;
- desktop (1280 px) and phone (375 px) views.

**Evaluation criteria:**
- distinctiveness: recognisable as Vontry, not a generic blue SaaS template and clearly separate from Toast's warm orange territory;
- usability: information and status signals read at a glance on a 375 px phone in a bright kitchen;
- accessibility: text at least 4.5:1 and control boundaries/focus at least 3:1, with margin;
- flexibility: works across the marketing site, dense application screens, printed labels and a future dark mode.

Amber remains warning; crimson remains critical; neither may be repurposed as brand accents. No status may rely on colour alone. No new information hue is introduced (F5). The typefaces and mark form remain unchanged.

The owner approves the palette refinement at the end of RD-6a (PD-89). RD-6b then turns that approved palette into a complete system. If Claude Design believes the deep-blue direction itself should be reconsidered, it must stop and present the case as a separate proposal; it must not quietly substitute another direction.

`var/design/colour/colour-directions.html` is a reference for the framework and contrast lessons only. Its warm palette and its old competing-direction exercise are not current design options.

### 2.6 Marketing and application

| | Marketing (`marketing` layout) | Application (`app` layout) |
|---|---|---|
| Job | Explain, earn trust, convert | Let people work |
| Expression | May be editorial and expressive; the landing page keeps today's layout, not v3's (C-124) | Must be focused, legible and operationally efficient; exact surfaces, borders, table styling and density treatment remain open to design exploration |
| Colour | Apply the approved deep-blue system with a deliberate, restrained frame-level hierarchy | Apply the same system with clear action hierarchy; semantic signals carry meaning only |
| Motion | The landing page's, under `prefers-reduced-motion: no-preference` (C-124, ADR-0114) | None |
| Shared | Palette, type, mark, tokens, honest copy | | 

The marketing site and application should feel like one product, but they do not need identical layouts, density or visual expression.

---

## 3. User workflows

The ten workflows audited, in the order they are designed (§6.1). Paths and findings are in the
audit, one section each.

| Workflow | WF | Who, where | Main pages (routes) | Step |
|---|---|---|---|---|
| Sign-up and onboarding | WF-01, WF-02 | Owner, laptop; Employee accepting an invitation | `/signup`, `/login`, `/app` (checklist), `/app/onboarding/count`, `/app/items/import`, `/app/items/quick-add`, `/app/locations/new` | 2 |
| Floor operations | WF-23, WF-09, WF-11, WF-16 | Employee, phone | `/app/floor`, `/app/counts`, `/app/production`, `/app/usage`, `/app/sales/daily`, `/app/scan` | 3 |
| Waste and adjustments | WF-18, WF-10, WF-26 | Employee, phone; Manager | `/app/waste`, `/app/waste/log`, an item's adjust | 3 |
| Expiration | WF-14 | Employee and Manager, phone | `/app/expiring`, a batch | 3 |
| Receiving | WF-07, WF-08, WF-04 | Employee at the back door, phone; Owner | `/app/receiving`, the invoice review, `/app/deliveries`, `/app/suppliers` | 4 |
| Inventory management | WF-02, WF-03, WF-05, WF-13 | Owner, Manager, laptop | `/app/catalog`, an item, `/app/products`, recipes | 2 (items), 5 |
| Reordering | WF-20, WF-21 | Owner, Manager | `/app/reorder` | 5 |
| Reconciliation | WF-19, WF-27, WF-28 | Owner, Manager | a count, `/app/exceptions`, `/app/mappings`, `/app/connection` | 3 (counts), 5 |
| Dashboard and analytics | WF-24 | Owner, laptop | `/app`, `/app/reports`, `/app/valuation` | 5 |
| Marketing and settings | — | Visitor; Owner | `/`, `/pricing`, legal pages, `/app/settings` and below | 6, 7 |

**Two journeys to design around:**
- **The Employee's shift (WF-23):** open Today, see what is expiring and what needs attention,
  receive a delivery, make a batch, log waste, count at close. On a phone, one-handed, often
  interrupted.
- **The Owner's week (WF-24):** open the dashboard and see what is wrong and what it cost. Fix
  or dismiss each exception. Check waste and expiry, reorder, and look at the period's money.

Navigation by role is decided (B-4):
- **Desktop:** groups Today, Stock, Receiving, Use, Menu, Review and Settings.
- **Phone:** a bottom bar of Today, Receive, Count, Waste and More.
- Routes and permission checks stay as they are.

---

## 4. UX findings (Phase 4)

The [workflow UX audit](../audit/WORKFLOW_UX_AUDIT.md) records **132 findings, 32 High**, each
with its evidence. The design system should solve its ten recurring patterns once (audit §1.2):

| # | Pattern | What to design |
|---|---|---|
| P1 | Navigation hides the work | B-4's grouped navigation and phone bar; one Receive area; Connections under Settings |
| P2 | Tables lose their actions on a phone | A mobile table treatment that keeps row context and actions usable; explore responsive rows/cards, compact tables or other viable patterns. Cards below 720 px are a proposal, not a mandated solution |
| P3 | "Fix it" leads nowhere | Every needs-attention row links to the record that fixes it |
| P4 | Consequences unsaid | A confirm step that states the consequence and works without JavaScript; a destructive button style |
| P5 | The task is not first | Establish a clear task-first hierarchy. Header, needs attention, work and history are a reference order; allow workflow-specific exceptions where they improve task completion |
| P6 | Quantities and items are hard to enter | The − / + quantity component (B-7); a searchable item picker; a unit select |
| P7 | One thing, several names | One word per thing (PRODUCT_GLOSSARY), one verb per action |
| P8 | Headers differ | Establish a consistent page-header system. Title, location, primary action and back navigation are required where relevant; exact composition and placement remain open |
| P9 | Internal text leaks | Names, not emails; labels, not keys or underscores |
| P10 | Colour says the wrong thing | §2.3, §2.4 |

**Highest-stakes screens** (most High findings):
- receiving (5);
- marketing and settings (5);
- reordering (4);
- reconciliation (4).

**Accessibility gaps** beyond what axe checks:
- field borders (§2.3);
- actions off screen at 375 px (P2);
- confirmations that exist only in JavaScript (EXP-05);
- a dismiss field without a visible label (REC-14);
- 44 px not set on the opening count (ONB-09).

**Not for design:**
- six defects (audit §1.3), each fixed separately;
- eleven product-scope ideas (audit §1.4), each needing its own decision.

---

## 5. Technical constraints

| Constraint | What it means for a design | Source |
|---|---|---|
| Server-rendered Jinja, plain CSS, no framework, no build step, no new dependency | Anything a design shows is HTML and CSS. JavaScript is small, local and optional. No component library, icon font or CSS framework | C-80, ADR-0106 |
| Works without JavaScript where it does today | Every form posts. Search, tabs, disclosures and the − / + control need a no-script form (`<details>`, links with a query, plain inputs). Only four templates carry scripts: the scanner, the invoice review's refresh, the checkout hand-off and the confirm prompt. C-107 replaces the confirm prompt with a page; C-108's − / + is a small script over a typed number, and C-113's filter of the invoice review's item list another | [CODE] `app/web/templates/` |
| Security headers | No inline event handlers or `javascript:` URLs; scripts carry a nonce. Inline SVG is fine. Nothing loads from another host: the typefaces are files in `static/fonts/` (ADR-0111), so a new one is added there with its licence | CLAUDE.md, `app/web/headers.py` |
| No inline styles | `style=""` is at zero (FE-6) and a ratchet keeps it there. Every look is a token, a component class or a utility | FE-7, ADR-0106 |
| Cascade layers | `reset, tokens, base, layout, components, surface, page, utilities`. A design maps to tokens first, then components, then the two surfaces (`app`, `marketing`) | ADR-0106 |
| Four layouts | `marketing`, `app`, `auth`, `founder` on one `_document`. The application's chrome (header, navigation, notices) is one set of partials | ADR-0106 |
| The macro library | 16 macros in five modules: `button`, `link_button`, `post_form` (actions); `data_table`, `stat` (data); `notice`, `flash`, `status_pill`, `empty_state` (feedback); `field`, `select_field`, `textarea_field`, `checkbox`, `fieldset` (forms); `page_header`, `card` (structure). A design names which macro each element is, or specifies a new one | [CODE] `components/*.html` |
| Fixed per page | Routes, form fields, form actions, services and permission checks. A screen may regroup, reorder, relabel and restyle them; it may not add or remove a field or an action | Brief §1.2 |
| Banners | Read-only business, deletion scheduled, email unverified, two-step reminder, support access. Their placement can change; they cannot be dropped | Brief §1.3 |
| Money | Only for `inventory.view_costs`. Every screen with money is designed twice: with and without it | DR, ADR-0049 |
| Dates and times | Shown in the business's zone ("today" is the location's business date) | C-57, ADR-0027 |
| Copy | Glossary words only (UX-04); errors say what happened and what to do (UX-05). No earlier product name (C-55). Banned: unleash, elevate, seamless, next-gen, revolutionise, transformative. Prices and the trial length come from the catalogue and settings, never typed | Brief §5 |
| Accessibility | WCAG 2.1 AA, axe green on every page; 44 px targets; 375 px for Employee pages; status in colour and words | UX-01..UX-03, UX-06 |
| Performance | Operational screens ≤ 800 ms, dashboard ≤ 1.5 s, waste ≤ 3 taps. A design must not need client-side data fetching or heavy images in the application | PERF-01, -02, -05 |
| Every visual change is reviewed | Each step's pull request lists every visual difference with before and after screenshots from the parity harness | Brief §8, C-81 D-5 |

---

## 6. Design scope

### 6.1 Order (B-8)

| ID | Step | Designed | Screen sheets | Built after |
|---|---|---|---|---|
| RD-6a | **Phase 6a: deep-blue palette direction** | Develop and validate the selected deep-blue direction on Vontry screens. Explore a small number of palette refinements within deep blue; do not compare unrelated brand identities (§2.5, §6.4) | 5.1 and 5.9, for the dashboard and the inventory table | — (design only) |
| RD-6b | **Phase 6b: design system** | Principles; approved deep-blue colour roles; type scale; spacing, radius, elevation and density; component capabilities and states (§6.3) | §0.3 (the frame every screen shares) | — (design only; after RD-6a approval) |
| RD-1 | 1 Foundation | The application shell: grouped navigation (desktop), the phone bar and More, the page header, notices and banners, the four layouts | §1 | RD-6b approved |
| RD-2 | 2 First run | Sign-up, the checkout hand-off, the onboarding checklist and its steps, the opening count, quick add, item import | §2 | RD-1 |
| RD-3 | 3 Floor | Today, counts and a count session, waste, production, expiring and a batch, usage, daily sales, scan | §3 | RD-1 |
| RD-4 | 4 Receiving | The receiving area (Pending, Receive, Suppliers; B-5), the invoice review, a delivery, a supplier | §4 | RD-1 |
| RD-5 | 5 Owner | Dashboard, exceptions, reorder, reports, valuation, promotions, items and recipes | §5 | RD-1 |
| RD-6 | 6 Marketing | The landing page on today's layout (C-124): its wording and the sections it lacks; pricing, and the legal and support pages' layout | §6 | RD-1 |
| RD-7 | 7 Settings and founder | The Settings hub and its pages; the founder console last (it may follow the first customer) | §7 | RD-1 |

"Screen sheets" are sections of [DESIGN_SCREEN_SPECS](DESIGN_SCREEN_SPECS.md). Steps 2–6 depend
only on step 1 and may be designed in any order. The first customer is onboarded once steps 1–6
are merged (C-89).

### 6.2 Boundaries

**In:**
- how every page looks;
- where links sit;
- the words;
- the components and states listed below;
- the receiving area and navigation already approved (B-4, B-5);
- the − / + component (B-7).

**Out** (each needs its own decision):
- purchase orders and "Ordered" (R1.1);
- vendor-website import;
- a "Paid" status;
- a business-wide movement log (a separate task, B-6);
- the eleven product-scope ideas in audit §1.4;
- transactional email;
- the legal text itself (T4.12).

### 6.3 Components the design system specifies

Each component specification describes the required capability and use cases, not a predetermined visual implementation. Claude Design may propose the interaction and presentation pattern, subject to the screen sheets, technical constraints and owner approval. Each is shown in every state that applies:
- default;
- hover;
- focus-visible;
- pressed;
- disabled;
- read-only;
- error;
- loading or reading;
- empty;
- without costs.

| Component | Why (audit) |
|---|---|
| Page-header system (title, contextual location, primary action and back navigation where relevant) | P5, P8 |
| Desktop grouped navigation; phone bottom bar and More sheet (Scan in Stock) | P1, B-4, C-110 |
| Notices and banners (info, success, warning, error; the five persistent banners, most serious first) | P10, brief §1.3, C-109 |
| Buttons: primary, secondary, destructive, small; the confirm-with-consequence step, as a page of its own (consequences, the PIN on a shared device, then the named button; the fourth digit submits nothing); posting a delivery has one | P4, C-107, C-112, C-118 |
| Status pill set (healthy, attention, problem, neutral) in colour and words | UX-06, F1 |
| Data table and mobile treatment that preserves row context and access to actions | P2 |
| Row states for receiving lines: matches (healthy); short, over, refused, unmatched (attention) | B-5, RCV-03, C-109 |
| Quantity field with − / + and its unit, a choice of unit where today offers one (works without JavaScript) | B-7, P6, C-108, C-119 (4) |
| Item picker with search (works without JavaScript; on the invoice review it filters in the page, C-113) | P6, UX-07 |
| Figure card and its lead or secondary sizes; the received-value arc | DSH-04, B-5 |
| Needs-attention row (severity, subject, money at stake when allowed, fix link) | P3 |
| Tabs (the receiving area) and disclosures (filters, "adjust assumptions") | B-5, P5 |
| Empty, reading (an invoice being read) and error states | PERF-06, UX-05 |
| Checklist with a "Next" step (onboarding) | ONB-05..07 |
| "Signed in as" and "Working as" lines for shared devices, the prompt on Today to set a PIN (only in a business with an active Employee account, C-115), the lapsed state, the PIN when a name is picked and at a risky save (wrong PIN and lockout in crimson) | ONB-11, FLR-04, C-98, C-103, C-105 |
| Period and location control (segmented presets, custom dates) | DSH-03 |

### 6.4 What Claude Design delivers

**Phase 6a, deep-blue palette development:**
1. A small set of coherent palette refinements within the selected deep-blue direction, each as a self-contained HTML/CSS exploration. Do not produce olive, vermilion or unrelated brand directions.
2. Each refinement is applied to:
   - the brand and logo treatment;
   - the palette (deep-blue brand roles, secondary/accent roles, neutrals, surfaces and semantic colours);
   - the dashboard and inventory table at 1280 and 375 px, using today's content (`4-screens-today/`) and screen sheets 5.1 and 5.9;
   - buttons, form fields, links, focus treatments and status indicators in their relevant states.
3. A contrast table for every text, control-boundary and focus pair, identifying the thinnest passing combinations and providing margin.
4. A concise comparison explaining the trade-offs between the deep-blue palette refinements and recommending one, without treating the recommendation as the owner's decision.

Then stop. The owner approves the palette refinement before RD-6b begins.

**Phase 6b, the design system** (in the approved deep-blue palette):
1. A design-system document:
   - principles (five at most);
   - colour roles mapped to the role names in `tokens/semantic.css`, with any new role named consistently;
   - a type scale (named steps, family, size, weight, line height; where Plex Mono is used);
   - spacing, radius, elevation and density rules (including row heights on desktop and phone);
   - iconography, if any, as inline SVG with no new dependency;
   - responsive and interaction principles, including alternatives considered for mobile tables, page headers and content hierarchy.
2. Token proposals as edits to `tokens/brand.css` and `tokens/semantic.css`.
3. Each component capability in §6.3 specified as HTML/CSS at 1280 and 375 px, with every applicable state, written against role names only. Explain any proposed new component or interaction pattern.
4. A contrast table for every text and control pair (4.5:1 for text, 3:1 for control boundaries and focus).
5. A short design-system architecture map covering: foundations/primitives (colour, type, spacing, radius, elevation); semantic roles; component patterns and variants; layout/surface patterns (`app`, `marketing`, `auth`, `founder`); responsive behaviour; interaction and state models; accessibility rules; and the mapping to existing Jinja macros/templates. This is a design-system architecture proposal, not permission to add a frontend framework, dependency or build step.

**Phase 7, per step:**
- each screen from its sheet in [DESIGN_SCREEN_SPECS](DESIGN_SCREEN_SPECS.md): its job, primary action hierarchy, every other action it lists and every state it names. Anything the sheet does not allow comes back as a proposal;
- each screen at 375 and 1280 px, populated and in its other states;
- every screen with money shown with and without `inventory.view_costs`;
- the copy, marked where it changes;
- the components each screen uses, with any new one specified as in Phase 6.

### 6.5 Acceptance

**A design is approved when:**
- it keeps §0's three rules and §5's constraints;
- every screen has one clearly identifiable primary action. That does not limit a screen to one prominent action or hide secondary actions: the hierarchy follows task importance and frequency, secondary and contextual actions stay accessible, and no required action is off screen or inaccessible at 375 px (C-96);
- status is in colour and words;
- contrast meets §6.4;
- money is gated;
- the copy uses glossary words and makes no claim the product cannot back;
- the owner has approved it.

**The build of each step is accepted** under brief §8:
- parity screenshots of every difference, reviewed;
- axe green;
- Employee pages checked at 375 px;
- the §1.3 rules held;
- copy tests updated with the copy;
- the docs checker clean;
- an execution-log entry.

### 6.6 Evaluating deep-blue palette refinements

The evaluation supports the owner's approval of the palette refinement (PD-89). It does not reopen the selected deep-blue brand direction or make the decision automatically.

**Scale.**

| Score | Means |
|---|---|
| 5 | Strong: meets the criterion with margin on every screen shown |
| 4 | Good: meets it; a minor weakness is named |
| 3 | Adequate: meets it; the design system would have to work around a weakness |
| 2 | Weak: fails it on at least one screen or pair; fixable within the palette refinement |
| 1 | Fails: cannot meet it without abandoning the selected deep-blue direction |

**Criteria and evidence:**

| Criterion | The question | Evidence |
|---|---|---|
| Brand character | Does the deep blue feel trustworthy, precise and sophisticated, while remaining recognisable and avoiding generic SaaS-blue sameness? | Brand and logo treatment; dashboard and inventory table; relative use of hue, saturation and value |
| Usability | Do actions, hierarchy and status signals read at a glance on a 375 px phone in a bright kitchen? Does brand colour stay distinct from success, warning, danger, links and focus? | Dashboard and inventory table at 375 px; status pills; differing receiving row ("Short 2") |
| Accessibility | Do text, controls, focus and semantic states pass with margin? | Contrast table: 4.5:1 text, 3:1 control boundaries and focus (F2, F3); thinnest pass named; nothing communicated by colour alone |
| Flexibility | Does the palette hold across marketing, the dense application, a printed label and a later dark mode? | Marketing frame beside application screen; production label in greyscale; role names required |

**The sheet**, one per palette refinement:

| Criterion | Score (1–5) | Evidence (screen, pair or frame) | Notes |
|---|---|---|---|
| Brand character | | | |
| Usability | | | |
| Accessibility | | | |
| Flexibility | | | |

**How it is used.**
- Claude Design completes a sheet for each deep-blue palette refinement and provides its recommendation.
- The owner reviews the rendered work and approves the palette. Both the designer's evaluation and the owner's decision are retained.
- A palette that fails WCAG AA is fixed before approval (UX-01). Contrast is not traded for distinctiveness.
- The approved palette and rationale are recorded in the decision that closes PD-89 and in RD-6a's execution-log entry. The decision record must reflect the owner's already-selected deep-blue direction (C-96); it must not describe the brand direction as undecided.

---

## 7. Handing it to Claude Design

### 7.1 What to upload

| # | File | Why |
|---|---|---|
| 1 | `docs/roadmap/DESIGN_HANDOFF.md` (this) | The brief for the design |
| 2 | `docs/roadmap/DESIGN_SCREEN_SPECS.md` | What each screen does and must not change, one sheet per screen |
| 3 | `docs/audit/WORKFLOW_UX_AUDIT.md` | What is wrong today, with evidence |
| 4 | `docs/roadmap/REDESIGN_BRIEF.md` | The approved scope and decisions |
| 5 | `app/web/static/css/tokens/brand.css`, `tokens/semantic.css`, `components.css`, `surfaces/app.css` | The system as built |
| 6 | `app/web/templates/components/` (five files) | The macros a design maps to |
| 7 | `docs/product/PRODUCT_GLOSSARY.md` | The words |
| 8 | `var/design/comps/v3/` (`SPEC.md` and `png/`) | The marketing art direction, for reference: its layout is not built (C-124) |
| 9 | `var/design/colour/colour-directions.html` | Rules F1–F6 and contrast lessons from the earlier palette exercise; reference only, not a source of current brand directions |
| 10 | `vision-annotated.md` (the owner's notes, annotated, §7.5) | The owner's intent, each part marked as designed now or not |
| 11 | `var/design/handoff/screens/` (76 screenshots, 38 pages × desktop and phone, named by workflow) | How it looks today, and the content for the deep-blue palette explorations' dashboard and inventory table; the full capture of 127 pages is in `var/design/handoff/parity/` |

Items 8–11 are not in Git (`var/` is ignored; `vision.md` and its annotated copy are kept
outside it). The upload folder `var/design/handoff/upload/` holds all of them, rebuilt from the
sources when one changes.

### 7.2 Instructions to give it

```text
You are designing the visual redesign of Vontry, an inventory and operations web app for
independent cafés, juice bars and small kitchens. Read DESIGN_HANDOFF.md first, then
DESIGN_SCREEN_SPECS.md, the audit and the brief. Three rules govern everything:

1. The identity keeps its typefaces (Inter Tight, Inter, IBM Plex Mono). The mark is the counted
   o (C-117). The owner has selected a deep-blue brand direction, with a
   deep-slate / blue-grey character. Develop that direction; do not reopen unrelated brand
   directions. Warm orange/red is rejected, and vermilion is neither the brand nor the primary
   action (C-94). The exact palette and design system remain open for RD-6a and RD-6b.
2. The application stays operationally simple: readability, density, task completion and
   predictable interactions before decoration. Employees use it on a 375 px phone; Owners on a
   laptop. The marketing site may be expressive; the application has no motion.
3. The approved scope is authoritative: design in the order of §6.1, add no workflow, field,
   record or permission, and keep receiving to Invoiced, Arrived and Kept (no purchase orders,
   no "Ordered").

The build is server-rendered HTML and plain CSS with no framework and almost no JavaScript, so
deliver HTML and CSS that uses the token role names in semantic.css, works without JavaScript,
and maps each element to an existing macro or a new component you specify.

Each screen has a sheet in DESIGN_SCREEN_SPECS.md: its job, its one clearly identifiable primary
action, the other actions it keeps (accessible, ordered by task importance and frequency), data
shown, states, what is hidden without costs, audit findings and what must not change. Design
every state a sheet names. vision-annotated.md is the owner's own notes;
design only the parts marked [Redesign] or [Exists]. Treat audit recommendations and current
visual conventions as requirements or references only where this handoff explicitly says so; do
not turn a proposed visual solution into a binding decision.

Start with Phase 6a only (§2.5, §6.4): develop a small set of coherent palette refinements
within the selected deep-blue direction. Apply each to the dashboard and inventory table (sheets
5.1 and 5.9), logo, buttons, forms, links, focus and status indicators. Keep amber for warnings
and crimson for critical errors. Include a contrast table and the evaluation sheet of §6.6 for
each refinement, plus a recommendation and trade-offs. Do not present olive, vermilion or an
unrelated brand direction as an alternative. Stop when the work is complete and wait for the
owner to approve the palette before RD-6b begins. Where the audit
and a decision disagree, the decision wins; where you think a decision is wrong, say so as a
proposal instead of designing around it.
```

### 7.3 Stop points

1. **Before Phase 6a:** PR #84 is merged (the owner's condition: no visual design until then).
   *Met 2026-12-15.*
2. **After Phase 6a (RD-6a):** the owner approves the deep-blue palette refinement (PD-89), with the
   evaluation and rationale recorded (§6.6). The selected brand direction is not up for re-selection.
   *Met 2026-12-15: 2 · Prussian (C-116).*
3. **After Phase 6b (RD-6b):** the owner approves the design system. Claude Code reviews it
   against §5 (§7.4) and says what cannot be built as specified. *Met 2026-12-24: round 1
   approved and reviewed, its questions answered (C-117 to C-119).*
4. **After each step's screens (RD-1 to RD-7):** the owner approves the screens and the copy.
   Claude Code reviews them against their sheets and §5 (§7.4), then plans and builds that step
   as one pull request.
   *RD-1: round 1 reviewed 2026-12-25; its proposals and the review's ten changes are decided (C-120 to
   C-122). The seven component changes in its `NOTES.md` §4 were approved 2026-12-26.
   Met 2026-12-27: the corrected round approved, then built and merged (PR #106). RD-6 and RD-2 had no
   Claude Design round: the owner approved the working pages (C-125, 2026-12-27; C-126, 2026-12-29).*

### 7.4 What comes back, and where

**Where.** Each delivery from Claude Design is a round, kept under `var/design/redesign/` (not
in Git, like the rest of `var/design/`):

```text
var/design/redesign/
  RD-6a/round-1/     deep-blue palette refinements
  RD-6a/round-2/     a revision, if one is asked for
  RD-6a/approved/    a copy of the round the owner chose from
  RD-6b/round-1/     the design system
  RD-1/round-1/      step 1's screens, and so on to RD-7
```

**Names.**

| What | File |
|---|---|
| A palette refinement (RD-6a) | `palette-deep-blue-1.html`, `palette-deep-blue-2.html` (and `palette-deep-blue-3.html` if useful) |
| Its contrast table | `contrast-deep-blue-1.md`, `contrast-deep-blue-2.md` (and `contrast-deep-blue-3.md` if useful) |
| The evaluation sheets (§6.6) | `evaluation.md` |
| The design system (RD-6b) | `design-system.md`; the proposed `brand.css` and `semantic.css`; `components/<component>.html` |
| A screen (RD-1 to RD-7) | `<sheet>-<name>.html`, after its sheet: `4.4-invoice-review.html` |
| Its screenshots | `<sheet>-<name>.<375 or 1280>.png`; a state adds `--<state>` (`4.4-invoice-review--reading.375.png`); the version without costs adds `--no-costs` |
| Notes | `NOTES.md` in every round: what is delivered, what changed since the last round, open questions, and every proposal (anything that departs from a sheet, a decision or §5) |

**Feasibility review.** After RD-6b and after each step's screens, Claude Code reads the round
against §5 and the screen sheets and writes `REVIEW.md` in the round's folder:

| Item | Verdict | Why | What changes |
|---|---|---|---|
| A component, or a screen by its sheet | Buildable as designed · Buildable with a named change · Needs a decision | The §5 constraint, sheet field or decision it meets or breaks | The change, or the PD-nn opened |

- A named change goes back to Claude Design or the owner before the build. Nothing is changed
  silently.
- "Needs a decision" opens a PD-nn in PRODUCT_DECISIONS §3 before the step is built.
- The review's totals and each PD-nn opened go into the step's execution-log entry.

**Approval.** The owner's approval is recorded in the step's execution-log entry with the round
it approved, and that round is copied to `approved/`. `var/` is not in Git: the approved folders
belong in the owner's own backups.

### 7.5 Reading the owner's notes (`vision.md`)

`vision.md` is the owner's thinking, kept outside Git. Uploaded as it is, its purchase-order ideas
would read as scope. The upload carries an annotated copy instead
(`3-references/vision-annotated.md`), which marks each part with its row in brief §7 and a tag:

| Tag | Meaning |
|---|---|
| **[Redesign]** | Designed in this redesign, in the step named |
| **[Exists]** | Already in R1; the redesign restyles it |
| **[R1.1]** | Product scope for R1.1 (C-29, B-6); not designed |
| **[Not planned]** | In no release; it would need its own decision |

**Not designed:**
- the vendor-website import (row 3, not planned);
- "Add order", its log, and Cancel, Modify and Complete (rows 4 and 5, R1.1, WF-06);
- "Paid" (row 5, not planned);
- one order across several vendors (row 6, settled by WF-06);
- the "Ordered" column (row 11, R1.1);
- invoices whose changed wording no longer matches (row 16, matching behaviour);
- a business-wide ledger with each person's role (row 17, a separate task; the role at the time
  is not stored);
- orders replacing the invoice photo and the scanner (WF-06's to settle; both stay).

**Designed:**
- in step 4 (RD-4): the Pending summary and its arc, the Suppliers tab, rows that match or differ
  in colour and words, Invoiced, Arrived and Kept, the reading state, "No match found" first,
  and posting that updates stock at once (rows 1, 2, 8–15);
- the − / + quantity, as a component in RD-6b (row 18);
- in step 5 (RD-5): Reorder as the list of what to order by supplier (row 7) and an item's
  history (row 17's part that exists);
- in every step: each flow's screens linked in their order (row 19).
