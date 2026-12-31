# Execution log

One entry per task, newest first. Every entry: implemented · verified · files changed · open
issues · decisions · next task.

---

## 2026-12-31 — T4.19: consultation first, and sign-up by link (C-127)

Owner: "Start T4.19", shown in the demo first, then "when you are finished commit and push and merge".

**Implemented**

| Where | What changed |
|---|---|
| Public pages | Every button that opened sign-up now opens `/consultation`: "Book a consultation", or "Ask about <plan>" on a plan's card. The page says what is talked through and what happens next, and its button opens the visitor's own email, already begun. The site takes nothing |
| `/signup` | Opens only from a link. The email and the plan are the link's, whatever the form says. No link: the consultation page. A used, withdrawn, expired or invented one: "That link no longer works", with whom to write to |
| After signing up | Every link names a plan, so everyone sees "Continue to payment" or "Skip for now" (C-126). The 30 days start when the workspace is made, with no card (C-44) |
| `/founder/signup-links` | The founder picks an address and a plan, copies the link, shown once, and can withdraw it. Behind the console's two-step code |
| `app.cli signup-link` | Makes one from the server, for the founder's own first account |

A link works once, for seven days; only its token's hash is kept, and the row, address included, is deleted
when it is used, withdrawn or expired (hourly) (ADR-0115).

**Verified**
- `tests/test_signup_links.py` (new): a link used once, by two at the same moment, expired, withdrawn, replaced,
  or with another email or plan typed into the form; no public page links to `/signup`; what the log leaves out;
  the page, the command and the hourly job.
- `tests/test_browser_first_run.py`, `test_browser_public_pages.py` (CI): axe and width on the consultation page,
  sign-up from a link, a dead link and the founder's page, whose Copy puts the whole link on the clipboard.
- The whole way in a browser at 320, 375, 480 and 1280 px, on a throwaway server: no console error.
- Full suite on SQLite: 1924 passed, 37 skipped (PostgreSQL only, run in CI), 1 failed: `test_standalone.py` still
  expected sign-up to open the dashboard at once. Its step was put right and the file run again: passed. After that
  run the header's button also lost a few pixels at 320 px, and what it touches was run again: passed. The
  browser tests pass. `ruff`, `mypy` and `scripts/check_docs.py` clean.
- Not checked: Stripe's own page, the visitor's email program, Firefox, Safari, a real phone, a screen reader.

**Files changed**
- New: `app/signup_links.py`, migration `d3f8b1c6a9e4` (additive, one table), `marketing/consultation.html`,
  `auth/signup_link_gone.html`, `founder/signup_links.html`, `js/copy.js`, `tests/test_signup_links.py`, ADR-0115.
- `models.py`, `access/scoped.py`, `cli.py`, `orchestration/scheduler.py`, `web/auth.py`, `web/founder.py`,
  `web/marketing.py`; the sign-in, sign-up, landing, pricing and header templates; `layouts/founder.html`, whose
  pages can now leave the old spacing as the application's do; `public.css`, `app.css`, `components.css`.
- Tests that opened `/signup` directly: `tests/browser.py` makes the link for them.
- Docs: PD-101, SAAS_REQUIREMENTS §2 and §5, BUSINESS_WORKFLOWS WF-01, DESIGN_SCREEN_SPECS, RUNBOOKS §8, NEEDS-YOU,
  the T4.19 entry, FRONTEND_ARCHITECTURE_PLAN.

**Open issues**
- The owner asked for the merge without having reviewed the wording, so T4.19 stays In review until PD-101 is
  answered.
- `CLAUDE.md` has no line for `app/signup_links.py` yet, and still says six public pages: left to the owner.
- No contract notice is owed (C-84): no price, legal text or sub-processor changes; Terms §1.2 and §5.1 still
  read true.

**Decisions for the owner:** PD-101, the consultation page's wording ("free" included) and the link's rules.

**Next task:** RD-3, RD-4 or RD-5.

## 2026-12-29 — RD-2: first run, sign-up to the opening count (C-126)

Owner: "Start RD-2", with the pages drafted here and shown in the demo, then "Approve the drafts".

**Implemented**

| Page | What changed |
|---|---|
| Sign up | One line says how long is free (the setting), on which plan, and that no card is needed (ONB-01 to ONB-03). A refusal marks the field at fault and keeps the rest, but for the password |
| After a plan | "Continue to payment" or "Skip for now", in place of a page that sent itself to Stripe (ONB-04, D-5) |
| Getting set up | One card under the dashboard's title: the next step with its button, the list folded beneath. The payments question is step 1, and "Which POS?" shows only for the answer that needs it (ONB-05 to ONB-07). The count follows the items (C-114) |
| Each step's page | Ends with the next step, or the way back to the list (ONB-08). A step that needs a confirmed email says so and offers the link again |
| Add items, quick add | Units are a list. A refused row stays in the grid with why, and the others are added; on a phone each row is a card. A file's rows show their reason on a phone |
| Count your stock | Items under their category, the recorded quantity beside, − and + (C-108, ONB-09). A quantity that cannot be read is marked, nothing is saved, and everything typed is still there: it was lost before |
| Confirm, reset, join, two-step code | The sign-in pages' look, the password rule in words and a Show button (ONB-13) |

**Verified**
- `tests/test_first_run_pages.py` (new): what sign-up says and keeps, the choice before paying, the steps' order
  and end, the way on from all twelve pages a step opens, and what a refused count or grid keeps.
- `tests/test_browser_first_run.py` (new, in CI): axe on the signing-in pages at 320, 375, 768 and 1280 px and
  on the pages a live link or a code opens, Show and Hide, − and + (never below zero; Enter saves the count),
  and a file's rows on a phone.
- The whole first run in the demo at 375 and 1280 px, from Pricing to a saved count: no error, no refused request.
- Full suite on SQLite: 1900 passed, 37 skipped (PostgreSQL only, run in CI). Two small fixes came after it
  (where "Continue" leads after paying with an unconfirmed email; − and + no longer round what was typed), and
  the files they touch were run again: 195 passed. All 44 `-m browser` tests pass. `ruff`, `mypy` and
  `scripts/check_docs.py` clean.
- Not checked: Stripe's own page (off in the demo), Firefox, Safari, a real phone, a screen reader. The time a new
  owner takes is measured in the onboarding sessions (AC-SAAS-09, AC-SAAS-10).

**Files changed**
- New: `app/_getting_set_up.html`, `partials/app/setup_return.html`, `js/quantity.js`, `js/show-password.js`, the
  two test files above.
- `app/onboarding.py`: `setup_progress()` and `CountRefused`; `checklist()` in C-114's order. `web/onboarding.py`,
  `web/item_import.py`, `web/auth.py`, `web/accounts.py`, `web/billing.py`, `web/dashboard.py`, and `setup_return`
  in the routes a step opens. No schema change, no new dependency, no new route.
- `components/forms.html` (`password_field`, `quantity_field`), `components/icons.html`, `components.css`,
  `surfaces/app.css`; twelve pages off the list of pages not redesigned yet, and the sign-in layout's old block gone.
- Docs: C-126, C-127 (PD-100) and T4.19, DESIGN_SCREEN_SPECS §2, DESIGN_HANDOFF §7.3, the RD-2 row, WORKFLOW_UX_AUDIT, ADR-0072,
  FRONTEND_ARCHITECTURE_PLAN, BUSINESS_WORKFLOWS WF-01, SAAS_REQUIREMENTS §5, BR-01, CLAUDE.md; `ci.yml`.

**Open issues**
- Only the top of the dashboard changed; the rest of it, with its missing gap on a phone, is RD-5's.
- Two first requests for the same throttle key at the same moment could answer 500, seen while drafting these
  pages. Older than this change; fixed and merged on its own (#112, the entry below).
- No contract notice is owed (C-84): no legal text, price or sub-processor changes.

**Decisions for the owner:** none open. The owner asked during this task whether sign-up should be open to
anyone; PD-100 put it, and C-127 decides it: a consultation first, then the free 30 days from a link the
founder sends. It is built in T4.19; no public button or sign-up rule changes here.

**Next task:** T4.19, then RD-3, RD-4 or RD-5.

## 2026-12-29 — Fix: throttled attempts that overlap all count (ADR-0032)

Unplanned fix, found in a local test server's log. No rule, limit or lock length changed.

**Implemented**
- `hit()` read a counter, then wrote it. Two first attempts at once both inserted the row, and the second
  person got a 500 page (seen on `/password/forgot` and on an upload). Two attempts at once on an existing
  row were counted as one, on SQLite and PostgreSQL alike, so a burst of parallel guesses reached the lock
  late.
- The database now adds the attempt, which locks the row until the request commits; the first insert runs in
  a savepoint, and the request that loses that race adds to the winner's row.

**Verified**
- Six tests in `tests/test_throttling.py` hold two requests in step so that they always overlap. Five failed
  before the fix, on both databases, and all pass now on both.
- Twelve threads making 480 attempts at once on PostgreSQL 16: all 480 counted, no error, no deadlock.
- Full suite on SQLite: 1876 passed, 37 skipped (PostgreSQL only, run in CI). On PostgreSQL 16 locally, only
  `test_throttling.py` and `test_upload_limits.py`: 28 passed; the whole suite there is left to CI.
- `ruff`, `mypy` and `scripts/check_docs.py` clean.

**Files changed:** `app/throttle.py`, `tests/test_throttling.py`, ADR-0032 (decision 7).

**Open issues**
- The lock is checked before an attempt is counted, as before: guesses already past that check when the
  limit is reached are still answered. Each now counts, so the lock that follows is longer.

**Decisions for the owner:** none.

**Next task:** RD-2, in progress on its own branch.

## 2026-12-27 — RD-6: the public pages say what the product does, in one frame (C-125)

Owner: "finish the marketing pages first, start RD-6", then "Approve both", on the wording and layout
of the working pages. Drafted here and not by Claude Design (owner, on the marketing pages: "you do
everything").

**Implemented**

| Page | What changed |
|---|---|
| All six | One header, with Dates and Support added; from 900 px down, a menu with its links, Log in and the legal pages (MKT-04). One margin, and larger text on the five beside the landing page (MKT-06) |
| Landing | Its wording (below), the share and search text (MKT-02), and a Dates section |
| Pricing | Whom each plan suits (MKT-05), what every plan includes, and seven questions, among them what happens after the trial and how cancelling works, as the Terms say |
| Terms, Privacy | A contents list made from their own headings, and the draft notice in a box of its own (MKT-07) |
| Sub-processors | On a phone, one entry after another in place of a table cut off at the edge |
| Support | An "Email support" button, four common questions, and a line saying which links need signing in (MKT-08) |

**Landing page claims that were not true, and what replaced them**
- "Square stays the source of truth", "Square counts it", "We sync it and push corrections back" (MKT-01,
  D-4): nothing is written to Square and its counts are never read (C-34).
- "On the cadence you set": the reading times are ours (orders every 5 minutes and by webhook).
- "The same invoice cannot be received twice": only the same photo is recognised.
- "A delivery or a physical count resets the drift to zero": only a count sets a balance.
- "See the review screen" led to sign-up: it is now "Try it with your own invoice".
- "30 days free" was typed in, here and on Pricing: both read the trial's length from the settings.

**A defect found on Terms.** The rule for clause numbers (`.prose p strong`) also caught every bold phrase,
so "renews automatically every month until you cancel" and "Payments are not refunded" were small and
grey. They are bold body text now.

**A jump on the first screen, there since the page was built.** At about 1600 px and wider, when the
headline's typeface arrived after the text's, the headline took a third line for a moment: the first
screen dropped 92 px and came back (4 of 20 loads). Each of its lines now stays whole from 1081 px.
What still moves when the typefaces come late depends on the system's own: 0.009 at most with Windows',
0.053 with a wide one, where the Core Web Vitals call up to 0.1 good. Asking for the typefaces first
would end it, but the first paint came 60 ms later on cable and 770 ms later on slow 4G, so it was not
kept.

**Verified**
- The words of Terms and Privacy compared with `main`: the same, but for the heading's own markup.
- `tests/test_public_pages.py`: no page claims what the product does not do; the trial's length is the
  setting; every header link opens, and its section exists; each contents list is the text's own headings.
- `tests/test_browser_public_pages.py` (new, in CI): axe on all six pages at 320, 375, 901 and 1280 px,
  nothing past the screen's edge, and the phone's menu by tap and keyboard.
- The motion tests pass with the new section: the finished page is still the still page to the pixel.
- The headline keeps its two lines with its typeface withheld, at seven widths (a new motion test, which
  failed before the fix). 0 of 24 loads jump now, and the finished page is the same to the pixel.
- The first CI run failed the motion test at 1081 px: it also counted what a late typeface moves (0.0128,
  its limit is 0.01), which is chance. It now counts from when the typefaces are in, with the same limit,
  and typefaces held back until the first paint have a test of their own, at six widths.
- Full suite on SQLite: 1870 passed, 37 skipped (PostgreSQL only, run in CI). All 34 `-m browser` tests
  pass. `ruff`, `mypy` and `scripts/check_docs.py` clean.
- Not checked: Firefox, Safari itself, a real phone, a screen reader.

**Files changed**
- New: `surfaces/public-pages.css`, `components/legal_page.html`, the two test files above.
- `marketing/*.html`, `partials/marketing/header.html` (`nav.html` is part of it now),
  `layouts/marketing.html`, `surfaces/public.css`, `surfaces/marketing.css`, `web/marketing.py` (whom each
  plan suits), `web/templating.py` (the `headings` filter), `ci.yml`. `test_browser_accessibility.py`
  measures the header's edge at the button it ends in, and the Dates section; `test_components.py`,
  `test_layout_contracts.py` and `test_style_rules.py` know the new component, header and sheet.
- Rules nothing uses any more removed from `surfaces/app.css` and `layout.css`; Pricing is off the list of
  pages not redesigned yet.
- Docs: C-125, DESIGN_SCREEN_SPECS §6, REDESIGN_BRIEF §4.2, the RD-6 row, WORKFLOW_UX_AUDIT,
  FRONTEND_ARCHITECTURE_PLAN §3.2 and §4, CLAUDE.md.

**Open issues**
- With the Dates section, the landing page is about 1,400 px longer on a phone (8,957 px). The menu is the
  way past it.
- No price is set, so both plans read "Price announced at launch"; the layout was checked with one.
- No contract notice is owed (C-84): no legal text, price or sub-processor changes.

**Decisions for the owner:** none.

**Next task:** RD-2.

## 2026-12-27 — The landing page moves, on today's layout (C-124)

Owner, on the motion proposal: "Approve, keep layout". Their brief asked for motion that enhances the
approved design and never changes it. A new decision record: ADR-0114.

**Implemented**

| Where | What happens, once |
|---|---|
| Hero | The words arrive in reading order and the stock card with them; its rows fill in; two lattes sell (oat milk 18.8, 18.6, 18.4 L, cover 2.2 to 2.1); its dot turns, and "2 items below reorder point" slides into the card's foot |
| Delivery note | A band of light passes down it and each line sharpens; "4 cases of 6 x 1L" is outlined and becomes 24 000 ml; the butter line is flagged. Steps 01, 02 and 03 light as each happens |
| Four facts, the loop | One line is drawn from the left and each column follows it; then a dot goes along the loop and each step's own dot answers |
| Three ways to count, plans, every heading | Arrive as they are reached: the cards' frame first, then their contents; the plans one after the other |
| Buttons, links, header | Buttons settle to 98 % when pressed; an underline is drawn again on hover; a plan's border darkens; the header marks the section being read; links within the page scroll smoothly |

- `surfaces/landing-motion.css` holds all the timing, `js/landing-motion.js` only starts each part, and
  the page's markup says what a part does (`data-motion`) and what a figure read earlier (`data-before`).
  No library. About 18 KB before compression.
- Someone who asked for less motion, or whose browser did not load the script, sees the finished page
  at once.

**Different from the proposal**
- The headline starts faint, not invisible: invisible, it counted as shown about 600 ms later than before.
- The stock card's frame arrives as the page opens on every screen. On a phone its top is on the first
  screen, which would have had an empty strip there; its rows still wait to be reached.
- Each fact follows the line as it reaches that column (200 ms), not 70 ms after the one before, which
  would have put the text ahead of the line.
- The loop's dot moves at an even speed, or it would not meet the steps' dots. It, and the lit step
  numbers, show from 1081 px: below that the loop is on two rows, and the steps are under the note.
- The conversion counts case by case (6 000, 12 000, 18 000, 24 000 ml), and the lines below each note
  make room for it, so the paper never shows a gap.

**Verified**
- The finished page is the still page to the pixel at 320, 375, 768, 1081, 1280 and 1920 px, and the
  still page is the one approved before this change at the last five.
- `tests/test_browser_motion.py`, 12 passed; its picture test fails when one part is moved by 1 px. It
  also holds: nothing moves five seconds after the last part starts, no layout shift, no console errors,
  axe clean, nothing hidden under the keyboard, and the page whole without motion or script.
- The largest item on the first screen appears when it did before (124 to 184 ms, against 140 to 168).
  At a quarter of the processor's speed, no frame took longer than 34 ms while scrolling the page.
- In WebKit, Safari's engine: the same pixels at the end at 375 and 1280 px, no errors.
- Full suite on SQLite: 1859 passed, 37 skipped (PostgreSQL only, run in CI). The other `-m browser`
  tests: 9 passed. `ruff`, `mypy` and `scripts/check_docs.py` clean.
- Not checked: Firefox (its installed build does not start here), Safari itself, a real phone, a screen
  reader.

**Files changed**
- New: `surfaces/landing-motion.css`, `static/js/landing-motion.js`, `tests/test_browser_motion.py`,
  `tests/test_landing_motion.py`, ADR-0114.
- `marketing/landing.html`, `tokens/semantic.css`, `test_style_rules.py`; `test_browser_accessibility.py`
  opens pages with reduced motion, so it judges a page that stands still; `ci.yml` runs the new browser
  test. Docs: C-124, DESIGN_SCREEN_SPECS §6.1, DESIGN_HANDOFF, REDESIGN_BRIEF, the RD-6 row,
  FRONTEND_ARCHITECTURE_PLAN, WORKFLOW_UX_AUDIT D-4, CLAUDE.md.

**Open issues**
- RD-6 still has this page's wording (MKT-01, MKT-02) and the sections it lacks, such as dates.
- No contract notice is owed (C-84): no legal text, price or sub-processor changes.

**Decisions for the owner:** none.

**Next task:** RD-2, or what is left of RD-6 if the marketing pages go first.

## 2026-12-27 — One public footer, none when signing in, and a sign-up button on the landing page

Owner: "sign up button on landing page"; "sign up/login page should not have the footer portion";
"footer portion thoughout all of the marketing page should be the same portion from the landing page";
and the four facts under "Square stays the source of truth" are "a bit hard to read".

**Implemented**
- **Sign-up button:** the landing page's header has "Start free", as the other public pages' does. It is
  outlined, by the rule approved in RD-1 round 1 for a page with a dark section.
- **One footer:** the landing page's dark footer is `partials/marketing/footer.html`, on all six public
  pages. Its rules and the mark's are `surfaces/public.css`, which those pages link. The application and
  the founder console keep theirs.
- **No footer when signing in:** `layouts/auth.html` has none, so the eight pages that extend it have none.
  The two-step code's page told someone locked out to "Contact support" and only the footer gave the
  address, so those words now link to it. Signing up links the Terms and Privacy Policy in its form, as
  before.
- **The four facts:** titles from 10 px spaced capitals to 19 px, text from 15 to 17 px, and the line
  above them from 1.3:1 to about 4:1 against the dark (`--color-border-on-dark`). The loop's four steps,
  which share those columns, take the same sizes.

**Wording changes**
- The landing page's "Sign in" links are "Log in", as on the other public pages and the page they open.
- "Write back: Corrected counts pushed to Square, so the storefront stops overselling." is now "Read only:
  Vontry reads your Square sales and catalog. It never changes anything in your Square account." (owner,
  2026-12-27: "Change that text"; C-34). The page's other words stay, as they asked.

**Verified**
- Full suite on SQLite: 1853 passed, 37 skipped (PostgreSQL only, run in CI), 1 failed:
  `test_templates_see_only_public_settings` read the support address off `/login`, which no longer shows
  it. It reads `/pricing` now and passes; CI runs the whole suite on the final version.
- `-m browser`: 9 passed, and the landing page's again after its last wording change. `ruff`, `mypy` and
  `scripts/check_docs.py` clean.
- Looked at: the landing page at five widths; pricing, support, terms, log in and sign up at 1280 and
  375 px.
- New tests: the six public pages have one identical footer, whose links open signed out; signing in has
  none; the code's page links the support address; the landing page's header offers signing up.
- Not checked: Safari, Firefox, a real phone, a screen reader.

**Files changed**
- `layouts/marketing.html`, `layouts/auth.html`, `partials/marketing/footer.html` (new),
  `partials/shared/footer.html`, `marketing/landing.html`, `auth/mfa_challenge.html`;
  `surfaces/public.css` (new), `surfaces/marketing.css`, `surfaces/app.css`, `tokens/semantic.css`;
  `test_legal_pages.py`, `test_mfa.py`, `test_security_headers.py`, `test_style_rules.py`. Docs: FRONTEND_ARCHITECTURE_PLAN §4.2
  and §4.4, DESIGN_SCREEN_SPECS §1.4.

**Open issues**
- MKT-01 is half fixed: the Count card still says "We sync it and push corrections back", which the
  product never does (C-34). MKT-02's share text ("keeps Square in step") stays too. Both wait for RD-6.
- No contract notice is owed (C-84): the Terms, Privacy and sub-processor words are unchanged.

**Decisions for the owner:** none.

**Next task:** RD-2, or RD-6 if the marketing pages go first.

## 2026-12-27 — The landing page straightened

Owner: "There are some overlays mispaced, card frame borders and text misaligned, screenshots slanted
and not straight." A repair of today's page; RD-6 still replaces it. Nothing after sign-in changes.

**Implemented**

| Where | Before | Now |
|---|---|---|
| Hero | "2 items below reorder point" lay over the stock card's corner and its "Live stock" label; the card ran off the right of the screen | The alert closes the card, its mark under the items' marks; the card ends at the page's margin |
| Delivery note | Turned 2.1 degrees, under a tint and a vignette; the "24 000 ml" note covered other lines, and on a tablet and a phone the flag lay over the note's text | Straight, in a frame on the page's margins; each note sits under the line it is about, on that line's two edges |
| The loop | Four labels at four heights; from 761 px to about 1100 px their captions ran into each other and off the screen | The heading first, as in every section, then the four steps on one line |
| Three ways to count | Pushed right by an upright side label; the tags stood at different heights when a line wrapped | On the same left edge as the other sections; each part starts level in all three cards |
| Four facts | Uneven columns; from 1080 px down the text touched the rule under it | Even columns, shared with the loop's steps |
| Pricing | Two cards in a three-column row, their links at different heights | Two equal cards out to the margin, links level |
| Header | The links stood off centre | Centred |
| Phone | The stock card's figures wrapped | One line each; the Track column goes at 360 px and below |

- The page's grain is gone from this page too, as approved for every surface (RD-1 round 1).
- `/pricing`: the questions card has the same space above its text as below. `/subprocessors`: a gap
  between the table and the line under it.
- Nine colour roles, and the eight brand colours only they used, are gone with the overlays.

**Choices shown to the owner** with the before and after pictures; asked whether to merge, they answered
"you do everything"
- Headings and text that were centred or set right now start at the left edge, like the rest.
- One label: "Count · Weight · Volume" gives way to "01 — How quantity stays true", which stood on its
  side at the left. No other word changes.
- Without the tint the delivery note shows its own paper colour, a warm cream, and the flag is amber.
- A screen reader now reads the loop's four steps, hidden before as part of a drawing.

**Verified**
- `tests/test_browser_accessibility.py` opens the landing page as a visitor for the first time (signed
  in, `/` leads to the app): axe, and the layout measured as drawn at 320, 375, 768, 1081, 1280 and
  1920 px. It fails when the note is turned or a heading is moved 6 px.
- Pictures before and after at 375, 768, 1024, 1280 and 1440 px (`var/design/landing-layout/`, not in Git).
- Full suite on SQLite: 1852 passed, 37 skipped (they run on PostgreSQL only, in CI); `-m browser`: 9
  passed; `ruff`, `mypy` and `scripts/check_docs.py` clean.
- Not checked: Safari, Firefox, a real phone, a screen reader.

**Files changed**
- `templates/marketing/landing.html`, `pricing.html`, `subprocessors.html`; `surfaces/marketing.css`;
  `tokens/semantic.css`, `tokens/brand.css`; `tests/test_browser_accessibility.py`.

**Open issues**
- The page still says counts are written back to Square (MKT-01), which the product never does (C-34).
  RD-6 replaces the wording; it must not be published before.
- No contract notice is owed (C-84): no price, plan, Terms, Privacy or sub-processor changed.

**Decisions for the owner:** none.

**Next task:** RD-2, or RD-6 if the marketing pages go first.

## 2026-12-27 — RD-1 completed: approved and merged (docs only)

**Implemented**
- Documentation only; no code, template, stylesheet or test changes.
- **Approval.** The owner asked to see it running first, was given the customer demo built from the
  branch, and answered "Merge it" when asked whether they approve the look and wording and want PR #106
  merged. That approves the visual and wording changes listed in the next entry.
- RD-1 is Completed (PR #106, merge commit `64fed66`).
- **Left for RD-5:** on the dashboard the "Incomplete" notice touches the header's buttons. The same
  markup and margins were on `main` before RD-1, so it is not part of that change; it is on the
  dashboard's sheet (DESIGN_SCREEN_SPECS §5.1).

**Verified**
- PR #106's eight checks green before the merge; `main`'s files identical to the branch's.
- In the demo built from the branch: signed in as Rosewood's Owner, one of its Employees and Juniper's
  Owner, every page linked from the first screen opened; a page outside the Employee's role answered 403
  and a missing item 404, each with its page.
- `python scripts/check_docs.py`: clean.

**Files changed**
- `docs/roadmap/` (DEVELOPMENT_TASK_BREAKDOWN, DESIGN_HANDOFF, DESIGN_SCREEN_SPECS), this log.

**Open issues**
- As before: RD-1 in Safari, on a real phone and with a screen reader.
- No contract notice is owed (C-84).

**Decisions for the owner**
- None open.

**Next task**
- RD-2 to RD-6, in any order, each from its own approved round.

---

## 2026-12-27 — RD-1: the redesign's foundation built

**Implemented** (from the approved round 1; owner: "Build after merge", all of it as one pull request)
- **Palette and type** (C-116, C-117): Prussian replaces the cream and red; Inter and Inter Tight widen
  to 600, in the files already served; the counted o is the mark, on every surface and the browser tab.
- **Components:** RD-6b's set is `components.css`. A page not redesigned yet keeps its old spacing inside
  `.legacy` (`surfaces/legacy.css`): 73 pages, a list that only shrinks.
- **Navigation** (B-4, C-110, C-120): one list, `app/web/navigation.py`, read by the desktop's seven
  groups and their second row, the 720 to 1079 px header, the phone bar and More. Every page marks one
  link. More opens without a script.
- **Scan** is an action beside the title of Receiving, Deliveries, Suppliers, Counts and a count in
  progress (C-110).
- **Banners** (C-109, C-121): the most serious first; only an Owner gets the subscription and deletion
  buttons, everyone else reads who can act; "still syncing" only with a POS connected, read by one query
  made only when the account is read-only.
- **Refusals and errors** (C-122): "Your change was not saved" (402), "You can't open this page" (403),
  "We can't find that page" (404), "Something went wrong." with a reference (500). Status codes,
  permission checks and the JSON a script gets are unchanged. RUNBOOKS says how to use the reference.
- **The seven component changes** approved 2026-12-26 are built.

**Wording changes, for the owner's approval**

| Where | Before | Now |
|---|---|---|
| Email banner | "Confirm your email to read invoices and connect your POS: use the link we sent." | "Confirm your email to invite your team and read invoices." |
| Subscription and deletion banners | One sentence and one link for everyone | An Owner's words as before, but "Update your card" and "See your plan" where those are what helps; everyone else C-121's words |
| Settings and Your plan | The banner's old sentence | The same sentence as the banner |
| Refused save | "Not on your plan" | "Your change was not saved"; "Ask an Owner to subscribe." for anyone but an Owner |
| 403, 404, 500 in a browser | JSON or plain text | The three pages of C-122 |
| Sign-in pages, beside the form | Nothing | "Inventory and operations for independent cafés, juice bars and small kitchens."; the links to Pricing, Log in and Start free go, as drawn |
| Navigation | 20 links in a row | The groups Today, Stock, Receiving, Use, Menu, Review, Settings; on a phone Today, Receive, Count, Waste, More |
| Above a page's title | Nothing | Its place, such as "Stock · Items"; a link back has a drawn arrow |

**Decided while building** (each in the pull request)
- The page column is at most 1280 px and centred (1180 before), as the boards are drawn.
- A wide table can be reached with the keyboard only while it scrolls.
- 20 pages with a title of their own making keep it until their step.
- Two refusals inside a page (editing a recipe, a money report) now show the 403 page too.
- On the sign-up form, "Business name" starts empty: a name shared with the new header had filled it
  during the build; a test now holds it.

**Verified**
- Full suite on SQLite: 1852 passed, 37 skipped (they run on PostgreSQL only, in CI).
- `-m browser`: 8 passed. axe finds nothing as an Owner or an Employee, at 1280 and 375 px, and no page
  is wider than the screen; the scanner's camera flow works.
- Parity, `main` at `362bf5a` against this build: all 381 files differ, as a change of palette, header
  and frame must. Every page's text was compared, and only the words listed above changed; every
  Owner page was looked at beside its old self on contact sheets, the busiest at full size at 375 and
  1280 px. The report is
  `var/parity/rd-1-before-vs-rd-1-final/` (not in Git).
- The shell, banners, sign-in, refusal and error pages compared with the approved boards, in Vontry's
  typefaces, at 375, 720, 768, 900 and 1280 px.
- `ruff`, `mypy` and `scripts/check_docs.py` clean.
- Not checked: Safari, a real phone, a screen reader.

**Files changed**
- `app/web/navigation.py`, `app/web/errors.py` (new), `app/entitlements.py`, `app/security.py`,
  `app/main.py`, `app/web/templating.py`; every layout and partial, `components/`, `errors/` (new); the
  stylesheets; `static/mark/`; tests (`test_navigation.py`, `test_banners.py`, `test_error_pages.py`
  new). Docs: CLAUDE.md, RUNBOOKS §4, ADR-0106, FRONTEND_ARCHITECTURE_PLAN §4.7, DESIGN_SCREEN_SPECS §1.

**Open issues**
- A failure's traceback is logged under the process's id, not the request's (RUNBOOKS §4 says how to
  match them).
- On a touch tablet, a business name too long for two lines is cut, with no way to show the rest.
- No contract notice is owed (C-84): the Terms and Privacy words are unchanged.

**Decisions for the owner**
- The visual and wording changes above, and the merge.

**Next task**
- RD-2 to RD-6, in any order, each from its own approved round.

---

## 2026-12-27 — RD-1 round 1 approved, corrected, with seven component changes (docs only)

**Implemented**
- Documentation only; no code, template, stylesheet or test changes.
- **Approval.** The owner approved the corrected round RD-1/round-1 on 2026-12-27 ("Approve the
  boards"; stop point 4, handoff §7.3). It is copied to `var/design/redesign/RD-1/approved/` (172 files,
  identical to the round as delivered). RD-1 is Ready.
- **The rest of the round read.** Its `NOTES.md`, `rd-1.css` and `screens/` arrived after the review of
  2026-12-25, which could not cover them.
- **The corrections are drawn:** the review's ten changes, and items 11 to 13 (below). `REVIEW.md` has a
  section on the corrected boards.
- **The owner approved the seven changes to RD-6b's components** in the round's `NOTES.md` §4,
  2026-12-26 ("Approve all seven"):
  1. where the browser has no `popover`, the phone bar's More is a link to the same list at the foot of
     the page;
  2. Today, Menu and Settings keep a second row with their one page, so the header's height never changes;
  3. with several businesses the switcher's list alone names the current one; with one, its name takes up
     to two lines and is then cut;
  4. the page grain goes, with the cream page;
  5. the founder header reuses the application header's classes, with its own two links and no phone bar;
  6. on a public page with a dark section the header's "Start free" is secondary, so one primary is left;
  7. the refused-save page has a crimson top edge, not amber (C-103, C-112 (2)).
- **None needs a C-entry**, as with RD-6b's P-1 to P-9: each changes a drawing, none a recorded decision.
- **Inter 600 needs no new file.** `NOTES.md` §10.1 asks for one, but the seven Inter files served are
  variable and hold 100 to 900. `fonts.css` declares 400 to 500; RD-1 already widens that to 600. The
  corrected `NOTES.md` asks for 100 to 900: at 600 both draw the same pixels, and the design uses nothing
  heavier, so 400 to 600 stands, as for Inter Tight.
- Sheets 1.1, 1.4 and 1.5, the handoff §7.3 and RD-1's status follow. The corrections for Claude Design
  gain items 11 to 13: the approval, the font, and P-24 taken out of `rd-1.css` and `screens/`.

**Verified**
- `python scripts/check_docs.py`: clean; `tests/test_docs_contract.py`, `tests/test_criteria_trace.py`
  pass.
- The corrected pages (53, in `screens/`), in Chromium with Vontry's typefaces:
  - none scrolls sideways, at 11 widths from 320 to 1280 px;
  - axe (WCAG 2.1 A and AA) finds nothing at 375 and 1280 px;
  - the mark, every control in a header or in More, and the error pages' links are 44 px or more on a
    touch screen, at 375 and 768 px;
  - the seven wordings for people who are not Owners equal C-121's, with no button; "still syncing"
    appears nowhere for a business with no POS.
- The weight range read from the `fvar` table of each Inter file.
- The round's `components.css`, `brand.css` and `semantic.css` are identical to RD-6b's approved files;
  every token `rd-1.css` uses is defined.
- Not checked: Safari, a screen reader, real pages in the new design.

**Files changed**
- `docs/roadmap/` (DEVELOPMENT_TASK_BREAKDOWN, DESIGN_HANDOFF, DESIGN_SCREEN_SPECS), this log. In `var/`
  (not in Git): the corrections for Claude Design, `REVIEW.md` and `approved/`.

**Open issues**
- On a touch tablet, a name too long for two lines has no way to show the rest: More is on the phone only.
- No contract notice is owed (C-84).

**Decisions for the owner**
- None open.

**Next task**
- RD-1 is built as one pull request.

---

## 2026-12-25 — The customer demo revised to today's product

**Implemented** (owner: "Revise the demo")
- Seed (`app/demo_business.py`):
  - Juniper baked eight dozen extra cookies for an order cancelled the last day it was open, so
    Promotions has a markdown to show; it had been empty.
  - Main Street's last full count finds about 30 % less turkey than expected: the one count to
    review. Before, one or two bagels off a nearly empty shelf opened reviews worth a dollar.
  - Names that read right in any month: a maple latte (was pumpkin spice) and a cookie gift tin
    (was a holiday tin).
- Guide (`docs/DEMO.md`), followed click by click and corrected:
  - a short delivery entered live, and what reading an invoice photo does since C-71..C-73;
  - the way up to Complete includes choosing the Square location to track, without which the
    switch cannot be previewed;
  - the short delivery is opened from Exceptions with *Review the delivery* (it links since the
    entry below); the Deliveries list shows neither the supplier nor the discrepancy;
  - quantities that change with the day it is built are no longer quoted;
  - about six minutes to build, after eight in the morning, and the command for a computer where
    `uv` is not on the PATH (as on the owner's);
  - a "Leaving" row (deletion, C-82), and more of the rough edges.

**Verified**
- The guide's steps followed in Chromium on a full eight-week build, as Lena, Theo, Maya and Sam
  (the count was started, not posted; the switch to Square previewed, not made): no server or
  script error, and no sideways scroll at 375 px on the six staff screens. A sale charged at the
  demo register reached Main Street's stock.
- Three-week builds as of Thursday 31 December, Saturday 2 January, Sunday 27 and Tuesday 29
  December: both new stories present, no drift, nothing below zero.
- `tests/test_demo_business.py`: 10 passed, two of them new. Full suite on SQLite: 1784 passed,
  37 skipped.
- `ruff check`, `ruff format --check`, `mypy`, `scripts/check_docs.py`: clean.
- Not run: PostgreSQL (CI runs it); an invoice photo (no API key in this checkout; its labels were
  checked against the templates).

**Files changed**
- `app/demo_business.py`, `scripts/demo.py`, `tests/test_demo_business.py`, `docs/DEMO.md`, this log.

**Open issues** (found by the walk, in the product and not the demo; not changed here)
- An evaluation running while stock changes can open a false `batch_shortfall`: `shortfalls()` reads
  what the batches hold and the balance in separate steps. Seen once: two croissants wasted during
  an evaluation were "in no batch", while every item's batches matched its balance.
- Two more are fixed in the entry below: exceptions with no link to their record, and a recipe's
  start printed as "01 Jan 2000 00:00 UTC" in the business history.

**Decisions for the owner**
- None new.

**Next task**
- As before: RD-1's screens.

---

## 2026-12-25 — Every exception leads to its record, and the history names no UTC time

**Implemented** (two dead ends found while revising the customer demo)
- **Exceptions that led nowhere.** On the dashboard, "Review the delivery", "Map the product" and
  "Review the invoice line" opened the Exceptions list, where those kinds had no link.
  - `ExceptionView.link` now covers a delivery (`/app/deliveries/<id>`), a POS product or modifier
    (`/app/mappings`), a changed price (its supplier's page) and a day without sales (that day's
    entry form).
  - Both screens take their button from one function, `fix_links()` in `app/web/exceptions.py`: the
    kind's own page, else the record. So Exceptions also links `missing_cost`,
    `count_variance_high` and the other kinds only the dashboard linked.
  - A link shows only to a role that can open its page; anyone else reads the same words as plain
    text. Before, a Manager was sent to the Square connection and a read-only member to Receiving,
    which refuse them. A read-only member's "Receive it, or count it" now opens the item.
  - The dashboard no longer falls back to the Exceptions list. `sales_source_overlap` and
    `job_failed`, which have no page of their own, are plain text there, as on Exceptions.
- **A UTC time in the business history (C-57).** A recipe in effect from the start was recorded as
  "effective 01 Jan 2000 00:00 UTC". A new event says "in effect from the start", and any other
  start is in the business's zone ("effective 15 Jan 2027 07:45 EST"). Events already recorded keep
  their words: the history is append-only.

**Verified**
- `tests/test_exception_links.py` (10 tests): each kind's link on both screens; every link either
  screen shows to each of the five roles answers 200 for that role; what a Manager, an Employee and
  a read-only member read without a link. `tests/test_recipes.py`: the new wording, in winter and
  summer time.
- Full suite on SQLite: 1793 passed, 37 skipped.
- In Chromium, at 1280 and 375 px: the three buttons clicked from both screens as an Owner, each
  landing on its record; no sideways scroll for an Owner, an Employee or a read-only member.
- `ruff check`, `ruff format --check`, `mypy`, `scripts/check_docs.py`: clean.
- Not run: PostgreSQL (CI runs it).

**Files changed**
- `app/exceptions.py`, `app/recipes.py`, `app/web/exceptions.py`, `app/web/dashboard.py`,
  `app/web/templates/app/dashboard.html`, `app/web/templates/app/exceptions.html`.
- Tests: `tests/test_exception_links.py` (new), `tests/test_recipes.py`.
- `docs/adr/0049-core-dashboard.md` (amended), this log.

**Open issues**
- What is left of the audit's D-2 (`docs/audit/WORKFLOW_UX_AUDIT.md`): "Count the item" links to the
  dashboard itself, and "Sync again" to the sync history, which has no sync button.
- `app/support.py` still writes "until HH:MM UTC" into the history when support enters a business
  (C-57).
- axe in Chromium, on a dashboard with an info exception: the row's dimming (`opacity: .85` on
  `.attention-item.quiet`) puts its pill and its "at stake" line under AA contrast. For a read-only
  member on a phone, the stock table scrolls sideways but cannot be reached by keyboard. CI's axe run
  has no such exception and no such member. Neither comes from this change.

**Decisions for the owner**
- None new.

**Next task**
- As before: RD-1's screens, by Claude Design.

---

## 2026-12-25 — RD-1 round 1 reviewed and its questions answered (C-120..C-122; docs only)

**Implemented**
- Documentation only; no code, template, stylesheet or test changes.
- **Feasibility review** (handoff §7.4) of Claude Design's RD-1 round 1: the foundation's 14 boards.
  It can be built with ten named changes. Eight correct the drawings, their links or their words; one corrects the
  handoff they were drawn from (the actions that write stay visible in a read-only business); one
  leaves "and still syncing" out for a business with no POS connected.
- **The owner's answers**, 2026-12-25 ("Approve all"):
  - P-18, P-19 approved and P-24 declined → C-120;
  - P-20, P-21 approved → C-121, with words for each banner;
  - P-22, P-23 approved → C-122.
- **C-119 (1) corrected by C-120 (5):** the header needs its own layout up to 1079 px, not about 870.
  The earlier widths (756 and 868 px, in the entry below) were measured with fallback fonts. With
  Vontry's typefaces: 786 px, 903 px with several businesses, 1022 px with a 43-character name.
- Sheets 1.1, 1.3 and 1.5 carry the changes; sheet 1.6 is new (a page the role does not include).

**Verified**
- `python scripts/check_docs.py`: clean; `tests/test_docs_contract.py`, `tests/test_criteria_trace.py`
  pass.
- For the review, in Chromium with Vontry's typefaces, on the drawn boards:
  - no header wider than its screen from 320 to 1280 px, with names of 43 and 200 characters;
  - axe (WCAG 2.1 A and AA) finds nothing on the 14 boards;
  - More opens, scrolls and closes, and focus returns to its button;
  - the links each role sees match `nav.html` and its permission keys; five of the 57 addresses drawn
    have no route, all in sample content.
- Not checked: Safari, a screen reader, real pages in the new design; the round's `NOTES.md`,
  `rd-1.css` and `screens/`, which are not on the canvas.

**Files changed**
- `docs/product/PRODUCT_DECISIONS.md`, `docs/roadmap/` (DEVELOPMENT_TASK_BREAKDOWN, DESIGN_HANDOFF,
  DESIGN_SCREEN_SPECS), this log. In `var/` (not in Git): the round's `REVIEW.md` and the corrections
  for Claude Design.

**Open issues**
- The review also found that a business with a live subscription could start a second one from
  `/pricing`. It was fixed apart from RD-1, the same day (next entry).
- How a paused subscription starts again is written nowhere in the code or the docs, so its banner
  promises nothing.
- No contract notice is owed (C-84): no price, Terms, Privacy, `SUBPROCESSORS` or plan feature changes.
  C-104's 30-day email still stands for T4B.04.

**Decisions for the owner**
- None open. The corrected boards need the owner's approval before RD-1 is built (stop point 4).

**Next task**
- Claude Design corrects the RD-1 boards; the owner approves them; then RD-1 is built as one pull
  request.

---

## 2026-12-25 — A business with a live subscription cannot start a second one (SAAS-B-08)

**Found** in the review of RD-1's screens: `POST /billing/checkout` never asked whether the business
already had a subscription, and `/pricing` offered "Choose <plan>" to every Owner. The
payment-failed banner links there, so an Owner coming to change a card could have bought a second
subscription. The webhook then kept the newer id, and the older one would have gone on charging
with nothing in Vontry tracking it.

**Implemented**
- `has_live_subscription()` (`app/entitlements.py`): the business has a Stripe subscription id and
  its status is not cancelled. The id alone does not say so, since `end_subscription()` keeps it.

  | At Stripe | In Vontry | Live |
  |---|---|---|
  | `trialing`, `active`, `past_due`, `unpaid`, `paused` | trialing, active, past due, past due with no grace left, paused | Yes |
  | `trialing`, its end reached before Stripe's event | expired by the nightly job, with an id | Yes |
  | A status Vontry does not know | expired, with an id | Yes, until Stripe says it is over |
  | `canceled`, `incomplete_expired` | cancelled, the id kept | No |
  | `incomplete` (the first payment has not gone through) | past due, no id | No |
  | None: Vontry's own trial, running or over | trialing or expired, no id | No |

- Checkout sends an Owner with a live subscription to `/app/subscription`, before anything is asked
  of Stripe. The portal there changes the card or the plan.
- `/pricing` shows that Owner "Go to your plan" in place of "Choose <plan>".
- The webhook no longer takes an `incomplete` subscription as the business's own. Stripe never
  charges one on its own and voids it after 23 hours, so an Owner whose card was declined can try
  again; and a declined second try no longer hides a live subscription. What the business may do
  meanwhile is unchanged.
- The webhook records Stripe's customer with the subscription in every live state, not only when
  active or on trial: without one the portal cannot open.

**Verified**
- 15 new tests in `tests/test_billing.py`, one or more for each row above. 10 fail on the code
  before the change; the other 5 hold what already worked (subscribing on Vontry's trial, after it,
  and after a cancellation).
- Full suite on SQLite: 1796 passed, 37 skipped; the unknown-status test was added after that run,
  and `tests/test_billing.py` run again (49 passed). `ruff check`, `ruff format --check`, `mypy`,
  `scripts/check_docs.py`: clean.
- Stripe's own pages for what each status means and what the portal offers.
- Not checked: a real Stripe account, test mode included. Whether the account limits a customer to
  one subscription is still unknown. Not looked at in a browser. Not run here: PostgreSQL (CI does).

**Files changed**
- `app/entitlements.py`, `app/web/billing.py`, `app/web/marketing.py`,
  `app/orchestration/stripe_events.py`, `app/web/templates/marketing/pricing.html`,
  `tests/test_billing.py`, DESIGN_SCREEN_SPECS §6.2, `CLAUDE.md`, this log.

**Open issues**
- Two Checkout pages opened before either is paid can still both be paid: Stripe keeps a session
  open for a day, and Vontry learns of a subscription only from the webhook. Stripe's setting that
  limits a customer to one subscription may close it; its page does not list `trialing` among the
  statuses that count.
- With two subscriptions, events of the one Vontry does not track still change the business:
  cancelling the older one would make a paying business read-only. Only invoices are told apart.
- An `incomplete` subscription reads as past due, so a cancelled business whose new card is declined
  has full access until Stripe voids it, within a day.
- The banners still link to `/pricing`; RD-1 changes them.
- No contract notice is owed (C-84): no price, legal text, `SUBPROCESSORS` or plan feature changes.

**Decisions for the owner**
- None new.

**Next task**
- As before: RD-1's screens.

---

## 2026-12-24 — RD-6b round 1 approved, reviewed and its questions answered (C-116..C-119; docs only)

**Implemented**
- Documentation only; no code, template, stylesheet or test changes.
- **Approval.** The owner approved round RD-6b/round-1 as the design system on 2026-12-24 ("I approve
  RD-6b round 1 as the design system"; stop point 3, handoff §7.3). The round is copied to
  `var/design/redesign/RD-6b/approved/` (35 files, identical to the round as delivered).
- **P-1 to P-9**, approved the same day, are recorded here:
  - P-1: dimension chips are square-cornered and outlined, in plum, umber and teal;
  - P-2: every status pill carries a mark shape as well as its colour and words;
  - P-3: 57 new role and token names;
  - P-4: on dark marketing frames the primary action is light;
  - P-5: the scanner's beam is pale blue;
  - P-6: `--font-display-plain` merges into `--font-display`;
  - P-7: three breakpoint ranges (below 720, 720 to 1079, 1080 px and up) replace five breakpoints;
  - P-8: corners tighten to 8 and 12 px, from 10 and 14;
  - P-9: on long posting forms the posting bar stays above the phone bar.
- **None of the nine needs a C-entry.** None changes a recorded decision. ADR-0106 fixes where colours
  and roles live, not which roles exist (P-3), and names no breakpoint (P-7).
  FRONTEND_ARCHITECTURE_PLAN §6.2 lists today's five breakpoints, so RD-1 updates it with
  `semantic.css`.
- **Feasibility review** (handoff §7.4), `REVIEW.md` in the round's folder. Of 26 components and floor
  boards: 5 buildable as designed, 19 with a named change, 2 need a decision (PD-98, PD-99). Of the
  brief's ten points: 4 as designed, 6 with a named change.
- **The owner's answers to the review**, the same day:
  - PD-98 → C-117: the counted o replaces the square and the dot; C-90 B-1 and C-94 (3) amended. No
    filing or printed use until the attorney's search of VONTRY, VENTORY included, is done;
  - PD-99 → C-118: posting a delivery gets a confirm page of its own, with the review's summary. The
    recommendation was to post from the review;
  - the six named changes → C-119, approved as written.
- The handoff, the brief, sheets 1.1, 1.3, 3.1, 4.4 and 4.5, and tasks RD-1, RD-3 and RD-4 follow.
  RD-6b is Completed.
- **PD-89 closed as C-116.** RD-6a's approval (2 · Prussian, W1 amber) dates from 2026-12-15 and had
  not been recorded, so RD-6b depended on an open decision. RD-6a is Completed.

**Verified**
- `python scripts/check_docs.py`: clean; `tests/test_docs_contract.py`, `tests/test_criteria_trace.py`
  pass.
- For the review, on a copy of the repository outside it:
  - `tests/test_style_rules.py` with the round's tokens and `components.css`: 11 pass, 1 fails (nine
    class names shared with the marketing sheet);
  - the 82 contrast pairs recomputed from the tokens: all as stated, all pass;
  - the round's sheets rendered in Chromium at eight widths and on a 375 px touch screen: the header is
    756 px wide on a 720 px screen, 868 px with several businesses.
- For PR #96 against the round's tokens, on `main` at `9d6b14c`: the style tests give the same single
  failure (12 pass). The round sets Inter at weight 600; `fonts.css` declares it up to 500, so a
  browser would fake the bold. The font file holds 600 (measured in Chromium).
- Not checked: real pages in the new design, Safari, a screen reader.

**Files changed**
- `docs/product/PRODUCT_DECISIONS.md`, `docs/roadmap/` (DEVELOPMENT_TASK_BREAKDOWN, DESIGN_HANDOFF,
  DESIGN_SCREEN_SPECS, REDESIGN_BRIEF), this log. In `var/` (not in Git): `REVIEW.md` and `approved/`.

**Open issues**
- The review's other corrections (CSS clashes, accessible names, wording, slips in the drawings) go to
  Claude Design with each step's screens. RD-1's are the clashes that landing `components.css` whole
  would cause.
- C-118 on the invoice review: C-107 describes a link (GET) to the confirm page, but the review's ticks
  and quantities are not saved, and sheet 4.4 rules out autosave. The likely way is for the review to
  post to the confirm page, which writes nothing and carries the values on. RD-4's review settles it.
- PR #96 (`brand.css`, `fonts.css`) is reconciled with the round's tokens in RD-1's pull request: keep
  `fonts.css` and its link, load no font from another host (the reference pages do), and widen Inter to
  400–600.
- The round still draws the PIN prompt on Today for every member without a PIN. C-115 (PD-97, decided
  2026-12-21) shows it only in a business with an active Employee account, and wins.
- `var/` is not in Git: the approved folder belongs in the owner's own backups.
- No contract notice is owed (C-84): no price, Terms, Privacy, `SUBPROCESSORS` or plan feature changes.
  C-104's 30-day email still stands for T4B.04.

**Decisions for the owner**
- None open: PD-98 and PD-99 decided as C-117 and C-118.
- For the owner to arrange: the attorney's search of VONTRY, VENTORY included (C-117).

**Next task**
- RD-1's screens, by Claude Design, then the owner's approval and their feasibility review.
  The tokens and `components.css` land in RD-1's pull request, not before its screens are approved.

---

## 2026-12-24 — The audit accepts one Pillow finding until 13.1.0 (ADR-0112)

**Implemented** (owner: "Accept for now")
- The Dependency audit job ignores CVE-2026-137940 and nothing else. It was published on 2026-12-22
  against Pillow 13.0.0, the newest release, and failed the audit of every change to code.
- `tests/test_dependency_audit.py`: the app never names `ImageMath`; every ignored finding is one
  the test lists, has an ADR, and is dropped once the lock leaves the version it was accepted at.

**Verified**
- CI's audit command, run here on the lock: with the exception "No known vulnerabilities found, 1
  ignored"; without it, this finding and no other.
- Each of the new tests fails when its rule is broken: an unrecorded exception, Pillow at 13.1.0 in
  the lock, `ImageMath` named in the app.
- Full suite on SQLite: 1779 passed, 37 skipped, and the 3 new tests. `ruff check`,
  `ruff format --check`, `mypy`, `scripts/check_docs.py`: clean.
- Not run here: PostgreSQL (CI runs it).

**Files changed**
- `.github/workflows/ci.yml`, `tests/test_dependency_audit.py` (new), ADR-0112 and its index row,
  this log.

**Open issues**
- Review by 2027-01-09: Pillow 13.1.0, with the fix, is planned for 2027-01-02. The change that
  updates Pillow must drop the `--ignore-vuln` and the test's entry, or the test fails.

**Decisions for the owner**
- None new.

**Next task**
- As before: RD-6b's feasibility review.

---

## 2026-12-24 — Personal data that need not leave Vontry does not (ADR-0111, R-18)

**Implemented** (owner: "Fix the four gaps", from a privacy review the same day)
- Error reports: no local variables are sent; every string of an event passes the logs' own mask;
  `Referer` and the headers naming the visitor's address are filtered; database errors carry no
  statement values, and Postgres' `DETAIL:` row is hidden, in Vontry's logs too.
- Photos: `without_metadata()` takes out where, when and on what device a photo was taken before it
  is stored or sent to Anthropic, without touching a pixel. A damaged photo is refused with what to
  do. The type sent is the one the bytes show.
- Fonts: the 26 files Google served, with their licences, are in `app/web/static/fonts/`; the CSP
  names no other host.
- POS orders: a line without a catalog item is "Custom amount"; a modifier takes its name from the
  catalog copy, never from what was typed.

**Verified**
- The new tests fail on the code before the change (13) and pass on it.
- Full suite on SQLite: 1771 passed, 37 skipped. The JPEG cleaner was tightened after that run; the
  125 tests of photos, receiving and storage were run again and pass.
- `ruff check`, `ruff format --check`, `mypy`, `scripts/check_docs.py`: clean.
- Chromium: axe on every page and the scanner flow pass (5); the landing, pricing, sign-in and
  sign-up pages are pixel-identical before and after, and the browser contacts only Vontry.
- 253,809 deliberately damaged photos: each is cleaned or refused, except 27 of the 84,603 JPEGs,
  where the damage made the camera's notes pass for a part of the picture.
- Not run here: PostgreSQL (CI runs it).

**Files changed**
- `app/`: `monitoring.py`, `observability.py`, `db.py`, `extract/` (`metadata.py` new, `images.py`,
  `expiry.py`, `invoice.py`), `orchestration/receiving.py`, `order_ingestion.py`, `main.py`,
  `web/headers.py`, `web/static/fonts/` and `css/tokens/fonts.css` (new), `css/tokens/brand.css`,
  the document layout and the landing page.
- `tests/`: `test_photo_metadata.py` (new), deployment, observability, order ingestion, invoice AI,
  style rules, security headers, UI parity, `sample_files.py`.
- `docs/`: ADR-0111 and its index row, DESIGN_HANDOFF, FRONTEND_ARCHITECTURE_PLAN, this log;
  `CLAUDE.md`.

**Open issues**
- A name written into an error message cannot be told from other words. PDFs are stored and sent as
  they are; a GIF is stored as it is.
- Orders and photos stored before this change keep what they had (development and sandbox only).
- The privacy page is unchanged: it says error reports can include the IP address and browser
  details, which is now more than they do. Its review is the owner's (still a draft).

**Decisions for the owner**
- None new. No customer notice is owed: the legal pages are not published, and Google was on no list.

**Next task**
- As before: RD-6b's feasibility review.

---

## 2026-12-21 — RD-6b round 1's decisions recorded (C-107..C-115, ADR-0110; docs only)

**Implemented**
- Documentation only; no code changes. Claude Design's handoff from RD-6b round 1 brought five
  decisions the owner approved in the design round, and a clarification of C-100:
  - C-107 (P-10, 2026-12-17): an irreversible action asks on a page of its own (GET), whose button
    posts; it replaces `post_form(confirm=…)` and the confirm script;
  - C-108 (P-11, 2026-12-17): the quantity field is typed, with − and + shown by a script;
  - C-109 (P-12, 2026-12-17): banners most serious first, none closes; the email banner is info
    with ONB-10's words; receiving's row states;
  - C-110 (P-13, 2026-12-19): Scan is the last page of Stock, and a header action in receiving
    and counts;
  - C-111 (P-15, 2026-12-21, option A): a PIN is cleared on Settings → "PINs for shared devices",
    with the permission and the role rule enforced on the server.
- C-112, the handoff's addendum (owner-approved the same day): on a shared device "Post count",
  voiding waste, throwing away a lot and voiding a run take the PIN on their confirm page
  (consequences, PIN, named button; the fourth digit submits nothing); blue is the action ready,
  crimson failed or destructive (top edge and button only), amber attention; the pick, the PIN and
  the save in one transaction under one lock; every one of the six saves idempotent. It extends
  C-103 and details C-105 and C-107; ADR-0109 (8) is amended with the lock (the picked member's
  row, which a Manager's clear in ADR-0110 also takes).
- Two more, owner-approved the same day:
  - C-113 (P-16): the invoice review's item picker filters its A–Z list in the page, with no
    reload and nothing typed lost; without JavaScript the full list; no search on the server;
  - C-114 (P-17): "Count your stock" comes right after "Add your items" in Getting set up; only
    the order in `checklist()` changes.
- C-100 is clarified in place (2026-12-21), its text unchanged: a freshly signed-in device works as
  its own account until someone is picked; "That's me" is a pick; the two lines' wording.
- C-106 is skipped: the unmerged `fix/throttle-hardening` holds it.
- ADR-0110 holds the permission, the role order, the three routes and the tests for
  clearing a PIN. C-101 and ADR-0109 point to it.
- The screen sheets follow: 1.1 (Scan's open point closed), 1.3, 3.1, 3.3, 3.4, 3.7, 3.8, 3.12, 4.4,
  7.1, 7.6, 7.12; so do the handoff's §1.2, §5 and §6.3, RD-1, RD-6b, T4B.04 and roles §6.
- Claude Design's answers, the same day:
  - P-14 (the "Working as" line on every page) was withdrawn, not decided: superseded by C-98 and
    C-100..C-105, which keep the line on Today only;
  - the rest of the handoff's section 3 completed ADR-0110 with what it lacked: a refused clear
    writes no history event; no Clear for a member without a PIN; the list never reads a hash; a
    test that a cleared member cannot be picked. The rest was already there;
  - section 4: RD-3 takes C-100's clarification (the lapse and names, no PIN); T4B.04 takes Your
    PIN (`/app/settings/pin`), the Today prompt, the PINs page with `pin.reset`, C-112, and the
    release order (C-104's email; 30 days; setting a PIN; 14 days; asking). Section 4 also named
    C-113 for T4B.04; it is the invoice review's search, so it stays with RD-4;
  - section 5: PD-97 opened, who sees the prompt on Today. The owner chose option (C) the same
    day, recorded as C-115: only in a business with at least one active Employee account, derived
    from active memberships and roles, with no new setting or field. Sheet 3.1, the handoff's §1.2
    and §6.3, T4B.04 and ADR-0109's release 1 follow.
- C-107..C-115 put back in numeric order in PRODUCT_DECISIONS §1 (C-112 to C-114 had gone in
  after C-107).
- The round is saved: `var/design/redesign/RD-6b/round-1/` (31 files) and RD-6a's rounds 1 to 4
  and `approved/` (34 files), copied from the owner's download.

**Verified**
- `python scripts/check_docs.py`: clean; `tests/test_docs_contract.py`, `tests/test_criteria_trace.py`
  pass.

**Files changed**
- `docs/product/` (PRODUCT_DECISIONS, USER_ROLES_AND_PERMISSIONS), `docs/adr/` (0110, 0109,
  README), `docs/roadmap/` (DEVELOPMENT_TASK_BREAKDOWN, DESIGN_HANDOFF, DESIGN_SCREEN_SPECS), this
  log.

**Open issues**
- C-107..C-110's alternatives still point to design-system.md §7, now saved with the round.
- The handoff suggests `pin.clear`; ADR-0110 keeps C-101's `pin.reset`.
- Today "That's me" clears the pick (`pick_person()`, `app/web/floor.py`), and `floor_person()`
  returns nothing when the account's own person is picked. Under C-100's clarification it is a pick
  that lapses: RD-3 stores it as one.
- PD-89 is still open in §3, though RD-6a's approval (2 · Prussian, W1 amber) is in
  `var/design/redesign/RD-6a/approved/APPROVAL.md`, and RD-6b has started from it.
- C-112 (4) asks more than today's code does. A repeat is refused, not shown as done: "Post count"
  ("already been posted", by a conditional status change), voiding waste or a run ("already
  voided", checked with no lock), throwing away a lot ("holds nothing"). A waste form sent twice
  logs two entries. The opening count is keyed by its form and repeats safely. T4B.04 makes all six
  idempotent.
- Today each invoice line picks its item from a select of the whole catalogue, with no search
  (UX-07), and `checklist()` puts the count after alerts. No test pins the order.
- No contract notice is owed: no Terms or Privacy text changes. C-104's stands for the PIN.

**Decisions for the owner**
- None open: PD-97 decided as C-115 (owner: "I approve option C: only businesses with at least
  one active Employee account").
- ADR-0110 accepted the same day (owner: "Approve ADR-0110"), with what it sets beyond
  C-111: the role order (an unranked role is refused), 403 for a member the rule refuses,
  `require_writable` on the POST, and ending the member's picks.

**Next task**
- RD-6b's feasibility review (`REVIEW.md` in `var/design/redesign/RD-6b/round-1/`, handoff §7.4).

---

## 2026-12-19 — The PIN on shared devices decided (PD-91..96 → C-100..C-105, ADR-0109; docs only)

**Implemented**
- Documentation only; no code changes. Claude Design's §8.5 raised five decisions before the PIN
  ships. C-99 had settled part of them, so PD-91 to PD-95 covered only what was left, and PD-96
  added the other ways to post waste or a count. The owner approved all six and ADR-0109 the same
  day, with three clarifications:
  - the encryption key is kept apart from the database, and the lockout holds across devices and
    sessions (C-102);
  - a personal device, where nobody was picked, is never asked; picking a member takes that member's
    PIN (C-105, which amends C-98 (2) and C-99 (5));
  - every write endpoint audited, and the rule enforced on the server (C-105, ADR-0109).
- The audit read the 131 write routes from the running application. An Employee account reaches 41.
  It found two saves PD-96 had missed: the opening count and voiding a production run.
- ADR-0109 now holds who is asked and when, the enforcement, the endpoint table, the scope by
  release and the tests. C-99 stands otherwise: the lapse in RD-3, the PIN in T4B.04.
- STF-FR-09, roles §6, WF-23, RD-3, RD-6b, T4B.04, S-04, the Today sheet and the design handoff
  follow the decisions.

**Verified**
- `python scripts/check_docs.py`: clean; `tests/test_docs_contract.py`, `tests/test_criteria_trace.py`
  pass.
- Probes run against today's code and removed afterwards:
  - the throttle's tries per day, with `hit()` and `locked_for()` on a moved clock;
  - 20 guesses at once on a throwaway PostgreSQL 16: all checked and about a quarter counted; with
    the member's row locked first, 5 checked and 5 counted;
  - the cookie from before a pick, put back: the next record named the device's account;
  - 30 wrong current passwords at `/app/settings/password`: none refused.

**Files changed**
- `docs/product/` (PRODUCT_DECISIONS, PRODUCT_SPECIFICATION, USER_ROLES_AND_PERMISSIONS,
  BUSINESS_WORKFLOWS), `docs/adr/` (0109, 0073, README), `docs/roadmap/`
  (DEVELOPMENT_TASK_BREAKDOWN, DESIGN_HANDOFF, DESIGN_SCREEN_SPECS,
  SECURITY_AND_RELEASE_CHECKLIST), this log.

**Open issues**
- In existing code, outside this approval and unchanged: sign-in's lock never passes 8 minutes,
  though ADR-0032 says 1 hour; guesses sent at once slip past it, and past two-step sign-in's; the
  password form in Settings counts no wrong passwords.
- No contract notice is owed now. C-104 sets the one the PIN will owe.

**Decisions for the owner**
- None open: PD-91 to PD-96 decided as C-100 to C-105.

**Next task**
- RD-6b (Claude Design), with the wrong-PIN state redrawn in crimson (C-103).

---

## 2026-12-18 — Shared floor devices: the pick lapses, and waste and a posted count take a PIN (C-98, C-99)

**Implemented**
- Documentation only; no code changes. The owner asked how the "Working as" line works and whether
  a rushed colleague could record under someone else's name. They can today: any active member can
  be picked with no check (`pick_person`, `app/web/floor.py`), the pick lasts until it is changed,
  nobody records the pick, and the records do not name the shared account (ADR-0073). R1.1's PIN
  switch only proves who switched in. The owner chose "Expiry + risky-save PIN".
- `PRODUCT_DECISIONS.md`: C-98 records the decision; PD-14 notes it. PD-90 covered the idle
  time, timing, record trail, who may be picked and PERF-05. The owner approved it the same day,
  recorded as C-99: the pick lapses after 2 minutes idle and ships in RD-3; the PIN, with each
  pick and PIN written to the business's history and the Privacy line, ships in T4B.04 (R1.1);
  no new column; anyone may be picked; PERF-05 does not count the PIN step.
- STF-FR-09, PERF-05, `USER_ROLES_AND_PERMISSIONS.md` §6, WF-23 step 1, RD-3, T4B.04, and the
  Tasks line of ADR-0073 now describe C-98 and C-99. The design sheets for Today, a count
  session and Waste (`DESIGN_SCREEN_SPECS.md` §3.1, §3.3, §3.4) and the handoff's §1.2 and
  component list add the lapsed state and the PIN step.

**Verified**
- `python scripts/check_docs.py`: clean.

**Files changed**
- `docs/product/PRODUCT_DECISIONS.md`, `docs/product/PRODUCT_SPECIFICATION.md`,
  `docs/product/NON_FUNCTIONAL_REQUIREMENTS.md`,
  `docs/product/USER_ROLES_AND_PERMISSIONS.md`, `docs/product/BUSINESS_WORKFLOWS.md`,
  `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md`, `docs/roadmap/DESIGN_SCREEN_SPECS.md`,
  `docs/roadmap/DESIGN_HANDOFF.md`, `docs/adr/0073-employee-home-and-logged-by.md`, this log.

**Open issues**
- Terms §4.2 ("each person picks their own name before recording") is still true, so no notice
  is owed. When the PIN ships in T4B.04, the Privacy Policy's list of what is kept about a member
  gains it, with RUNBOOKS §7's 30-day notice if that change is material and the pages are
  published by then (C-99).

**Decisions for the owner**
- None open: C-98 recorded "Expiry + risky-save PIN", C-99 "Approve PD-90".

**Next task**
- RD-6a (Claude Design), unchanged.

---

## 2026-12-15 — CI waits less: no "up to date" rule, docs-only changes skip the code checks, suites on every core (C-97)

**Implemented**
- `.github/workflows/ci.yml`: a first job, "What changed", decides whether a change is
  documentation only (every path under `docs/` or Markdown at the root, no Python); any doubt, or
  a manual run, counts as code. "Tests (SQLite)" always runs the docs contract, and the criteria
  trace on a documentation-only change; the suite and the six other required jobs run only for
  code, and GitHub counts a skipped job as passed. Every job runs unless the workflow is cancelled,
  so a failure of the first job runs everything.
- The SQLite and Postgres suites run with `pytest-xdist` (`--dist loadgroup`; `-n auto` on SQLite,
  `-n 4` on Postgres), added as a
  development dependency (`pyproject.toml`, `uv.lock`). `tests/conftest.py` gives each worker its
  own Postgres database beside `TEST_DATABASE_URL`, created on first use;
  `tests/test_demo_business.py` is one `xdist_group`, so its module fixture is built once.
- `tests/test_resend_webhook.py`: the skew cases freeze the verifier's clock (the flake CI hit on
  #87, more likely under parallel load; the same commit as #87's).
- "Protect main": "Require branches to be up to date before merging" unticked (saved once the
  owner confirmed access on GitHub).
- ADR-0108; C-97; `CLAUDE.md` (the ruleset, the fast local run, Postgres per worker, CI).

**Verified**
- Locally, 16 cores, SQLite: `--dist loadfile` 8 min 32 s, `--dist worksteal` 9 min 24 s (the demo
  rebuilt by five workers, and the Resend flake), `--dist loadgroup` 6 min 50 s: 1738 passed, 37
  skipped, as on CI's serial run.
- Postgres 16 in Docker, `--dist loadgroup`: four workers, 1775 passed, none skipped, 24 min 22 s
  (CI's serial run took about 45). Sixteen workers ran out of the server's lock table (`out of
  shared memory`: 17 failed, 542 errors), so the Postgres job runs `-n 4`.
- The change detection classified eight sample sets of paths as intended; the workflow parses.
- ruff, mypy (210 files) and `python scripts/check_docs.py`: clean.

**Files changed**
- `.github/workflows/ci.yml`, `pyproject.toml`, `uv.lock`, `tests/conftest.py`,
  `tests/test_demo_business.py`, `tests/test_resend_webhook.py`, `CLAUDE.md`,
  `docs/adr/0108-ci-docs-only-changes-and-parallel-suites.md`, `docs/adr/README.md`,
  `docs/product/PRODUCT_DECISIONS.md` (C-97), this log.

**Open issues**
- The first CI run on GitHub's four-core runners gives the real timings; ADR-0108 keeps the local
  ones.
- GitHub refused every job on 2026-12-15 while the repository was private (spending limit or
  payment). Resolved: the owner made it public again, as `CLAUDE.md` says it is, and #87's
  re-run passed all seven checks.

**Decisions for the owner**
- None open: C-97 recorded the owner's "Yes, all three".

**Next task**
- RD-6a (Claude Design), once #87 is merged.

---

## 2026-12-15 — The owner chooses deep blue: the handoff revised (C-96) and a Resend test flake fixed

**Implemented** (documents, and one test; no template, stylesheet, route or application code changed)
- `docs/roadmap/DESIGN_HANDOFF.md` replaced by the owner's revision: deep blue (deep slate /
  blue-grey) is the selected brand direction; RD-6a refines its palette in two or three
  refinements rather than comparing three directions; §0.1 (new) separates binding decisions from
  visual proposals; B-1's non-colour conventions become principles; §6.6 scores brand character in
  place of distinctiveness; §7.4 names `palette-deep-blue-<n>.html`, `contrast-deep-blue-<n>.md`
  and `evaluation.md`. Added only the decision IDs (C-96, PD-89) where it names the selection and
  the approval.
- `PRODUCT_DECISIONS.md`: C-96 records the selection and what stays open; PD-88 decided → C-96;
  PD-89 (new, open) approves the palette refinement; C-94 and C-95 carry the amendment; the
  handoff anchors follow §2.5's new heading.
- Aligned: the brief (header and §3 notes, B-1's row), RD-6a and RD-6b in the task index and
  Track R, Track R's order in the master roadmap, row 19 of the roadmap README, and screen sheets
  §0.1 (the primary action leads a hierarchy) and §1.2 (the screen order is a reference).
- `tests/test_resend_webhook.py`: the skew cases freeze the verifier's clock. With the wall clock,
  `int()` truncation plus the request's latency could bring the +301 s case inside the 300 s
  window, and CI on #87 failed on it (`tamper4`, 200 instead of 400).
- Outside Git: `var/design/handoff/upload/1-read-first/` refreshed.

**Verified**
- `python scripts/check_docs.py`: clean. `tests/test_docs_contract.py`,
  `tests/test_criteria_trace.py`, `tests/test_resend_webhook.py`: passed.

**Files changed**
- `docs/roadmap/DESIGN_HANDOFF.md`, `docs/roadmap/DESIGN_SCREEN_SPECS.md`,
  `docs/roadmap/REDESIGN_BRIEF.md`, `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md`,
  `docs/roadmap/MASTER_DEVELOPMENT_ROADMAP.md`, `docs/roadmap/README.md`,
  `docs/product/PRODUCT_DECISIONS.md` (C-96, PD-88, PD-89), `tests/test_resend_webhook.py`, this
  log.

**Open issues**
- None. C-96 (4), which loosens what C-94 (3) kept from B-1, was confirmed by the owner the same
  day and recorded in the handoff (§2.1, §6.5, §7.2), the brief and sheet field 0.1: hairline
  rules are preferred, not mandatory; every screen keeps one clearly identifiable primary action,
  other actions may be prominent, and secondary and contextual actions stay accessible.

**Decisions for the owner**
- PD-89 (open): approve one deep-blue palette refinement at the end of RD-6a.

**Next task**
- RD-6a: upload `var/design/handoff/upload/` to Claude Design and paste handoff §7.2.

---

## 2026-12-15 — Redesign handoff completed: screen sheets, RD tasks, scoring and the return path

**Implemented** (documents only; no template, stylesheet, route or test changed)
- `docs/roadmap/DESIGN_SCREEN_SPECS.md` (new): one sheet per screen the redesign designs, by
  step (B-8): about 60 sheets from sign-up to the founder console. Each gives the route and
  template, who may open it (by permission key and role), its job, its one primary action, the
  other actions it keeps, the data it shows, every state the template renders, what is hidden
  without costs, its audit findings (High marked), what to keep and what it must not change. A
  shared frame (§0.3) covers the banners, the read-only business, the location picker and the
  widths once.
- `DESIGN_HANDOFF.md`:
  - the intro, the flow and §7.3 updated now that PR #84 is merged;
  - §6.1 gives each phase and step its ID and its screen sheets;
  - §6.4 asks Phase 7 to follow the sheets;
  - §6.6 (new): the scoring sheet for PD-88: 1 to 5 on four criteria, with evidence and notes.
    The scores support the choice and do not make it; an AA failure is fixed before a direction
    can be chosen;
  - §7.1 and §7.2: the screen sheets and the annotated notes uploaded, and the prompt extended;
  - §7.4 (new): what comes back and where (`var/design/redesign/<ID>/round-<n>/`), file names
    after the sheets, `NOTES.md`, and the feasibility review's `REVIEW.md`;
  - §7.5 (new): how `vision.md` is annotated, and what it marks as not designed.
- Track R in `DEVELOPMENT_TASK_BREAKDOWN.md`: RD-6a (Ready), RD-6b and RD-1 to RD-7, in the
  index and in a section of their own; Track R in `MASTER_DEVELOPMENT_ROADMAP.md`; the brief's
  §8 records the names; row 20 in `docs/roadmap/README.md`.
- The owner's decision recorded as C-95: the task IDs, the sheets as a record of behaviour (never
  a redesign of product functionality), the scoring, the return path and the annotated notes.
- Outside Git: `var/design/handoff/upload/` rebuilt (the screen sheets added, `vision.md`
  replaced by `vision-annotated.md`, the README's "wait for PR #84" removed).

**Verified**
- Routes, templates, permission keys and actions read from `app/web/*.py` by a script (222 routes)
  and each template's headings, columns, forms, buttons, permission checks and conditions by
  another; role presets from `app/access/permissions.py`. Each audit finding placed on the sheet
  of the template its evidence cites.
- `python scripts/check_docs.py`: clean. `tests/test_docs_contract.py`: passed.

**Files changed**
- `docs/roadmap/DESIGN_SCREEN_SPECS.md` (new), `docs/roadmap/DESIGN_HANDOFF.md`,
  `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md`, `docs/roadmap/MASTER_DEVELOPMENT_ROADMAP.md`,
  `docs/roadmap/REDESIGN_BRIEF.md`, `docs/roadmap/README.md`, `docs/product/PRODUCT_DECISIONS.md`
  (C-95), this log.

**Open issues**
- B-4 does not place Scan in a navigation group; the step 1 design proposes where (sheet 1.1).
- The sign-in pages (log in, two-step code, passwords, invitations) are not named in B-8; the
  sheets put them in step 2 for the owner to confirm (sheet 2.4).
- Approved design rounds live under `var/`, outside Git: the owner keeps them in their own
  backups (handoff §7.4).

**Decisions for the owner**
- PD-88 (open): the colour direction, chosen with the §6.6 scoring sheet.

**Next task**
- RD-6a: upload `var/design/handoff/upload/` to Claude Design and paste handoff §7.2.

---

## 2026-12-15 — Redesign Phases 4 and 5: the workflow UX audit and the design handoff

**Implemented** (documents only; no template, stylesheet, route or test changed)
- `docs/audit/WORKFLOW_UX_AUDIT.md`: ten workflows (onboarding, floor, receiving, inventory,
  waste and adjustments, expiration, reordering, reconciliation, the dashboard, marketing and
  settings). Each has its objective, the path today, findings with evidence and severity,
  recommendations and what to keep. 132 findings, 32 High, in ten recurring patterns (§1.2).
  Six defects (§1.3) and eleven product-scope ideas (§1.4) are listed apart; none was acted on.
- `docs/roadmap/DESIGN_HANDOFF.md`: three rules, product identity, design foundations (the
  locked system, the tokens as built, measured contrast, refinements F1–F6, PD-87), workflows,
  findings, technical constraints, scope and order (B-8), deliverables, acceptance, and the
  instructions and stop points for Claude Design.
- The owner's colour decision (2026-12-15): PD-87 decided as C-94. B-1's colour is reopened:
  no warm orange or red, and vermilion is not the primary action. Amber is kept for warnings and
  crimson for critical errors; the typefaces and the mark's form are kept. Three cool directions
  are compared on Vontry screens first. The choice is the new open PD-88.
- `REDESIGN_BRIEF.md` amended: the header, §3, §7 row 12 (amber for differing rows) and §9 B-1.
  The handoff's Phase 6 is split: 6a, three directions; 6b, the design system.
- Index rows in `docs/roadmap/README.md` (19) and `docs/audit/README.md` §8.

**Verified**
- Every page captured at `c155e96` (PR #84's head) with the parity harness, real fonts, for
  anonymous, Owner, Employee and founder at 1280 and 375 px: 127 pages
  (`var/design/handoff/parity/`, not in Git). The capture used a scratch copy whose font
  blocking was turned off; the repository's harness is unchanged.
- High findings re-checked against the code or a capture: REC-02, REC-03, RCV-01, INV-01,
  FLR-01, WST-06, EXP-04, MKT-01, SET-01, SET-04, SET-05, SET-06, ONB-03, DSH-01. RCV-02's blank
  table on the Employee phone is unconfirmed (D-6).
- Contrast ratios in the handoff §2.3 computed from `tokens/brand.css` (WCAG 2.x formula).
- `python scripts/check_docs.py`: clean.

**Files changed**
- `docs/audit/WORKFLOW_UX_AUDIT.md`, `docs/roadmap/DESIGN_HANDOFF.md` (new).
- `docs/product/PRODUCT_DECISIONS.md` (C-94, PD-87 closed, PD-88), `docs/roadmap/REDESIGN_BRIEF.md`,
  `docs/roadmap/README.md`, `docs/audit/README.md`, this log.

**Open issues**
- Defects found by the audit (§1.3), each a small fix of its own:
  - D-1: Expiring's "today" is UTC (`app/web/dashboard.py:271`).
  - D-2: exception fix links.
  - D-3: three destructive actions without confirmation.
  - D-4: the landing page's write-back claims.
  - D-5: a typed "30 days".
  - D-6: to verify on a phone.
- Design waits for PR #84 to merge (C-92). Screens wait for PD-88.

**Decisions for the owner**
- PD-88 (open): which of the three colour directions becomes Vontry's, chosen once Claude Design
  has rendered them.

**Next task**
- PR #84's review and merge. Then Phase 6a (three colour directions) with Claude Design, per
  the handoff §7.

---

## 2026-12-15 — FE-6 and FE-7 Completed (Track F)

**Implemented**
- Merged into `main`, in order:
  - PR #80, the sales coverage tests' midnight date (`04307ea`);
  - FE-6 wave A, PR #81 (`567e324`), and wave B, PR #82 (`b21f336`);
  - FE-6 waves C to F, FE-7 and the scanner fix, PR #84, squashed into `e73a43d`.
- The task index: FE-6 and FE-7 Completed.

**Verified**
- Each pull request's seven checks passed before it merged: the suites on SQLite and PostgreSQL
  16, lint and types, axe in Chromium, the standalone suite, the dependency audit and the Docker
  image.
- `main` at `e73a43d` has the same tree as the reviewed tip (the scanner fix, rebased onto #80).
- Each piece's own entry below lists its parity capture, axe run and suites, and its approvals:
  every wave's visible differences under D-5; wave E's real invoice read and phone scan
  (2026-12-13); the scanner fix's phone check (2026-12-14).

**Files changed**
- `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md` (FE-6, FE-7), this log.

**Open issues**
- Track F's rule "one stage, or one FE-6 wave, per pull request, and each one revertible" was set
  aside for waves C to F, FE-7 and the scanner fix at the owner's request on 2026-12-15 ("they
  should be all in one branch and commit and push"; "squash and merge it when checks pass"): one
  CI run of about 47 minutes instead of six in turn, since `main` takes only a branch that is up
  to date with it. `e73a43d` reverts the six together; each one's own commit stays on the branch
  `feat/fe-6-c-to-f-fe-7-scanner`, for reverting one alone.
- The merged branches stay on GitHub (`feat/fe-6-wave-a` to `-f`, `feat/fe-7`,
  `fix/scanner-rereads`, `fix/coverage-midnight`, `feat/fe-6-c-to-f-fe-7-scanner`) until the
  owner says to delete them.
- GitHub's API answers 404 for this repository without signing in, so it reads as private;
  this repository's `CLAUDE.md` says it is public.

**Decisions for the owner**
- PD-85 (what a scanned item shows) and PD-86 (reading best-before dates from a photo) are open,
  from the scanner's phone check (its entry, 2026-12-13).

**Next task**
- The redesign's step 1, the foundation ([REDESIGN_BRIEF §6](roadmap/REDESIGN_BRIEF.md), C-89,
  C-90, C-92): its task entry first, then the work.

---

## 2026-12-14 — The sales coverage tests read today when they run, not when they are collected

**Implemented**
- `tests/test_sales_coverage.py` set `TODAY = datetime.now(UTC).date()` when pytest collected
  the file. The full suite for FE-6 wave F's review ran from 2026-12-13 22:55 to 2026-12-14
  04:55 UTC, reached this file after midnight, and failed 5 tests: they compared that stale day
  with the code's own clock. The file passed (11) when run again at once.
- Today is now a `today` fixture, read when each test runs; the dates the tests use are
  unchanged relative to it. `test_this_file_reads_no_clock_when_it_is_collected` fails if a
  statement outside a function reads the clock again.

**Verified**
- A pytest plugin (not committed) made `datetime.now()` read 23:00 UTC the day before and
  `date.today()` yesterday while the files were imported, and the real clock afterwards: a run
  collected before midnight and run after it, every value computed at import consistent.
  - On `main` (`2f20e71`): the same 5 tests fail, as in the real run. The plugin with the real
    clock (a control): all pass.
  - With the fix: 12 passed, crossed or not. The new guard finds line 31 in the old file.
- ruff (check, format) and mypy (210 files): clean. Full suite on SQLite, 2026-12-14 05:42 to
  06:28 UTC: 1732 passed, 37 skipped.

**Files changed**
- `tests/test_sales_coverage.py`, this log.

**Open issues**
- Eight other test files also read the clock at import: `test_batches.py` (`date.today()`),
  `test_count_sessions.py`, `test_daily_sales.py`, `test_expiry_actions.py`,
  `test_order_ingestion.py`, `test_recipe_backdating.py`, `test_sales_import.py` and
  `test_waste.py`. All pass under the same simulated midnight (83 tests with this file), so
  they are left as they are; the same fixture would cover them if one ever fails this way.

**Decisions for the owner**
- None: a test-only change, for review as its own pull request.

**Next task**
- FE-6 and FE-7's pull requests, on the owner's approval.
## 2026-12-13 — The scanner: one read is one action, a working Start camera, an honest date reader

From the owner's phone check of wave E (its entry below, 2026-12-13): three defects in the
scanner's script as written since 2026-09-15 (`d0c84be`). No task ID yet: task IDs wait until
FE-6 and FE-7 merge. On `fix/scanner-rereads`, on top of FE-7; not pushed.

**Implemented**
- One read is one action (`app/web/templates/app/scan.html`): once a lookup opens a result, the
  camera keeps running (Scan the date photographs it) but its reads wait, with the browser's
  reader not even asked, until the person taps Scan the next one, now on every result screen
  (found, not recognised, done). Before, the same code was looked up again every 1.5 seconds
  while in view and each lookup redrew the result, discarding a receive or count half filled in.
  A code whose check digit fails holds nothing, so a clean read still replaces it. Scan the next
  one moves the cursor to the typed-code field only with the camera off, where a phone's keyboard
  would not cover it.
- Start camera works before the barcode library arrives: the 336 KB library is deferred, so it
  no longer holds up the script that wires the buttons; Start camera is disabled until that
  script has run. With no browser reader (an iPhone), the camera opens at once and says "Loading
  the barcode reader…" until the library arrives; if it fails to load, the page says so instead
  of "This browser cannot read barcodes".
- Scan the date with no AI key: `get_reader()` returns `UnavailableExpiryReader`, whose refusal
  (`ExpiryReaderUnavailable`) the route answers with "Reading dates from a photo is not set up
  here. Type the date instead." Before, the stand-in reader answered "nothing legible in the
  photo. Try again", though nothing had read it.
- `tests/test_browser_scanner.py`, in Chromium with its fake camera, runs in the browser CI job:
  a scripted browser reader holds a barcode in view through a link and a receive half filled in;
  a misread is replaced by the next clean read; the library held back, the camera opens and a
  real barcode in the fake camera's picture is read through ZXing, once; a library that fails
  to load is named. Route and page tests in `tests/test_scanning.py`.

**Verified**
- `tests/test_browser_scanner.py`: 4 passed. Against the old page, 3 fail (the receive test
  saw 3 lookups in 3 seconds; neither library message appears) and the misread case passes,
  as it should: the old page already kept reading after a misread.
- The scanner, date photo, date and account suites: 95 passed. Full suite on SQLite: 1736
  passed, 37 skipped. Axe in Chromium on every page: passed. ruff, ruff format, mypy (210
  files) and the docs checker: clean.
- The owner's phone check of the fix (iPhone, 2026-12-14, a fresh demo built from this commit
  with no AI key, through a temporary tunnel): passed by the owner's account, everything but
  Scan the date working end to end, nothing reset while a barcode stayed in view. The demo's
  records agree: 3 lookups for 3 scans, the code linked once, one `receipt` (one batch,
  best-before 2026-12-31), no count saved. Scan the date answered that reading is not set up,
  as it should without a key.

**Files changed**
- `app/web/templates/app/scan.html`, `app/extract/expiry.py`, `app/orchestration/scanning.py`,
  `app/web/scanning.py`, `tests/test_scanning.py`, `tests/test_browser_scanner.py`,
  `.github/workflows/ci.yml`, `CLAUDE.md`, `docs/EXECUTION-LOG.md`,
  `docs/product/PRODUCT_DECISIONS.md`.

**Decisions for the owner**
- Approve the fix and where it lands: as its own change after FE-7.
- Proposed, not done: compress responses (for example Starlette's `GZipMiddleware`). The
  barcode library is 336 KB uncompressed and 99 KB compressed; a technical decision, it needs
  its own ADR and approval.
- From the phone check, two OPEN decisions: PD-85, a scanned item shows its details (levels,
  last count, batches and dates) in place of the Inventory button, which opens the dashboard;
  PD-86, Scan the date, since makers code their dates differently: recommended hidden until
  R2, where the spec has it (BAT-FR-17).

---

## 2026-12-12 — FE-7: the legacy frontend pieces retired, the style rules at zero (Track F)

**Implemented**
- Removed, each confirmed unreferenced by any template, script or Python module and without a
  planned use (D-9): `base.html`, `app/web/static/landing.css`, `app/_health_block.html`, the
  32 old token aliases (225 uses moved to their roles), the eight snack-box pill rules
  (`.pill.short` kept) and `.is-disabled`.
- `tests/test_style_rules.py`: no `style=""`, `<style>` block or literal colour in a template
  outside the emails; the per-wave list is gone, and FE-5's cases check each page's call.
- The header test reads `/static/css/surfaces/marketing.css`; TARGET_ARCHITECTURE §7 and
  `CLAUDE.md` state the frontend rules. The optional items (CSP `'unsafe-inline'`, BE-2, fonts)
  are not done: each needs its own approval.

**Verified**
- ruff, ruff format, mypy (210 files) and the docs checker: clean. Style rules, components,
  layout contracts, security headers, accessibility, brand, asset URLs: 122 passed.
- Parity against wave F, both captured 2026-12-12 15:40-15:49 UTC: 381 files, 127
  differences, every one a stylesheet version; no markup or screenshot changed.
- Final parity, the FE-1 baseline (`var/parity/fe1-run1`, 2026-12-09) against FE-7: 381 files,
  347 differences. They are FE-2 to FE-5's approved differences and FE-6's, listed per wave
  above for the owner.
- Full suite on SQLite: 1732 passed, 37 skipped, 1 failed:
  `test_a_busy_server_refusing_some_sign_ins_is_reported_not_thrown_away`, the wall-clock
  failure PR #79 fixed. #79 is merged and FE-6's branches are rebased onto it: at FE-7,
  `tests/test_load.py` passes (11).
  `test_every_screen_the_driver_opens_loads_for_each_role` passes, so every screen the load
  driver opens still loads.
- Axe in Chromium on every page: passed.
- Again on 2026-12-13, after wave F's fix to the dashboard's warning colours (its entry):
  parity against the corrected wave F, 127 differences, every one a stylesheet version; the
  FE-1 baseline against FE-7, 347 differences, as before; ruff, ruff format, mypy and the
  docs checker clean; style rules, components, layout contracts, security headers,
  accessibility, brand and asset URLs, 120 passed; `tests/test_load.py`, 11 passed.

**Decisions for the owner**
- Approve the removals and the final parity report.

---

## 2026-12-12 — FE-6 wave F: the dashboard, reports and the shared partials without inline styles (Track F)

**Implemented**
- 101 `style=""` out, and none is left outside the emails; `MAX_STYLE_ATTRIBUTES` is 0.
  - 12 pages: the dashboard, `_sales_status`, `_health_block`, exceptions, reorder, suppliers
    and a supplier, reports and a report, valuation, health and promotions.
  - 4 partials every application page includes: the business and session notices, the business
    switcher and log out.
- Mapped as in the earlier waves, with these named classes and choices:
  - the dashboard's needs-attention items take `.attention-item`, quieter with `.quiet` for an
    info item, in `surfaces/app.css`;
  - its finished checklist steps take `muted`, the colour they had;
  - its figures, and valuation's, take `.grid.l-stats-wide`;
  - reorder's list takes `.reorder-main`; promotions' columns keep their starts
    (`u-basis-col-xl`, `u-basis-col-lg`);
  - conditional margins and the missing-sales colour pick a class where they picked a value.
  - the dashboard's waste and may-expire figures are amber only when not zero, as before. A
    first version left their `{% if %}` empty and the colour unconditional: found in the
    review's comparison on 2026-12-13, and `test_no_condition_is_left_empty` now holds
    every template to it.
- The support banner's Leave form stays hand-written: as a macro call it would gain whitespace
  inside an inline form.
- Two more FE-5 cases are now written in their pages as their calls: the supplier's notes field and
  its delivery days. The delivery-days case writes `class="small u-mr-2"` where it wrote
  `style="margin-right:8px;"`.
- Every wave defines the utilities it uses. The class test now reads every quoted string,
  so it also sees a class passed to a macro (`post_form(..., "u-inline")`). Before that, it
  missed `u-inline` and `u-my-2` in wave C and `u-my-0` and `u-my-4` in wave D: team's and an
  item's inline forms stacked, a visible difference that wave C's and D's entries first listed
  as spacing. Each is now defined in its own wave, and the captures below are of the corrected
  commits.

**Visible differences, for review under D-5** (before and after images in the pull request)
- Every page with a session notice: its button or link sits 8 px after the text (was 6). That
  includes the two-step reminder on each owner page and the founder's notices. The business
  switcher's margins are 8 px (were 6).
- The dashboard: a needs-attention item has 12 px of padding (was 10); 4 px taller.
- The dashboard's stock table, for every role: the count field is 96 px wide, the shared
  small-control width (was 88), and Save sits 8 px after it (was 6), so the Record count
  column is 10 px wider and the other columns give way. Found in the review's comparison
  on 2026-12-13; the first list left it out.
- Promotions: 8 to 10 px taller. Exceptions, reorder and health shift by 1 or 2 px.

**Verified**
- Parity against wave E's commit, captured again for the review on 2026-12-13 (18:53 and 19:02
  UTC, after the fix above): 381 files, 256 differences, as on 2026-12-12:
  - 32 pages differ only in stylesheet versions;
  - 92 captures have markup changes, since the partials are on every application page;
  - 132 screenshots changed: 110 by the notice button's 2 px alone, and 22 as listed above.
- Waves C and D captured again after the fix (B to C, C to D, 15:31-15:38 UTC). Wave C no
  longer changes team at all. Wave D makes an item's page 8 px taller (was 33). Both entries
  are corrected.
- Tests:
  - 505 passed and 1 skipped, across 28 suites: wave F's (dashboard, sales status, health and
    its flow, exceptions, reorder, suppliers, reports, promotions and its flow, sales coverage);
    those the partials touch (web, accounts, founder, memberships, sessions, lifecycle,
    deletion, two-step, billing); isolation, permissions, accessibility, security headers,
    onboarding, standalone and alerts;
  - style rules, components and layout contracts again after the fix.
  - again at the corrected commit, 2026-12-13: those suites with style rules, components and
    layout contracts, 592 passed and 1 skipped; ruff, ruff format, mypy and the docs
    checker clean; axe in Chromium on every page passed.
  - the full suite at the corrected commit, 2026-12-13 22:55 to 2026-12-14 04:55 UTC: 1730
    passed, 37 skipped, 5 failed, all in `tests/test_sales_coverage.py`. Its `TODAY` is
    fixed when the file is collected, so a run that starts before midnight UTC and reaches
    it after midnight compares two dates. Reproduced on `main` (`2f20e71`) by putting that
    date one day behind: the same 5 fail. Wave F changes neither the file nor the code it
    tests; run again at once, it passes (11).

**Decisions for the owner**
- Approve wave F's differences under D-5, including the 2 px shift of every session notice's
  button.
- Visual review approved by the owner, 2026-12-13: the 17 distinct before/after views,
  desktop and phone, in the review page (`var/parity/review/wave-f.html`), with no
  corrections requested; the session notices, the business switcher, the dashboard's
  attention card and wider count field, promotions, exceptions, reorder and health all
  accepted. Technical and accessibility sign-off follow separately.

---

## 2026-12-12 — FE-6 wave E: the floor and stock operations without inline styles (Track F)

**Implemented**
- 18 pages, 136 `style=""` out: the floor, counts and a count, the opening count, expiring and a
  batch, waste and its log, production, receiving and an invoice's review, deliveries and a
  delivery, the scanner, usage, daily sales, and the sales import and its review.
- Every declaration is mapped as in waves C and D, plus these:
  - hand-set sizes take `u-text-md`, `-lg`, `-xl` and `-figure` (16, 17, 18 px and 1.25 em);
  - a count's row of figures takes `.grid.l-stats` (cards at least 150 px), and wave F's
    takes `.l-stats-wide` (170 px);
  - an invoice's review lays out its pages and its lines with `.invoice-photos`,
    `.invoice-page` and `.invoice-lines`, in `surfaces/app.css`;
  - the coverage figure on expiring picks `u-text-accent` or `u-text-warn` where it picked a
    colour.
- The scanner's script writes classes where it wrote `style=""`, nothing else. A new test fails
  on a macro call inside a `<script>`: the conversion first wrote five of the script's buttons
  and links as macro calls, and they are back as written.
- Notices keep the role they had, which here is none. The conversion script had given 38 notices
  in waves A, C and D a `role` of `alert` or `status`. That is taken out in each wave's own
  commit, before review, so no page's semantics change.
- Notices, plain forms, buttons and page headers move onto the macros. Five FE-5 cases are now
  written in their pages as their calls. The empty-counts case in `tests/test_components.py`
  now writes `class="u-m-0"` where it wrote `style="margin:0;"`, in its markup and in its call.

**Visible differences, for review under D-5** (before and after images in the pull request)
- A count, expiring, the floor, the scanner and daily sales: vertical gaps are on the scale (6, 10,
  14, 18 and 22 px become 8, 12, 16, 20 and 24), so a count is 8 px taller, expiring 6, the
  others 2; the floor's list is indented 20 px (was 18).
- Daily sales: a size's quantity field is 96 px wide (was 6 em, 84 px at the table's text size),
  so the Sold column is 27 px wider and the Product column narrower.
- An invoice's review:
  - the extra-page card has 12 px of padding (was 10), with 12 px gaps (were 10), so its photo
    is 4 px narrower;
  - the supplier note sits 8 px under the fields (was 6);
  - the invoice page has a 6 px radius (was 8), `--radius-sm`, as wave C's QR frame;
  - a line's item list is at least 180 px wide (was 170), its total 96 px (was 90) and its new
    item's case 64 px (was 70), 8 px from its unit (was 6): the table, which scrolls sideways
    as before, is 10 px wider, 16 for someone who sees costs;
  - the page is 6 px taller, 16 on a phone.
- Not in the captured states, rendered separately from both commits:
  - the item name on a prepared batch's label and on production's label is 1.25 em, 20 px
    (were 1.2 em, 19.2 px, and 1.3 em, 20.8 px), and production's "Made" line sits 8 px under
    the label (was 6): each label is 1 px taller;
  - the scanner's results, drawn by its script: gaps of 14, 10 and 6 px become 16, 12 and 8, so
    a found code, a misread one, receiving and a count are 2 px taller, a received delivery 4;
    an unknown code's screen is unchanged.
- Unchanged at both widths: production's times field (6 em is 96 px at its text size), counts,
  a delivery, the opening count, receiving, the sales import's review and the waste log.

**Verified**
- Parity against wave D as approved (`4792720`) and wave E (`602eed7`), both captured
  2026-12-13 16:03-16:05 UTC: 381 files and 146 differences:
  - 99 pages differ only in stylesheet versions;
  - 25 captures of wave E pages have markup changes, fourteen of them identical on screen
    (counts, a batch, production, a delivery, the opening count and receiving, each for an
    Owner and an Employee, and the sales import's review and the waste log);
  - 22 screenshots changed, all of the eleven others, as listed above.
- Computed styles of every element of those 25 pages, before and after, at both widths: nothing
  changed beyond the list above.
- Rendered separately from both commits: production's proposal and its label after a run, a
  prepared batch's page, and the scanner's six result screens (an unknown, a misread and a found
  code, receiving, a received delivery and a count) with its own answers from the test suite.
- 664 tests across 37 suites passed, run before the scanner's script was put back:
  - wave E's: floor, count screens and sessions, expiry, its actions and photos, batches, waste,
    production, receiving (four suites), scanning, barcodes, usage, daily sales, sales import,
    photo draft, invoice AI and standalone;
  - those the notice fix touched: accounts, founder, two-step, settings, team, catalog and
    products;
  - components, style rules, layout contracts, accessibility, sessions, security headers,
    isolation and permissions.
- After the script was put back, style rules, scanning and barcodes passed again (60 tests).
- At `602eed7`, with the script as written: wave E's 30 suites (its pages', components, style
  rules, layout contracts, accessibility, sessions, security headers, isolation and permissions)
  pass (599 tests); ruff, mypy, the docs checker and axe in Chromium on every page pass.

**Still to do: the owner's manual checks (FE-6 wave E acceptance)**
- Scan a barcode with a phone camera on `/app/scan`, then link a code, receive and count from
  the result.
- Reload an invoice's review while it is being read, and after, and check it keeps its lines.
- Rehearsed in Chromium against the demo on 2026-12-13, at wave D (`4792720`) and wave E
  (`602eed7`) with the same results, the invoice read by a stub that takes 20 seconds (no AI
  call) and the camera fed a UPC-A barcode through Chromium's fake capture:
  - an invoice photo uploaded opens its review saying it is being read; reloaded by hand it
    still says so, with no error; the page reloads itself until the lines appear (two rows),
    and reloaded after, it shows the same lines;
  - on a phone-sized page the camera starts, the barcode is read (not recognised), linked to
    an item, received (2) and, read again through the camera, found and counted (5);
  - no failed requests and no CSP violations; the one console warning, "Trying to play video
    that is already playing.", is the same at wave D: the page starts the video itself, then
    hands the stream to the bundled ZXing reader, whose own start finds it playing and says so.
    It comes only where the browser has no barcode reader of its own (ZXing is the fallback),
    and the scanner has been written that way since 2026-09-15; FE-6 does not change it.
  That covers the pages' own code, not a phone's camera, its permission prompt or a real
  invoice read: those stay the owner's checks above.
- A real invoice read, 2026-12-13, with the owner's approval: the demo built fresh from wave E,
  the API key passed from the main checkout's `.env` to that one process (never printed, copied
  or written), the generated invoice image the only thing sent. The reader (`claude-opus-5`)
  took about 6.5 seconds (its job ran 16:48:11.9-16:48:18.4 UTC); the review reloaded by hand at
  16:48:13.6 and 16:48:16.3, during the read, still said it was being read, with no error. After
  it the page showed the supplier, the invoice number and both lines as printed (12 Whole milk,
  $4.50, $54.00; 6 Oat milk barista, $6.25, $37.50; $91.50), and reloads right after and 10
  seconds later showed the same state, every field equal. No failed requests, CSP violations,
  console messages or server errors. The read used 2,791 input and 360 output tokens, about
  $0.023 at $5 and $25 a million. The real-read check passes; the phone scan stays the owner's.
- The owner's phone scan, 2026-12-13: an iPhone (Safari 27.2) on the wave E demo (`d03cf04`,
  no AI key), reached over https through a temporary localhost.run tunnel the owner approved, and
  later through a scratch relay in front of the demo that compressed its responses and reported
  the page's events (the app unchanged). The camera prompt and the back camera worked and the
  codes read were accurate (the owner: "The scan works well and is accurate"); a code was linked
  to All-purpose flour and 2 lb received, posted once as one receipt (`receipt:scan:...`). Three
  findings, all in the scanner's script as written since 2026-09-15, which FE-6 does not change:
  - after a read the camera keeps reading: while the barcode stays in view the same code is looked
    up again every 1.5 seconds, and each lookup redraws the result, discarding a half-filled
    receive or count (quantity, best-before date) before Confirm; the owner had to point the phone
    away, and the count was not finished on the phone. Of the three codes linked to the flour, the
    EAN 9040662302457 beside the UPC 036602302457 is probably a misread taken by such a re-read;
  - Start camera shows before its script is ready: the 336 KB barcode library, served without
    compression, loads ahead of the page's own script, so on a slow connection the button does
    nothing until it arrives (93 seconds through the free tunnel; seconds once compressed);
  - with no AI key, Scan the date answers that nothing is legible, though nothing was read; a real
    date read was not tried.
  The phone check passes for the camera, its permission, the reading, the link and the receipt;
  the three findings are proposed as their own fix after FE-7, for the owner to decide.

**Decisions for the owner**
- Wave E's visible differences under D-5 (C-81): approved by the owner on 2026-12-13 ("Visual
  review approved") at `2283170`, after review of each before and after image and the separately
  rendered labels and scanner screens; no correction asked. That approval covers the
  screenshots; the test, accessibility and manual-check sign-off is separate.
- The owner's review of the rehearsal, 2026-12-13: visual review approved; the invoice-reload and
  scanner rehearsals in Chromium, and the request and CSP checks, passed; the console warning
  stays documented above. The two manual checks are still required, on a physical phone and with
  a real invoice read in progress, before wave E's manual-check gate closes and wave F begins.
- The owner's phone check, 2026-12-13: the scan works and is accurate; the re-reads that reset a
  receive or count before Confirm, and Scan the date, raised as problems. Whether the scanner
  fixes wait for their own change after FE-7 or hold wave E's manual-check gate is the owner's
  call.

---

## 2026-12-12 — FE-6 wave D: catalog, products and recipes without inline styles (Track F)

**Implemented**
- 16 pages, 114 `style=""` out: the catalog and its filter, an item's form and page, categories,
  the import and quick-add screens, an item's recipes, products, a product and its form, a
  recipe, its edit and apply screens, the stock adjustment and the stock history.
- Every declaration is mapped as in wave C, plus these:
  - short inputs (quantities, prices, codes) take `u-w-ctl-*` on `--control-*` (64 to 140 px);
  - a row's grown field takes `l-grow` or `l-grow-2`.
- The catalog's search field and a recipe's ingredient keep their narrower start,
  `u-basis-col-md` (180 px). Without it, the catalog filter's Show button wrapped onto a second
  line; the first capture showed this, and it was fixed before this entry.
- Its three fieldsets (an item's locations, a product's sizes, a recipe's ingredients) take
  `u-mx-0` with their margins, as wave C's do, so they keep no side margin.
- Notices, plain forms, buttons and page headers with their back links move onto the macros. Four
  FE-5 cases are now written in their pages as their own calls: the item's notes field, the
  catalog's checkbox, the status pill and the product's header.

**Visible differences, for review under D-5** (before and after images in the pull request)
- These forms are 440 px wide (was 520): new category, and "Also stock it at" on an item's page
  (shown when the item is not stocked everywhere).
- These inputs are 120 px wide (was 110): an item's cost at a location, a product size's price
  (its name field beside it is 10 px narrower) and a recipe's servings.
- An item's page, a product's form and a recipe's edit screen: gaps of 6 or 10 px become 8 or
  12 px, so they are 8, 2 and 2 px taller.
- Headings set 28 px below what precedes them take 32 (products' Modifiers, a product's Details,
  a recipe's Cost and Versions), and a recipe's two cost lines sit 12 px apart (were 10):
  products and a product are 4 px taller, a recipe 12 (4 for an Employee, who sees no costs).
- Categories: each rename and merge form's controls are 8 px apart (was 6).
- The catalog filter row is unchanged at both widths: its search field starts from 180 px
  (`u-basis-col-md`, was 200), which moves nothing.

**Verified**
- Parity against wave C as approved (captured 2026-12-13 00:05-00:07 UTC) and wave D (`1f4eccd`,
  00:41-00:43 UTC): 381 files and 142 differences:
  - 105 pages differ only in stylesheet versions;
  - 19 captures of wave D pages have markup changes, ten of them identical on screen (the
    catalog filtered by category for an Owner and an Employee, an item for an Employee, an
    adjustment, the history for both, a new item, the two import screens and quick add);
  - 18 screenshots changed, all of wave D pages, as listed above.
- The computed styles of every element of those 19 pages, before and after, show only the
  changes above and the captures' times. An item's page with "Also stock it at", which the
  capture does not reach, was rendered from both commits.
- 541 tests across 34 suites passed for waves C and D together: settings, business settings,
  two-step, team, locations, billing, subscription, history, exports, connections, mappings,
  deletion, lifecycle, sales modes, alerts, catalog, item import, products, recipe screens,
  recipes, adjustments, inventory, units and packages, web, isolation, permissions, sessions,
  accessibility, security headers, recipe backdating, costs, item split, onboarding and
  entitlements. 13 two-step tests first failed: they found the setup key by its inline style,
  and wave C now finds it by its class (see that entry). Style, component and layout tests also
  pass.
- At wave D with its fieldsets fixed (`1f4eccd`): the adjustment, catalog, cost, inventory, item
  import, product, recipe, recipe screen, recipe backdating, unit and package suites, with the
  style, component, layout-contract, session and isolation tests, pass (345 tests).
- At `4792720`, wave D as approved: ruff, mypy, the docs checker and axe in Chromium on every
  page pass.

**Decisions for the owner**
- Wave D's visible differences under D-5 (C-81): approved by the owner on 2026-12-13 ("Wave D
  visual review approved") at `48bd664`, after review of each before and after image and the
  separately rendered "Also stock it at" form; no correction asked. That approval covers the
  screenshots; the owner signs off the test and accessibility gates separately.

---

## 2026-12-12 — FE-6 wave C: settings and administration without inline styles (Track F)

**Implemented**
- 18 pages, 98 `style=""` out: settings, business and alert settings, two-step, deletion,
  locations and the location form, sales source, team, connection, sync history, mappings and
  their reprocessing, exports, history, subscription, `/billing/success` and the 402 page.
- Each declaration becomes a class on the token scales:
  - margins and padding use `u-` steps of `--space-*` (ties round up);
  - widths use `l-measure-*` (the nearest one);
  - a row's wider field uses `l-grow-2`.
- The four shapes no utility fits become named classes with their values:
  - `.check-row`, in `components.css`, for the email settings' checkbox rows;
  - `.recovery-codes`, `.qr-frame` and `.setup-key`, in `surfaces/app.css`, for the two-step page.
    The QR code's white is `--color-surface-qr`, and the codes use `--font-code`.
- A fieldset whose style set its margin (`margin: 12px 0`) takes `u-mx-0` beside its `u-my-` or
  `u-mt-`/`u-mb-` classes: `margin-block` alone gave back the browser's 2 px side margins, which
  the review's computed styles showed (a location's days, a sales source's choices, the team's
  locations).
- A location's weekday checkboxes keep their 20 px a day: 8 px to the day's name and 12 px to the
  next (were 6 and 14). Rounding both up would make 24 and push Thursday onto a phone's second
  row.
- The 402 page's message keeps the 514 px it had (`.refusal-message` in `surfaces/app.css`),
  centred in the 620 px card, so it breaks where it did, as the owner asked at review.
- Plain markup moves onto the macros: notices, POST forms opening with the session token,
  buttons and link buttons with a plain label, and headings. The seven FE-5 cases taken from these
  pages are now written there as the case's own call. Fields stay hand-written.
- Tests:
  - `MAX_STYLE_ATTRIBUTES` goes from 449 to 351, and `MIGRATED` names the wave's pages;
  - a new test fails on any `l-` or `u-` class a template uses that no stylesheet defines. It
    would have caught `l-measure-sm`, which this wave first used undefined; the parity screenshot
    showed it;
  - `tests/test_mfa.py` finds the setup key by its class (`<code class="setup-key">`), not by
    its inline style. No words it reads change.

**Visible differences, for review under D-5** (before and after images in the pull request)
- `/app/locations/new` and a location's page: the form is 760 px wide (was 720); each weekday's
  checkbox is 8 px from its name (was 6) and 12 px from the next day (was 14), so the days take
  the width they did and break where they did on a phone.
- `/billing/success` and the 402 page: 620 px wide (was 560). The 402 page's message keeps its
  514 px, centred, so it breaks where it did.
- Settings, two-step and deletion, and the 402 page: gaps of 10 or 18 px become 12 or 20 px, so
  settings is 14 px taller for an Owner (6 for an Employee), two-step 6, the 402 card 4, and
  deletion's button sits 2 px lower.
- Settings and subscription: the plan's state ("trialing") and "What it includes" sit 8 px after
  the words before them (was 6); the subscription's list is indented 20 px (was 18).
- On the two-step page, the QR code's frame has 8 px of padding (was 6) and a 6 px radius (was 8).
- Nothing else moves: the sales source, team, connection, exports, history and business settings
  pages are pixel-identical.

**Verified**
- Parity against wave B as approved (captured 2026-12-12 22:53-22:55 UTC) and wave C as reviewed
  (`b549175`, 23:24-23:26 UTC): 381 files and 144 differences:
  - 112 pages differ only in stylesheet versions;
  - 15 captures of wave C pages have markup changes, six of them identical on screen;
  - 17 screenshots changed, all of wave C pages, as listed above.
- The computed styles of every element of the changed pages, before and after, show only the
  changes above. The 402 page, which the capture does not reach, was rendered from both commits.
- The 402 message held at 514 px (`bc68593`): on a desktop it breaks as on wave B ("…cannot be
  changed." / "Everything is still here to read."), centred in the card; the phone render is
  identical to the one reviewed. axe finds nothing on the 402 page at either width. Every page
  captured after midnight at the reviewed wave C (`b549175`, 00:02-00:04 UTC on 2026-12-13) and
  at `bc68593` (00:05-00:07 UTC): 125 differences, 124 of them stylesheet versions, and the
  receiving review's phone screenshot, whose table only the first of the two painted (`main` and
  the FE-1 baseline capture it unpainted too).
- At FE-7 with the 402 fix, the style, component, layout-contract, entitlement, lifecycle,
  security-header and session tests pass (173), and axe on every page in Chromium passes.
- At wave C and again at wave D, `test_style_rules.py`, `test_components.py`,
  `test_layout_contracts.py`, `test_sessions.py`, `test_security_headers.py`, `test_mfa.py`,
  `test_team.py` and `test_locations.py` pass (175 tests).
- All templates compile. These pass: `tests/test_style_rules.py`, `test_components.py`,
  `test_layout_contracts.py`, `test_sessions.py` (CSRF on every form) and
  `test_security_headers.py`.

**Decisions for the owner**
- Wave C's visible differences under D-5 (C-81): approved by the owner on 2026-12-13 ("Wave C
  approved") at `d31fbeb`, after review of each before and after image, with the fieldsets' side
  margins and the weekdays' row break kept as they were, and the 402 message held at its 514 px
  at the owner's request.

---

## 2026-12-12 — FE-6 wave B: the marketing pages without inline styles (Track F)

**Implemented**
- `marketing/` (6 pages), 20 `style=""` out:
  - pricing, privacy, terms, support and sub-processors take their heading and lede from
    `structure.page_header`;
  - pricing also uses `structure.card`, `actions.post_form`, `actions.button` and
    `actions.link_button`;
  - spacing moves to `u-` utilities (`u-mt-2` and `u-scroll-x` new) and colour to `.muted`.
- `.grid.cols-2` is defined (R-06: the pricing page used it, and nothing defined it), so the two
  plans stand side by side on a wide screen and stack on a phone, as the plan intended.
- Each plan card is a column with its action at the bottom (`.l-card-column` and `.l-foot` in
  `layout.css`), so the two plans' buttons are level side by side, as the owner asked at review.
  The rest of the card sits in one block above the action, so its margins collapse as before.
- The landing page's nine inline styles become `mk-end` and `mk-at-sync`, `-draw`, `-alert` and
  `-anchor` in `surfaces/marketing.css`, with the same values. The landing page keeps its own
  header, footer and stylesheet: the redesign replaces the page (step 6, C-90 B-3). Moving it onto
  the marketing layout's header now would change its words ("Sign in", the section anchors) and
  its look, only to be replaced. The other five pages keep the application's stylesheets for the
  same reason.
- Tests: `MAX_STYLE_ATTRIBUTES` goes from 469 to 449, and `MIGRATED` adds `marketing`.

**Visible differences, for review under D-5** (before and after images in the pull request)
- `/pricing` at 1280 px: the plans sit in two columns (R-06's fix, planned), so the page is about
  250 px shorter. Their buttons are level: Standalone's, under the shorter list, sits at the
  bottom of its card, beside Complete's.
- `/pricing`:
  - the line under each plan's button is 8 px below it (was 6);
  - the lists are indented 20 px (was 18).
- The landing, privacy, terms, support and sub-processors pages are pixel-identical at both widths.

**Verified**
- Parity against wave A's commit, both captured 2026-12-12 14:07-14:11 UTC: 381 files and 133
  differences:
  - 109 pages differ only in stylesheet versions;
  - 18 captures of the six marketing pages have the markup changes above;
  - 6 screenshots changed, all of `/pricing`.
- The buttons levelled (wave B before it, captured 21:33 UTC, against `e5e99c3`, 22:53-22:55
  UTC): 127 differences, 121 of them stylesheet versions, the three `/pricing` captures' markup,
  and three desktop screenshots in which only Standalone's action moved, 20 px down. Measured:
  both buttons' tops at 370 px signed out and 444 px as an Owner (were 350 and 424 on
  Standalone's side); the cards' and the page's heights are unchanged, and the phone screenshots
  are identical. Against wave A it is still 133 differences, as above.
- axe on every visitor and founder capture at both widths: the one finding already on `main`
  (`/subprocessors` at 375 px, FE-4's entry) and nothing new.
- `tests/test_style_rules.py`, `test_components.py`, `test_layout_contracts.py`,
  `test_legal_pages.py` (copy unmodified), `test_security_headers.py`, `test_sessions.py`,
  `test_brand.py` and `test_asset_url.py` pass (147 tests). With the buttons levelled,
  `test_style_rules.py`, `test_layout_contracts.py`, `test_components.py` and every test that
  names `/pricing` (billing, brand, entitlements, legal pages, lifecycle, permissions, plans,
  security headers, web) pass (252 tests), and axe on every page in Chromium passes.

**Decisions for the owner**
- Wave B's visible differences under D-5 (C-81): approved by the owner on 2026-12-12 ("Wave B
  approved"), after review of each before and after image and with the plan buttons levelled at
  the owner's request. The landing page's own header and footer are kept until redesign step 6
  (above), not moved in wave B as the plan's table says.

---

## 2026-12-12 — FE-6 wave A: the sign-in and founder pages on the components (Track F)

**Implemented**
- `auth/` (8 pages) and `founder/` (4 pages) are built from the FE-5 macros:
  - `structure.page_header` writes the headings, ledes and back links, and `structure.card` the cards;
  - `actions.post_form` writes the POST forms (method, action, class, then the session token);
  - `forms.field` writes the fields, and `actions.button` and `link_button` the buttons;
  - `feedback.notice` writes the messages, and `feedback.status_pill` the scheduler's and "Needs you" states.
- Unchanged: words, permission checks, form fields and actions, and scripts. The checkout page's
  form keeps its id for its nonce'd script, and sign-up's terms checkbox stays hand-written
  (`forms.checkbox` takes no `required`).
- The 38 `style=""` attributes are gone:
  - widths use `l-measure-xs` (440), `-md` (680) and `-lg` (760), plus a new `-xl` (860,
    `--measure-xl`) for the health table, whose seven columns wrap at 760;
  - `l-center` centres the sign-in column;
  - margins and padding use nine `u-` utilities on the space scale (plan §6.5).
- Tests:
  - `MAX_STYLE_ATTRIBUTES` goes from 507 to 469;
  - a new test keeps the migrated folders (`MIGRATED`, which each wave extends) at zero `style=""`;
  - in `tests/test_components.py`, a case taken from a migrated page is now found there as the
    case's own macro call, which the render test proves equal to the markup. The hand-written
    markup is gone from `auth/login.html` and `auth/accept_invitation.html`.
  - Each new check caught a planted fault: a `style=""` put back on a founder page and on a
    sign-in page, and a changed macro call on each of the two pages.

**Visible differences, for review under D-5** (before and after images in the pull request)
- The sign-in column is 440 px everywhere:
  - log in and sign-up were 420 px;
  - the invitation was 460 px, in each of its cases;
  - forgot password, reset, two-step and verify email were already 440 px and do not move.
- "Your workspace is ready":
  - the card is 440 px (was 460) with 64 px above and below it (was 60);
  - the "Skip for now" line is 13 px under the button (was 14).
- Sign-up: the "At least 10 characters." hint keeps its 6 px under the field, as the owner asked
  at review. Its password field is written out with `.field-hint` (6 px), because
  `forms.field(help=...)` writes the invitation page's hint, which has no gap.
- The founder's forms (the search, entering as support, the two-step code) take the standard field
  spacing: 16 px under each field, and the button no longer has its own 8 or 10 px. The support
  card is 26 px taller and the search card 8 px.
- The founder's two-step card is 440 px wide (was 480).
- On the business page:
  - the plan line has 8 px under it (was 6);
  - the problems list is indented 20 px (was 18).
- The health page does not change.
- Two texts break at different words in the wider or narrower column, on the same number of
  lines: sign-up's consent on a desktop and the founder's two-step intro.
- Messages keep their markup: no `role` is added, so screen readers hear what they heard. The
  founder's labels drop `small`, which sets the size they already have.

**Verified**
- Parity against `main` (`c73bd5f`, captured 2026-12-12 13:47 UTC) and wave A with the hint
  restored (20:39-20:42 UTC): 381 files and 144 differences:
  - 104 pages differ only in the versions of the three changed stylesheets;
  - 23 captures of wave A pages have the markup changes above;
  - 17 screenshots changed, all of wave A pages (log in, the invitation, sign-up on a desktop,
    the founder's console, search, business page and two-step check). Sign-up on a phone is
    identical to `main`, and on both sizes the hint's text starts 11 px under the field's edge,
    as on `main`. None of the other screenshots changed.
- 30 states of the 12 pages rendered on both commits and screenshotted at 1280 and 375 px, among
  them errors, expired links, each invitation case, searches and the scheduler down:
  - they differ only as listed above, and the health page is identical;
  - `main` shot against itself shows the same rendering noise of 30 pixels or fewer on rounded
    card corners, which accounts for the remaining small differences.
- axe (WCAG 2.1 AA) on the 30 states at both widths, on both commits: 0 violations. The CI axe
  check passes.
- Every POST form keeps its session token: the same count of forms and tokens in each of the 30
  states on both commits.
- These suites pass: `tests/test_style_rules.py`, `test_layout_contracts.py`,
  `test_components.py`, `test_sessions.py`, `test_security_headers.py`, `test_accessibility.py`,
  `test_brand.py`, `test_asset_url.py`, and the sign-in, two-step, founder, billing, team,
  throttling, lifecycle, isolation and permissions suites (copy-reading tests unmodified).
- Ruff, ruff format, mypy (210 files) and `scripts/check_docs.py` are clean.

**Files changed**
- `app/web/templates/auth/` (8), `app/web/templates/founder/` (4).
- `app/web/static/css/layout.css`, `utilities.css`, `tokens/semantic.css` (`--measure-xl`).
- `tests/test_style_rules.py`, `tests/test_components.py`.
- `docs/roadmap/FRONTEND_ARCHITECTURE_PLAN.md` (§6.3, §6.5),
  `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md` (FE-6 In progress),
  `docs/adr/0106-frontend-layouts-components-and-tokens.md`, this log.

**Open issues**
- None new. The `/subprocessors` axe finding (FE-4's entry) is unchanged; it is wave B's page.

**Decisions for the owner**
- Wave A's visible differences under D-5 (C-81): approved by the owner on 2026-12-12 ("Wave A
  approved"), after review of each before and after image and with the sign-up hint's 6 px
  restored at the owner's request.
- `--measure-xl` (860 px) joins the measure scale so that the health table keeps its width;
  narrowing it to `-lg` (760) would wrap its column headings.

**Next task**
- FE-6 wave B: `marketing/*`.

---

## 2026-12-12 — The load driver's sign-in test no longer depends on the wall clock (T4.14)

**Implemented**
- `tests/test_load.py::test_a_busy_server_refusing_some_sign_ins_is_reported_not_thrown_away`
  failed whenever the two good sign-ins (password hashing) and a first screen took longer than
  the 0.4 s run: nobody recorded a scored sample (`assert recorder.samples` found `[]`). It
  failed every time on this Windows machine (the UI audit's R-22), in `main`'s CI run #179
  (PostgreSQL) and in PR #78's first SQLite run.
- The test now gives the driver `ThreadClock`, a test-only stand-in for `load/run.py`'s `time`:
  each thread's time moves only by its own sleeps, so the ramp, the think times and the
  after-the-ramp scoring run exactly as they do in a real run, and which screens each person
  opens is fixed by the seeds, however slow the machine. A screen's own timing stays real.
  Same inputs (0.3 s, ramp 0.1 s, think 0.05 s) and the same assertions: one refused sign-in
  reported ("1 of 3 sign-ins failed"), the others' screens recorded, and a run where every
  sign-in fails raises `SignInFailed`.
- `load/run.py` is unchanged: `drive()` and `python -m load.run` behave as ADR-0097 describes.

**Verified**
- Before: the test failed locally on `c73bd5f`. After: it passed 20 times in a row locally;
  `tests/test_load.py` 11 passed; ruff (check, format) and mypy clean.

**Files changed**
- `tests/test_load.py`, this log.

**Open issues**
- None.

**Decisions for the owner**
- None.

**Next task**
- FE-6: page migration in waves A-F.

---

## 2026-12-12 — FE-4 Completed: layouts, partials and navigation (Track F)

**Implemented**
- `app/web/templates/layouts/`: `_document.html` (head, stylesheets, skip link,
  `<main id="content">`, the `data-confirm` script, `<body data-surface>`) and the four layouts
  `marketing`, `auth`, `app` and `founder`, each with its contract in a header comment
  (plan §4.3). Every page's `extends` line names its area's layout (79 pages); the landing page,
  standalone until now, extends the marketing layout and overrides its head, header, footer and
  stylesheets with its own until FE-6 wave B.
- `app/web/templates/partials/`: the chrome that was in `base.html`, split by surface: `shared/`
  (brand mark, footer, session notices, Log out, confirm script), `marketing/` (header and nav:
  Pricing, Log in, Start free), `app/` (header, nav, business switcher, business notices) and
  `founder/` (header and nav: Console, Health). The application's navigation is one list of
  (href, label, permission) in `partials/app/nav.html`, with the order, labels and checks it had.
- Approved visible differences only: the "Not on your plan" page has the application's header
  and Log out (N-1, C-81 D-2); the founder's four pages have the founder header (Console,
  Health, Log out) instead of the application's (the business page, N-2, D-2) or the public one
  (the other three, N-12, C-93), and the business page shows none of that business's notices;
  the landing page has a skip link, off-screen until focused (N-3, D-3).
- Cascade layers (plan §6.1): `@layer reset, tokens, base, layout, components, surface, page,
  utilities;` stated in `tokens/brand.css`, the first sheet every page links; every sheet's
  rules sit in their layer (`base.css` in `reset` and `base`). FE-3's three findings are resolved
  so that nothing moves: the header's Switch, Log out and Start free buttons no longer carry
  `small` (`header.site .btn` sizes them, as before), and `.brand:hover` and
  `.floor-task:hover` give the accent colour that `a:hover` gave them.
- Found while building, kept for parity (plan §4.6): `/pricing` calls `require_org()`, so the
  two-step prompt and the support notice can show there; they stay in the shared session notices
  rather than the application's alone. The auth and founder layouts link the application's
  sheets, which hold the header and footer rules; `surfaces/auth.css` and `founder.css` wait for
  a rule of their own. `base.html` is extended by nothing: until FE-7 (D-9) it builds its old
  chrome from the partials and marks its body `data-surface="legacy"`.
- Tests: `tests/test_layout_contracts.py` switches from record to enforce (plan §8.3): each
  template extends its area's layout, nothing extends `base.html`, layouts reach only their own
  partials and the shared ones, pages include no chrome, every page an Owner or a visitor opens
  names the surface and header of its URL's area, the 402 page has the application's header, the
  four founder pages the founder's, and an Owner and an Employee see the navigation they saw
  before. `tests/test_style_rules.py`: the token files may hold only their `@layer tokens`
  block, and a new test refuses a rule outside its layer or the order stated anywhere but
  `brand.css`. Each new test was checked by planting its fault (eight template faults, two
  stylesheet faults): every one fails.

**Verified**
- Parity against `main` (`ba78de5`), both captured 2026-12-12 06:28-06:33 UTC, 127 pages for
  an Owner, an Employee, a visitor and a founder, at 375 and 1280 px: 381 files, 137
  differences. Screenshots: 10, all on the five founder captures (the console, its search, health,
  the business page and the two-step check; C-93, D-2); 0 of the other 244 changed. HTML: 119
  pages differ only in the stylesheets' versions, the `data-surface` attribute and the header
  buttons' `small`; the landing page (as visitor, Employee and Owner) adds its skip link, its
  `<main id="content">` and the confirm script; the five founder captures show the founder
  header.
- The "Not on your plan" page (not in the harness, a POST's answer) rendered on both commits and
  screenshotted: the application's header and Log out replace the public one; its notices
  unchanged.
- Computed styles of every rendered element and its `::before`/`::after`, plain, hover, focus
  and active, at both widths, elements aligned between the two captures (100,992
  element-states): identical apart from the founder header (C-93, D-2), the two-step QR code (a
  new secret in each capture), and one case FE-3's analysis foresaw: the skip link's colour while
  hovered but not focused (`a:hover` no longer beats `.skip`). That link is off-screen
  (top: -48px) unless focused, and focused it keeps its colours, so no one can see it. The brand
  name and the floor tiles hover exactly as before. Aligned by tag alone (101,976 element-states), the header's Start
  free and Log out buttons, which no longer carry `small`, compute exactly as before; the business
  switcher's button (not in the captures) takes the same rules.
- axe (WCAG 2.1 AA) on every visitor and founder page of both captures at both widths, which the
  CI axe test does not visit: the same single finding on both, on `main` already:
  `/subprocessors` at 375 px, `scrollable-region-focusable` on its table's card. The founder
  header and the landing page's skip link add none.
- `tests/test_layout_contracts.py`, `tests/test_style_rules.py`, `tests/test_sessions.py`
  (CSRF on every form), `tests/test_security_headers.py` (nonces, no inline handlers),
  `tests/test_accessibility.py` (the HTML audit of Owner, Employee and founder pages),
  `tests/test_brand.py`, `tests/test_components.py`, `tests/test_asset_url.py`: pass. The CI
  axe check (`-m browser`) passes. Ruff, ruff format, mypy (210 files) and
  `scripts/check_docs.py` clean. The full suite runs in CI on SQLite and PostgreSQL 16.

**Files changed**
- `app/web/templates/layouts/` (5, new), `app/web/templates/partials/` (13, new),
  `app/web/templates/base.html`, the 80 page templates' `extends` line (and the landing page's
  blocks).
- `app/web/static/css/`: every sheet into its layer; `surfaces/app.css` (the two hover rules),
  `surfaces/marketing.css` (`.mk-skip`), `utilities.css`'s comment.
- `tests/test_layout_contracts.py`, `tests/test_style_rules.py`, `tests/test_components.py`
  (a comment).
- `CLAUDE.md`, `docs/roadmap/FRONTEND_ARCHITECTURE_PLAN.md` (§3.1, §4.6, §6.1, §11),
  `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md` (FE-4 Completed, FE-6 Ready),
  `docs/roadmap/MASTER_DEVELOPMENT_ROADMAP.md`, `docs/roadmap/TARGET_ARCHITECTURE.md` §7,
  `docs/adr/0106-frontend-layouts-components-and-tokens.md`, this log.

**Open issues**
- `/subprocessors` at 375 px: axe's `scrollable-region-focusable` (serious) on the table's card,
  already on `main`; the CI axe test visits only an Owner's and an Employee's pages, so it was
  not reported. Not changed here (out of FE-4's scope); a small accessibility fix for the owner
  to schedule.

**Decisions for the owner**
- None new.

**Next task**
- FE-6: page migration in waves A-F (FE-3, FE-4 and FE-5 completed).

---

## 2026-12-12 — C-93: the founder header on all four founder pages (docs only)

**Implemented**
- The owner decided PD-77 as recommended (A): in FE-4 the founder console, health and two-step
  check pages take the founder layout with its header (Console, Health, Log out) instead of the
  public one, as the business page does under C-81 D-2. Recorded as C-93; PD-77 closed. The
  task index (FE-4 Ready, its objective citing C-93), FRONTEND_ARCHITECTURE_PLAN §4.5 (N-12 among
  the approved visible differences) and §11, and ADR-0106's status say so.

**Verified**
- `python scripts/check_docs.py`: 0 problems.

**Files changed**
- `docs/product/PRODUCT_DECISIONS.md`, `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md`,
  `docs/roadmap/FRONTEND_ARCHITECTURE_PLAN.md`,
  `docs/adr/0106-frontend-layouts-components-and-tokens.md`, this log.

**Open issues**
- None.

**Decisions for the owner**
- C-93 decided. No decision remains open before FE-4.

**Next task**
- FE-4: layouts and navigation, with the cascade layers (plan §6.1, §7.3).

---

## 2026-12-11 — FE-3 Completed: one token system (Track F)

**Implemented**
- `app/web/static/css/tokens/brand.css`: every literal colour and font stack the sheets used,
  as primitives (warm neutrals, vermilion, the signal and dimension colours, the camera's, the
  translucent tints, five font stacks). Today's values are kept exact, near-duplicates
  included, so no pixel moves; the redesign can merge them.
- `tokens/semantic.css`: the roles of plan §6.2 (text, surfaces, lines, brand, status,
  dimensions, depth, shape, type), plus the scanner's camera and the landing page's invoice
  scene, each pointing at a primitive; the spacing (`--space-1`…`--space-10`) and measure
  scales defined, not applied yet. Today's names (`--ink`, `--bg`, `--card`, `--paper`,
  `--white`, …) are aliases of the roles until FE-6 moves each rule.
- Every literal colour and font family in `base.css`, `components.css`, `surfaces/app.css`
  and `pages/scan.css` became a token; `base.css` lost its `:root` block. `base.html` links
  the two token sheets first.
- The landing page: `landing.css` copied to `surfaces/marketing.css` on the shared tokens, its
  fonts loaded by `<link>` like the application's instead of an `@import`, and the five
  classes that collided with the application's (`.pill`, `.card`, `.small`, `.num`, `.wrap`)
  renamed `mk-` in the sheet and in `landing.html`. It links the token sheets and
  `marketing.css` only. `landing.css` is no longer linked and stays until FE-7 (D-9); its
  unused `--graphite` was not carried over.
- Both display stacks kept exact: headings use `--font-display` (`'Inter Tight', 'Inter',
  sans-serif`); the brand name, figures (`.stat`, the health score) and the landing page's
  display lines use `--font-display-plain` (`'Inter Tight', sans-serif`), as before. The first
  commit merged them into the first stack; at the owner's review (2026-12-12: "restore the
  original fallback stack … so FE-3 preserves the exact existing fallback behavior") the second
  commit restores it.
- Tests (`tests/test_style_rules.py`): no colour or font family outside `tokens/brand.css`;
  the token files define tokens only; every token a page's sheets use is defined in the sheets
  it links (a misspelt token fails silently in a browser); the marketing sheet shares no class
  with the shared sheets (`components.css` among them). Each fails when its fault is planted.
  `tests/test_asset_url.py` also follows the landing page's links; the component gallery
  links the token sheets.

**Verified**
- Parity against `main` (`eafbe84`), both captured on one date, 127 pages as four people see
  them at 375 and 1280 px: 0 of 254 screenshots changed. The 127 HTML differences are the two
  token links on each application page (with the new versions of the sheets that changed) and,
  on the landing page as three people see it, its new links and the five renamed classes.
- Computed styles, which also cover hover, focus and active (pixels show none of them):
  every rendered element and its `::before` and `::after`, on the same 127 pages at both
  widths in the plain, hover, focus and active states (102,008 element-states; pseudo-classes
  rewritten to classes of the same specificity, transitions stilled on both sides), read
  through `getComputedStyle` in Chromium: identical, apart from the two-step QR code, a new
  secret in each capture (rerun after the fallback was restored).
- Cascade layers (plan §6.1) checked before adopting them: put into their layers as the files
  stand, three rules change winner (the header's small buttons 14 → 13 px; the brand name and
  floor tiles lose their accent hover). The files therefore stay unlayered, in today's order,
  and join their layers in FE-4 with those three resolved (plan §6.1, §7.3).
- The full suite on SQLite: 1724 passed, 37 skipped, 1 failed: the load test's sign-in window
  (`test_a_busy_server_refusing_some_sign_ins_is_reported_not_thrown_away`), the same known
  failure as FE-2's, which fails on unmodified `main` on this machine and passes in CI. Ruff,
  ruff format, mypy and `scripts/check_docs.py` clean.

**Files changed**
- `app/web/static/css/tokens/` (new: `brand.css`, `semantic.css`),
  `app/web/static/css/surfaces/marketing.css` (new), `base.css`, `components.css`,
  `surfaces/app.css`, `pages/scan.css`; `app/web/templates/base.html`,
  `app/web/templates/marketing/landing.html`; `tests/test_style_rules.py`,
  `tests/test_asset_url.py`, `tests/test_components.py`; `CLAUDE.md`; the task index (FE-3
  Completed; FE-4 waits on PD-77 alone, FE-6 on FE-4), FRONTEND_ARCHITECTURE_PLAN §6.1, §7.3
  and §11, ADR-0106, TARGET_ARCHITECTURE §7, the master roadmap's Track F row, this log.

**Open issues**
- The cascade layers move to FE-4 (above).
- The parity harness still does not mask weekday names or "in N days" (FE-2's open issue).

**Decisions for the owner**
- None. The layer move is a technical sequencing recorded in the plan and ADR-0106; it changes
  no product scope.

**Next task**
- FE-4: layouts and navigation, once PD-77 (the founder header on the founder console pages) is
  decided.

---

## 2026-12-11 — C-92: FE-7 right after FE-6, before the redesign's step 1 (docs only)

**Implemented**
- The owner ordered the two pieces of work that both followed FE-6 (C-81's FE-7, C-89's
  redesign): FE-3 to FE-6 with each wave reviewed, then FE-7, then the redesign's step 1.
  Recorded as C-92, with FE-7 kept narrow (D-9, ratchets to zero, nothing else) and its final
  parity report and remaining exceptions recorded before step 1. C-89 cites it; the task index
  (FE-7), FRONTEND_ARCHITECTURE_PLAN §11, ADR-0106, the master roadmap's Track F row, the
  roadmap index and REDESIGN_BRIEF (§1.1, §6, §8) say "after FE-6 and FE-7".

**Verified**
- `python scripts/check_docs.py`: 0 problems.

**Files changed**
- `docs/product/PRODUCT_DECISIONS.md`, `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md`,
  `docs/roadmap/FRONTEND_ARCHITECTURE_PLAN.md`,
  `docs/adr/0106-frontend-layouts-components-and-tokens.md`,
  `docs/roadmap/MASTER_DEVELOPMENT_ROADMAP.md`, `docs/roadmap/README.md`,
  `docs/roadmap/REDESIGN_BRIEF.md`, this log.

**Open issues**
- None.

**Decisions for the owner**
- C-92 decided. Raised with it, not changed: a review suggested Claude Design be free to propose
  a new palette and fonts; C-90 B-1 keeps the current visual system, so that would need its own
  decision.

**Next task**
- FE-3: one token system, 0 changed pixels.

---

## 2026-12-11 — FE-2 Completed: stylesheets out of the templates (Track F, BE-1)

**Implemented**
- `base.html`'s `<style>` block (15.7 KB, every rule unchanged) split by layer into
  `app/web/static/css/`: `base.css` (today's tokens until FE-3, reset, element defaults, focus
  ring, reduced motion, the 44 px touch rule), `layout.css` (container, grid, row),
  `components.css` (skip link, card, stat, table frame, pill, button, field, notice),
  `surfaces/app.css` (header, nav, footer, health and floor screens) and `utilities.css`
  (`.num`, `.visually-hidden`, `.muted`, `.small`). `scan.html`'s block is `pages/scan.css`.
- `base.html` links the five in that order, then a new `{% block head %}`, which `scan.html`
  fills with its own sheet: the same source order as before, so no rule changes rank. No
  `@layer` yet: FE-3's `semantic.css` declares the layer order.
- BE-1 (C-81 D-1): `asset_url(path)` in `app/web/templating.py` gives
  `/static/<path>?v=<12 hex of the file's SHA-256>`, hashed once per process; a missing file or
  one outside `static/` raises.
- Tests (plan §8.2): the 44 px and focus-ring checks read `base.css`; the security-header check
  also fetches `/static/css/base.css`; the `<style>` ratchet falls from 2 to 0; the component
  gallery is built from the stylesheets; new `tests/test_asset_url.py`.
- The parity harness's founder sign-up ticks the Terms box that T4.12 made required (C-85):
  without it, the capture failed on `main` (no founder created).

**Verified**
- Reordering checked rule by rule: every pair of rules whose order changed was compared for a
  shared property (shorthands included) at equal specificity, and no element in the templates
  carries both classes of such a pair.
- Parity against `main` (`b096a25`), 127 pages as four people see them at 375 and 1280 px:
  0 of 254 screenshots changed. The 124 HTML differences are each page's `<style>` block gone
  and its versioned `<link>` lines added; the three pages that do not use `base.html` are
  unchanged. A first pair of captures straddled midnight UTC, and the 11 pages showing a date's
  weekday or "in 8 days" differed by that text alone; recaptured on one date.
- Each page's HTML is 15.6 KB smaller (median; 15.7 KB of CSS out, five or six links in).
- CSP unchanged (`style-src 'self'` already covers `/static`).
- The full suite on SQLite: 1720 passed, 37 skipped, 1 failed: the load test's sign-in window
  (`test_a_busy_server_refusing_some_sign_ins_is_reported_not_thrown_away`), which fails the
  same way on unmodified `main` on this machine and passed in `main`'s CI. Ruff, ruff format,
  mypy and `scripts/check_docs.py` clean.

**Files changed**
- `app/web/templating.py`, `app/web/templates/base.html`, `app/web/templates/app/scan.html`,
  `app/web/static/css/` (six new files); `tests/test_accessibility.py`,
  `tests/test_security_headers.py`, `tests/test_style_rules.py`, `tests/test_components.py`,
  `tests/test_ui_parity.py`, `tests/test_asset_url.py` (new); `CLAUDE.md`; the task index
  (FE-2 Completed, FE-3 Ready), FRONTEND_ARCHITECTURE_PLAN §11, ADR-0106, the master roadmap's
  Track F row, NEEDS-YOU §3c, this log.

**Open issues**
- Hover, focus and touch-pointer states are not in the screenshots; they rest on the rule-order
  check above.
- The parity harness masks dates but not weekday names or "in N days": two captures either side
  of midnight UTC differ. Capture both on one date until it masks them.

**Decisions for the owner**
- None.

**Next task**
- FE-3: one token system (`brand.css`, `semantic.css`, the layer order), 0 changed pixels.

---

## 2026-12-11 — T4.12's template edits merged with `main`; FE-2 Ready (C-88 met)

**Implemented**
- `main` merged into `feat/t4.12-legal-pages` at the owner's request ("Yes, merge T4.12"), so
  the branch can merge to `main`: Track F, C-79 and C-88..C-91 come in; the four conflicts were
  appends on both sides (ADR index, decisions, task index, this log), kept in number or date
  order, PD-76 as decided (C-79), T4.12's own status kept with the 2026-12-08 handoff note.
- Once merged, T4.12's template edits (sign-up, terms, privacy, support, sub-processors, the
  connection page and its emails) are on `main`, which is C-88's last condition: FE-2 → Ready;
  FE-4 and FE-6 wait only on the stages before them. C-88, FRONTEND_ARCHITECTURE_PLAN §11,
  ADR-0106, the master roadmap's Track F row and NEEDS-YOU §3c say so.
- T4.12 itself stays In progress: the owner's highlighted items, the host confirmed with T4.09
  and publication on production are left.

**Verified**
- `python scripts/check_docs.py`: 0 problems; the full suite on SQLite, ruff and mypy (see the
  PR).

**Files changed**
- The merge; then `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md`, `docs/product/PRODUCT_DECISIONS.md`,
  `docs/roadmap/FRONTEND_ARCHITECTURE_PLAN.md`,
  `docs/adr/0106-frontend-layouts-components-and-tokens.md`,
  `docs/roadmap/MASTER_DEVELOPMENT_ROADMAP.md`, `NEEDS-YOU.md`, this log.

**Open issues**
- NEEDS-YOU and GATE_REVIEWS still list "the lawyer's review" among the owner's checks, where
  C-86 publishes the pages without an attorney's review: to align when T4.12 next moves.

**Decisions for the owner**
- None.

**Next task**
- FE-2: `base.html` and `scan.html` styles into `app/web/static/css/`, 0 changed pixels.

## 2026-12-11 — FE-0, FE-1, FE-5 Completed: Track F's first stages merged (docs only)

**Implemented**
- PR #73 merged to `main` (`579fd6b`) with the owner's approval and CI green: FE-0 (C-80,
  C-81, ADR-0106, Track F), FE-1 (the parity harness, layout contracts, style ratchets), FE-5
  (the component library), the redesign decisions C-88..C-90 and the brief, and C-91.
- FE-0, FE-1 and FE-5 marked Completed in the task index; ADR-0106's status, the front-end
  plan's D-6 note and the master roadmap's Track F row say so.

**Verified**
- `git merge-base --is-ancestor f731f6a origin/main`: the branch's last commit is on `main`.
- `python scripts/check_docs.py`: 0 problems; `tests/test_docs_contract.py` and
  `tests/test_criteria_trace.py` pass.

**Files changed**
- `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md`, `docs/adr/0106-frontend-layouts-components-and-tokens.md`,
  `docs/roadmap/FRONTEND_ARCHITECTURE_PLAN.md`, `docs/roadmap/MASTER_DEVELOPMENT_ROADMAP.md`,
  this log.

**Open issues**
- None.

**Decisions for the owner**
- None.

**Next task**
- FE-2 once T4.12's template edits (`feat/t4.12-legal-pages`) are merged (C-88).

## 2026-12-11 — T4.13 completed; the screen-reader pass moved after launch (C-91, docs only)

**Implemented**
- The owner closed T4.13 on what is built and verified, and moved the screen-reader pass on a
  phone after launch as work of its own: *"As for T4.13 we are going to hold off and treat it as
  a new feature after launch. We currently do not need it for the codebase and it is only a great
  additional feature. So mark it complete"*. Recorded as C-91.
- T4.13 Completed in the task index and its section; gate R-13 met with the deviation accepted;
  NEEDS-YOU §3c's screen-reader item marked for after launch; `docs/SCREEN_READER_PASS.md` kept
  as the procedure for that work.
- C-88's T4.13 condition is met, so FE-2, FE-3, FE-4 and FE-6 wait only for T4.12's template
  edits: FE-2's status, FRONTEND_ARCHITECTURE_PLAN §11, ADR-0106 and the master roadmap's Track F
  row say so.

**Verified**
- `python scripts/check_docs.py`: 0 problems; `tests/test_docs_contract.py` and
  `tests/test_criteria_trace.py` pass.

**Files changed**
- `docs/product/PRODUCT_DECISIONS.md` (C-91), `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md`,
  `docs/roadmap/GATE_REVIEWS.md`, `docs/roadmap/FRONTEND_ARCHITECTURE_PLAN.md`,
  `docs/adr/0106-frontend-layouts-components-and-tokens.md`,
  `docs/roadmap/MASTER_DEVELOPMENT_ROADMAP.md`, `NEEDS-YOU.md`,
  `docs/product/NON_FUNCTIONAL_REQUIREMENTS.md` (UX-01 notes C-91), `docs/SCREEN_READER_PASS.md`
  (now the procedure for the pass after launch), this log; C-88 and the T4.13 write-up entry
  below point at C-91.

**Open issues**
- UX-01 asks for Employee workflows "tested with keyboard and screen reader", and T4.13's
  acceptance for a manual checklist: until the pass is done after launch, the screen-reader half
  rests on the names checked in Chromium (2026-12-06), not on a reader heard aloud. The owner
  accepted this deviation; a task ID for the pass is to be named when it is scheduled.

**Decisions for the owner**
- None open. C-91 was decided directly by the owner (no PD).

**Next task**
- FE-2 once T4.12's template edits are merged (C-88).

## 2026-12-11 — The redesign brief drafted and approved (C-89, PD-84 → C-90, docs only)

**Implemented**
- `docs/roadmap/REDESIGN_BRIEF.md`, the brief C-89 builds the visual redesign from, drafted from
  `vision.md`, the v3 comps and the app as it is:
  - purpose and constraints: routes, fields, services and permission checks unchanged; the
    rules the tests enforce kept; UX-01..08 held; purchase orders (WF-06) stay in R1.1 (C-29);
  - what exists: one shared palette and type, contrast of each text pair computed, the v3
    copy that no longer holds (StockPulse, Square-only, $29, write-back), the 20-link bar (15
    or 17 for an Employee), receiving as built;
  - brand direction, navigation by role, one receiving area, a screen pattern, copy rules;
  - seven steps after FE-6 (foundation, first run, floor, receiving, Owner, marketing,
    settings and founder);
  - every idea in `vision.md` mapped to R1 with its evidence: visual, R1.1, or out of scope;
  - B-1..B-8 for the owner.
- PD-84 opened and decided the same day as C-90 (owner: "Approve (A)"): the brief with
  B-1..B-8 as recommended. The brief's status, the roadmap index and NEEDS-YOU §8 say so.

**Verified**
- `python scripts/check_docs.py`. Contrast ratios computed with the WCAG formula.

**Files changed**
- `docs/roadmap/REDESIGN_BRIEF.md` (new), `docs/roadmap/README.md`,
  `docs/product/PRODUCT_DECISIONS.md` (PD-84, C-90), `NEEDS-YOU.md` §8, this log.

**Open issues**
- The bottom bar's four actions (B-4) and filtering exceptions by screen (§4.5) are marked
  [OBS], to confirm with the first pilot and while planning step 1.
- Vermilion on paper (4.55:1) and muted on bone (4.54:1) pass AA by less than 0.1; tinted
  backgrounds need checking before use.

**Decisions for the owner**
- None open from this entry. Product scope from `vision.md` was not decided through the brief:
  moving purchase orders into R1 would need its own decision amending C-29 for WF-06.
- The owner names the task IDs for the seven steps and the business-wide movement log (B-6 d)
  (C-81 D-4).

**Next task**
- None in the redesign until FE-6 is merged (C-89); step 1 then needs its task ID.

## 2026-12-11 — T4.13 Accessibility: the screen-reader pass written up for the owner (docs only)

**Implemented**
- `docs/SCREEN_READER_PASS.md`: the last item of T4.13 (UX-01, gate R-13's manual half) as a
  procedure of its own: the phone's setup (a shortcut to turn the reader off, VoiceOver and
  TalkBack gestures), the demo reached from the phone through the owner's ngrok tunnel, what to
  listen for, the four workflows of the keyboard pass (waste, a count, a delivery with one line
  refused on purpose, a day's sales corrected), and a results table.
- Linked from T4.13's entry, GATE_REVIEWS R-13 and NEEDS-YOU §3c.

**Verified**
- The demo serves only 127.0.0.1, so the phone needs the tunnel: a throwaway test (deleted)
  signed in, opened Today, waste, counts, deliveries and daily sales, and posted a form through
  an https tunnel-style address: passed. Nothing checks the host or the origin, and the demo's
  cookie is not marked Secure, so the tunnel's https carries it.
- The steps follow the pages as built: Today's tasks ("Log waste", "Count", "Receive a
  delivery"), the Employee's permissions (count, receive and post, waste), daily sales as the
  Owner (an Employee enters sales only where the Owner allows it, PD-37).
- `python scripts/check_docs.py`.

**Files changed**
- `docs/SCREEN_READER_PASS.md` (new), `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md` (T4.13
  progress), `docs/roadmap/GATE_REVIEWS.md` (R-13), `NEEDS-YOU.md` §3c, this log.

**Open issues**
- The pass itself is the owner's. T4.13 completes once its results are in and any fixes are
  merged; that also meets C-88's condition on T4.13 for FE-2. *(Superseded the same day by
  C-91, entry above: T4.13 completed without the pass, which moved after launch.)*

**Decisions for the owner**
- None.

**Next task**
- The owner's pass; then its fixes, and T4.13 marked complete. *(Superseded by C-91.)*

## 2026-12-11 — Track F: D-6's wait ends with merged template edits (PD-82 → C-88); the redesign before the first customer, production last (PD-83 → C-89) (docs only)

**Implemented**
- PD-82 recorded and decided the same day as C-88 (owner: "Approve (A)"; "the idea is we want
  to redesign before first customer"). D-6 held FE-2, FE-3, FE-4 and FE-6 until T4.12 and T4.13
  were complete, and T4.12's last items (the host confirmed, publication on production) wait on
  T4.09, which waits for a first customer (C-56, C-79). From C-88 the stages start once T4.12's
  template edits (`feat/t4.12-legal-pages`) are merged and T4.13's screen-reader pass is done
  with its fixes merged.
- Applied to the task index (FE-2, FE-4, FE-6), the plan (§10 risk, §11 note), ADR-0106's
  status, the master roadmap's Track F order and NEEDS-YOU's screen-reader item.
- PD-83 recorded at the owner's request (the redesign before the first customer: Track F does
  not change the look, the visual redesign had no brief or task, and the launch gate would not
  order it first because pilots come before G-R1, C-43) and decided the same day as C-89
  (owner: "Approve (A)"; "Hosting should only be the last thing since it is officially
  production environment. The redesign should still continue"):
  - the visual redesign goes on now, from a brief the owner approves, as tasks after FE-6;
  - the first customer, a pilot of either kind, is onboarded only once it is merged;
  - T4.09 is the last step: built after the redesign is merged and a customer is lined up
    (C-56), sized by the load run on it (C-79). This replaces (A)'s first wording, which let
    T4.09 start as soon as a customer was lined up;
  - G-R1 needs both pilots (R-04, R-04a), so the gate follows the redesign in practice; Track F
    stays out of T4.17's dependencies (D-4).
- Applied to the T4.09 status, GATE_REVIEWS R-04 and R-04a, NEEDS-YOU §5 and §8, the plan's §11
  note, ADR-0106's status and the master roadmap's Track F order.

**Verified**
- `python scripts/check_docs.py`.

**Files changed**
- `docs/product/PRODUCT_DECISIONS.md` (PD-82, PD-83, C-88, C-89),
  `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md`, `docs/roadmap/FRONTEND_ARCHITECTURE_PLAN.md`,
  `docs/adr/0106-frontend-layouts-components-and-tokens.md`,
  `docs/roadmap/MASTER_DEVELOPMENT_ROADMAP.md`, `docs/roadmap/GATE_REVIEWS.md`, `NEEDS-YOU.md`,
  this log.

**Open issues**
- Before FE-2: FE-0, FE-1 and FE-5 merged to `main`; T4.12's branch merged (it conflicts with
  this branch in this log and in PRODUCT_DECISIONS, entries added at the same place; the
  numbers do not clash: C-82..87 and PD-78..81 there, C-88 and PD-82 here); the branch rebased
  so parity compares against the new `main`.
- The redesign has no brief and no tasks yet; its task IDs come with the brief (D-4: the owner
  names the IDs). Part of `vision.md` is R1.1 scope (purchase orders, WF-06, C-29): bringing it
  forward is a separate decision.

**Decisions for the owner**
- The redesign brief (brand, information architecture, copy, which screens first): to approve.
- PD-77 stays open (before FE-4).

**Next task**
- None is permitted yet: FE-2 waits for the merges above and T4.13's screen-reader pass.

## 2026-12-11 — T4.12 C-82 built: Square's copies deleted 30 days after a disconnect (ADR-0107)

**Implemented**
- A connection records when it ended: `disconnect()` and `mark_revoked()` set `ended_at`;
  `connect()` clears it, which cancels a pending deletion (the same merchant reconnects on the
  same row). The 30 days are `POS_COPIES_KEPT` (`app/transform/retention.py`); the legal pages'
  `LEGAL.square_delete_days` reads it.
- A disconnect now emails the Owners (`email/connection_disconnected`, once per disconnect through
  `owners_told_at`). That email and the revocation email (AC-POS-09) give the deletion date in
  the business's zone. The disconnect message and the connection page say it too, and after the
  deletion the page says the copies were deleted.
- The daily `queue_pos_copy_deletions` (01:50 UTC) queues `delete_pos_copies` for each
  connection that ended 30 days ago. `delete_copies()` deletes the connection's external
  locations, unmapped products and modifiers, orders, their lines, its cursor and the business's
  webhook events from Square. If another Square account is connected, only events from before
  the old connection ended are deleted. A revoked connection's kept tokens are cleared too. It
  then audits `connection.copies_deleted` with the counts. A product or modifier a mapping names
  keeps only its ids, inactive, so a reconnect's catalog read fills the same row in and the
  mapping holds. Sales, stock movements, mappings and `provider_location_id` stay.
- Migration `c9e4a7b2d5f8` (additive): `ended_at`, `copies_deleted_at`, `owners_told_at`, and the
  new job kind. A connection that had already ended counts from the upgrade.
- The "Not built yet (C-82)" highlights are gone from Terms §8.3 and the Privacy Policy.

**Verified**
- `tests/test_pos_copies.py` (new, 7 cases):
  - the clock starts at a disconnect and at a revocation, and each email gives the date;
  - nothing is deleted before 30 days;
  - after 30 days the copies go and the business's records stay;
  - a repeated run does nothing;
  - a reconnect within the 30 days cancels the deletion;
  - a reconnect after it fills the ids in, and a new order sells the mapped size;
  - with another Square account connected, its events stay.
- The disconnect test in `tests/test_connections.py` now checks the new message.
- Full suite on SQLite: one failure,
  `test_load.py::test_a_busy_server_refusing_some_sign_ins_is_reported_not_thrown_away`. It fails
  the same way on the unchanged base (03d75be): its 0.3-second window is too short for a sign-in on
  a busy machine. Ruff, ruff format, mypy and `scripts/check_docs.py` pass. Not run on Postgres
  (CI covers it).

**Files changed**
- Code: `app/connections.py`, `app/pos_catalog.py`, `app/order_ingestion.py`,
  `app/webhook_events.py`, `app/access/system.py`, `app/jobs.py`, `app/transform/jobs.py`,
  `app/transform/retention.py`, `app/orchestration/scheduler.py`, `app/models.py`,
  `app/web/connections.py`, `app/web/marketing.py`.
- Migration: `migrations/versions/c9e4a7b2d5f8_pos_copies_deletion.py`.
- Templates: `app/web/templates/app/connection.html`,
  `app/web/templates/email/connection_{revoked,disconnected}.{html,txt}`,
  `app/web/templates/marketing/{terms,privacy}.html`.
- Tests: `tests/test_pos_copies.py`, `tests/test_connections.py`.
- Docs: ADR-0107 (new; numbered after the FE branch's ADR-0106), notes in ADR-0076, -0077, -0079
  and -0080, the ADR index, CLAUDE.md, C-82, RUNBOOKS §7, the task breakdown, and this log.

**Open issues**
- Highlight left: two-step sign-in on every account used to run Vontry (the owner's, for later).
- C-82 was subject to an attorney confirming Square's terms allow the 30 days and the kept ids.
  With no attorney's review (C-86), the ids are kept as decided.

**Decisions for the owner**
- None new.

**Next task**
- Publication with T4.09.

---

## 2026-12-11 — T4.12 Mailed notices go to the registered agent; Resend and Anthropic confirmed

**Implemented**
- The owner chose the registered agent's address for notices by mail, through New York Registered
  Agent LLC's free business address service, which forwards the business's mail (the owner's
  paperwork already arrives this way). The owner checked the suite: R, not the Y first sent.
  `LEGAL.notice_address` is "418 Broadway, Ste R, Albany, NY 12207", addressed to the company itself
  as a business address service expects (no "c/o"); Terms §21.1 and §22 and the Privacy Policy's
  contact show it, so no postal-address highlight is left.
- **Resend** (owner): open and click tracking are off on `vontry.app`, so the Privacy Policy's "no
  tracking pixels or tracked links" is no longer highlighted.
- **Anthropic** (owner): the Claude Console allows US inference only, so the sub-processor list
  gives "United States" without a highlight.
- `LEGAL`'s comment no longer says an attorney reviews the wording (C-86).

**Verified**
- `tests/test_legal_pages.py` (new: the address on all three places), `tests/test_accessibility.py`,
  `tests/test_docs_contract.py`; ruff; mypy; `scripts/check_docs.py`.

**Files changed**
- `app/web/marketing.py`, `app/web/templates/marketing/{terms,privacy}.html`,
  `tests/test_legal_pages.py`, this log.

**Open issues**
- Highlights left: two-step sign-in on every account used to run Vontry, left for later by the
  owner (2026-12-11): it stays highlighted, and the banner with it, until it is on or the
  sentence changes; C-82 not built.

**Decisions for the owner**
- None new.

**Next task**
- C-82, then publication with T4.09.

---

## 2026-12-10 — T4.12 Notices by email only, no attorney's review (C-86, C-87); three highlights resolved

**Implemented**
- **C-86** (owner): no attorney's review. The banner on the Terms, Privacy Policy and sub-processor
  list now reads "Draft — not in effect until it is published" instead of asking for a lawyer, and
  stays while any highlight is open (the existing test).
- **C-87** (owner): notice of a change goes by email only: Terms §19.1 and §21.1 and the Privacy
  Policy's "Changes to this policy" no longer promise a notice in Vontry. Closes the 2026-12-09 open
  issue (nothing in the app shows announcements).
- **Providers' logs:** highlight removed. "Up to 90 days" holds on every plan: Render keeps logs 7,
  14 or 30 days by workspace plan, Sentry keeps errors 30 days (Developer) or 90 (paid plans).
- **Support mailbox:** named as Google (Gmail), the inbox Cloudflare forwards `support@vontry.app`
  to (NEEDS-YOU §2); where, as Google's own policy says: the United States and other countries.
- **Anthropic's location:** the highlight now says what makes "United States" true. Anthropic
  stores API data in the US (a workspace's geo is set at creation, "us" the only one offered), but
  by default inference may run in any geography; allowing only US inference in the Claude Console
  (the workspace's allowed and default inference geo) keeps it there, at 1.1× the token price on
  Claude 4.6 and later, which includes `claude-opus-5`. No code change.
- `LEGAL.updated`: 10 December 2026.

**Verified**
- `tests/test_legal_pages.py`, `tests/test_billing.py`, `tests/test_audit.py`,
  `tests/test_accessibility.py`, `tests/test_docs_contract.py`; ruff; mypy;
  `scripts/check_docs.py`.

**Files changed**
- `app/web/marketing.py`, `app/web/templates/marketing/{terms,privacy,subprocessors}.html`,
  `tests/test_legal_pages.py`, `docs/product/PRODUCT_DECISIONS.md` (C-86, C-87),
  `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md` (T4.12's remaining work), this log.

**Open issues**
- Highlights left: the postal address for notices (Terms §21.1 and §22, the Privacy Policy's
  contact), Resend's open and click tracking off, two-step sign-in on every account used to run
  Vontry, Anthropic's US-only inference; and C-82, not built.
- A personal Gmail account comes with no data processing terms from Google; Google Workspace
  does. Worth moving the support inbox before the first customer.

**Decisions for the owner**
- C-86 and C-87 decided.
- The postal address for notices: the page and the public repository publish it, so a registered
  agent's or mail service's address rather than a home address.

**Next task**
- C-82 (Square's copies deleted 30 days after a disconnect), then publication with T4.09.

---

## 2026-12-09 — FE-5 Component library: macros equal to today's markup (no page changed)

**Implemented**
- `app/web/templates/components/`, imported without context (ADR-0106, plan §5):
  - `actions`: `button`, `link_button`, `post_form` (the session's form token first, `classes`
    and `confirm` as attributes, no statement tags inside the form tag);
  - `forms`: `field`, `select_field`, `textarea_field`, `checkbox`, `fieldset` (each label's
    `for` is its control's id);
  - `feedback`: `notice`, `flash` (an error is an alert, anything else a status), `status_pill`,
    `empty_state`;
  - `data`: `data_table`, `stat`;
  - `structure`: `page_header`, `card`.
- A comment above each macro gives its parameters, the markup it writes and its accessibility
  notes. There are no inline styles, scripts or handlers, and no access checks: money stays
  behind the page's own `can()`.
- Left out because no page writes them (plan §5.1, recorded in §5.2): `definition_list`,
  `section`, the table caption, header actions, the empty state's action and the field's error.

**Verified**
- `tests/test_components.py` has 64 tests:
  - 26 pieces of markup from 17 current templates are each found in their page, and each
    renders to the same HTML as its macro call for the same values, character for character
    once whitespace is collapsed. That covers escaping, empty values, and every flash, checkbox
    and disabled state;
  - every macro is covered;
  - the rules hold for each module;
  - the CSRF token comes first in `post_form`;
  - every label names its control;
  - messages are announced.
- A gallery of every component, with the application's stylesheet, is written to
  `var/components.html` (not served, ignored by Git).
- `test_messages_after_an_action_are_announced` also renders `feedback.flash()` and checks its
  roles; the layout contract lets `components/` stand alone.
- No page imports the components, and the existing CSRF, security-header and accessibility scans
  pass with the new folder.

**Files changed**
- `app/web/templates/components/{actions,forms,feedback,data,structure}.html` (new),
  `tests/test_components.py` (new), `tests/test_accessibility.py`,
  `tests/test_layout_contracts.py`; the plan §5.2 and the task index.

**Open issues**
- `page_header` writes `&larr;`. Thirteen back links write the character instead, so FE-6 will
  show them as HTML differences with no pixel change.
- Committed on `feat/frontend-architecture` with the owner's approval (C-81); not merged.

**Decisions for the owner**
- None new. PD-77 stays open (before FE-4).

**Next task**
- None is permitted yet. FE-2, FE-3, FE-4 and FE-6 wait for T4.12 and T4.13 (C-81 D-6), and FE-6
  also needs FE-3 and FE-4.

## 2026-12-09 — FE-1 Frontend safety net: parity harness, contracts, ratchets (tests only)

**Implemented**
- **Parity harness** (marker `parity`, deselected by default with `browser`, C-81 D-8):
  - `tests/test_ui_parity.py` serves the browser check's fixture business and visits every GET
    page as an anonymous visitor, the Owner, an Employee and a founder (verified with a code);
  - for each page it saves the HTML as served and screenshots at 1280 and 375 px under
    `var/parity/<label>/` (ignored by Git), with a manifest of commit, Chromium and page counts;
  - `tests/parity.py` normalises and compares at comparison time: tokens, nonces, the clock, a
    new two-step key and its QR code are masked; a report lists HTML diffs and changed pixels.
- **Layout contracts** (`tests/test_layout_contracts.py`, record mode): every page extends
  `base.html` (the landing page, partials and emails stand alone), and each page shows the
  header of its area. The three known defects are recorded as they are, through real requests:
  the "Not on your plan" page shows the public header (N-1), the founder's business page the
  application's (N-2), the console's other pages the public one (N-12, PD-77). FE-4 turns these
  into the four layouts' contract.
- **Style ratchets** (`tests/test_style_rules.py`): `style=""` 507, `<style>` blocks 2, colours
  in style attributes 8, font families in style attributes 1; emails left out. Each may only fall.
- **Founder pages in the HTML accessibility audit** (N-8): verify, console, search, health and a
  business page, in `tests/test_accessibility.py`.
- `tests/test_parity_helpers.py` checks the masks and the comparison in the default suite.

**Verified**
- Two captures of `346b997` (origin/main; `fe1-run3`, `fe1-run4`): 127 pages (anonymous 12,
  Owner 72, Employee 38, founder 5), 381 files, 0 differences. The first pair differed in 21
  files: tokens and the two-step key (masks added) and antialiasing and hover (Chromium flags and
  a mouse move added).
- The baseline for later stages is a capture of `346b997`; the harness runs base and change one
  after the other on the same machine (plan §7.4).
- The new tests pass; the founder pages meet the HTML checks with no change.
- Nothing under `app/` changed.

**Files changed**
- `pyproject.toml` (the `parity` marker), `tests/parity.py`, `tests/test_ui_parity.py`,
  `tests/test_parity_helpers.py`, `tests/test_layout_contracts.py`, `tests/test_style_rules.py`,
  `tests/test_accessibility.py`; CLAUDE.md (the parity command), the plan §7.4, the task index.

**Open issues**
- A capture takes about 95 s; the harness is never run in CI.
- ADR-0098 quotes the old `addopts` (`-m 'not browser'`); the setting now also deselects
  `parity`.
- Committed on `feat/frontend-architecture` with the owner's approval (C-81); not merged.

**Decisions for the owner**
- PD-77 stays open (before FE-4).

**Next task**
- FE-5 (component library), permitted now.

## 2026-12-09 — FE-0 Frontend architecture decided and recorded (docs only)

**Implemented**
- **Phase 1 audit:** [UI_REDESIGN_REPOSITORY_AUDIT](audit/UI_REDESIGN_REPOSITORY_AUDIT.md)
  (read-only) covers structure, stack, frontend, backend, styling, integrations, risks R-01..R-22,
  and the functionality to preserve.
- **Phase 2 plan:** [FRONTEND_ARCHITECTURE_PLAN](roadmap/FRONTEND_ARCHITECTURE_PLAN.md) proposes:
  - four layouts, partials and a component (macro) library;
  - stylesheets under `static/css/` in cascade layers, with brand and semantic tokens;
  - the migration stages FE-0 to FE-7, each with acceptance criteria;
  - the tests to keep, update and add.
- **Owner decisions:**
  - C-80: keep server-rendered FastAPI + Jinja and restructure the frontend inside the app.
  - C-81: the plan and its ten decisions D-1..D-10.
  - ADR-0106 records the architecture; it extends ADR-0007, which links to it.
- **Track F:** FE-0..FE-7 added to the task index and given a section in the breakdown, with a
  matching section in the master roadmap.
- **Other documents:** TARGET_ARCHITECTURE §7 now says where the design system lives. The plan is
  linked from the roadmap index, and the audit from the audit index (§8).

**Verified**
- `scripts/check_docs.py`: 0 problems.
- Every count in the audit and the plan comes from scripts over the tracked templates, and the
  layout defects from rendering the templates:
  - the "Not on your plan" page shows a signed-in member the public header;
  - the founder's business page shows the application header and that business's banners.
- The test suite was run for the audit: 1,614 passed, 37 skipped, 1 failed. The failure is
  `tests/test_load.py`'s timing-dependent test, which reproduced twice on this machine (audit
  R-22). Nothing was changed.

**Open issues**
- The audit's R-22 (`tests/test_load.py:170`, three virtual users in 0.3 s) fails on this Windows
  machine; whether it passes in CI was not checked.
- Committed on `feat/frontend-architecture` with the owner's approval (C-81); not merged. FE-0
  shares files with the owner's own 2026-12-08 edits, which stay outside its commit.

**Decisions for the owner**
- PD-77 (P2, before FE-4): the founder console's three other pages show the public header to a
  signed-in founder today; the approved founder layout would give them its own header.

**Next task**
- FE-1 (safety net) and FE-5 (component library), both permitted now.
- FE-2, FE-3, FE-4 and FE-6 wait for T4.12 and T4.13 (C-81 D-6).

## 2026-12-09 — T4.12 The counsel draft on the legal pages; C-82..C-85 decided, acceptance recorded

**Implemented**
- **Terms of Service** (`marketing/terms.html`): the counsel draft of 2026-12-08, sections 1–22
  (automatic renewal, taxes, the business's data and Square, the processor terms of §9, document
  reading, the figures' limits, indemnity, suspension, disputes with a jury waiver and individual
  claims). The draft is not an attorney's review: the "Draft for review" banner stays.
- **Privacy Policy** (`marketing/privacy.html`): the draft's Part 3, with its `[DEV]` blanks
  answered from the code: the history is seen by Owners, Administrators and Managers
  (`audit.view`); members have no display name; sessions keep times and the throttle hashes, no
  browser is stored anywhere, and the history of changes keeps the address a change came from
  (corrected with C-85 below); one session cookie.
- **Sub-processors and support:** the 15-day notice on the list, Anthropic's retention, Square
  named as the business's own provider, a support-mailbox row (provider and place for the owner);
  the support page's "when we look inside" as the draft words it, and an accessibility statement
  (WCAG 2.1 AA, UX-01, checked by axe on every page).
- **Every period on the pages comes from what acts on it:** trial, grace, retention and the
  deletion window from settings; photos from the sweep's rule; the export's 3 days from
  `app/exports.py`; support access's 5–60 minutes from `app/support.py`. The contract's own periods
  (notices, breach hours, cure, claims) are `LEGAL` in `app/web/marketing.py`, since no code acts
  on them; the draft's 14 settings were not added.
- **Choices still the owner's are highlighted** (`<mark>`, "[OWNER: …]"): Anthropic's region, the
  support mailbox, the providers' log retention, the postal address, Resend's tracking and two-step
  sign-in on the provider accounts. Terms §4.2 allows the shared floor device (PD-14, ADR-0073)
  instead of the draft's "one sign-in per person".
- **PD-78 decided → C-82** (owner, same day): Square's copies are deleted 30 days after a
  disconnect unless the business reconnects; its own records keep the bare Square ids, so a
  reconnect needs no re-mapping and no order read beyond the usual 7 days. Terms §8.3 and the
  Privacy Policy say so (`LEGAL.square_delete_days`), highlighted "Not built yet (C-82)" until the
  deletion is built.
- **PD-79 decided → C-83** (owner, same day, amends C-68): Terms §7.2 refunds the unused part of a
  paid period only when Vontry ends the agreement or stops the service (not for a breach) or the
  law requires it; §9.5 and §19.2 let a business that rejects a change cancel (§7.1), without a
  refund. The draft's 30-day refund window is gone from `LEGAL`.
- **PD-80 decided → C-84** (owner, same day, amends C-68): the draft's periods as written (72-hour
  breach notice), liability capped at the greater of 12 months' fees before the event and $100,
  support emails deleted after 24 months (`LEGAL.support_email_months`).
- **Reminders for every notice and deadline** (the owner's request with C-84): `docs/RUNBOOKS.md`
  §7 lists what must be sent before a change (price, Terms, features, sub-processors, ending,
  suspending, looking inside) and what must be answered by when after something arrives (breach
  72 h, privacy request 45 days, charge query, breach notice 15 days, complaint 30 days, legal
  demand); CLAUDE.md tells every session to raise the notice and its date when a trigger comes up.
- **PD-81 decided → C-85, built** (owner, same day): sign-up has an unticked "I agree to the Terms
  of Service" box, refused on the server without it; the business's history records
  `legal.terms_accepted` (a new "Terms and policies" category) with the person, the Terms' date
  (`LEGAL.updated`), the time and the address. Checkout requires Stripe's Terms box
  (`consent_collection`) and states the renewal and refund terms beside the button, with no amount
  (DR-36). The confirmation is Stripe's own receipt. Every test that signs up now ticks the box
  (45 posts in 36 files, formatting included).
- **A correction found while building it:** the business's history keeps the IP address each
  change came from (`audit_events.ip`, in the full export too); the Privacy Policy said Vontry's
  records keep no IP address. It now says the history does, and Terms §4.4 tells the business so.

**Verified**
- `tests/test_legal_pages.py` (15): the pages render the acting periods, bill the plans as built
  (Complete per POS-connected location, Standalone per business), name the roles that hold
  `audit.view`, say the history keeps where a change came from, and keep every open choice and
  unbuilt promise highlighted, with the banner on while one is; C-68's assertions carry C-83 and
  C-84; sign-up offers an unticked box, creates nothing without it, and records the acceptance.
  `tests/test_billing.py`: Checkout requires the Terms and states the renewal, with no amount.
- Accessibility and docs-contract tests; ruff; mypy; `scripts/check_docs.py`.
- Full suite on SQLite on the commit's own tree (`origin/main` plus this change): 1,623 passed,
  37 skipped, none failed. One load-script test depends on timing on this machine:
  `test_a_busy_server_refusing_some_sign_ins_is_reported_not_thrown_away` (`tests/test_load.py`)
  failed in two earlier runs, the same way on a clean copy of `346b997`, and passed in this one.
  Postgres not run locally.

**Files changed**
- `app/web/marketing.py`, `app/web/templates/marketing/{terms,privacy,subprocessors,support}.html`,
  `tests/test_legal_pages.py`, `docs/product/PRODUCT_DECISIONS.md` (PD-78..81, C-82..85),
  `docs/RUNBOOKS.md` §7, `CLAUDE.md`, this log.
- C-85: `app/web/auth.py`, `app/web/templates/auth/signup.html`, `app/audit.py`,
  `app/web/billing.py`, `tests/test_billing.py`, and the sign-up posts in 35 other test files.

**Open issues**
- C-82 is not built: the deletion job, its ADR (how a mapping keeps its Square id once the
  catalog copy is gone) and the Owners' email, before the pages are published; ADR-0076 and
  ADR-0077 ("keeps history", "never deleted") change with it.
- Already true, no work: deleting a business cancels its Stripe subscription; Sentry is set
  with `send_default_pii=False` and a scrubber (no DSN configured yet).
- Terms §19.1 and the Privacy Policy promise notice of a change "by email and in Vontry"; nothing
  shows an announcement in the app yet. Before publication: build one, or say "by email" only.
- The draft and its memo hold the LLC's and the owner's details: kept out of the repository.

**Decisions for the owner**
- PD-78 (C-82), PD-79 (C-83), PD-80 (C-84) and PD-81 (C-85) decided.
- Stripe's dashboard, test and live, before anyone subscribes: the Terms URL (Checkout fails
  without it), payment receipts and upcoming-renewal emails (RUNBOOKS §7).
- The owner's actions from the draft's memo §1.5: New York sales-tax registration at least 20
  days before the first charge, the operating agreement and IP assignment, Stripe live in the
  LLC's name, a postal address, the support mailbox, Resend tracking off, two-step sign-in on the
  provider accounts, the New York attorney's sign-off.

**Next task**
- T4.12 stays open: the attorney's review, the decisions above, publication with T4.09.

---

## 2026-12-08 — T4.12, T4.13, T4.17 Owner items: secret scanning, axe required, the lawyer's handoff

**Implemented**
- **Secret scanning and push protection** (T4.17, C-74, S-04): turned on for the repository at
  the owner's request (Settings → Advanced Security → Secret Protection, push protection on).
- **axe a required check** (T4.13, R-13): "Accessibility in a browser (axe)" added to the
  "Protect main" ruleset's required status checks, beside the other six.
- **The lawyer's handoff** (T4.12): one Markdown file for counsel with the company and product
  facts, the trademark search, the business terms (C-68, C-62, C-63), how Vontry handles data,
  the outside services and their account status, 13 questions (the documents and the company's
  own paperwork), what is open before publication, where changes go, and `/terms`, `/privacy`,
  `/subprocessors` and `/support` word for word, rendered from the app with production values.
  It is kept at the repository root outside git (`.git/info/exclude`): the owner fills in the
  LLC's own details (formation, address, EIN, signatory, IP assignment, insurance) before sending.

**Verified**
- Both GitHub settings read back as on; the ruleset lists seven required checks.
- Secret scanning's first pass found one match: Svix's published reference vector in
  `tests/test_resend_webhook.py`, a documentation example the signature test checks against,
  not a credential and not the configured secret.
- The handoff's appendices are the pages as served at `346b997`, with `support@vontry.app`.
- `scripts/check_docs.py`.

**Open issues**
- Found while writing the handoff: the sub-processor list says Sentry handles errors "Always", but
  no Sentry DSN is configured yet; connect it before launch or take the row off until it is.
- The repository is public with no licence file: asked of the lawyer (question 12).

**Decisions for the owner**
- Stage 5 (JuJu validation) skipped for now by the owner (it concerns another project).
- PD-76 decided (C-79): no host is sized now; when a first customer, or a likely one, is lined
  up, the owner asks for the production environment (T4.09) and the load run is repeated on it
  to size it.
- T4.13's last item is the owner's: the screen-reader pass on a phone (NEEDS-YOU §3c).

**Next task**
- The owner's: the lawyer's review, the screen-reader pass. Code work waits on T4.09.


## 2026-12-08 — T4.14 The recorded run on Postgres: two hotspots fixed, a capacity gap for the owner

**Implemented**
- **The run** (`docs/LOAD_TEST.md`): 500 businesses seeded into the compose replica's Postgres
  (2 at A-03's maximum, 498 light; 1,349,125 movements), served by the web app and scheduler in
  containers and driven by 1,004 virtual users at C-69's profile, three times.
- **Requests admitted to the pool** (ADR-0105, `app/web/admission.py`): the first run broke the
  server. Requests holding database connections waited for threads while the threads waited for
  connections, ending in 936 pool timeouts and a worker that kept failing for minutes after the
  run. A request now goes in only while its worker has a connection for it (15, 3 of them a lane
  for providers' webhooks); the rest wait holding nothing and after 10 s get 503 with
  `Retry-After`. The pool's size is explicit in `app/db.py`.
- **Sale consumption 4× faster** (PERF-04): 164 ms and 103 queries a sale on Postgres → 43 ms and
  41. `_post()` reads stocked ids, not 1,000 settings with their items and balances;
  `_check_stocked()` one read for all lines; `held_by_pair()` and `costs_on()` read every item of
  a posting at once; a posting's movements go in one insert and its days' totals in one read;
  item names only when there is something to name.
- **The scripts**: `load.consume` measures consumption beside the database and rolls back;
  `load.run` takes it as `--capacity`, reports failed sign-ins instead of discarding the run, and
  sends webhooks concurrently on their schedule until the run ends.
- CI: the SQLite job's limit 20 → 30 minutes (Stage 4's run took 18 min 56 s).
- **The demo on a Tuesday**: built on a Tuesday, the seasonal latte launches on a Wednesday,
  Metro's only delivery day, so its sauce had one delivery that week and went below zero (the
  demo tests failed on 2026-12-08, and would every Tuesday). The sauce's par is now a week of
  lattes (256 fl oz); the demo built for five dates, two of them Tuesdays, ends with nothing
  below zero.

**Verified**
- Third run (6 workers): PERF-04 23.4 sales/s (19.5 needed) and PERF-07 p95 0.59 s pass;
  PERF-01, -02, -03 and -05 miss (p95 12.6-25 s): the server kept up 63 pages a second (39 with 2
  workers) of about 100, with no pool timeout. Each screen alone meets its target at A-03's
  largest business (dashboard 0.67 s, 90-day report 1.7 s, count 0.42 s).
- `tests/test_admission.py` (7), `tests/test_load.py` (+2: failed sign-ins reported; the
  consumption measurement rolls back, on Postgres); the ledger, consumption, batch, cost and
  daily-total tests on SQLite (128) and with the load tests on PostgreSQL 16 (103, none
  skipped).
- `ruff check`, `ruff format --check`, `mypy` clean; `scripts/check_docs.py` 0 problems.
- The full suite on SQLite: 1,613 passed, 37 skipped (Postgres-only), and the two demo tests
  below failed, as they do on `stage4`'s head (a temporary worktree): fixed, the demo's 8 pass.
  Not run in full on Postgres: CI runs it.

**Files:** `app/web/admission.py`, `app/main.py`, `app/db.py`, `app/consumption.py`,
`app/costs.py`, `app/ledger/posting.py`, `app/ledger/daily.py`, `app/demo_business.py`,
`load/consume.py`, `load/run.py`,
`tests/test_admission.py`, `tests/test_load.py`, `.github/workflows/ci.yml`, ADR-0105 and the
ADR index, `docs/LOAD_TEST.md`, the task breakdown, GATE_REVIEWS (R-14), PRODUCT_DECISIONS
(PD-76), NEEDS-YOU §3c-2, CLAUDE.md.

**Open issues**
- This laptop ran the driver beside the server; a run from a second computer or on T4.09's host
  gives the host's own figure.
- On SQLite a posting's savepoint commits on release when no transaction is open yet (pysqlite);
  production runs Postgres, and the measurement's rollback is tested there.

**Decisions for the owner**
- **PD-76** (OPEN): the capacity for 500 businesses at C-69's busiest hour. Recommended: accept
  the gap for launch (2 workers carry about 190 businesses; 21 at launch), then size T4.09's host
  from the same run on it.

**Next:** the owner's PD-76; T4.09 when a first customer is lined up.

## 2026-12-06 — CI: the Postgres job's time limit raised to 75 minutes

Stage 4's pull request ran the full suite on PostgreSQL 16, and run #162 was cancelled at the
job's 45-minute limit. By then 1,625 of the 1,643 tests had run, all passing, each taking about
3.4 s to set up. The 18 it never reached pass on a local PostgreSQL 16 (44 s). The limit is now
75 minutes; nothing about the suite changed.

## 2026-12-06 — T4.17 The review's five decisions: C-74..C-78, three built

**Decided** (owner, 2026-12-06: "Yes, as proposed"): PD-71 → C-74, PD-72 → C-75, PD-73 → C-76,
PD-74 → C-77, PD-75 → C-78.

**Implemented**
- **C-75, the key ring** (ADR-0102): `ENCRYPTION_KEY` holds one key or several, newest first
  (`MultiFernet`, in the installed `cryptography`); `python -m app.cli rotate-encryption`
  re-encrypts every POS token and two-step secret under the newest, all or nothing, through two
  named lookups across businesses (`connections_with_tokens()`, `users_with_two_step()`). A
  deployed process refuses a ring holding a value that is not a Fernet key.
- **C-76, uploads** (ADR-0103): `app/web/body_limit.py` refuses a request larger than a full
  invoice (8 photos of 15 MB, plus 1 MB) before reading it: at once on its declared length, or
  as soon as a body without one passes the cap. It sits inside the security headers and request
  context and outside the session and CSRF middleware, which read form bodies. `upload_bytes()`
  reads a file one byte past its limit at most, so the size checks refuse it unread. The four
  upload routes (invoice photos and pages, item file, sales file, packaging photo) call
  `upload_wait()` first: 400 an hour per business, 200 per address, counted and committed
  before the file is checked so a refused file counts; the pages say when to try again, the date
  reader answers 429 with `Retry-After`. The webhooks' limits go to the host's edge (T4.09).
- **C-78, forgetting a person** (ADR-0104): `forget_person()` (`app/forget.py`,
  `python -m app.cli forget-person --email`) refuses while the person is an active member, then
  erases the address (a unique `.invalid` placeholder), password, two-step sign-in, recovery
  codes, links, sessions, the address in the log of sent email and its suppression; the account
  stays, inactive, so records resolve, and each business they belonged to records it. Screens
  name an inactive account "A former member": `member_names()` replaces the three history maps
  that showed every past member's address (history, count sessions, stock history), and the
  history query names no address for one.
- **C-74 and C-77** are not code: secret scanning is the owner's setting (NEEDS-YOU §3f); the
  database roles and edge limits are added to T4.09.
- Docs: `docs/RUNBOOKS.md` (§2 the ring's procedure; §3 a leak of database and key means every
  business reconnects; §6 the command), G-R1 (R-09, R-12, S-04, S-08, S-15, S-17, runbooks),
  the checklist's S-04, S-15 and S-17, CLAUDE.md, `.env.example`, ADR index.

**Verified**
- `tests/test_crypto.py` (3: the newest encrypts and any decrypts; the command moves every secret
  and is safe to repeat; a secret no key opens changes nothing), `tests/test_deployment.py` (+1:
  a ring holding a non-key is refused; the fixture's placeholder key replaced by a real one, as
  in `tests/test_file_store.py`, whose `"k"` the first full run caught),
  `tests/test_upload_limits.py` (8), `tests/test_forget.py` (3).
- `ruff check`, `ruff format --check`, `mypy` clean; `scripts/check_docs.py` 0 problems.
- The full suite on SQLite: 1,606 passed, 37 skipped (Postgres-only), the browser check
  deselected (22 min). Not run on Postgres: CI runs it once `stage4` is pushed.

**Files:** `app/crypto.py`, `app/config.py`, `app/cli.py`, `app/access/system.py`,
`app/access/scoped.py`, `app/access/__init__.py`, `app/audit.py`, `app/throttle.py`,
`app/main.py`, `app/forget.py` (new), `app/web/body_limit.py` (new), `app/web/inputs.py`,
`app/web/receiving.py`, `app/web/item_import.py`, `app/web/sales_import.py`,
`app/web/scanning.py`, `app/web/audit.py`, `app/web/counts.py`, `app/web/stock.py`;
`tests/test_crypto.py`, `tests/test_upload_limits.py`, `tests/test_forget.py` (new),
`tests/test_deployment.py`, `tests/test_file_store.py`; ADR-0102..0104; the docs named above.

**Decisions for the owner:** none new. The upload limits' numbers (400 an hour per business, 200
per address) are ADR-0103's, chosen generous for a busy kitchen; say if they should differ.

**Next:** turn on secret scanning (owner); T4.14's run when the seed finishes.

---

## 2026-12-06 — T4.17 Launch gate review: the evidence, gate by gate

**Implemented**
- The G-R1 review in `docs/roadmap/GATE_REVIEWS.md`, prepared ahead of T4.17's dependencies
  (T0.09 and T4.09 deferred under C-56; T4.10, T4.12, T4.13 and T4.14 in progress) so the owner
  sees what is left. Each of R-01..R-14, S-01..S-18 and the four operational requirements has a
  status and its evidence (tests by name, recorded runs) or what is missing. Not passed.
- `scripts/trace_criteria.py` (gate R-01): reads the 130 R1 criteria and finds a test naming each
  one verified automatically, and a mention of each manual one in the gate reviews or this log
  (a mention is located, not judged: the review judges the nine manual criteria). Its first run
  found 43 apparent gaps: 30 were the pattern missing names like `test_ac_pos_11_…` and
  `test_ac_wst_03_and_08_…`, fixed; 9 criteria had tests that verify them without naming them,
  now tagged with a comment (22 tests); 2 lacked a test: AC-STF-03's "system" on screen and
  AC-SAAS-11's switch at Stripe, each given one; 2 manual checks had no record (AC-ADM-05's real
  revocation, AC-SAAS-09), judged not met in the review. `tests/test_criteria_trace.py` runs it with
  `--tests`, so a new R1 criterion without a test fails the suite.
- `docs/RUNBOOKS.md` (operational requirements): restore from a backup (to complete with the host,
  T4.09), rotate each secret, revoke a POS connection, re-run a failed job, respond to
  `balance_drift`, handle a deletion request. Linked from the checklist and CLAUDE.md.
- Found by the review, for the owner (below): no secret scan (S-04); `ENCRYPTION_KEY` cannot be
  rotated without losing every POS token and two-step secret (S-04); uploads and webhooks
  unlimited, and an upload's size checked only after the whole file is read into memory, with no
  cap on a request's size (S-17, S-08); one database role (S-15); no tool for a person's own
  deletion request, which the privacy page offers. Also: the founder cannot revoke a POS
  connection (support access is read-only), and repairing a drift needs a shell (daily totals) or
  a code change (a balance); both written into the runbooks.
- R-12: no R1-blocking decision was open before this review (PD-06, PD-33, PD-34 are P2;
  PD-35 is Phase 3). IMPLEMENTATION_DECISIONS Q-4 is built as midnight where 04:00 was proposed,
  and Q-5 was answered by the rename: both left for the owner to close.

**Verified**
- `python scripts/trace_criteria.py`: 130 R1 criteria, none without evidence; `--tests` exits 0.
- The 10 suites touched (adjustments, plan follows, audit, billing, receiving flow, receiving,
  receivings, reorder, entitlements, lifecycle): 226 passed; `tests/test_criteria_trace.py`
  passed; ruff check and format clean on the changed files.
- Every test the review cites was checked to exist by name; the T4.04, T4.15 and email-test
  records were re-read for what they did and did not cover (AC-SAAS-11 was switched through
  Stripe's API and the Portal, not by the app at a cutover; T4.15's invoices were checked against
  the paper, not reviewed and applied in the app).
- Not run: the full suite after this change, and anything on Postgres (the load seed holds the
  local Postgres; CI runs both once `stage4` is pushed).

**Files:** `scripts/trace_criteria.py`, `tests/test_criteria_trace.py` (new),
`docs/RUNBOOKS.md` (new); `tests/test_adjustments.py` (+1 test), `tests/test_plan_follows.py`
(+1 test); criterion comments in `tests/test_receiving_flow.py`, `test_receiving.py`,
`test_receivings.py`, `test_reorder.py`, `test_audit.py`, `test_adjustments.py`,
`test_billing.py`, `test_entitlements.py`, `test_lifecycle.py`, `test_plan_follows.py`;
`docs/roadmap/GATE_REVIEWS.md`, `docs/product/PRODUCT_DECISIONS.md` (PD-71..75),
`docs/roadmap/SECURITY_AND_RELEASE_CHECKLIST.md`, `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md`,
`NEEDS-YOU.md` (§3f), `CLAUDE.md`.

**Decisions for the owner**
- PD-71 (OPEN): how the repository is scanned for secrets. Proposed: GitHub's own secret
  scanning and push protection, turned on by the owner.
- PD-72 (OPEN): a key ring so `ENCRYPTION_KEY` rotates without loss. Proposed: build it before
  launch.
- PD-73 (OPEN): limits on uploads and webhooks, and a request-size cap. Proposed: the cap and
  upload limits in the app, webhook limits at the host's edge.
- PD-74 (OPEN): the database roles. Proposed: migrations and the application split at T4.09; the
  ledger's tables locked by role after launch.
- PD-75 (OPEN): a person's own deletion request. Proposed: a founder command that erases an
  account with no active membership.

**Next:** the owner's answers to PD-71..75; T4.14's run when the seed finishes.

---

## 2026-12-06 — T4.13 Accessibility: the names a screen reader reads

**Implemented**
- A screen-reader proxy pass on the demo, so the owner's phone pass finds less: Chromium's
  computed accessibility tree (what VoiceOver and TalkBack are given) read through Playwright on
  the Employee's pages (Today, waste, counts, a delivery, receiving, expiring, production) and
  the Owner's daily sales, flagging controls with no name, names repeated more than twice, and
  names of three letters or fewer; and the four workflows walked in the browser.
- Fixed what it found:
  - the invoice review (rewritten in T4.18) named its fields "line 3": each now names its product
    ("NSS CUP RAMEN …: arrived, blank if the same"), the invoiced field says its unit, and the
    new-item fields carry their line in hidden text (a `.visually-hidden` class in
    `base.html`); a refused draft lists each line's problem in its alert, and every field of
    the line points to it (`aria-describedby`);
  - Expiring named its buttons by date only ("Dispose of the lot dated 08 Dec 2026", three
    alike on the demo): each names its item too;
  - Today's "Needs attention" was bold text: it is a heading, to jump to.
- The two usability notes from the keyboard pass:
  - a refused delivery line kept nothing typed: the page now comes back (422) with every field
    as typed and the reason as an alert;
  - the waste page put every product before the items and recent waste: "Jump to" links reach
    both headings.

**Verified**
- In the browser on the demo: a waste logged and announced as a status; a Dairy count's fields
  read "Butter Counted", "Butter Unit"; a delivery line refused for a missing reason came back
  with Whole milk, 4/4/3 and lot L-9 kept and the reason as an alert; the Today picker reads
  "Who's working? …"; Expiring has no repeated names.
- The suites these pages touch (accessibility, headers, isolation, lifecycle, receiving, the
  photo draft, waste, expiry, Today, standalone, web, permissions): 254 passed; axe in
  Chromium on every Owner and Employee page (`-m browser`) passes; ruff clean.
- Seen and left: the demo lists three weeks of waste as "recent" (it records it all at build
  time; the page shows the last 12 hours of entries), so its Void buttons repeat; real use does
  not.

**Files changed**
- `app/web/templates/base.html`, `app/web/templates/app/{receiving_review,delivery,waste,
  expiring,floor}.html`, `app/web/deliveries.py`.
- `tests/test_receivings.py`, `tests/test_photo_draft.py`, `tests/test_waste.py`,
  `tests/test_expiry_actions.py`; the task index, `NEEDS-YOU.md`.

**Open issues**
- The screen-reader pass on a phone (VoiceOver or TalkBack) is still the owner's; the computed
  names are what those readers receive, but not how they read them aloud or move through a page.
- The required check for axe in CI is the owner's (GitHub ruleset).

**Decisions for the owner**
- None.

---

## 2026-12-04 — T4.18 The photo draft to the owner's purpose (C-71, C-72, C-73)

**Implemented**
- **New items from lines (RCV-FR-04).** A line nothing in the catalog matches is proposed as a
  new item, ticked, for the reviewer to verify like a match (`propose_item()` in
  `app/transform/receiving.py`). The name is the printed one less its pack notation. A weight or
  volume line is measured in its unit; anything else is counted in pieces with the case its
  notation prints. The reviewer can change the name, unit and case. Applying makes the item
  through `create_item()` (audited, stocked at the delivery's location, the supplier set) and
  learns the line's wording, so the next invoice from that supplier matches by itself. Making an
  item needs `item.edit`; an Employee's unmatched lines stay unticked.
- **Invoiced, arrived and kept (RCV-FR-05/07, AC-RCV-06).** Each line takes arrived and kept
  beside the invoiced quantity, each defaulting to the one before, so a delivery as invoiced
  needs nothing typed. Every line is checked (`check_quantities()`) before anything is written;
  a refusal (kept more than arrived, turned away with no reason, a name already taken) returns
  the page with what was typed and each line's problem (422). What was kept posts; the cost is
  the invoice's price over what it invoiced. `record_invoice()` keeps all three quantities and
  the reason on the receiving line and opens `receiving_discrepancy` for anything short, over or
  turned away. A line turned away whole posts nothing.
- **Several pages, one invoice (PD-67 A).** `document_pages` holds the pages after the first:
  chosen together at upload or added later ("Another page of this invoice"), at most 8, never
  the same photo twice, never after the delivery is received. The reader sends every page in
  one request ("Page n of N"), 16,000 output tokens a page up to 64,000, and refuses a reply
  cut off at that limit instead of drafting it short. Pages are served (`?page=`), exported,
  expired and erased with the first. The daily cap counts invoices.
- **What one piece is (PD-68 → C-73).** A counted item received by the case counts single
  pieces, every level of the notation multiplied (Yakult `10/5PK/2.70 FZ` is 50 bottles). The
  item's own pieces per case counts instead when the notation prints that group
  (`case_readings()`: 10 five-packs); a case the notation does not print is another
  supplier's and is ignored. On the draft a new item's case is the reviewer's: the quantity the
  page showed follows it unless the reviewer typed another, and the next invoice reads alike.
- Found on the way: the reorder page's test built its history up to 2026-11-19 while the page
  planned on the real date, so it began failing as the calendar passed; it now plans on its own
  date (`tests/test_reorder.py`). Test only.
- Found on the way: discrepancy text printed round amounts as exponents ("rejected 1E+1
  each"), also on hand-entered deliveries. Fixed, with a test.
- ADR-0101; ADR-0062 addendum; CLAUDE.md's receiving rule; C-72 recorded, PD-67 and PD-70
  decided.

**Verified**
- `tests/test_photo_draft.py` (20 tests): a new item from a line and the next invoice matching
  it; an Employee refused; a taken or repeated name refused; AC-RCV-06 on the photo path; the
  cost from the invoiced quantity; reasons and kept ≤ arrived; a line turned away whole; no
  discrepancy when the delivery matches; three pages read once; duplicate pages, the page limit
  and late pages refused; every page expires; a cut-off reading refused; through the web, a
  first invoice of two pages in one pass, and a refused draft returned with what was typed.
  C-73: three more (single pieces by default; a case of 10 packs with the shown 50 left as it
  was receives 10 at $2.70 each and the next invoice reads 10; a typed quantity stays), and
  in `tests/test_receiving.py` the case's readings, the item's case against `10/5PK` (none,
  50, 10, and another supplier's 24), Hadson's bracketed boxes, and pieces on the invoice.
- On SQLite, the 20 suites the change touches (receiving, extraction, isolation, scoped access,
  lifecycle, permissions, export, deletion, async routes, headers, ledger writers, schema,
  jobs, catalog, item import): 415 passed, 2 skipped (Postgres-only).
- On PostgreSQL 16, the migrations (upgrade to head and back through `a4c7e2f9b6d1`) and the
  photo-draft tests: 77 passed.
- The full suite on SQLite after C-73 and the reorder test fix: 1,587 passed, 37 skipped, the
  browser check deselected (45 min).
- `ruff check`, `ruff format --check` and `mypy` clean.
- In the browser (a scratch business, two pages, an empty catalog): four lines proposed as new
  items ("each, a case of 24 / 6 / 24 / 60"); a short and damaged line with no reason came back
  marked with the typing kept; with the reason, all four received at first costs of $1.00,
  $1.50, $0.92 and $0.50 each; the received view shows invoiced / arrived / kept (48/48/48,
  10/9/8 "crushed"), and the exception reads "short 1 each; … rejected 1 each (crushed)".

**Files changed**
- `app/models.py`, `migrations/versions/a4c7e2f9b6d1_photo_draft_pages_and_quantities.py`
  (additive), `app/access/scoped.py`.
- `app/transform/receiving.py`, `app/transform/receivings.py`, `app/orchestration/receiving.py`,
  `app/receivings.py`, `app/extract/invoice.py`.
- `app/web/receiving.py`, `app/web/templates/app/receiving_review.html`,
  `app/web/templates/app/receiving.html`.
- `app/deletion.py`, `app/exports.py`.
- `tests/test_photo_draft.py` (new), `tests/test_receivings.py`, `tests/test_isolation.py`,
  `tests/test_async_correctness.py`, `tests/test_invoice_ai.py`.
- `docs/adr/0101-photo-draft-pages-new-items-quantities.md`, the ADR index, ADR-0062,
  `PRODUCT_DECISIONS.md`, the task breakdown and roadmap (T4.18), `CLAUDE.md`, `NEEDS-YOU.md`.

**Open issues**
- An item whose own case was set for another reason and equals one of a notation's readings
  counts by it; the draft shows the quantity to verify.
- An Employee cannot make items, so their unmatched lines wait for someone with item rights
  (PD-19 lets them receive, not change the catalog).
- On a screen narrower than about 1400px the review table scrolls sideways inside its frame.
- A busy API that outlasts the job's retries still leaves the invoice "reading" (from T4.15).

**Decisions for the owner**
- C-72 (owner, 2026-12-04: "Yes, before launch"): PD-70 (A) and PD-67 (A), built here.
- PD-68 → C-73 (owner, 2026-12-04). The owner picked the button "Option B: each price" and
  wrote that they meant individual counts, that businesses rarely sell by groups, and that it
  should be up to the business. Option B as written (case price ÷ the supplier's each price)
  would have counted JFC's Yakult as 10 five-packs, a group by default, so C-73 records the
  owner's words: single pieces, with the item's own case for a business that sells the group.

---

## 2026-12-03 — T4.15 Invoice extraction trial: four real invoices read

**Implemented**
- The report could give per-field accuracy (from the reviewers' corrections) but not cost: the
  reader threw the API's usage away. Each reading now keeps its input and output tokens on its
  invoice (`documents.extract_usage`, JSON shaped like the API's usage), summed over re-reads,
  since a re-read costs again. Migration `d6f1b8e3a5c7`, additive and nullable; the column is
  named so the export's secret filter (`token`) does not drop it.
- `correction_stats()` adds `usage`: invoices read by the model, tokens per invoice, and each
  invoice's tokens; `usage_cost_cents()` turns them into the average and highest cost per
  invoice. `python -m app.cli extraction-quality` prints tokens per invoice, and cost when given
  the model's rates (`--input-price`, `--output-price`, USD per million tokens): no vendor price
  is kept in the code.
- `NEEDS-YOU.md` §4: the trial's steps. It runs on the owner's machine while staging waits for
  hosting (C-56): Vontry and its scheduler, the owner's own business with its items, each invoice
  uploaded on Receiving, every wrong line fixed, then applied. The photos go nowhere but Anthropic,
  the disclosed sub-processor.
- A reading the API refuses for good (no credit, a spending limit reached, a refused key or model)
  left its invoice "reading" while the job retried to its end: no way back to entering it by
  hand (RCV-FR-14). The reader now turns such a refusal into an `ExtractionError` saying to
  receive the delivery by hand on Deliveries or read it again later, and logs the status, not the
  body; a busy or briefly-down API (408, 409, 429, 5xx) is still raised for the job to retry.
  Found by the trial's first run, refused for want of credit; it matters because the owner
  funds the API as usage comes (C-70).

**The trial** (four real invoices from the owner's convenience store, photographed on a phone:
two from JFC, 5 and 3 pages, and two from Hadson, 4 pages each; 16 pages, 284 delivered lines.
The photos stay off this public repository. Each page was read by the product's own
`ClaudeInvoiceExtractor`, as a record would be, and every line checked against the paper.)
- **Reading (the model):** quantity, unit price and amount right on all 284 lines: every
  invoice's lines add up to its printed total, less JFC's bottle deposits, which are rightly
  left out with the out-of-stock lines and the empties table. 57 of 59 printed expiry dates
  (Hadson) read right: one digit misread (12/19 as 12/18) and one smudged print left blank;
  none invented, and none on JFC, which prints none. Invoice number and date right on all 16
  pages; the supplier misread once ("HUDSON" where the logo is cut off); one printed total,
  struck through by hand, misread ($1,580 for $1,590). One hand mark is ambiguous: on JFC a
  struck-through line and a circled one share a single "Return"; the model left out the struck
  one (both $24.00, so the total cannot tell; the owner knows which went back).
- **Hand corrections are not read, by design (C-45):** a KitKat price corrected 112 → 126 and
  a quantity 3 → 2 stay as printed for the reviewer to fix.
- **Receiving's piece count (our code):** on the first invoice 34 of 127 priced lines arrived
  with the wrong number of pieces, scored against JFC's own each price (pieces = amount ÷ each
  price). Fixed in `app/transform/receiving.py`: JFC writes ounces as `Z` on long descriptions
  (`12/3.30 Z`, `6/3.1Z`), so a case became one piece (27 lines); a count of pieces was
  multiplied by the pack size the model read beside it, one piece's weight (2 boxes became
  45.84; 3 lines); and a bracketed inner pack lost its outer count (Hadson's
  `(0.63oz X 5)x12 #` became 5). Now JFC's lines agree with JFC's each price on 201 of 204
  (124/127 and 77/78) and Hadson's 76 lines count their printed packs. The three left are packs
  inside a case, where what one piece is depends on how the business sells it (PD-68).
- **Cost and time** at Opus 5.5's rates that day ($4 in, $20 out per million tokens): 65¢ and
  47¢ for the JFC invoices, 23¢ and 24¢ for Hadson's; 9.9¢ a page on average, 25¢ at most.
  Output is almost 90 % of it ($1.39 of $1.59), and a JFC page of 40 lines takes 60 to 90 seconds to read; a
  Hadson page of 10 lines about 20.
- Before the run every reading was refused for want of API credit; the owner added credit.

**Verified**
- `tests/test_receiving.py` (+3 notations: ounces written Z, with and without a space, and a
  bracketed inner pack; +2: a case in Z counts its pieces, pieces stay pieces beside a pack
  size); the receiving, invoice, catalog, costing, demo, scanning, standalone, packaging and
  reorder suites (107 and 91 passed); ruff and mypy clean.
- `tests/test_invoice_ai.py` (+5: a bad request, a refused key and a spending limit each fail the
  reading pointing to Deliveries; a rate limit and an overloaded API are left for the job to
  retry); the invoice, receiving web and flow, and jobs suites (64 passed, 1 skipped); ruff and
  mypy clean.
- `tests/test_invoice_ai.py` (+5: the reader returns the API's usage; a re-read adds to the
  invoice's tokens; the report's tokens and cost per invoice; a hand-entered invoice has no
  reading cost; the CLI prints money only when given rates); the receiving, exports, deletion,
  isolation, jobs and schema tests (20 files, 383 passed, 2 skipped); migrations on SQLite (29
  passed) and on Postgres 16 (28 passed, after the fixes below); ruff and mypy clean.

**Postgres migration fixes** (the chain run on Postgres 16 for the first time since T4.14 and
T4.16; CI's Postgres job would have failed on both)
- `e7a2c9d4b1f8` (T4.14, movement_days): the backfill set `yield_per` on the migration's shared
  connection, which SQLAlchemy changes in place; every later statement then ran as a server-side
  cursor and Alembic's version update failed (`DECLARE ... CURSOR FOR UPDATE`). The option is now
  on the statement. Found by the load seed's migrations.
- `c8e2a4f6d1b3` (T4.16, stock_items dropped): its downgrade filled the old enum column from
  `UPPER(ii.dimension)`, which is text on Postgres; 10 downgrade tests failed. It is cast to the
  enum there. T4.16's acceptance ("migration tests pass on Postgres") holds from this change.
- The local runs hung, not failed, at first: on Windows a connection to `localhost` waits about
  30 s on `::1` before IPv4, and compose publishes the ports on IPv4 only. `docs/LOAD_TEST.md`
  and the README now use `127.0.0.1`; the load run must too, or it measures the wait.

**Files changed**
- `app/extract/invoice.py`, `app/models.py`, `app/orchestration/receiving.py`,
  `app/orchestration/extraction_quality.py`, `app/cli.py`,
  `migrations/versions/d6f1b8e3a5c7_document_extract_usage.py`, `tests/test_invoice_ai.py`,
  `migrations/versions/{e7a2c9d4b1f8_movement_days,c8e2a4f6d1b3_drop_stock_items}.py`,
  `docs/LOAD_TEST.md`, `README.md`, the task index, `NEEDS-YOU.md`.
- `app/transform/receiving.py`, `tests/test_receiving.py`, `PRODUCT_DECISIONS.md` (PD-67..70, C-70,
  C-71),
  the risk register (OD-09).

**Open issues**
- The trial read the pages directly rather than through Receiving's review, so the report's
  per-field correction rates start with the owner's first real receipts; the accuracy above is
  checked against the paper instead.
- A third JFC invoice (3 pages) was shown in the session but never saved as a file; four are
  enough for the trial. Produce suppliers' invoices are still wanted later (OA-4).
- Each page is read as its own record, because a record holds one photo (PD-67); on a multi-page
  invoice the supplier misread on one page would land that page on another supplier.
- Output is most of the cost and every line's `raw_text` repeats what the other fields hold; a
  leaner reply could cut it, to be measured against these same pages before any change.
- A reading that fails after the model answered (a refusal, a reply off the schema) is not
  counted: the trial's cost is that of the invoices read. Rare by design (structured output).
- The trial measures the model `EXTRACTOR_MODEL` names: the code's default is `claude-opus-5`;
  the owner's local `.env` asks for Opus 5.5, whose ID was mistyped `claude-opus-5.5` (every
  reading would have failed as an unknown model) and is now `claude-opus-5-5`. Production sets
  its own.
- A busy API that outlasts the job's retries still leaves the invoice "reading", with a
  `job_failed` exception rather than the pointer to Deliveries.

**Decisions for the owner**
- PD-69 → C-70: PD-25's cap stays at 40 readings a day, revisited from real usage and API funds.
- C-71: the owner's purpose for scanning: a draft in the business's own items that the person
  only verifies (products, quantities, the physical delivery against the invoice).
- PD-70 (OPEN): make the photo draft meet C-71 before launch (an item created from a line,
  arrived and accepted quantities with discrepancies, one draft an invoice, pieces). Proposed:
  one task before the launch gate.
- PD-67 (OPEN): how a delivery invoice longer than one page is received. Proposed: one
  delivery takes several photos, read in one request and reviewed as one draft.
- PD-68 (OPEN): what one piece is when a case holds smaller packs. Proposed: a counted item's
  own pieces per case, when set, wins over the printed notation.
- Which of the two marked JFC lines (the unagi sauce or the cream soda) went back.

---

## 2026-12-02 — T4.13 Accessibility: the keyboard-only pass

**Implemented**
- A keyboard-only pass on the demo (`scripts/demo.py`) in Chromium, as the Juniper Employee and
  then its Owner: sign in, the skip link, the Today screen, logging waste (quantity, unit, reason
  by arrow keys, batch, note, Enter), a count from the Today row and a count session started,
  counted and posted, a delivery started, a line added and the delivery posted, and a day's sales
  corrected with a reason. Every control was reachable in order and every step completed.
- Fixed what the pass found:
  - fields lost their focus ring (`input:focus { outline: none }`): fields now show the accent
    ring on `:focus-visible`, like buttons and links;
  - rows repeated one button name (about 150 "Void" on the waste log of a busy day, "Save" on
    every Today row, "Remove", "Dispose", "Skip"): each now names its row (`aria-label`);
  - a message after an action (saved, refused) was plain text: it is now `role="status"`, or
    `role="alert"` for a refusal, on all 35 pages that show one;
  - a count session's fields read "Counted", "Unit", "Reason" with no item: each is now named
    with its item ("Butter Counted") and its button "Save count: Butter".
- The page audit gained a check: no more than two buttons on a page share one name.

**Verified**
- `tests/test_accessibility.py` (+2: messages carry a role; fields keep a focus ring; plus the
  repeated-name check on every Owner and Employee page, which found the checklist's "Skip");
  waste, counts, receiving, daily sales, dashboard, onboarding, exports and legal tests (103
  passed); axe in Chromium (`-m browser`) passes; ruff clean.

**Files changed**
- `app/web/templates/base.html` (focus ring), `app/web/templates/app/{dashboard,count_session,
  waste,waste_log,production,catalog_item,delivery,expiring,supplier,exports}.html` and the 33
  templates with a message line, `tests/test_accessibility.py`, the task index, `NEEDS-YOU.md`.

**Open issues**
- The screen-reader pass on a phone (VoiceOver or TalkBack) is the owner's.
- Usability notes, not failures: the waste page lists every item and product (about 55 links)
  before its form; a refused delivery line clears what was typed. Both are reachable and
  recoverable; worth revisiting with customer feedback.

**Decisions for the owner**
- None.

---

## 2026-12-02 — T4.12 Legal pages: full drafts on the owner's terms

**Implemented**
- The owner set the business terms (C-68): the agreement is with Synchro Labs LLC; New York law
  and the courts of New York County; liability capped at the fees paid in the 12 months before a
  claim; no refunds, cancellation at the end of the paid period; US businesses only at launch;
  no setup fee (the draft's sentence about one is gone).
- `/terms` is a full draft: the parties and business use, the service, accounts and the team,
  trial and billing (trial and grace days from the settings), cancelling and failed payments
  (retention days from the settings), data, acceptable use, other services, accuracy,
  availability and support, no other warranties, the cap, ending, changes, governing law,
  contact. `/privacy` adds who we are, payment data held by the processor, US state privacy
  rights, no sale or sharing for advertising, the one sign-in cookie (checked: no analytics or
  advertising scripts), children, changes. Both keep the "draft for review" line.
- The terms' values live in one place (`LEGAL` in `app/web/marketing.py`).

**Verified**
- `tests/test_legal_pages.py` (+1, 8 in all): the owner's terms appear as set, with no setup fee;
  the facts still come from the settings and the photo rule. The accessibility audit passes.

**Files changed**
- `app/web/marketing.py`, `app/web/templates/marketing/{terms,privacy}.html`,
  `tests/test_legal_pages.py`, `PRODUCT_DECISIONS.md` (C-68), the task index, `NEEDS-YOU.md`.

**Open issues**
- A lawyer's review before the first paying customer; the host confirmed at T4.09; publication on
  production.

**Decisions for the owner**
- None open: C-68 records the answers given.

---

## 2026-12-02 — T4.16 Contract migration: steps 4 and 5 (completed)

**Implemented**
- Step 4: stock is held on the location setting. `ItemLocation` reads its item's fields through
  `ItemField`s (and writes them to the item, with the derived base unit and batch tracking) and
  its quantity from `stock_balances`. Every reader moved from `StockItem` to `ItemLocation`, so
  screens, forms, routes and exception subjects name settings; item creation (the item form, a
  second location, the demo, the load seed) makes settings, whose items a flush hook finds or
  makes by the DM-5 rules. The posting service no longer projects a quantity (`_project()` is
  gone; `record_days()` stays), and verification compares the balance with the movements and
  the daily totals. The Square push no longer stamps a sync time nothing read.
- Step 5 (migration `c8e2a4f6d1b3`, contract approved by C-65): exceptions about a stock row name
  its setting, then `stock_items` is dropped. `StockItem`, `SplitField` and the step-3 bridges
  are gone, and the export no longer lists the table. The downgrade rebuilds the table from
  settings, items and balances, each row with its setting's id.

**Verified**
- Step 4 full suite: 1,539 passed, 36 skipped (Postgres-only), 1 deselected. Step 5: migration
  and item tests 39 passed, 28 skipped, the step 5 test included (the rename, the drop, the
  rebuilt rows); full suite: 1,536 passed, 37 skipped (Postgres-only), 1 deselected, after
  the export test read the money columns from `item_locations.csv` (the export strips them by
  name, so cost and price on settings stay hidden from roles without costs). ruff and mypy clean.
- Seven tests set quantities by hand on stock rows; they open or count through the ledger now,
  as `tests/ledger_helpers.py` always asked. Retired, with reasons: the DM-6 backfill and T1.18
  catch-up tests that ran old migrations on today's schema (`test_migrations` covers both at
  their revisions), the projection's own drift test, and the legacy-column tests of
  `test_item_split`.

**Files changed**
- `app/models.py`, `app/catalog.py`, `app/ledger/{posting,verify}.py`, about thirty app modules
  (readers), `app/items.py`, `app/cli.py`, `load/business.py`, `app/exports.py`, migration
  `c8e2a4f6d1b3`, about fifty test files, `CLAUDE.md`, ADR-0042, ADR-0099, the ADR index, the
  task breakdown, the data migration roadmap.

**Open issues**
- Forms and routes still call the field `stock_item_id`; its values are setting ids. Renaming is
  cosmetic and left alone.

**Decisions for the owner**
- None.

---

## 2026-12-02 — T4.16 Contract migration: steps 2b and 3 (in progress)

**Implemented**
- Step 3 (migration `a3c7e1f5b9d2`, contract approved by C-65): `stock_batches`,
  `document_lines`, `product_identifiers`, `promotions`, `stock_aliases` and the frozen history
  `inventory_counts`, `inventory_events` and `alerts` name `item_location_id` instead of
  `stock_item_id`, filled through each stock row's setting (one to one, DM-5); their indexes and
  keys are rebuilt (RESTRICT), and the scoped layer takes their location from the setting. Code
  holding a stock row passes its `item_location_id`; `stock_of_setting()` and
  `settings_to_stock()` bridge back to stock rows for code still keyed by them (step 4 removes
  them). Receiving records a product-match correction by setting, so an untouched match is not
  logged as a change.
- Step 2b (migration `b5d9f3a7c2e4`): `item_locations` also holds the supplier as typed, the
  receive unit, the pack size and the last count time, as `SplitField`s on `StockItem` like
  step 2's five.

**Verified**
- Full suite: 1,543 passed, 36 skipped (Postgres-only), 1 deselected (the browser check);
  ruff and mypy clean. New: the step 2b migration test; the step 2 model test covers the four
  fields; the DR-24 test now refuses deleting a location setting with history.

**Files changed**
- `app/models.py`, `app/catalog.py`, `app/access/scoped.py`, `app/batches.py`, `app/items.py`,
  `app/ledger/posting.py`, `app/reports.py`, `app/waste.py`, `app/demo_business.py`, `app/cli.py`,
  `app/orchestration/{views,promotions,scanning,receiving}.py`, `app/web/{scanning,receiving}.py`,
  `app/web/templates/app/receiving_review.html`, migrations `a3c7e1f5b9d2` and `b5d9f3a7c2e4`,
  about ten test files, ADR-0099.

**Open issues**
- Step 4 (the readers, the projection) and step 5 (the drop) are next; the approach is in ADR-0099.

---

## 2026-11-29 — T4.16 Contract migration: steps 1 and 2 (in progress)

**Implemented**
- Step 1 (migration `d1f4a8c3e6b2`, contract approved by C-65): `users.tenant_id` and the legacy
  `tenants.plan` (with the `Plan` enum and its Postgres type) are gone. Users are created
  without a business (sign-up, invitations, the demo, the CLI, the load seed); verification and
  reset emails are logged against the person's first membership, or sent unlogged when they
  have none. The downgrade restores both columns nullable, from the first membership and Pro.
- Step 2 (migration `f2b6d8a4c1e9`, chained after T4.14's `e7a2c9d4b1f8`): `item_locations`
  gains `track_mode`, `cost_per_base_cents` (the mirror `set_cost()` keeps), `retail_per_base_cents`,
  `provider_variation_id` and `lead_time_days`, backfilled from each setting's stock item. On
  `StockItem` the five are `SplitField`s like name and reorder point: read from the setting,
  written to both, so every existing reader and writer already uses `item_locations`.

**Verified**
- `tests/test_migrations.py` +1 (step 2's backfill and downgrade from a database seeded before
  the item split), `tests/test_item_split.py` +1 (a new stock item's setting gets the fields; a
  change writes both). Accounts, email, team, deletion, export, isolation and billing suites:
  328 passed; item split, costs, catalog and migrations: 64 passed. Full suite: 1,509 passed with the migration and hotspot files run apart (one daily-totals test caught mid-edit by the T4.14 session passed on its own, 7 of 7; hotspots 4 of 4; migrations as above).
  ruff and mypy clean.

**Files changed**
- `app/models.py`, `app/catalog.py`, `app/web/accounts.py`, `app/web/auth.py`, `app/web/team.py`,
  `app/cli.py`, `app/demo_business.py`, `load/business.py`, migrations `d1f4a8c3e6b2` and
  `f2b6d8a4c1e9`, about 30 test files (users created without a business), `CLAUDE.md`, ADR-0099.

**Open issues**
- Steps 3 to 5 touch `app/ledger/*` and `app/counts.py`, held by the T4.14 session's daily
  movement summaries (PD-66) until it finishes.

---

## 2026-11-29 — Owner decisions; T4.13 axe in a real browser

**Decisions recorded**
- The owner confirmed the seven decisions already built as recommended: PD-55 → C-58, PD-56 →
  C-59, PD-57 → C-60, PD-58 → C-61, PD-59 → C-62, PD-60 → C-63, PD-63 → C-66.
- PD-61 → C-64: Playwright and axe-core approved as development dependencies.
- PD-62 → C-65: **the whole DM-16 contract before launch** ("(A) Full contract now"), not the
  recommended (B). T4.16 grows from S to a refactor of every reader of `stock_items` and
  `qty_base`; it waits for the T4.14 hotspot fixes, which hold the same files.

**Implemented (T4.13)**
- `playwright` and `axe-playwright-python` (bundles axe-core; pinned 0.1.8) in the dev group,
  locked with uv (installed into the scratchpad: uv is not on this computer's PATH). The image
  exports `--no-dev`, so nothing ships.
- `tests/test_browser_accessibility.py` (ADR-0098): the app on a local port over the test
  database; an Owner, then an Employee, signed in through `/login`; every GET page the route
  table has, run through axe's WCAG 2.0/2.1 A and AA rules. Marked `browser`, deselected by
  default; a CI job of its own installs Chromium and runs it.
- The first run failed every page on `color-contrast`, twice, both in `base.html`: the header
  nav's link colour outranked `.btn` (grey on the accent, 1.11:1, the "Start free" button), and
  `.notice a { color: inherit }` put ink on the accent (3.62:1, the two-step prompt's "Turn it
  on"). Buttons now keep their colours in both places, hover included (about 4.8:1).

**Verified**
- The browser test passes for both people; the default run reports it as deselected, not
  skipped; `tests/test_accessibility.py` still passes. Seen in the app: "Start free" reads white
  on the accent.

**Files changed**
- `pyproject.toml`, `uv.lock`, `.github/workflows/ci.yml`, `tests/test_browser_accessibility.py`,
  `app/web/templates/base.html`, ADR-0098 and its index, `PRODUCT_DECISIONS.md`,
  `DEVELOPMENT_TASK_BREAKDOWN.md`, `CLAUDE.md`, `NEEDS-YOU.md`.

**Open issues**
- The manual keyboard and screen-reader pass (owner, NEEDS-YOU 3c); the new CI job added to
  the required checks (owner).

---

## 2026-11-29 — T4.14: daily movement totals (PD-66 → C-67, ADR-0100)

**Implemented**
- Owner: "Yes, build them" (PD-66 option A, now C-67).
- **The table:** `movement_days` is a ledger projection: one row per location, item, business
  day, movement type (a reversal under the type it undid) and expired flag. Each row holds the
  movement count, the quantity × 10,000 (exact sums in SQL), the per-movement rounded cents split
  by sign, and how many had no cost.
- **Upkeep:** `post_transaction()` keeps it through `daily.record()`, under the same balance
  locks.
- **Rebuild:** `daily.rebuild()` recomputes it from the movements. The location form runs it when
  a time zone or cutoff changes.
- **Verify:** the nightly job checks Σ daily totals = Σ movements per item (`balance_drift`,
  reported, never corrected).
- **Migration:** e7a2c9d4b1f8 creates the table and backfills it with SQL.
- **Readers moved:**
  - Consumption, variance, expiry losses and cost of sales read `daily.totals()`: one read per
    page, and the transforms take `Total` as well as `Moved`.
  - Count-based usage, in the reports and in reorder (`counted_period()` → `around_counts()`),
    reads movements only on count days, for the items counted twice. Count days come from the
    totals and the session lines. The days between are summed by type from the totals.
  - Opening balances are `balances_before_days()`. `history.balances_before()` is removed.
  - Velocity reads closed days from the totals and today from the movements.
- **Found by measuring, fixed:**
  - Index `inventory_movements (tenant_id, location_id, occurred_at)`: every location-window read
    scanned the location's whole history.
  - Index `sales_transactions (tenant_id, sales_source_id, source_reference)`: every consumption
    scanned all the business's sales to find a sale's revisions.
  - `id IN (...)` lookups of reversed movements scanned the tenant's ledger on SQLite. The type
    is now taken from the session at posting and joined when reading.
  - `daily_sales()` reads columns in one query: 5,700 queries for a week before.
  - The dashboard reads stock views once.

**Verified**
- On the full seed (one A-03 business, 90 days, 660,034 movements, SQLite, in-process, best of
  three):

  | Screen | Before | Now |
  |---|---|---|
  | 90-day report | 144 s, on a third of the data | 1.7 s |
  | Dashboard | 4.8 s | 0.61 s |
  | 1,000-line count | 1.4 s | 0.17-0.21 s |
  | Every other screen | | under 0.3 s |

- Upkeep costs nothing measurable: 83 against 84 ms per sale reposted. Posting overall went from
  about 110 to 84 ms with the sales index. The migration of that database, backfill included,
  took about 11 s.
- `tests/test_daily_totals.py` (7, new): upkeep equals a rebuild; the migration backfill equals
  upkeep; every period figure and count-based usage equals reading every movement (expired waste
  and its void, short and over counts, an uncosted item, two count days); velocity matches; a
  time-zone change moves the days; verify reports a corrupted day; count usage reads one day at
  a time.
- `tests/test_hotspots.py` was updated: the report reads its totals once, and the dashboard its
  velocity once.
- The 42 affected modules: 621 passed, 32 skipped (Postgres-only migration cases). ruff, mypy
  (205 files) and `check_docs.py` are clean.

**Files changed**
- `app/ledger/daily.py` (new), `app/ledger/posting.py`, `app/ledger/history.py`,
  `app/ledger/verify.py`, `app/transform/analytics.py`, `app/transform/ledger.py`,
  `app/models.py`, `migrations/versions/e7a2c9d4b1f8_movement_days.py`, `app/reports.py`,
  `app/counts.py`, `app/reorder.py`, `app/orchestration/views.py`,
  `app/orchestration/alerts.py`, `app/web/dashboard.py`, `app/web/locations.py`, `app/sales.py`,
  `app/exports.py`, `tests/test_daily_totals.py`, `tests/test_hotspots.py`, ADR-0100 and its
  index, `PRODUCT_DECISIONS.md` (PD-66 → C-67), `docs/LOAD_TEST.md`,
  `DEVELOPMENT_TASK_BREAKDOWN.md`, `CLAUDE.md`, `NEEDS-YOU.md`.

**Open issues**
- The recorded run on Postgres (compose replica or T4.09's staging), driven over HTTP.
- The usage page (`app/usage.py`) still reads movements, because it splits by source. It is not
  on PERF-01's list.
- Coordinated with the T4.16 session: its migrations chain after e7a2c9d4b1f8, and ADR-0099's
  step 4 leaves the upkeep alone, since it reads `stock_balances` only.

**Decisions for the owner**
- PD-65 (OPEN): the request profile for the recorded run.

---

## 2026-11-29 — T4.14: hotspot fixes (in progress)

**Implemented**
- Owner: "fix the hotspots". Every fix was measured on a snapshot of the full-size seed: one
  business at A-03's maximum after 29 days, about 210,000 movements. HEAD was run from a
  temporary worktree against the working tree, on identical copies of the database:

  | Screen | Before | After |
  |---|---|---|
  | 90-day report | 144 s | 16.6 s |
  | Dashboard | 4.8 s | 1.3 s |
  | 1,000-line count | 1.4 s | 0.31 s |

- `app/ledger/history.py`: `item_moves()` reads plain columns and takes an optional type
  filter (reversals follow their original type). `balances_before()` is the balance projection
  less what moved since; given the window's movements, it reads only what came after the window.
- `app/reports.py`: `period_ledger()` reads a period once, and consumption, variance, expiry,
  cost of sales and count usage take it as `ledger=`. Cost of sales reuses the page's
  consumption figures and reads sale-line columns in one join. Receiving lines are eager-loaded,
  expired batches are filtered in SQL, and margins come from one batched costing.
- `app/recipes.py`: `effective_versions()` reads versions and lines in two queries;
  `sizes_with_recipe()` and `ingredients_in_effect()` use it. `app/costing.py`:
  `costs_of_sizes()` makes one `unit_costs()` call over every item used, and prepared items and
  `recipes_using()` read their versions in a batch.
- `app/sales.py`: `unmapped_units()` reads only the lines with no size, as two columns. It was
  3.8 s of a Connected business's dashboard.
- The dashboard works out velocity once, for the rows, the alerts (`proposals_for(...,
  velocity=)`) and expiry. Usage reads only usage movements. The count screen eager-loads
  packages (1,000 queries before), and the waste screen products.
- The other session's `reads_once()` session memo for the same hotspot was removed in favour of
  the explicit `ledger=` (it handed the work over).

**Verified**
- `tests/test_hotspots.py` (6, new): opening balances match summing all history, with and
  without the window's movements; the type filter matches filtering afterwards; batched
  versions and size costs match one at a time; the report page reads its window once and the
  dashboard its velocity once.
- The 35 affected modules, after the last change: 536 passed, 1 skipped. They cover reports,
  reorder, usage, dashboard, costing, recipes, counts, waste, expiry, alerts, health,
  promotions, sales status, mappings, ingestion, consumption, isolation, standalone, the demo
  build, accessibility, and the load and hotspot tests. One join defect, a missing
  `select_from`, was found on the way and fixed. ruff and mypy are clean on 204 files, and
  `check_docs.py` is clean.

**Files changed**
- `app/ledger/history.py`, `app/reports.py`, `app/web/reports.py`, `app/recipes.py`,
  `app/costing.py`, `app/sales.py`, `app/counts.py`, `app/reorder.py`, `app/web/dashboard.py`,
  `app/web/waste.py`, `app/orchestration/alerts.py`, `app/orchestration/dashboard.py`,
  `app/orchestration/views.py`, `tests/test_hotspots.py`, `docs/LOAD_TEST.md`, ADR-0097,
  `DEVELOPMENT_TASK_BREAKDOWN.md`, `PRODUCT_DECISIONS.md`, `CLAUDE.md`, `NEEDS-YOU.md`.

**Open issues**
- The 90-day report still reads every movement in the period: about 640,000 for a full
  business over 90 days. It misses PERF-03 at headroom until PD-66 is decided.
- The full-size seed is still running on SQLite. The recorded Postgres run is still to do.

**Decisions for the owner**
- PD-66 (OPEN): daily movement summaries (recommended), a background report for long ranges,
  or accept the deviation for launch.

---

## 2026-11-29 — T4.14: load test scripts (in progress)

**Implemented**
- `load/` (ADR-0097), built ahead of T4.09, since the scripts need no host.
  - `load/profile.py` holds A-03's sizes, the p95 targets, PD-65's proposed request profile, and
    the nearest-rank scoring.
  - `load/business.py` and `load/seed.py` build *full* businesses (1,000 items, 15 people, 150
    products in two sizes with five-line recipes, 90 days of 1,500 Square order lines a day)
    through the real services, plus *light* ones up to the business count. The orders come from
    the simulated Square, registered inside the seed process only, and are read by the real
    ingestion and consumed by the real jobs. The first sale makes Square the source of record,
    so no cutover is needed (a cutover reaches back only 30 days). Deliveries, weekly category
    counts and waste run on their days. Each business ends with an open full count, a draft
    delivery and its connection let go. The seed refuses production and a configured email or
    Stripe account, writes a manifest, and measures the job runner's consumption rate for the
    first and last week of history (PERF-04).
  - `load/run.py` drives the screens. Virtual users sign in through `/login` as seeded people and
    open their role's screens with think time; a webhook sender posts signed events at the peak
    order rate. Requests are scored per target on full businesses after the ramp, and the results
    are written as JSON and Markdown.
- `docs/LOAD_TEST.md`: the procedure for the recorded run on the compose replica, the local
  results, and the hotspots found.

**Verified**
- `tests/test_load.py` (9 tests):
  - a small business built through the seed adds up: people, items, one sale per order, at
    least five movements a sale, the ledger verifies clean, a count and a delivery ready,
    Square let go;
  - every screen the driver opens loads for Managers and Employees of a full and a light
    business;
  - a wrong password stops the run;
  - the driver's webhook signature matches Square's, and a short threaded drive with webhooks
    scores and reports;
  - the profile numbers, the verdicts, and the seed's refusals.
- Ran on this computer's SQLite: two seeds and a 40 s drive against uvicorn, with no errors;
  results in `docs/LOAD_TEST.md`.
- Profiled the 90-day report and the dashboard: `item_moves()` is re-read for each report
  section and for velocity, and margin costing lazy-loads per size.
- ruff and mypy clean (`load` added to mypy's paths); `scripts/check_docs.py` clean.

**Files changed**
- `load/__init__.py`, `load/profile.py`, `load/business.py`, `load/seed.py`, `load/run.py`,
  `tests/test_load.py`, `pyproject.toml` (mypy paths), `app/providers/simulated.py`
  (docstring), `docs/LOAD_TEST.md`, ADR-0097 and its index, `TESTING_AND_QUALITY_STRATEGY.md`,
  `DEVELOPMENT_TASK_BREAKDOWN.md`, `PRODUCT_DECISIONS.md`, `CLAUDE.md`, `NEEDS-YOU.md`.

**Open issues**
- The hotspots are not fixed yet. A full business has about 50 times the small business's
  movements, so the 90-day report and the dashboard will miss PERF-03 and PERF-02 until they are.
- The recorded run needs Postgres: Docker Desktop for the compose replica, or T4.09's staging.

**Decisions for the owner**
- PD-65 (OPEN): the request profile that counts as design headroom.

**Next task**
- T4.14 hotspot fixes (read the movement window once and aggregate in SQL; batch recipe
  costing), then the recorded run on Postgres.

---

## 2026-11-29 — T4.06 fix: a deleted business's files that no table names

**Implemented**
- Found in T0.09 part 2: item import CSVs (`<tenant>/imports/items-*.csv`) have no table, so
  deleting a business left them on every storage backend, against SAAS-D-05 and the privacy
  draft's "everything it holds is erased".
- Each storage backend can delete a folder of keys (`delete_prefix()`): a directory on disk, a
  bucket a listing page at a time, `stored_files` rows by literal prefix. It refuses anything that
  is not one folder ("", "/", "3", "../"), so it can never empty the store.
- The deletion job, after the files its rows name, deletes everything under the business's
  folders, `<id>/` and `exports/<id>/` (`file_prefixes()`); a repeat finds nothing.

**Verified**
- `tests/test_storage.py` (+10): each backend removes only its folder (a neighbour `30/` and
  `exports/3/` kept when deleting `3/`), a bucket followed across listing pages, a database
  underscore taken literally, the refusals. `tests/test_deletion.py` (+1): an item import CSV
  and an export without a row are erased; a business whose id starts with the same digit keeps
  its file. With the file store, export and item import suites: 57 passed. ruff, mypy clean.

**Files changed**
- `app/storage.py`, `app/deletion.py`, `tests/test_storage.py`, `tests/test_deletion.py`,
  ADR-0093, `CLAUDE.md`.

**Decisions for the owner**
- None.

---

## 2026-11-29 — The demo guide; ADR-0096 accepted

**Implemented**
- Owner: "approve ADR-0096" (accepted) and "document how to use the two demo's step by step,
  explain what each of the feature accomplishes and how they help or contribute to the owner's
  convenience and/or efficiency". `docs/DEMO.md` is now that guide: setup, Juniper Café
  (Standalone) in eleven steps, Rosewood Coffee (Complete, Square) in nine, each step's clicks,
  what it does and what it gives the café owner, and a reference table of every feature.
- Seed: shelf prices for what is sold as it is (croissants, bagels, cookies, muffins), so
  Promotions can price a markdown; counted quantities written as plain digits (a count showed
  "1.01E+3 each").

**Verified**
- Every click path and label in the guide checked in the running demo as Lena, Maya and Sam
  (Today screen, waste and production forms, counts, Reorder, Promotions, Reports, Settings,
  Locations, Square connection, mapping). `tests/test_demo_business.py` (8); rebuilt demo has no
  scientific notation in counts; `scripts/check_docs.py`.

**Files changed**
- `docs/DEMO.md`, `app/demo_business.py`, ADR-0096 and the ADR index.

**Decisions for the owner**
- None open.

**Next task**
- Stage 4's remaining tasks wait on the owner (C-56, PD-61, PD-62, the legal text, real
  invoices).

---

## 2026-11-28 — Local times (C-57); the demo shows Complete on Square and Standalone

**Implemented**
- Owner: "show local times instead of UTC" (PD-64 → C-57). A `local` template filter
  (`app/web/templating.py`, rule `local_time()` in `app/transform/business_days.py`) shows every
  instant in the business's zone with its short name; `require_org()` sets the zone per request
  from `business_zone()` (`app/zones.py`, the first location's); the export and deletion emails
  pass `tz`. About forty instants in twenty-one templates and four emails converted; calendar
  dates untouched; the founder console keeps UTC.
- Owner: "is the demo linked to a Square account? I need to show that workflow as well, both
  the Standalone and the Complete". It was not. Now `app/demo_business.py` builds two businesses:
  Rosewood Coffee (Complete) moves Main Street from hand entry to Square on a Tuesday two weeks
  ago through the real path (connect, catalog read, tracking, mappings, `switch()`), then about
  3,000 Square orders are read by `ingest_orders()` and consumed, with modifiers, two refunds,
  daily reconciliation and a new item left unmapped; Juniper Café (Standalone) is one location
  entered by hand. Square is `app/providers/simulated.py` (ADR-0096), a `PosAdapter` over a JSON
  file, registered only by `scripts/demo.py` and the demo's test. The launcher serves a demo
  register on the next port that rings up live Square orders (read within a minute), uses its
  own encryption key, and "Connect Square" completes offline against a spare merchant.

**Verified**
- `tests/test_local_times.py` (5): the rule with daylight saving, both filters, the business zone,
  the exceptions page in New York time. The page suites with them: 1,507 passed, 34 skipped.
- `tests/test_demo_business.py` (8, three weeks with the last on Square): plans and people, Main
  Street's sales by hand then from Square, every workflow, no drift or negative stock or failed
  job, the intended exceptions and none of the failure ones, a live order read by the job.
- The full demo builds in about 3½ minutes; both ledgers verify; in the browser the connection,
  mapping and dashboard pages read in EST, a register sale was read about a minute later and
  posted to the ledger, Juniper reads Vontry Standalone and connected Square offline.

**Files changed**
- `app/zones.py`, `app/transform/business_days.py`, `app/web/templating.py`, `app/notify/email.py`,
  `app/security.py`, `app/exports.py`, `app/deletion.py`, 21 page and 4 email templates,
  `app/providers/simulated.py`, `app/demo_business.py`, `scripts/demo.py`, `docs/DEMO.md`,
  `docs/adr/0096-simulated-square-for-the-customer-demo.md` and the index,
  `tests/test_local_times.py`, `tests/test_demo_business.py`, `PRODUCT_DECISIONS.md` (C-57),
  `CLAUDE.md`, `NEEDS-YOU.md`.

**Open issues**
- A business with locations in two zones reads every instant in its first location's zone.
- `recipe.html` and `recipe_apply.html` already showed the location's time, without the zone's
  name; left as they were.

**Decisions for the owner**
- ADR-0096, a simulated Square that only the demo registers: accepted 2026-11-29 (owner:
  "approve ADR-0096").

**Next task**
- Stage 4's remaining tasks wait on the owner (C-56, PD-61, PD-62, the legal text, real
  invoices).

---

## 2026-11-28 — The customer demo (owner request) and a reorder fix

**Implemented**
- Owner: "I need a simulated demo so that I can show to customers. Production quality but not
  production level". `app/demo_business.py` builds Rosewood Coffee (two locations, a team of
  four, 38 items, 5 suppliers, 15 products with recipes, 8 weeks) through the real services only:
  deliveries posted per supplier day, production runs, hand-entered daily sales, waste, staff
  usage, weekly counts, expired lots disposed, a recipe version, a supplier price rise, a short
  delivery, a seasonal item without a cost, Thanksgiving closed. `scripts/demo.py` builds it into
  `var/demo.db` once a day and serves it with email, Stripe and Sentry forced off (it refuses to
  run if they are still set). How to run and present it: `docs/DEMO.md`.
- `start_receiving()` takes `now`, like `post_receiving()`, so a delivery's start time can be
  given.
- Fix found by the demo: reorder treated a hand-entry location's day marked closed (or confirmed
  without sales) as missing sales, so one holiday switched its suggestions to count-based use.
  `_complete()` in `app/reorder.py` now counts marked days as accounted for (C-54).

**Verified**
- The demo builds in about 45 s; no ledger drift (`drifts()`), nothing below zero, no failed
  jobs; 11 open exceptions, each one of the intended stories. Every `/app` page answers 200 as
  the Owner; the Employee's phone view shows one location and no money.
- `tests/test_demo_business.py` (6, a three-week build) and a reorder test for a closed day.
  With the receiving, ledger-writer, cost, scoped-access, standalone, brand, team, product,
  recipe and file-store suites; ruff and mypy clean.

**Files changed**
- `app/demo_business.py`, `scripts/demo.py`, `docs/DEMO.md`, `app/receivings.py`,
  `app/reorder.py`, `tests/test_demo_business.py`, `tests/test_reorder.py`, `NEEDS-YOU.md`,
  `CLAUDE.md`, `PRODUCT_DECISIONS.md` (PD-64).

**Open issues**
- The legacy `python -m app.cli demo` seed stays: five test files build on it.
- The Owner's two-step sign-in prompt shows on every page of the demo, as for every Owner.

**Decisions for the owner**
- PD-64: show times in each location's zone instead of UTC.

**Next task**
- Stage 4's remaining tasks wait on the owner (C-56, PD-61, PD-62, the legal text, real
  invoices).

---

## 2026-11-27 — T0.09 part 2: kept files in Postgres, invoice photos deleted on time (ADR-0024)

**Implemented**
- `STORAGE_BACKEND=database`: `DatabaseStorage` (`app/storage.py`) keeps files in a new
  `stored_files` table by storage key, so the web service and the scheduler see the same invoice
  photos, imported CSVs and data exports, and point-in-time backups keep them. Each call is its
  own short transaction, as a disk or bucket write is. `render.yaml` uses it for both services;
  `local` and `s3` are unchanged, and development keeps `local`.
- C-48: `expire_invoice_photos` (scheduler, hourly at :45) deletes a photo 7 days after its
  delivery was received (`applied_at`), or 30 days after upload if never received (PD-63), and
  sets `documents.photo_deleted_at`; the rule is `app/transform/photos.py`. A deleted photo:
  the review page says it is no longer kept and hides "Read it again", its image route answers
  404, re-reading refuses, the export leaves it out (README says why) instead of listing it as
  missing, and the same photo uploaded again is a new document unless its delivery was received.
- Migration `b8e3f1a6c2d9` (additive): `stored_files`, `documents.photo_deleted_at`.

**Verified**
- `tests/test_file_store.py` (12): round trip, replace, idempotent delete, unreachable database,
  settings, an upload read back by another session, both keeping times to the minute, the
  scheduled sweep, re-read refused, uploading again, the export, the review page and image route
  on the database store. With the storage, migrations, exports, deletion, receiving, deployment,
  scoped-access, isolation and monitoring suites: 241 passed, 26 skipped (Postgres-only), on
  SQLite; ruff and mypy clean; `scripts/check_docs.py`. Not run on Postgres locally (CI does).

**Files changed**
- `app/storage.py`, `app/config.py`, `app/models.py`, `app/access/system.py`,
  `app/orchestration/receiving.py`, `app/orchestration/scheduler.py`, `app/web/receiving.py`,
  `app/web/templates/app/receiving_review.html`, `app/exports.py`, `app/transform/photos.py`,
  `migrations/versions/b8e3f1a6c2d9_stored_files.py`, `tests/test_file_store.py`, `render.yaml`,
  `.env.example`, ADR-0024, `PRODUCT_DECISIONS.md` (PD-63), the task index.

**Open issues**
- Found, not changed: item import files (`app/item_import.py`, `<tenant>/imports/items-*.csv`)
  have no table, so `app/deletion.py`'s `_files()` never deletes them when a business is erased,
  on any storage backend.
- T0.09's Blueprint and acceptance checks wait for C-56.

**Decisions for the owner**
- PD-63: an invoice photo whose delivery is never received is deleted 30 days after upload.

**Next task**
- The owner's choice; production waits for C-56.

---

## 2026-11-27 — T4.09 Production environment: deferred (docs only)

**Implemented**
- Nothing built. The owner deferred production hosting until a first customer is lined up
  (C-56): no Render account and no monthly cost before then.

**Found (for when it resumes)**
- `render.yaml` defines staging only. Production's web, scheduler and database (plans,
  `diskSizeGB`, `domains: [vontry.app]`, `APP_BASE_URL=https://vontry.app`) are still to add,
  beside the staging C-52 requires.
- ADR-0024's database file store blocks any Render deploy, and for more than photos. A Render
  disk belongs to one service, so with `STORAGE_BACKEND=local` the scheduler and the web
  service see different disks: an export built by the `export_data` job (`app/exports.py:218`)
  cannot be downloaded (`app/web/exports.py:91`), invoice photos and imported CSVs are written
  by one process and read by the other, and every deploy empties both disks. The store has to
  hold every `get_storage()` key, not only photos.
- Render's prices on 2026-11-27: workspace Hobby $0 (point-in-time recovery 3 days, logs
  7 days, 2 custom domains) or Pro $25 (7 days, 14 days, 15 domains); web or worker
  `0.5c-512mb` $7, `1c-2g` $25; Postgres `0.1c-256mb` $6, `0.5c-1g` $19, storage $0.30 per GB.
  Proposed: production web `1c-2g`, scheduler `0.5c-512mb`, Postgres `0.5c-1g` with 10 GB;
  staging the smallest of each. About $100 a month on Pro, $75 on Hobby.
- A point-in-time restore on Render creates a new database instance, never in place, at least
  10 minutes back. The drill: restore, compare row counts per table, delete the copy.
- DNS at Cloudflare: CNAME `@` and `www` to the web service's `onrender.com` name, "DNS only"
  until Render shows the certificates issued, SSL/TLS "Full", no AAAA records. The Resend and
  Email Routing records stay as they are.
- Lead time: a customer cannot start until staging has passed C-52's list and production has
  passed the restore drill and the real-inbox check; allow for it when lining one up.

**Verified**
- `python scripts/check_docs.py`.

**Files changed**
- `docs/product/PRODUCT_DECISIONS.md` (C-56), `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md`,
  `NEEDS-YOU.md`, `docs/EXECUTION-LOG.md`.

**Decisions for the owner**
- None open: C-56 records the deferral.

**Next task**
- ADR-0024's file store (T0.09's part 2) can be built now at no cost; production waits for C-56.

---

## 2026-11-27 — T4.12 Legal and support pages (the app's part)

**Implemented**
- `/subprocessors` (SAAS-D-06): the outside services that handle a business's data, what each
  does, what it handles, where and when, from one list in `app/web/marketing.py`: Render
  (hosting), Resend (email), Sentry (errors), Stripe (payments), Anthropic (reading uploaded
  photos), Square (only if connected), Cloudflare (DNS and support mail forwarding).
- `/support`: the support address, never to send a password or code, what an Owner does
  themselves (plan, export, two-step sign-in, deletion), support access read-only and recorded
  (PD-60), security reports.
- Footers (app pages and the landing page) link Terms, Privacy, Sub-processors and Support; sign-up
  says that creating a workspace accepts the Terms and the Privacy Policy, linking both.
- The drafts' statements of fact now match the product: no write-back to the POS (both said it
  could write counts back; C-34 says never); what is read from Square (locations, catalog,
  orders, refunds; no counts); retention as built (the deletion window, 90 days read-only, Owners
  told, subscribing again stops it) instead of "within 30 days"; export, two-step sign-in and
  support access; the trial and grace in the terms. The numbers come from the settings that act.
  Legal wording, the setup-fee sentence and the liability cap are untouched: the owner's.

**Verified**
- `tests/test_legal_pages.py` (7): every footer link opens signed out on `/`, `/pricing` and
  `/login`; sign-up links both policies; the list names every outside service; the policies say
  the POS is never changed and carry the settings' numbers; support's password warning. With the
  permission, headers, brand, web, accessibility and lifecycle suites: 71 passed. Seen in the app.

**Files changed**
- `app/web/marketing.py`, `app/web/templates/marketing/{privacy,terms,subprocessors,support,landing}.html`,
  `app/web/templates/base.html`, `app/web/templates/auth/signup.html`,
  `tests/test_legal_pages.py`, `tests/test_permissions.py`, `NEEDS-YOU.md`.

**Open issues**
- C-48's photo deletion was not built when this was written; it was built the same day (T0.09
  part 2, the entry above). On 2026-11-29 the privacy draft took its numbers from the
  sweep's own rule (`app/transform/photos.py`), PD-63's 30 days for a delivery never received
  included, with a test.
- The owner's legal text and review, the business terms, and the host confirmed at T4.09
  (NEEDS-YOU 3e).

**Decisions for the owner**
- None new.

---

## 2026-11-27 — T4.04 Stripe test-mode lifecycle run

**Run** (this computer: the app on localhost:8000 with a fresh database and email off; the
owner's `stripe listen` forwarding the eight handled events; the Stripe sandbox, account API
version 2026-04-22.dahlia, stripe-python 16.1 pinned to 2026-10-28.endive; prices
`price_1UgQkV…` Standalone and `price_1UgQk7…` Complete, $99.00 a month each, set with
`app.cli plans`)
- **Checkout → active** (AC-SAAS-05): Standalone signup, then Stripe checkout with 4242: "29 days
  free, then $99.00 per month starting December 27, 2026", the trial kept (C-44); the app:
  standalone, trialing, full access, renews 27 Dec 2026.
- **Renewal**, on a second business whose Stripe customer is on a test clock: past the trial,
  $99.00 paid (`subscription_cycle`), the app active to 27 Jan 2027; a month on, paid again,
  active to 27 Feb 2027.
- **Failed payment → grace → read-only**: a card that always declines, the clock to the next
  billing date: Stripe `past_due`; the app past due, full access on day 6 of the 7-day grace,
  read-only after it (computed from `past_due_since` at those moments, not waited for). Stripe's
  nine attempts then failed and it cancelled: the app cancelled and read-only; adding a location
  refused with "Not on your plan" (402), everything still readable.
- **Plan switch**: through the API first (Stripe prorated −$98.96 / +$98.96, the app's plan
  Complete), then in the Customer Portal once the owner allowed it: Standalone → Complete, $0.00
  due today, the app's plan Complete.
- **Cancel in the portal**, at the period's end (the owner's setting): Stripe keeps the
  subscription active with `cancel_at` 27 Dec 2026; the app keeps full access and says
  "Cancelled: ends 27 Dec 2026, with nothing more to pay." (after defect 7).
- **Cancel → resubscribe**: cancelled → read-only; subscribed again from `/pricing` through
  checkout at $99.00 (no second trial) → active, full access; every row of the business as before
  (12 tables, the item with its 12 on hand) plus 4 audit events for the billing changes.
- **AC-SAAS-06** with real signed events from the run, sent again: duplicates of the new
  subscription's created, checkout and invoice events changed nothing; the old subscription's
  update, cancellation and invoice, arriving after the resubscribe, were dropped as stale; the
  cancellation and Stripe's last failed retry, in the order they had arrived, twice each, left the
  business cancelled.

**Defects found and fixed** (each with a test)
1. stripe-python 15+ objects are not dicts: setting a plan's price, reading a subscription back
   and every webhook failed. Objects go through `plain()`; the webhook reads its verified payload
   as JSON.
2. Period dates: since Stripe API 2025-03-31 they are on the subscription item, and an invoice's
   own period is when it was made, so "Renews" showed today. Read from the item and the invoice
   lines.
3. Same-second order: `checkout.session.completed` after the subscription's own event turned a
   trial into active, wiped its period, and made the subscription's events stale. The session now
   leaves an applied subscription alone and makes nothing stale.
4. A signed-in business could not pay: `/pricing`, where the plan page, settings and the
   ended-subscription banner send people, offered only sign-up links. An Owner now chooses there.
5. A cancelled subscription came back as past due: Stripe's last failed retry arrives in the same
   second as the cancellation, after it, and started a new 7-day grace of full access. Invoice
   events no longer touch an ended subscription or another subscription's account.
6. Stripe out of reach (the network dropped mid-run) gave a bare 500 at checkout; checkout and
   the portal now answer 503 "Stripe could not be reached just now. Try again in a minute."
7. A subscription cancelled in the portal still said "Renews 27 Dec 2026": the app kept no end
   date. `tenants.subscription_ends_at` (additive migration `c4d2e7f9a1b5`) comes from Stripe's
   `cancel_at` (or `cancel_at_period_end`) and clears on resuming; the plan and settings pages
   say when it ends, and "Renews" shows only for an active subscription.

**Verified**
- `tests/test_billing.py` (10 new), `tests/test_plan_follows.py`; the billing, lifecycle, audit,
  deletion, standalone and subscription-page suites: 88 passed; the pricing-page suites: 104
  passed; after defect 7, billing, plan page, lifecycle and migrations: 78 passed (Postgres
  variants in CI). ruff and mypy clean.

**Files changed**
- `app/billing.py`, `app/web/billing.py`, `app/web/marketing.py`, `app/models.py`,
  `app/orchestration/stripe_events.py`, `app/web/templates/marketing/pricing.html`,
  `app/web/templates/app/subscription.html`, `app/web/templates/app/settings.html`,
  `migrations/versions/c4d2e7f9a1b5_subscription_ends_at.py`, `tests/test_billing.py`,
  `tests/test_plan_follows.py`, `NEEDS-YOU.md`.

**Open issues**
- The portal shows Complete as "$99.00 / month": a unit label ("location") on its Stripe price
  would read per location. After a business without a POS switches to Complete, the plan page
  says "Billed for 1 location taking sales from a POS" while none does (the minimum of one):
  wording to settle with the copy review.
- The portal's cancellation survey is Stripe's default; the owner edits it later.
- The production webhook endpoint subscribes to the same eight events (NEEDS-YOU 6).
- Repeated on staging before production (C-52), with T4.09.
- The run's test clock, customers and subscriptions stay in the sandbox; they can be deleted there.

**Decisions for the owner**
- None.

---

## 2026-11-27 — T4.16 Contract migration: scope finding before building

**Found**
- The owner approved DM-16 ("Approve DM-16"). Before writing the migration, the readers were
  measured: the `stock_items` compatibility layer is still the row the app works with
  (130 `StockItem` references in 30 app files and 50 test files; 8 tables reference it), and
  `qty_base`, the ledger's projection (ADR-0042), is read in 272 places and 27 templates.
  `users.tenant_id` has a few readers (account emails, user creation).
- T4.16 is sized S on the premise that no reader remains. Removing `stock_items` and
  `qty_base` would rewrite most screens, the posting projection and half the tests: a refactor
  of its own, not a contract step. Nothing was changed.

**Decisions for the owner**
- PD-62 (OPEN): how much of DM-16 before launch; recommended (B): drop `users.tenant_id` and the
  legacy `tenants.plan` now, keep `stock_items` as the per-location row with `qty_base` as the
  ledger's projection, and size the rest for R1.1.

---

## 2026-11-27 — T4.10 Monitoring and alerting (the app's part)

**Implemented**
- Integrity figures per live business (OBS-05, ADR-0095): last successful POS sync, webhook
  events waiting over 15 minutes, dead jobs, open ledger drift, invoices read in 24 hours;
  OBS-06 thresholds (no successful sync for 2 hours when connected, any dead job, any drift) on
  `/founder/health`, problems first.
- An hourly email to the founders with the businesses crossing a threshold; the same list is not
  resent within 24 hours, a changed one goes out at the next hour (`founder_alerts`). Platform
  email writes no per-business log row.
- The scheduler's heartbeat every minute (`heartbeats`); `/readyz` reports `scheduler: ok, stale
  or never` without failing readiness.
- Migration `a7c1d5e9b3f4` (additive).

**Verified**
- `tests/test_monitoring.py` (5) and `tests/test_integrity_rules.py` (5): the figures for a
  troubled business, founders told once until the list changes or a day passes, readiness
  showing the heartbeat without failing, the health page for the founder only.
- One full suite over T4.07, T4.13 and T4.10 together (SQLite): 1465 passed, 1 failed, 34
  skipped. The failure was `tests/test_deployment.py` pinning the old `/readyz` body; it now
  expects the heartbeat field, and the deployment tests pass (22).

**Open issues**
- Sentry alert rule, uptime monitor with phone alerts (owner, NEEDS-YOU 3d); backup-failure
  alerts arrive with T4.09's backups.

---

## 2026-11-27 — T4.13 Accessibility review and fixes (automated part)

**Implemented**
- `tests/test_accessibility.py`: every HTML page an Owner sees (49+, through the isolation
  suite's routes and ids) and every page an Employee sees, rendered for a business with one of
  everything, is checked for a page language, one page heading, a name for every form field,
  button and link, alt text on images, unique ids, and words on every status pill (UX-06). It
  needs no browser.
- The 14 problems it found are fixed: unlabelled fields in the dashboard's quick count, the
  receiving review's line rows, the exception dismiss reason, the adjustment override reason and
  the supplier item rows (now wrapped in their labels); and the footer's support link, blanked on
  the business-settings pages because their own `settings` hid the public one (now `public`).
- UX-03: on a touch screen, buttons, fields and selects are at least 44px tall.

**Verified**
- The audit passes for Owner and Employee; its checker flags each kind of problem on a bad page
  and none on a good one.

**Open issues**
- axe in a browser needs Playwright and axe-core as new dependencies (PD-61).
- The manual keyboard and screen-reader pass on Employee workflows (NEEDS-YOU 3c).

**Decisions for the owner**
- PD-61 (OPEN): approve Playwright with axe-core as development dependencies.

---

## 2026-11-27 — T4.07 Founder console and audited support access

**Implemented**
- The founder console (`/founder`, ADR-0094): only an account listed in `FOUNDER_EMAILS`, active,
  with two-step sign-in, and only after a fresh code on `/founder/verify` (throttled), open on
  that session for 30 minutes; everyone else gets 404. Find a business by name, id or a member's
  email; see its plan and status, locations, recent jobs and sync runs, open sync and job
  failures and past support visits; run a dead job again.
- Support access (`app/support.py`): with a reason, for 5 to 60 minutes, the founder's session
  acts inside the business through `require_org()`, read-only (PD-60), with a banner and a Leave
  button; it ends at its time by itself. Entering, leaving, the time limit and a job run again
  are written to the business's own history as Vontry support (`actor_kind = "support"`).
- Migration `f6b9c4e2a8d3` (additive): `support_sessions`; `sessions.founder_until` and
  `support_session_id`. Deleting a business lets go of support sessions pointing at it.

**Verified**
- `tests/test_founder.py` (8): nobody else sees the console, a fresh code first, no two-step
  means no founder, finding by name and email, a job run again and its history entry, support
  read-only with its history entries, ending by itself, the one-hour cap. The founder routes are
  listed with reasons in the permission, isolation and read-only guards; the guard, founder,
  deletion, MFA and session suites pass (247 + 19).

**Decisions for the owner**
- PD-60 (OPEN): support access is read-only (built).
- To use it: two-step sign-in on your account and its email in `FOUNDER_EMAILS` (NEEDS-YOU 3b).

**Next task**
- T4.09 Production environment, backups, email (needs the hosting decision), or T4.13.

---

## 2026-11-27 — T4.06 Account deletion and retention

**Implemented**
- An Owner asks at `/app/settings/deletion`, re-entering their password (throttled); the deletion
  falls due after 7 days (`DELETION_WINDOW_DAYS`), every Owner is emailed a link to cancel it, and
  a banner shows on every page until then. Works in every subscription state (ADR-0093).
- A nightly sweep schedules the deletion of a business read-only past 90 days (`RETENTION_DAYS`,
  C-44), counted from when its access ended; subscribing again cancels it.
- The `delete_business` job, when due: cancels the Stripe subscription, revokes the POS
  connection, deletes invoice, import and export files and every row with the business's id
  (`erase_business()`, children before parents), with the sessions of its memberships and the
  accounts of people whose only business it was; keeps the business row emptied as a tombstone;
  confirms by email, then removes that email's own log rows.
- Migration `e5a8b3d1f7c2` (additive): deletion state on `tenants`, the `delete_business` job.

**Verified**
- `tests/test_deletion.py` (10) and `tests/test_retention_rules.py` (3): the password, the
  window and its job time, cancelling, nothing before it closes, no row or file of the business
  left (foreign keys enforced), POS revoked and Stripe cancelled, the confirmation, a shared
  member kept, a repeat doing nothing, retention after 90 days and not at 80, subscribing again,
  the page, the banner, Owners only, read-only allowed.
- Full suite on SQLite: 1445 passed, 34 skipped (Postgres-only); ruff, mypy, docs checker clean.

**Decisions for the owner**
- PD-59 (OPEN): the notice before a retention deletion is the same 7-day window (built).

**Next task**
- T4.07 Founder console and audited support access.

---

## 2026-11-27 — T4.05 Full data export

**Implemented**
- `app/exports.py` (ADR-0092): asking for an export (`POST /app/exports`, `data.export`, audited)
  queues `export_data`; the job writes one CSV per table of the business's records (49 tables,
  from locations and items to the ledger, receivings, documents, waste, counts, production,
  exceptions, sales and the audit trail) and every invoice file into a zip, with a README of row
  counts. Secret columns are never written; money columns only for someone who sees costs;
  formula-like cells are quoted. The asker is emailed (sender: account) when it is ready.
- `/app/exports` lists recent exports; only the asker downloads, for three days; an hourly sweep
  marks them expired and deletes the file (storage gains `delete()`). Exporting works read-only
  (SAAS-D-02). A full export needs access to every location (PD-58).
- Migration `d4f7a2c9e6b1` (additive): `data_exports` and the `export_data` job kind. Exports
  are business-wide in the scoped layer. Linked from Settings.

**Verified**
- `tests/test_exports.py` (10): every listed table and each SAAS-D-01 entity in the zip with the
  invoice photo (AC-ADM-03), only this business's rows, no secret columns, no money columns
  without costs, every-location rule, one pending export at a time, the email, a repeat of the
  job, expiry deleting the file, a read-only business exporting and downloading, the asker only.
- Isolation and permission cases for the download; the read-only route guard lists `/app/exports`.
- Full suite on SQLite: 1430 passed and 2 failed: the export named the ledger and audit models,
  which only their writers may. It now lists tables by name; the audit, ledger, export,
  isolation, permission, scoped-access and lifecycle suites then passed (210).

**Decisions for the owner**
- PD-58 (OPEN): a full export needs access to every location (built).

**Next task**
- T4.06 Account deletion and retention.

---

## 2026-11-27 — T4.08 Plan and entitlements view

**Implemented**
- `GET /app/subscription` (ADM-FR-09, ADM-FR-15): the plan, its status and renewal or trial
  days, its price when set, what Stripe bills (or would bill on subscribing), what the plan
  includes (the core, its sales modes, its locations, any capability flags), and usage against
  the limits: active and POS-connected locations, invoices read in the last 24 hours against
  the daily cap. The Stripe portal button for those who manage the subscription. Linked from
  the Billing card in Settings.
- A new permission, `subscription.view`, for Owners and Administrators (the task's security
  line); USER_ROLES_AND_PERMISSIONS §3 lists it. The invoices-read count is shared with the cap
  (`invoices_read_today()` in `app/billing.py`).

**Verified**
- `tests/test_subscription_page.py` (4): values match the entitlement set on Complete and on
  Standalone (over its one-location limit, shown), the billed quantity once subscribed, and
  access for Owner and Administrator, refused to Manager and Employee.
- Permissions, isolation, receiving, settings, web, lifecycle and security-header suites pass
  (212); ruff and mypy clean. Checked in the browser: the page renders, no console errors.

**Files changed**
- `app/web/billing.py`, `app/web/templates/app/subscription.html` (new),
  `app/web/templates/app/settings.html`, `app/billing.py`, `app/web/receiving.py`,
  `app/access/permissions.py`, `docs/product/USER_ROLES_AND_PERMISSIONS.md`, tests.

**Decisions for the owner**
- None: Owner/Administrator is the task's own security line.

**Next task**
- T4.05 Full data export.

---

## 2026-11-27 — T4.03 Subscription lifecycle policies

**Implemented**
- The approved lifecycle (C-44, ADR-0091) as configuration: `TRIAL_DAYS` (30) and `GRACE_DAYS`
  (7), read through `trial_days()` and `grace_days()`.
- Paying during a trial keeps its days: checkout passes the trial's end to Stripe as `trial_end`
  (48 hours or more ahead, Stripe's minimum; otherwise billed now).
- Stripe's `unpaid` is read-only at once (SAAS §3), with the card-update banner.
- AC-SAAS-07: every write route depends on `require_writable` or is listed with its reason; the
  sales-source switch, the three POS mapping routes (one reprocesses sales), POS location
  tracking and the expiry photo read were open to a read-only business and are now refused.

**Verified**
- `tests/test_lifecycle.py` (15): the route guard, configured lengths, the approved defaults,
  each Stripe status's access, the unpaid banner, POS ingestion continuing while read-only,
  trial days kept at checkout and a nearly-over trial billed at once, a read-only business
  reading pages and subscribing again while a write is refused. Full suite on SQLite: 1417
  passed, 34 skipped (Postgres-only); ruff, mypy and the docs checker clean.

**Files changed**
- `app/config.py`, `app/entitlements.py`, `app/orchestration/stripe_events.py`,
  `app/web/billing.py`, `app/web/connections.py`, `app/web/mappings.py`,
  `app/web/sales_modes.py`, `app/web/scanning.py`, tests, `.env.example`, `CLAUDE.md`, ADR-0091.

**Decisions for the owner**
- None new (C-44 applied).

**Next task**
- T4.08 Plan and entitlements view.

---

## 2026-11-27 — T4.02 Stripe catalogue and per-location billing

**Implemented**
- Fit and quantity as pure rules (`app/transform/billing.py`): a plan fits when it covers the
  business's sales modes and active locations; Complete is billed for active POS-connected
  locations, at least one; Standalone is one unit (SAAS-B-18).
- The plan follows the business (`app/billing.py`, ADR-0090, C-44): confirming a cutover queues
  `sync_subscription` for the cutover date, which moves the business to the narrowest plan that
  fits; adding, archiving or restoring a location queues it for the quantity. Before subscribing
  the change is made here (audited); once subscribed, Stripe is asked to change the item's price
  and quantity with proration and its webhook applies it, now recording the item and quantity.
  The cutover preview names the plan the business moves to.
- Checkout refuses a plan that does not fit, with the reason, and sends the quantity.
- `python -m app.cli plans [--code X --price price_...]` lists the catalogue or points a plan at
  an active recurring Stripe price, copying its amount for display (AC-SAAS-12).
- The pricing and landing pages read the catalogue (names, billing basis, display price, copy
  chosen by entitlements); the setup package is no longer offered (SAAS-B-12 while PD-06 is
  open), and the FAQ no longer says counts go back to Square (C-34).
- Migration `c8e3f1a5d2b7` (additive): subscription item and quantity, plans' display price,
  the `sync_subscription` job kind.

**Verified**
- `tests/test_plan_follows.py` (15): the rules, a Standalone trial moved to Complete by a cutover
  to Square (preview and audit), a future cutover queued for its day, only a cutover narrowing
  the plan, Stripe asked once for a second connected location with proration, leaving Square at
  Stripe, the webhook's item and quantity, setting a price, checkout quantity and refusal, a new
  location queueing a sync, the pricing page from the catalogue. Neighbouring suites (sales
  modes, billing, entitlements, locations, jobs, migrations, web) pass. Full suite on SQLite:
  1402 passed, 34 skipped (Postgres-only); ruff, mypy and the docs checker clean.
- Checked in the browser: the pricing page and the landing page's pricing section render from
  the catalogue, with no console errors.

**Open issues**
- The manual half of AC-SAAS-11 (a Stripe test-mode switch with proration) is T4.04's run.
- The new marketing copy is the owner's to review; the setup package returns only with PD-06.

**Decisions for the owner**
- PD-57 (OPEN): a hand-entry location inside a Complete business is not billed (SAAS-B-18, built).
- PD-06 stays open: the setup package was on sale despite SAAS-B-12; it is withdrawn until approved.

**Next task**
- T4.03 Subscription lifecycle policies (needs ID-14), or T4.08 Plan and entitlements view.

---

## 2026-11-26 — T4.01 Plan and entitlement data model

**Implemented**
- The plan catalogue as data (C-41, ADR-0089): `plans` (code, name, billing basis, provider price
  reference, active) and one `entitlements` row per plan (allowed modes, max locations,
  capability flags, usage limits). Migration `b7d2e9f4c1a6` (DM-15, expand and backfill) seeds
  Vontry Complete and Vontry Standalone and gives every business Complete through
  `tenants.plan_id`; a schema built from the models gets the same rows.
- `allows()` answers subscription questions from access alone and anything else from the plan's
  capability flags; `location_allowance()` and the new `usage_limit()` read the entitlement set.
  The reorder CSV, custom reorder points and the 30-day health history are no longer gated (E-05).
- The invoice-reading cap is the plan's `invoice_extractions_per_day` limit (E-09), no longer a
  setting. Sign-up takes a sellable plan code; checkout sends that plan's provider price; Stripe
  prices map back to plans. `CAPABILITIES`, `PLAN_IDS`, the Starter/Pro writes and the
  `STRIPE_PRICE_*` settings are gone; the legacy `tenants.plan` column stays, unread.
- Fixed after the first commit: a subscription Stripe reports as `past_due` still wrote the
  legacy plan column (an error on that event); it now changes the catalogue plan, and the
  event result names the catalogue plan (`tests/test_billing.py`).

**Verified**
- `tests/test_entitlements.py` (the matrix on Complete and Standalone, AC-SAAS-08 by editing an
  entitlement row, AC-SAAS-12's no-plan-price check, the core features on every plan from the
  server), `tests/test_billing.py`, `tests/test_migrations.py::test_dm15_...` (upgrade over two
  businesses, downgrade), the migration/model diff. Full suite on SQLite: 1365 passed, 34
  skipped (Postgres-only); ruff, mypy and the docs checker clean. Probe PA2 retired.

**Files changed**
- `app/models.py`, `app/plans.py` (new), `app/entitlements.py`, `app/orchestration/subscriptions.py`,
  `app/orchestration/stripe_events.py`, `app/access/system.py`, `app/web/auth.py`,
  `app/web/billing.py`, `app/web/dashboard.py`, `app/web/health.py`, `app/web/receiving.py`,
  `app/cli.py`, `app/config.py`, three templates, the migration, tests, `.env.example`,
  `NEEDS-YOU.md`, `CLAUDE.md`, ADR-0089.

**Open issues**
- The public pricing and landing pages still quote Starter/Pro and the hypotheses: T4.02.
- Allowed modes are stored, not yet enforced: T4.02 enforces them with the plan change at cutover.
- Plans' provider prices have no way to be set yet: T4.02.

**Decisions for the owner**
- PD-56 (OPEN): a trial is of the plan picked at sign-up, Complete when none (built), rather than
  every trial on Complete.

**Next task**
- T4.08 Plan and entitlements view, or T4.02 Stripe catalogue and per-location billing.

---

## 2026-11-26 — T4.11 Rebrand to Vontry

**Implemented**
- Stage 3 is complete (T3.01–T3.12, G5 passed); Stage 4 starts here. Most of T4.11 shipped
  with C-55 (PR #66): pages, emails, sender names, marketing and the authenticator label say
  Vontry. This adds the check that keeps it so, and the project description.
- `tests/test_brand.py`: no template or email names StockPulse or InventoryOS (the old split
  logo included), no string in `app/` uses either capitalized name, and the landing, pricing,
  login and sign-up pages say Vontry.

**Verified**
- `tests/test_brand.py` (6 tests); the patterns catch `StockPulse`, `Stock<span>Pulse`,
  `InventoryOS` and `Inventory OS`, and spare `inventoryos_pos` and lowercase identifiers.

**Files changed**
- `tests/test_brand.py` (new), `pyproject.toml` (description).

**Decisions for the owner**
- None. The `pyproject.toml` name stays `stockpulse`, an internal identifier like those C-55
  keeps: the project is never packaged, and the name is also in `uv.lock`, which should only be
  rewritten by `uv lock` (not installed on this computer).

**Next task**
- T4.01 Plan and entitlement data model.

---

## 2026-11-26 — Resend's bounces and complaints fill the suppression list (ADR-0088)

**Implemented**
- `POST /webhooks/resend` (`app/web/email_webhooks.py`): public and signed, like Square's (plain
  `def`, raw body from `app/web/inputs.py`, no session, CSRF-exempt, in the public route list).
  `RESEND_WEBHOOK_SECRET` (the `whsec_...` value) in `app/config.py` and `.env.example`. Blank or
  malformed refuses every call (503).
- `app/notify/resend.py` checks Svix's signature with the standard library only: HMAC-SHA256 of
  `{svix-id}.{svix-timestamp}.{body}`, keyed with the base64 part after `whsec_`, compared in
  constant time with each `v1,` entry. A timestamp more than 5 minutes off is refused (400).
  Scheme and payloads confirmed against Resend's and Svix's docs.
- A `Permanent` bounce suppresses each recipient as `bounce`, a complaint as `complaint`. Soft
  bounces and other event types are answered 200 and ignored. Repeats update the same row.
  The stored reason and the logs carry the event type, delivery id and Resend email id, never
  the address or the provider's message.

**Verified**
- `tests/test_resend_webhook.py` (21):
  - Svix's published test vector verifies;
  - a signed hard bounce suppresses, with the address lower-cased and kept out of the logs;
  - transient, temporary, undetermined and blank bounces suppress nothing;
  - a complaint to two recipients suppresses both as `complaint`;
  - a repeat leaves one row, and other types are ignored;
  - one matching signature among several is accepted;
  - a forged, empty or wrong-key signature, a timestamp 301 s off either way or not a number, a
    missing id, or a body changed after signing gets 400 and writes nothing;
  - an empty or malformed secret gets 503.
- `tests/test_permissions.py`, `tests/test_sessions.py`, `tests/test_email.py`,
  `tests/test_async_correctness.py`, `tests/test_isolation.py`, `tests/test_standalone.py` pass;
  ruff, mypy and `scripts/check_docs.py` clean.

**Files changed**
- `app/notify/resend.py`, `app/web/email_webhooks.py`, `app/main.py`, `app/config.py`,
  `app/web/csrf.py`, `.env.example`, `tests/test_resend_webhook.py`, `tests/test_permissions.py`,
  `tests/test_sessions.py`, `docs/adr/0088-resend-bounce-webhook.md`, `docs/adr/README.md`,
  `NEEDS-YOU.md`.

**Open issues**
- The owner's step is done for development. The owner added the Resend webhook for
  `email.bounced` and `email.complained` on the ngrok URL (`APP_BASE_URL`) and put its secret
  in `.env`. At deploy the endpoint moves to the production URL.
- Tested end to end on 2026-11-27, on a throwaway database. The app was reached through
  ngrok; an unsigned call got 400. One email went to Resend's simulated-bounce address
  `bounced@resend.dev` (id `01a21a9b-152b-7503-a3fc-130011c2954a`). Two seconds later the
  webhook answered 200 and the address was suppressed as `bounce`, with a reason naming only
  the bounce kind and the email id. The log lines carry the type, the delivery id and the
  email id, never the address.
- The owner's local `stockpulse.db` cannot run the current code. It is at revision
  `948e22969d09` (the snack-box era) without `inventory_events`, so startup migrations fail
  at the first step (`5c1d0f2a9b31`). That step failed before changing anything; the file is
  untouched. A fresh or reseeded local database is the owner's call.
- Resend keeps its own suppression list. `email --allow` clears only Vontry's.
- Resolved the same day. `vontry.app` had no routing rule, only a disabled catch-all, so
  earlier tests to `support@vontry.app` bounced with "recipient not found". (One was briefly
  recorded as arrived.) With the owner's approval ("Yes, create it"), a rule now forwards
  `support@vontry.app` to the owner's verified Gmail. The owner removed the address from
  Resend's own suppression list, where the bounces had put it. A test (id
  `01a21a6b-9b09-7443-bb68-305ba153ee80`) then shows as Forwarded in Cloudflare's activity log,
  and the owner confirmed it arrived in their Gmail.
  The root's MX is still Cloudflare's alone. Resend receiving stays off: its MX would take the
  root from Email Routing.
- The full suite was not run here, only the targeted tests above. CI runs it on the PR.
- ADR-0088 is Proposed until the owner accepts it. T4.09 stays open (backups, production).

**Decisions for the owner**
- None new. Accepting ADR-0088 (a new public route) is the owner's.

---

## 2026-11-26 — AC-ANL-07: the weekly summary delivered through Resend

**Implemented**
- Email goes out through Resend over SMTP from the verified domain `vontry.app` (the owner
  added the DNS records in Cloudflare and the settings in `.env`; the key never entered the
  conversation). `SUPPORT_EMAIL` is `support@vontry.app`.

**Verified**
- AC-ANL-07: the waste demo's weekly summary (Rosewood Coffee, week of 16 Nov) was sent from
  `Vontry Reports <reports@vontry.app>` to its Owner, set to the owner's Gmail on a throwaway copy
  of the database; the owner reported it delivered. Its figures (stock value $656.35, waste $0.00,
  money at risk $154.01, low stock 1, open exceptions 11) match `/app/report`.
- Public DNS shows the DKIM, `send`, `rsend` and DMARC records, and Email Routing's MX and SPF on
  the root, without overlap.

**Open issues**
- The copy sent to `support@vontry.app` bounced ("recipient not found"): Email Routing is on but
  no rule exists for that address. Replies to any email bounce until it does.
- Resend's bounce and complaint webhook is not wired into the suppression list (NEEDS-YOU §3).
- The run was local; repeating it on staging stays with PD-52 and T4.09. G4 still needs
  AC-SAAS-10 and the owner's sign-off.

---

## 2026-11-26 — One sender per kind of email

**Implemented**
- Each kind of email has its own From address, so people tell account mail, alerts and reports
  apart (owner: "Yes, split senders"). `SENDERS` in `app/notify/email.py` groups the kinds:
  - account (`SMTP_FROM_ACCOUNT`): confirm email, password reset, invitations;
  - alerts (`SMTP_FROM_ALERTS`): the alert digest and a POS disconnection;
  - reports (`SMTP_FROM_REPORTS`): the weekly summary.
- A sender left blank, or a kind not listed, comes from `SMTP_FROM`, so a deployment that sets
  only `SMTP_FROM` sends as before. All senders sit on one verified sending domain (the owner
  chose `vontry.app` itself over a subdomain); no extra DNS records.
- `.env.example` (which still said StockPulse) and `NEEDS-YOU.md` list the new settings.

**Verified**
- `tests/test_email.py`: the digest, the weekly summary and a confirmation email each carry their
  own sender; a blank or unknown one falls back to `SMTP_FROM`.

**Files changed**
- `app/config.py`, `app/notify/email.py`, `tests/test_email.py`, `.env.example`, `NEEDS-YOU.md`.

---

## 2026-11-26 — Rename to Vontry merged (PR #66)

**Implemented**
- PR #66 merged into `main` with a merge commit (`0e2ae92`, owner: "Merge when green"): the
  rename to Vontry (C-55) and the record of PR #65.

**Verified**
- CI on `dc28dc7`: Tests (SQLite), Tests (PostgreSQL 16), Standalone (no POS), Lint and types,
  Dependency audit and Docker image all green.

**Open issues**
- Outside the code, for the owner: the Square app's name in the Developer Console, the GitHub
  repository's name, and verifying the Resend domain `vontry.app` (AC-ANL-07).

---

## 2026-11-26 — Stage 3 follow-ups merged (PR #65)

**Implemented**
- PR #65 merged into `main` with a merge commit (`3c5755d`, owner: "merge PR #65"): C-53, PD-54
  (C-54) and C-51. ADR-0086 and ADR-0087 are Accepted.

**Verified**
- CI on `566ebdb`: Tests (SQLite), Tests (PostgreSQL 16), Standalone (no POS), Lint and types,
  Dependency audit and Docker image all green.

**Open issues**
- PD-55 stays open (back-dating limited to product sizes).

---

## 2026-11-26 — Product renamed to Vontry (C-55)

**Implemented**
- What people read says Vontry:
  - the app's title and logo, page text and the system actor shown in histories;
  - email subjects and footers, the default sender (`smtp_from`) and the authenticator label
    (`ISSUER`; existing codes keep working);
  - the marketing pages, the "Vontry POS" origin label;
  - the living documents: `CLAUDE.md`, `README.md`, `NEEDS-YOU.md`, `docs/product/`,
    `docs/roadmap/` and the ADR index.
- Kept on purpose:
  - the repository name, and paths and URLs that contain it;
  - the stored origin code `inventoryos_pos`;
  - internal `stockpulse` identifiers (logger, CLI prog, default database file, demo email);
  - historical records: this log, ADRs, audits, gate reviews, the decision records and
    implementation decisions, and the Square sandbox run, whose test seller is named InventoryOS.

**Verified**
- USPTO search (at the owner's request): no live or dead record contains VONTRY, and none for
  VONTR\*, VONTRI\*, VONTRE\*, VAUNTR\* or FONTR\*. Nearest: VONT (Vont, LLC; classes 035 and
  042: web design and hosting, marketing). Federal register only, not a legal clearance.
- Full suite, ruff, mypy and the docs checker.

**Decisions for the owner**
- C-55 recorded. Outside the code, the owner's to change:
  - the Square application's name in the Square Developer Console (shown on the consent screen);
  - the GitHub repository name (GitHub redirects the old address);
  - the domain and the Resend sending domain (AC-ANL-07).

---

## 2026-11-26 — C-53, PD-54 (C-54) and C-51 built (branch `after-stage3`)

**Implemented**
- **C-53, a mode switch never reaches back past the last count:** the cutover date may not
  precede the business day of the location's latest count (a count that moved the ledger, or a
  posted session line), and the switch may not void or count a sale from before it
  (`last_count_at()`, `Cutover.first_moment`). ADR-0084 amended.
- **PD-54 → C-54, Standalone daily coverage:** `location_days` (written only by
  `app/location_days.py`, ADR-0086) holds a day a person accounted for without sales:
  `no_sales` (saving a day with nothing sold) or `closed` (a one-off closure, with a reason,
  audited, reopenable). A closure is refused over recorded sales and never touches sales or the
  ledger. Coverage counts each expected day (scheduled weekday, Standalone source, over) as
  sales, confirmed zero, missing or closed: covered ÷ expected × 100, on the reports page, the
  `sales_coverage` CSV and the weekly summary; `sales_missing` skips marked days. The daily
  sales page records no sales, closes and reopens a day.
- **C-51, back-dated size recipes:** a product size's version may start up to 30 days back and
  after its previous version; saving changes no sale. The recipe page says how many past sales
  still took the earlier recipe and links to a preview (`app/recipe_reprocess.py`, from the
  last count, at most 30 days); confirming queues `reprocess_recipe`, audited as
  `recipe.applied_to_past`; a repeat does nothing. ADR-0087; ADR-0051 and DR-16 amended.
- Migrations `f1b4c7e2a9d3` (location days) and `a3c9e5f1b7d4` (job kind), both additive.

**Verified**
- `tests/test_sales_modes.py::test_c_53_…`, `tests/test_sales_coverage.py` (PD-54: statuses,
  zero-sales save, closures, page), `tests/test_recipe_backdating.py` (5), isolation cases for
  the four new routes.
- Related suites: 160, 290 and 304 passed in three runs. Ruff, mypy and the docs checker clean.

**Decisions for the owner**
- PD-55 (OPEN): back-dating is built for product sizes only; modifiers and prepared items keep
  now or later. Recommended: sizes only for R1.
- A closure is refused on a day with sales recorded (C-54 forbids changing sales); say if a
  closure should instead be allowed and leave the sales as they are.

**Open issues**
- None beyond PD-55. Not yet merged: needs a pull request on the owner's word.

---

## 2026-11-26 — Stage 3 merged (PR #63)

**Implemented**
- PR #63 merged into `main` with a merge commit (`bc67035`, owner: "Merge it"): T3.01 to T3.12,
  AC-SAL-08, the G3/G4/G5 gate reviews, AC-WST-01 and decisions C-50 to C-53. T3.01–T3.12 are
  Completed; ADR-0075 to ADR-0085 are Accepted. Stage 3 is complete.

**Verified**
- CI on `75af512`: Tests (SQLite), Tests (PostgreSQL 16), Standalone (no POS), Lint and types,
  Dependency audit and Docker image all green.

**Open issues**
- To build, each on the owner's word: back-dated recipe versions with explicit reprocessing
  (C-51); a cutover never past the location's last count (C-53); PD-54 if approved.
- "Standalone (no POS)" is not yet a required check (C-50, PD-48: the owner's ruleset setting).
- G3 waits on AC-RCV-04's manual half; G4 on AC-ANL-07 and AC-SAAS-10.

**Next task**
- T4.01 Plan and entitlement data model (C-41), or the C-51/C-53 follow-ups first.

---

## 2026-11-26 — Gate G5 passed; Stage 3 decisions PD-43 to PD-53 made

**Decisions**
- The owner signed off gate G5 (Square connected) on the evidence in
  [GATE_REVIEWS](roadmap/GATE_REVIEWS.md) ("sign off G5 as well"). Stage 3 is complete once PR
  #63 is merged, on the owner's word.
- **C-50**, approved: PD-43, -44, -45, -46, -47, -48, -49, -51. DR-22 restated, WF-10 aligned.
  PD-44 stays as built (an unresolved refund, no exception).
- **C-51**, PD-53 modified: a recipe version may take an explicit earlier effective date; past
  sales change only by an authorized, previewed reprocessing within PD-17's bounds.
- **C-52**, PD-52 modified: a local tunnel for development; staging mandatory before
  production, with a validation list (T0.09 and the G-R1 gate updated).
- **C-53**, PD-50 with a safeguard: 30 days, never past the location's last count.
- AC-WST-01 (G3) was recorded earlier the same day.

**Verified**
- CI on PR #63's head `dbeb10d`: all six jobs green, PostgreSQL 16 included.

**Files changed**
- `docs/product/PRODUCT_DECISIONS.md` (C-50 to C-53, PD-43 to PD-53 decided, PD-54 rewritten),
  `DOMAIN_MODEL.md` (DR-22), `BUSINESS_WORKFLOWS.md` (WF-10), `docs/roadmap/GATE_REVIEWS.md`,
  `DEVELOPMENT_TASK_BREAKDOWN.md` (T0.09), `TESTING_AND_QUALITY_STRATEGY.md` (G-R1),
  `docs/roadmap/README.md`; this log.

**Open issues** (to build, each on the owner's word)
- C-51: back-dated recipe versions and an explicit "apply to past sales" reprocessing (DR-16
  amended when built).
- C-53: refuse a cutover date before the location's last count.
- C-50, PD-48: add "Standalone (no POS)" to the "Protect main" required checks (the owner's
  setting).
- PD-54, if approved as proposed: a "no sales today" record and one-off closed days.

**Decisions for the owner**
- PD-54 stays open.

---

## 2026-11-26 — AC-SAL-08 completed: sales origin and Standalone coverage (G4 follow-up)

The G4 review found AC-SAL-08 half built: every sale stored its origin, but no report showed it
and no Standalone report showed coverage. This finishes it on `stage3` (STD-FR-07, WF-24).

**Implemented**
- **The rule** (`sales_coverage()` in `app/transform/analytics.py`, pure): per location over a
  period, the business days with counted sales by origin, and on Standalone days how many open
  days have sales. An open day counts while a hand-entry or file-import source is of record;
  today counts once it has sales; a POS day, a closed day or a day after today never counts.
- **The reader:** `sales_coverage_report()` in `app/reports.py`. It reads sources of record
  (`origins_of_record()`) and counted sales (`sold_origins()`) through `app/sales.py`.
- **Reports page:** a "Where the sales come from" card, e.g. "Entered by hand on 5 days. Sales
  on 5 of 6 open days; figures from sales leave out the 1 day without any". Consumption and
  cost of sales name their sales' origins.
- **CSV:** a new `sales_coverage` table, and a "Sales from" column on `cost_of_sales`.
- **Weekly summary** (page and both email parts): "Sales last week", per location, its origins
  and "Sales on N of M open days" (WF-24's sales-data coverage).

**Verified**
- `tests/test_sales_coverage.py` (6): the rule (open days, today, the future, closed days,
  non-Standalone days), origin order, the report with a hand-entry and a POS location, the page
  and both CSV tables, and the weekly summary, its page and email.
- The report, reports II, email, daily sales, sales, sales status, sales import, isolation,
  headers and Standalone tests: 201 passed. Ruff, mypy and the docs checker are clean.

**Decisions for the owner**
- PD-54 (OPEN): which days Standalone coverage counts. Recommended: as built.

**Open issues**
- None. G4 still waits on the manual checks AC-ANL-07 and AC-SAAS-10, and sign-off.

---

## 2026-11-25 — T3.12 Remove the legacy Square sync path (built on branch)

**Implemented**
- **`run_sync`** (connecting, "Sync now", `cli sync`) is now a forced `refresh_catalog()`
  through the adapter. A failed read stays in the sync history, and a 401 marks the connection
  revoked.
- **The hourly read:** the scheduler's per-tenant `sync_all_tenants` loop is replaced by
  `queue_catalog_refresh`, one `refresh_catalog` job per connected business (SCL-06). Exceptions
  and the digest stay with the evaluation job.
- **Removed:**
  - `_pull_catalog` and the legacy catalog rows (sale items, POS-counted stock items, Square SKUs
    and prices on them, presence);
  - Square count reads (`inventory_counts`, `normalize_counts`, `apply_provider_counts`);
  - the count-webhook handling: `inventory.count.updated` is now stored once and ignored;
  - the daily-totals writer `upsert_sales_daily` and its aggregator `daily_sales_from_orders`;
  - `app/load/`. Its `slugify` moved to `app/transform/items.py`.
- **Fixed:** the adapter's catalog read now asks for MEASUREMENT_UNIT objects. Without them,
  Saffron's `mg` flipped back and forth between the two paths in the T3.11 run, and would have
  been lost once only the adapter read the catalog.
- **Unmapped Square products:** `daily_sales()` keeps a POS line's own id when the line is
  neither a size nor a legacy sale item. "Sold without a recipe" and the completeness note name
  and count each unmapped Square product from the external catalog, instead of lumping them as
  "A POS item".

**Verified**
- **`tests/test_legacy_sync_removed.py` (5):**
  - a sync writes only the external catalog and never reads counts, even with write-back on;
  - "Sync now" reads at once while events are debounced;
  - the hourly job is queued per business and merged, and the old loop is gone;
  - unmapped products are named from the catalog;
  - a static check that nothing writes the legacy rows (the acceptance).
- **Rewritten onto the adapter path:** catalog, connection, webhook, sales, normalizer and
  ingestion tests.
- **Removed:** `tests/test_square_catalog.py`, which covered only the legacy rows.
- Full suite, ruff, mypy, docs checker.

**Decisions**
- ADR-0085 (Proposed).

**Decisions for the owner**
- None new. Still open: PD-43 to PD-53.

**Open issues**
- Square barcodes and prices are no longer copied onto stock items. They applied only to
  POS-counted items, which C-34 and C-38 retired. Existing rows stay as history.
- T3.11's smaller findings are unchanged; candidates for a later Stage 3 or Stage 4 task.

---

## 2026-11-25 — T3.11 Square sandbox run (every step passing; run 22–25 Nov)

Run on this computer through the owner's ngrok tunnel (PD-52), against the sandbox seller
"InventoryOS" (ML0A0YB948E8F), its own test account so the run shares no menu with JuJu or the
Data Engineering project. App: `stage3` with a scratch SQLite database, scheduler in the web
process, email off. The owner signed in and clicked Allow; test logins were entered on localhost.

**Run** (times UTC; full notes in the run log kept with the run)

| # | Result | Notes |
|---|---|---|
| 1 | pass | Catalog seeded at L4F1A4F8G5ZJ9; a second run creates nothing |
| 2 | pass | Sandbox Run Cafe, location Main (America/New_York) |
| 3 | pass | Connected to ML0A0YB948E8F; granted scopes exactly MERCHANT_PROFILE_READ, ITEMS_READ, ORDERS_READ. No consent screen here (the app was already authorized in the console); it showed at step 18 |
| 4 | pass | Main tracks the Square location; 4 items, 5 variations, 3 modifiers; units `each`, `mg`; categories Coffee, Bakery, Pantry. The legacy hourly sync created no stock items this time |
| 4b | pass | Added: a second Square location (Downtown) tracked by a second location; a latte sold at each took milk only at its own location (5,000 → 4,760 ml; 9,180 → 8,940 ml) |
| 5 | pass | A second business connecting the same seller: "That Square account is already connected to another business"; the first connection and its token unaffected |
| 6 | pass | Latte 12/16 oz and Croissant made the business's products (16 oz added as a size of Latte), modifiers mapped, audited; Latte 12 oz recipe milk 240 ml |
| 7 | pass | Main switched to Square from 22 Nov; hand entry for that day refused |
| 8 | pass | 2 × Latte 12 oz with oat milk: arrived by webhook in 3 s; milk −480 ml at the order's completion time; dashboard "Square sales last arrived 22 Nov 15:41 UTC" |
| 9 | pass | The console cannot resend events: the order.created event, resent 3 times signed with the subscription key, answered `duplicate` each time; revision 1, milk unchanged; the scheduled re-read changed nothing |
| 10 | pass | Forged signature 400, nothing stored |
| 11 | pass | Open and cancelled orders staged; no sale, no consumption |
| 12 | **fail → fixed**, pass on retest | Defect (T3.06): see Fixed. Retest 20:31: $2.50 refund recorded in 6 s, linked to its sale, net 20.50 → 18.00, stock unchanged |
| 13 | pass | Comp: 240 ml used, net 0 |
| 14 | **pass after fix** | Defect (T3.04): see Fixed. With a recipe in effect, the remapped sale posted once at its own time (−100 ml); `unmapped_product` opened and resolved on mapping |
| 15 | pass | Subscription disabled; the sale arrived by the 5-minute read 2 minutes after completion; re-enabled |
| 16 | pass (25 Nov) | Reconnected (consent screen, Allow), then the `reconcile_orders` job: sync history "Daily check · OK · 6 day(s) checked, 0 differed": Main and Downtown, 22–24 Nov; 22 Nov Main 8 orders and 6 lines at Square and here, Downtown 1 and 1; no `pos_reconciliation_mismatch` |
| 17 | pass (method changed) | The sandbox dashboard has no apps page, and the console revokes only its own token: the authorization was revoked through Square's API from outside the app. `oauth.authorization.revoked` arrived in 12 s: connection revoked, critical `sync_failure`, Owner email logged, dashboard "Square stopped accepting the connection" |
| 18 | pass | Reconnect showed Square's consent screen (InventoryOS account, three read permissions); Allow resolved the exception; reads resumed. Disconnect: tokens cleared, history kept, Square's revocation event ignored |

`pos-report` at the end: connection disconnected; 2 Square locations, 2 tracked; catalog 4 items,
5 variations, 3 modifiers; orders canceled 1, completed 9 (2 of them return orders), open 1, 7
became sales; refunds 1 recorded, 0 unmatched; sales 7 (lines gap 2, posted 5); money sales
34.75, refunded 2.50, net 32.25; webhook events order.created 10, order.updated 24, revocation 1
processed; payment and refund events ignored.

**Answers to the runbook's questions**
- **Refund shape:** Square puts a refund on a new *return order* (state COMPLETED, `returns` naming
  the source order, `refunds` with the money); the original order gets neither. The Orders API's
  refund status is APPROVED, never COMPLETED.
- **Categories:** `reporting_category` reached the external products.
- **Completion:** a paid order with no fulfilment completed on payment.

**Fixed** (commit e317fd2, with tests)
- Square's APPROVED refunds were never recorded: the normalizer now reads APPROVED (and COMPLETED)
  as completed; the recorded fixtures used COMPLETED, which Square does not send there.
- The reprocess preview resolved recipes at the present moment while the job uses each sale's own
  moment (DR-16), so it promised stock use the job never posted. It now resolves per sale and says
  how many sales predate the size's recipe.
- Run kit (commit 0f2f5cc): `--location` and `location NAME` in the sandbox script.

**Verified**
- The run above. Suites touching the changes (184 tests), ruff, mypy, docs checker.

**Decisions for the owner**
- **PD-53 (new):** may a size's first recipe cover sales made before it was saved? Built: no
  (DR-16); a sale of a product made from Square before it had a recipe stays a gap, and its
  exception can only be dismissed.
- Still open: PD-43 to PD-52.

**Open issues**
- The run leaves Sandbox Run Cafe connected again (step 16 needed it).
- The refund from the first attempt at step 12 stays unrecorded: the computer slept through the
  hourly re-read, and the 2-hour window no longer reaches it.
- Revoking at Square also ended the console token the sandbox script uses; renew it in the console
  before placing more orders.
- Findings for later tasks:
  - the hand-entry refusal names the source "pos";
  - the hand-entry form still shows on a POS day;
  - a size made from Square carries no price;
  - cost per ml displays as $0.00;
  - the suggested size appears twice in the mapping menu;
  - a comp sale stores no discount;
  - the reprocess start ignores the opening count;
  - return orders count as completed orders in `pos-report` and on the connection page;
  - the header still says StockPulse.

---

## 2026-11-21 — T3.11 run kit prepared (the run itself waits for the owner)

**Implemented**
- `docs/roadmap/SQUARE_SANDBOX_RUN.md`: what to set up in Square and the app, 19 steps each naming
  its acceptance criterion (AC-POS-01..11, AC-SAL-06, POS-FR-06/26, SQ-02/04) and what must be
  true after it, a run log to copy here, and the questions the run answers.
- `scripts/seed_square_sandbox.py` reworked: `catalog` (a café: Latte 12/16 oz, Cold brew,
  Croissant, Saffron by the milligram; Milk and Ice modifier lists; categories) and `sell`
  (paid, completes; `--comp`), `open`, `cancel`, `refund`, `orders`. Sandbox only, the seller's
  token never printed.
- `python -m app.cli pos-report --tenant N` (`app/pos_report.py`): connection and health, tracked
  locations, catalog with units and categories, mappings, orders and sales, refunds, open
  exceptions, recent runs, webhook events.
- The Square normalizers read an item's category from `reporting_category`, `categories` or the
  older `category_id` (Square deprecated `category_id`).

**Verified**
- `tests/test_sandbox_kit.py` (9): the exact catalog the script creates, as Square returns it,
  normalizes to the five sizes with categories, `mg` and three modifiers; re-runs create only what
  is missing; order bodies (modifiers, comp); sandbox-only and token checks; category fields; the
  report. Ruff, mypy, docs checker.

**Decisions for the owner**
- **PD-52 (new):** where the run happens: staging (C-49, about $24.50 a month) or this computer with
  a tunnel (recommended).
- **OD-05:** provided. Correction 2026-11-22: the sandbox application credentials, seller token
  and webhook key were already in the owner's local `.env`, and `APP_BASE_URL` is an ngrok address;
  this entry first listed them as missing.
- Still open: PD-43 to PD-51.

---

## 2026-11-21 — T3.10 Mode switching with cutover (built on branch)

**Implemented**
- `cut_over()` / `cutover_plan()` in `app/sales.py`: from business date D a location's sales come
  from one source (POS provider, hand entry, file imports); every other source of record stops the
  day before (or is retired whole), its counted sales from D are voided (consumption given back),
  and the chosen source's sales from D are counted and consumed; earlier days untouched.
- The cutover sticks: `sales_sources.fixed_from` (migration `c4e8a2f6b9d1`) stops a late POS sale
  for an earlier day from moving the start back; the POS source a sale lands in is the one
  counting that day.
- `app/sales_modes.py`: Connected needs a tracking location of an active connection; D within 30
  days of today; no switch to the source already in use; default D today, or the day after the
  POS's last sales day when leaving it; audited `settings.sales_mode`.
- `/app/locations/{id}/sales-source` (Owner, `subscription.manage`): preview of the days that stop
  and start counting, then the switch; linked per location. Onboarding: Connected step 7 needs a
  tracking location; step 8 "Map your Square products" added.

**Verified**
- `tests/test_sales_modes.py` (6): AC-SAL-06 from a past cutover (hand day voided, POS from D
  counted, POS before D ignored, prior history intact, hand entry refused, audit); Connected to
  Standalone at the default D; the cutover in New York's business day (22:00 the day before stays
  out); the rules; the onboarding step; the page. Isolation cases for both routes. Related suites,
  ruff, mypy, docs checker.

**Decisions**
- ADR-0084 (Proposed).

**Decisions for the owner**
- **PD-50 (new):** how far a cutover may reach (built: 30 days either way).
- **PD-51 (new):** should disconnecting switch locations to hand entry? (built: no, a deliberate
  switch).
- Still open: PD-43 to PD-49.

**Open issues**
- The plan following the mode at cutover is T4.02's (PD-39).

---

## 2026-11-20 — T3.09 Integration health and sales-source status (built on branch)

**Implemented**
- `app/transform/integration_health.py` (pure): a connection judged from its order reads (last
  success, last failure, 24-hour tally and error rate), webhook events waiting over 15 minutes,
  its status and how many locations it feeds: ok, setup, warning (stale over 2 h, failing,
  events behind), critical (revoked), off.
- `app/sales_status.py`: per location, Connected (tracking a POS location of an active or revoked
  connection: its health) or Standalone (last business day with sales, missing open days).
- The dashboard shows each location's status (replacing the business-wide "last synced" line): a
  stale POS shows the last success and "may be missing, not zero" (AC-CMD-05); Standalone shows
  the last day entered and the missing days (AC-CMD-06); revoked asks for a reconnect.
- `/app/connection` health table: last successful read, failed reads in 24 h, waiting events,
  token, products sold but not mapped.

**Verified**
- `tests/test_sales_status.py` (12): every health state, the error rate, AC-CMD-05 and AC-CMD-06
  through the pages, waiting events and the "behind" warning, connected/standalone/revoked/
  disconnected classification and the location filter. Related suites, ruff, mypy, docs checker.

**Decisions**
- ADR-0083 (Proposed).

**Decisions for the owner**
- **PD-49 (new):** should a quiet POS (over 2 h without sales, no failure) email the Owner, or
  is the dashboard warning enough? Recommended: warning now, the daily alert email later.
- Still open: PD-43 to PD-48.

---

## 2026-11-20 — T3.08 Reconciliation and failure recovery (built on branch)

**Implemented**
- Hourly wider re-read: once an hour (`order_cursors.reread_at`, migration `b3d7f1a5c8e2`) the
  order read goes back two hours, so a late order (offline payment, lost webhook) is in within the
  hour (AC-POS-07).
- `reconcile_orders` job (every 6 hours): for each tracked location's last 3 closed business days,
  the POS's completed orders by completion time (new adapter capability `completed_orders()`;
  Square by `closed_at`) against our staged completed orders, orders and lines. A difference opens
  `pos_reconciliation_mismatch` (both counts in its title), the differing orders are read again,
  and the next matching check resolves it; per-day counts on a `reconciliation` sync run.
- A failed read marks its sync run failed and adds to a `sync_failure` (warning) on the connection;
  the job finishes, the cursor stays, the next read retries; the next success clears it; webhook
  events wait meanwhile.
- `/app/connection/history`: the last 50 reads, catalog reads and checks with what each did or its
  error; mismatch exceptions link to it.

**Verified**
- `tests/test_reconciliation.py` (8): AC-POS-07 with a fake that honours windows; AC-POS-08
  (opened, recovered, resolved by the next check); a line-count difference; a failure kept and
  cleared; a failed check resolves nothing; the schedule; Square's day search; the history page.
  T3.05/T3.06 failure tests updated to the kept-failure behaviour. Related suites, ruff, mypy,
  docs checker.

**Decisions**
- ADR-0082 (Proposed).

**Decisions for the owner**
- None new in this task. Open register (PRODUCT_DECISIONS §3): PD-43 one Square account per
  business, PD-44 `orphan_refund` exception, PD-45 `unmapped_product` from sales only, PD-46
  7-day order-line backfill, PD-47 adjustment reason list, PD-48 Standalone as a required check.

**Open issues**
- "No success beyond a threshold" as `sync_failure` is lag: T3.09.

---

## 2026-11-20 — T3.07 Refunds, voids, discounts (built on branch)

**Implemented**
- A completed POS refund is a sales return (`record_pos_refund()`), once per refund id, on the
  day money went back, linked to the order's sale and, by line key, to its lines (amount = share
  of the line's net); never restocks (DR-26); pending/rejected/failed wait.
- A refund before its order keeps its reference and line keys (`original_reference`,
  `line_key`, migration `a9e4c7b2d6f3`) and is linked when the sale is recorded.
- A completed order voided at the POS voids its sale (consumption given back); cancelled before
  completion was never a sale. Discounts and comps change money, never consumption.
- `sales_money()`: counted sales less refunds of the source of record. Square returns name their
  original order; several refunds on one order are recorded by amount only.
- `/app/connection` counts refunds and unmatched ones; the amount only for `inventory.view_costs`.

**Verified**
- `tests/test_refunds_voids.py` (8): AC-POS-04, a completed order voided, AC-POS-05 (linked,
  partial line amount, net lowered, stock unchanged, recorded once), a refund before its order,
  a pending refund, a comp, Square's return shape, the page. Related suites, ruff, mypy, docs
  checker.

**Decisions**
- ADR-0081 (Proposed).

**Open issues**
- **Owner decision proposed:** WF-17's info exception for an orphan refund has no REC-FR-12
  type; add `orphan_refund` (info)? Until then the connection page counts unmatched refunds.
- Square's refund and return shape to be confirmed on the sandbox (T3.11).

---

## 2026-11-20 — T3.06 Webhooks with dedupe via jobs (built on branch)

**Implemented**
- `webhook_events` generalized (status received/processed/ignored, the job that acts on it,
  entity ids, processed time), written only by `app/webhook_events.py`; a verified event is
  stored by (provider, event id) before anything acts on it, so a repeat is answered `duplicate`.
- `/webhooks/square` answers at once: order events queue `ingest_orders`, catalog events the new
  `refresh_catalog` (provider-neutral, skips a read within a minute), both deduplicated per
  business; revocation and Square's counts are acted on as they arrive; unknown merchants and
  unread types are stored as ignored; a bad signature or missing id is refused, logged without
  payload.
- A job that succeeds marks the events of its kind received before it started; a failure leaves
  them received and retries.

**Verified**
- `tests/test_webhook_jobs.py` (8): AC-POS-10; stored once and answered without reading Square;
  AC-POS-03 (three deliveries, two more edits and a reconciliation read consume once); a failed
  read leaves events waiting; a catalog burst is one read; ignored events; mid-run events wait;
  the single-writer rule. `tests/test_webhooks.py` events now carry ids. Related suites, ruff,
  mypy, docs checker.

**Decisions**
- ADR-0080 (Proposed).

**Open issues**
- A catalog change reaches the legacy `sold_items` rows with the hourly sync until T3.12.

---

## 2026-11-20 — T3.05 Order-line ingestion (built on branch)

**Implemented**
- -a: `external_orders` / `external_order_lines` staged per connection (unique per connection and
  order id, per order and line uid; a newer version replaces, an older or repeated one changes
  nothing) and `order_cursors` (orders changed since the last read, less a 10-minute overlap),
  written only by `app/order_ingestion.py` through the adapter contract (`updated_at` added).
  Square's order search follows `updated_at` in every state, ten locations per request.
- -b: a completed order at a tracked location is one sale (`record_pos_order()`), a line per
  order line by uid, so a resend or new version is a revision; consumption follows as the
  `consume_sale` job at the completion moment. Open, cancelled and untracked orders are staged
  only; custom amounts are no sale line; an unmapped modifier raises `unmapped_product` until
  mapped.
- Cutover: the first read sets `lines_from` seven days back and voids the legacy daily totals
  from it (`retire_daily_totals()`); the hourly sync reads no orders (its writers go in T3.12).
- `ingest_orders` job queued every 5 minutes per connected business and by "Sync now"; a revoked
  authorization is marked, not retried; each read is a `SyncRun` of kind `orders`; the CLI sync
  reads orders too (`--days` gone).
- `/app/connection` shows the order import summary.

**Verified**
- `tests/test_order_ingestion.py` (10): one sale per order with a line per uid and once-only
  consumption across a resend, a new version and an old version (AC-POS-03 ingestion side);
  open/cancelled/untracked/pre-cutover orders staged only; the cursor and overlap; daily totals
  voided from the cutover, counted once; unmapped modifier exception; revoked vs passing failure;
  the hourly sync reads no orders; Square's search body; the schedule; the CLI. Related suites,
  ruff, mypy, docs checker.

**Decisions**
- ADR-0079 (Proposed).

**Open issues**
- AC-POS-02 (within 5 minutes, sandbox) runs in T3.11; webhooks (T3.06) bring it nearer real time.
- An order cancelled after completion stays a sale until T3.07.

---

## 2026-11-19 — T3.04 Product mapping and reprocessing (built on branch)

**Implemented**
- `product_mappings`: a POS variation to a product size, a POS modifier to a modifier; one active
  mapping per external id, a change supersedes (history kept), written only by
  `app/mappings.py`, audited under the new `mapping` category.
- `/app/mappings`: POS products (unmapped and most sold first, with sales counts), suggestions by
  name, "make it one of my products", modifiers; mapping clears the item's open
  `unmapped_product`.
- New POS sales take their size from the mapping. Reprocessing: a preview (sales, units, what
  they would take from stock) from the last count of what the size uses, at most 30 days back
  (PD-17); confirmed, a `reprocess_mapping` job points the lines at the size and reverses and
  re-posts each sale at its own moment; a repeat changes nothing.
- DM-13's mapping half (migration `d5a8c2e6f9b1`): carried-over POS products mapped to the size
  their sold item became.

**Verified**
- `tests/test_mappings.py` (11): suggestions, the window rules, AC-POS-06 (unmapped, mapped,
  previewed, reprocessed once at the original moment), a remap, the last-count start, new sales
  through the mapping, history and audit, make-it-mine, a retired size refused, the screens, the
  single-writer rule. DM-13 mapping migration test; isolation cases for four routes; related
  suites, ruff, mypy, docs checker.

**Decisions**
- ADR-0078 (Proposed).

**Open issues**
- A modifier mapping applies to sales recorded after it (past lines kept no POS modifier).

---

## 2026-11-19 — T3.03 Location mapping and catalog sync (built on branch)

**Implemented**
- `external_locations`, `external_products`, `external_modifiers`, unique per (connection,
  external id), written only by `app/pos_catalog.py` from the contract's normalized types; what
  Square stops listing is kept inactive; a re-sync of the same listing changes nothing.
- The sync records Square's locations and no longer creates or edits the business's (G11). A
  Square location is tracked by one of the business's active locations (`provider_location_id`),
  chosen on `/app/connection`, audited; the plan's allowance holds because only existing
  locations can track one.
- One catalog read (now with modifier lists) feeds the external catalog and the legacy
  `sold_items` path the sales still read until T3.12.
- `METRIC_MILLIGRAM` maps to `mg` (SQ8); Square units are informational (SQ-09).
- DM-13 migration `b7d2f4c8e1a6`: Square location rows and Square-origin sold items copied to
  the business's latest Square connection; rows of a business with no connection reported and
  skipped.
- `/app/connection` shows the import summary (items, variations, modifiers) and the location
  mapping.

**Verified**
- `tests/test_pos_catalog.py` (6): import with units and modifiers, idempotent re-sync,
  inactive-not-deleted, no location created and no sales read until tracked, the tracking rules
  (move, untrack, refusals, other business, disconnected), the screen, the single-writer rule.
  DM-13 migration test; isolation case for the new route; related suites, ruff, mypy, docs
  checker.

**Decisions**
- ADR-0077 (Proposed). DM-13's mapping half moves to T3.04 with `product_mappings`.

**Open issues**
- Creating a location from a Square location in one step (today: add the location, then map).

---

## 2026-11-19 — T3.02 Square connection lifecycle (built on branch)

**Implemented**
- `app/connections.py`, the only writer of `provider_connections`: connect (refuses a merchant
  another business holds), refresh before expiry, disconnect (revokes at Square, clears tokens,
  keeps history), revocation (401, expired with nothing to refresh, or Square's
  `oauth.authorization.revoked` webhook): status `revoked`, a critical `sync_failure`, and a
  `connection_revoked_email` job to the Owners.
- DM-14 migration: status CHECK, token CHECK, a partial unique index on active (provider,
  merchant); refuses to run while two businesses share a merchant.
- Scopes cut to merchant profile, items and orders; inventory only with write-back. Without it,
  the legacy sync no longer reads Square's counts.
- `/app/connection`: status, Square locations, last sync, last error, reconnect, disconnect.
  The connect routes go through the adapter; the dashboard no longer imports Square code.

**Verified**
- `tests/test_connections.py` (13): the index and token CHECK, AC-POS-11 through the service
  and the screens, AC-POS-01 scopes and encrypted tokens, disconnect and reconnect, a disconnect
  Square cannot confirm, refresh, AC-POS-09 (marked, critical, Owner emailed once, cleared on
  reconnect), 401 from the sync, the revocation webhook, the single-writer rule. Related suites,
  ruff, mypy, docs checker.

**Decisions**
- ADR-0076 (Proposed). One active connection per merchant across businesses, stricter than
  DR-22's merchant + location, because Square's revocation ends every token the merchant
  granted.

**Open issues**
- Merchant business name on the connection page (the contract does not read the profile).
- Existing connections keep their old scopes until they reconnect.

---

## 2026-11-19 — T3.01 Adapter interface and boundary check (built on branch)

**Implemented**
- `app/providers/base.py`: the normalized types of INTEGRATION_REQUIREMENTS §2, the `PosAdapter`
  protocol, `Unsupported`, `Registry`; `app.providers.adapter_for()` loads providers lazily.
- `app/providers/square/adapter.py`: Square as the first adapter (client, OAuth, signature
  check); converters into the normalized types in `normalize.py`. Revocation is `Unsupported`
  until T3.02.
- The boundary check allows the contract and registry anywhere and keeps provider packages to
  the POS seams.

**Verified**
- `tests/test_pos_adapter.py`: the registry, a recorded order (lines by uid, modifiers, a custom
  amount, refunds), the recorded catalog, locations and events, webhook verification, the
  adapter over a fake client, and a fake POS filling the contract with no Square type
  (AC-POS-12); Standalone, Square normalise, webhooks, Square catalog.

**Decisions**
- ADR-0075 (Proposed).

**Open issues**
- The legacy sync still calls the Square client directly until T3.12.

---

## 2026-11-19 — Stage 2 merged (PR #60)

**Implemented**
- PR #60 merged into `main` with a merge commit (`f9184b7`): T2.07 to T2.22 and the CI fixes
  (audit rule in the onboarding checklist, Postgres time limit 45 minutes, tests that failed
  across midnight UTC). T2.07–T2.22 are Completed; ADR-0058 to ADR-0074 are Accepted.

**Verified**
- CI on `5bd4f4b`: Tests (SQLite), Tests (PostgreSQL 16), Lint and types, Dependency audit,
  Docker image and Standalone (no POS) all green.

**Open issues**
- "Standalone (no POS)" is not yet a required check (the `main` ruleset is the owner's).
- Open items carried by the tasks stay as recorded in their entries below.

---

## 2026-11-19 — T2.22 Standalone end-to-end suite (built on branch)

**Implemented**
- `tests/test_standalone.py`: a business signs up and runs every R1 workflow through the pages
  with every POS setting cleared and the Square client refusing to be built, ending with an exact
  ledger reconciliation and a paid subscription; AC-SAL-07 static checks (provider imports only in
  the three POS seams, no Square module outside `app/providers/`, the core never reaches the
  seams).
- `app/transform/square_normalize.py` moved to `app/providers/square/normalize.py`.
- CI job "Standalone (no POS)" with every Square variable empty.
- Found on the way: T2.19 had added a second business-profile form beside T1.04's; removed
  (`59acd5f`).

**Verified**
- The suite (3 tests), settings, Square normalise, catalog and write-back, webhooks, deployment,
  docs contract, locations, settings, permissions, isolation, web.

**Decisions**
- ADR-0074 (Proposed).

**Open issues**
- Making "Standalone (no POS)" a required check is a ruleset change for the owner; the M4 gate
  review reads it.

---

## 2026-11-19 — T2.21 Employee home and floor screens (built on branch)

**Implemented**
- `/app/floor` ("Today"): alerts without amounts, the floor tasks the role allows, large targets
  and one column on a phone; Employees land there after signing in; "Today" leads the menu.
- PD-14 "logged by" picker: on an Employee (shared) account the picked member is kept in the
  signed session per business and becomes the request's actor (`floor_person()` in
  `require_org()`); only active members, only from an Employee account.

**Verified**
- `tests/test_floor.py`: tasks by role (daily sales only once allowed), no money, where people
  land, the picked person named on waste and the account itself after clearing, refusals; auth,
  MFA, accounts, permissions, sessions, team, headers, async, isolation, waste, dashboard, web,
  scoped access; the floor screen and the waste flow (AC-WST-01) checked at 375 px on the demo
  database.

**Decisions**
- ADR-0073 (Proposed).

**Open issues**
- Playwright tests at 375 px (ID-08) wait for the browser test dependency.

---

## 2026-11-19 — T2.20-b Step 0 and the opening count (built on branch)

**Implemented**
- `onboarding` (migration `4ebc618f9510`); `app/transform/onboarding.py` (answers, skips);
  `app/onboarding.py`: `answer_payments()` (audited, routes the checklist, keeps the POS named),
  `set_skipped()`, a path-aware `checklist()` that reads without writing, `opening_count()`
  (`opening_balance` for items that never moved, a count variance for the rest).
- Dashboard: the step-0 question until answered, skip and "take it back up" on each step;
  `/app/onboarding/count` (one screen, display unit or package); isolation cases.

**Verified**
- `tests/test_onboarding.py`: routing and what is kept, skipping and resuming, the opening count
  (40 opened, 5 corrected to 8, a blank left alone, a negative refused), the dashboard flow;
  item import, isolation, permissions, dashboard, headers, migrations, ledger writers, async,
  scoped access, web, accounts, health flow; step 0 and the count page checked on the demo
  database.

**Decisions**
- ADR-0072 (Proposed).

**Open issues**
- AC-SAAS-10 is observed with a non-founder (manual); T2.22 adds the end-to-end onboarding test.

---

## 2026-11-19 — T2.20-a Item import, quick-add and checklist (built on branch)

**Implemented**
- `app/transform/item_import.py` (columns by common names, row checks), `app/item_import.py`
  (file kept by digest; every row tried through `create_item()` in a savepoint, rolled back for
  the preview, kept on import; quick-add through the same path).
- `/app/items/import` (upload, template CSV, preview with row errors, import) and
  `/app/items/quick-add`; `app/onboarding.py` `checklist()` computed from the business's records,
  on the dashboard for Owners and Administrators until done; isolation cases.

**Verified**
- `tests/test_item_import.py`: AC-INV-12 (150 rows, 3 bad: 147 imported, rows 149–151 reported
  with reasons, nothing kept by the preview), column names, refused files, a name already taken,
  the checklist, the pages; isolation, permissions, dashboard, catalog, headers, async, scoped
  access, web, health flow, entitlements, accounts; the checklist and an import checked on the demo
  database.

**Decisions**
- ADR-0071 (Proposed).

**Open issues**
- T2.20-b: step 0 ("How do you take payments today?"), the one-screen opening count, skipping a
  step.

---

## 2026-11-19 — T2.19 Settings module (built on branch)

**Implemented**
- `business_settings` and `modifier_scales` (migration `3636bfa718b2`, factors backfilled from
  the start); `app/transform/settings.py`, `app/business_settings.py` (profile, schedule, alerts,
  defaults, all audited; `alert_email_key()`).
- Settings take effect where read: count and adjustment review thresholds, the alert email's
  hour on the business's clock, the default production mode, units listed first in item forms;
  `scale_at()` gives the factor in effect at a sale's moment (AC-ADM-06).
- `/app/settings/business` and `/app/settings/alerts`, linked from the personal settings page.

**Verified**
- `tests/test_business_settings.py`: profile and schedule audited, AC-ADM-02 (alerts and the
  digest hour in New York time), thresholds, defaults, AC-ADM-06 (1.5 before, 2 after, the earlier
  sale keeps 1.5), the pages; consumption, counts, adjustments, products, catalog, migrations,
  jobs, headers, async, audit, permissions, isolation, alerts, email, recipes, web, production,
  daily sales; both pages and the units default checked on the demo database.

**Decisions**
- ADR-0070 (Proposed).

**Open issues**
- Adjustment reasons are the fixed R1 list; configurable ones need a reasons table (decision).

---

## 2026-11-19 — T2.18 Weekly summary email (built on branch)

**Implemented**
- `app/transform/reports.py`: `WeeklySummary`, `low_stock()`; `app/orchestration/reporting.py`:
  stock value, last week's waste cost at snapshot, money at risk, low stock, open exceptions;
  `recipients()` (Owners and members who see costs and financial reports, who want it).
- Email templates (HTML and text) and `/app/report` rewritten; the CLI `report` prints the new
  figures; `send_due_reports()` is due at the report day and hour on the tenant's clock.
- The old sales inputs (`sale_rows()`, `sold_item_names()`, `SaleRow`) removed.

**Verified**
- `tests/test_email.py` (the figures in the text and HTML parts, the subject, recipients by
  role), `tests/test_jobs.py` (due at 07:00 New York time, not 07:00 UTC), deployment, web,
  permissions, dashboard, reports, health flow, expiry, alerts, inventory, recipes, isolation,
  headers, async, entitlements, billing.

**Decisions**
- ADR-0069 (Proposed).

**Open issues**
- AC-ANL-07 (delivery through the email provider) is a staging check at merge.

---

## 2026-11-19 — T2.17 Reports II (built on branch)

**Implemented**
- `app/transform/analytics.py`: count-based usage per count interval, price changes, cost of
  sales coverage. `app/reports.py`: `cost_of_sales_report()`, `count_usage_report()`,
  `receiving_report()`, `margin_report()`; `counted_lines()` in `app/counts.py` (shared with
  reorder).
- `/app/reports`: cost of sales, count-based usage, receiving, price changes and margins
  sections; `/app/reports.csv?table=…` for every report table, linked from the reports, waste
  log and valuation pages.
- `location_filter` accepts an empty value as every location (the dashboard's "All" used to
  return 422); the isolation walker names `location`.

**Verified**
- `tests/test_reports_ii.py`: AC-ANL-08 worked example (pure and on the ledger, no sales),
  AC-ANL-04 coverage, discrepancies and a 25 % price change, margins, every CSV table, money
  columns only with cost access, CSV figures equal the page's, empty and bad location; reports,
  reorder, isolation, permissions, web, dashboard, headers, async, counts, receiving, health
  flow, waste; the page and every CSV link checked on the demo database.

**Decisions**
- ADR-0068 (Proposed).

**Open issues**
- Count-based usage has no money column yet.

---

## 2026-11-19 — T2.16 Reports I (built on branch)

**Implemented**
- `app/transform/analytics.py` (pure): consumption split (sales, production, waste, manual),
  count variance (short and over), expiry losses and stock past its date; values per movement at
  its snapshot.
- `app/reports.py`: windows from each location's business days; waste reasons and batches read
  for expiry. `item_moves()` carries snapshot cost, the reversal flag and the source id.
- `/app/reports` (`reports.operational`, money behind cost access and financial reports), linking
  the waste report, as-of valuation and the weekly summary; "Reports" in the menu.

**Verified**
- `tests/test_reports.py`: AC-ANL-03 (split and ledger totals), AC-ANL-05 (a 02:00 movement with
  a 04:00 cutoff belongs to the day before), variance at snapshot unchanged by a cost override
  (AC-ANL-01), expiry losses and at-risk batches, the page; isolation, permissions, web,
  dashboard, waste, usage, reorder, ledger, headers, async, health flow; the page checked on the
  demo database.

**Decisions**
- ADR-0067 (Proposed).

**Open issues**
- CSV of the report tables arrives with T2.17.

---

## 2026-11-19 — T2.15 Reorder suggestions on ledger usage (built on branch)

**Implemented**
- Velocity reads the ledger (`item_moves()`, `consumption()` in `app/orchestration/views.py`):
  sales, production and usage records, reversals netted; the sales signal is recipe ingredients
  in effect or items used. Health, expiry, promotions and alerts read it.
- `app/transform/reorder.py` and `app/reorder.py` (`plan()`): ROR-FR-02 formula rounded to the
  purchase unit, count-based use when sales are incomplete or nothing recorded use (STD-FR-09),
  count first, order-by from lead time and delivery days, grouped by supplier.
- `/app/reorder`: window, cover and safety on the page, "why this number"; CSV grouped by
  supplier on every plan (E-05).
- `recipe_components` dropped (migration `2675519dc2bc`); the completeness notice reads recipes
  in effect; the demo seeds first recipes from the start and consumes its sales history.

**Verified**
- `tests/test_reorder.py` (AC-ROR-01 example, AC-ANL-08 counts, count first, order-by, supplier
  and receiving packs, CSV, no order path); health, expiry, promotions, alerts, dashboard,
  permissions, entitlements, billing, recipes, ledger, migrations, isolation, web, scanning;
  the demo reseeded and `/app/reorder` checked in the browser.
- Fixtures that built velocity from POS sales now post ledger consumption
  (`tests/ledger_helpers.py`: `consumed_on`, `counted_to`).

**Decisions**
- ADR-0066 (Proposed): par no longer sets the quantity; cover 7 days and safety 10 % by default,
  set on the page (no schema in this task).

**Open issues**
- Cover and safety as business settings (needs a migration).
- The completeness notice still treats a POS-counted item without a recipe as covered.

---

## 2026-11-19 — T2.14 Direct usage records (built on branch)

**Implemented**
- `app/transform/usage.py`: reasons, the form token, `UsageRuleError`.
- `app/usage.py`: `record_usage()` (one `usage` transaction of `manual_consumption` movements keyed
  `usage:<token>`, reason required, below zero refused without the override, `missing_cost` and
  `negative_balance` as for waste), `consumption()` (sales and manual usage kept apart per item),
  `records()`.
- `movements_in()` also carries each movement's time, person and reason.
- `/app/usage` (`sales.record`): the form, the week's consumption split, the records; "Usage" in
  the menu; isolation cases.

**Verified**
- `tests/test_usage.py`: stock changes and the record shows as manual usage beside sales use,
  one post per form, reason and quantity rules, below zero, the page; isolation, ledger,
  permissions, security headers, async, waste, daily sales, scoped access, consumption, docs.
- Fixed a timing flake in `tests/test_waste.py` (AC-WST-05): the void window is measured from the
  entry's `recorded_at`, not the module's `T0`, so a long run no longer fails it.

**Decisions**
- ADR-0065 (Proposed).

**Open issues**
- No void for a usage record (corrected by an adjustment or a count).

---

## 2026-11-19 — T2.13 Sales file import (built on branch)

**Implemented**
- `app/transform/imports.py` (pure): CSV reading, column guessing, date parsing, daily totals per
  name, name matching.
- `import_mappings`, `import_names`, `sales_imports` (migration `68df2db99f00`).
- `app/sales_import.py`: `upload()` (type from bytes, Excel refused, stored tenant-scoped),
  `save_mapping()`, `teach()`, `preview()` (days, unmatched names, days another source owns),
  `post()` (one `file_import` transaction per day, consumption in the request, the import source
  bounded by the next source of record).
- `/app/sales/import`: upload, columns, matching, preview, post; "Import" in the menu.

**Verified**
- `tests/test_sales_import.py`: AC-SAL-04 (unmatched listed, matched days posted, re-import adds
  nothing), learned names, saved columns, a hand-entered day skipped, file types, the pages;
  isolation, sales, daily sales, permissions, scoped access, security headers, migrations,
  consumption, sessions; ruff, mypy, docs checker.
- Fixed `test_dm3_…` in `tests/test_migrations.py`: its raw tenant insert lacked the NOT NULL
  columns added at T2.08 and T2.12.

**Decisions**
- ADR-0064 (Proposed).

**Open issues**
- XLSX is not read: needs `uv add openpyxl` (approved, ID-23) and a reader hook.

---

## 2026-11-19 — T2.12 Standalone daily sales entry (built on branch)

**Implemented**
- `app/daily_sales.py`: `save_day()` (one manual daily transaction per location and day, the same
  values record nothing, a changed day needs a reason carried to the reversal, consumption posted
  in the request with the job as the net, POS days refused, a manual source started or extended
  back), `missing_days()` (`sales_missing` for open hand-entry days of the last week).
- `extend_source()` in `app/sales.py`; the correction reason through `record_sale()`,
  `queue_consumption()` and `consume_sale()`.
- PD-37: `tenants.employees_enter_sales` (migration `e557269f9eb1`) and `member_permissions()`,
  used by `require_org()` and the menus.
- `/app/sales/daily`: the grid, most sold first, and the Employee setting.

**Verified**
- `tests/test_daily_sales.py`: AC-SAL-02, -03, -05, -06, PD-37, the page; permissions, team,
  sessions, sales, consumption, jobs, alerts and the full isolation suite.

**Decisions**
- ADR-0063 (Proposed).

**Open issues**
- Optional modifier counts on the daily grid (PD-38) are not on the screen.

---

## 2026-11-19 — T2.11-b Invoices as receivings and the reading cap (built on branch)

**Implemented**
- `apply_document()` records a posted receiving for the invoice (`record_invoice()`): supplier
  by name, lines linked to the invoice's receipt transaction, prices checked against supplier
  items, costs changed without `receiving.edit_costs` flagged in `receiving_discrepancy`.
- `read_later()` stops queueing extraction at `extraction_daily_cap` (40) per business in 24
  hours and points the document to entry by hand (RCV-FR-14).

**Verified**
- `tests/test_receivings.py`: an applied invoice is a posted receiving with its price flagged; an
  Employee's cost change is flagged; the cap; with the existing receiving, invoice, scanning,
  jobs and isolation tests.

**Open issues**
- Concurrency of two simultaneous posts is covered by the conditional update and tested
  sequentially; a two-session Postgres test is still to add.

---

## 2026-11-19 — T2.11-a Receivings on the ledger (built on branch)

**Implemented**
- `receivings` and `receiving_lines` (migration `ebcbee00f30e`, DM-12 history for applied
  documents with no new movements); `app/receivings.py`: drafts with invoiced/arrived/accepted
  lines (supplier packs convert), posting exactly once, a `receipt` per accepted line into a
  batch when dated, price into the item's cost and the supplier item's last price (flagged at
  10 %), discrepancies into `receiving_discrepancy`, corrections by reversal and a new line.
- `/app/deliveries`: start, add lines, post, correct; a Deliveries link in the menu.

**Verified**
- `tests/test_receivings.py`: AC-RCV-01, -05 (a second post is refused), -06, -07 with AC-PRC-02,
  -08, a dated line's batch, the pages; the DM-12 migration test; isolation cases for the six
  new routes; the existing receiving flow and supplier tests.

**Decisions**
- ADR-0062 (Proposed).

**Open issues**
- T2.11-b: invoice review through receivings, extraction as a capped job, Employee cost flags.
- AC-RCV-05 is tested sequentially; the concurrent Postgres test comes with T2.11-b.

---

## 2026-11-19 — T2.10 Suppliers and supplier items (built on branch)

**Implemented**
- `suppliers` and `supplier_items` (migration `30d75bcd3fd3`, DM-11 backfill from free-text names
  on items and documents); `app/suppliers.py`: create, edit, deactivate, supplier items with
  purchase unit and pack in base units, one preferred per item, `record_price()` with
  `price_variance` at 10 % or more, purchase history from deliveries.
- `/app/suppliers`: list, add, detail with items and deliveries; a Suppliers link in the menu.

**Verified**
- `tests/test_suppliers.py` (AC-PRC-01, -02, PRC-FR-08, the pages), the DM-11 migration test,
  isolation cases for the five new routes.

**Decisions**
- ADR-0061 (Proposed).

---

## 2026-11-19 — T2.09 Production runs (built on branch)

**Implemented**
- `production_orders` (migration `240830e94f98`, also `production` as a cost and batch source);
  `app/production.py` (`propose()`, `record_run()`, `void_run()`): one `production` transaction
  per run, inputs taken soonest-expiry first, the actual yield into a new batch with use-by and
  a readable code, cost over actual yield (unknown if an input has none), set as the item's
  cost; short inputs allowed with `negative_balance`; void by the recorder for 30 minutes, then
  `production.void` with a reason.
- `/app/production`: choose, multiplier, inputs against on hand, actual yield, the label.

**Verified**
- `tests/test_production.py`: AC-PRD-01, -02, -03, -05, -06, -07, PD-15 and the page;
  isolation cases for the three new routes; costs, ledger writers, batches, consumption.

**Decisions**
- ADR-0060 (Proposed).

**Open issues**
- Yield correction after completion (PRD-FR-13, via WF-26) and planned orders (R2) are not built.

---

## 2026-11-19 — T2.08 Expiry queue and auto-dispose (built on branch)

By the owner's choice (2026-11-19, "skip PR's ... continue building"), tasks are now built one
after another on the stacked branch from `t2.07-waste`, committed without a pull request; T2.08
stands on T2.07, which is open as PR #60.

**Implemented**
- Alert window (BAT-FR-09): `tenants.expiry_alert_days` (2), item and category overrides
  (migration `0662af2faff6`); the evaluation opens `expiring_soon` once per item when a lot
  enters the window at its location's day (AC-BAT-06).
- Dispose action on the queue (`dispose_batch()`, BAT-FR-10): waste, reason past its date,
  from that batch.
- Auto-dispose (`dispose_expired()`, BAT-FR-11, PD-29): off by default; writes off expired
  prepared batches at the start of the evaluation job, by the system, and waits while a
  location's sales are pending (AC-BAT-07).
- Use-by label text on a prepared batch's page (BAT-FR-14); expiry settings on `/app/expiring`
  (audited), the item's window on its form.

**Verified**
- `tests/test_expiry_actions.py`: AC-BAT-06 (once, item override, outside the window), AC-BAT-07
  (off by default, prepared only, waits for pending sales), the Dispose route, settings and
  audit, the use-by label.
- Locally: expiry, alerts, waste, batches, jobs, catalog, exceptions, health, dashboard and the
  isolation cases for the new route; ruff, mypy, the docs checker.

**Decisions**
- ADR-0059 (Proposed).

**Open issues**
- Category overrides are read but have no screen yet.
- PD-14's "logged by" picker on shared devices (WST-FR-03) is still to build (noted at T2.07).

---

## 2026-11-19 — T2.07 Waste module

**Implemented**
- Migration `2f829ccb897e`: `waste_reasons`, `waste_events`, `waste_lines`; `app/waste.py` is
  their only writer.
- Recording (`record_waste()`): an item in any of its units or packages, or a product size
  expanded through the recipe in effect (`resolve_variation()`, AC-WST-04); one `waste`
  transaction keyed `waste:<id>`, costed at that moment; a chosen batch explicit, else the
  soonest-expiring; below zero refused without the override (DR-08), a Manager's raises
  `negative_balance`; no cost posts at zero and raises `missing_cost`.
- Reasons: the twelve defaults written on first use, renamed, archived and added (audited as
  settings); each event keeps the name it was logged with.
- Void (`void_waste()`): a reversal at the waste's own moment; the logger for 30 minutes, then
  `waste.void` with a reason (AC-WST-05).
- Reading from the ledger only (DR-33): `logged()`, `report()` (reason, item, product, person,
  top items by cost) and `found_short()` (counts' missing stock, shown apart).
- Screens: `/app/waste` (choose, then quantity, reason, save; recent entries with Void) and
  `/app/waste/log` (filters, entries, report, found short, reasons); a Waste link in the menu.

**Verified**
- `tests/test_waste.py`: AC-WST-02, -03/-08 (2 lb of carrots appear as exactly 2 lb and one
  cost; never sales or production consumption), -04, -05, -06/-07, the chosen and inferred
  batch, DR-08 for an Employee and a Manager, reasons, an uncosted item, and the pages.
- `tests/test_isolation.py`: the four waste routes that take identifiers refuse another
  business's.
- Locally the touched areas and the cross-cutting rule tests; ruff, mypy, the docs checker.
  CI runs the full suite.

**Decisions**
- ADR-0058 (Proposed); ADR-0057 → Accepted.

**Open issues (not in T2.07)**
- A photo on a waste entry (WST-FR-01, optional).
- Choosing the person on a shared device (WST-FR-03, PD-14); the signed-in member is the actor.
- Picking the related sale or production order on the form (WST-FR-11); the fields exist.

**Files changed**
- `app/transform/waste.py`, `app/waste.py`, `app/web/waste.py`, templates `waste.html`,
  `waste_log.html` (new); `app/models.py`, `app/access/scoped.py`, `app/consumption.py`,
  `app/ledger/history.py`, `app/main.py`, `app/web/templates/base.html`; migration
  `2f829ccb897e`; `tests/test_waste.py` (new), `tests/test_isolation.py`; ADR-0057, ADR-0058 and
  the index; the task index (T2.06 → Completed); CLAUDE.md; this log.

**Next task**
- T2.08 Expiry queue and auto-dispose (depends on T2.07), or T2.09 Production runs.

---

## 2026-11-19 — T2.06 completed

**Verified**
- At the owner's request ("Yes, merge when green"), PR #59 (T2.06-b) was merged with a merge
  commit (`6fd3926`) after all five required jobs passed on `a170e27`.

**Files changed**
- This log; ADR-0057 → Accepted; the task index (T2.06 → Completed).

---

## 2026-11-19 — T2.06-b Batch history, batch counts and shortfall

**Implemented**
- Batch page `/app/expiring/batches/{id}` (`batch_view()`, `batch_history()`): what the batch
  holds, its status, and every movement with what it held after and how its batch was chosen
  (AC-BAT-08). Each lot on the expiry page links to it; item history labels assignments "Dated".
- `count_batch()` / `post_batch_count()`: one batch counted on its own, the difference posted
  under the balance lock as an explicit `count_variance` on it (BAT-FR-13).
- `batch_shortfall` from the stock evaluation: stock of a batch-tracked item that no batch holds,
  either way, until dated or counted (DR-13, AC-BAT-04).
- "Batch used first" on the item form (`update_item(batch_order=...)`), audited (BAT-FR-05).

**Verified**
- `tests/test_batches.py`: history with running remaining and allocation modes; a batch count
  moves the batch and the item, a matching count posts nothing; the page shows history and
  takes a count; shortfall opens for undated stock and resolves once dated, and opens for a
  sale beyond every batch; the batch order is saved and audited.
- `tests/test_isolation.py`: both new routes refuse another business's batch.
- Locally the touched areas only (batches, isolation, catalog, web, expiry, alerts, exceptions,
  dashboard, health): all passed; ruff, mypy, the docs checker clean. CI runs the full suite.

**Decisions**
- ADR-0057 (Proposed); ADR-0056 → Accepted.

**Files changed**
- `app/batches.py`, `app/ledger/history.py`, `app/ledger/posting.py`,
  `app/orchestration/alerts.py`, `app/items.py`, `app/web/dashboard.py`, `app/web/catalog.py`,
  `app/web/stock.py`, templates `batch.html` (new), `expiring.html`, `catalog_item.html`;
  `tests/test_batches.py`, `tests/test_isolation.py`; ADR-0056, ADR-0057 and the index; the task
  index; CLAUDE.md; this log.

**Next task**
- After T2.06: T2.07 Waste module (depends on T2.06, T2.02).

---

## 2026-11-19 — T2.06-a completed

**Verified**
- At the owner's request ("merge now"), PR #58 was merged with a merge commit (`aa9766e`).
- CI on its first head `61fd2cf` failed on PostgreSQL in the DM-10 downgrade; the fix
  `4cd6bd6` passed all five required jobs (SQLite: 1064 passed, 29 skipped; PostgreSQL 16:
  1093 passed, 0 skipped).
- From here, by the owner's choice (2026-11-18), CI is checked once at merge and not watched
  afterwards; `main`'s run after this merge was not followed.

**Files changed**
- This log; ADR-0056 → Accepted.

---

## 2026-11-18 — T2.06-a Movement-level batch allocation

**Implemented**
- A movement names its batch and a batch holds the sum of its movements (`batch_remaining()`).
  The posting service splits any decrease posted without a batch across the item's batches at
  that location, under the balance lock, in the item's `batch_order`:
  - soonest expiry first (FEFO, the default) or first received first (FIFO);
  - each part marked `inferred`; a batch chosen by a person is `explicit`;
  - what no batch holds leaves undated; a reversal gives stock back to the batches it took from.
  - Sales consumption (T2.05) is now allocated this way (WF-12 step 6, moved here by the owner).
- `batch_assignment`, a net-zero kind and movement type, moves stock between a batch and
  undated stock (`assign_batch()`).
- `app/batches.py`: a dated receipt (receiving, barcode scan) creates its batch and receives
  into it; `date_stock()` dates stock on the shelf, only what no batch holds; `undate_batch()`
  moves a wrongly dated batch's stock back to undated, and the batch stays (probe R6 retired).
- Expiry positions, coverage and the items list read each batch's remaining from the ledger.
- Migration `77e8f4d7dad6` (DM-10): `inventory_items.batch_order`, `stock_batches.lot_code`, the
  new kind and type in the ledger CHECKs, and one assignment per existing batch giving it what
  the product showed it holding; no balance changes.

**Verified**
- `tests/test_batches.py`:
  - FEFO/FIFO order and taking across batches with a shortfall (pure);
  - AC-BAT-01: a dated delivery is one batch holding what arrived, received explicitly;
  - AC-BAT-02: a sale takes the sooner-expiring batch (FEFO) or the first received (FIFO);
  - AC-BAT-03: sales inferred, a chosen batch explicit;
  - a sale beyond every batch leaves undated stock short; a reversal gives stock back;
  - dating stock on the shelf and removing a wrong date keep every batch (also through the page);
  - DR-14/AC-BAT-05: an expired batch stays an exception until a count accounts for it, then
    resolves;
  - AC-BAT-04 as a property over random sequences: no batch below zero, the stock row equals
    the movements, nothing leaves undated while a batch holds stock.
- `tests/test_migrations.py`: DM-10 gives two lots 6 and 24 of 30 on hand; the downgrade clears it.
  - The first CI run failed on PostgreSQL in this downgrade: it deleted the assignment
    movements while `stock_balances.last_movement_id` still named them (SQLite does not
    enforce that key). The downgrade now re-points each balance first.
- Tests that made batches as bare rows now date ledger stock (`tests/batch_helpers.py`); tests
  that changed quantities by hand now count through the ledger.
- Full suite, ruff, mypy and the docs checker on this branch; CI evidence in the pull request.

**Decisions**
- ADR-0056 (Proposed); ADR-0055 → Accepted.

**Open issues**
- T2.06-b: batch history with running remaining (AC-BAT-08), a batch's own count (BAT-FR-13),
  `batch_shortfall` for undated stock of batch-tracked items (DR-13), the batch order on the item
  form.

**Files changed**
- `app/transform/batches.py`, `app/batches.py` (new); `app/ledger/posting.py`,
  `app/transform/ledger.py`, `app/transform/expiry.py`, `app/models.py`,
  `app/orchestration/views.py`, `app/orchestration/receiving.py`,
  `app/orchestration/scanning.py`, `app/web/dashboard.py`, `app/web/templates/app/expiring.html`,
  `app/items.py`, `app/cli.py`; migration `77e8f4d7dad6`; `tests/test_batches.py`,
  `tests/batch_helpers.py` (new) and the tests that made batches; the R6 probe retired; ADR-0055,
  ADR-0056 and the index; the task index; CLAUDE.md; this log.

**Next task**
- T2.06-b.

---

## 2026-11-18 — T2.05 completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #57 (T2.05-b) was merged with a merge commit
  (`5c5fab8`).
- CI on its head `4c1d2ec`, all five required jobs green:
  - SQLite: 1052 passed, 28 skipped;
  - PostgreSQL 16: 1080 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- On `main` at `5c5fab8` after the merge, all five required jobs passed.

**Files changed**
- This log; ADR-0055 → Accepted; the task index (T2.05 → Completed).

---

## 2026-11-18 — T2.05-b Sale consumption posting

**Owner's decisions** ("Yes, as proposed", 2026-11-18)
- Drop `sales_daily` now (DM-7 contract; destructive, approved).
- Keep `recipe_components` until T2.15 moves velocity to ledger usage.
- Post sales without batches; T2.06 adds inferred FEFO allocation for sales.

**Implemented**
- `consume_sale()` in `app/consumption.py`, run by a `consume_sale` job that `record_sale()`
  queues:
  - only the latest revision of a sale, completed and counted, holds stock; an earlier
    revision's posting is reversed at its own moment;
  - the latest's lines are resolved at the sale's moment and posted as one `sale` transaction
    (`sale:<id>:r<rev>`) of `sale_consumption` at its location, costed at that moment;
  - each line records its recipe version and becomes `posted` or `gap`; a repeat posts nothing;
    a failure leaves the lines `pending` for the queue's retry.
- Gaps raise `unmapped_product` on what to fix (the POS item, the size, the add-in, the
  prepared item, or the item a location does not stock), adding to the open one per sale;
  uncosted use raises `missing_cost`. The exceptions link to the product or item.
- `reprocess_sale()` reverses what a sale holds and posts it afresh (`:p<n>`).
- `standing()` and `posted_count()` in `app/ledger/posting.py`: a source's unreversed postings.
- Migration `1da987c1c195`: the `consume_sale` job kind; lines recorded before it marked
  `skipped` (history is never replayed); `sales_daily` dropped, its downgrade rebuilding it.
- `record_sale(consume=False)` keeps history unconsumed: the demo's past days use it.

**Verified**
- `tests/test_consumption.py` (posting):
  - a sale posts once, at its moment and location, and a repeat posts nothing;
  - a sale at one location never touches another's stock;
  - a sale after a same-day count is consumed;
  - a correction gives back what the first revision took;
  - every gap is an exception and the rest still posts;
  - reprocessing after the gap is fixed posts again once;
  - uncounted and history sales are never consumed;
  - a failure leaves the lines pending and the retry posts them.
- `tests/test_migrations.py`: the T2.04 round trip still restores `sales_daily` (now rebuilt
  by this downgrade).
- Full suite, ruff, mypy and the docs checker on this branch; CI evidence in the pull request.

**Decisions**
- ADR-0055 (Proposed); ADR-0054 → Accepted.

**Open issues**
- A sale that arrives after a later count of its items still posts at its own moment; late
  order sales against counts are decided with Square order lines (T3.05).

**Files changed**
- `app/consumption.py`, `app/sales.py`, `app/jobs.py`, `app/transform/jobs.py`,
  `app/ledger/posting.py`, `app/exceptions.py`, `app/models.py` (`SalesDaily` removed),
  `app/cli.py`; migration `1da987c1c195`; `tests/test_consumption.py`,
  `tests/test_ledger_writers.py`; ADR-0054, ADR-0055 and the index; the task index (T2.05,
  T2.06); DATA_MIGRATION_ROADMAP (DM-7, DM-9); CLAUDE.md; this log.

**Next task**
- T2.06 Batch allocation refactor, or the next task the owner chooses.

---

## 2026-11-18 — T2.05-a completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #56 was merged with a merge commit (`d7b5a77`).
- CI on its head `0dc82d3`, all five required jobs green:
  - SQLite: 1044 passed, 28 skipped;
  - PostgreSQL 16: 1072 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- On `main` at `d7b5a77` after the merge, all five required jobs passed.

**Files changed**
- This log; ADR-0054 → Accepted.

---

## 2026-11-18 — T2.05-a Consumption resolver and production mode

**Implemented**
- `app/transform/consumption.py` (pure): one sold line becomes what it used, in base units
  (WF-12 steps 1 to 5).
  - The size's recipe divided by its yield; scale modifiers multiply its lines but never
    packaging; add modifiers add their own recipe per time chosen, per item, unscaled.
  - Made to order replaces a prepared item by what its recipe is made of, recursively; made
    ahead uses the prepared item. Never both (DR-18).
  - Gaps: `unmapped_product`, `no_recipe`, `add_without_recipe`, `no_production_recipe`. The
    rest of the line still resolves.
- `app/consumption.py`: loads a recorded sale's lines with every recipe version in effect at
  the sale's moment (`occurred_at`, or the end of its business day for a day entered whole).
- Production mode per product (PRD-FR-11): `products.production_mode` (migration
  `b3f5d8e2a147`), set on the product page and audited.
- Nothing posts to the ledger yet: that is T2.05-b.

**Verified**
- `tests/test_consumption.py`: AC-RCP-04 (light ice x 1.15 with the cup unscaled, two pumps as
  an add-in), AC-PRD-04 (made ahead uses the juice, made to order its ginger, never both), a
  prepared item inside a prepared item, every gap, the recipe in effect at the sale's moment,
  and an unmapped POS line kept as a gap.
- `tests/test_products.py`: a Manager sets a product made ahead on its page; a wrong value is
  refused.
- Full suite, ruff, mypy and the docs checker on this branch; CI evidence in the pull request.

**Decisions**
- ADR-0054 (Proposed).

**Open issues**
- **Owner's decision needed before T2.05-b:**
  - dropping `sales_daily` and `recipe_components` (DM-7 and DM-9 contract) is destructive;
  - WF-12 step 6 (batch allocation, FEFO marked inferred) needs T2.06's movement-level
    batches. Proposed: T2.05-b posts without batches; T2.06 adds inferred allocation for
    sales.

**Files changed**
- `app/transform/consumption.py`, `app/consumption.py` (new); `app/transform/products.py`,
  `app/models.py`, `app/products.py`, `app/web/products.py`,
  `app/web/templates/app/product.html`; migration `b3f5d8e2a147`;
  `tests/test_consumption.py` (new), `tests/test_products.py`; ADR-0054 and its index; the
  task index; CLAUDE.md; this log.

**Next task**
- T2.05-b: posting `sale_consumption`, reprocessing and gaps as exceptions.

---

## 2026-11-18 — Fix completed: the dated job test

**Verified**
- At the owner's request ("Yes, merge it"), PR #55 was merged with a merge commit (`1084eb5`).
- CI on `main` at `1084eb5`, all five required jobs green:
  - SQLite: 1031 passed, 28 skipped;
  - PostgreSQL 16: 1059 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.

**Files changed**
- This log.

---

## 2026-11-18 — Fix: a job test that failed once its fixed date had passed

**Found**
- After PR #54 merged, `main`'s CI failed on both databases with one test:
  `tests/test_jobs.py::test_a_failing_job_retries_with_back_off_then_dead_letters_into_an_exception`.
  - SQLite: 1 failed, 1030 passed, 28 skipped.
  - PostgreSQL 16: 1 failed, 1058 passed.
- **Cause** (in T1.20's test, not in T2.04): the test drains on a fixed clock at
  2026-11-16 07:00, but queued its job at the real time. From 16 Nov on, the job was not yet
  due on the test's clock, so nothing ran.

**Fixed**
- The test queues both its jobs at its own clock (`run_at=clock.now`). Nothing in the app
  changes.

**Verified**
- `tests/test_jobs.py`: 11 passed, 1 skipped (the Postgres-only test), on 2026-11-18.
- The full suite on this branch's CI is recorded in the pull request.

**Files changed**
- `tests/test_jobs.py`; this log.

---

## 2026-11-18 — T2.04 completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #54 was merged with a merge commit (`961fa27`).
- CI on its head `b9839e4`, all five required jobs green:
  - SQLite: 1031 passed, 28 skipped;
  - PostgreSQL 16: 1059 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- On `main` after the merge, both test jobs failed on one date-dependent job test. The fix
  above corrects it; the other three jobs passed.

**Files changed**
- This log; ADR-0053 → Accepted; the task index (T2.04 → Completed).

---

## 2026-11-14 — T2.04 Sales model and sources

**Implemented**
- **Six tables** (migration `9c4e1b7a2d05`, ADR-0053):
  - `sales_sources`: kind, provider, business days from and to, whether it is the source of
    record;
  - `sales_transactions`: source reference, revision, time or business date, status, money;
  - `sales_transaction_lines` with `sales_line_modifiers`: an owned variation or an unmapped
    POS item by reference, quantity, money, consumption status, and the recipe version slot for
    T2.05;
  - `sales_returns` with `sales_return_lines`.
- **`app/sales.py`, the only writer:**
  - a transaction's business date is its location's;
  - its origin comes from its source and never changes (DR-34);
  - a resend that changes nothing adds nothing, and a changed one is the next revision;
  - `daily_sales()` is the one reader.
- **One source of record per location and business date** (DR-31): an overlapping source of
  record is refused. A sale from a source that is not of record is kept, its lines skipped,
  never counted, and raises `sales_source_overlap`.
- **DM-7 freeze:**
  - **Writers moved:** the legacy Square sync and the demo seed record each day as one daily
    transaction (from a POS source created on first use, extended back if older days arrive
    later).
  - **Readers moved:** velocity, Square-tracked depletion, reports, the dashboard banner and
    the sold-without-a-recipe list read `daily_sales()`.
  - Nothing writes `sales_daily`.
- **History:** each location's `sales_daily` days were backfilled as daily transactions.
- **Tests:** they now record sales through `tests/sales_helpers.sold_on()`.

**Verified (locally, SQLite)**
- `tests/test_sales.py` (9):
  - the pure rules (one source per date, a shared day refused, line checks);
  - **the acceptance:** a manual source overlapping the POS is refused. After the POS stops
    on the 11th, manual takes over on the 12th, and a POS sale for the 12th is kept but
    skipped. It raises `sales_source_overlap` for that location and day, and only the
    counted sale is read;
  - a repeated resend adds nothing, and a changed one is revision 2 with the first marked
    corrected; modifiers are kept;
  - 02:30 in New York with a 04:00 cutoff belongs to the evening before;
  - the legacy Square feed becomes daily transactions: once, nothing on the next sync, and a
    revision when a day changes;
  - a return is one per source reference;
  - sales are written in one place.
- `tests/test_ledger_writers.py`: `sales_daily` joins the frozen tables.
- `tests/test_migrations.py`: the backfill (source, days, lines) and the downgrade keeping
  `sales_daily`.
- The six tests that wrote `sales_daily` (velocity, expiry, health, promotions, costing,
  dashboard) pass through the new model.
- **Parity:** on the migrated demo database, the 126 item-days read through `daily_sales()`
  equal `sales_daily` exactly, and velocity computes.
- Full suite 1031 passed, 28 skipped (the Postgres-only tests); ruff, mypy and the docs checker clean.

**Files changed**
- **New:**
  - `app/transform/sales.py`, `app/sales.py`;
  - migration `9c4e1b7a2d05`;
  - `tests/test_sales.py`, `tests/sales_helpers.py`, ADR-0053.
- **Changed:**
  - `app/models.py`, `app/access/scoped.py`;
  - `app/load/upsert.py`, `app/cli.py` (demo), `app/orchestration/views.py`,
    `app/orchestration/dashboard.py`, `app/costing.py`;
  - six test files moved onto the helper, `tests/test_ledger_writers.py`,
    `tests/test_migrations.py`;
  - CLAUDE.md, the data migration roadmap (DM-7 invariant), ADR-0052 → Accepted, the ADR
    index, the task index (T2.03 → Completed, T2.04 → In review) and this log.

**Decisions (for the owner, ADR-0053)**
- **Writer and reader moved, not dropped:** freezing `sales_daily` means moving its writer and
  readers, not just dropping the writer. Otherwise Square sales would stop reaching velocity and
  reorder until T3.05.
- **History copied:** `sales_daily` history is backfilled into the new model so the figures
  continue. Nothing is replayed into the ledger.

**Next task**
- T2.05 Consumption engine.

---

## 2026-11-14 — T2.03 completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #53 was merged with a merge commit (`73011f1`).
- CI on its head `b4896b6`, all five required jobs green:
  - SQLite: 1022 passed, 27 skipped;
  - PostgreSQL 16: 1049 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.

**Files changed**
- This log; ADR-0052 → Accepted; the task index (T2.03 → Completed).

---

## 2026-11-13 — T2.03 Recipe costing, margins, completeness

**Implemented**
- **Pure costing** (`app/transform/costing.py`, ADR-0052):
  - each line costs its base quantity × the ingredient's cost basis;
  - ingredients and packaging are totalled apart, then divided by the yield;
  - an ingredient with no cost is listed and left out, never zero;
  - the margin is price − cost per serving, "estimated at today's costs", and claimed only
    with no gaps and a price.
- **`app/costing.py`** (read-only):
  - costs at one location, the one asked for or else the first;
  - a prepared item with no cost of its own is costed from its production recipe, and unknown
    if any input is;
  - `size_costs()`, `recipes_using()` (directly or through prepared items), `impact()`,
    `cost_changes_from()` and `sold_without_recipe()`.
- **Screens** (costs only with `inventory.view_costs`):
  - the recipe card's cost panel: line costs, ingredients and packaging, cost per serving (or
    per batch), gaps, price and estimated margin;
  - cost and margin on each size of the product page;
  - `/app/catalog/{item}/recipes`: the item's latest cost change and every affected recipe,
    with cost and margin before and after;
  - a received delivery's page lists the cost changes it made and links to that view;
  - `/app/products` lists the sizes sold in the last 30 days with no recipe, with counts and a
    link to write it (POS-counted items left out);
  - the item page links to its recipes.
- An isolation case for the new id route.

**Verified (locally, SQLite)**
- `tests/test_costing.py` (4):
  - **the pure rules:** 104 cents of ingredients + 10 of packaging = 114. A line without a
    cost is listed. Two servings halve the cost. The margin is $6.93 (92.4%), estimated; a gap
    or a missing price claims no margin. An unknown input makes a prepared item unknown;
  - **AC-RCP-03:**
    - the 16 oz card shows "Ingredients $1.04", "packaging $0.10" and "$1.14 a serving (at
      least)", and names Ginger juice as having no cost, with no margin claimed;
    - once the juice has a production recipe (450 g of ginger making 0.5 l), the card shows
      $1.68 a serving and a $5.82 (77.6%) margin, and the product page shows the same;
    - an Employee sees neither page with any money;
  - **AC-RCP-07:** a receipt moving milk from 0.2 to 0.5 cents a ml is listed on the delivery
    page as "1 recipe affected". The view shows the 12 oz going from $0.40 to $1.00, and its
    margin from $6.10 to $5.50. An Employee gets 403;
  - **AC-RCP-08:** a mango smoothie (7) and water (3) are listed; a 40-day-old sale and a
    POS-counted cola are not. Writing the smoothie's recipe removes it, and only roles that
    can edit see "Write the recipe".
- **By hand, in the preview, on the demo database:**
  - the 16 oz card shows $0.58 a serving and a 92.2% estimated margin;
  - after setting Whole milk to $1.40/L, its recipes page listed six recipes with before,
    after and margins;
  - at 375 px wide, no horizontal scroll;
  - no console or server errors.
  - The walk-through found two problems, both fixed here: a first cost compared against
    nothing, and a change that did not match the rounded figures beside it.
- Full suite 1022 passed, 27 skipped (the Postgres-only tests); ruff, mypy and the docs checker clean.

**Files changed**
- **New:**
  - `app/transform/costing.py`, `app/costing.py`, `app/web/costing.py`;
  - the template `item_recipes.html`;
  - `tests/test_costing.py`, ADR-0052.
- **Changed:**
  - `app/web/recipes.py`, `app/web/products.py`, `app/web/receiving.py`, `app/main.py`;
  - the templates `recipe.html`, `product.html`, `products.html`, `receiving_review.html` and
    `catalog_item.html`;
  - `tests/test_isolation.py`;
  - CLAUDE.md, the ADR index, the task index (T2.02 → Completed, T2.03 → In review) and this
    log.

**Decisions and findings**
- Costs are per location, with a switch, rather than averaged; ADR-0052 records why.
- Until T2.05, the dashboard's completeness banner still follows `recipe_components` (what
  velocity uses), while the products list follows the new recipes.

**Next task**
- T2.04 Sales model and sources.

---

## 2026-11-13 — T2.02 completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #52 (T2.02-b) was merged with a merge commit
  (`417d143`).
- CI on its head `04b7226`, all five required jobs green:
  - SQLite: 1017 passed, 27 skipped;
  - PostgreSQL 16: 1044 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.

**Files changed**
- This log; the task index (T2.02 → Completed).

---

## 2026-11-13 — T2.02-b Versioned recipes: editor and staff card

**Implemented**
- **The staff recipe card** at `/app/recipes/{kind}/{owner_id}`, for a size, an "adds
  ingredients" modifier or a prepared item (`recipe.view`):
  - the version in use with its yield, lines (packaging marked) and instructions;
  - any version scheduled for later;
  - every version, with when it starts, who saved it and what changed (RCP-FR-08);
  - no cost anywhere (AC-RCP-09).
- **The editor** (`recipe.edit`, plus `production_recipe.edit` for a prepared item, under the
  write rule):
  - ingredient rows with an item picker, an amount, and a unit field suggesting every unit and
    package; a packaging tick; yield (servings, or batch amount and unit); instructions;
  - an optional later start in the business's own time zone;
  - "start from" buttons for the product's other sizes, which scale every line except packaging
    and bring the instructions along;
  - a mistake comes back explained, with what was typed kept, and nothing saved.
  - Saving adds a version and says so ("Earlier sales keep their version").
- **Ways in:** "Recipe" links on each size and each "adds ingredients" modifier, and a
  "Production recipe" button on prepared and finished items.
- **Change notes:** `what_changed()` lists added, removed and changed lines, packaging changes,
  yield and instructions.
- Isolation cases for the three new id routes.

**Verified (locally, SQLite)**
- `tests/test_recipe_screens.py` (6):
  - **AC-RCP-01 on screen:** a Manager's 16 oz recipe in mixed units saves, with packaging
    and instructions shown. An unconvertible line is refused, naming the item, keeping the
    entry and saving nothing;
  - a repeated save adds nothing, and an edit is listed as "Milk 200 ml to 240 ml" with who
    saved it;
  - a version set for tomorrow is announced while version 1 stays in use, and a start in the
    past is refused;
  - **AC-RCP-06 on screen:** start from 12 oz fills 160 ml and 12 g, keeps one cup, and brings
    the instructions;
  - **AC-RCP-09:** an Employee reads the card with no amount of money or cost, and gets 403 on
    the editor and on saving;
  - a prepared item's production recipe keeps its 0.5 l yield; a raw item has none; the links
    are on the item and product pages.
- `tests/test_recipes.py` (12, one new): the change notes, and packaging kept unscaled.
- **By hand, in the preview, on the migrated demo database:**
  - the demo Latte reads as version 1 "from the start";
  - wrote Golden State 12 oz (milk, syrup, cup, instructions);
  - ticking the cup as packaging made version 2, noted as such;
  - "start from 12 oz" on 16 oz filled 320 ml, 20 ml and still 1 cup;
  - no horizontal scroll at 375 px on the editor or the card;
  - no console or server errors.
  - The walk-through found two problems, both fixed here: the cup scaling to 1.33, and a
    packaging-only change listed as "no change".
- Full suite 1017 passed, 27 skipped (the Postgres-only tests); ruff, mypy and the docs checker clean.

**Files changed**
- **New:**
  - `app/web/recipes.py`;
  - the templates `recipe.html` and `recipe_edit.html`;
  - `tests/test_recipe_screens.py`.
- **Changed:**
  - `app/transform/recipes.py` (`what_changed`, packaging kept unscaled), `app/main.py`;
  - the templates `product.html`, `products.html` and `catalog_item.html` (links);
  - `tests/test_recipes.py`, `tests/test_isolation.py`;
  - ADR-0051 (→ Accepted, with the screens), the ADR index, the task index (T2.02 → In
    review) and this log.

**Next task**
- T2.03 Recipe costing, margins, completeness.

---

## 2026-11-13 — T2.02-a completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #51 was merged with a merge commit (`3263392`).
- CI on its head `2e91a1a`, all five required jobs green:
  - SQLite: 1007 passed, 27 skipped;
  - PostgreSQL 16: 1034 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.

**Files changed**
- This log; ADR-0051 → Accepted.

---

## 2026-11-13 — T2.02-a Versioned recipes: model and versioning

**Implemented**
- **Three tables** (migration `7a3c9d2e4f18`, ADR-0051):
  - `recipes`: one owner each (a size, an "add" modifier, or a prepared or finished item), held
    by a named CHECK;
  - `recipe_versions`: number, `effective_from`, yield (servings, or an amount of the prepared
    item in any of its units, kept in base units too), instructions, who saved it;
  - `recipe_lines`: item, amount as entered, the same in base units, a packaging flag; each
    item once per version.
- **`app/recipes.py`, the only writer:**
  - `save_recipe()` adds the next version, effective now or at a chosen later moment; the past
    is refused (DR-16), and a save that changes nothing adds nothing;
  - every line converts through the item's resolver, and an unconvertible one is refused with
    the missing conversion named (DR-11);
  - a prepared item that would lead back to itself is refused, with the circle named (DR-17);
  - only "add" modifiers and made items may own recipes;
  - every save is audited (`recipe.saved`, a new "Recipes" category).
- **Reading:** `effective_version()` gives the version in effect at any instant, and
  `start_from()` scales another size's recipe by the sizes' amounts (16/12).
- **Append-only:** versions and lines are `APPEND_ONLY` in the scoped layer.
- **DM-9, recipes half:** each variation from a sold item gets version 1 of its
  `recipe_components`, effective from 2000-01-01. The demo seed does the same.
  `recipe_components` stays until T2.05.

**Verified (locally, SQLite)**
- `tests/test_recipes.py` (11):
  - the pure rules: the version in effect (ties go to the later save), the past refused, size
    scaling, circle finding;
  - **AC-RCP-01:** milk 0.25 l, beans 18 g and a cup (packaging) save in base units. Ginger
    120 ml is refused, naming the missing conversion, and nothing is written; after adding
    "1 lb = 340 ml" it saves as 160.09 g;
  - a line needs an amount and each item once;
  - **AC-RCP-02:** an edit effective in an hour is version 2. A sale before it, even one
    arriving late, reads version 1, and the same save again adds nothing;
  - **AC-RCP-05:** a drink uses prepared ginger juice, the juice uses prepared syrup, and the
    syrup using the juice is refused, naming the circle. A yield of 0.5 l is kept as 500 ml;
  - modifiers that scale and raw items cannot own recipes;
  - **AC-RCP-06:** "start from 12 oz" gives 160 ml and 12 g for 16 oz;
  - versions are append-only, written in one place and audited;
  - each of the demo café's components is a line of version 1.
- `tests/test_migrations.py`: the backfill and the downgrade, keeping `recipe_components`.
- Full suite 1007 passed, 27 skipped (the Postgres-only tests); ruff, mypy and the docs checker clean.

**Files changed**
- **New:**
  - `app/transform/recipes.py`, `app/recipes.py`;
  - migration `7a3c9d2e4f18`;
  - `tests/test_recipes.py`, ADR-0051.
- **Changed:** `app/models.py`, `app/access/scoped.py`, `app/audit.py`, `app/cli.py` (demo
  seed), `tests/test_migrations.py`, CLAUDE.md, ADR-0050 → Accepted, the ADR index, the task
  index (T2.01 → Completed, T2.02 → In progress) and this log.

**Decisions**
- No drafts: a version scheduled for later covers "not yet". Recipes are business-wide, not per
  location. Both are recorded in ADR-0051.

**Next task**
- T2.02-b: the recipe editor with unit pickers, version history, "start from", and the staff
  recipe card without costs (AC-RCP-09).

---

## 2026-11-13 — T2.01 completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #50 was merged with a merge commit (`0169a23`).
- CI on its head `9d9e7de`, all five required jobs green:
  - SQLite: 995 passed, 26 skipped;
  - PostgreSQL 16: 1021 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.

**Files changed**
- This log; ADR-0050 → Accepted; the task index (T2.01 → Completed).

---

## 2026-11-13 — T2.01 Owned product catalog (C-36)

**Implemented**
- **Three tables** (migration `5e0b7c41d2a9`, ADR-0050):
  - `products`: name unique per business, category, active;
  - `product_variations`: sizes unique within a product, with an informational price;
  - `modifiers`: name, group and effect.
    - **Effects:** none, scale (a factor above zero, held by a named CHECK) or add.
    - **Add modifiers:** their lines are their recipe, coming in T2.02, so there is no
      `modifier_effects` table.
- **`app/products.py`, the only writer:**
  - creates and edits products, sizes and modifiers;
  - deactivates rather than deletes (DR-24), and keeps one size on sale;
  - audits every change under the new "Products and modifiers" category.
- **Screens at `/app/products`** (`recipe.view` reads, `product.edit` changes, under the write
  rule):
  - the product list with sizes and prices, and an "On sale" / "All" toggle;
  - a new-product form with four size rows;
  - a product page to edit sizes, prices, name and category, and to deactivate;
  - modifiers listed and edited inline;
  - a "Products" menu link.
  - Prices sit behind `inventory.view_costs`. A role without it is never sent one, and its
    edits leave the price as it was.
- **DM-9, products half:** each sold item becomes a variation of an owned product.
  - The name splits at its last " - " (Square's "Item - Variation"); otherwise it is a
    "Regular" size.
  - A price above zero is kept, and `source_sold_item_id` remembers the origin.
  - It can run again safely. The demo seed applies the same rule.
- Isolation cases for the six new id routes.

**Verified (locally, SQLite)**
- `tests/test_products.py` (10):
  - the price, modifier and name-splitting rules, and grouping (with a repeated size and a
    taken name);
  - **acceptance:** with no POS connection, a Manager creates "Golden State" with 12 oz $6.50
    and 16 oz $7.50 and a "Light ice" scale modifier at 1.15. Both are listed and audited;
  - a form mistake is explained and keeps what was typed;
  - names are unique whatever the case; a product keeps one size on sale; a product with no
    size is sold as "Regular";
  - deactivating removes a product from the list and deletes nothing;
  - an Employee reads the catalog with no price anywhere and gets 403 on changes;
  - sold items become products once; the demo café owns a product for every sold item.
- `tests/test_migrations.py`: the backfill, split and linked, and the downgrade keeping sold
  items.
- **By hand, in the preview:**
  - migrating the demo database turned its 9 sold items into 9 products;
  - added Golden State (12 oz $6.50, 16 oz $7.50) and Light ice (scale 1.15) through the
    forms;
  - at 375 px wide, no horizontal scroll;
  - no console or server errors.
- Full suite 995 passed, 26 skipped (the Postgres-only tests); ruff, mypy and the docs checker clean.

**Files changed**
- **New:**
  - `app/transform/products.py`, `app/products.py`, `app/web/products.py`;
  - the templates `products.html`, `product_form.html` and `product.html`;
  - migration `5e0b7c41d2a9`;
  - `tests/test_products.py`, ADR-0050.
- **Changed:**
  - `app/models.py`, `app/access/scoped.py`, `app/audit.py`, `app/main.py`, `app/cli.py`
    (demo seed), `base.html` (menu);
  - `tests/test_isolation.py`, `tests/test_migrations.py`;
  - CLAUDE.md, the data migration roadmap (DM-9 invariant), the ADR index, the task index
    (T2.01 → In review) and this log.

**Decisions**
- Prices are money and sit behind the cost permission (Read-only keeps them for margins). The
  task's "hidden from roles without it" is read that way. This is recorded in ADR-0050 for
  the owner to confirm.

**Next task**
- T2.02 Versioned recipes.

---

## 2026-11-13 — Gates G1 and G2 passed; Stage 1 complete

**Decisions**
- The owner signed off gates G1 (Tenancy & access) and G2 (Ledger engine) on the evidence in
  [GATE_REVIEWS](roadmap/GATE_REVIEWS.md) ("Sign off both").
  - This includes moving probe R6 to G3 in the gate tables, as decided on 2026-11-12.
  - The two caveats stay with their tasks: AC-INV-09 for waste in T2.07, and AC-INV-05's
    wording.
- Stage 1 (M1, M2) is complete.

**Verified**
- CI on PR #49's head `19d0646`, all five required jobs green:
  - SQLite: 978 passed, 25 skipped;
  - PostgreSQL 16: 1003 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.

**Files changed**
- `docs/roadmap/GATE_REVIEWS.md` (status and sign-off table); this log.

**Next task**
- T2.01 Owned product catalog (C-36), the first Stage 2 task.

---

## 2026-11-13 — Gates G1 and G2 prepared for sign-off

**Implemented**
- [GATE_REVIEWS](roadmap/GATE_REVIEWS.md): each pass condition of G2 (Ledger engine) and G1
  (Tenancy & access) with the tests and CI runs that prove it, and a sign-off table for the
  owner.
  - G1's sign-off was never recorded, and Stage 1 ends only when both gates pass, so G1 is
    included.
- **New gate test:** `test_g2_the_demo_business_verifies_clean_from_its_seed`. The demo
  business, seeded as a developer seeds it, verifies with no drift. This is direct evidence for
  "Σ movements = balance for every fixture".
- **R6 moved to G3:** probe R6 was moved to T2.06 by the owner on 2026-11-12. The G2 row of the
  testing strategy and Stage 1's exit criteria in the master roadmap still listed it; they now
  name it under G3 and Stage 2.
- The roadmap README indexes the new document.

**Verified**
- Every test the review cites exists and passed in CI on `8b99bf4`:
  - SQLite: 977 passed, 25 skipped;
  - PostgreSQL 16: 1002 passed, 0 skipped.
- The new test passes locally. Full suite 978 passed, 25 skipped (the Postgres-only tests); ruff, mypy and the docs checker clean.

**Findings (non-blocking, in the review)**
- AC-INV-09 names waste. It is proven on adjustments, which use the same below-zero guard;
  T2.07 must show it for waste.
- AC-INV-05's "via the API returns an error": no path exists to call, and the scoped layer
  refuses any update.

**Files changed**
- **New:** `docs/roadmap/GATE_REVIEWS.md`.
- **Changed:**
  - `tests/test_ledger_verification.py`;
  - the testing strategy and the master roadmap (R6 moved to G3 and Stage 2), the roadmap
    README;
  - ADR-0049 → Accepted, the ADR index, the task index (T1.25 → Completed) and this log.

**Next**
- The owner signs off G1 and G2. Stage 2 then starts with T2.01 Owned product catalog.

---

## 2026-11-13 — T1.25 completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #48 was merged with a merge commit (`75f07f2`).
- CI on its head `8b99bf4`, all five required jobs green:
  - SQLite: 977 passed, 25 skipped;
  - PostgreSQL 16: 1002 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.

**Files changed**
- This log; ADR-0049 → Accepted; the task index (T1.25 → Completed).

---

## 2026-11-13 — T1.25 Core dashboard on ledger and exceptions

**Implemented**
- **Needs attention** (CMD-FR-01, -12): the open exceptions, in place of alert proposals
  computed on the page.
  - **Order:** most severe, then most money at stake, then latest seen (`attention_key()`). The
    exceptions screen uses the same order.
  - **Each one shows:** its subject by name, linked to that subject's own record (item page,
    the batch's row on `/app/expiring`, the adjustment's history or the count), and its next
    action as a button.
  - **Severity:** critical, warning and info look different.
  - **Size:** the top 8 are shown, with a link to all of them; a location's view keeps the
    business-wide exceptions.
- **Money over a period** (CMD-FR-10, AC-CMD-04):
  - **What:** waste, receipts and count variances, for today, 7 days, 30 days or your own
    dates (at most 366 days);
  - **Days:** each location counts in its own business days (`business_day_start()` /
    `business_day_end()`);
  - **Source:** figures come from the ledger alone, at each movement's own posted cost
    (`movement_totals()`), and a reversal counts against what it reversed;
  - **Refused ranges:** a refused range falls back to 7 days and says why.
- **Stock value** with its basis stays (CMD-FR-04, from T1.24).
- **Completeness banner** (CMD-FR-13, AC-CMD-02): units sold over the period of products with
  no recipe that are not POS-counted themselves. "Cover" and "Uses / day" are then labelled
  incomplete.
- **Employee view** (CMD-FR-14, AC-CMD-03): the page's data passes through `without_costs()`
  before rendering, and period money and stock value are never computed. "May expire unsold"
  shows product counts instead of money.
- **Health score off the dashboard** (PD-26): its page and job are untouched.
- **Layout:** needs attention leads; the period filter sits with the money cards it controls.
- **Subject names:** exceptions about an item at a location, an adjustment or a count line are
  now named by their item (previously "item location", "count line").
- ADR-0049 (Proposed); ADR-0048 → Accepted; a CLAUDE.md rule.

**Verified (locally, SQLite)**
- `tests/test_dashboard_core.py` (9):
  - the pure rules: periods counted from each location's today, refused ranges, business-day
    bounds (04:00 cutoff in New York), attention order, the completeness text;
  - **AC-CMD-01:** a low-stock item, an expired batch and an unmapped product all appear,
    linked to the item page and the batch's row, with "Reorder it";
  - **order:** critical first, then the costlier problem before the newer one; business-wide
    exceptions stay in a location's view;
  - **AC-CMD-02:** "5 sold without a recipe in this period (1 product)", both labels, 14 over
    30 days;
  - **AC-CMD-03:** the Employee's response has no amount, no financial exception and no money
    card, but still shows "Below zero";
  - **AC-CMD-04:** in New York with a 04:00 cutoff, 7 days sums the first instant of day 1 and
    leaves the minute before it out. A same-day reversal nets out. Today, 30 days and a custom
    day each give their own sum, and the page shows "$3.00";
  - a refused range explains itself.
- `tests/test_health_flow.py`: the dashboard no longer carries the health score; its page
  still works.
- **By hand, in the preview, on the demo database:**
  - needs attention listed 8, critical first, each subject linked to its record;
  - today and 30 days gave their figures, and a backwards custom range its message;
  - at 375 px wide, no horizontal scroll and needs attention leads;
  - no console or server errors.
  - The demo's "Ledger out of balance" is left over from T1.21's deliberate drift test: its
    balance, movements and stock row agree again (12), and the next nightly check resolves it.
- Full suite 977 passed, 25 skipped (the Postgres-only tests); ruff, mypy and the docs checker clean.

**Files changed**
- **New:**
  - `app/transform/dashboard.py`, `app/orchestration/dashboard.py`;
  - `tests/test_dashboard_core.py`, ADR-0049.
- **Changed:**
  - `app/web/dashboard.py` and `dashboard.html`;
  - `app/exceptions.py` (order, subject names, links);
  - `app/transform/exceptions.py` (`attention_key`), `app/ledger/history.py`
    (`movement_totals`), `app/transform/business_days.py` (`business_day_start`);
  - `expiring.html` (row anchors), `base.html` (warning notice);
  - `tests/test_health_flow.py`;
  - CLAUDE.md, ADR-0048, the ADR index, the task index (T1.24 → Completed, T1.25 → In review)
    and this log.

**Open findings (non-blocking)**
- AC-CMD-01's unmapped product: nothing raises `unmapped_product` until the consumption engine
  (T2.05), and its mapping screen comes with T3.04. The dashboard already lists one, with a
  link to the exceptions screen until then.
- AC-CMD-02 uses today's recipe link (`recipe_components`); versioned recipes (T2.02) and the
  sales model (T2.04) replace it.

**Decisions**
- The page reads on-hand from the balance's projection (ADR-0042, verified nightly by
  ADR-0045) rather than querying `stock_balances` a second time.

**Next task**
- T1.25 completes M2. The G2 gate review needs the owner's sign-off; the next task after it is
  T2.01 Owned product catalog.

---

## 2026-11-13 — T1.24 completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #47 was merged with a merge commit (`a407fc9`).
- CI on its head `5695e37`, all five required jobs green:
  - SQLite: 968 passed, 25 skipped;
  - PostgreSQL 16: 993 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.

**Files changed**
- This log; ADR-0048 → Accepted; the task index (T1.24 → Completed).

---

## 2026-11-13 — T1.24 Cost basis and valuation

**Implemented**
- **`item_cost_history`** (migration `2832ec7b91b7`):
  - one entry per change of an item's current cost at a location: cost, source (`opening`,
    `receipt`, `override`, `migration`), which receipt, who, and when it took effect;
  - append-only in the scoped layer;
  - the migration starts each stock row that has a cost with one `migration` entry; the
    downgrade drops the table and keeps the costs.
- **One writer, `app/costs.py`:**
  - `set_cost()` appends an entry and mirrors it on `stock_items.cost_per_base_cents`; an
    unchanged cost writes nothing;
  - receipts set the cost they paid (source = the document);
  - new items, stocking an item elsewhere and the demo seed set the opening cost before the
    opening balance posts, so the opening movement carries it;
  - `override_cost()` is a hand change by `receiving.edit_costs`, audited as
    `item.cost_changed`. It is a "Cost" section on the item page with the last five changes.
- **Past figures never move (AC-ANL-01):** movement snapshots, adjustment value, count
  variance and history values all keep the cost they were posted at.
- **Valuation (AC-ANL-02, INV-FR-24):** Σ max(held, 0) × current cost.
  - Stock below zero counts as nothing; `valuation_cents` now clamps at zero too.
  - Items held without a cost are listed apart, never priced at zero.
  - The figure states its basis ("latest receipt cost, unless overridden") on the dashboard
    card and on the new `/app/valuation` (`reports.financial`), which also has a location
    filter.
- **As of a date (ANL-FR-02):** what each location held at the end of that business day
  (`business_day_end()`, ADR-0027), times the cost in effect then. That cost comes from the
  history, or, before it began, from the last movement's snapshot (`snapshot_cost_at()`).
- ADR-0048 (Proposed) and a CLAUDE.md rule.

**Verified (locally, SQLite)**
- `tests/test_costs.py` (11):
  - the pure rules: value, below zero, no cost, the cost in effect at an instant, a negative
    cost refused;
  - **AC-ANL-01:** after an adjustment and a count, an override to $9.00 leaves every movement
    snapshot, the adjustment's $2.00, the count's -$2.00 variance and yesterday's valuation
    unchanged, and moves only today's (6 × $9.00); the history page still shows the opening at
    $10.00;
  - **AC-ANL-02:** milk 10 × $1.00, oats sold below zero count as nothing, and cups without a
    cost are listed. The page and the dashboard state the basis;
  - **as of:** day 2 is 10 × $1.00, before day 1 nothing, today 15 × $2.00;
  - a new item opens at its cost and its history starts;
  - the same cost twice adds no history;
  - a manager's override is recorded and audited;
  - an Employee gets 403 on both routes;
  - the history is append-only and written only in `app/costs.py`.
- `tests/test_migrations.py`: the backfill and the downgrade.
- Isolation cases for the two new routes.
- **By hand, in the preview, on the migrated demo database:**
  - `/app/valuation` showed $619.71 with its basis, and $658.25 as of 11 Nov;
  - overriding the beans to $20.00 flashed "Past figures keep their cost." and listed the
    override above the migration entry;
  - afterwards 11 Nov still showed $658.25, and today showed $709.71 on the page and the
    dashboard;
  - no console or server errors.
- Full suite 968 passed, 25 skipped (the Postgres-only tests); ruff, mypy and the docs checker clean.

**Files changed**
- **New:**
  - `app/costs.py`, `app/transform/costs.py`;
  - `app/web/valuation.py`, `valuation.html`;
  - migration `2832ec7b91b7`;
  - `tests/test_costs.py`, ADR-0048.
- **Changed:**
  - `app/models.py`, `app/access/scoped.py`, `app/ledger/history.py`,
    `app/transform/business_days.py`, `app/transform/inventory.py`;
  - the cost writers: `app/orchestration/receiving.py`, `app/items.py`, `app/cli.py`;
  - the screens: `app/web/dashboard.py`, `app/web/catalog.py` and their templates,
    `app/web/templating.py` (`unit_cost`), `app/main.py`;
  - `tests/test_isolation.py`, `tests/test_migrations.py`;
  - CLAUDE.md, the ADR index, the task index (T1.23 → Completed, T1.24 → In review) and this
    log.

**Decisions**
- As-of valuation uses the cost in effect at the end of the day. That is the history entry,
  which matches the snapshot movements posted with, or the snapshot itself before the history
  began. This follows the task's "as-of valuation from snapshots" and PD-08's latest cost.

**Next task**
- T1.25 Core dashboard on ledger and exceptions.

---

## 2026-11-13 — T1.23 completed

**Verified**
- The owner merged PR #46 (T1.23-b) with a merge commit (`31bc67f`).
- CI on its head `bf8a177`, all five required jobs green:
  - SQLite: 954 passed, 24 skipped;
  - PostgreSQL 16: 978 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.

**Files changed**
- This log; the task index (T1.23 → Completed).

---

## 2026-11-12 — T1.23-b Count sessions: screens

**Implemented**
- **`/app/counts`** (`inventory.view`):
  - start a count: location, then everything, one category, one storage area or one item;
  - the reconciliation history: open counts first, then posted ones, each with items counted,
    adjusted and to review, plus the variance at cost for roles with cost access (REC-FR-09,
    AC-REC-05).
- **`/app/counts/{id}` while open:** one phone-sized card per item, in storage order under
  area headings (AC-REC-01).
  - Each card has packages plus loose (when the item has packages), unit, an optional reason
    (REC-FR-06), and the expected quantity.
  - Saving moves to the next item; counting again replaces the line.
  - "Post count" posts once and reports how many lines were counted, adjusted and sent for
    review.
- **`/app/counts/{id}` after posting:** totals and line detail (counted, expected, variance,
  at cost, reason, who).
- **Rules on the routes:** counting, saving and posting take `count.record` and the write rule.
  Another business's location or count answers 404. Mistakes come back as messages.
- **Template filters:** `change` (signed quantity) and `signed_money` ("-$15.00").
- **Menu:** a "Counts" link.
- ADR-0047 → Accepted with T1.23-a, now covering the screens.

**Verified (locally, SQLite)**
- `tests/test_count_screens.py` (4):
  - **AC-REC-01 on screen:** an area count lists Ale before Lemons and leaves the walk-in milk
    out. It offers the case, takes "3 case + 4 each" = 40, and returns to the post button
    after the last item.
  - **Counting, posting and reading back (AC-REC-05):** saving moves to the next item and a
    recount replaces the line. Posting reports "2 counted, 1 adjusted, 1 sent for review". The
    line detail shows 2 counted against 8 expected, -6, -$15.00, the reason and the review
    flag; the history links it with the total; a posted count refuses more lines.
  - **Mistakes:** a negative count and an empty post are explained, and nothing is recorded.
  - **Roles:** an Employee counts and posts without seeing an amount. Read-only can read but
    cannot start (403), and has no start form.
- Isolation cases for the four new routes (start, view, line, post); permissions test.
- **By hand, in the preview at phone size (375 px, no horizontal scroll):**
  - started a full count on the demo business;
  - counted cold brew at 16.5 L, and the page moved on to the next item;
  - posted "1 counted, 1 adjusted";
  - the detail showed 16.5 L against 17.998 L expected, -1.498 L, -$9.29, with no errors from
    the count.
- Full suite 954 passed, 24 skipped (the Postgres-only tests); ruff, mypy and the docs checker clean.

**Files changed**
- **New:** `app/web/counts.py`, the templates `counts.html` and `count_session.html`,
  `tests/test_count_screens.py`.
- **Changed:** `app/counts.py` (`get_count`, `summaries`), `app/web/templating.py`,
  `app/main.py`, `base.html` (menu), `tests/test_isolation.py`, ADR-0047, the ADR index, the
  task index (T1.23 → In review) and this log.

**Next task**
- T1.24 Cost basis and valuation.

---

## 2026-11-12 — T1.23-a completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #45 was merged with a merge commit (`b2c7a68`).
- CI on its head `b9601a7`, all five required jobs green:
  - SQLite: 946 passed, 24 skipped;
  - PostgreSQL 16: 970 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.

**Files changed**
- This log; ADR-0047 → Accepted.

---

## 2026-11-12 — T1.23-a Count sessions: model and posting

**Implemented**
- **`stock_counts` and `stock_count_lines`** (`StockCount`, `StockCountLine`, migration
  `f38f77cefc20`):
  - a session has a scope (full, category, storage area, item) and goes `open` → `posted`;
  - a line is an observation (quantity, what was typed, when, by whom) with expected, variance
    in quantity and cents, unit cost, optional REC-FR-06 reason, review flag and movement;
  - named CHECKs; one line per item per session; lines are scoped through their session.
- **Rules** (`app/transform/counts.py`, pure): scopes, reasons, parts (none below zero), and the
  review rule ($25 or 20% of a positive expected).
- **Ledger:**
  - `balance_at()` sums the movements dated at or before an instant;
  - `Line` gains an optional `occurred_at`;
  - `post_count_lines()` locks the balances and, for each line, posts counted minus expected
    at its own instant as one `count_variance` dated then (a single transaction, none when
    nothing differed).
- **`app/counts.py`** (the only writer):
  - `start_count`;
  - `count_items` lists a session's items in storage order (area, then name);
  - `record_line` takes packages plus loose, and counting an item again replaces its line;
  - `post_count` posts once (conditional update), fills each line's figures, sets
    last-counted, and opens `count_variance_high` per line to review (no amount in the title).
  - A session's status is read afresh because sessions keep rows across commits.
- ADR-0047 (Proposed); CLAUDE.md rule.

**Verified (locally, SQLite)**
- `tests/test_count_sessions.py` (11):
  - **Rules:** scope and parts; the review rule, including AC-REC-04's -$40 and -$10.
  - **AC-REC-01:** a storage-area session lists items in area order, with unplaced items last,
    and takes "3 case + 4 each" = 40. An item outside the session is refused, and a single-item
    session lists just it.
  - **AC-REC-02:** expected is 26, the balance at the line's instant. It includes a delivery
    recorded later but dated before the count, and excludes a sale a minute after. The
    variance of -9 is dated at the count, and the balance ends at 15 = movements = the screen.
  - **AC-REC-03:** one count transaction keyed `count:<id>` with one variance per non-zero line;
    a matched line has no movement; a recount replaces the line; nothing new in
    `inventory_counts`. A session with no difference has no transaction.
  - **Posting once:** a session posts once even when two requests both saw it open, and cannot
    take more lines after. An empty session is refused.
  - **AC-REC-04:** -$40 opens `count_variance_high` with the exact title and 4000 at stake, which
    an Employee sees without the amount; -$10 opens none.
  - **Static:** only `app/counts.py` creates sessions and lines.
- `tests/test_migrations.py` (schema agreement through `f38f77cefc20`), schema hygiene, scoped
  access, ledger.
- **By hand:** the demo database migrated to `f38f77cefc20` through the real chain, and a full
  session there:
  - listed 9 items in storage order;
  - counted three lines 2 short and posted one variance each;
  - flagged the $25 shortfall on the coffee bags for review, and left the ledger with no drift.
- Full suite 946 passed, 24 skipped (the Postgres-only tests); ruff, mypy and the docs checker
  clean.

**Files changed**
- **New:** `app/transform/counts.py`, `app/counts.py`, migration `f38f77cefc20`, ADR-0047,
  `tests/test_count_sessions.py`.
- **Changed:** `app/models.py`, `app/access/scoped.py`, `app/transform/ledger.py`
  (`Line.occurred_at`), `app/ledger/posting.py` (`balance_at`, `post_count_lines`), CLAUDE.md,
  ADR-0046 (Accepted), the ADR index, the task index (T1.22 → Completed, T1.23 → In progress)
  and this log.

**Next**
- T1.23-b Count session screens: phone-friendly, in storage order; reconciliation history
  (REC-FR-09, AC-REC-05).

---

## 2026-11-12 — T1.22 completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #44 was merged with a merge commit (`c01e7dd`).
- CI on its head `368ef07`, all five required jobs green:
  - SQLite: 935 passed, 24 skipped;
  - PostgreSQL 16: 959 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.
- ADR-0046 → Accepted. The WF-10 and INV-FR-19 reason-list finding remains open for the owner.

**Files changed**
- Task index (T1.22 → Completed), ADR-0046 and its index row, this log.

---

## 2026-11-12 — T1.22 Adjustments and movement history

**Implemented**
- **`inventory_adjustments`** (`InventoryAdjustment`, migration `b8363254987e`):
  - the source record of one `adjustment` transaction, keyed `adjustment:<id>`;
  - it holds the reason (INV-FR-19's five), note, override reason, actor, transaction and value
    at cost;
  - named CHECKs: the quantity is not zero, the reason is known, and "other" has a note.
- **Rules** (`app/transform/adjustments.py`, pure): reasons, checks, the $50 review threshold.
- **Below-zero guard** (DR-08): `crosses_zero()`, and `post_transaction(...,
  refuse_below_zero=True)` raising `BelowZero` under the balance lock. Stock already negative
  may rise but not fall.
- **`app/adjustments.py`** (the only writer):
  - posts the adjustment;
  - an override needs `adjustment.override_negative` and a reason, and opens `negative_balance`;
  - $50 or more opens `adjustment_review` (new type, financial).
- **Evaluation** now raises and auto-resolves `negative_balance` for any stock below zero
  ("count required"), and the dashboard marks such an item "count required" (AC-INV-10).
- **History** (`app/ledger/history.py`): every movement newest first, with the balance after it
  computed before filtering. Filters are type, the location's business days and actor; values
  only with cost access.
- **Screens:** `/app/catalog/{item}/history` and `/app/catalog/{item}/adjust`, linked from
  the item page; adjustments can be entered in any unit or package.
- ADR-0046 (Proposed); CLAUDE.md rule.

**Verified (locally, SQLite)**
- `tests/test_adjustments.py` (13):
  - **Rules:** the reason and override rules, the below-zero rule (negative stock may rise),
    and the review threshold.
  - **AC-INV-08:** a Manager's adjustment posts with its key, reason, note and value, and the
    history shows actor, reason, time and change, newest first. A missing reason posts nothing.
    A package quantity converts.
  - **AC-INV-09:** going below zero is refused and nothing is kept. An override without a
    reason is refused. With a reason it posts, records the override and opens
    `negative_balance` ("count required"). An Employee cannot adjust (403, no link) and cannot
    override even if given the adjustment key. The ledger guard refuses a waste posting too.
  - **AC-INV-10:** a sale larger than on hand posts in full, the evaluation opens
    `negative_balance` and the dashboard says "count required". A count back above zero
    resolves it by the system.
  - **Review:** a $60 adjustment posts and opens `adjustment_review`, which an Employee does
    not see; a $3 one opens none.
  - **History:** filters by type, actor and day keep true running balances, and the owner sees
    values.
  - **Static:** only `app/adjustments.py` creates adjustments.
- Isolation cases for the three new routes; migration tests through `b8363254987e`.
- **By hand:** on the migrated demo database, as the owner:
  - removing 12 of 9 oat milk cartons was refused with "That would take recorded stock below
    zero", and the form kept what was typed;
  - removing 2 for "Correction: two cartons leaked" posted;
  - the history then showed the adjustment (actor, reason, -$4.20, balance 7) above the opening
    balance (9), with no server errors.
- Full suite 935 passed, 24 skipped (the Postgres-only tests); ruff, mypy and the docs checker
  clean.

**Open issues**
- WF-10 lists the reasons "internal use" and "returned to supplier", but INV-FR-19 (which the
  task and AC-INV-08 follow) lists "sample" and "transfer in from outside". This build uses
  INV-FR-19's list. Aligning WF-10 is for the owner; it is not blocking.
- The history's batch filter waits for T2.06, when movements carry batches. The review
  threshold becomes a business setting with ADM-FR-05.

**Files changed**
- **New:**
  - `app/transform/adjustments.py`, `app/adjustments.py`, `app/ledger/history.py`,
    `app/web/stock.py`;
  - the templates `stock_history.html` and `stock_adjust.html`;
  - migration `b8363254987e`, ADR-0046, `tests/test_adjustments.py`.
- **Changed:**
  - `app/models.py`, `app/transform/{ledger,exceptions}.py`, `app/ledger/posting.py`;
  - `app/orchestration/alerts.py`, `app/web/dashboard.py`, `app/main.py`;
  - the item page, `base.html` (the count-required pill), `tests/test_isolation.py`;
  - CLAUDE.md, ADR-0045 (Accepted), the ADR index, the task index (T1.21 → Completed, T1.22 →
    In review) and this log.

**Next task**
- T1.23 Count sessions (depends on T1.22).

---

## 2026-11-12 — T1.21 completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #43 was merged with a merge commit (`e8a214b`).
- CI on its head `fb60ffd`, all five required jobs green:
  - SQLite: 919 passed, 24 skipped;
  - PostgreSQL 16: 943 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.
- ADR-0045 → Accepted.

**Files changed**
- Task index (T1.21 → Completed), ADR-0045 and its index row, this log.

---

## 2026-11-12 — T1.21 Nightly ledger verification

**Implemented**
- **Pure rule** `find_drift()` (`app/transform/ledger.py`). It flags every item at a location
  where the balance is not the sum of its movements, there are movements but no balance row, or
  the stock row (the screens' projection, ADR-0042) is not the balance.
- **Read-only check** `app/ledger/verify.py`. It sums one business's movements as exact
  decimals, streamed in batches, compares them with the balances and stock rows, and builds
  `balance_drift` findings: one per item and location, critical, giving the three figures in
  the item's unit and "Nothing was changed."
- **The job:**
  - `verify_ledger` is a new job kind (CHECK by migration `6bedfbcf985f`);
  - it is queued for every subscribed business at 02:45 UTC, once per date;
  - its handler reconciles the findings into exceptions, so a drift that is fixed is resolved
    by the system the next night.
- **Founder alert:** one ERROR log line per business with drift, ids only. Error reporting turns
  it into an alert when `SENTRY_DSN` is set (OBS-06; thresholds in T4.10).
- ADR-0045 (Proposed); CLAUDE.md rule.

**Verified (locally, SQLite)**
- `tests/test_ledger_verification.py` (6):
  - **Rule:** each kind of drift, and none for an agreeing ledger.
  - **AC-INV-11:** an injected balance of 999 against movements of 18 is found the same night
    as one critical open exception with the exact title. Balances, movements and stock rows are
    unchanged, and one ERROR alert carries ids only.
  - **Projection:** a stock row out of step with its balance is drift.
  - **Lifecycle:** a healthy ledger raises nothing, and a drift resolves by the system once
    rebuilt.
  - **Scope:** each business is queued once a night and flagged only for its own ledger; the
    scheduler registers the 02:45 run.
- `tests/test_ledger.py` (AC-INV-05 still holds: only `app/ledger` names the ledger models);
  `tests/test_jobs.py`; `tests/test_migrations.py` through `6bedfbcf985f`.
- **By hand:** the demo database migrated to `6bedfbcf985f` through the real chain, and then:
  - the first night found no drift;
  - after a balance was set to 1 against movements of 14, the next night opened "critical
    open: House Blend beans 1kg bag at Rosewood Coffee - Main: the recorded balance is 1 each
    but its movements add up to 14 each, and the screens show 14 each. Nothing was changed."
  - it logged the alert line.
- Full suite 919 passed, 24 skipped (the Postgres-only tests); ruff, mypy and the docs checker
  clean.

**Files changed**
- **New:** `app/ledger/verify.py`, migration `6bedfbcf985f`, ADR-0045,
  `tests/test_ledger_verification.py`.
- **Changed:**
  - `app/transform/ledger.py` (`Drift`, `find_drift`), `app/transform/jobs.py`, `app/jobs.py`,
    `app/orchestration/scheduler.py`;
  - CLAUDE.md, ADR-0044 (Accepted), the ADR index, the task index (T1.20 → Completed, T1.21 →
    In review) and this log.

**Next task**
- T1.22 Adjustments and movement history (depends on T1.18 and T1.06).

---

## 2026-11-12 — T1.20 completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #42 was merged with a merge commit (`4deb769`).
- CI on its head `af2b0fb`, all five required jobs green:
  - SQLite: 913 passed, 24 skipped;
  - PostgreSQL 16: 937 passed, 0 skipped, the two-worker test included;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.
- ADR-0044 → Accepted.

**Files changed**
- Task index (T1.20 → Completed), ADR-0044 and its index row, this log.

---

## 2026-11-12 — T1.20 Jobs table; scheduled evaluation for every tenant

**Implemented**
- **`jobs` table** (`Job`, migration `cb043c5cd27a`):
  - organization, kind, payload, dedupe key, status, attempts and maximum, run time, lock,
    last error;
  - named CHECKs;
  - a partial unique index so one pending copy of the same work is queued once.
- **Rules** (`app/transform/jobs.py`, pure): four kinds, exponential back-off (1, 2, 4 …
  minutes, at most an hour), dead after the last attempt, abandoned after 15 minutes running.
- **Service** (`app/jobs.py`):
  - `enqueue()`;
  - `drain()` claims with `FOR UPDATE SKIP LOCKED` (`next_due_job()` in
    `app/access/system.py`), round-robin across organizations (SCL-03), and commits a
    handler's work with its completion;
  - failures roll back and retry; after the last attempt, a dead letter opens a `job_failed`
    exception (new type; its CHECK is in the migration), which the kind's next success clears;
  - abandoned jobs are queued again (at least once, REL-07).
- **Scheduler process:**
  - a worker every `JOB_POLL_SECONDS`;
  - an evaluation queued for every subscribed business every `EVALUATION_INTERVAL_MINUTES`,
    whether or not it has a POS (G2);
  - weekly reports queued once per ISO week.
- **Sync:** the Square sync queues the alert digest instead of sending it.
- **Invoice upload** queues the reading. The review page shows "Reading the invoice" and
  refreshes, and "Read it again" queues another read.
- The worker polls every few seconds, so APScheduler's two INFO lines per run would have
  meant about 35,000 log lines a day. `configure_logging` now keeps that logger at WARNING;
  missed and failed runs still show.
- ADR-0044 (Proposed); ADR-0006 notes it is built; CLAUDE.md rule; `.env.example` and README
  settings.

**Verified (locally, SQLite)**
- `tests/test_jobs.py` (12; one Postgres-only):
  - **Rules:** back-off and dead-letter rules.
  - **Dedupe:** queued once, enforced by the database; requeued after done.
  - **Running:** a job runs and its work commits.
  - **Acceptance:** a failing job rolls back, retries at 1 minute, is not run early, and dies
    after 5 attempts into a `job_failed` exception without the error text. The next success
    resolves it.
  - **Recovery and fairness:** an abandoned job runs again after its wait; a second business
    is served before the first business's backlog finishes.
  - **Two workers** never run the same job (Postgres).
  - **Acceptance:** a business with no POS gets a low-stock exception on schedule, and a second
    queue request does not duplicate it.
  - **Weekly report:** queued once a week and sent once.
  - **Upload:** it queues the reading; the page says so; the worker reads it; re-reading
    queues again.
- **Updated:** `tests/test_async_correctness.py` now checks that the upload answers without
  reading and that `/healthz` answers while the worker reads. `tests/test_deployment.py` reruns
  the report job through the queue.
- `tests/test_migrations.py`: up and down through `cb043c5cd27a` (schema agreement).
- **By hand:** a fresh database reached `cb043c5cd27a` through `migrate`, and `demo` seeded it.
  The app then ran with its in-process worker:
  - a photo uploaded through the receiving form answered at once with "Reading the invoice";
  - the worker read it about two seconds later, with tenant and job ids in its log lines;
  - the review page then showed the result;
  - after the logging change, no per-poll lines appeared.
- Full suite 913 passed, 24 skipped (the Postgres-only tests); ruff, mypy and the docs checker clean.

**Files changed**
- **New:** `app/transform/jobs.py`, `app/jobs.py`, migration `cb043c5cd27a`, ADR-0044,
  `tests/test_jobs.py`.
- **Changed:**
  - `app/models.py` (`Job`), `app/access/{scoped,system}.py`, `app/exceptions.py`
    (`clear`);
  - `app/transform/exceptions.py` (`job_failed`), `app/config.py`;
  - `app/orchestration/{scheduler,sync}.py`, `app/observability.py`, `app/web/receiving.py`, the receiving review
    template;
  - two existing tests, `.env.example`, README, CLAUDE.md, ADR-0006, ADR-0043 (Accepted), the
    ADR index, the task index (T1.19 → Completed, T1.20 → In review) and this log.

**Next task**
- T1.21 Nightly ledger verification (`balance_drift` through a job).

---

## 2026-11-12 — T1.19 completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #39 was merged with a merge commit (`548e5dc`).
- CI on its head `5d98240`, all five required jobs green:
  - SQLite: 902 passed, 23 skipped;
  - PostgreSQL 16: 925 passed, 0 skipped, the concurrent `record_exception` test included;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.
- ADR-0043 → Accepted.

**Files changed**
- Task index (T1.19 → Completed), ADR-0043 and its index row, this log.

---

## 2026-11-12 — T1.19 Exception model

**Implemented**
- **`exceptions` table** (`ExceptionRecord`, migration `0dca80ee957e`, DM-8):
  - **Fields:** type, severity, subject, location, title, money impact, quantity, days of cover,
    occurrences, status (`open` → `acknowledged` → `resolved` / `dismissed`), detected and
    last-seen times, acknowledgement, resolver, resolution (`action` / `dismissed` / `system`)
    and note.
  - **Checks:** named CHECKs cover type, severity, status and resolution; a closed exception
    needs a resolution, and a dismissed one needs a note.
  - **Open-dedupe:** a partial unique index allows one open exception per type and subject.
- **Pure rules** (`app/transform/exceptions.py`):
  - the REC-FR-12 catalogue plus the four alert kinds that have no REC-FR-12 type, each with a
    label, a severity (WF-27), whether it is financial, and a fix;
  - `reconcile()`, plus dismissal and visibility rules;
  - the alert-kind mapping (`expired` → `batch_expired_unresolved`).
- **Service** (`app/exceptions.py`, the only writer):
  - `record_exception()` adds occurrences to the open exception, or opens one, retrying on the
    index if two runs race (AC-REC-06);
  - `apply_findings()` opens, refreshes and resolves as the system only the types a run answers
    for (AC-REC-07);
  - `acknowledge()` and `dismiss()` (reason required) are conditional and audited under a new
    `exception` category; `listing()` filters by role.
- **Evaluation:** `evaluate_and_store` writes exceptions instead of alerts.
- **Digest:** it reads exceptions and gives each member only what their role and locations may
  see. Employees get no money: no financial types, and no amounts in the body or the subject.
- **Screen:** `/app/exceptions` (open and closed lists, Fix link, Acknowledge, Dismiss with
  reason), linked from the menu.
- **DM-8:** alerts are copied into exceptions (open ones stay open, resolved ones are closed as
  `system`), and nothing writes `alerts` any more.
- ADR-0043 (Proposed); CLAUDE.md rule.

**Verified (locally, SQLite)**
- `tests/test_exceptions.py` (17; one Postgres-only):
  - **Rules:** reconcile clears only its own types; unknown types and blank subjects are refused;
    a dismissal needs a reason; financial types are hidden; alert kinds map correctly.
  - **AC-REC-06:** ten occurrences make one open exception counting 10. The index refuses a
    second open exception and allows a new one once the first is closed. Two concurrent reports
    share one exception (Postgres).
  - **AC-REC-07:** a delivery clears low stock, and the next evaluation resolves it by the system
    while leaving other types open.
  - **AC-REC-08:** a dismissal without a reason is refused by the service, the screen and the
    database. A dismissal is audited and leaves the balance unchanged. Acknowledging happens
    once and keeps the exception open.
  - **AC-REC-09:** an Employee sees operational exceptions without amounts, does not see
    financial ones and cannot act on them (403). The screen shows no amounts to them. A
    location-limited Manager sees only their locations.
  - **Static:** only `app/exceptions.py` creates exceptions, and nothing creates an `Alert`.
- `tests/test_migrations.py`: DM-8 through Alembic, with three alert kinds (open, open, and
  resolved) and the downgrade.
- Existing digest and expiry tests now read exceptions. The digest test asserts the Employee's
  email carries no amount.
- Full suite 902 passed, 23 skipped (the Postgres-only tests); ruff, mypy and the docs checker clean.

**Files changed**
- **New:**
  - `app/transform/exceptions.py`, `app/exceptions.py`, `app/web/exceptions.py`;
  - the template `app/exceptions.html`;
  - migration `0dca80ee957e`, ADR-0043, `tests/test_exceptions.py`.
- **Changed:**
  - `app/models.py` (`ExceptionRecord`; `Alert` marked legacy);
  - `app/orchestration/alerts.py`, `app/audit.py` (`exception` category);
  - `app/main.py`, `base.html` (menu, severity pills);
  - tests for email, expiry, isolation and migrations;
  - CLAUDE.md, the ADR index, the task index (T1.18 → Completed, T1.19 → In review) and this log.

**Next task**
- T1.20 Jobs table and scheduled evaluation for every tenant (depends on T1.19).

---

## 2026-11-12 — T1.18 completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #38 was merged with a merge commit (`9424362`).
- CI on its head `e202053`, all five required jobs green:
  - SQLite: 883 passed, 21 skipped;
  - PostgreSQL 16: 904 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.

**Decisions**
- With that answer the owner accepted both proposals in ADR-0042:
  - **Probe R6** moves to T2.06, whose Tests and Done-when now carry it.
  - **DM-7 is split:** `inventory_counts` and `inventory_events` froze at T1.18, and
    `sales_daily` freezes at T2.04.
- ADR-0042 → Accepted. The data migration roadmap and T1.18's entry are updated to match.

**Files changed**
- The task index and entries (T1.18 → Completed, T2.06), DM-7, ADR-0042 and its index row, this
  log.

---

## 2026-11-12 — T1.18 Route existing writers through the ledger

**Implemented**
- **Projection.** `post_transaction()` sets each touched stock row's `qty_base` to the new balance
  in the same transaction, under the balance lock; it is the column's only writer. The locked
  balance read now replaces a stale copy in the session (`populate_existing`).
- **Receipts.** Invoice apply claims the document with a conditional update (`status <>
  'applied'`, DR-07) and posts one `receipt` for its applied lines (key
  `receipt:document:<id>`, unit cost from the line). A second request gets `AlreadyApplied`,
  and the route answers "already applied" (AC-RCV-05). Scan receive posts a `receipt`.
  Receipts no longer set `last_counted_at` (the derived engine's re-anchor; a delivery is not a
  count).
- **Counts** (DR-12). `post_count()` locks the balance and posts counted − balance as one
  `count_variance`, or nothing when they match. Both the dashboard and scan counts use it; the
  dashboard flashes what was posted, and the scan page shows the variance.
- **Removed:**
  - `refresh_derived_quantities`, `derived_quantity` and `consumed_since`;
  - `/app/recalculate` and its button;
  - the sync's derived step;
  - the scan page's Square re-read.
- **Square counts.** `apply_provider_counts` records only when Square reported (C-34), and the
  webhook answers `seen`.
- **New rows.** Item creation and the demo seed post opening quantities (`post_opening()`, key
  `opening:<item>:<location>`). New stock rows no longer pass `qty_base`.
- **Catch-up migration** `ba3da8bb8b6f`:
  - posts an `adjustment` for drift since the opening balances;
  - posts an `opening` (and a balance row) for rows the ledger never saw;
  - is re-runnable, and its downgrade recomputes the balances.
- **DM-7 (part).** Nothing creates `inventory_counts` or `inventory_events`; both stay readable.
  Item history (`has_history`) also counts ledger movements.
- **Probes.** R1, R2, R4 and R5 are retired and replaced by tests of the new behaviour. ADR-0042
  (Proposed).
- **Found and fixed (separate commit).** Since T1.13, `python -m app.cli` failed at import with
  a cycle (`app.access` → `app.models` → `app.catalog` → `app.access`). That broke every command,
  including `migrate`, `demo` and the scheduler worker that `render.yaml` starts. Tests never saw
  it because they load `app.main` first. `app/catalog.py` now imports the `app.access` module,
  not its names. `tests/test_cli_entry.py` runs `import app.cli` in a fresh process; it fails on
  `main` and passes here.

**Verified (locally, SQLite)**
- `tests/test_ledger_writers.py` (17):
  - **Static:** nothing outside `app/ledger` assigns `qty_base`. This covers attribute
    assignment, `StockItem(qty_base=)`, `.values(qty_base=)`, `setattr` and SQL `SET`; the only
    allowance is the alert's snapshot. Nothing constructs `InventoryCount` or `InventoryEvent`.
  - **Receipts:** an invoice posts one receipt at the line's cost. R4 is inverted: two sessions
    that both loaded the document receive it once. A second browser apply is told "already
    applied". AC-RCV-05 runs with two threads at once (Postgres only; skipped on SQLite).
  - **Scans and counts:** a scanned receipt posts. Counts post the variance and show it, a
    matching count posts nothing, and the variance is measured against the balance at posting
    time.
  - **R1/R2 replaced:** sales at the same or another location move no milk.
  - **R5 replaced:** a Square count, repeated, changes nothing.
  - **New rows:** a new item opens through the ledger, and stocking it elsewhere starts at zero
    with nothing posted.
  - **Catch-up:** it posts the drift and the missing opening, then posts nothing on a second run.
- `tests/test_migrations.py`: catch-up through Alembic over drifted rows, and its downgrade.
- A fresh database: `python -m app.cli migrate` reached `ba3da8bb8b6f`, then `demo` posted 9
  openings, and every stock row equalled its balance.
- Updated tests that set quantities by hand now open them via `tests/ledger_helpers.opened()`.
- Full suite 883 passed, 21 skipped (the Postgres-only tests); ruff, mypy and the docs checker clean.

**Open issues (owner decisions)**
- **Probe R6** (batch removal is a hard delete) is not retired. Removing a batch deletes a date,
  not stock, so no posting is involved. Keeping batches needs batch columns, which is T2.06's
  scope (it names C9 and R6). Recommendation: move R6's retirement to T2.06.
- **`sales_daily`** keeps its writer, the Square sync. Velocity, cover, reorder and reports read
  it, and T2.04 is the task that makes it legacy. DM-7 dates its freeze to T1.18. Recommendation:
  split DM-7 (counts and events at T1.18, `sales_daily` at T2.04).

**Files changed**
- **App:**
  - `app/ledger/posting.py`, `app/transform/ledger.py` (`places`);
  - `app/orchestration/{receiving,scanning,sync,views}.py`, `app/load/upsert.py`;
  - `app/web/{dashboard,scanning,receiving,webhooks}.py`, the dashboard and scan templates;
  - `app/items.py`, `app/cli.py`, `app/units.py` (`format_change`), `app/transform/inventory.py`.
- **New:** migration `ba3da8bb8b6f`, ADR-0042, `tests/test_ledger_writers.py`,
  `tests/ledger_helpers.py`, `tests/test_cli_entry.py`; `app/catalog.py` (import fix).
- **Updated:** the audit probes, the tests that used the old writers, CLAUDE.md, ADR-0041
  (Accepted), the ADR index, the task index (T1.17 → Completed, T1.18 → In review) and this log.

**Next task**
- T1.19 Exception model, or T1.21 Nightly ledger verification (both unblocked by T1.16).

---

## 2026-11-12 — T1.17 completed

**Verified**
- At the owner's request ("Yes, merge it"), PR #37 was merged with a merge commit (`c9904a2`).
- CI on its head `a60d72c`, all five required jobs green:
  - SQLite: 867 passed, 19 skipped;
  - PostgreSQL 16: 886 passed, 0 skipped;
  - Lint and types, dependency audit and Docker image also passed.
- The same five were green on `main` after the merge.
- ADR-0041 → Accepted.

**Files changed**
- Task index (T1.17 → Completed), ADR-0041 and its index row, this log.

---

## 2026-11-12 — T1.17 Opening-balance migration

**Implemented**
- **Data migration** `a6eec9216078` (DM-6 backfill): for every stock row with a non-zero quantity,
  one `opening` transaction with one `opening_balance` movement of exactly that quantity
  (negative stays negative). It is costed at the row's current cost, posted by the system at
  migration time, and keyed `migration:opening:<item>:<location>`. Every pair gets its
  `stock_balances` row, zeros included.
- Re-runnable (existing keys and balances are skipped); written in SQL, not through
  `app/ledger`; downgrade clears the opening postings and balances and leaves stock rows alone.
- Until T1.18 the screens and old writers still use `stock_items.qty_base`; ADR-0041 records that
  T1.18 must catch the ledger up before readers switch.
- ADR-0041 (Proposed).

**Verified (locally, SQLite)**
- `tests/test_opening_balances.py` (3), over the demo business with one item below zero and one
  at zero:
  - **acceptance**: for every item × location, the balance and the sum of movements equal the
    previous quantity;
  - one opening per non-zero pair, each with its key, the system as actor and the row's cost;
  - zeros get a balance row and no movement;
  - running the backfill again posts nothing;
  - the ledger carries on from the opening balance.
- `tests/test_migrations.py`: through Alembic from pre-ledger rows (a shared item at two
  locations, one negative, and a zero), the expected movements and balances; the downgrade
  empties the ledger and keeps the stock rows. The upgrade over populated data still passes.
- Full suite 867 passed, 19 skipped (863 passed, 18 skipped before; the new skip is the Postgres half of the DM-6 migration test, run in CI); ruff, mypy and the docs checker clean.

**Files changed**
- Migration `a6eec9216078`, `tests/test_opening_balances.py`, ADR-0041 (new);
  `tests/test_migrations.py`; the ADR index, task index (T1.16 → Completed, T1.17 → In review),
  this log.

**Next task**
- T1.18 Route existing writers through the ledger.

---

## 2026-11-12 — T1.16 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #36 (T1.16-b) was merged with a merge commit
  (`264c203`). CI on its head `4c06f3d`, all five required jobs green: SQLite 863 passed, 18
  skipped; PostgreSQL 16 881 passed, 0 skipped. The concurrency tests ran and passed there,
  AC-INV-07 included. Lint and types, dependency audit and Docker image also passed. Same five
  green on `main` after the merge.
- With T1.16-a (#35): AC-INV-04, -05, -06 and -07 met.

**Files changed**
- Task index (T1.16 → Completed), this log.

---

## 2026-11-12 — T1.16-b Ledger concurrency and reversal hardening

**Implemented**
- **Reversal links**: a reversal names the transaction and movements it undoes, and nothing else
  may name one. This is enforced by the rules (`check_transaction`), the service, and two
  database checks (migration `4166ed9858d6`).
- **`reversed_by()`** finds a posting's reversal, so source records can show they were corrected
  (DR-06).
- No change to the posting path itself: the locking and idempotency built in T1.16-a are what
  the new tests prove under real concurrency.

**Verified**
- `tests/test_ledger_concurrency.py` (10). On Postgres only, as ADR-0018 requires for row-lock
  behaviour; locally they skip, CI's Postgres 16 job runs them with no skips allowed:
  - **AC-INV-07**: 50 trials of a receipt and a waste released at the same moment on one item
    and location, with both movements kept and the balance right after each;
  - the same key posted twice at once posts once (20 trials);
  - two postings naming two items in opposite orders do not deadlock (20 trials);
  - two first postings to a new item both land while racing to create its balance row (20
    trials);
  - a posting reversed twice at once is reversed once (10 trials).
  On both databases: only a reversal names what it undoes (service), and the database refuses a
  reversal transaction or movement that names nothing. A corrected posting finds its reversal,
  which keeps the source and the next revision; another business cannot reverse a posting.
- Locally the threaded tests were also run on SQLite outside the suite: they reach the database,
  which answers "database is locked", as the skip says.
- Full suite 863 passed, 18 skipped (858 passed, 13 skipped before; the 5 new skips are the Postgres-only concurrency tests, run in CI); ruff, mypy and the docs checker clean.

**Files changed**
- Migration `4166ed9858d6`, `tests/test_ledger_concurrency.py` (new); `app/ledger/posting.py`,
  `app/transform/ledger.py`, `app/models.py`; ADR-0040 (Accepted, updated), the index, task index
  (T1.16 → In review), this log.

**Next task**
- T1.17 Opening-balance migration (DM-6 backfill).

---

## 2026-11-12 — T1.16-a merged

**Verified**
- At the owner's request ("Yes, merge it") PR #35 was merged with a merge commit (`e167c9f`). CI
  on its head `f86b5d8`, all five required jobs green: SQLite 858 passed, 13 skipped; PostgreSQL 16
  871 passed, 0 skipped; lint and types; dependency audit; Docker image. Same five green on `main`
  after the merge.

**Decisions**
- ADR-0040 accepted with the merge.

**Files changed**
- ADR-0040 status and index, this log.

---

## 2026-11-12 — T1.16-a Ledger schema and posting service

**Implemented**
- **Tables** (migration `632386e0eb3f`, DM-6 schema):
  - `inventory_transactions`: one per business event; the idempotency key is unique per business.
  - `inventory_movements`: signed base-unit quantities with a unit-cost snapshot; a database
    CHECK enforces the sign per movement type.
  - `stock_balances`: the projection per location and item.
- **Posting service** (`app/ledger/posting.py`, rules in `app/transform/ledger.py`):
  - `post_transaction()` validates the posting, returns the earlier transaction for a used key
    (also when another posting wins the race), and locks the balance rows in item order.
  - It writes the transaction, movements and balances together.
  - `reverse_transaction()` posts the opposite movements naming the originals, once; a reversal
    is never reversed.
- **Append-only**: only `app/ledger` names the ledger models (a test enforces it);
  `update_scoped` refuses movements and transactions. Self-references use a new `earlier()`
  foreign key (NO ACTION), so a referenced row still cannot be deleted while the table can be
  emptied whole (a row-by-row RESTRICT blocked that on SQLite).
- Nothing posts yet: opening balances come in T1.17, writers move in T1.18.
- ADR-0040 (Proposed); ADR-0039 Accepted; `CLAUDE.md` states the rules.

**Verified (locally, SQLite)**
- `tests/test_ledger.py` (21):
  - the rules: zero, sign by type, four places, kinds and their movement types;
  - the database refuses a movement against its sign;
  - a posting writes movements and moves the balance together, with the cost snapshot kept
    through a later price change;
  - **AC-INV-06**: the same key twice posts once and answers the same;
  - the actor is the member unless the system posts;
  - nothing is posted for an item not stocked there, another business's item, or a time without
    a zone; a location-limited member posts only at their locations;
  - reversal undoes, names and happens once, and a reversal is not reversed;
  - **AC-INV-04**: 1,000 random sequences of receipts, sales, waste, production, counts,
    adjustments and reversals across two locations and two items, with balance = sum of
    movements = the pure model after every sequence;
  - **AC-INV-05**: no other module names the ledger models, and the scoped layer refuses updates.
- Full suite 858 passed, 13 skipped (837 before); ruff, mypy (strict for `app/ledger`) and the docs checker clean.

**Files changed**
- `app/ledger/__init__.py`, `app/ledger/posting.py`, `app/transform/ledger.py`, migration
  `632386e0eb3f`, `tests/test_ledger.py`, ADR-0040 (new); `app/models.py`, `app/access/scoped.py`;
  ADR-0039 (Accepted), the index, `CLAUDE.md`, task index (T1.15 → Completed, T1.16 → In progress),
  this log.

**Next task**
- T1.16-b: concurrent postings on Postgres (AC-INV-07) and reversal hardening.

---

## 2026-11-12 — T1.15 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #34 was merged with a merge commit (`64073b4`). CI
  on its head `6e32c36`, all five required jobs green: SQLite 837 passed, 13 skipped; PostgreSQL 16
  850 passed, 0 skipped (the pack-size backfill test included); lint and types; dependency audit;
  Docker image. Same five green on `main` after the merge. Acceptance met: AC-INV-02, AC-INV-03.

**Decisions**
- ADR-0039 accepted with the merge.

**Files changed**
- Task index (T1.15 → Completed), ADR-0039 status and index, this log.

---

## 2026-11-12 — T1.15 Units, packages and conversions

**Implemented**
- **Resolver** (`app/transform/conversions.py`, pure): any built-in unit or item package into the
  item's base unit, exact to four places. Within a dimension by constants (tbsp and tsp added);
  across dimensions only by the item's own conversion. Otherwise it refuses, naming the missing
  conversion (DR-11). `entered_base()` in `app/items.py` applies it to an item.
- **Packages** (`item_packages`): "case" = 6 × gal, or 24 × another package; nesting loops and
  names that clash with units are refused; one package says how deliveries arrive.
  **Conversions** (`item_unit_conversions`): "1 lb = 340 ml", one per pair of measures, both ways.
  Migration `6d82b619c66f`.
- **The delivery package sets every stock row's pack size**, which receiving and scanning read,
  so there is one source of truth until T2.11. The add-item form's pack size becomes the "pack"
  package. **Backfill**: existing pack sizes became packages ("pack", "pack 2"); the first is the
  delivery package.
- **Entry and editor**: counts accept any unit or package (`unit`); an unconvertible one answers
  400 with the reason. The item page lists packages with what each is in the base unit (exact),
  and edits packages and conversions. Every change is audited.
- ADR-0039 (Proposed); ADR-0038 Accepted; `CLAUDE.md` states the rule.

**Verified (locally, SQLite)**
- `tests/test_units_packages.py` (20): **AC-INV-02** (2 lb = 907.1847 g; 1 case of 6 × 1 gal =
  22,712.4707 ml) in the resolver and through the count form; **AC-INV-03** (120 ml for a
  weight item refused, naming the missing conversion; after 1 lb = 340 ml it records 160.0914 g)
  in the resolver and through the count form, with a second conversion for the same measures
  refused; the JuJu press-yield fixture (1 lb ginger = 225 ml, both ways); nested packages, loops,
  unit-name clashes and unknown units; tbsp and tsp; seeded round-trip property tests within and
  across dimensions; the delivery package drives the stock rows' pack size (create, switch,
  remove, a package still in use refused); a package in another measure resolves once its
  conversion exists; a base-unit change after movement is refused.
- `tests/test_migrations.py`: pack sizes became packages (exact display unit or base unit, first
  one delivers). Isolation suite: the five new routes refuse another business's items, packages
  and conversions.
- In the browser (local server, test data): added a "case" of 6 L as the delivery package (shown
  as 6000 ml) and a conversion of 1 L = 1030 g on the item page.
- Full suite 837 passed, 13 skipped (811 passed, 12 skipped before; the new skip is the Postgres half of the pack-size backfill test, run in CI); ruff, mypy and the docs checker clean.

**Files changed**
- `app/transform/conversions.py`, migration `6d82b619c66f`, `tests/test_units_packages.py`,
  ADR-0039 (new); `app/units.py`, `app/models.py`, `app/items.py`, `app/access/scoped.py`,
  `app/web/catalog.py`, `app/web/dashboard.py` (count unit), `app/web/templating.py` (`num`, `unit`
  filters), `app/web/templates/app/catalog_item.html`, `tests/test_isolation.py`,
  `tests/test_migrations.py`; ADR-0038 (Accepted), the index, `CLAUDE.md`, task index (T1.14 →
  Completed, T1.15 → In review), this log.

**Next task**
- T1.16 Ledger schema and posting service (depends on T1.01, T1.13, T1.15).

---

## 2026-11-12 — T1.14 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #33 was merged with a merge commit (`b0f42c2`). CI
  on its head `a94573a`, all five required jobs green: SQLite 811 passed, 12 skipped; PostgreSQL 16
  823 passed, 0 skipped; lint and types; dependency audit; Docker image. Same five green on `main`
  after the merge. Acceptance met: AC-INV-01.

**Decisions**
- ADR-0038 accepted with the merge.

**Files changed**
- Task index (T1.14 → Completed), ADR-0038 status and index, this log.

---

## 2026-11-12 — T1.14 Item management UI

**Implemented**
- **Screens at `/app/catalog`** ("Items" in the menu; `/app/items/new` redirects there):
  - a list with search and filters (category, supplier, status, low stock, expiring within 7
    days of each location's business date, location);
  - an item page: details, per-location levels (reorder point, par, minimum, storage area,
    stocked), stocking it at another location, barcodes, deactivate or bring back;
  - a categories page: add, rename, merge, archive, restore.
  Looking takes `inventory.view`; changing takes `item.edit` and the subscription's write rule.
- **Service** (`app/items.py`, rules in `app/transform/items.py`): items created at several
  locations at once with opening quantities (stock rows linked by the T1.13 hook); definitions
  and levels written to the split tables; names unique in any case; the unit picked decides the
  dimension, locked once stock has moved (INV-FR-14); the old form's pack size, delivery unit,
  lead time and codes stay on the new form. Every change is audited.
- **Categories** (`inventory_categories`, migration `9c903ba85a8f`): the T1.13-a free-text
  category becomes a link; typing a name reuses a category in any case; merging moves items and
  archives the source. Items gain notes.
- **Deactivated items leave every pick list**: `active_stock()` also requires the item active.
- ADR-0038 (Proposed); ADR-0037 Accepted; ADR-0035 updated; `CLAUDE.md` states the rule.

**Verified (locally, SQLite)**
- `tests/test_catalog.py` (13), **AC-INV-01**: an item is created once and stocked at the chosen
  locations with opening counts; names are unique in any case; editing changes it everywhere it
  is shown; the dimension locks once stock has moved; levels are set per location in the item's
  unit and validated; a deactivated item keeps its stock and counts, leaves the stock list and
  pickers, shows under inactive, and comes back; stocking at another location adds an empty row
  once; the old address redirects; the old form's pack size, delivery unit, lead time and codes
  are still set. **INV-FR-10**: search by name, category, supplier, low stock,
  expiring, location; a foreign category is 404. **INV-FR-03**: categories created, renamed,
  merged, archived (out of the picker, still on its items) and restored; typed names reuse a
  category. Employees can look but not change. Audit events for each change.
- Isolation suite: the eleven new routes that take an id refuse another business's items,
  settings, categories and locations. Permission suite: `inventory.view` or `item.edit`.
- In the browser (local server, test data): added an item at two locations, saw both on its page,
  saved a par level and storage area, and browsed the list and categories.
- Full suite 811 passed, 12 skipped (787 before); ruff, mypy and the docs checker clean.

**Files changed**
- `app/items.py`, `app/web/catalog.py`, templates (`app/catalog.html`, `app/catalog_item.html`,
  `app/categories.html`, `app/item_form.html` rewritten), migration `9c903ba85a8f`,
  `tests/test_catalog.py`, ADR-0038 (new); `app/models.py`, `app/catalog.py`,
  `app/transform/items.py`, `app/access/scoped.py`, `app/audit.py`, `app/web/dashboard.py` (old
  form removed), `app/main.py`, templates (`base.html`, `app/dashboard.html`,
  `app/receiving_review.html`), `tests/test_isolation.py`, and three tests that used the old form
  (`test_locations.py`, `test_memberships.py`, `test_schema_hygiene.py`); ADR-0037 (Accepted), ADR-0035, the
  index, `CLAUDE.md`, task index (T1.13 → Completed, T1.14 → In review), this log.

**Next task**
- T1.15 Units, packages and conversions.

---

## 2026-11-12 — T1.13 completed

**Verified**
- The owner merged PR #32 (T1.13-b) with a merge commit (`0d1d70f`). CI on its head `a37d599`,
  all five required jobs green: SQLite 787 passed, 12 skipped; PostgreSQL 16 799 passed, 0
  skipped; lint and types; dependency audit; Docker image. Same five green on `main` after the
  merge. With T1.13-a (#31): every stock item maps to exactly one item and item location, and
  existing screens are unchanged.

**Decisions**
- ADR-0037 accepted with the merge.

**Files changed**
- Task index (T1.13 → Completed), ADR-0037 status and index, this log.

---

## 2026-11-12 — T1.13-b Item model split: readers moved

**Implemented**
- **Reads come from the split rows**: a stock item's `name`, `category`, `dimension`,
  `stock_unit` and `tracks_expiry` read from its inventory item, and `reorder_point_base`,
  `par_level_base` and `is_active` from its item location (`SplitField`, `app/models.py`). The
  table columns keep their names; the mapped legacy attributes are `_name` and so on (DM-16).
- **Writes reach both**: setting one of those fields updates the split row (with `base_unit` and
  `tracks_batches`) and the legacy column; the flush hook only links new stock items now.
- **Queries moved**: the active filter and the name order use the split tables
  (`active_stock()`, `by_item_name()`) in the stock list, derived-quantity refresh and both
  receiving lists. Both relationships load with the stock item, so no extra queries.
- ADR-0037 (Proposed); ADR-0036 Accepted and updated; ADR-0010 updated; `CLAUDE.md` states the
  rule.

**Verified (locally, SQLite)**
- `tests/test_item_split.py` (12): what the item screens will change directly (the item's name
  and unit, the location's reorder point and active flag) is what the stock list shows, sorted by
  the item's name, without consulting the legacy column; writing a stock item fills the split row
  and the legacy column, derived fields included; no product query filters or sorts on a legacy
  column. The T1.13-a tests still pass.
- Acceptance (T1.13): every stock item maps to exactly one item and item location (DM-5 tests);
  existing screens unchanged: the full suite passes untouched. Full suite 787 passed, 12 skipped (784 before); ruff, mypy and
  the docs checker clean.

**Files changed**
- ADR-0037 (new); `app/models.py`, `app/catalog.py`, `app/orchestration/views.py`,
  `app/orchestration/receiving.py`, `app/web/receiving.py`, `tests/test_item_split.py`;
  ADR-0036 (Accepted), ADR-0010, the index, `CLAUDE.md`, task index (T1.13 → In review), this log.

**Next task**
- T1.14 Item management UI (its dependencies T1.13 and T1.06 complete once this merges).

---

## 2026-11-12 — T1.13-a merged

**Verified**
- The owner merged PR #31 with a merge commit (`1e37e69`). CI on its head `4f14bc2`, all five
  required jobs green: SQLite 784 passed, 12 skipped; PostgreSQL 16 796 passed, 0 skipped (the
  DM-5 backfill test included); lint and types; dependency audit; Docker image. Same five green
  on `main` after the merge.

**Decisions**
- ADR-0036 accepted with the merge.

**Files changed**
- ADR-0036 status and index, this log.

---

## 2026-11-12 — T1.13-a Item model split: schema, backfill and mirror

**Implemented**
- **Tables** (migration `e3f7a1c9d5b2`, DM-5): `inventory_items` (business, slug, name, type,
  category, dimension, base and display unit, batch and expiry tracking, shelf life, active;
  unique per business and slug) and `item_locations` (location, item, reorder point, par, min,
  storage area, active; unique per location and item). `stock_items` gains links to both.
- **Backfill**: every stock item becomes one item location; the same slug across locations is
  one item when measured the same way, otherwise its own item with the dimension in the slug;
  anything with a shelf price is `resale`, the rest `raw`.
- **Mirror** (`app/catalog.py`): a `before_flush` listener links each new stock item to its item
  (found or created) and a new item location, and carries changed definition fields to the item
  and changed settings to the location; quantity changes write nothing there. Scoped reads:
  `inventory_items()` (business-wide) and `item_locations()` (location scope). Rules in
  `app/transform/items.py`.
- No screen changes: every reader still uses `stock_items` (T1.13-b moves them). ADR-0036
  (Proposed); ADR-0010 updated; ADR-0035 Accepted; `CLAUDE.md` states the rule.

**Verified (locally, SQLite)**
- `tests/test_item_split.py` (9): a new stock item gets its item and settings; the same item at
  two locations is one item with two settings, also when added in one flush (as the Square sync
  does); a slug measured differently becomes its own item; definition and setting changes reach
  the split tables; a quantity change writes nothing there; the type and slug rules; **DM-5 over
  the demo business**: every stock item maps to exactly one item and location with matching
  settings, and every item has a location; items are business-wide while settings follow the
  location scope and another business's rows stay out.
- `tests/test_migrations.py`: DM-5 backfill over pre-split rows (two locations, a shared slug, a
  dimension clash, a resale item) gives the expected items and links, and the downgrade keeps
  every stock item; the model/migration diff stays empty.
- Acceptance: existing screens unchanged: the full suite passes untouched. Full suite 784 passed, 12 skipped (774 passed, 11 skipped before; the new skip is the Postgres half of the DM-5 migration test, run in CI);
  ruff, mypy and the docs checker clean.

**Files changed**
- `app/catalog.py`, `app/transform/items.py`, migration `e3f7a1c9d5b2`,
  `tests/test_item_split.py`, ADR-0036 (new); `app/models.py`, `app/access/scoped.py`,
  `tests/test_migrations.py`; ADR-0010, ADR-0035 (Accepted), the index, `CLAUDE.md`, task index
  (T1.12 → Completed, T1.13 → In progress), this log.

**Next task**
- T1.13-b: move the readers to the split tables.

---

## 2026-11-12 — T1.12 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #30 was merged with a merge commit (`0530973`). CI
  on its head `cee0737`, all five required jobs green: SQLite 774 passed, 11 skipped; PostgreSQL 16
  785 passed, 0 skipped; lint and types; dependency audit; Docker image. Same five green on `main`
  after the merge. Acceptance met: AC-ADM-04. Every M1 task (T1.01–T1.12) is complete; the
  Stage 1 exit criteria (gates G1, G2) also need M2.

**Decisions**
- ADR-0035 accepted with the merge.

**Files changed**
- Task index (T1.12 → Completed), ADR-0035 status and index, this log.

---

## 2026-11-11 — T1.12 Audit events

**Implemented**
- **`audit_events`** (migration `d8a2b6e4f1c3`): business, location (empty for business-wide
  changes), time, actor kind (user, system, support) and actor, action, subject, a one-line
  summary, the changed fields before and after, client address; indexed by (business, time).
- **`record_audit()`** (`app/audit.py`), called for: the business profile; locations added,
  changed, archived, restored; invitations sent and withdrawn, people joining (recorded as
  themselves), role or scope changes, removals; Square connected or reconnected; plan or status
  changes from Stripe (recorded as the product). A save that changes nothing records nothing.
- **Append-only**: only `record_audit()` inserts; `update_scoped` refuses the table; a test fails
  if any other module names `AuditEvent`. Nothing deletes events (SEC-14: kept at least a year).
- **History screen** (`/app/audit`, `audit.view`, linked from Settings): newest first, filter by
  kind of change and person, 100 at a time with older pages. Owners and Administrators see
  everything; Managers only their locations' changes, never business-wide ones.
- ADR-0035 (Proposed); ADR-0034 Accepted; `CLAUDE.md` states the rule.

**Verified (locally, SQLite)**
- `tests/test_audit.py` (10): each audited service writes one event: the business profile
  (with before and after, actor and address; an unchanged save writes nothing), each location
  change against its location, each team change by who made it (the person joining for a join),
  Square connecting, a Stripe plan change as the product (a repeat writes nothing).
  **AC-ADM-04**: settings, role and connection changes appear in the history, with filters by
  kind and person; Managers see only their locations (a location-limited one only theirs) and
  no business-wide changes; Employees get 403; older pages work. Append-only: the scoped layer
  refuses updates; no other module names the table.
- Isolation suite: `?person=` from another business answers 404; permission suite:
  `audit.view`.
- In the browser (local server, test data): changed the business name in Settings, opened the
  history from Settings, and saw the change with its old and new name.
- Full suite 774 passed, 11 skipped (763 before); ruff, mypy and the docs checker clean.

**Files changed**
- `app/audit.py`, `app/web/audit.py`, `app/web/templates/app/audit.html`, migration
  `d8a2b6e4f1c3`, `tests/test_audit.py`, ADR-0035 (new); `app/models.py`, `app/access/scoped.py`,
  `app/web/locations.py`, `app/team.py`, `app/web/team.py`, `app/web/dashboard.py`,
  `app/orchestration/stripe_events.py`, `app/main.py`, `app/web/templates/app/settings.html`,
  `tests/test_isolation.py`, `tests/test_permissions.py`; ADR-0034 (Accepted), the index,
  `CLAUDE.md`, task index (T1.11 → Completed, T1.12 → In review), this log.

**Next task**
- With this merged, every M1 task (T1.01–T1.12) is complete; gate G1's sign-off is the owner's.
  Next: T1.13 Item model split (M2).

---

## 2026-11-11 — T1.11 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #29 was merged with a merge commit (`f0c5cd6`). CI
  on its head `1701244`, all five required jobs green: SQLite 763 passed, 11 skipped; PostgreSQL 16
  774 passed, 0 skipped; lint and types; dependency audit; Docker image. Same five green on `main`
  after the merge. Acceptance met: an enrolled person cannot sign in without a code or recovery
  code; a recovery code works once.
- The PR's first run was lost in a GitHub Actions incident (queued, could not be cancelled). A
  manual run passed on the same commit; with the owner's approval the PR was closed and reopened
  to start a fresh PR run, which passed and satisfied the required checks.

**Decisions**
- ADR-0034 accepted with the merge, approving the code limit.

**Files changed**
- Task index (T1.11 → Completed), ADR-0034 status and index, this log.

---

## 2026-11-11 — T1.11 TOTP MFA

**Implemented**
- **Enrolling** (`/app/settings/mfa`, linked from Settings): a QR code (`segno`, inline SVG) and
  setup key for an authenticator app; one matching code turns it on, shows ten recovery codes once,
  and ends every other session. The secret is encrypted with the application key (`app/crypto.py`);
  recovery codes are stored as SHA-256 hashes (migration `c5e1f0a94b2d`).
- **Signing in**: after a correct password, an enrolled person gets only a five-minute signed mark
  and the code page (`/login/code`); the session starts when an authenticator or recovery code
  matches. Codes are good for their 30-second step and one either side, never twice; a recovery
  code works once. 5 wrong codes in 15 minutes lock the step (1 minute, doubling to an hour).
- **Managing**: new recovery codes need a code; turning it off needs the password and a code;
  `python -m app.cli reset-mfa --email` turns it off for a locked-out person and ends their
  sessions. Owners and Administrators without it see a prompt on every page (PD-20); it is not
  required. An enrolled account can join an invitation only while signed in.
- Dependencies `pyotp` 2.10.0 (ID-23) and `segno` 1.6.6 (owner approved 2026-11-11), locked in
  `uv.lock`. ADR-0034 (Proposed); ADR-0033 Accepted; ADR-0023 notes the arrival; `CLAUDE.md`
  states the rule.

**Verified (locally, SQLite)**
- `tests/test_mfa.py` (16), acceptance: an enrolled person cannot sign in without a code (no
  session row after the password alone); a recovery code works once. Also: enrolling takes a code
  and shows ten codes once, with the secret encrypted and only hashes stored; the setup key stays
  the same across reloads until confirmed; turning it on signs out other devices; no encryption
  key, no enrolment; a code works only once (replay refused); guessing is stopped (429); the code
  step needs a fresh password step; turning it off needs password and code; new recovery codes
  replace the old; the Owner prompt shows until it is on and never on its own pages; support can
  reset it; an invitation never signs in an enrolled account by password; the step window and
  replay rules at fixed times; recovery code format and hashing.
- In the browser (local server, test data): the Owner prompt, the QR code and setup key,
  enrolling with a computed code, the recovery codes, then signing out and in: the password led
  to the code page with `/app` still closed, and a code finished the sign-in.
- Full suite 763 passed, 11 skipped (747 before); ruff, mypy and the docs checker clean.

**Decision for the owner**
- The code limit (5 wrong codes in 15 minutes, 1 minute doubling to an hour) is security
  configuration: merging this pull request approves it.

**Files changed**
- `app/crypto.py`, `app/mfa.py`, `app/transform/mfa.py`, `app/web/mfa.py`, templates
  (`app/mfa.html`, `auth/mfa_challenge.html`), migration `c5e1f0a94b2d`, `tests/test_mfa.py`,
  ADR-0034 (new); `app/models.py`, `app/web/auth.py`, `app/web/team.py`, `app/security.py`,
  `app/throttle.py`, `app/config.py`, `app/cli.py`, `app/main.py`, templates (`base.html`,
  `app/settings.html`, `auth/accept_invitation.html`), `pyproject.toml`, `uv.lock`,
  `tests/test_permissions.py`; ADR-0033 (Accepted), ADR-0023, the index, `CLAUDE.md`, task index
  (T1.10 → Completed, T1.11 → In review), this log.

**Next task**
- T1.12 Audit events.

---

## 2026-11-11 — T1.10 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #28 was merged with a merge commit (`f954294`). CI
  on its head `427f8da`, all five required jobs green: SQLite 747 passed, 11 skipped; PostgreSQL 16
  758 passed, 0 skipped; lint and types; dependency audit; Docker image. Same five green on `main`
  after the merge. Acceptance met: AC-STF-01, AC-STF-04, AC-STF-05.

**Decisions**
- ADR-0033 accepted with the merge, approving the invitation limit.

**Files changed**
- Task index (T1.10 → Completed), ADR-0033 status and index, this log.

---

## 2026-11-11 — T1.10 Invitations and team management

**Implemented**
- **Invitations** (`invitations`, `invitation_locations`, migration `a3c7d133e37d`; `app/team.py`):
  email, role, all locations or a list, inviter, the SHA-256 of a random token, 7-day expiry,
  accepted or withdrawn. Inviting an address again withdraws its earlier link. The email links
  to a page whose button posts the token.
- **Accepting** (`/invitations/accept`): only as the invited address. Signed in as it: one click.
  Signed in as someone else: refused. Signed out with an account: its password (throttled like
  sign-in). No account: a new password creates one, already confirmed. Joining switches the
  browser to that business; a removed member invited back gets the new role.
- **Team page** (`/app/team`, `team.manage`, linked from Settings): members with role and
  locations, change role and scope, remove; pending and lapsed invitations with send again and
  withdraw. Rules in `app/transform/team.py`: only `owner.manage` touches an Owner; the last active
  Owner cannot be demoted or removed; nobody changes their own access there; Owners and
  Administrators always cover every location.
- **Removal** revokes the membership and ends that business's sessions at once. Inviting needs a
  confirmed address and is throttled at 20 an hour per person (proposed; merging approves it).
  Removing and withdrawing work even when the subscription is read-only.
- ADR-0033 (Proposed); ADR-0032 Accepted; `CLAUDE.md` states the rule.

**Verified (locally, SQLite)**
- `tests/test_team.py` (21): **AC-STF-01**: an invitation creates the membership with its role,
  confirms the address, stores only the hash, and works once; it lasts 7 days and is dead after;
  only the invited address can use it; an existing account joins with its password and keeps its
  other business; a signed-in invitee joins in one click; a location-limited invitation gives
  exactly that location; inviting again or withdrawing kills the earlier link; an existing member
  is not invited; inviting waits for a confirmed address; 20 invitations an hour then a wait;
  guessed links are stopped. **STF-FR-06**: a new role applies on the member's next request.
  **AC-STF-04**: removal ends access and every session at once; a removed member invited back
  gets the new role. **AC-STF-05**: the last Owner cannot be demoted or removed, whoever asks; an
  Administrator cannot add, change or remove an Owner; an Owner can add a second Owner who can
  then step the first down; nobody changes their own access; the pure rules.
- Isolation suite: the four team routes refuse another business's members, invitations and
  locations (404) and change nothing; permission suite: each route needs `team.manage`.
- In the browser (local server, test data): invited a Manager limited to one location, accepted
  as a new account, landed in the business with the Manager menu; the team page answered 403.
- Full suite 747 passed, 11 skipped (722 before); ruff, mypy and the docs checker clean.

**Decision for the owner**
- The invitation limit (20 an hour per person) is security configuration: merging this pull
  request approves it.

**Files changed**
- `app/team.py`, `app/transform/team.py`, `app/web/team.py`, migration `a3c7d133e37d`, templates
  (`app/team.html`, `auth/accept_invitation.html`, `email/invitation.*`), `tests/test_team.py`,
  ADR-0033 (new); `app/models.py`, `app/access/` (scoped, system), `app/security.py` (`login_user`
  returns the session), `app/throttle.py`, `app/main.py`, `app/web/templates/app/settings.html`,
  `tests/test_isolation.py`, `tests/test_permissions.py`; ADR-0032 (Accepted), the index,
  `CLAUDE.md`, task index (T1.09 → Completed, T1.10 → In review), this log.

**Next task**
- T1.11 TOTP MFA (needs a new dependency: owner approval, ID-23).

---

## 2026-11-11 — T1.09 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #27 was merged with a merge commit (`4394192`). CI
  on its head `96f2faa`, all five required jobs green: SQLite 722 passed, 11 skipped; PostgreSQL 16
  733 passed, 0 skipped; lint and types; dependency audit; Docker image. Same five green on `main`
  after the merge. Acceptance met: AC-SAAS-03; probe R8 retired.

**Decisions**
- ADR-0032 accepted with the merge, approving its limits.

**Files changed**
- Task index (T1.09 → Completed), ADR-0032 status and index, this log.

---

## 2026-11-11 — T1.09 Login throttling

**Implemented**
- **Counters in the database** (`throttles`, migration `60bee21fefbd`; `app/throttle.py`): one row
  per rule and subject, keyed by the rule and the SHA-256 of the email or IP address, so every
  server counts the same attempts and neither is stored. A nightly job prunes counters untouched
  for a day.
- **Rules** (proposed; merging approves them): sign-in 5 wrong passwords per account and 20 per
  address in 15 minutes; reset emails 3 an hour per account and 10 per address; confirmation
  resends 3 an hour per account; links that did not work 10 per address in 15 minutes. Past the
  limit the lock starts at the rule's first lock and doubles with every further attempt (sign-in
  and links: 1 minute up to an hour). Refused attempts are not counted.
- **Replies reveal nothing**: a locked sign-in answers 429 with Retry-After and one sentence for
  every account, real or not; a throttled reset request shows the usual page and sends nothing; a
  throttled resend says to check the inbox. A good sign-in clears the account's count, not the
  address's.
- Probe R8 retired (its CSRF half went in T1.07). ADR-0032 (Proposed); ADR-0031 Accepted;
  `CLAUDE.md` states the rule.

**Verified (locally, SQLite)**
- `tests/test_throttling.py` (14): **AC-SAAS-03**: five wrong passwords lock the account even
  against the right one (429, Retry-After); counters hold no email or address; the lock ends and a
  good sign-in starts the count again; each guess past the limit doubles the lock; one address
  guessing at many accounts is stopped while another address is not; guesses from many addresses
  add up for one account (the count is shared, not per server); a locked unknown account reads the
  same as a real one; a good sign-in does not wipe the address's count; reset emails stop after
  three an hour without the page changing; one address cannot send resets to everyone;
  confirmation resends stop after three; guessing at links is stopped, while a real link still
  works from another address; old counters are pruned and live ones kept.
- Full suite 722 passed, 11 skipped (708 before); ruff, mypy and the docs checker clean.

**Decision for the owner**
- The limits are security configuration: merging this pull request approves them; say if any
  should differ.

**Files changed**
- `app/throttle.py`, migration `60bee21fefbd`, `tests/test_throttling.py`, ADR-0032 (new);
  `app/models.py`, `app/web/auth.py`, `app/web/accounts.py`, `app/orchestration/scheduler.py`,
  `app/web/templates/base.html`; probe file (R8 retired); ADR-0031 (Accepted), the index,
  `CLAUDE.md`, task index (T1.08 → Completed, T1.09 → In review), this log.

**Next task**
- T1.10 Invitations and team management.

---

## 2026-11-07 — T1.08 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #26 was merged with a merge commit (`664fb5d`). CI
  on its head `ba0bab7`, all five required jobs green: SQLite 708 passed, 11 skipped; PostgreSQL 16
  719 passed, 0 skipped; lint and types; dependency audit; Docker image. Same five green on `main`
  after the merge. Acceptance met: AC-SAAS-02, AC-SAAS-04.

**Decisions**
- ADR-0031 accepted with the merge.

**Files changed**
- Task index (T1.08 → Completed), ADR-0031 status and index, this log.

---

## 2026-11-07 — T1.08 Email verification, password reset and change

**Implemented**
- **Single-use emailed links** (`auth_tokens`, migration `6fbdcbb20640`): only the token's hash
  is stored; a new link ends the earlier ones for the same purpose; confirmation links last 48
  hours, reset links one hour. A link opens a page whose button posts the token, so a mail
  scanner fetching links cannot use one up.
- **Confirming the address** (SAAS-A-02): sign-up sends the link (`users.email_verified_at` is
  set when it is used). Until then connecting Square, uploading or re-reading an invoice and
  reading an expiry photo answer 403 (`require_verified`); a banner explains and offers to send
  the link again. Inviting staff joins the gate in T1.10.
- **Forgotten password** (SAAS-A-05): the request answers the same whether or not the account
  exists; the new password ends every session and confirms the address; a password under 10
  characters is refused without using the link up.
- **Changing the password** in settings: the current one is required; every other device is
  signed out and this one continues on a new session.
- Login links to "Forgot your password?"; `python -m app.cli verify-email --email` confirms an
  address by hand; the demo owner is created confirmed. Existing accounts start unconfirmed.
- ADR-0031 (Proposed); ADR-0030 Accepted (the owner's merge approved its timeouts); `CLAUDE.md`
  and README updated.

**Verified (locally, SQLite)**
- `tests/test_accounts.py` (13): sign-up sends a hashed, 48-hour link and leaves the address
  unconfirmed; **AC-SAAS-02**: an unconfirmed account gets 403 for an invoice upload, an expiry
  photo and connecting Square; the link page does not use the link, the post confirms once, a
  second use fails; a new link replaces the old; an expired link does nothing; the reset request
  reads the same for known and unknown addresses and mails only the known one; **AC-SAAS-04**: a
  reset link works once within the hour, ends every session, and the old password stops working;
  a short password keeps the link usable; an expired reset link points to a new one; a
  confirmation link cannot reset a password; changing the password signs out every other device
  and keeps this one; wrong or short changes are refused and change nothing.
- Fixtures that sign up and then upload confirm the address first (`tests/accounts.py`); the
  route declaration test lists the new public and personal routes.
- Full suite 708 passed, 11 skipped (695 before); ruff, mypy and the docs checker clean. The demo
  seeder and `verify-email` ran on a scratch database.

**Open issues**
- These forms are not rate-limited yet (T1.09).

**Files changed**
- `app/web/accounts.py`, migration `6fbdcbb20640`, templates `auth/verify_email.html`,
  `auth/forgot_password.html`, `auth/reset_password.html`, `email/verify_email.{html,txt}`,
  `email/reset_password.{html,txt}`, `tests/accounts.py`, `tests/test_accounts.py`, ADR-0031 (new);
  `app/models.py`, `app/security.py`, `app/main.py`, `app/cli.py`, `app/web/{auth,dashboard,
  receiving,scanning}.py`, templates `base.html`, `auth/login.html`, `app/settings.html`; seven
  test files' fixtures; ADR-0030 (Accepted), the index, `CLAUDE.md`, `README.md`, task index (T1.07
  → Completed, T1.08 → In review), this log.

**Next task**
- T1.09 Login throttling.

---

## 2026-11-07 — T1.07 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #25 was merged with a merge commit (`5805170`),
  approving the 12-hour idle and 14-day session limits. CI on its head `199c78e`, all five
  required jobs green: SQLite 695 passed, 11 skipped; PostgreSQL 16 706 passed, 0 skipped; lint
  and types; dependency audit; Docker image. Same five green on `main` after the merge.
  Acceptance met: a revoked member is blocked on the next request (AC-STF-04); a POST without the
  token is refused; probe R8's CSRF half retired.

**Decisions**
- ADR-0030 accepted with the merge, timeouts included.

**Files changed**
- Task index (T1.07 → Completed), ADR-0030 status and index, this log.

---

## 2026-11-07 — T1.07 Server-side sessions, CSRF, POST logout

**Implemented**
- **Sessions are rows** (`sessions`, migration `8fadf35f1453`): token hash, user, the business
  chosen, created, last seen, absolute end, revoked. The signed cookie holds only the random
  token and the form token; the chosen business moved from the cookie to the row.
- **Timeouts** (proposed; merging approves them): 12 hours without a request, 14 days after
  sign-in; both are settings (`SESSION_IDLE_MINUTES`, `SESSION_MAX_DAYS`). Last-seen is written at
  most every 5 minutes. The cookie's lifetime matches the absolute end.
- **Rotation and revocation**: a new token at every sign-in, ending the browser's previous
  session; logout ends the row; "Log out all devices" on the settings page ends every row of the
  person; `revoke_sessions` (for password changes, T1.08) and `revoke_membership` (revokes the
  membership and ends the sessions acting for it).
- **CSRF**: an ASGI middleware refuses a state-changing request without this session's token
  (403, "reload the page"); all 25 POST forms carry it as a hidden field and the scanner's four
  fetch calls as a header; Square and Stripe webhooks are exempt (signed). A new form token at
  every sign-in.
- **Logout is a POST** (a button in the header); `GET /logout` answers 405.
- Tests post like a browser: `tests/browser.py` adds the session's token unless a test sends its
  own; the async concurrency test reads the token from the page.
- Probe R8's CSRF half retired (its throttling half stays for T1.09). ADR-0030 (Proposed);
  ADR-0029 Accepted; `CLAUDE.md`, README and `.env.example` updated.

**Verified (locally, SQLite)**
- `tests/test_sessions.py` (19): the cookie holds only the token, the row only its hash; sign-in
  rotates and ends the previous session; logout ends it for good (a copied cookie no longer
  works); logout needs a POST; idle and absolute timeouts end a session, use keeps it alive;
  logging out everywhere ends every device; the chosen business is kept on the server;
  **AC-STF-04**: revoking a member blocks their very next request and ends their session, others
  unaffected; every POST form in the templates carries the token; the login page carries one;
  posts with no token, a forged one or another session's are refused and change nothing; the
  token works as a form field in a multipart upload; sign-in issues a new token; webhooks need
  none; the refusal says what to do.
- Full suite 695 passed, 11 skipped (676 before); ruff, mypy and the docs checker clean. Existing suites run unchanged through
  the browser shim, so every earlier POST now passes the CSRF check.

**Decision for the owner**
- The two timeouts (12 hours idle, 14 days absolute) are security configuration: merging this
  pull request approves them; say if they should differ.

**Open issues**
- Everyone signs in again once after this deploys (older cookies carry no session token).

**Files changed**
- `app/web/csrf.py`, `migrations/versions/8fadf35f1453_server_side_sessions.py`,
  `tests/browser.py`, `tests/test_sessions.py`, ADR-0030 (new); `app/models.py`, `app/config.py`,
  `app/security.py`, `app/main.py`, `app/web/auth.py`, `app/web/templating.py`, 14 templates (the
  form token, the logout button, the sessions section, the scanner's header); tests `conftest.py`,
  `test_async_correctness.py`, `test_permissions.py`, five tests moved to POST logout; probe file
  (R8's CSRF half); ADR-0029 (Accepted), the index, `CLAUDE.md`, `README.md`, `.env.example`, task
  index (T1.06 → Completed, T1.07 → In review), this log.

**Next task**
- T1.08 Email verification, password reset and change.

---

## 2026-11-07 — T1.06 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #24 was merged with a merge commit (`e34146d`). CI
  on its head `d1837cd`, all five required jobs green: SQLite 676 passed, 11 skipped; PostgreSQL 16
  687 passed, 0 skipped; lint and types; dependency audit; Docker image. Same five green on `main`
  after the merge. Acceptance met: AC-STF-02 (every role against every declared route),
  AC-STF-08, AC-CMD-03; no route without a permission declaration.

**Decisions**
- ADR-0029 accepted with the merge.

**Files changed**
- Task index (T1.06 → Completed), ADR-0029 status and index, this log.

---

## 2026-11-06 — T1.06 Permission keys and role presets

**Implemented**
- **Catalogue** (`app/access/permissions.py`, strict mypy): every R1 key from
  USER_ROLES_AND_PERMISSIONS §3 and the five R1 presets. Owner holds every key; Employees post
  receivings (PD-19) but do not enter sales (PD-37) and have no void rights until the undo window
  exists; Manager, Administrator and Owner nest. An unknown key fails when the module loads.
- **`require_permission(key)`** on every product route (46 route and method pairs): 403 for a role
  without the key; it also gives the route its `OrgContext`, which now carries the role's
  permissions (`org.can`). The public site, sign-in, signed webhooks and three personal routes are
  listed as such. ruff is told that `require_permission(...)` in a parameter default is safe, as
  for FastAPI's own markers.
- **Costs** (CMD-FR-14, §5): the dashboard, expiring and receiving pages hide money for a role
  without `inventory.view_costs` (the dashboard's health block, whose findings are stated in money,
  with it); the scanner's JSON drops cost fields; a role without `receiving.edit_costs` cannot change
  a line's cost when posting a delivery. Menus and buttons follow the role.
- **Location scope everywhere** (DR-35): counts, lots, alerts, codes, aliases, events, markdowns,
  recipe lines, invoice lines and corrections are filtered through their item's or document's
  location for a location-limited member, replacing T1.02's refusal; every page works for one.
- ADR-0029 (Proposed until this pull request is merged); ADR-0026 and ADR-0028 updated; ADR-0028
  Accepted; `CLAUDE.md` states the rule.

**Verified (locally, SQLite)**
- `tests/test_permissions.py` (13): the presets follow the matrix (owner holds all; nesting;
  Employee and Read-only sets); a mistyped key fails; cost fields are removed at any depth; every
  route declares a key or is listed as public or personal; **AC-STF-02**: each of the five roles
  against every declared route, 403 exactly where the role lacks the key and never a 403 or 500
  where it holds it; **AC-CMD-03**: an Employee's dashboard, expiring and receiving pages carry no
  amount and the scanner's JSON no cost (the owner's do); the menu follows the role; an Employee's
  cost override is ignored; **AC-STF-08**: a Manager of one location gets every page without the
  other location's stock, and 404 for its items, codes, reorder page and CSV, while an owner sees
  both.
- `tests/test_scoped_access.py`: counts follow their item's location under a limit; every tenant
  table resolves under a limit.
- Full suite 676 passed, 11 skipped (662 before); ruff, mypy and the docs checker clean.

**Open issues**
- Keys without a route yet (production, waste, sales, exceptions, team, audit) are exercised when
  their routes arrive; the declaration and matrix tests pick new routes up automatically.
- The health score and its findings are hidden from roles without costs rather than restated
  without money.

**Files changed**
- `app/access/permissions.py`, `tests/test_permissions.py`, ADR-0029 (new); `app/access/context.py`,
  `scoped.py`, `app/security.py`, every module in `app/web/` with product routes,
  `app/web/templating.py`, templates `base.html`, `dashboard.html`, `expiring.html`,
  `receiving.html`, `receiving_review.html`, `settings.html`; `pyproject.toml` (ruff); tests
  `test_scoped_access.py`; ADR-0026, ADR-0028 (Accepted), the index, `CLAUDE.md`, task index (T1.05
  → Completed, T1.06 → In review), this log.

**Next task**
- T1.07 Server-side sessions, CSRF, POST logout.

---

## 2026-11-06 — T1.05 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #23 was merged with a merge commit (`35db5ee`). CI
  on its head `7d6cea5`, all five required jobs green: SQLite 662 passed, 11 skipped; PostgreSQL 16
  673 passed, 0 skipped; lint and types; dependency audit; Docker image. Same five green on `main`
  after the merge. Acceptance met: PA3 inverted and retired; a user in two businesses sees only the
  selected one (AC-STF-07).

**Decisions**
- ADR-0028 accepted with the merge.

**Files changed**
- Task index (T1.05 → Completed), ADR-0028 status and index, this log.

---

## 2026-11-06 — T1.05 Memberships and org switching (DM-4)

**Implemented**
- **Memberships** (`memberships`, `membership_locations`): a person's access to a business, with
  a role (the R1 presets owner, administrator, manager, employee, read-only), active or revoked,
  and all locations or a list. One per person and business; role and status are checked by the
  database. Their permissions are T1.06's.
- **The business a request acts for comes from an active membership only.** The session keeps
  the chosen membership; without a valid choice the person's oldest active membership is used;
  with none, 403. `OrgContext.for_membership` replaces `for_user` and carries the location scope.
  Signing in clears the previous person's choice. `require_tenant` now follows the membership.
- **Switching**: a business picker in the header when a person has more than one;
  `/app/organizations/switch` accepts only a membership the person holds (404 otherwise).
- **Users are global identities**: scoped selects refuse `User`; alerts and the weekly report go
  to `members(db, org)` (active members with active accounts), so a manager of a second business
  gets that business's emails. Square's connect callback files the connection under the active
  business, not `users.tenant_id`.
- Signup and the demo seeder make the creator the Owner.
- **DM-4**, migration `545dd2eaa736`: the two tables, and every existing user as the active Owner
  of the business it signed up with. `users.tenant_id` stays until DM-16; nothing decides access by
  it any more.
- Probe PA3 retired. ADR-0028 (Proposed until this pull request is merged); ADR-0026 updated;
  `CLAUDE.md` states the rule.

**Verified (locally, SQLite)**
- `tests/test_memberships.py` (12): PA3 inverted (one person in two businesses, once each); role
  and status refused outside the presets; signing up makes the owner; after switching only the
  selected business's stock shows, and back again (AC-STF-07); a new item lands in the selected
  business; another person's business cannot be chosen; a revoked membership loses access on the
  next request, and with none left the answer is 403; signing in does not inherit the last
  choice; a location-scoped membership carries its locations into the context; members() returns
  active members only.
- Isolation suite: the coverage test required a case for the switch route; switching to another
  business's membership answers 404 and changes nothing (34 cases pass). Users are now refused by
  scoped selects (test).
- DM-4 migration test: two existing users become the active owners of their own businesses.
- Full suite 662 passed, 11 skipped (647 and 10 before; the new skip is the DM-4 migration test's Postgres run); ruff, mypy and the docs checker clean.

**Open issues**
- A location-limited membership is stored and carries its locations, but pages reading counts,
  lots or alerts refuse it until T1.06 gives those rows a location path (fails closed). No screen
  creates one before invitations (T1.10).
- Roles do not yet limit anything: every member can do everything until T1.06.

**Files changed**
- `migrations/versions/545dd2eaa736_memberships.py`, `tests/test_memberships.py`, ADR-0028 (new);
  `app/models.py`, `app/access/{__init__,context,scoped,system}.py`, `app/security.py`,
  `app/web/auth.py`, `app/web/dashboard.py`, `app/web/templates/base.html`, `app/cli.py`,
  `app/orchestration/{alerts,reporting}.py`; tests `conftest.py`, `test_email.py`,
  `test_webhooks.py`, `test_isolation.py`, `test_scoped_access.py`, `test_migrations.py`; probe
  file (PA3 retired); ADR-0026, ADR-0027 (Accepted), the index, `CLAUDE.md`, task index (T1.04 →
  Completed, T1.05 → In review), this log.

**Next task**
- T1.06 Permission keys and role presets.

---

## 2026-11-06 — T1.04 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #22 was merged with a merge commit (`2f7055c`). CI
  on its head `30ca62c`, all five required jobs green: SQLite 647 passed, 10 skipped; PostgreSQL 16
  657 passed, 0 skipped; lint and types; dependency audit; Docker image. Same five green on `main`
  after the merge. Acceptance met: a business without Square creates a location and then a stock
  item (PA1 retired); AC-ADM-01.

**Decisions**
- ADR-0027 accepted with the merge.

**Files changed**
- Task index (T1.04 → Completed), ADR-0027 status and index, this log.

---

## 2026-11-06 — T1.04 Organization and location model (DM-3)

**Implemented**
- **Locations without a POS.** Owners add, edit, archive and restore locations at
  `/app/locations`: name, address, IANA time zone, currency, the hour the business day starts,
  open days. Provider ids are optional; an owner-added location has none and is never sent to
  Square (the sync's Square calls now take only locations with a Square id, which mypy flagged).
- **Archive is its own state** (`archived_at`): the plan limit skips archived locations and the
  Square sync leaves them off, so an upgrade or Square's status cannot bring one back. Adding and
  restoring respect the plan's allowance (Starter covers one).
- **Square keeps what it supplies** for a location it created: name, time zone and currency are
  shown read-only and not saved from the form; address, cutoff and open days are the owner's.
- **Business profile** (ADM-FR-01): name, address and account contact email on the settings
  page. The optional logo is left for later.
- **Business days** (`app/transform/business_days.py`, strict mypy): `business_date(instant,
  zone, cutoff)` and the open-days mask helpers. Expiry is now judged on each item's location
  business day unless a caller fixes the date: dashboard, expiring page, health, markdown
  suggestions and the alert job (AC-ADM-01).
- **DM-3**, migration `912d17673f03` (additive): `tenants.address`, `contact_email`;
  `locations.address`, `business_day_cutoff_hour` (default 0, CHECK 0–23), `open_days` (default
  127, CHECK 0–127), `archived_at`; provider ids nullable. Its downgrade names owner-added
  locations `manual-<id>` so the older schema's constraints hold.
- Empty states point a business without Square to "Add a location". Probe PA1 retired.
- ADR-0027 (Proposed until this pull request is merged); `CLAUDE.md` states the business-day rule.

**Verified (locally, SQLite)**
- `tests/test_business_days.py` (11): local date versus UTC, cutoff, both daylight-saving
  changes in Los Angeles, offsets, refusals, time-zone names, open-day masks.
- `tests/test_locations.py` (19): PA1 inverted (a business without Square adds a location, then
  an item); five refusals with reasons; editing; Square-owned fields kept; archive and restore;
  the Starter allowance for adding and restoring; an archived location stays off through a Square
  sync and an upgrade; the business profile and its refusals; AC-ADM-01 (a lot dated the 5th is
  expired at 03:00 UTC on the 6th in a UTC location and not in Los Angeles, in positions and in
  the alert job; moving the zone moves the day); the cutoff; a fixed date still applies; the new
  pages render.
- Isolation suite: the coverage test flagged the four new location routes until they had cases,
  and the integer cutoff field until it was listed as a quantity; 33 cases pass.
- DM-3 migration test: a location with no provider ids gets the server defaults (midnight, every
  day); the downgrade names it `manual-1`. Two older tests that pinned exact counts (53 routes, 31
  timestamp columns) now check what they were for without the number.
- Full suite 647 passed, 10 skipped (612 before; the new skip is the DM-3 migration test's Postgres run); ruff, mypy and the docs checker clean. No browser check: the preview tool
  reads another project's launch configuration in this session; the pages are covered by route
  and rendering tests.

**Open issues**
- Until roles exist (T1.06) every member of a business can manage its locations; the requirement
  is Owner and Administrator (`location.manage`).

**Files changed**
- `app/transform/business_days.py`, `app/web/locations.py`, templates `app/locations.html` and
  `app/location_form.html`, migration `912d17673f03` (all new); `app/models.py`, `app/main.py`,
  `app/load/upsert.py`, `app/orchestration/{alerts,health,promotions,subscriptions,sync,views}.py`,
  `app/web/promotions.py`, templates `dashboard.html`, `item_form.html`, `settings.html`; tests
  `test_business_days.py`, `test_locations.py` (new), `test_isolation.py`, `test_migrations.py`,
  `test_schema_hygiene.py`, `test_snack_box_removed.py`; probe file (PA1 retired); ADR-0027 and the
  index, `CLAUDE.md`, task index (T1.03 → Completed, T1.04 → In review), this log.

**Next task**
- T1.05 Memberships and org switching.

---

## 2026-11-06 — T1.03 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #21 was merged with a merge commit (`68f4e89`). CI
  on its head `0d543e4`, all five required jobs green: SQLite 612 passed, 9 skipped; PostgreSQL 16
  621 passed, 0 skipped (the isolation suite runs in both); lint and types; dependency audit;
  Docker image. Same five green on `main` after the merge. Acceptance met: 404/403 for every route
  and operation; the suite runs on Postgres in a required check.

**Files changed**
- Task index (T1.03 → Completed), this log.

---

## 2026-11-06 — T1.03 Tenant-isolation test suite

**Implemented**
- `tests/test_isolation.py`, generated from the app's route table. A route takes an identifier
  when it has a path parameter, a query or form field named `id` or `*_id`, or any integer
  parameter not listed as a quantity (only `lead_time_days` is). That finds 27 routes: reads, writes,
  the invoice photo download and the six pages narrowed by `?location=`.
- Two businesses, each with a location, an item with a lot about to expire, a running markdown, a
  product code and a stored delivery photo with a parsed line. Signed in as A, each route is
  called with B's identifiers: it must answer 404 or 403, the answer must not mention B, and every
  row B owns (every table, every column) must be unchanged. The same call with A's identifiers
  must succeed (200 or 303), so a route that refuses everything cannot pass.
- A coverage test fails when a route takes an identifier and has no case (or a case outlives its
  route). Two cases the route table cannot generate: B's barcode looked up by A's scanner finds
  nothing, and A's own invoice with a line pointed at B's item receives nothing into it. A guard
  test proves the snapshot notices a change.
- **Defect found and fixed:** the six pages narrowed by `?location=` (inventory, expiring,
  health, reorder, reorder CSV, promotions) answered 200 with an empty page for another business's
  location. Nothing leaked, but AC-SAAS-01 asks for 404/403. A shared `location_filter` dependency
  now answers 404 for a location outside the organization.

**Verified (locally, SQLite)**
- The suite (29 tests) passes. Without the `location_filter` fix the six location cases fail; with
  an unscoped lookup planted in the count route its case fails (303 where 404 is required), and
  the planted lookup was removed again.
- Full suite 612 passed, 9 skipped (583 before); ruff, mypy and the docs checker clean.
- Postgres 16 runs in CI (Docker is not running on this machine); the suite is in both required
  test jobs.

**Files changed**
- `tests/test_isolation.py` (new); `app/security.py` (`location_filter`), `app/web/dashboard.py`,
  `health.py`, `promotions.py`; ADR-0026 (Accepted; the location rule), the ADR index,
  `CLAUDE.md`, `TESTING_AND_QUALITY_STRATEGY.md`, task index (T1.02 → Completed, T1.03 → In
  review), this log.

**Next task**
- T1.04 Organization and location model (and T1.05 memberships, both unblocked by T1.02).

---

## 2026-11-06 — T1.02 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #20 was merged with a merge commit (`039ad45`). CI
  on its head `d929de3`, all five required jobs green: SQLite 583 passed, 9 skipped; PostgreSQL 16
  592 passed, 0 skipped; lint and types; dependency audit; Docker image. Same five green on `main`
  after the merge. Acceptance met: the static test passes and the existing cross-tenant tests pass.

**Decisions**
- ADR-0026 accepted with the merge.

**Files changed**
- Task index (T1.02 → Completed), ADR-0026 status and index, this log.

---

## 2026-11-06 — T1.02 Scoped data-access layer (C-33)

**Implemented**
- `app/access/` (strict mypy): `OrgContext` (frozen; organization, user, locations; built only by
  `for_user` through the new `require_org` dependency, or `system(tenant_id)` for scheduled jobs,
  signed webhooks and the command line) and `select_scoped`, `get_scoped`, `update_scoped`, which
  add the organization filter and, for a location-limited context, the location filter. They
  refuse instead of guessing: tables owned by no organization, tables without `tenant_id`, and
  (under a location limit) tables whose location is known only through a parent.
- Every service that took `tenant_id: int` now takes `org: OrgContext` (57 functions: 44 public, 13 private helpers); the
  document, promotion and scanning services that loaded rows by id take it too. Rewritten with an
  AST script, then reviewed by hand.
- Every route that reads tenant rows takes `org`. The per-route `if row.tenant_id != tenant.id`
  checks are gone: a row from another organization is simply not found (404).
- `app/access/system.py` holds the only cross-organization queries, each named for its job:
  sign-in by email, the connection a Square webhook names, the scheduler's tenant lists, the
  Stripe account lookups. Webhooks and scheduled jobs then work through `OrgContext.system`.
- The readiness check's `SELECT 1` moved to `app.db.ping()`. `parse-doc` on the command line now
  takes `--tenant`, like the other per-tenant commands.
- ADR-0026 (Proposed until this pull request is merged); `CLAUDE.md` states the rule.

**Verified (locally, SQLite)**
- `tests/test_scoped_access.py` (10): the scan finds no raw query in `app/web` or
  `app/orchestration`, and a second test proves it catches the old pattern (six findings in a
  pre-T1.02 snippet). Scoped select, get and update stay inside one organization; a location
  limit narrows location rows and not organization-wide ones, and refuses counts (location known
  only through the item); global tables are refused; a context is frozen; sign-in by email and
  webhook merchant lookups behave.
- Existing cross-tenant tests pass unchanged; the suite's callers now pass a context.
- Full suite 583 passed, 9 skipped (573 before; the skips are Postgres-only migration runs);
  ruff, mypy (74 files) and the docs checker clean. Demo seeder, `health` and `report` commands
  ran on a scratch database.

**Deviations from the task text**
- `OrgContext` has no permissions field: the permission catalogue arrives in T1.06, and a field
  nothing checks would be dead weight (ADR-0026).
- The static test also bans `.query()` and SQLAlchemy's `text`, `insert` and `delete`, not only
  `db.get`, `session.get` and `select`.

**Files changed**
- `app/access/{__init__,context,scoped,system}.py` (new), `app/security.py` (`require_org`),
  `app/db.py` (`ping`), every module in `app/orchestration/` that queries, `app/web/{auth,
  dashboard,health,ops,promotions,receiving,scanning,webhooks}.py`, `app/cli.py`; tests: the new
  `test_scoped_access.py` and the callers in eleven test modules; ADR-0026 (new), ADR-0025
  (Accepted), ADR-0001, the ADR index, `CLAUDE.md`, `pyproject.toml` (comment),
  `TARGET_ARCHITECTURE.md`, task index (T1.01 → Completed, T1.02 → In review), this log.

**Open issues**
- Outside the scan, as the task scopes it: `app/load` (Square writers, replaced through the
  ledger in T1.16–T1.18), `app/notify`, `app/security`, `app/entitlements` and the command line
  keep their own tenant filters.

**Next task**
- T1.03 Tenant-isolation test suite.

---

## 2026-11-06 — T1.01 completed

**Verified**
- At the owner's request ("Yes, merge it") PR #19 was merged with a merge commit (`38dbcf8`). CI
  on its head `7700b14`, all five required jobs green: SQLite 573 passed, 9 skipped; PostgreSQL 16
  582 passed, 0 skipped, so DM-2 converted, round-tripped and was checked on Postgres; lint and
  types; dependency audit; Docker image. Same five green on `main` after the merge. Acceptance
  met: probe PA5 inverted and retired; the migration upgrades and downgrades over populated data
  on Postgres.

**Decisions**
- ADR-0025 accepted with the merge.

**Files changed**
- Task index (T1.01 → Completed), ADR-0025 status and index, this log.

---

## 2026-11-06 — T1.01 Schema hygiene: timestamptz, constraints, delete rules (DM-2)

**Implemented**
- `app.db.UTCDateTime`: an instant is written and read as an aware UTC datetime on both databases
  (`timestamptz` on Postgres); a naive value is refused rather than guessed. All 31 timestamp
  columns use it. The `_aware()` helpers (entitlements, alerts, views, Square webhooks) and the
  zone patches in Stripe events, subscriptions and sync are gone. The two places that parse
  Square's text stamps (webhook counts, OAuth token expiry) read a stamp without an offset as UTC.
- Delete rules on all 44 foreign keys: `ON DELETE RESTRICT` by default (`ref()`); `CASCADE`
  (`owned_by()`) only for a document's lines and extraction corrections and a sold item's recipe
  components.
- Ten named CHECK constraints: an item's reorder point, par level and lead time are not negative
  and its pack size is above zero; a batch and a recipe component hold more than nothing; the
  `source` of counts, product codes, batches and email suppressions is one the code writes. Not
  checked, on purpose (ADR-0025): balances, which DR-08 lets go negative, and
  `inventory_events.source`, which holds legacy values and is replaced by the ledger (T1.16).
- SQLite connections enforce foreign keys, so the suite fails there as it would on Postgres.
- Migration `68c6fdbc31a7` (DM-2): converts the columns `AT TIME ZONE 'UTC'` on Postgres, rebuilds
  the foreign keys with their rules and adds the CHECKs (table rebuilds on SQLite); its downgrade
  restores the previous schema.
- The add-item and thresholds forms answer 400 with a reason to a negative threshold or an empty
  pack instead of hitting the database; the thresholds form now also answers 400, not 500, to a
  malformed number. The demo seeder skips a lot that its random sales emptied.
- Probe PA5 retired. ADR-0025 (schema conventions, Proposed until this pull request is merged);
  `CLAUDE.md` states the rule for new tables.

**Verified (locally, SQLite)**
- `tests/test_schema_hygiene.py` (27): instants come back aware in UTC, also when written from
  another zone, and compare correctly in queries; a naive value is refused; every timestamp column
  is `UTCDateTime`; each of the eleven impossible rows is refused; negative balances, minus zero
  and nulls are accepted; a reference to a missing row is refused; deleting an item with history
  or a tenant is refused; deleting a document takes its lines and corrections, a sold item its
  recipe; the forms refuse negative thresholds and an empty pack; Square expiries are aware.
- `tests/test_migrations.py`: a migrated database has every CHECK and delete rule the models
  declare (and `timestamptz` on Postgres); with rows present, DM-2 reads a stored naive
  `2026-11-04 12:00:00` as 12:00 UTC, the downgrade gives back the same wall clock, and no row is
  lost either way. Existing chain, model-drift and rows-survive tests pass.
- Full suite 573 passed, 9 skipped (544 and 7 before; the two new skips are the new migration tests' Postgres runs); ruff and mypy clean; docs checker 0 problems. The demo seeder ran through the
  whole migration chain on a scratch database (7 lots, 9 counts, aware timestamps).
- Postgres 16 runs in CI only: Docker is not running on this machine.

**Files changed**
- `app/db.py`, `app/models.py`, `migrations/versions/68c6fdbc31a7_schema_hygiene.py` (new),
  `app/entitlements.py`, `app/orchestration/{alerts,stripe_events,subscriptions,sync,views}.py`,
  `app/web/{dashboard,webhooks}.py`, `app/providers/square/oauth.py`, `app/cli.py`; tests
  `test_schema_hygiene.py` (new), `test_migrations.py`; probe file (PA5 retired);
  `docs/adr/0025-schema-integrity-conventions.md` (new) and the ADR index, `CLAUDE.md`, task index
  (T1.01 → In review), this log.

**Open issues**
- A local database holding a value the new CHECKs refuse (a negative threshold typed before this
  change) stops the upgrade with the constraint's name; fix the row and rerun. Only development
  databases exist.

**Next task**
- T1.02 Scoped data-access layer (C-33).

---

## 2026-11-06 — T0.05 and T0.11 completed; staging deferred (C-49); gate G0

**Verified**
- T0.05: the owner merged PR #18 with a merge commit (`ee755a2`). CI on its head `f050811`, all
  five required jobs green: SQLite 544 passed, 7 skipped, docs checker 0 problems; PostgreSQL 16
  551 passed, 0 skipped; lint and types; dependency audit; Docker image. The same five are green
  on `main` after the merge. Acceptance met: no snack-box symbol remains (test), 53 product
  routes, five Square scopes, migration tests pass on both databases.
- T0.11: PR #16 was merged with a merge commit (`56d6e7c`); CI on its head green on all five jobs
  (SQLite 614 passed, 6 skipped; PostgreSQL 16 620 passed, 0 skipped). Acceptance met: an ADR
  for every approved ID, indexed and enforced by the docs checker; `CLAUDE.md` points to them.

**Decisions**
- C-49 (owner, 2026-11-06, "defer staging"): staging is not created until a task needs a public
  HTTPS endpoint, first T3.11 (Square sandbox run). T0.09 is Deferred: `render.yaml` stays on
  `main`; the Blueprint, its secrets, the C-48 photo storage and T0.09's acceptance checks are
  done before T3.11. TR-26 moves from G0 to G5.
- Gate G0: every exit criterion is met except "staging deployed from `main`", which C-49 defers:
  CI green on SQLite and Postgres 16 for every push (T0.02); suite hermetic with a developer
  `.env` present (T0.01); dependencies locked and audited (T0.03); probes R3 and R7 retired and C8
  fixed (T0.08, T0.06, T0.07); write-back off with no swallowed failures (T0.08); snack-box code
  and scopes gone (T0.05). The owner started Stage 1 on 2026-11-06 ("Let's start on Stage 1").

**Files changed**
- Task index (T0.05, T0.11 → Completed; T0.09 → Deferred; T1.01 → In progress), T0.09 entry,
  `PRODUCT_DECISIONS.md` (C-49), master roadmap and testing strategy (G0), OD-03, TR-26,
  `docs/roadmap/README.md`, ADR-0002, this log.

**Next task**
- T1.01 Schema hygiene (DM-2).

---

## 2026-11-06 — T0.05 Extract the snack-box module (C-37)

**Implemented**
- **Snack-box repository** (`Souru0712/Snack-box`, private, created by the owner): first commit
  `ae99561` on `main` (the repository was empty, so there was no branch to open a pull request
  against). It holds the module copied unchanged from InventoryOS commit `56d6e7c`: 36 files that
  belonged only to it (orchestration `boxes`/`customers`/`referrals`, web `boxes`/`shop`, pure rules
  `allocation`/`boxes`/`credits`/`taste`, templates, the customer sign-in email, the migration that
  created its tables, seven test files), verbatim excerpts of its parts in five shared files
  (models, entitlements, security, scheduler, Square client) headed with their source lines, and a
  README with permalinks to the smaller references. The owner's local CSV tool was not touched.
- **InventoryOS:** the 35 files removed; routers unmounted; the 11 models and five enums, the
  `inventory_events.box_order_id` column, `SNACK_BOX_TENANT_IDS` and `CUSTOMER_LOGIN_TTL_MINUTES`,
  `owns_snack_box`, shopper sign-in, the box housekeeping job, the Square payment and refund webhook
  branch, `create_payment_link`, the shop's navigation, its email test, and the mypy override for
  its modules. Square now asks merchants for five scopes (merchant profile, items read, inventory
  read and write, orders read) instead of eight.
- **DM-1:** migration `5c1d0f2a9b31` drops the 11 tables, their five Postgres enum types and
  `inventory_events.box_order_id`; it is the reverse of `e7b19fdcb1ce`, generated from it, and keeps
  `webhook_events`, which that migration also created and the product uses. Its downgrade recreates
  the tables empty, so the chain still rolls back to base. Destructive, approved by C-37.
- README, `.env.example`, `CLAUDE.md`, ADR-0004 and ADR-0016 updated; OD-02 done.

**Verified (locally)**
- Routes: 88 before, 35 of them the shop's; 53 after, as T0.05 specifies.
- `tests/test_snack_box_removed.py`: 53 routes and none under `/shop` or `/app/boxes`; Square
  scopes are exactly the five; no trace of the module in `app/` or `scripts/` (names, paths,
  scopes). `tests/test_migrations.py`: the 11 tables and the column are gone after migrating,
  `webhook_events` stays; the existing chain, downgrade-to-base and rows-survive tests pass on
  SQLite (their Postgres runs are in CI).
- ruff, mypy (70 files) clean; docs checker 0 problems. Full suite 544 passed, 7 skipped: 614
  before, less the shop's 74 tests (its own files and one email test), plus the new tests; the
  extra skip is the new migration test's Postgres run.

**Files changed**
- 35 files deleted; `migrations/versions/5c1d0f2a9b31_drop_snack_box_tables.py` (new);
  `app/main.py`, `models.py`, `config.py`, `entitlements.py`, `security.py`,
  `orchestration/scheduler.py`, `web/webhooks.py`, `web/templating.py`, `templates/base.html`,
  `providers/square/oauth.py`, `client.py`, `webhooks.py`; tests `conftest.py`, `test_email.py`,
  `test_migrations.py`, `test_snack_box_removed.py` (new); `pyproject.toml`, `.env.example`,
  `README.md`, `CLAUDE.md`, ADR-0004, ADR-0016, task index (T0.05 → In review), OD-02, this log.

**Open issues**
- Existing Square connections were granted the three removed scopes; they keep them until the
  merchant reconnects. No merchant is connected today.

**Next task**
- Stage 1 starts with T1.01 (schema hygiene), now unblocked.

---

## 2026-11-06 — T0.09 Staging on Render, part 1: Blueprint and C-48

**Implemented**
- `render.yaml` Blueprint: web service (`/readyz` health check), scheduler worker
  (`python -m app.cli scheduler`), Postgres 16 reachable only on Render's private network, region
  Virginia, deploy only when `main`'s required checks pass. Secrets are not in the file:
  `SECRET_KEY` is generated by Render; `ENCRYPTION_KEY`, `SENTRY_DSN` and `APP_BASE_URL` are asked
  for when the Blueprint is created. Plans are Render's defaults, shown with their cost before
  creation; the database must be a paid plan for point-in-time recovery (3 days on Render's Hobby
  workspace, 7 on Pro; none on the free database).
- Web runs one instance, not T0.09's two, until photos move into Postgres: on an instance's own
  disk a photo is invisible to other instances and lost at each deploy.
- An encryption key was generated into `.claude/staging-secrets.txt` (git-ignored, never shown in
  chat) for the owner to paste into Render and then delete.
- **C-48** (owner, 2026-11-06, option A): an invoice photo is kept until its delivery is received
  plus 7 days, then deleted; stored in Postgres; no AWS account. Recorded in PRODUCT_DECISIONS,
  RCV-FR-02, ADR-0024 (supersedes ADR-0012), the ID-12 row, T0.09's technical line and OD-03.
- Sentry advice to the owner: error monitoring only. The app sends errors with personal data
  scrubbed; tracing stays off (`SENTRY_TRACES_SAMPLE_RATE` 0); logs stay in Render, not Sentry.

**Verified**
- `render.yaml` parses; the field names and values follow Render's Blueprint reference as read on
  2026-11-06 (its code examples did not load, so the `envVars` layout follows Render's usual
  form); Render validates the file when the Blueprint is created. Migrations at startup take a
  Postgres advisory lock, so web and scheduler starting together is safe. Docs checker 0 problems.
- **Not verified:** a deploy. That needs the owner to create the Blueprint.

**Files changed**
- `render.yaml` (new), `docs/adr/0024-invoice-photos-in-postgres.md` (new), `docs/adr/0012…`,
  `docs/adr/README.md`, `PRODUCT_DECISIONS.md`, `PRODUCT_SPECIFICATION.md`,
  `IMPLEMENTATION_DECISIONS.md`, `DEVELOPMENT_TASK_BREAKDOWN.md` (T0.09 → In progress),
  `RISK_AND_DEPENDENCY_REGISTER.md`, this log.

**Next**
- Owner: create the Blueprint once this is on `main`. Then part 2: database photo storage and the
  7-day deletion (C-48), two web instances, staging kept out of search engines, and T0.09's
  acceptance (`/readyz`, one active scheduler, a test error in Sentry, the restore procedure).
- T0.05 (the owner created the private `Snack-box` repository on 2026-11-06).

---

## 2026-11-06 — T0.11 Governance scaffolding (ADRs, status tracking)

**Implemented**
- `docs/adr/`: `README.md` (when to write an ADR, numbering, statuses Proposed / Accepted /
  Superseded, the index, and a pointer to the roadmap's governance for task status and the
  execution log), `0000-template.md`, and ADR-0001..0023, one per approved implementation
  decision ID-01..ID-23. Each states status (Accepted 2026-11-05, C-43), the ID with a link to its
  row, the tasks it shapes, context, decision, alternatives, and consequences, including where
  Stage 0 already stands (for example ADR-0005 records Dependabot's lockfile-only setting, ADR-0007
  that `hx-on` cannot run under the CSP from T0.06, ADR-0016 that the snack-box repository does not
  exist yet).
- `scripts/check_docs.py` checks links under `docs/adr/` and fails when an approved ID has no ADR
  or more than one, when two ADRs share a number, or when an ADR is missing from the index.
- `CLAUDE.md` points to the ADR index (reading list item 4; new ADRs from the template, indexed);
  the roadmap README and IMPLEMENTATION_DECISIONS link to it.
- Task status workflow: already defined in the roadmap README §4.2–4.3 and in use since T0.01
  (index status, one log entry per task, owner merges each task's pull request); the ADR README
  points to it rather than repeating it.
- `RISK_AND_DEPENDENCY_REGISTER.md` OD-02: the owner's local `Snack-box` folder is a separate CSV
  command-line tool, not a git repository; the private repository for T0.05 is still to be created.

**Verified (locally)**
- Docs checker 0 problems. Negative runs: with ADR-0017 removed it reports "ID-17 is recorded in
  0 ADRs" (and the index's broken link); with a stray `0024` copy of ADR-0009 carrying a bad link
  it reports the broken link, "ID-09 is recorded in 2 ADRs" and "0024-extra.md is not in the
  index".
- ruff, ruff format, mypy clean; `tests/test_docs_contract.py` passes. Only documents and the
  checker changed, so the full suite was left to CI.

**Files changed**
- `docs/adr/` (25 new files), `scripts/check_docs.py`, `CLAUDE.md`, `docs/roadmap/README.md`,
  `docs/roadmap/IMPLEMENTATION_DECISIONS.md`, `docs/roadmap/RISK_AND_DEPENDENCY_REGISTER.md`, task
  index (T0.10 → Completed, T0.11 → In review), this log.

**Next task**
- Stage 0's remaining tasks wait for the owner: T0.05 (snack-box repository, OD-02) and T0.09
  (Render, AWS and Sentry accounts, OD-03).

---

## 2026-11-06 — T0.10 completed

**Verified**
- At the owner's request PR #15 was merged with a merge commit (`497db30`). CI on its head
  `fe5023c`, all five required jobs green: SQLite 614 passed, 6 skipped; PostgreSQL 16 620 passed,
  0 skipped; lint and types; dependency audit; Docker image. Same five green on `main` after the
  merge. Acceptance met: every log line is JSON with `request_id`; a request with a password field
  leaves no trace of it.

**Files changed**
- Task index (T0.10 → Completed), this log.

---

## 2026-11-05 — T0.10 Structured logs and request ids (OBS-01)

**Implemented** (`app/observability.py`)
- `JsonFormatter`: one JSON object per line with `ts`, `level`, `logger`, `message`,
  `request_id`, and `job`, `tenant_id`, `user_id` when known; the exception text for errors.
  Anything shaped like an email address is masked (`[email]`) in messages and exceptions, as a
  last resort behind the rule below.
- `RequestContext`, the outermost middleware: a request id per request (a caller's
  `X-Request-ID` is kept if it is 8–64 plain characters, otherwise replaced), returned as
  `X-Request-ID`, and one access line per request with method, path without the query string,
  status and duration. The context is one dict shared with FastAPI's threadpool copies, so
  `current_user` attaches `tenant_id` and `user_id` and every later line of the request,
  including the access line, carries them.
- Scheduled jobs: each run gets `request_id` `job-…` and `job` (`scheduler._job`); the per-tenant
  loops (sync, weekly reports, health snapshots) wrap each tenant in `log_context(tenant_id=…)`.
  Lines outside any request or job carry the process's own id (`process-…`).
- `configure_logging()` in the web process and the CLI (which also runs the scheduler). uvicorn's
  own lines go through the JSON handler; its access log is off (also `--no-access-log` in the
  Dockerfile) because it prints query strings, and customer sign-in links carry their token in
  one. `httpx`/`httpcore` drop to WARNING: they log every outgoing URL at INFO.
- Five log calls printed email addresses (email suppression, SMTP skipped, send failure, alert
  preferences, email settings); they now name the user id or nothing. The snack-box modules rely
  on the masking until T0.05 removes them.
- Sentry scrubbing (`app/monitoring.py`) unchanged. `CLAUDE.md`: the logging rules.

**Verified (locally)**
- `tests/test_observability.py` (9): sign-up, a wrong and a right sign-in leave neither the
  password nor the email anywhere in the captured JSON, and every line has a `request_id`; the
  response's `X-Request-ID` matches its access line; a signed-in request's line names its tenant
  and user; a caller's id is kept and a hostile one replaced; a token in a query string never
  reaches the log; an email in a message is masked; a job run has its own id and names the
  tenant; uvicorn's access log is off and `httpx` is at WARNING; a start-up line has the process
  id. The first run of these tests caught two real leaks (an `httpx` line with the full URL and
  lines without any id), fixed above.
- Full suite 614 passed, 6 skipped (605 + 9); ruff, ruff format, mypy (79 files) clean.

**Files changed**
- `app/observability.py` (new), `app/main.py`, `app/cli.py`, `app/security.py`,
  `app/orchestration/scheduler.py`, `app/notify/email.py`, `app/orchestration/alerts.py`,
  `app/web/settings.py`, `Dockerfile`; `tests/test_observability.py` (new); `CLAUDE.md`; task
  index (T0.08 → Completed, T0.10 → In review); this log.

**Open issues**
- Not checked on a deployed host (T0.09): what the platform's log viewer does with JSON lines.

**Next task**
- T0.11 governance scaffolding. T0.05 and T0.09 wait for the owner (OD-02, OD-03).

---

## 2026-11-05 — T0.08 completed

**Verified**
- The owner accepted T0.08 as write-back only, leaving the Square count overwrite to T1.18
  ("Accept, merge it"), and asked for the merge. PR #14 merged with a merge commit (`6918ee5`).
  CI on its head `4f0c777`, all five required jobs green: SQLite 605 passed, 6 skipped;
  PostgreSQL 16 611 passed, 0 skipped; lint and types; dependency audit; Docker image. Same five
  green on `main` after the merge.

**Files changed**
- Task index (T0.08 → Completed), this log.

---

## 2026-11-05 — T0.08 Disable Square write-back; no swallowed failures (C-34, C4)

**Implemented**
- `SQUARE_WRITE_BACK` setting, default off (`app/config.py`, `.env.example`).
- The four flows that wrote to Square no longer call it: invoice apply
  (`push_adjustments_to_square`), receiving by barcode scan (`adjust_stock_in_square`), the scan
  count and the dashboard count (`push_counts_to_square`). Each changes InventoryOS only. With
  the calls went the three `except Exception` blocks that logged a failed push and carried on
  (C4).
- `push_counts_to_square` and `push_adjustments_to_square` are kept for R1.1's outbox and raise
  `WriteBackDisabled` while the setting is off, so a stray call fails loudly instead of skipping
  a write its caller believes happened.
- Copy no longer promises Square updates: the receiving page's "count(s) pushed back to Square"
  notice and its "pushed back so your storefront matches" line are gone; after a scan of an item
  Square tracks, the page says the number is saved here only and Square's next sync replaces it.
  `pushed_to_pos` is gone from the scan JSON and the receiving redirect (the database column
  stays; it is now always false).
- Probe R3 retired (comment in `docs/audit/probes/test_audit_probes.py`). `NEEDS-YOU.md` item 1
  says write-back is off until R1.1.
- Remaining Square calls are reads. The syncs (catalog, counts, sales) already record a failure
  on `sync_runs` with the exception and log it. The one read outside a sync, the scan lookup's
  refresh of a single item, only logged a failure and showed the local number as if fresh: it now
  records a failed `sync_runs` row (kind `item`, `record_square_failure`), which the dashboard's
  sync status shows, and the scan page says Square could not be reached and the number is
  InventoryOS's last count.
- Also in this PR: C-45, C-46 in the extraction prompt (entry below).

**Verified (locally)**
- `tests/test_square_writeback.py` rewritten: invoice apply, scan receive, scan count and
  dashboard count make zero Square calls and change InventoryOS stock (24 → 48, 30, 37, 40); the
  setting is off by default; both push functions raise while it is off. With the old flows
  restored all six fail. The R1.1 semantics (adjustment not count, idempotent receipt, derived
  items never pushed) are kept as tests with write-back switched on. A failed Square read during
  a scan lookup leaves a failed `item` sync run and `square_unreachable` in the response.
- Full suite 605 passed, 6 skipped (598 + 7); ruff, ruff format, mypy (78 files) clean.

**Acceptance point for the owner**
- The acceptance reads "probe R3 scenario can no longer lose a delivery". R3's second half is the
  hourly sync: `apply_provider_counts` sets a Square-tracked item to Square's count. With
  write-back off, a delivery or count recorded in InventoryOS for such an item is now replaced at
  the next sync every time, not only after a failed push. Stopping that is the inbound half of
  C-34, which the roadmap gives to T1.18 ("`apply_provider_counts` stops touching stock").
  Nothing is silent any more (no push is attempted or reported, and the scan page says Square's
  sync will replace the number), but the delivery is not kept for those items until T1.18. No
  tenant uses Square tracking today (the owner's store runs Toast; C-40 no pilots yet).
  Recommendation: accept T0.08 as write-back only and leave the overwrite to T1.18.

**Files changed**
- `app/config.py`, `.env.example`, `app/orchestration/sync.py`, `receiving.py`, `scanning.py`,
  `app/web/receiving.py`, `scanning.py`, `dashboard.py`, templates `receiving_review.html`,
  `scan.html`; `tests/test_square_writeback.py`; `docs/audit/probes/test_audit_probes.py`;
  `NEEDS-YOU.md`; task index (T0.08 → In review); this log.

**Open issues**
- The snack-box module (`app/orchestration/boxes.py`) still adjusts Square stock when a box is
  packed, through its own client call. It leaves this repository in T0.05; left unchanged here.

**Next task**
- T0.10 structured logs and request ids; T0.11 governance scaffolding. T0.05 waits for the
  snack-box repository (OD-02).

---

## 2026-11-05 — Owner decisions on the invoice gaps (C-45, C-46, C-47)

- The owner's answers on the gaps recorded in the entry below: lines circled or marked "Return"
  by hand are left out of a scan (C-45); shipped beats ordered, including shipped weight (C-46);
  supplier item codes are not captured from invoices (C-47). The owner offered an invoice longer
  than one page (OD-09).
- `app/extract/invoice.py`: the system prompt carries C-45 and C-46;
  `tests/test_invoice_ai.py` checks both rules reach the model. Whether the model follows them is
  for the real-invoice trial (T4.15).
- The pack-notation fix below was merged by the owner as PR #13 (`2cf167b`); CI on its head
  `7b6fb4b` was green on all five jobs (SQLite 598 passed, 6 skipped; PostgreSQL 16 604 passed,
  0 skipped), and the same five were green on `main` after the merge.

---

## 2026-11-05 — Receiving: supplier pack notations from the owner's invoices (unplanned fix)

Not a roadmap task. The owner shared the front pages of four suppliers' invoices (Central
Boeki, USA Seafood, JFC, Hadson (Toko)). Running their printed pack wording through the
receiving conversion found live quantity bugs; the owner approved fixing them before T0.08.
The photos are not in this repository (it is public; they carry the store's address, phone and
supplier accounts).

**Found (each reproduced against `main` at `9fda108`)**
- `3.9OZ x 14 x 2 #` (Hadson; `#` means pieces) read as 14 packs of 2 lb (28 lb a bundle).
  For a counted item that sent the line to review as a weight; for an item tracked by weight it
  would have booked pounds of chocolate.
- Size-first notations (`2.4 oz x 10 #`), packs within cases (`10/5PK/2.70 FZ`, `3/6/6.76 FZ`)
  and `FZ` for fluid ounces were not read at all.
- Unit abbreviations `cs`, `BX`, `BUNDL`, `PK` (and plurals such as `boxes`) were not taken as
  packs.
- A quantity in pieces was multiplied by the whole case: JFC prints 30 EACH of
  `3/30/1.93 OZ` at $1.05 = $31.50, which became 30 × 90 pieces.

**Implemented** (`app/transform/receiving.py`)
- `parse_pack` reads a chain of numbers joined by `x`, `*` or `/` with exactly one weight or
  volume measure, in either order; the other numbers multiply into pieces per pack (`PK`, `PC`,
  `EA`, `#` allowed as piece markers). `#` is pounds only when it is the notation's only measure
  (`10/1.1#`, JFC). A chain with no measure, such as an expiry date `3/31/2027`, is skipped.
- `pack_word()` with `PACK_ABBREVIATIONS`; `fz` → fluid ounces.
- Conversion: a quantity in pieces counts pieces (one piece = the stated size); a counted item
  received by the pack gets its pieces (`0.5 BUNDL` of `3.9OZ x 14 x 2 #` → 14). Before, a
  counted item with a weight notation always went to review.
- `normalize_name` strips the same notations from names (alias keys are re-normalized on both
  sides when compared, so learned aliases keep matching).

**Verified**
- 27 new cases in `tests/test_receiving.py`, every notation copied from the four invoices; on
  `main` the file does not even collect (the new helpers do not exist) and the KitKat notation
  parses as (14, 2, lb). The existing receiving tests still pass (`6 x 1L`, `12x500g`, unit
  mismatch flagged).
- Full suite 598 passed, 6 skipped (571 + 27 new); ruff, ruff format, mypy (78 files) clean.

**Gaps recorded, not fixed (extractor and product; for T2.11 and the T4.15 trial)**
- **Barcodes:** printed per line on three of the four. They already help: matching looks for a
  stock item's UPC in the line's `raw_text`, which the model is told to copy as printed. There
  is no separate barcode field, so a barcode in its own column depends on the model including
  it in `raw_text`.
- **Returned and hand-corrected lines:** JFC's tempura line is circled "Return"; Hadson's
  KitKat price is hand-corrected 112 → 126. The prompt says to transcribe only print, so a
  returned line would be received. Needs a product decision on handwritten marks.
- **Ordered vs shipped:** USA Seafood's salmon is 1 case ordered, 46.96 lb shipped at a price per
  lb. The prompt asks for the quantity delivered; not checked against the real model.
- **Multi-page invoices:** JFC (1 of 3) and Hadson (1 of 4); a document holds one photo.
- **Supplier item codes** (JFC `05218`, Hadson `C019`) are not captured; they fit
  `SupplierItem` (T2.10).
- **Central Boeki** prints pieces per box (PC 40) beside a quantity already in pieces (12 EA);
  if the model put 40 into `pack_size` the line would be multiplied. Not checked against the
  real model.

**Files changed**
- `app/transform/receiving.py`, `tests/test_receiving.py`; task index (T0.07 → Completed);
  `RISK_AND_DEPENDENCY_REGISTER.md` (OD-09 partly met); this log.

**Next task**
- T0.08 disable Square write-back.

---

## 2026-11-05 — T0.07 completed

**Verified**
- PR #12 merged by the owner (`9fda108`, merge commit). CI on the PR head `5724f17`, all five
  required jobs green: SQLite 571 passed, 6 skipped; PostgreSQL 16 577 passed, 0 skipped; lint and
  types; dependency audit; Docker image. Same five green on `main` after the merge. Acceptance
  met: `/healthz` answers in under 200 ms while an extraction is held open.
- Still not done: a real invoice through streaming extraction.

**Files changed**
- Task index (T0.07 → Completed), this log.

---

## 2026-11-05 — T0.07 Async correctness (C8)

**Implemented**
- Every route is now plain `def`, so FastAPI runs it in its threadpool and a slow call no longer
  stops the event loop. The audit named four (`upload_invoice`, `apply_receipt`, `scan_expiry`,
  `square_webhook`); the same fault was in six more and they are fixed too: the Stripe webhook,
  the email-settings form, and the snack-box `pack`, `save_snack`, `save_settings`,
  `save_review`, `save_preferences` (all ran synchronous database calls on the event loop).
- `app/web/inputs.py`: `posted_form` and `raw_body`, async dependencies that read the body on the
  event loop before the route starts. Uploads read `photo.file` synchronously in the thread.
- Anthropic clients built with a 60 s timeout (`app/extract/__init__.py`; SDK default 600 s).
  Invoice extraction now streams (`messages.stream` → `get_final_message()`), so the 60 s limits
  a silence, not the whole reading: a non-streamed 16,000-token answer from a model that thinks by
  default can take longer than a minute, and a whole-request limit would have failed long
  invoices. The expiry reader (512 tokens) stays a single request.
- `CLAUDE.md`: routes are plain `def`; bodies come from `app/web/inputs.py`.

**Verified (locally)**
- `tests/test_async_correctness.py`: (1) while an extraction is held open in a worker thread,
  `/healthz` on the same event loop (httpx `ASGITransport`) answers before the extraction
  finishes and in under 200 ms; the acceptance's "sleeping 5 s" is replaced by an extractor held
  until the test releases it, which proves the same without a fixed wait. (2) No route endpoint
  is a coroutine function; the test walks the included routers (FastAPI 0.162 keeps them nested)
  and requires more than 50 routes, so it cannot pass by seeing none. With the old
  `app/web/receiving.py` both tests fail ("/healthz waited for the extraction to finish").
  The first version of these tests passed against the old code too; both flaws found that way
  are fixed above.
- `tests/test_invoice_ai.py`: the fake client supports streaming and records how it was built;
  new test asserts the timeout is at most 60 s.
- Full suite 571 passed, 6 skipped (568 + 3 new); ruff, ruff format, mypy (78 files) clean.

**Files changed**
- `app/web/inputs.py` (new), `app/web/receiving.py`, `scanning.py`, `webhooks.py`, `billing.py`,
  `settings.py`, `boxes.py`, `shop.py`, `app/extract/__init__.py`, `invoice.py`, `expiry.py`;
  `tests/test_async_correctness.py` (new), `tests/test_invoice_ai.py`; `CLAUDE.md`; task index
  (T0.06 → Completed, T0.07 → In review); this log.

**Open issues**
- Extraction still runs inside the upload request (a worker thread for its duration; the default
  threadpool has 40). Moving it to a job is T1.20.
- Streaming extraction has not been run against the real API in this task (tests use a fake;
  a real call would spend the owner's Anthropic credit).

**Decisions made**
- None new (T0.07 spec; streaming follows from its 60 s limit, reasons above).

**Next task**
- T0.08 disable Square write-back; T0.10 structured logs; T0.11 governance scaffolding.

---

## 2026-11-05 — T0.06 completed

**Verified**
- PR #11 merged by the owner (`9ae3707`, merge commit). CI on the PR head `3ad124a`, all five
  required jobs green: SQLite 568 passed, 6 skipped; PostgreSQL 16 574 passed, 0 skipped; lint and
  types; dependency audit; Docker image. Same five green on `main` after the merge. Acceptance
  met: an HTML file sent as a `.jpg` is refused, and a real image is served with its own type and
  `nosniff`; every response carries the headers (tested on representative routes); templates
  render. Probe R7 retired.
- Still not done: a real-browser click-through of the pages the CSP touches (recorded in the
  T0.06 entry).

**Files changed**
- Task index (T0.06 → Completed), this log.

---

## 2026-11-05 — T0.06 Security quick fixes (S3, S10, S11, S12)

**Implemented**
- **S3 stored XSS / S12 content sniffing.** `detect_media_type()` (`app/extract/images.py`) reads
  the type from the bytes: `%PDF-` in the first kilobyte, otherwise Pillow's header read (JPEG,
  phone multi-picture JPEG "MPO", PNG, WebP, GIF; decompression bombs rejected). `save_upload`
  refuses bytes that are none of these, stores them under the suffix for what they are
  (`STORED_SUFFIX`) with that type, and only logs the browser's Content-Type when it disagrees.
  The image route serves the allow-listed type for the stored suffix (never the stored
  `content_type`, which pre-T0.06 rows took from the uploader), `X-Content-Type-Options:
  nosniff`, and `Content-Disposition: inline` (`attachment` + `application/octet-stream` for a
  suffix outside the list).
- **SEC-13 size:** `MAX_UPLOAD_MB` default 20 → 15 (`app/config.py`, `.env.example`); it also
  bounds expiry photos, which share the setting.
- **S10 headers:** `app/web/headers.py`, an ASGI middleware outside everything (static files
  included): CSP with a per-request script nonce (`default-src 'self'`, `object-src 'none'`,
  `base-uri 'self'`, `frame-ancestors 'none'`, Google Fonts allowed, inline styles allowed),
  `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: strict-origin-when-cross-origin`, and HSTS (one year, no subdomains) when the
  request is https. A header a route sets itself is kept.
- Templates: the three inline scripts carry the nonce; the three inline handlers moved into
  script (`data-confirm` + one listener in `base.html`; item form `change` listener; the
  snack-box referral form's action).
- **S11:** Jinja sees `PublicSettings` (base URL, support email, customer-link lifetime) instead
  of the full `Settings` object.
- Probe R7 retired (comment left in `docs/audit/probes/test_audit_probes.py`).
- Upload tests use real sample files (`tests/sample_files.py`); `CLAUDE.md` gains the CSP and
  upload rules.

**Verified (locally)**
- `tests/test_receiving_web.py` (8): HTML named `.jpg` and sent as `text/html` refused (replaces
  R7); a real JPEG sent as `text/html` stored and served as `image/jpeg` with `nosniff` and
  `inline`; PNG named `.jpg` stored and served as PNG; PDF by header; over 15 MB refused; a
  pre-fix row with `text/html` served as `image/jpeg`; an unknown suffix downloads. With the two
  receiving modules stashed, 6 of the 8 fail (the other two cover the size setting and T0.04's
  form fix).
- `tests/test_security_headers.py` (14): headers on `/`, `/login`, `/pricing`, a static file, a
  404 and four signed-in pages; HSTS only over https; every inline script carries that response's
  nonce; a fresh nonce per response; no template has an inline handler, `javascript:` URL or
  un-nonced inline script; templates see no secret.
- Full suite: 568 passed, 6 skipped (547 before + 21 new). ruff, ruff format, mypy (77 files)
  clean; docs checker 0 problems.
- **Not verified:** a real browser. The preview tool in this session reads another project's
  launch configuration, so the CSP was checked by tests and by reading every template and the
  vendored barcode library (no `eval`, no WebAssembly), not by loading pages.

**Files changed**
- `app/extract/images.py`, `app/extract/invoice.py`, `app/orchestration/receiving.py`,
  `app/web/receiving.py`, `app/web/headers.py` (new), `app/main.py`, `app/web/templating.py`,
  `app/config.py`, `.env.example`, 6 templates, `docs/audit/probes/test_audit_probes.py`;
  tests: `sample_files.py`, `test_security_headers.py` (new), `test_receiving_web.py`,
  `test_storage.py`, `test_invoice_ai.py`, `test_receiving_flow.py`, `test_square_writeback.py`,
  `test_deployment.py`; `CLAUDE.md`; task index (T0.04 → Completed, T0.06 → In review); this log.

**Open issues**
- SEC-13 lists JPEG, PNG, HEIC and PDF. WebP and GIF are still accepted (existing behaviour,
  not removed silently); HEIC needs a new dependency (`pillow-heif`), the owner's call.
- No `form-action` in the CSP: checkout and Square connect post to this app, which redirects to
  Stripe and Square, and browsers apply `form-action` to that redirect. Adding it needs those
  hosts listed and a browser check.
- Responses from an unhandled exception (500) are produced outside the middleware and carry no
  headers.
- A real-browser pass over the item form, expiring "Remove", the scan page and checkout.

**Decisions made**
- None new (SEC-08, SEC-09, SEC-13 and the T0.06 spec). Referrer policy
  `strict-origin-when-cross-origin` keeps the customer sign-in token in a query string from
  reaching other sites.

**Next task**
- T0.07 async correctness, T0.08 disable Square write-back, T0.10 structured logs, T0.11
  governance scaffolding (all Ready).

---

## 2026-11-05 — T0.04 completed

**Verified**
- PR #10 merged by the owner (`db03e94`, merge commit, so `.git-blame-ignore-revs` holds). All
  five jobs green on `main`. The owner approved making "Lint and types" required; the "Protect
  main" ruleset now requires all five checks (saved, confirmed after a reload). Acceptance met:
  CI runs ruff and mypy and passes on `main`; the commands are in `CLAUDE.md`.
- The CI-evidence commit below (`5042a2b`) was pushed after the merge started; it is carried
  into this branch.

**Files changed**
- Task index (T0.04 → Completed), this log.

---

## 2026-11-05 — T0.04 Coding standards: ruff + mypy

**Implemented** (ID-04; one commit per kind of change)
- `af1ec6b` config: ruff 0.17.4 and mypy 2.4.1 in the dev group (`uv.lock` gains only them and
  their 4 helper packages). ruff: line length 100; rules pycodestyle, pyflakes, isort, bugbear,
  pyupgrade and bandit (`S`). Ignored, each with its reason in `pyproject.toml`: E501 (the
  formatter owns code width; 85 long strings/comments remain) and UP042 (StrEnum changes `str()`
  output). Tests may assert, import fixtures across modules and use throwaway passwords;
  FastAPI's `Depends`/`Form`/... are allowed as defaults; `docs/` (frozen audit probes) excluded.
  mypy: gradual by default; strict flags for `app.transform.*` and for `app.access.*` and
  `app.ledger.*` before they exist; the five snack-box modules leaving in T0.05 skipped;
  `apscheduler`, `boto3`, `botocore` have no type information and are not checked.
- `7f3cb61` `ruff format .` only (118 files); `f47bbb8` ruff's safe autofixes only (sorted and
  unused imports, `datetime.UTC`). Both listed in the new `.git-blame-ignore-revs`.
- `4c5d47a` remaining lint by hand: sha1 box-rules fingerprint marked `usedforsecurity=False`
  (same digest), `l` → `bl`, `itertools.pairwise`, an f-string; four bandit false positives get
  `noqa` with the reason on the line above (dev secret placeholder that production refuses, a
  migration's constant SQL, the docs test's fixed subprocess, the migration test's seed SQL).
- `9c432bb` the 61 mypy errors left after scoping. Typing only, apart from two paths that
  crashed:
  - **Bug found by mypy:** receiving apply called `.strip()`/`.isdigit()` on form values; a file
    part posted under a text field's name raised AttributeError (500). New `_field()` treats it
    as empty; `tests/test_receiving_web.py` covers it and fails without the fix.
  - The alert digest now raises `LookupError` naming the tenant when alerts exist without a
    tenant row (was an AttributeError inside `allows`).
  - The two Anthropic calls use the SDK's request types; the media type is known only at runtime,
    so the content block is `cast` with that reason in a comment. Sentry's `Event`/`Hint` types
    for the scrubber.
- CI job **Lint and types**: `ruff check`, `ruff format --check`, `mypy`, on the locked tools.
- `CLAUDE.md` (commands, CI, "required CI checks"), `README.md` (lint/type commands; the stale
  "60 tests" note dropped).

**Verified (locally)**
- `ruff check .` all passed; `ruff format --check .` 131 files formatted; `mypy` no issues in 76
  files; strict flags pass on all 15 `app/transform` modules.
- Full suite after all changes: 546 passed, 6 skipped (unchanged); the new test passes, and fails
  with `AttributeError: 'UploadFile' object has no attribute 'strip'` when the fix is stashed.
- Workflow YAML parses (five jobs); docs checker 0 problems.
- **CI on PR #10 (commit `6fe3edb`), all five jobs green:** Lint and types ("131 files already
  formatted", mypy "no issues found in 76 source files"); SQLite 547 passed, 6 skipped, docs 0
  problems; PostgreSQL 16 553 passed, 0 skipped; dependency audit; Docker image.

**Files changed**
- `pyproject.toml`, `uv.lock`, `.git-blame-ignore-revs` (new), `.github/workflows/ci.yml`,
  `CLAUDE.md`, `README.md`, `tests/test_receiving_web.py` (new); 119 Python files changed in all
  (118 by the formatter, typing fixes in 19); `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md`
  (T0.04 → In review), this log.

**Open issues**
- "Lint and types" is not a required check until the owner adds it to "Protect main".
- `.git-blame-ignore-revs` lists the two mechanical commits by SHA: merge this PR with a merge
  commit (as before), not squash or rebase, or the SHAs change.
- The expiry reader forces `tool_choice` to its tool. That works on the configured
  `claude-opus-5`; Claude Opus 5.5, Sonnet 5.5 and Fable 5.1 reject forced tool choice, so a
  future model change there must move it to `auto` or structured output.
- 85 lines over 100 columns remain (strings and comments); not enforced.

**Decisions made**
- None new (ID-04). Scoping choices recorded above with their reasons.

**Next task**
- Stage 0 tasks now Ready: T0.06 security quick fixes, T0.07 async correctness, T0.08 disable
  Square write-back, T0.10 structured logs, T0.11 governance scaffolding. T0.05 still waits for
  the owner's snack-box repository.

---

## 2026-11-05 — T0.03 completed; Dependabot set to lockfile-only

**Implemented**
- `.github/dependabot.yml` (uv): `versioning-strategy: lockfile-only`, and major updates of
  `python-dateutil` ignored, each with a comment giving the reason.

**Verified**
- PR #4 merged by the owner (`d2957b8`); PR #3's commit came with it and GitHub marked PR #3
  merged. All four required checks green on `main` at `d2957b8`. Acceptance of T0.03 met: the
  image installs exactly the locked versions (Docker image job), pip-audit runs in CI with no
  finding.
- Dependabot's first run on `main` (config valid; 4 of 6 update jobs succeeded) opened PRs #5–#8.
  Each only raised a minimum in `pyproject.toml`, the default "increase" strategy for
  applications: #5 setuptools (build-system table, unused with `package = false`), #6 uvicorn (lock
  unchanged), #7 psycopg and #8 sentry-sdk, which would have **downgraded** the lock (3.3.8 →
  3.3.6, 2.74.0 → 2.73.0).
- The 2 failed jobs: both "dependency_file_not_resolvable" for `python-dateutil` 3.x, because
  botocore requires `python-dateutil>=2.1,<3.0.0`.
- GitHub's Dependabot options reference lists `uv` among the ecosystems that support
  `versioning-strategy`, and `lockfile-only` means pull requests only for lockfile updates.
- Dependabot YAML parses; docs checker 0 problems.
- **Not verified yet:** Dependabot's next run under the new configuration (it runs after this
  merges).

**Files changed**
- `.github/dependabot.yml`, `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md` (T0.03 → Completed), this
  log.

**Open issues**
- The owner closes PRs #5–#8 after this merges.
- Merged branches `docs/t0.02-protection`, `docs/record-t0.02` and `t0.03-lock-deps` still on
  GitHub.

**Decisions made**
- None new: lockfile-only keeps ID-05's intent (the lock is the source of exact versions; ranges
  in `pyproject.toml` change only by hand).

**Next task**
- T0.04 coding standards: ruff + mypy.

---

## 2026-11-05 — T0.03 Lock dependencies, audit, Dependabot

**Implemented**
- `uv.lock` (uv 0.13.7, ID-05): 68 packages resolved from `pyproject.toml`; `.python-version` = 3.12.
- `pyproject.toml`: dev tools moved from `[project.optional-dependencies]` to `[dependency-groups]`
  so they never reach the image; `[tool.uv] package = false` — the repository is an application
  and setuptools' flat-layout discovery refuses `app/` + `migrations/` (CI run #1's failure).
- `Dockerfile`: copies uv from the pinned `ghcr.io/astral-sh/uv:0.13.7` image, exports the runtime
  lock (no dev group) and installs it with `pip install --require-hashes`; uv is removed after.
- `.github/workflows/ci.yml`: both test jobs install with `uv sync --frozen` (fails if the lock is
  stale against `pyproject.toml`). New job **Dependency audit**: `uv export` of every locked
  package, `pip-audit==2.10.1 --disable-pip` (no install). New job **Docker image**: builds the
  image, lists its installed distributions, `scripts/check_lock_matches.py` fails on any version
  that differs from the lock or any package not in it.
- `.github/dependabot.yml`: weekly for uv (minor + patch grouped), GitHub Actions and Docker.
- `README.md` quickstart and `CLAUDE.md` (dependencies, tests, CI) switched to uv.

**Verified (locally)**
- `uv lock --check` consistent; runtime export: 60 hashed pins, no pytest.
- pip-audit on the full export: "No known vulnerabilities found".
- `check_lock_matches.py`: passes on an environment installed from the export; fails (exit 1) on
  a planted version mismatch.
- Full suite on the locked versions (fresh venv from the export): 546 passed, 6 skipped (the
  Postgres-only tests; the CI Postgres job runs them).
- Workflow and Dependabot YAML parse; docs checker 0 problems.
- **CI on PR #4 (commit `7202e41`), all four jobs green:** SQLite 546 passed, 6 skipped, docs
  0 problems; PostgreSQL 16 552 passed, 0 skipped; audit "No known vulnerabilities found"; Docker
  image built, "checked 58 installed packages against 68 locked" with no mismatch (58 = the 60
  runtime pins minus `tzdata`, Windows only, and `httpx2-jsfetch`, browser only).

**Files changed**
- `uv.lock`, `.python-version`, `scripts/check_lock_matches.py`, `.github/dependabot.yml` (new);
  `pyproject.toml`, `Dockerfile`, `.github/workflows/ci.yml`, `README.md`, `CLAUDE.md`,
  `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md` (T0.03 → In review), this log.

**Open issues**
- Resolved: the owner approved making "Dependency audit" and "Docker image" required; the
  "Protect main" ruleset now requires all four checks (saved and confirmed after a reload). PR #3
  (built before these jobs existed) can no longer merge on its own; PR #4 contains its commit and
  replaces it.
- The audit fails on any known vulnerability, not only critical ones (pip-audit has no severity
  filter); an accepted finding needs `--ignore-vuln` plus an ADR with a fix date.
- Existing local `.venv` folders were made with pip; `uv sync` replaces them.

**Decisions made**
- None new (ID-05 chose uv; the "uv" Dependabot ecosystem replaces "pip" because the lock is uv's).

**Next task**
- T0.04 coding standards: ruff + mypy (after this PR merges).

---

## 2026-11-05 — T0.02 completed: protection of `main` proven

**Implemented**
- Nothing new in code; this entry records the acceptance evidence for T0.02.

**Verified**
- **Direct push rejected:** pushing a commit straight to `main` returned "GH013: Repository rule
  violations found for refs/heads/main … 2 of 2 required status checks are expected"; `main` was
  unchanged (`c3dcaa9`).
- **Failing pull request blocked:** throwaway PR #2 (branch `ci/blocked-merge-check`, one test
  that asserts False) — both required checks "Failing after 2m · Required", and the "Merge pull
  request" button disabled. The owner closed PR #2 and deleted the branch.
- **Normal flow works:** PR #1 (documentation) passed both checks and was merged by the owner
  (`84a98a1`).
- Acceptance of T0.02 met: both jobs green on `main` (run #3), Postgres job with 0 skipped tests,
  required checks enforced, a failing test blocks merging.

**Files changed**
- `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md` (T0.02 → Completed), this log.

**Open issues**
- Merged branch `docs/t0.02-protection` still exists on GitHub (harmless; GitHub's
  "Automatically delete head branches" setting would remove such branches after merge).

**Decisions made**
- None.

**Next task**
- T0.03 lockfile, dependency audit, Dependabot (now Ready: T0.02 completed).

---

## 2026-11-05 — T0.02 CI on GitHub Actions

**Implemented**
- `.github/workflows/ci.yml`: runs on push to `main`, pull requests and manual dispatch; read-only
  permissions; superseded runs cancelled. Job **Tests (SQLite)**: install, `scripts/check_docs.py`,
  full suite. Job **Tests (PostgreSQL 16)**: `postgres:16-alpine` service, `TEST_DATABASE_URL` set
  (the existing conftest switch), full suite, and the step fails if any test is skipped so the
  Postgres-only tests must run. Python 3.12 (as the Dockerfile). Actions pinned to commit SHAs:
  `actions/checkout` v7.0.1 `3d3c42e…`, `actions/setup-python` v7.1.0 `6d4fd22…` (resolved with
  `git ls-remote`; both are lightweight tags, so the SHAs are commits).
- Audit probes stay out of CI: pytest collects only `tests/` (`pyproject.toml` testpaths).
- `CLAUDE.md`: CI line added.

**Verified**
- Workflow parses (PyYAML): two jobs, three triggers, steps as listed; Postgres URL matches the
  `postgresql` prefix the migration tests require.
- Locally: docs checker 0 problems; suite on SQLite passed in T0.01 (545 + the docs contract test).
- **Not verified yet:** an actual GitHub run (needs the push) and the PostgreSQL job (Docker is not
  running on this machine; the earlier audit run on Postgres 16 was 548/548).
- **Correction after the first run (run #1, commit `5db2399`): both jobs failed at Install.**
  setuptools refused the editable install ("Multiple top-level packages discovered in a
  flat-layout: ['app', 'migrations']") — the earlier local `top_level.txt` was not evidence for a
  fresh build. Fixed by installing dependencies only from `pyproject.toml` (as the Dockerfile
  does); the generator was run locally and lists all 21 requirements.
- **Run #2 (commit `fd1e3f0`):** Tests (SQLite) **passed** on GitHub — docs checker "0 problems",
  suite **546 passed, 6 skipped** in 1 m 43 s. Tests (PostgreSQL 16) failed before any test:
  Docker could not publish the database port ("failed to start userland proxy for port mapping
  0.0.0.0:5432 … timed out starting the userland proxy").
- **Fixes after run #2:** the Postgres job now runs in a `python:3.12-slim` container on the
  database's network and connects to host `postgres` (no published port); a workflow-level
  `shell: bash` default turns on `pipefail`, because GitHub's implicit shell does not, which would
  have let `pytest | tee` hide a failing run (demonstrated locally: exit 3 propagates).
- **Run #3 (commit `c3dcaa9`): both jobs green** (3 m 47 s). Tests (SQLite): docs checker "0
  problems", **546 passed, 6 skipped**. Tests (PostgreSQL 16, server 16.15, service healthy):
  **552 passed, 0 skipped** — the 6 Postgres-only tests ran. Read from the raw job logs.
- **Required check (OD-04), checked in GitHub settings after the owner enabled it:** the
  Branches page lists no branch protection rule; the Rulesets page shows none and states "Your
  rulesets won't be enforced on this private repository until you move to GitHub Team
  organization account." Not in effect; owner decision recorded as open in the risk register.
- Owner declined a plan upgrade and asked for the protections to be added. A ruleset "Protect
  main" was filled in through the settings page (Active; default branch; required checks
  Tests (SQLite) and Tests (PostgreSQL 16); block force pushes; restrict deletions) and submitted;
  GitHub did not save it — the Rulesets page still reports none. The classic branch-protection
  form carries the same notice ("won't be enforced on this private repository until you move to a
  GitHub Team or Enterprise organization account"). Server-side protection of `main` is not
  available on this plan.
- **Owner made the repository public** so the ruleset is enforced. The owner's saved ruleset
  had "Require status checks to pass" ticked but **no checks listed**; both checks were added and
  saved (verified after reload): Tests (PostgreSQL 16), Tests (SQLite). Final ruleset: Active ·
  default branch · restrict deletions · required checks with "up to date before merging" and "not
  required on creation" · block force pushes · empty bypass list. OD-04 done.
- **Public-exposure checks:** all 25 commits scanned — the only env file ever committed is
  `.env.example`; no secret-shaped strings; secret settings only ever had placeholder or test
  values; no uploads, images or databases ever committed. **Commit metadata carries the owner's
  personal email** on every commit (now public); rewriting history would need a force push, which
  the ruleset blocks and which is not recommended. The planning documents (pricing hypotheses,
  validation plans, JuJu context) are now public too.
- `CLAUDE.md`: pull-request workflow — `main` is never pushed to directly.
- **T0.01 → Completed** (its done-definition: merged and run by CI). **T0.02 stays In review**
  until the owner requires the check on `main` (OD-04) and a deliberately failing branch shows a
  blocked merge.

**Files changed**
- `.github/workflows/ci.yml` (new), `CLAUDE.md`, `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md`
  (status), this log.

**Open issues**
- Acceptance still needs: both jobs green on `main`; Postgres job with 0 skips; the owner enabling
  "require status checks" on `main` (OD-04) and one failing-test branch to prove a merge is blocked.
- T0.01 moves to Completed after the first green run.

**Decisions made**
- None (pinned versions are the latest releases of the two official actions).

**Next task**
- Owner: approve commit + push to trigger the first run. Then T0.03 (lockfile, audit, Dependabot).

---

## 2026-11-05 — Documentation contract and checker

**Implemented**
- `scripts/check_docs.py`: one checker for links/anchors (product, audit, roadmap), product ID
  definitions, traceability coverage of all spec requirements, roadmap task/decision/requirement
  references, index dependency order and entry/index agreement, and alignment of the master
  roadmap, task index and migration roadmap (milestone ranges, critical-path arrows, DM step
  ownership, naming and ordering). Exit code 1 on any problem.
- `tests/test_docs_contract.py`: runs the checker inside the test suite, so CI (T0.02) enforces it.
- Governance: roadmap README §4.4 "The development contract" (master roadmap authoritative;
  distinct task responsibilities such as T4.16 vs T4.17; explicit migration ownership; the checker
  proves references and ordering, not correctness; critical-path blockers resolved deliberately);
  `CLAUDE.md` documentation-contract rule; T0.05 marked as on the critical path (task entry, index,
  OD-02, handoff).

**Verified**
- Checker on the working tree: 87 tasks, 231 requirements, 0 problems.
- Negative test on a scratch copy with six planted errors (broken link, dropped requirement, forward
  dependency, entry/index mismatch, false critical-path arrow, migration step not named by its
  owner): all six reported, exit code 1.
- Checker and contract test run on a clean export of exactly the committed content (see commit).

**Files changed**
- `scripts/check_docs.py`, `tests/test_docs_contract.py` (new); `CLAUDE.md`; `docs/roadmap/` README,
  DEVELOPMENT_TASK_BREAKDOWN, RISK_AND_DEPENDENCY_REGISTER; this log.

**Open issues**
- T0.01 code remains uncommitted at the owner's request; T0.05 blocked on the owner's repository.

**Decisions made**
- None.

**Next task**
- First unfinished Stage 0 tasks: T0.06, T0.07, T0.08, T0.10, T0.11 (Ready); T0.02 after T0.01 is
  committed.

---

## 2026-11-05 — Roadmap, task breakdown and migration roadmap aligned (docs only)

**Implemented**
- Milestones stay as defined in MASTER_DEVELOPMENT_ROADMAP (M0 safe to build · M1 tenancy & access ·
  M2 ledger engine · M3 operations engine · M4 Standalone end-to-end · M5 Square connected · M6
  launch-ready → G-R1 · M7 R1.1 · M8–M10 expansion). The task index gained a **Milestone** column
  and the breakdown a milestone summary pointing to the master roadmap as authoritative.
- New **T4.16 Contract migration** owns DM-16, which had no task; the launch gate review is now
  **T4.17** (references renumbered in the roadmap, task breakdown, migration roadmap and security
  checklist).
- Dependencies: T1.01 now follows T0.05 (DM-1 before DM-2); T1.02 follows T1.01 (DM-2 precedes
  every new table); T4.17 names T4.16.
- Every task that owns a migration step names it (DM-1..DM-16); T2.01 backfills products from
  `sold_items` (DM-9); T2.11 creates history receivings for applied documents (DM-12).
- Master roadmap critical path rewritten so every arrow is a real dependency; Stage 0/1 exit
  criteria and gates G0, G1, G2, G5, G-R1 now retire each probe in the milestone whose task retires
  it (R3 in G0; PA1, PA5 in G1; PA4 in G5; PA2 in G-R1).

**Verified**
- Script: every master-roadmap milestone range matches the index; no task depends on a later
  milestone; every critical-path arrow is a dependency; every DM step has an owning task that
  precedes what it must precede and names the step. Task, decision and requirement IDs defined;
  index dependencies point backwards and match each task entry; all links and anchors resolve.

**Files changed**
- `docs/roadmap/` MASTER_DEVELOPMENT_ROADMAP, DEVELOPMENT_TASK_BREAKDOWN, DATA_MIGRATION_ROADMAP,
  TESTING_AND_QUALITY_STRATEGY, SECURITY_AND_RELEASE_CHECKLIST, README; this log.

**Open issues**
- Uncommitted, together with T0.01.

**Decisions made**
- None: milestone definitions unchanged; the proposed alternative numbering (launch at M7) was not
  adopted because six documents already use the existing definitions.

**Next task**
- Owner: commit when ready. Then T0.02.

---

## 2026-11-05 — T0.01 Hermetic test configuration

**Implemented**
- `app/config.py`: `Settings.settings_customise_sources` drops the `.env` source when
  `APP_ENV=test`; development and deployed environments still read `.env` as before.
- `tests/conftest.py`: before pinning test values, removes every inherited environment variable
  that names a `Settings` field, so neither a developer's `.env` nor their shell can change results;
  `APP_BASE_URL` pinned to `http://localhost:8000` (the value the audit's passing runs used — the
  task text suggested `http://testserver`; the existing default keeps results identical).
- `tests/test_settings.py`: 3 tests — `.env` ignored under test, still read with `APP_ENV=dev`,
  base URL not inherited.
- `CLAUDE.md`: test command note updated (no pin needed any more).

**Verified**
- Full suite, SQLite, developer `.env` present (with an https `APP_BASE_URL`), no variables pinned:
  **545 passed, 6 skipped** (the 6 are the Postgres-only tests). Before this change the same run
  failed 46 tests (audit T1).
- Same run with a hostile shell environment (`APP_BASE_URL=https://…`, `APP_ENV=production`, Stripe,
  Square webhook key, SMTP host set): **545 passed, 6 skipped**.
- Audit probes without the pin: 13 passed (they still confirm defects later tasks fix).
- Not run: PostgreSQL (needs Docker; T0.02 adds it to CI).

**Files changed**
- `app/config.py`, `tests/conftest.py`, `tests/test_settings.py` (new), `CLAUDE.md`,
  `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md` (status), this log.

**Open issues**
- Status In review until merged and run by CI (T0.02 done-definition).

**Decisions made**
- None beyond the base-URL value noted above.

**Next task**
- T0.02 CI on GitHub Actions (depends on T0.01); T0.06, T0.07, T0.08, T0.10, T0.11 are Ready.

---

## 2026-11-05 — Owner approved implementation decisions ID-01..ID-23 (docs only)

**Implemented**
- `PRODUCT_DECISIONS.md`: C-43 (ID-01..ID-23 approved as recommended) and C-44 (27 pending product
  recommendations approved via ID-14: PD-05, 07, 08, 10, 11, 12, 14, 15, 16, 17, 19, 20, 22, 23, 24,
  25, 26, 27, 29, 30, 32, 36, 37, 38, 39, 40, 41); those PD rows marked decided; PD-33 marked
  deferred to Stage 6. Still open: PD-06, PD-33, PD-34, PD-35.
- `SAAS_REQUIREMENTS.md` (trial, sales tax, refunds, retention) and `PRODUCT_SPECIFICATION.md`
  (PD-15) no longer show those items as open.
- Roadmap: decisions marked approved; T0.09 now blocked only on owner accounts (OD-03); OD-01 done;
  README handoff updated. Product README §6–7 updated.

**Verified**
- Scripts: links and anchors resolve across `docs/`; product IDs all defined; roadmap task,
  decision and requirement references consistent; index dependencies valid.

**Files changed**
- `docs/product/` PRODUCT_DECISIONS, SAAS_REQUIREMENTS, PRODUCT_SPECIFICATION, README;
  `docs/roadmap/` IMPLEMENTATION_DECISIONS, DEVELOPMENT_TASK_BREAKDOWN, RISK_AND_DEPENDENCY_REGISTER,
  README; this log.

**Open issues**
- Owner dependencies OD-02..OD-11 (snack-box repository, accounts, branch protection, content,
  invoices, JuJu values); validation decisions O-1..O-7; questions Q-1..Q-5. Nothing committed yet.

**Decisions made**
- None by the agent.

**Next task**
- T0.01 hermetic test configuration (Ready), on the owner's go-ahead.

---

## 2026-11-05 — Phase 3 roadmap and implementation handoff (docs only)

**Implemented**
- `docs/roadmap/`: 15 documents — README (governance, Claude Code handoff), gap analysis (56
  capability rows), target architecture, target domain and data architecture, operating-mode plan,
  SaaS and pricing plan, master roadmap (Stages 0–8, M0–M10, gates G0–G5 and G-R1), task
  breakdown (86 detailed tasks for Stages 0–4 + outline tasks for 4B–8, status index), data
  migration roadmap (DM-1..DM-16), testing and quality strategy, security and release checklist,
  risk and dependency register, customer validation plan, JuJu validation plan, implementation
  decisions (ID-01..ID-23).
- Repository-root `CLAUDE.md`: project instructions for implementation sessions (ID-19).
- `docs/product/README.md` §7: Phase 3 marked complete.

**Verified**
- Script checks: all task IDs, decision IDs and requirement IDs referenced in the roadmap are
  defined; index dependencies only point to earlier tasks and match each task's own entry;
  269 relative links and anchors across `docs/roadmap/`, `docs/audit/` and `docs/product/` resolve.
- The customer and JuJu validation plans were drafted by delegated agents and reviewed: no
  fabricated evidence; owner inputs marked.

**Files changed**
- `docs/roadmap/*` (new), `CLAUDE.md` (new), `docs/product/README.md`, this log. No application code,
  schema, configuration or dependency changed; no migration run; nothing deployed.

**Open issues**
- ID-01..ID-23 await owner approval; owner dependencies OD-01..OD-11; validation-plan decisions
  O-1..O-7; questions Q-1..Q-5.

**Decisions made**
- None by the agent.

**Next task**
- Owner: approve the IDs. Agent, on go-ahead: T0.01 (hermetic tests), the first Ready task.

---

## 2026-11-05 — Repository on GitHub (docs only)

**Implemented**
- Audit: TR-01 (only copy on one laptop) and OA-1 (push to GitHub) marked resolved; confirmed
  finding 10 updated.

**Verified**
- `origin` = `github.com/Souru0712/InventoryOS`; `main` in sync with `origin/main` at `601540b`
  (includes the owner's `scripts/send_test_webhook.py` commit). Unauthenticated GitHub API returns
  404, consistent with a private repository. Only `.env.example` is tracked among env/db files.

**Files changed**
- `docs/audit/TECHNICAL_RISK_REGISTER.md`, `docs/audit/AUDIT_DECISIONS_AND_OPEN_QUESTIONS.md`,
  this log.

**Open issues**
- No CI yet (TR-14). Local branch `docs/inventoryos-phase-1` (at `3fb4afa`, already in `main`'s
  history) exists only locally.

**Decisions made**
- None.

**Next task**
- Agent, on go-ahead: Phase 3 plan.

---

## 2026-11-04 — Owner answered the four audit questions (docs only)

**Implemented**
- `PRODUCT_DECISIONS.md`: C-37 resolved — the snack-box module moves to its own project, not
  deleted (owner's side project for a Japanese-snack convenience store); A-01 gains a data point
  (owner's store uses Toast; Square stays first); §7 D8 host: no budget ceiling, choose for
  compatibility, plan fit and automation, decided in Phase 3.
- `PRODUCT_GLOSSARY.md`: "Snack-box project" defined as separate from InventoryOS.
- Audit: questions §5 answered; U3 points to the owner's real invoices; OA-4 added; risk TR-31
  (no pilot businesses, requirements unvalidated) added; README range TR-01..31.

**Verified**
- Scripts: 192 links and anchors resolve; 659 referenced IDs defined in `docs/product/`.

**Files changed**
- `docs/product/PRODUCT_DECISIONS.md`, `docs/product/PRODUCT_GLOSSARY.md`,
  `docs/audit/AUDIT_DECISIONS_AND_OPEN_QUESTIONS.md`, `docs/audit/TECHNICAL_RISK_REGISTER.md`,
  `docs/audit/README.md`, this log.

**Open issues**
- OA-1 push to GitHub; nothing committed yet. Hosting choice deferred to Phase 3.

**Decisions made**
- None by the agent. Read "we want Square integration first" as Square remaining the first POS
  adapter; the build order C-27 (engine → Standalone → Square) is unchanged.

**Next task**
- Agent, on go-ahead: Phase 3 plan.

---

## 2026-11-04 — Owner approved the Phase 2 decisions AD-01..10 (docs only)

**Implemented**
- `docs/product/PRODUCT_DECISIONS.md`: C-33 scoped data access for tenant isolation (was PD-18);
  C-34 the ledger owns all stock, Square write-back off until the R1.1 outbox (was PD-09); C-35
  replace the inventory engine; C-36 InventoryOS owns the product catalog; C-37 snack-box module
  leaves before the Square pilot (was PD-28); C-38 items per organization; C-39 keep migration
  history; C-40 no pilots on the old engine; C-41 retire Starter/Pro; C-42 JuJu parity by
  specification until R1 (was PD-03). Contradiction 10 resolved; §7 audit mapping updated.
- Propagated to SAAS_REQUIREMENTS (SAAS-T-04), DOMAIN_MODEL (DR-09, `pos_correction`),
  INTEGRATION_REQUIREMENTS (§3.4 write-back off in R1), PRODUCT_SPECIFICATION (POS-FR-13),
  JUJU_REFERENCE_AND_PARITY, product README (decided list, Phase 2 complete); audit decisions doc,
  baseline `12-decisions.md`, risk register, SaaS, integration, migration, reuse and JuJu documents.

**Verified**
- Scripts: 192 relative links and anchors resolve; 659 referenced IDs defined in `docs/product/`;
  traceability still covers all 231 FR IDs exactly once.

**Files changed**
- `docs/product/*` (8 files), `docs/audit/*` (9 files), this log. No application code.

**Open issues**
- No P0 decision remains open. Owner actions: push this repository to GitHub (OA-1); four audit
  questions remain (snack-box plans, real invoices, pilots, hosting); the fifth was answered by C-38.
- Nothing committed yet.

**Decisions made**
- None by the agent. Clarified, not changed: under C-34 Square counts never change stock in R1;
  the blueprint's existing R1.1 write-back design (`pos_correction`) is unchanged.

**Next task**
- Owner: push to GitHub; answer the audit questions. Agent, on go-ahead: Phase 3 plan.

---

## 2026-11-04 — Phase 2 audit of existing projects (read-only)

**Implemented**
- `docs/audit/`: 13 Phase 2 documents (README, inventory project technical/database/integration
  audits, JuJu technical audit, JuJu ↔ InventoryOS comparison, requirements traceability, SaaS
  readiness, operating-mode readiness, reuse/adapt/rebuild matrix, risk register, data migration
  assessment, decisions and open questions). Baseline audit files 00–12 kept as evidence.
- `docs/audit/probes/test_phase2_probes.py`: 5 probes (PA1–PA5) asserting current behaviour; outside
  `tests/`, never collected by the suite.

**Verified**
- Existing app: 542 passed, 6 skipped (SQLite, `APP_BASE_URL` pinned); baseline probes 8/8; Phase 2
  probes 5/5. PostgreSQL run not repeated (548/548 earlier today).
- Traceability covers all 231 spec FR IDs exactly once (script). 188 relative links and anchors
  across `docs/audit/` and `docs/product/` resolve (script). No secret-shaped strings in the docs.
- JuJu: code read at `ae1e702`; tests not run (Node 24.15.0 < 24.22.2); post-CI diff is docs-only.
  JuJu repository unchanged.

**Files changed**
- `docs/audit/*` (new), this log. No application code, schema, config or dependency changed.
  Phase 1 documents not edited; `docs/product/README.md` §7 still shows Phase 2 "Not started" until
  the owner reviews this audit.

**Open issues**
- Owner decisions AD-01..10 (AD-01 = PD-18, P0); owner action OA-1 (push to GitHub).
- Not done: dependency vulnerability scan, load test, accessibility review, any live integration run.

**Decisions made**
- None by the agent.

**Next task**
- Owner: review the audit; answer AD-01..10 and the five questions. Phase 3 only on go-ahead.

---

## 2026-11-04 — Owner decision recorded: PD-21 login approach (docs only)

**Implemented**
- `PRODUCT_DECISIONS.md`: C-32 finish the existing in-app authentication (option 1): verification,
  reset, throttling (C-31), revocable server-side sessions and TOTP MFA; PD-21 marked decided.
- `SAAS_REQUIREMENTS.md`: options table relabelled as options considered, with the decision.
- README: PD-21 removed from open decisions; Phase 2 now sizes the login work.

**Verified**
- Script check: 0 broken links or anchors; all 649 referenced IDs defined.

**Files changed**
- `docs/product/` PRODUCT_DECISIONS, SAAS_REQUIREMENTS, README; this log.

**Open issues**
- Only P0 left: PD-18 (how the code enforces tenant isolation), decided in Phase 2.
- 16 P1 decisions remain open; they block only their own areas of the R1 build.

**Decisions made**
- None by the agent.

**Next task**
- Agent, on the owner's go-ahead: Phase 2 audit against `docs/product/`.

---

## 2026-11-04 — Owner decisions recorded: PD-13, PD-18 (product side), PD-21 must-haves (docs only)

**Implemented**
- `PRODUCT_DECISIONS.md`: C-29 release plan approved (was PD-13); C-30 one configurable product for
  every target segment with each business's data separated (owner's answer to PD-18); C-31 login
  must include verification, reset and throttling. PD-18 narrowed to the technical enforcement
  mechanism (Phase 2); PD-21 points to the options and recommends option 1.
- `SAAS_REQUIREMENTS.md`: new SAAS-T-11 (one codebase and schema for every tenant, differences as
  configuration); SAAS-A-02/03/05 marked confirmed; the PD-21 options table now compares in-app
  auth, a managed provider and a self-hosted identity server, with a recommendation.
- `PRODUCT_SPECIFICATION.md` release plan marked confirmed; README open-decision table updated.

**Verified**
- Script check: 0 broken links or anchors; all 648 referenced IDs defined.
- Facts behind the PD-21 options checked in code: bcrypt hashing (`app/security.py`), Starlette
  signed-cookie sessions (`app/main.py`), SMTP email (`app/config.py`, `app/notify/email.py`).

**Files changed**
- `docs/product/` PRODUCT_DECISIONS, SAAS_REQUIREMENTS, PRODUCT_SPECIFICATION, README; this log.

**Open issues**
- PD-21 needs the owner's choice of option. PD-18 mechanism is decided in Phase 2.

**Decisions made**
- None by the agent.

**Next task**
- Owner: choose the PD-21 option. Agent, on go-ahead: Phase 2 audit against `docs/product/`.

---

## 2026-11-04 — Phase 1 package checked against the re-issued brief (docs only)

**Implemented**
- Checked all 14 `docs/product/` files against every section of the re-issued Phase 1 brief instead
  of regenerating them, so the owner decisions C-24..C-28 are kept.
- Repository rename: references to the `POS-Inventory-Automation` folder updated to `InventoryOS`
  (README, vision, glossary, decisions); audit citations became relative links. The glossary no
  longer says InventoryOS "has no codebase", which contradicted C-25.
- `BUSINESS_WORKFLOWS.md`: WF-23 Employee operations gained steps and the full field table (it was
  the only one of the brief's 24 workflows without them); WF-17 gained explicit steps.
- `NON_FUNCTIONAL_REQUIREMENTS.md`: new §3a Scalability (SCL-01..07, with a ledger-growth sizing
  note); header points to SaaS for multi-tenancy, subscription lifecycle and retention.
- `PRODUCT_SPECIFICATION.md`: tap-count principle aligned with WF-23 and AC (open a task within 2
  taps; waste saved within 3 taps of choosing the item).
- `PRODUCT_DECISIONS.md`: contradictions 12 (brief's "don't assume the codebase is InventoryOS" vs
  C-24/C-25 — resolved: owner confirmed "Keep C-24/C-25") and 13 (existing `docs/audit/` vs "don't
  do Phase 2", resolved).

**Verified**
- Script check: 14/14 deliverables present; 0 broken links or anchors; all 644 referenced IDs
  defined. A planted bad ID and bad anchor were both caught.

**Files changed**
- `docs/product/` README, PRODUCT_VISION, PRODUCT_GLOSSARY, PRODUCT_DECISIONS,
  PRODUCT_SPECIFICATION, BUSINESS_WORKFLOWS, NON_FUNCTIONAL_REQUIREMENTS, INTEGRATION_REQUIREMENTS,
  JUJU_REFERENCE_AND_PARITY; this log. No application code changed.

**Open issues**
- P0 still open: PD-13 (R1 scope), PD-18 (tenant isolation), PD-21 (auth).
- StockPulse branding remains in code (`pyproject.toml` name `stockpulse`, `app/config.py`, etc.).

**Decisions made**
- None by the agent. Owner confirmed C-24/C-25 stand (contradiction 12).

**Next task**
- Owner: answer PD-13. Agent, on go-ahead: Phase 2 audit against `docs/product/`.

---

## 2026-11-04 — Owner decisions recorded: PD-01, PD-02, PD-31, PD-42 (docs only)

**Implemented**
- `docs/product/PRODUCT_DECISIONS.md`: C-24 InventoryOS is the new name for StockPulse; C-25 build on
  this codebase (repo rename pending, by the owner); C-26 target 21 paying customers, $1,000 MRR gates
  new revenue products; C-27 build order engine → Standalone → Square; C-28 `docs/product/` is the
  permanent docs home (follows from C-25). PD-03 and PD-21 narrowed by C-25.
- Propagated to README, vision, pricing, spec, glossary, JuJu parity and SaaS docs.

**Verified**
- Script check: 0 broken links; all PD/DR/AC/A/C/E/WF/FR references defined.

**Files changed**
- `docs/product/*`, this log.

**Open issues**
- StockPulse branding remains in code (`pyproject.toml` name, templates, `app/config.py`, marketing
  pages) — rebrand is code work, not done here.
- P0 still open: PD-13 (R1 scope), PD-18 (tenant isolation), PD-21 (auth).

**Decisions made**
- None by the agent; C-28 recorded as a direct consequence of C-25.

**Next task**
- Owner: rename the repository; answer PD-13. Agent, on go-ahead: Phase 2 audit against `docs/product/`.

---

## 2026-11-04 — InventoryOS Phase 1 revised: pricing by POS situation, operating modes (docs only)

**Implemented**
- Revised `docs/product/` to the owner's revised Phase 1 brief: files renamed to the brief's names
  (no numeric prefixes); new `PRICING_AND_PACKAGING.md`; vision rewritten (8 segments, journeys,
  competitive positioning, outcomes); workflows rewritten (24 + 4 supporting, full fields); roles
  rewritten (8 roles, location scope); spec gained operating modes, Module 15 Standalone
  Operations, UX structure, roadmap boundaries, prioritization matrix; domain gained
  InventoryTransaction, SalesTransaction/SalesSource, Plan/Entitlement, Transfer, DR-29..36;
  decisions rewritten with rationale/alternatives (C-01..23, PD-01..42, A-01..14, contradictions).
- The $49 single plan is superseded by the pricing hypotheses (Complete $99/location, Standalone
  $99, InventoryOS POS $149–199 future, Multi-location ~$149–199+, Advanced ~$199–299+).

**Verified**
- Script check: 0 broken links/anchors; every referenced PD, DR, AC, A, C, E, WF and FR ID is defined.
- JuJu `git status` clean; this repository changed only under `docs/` (untracked).

**Files changed**
- `docs/product/*` (13 renamed/updated + `PRICING_AND_PACKAGING.md` added).

**Open issues**
- P0: PD-01, PD-02, PD-13, PD-18, PD-21, PD-31, PD-42.

**Decisions made**
- None by the agent beyond recommendations recorded in `PRODUCT_DECISIONS.md` §2.

**Next task**
- Owner reviews Phase 1. Phase 2 (existing-project audit) only on the owner's go-ahead.

---

## 2026-11-04 — InventoryOS Phase 1: product blueprint (docs only)

**Implemented**
- `docs/product/README.md` + documents 01–12 defining InventoryOS (new SaaS, no codebase):
  vision, 14-module specification with release tags, workflows WF-01..13, domain model and
  integrity rules DR-01..28, roles/permissions, SaaS requirements, JuJu reference + capability
  matrix, integration requirements, NFRs + production readiness standard, decisions
  (C-01..19, PD-01..30, A-01..12), glossary, acceptance criteria (118 `AC-` IDs).
- No application code, schema, tests or existing documentation changed in either repository.

**Verified**
- Internal links/anchors and cross-referenced IDs (PD, DR, AC, A, WF) resolve: script check, 0 broken.
- JuJu repository `git status` clean; this repository only gained files under `docs/product/`.
- Not verified: anything requiring running either application (out of Phase 1 scope).

**Files changed**
- Added: `docs/product/README.md`, `docs/product/01-…` through `12-…`.

**Open issues**
- P0 owner decisions: PD-01 (InventoryOS vs StockPulse identity), PD-02 (foundation), PD-03
  (JuJu relationship), PD-13 (release plan), PD-18 (tenant isolation), PD-21 (auth).

**Decisions made**
- None by the agent beyond recommendations recorded in `docs/product/10-PRODUCT_DECISIONS.md` §2.

**Next task**
- Owner: answer P0 decisions. Then Phase 2 technical audit against `docs/product/`.

---

## 2026-11-04 — Master project audit (audit only)

**Implemented**
- Audit deliverables 1–17 and the founder decision list in `docs/audit/`.
- 8 audit probes in `docs/audit/probes/test_audit_probes.py` (outside `tests/`, not collected by
  the suite) that reproduce the critical findings.
- No application code, migrations, tests or configuration changed.

**Verified**
- Full suite, SQLite, with developer `.env`: 496 passed, 46 failed, 6 skipped.
- Full suite, SQLite, `APP_BASE_URL=http://localhost:8000`: 542 passed, 6 skipped.
- Full suite, PostgreSQL 16 in the compose network (empty `stockpulse_audit` DB): 548 passed.
- Probes: 8/8 pass on SQLite and on PostgreSQL 16.
- Not performed: dependency vulnerability scan (needs `pip-audit` install); any live call to
  Square, Stripe, SMTP or Anthropic; load testing of the async-route stall (C8).

**Files changed**
- Added: `docs/audit/00-INDEX.md` … `12-decisions.md`, `docs/audit/probes/test_audit_probes.py`,
  `docs/EXECUTION-LOG.md`.

**Open issues** (see `docs/audit/01-executive-audit.md#findings-register`)
- Critical: O1 no git remote; C2 same-day consumption loss; C4 swallowed Square writes; C6 no ledger.
- High: C3, C5, C7, C8, P1–P5, S1–S3, T1.

**Decisions made**
- None. D1–D13 await the founder (`docs/audit/12-decisions.md`).

**Next task**
- Founder: B01 — create a private GitHub repo and push.
- Agent, on approval: B02 — hermetic test configuration.
