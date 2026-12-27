# ADR-0106: Frontend structure: four layouts, a macro library and one token system, still server-rendered

- **Status:** Accepted, 2026-12-09 (owner: "I approve FRONTEND_ARCHITECTURE_PLAN.md and all recommended decisions D-1 through D-10", recorded as C-80 and C-81 in [PRODUCT_DECISIONS](../product/PRODUCT_DECISIONS.md))
- **Decision ID:** none (follows C-80; extends [ADR-0007](0007-server-rendered-pages-with-htmx.md), replaces nothing)
- **Tasks:** Track F, FE-0 to FE-7 ([plan](../roadmap/FRONTEND_ARCHITECTURE_PLAN.md))

## Context

The [UI redesign audit](../audit/UI_REDESIGN_REPOSITORY_AUDIT.md) found the frontend tangled
in a way that blocks a redesign:
- **One layout for everything.** `base.html` serves the application, sign-in, the founder
  console and five of the six public pages. It chooses its chrome by whether the route put a
  business (`tenant`) in the context. This implicit contract gives the "Not on your plan" page
  the public header and the founder's business page the application header.
- **Stylesheets inside templates.** The app's whole stylesheet (15.7 KB) sits inside
  `base.html` and is sent with every page. The landing page has its own stylesheet, with
  different token names and five class names that clash.
- **Hand-written markup.** There is no shared component, so tables, forms, cards and notices
  are written out in each page, with 507 inline `style=""` attributes.

The owner decided to keep server-rendered FastAPI + Jinja (C-80): no SPA framework, no separate
frontend application, no JSON API for existing workflows. The plan and its ten decisions were
approved (C-81).

## Decision

The frontend is restructured inside `app/web/` in stages FE-0 to FE-7, without changing routes,
services, models, permissions or behaviour:

- **Layouts.** Every page extends exactly one of four layouts under `templates/layouts/`
  (`marketing`, `auth`, `app`, `founder`). Each layout builds on `_document.html`, includes only
  its own `partials/`, states the context it reads, and marks the body with `data-surface`.
  Page templates keep their paths (`app/`, `auth/`, `marketing/`, `founder/`), because routes
  name them.
- **Components.** Jinja macros in `templates/components/`, imported without context. They first
  produce today's markup exactly. They carry no access logic, no `<script>` and no `style=""`.
- **Stylesheets.** Files under `static/css/`, in the cascade layers
  `reset, tokens, base, layout, components, surface, page, utilities`. No build step and no new
  dependency. Each file is linked through `asset_url()`, a URL versioned by the file's content
  (BE-1).
- **Tokens.** Literal colours and font families only in `tokens/brand.css`; everything else uses
  the semantic tokens in `tokens/semantic.css`.
- **Proof.** Structural stages are proven by an HTML and pixel parity harness (marker `parity`).
  Visible changes come only through approved decisions (C-81, D-2, D-3, D-5).

## Alternatives considered

- **A separate frontend project (SPA or SSR framework).** It would need a JSON API for about
  180 application routes, a second toolchain, and CSRF, permission and cost filtering rebuilt on
  the client. The owner declined it (C-80).
- **A CSS framework or a frontend build step (Node, a preprocessor).** These are new
  dependencies, ruled out by TARGET_ARCHITECTURE §7 and C-80. Custom properties and cascade
  layers do what is needed in plain CSS.
- **Moving the page templates into new folders.** This would change the template names in
  41 Python modules: a backend change for no gain.
- **Choosing the layout from a context flag set by each route.** This keeps the contract
  implicit and needs a route change. Template inheritance makes it explicit with no Python change.

## Consequences

- New code: a page extends one layout of its own area; a component never calls `can()` or reads
  `request.state`; a POST form tag in a macro contains no `{% %}` (the CSRF template test reads
  it); colours and fonts are added to `brand.css` and used through semantic tokens.
- Tests enforce it as the stages land:
  - layout contracts and style ratchets from FE-1;
  - component render tests from FE-5;
  - parity reports attached to each structural pull request.
- ADR-0007 still governs interactivity: HTMX remains allowed for floor screens and is not
  adopted here.
- The marketing layout reads no session state, so where the site is hosted stays a separate
  decision. The exception, kept for parity, is the email-verification notice on `/pricing`, the
  one signed-in-aware marketing page.
- Transactional emails keep their own inline styles; their redesign is a separate decision.
- **Status:**
  - FE-0 recorded 2026-12-09.
  - FE-0, FE-1 and FE-5 completed 2026-12-11 (merged with PR #73).
  - FE-2, FE-3, FE-4 and FE-6 wait for T4.12 and T4.13: for T4.12 its template edits merged,
    for T4.13 the screen-reader pass done with its fixes merged (C-88, 2026-12-11). T4.13 was
    completed without the pass, which moved after launch (C-91, 2026-12-11): the wait is T4.12's.
    T4.12's template edits merged 2026-12-11: FE-2 may start.
  - FE-2 completed 2026-12-11: the stylesheets are files in `app/web/static/css/`, linked
    through `asset_url()` (BE-1), with 0 changed pixels.
  - FE-3 completed 2026-12-11: literal colours and font families only in `tokens/brand.css`,
    roles in `tokens/semantic.css`; the landing page on `surfaces/marketing.css`, its five
    colliding classes renamed `mk-`; 0 changed pixels. The files join their cascade layers in
    FE-4: as they stand, layering would change three rules' winner (plan §6.1).
  - FE-4 ready 2026-12-12: the founder header goes on all four founder pages (C-93, PD-77).
  - FE-4 completed 2026-12-12: each page extends its area's layout, the chrome is in partials,
    the application's navigation is one list, and the stylesheets are in their cascade layers.
    Its visible differences are D-2, D-3 and C-93 alone.
  - FE-6 waves A to F, 2026-12-12: every page is on the components, and no template outside the
    emails writes a `style=""`. Widths, spacing and type sizes moved to the token scales (D-5),
    and each wave's differences are listed for the owner in the execution log. Wave E's two
    manual checks are the owner's.
  - FE-7, 2026-12-12, on FE-6's branches: the legacy pieces are gone (D-9), and the style rules
    are at zero.
  - The visual redesign follows FE-6 and FE-7 (C-92), from a brief the owner approves, on these layouts,
    components and tokens, and is merged before the first customer is onboarded (C-89).
  - FE-7 comes only after the migration, once the legacy references are verified, and before the
    redesign's step 1 (C-92).
  - RD-1, 2026-12-27: the redesign's first step, on these layouts, components and tokens. What it
    added is in the plan's §4.7.
