# Frontend architecture and migration plan (UI redesign, Phase 2)

Date 2026-12-09. **Approved 2026-12-09** with all ten recommended decisions (C-81, [§11](#11-decisions-for-the-owner)); architecture
recorded as ADR-0106 and built as Track F (FE-0 to FE-7, task index in
[DEVELOPMENT_TASK_BREAKDOWN](DEVELOPMENT_TASK_BREAKDOWN.md#track-f--frontend-architecture-p2-outside-the-launch-gate)). No template, style, route,
test or configuration was changed to write it.
Input: the [Phase 1 repository audit](../audit/UI_REDESIGN_REPOSITORY_AUDIT.md) (finding numbers
R-nn refer to it).

**Owner's decision (2026-12-09).**
- Keep the server-rendered FastAPI + Jinja architecture.
- No React, Vue, Next.js or other SPA framework.
- No separate frontend application.
- No JSON API for existing application workflows.
- Restructure the frontend inside the application.

This agrees with ADR-0007 (ID-07) and C-43, which stay in force. The plan builds the structure
that a later visual redesign will use; it does not do that redesign.

## How to read this plan

| Tag | Meaning |
|---|---|
| **[RUN]** | Verified by running code: a script over the templates, a render, a request |
| **[CODE]** | Verified by reading the source cited |
| **[OBS]** | Reasonable inference, not executed |
| **Proposed** | Design put forward for approval |
| **D-n** | A decision the owner needs to make ([§11](#11-decisions-for-the-owner)) |
| **BE-n** | A Python change outside the templates, approved separately ([§9](#9-backend-touch-points-approved-separately)) |
| **FE-n** | A migration stage ([§7](#7-migration-strategy)) |

---

## 1. Scope and principles

### 1.1 Scope

| In scope | Out of scope |
|---|---|
| Separate layouts for marketing, application, authentication and founder pages | Routes, services, models, migrations, permissions, integrations, business logic |
| A reusable Jinja component and macro library | A JSON API, a JS framework, a CSS framework, a build step, any new dependency |
| Stylesheets moved out of templates into an organised, cacheable set of files | Transactional email (`templates/email/`): a separate decision |
| One design token system for every web surface | Where the marketing site is hosted: a separate decision |
| Marketing navigation separated from application navigation | The visual redesign itself: brand, information architecture, copy |
| Explicit layout contracts and the tests that enforce them | JavaScript behaviour (scanner, invoice polling, Stripe hand-off): moved, never rewritten |
| | HTMX: ADR-0007 still allows it for floor screens; nothing here adopts it |

### 1.2 Principles

1. **Structure before appearance.** Stages FE-1 to FE-5 change how the frontend is built,
   not what anyone sees or reads. Each stage is proven to give the same output, except for the
   differences listed for approval.
2. **Page templates stay where the routes name them.** 90 `TemplateResponse` calls in 41 Python
   modules name paths such as `app/dashboard.html` [RUN]. Moving the pages would be a backend
   change, so the folders `app/`, `auth/`, `marketing/` and `founder/` stay. Only new folders
   are added.
3. **Inheritance chooses the layout.** A page extends exactly one layout. Nothing chooses the
   chrome by checking whether the context contains `tenant`.
4. **Brand values live in one file.** Pages and components use only semantic tokens, and only
   the brand file holds literal colours and font families. A rebrand edits that one file and
   needs no change to pages or components.
5. **Access stays visible in the page.** `can(request, …)` checks and the
   `inventory.view_costs` money checks stay in the page templates. A component never decides
   access.
6. **No new toolchain.** Plain CSS (custom properties and cascade layers) and Jinja. No Node,
   no preprocessor, no new package.
7. **Security rules shape the design.**
   - A `{{ csrf_field(request) }}` immediately after every POST form tag.
   - A nonce on every inline script.
   - No inline event handlers and no `javascript:` URLs.
   - Templates reach only `PublicSettings`.
8. **The marketing layout reads no session state.** This keeps the separate hosting decision
   open. There is one exception, kept for parity: the email-verification notice, which only
   `/pricing` can trigger because it is the one marketing page that looks up the signed-in user
   (N-9, D-10).
9. **One stage per pull request, each revertible.** No stage touches data, so reverting one
   pull request rolls a stage back.

---

## 2. Findings that shape the plan (new in this phase)

| # | Finding | Tag |
|---|---|---|
| N-1 | The "Not on your plan" page (402, rendered by the handler at `app/main.py:163` without `tenant`) shows a signed-in member the **public** header: no app navigation, no Log out, but Log in and Start free links. It was rendered with member permissions to check. | [RUN] |
| N-2 | `founder/tenant.html` receives `tenant` (`app/web/founder.py`). The layout therefore gives a founder the **application** chrome: an app Settings link, Log out, and the viewed business's deletion and subscription banners, whose links lead to the founder's own `/app` pages. This was rendered with a stubbed `subscription()`. | [RUN] |
| N-3 | The landing page has no skip link; `base.html` does. | [CODE] |
| N-4 | The same flash-message block is copied into 33 templates, and a variant into one more. | [RUN] |
| N-5 | The app's inline stylesheet is 15.7 KB, sent again in every HTML response. | [RUN] |
| N-6 | `/static` responses carry `ETag` and `Last-Modified` but no `Cache-Control`. Browsers may therefore reuse a cached stylesheet without asking again (heuristic freshness). This is harmless while the CSS is inline, but after a deploy it could pair new HTML with old CSS once the stylesheets are separate files. | [RUN] |
| N-7 | The CSRF template test (`tests/test_sessions.py`) finds `<form … method="post" …>` with `[^>]*` and expects `{{ csrf_field(request) }}` right after the tag. A Jinja `{% … %}` inside a form tag ends that match early, so macros must build form tags without block tags. | [CODE] |
| N-8 | The axe browser check skips `/founder` pages (`tests/test_browser_accessibility.py`, `urls()`). The HTML accessibility audit covers Owner and Employee pages only. | [CODE] |
| N-9 | `/pricing` is a hybrid. It is a marketing page, it is also the in-app plan chooser (`can_choose` from the signed-in user, `app/web/marketing.py`), and the subscription banner links to it. Because it resolves the user, it can also show the email-verification banner. | [CODE] |
| N-10 | 507 `style=""` attributes outside the email templates: 337 margin declarations, 63 max-widths (620, 760 and 680 px cover 44 of them), then display/flex/gap and colours [RUN]. Most fit a handful of layout primitives and measure tokens [OBS]. | [RUN] [OBS] |
| N-12 | Found while recording FE-0: the founder console, health and two-step check pages render without a business, so they show a signed-in founder the public header (Pricing, Log in, Start free) and no Log out. Applying the founder layout to them is a visible change not listed in §4.5: open as PD-77. | [CODE] |
| N-11 | POST forms: 129 (4 in `base.html`). `data-confirm` forms: 4. Back links (`&larr;`): 20. Status pills interpolate data values (`pill {{ status }}`). | [RUN] |

R-03 to R-08, R-11 and R-16 to R-18 from Phase 1 also apply. R-01 and R-02 are settled by the
owner's decision.

---

## 3. Target directory structure (Proposed)

### 3.1 Templates

```
app/web/templates/
├── layouts/                       NEW: the only templates pages may extend
│   ├── _document.html             <html>, <head>, stylesheet and script slots, skip link, data-surface, confirm script
│   ├── marketing.html             public site chrome; reads no session state
│   ├── auth.html                  sign-up, sign-in, two-step, reset, verify, invitation, checkout hand-off
│   ├── app.html                   business application chrome: app nav, business switcher, notices
│   └── founder.html               founder console chrome; no app navigation, no business notices
├── partials/                      NEW: chrome pieces, included only by layouts
│   ├── shared/                    brand_mark, footer, session_notices, log_out, confirm_script
│   ├── marketing/                 header (its nav is part of it since RD-6), footer
│   ├── app/                       header, nav (data-driven list), business_switcher, business_notices,
│   │                              setup_return (RD-2: the way on at the end of a setup step's page)
│   └── founder/                   header, nav
├── components/                    NEW: macro libraries only, imported by pages and partials
│   ├── actions.html               button, link_button, post_form (CSRF, optional confirm)
│   ├── forms.html                 field, select_field, textarea_field, checkbox, fieldset, field_error,
│   │                              password_field, quantity_field (RD-2)
│   ├── feedback.html              notice, flash, status_pill, empty_state
│   ├── data.html                  data_table, stat, definition_list
│   ├── structure.html             page_header (h1, lede, back link, actions), card, section
│   └── legal_page.html            document, draft: how a legal page is laid out (RD-6)
├── app/        (64, unchanged paths)   application pages; app/_*.html stay page partials
├── auth/       (8,  unchanged paths)
├── marketing/  (6,  unchanged paths)
├── founder/    (4,  unchanged paths)
├── email/      (20, untouched: separate decision)
└── base.html   kept unused after FE-4; removed in FE-7 only with approval
```

### 3.2 Static files

```
app/web/static/
├── css/                           NEW
│   ├── tokens/
│   │   ├── brand.css              primitives: palette, font families, brand mark (the rebrand file)
│   │   └── semantic.css           roles: colour, type, space, radius, shadow, z-index, motion, measure
│   ├── base.css                   reset, element defaults, focus ring, reduced motion, coarse pointer (44 px)
│   ├── layout.css                 layout primitives: container, stack, cluster, grid, measure
│   ├── components.css             btn, field, card, notice, pill, table, stat, page-header
│   ├── utilities.css              small, muted, num, visually-hidden, a short list of spacing helpers
│   ├── surfaces/
│   │   ├── marketing.css          from landing.css, on shared tokens
│   │   ├── landing-motion.css     how the landing page's parts arrive (ADR-0114)
│   │   ├── public.css             the header, footer and margin all seven public pages share
│   │   ├── public-pages.css       pricing, consultation, support and the legal pages (RD-6, T4.19)
│   │   ├── app.css                app header, nav, switcher, floor tiles
│   │   ├── auth.css               narrow form column
│   │   └── founder.css
│   └── pages/
│       └── scan.css               from the <style> block in app/scan.html
├── js/landing-motion.js           when each part of the landing page plays (ADR-0114)
├── js/show-password.js            Show and Hide in a password field (RD-2)
├── js/quantity.js                 − and + beside a quantity (RD-2, C-108)
├── js/copy.js                     Copy beside a field to send on (T4.19)
├── vendor/zxing.min.js            unchanged
└── landing.css                    kept until FE-6 wave B, removed in FE-7 with approval
```

Fonts stay on Google Fonts. Only their family names move into `brand.css`. Self-hosting is the
separate R-18 decision (since made: [ADR-0111](../adr/0111-personal-data-that-need-not-leave.md),
2026-12-24).

### 3.3 Dependency rules (Proposed; enforced by tests from FE-4)

```mermaid
flowchart LR
  PG["pages: app/ auth/ marketing/ founder/"] -->|extends exactly one| LY["layouts/*"]
  LY -->|extends| DOC["layouts/_document.html"]
  LY -->|include| PT["partials/*"]
  PG -->|import| CP["components/*"]
  PT -->|import| CP
  PG -.->|include page partials only| PP["app/_*.html"]
```

| Layer | May | Must not |
|---|---|---|
| Page | Extend one layout of its own area; import components; include `app/_*.html` page partials | Include chrome partials; contain `<style>`; add `style=""` (from FE-6) |
| Layout | Extend `_document.html`; include partials of its own surface and `shared/` | Contain page content; read data other than its contract (§4.3) |
| Partial | Import components; read only its layout's contract | Extend anything; be included by pages |
| Component | Define macros; import other components | Produce output outside a macro; read `request.state`; call `can()`; contain `<script>` or `style=""` |

---

## 4. Layouts: responsibilities and contracts (Proposed)

### 4.1 Composition

```mermaid
flowchart TB
  DOC["_document.html<br/>lang, viewport, title, favicon, fonts, stylesheet slot, skip link, data-surface, confirm script"]
  MK["marketing.html"] --> DOC
  AU["auth.html"] --> DOC
  AP["app.html"] --> DOC
  FD["founder.html"] --> DOC
  MKP["marketing/*.html (6)"] --> MK
  AUP["auth/*.html (8)"] --> AU
  APP["app/*.html (62 pages)"] --> AP
  FDP["founder/*.html (4)"] --> FD
```

### 4.2 Responsibilities

| Layout | Serves | Chrome | Stylesheets | `data-surface` |
|---|---|---|---|---|
| `_document` | Every layout | `<html lang>`, head, skip link to `#content`, `<main id="content">` slot, the delegated `data-confirm` script (nonce) | Slot filled by each layout | Set by each layout |
| `marketing` | `/`, `/pricing`, `/terms`, `/privacy`, `/subprocessors`, `/support` | Marketing header and nav, and the public footer (`partials/marketing/footer.html`), the same on all six since 2026-12-27. The header is one too since RD-6 (`partials/marketing/header.html`) | tokens, then the public and marketing surfaces (landing), or the app set, the public surface and `public-pages.css` (the other five) | `marketing` |
| `auth` | `auth/*` | Today's public header (Pricing, Log in, Start free) and footer, kept for parity; the redesign may reduce it. RD-1 left the mark alone, and the footer went on 2026-12-27 (owner) | tokens, base, layout, components, auth | `auth` |
| `app` | `app/*`, including the 402 page and `/billing/success` | App header, data-driven nav filtered by `can()`, business switcher, Log out, session and business notices, shared footer | tokens, base, layout, components, utilities, app; page stylesheets by block | `app` |
| `founder` | `founder/*` | Founder header (Console, Health), Log out, session notices; **no** app nav and no business notices | tokens, base, layout, components, founder | `founder` |

`data-surface` on `<body>` makes the choice of layout visible in the DOM. CSS can tune tokens for
one surface with it, and tests can check that each URL got the layout it should.

### 4.3 Contracts

Each layout states its contract in a header comment. The tests in §8.3 enforce it.

| Layout | Requires | Reads | Must not read |
|---|---|---|---|
| `_document` | `request` | `title` (optional; falls back to "Vontry"), `request.state.csp_nonce` | Session, membership, tenant |
| `marketing` | `request` | `public` (`PublicSettings`); the session notices, for parity (only `/pricing` sets their state, N-9) | `tenant`, membership state. `/pricing`'s own content reads `can_choose` (N-9) |
| `auth` | `request` | `public`; session notices (`request.state.email_verified`, `?verified`) | `tenant`, membership state |
| `app` | `request`; `request.state.permissions` set by `require_org()` | `tenant` (optional: absent only on the 402 page, where the business notices stay hidden as they do today), `request.state.businesses`, `email_verified`, `mfa_prompt`, `support`, `tz`; `subscription()`, `can()` | `settings` beyond `PublicSettings` |
| `founder` | `request`; founder session | `public`; session notices | `tenant` for chrome (the page shows the viewed business in its content only) |

Context keys keep their names (`title`, `tenant`, `message`, …), so routes do not change.

### 4.4 Where today's chrome goes (`base.html`)

| Today (`base.html`) | Target |
|---|---|
| Head, favicon, fonts, inline `<style>` (lines 1-238) | `_document.html`, with stylesheets as files (FE-2) |
| Skip link, `<main class="wrap" id="content">` | `_document.html` |
| Nav `{% if tenant %}` branch: 20 links, switcher, Log out (246-282) | `partials/app/header.html`, `nav.html` (a list of href, label, permission in one place), `business_switcher.html` |
| Nav `{% else %}` branch: Pricing, Log in, Start free | `partials/marketing/nav.html`, part of `partials/marketing/header.html` since RD-6 |
| Email-verification and "confirmed" notices | `partials/shared/session_notices.html` (app, auth, founder and the non-landing marketing pages, so every page that shows them today still does) |
| Two-step prompt, support session, deletion, subscription notices | `partials/app/business_notices.html` (app only) |
| Footer links | `partials/shared/footer.html` (app, founder), `partials/marketing/footer.html` (public pages) |
| `data-confirm` script | `partials/shared/confirm_script.html` via `_document.html` |

### 4.5 Visible differences that need approval (D-2, D-3)

- N-1: the 402 page would get the app chrome its signed-in reader expects.
- N-2: the founder tenant page would get founder chrome, without the viewed business's banners
  and app links.
- N-3: the landing page would get a skip link. It is hidden until focused, so it changes nothing
  for mouse users.

If any of these is declined, that page is pointed at a layout that reproduces today's output.
- N-12: the founder console's other three pages (console, health, two-step check) would get
  the founder header too (Console, Health, Log out) instead of the public one: decided as
  C-93 (PD-77 (A), 2026-12-12).

### 4.6 As built in FE-4 (2026-12-12)

- **Session notices.** The two-step prompt and the support notice are set by `require_org()`,
  which `/pricing` also calls to decide whether its reader may choose a plan (N-9). So that
  `/pricing` keeps showing them, they sit in `partials/shared/session_notices.html` with the two
  email notices; `partials/app/business_notices.html` holds the deletion and subscription notices.
  Each notice still shows only where the route resolved the person, as before.
- **Stylesheets.** The header and footer rules are in `surfaces/app.css`, so the marketing (other
  than the landing page), auth and founder layouts link the same set as the application.
  `_document.html`'s `stylesheets` block holds it and the landing page overrides it;
  `surfaces/auth.css` and `surfaces/founder.css` are created when one of them needs a rule of
  its own.
- **Log out** is one partial (`partials/shared/log_out.html`) in the application's and the
  founder's headers.
- **`base.html`** is extended by nothing. Until FE-7 confirms it unused (D-9) it builds its old
  chrome from the partials, so no second copy of the chrome remains, and marks its body
  `data-surface="legacy"`, which the contract tests refuse.
- **The landing page's skip link** (D-3) is `.mk-skip` in `surfaces/marketing.css`, the
  landing page linking no shared sheet.

### 4.7 As built in RD-1 (2026-12-27)

The redesign's step 1 replaced the frames FE-4 kept; §4.4 and §4.6 describe the ones before it.

- **Navigation** is data in `app/web/navigation.py`: the groups, the phone bar, each link's permission
  and the pages that mark it (C-120). `partials/app/header.html` and the new `phone_nav.html` read it
  through one `navigation(request)`; `nav.html` is gone.
- **`_document.html`** has blocks for the skip link, header, main and footer.
  `layouts/standalone.html` is new: a page with no session and no query, for an address that finds
  nothing and for a failure. `partials/auth/header.html` is the sign-in pages' own header.
- **Error pages** are in `templates/errors/` and chosen in `app/web/errors.py` (C-122). A script still
  gets JSON, and every status code is as before.
- **`components.css`** is RD-6b's component set. **`surfaces/legacy.css`** gives a page not yet
  redesigned its old spacing, inside `.legacy`: `NOT_REDESIGNED` in `tests/test_style_rules.py` lists
  those pages and only shrinks; RD-7 deletes the sheet.
- **`feedback.banner()`** writes the bars above a page, and `page_header()`, called as a block, takes
  the page's actions.

---

## 5. Component and macro architecture (Proposed)

### 5.1 Rules

- **Same markup first.** A macro first produces exactly the markup the page writes by hand today:
  the same classes, attributes and roles. Moving a page to macros therefore changes nothing on
  screen, and the visual redesign later changes one macro and one stylesheet instead of 80 pages.
- **Imports without context.** Use `{% import "components/forms.html" as forms %}`. Jinja caches
  these imports and still gives them the globals `csrf_field`, `can` and the filters. A macro that
  needs the request takes `request` as an argument. Imports `with context` are not cached, so they
  are avoided.
- **No access logic inside components** (principle 5). A money cell still sits inside the page's
  `{% if can(request, "inventory.view_costs") %}`.
- **Built in:**
  - accessibility: labels tied to inputs, `role="status"` or `role="alert"` on notices, text
    beside every status colour (UX-06), and 44 px targets through CSS (UX-03);
  - the security rules (principle 7);
  - no `style=""` and no `<script>`.
- **No speculative components.** A component exists only when at least one page uses it. Modals,
  tabs and toasts do not exist today and are not added here.
- **Documented in place.** A comment above each macro gives its parameters, the markup it
  produces and its accessibility notes. A test renders every macro.

### 5.2 Catalogue

| Module | Macros | Replaces | Uses today [RUN] |
|---|---|---|---|
| `actions` | `button(label, variant, size, type)`, `link_button(href, label, variant, size)`, `post_form(request, action, confirm=None)` (call block) | `.btn`, `.btn.secondary`, `.btn.small`, hand-written POST forms + CSRF + `data-confirm` | 203 buttons, 129 POST forms, 4 confirms |
| `forms` | `field(label, name, type, value, help, error, required, attrs)`, `select_field`, `textarea_field`, `checkbox`, `fieldset` | `.field` > `label` + control | 209 fields |
| `feedback` | `notice(kind, role)` (call block), `flash(message)`, `status_pill(status, label)`, `empty_state(text, action)` | `.notice.*`, the copied flash block, `.pill <status>` | 118 notices, 34 flash blocks, 49 pills |
| `data` | `data_table(caption)` (call block, `.table-wrap`), `stat(label, value)`, `definition_list(rows)` | `table` inside `.table-wrap`, `.stat` + `.stat-label` | 60 wraps, 53 stats |
| `structure` | `page_header(title, lede, back, actions)`, `card()` (call block), `section(title)` | `h1` + `.lede` + `&larr;` back link, `.card` | 62 page headings, 49 ledes, 20 back links, 185 cards |

Example (signatures only; not implemented):

```jinja
{% macro post_form(request, action, confirm=none, classes=none) -%}
<form method="post" action="{{ action }}"{{ {"data-confirm": confirm, "class": classes}|xmlattr }}>{{ csrf_field(request) }}
{{ caller() }}
</form>
{%- endmacro %}
```

As built in FE-5 (`app/web/templates/components/`, `tests/test_components.py`), 16 macros. Each
one is compared with markup a current page writes, and the parts of the catalogue that no page
writes today were left out under §5.1:
- `definition_list`: no page has a `<dl>`;
- `section`: there is no repeated section pattern, only one `<section>` in the application;
- the `caption` of `data_table`: no table has a `<caption>`;
- the `actions` of `page_header`: the buttons after a heading vary, so pages keep writing them;
- the `action` of `empty_state` and the `error` of `field`: no page writes either.

`page_header` takes `back_href` and `back_label` in place of one `back` argument, and writes the
arrow as `&larr;`. Twenty back links use the entity and thirteen use the character, so FE-6 lists
the thirteen as HTML differences with no pixel change.

The form tag above contains no `{% … %}`, so the existing CSRF test can read it (N-7).
`xmlattr` escapes the values and leaves out the ones that are `none`. The macro was rendered,
and the CSRF test's own pattern was applied to it; both checks passed [RUN].

---

## 6. CSS and design token organisation (Proposed)

### 6.1 Cascade layers and loading

Each stylesheet declares its layer, and `tokens/semantic.css` declares the order once:

```css
@layer reset, tokens, base, layout, components, surface, page, utilities;
```

Utilities come last, so they win without `!important`. Surface and page rules beat components
without specificity fights. Each layout links its files directly (5-7 `<link>` tags, no
`@import` chain). The HTML of every page shrinks by about 15.7 KB (N-5), and the CSS is cached
between pages. Cascade layers need browsers released since 2022 (Safari 15.4+); the
non-functional requirements name no browser baseline (D-7).

Found in FE-3 (2026-12-11): the files stay unlayered, in today's link order, until FE-4. Put into
these layers as they stand, three things would change, because a later layer beats a more
specific rule in an earlier one:
- the header's small buttons (Switch, Log out, Start free) would drop from 14 to 13 px:
  `.small` (utilities) would beat `header.site .btn` (surface);
- the brand name and the floor tiles would stop turning accent on hover: `.brand` and
  `.floor-task` (surface) would beat `a:hover` (base).

The order is also fixed by the first sheet that names a layer, so the statement goes in the first
sheet linked, `tokens/brand.css`, rather than `semantic.css`.

Done in FE-4 (2026-12-12): every rule sits in a layer (`base.css` in `reset` and `base`), the
order statement is in `tokens/brand.css`, and a test refuses a rule outside a layer. The three
findings are resolved with no visible change: the header's buttons no longer carry `small`
(`header.site .btn` sizes them), and `.brand:hover` and `.floor-task:hover` give the accent colour
`a:hover` gave them.

### 6.2 Token tiers

```
brand.css (primitives)      semantic.css (roles)              component use
--ink-900  #15140F    →     --color-text                  →   body, headings
--paper-100 #F5F2EB   →     --color-bg                    →   page background
--vermilion-600 #C24326 →   --color-accent                →   .btn, focus ring, brand mark
--font-sans "Inter"   →     --font-body / --font-display  →   body / h1-h3, figures
```

| Group | Semantic tokens (Proposed) | From today |
|---|---|---|
| Colour: text | `--color-text`, `--color-text-secondary`, `--color-text-muted`, `--color-text-on-accent` | `--ink`, `--ink-2`, `--muted`, `#FFF6F2` literal |
| Colour: surfaces | `--color-bg`, `--color-bg-alt`, `--color-surface`, `--color-surface-sunken`, `--color-surface-hover` | `--bg`/`--paper`, `--bone`, `--card`/`--white`, `--sunk`, `#FBF8F0` literal |
| Colour: lines | `--color-border`, `--color-border-subtle`, `--color-border-strong`, `--color-border-hover` | `--line`, `--line-soft`, `--line-dk`, `#CEC5B0` literal |
| Colour: brand | `--color-accent`, `--color-accent-hover`, `--color-accent-wash`, `--color-focus` | `--accent`, `--accent-dark` and the `#A9381F` literal, `--accent-wash` |
| Colour: status | `--color-success`, `--color-warning`, `--color-danger`, `--color-info`, each with `-wash` | `--green`, `--warn`, `--danger` (+ washes), dimension tints |
| Type | `--font-body`, `--font-display`, `--font-mono`; `--text-xs` … `--text-display`; `--leading-*`; `--tracking-label` | Inter / Inter Tight / IBM Plex Mono; the sizes in Phase 1 §5.3 |
| Space | `--space-1` … `--space-10` (4 px steps up to 64) | px literals (N-10) |
| Measure | `--measure-xs` 440, `--measure-sm` 620, `--measure-md` 680, `--measure-lg` 760, `--measure-xl` 860 px (FE-6 wave A: the founder's health table); `--container-app` 1280 (RD-1; 1180 before), `--container-marketing` 1680 px | inline `max-width` (N-10), `.wrap` |
| Shape | `--radius-sm`, `--radius-md`, `--radius-lg`, `--radius-pill`; `--border-width` | `--r-sm`, `--r`, `--r-lg`, `--r-pill`, `--r-chip`, `--r-panel` |
| Depth | `--shadow-sm`, `--shadow-md`, `--shadow-lg`; `--z-header`, `--z-overlay` | `--shadow*`, `--z-head` |
| Motion | `--duration-fast`, `-base`, `-reveal`, `-draw`; `--easing-standard`, `--easing-enter`; `--stagger`, `--reveal-distance` (C-124: the landing page's, whose rules sit in a `prefers-reduced-motion: no-preference` query) | literals |
| Control | `--control-height` (44 px on coarse pointers) | the UX-03 media rule |

Component tokens (for example `--btn-radius`) are added only when a component needs a value
that differs from its semantic default. Breakpoints cannot be custom properties inside media
queries, so they are documented constants in `semantic.css`: a phone is below 720 px, a tablet 720 to 1079
and a desktop from 1080 (RD-1). Pages not yet redesigned also keep 480, 760 and 1240 px.

### 6.3 Keeping the brand adjustable

- Literal colours and font families appear **only** in `tokens/brand.css`. From FE-3 a test fails
  on any `#hex`, `rgb(` or `font-family` value anywhere else in `static/css/`.
- Semantic tokens point at primitives. A new brand changes primitives and, if needed, the
  semantic mapping; components and pages are untouched.
- A surface can adjust roles, not raw values. For example
  `[data-surface="marketing"] { --text-display: clamp(…); }` keeps the landing page's larger
  type scale.
- Dark mode is not planned (the page declares `color-scheme: light`). The semantic tier would
  allow it later without touching components.
- The token values are written down so the separate email redesign can reuse them. Email clients
  need literal values, so emails are not linked to the stylesheet.

### 6.4 Naming

- **Keep the existing component classes** as the public vocabulary: `.btn`, `.card`, `.field`,
  `.notice`, `.pill`, `.stat`, `.table-wrap`, `.small`, `.muted`, `.lede`. There are more than
  1,000 uses, and the macros emit them.
- **New classes take a prefix by role:** `l-` for layout primitives (`l-stack`, `l-cluster`,
  `l-grid`, `l-measure-md`), `u-` for utilities, `mk-` for marketing-only classes.
- **Resolve the five collisions (R-04)** in the marketing stylesheet: `.pill` (the landing CTA),
  `.card`, `.small`, `.num` and `.wrap` become `mk-` classes. Only `landing.html` changes.
- **Undefined classes in use (R-06)** are either defined (`cols-2` restores the pricing grid's two
  columns, which is a visible fix) or dropped from markup if they style nothing. Each is listed in
  its wave's pull request.

### 6.5 Inline styles

The 507 page `style=""` attributes go wave by wave (FE-6). Spacing becomes `l-stack` (vertical
rhythm) and `l-cluster` (inline groups). Widths become `l-measure-*`. Colour becomes semantic
classes. What is left becomes a small set of `u-` utilities. A ratchet test pins the count at
507 in FE-1 and allows it only to fall, to zero by FE-7.

Wave A (2026-12-12) added the widths `l-measure-xs`, `-md`, `-lg` and `-xl` and `l-center`
(`layout.css`), and nine utilities on the space scale (`utilities.css`): `u-m-0`, `u-mt-0`,
`u-mb-0`, `u-mb-2`, `u-mb-3`, `u-my-5`, `u-my-10`, `u-pl-5` and `u-text-center`. Later waves
reuse these before adding any. Wave B (2026-12-12) added `u-mt-2`, `u-scroll-x`, `.grid.cols-2`
(R-06) and the landing page's `mk-at-*` and `mk-end` in `surfaces/marketing.css`. From wave C
a script maps each declaration to a class on the scales (ties round up; a `max-width` to the
nearest measure), and adds the utilities it uses; new scales in `tokens/semantic.css`:
`--measure-2xs` (320), `--column-sm` to `-xl` (140 to 260, a column's least width),
`--control-xs` to `-lg` (64 to 140, short controls) and `--text-md`, `-lg`, `-xl`, `-figure`.
A test fails on an `l-` or `u-` class a template uses and no stylesheet defines, read from
every quoted string, so a class passed to a macro counts too. After wave F no template outside
the emails writes a `style=""`, and FE-7 holds this at zero, along with `<style>` blocks and
literal colours (`tests/test_style_rules.py`).

### 6.6 Caching and CSP

- Stylesheets are linked through a content-versioned URL (BE-1), so a deploy can never pair new
  HTML with cached old CSS (N-6).
- CSP stays as it is throughout. `style-src 'self'` already admits the new files.
  `'unsafe-inline'` stays until no inline style remains. Removing it afterwards is a security
  configuration change for separate approval (FE-7, optional).

---

## 7. Migration strategy

### 7.1 Stages

| Stage | Goal | Touches | Visible change |
|---|---|---|---|
| FE-0 | Record the decision and the plan | `docs/` only | None |
| FE-1 | Safety net: parity harness, contract and ratchet tests, baseline | `tests/`, `pyproject.toml` marker (D-8) | None |
| FE-2 | Stylesheets out of templates, unchanged rules | `base.html`, `app/scan.html`, `static/css/`, two tests; BE-1 | None (0 changed pixels) |
| FE-3 | One token system; marketing CSS on shared tokens; collisions renamed | `static/css/`, `landing.html` class names | None (0 changed pixels) |
| FE-4 | Layouts, partials, separate navigation, `data-surface` | `layouts/`, `partials/`, the `extends` line of 79 pages, plus the landing page | Only D-2/D-3 items |
| FE-5 | Component library with render tests | `components/`, `tests/` | None (no page uses it yet) |
| FE-6 | Page migration in waves A-F: macros in, inline styles out | the wave's templates, `static/css/` | Spacing normalised to the scale, if D-5 allows; `cols-2` |
| FE-7 | Retire the legacy pieces; ratchets to zero | removals (D-9), tests, docs | None |

### 7.2 Dependencies

```mermaid
flowchart LR
  FE0["FE-0 decision recorded"] --> FE1["FE-1 safety net"]
  FE1 --> FE2["FE-2 stylesheets out"]
  BE1{{"BE-1 approved, or D-1 fallback"}} --> FE2
  FE2 --> FE3["FE-3 tokens"]
  FE2 --> FE4["FE-4 layouts"]
  FE1 --> FE5["FE-5 components"]
  FE3 --> FE6["FE-6 waves A-F"]
  FE4 --> FE6
  FE5 --> FE6
  FE6 --> FE7["FE-7 retire and tighten"]
```

- FE-3 and FE-4 both need FE-2. They could run in parallel, but running them one after the other
  (FE-3 first) keeps each review on one concern.
- FE-5 needs only FE-1, so it can be built alongside FE-2 to FE-4.
- Within FE-6 the waves are independent of each other once FE-3, FE-4 and FE-5 are merged.
- The order below goes from least risk to most.

### 7.3 Stage detail and acceptance criteria

**Every stage** must also meet the common gate in §7.6.

**FE-0: decision recorded.**
- Add the owner's decision as a new C-entry in PRODUCT_DECISIONS, quoted.
- Write ADR-0106, "Frontend architecture: layouts, components, tokens", and add it to the ADR
  index.
- Update TARGET_ARCHITECTURE §7 (where the design system lives).
- Add the stages as tasks (D-4).
- Link this plan and the Phase 1 audit from their indexes.
- Add an execution-log entry.

Acceptance:
- [ ] `python scripts/check_docs.py` reports 0 problems.
- [ ] Only files under `docs/` (and `CLAUDE.md` if the owner wants the rules there) change.

**FE-1: safety net.**
- `tests/test_ui_parity.py`, marker `parity`, deselected by default like `browser` (D-8):
  - builds the same fixture business as the browser check;
  - visits every GET page as Owner, Employee, anonymous visitor and founder;
  - saves normalised HTML (CSRF tokens, nonces and timestamps masked) and Playwright screenshots
    at 375 and 1280 px under `var/parity/<label>/`, which is ignored by Git;
  - compares the files with a baseline and reports changed pages, a DOM diff and a pixel count
    (Pillow);
  - uses only dependencies that are already installed.
- `tests/test_layout_contracts.py` in *record* mode: today every page extends `base.html`. The
  chrome each URL gets is recorded, including N-1 and N-2 as known.
- `tests/test_style_rules.py` ratchets:
  - page `style=""` ≤ 507;
  - `<style>` blocks in templates ≤ 2;
  - literal colours outside the template CSS at today's count.
- Founder pages join the HTML accessibility audit (N-8). Axe coverage for them is optional.

Acceptance:
- [ ] Two harness runs on the same commit report **zero** differences. This proves the
      normalisation is deterministic.
- [ ] Baseline captured from `main` and its commit recorded.
- [ ] Ratchets pass at the current counts.
- [ ] Nothing under `app/` changes.

**FE-2: stylesheets out of templates.**
- Move the `<style>` block of `base.html` into `static/css/` by layer, with the rules unchanged.
- Move the `<style>` block of `scan.html` into `pages/scan.css`.
- `base.html` links the files through BE-1.
- `test_accessibility.py`'s 44 px and focus-ring tests read `base.css`.
- `test_security_headers.py` also checks one `/static/css/` file.

Acceptance:
- [ ] Pixel parity: **0 changed pixels** on every page at both widths.
- [ ] HTML parity, apart from the `<style>` → `<link>` lines.
- [ ] Every HTML response is about 15.7 KB smaller.
- [ ] A changed CSS file changes its URL (BE-1 test).
- [ ] CSP unchanged.

**FE-3: one token system.**
- Create `brand.css` and `semantic.css`. Today's names (`--ink`, `--bg`, `--paper`, `--white`, …)
  become aliases of semantic tokens.
- Replace the literal colours inside rules with tokens.
- `landing.css` is copied into `surfaces/marketing.css` on the shared tokens. The landing page
  links tokens + marketing only, not the app's base or components yet.
- Rename the five colliding classes to `mk-`.
- Define the spacing and measure scales, but do not apply them yet.

Acceptance:
- [ ] 0 changed pixels on every page.
- [ ] No literal colour or font family outside `tokens/brand.css` (new test).
- [ ] Two stylesheets on one page no longer conflict: a test loads `components.css` and
      `marketing.css` together and finds no shared selector.

**FE-4: layouts and navigation.**
- Create `_document.html`, the four layouts and the partials (§4.4).
- Make the app nav a single list of href, label and permission, with the same order, labels and
  checks.
- Give marketing its own nav partial.
- Add `data-surface`.
- Point each page's `extends` line at its layout. 79 pages extend `base.html` today; the landing
  page, standalone today, starts to extend the marketing layout. The two `app/_*.html` partials
  still extend nothing.
- `base.html` stays in place, unused.
- Move the stylesheets into their cascade layers (§6.1), resolving FE-3's three findings so that
  nothing changes (proposed): the header's buttons drop `small`, since the header rule sizes them,
  and the brand name's and floor tiles' accent hover become rules of their own.
- Contract tests switch from *record* to *enforce*:
  - each folder extends its layout;
  - nothing extends `base.html`;
  - layouts include only their own partials;
  - every response's `data-surface` matches its URL area.

Acceptance:
- [ ] HTML parity on every page, except the added `data-surface` attribute and the D-2/D-3
      differences approved.
- [ ] HTML accessibility audit and axe green.
- [ ] Every copy-reading test passes **unmodified**.

**FE-5: component library.**
- Build the `components/` modules (§5.2), with a render test for every macro:
  - the exact markup it produces;
  - accessibility attributes;
  - CSRF in `post_form`;
  - no `style=""` and no `<script>`.
- A test renders a gallery of all components to `var/components.html` for review. This adds no
  route.

Acceptance:
- [ ] Every macro is rendered by a test.
- [ ] Each macro's markup matches the hand-written markup it replaces in at least one current
      page, character for character after whitespace normalisation.
- [ ] No page changes yet.

**FE-6: page migration in waves.**
- Per page:
  - hand-written markup becomes macros;
  - `style=""` becomes layout primitives, measure classes or utilities;
  - flash blocks become `feedback.flash(message)`;
  - words, permission checks, form fields, form actions and scripts stay exactly as they are.
- Order and size [RUN]:

| Wave | Templates | Files | Lines | `style=""` | POST forms | Why this order |
|---|---|---|---|---|---|---|
| A | `auth/*`, `founder/*` | 12 | 310 | 38 | 12 | Small; exercises `auth` and `founder` layouts and the form macros |
| B | `marketing/*` | 6 | 584 | 20 | 1 | Landing moves onto shared base and components; collisions already gone; `cols-2` fixed |
| C | Settings and administration (settings, business and alert settings, two-step, deletion, locations, sales source, team, connection, sync history, mappings, exports, audit, subscription, billing success, 402 page) | 18 | 995 | 98 | 29 | Owner-only, form-heavy, few Employee paths |
| D | Catalog, products and recipes (catalog, item form and detail, categories, import, quick add, item recipes, products, product form, recipes, adjust, history) | 16 | 1,167 | 114 | 30 | Dense forms and tables; cost gating |
| E | Floor and stock operations (floor, counts, opening count, expiring, batch, waste, waste log, production, receiving, invoice review, deliveries, scan, usage, daily sales, sales import) | 18 | 1,953 | 136 | 37 | Employee-critical, mobile-first (UX-02, UX-03); scanner and invoice-review scripts |
| F | Dashboard and reports (dashboard, `_sales_status`, `_health_block`, exceptions, reorder, suppliers, reports, report, valuation, health, promotions) | 12 | 1,090 | 88 | 16 | Money gating everywhere; the dashboard is the most-read page |

Acceptance, per wave:
- [ ] The wave's templates have **0** `style=""` attributes and the ratchet drops by that number.
- [ ] HTML parity, apart from the class and markup changes in the wave's list.
- [ ] Every screenshot difference is listed in the pull request with before and after images, and
      approved under D-5.
- [ ] Employee pages checked at 375 px.
- [ ] Copy-reading tests pass unmodified.
- [ ] Wave E only: the scanner checked by hand on a phone camera (count, receive, link, read a
      date) and the invoice-review reload checked by hand, both recorded in the execution log.

**FE-7: retire and tighten** (each removal confirmed under D-9).
- Remove `base.html`, `landing.css`, the legacy token aliases, the snack-box pill rules,
  `.is-disabled` and `_health_block.html` (if its use is not confirmed).
- Point the `/static/landing.css` header test at a current file.
- Set the ratchets to zero:
  - no `style=""`;
  - no `<style>` blocks;
  - no literal colours outside `brand.css`.
- Update TARGET_ARCHITECTURE §7 and add frontend rules to `CLAUDE.md`.
- Optional, each approved separately:
  - drop `'unsafe-inline'` from `style-src`;
  - BE-2;
  - self-hosted fonts (R-18; done 2026-12-24, ADR-0111).

Acceptance:
- [ ] The final parity report against the FE-1 baseline lists only approved differences.
- [ ] The full suite and axe are green.
- [ ] The docs checker passes.

### 7.4 Parity harness

The harness is how the "no visible change" claims are proven instead of assumed. It runs the
baseline commit and the candidate one after the other on the same machine, so data and IDs match.
It masks values that legitimately differ:
- CSRF tokens and nonces;
- instants in the `local` format;
- relative times.

Because nothing freezes the clock (that would need a new dependency), a difference that is left
over goes into the review, image by image, rather than being ignored.

As built in FE-1 (`tests/parity.py`, `tests/test_ui_parity.py`):
- HTML-only masks also cover the per-form `token` field, a CSRF token repeated inside a script
  (the scanner's) and the drawn two-step QR code; visible masks also cover a new two-step setup
  key. Visible masks are applied in the page before each screenshot, and the QR code is painted
  over.
- Chromium runs with software rasterising on one thread, without LCD text or font hinting, and
  the mouse is moved off the page before each screenshot. Without these, two runs of the same
  commit differed by 1 to 7 levels of colour on antialiased edges and by one hover state.
- Web fonts are blocked, so both captures use the same fallback font.
- Two captures of `346b997` (127 pages, 381 files) report zero differences.

### 7.5 Rollback

Each stage, and each wave within FE-6, is one pull request. No stage changes data, a schema or a
route, so a revert restores the previous state completely. Versioned stylesheet URLs (BE-1) make
browsers fetch the CSS that matches the reverted HTML.

### 7.6 Common gate (every stage)

- [ ] One stage, or one wave, per pull request. CI green: docs, SQLite, PostgreSQL 16, ruff,
      mypy, pip-audit, axe, Docker.
- [ ] The diff touches only `app/web/templates/`, `app/web/static/`, `tests/`, `docs/`, plus the
      items approved under BE-n or D-8.
- [ ] No route, service, model, migration, permission key or context key changes.
- [ ] The parity report is attached to the pull request; the copy-reading tests pass unmodified.
- [ ] An execution-log entry; a new OPEN decision if anything unplanned needs the owner.

---

## 8. Tests: preserve, update, add

### 8.1 Preserve unchanged (the contract the migration must keep)

| Test | Guards | Note |
|---|---|---|
| `tests/test_sessions.py::test_every_form_that_posts_carries_the_token` | CSRF on every POST form | Constrains macro form tags (N-7) |
| `tests/test_security_headers.py` (nonce, inline handlers, `javascript:`, `PublicSettings`, headers) | CSP and template secrets | New templates are scanned automatically |
| `tests/test_brand.py` | No earlier product name | Scans every template, including the new folders |
| `tests/test_entitlements.py::test_no_plan_price_is_written_in_the_product` | No prices outside marketing | `components/` and `layouts/` must stay price-free |
| `tests/test_snack_box_removed.py` | Removed module stays removed | |
| `tests/test_accessibility.py` page audits (Owner ≥ 40 pages, Employee ≥ 10) | Language, one `h1`, labels, names | Run at every stage |
| `tests/test_browser_accessibility.py` (axe, `-m browser`) | WCAG 2.1 AA as rendered (UX-01) | Run at every stage |
| `tests/test_isolation.py`, `tests/test_permissions.py` | Tenancy and access | No route changes |
| The copy-reading tests (389 lines in 74 files, R-11) | Words and flows | Must pass **unmodified**; a needed edit means the copy changed |
| `tests/test_dashboard_core.py:258`, `tests/test_adjustments.py:162` | Exact pill and muted markup | Kept green because macros produce the same markup |

### 8.2 Update deliberately

| Test | Stage | Change | Why |
|---|---|---|---|
| `test_accessibility.py::test_touch_screens_get_44px_controls` | FE-2 | Read `static/css/base.css`, not `base.html` | The CSS moves |
| `test_accessibility.py::test_fields_show_where_the_keyboard_is` | FE-2 | Same | The CSS moves |
| `test_accessibility.py::test_messages_after_an_action_are_announced` | FE-5 | Also render `feedback.flash()` and assert its role | Once pages call the macro, the text scan would pass with nothing to check |
| `test_security_headers.py::test_public_responses_carry_the_headers` | FE-2, FE-7 | Add a `/static/css/` path; replace `/static/landing.css` when it is removed | The file set changes |

### 8.3 Add

| Test | Stage | Checks |
|---|---|---|
| `tests/test_ui_parity.py` (marker `parity`) | FE-1 | HTML and pixel parity against a baseline (§7.4) |
| `tests/test_layout_contracts.py` | FE-1 record, FE-4 enforce | Extends rules per folder; dependency rules (§3.3); `data-surface` per URL area; nothing extends `base.html` |
| `tests/test_style_rules.py` | FE-1, tightened each wave | Ratchets on `style=""`, `<style>`, literal colours and font families; no selector shared between surfaces |
| `tests/test_components.py` | FE-5 | Each macro's markup, accessibility attributes, CSRF, no style and no script |
| An `asset_url` test | FE-2 | Versioned URL changes with content; a missing file fails loudly |
| Founder pages in the HTML accessibility audit | FE-1 | Closes N-8 |

---

## 9. Backend touch points (approved separately)

| # | Change | Why it is unavoidable | Size | Alternative |
|---|---|---|---|---|
| **BE-1** (needed by FE-2) | `asset_url(path)` Jinja global in `app/web/templating.py`: `/static/<path>?v=<12 hex of the file's SHA-256>`, computed once per process; unknown path raises | Extracting the CSS creates the stale-pairing risk of N-6; inline CSS never had it | ~15 lines + 1 test; no route, model or behaviour change | D-1: hand-written `?v=` values in `_document.html`, with a test that fails until they match the files' hashes |
| BE-2 (optional, FE-7) | `Cache-Control: public, max-age=31536000, immutable` on versioned `/static` responses | Performance only | A few lines in `app/main.py` or `app/web/headers.py` | Leave as is: revalidation by `ETag` |

No other Python change is needed:
- page paths stay where they are;
- context keys keep their names;
- the 402 handler and the founder route keep passing what they pass today;
- the layouts adapt to them (§4.3).

---

## 10. Risks and mitigations

| Risk | Mitigation |
|---|---|
| A structural stage changes what people see without anyone noticing | Stages up to FE-5 are gated on 0 changed pixels and HTML parity (§7.4) |
| Template-scanning tests pass trivially once markup moves into macros | §8.2 turns them into render checks of the macros |
| A macro's form tag breaks the CSRF scan (N-7) | Form tags contain no `{% %}`; `post_form` has a unit test |
| Browsers pair new HTML with old CSS after a deploy (N-6) | BE-1 versioned URLs |
| Conflicts with T4.12 and T4.13, which are editing the same templates now | D-6: template stages start after they complete (C-88: once their template edits are merged) |
| More stylesheet requests | 5-7 cached files over HTTP/2, against about 15.7 KB less HTML per page; imports without context keep Jinja's import cache |
| Cascade layers unsupported in an old browser | D-7 baseline; without layers the files still apply in link order |
| Status pills built from data (`pill {{ status }}`) hide class uses | The status vocabulary is kept in `status_pill`; the parity harness covers rendered states |
| The migration drifts into a redesign | No word changes, no new components without a page using them, visible changes only through D-n |
| Founder pages regress unseen (N-8) | Added to the audit in FE-1 |
| Emails drift further from the web palette | Out of scope by decision; token values documented for the email work |

---

## 11. Decisions for the owner

| # | Decision | Recommendation |
|---|---|---|
| D-1 | Approve **BE-1** (`asset_url` in `app/web/templating.py`), or use hand-maintained version strings guarded by a test | BE-1: it removes a manual step that is easy to forget |
| D-2 | In FE-4, give the 402 page the app chrome (N-1) and the founder tenant page founder chrome without the viewed business's banners (N-2) | Yes: both are current defects of the implicit contract |
| D-3 | Add a skip link to the landing page (N-3) | Yes: hidden until focused, WCAG 2.4.1 |
| D-4 | Track FE-0 to FE-7 as tasks in a separate track outside the R1 launch gate (not in T4.17's dependencies); the owner names the IDs | Yes: the launch should not wait on it |
| D-5 | From FE-6, allow spacing to normalise to the token scale (small, reviewed screenshot differences), or require pixel parity to the end | Allow, reviewed per wave: exact copies of today's ad-hoc values would make tokens for them |
| D-6 | Start FE-0, FE-1 and FE-5 now; start FE-2 to FE-4 and FE-6 after T4.12 and T4.13 complete | Yes |
| D-7 | Browser baseline: current browsers released since 2022 (Safari 15.4+) | Confirm or name another; the requirements state none |
| D-8 | Register a `parity` pytest marker in `pyproject.toml`, deselected by default (a configuration change) | Yes |
| D-9 | In FE-7, remove `base.html`, `landing.css`, the dead snack-box pill CSS, `.is-disabled`, and `_health_block.html` unless it has a planned use | Confirm each at the time |
| D-10 | `/pricing` stays a marketing page with its signed-in behaviour (N-9); whether the plan chooser moves into the app belongs to the redesign and hosting decisions | No action in this plan |

---

**Approved 2026-12-09** (C-81), with these clarifications from the owner:
- D-9: a legacy asset is removed only after confirming it has no remaining reference and no planned
  use.
- D-10: `/pricing` stays on the marketing surface; its subscription and plan-chooser behaviour
  does not change.
- FE-0, FE-1 and FE-5 may begin now. (Completed 2026-12-11, merged with PR #73.)
- FE-2, FE-3, FE-4 and FE-6 wait until T4.12 and T4.13 are complete. Amended 2026-12-11 (C-88,
  PD-82): complete here means T4.12's template edits merged and T4.13's screen-reader pass done
  with its fixes merged (T4.13 completed 2026-12-11 without the pass, which moved after launch,
  C-91; the wait is now T4.12's alone; T4.12's template edits merged 2026-12-11, so FE-2 is ready; FE-2 and FE-3 completed 2026-12-11; FE-4 ready 2026-12-12, PD-77 decided as C-93; FE-4 completed 2026-12-12), so that the redesign can come before the first customer. The visual
  redesign itself goes on now, from a brief the owner approves, as tasks after FE-6 and FE-7 (C-92); the first
  customer is onboarded only once it is merged, and the production environment comes last
  (C-89, PD-83).
- FE-7 happens only after the migration is complete and the legacy references are verified. It
  comes right after FE-6 and before the redesign's step 1 (C-92, 2026-12-11).
- Every stage stays independently reviewable and reversible.
- No existing test is weakened to make the migration pass.
- Authentication, permissions, CSRF, financial calculations, form behaviour and business logic are
  preserved.
- No visual redesign during the structural stages.
- Nothing is committed without the owner's approval.

## 12. Documentation to update on approval (FE-0)

- `docs/product/PRODUCT_DECISIONS.md`: a new C-entry with the owner's decision, quoted.
- `docs/adr/0106-…md` and the ADR index: the frontend architecture (layouts, components, tokens,
  stylesheets, versioned assets); it extends ADR-0007 and replaces nothing.
- `docs/roadmap/TARGET_ARCHITECTURE.md` §7: the design system lives in
  `app/web/static/css/` and `app/web/templates/{layouts,partials,components}/`.
- `docs/roadmap/DEVELOPMENT_TASK_BREAKDOWN.md` and `MASTER_DEVELOPMENT_ROADMAP.md`: the track
  (D-4), consistent with each other.
- `docs/roadmap/README.md` and `docs/audit/README.md`: link this plan and the Phase 1 audit.
- `docs/EXECUTION-LOG.md`: the planning entry.
- `CLAUDE.md` (FE-7): frontend rules. Pages extend one layout; components carry no access logic;
  literal colours only in `brand.css`; no `style=""`.
