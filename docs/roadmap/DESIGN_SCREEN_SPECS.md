# Screen specifications (redesign Phase 7)

Date 2026-12-15. Part of the [design handoff](DESIGN_HANDOFF.md): one sheet per screen the
redesign designs, in the order of its steps (B-8, handoff §6.1). Read-only: written from the
routes, templates and permission keys at `e73a43d` (PR #84 merged); nothing under `app/` changed.

**What a sheet is for.** It says what a screen is responsible for and what it must not change,
so a design never has to guess how Vontry works. It records today's behaviour and the
improvements already approved (B-4, B-5, B-7) or recommended by the
[workflow UX audit](../audit/WORKFLOW_UX_AUDIT.md). It is not a place to change what the product
does. A design that seems to need a new field, action, record, route or permission brings it
back as a proposal (handoff §0, rule 3).

**Where the facts come from.** Every route, template, permission key, action and state below
was read in the code [CODE]. Audit recommendations are [DOC]. An inference is marked [OBS].

---

## 0. How to read a sheet

### 0.1 The fields

| Field | What it fixes |
|---|---|
| **Route · template** | Where the screen lives. The build changes neither |
| **Who** | The permission keys and the roles that hold them (§0.2) |
| **Job** | What the person comes to do; the flow, where it spans several screens |
| **Primary action** | The screen's one clearly identifiable primary action (P8, C-96). Other actions may also be prominent where task importance and frequency call for it; secondary and contextual actions stay accessible. Today's label in quotes; the audit's proposed label where it changes one |
| **Also** | The other actions that exist today. A design may regroup, reorder, relabel or collapse them; it may not add or drop one |
| **Shows** | The data on the screen today |
| **States** | Every state the template renders. Each one is designed |
| **Money** | What appears only for `inventory.view_costs` (or another cost key). Every sheet with money is designed twice: with it and without it |
| **Audit** | The findings to solve; **bold** is High. Defects (audit §1.3) and product scope (audit §1.4) are left out |
| **Keep** | Wording and behaviour that must survive (each audit section's "Keep") |
| **Must not** | Scope limits particular to this screen, on top of handoff §0 and §5 |

### 0.2 Who holds which key

The role presets of `app/access/permissions.py` [CODE]. The sheets name these groups:

| Group | Roles | Keys (examples) |
|---|---|---|
| **Everyone** | Owner, Administrator, Manager, Employee, Read-only | `inventory.view`, `exception.view`, `recipe.view`, `reorder.view` |
| **Floor** | Owner, Administrator, Manager, Employee | `count.record`, `receiving.record`, `receiving.post`, `waste.record`, `production.record` |
| **Managers** | Owner, Administrator, Manager | `item.edit`, `adjustment.create`, `exception.resolve`, `data.export`, `sales.record`, `sales.import`, `supplier.manage`, `mapping.manage`, `product.edit`, `recipe.edit`, `receiving.correct`, `receiving.edit_costs`, `waste.void`, `production.void`, `alerts.configure`, `audit.view` |
| **Admins** | Owner, Administrator | `settings.manage`, `location.manage`, `team.manage`, `pos.manage`, `subscription.view` |
| **Owner** | Owner | `subscription.manage`, `account.delete`, `owner.manage` |
| **Cost viewers** | Owner, Administrator, Manager, Read-only | `inventory.view_costs`, `reports.financial`, `reports.operational` |

An Owner may also give Employees `sales.record` (PD-37; the switch on Daily sales).

### 0.3 The frame of every application screen

Designed once in step 1 and present on every sheet that follows:
- **Layout `app`:** the header (mark, navigation, business switcher when the person has more than
  one business, log out), the notices, the page, the footer.
- **Banners** (brief §1.3): deletion scheduled; the account's trial, grace or read-only message
  ("Subscribe" or "See the plans"); email not confirmed (with "send again" and its two answers);
  the two-step reminder (not on the two-step page); support access in progress. Plus the one-off
  "Your email is confirmed".
- **A read-only business** keeps every page and figure. A write is refused with the
  page "Your change was not saved" (§1.5).
- **Several locations:** most pages show a location picker (`?location=`); with one location
  it is absent.
- **Messages after a post** come back as a flash message or a query flag (`?saved=1`,
  `?error=…`). Each sheet's States name them.
- **Dates and times** are in the business's zone; "today" is the location's business date.
- **Widths:** 375 px and 1280 px for every screen.

---

## 1. Step 1 — Foundation (RD-1)

**Built 2026-12-27.** "Shows today" below is the application before it. The navigation's list is
`app/web/navigation.py` (`nav.html` is gone), the phone bar `partials/app/phone_nav.html`, and the
error pages `templates/errors/`.

### 1.1 Application shell and navigation
- **Route · template:** every `/app` page · `layouts/app.html`, `partials/app/header.html`,
  `nav.html`, `business_switcher.html`, `partials/shared/log_out.html`, `footer.html`.
- **Who:** each link keeps its own permission check (`nav.html`).
- **Job:** reach any task in two taps (WF-23); see where you are.
- **Shows today:** one strip of 20 links (Owner) or 15 to 17 (Employee): Today, Inventory,
  Items, Products, Scan, Receiving, Deliveries, Counts, Expiring, Sales, Import, Usage,
  Production, Waste, Exceptions, Promotions, Reorder, Suppliers, Reports, Settings.
- **Designed (B-4):**
  - desktop groups: Today; Stock (Inventory, Counts, Expiring, Items); Receiving (one area,
    Suppliers); Use (Sales, Import, Usage, Production, Waste); Menu (Products); Review
    (Exceptions, Reorder, Promotions, Reports); Settings;
  - phone bar: Today, Receive, Count, Waste, More. More holds everything else the person may
    open.
- **Scan (C-110):** the last page of Stock on desktop (Inventory, Counts, Expiring, Items, Scan),
  under Stock in More on the phone, and a secondary "Scan" action in the page header of the
  receiving area (all three tabs), of Counts and of a count in progress. It is not a tab. The audit asks that the by-hand receiving card link it (RCV-11).
- **Approved change (C-117, C-119 (1)):** the header shows the counted o. From 720 px it
  needs a layout of its own, up to 1079 px: with Vontry's typefaces the header drawn in RD-6b needs
  786 px, 903 px with several businesses and 1022 px with a 43-character name (measured in Chromium,
  2026-12-24; C-119's "about 870 px" was measured with fallback fonts).
- **Approved change (C-120):** until step 4, "Receive" on the phone opens `/app/receiving`, and
  Deliveries is in More. On a touch screen the mark and every control in the header and More are at
  least 44 px high. A page with no link of its own marks the link it belongs to:

  | Page | Marked |
  |---|---|
  | An item, its history, recipes using it, adjusting it, categories, adding or importing items | Stock · Items |
  | A count, the opening count | Stock · Counts |
  | A batch | Stock · Expiring |
  | An invoice review; a delivery; a supplier | Receiving · Receiving; Deliveries; Suppliers |
  | The waste log | Use · Waste |
  | A product, a recipe | Menu · Products |
  | Valuation, health, the weekly report | Review · Reports |
  | Team, locations, connection, mappings, plan, history, exports, alerts, two-step, deletion | Settings |
  | A refused save (§1.5) | Nothing |

- **Approved change (owner, 2026-12-26; RD-1 round 1):** where the browser has no `popover`, the phone
  bar's More is a link to the same list at the foot of the page. A group with one page keeps its second
  row. With several businesses the switcher's list alone names the current one; with one, its name takes
  up to two lines and is then cut.
- **States:** current page (`aria-current`); one business or several; a group or bar item the
  person cannot open is absent, never disabled.
- **Audit:** **FLR-01**, FLR-02, ONB-12, **INV-01** (navigation half), **RCV-01** (navigation
  half), ROR-09, FLR-14 (Scan clipped).
- **Keep:** every route and permission check; log out as a POST.
- **Must not:** hide a link from someone who holds its key; add a page.

### 1.2 Page header and screen pattern
- **Template:** the `page_header` macro (`components/structure.html`); pages that still write
  their own `<h1>` and back link take it in their step.
- **Job:** title, location, the primary action and back navigation where relevant, in a consistent place; their exact composition is open to design (handoff §4 P8, C-96).
- **Order of every screen (brief §4.5):** header; needs attention for this screen; the work;
  history with a link to the rest. A reference order: a workflow may depart from it where that
  helps the task (handoff §4 P5).
- **States:** with and without a primary action; with a location; with a back link.
- **Audit:** DSH-02, INV-13, REC-13, SET-08 (P8).
- **Must not:** put a second primary action on a screen.

### 1.3 Notices and banners
- **Templates:** `partials/shared/session_notices.html`, `partials/app/business_notices.html`,
  the `notice` and `flash` macros (`components/feedback.html`).
- **Kinds:** info, success, warning, error (no information hue: F5); the five banners of §0.3.
- **Order (C-109):** most serious first: deletion; trial, grace or read-only; support access;
  email not confirmed (info, "Confirm your email to invite your team and read invoices."); the
  two-step reminder. None has a close button or times out; each leaves when its cause is fixed.
- **Approved change (C-119 (6)):** the support banner is seen by Vontry's support, not the business,
  and keeps its "Leave" button.
- **Approved change (C-121):** only an Owner gets the action on the deletion and subscription banners.
  Everyone else gets no button and these words (the dates and days are examples):

  | Banner | Owner's action | Words for everyone else |
  |---|---|---|
  | Deletion scheduled | "Keep it" | "This business will be deleted on 24 Jan 2027. Ask an Owner if it should be kept." |
  | Trial ending | "See the plans", `/pricing` | "5 days left of your trial." |
  | Payment failed, in grace | "Update your card", `/app/subscription` | "The last payment did not go through. An Owner needs to update the card within 6 days to keep receiving and counting stock." |
  | Read-only: trial ended | "Subscribe", `/pricing` | "Your trial has ended. Your inventory is still here and still syncing; an Owner can subscribe to change it again." |
  | Read-only: payment failed | "Update your card", `/app/subscription` | "We could not take payment. An Owner needs to update the card to start receiving and counting again." |
  | Read-only: paused | "See your plan", `/app/subscription` | "Your subscription is paused. Your inventory is still here and still syncing. Ask an Owner about it." |
  | Read-only: subscription ended | "Subscribe", `/pricing` | "Your subscription has ended. Your inventory is still here and still syncing; an Owner can subscribe to change it again." |

  An Owner reads today's words. With no POS connected, "and still syncing" is left out for everyone.
- **Not folded (C-120 (3)):** every banner stays open, on a phone too.
- **States:** one banner; several stacked; a banner with its action (send again, Subscribe,
  Turn it on).
- **Audit:** ONB-10 (the verification banner's wording for a Standalone owner), SET-13 (visual
  half only: showing the two-step reminder less often is scope, audit §1.4).
- **Keep:** every banner and its condition. Placement may change; none may be dropped.

### 1.4 The other layouts
- **Templates:** `layouts/auth.html` (sign-in pages, §2), `layouts/marketing.html` with
  `partials/marketing/` (§6), `layouts/founder.html` with `partials/founder/` (§7.14).
- **Job:** the frame each surface shares; step 1 designs the frames, later steps their pages.
- **Approved change (owner, 2026-12-26; RD-1 round 1):** the page grain goes, on every surface. The
  founder header reuses the application header's classes, with its own two links and no phone bar. On a
  public page with a dark section the header's button is secondary.
- **Changed (owner, 2026-12-27):** the public pages share one footer, the landing page's; signing in and
  signing up have none, so a page there that names support links the address itself.

### 1.5 Not on your plan
- **Route · template:** any write refused by the plan or by a read-only business · 
  `app/not_entitled.html` (status 402).
- **Shows:** "Not on your plan", what was refused, links to `/pricing` and `/app`.
- **Approved change (C-122):** the title is "Your change was not saved". "See the plans" shows only to
  an Owner; everyone else reads "Ask an Owner to subscribe."
- **Approved change (owner, 2026-12-26; RD-1 round 1):** its top edge is crimson: the change was refused
  and nothing was saved (C-103, C-112 (2)).
- **Audit:** SET-09 (the refused verb printed raw).
- **Keep:** the link to `/app` for everyone and to `/pricing` for an Owner; nothing on the page writes.

### 1.6 A page the role does not include
- **Route · template:** any page refused by `require_permission` (status 403) · none today: the
  answer is JSON.
- **Approved change (C-122):** in the application's frame, "You can't open this page", "Your role at the business (by its name)
  doesn't include it. If you need it, ask an Owner or Administrator.", and a link back.
- **Keep:** the status code and every permission check; a script still gets JSON. A refusal for another
  reason keeps its own words ("Confirm your email address first…", `require_verified`): it is not
  about the person's role.

---

## 2. Step 2 — First run (RD-2)

The checklist's other steps open screens designed in their own step:

| Checklist step | Opens | Sheet |
|---|---|---|
| Set up your location | `/app/locations` | §7.4 |
| Add your items | `/app/items/import` | §2.7 |
| Count your stock | `/app/onboarding/count` | §2.9 |
| Add your suppliers | `/app/suppliers` | §4.6 |
| Create recipes for your top sellers | `/app/products` | §5.14 |
| Choose how sales arrive | `/app/sales/daily`, the sales file import, or connecting a POS | §3.11, §7.12 |
| Map your Square products (Connected) | `/app/mappings` | §7.13 |
| Set your alerts | `/app/settings/alerts` | §7.3 |
| Receive a delivery | `/app/deliveries` | §4.3 |
| Invite your team | `/app/team` | §7.6 |

*Built 2026-12-29 as the owner approved it on the working pages (C-126). ONB-01 to ONB-09 and ONB-13 are
answered; ONB-10 and ONB-12 were in RD-1, and ONB-11 is Today's (RD-3).*

### 2.1 Sign up
- **Route · template:** `GET/POST /signup?token=…` · `auth/signup.html`, or `auth/signup_link_gone.html`
  for a link that opens nothing (C-127, ADR-0115). Without a link, `/consultation` (§6.4).
- **Who:** someone with the link the founder sent after a consultation.
- **Job:** create a business and an account.
- **Primary action:** "Create workspace".
- **Shows:** business name, the link's email (read-only) and plan, password, acceptance of the Terms.
- **States:** empty; error (the field at fault marked, the rest kept but for the password); a used,
  withdrawn, expired or unknown link, which all say the same.
- **Audit:** ONB-01, ONB-02, ONB-13.
- **Keep:** one action; the Terms acceptance, which is recorded (C-85).
- **Must not:** print a price or a trial length (they come from the catalogue and settings).

### 2.2 Checkout hand-off and "You are subscribed"
- **Routes · templates:** after sign-up · `auth/to_checkout.html` (POST
  `/billing/checkout`); `GET /billing/success` · `app/billing_success.html`.
- **Who:** the new Owner (`subscription.manage`).
- **Job:** hand over to Stripe Checkout; come back subscribed.
- **Primary action:** "Continue to payment"; on return, the way into the app.
- **States:** the choice, "Continue to payment" or "Skip for now"; returned. It no longer submits itself
  (C-126).
- **Audit:** ONB-03 (whether Checkout asks for a card), ONB-04, SET-10.
- **Must not:** type "30 days": the trial length is a setting (defect D-5 fixes today's page).

### 2.3 Confirm your email
- **Route · template:** `GET/POST /verify-email` · `auth/verify_email.html`.
- **Who:** anyone with the emailed link.
- **Primary action:** "Confirm my email" (an emailed link opens a page whose button posts,
  ADR-0031).
- **States:** a live link; an expired or used link ("Links work once and for 48 hours").
- **Keep:** the button that posts; the expiry wording.

### 2.4 Log in, the two-step code, forgotten and new password
Not named in B-8's steps; designed here because they share sign-up's layout (confirmed, C-126).
- **Routes · templates:** `/login` · `auth/login.html`; `/login/code` ·
  `auth/mfa_challenge.html`; `/password/forgot` · `auth/forgot_password.html`;
  `/password/reset` · `auth/reset_password.html`.
- **Primary actions:** "Log in"; the code's submit; the forgot and reset submits.
- **States:** error (one wording that reveals nothing, ADR-0032); "password was reset"; a
  recovery code instead of the authenticator code; a throttled attempt.
- **Audit:** ONB-13.
- **Keep:** login errors that reveal nothing; one action per page.

### 2.5 Join a business (invitation)
- **Route · template:** `GET/POST /invitations/accept` · `auth/accept_invitation.html`.
- **States (six):** expired or used ("That invitation has expired"); log in first; signed in as
  someone else (log out); sign in to accept; create an account; error.
- **Primary action:** "Join <business>".
- **After:** an Employee lands on Today (§3.1).

### 2.6 Getting set up (the checklist on the dashboard)
- **Route · template:** `/app` · top of `app/dashboard.html`; POST `/app/onboarding/payments`
  (step 0), `/app/onboarding/skip`.
- **Who:** Admins (`settings.manage`) answer step 0 and skip steps.
- **Job:** see the next step and do it.
- **Shows:** step 0, "How do you take payments today?" (which decides how sales arrive); the
  9–10 steps (one more when Connected), each with title, hint, link, and done or skipped,
  computed from the business's records.
- **Primary action:** the next open step.
- **Also:** Skip per step; take a skipped step back up; Show (hidden steps).
- **States:** step 0 unanswered; in progress; a skipped step; all done (the checklist goes away).
- **As built (C-126):** step 0 is step 1 of the list; the card sits under the page's title, with the next
  step's button and the list folded beneath it. The page each step opens ends with the next step.
- **Approved change (C-114):** "Count your stock" comes right after "Add your items"; every other
  step keeps its order, and when a step is done does not change.
- **Audit:** **ONB-05**, ONB-06, ONB-07, ONB-08, ONB-09 (Skip's size).
- **Keep:** every step skippable and computed from records.
- **Must not:** store progress beyond what is stored today (step 0, skipped steps, the opening
  count's time).

### 2.7 Add items: file import and its preview
- **Routes · templates:** `GET/POST /app/items/import` · `app/item_import.html`;
  `GET/POST /app/items/import/{digest}` · `app/item_import_rows.html`.
- **Who:** Managers (`item.edit`).
- **Flow:** choose a CSV, "Check the file"; the preview lists refused rows with why, and ready
  rows; "Add the N ready items".
- **Also:** a link to Quick add.
- **States:** no location yet; a file with refused rows; nothing ready; imported.
- **Keep:** "Nothing is added until you have seen every row".

### 2.8 Quick add
- **Route · template:** `GET/POST /app/items/quick-add` · `app/item_quick_add.html`.
- **Who:** Managers (`item.edit`).
- **Shows:** a grid: Name, Unit, On hand, Reorder point, Cost per unit, Category.
- **Primary action:** "Add these items".
- **States:** no location yet; refused rows, which stay in the grid with why while the others are added.
- **As built (C-126):** Unit is a list; on a phone each row is a card, one empty card at a time.
- **Money:** Cost per unit is in the grid. Every preset that holds `item.edit` also sees costs,
  so the page has no cost-free form [CODE].
- **Audit:** ONB-08.

### 2.9 Count your stock (the opening count)
- **Route · template:** `GET/POST /app/onboarding/count` · `app/opening_count.html`.
- **Who:** Floor (`count.record`).
- **Job:** give every item its real starting quantity on one screen.
- **Shows:** a location picker (several locations); under each category, the item, the recorded quantity and
  the quantity field with − and + (C-108), with a unit choice where the item has packages.
- **Primary action:** "Save the count".
- **States:** no location; no items; refused (nothing saved, everything typed still there); saved.
- **Audit:** ONB-08, ONB-09 (44 px, `size=7` inputs).
- **Keep:** one screen; it posts openings and counts through the ledger (nothing else changes
  a quantity).

---

## 3. Step 3 — Floor (RD-3)

### 3.1 Today
- **Route · template:** `/app/floor` · `app/floor.html`; POST `/app/floor/person`.
- **Who:** Everyone; Employees land here.
- **Job:** an Employee's shift (WF-23): see what needs attention, then do the next task.
- **Shows:** on a shared device "Who's working?" (members by name, "That's me"); needs
  attention (out of stock, low stock, waste risk, expired batches unresolved, expiring soon; at
  most five, then a count of the rest); the task tiles the person may use, in WF-23's order:
  Receive a delivery, Make a batch, Log waste, Expiring, Count, and with `sales.record` Today's
  sales and Usage.
- **Primary action:** none fixed: the tiles are the work. [OBS: the design may promote the most
  urgent attention row.]
- **States:** shared device, no one picked; picked; nothing needs attention; more than five.
  C-100, clarified 2026-12-21: with no one picked the line reads "Signed in as <name> · Pick
  who's working" and records name the account (no prompt at sign-in); after any pick, "That's me"
  included, it reads "Working as <name> · Change".
  C-115 (T4B.04): the prompt to set a PIN shows to every active member without one, and only in a
  business with at least one active Employee account. It goes when the last one is deactivated and
  can show again when one is added or reactivated. Nothing is stored to decide it.
  C-98 adds: the pick lapsed after a quiet spell (Today asks again who is working).
- **Approved change (C-119 (5)):** a save after the lapse keeps everything typed; a photo or file
  must be chosen again, and the page says so.
- **Approved change (C-98; C-99: the lapse after 2 minutes built in RD-3, the PIN in R1.1):**
  the picker becomes "Working as Name · Change" (FLR-04). It shows who is working and does not
  prove it: waste and a posted count confirm the person with their PIN at the save (§3.3,
  §3.4). Design "Change" as a sheet that can hold a PIN pad later. With the PIN (T4B.04), picking a
  name takes that person's PIN, and so do voiding waste, throwing away a lot, the opening count and
  voiding a production run (C-105); an own phone, where nobody was picked, shows none of it.
- **Audit:** **FLR-03**, FLR-04, ONB-11, FLR-02 (the Receive tile opens Deliveries).
- **Keep:** tiles with a title and a one-line hint at 88 px; 48 px picker controls; no costs.
- **Must not:** let anyone but the shared account pick, or offer someone without an active
  membership (ADR-0073).

### 3.2 Counts
- **Route · template:** `GET/POST /app/counts` · `app/counts.html`.
- **Who:** Everyone sees history; Floor (`count.record`) starts one.
- **Primary action:** "Start counting".
- **Shows:** the start form (location, scope: category, area or item); History: Count, Where,
  Status, Items, Adjusted, To review, Variance.
- **States:** no counts; an open count (continue it); counts to review; one location or several.
- **Money:** Variance only for cost viewers.
- **Audit:** FLR-07, REC-07.

### 3.3 A count session
- **Route · template:** `/app/counts/{id}` · `app/count_session.html`; POST
  `…/lines` (save one item), `…/post`.
- **Who:** Floor (`count.record`) counts; everyone may open it.
- **Flow:** one card per item, grouped by area; Counted (in a unit or a package), Unit, Reason;
  "Save" per item; then "Post count". Posting compares each line with the balance at its own
  time and posts the variances under the lock (ADR-0047).
- **Primary action:** "Post count" (permanent).
- **States:** open; an item counted (pill); nothing counted; posted (Item, Counted, Expected,
  Variance, At cost, Reason, Counted by; lines needing review).
  C-98 adds, on a shared device: "Post count" asks for the person's PIN (asked, wrong PIN).
  C-107: "Post count" opens a page that lists what posting does; only its button posts. On a
  shared device the PIN is on that page: the consequences, then the PIN, then "Post count" (blue);
  the fourth digit submits nothing (C-112).
- **Money:** At cost and the variance's value for cost viewers.
- **Audit:** **FLR-05** (component half; a blind count is scope), FLR-06, FLR-08, FLR-15,
  REC-04, REC-05, **REC-06** (copy half; the variance before posting is scope).
- **Keep:** the per-item save that survives an interruption; "counted" pills; Expected shown.
- **Must not:** compute a variance before posting (audit §1.4).

### 3.4 Waste
- **Route · template:** `GET/POST /app/waste` · `app/waste.html`; POST `/app/waste/{id}/void`.
- **Who:** Floor (`waste.record`).
- **Flow:** pick a product size or an item; How much, Unit, Why (a reason), Which batch,
  Note; "Log waste". Back on the list: "Waste logged. You can void it for 30 minutes." and Your
  recent waste.
- **Primary action:** "Log waste" (≤ 3 taps, PERF-05).
- **Also:** Void (for 30 minutes), through a confirm page (C-107) that takes the PIN on a shared
  device (C-112); a link to the waste log
  (`reports.operational`).
- **States:** nothing picked; picked with batches; refused below zero (DR-08); logged; voided.
  C-98 adds, on a shared device: "Log waste" asks for the person's PIN (asked, wrong PIN); PERF-05's
  3 taps count without it (C-99).
- **Audit:** **WST-01**, WST-02, WST-03, WST-04, WST-05, **WST-06** (copy half; an Employee
  override is scope), WST-08.
- **Keep:** reasons required and kept by name; recent waste on the page; "Voided. The stock is
  back."; Void labels naming quantity and time.
- **Must not:** store favourites (a "recent" group read from entries is allowed).

### 3.5 Waste log
- **Route · template:** `/app/waste/log` · `app/waste_log.html`; reasons: POST
  `/app/waste/reasons`, `…/{id}`.
- **Who:** Cost viewers (`reports.operational`); void after 30 minutes with `waste.void`;
  reasons with `settings.manage`.
- **Shows:** filters (location, reason, item, person, dates); Entries (When, What, Why, Who,
  Cost); Report (by reason, by person, top items by cost, by product); Found short at counts;
  Reasons.
- **States:** no entries; uncosted entries; a voided entry.
- **Money:** every cost. Every preset that opens the log also sees costs [CODE].
- **Audit:** WST-08, WST-11.
- **Keep:** "Found short at counts"; a CSV for each table (`data.export`).

### 3.6 Adjust stock
- **Route · template:** `GET/POST /app/catalog/{id}/adjust` · `app/stock_adjust.html`.
- **Who:** Managers (`adjustment.create`); below zero with `adjustment.override_negative`.
- **Shows:** Add or Remove, quantity, unit, reason, override.
- **Primary action:** "Post adjustment".
- **States:** error with kept values; refused below zero; override allowed.
- **Audit:** WST-07, WST-09, WST-10.
- **Keep:** values kept on error.

### 3.7 Production
- **Route · template:** `GET/POST /app/production` · `app/production.html`; POST
  `/app/production/{id}/void`.
- **Who:** Floor (`production.record`); void after the window with `production.void`.
- **Flow:** pick an item; the proposal (It takes, Amount, On hand; the times-the-recipe field);
  "Record it"; the printable label (code, made, use by).
- **Primary action:** "Record it".
- **States:** nothing makeable; a proposal with short inputs (it goes below zero, PD-15); a
  problem; recorded with its label; recent runs; voided (through a confirm page, C-107, that
  takes the PIN on a shared device, C-112).
- **Audit:** FLR-09, FLR-10.
- **Keep:** the printable label.

### 3.8 Expiring
- **Route · template:** `/app/expiring` · `app/expiring.html`; POST `…/{batch}/dispose`,
  `…/{batch}/remove`, `…/label`, `…/perishable`, `…/settings`.
- **Who:** Everyone reads; dispose with `waste.record`; date or remove with `count.record`;
  "Never expires" with `item.edit`; settings with `alerts.configure`.
- **Shows:** the lots (Item, Best before, On shelf, Won't sell in time, At cost, Do this);
  coverage; Date stock already on the shelf; Expiry settings.
- **Primary action:** per lot, the action its status calls for (today a "Do this" pill that is
  not a button, beside Dispose and Remove); "Dispose" for an expired lot.
- **States:** no dated stock; expired, at risk, sell first, no signal; notices after labelling,
  removing, disposing, saving; errors (invalid, empty, days, undated).
- **Money:** At cost and the stat cards' money for cost viewers.
- **Audit:** **EXP-01**, **EXP-02**, EXP-03, **EXP-05**, EXP-06, EXP-07 (wording only; markdown is
  R2), EXP-08, EXP-09, EXP-11, EXP-12. EXP-04 is defect D-1.
- **Keep:** urgency then date; pills in colour and words; "The stock level does not change"
  when dating; "Never expires"; lot-named labels on Dispose and Remove.
- **Approved change (C-107):** throwing away a lot opens a page that lists what it does; only its
  button posts. On a shared device the PIN is on that page, before the button (C-112).
- **Must not:** offer a markdown action (R2).

### 3.9 A batch
- **Route · template:** `/app/expiring/batches/{id}` · `app/batch.html`; POST `…/count`.
- **Shows:** the batch (lot code, item, status), Every movement (Day, What, How, Change, Holds
  after, Why).
- **Primary action:** "Record the count" (`count.record`).
- **States:** counted; invalid; expired; depleted; no history; prepared item.
- **Audit:** EXP-10 (Dispose belongs here as on Expiring), EXP-11.
- **Keep:** the full movement history and the label card.

### 3.10 Usage
- **Route · template:** `GET/POST /app/usage` · `app/usage.html`.
- **Who:** `sales.record` (Managers; Employees when the Owner allows, PD-37).
- **Shows:** Since <date>: Ingredient, Used by sales, Manual usage; Manual usage records (When,
  What, Why, By).
- **Primary action:** "Record usage".
- **Audit:** FLR-11.
- **Keep:** sales use and manual usage shown apart.

### 3.11 Daily sales
- **Route · template:** `/app/sales/daily` · `app/sales_daily.html`; POST `…/daily`, `…/close`,
  `…/reopen`, `…/settings`.
- **Who:** `sales.record`; the Employees switch with `settings.manage`.
- **Shows:** a day and location; each product size and how many sold.
- **Primary action:** "Save the day" ("nothing sold" confirms a day without sales).
- **Also:** Mark closed (with a reason); Reopen the day; the Employees switch.
- **States:** no sizes; a saved day; a changed day (needs a reason); closed; no sales; a POS day
  (refused).
- **Audit:** FLR-12, FLR-13 (the switch's place; the default itself is PD-37).

### 3.12 Scan
- **Route · template:** `/app/scan` · `app/scan.html` (one of the four pages with a script).
- **Who:** Everyone opens it; receive with `receiving.post`; count and date with
  `count.record`; link a code with `item.edit`.
- **Flow:** Start camera (Light, Stop); a code is looked up; then Receive, Correct count or Link
  this code; a quantity; Confirm: "Received X. Now Y on hand". Scan the date: Use it or Retake.
- **Primary action:** "Confirm" on each result.
- **States:** camera off; scanning; not found (link it); found; confirmed; no camera (type the
  code, "Look up"); reading a date.
- **Audit:** FLR-14, RCV-11.
- **Keep:** "Nothing changes until you confirm it".
- **Placement (C-110):** in Stock, and from the receiving area, Counts and a count in progress.
- **Must not:** need more script than today's page.

---

## 4. Step 4 — Receiving (RD-4)

### 4.1 The receiving area (B-5)
- **Routes:** today's `/app/receiving`, `/app/deliveries` and `/app/suppliers` as one area with
  three tabs: **Pending**, **Receive**, **Suppliers**.
- **Who:** Floor (`receiving.record`) for Pending and Receive; Everyone (`reorder.view`) for
  Suppliers.
- **Job:** turn what is on the truck into stock correctly, flag what is wrong, know what
  changed.
- **Tabs are links**, and work without JavaScript. Which route serves which tab is settled when
  the step is built; no new route is needed [OBS: the Pending tab reads both draft lists].
- **Audit:** **RCV-01**, RCV-06.

### 4.2 Pending
- **From:** `receiving.html` (Recent deliveries) and `deliveries.html`.
- **Shows:** draft invoices and draft deliveries in one list (Date, Supplier, Invoice, Lines,
  Total, Status), each linking to its review or delivery; for cost viewers, the month's received
  value as an arc from the 1st to the last day, labelled "received at invoice cost".
- **States:** nothing pending; drafts of both kinds; a reading in progress.
- **Money:** Total and the arc only for cost viewers.
- **Audit:** RCV-05 (names and underscores), RCV-08 (reader statistics move to the foot, Owner
  only).
- **Designed:** "Saved as a draft" on each draft (RCV-06).
- **Keep:** "nothing is in stock until it is posted".
- **Must not:** say "spent" or "paid" (Vontry records no payment).

### 4.3 Receive
- **From:** the upload card of `receiving.html` (POST `/app/receiving`, which also needs a
  confirmed email) and "Start a delivery" on `deliveries.html` (POST `/app/deliveries`).
- **Shows:** two entries side by side: "Have the paper? Photograph it" (location, kind, files;
  "Upload and read"); "No paper? Enter it" ("Start a delivery"), linking the scanner.
- **States:** no location; upload error; email not confirmed (the photo entry needs it).
- **Audit:** RCV-01, RCV-09, RCV-11.

### 4.4 Invoice review
- **Route · template:** `/app/receiving/{id}` · `app/receiving_review.html`; POST `…/apply`,
  `…/pages`, `…/reparse`.
- **Who:** Floor (`receiving.record`) reviews; `receiving.post` posts; `receiving.edit_costs`
  changes costs; `item.edit` makes a new item from a line.
- **Flow:**
  1. **Reading.** After upload the page says the invoice is being read and refreshes every 4 s.
  2. **Lines.** Each line shows what the invoice says (its raw text), the item it matched,
     Invoiced, Arrived, Kept, a reason when less is kept, best-before, and (for cost viewers)
     the line total. Unmatched lines come first under "No match found", each with "New item" as
     a visible button (C-72); then lines that differ; then lines that match.
  3. **Row state** in colour and words (C-109: `matches` healthy; `short`, `over`, `refused` and
     `unmatched` attention): "Matches"; "Short 2" or "Over 1" (amber); refused; no
     match. Invoiced and Arrived always as numbers (no "same" placeholder).
  4. **Problems** listed at the top, each tied to its line.
  5. **Before posting (C-118):** "Post delivery" opens a page of its own: "N lines add to stock, M
     new items, K left out. Posting is permanent." Only that page's button posts. The ticks and
     quantities reach it without being saved; how is settled in RD-4's feasibility review.
  6. **Post.** Each kept line becomes a receipt; differences open a receiving discrepancy; new
     batches for dated lines; then "What this delivery changed in costs" for cost viewers.
- **Approved change (C-119 (3)):** Invoiced, the supplier and the invoice number stay editable until
  posting, as today; the line total does with `receiving.edit_costs`.
- **Approved change (C-113):** typing in a line's item picker filters its A–Z list in the page,
  with no reload, and keeps every unsaved tick and quantity; without JavaScript the full A–Z list
  shows. No search on the server.
- **Primary action:** "Post delivery" (today "Receive ticked lines").
- **Also:** tick or untick a line; Add and read again (more pages); Read it again; back.
- **States:** reading; read failed or refused (receive by hand instead); no lines; problems;
  new items to make; lines to choose; posted (with batches); already posted; photo deleted;
  several pages; image pages shown beside the lines.
- **Money:** line totals, "the lines add up to / the invoice says", cost changes (cost viewers);
  editing a cost (`receiving.edit_costs`).
- **Audit:** **RCV-02**, **RCV-03**, **RCV-04**, RCV-05, RCV-06, RCV-10. Defect D-6 is checked on
  a device first.
- **Keep:** per-line labels and each problem's description; the totals check; the cost-change
  summary; the draft notice; the safe repeat ("already received").
- **Must not:** show "Ordered" (R1.1); autosave (a new write path); change how lines are matched
  (brief §7 row 16).

### 4.5 A delivery entered by hand
- **Route · template:** `/app/deliveries/{id}` · `app/delivery.html`; POST `…/lines`,
  `…/post`, `/app/deliveries/lines/{id}/remove`, `…/correct`.
- **Who:** Floor records and posts; a posted line is corrected with `receiving.correct` (a
  reversal and a new line, never an edit).
- **Flow:** "Add what arrived": item, Invoiced, Arrived, Accepted (Kept), price, notes, expiry;
  "Add the line" per item; "Post the delivery".
- **Approved change (C-118):** "Post delivery" opens a page that says what posting adds to stock;
  only its button posts.
- **Primary action:** "Post delivery" (one verb with §4.4; today "Post the delivery").
- **States:** draft with no lines; lines open; a price flag; a refused line with its reason; a
  corrected line and its correction; posted.
- **Money:** Price, the line's money (cost viewers).
- **Audit:** **RCV-04**, RCV-05, RCV-06, **RCV-07** (the − / + field, a searchable item field,
  the unit from the item, optional fields collapsed).
- **Keep:** "Kept" as what goes on the shelf; corrections as reversals.

### 4.6 Suppliers (the tab)
- **Route · template:** `GET/POST /app/suppliers` · `app/suppliers.html`.
- **Who:** Everyone (`reorder.view`); add with `supplier.manage`.
- **Shows:** Supplier, Orders by, Delivers, Lead time, Items; each supplier's last three
  deliveries with their state and a link to the rest (brief §7 row 10).
- **Also:** Add a supplier; show inactive.
- **States:** no suppliers; inactive suppliers shown.
- **Must not:** add a new data endpoint for the deliveries [OBS: the supplier page's list is
  enough].

### 4.7 A supplier
- **Route · template:** `/app/suppliers/{id}` · `app/supplier.html`; POST `…/{id}`, `…/active`,
  `…/items`, `/app/suppliers/items/{id}`.
- **Shows:** What they sell us (Item, Their code and name, Comes as, Last price); Deliveries
  (Received, Invoice, Total); the supplier's details (12 fields).
- **Primary action:** none fixed [OBS: the design may make "Add an item they sell" primary for
  `supplier.manage`].
- **States:** deactivated; read-only for someone without `supplier.manage`; no items; no
  deliveries.
- **Money:** Last price, Total (cost viewers).
- **Audit:** RCV-12 (the edit form collapsed), ROR-06 (visual half: the contact details beside
  the reorder list).
- **Keep:** deactivated, never deleted.

---

## 5. Step 5 — Owner (RD-5)

### 5.1 Dashboard
- **Route · template:** `/app` · `app/dashboard.html`, `_sales_status.html`.
- **Who:** Everyone (`inventory.view`); money for cost viewers.
- **Job:** the Owner's week (WF-24): is anything wrong, what did it cost, where to go.
- **Shows:** the checklist on a first run (§2.6); sales status per location (Connected health or
  Standalone's last day and missing days); completeness; Needs attention (severity, subject,
  money at stake, fix link); the period and location control; the period's figures (stock on
  hand and five more stat cards); the stock table (Item, Type, On hand, Reorder at, Cover, Uses
  per day, Value, Order, Status, Record count).
- **Primary action:** the first needs-attention row's fix [OBS]; the header's actions today are
  Sync now, Receive delivery and Add item.
- **To fix (owner, 2026-12-27):** the "Incomplete" notice touches the header's actions, with no space
  between them. It did before RD-1 too; the owner left it for this step.
- **States:** first run; nothing needs attention; more than shown; incomplete sales; connected,
  stale, failing, revoked; Square messages (`?connected`, sync failed, first sync failed); a
  period error; several locations.
- **Money:** every value, money at stake and the money cards (`inventory.view_costs`,
  `reports.financial`); an Employee or Read-only view without them.
- **Audit:** **DSH-01**, DSH-02, DSH-03, DSH-04, DSH-05, DSH-06, **DSH-07**, DSH-08, DSH-10,
  **INV-01** (the stock table against Items), REC-10, ROR-07.
- **Keep:** severity order with money gated; "In each location's own business days"; "Covered N
  of M expected days"; "Estimated at today's costs"; "On hand is the ledger balance".

### 5.2 Exceptions
- **Route · template:** `/app/exceptions` · `app/exceptions.html`; POST `…/{id}/acknowledge`,
  `…/{id}/dismiss`.
- **Who:** Everyone (`exception.view`); acknowledge and dismiss with `exception.resolve`.
- **Shows:** open and closed lists: Severity, What, Where, At stake, Seen or Closed; the fix link
  per kind; occurrences.
- **Primary action:** per row, its fix.
- **Also:** Acknowledge; Dismiss with a required reason.
- **States:** none open; open, acknowledged; closed by the system, fixed or dismissed (with the
  note).
- **Money:** At stake (cost viewers); financial kinds hidden without costs.
- **Audit:** **REC-01**, **REC-02** and **REC-03** (each row links to the record that fixes it;
  defect D-2 supplies the links), REC-08, REC-14.
- **Keep:** fix the cause or dismiss with a reason; nothing else closes one.

### 5.3 Reorder
- **Route · template:** `/app/reorder` · `app/reorder.html`; `/app/reorder.csv`.
- **Who:** Everyone (`reorder.view`); the CSV with `data.export`.
- **Shows:** a group per supplier, soonest order first (Order by <date>); Item, On hand, Use per
  day, Order (whole packs), Why this number; the tuning form (window and assumptions).
- **Primary action:** none that orders (AC-ROR-05) [OBS: the list is the work; the CSV is
  secondary].
- **States:** nothing to order; no supplier; count first; no usage; sales incomplete (count-based
  fallback named).
- **Audit:** **ROR-01**, **ROR-02**, **ROR-03**, ROR-04, **ROR-05**, ROR-06 (visual half), ROR-08
  (with D-2).
- **Keep:** "Nothing is ordered for you"; whole packs; "Count first"; soonest first; the
  incomplete-sales note; the CSV.
- **Must not:** place or log an order (WF-06, R1.1).

### 5.4 Reports
- **Route · template:** `/app/reports` · `app/reports.html`; `/app/reports.csv`.
- **Who:** Cost viewers (`reports.operational`; money with `reports.financial`).
- **Shows:** one period and location form; Where the sales come from (coverage, origins);
  Consumption; Cost of sales; Count-based usage; Count variance; Expiry losses (past its date,
  still held); Receiving (discrepancies, price changes); Margins.
- **States:** a period error; each table empty; uncosted rows; incomplete margins.
- **Money:** throughout. Every preset that opens Reports also sees costs, so no cost-free
  version is needed [CODE].
- **Audit:** DSH-05, DSH-09 (contents and anchors are visual; one page per report is scope),
  DSH-10.
- **Keep:** a CSV link on every table; "estimated at today's costs"; origin labels.

### 5.5 The weekly summary page
- **Route · template:** `/app/report` · `app/report.html`.
- **Who:** Cost viewers (`reports.financial`).
- **Shows:** Week of …; sales last week; low stock; needs attention with money at stake.
- **Audit:** DSH-05.

### 5.6 Inventory value
- **Route · template:** `/app/valuation` · `app/valuation.html`.
- **Who:** Cost viewers (`reports.financial`).
- **Shows:** as of a date and a location: Item, Location, Held, Cost, Value; items without a
  cost.
- **Audit:** DSH-05, DSH-11.
- **Keep:** the basis stated; items without a cost listed.

### 5.7 Inventory health
- **Route · template:** `/app/health` · `app/health.html`.
- **Who:** Cost viewers (`reports.operational`).
- **Shows:** the score and its five dimensions; last nights (Night of, Score, Status); findings
  with links.
- **Audit:** DSH-12 (no link from the dashboard).

### 5.8 Promotions
- **Route · template:** `/app/promotions` · `app/promotions.html`; POST `…/accept`,
  `…/dismiss`, `…/snooze`, `…/{id}/end`.
- **Who:** Cost viewers (`reports.financial`); act with `product.edit`.
- **Shows:** Running now (lift, velocity); Suggested (money at risk).
- **Primary action:** "Start markdown" per suggestion.
- **States:** none suggested; started, dismissed, snoozed, ended.
- **Audit:** DSH-10.

### 5.9 Items
- **Route · template:** `/app/catalog` · `app/catalog.html`.
- **Who:** Everyone; add with `item.edit`.
- **Shows:** filters (search, category, status, location, expiring, supplier); Item, Type,
  Category, Where, On hand; low and expiring pills.
- **Primary action:** "Add item" (`item.edit`).
- **States:** no items; inactive items; filtered to nothing.
- **Audit:** **INV-01**, INV-02, INV-03, INV-04.

### 5.10 An item
- **Route · template:** `/app/catalog/{id}` · `app/catalog_item.html`; many POSTs (details,
  levels per location, cost, packages, conversions, codes, deactivate).
- **Who:** Everyone reads; `item.edit` edits; `adjustment.create` adjusts; costs with
  `inventory.view_costs`, setting one with `receiving.edit_costs`.
- **Shows:** Details; Locations (On hand, Reorder at, Par, Minimum, Storage, Stocked); Cost;
  Packages; Conversions; Barcodes and codes; recipes it is part of; history link.
- **States:** inactive; read-only; an error; no packages, conversions or codes.
- **Money:** the Cost section (absent without costs, INV-12).
- **Audit:** **INV-05**, INV-06, INV-07, INV-12, WST-09.
- **Keep:** "deactivated, never deleted"; units only through the item's own conversions.

### 5.11 Add an item
- **Route · template:** `GET/POST /app/catalog/new` · `app/item_form.html`.
- **Who:** Managers (`item.edit`).
- **Primary action:** "Add item".
- **States:** no location; error.
- **Money:** the cost field (cost viewers).
- **Audit:** INV-06.

### 5.12 An item's history
- **Route · template:** `/app/catalog/{id}/history` · `app/stock_history.html`.
- **Shows:** filters (type, dates, person); Day, What, Change, Balance after, Value, Who, Why.
- **States:** no movements; filtered to nothing.
- **Money:** Value (cost viewers).
- **Audit:** INV-13.
- **Must not:** become a business-wide log (a separate task, B-6).

### 5.13 Categories
- **Route · template:** `/app/catalog/categories` · `app/categories.html`.
- **Who:** Managers (`item.edit`).
- **Shows:** Category, Items, Rename, Merge into; Archive and Restore.
- **Keep:** archived, never deleted; merging moves the items.

### 5.14 Products
- **Route · template:** `/app/products` · `app/products.html`; modifiers POST `/app/modifiers`.
- **Who:** Everyone (`recipe.view`); edit with `product.edit`.
- **Shows:** Product, Category, Sizes (price for cost viewers); Sold without a recipe; Modifiers
  (none, scale, add).
- **Primary action:** "Add product".
- **Audit:** INV-10.
- **Keep:** the "Sold without a recipe" list.

### 5.15 A product and a new product
- **Routes · templates:** `/app/products/{id}` · `app/product.html`; `/app/products/new` ·
  `app/product_form.html`.
- **Shows:** Sizes (Size, Price, Status, recipe link, cost and margin for cost viewers);
  Details (production mode).
- **States:** inactive; no sizes; incomplete cost.
- **Audit:** INV-10, INV-11.

### 5.16 A recipe, editing it, applying it to past sales
- **Routes · templates:** `/app/recipes/{kind}/{owner}` · `app/recipe.html`; `…/edit` ·
  `app/recipe_edit.html`; `…/apply` · `app/recipe_apply.html`.
- **Who:** Everyone reads; `recipe.edit` (and `production_recipe.edit` for prepared items) edits
  and applies.
- **Shows:** What goes in; How to make it; Cost at <location>; Versions (From, Saved, What
  changed, in use).
- **Primary actions:** "Save as a new version"; on apply, "Preview" then "Apply to N sales".
- **States:** no version yet; an upcoming version; sales waiting for a recipe; incomplete cost.
- **Audit:** **INV-08** (component half; more rows without a version per row is scope), INV-09.
- **Keep:** versions table and its pill; "+ = an ingredient has no cost"; preview before
  anything is applied to the past; at most 30 days back (C-51).

### 5.17 Recipes using an item
- **Route · template:** `/app/catalog/{id}/recipes` · `app/item_recipes.html`.
- **Who:** Cost viewers (`inventory.view_costs`).
- **Shows:** Recipe, Cost before, Cost now, Change, Margin before, Margin now.

### 5.18 Import sales and its review
- **Routes · templates:** `/app/sales/import` · `app/sales_import.html`;
  `/app/sales/import/{id}` · `app/sales_import_review.html`.
- **Who:** Managers (`sales.import`).
- **Flow:** upload; choose columns (saved per header); match names; preview (Day, Sold; unmatched;
  blocked days owned by another source); "Import the matched days".
- **Audit:** DSH-12 (the review's bare `<h1>`).
- **Keep:** the preview; "importing again changes nothing".

---

## 6. Step 6 — Marketing (RD-6)

### 6.1 Landing page
- **Route · template:** `/` · `marketing/landing.html`, on today's layout: the v3 comps no longer replace
  it (C-124, amending B-3).
- **Sections (brief §4.2):** hero; how stock is held (the ledger); receiving (the invoice photo
  as a draft to check, C-71); dates (batches and expiry); with or without a POS (Connected and
  Standalone); pricing from the catalogue. As built (C-125), the opening text and the plan cards say
  that it works with or without a POS; there is no section for it.
- **Header:** the same on all seven public pages; from 900 px down, a menu holds its links, Log in and the
  legal pages, and from 480 px down Log in is only there (PD-101).
- **Motion** (C-124, ADR-0114): the stock card sells two lattes and falls below its reorder point; the
  delivery note is read, converted and flagged; headings, facts, cards, the loop and the plans arrive as
  they are reached. Each plays once and ends on the page as drawn.
- **Primary action:** "Book a consultation" (§6.4; C-127).
- **Audit:** **MKT-01** (defect D-4), MKT-02, MKT-04, MKT-05: answered in RD-6.
- **Must not:** claim write-back (C-34); name a price or trial length in text; invent metrics,
  logos or testimonials; count a price up; move in a way that changes where anything ends.

### 6.2 Pricing
- **Route · template:** `/pricing` · `marketing/pricing.html`.
- **Shows:** the plans from the catalogue (price, or "announced at launch" when none is set);
  whom each plan suits (MKT-05); what every plan includes; questions.
- **Primary action:** "Ask about <plan>" (§6.4), or "Choose <plan>" for a signed-in Owner.
- **States:** a price set; no price; signed in (`can_choose`); already subscribed
  (`subscribed`: "Go to your plan", a link to `/app/subscription`, in place of "Choose <plan>").
- **Audit:** MKT-03, MKT-05, MKT-06: answered in RD-6. ONB-03 is the sign-up form's (RD-2).

### 6.3 Legal and support pages
- **Routes · templates:** `/terms`, `/privacy`, `/subprocessors`, `/support` · `marketing/…`.
- **Job:** the layout only; the text is T4.12's.
- **As built:** Terms and Privacy list their own headings, beside the text from 1081 px and above it on a
  smaller screen; the sub-processors become one entry after another from 900 px down.
- **Audit:** MKT-06, MKT-07 (contents and type size), MKT-08: answered in RD-6.
- **Keep:** "Never send a password"; the sub-processors table with its notice period; the
  draft banner while it applies.
- **Must not:** edit the legal text.

### 6.4 Book a consultation
- **Route · template:** `/consultation`, `?plan=` from a plan's card · `marketing/consultation.html` (T4.19,
  C-127; the wording is PD-101's).
- **Who:** a visitor, from every public button and from "New here?" on Log in.
- **Primary action:** "Email us to book": the visitor's own email opens, its subject and questions written.
- **Shows:** what is talked through, what to write, what happens next, and what to do with a link that no
  longer works; the support address as text too.
- **Must not:** take or keep anything a visitor types (C-84).

---

## 7. Step 7 — Settings and founder (RD-7)

### 7.1 Settings
- **Route · template:** `/app/settings` · `app/settings.html`.
- **Who:** Everyone; each section by its key.
- **Shows today:** email preferences; the business form (`settings.manage`); password; two-step
  sign-in; sessions (log out all devices); business history; your data; deletion; billing.
- **Approved change (C-111, T4B.04):** "PINs for shared devices" in the business half, for
  `pin.reset` (Manager and above): each member's name, role and whether a PIN is set, nothing more;
  Clear only where the role rule allows, through a confirm page (C-107). The person's half gains
  setting and changing their own PIN after their password (C-101). Not before T4B.04.
- **Designed:** a hub that separates the person's settings from the business's, with
  Connections (POS) under it (P1).
- **States:** saved; errors (name, email; password changed, wrong, short); trial days left;
  subscription ending.
- **Audit:** **SET-01**, **SET-02**, SET-03, SET-07.

### 7.2 Business settings
- **Route · template:** `/app/settings/business` · `app/business_settings.html`.
- **Who:** Admins (`settings.manage`).
- **Shows:** weekly summary (day and hour); defaults (units, production mode); elsewhere.
- **Audit:** SET-03.

### 7.3 Alert settings
- **Route · template:** `/app/settings/alerts` · `app/alert_settings.html`.
- **Who:** Managers (`alerts.configure`).
- **Shows:** the alert email's hour; who receives what (Person, Role, Inventory alerts,
  Expiration alerts, Weekly summary).
- **Audit:** SET-08, SET-12.

### 7.4 Locations and a location
- **Routes · templates:** `/app/locations` · `app/locations.html`; `/app/locations/new` and
  `/app/locations/{id}` · `app/location_form.html`.
- **Who:** Admins (`location.manage`); where sales come from with `subscription.manage`.
- **Shows:** Location, Time zone, Day starts, Open, Status; the form (name, address, time zone,
  business-day cut-off, open days).
- **States:** saved, archived, restored; at the plan's limit; from a POS.
- **Audit:** SET-06 (archive needs its consequence; defect D-3), SET-08.

### 7.5 Where sales come from
- **Route · template:** `/app/locations/{id}/sales-source` · `app/sales_source.html`.
- **Who:** Owner (`subscription.manage`).
- **Flow:** choose POS, by hand or file; "Preview" (what is voided, what counts, the plan that
  follows); "Switch from <date>".
- **Audit:** SET-11.
- **Keep:** preview, then switch; never back past the last count (C-53).

### 7.6 Team
- **Route · template:** `/app/team` · `app/team.html`.
- **Who:** Admins (`team.manage`); an Owner touched only with `owner.manage`.
- **Shows:** Invite someone (email, role, locations); Members (Person, Role, Locations);
  Invitations (Email, Role, Locations, Status).
- **Also:** Save a role; Remove from team (through a confirm page, C-107); Send again; Withdraw.
- **Audit:** **SET-04** (remove needs its consequence; defect D-3), ONB-10.
- **Designed:** members by name, not email (P9).
- **Keep:** the last Owner guarded (DR-27).

### 7.7 Your plan
- **Route · template:** `/app/subscription` · `app/subscription.html`.
- **Who:** Admins (`subscription.view`); the portal with `subscription.manage`.
- **Shows:** plan, status, price, quantity billed; what it includes; what you use against the
  limits.
- **Audit:** SET-09.
- **Keep:** plans read from the catalogue.

### 7.8 Two-step sign-in
- **Route · template:** `/app/settings/mfa` · `app/mfa.html`.
- **States:** off (scan, enter the code); on; recovery codes shown once; a recovery code used;
  unavailable.
- **Audit:** SET-08, SET-13.
- **Keep:** "Shown only this time".

### 7.9 Business history
- **Route · template:** `/app/audit` · `app/audit.html`.
- **Who:** Managers (`audit.view`); business-wide with `settings.manage`.
- **Shows:** filters (category, person); When, Who, What, Where; before and after.
- **Audit:** SET-09 (field keys shown).
- **Keep:** "Nothing here can be edited or removed"; system and support actors named.

### 7.10 Export your data
- **Route · template:** `/app/exports` · `app/exports.html`.
- **Who:** Managers (`data.export`).
- **States:** pending; ready (download for three days, asker only); expired.

### 7.11 Delete the business
- **Route · template:** `/app/settings/deletion` · `app/deletion.html`.
- **Who:** Owner (`account.delete`).
- **Keep:** the whole pattern: password, the window, the export link, "Keep the business". It
  is the model for P4.

### 7.12 POS connection and sync history
- **Routes · templates:** `/app/connection` · `app/connection.html`; `/app/connection/history`
  · `app/sync_history.html`.
- **Who:** Admins (`pos.manage`).
- **Shows:** health (last successful read, failed reads, waiting events, token, unmapped
  products); catalog; sales (lines from, refunds); locations and which of the business's tracks
  each; the run history.
- **States:** no connection; active; revoked; copies due for deletion or deleted (C-82).
- **Approved change (C-107):** Disconnect opens a page that lists what disconnecting does.
- **Audit:** **SET-05** (disconnect needs its consequence; defect D-3), SET-08, REC-09, REC-13.

### 7.13 Product mapping and reprocessing
- **Routes · templates:** `/app/mappings` · `app/mappings.html`;
  `/app/mappings/products/{id}/reprocess` · `app/mapping_reprocess.html`.
- **Who:** Managers (`mapping.manage`).
- **Shows:** POS products (Sold unmapped, Your size, suggestions); POS modifiers (Your
  modifier); the reprocessing preview.
- **Audit:** REC-11, REC-12.
- **Keep:** the preview; at most 30 days back (PD-17).

### 7.14 Founder console
- **Routes · templates:** `/founder/verify`, `/founder`, `/founder/tenants/{id}`,
  `/founder/health`, `/founder/signup-links` · `founder/…`.
- **Who:** `FOUNDER_EMAILS` with a fresh code; 404 to anyone else.
- **Shows:** find a business; a business (enter as support with a reason and a time box, needs
  attention, recent jobs with Run again, sync runs, support visits); health across businesses; sign-up
  links, made, copied once and withdrawn (T4.19).
- **May follow the first customer** (B-8). No customer sees it.

---

## 8. What no sheet may change

These hold on every screen (handoff §5, brief §1.2):
- routes, form fields, form actions, services and permission checks;
- the five banners;
- money only for `inventory.view_costs`;
- status in colour and words;
- glossary words, one verb per action;
- no purchase orders, no "Ordered", no "Paid", no vendor-website import (R1.1 or not planned,
  B-6);
- the eleven product-scope ideas of audit §1.4, each needing its own decision.
