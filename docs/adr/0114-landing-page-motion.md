# ADR-0114: The landing page's motion is an addition of our own: CSS and one script, no library

- **Status:** Accepted, 2026-12-27 (owner: "Approve, keep layout")
- **Decision ID:** none ([C-124](../product/PRODUCT_DECISIONS.md))
- **Tasks:** none of its own; it changes what RD-6 has left to do

## Context

The owner asked for motion on the landing page that enhances the approved design and never changes
it, and approved a proposal of 19 animations (C-124). The page is Jinja and plain CSS: no framework,
no build step, no images. Its "screenshots" are real HTML, so their figures can change. The site's
content policy allows scripts from its own origin only, and a page loads nothing from another host
(ADR-0111). DESIGN_HANDOFF §2.6 allows motion on the marketing site under
`prefers-reduced-motion: no-preference`, and none in the application.

## Decision

`static/css/surfaces/landing-motion.css` holds every duration, delay and curve;
`static/js/landing-motion.js` only decides when a part of the page plays. Both are linked by the
landing page alone. The motion says how a part arrives, never where it ends: a part that has finished
carries no state, and the page is then the still page to the pixel.

- **A label in the page, a state in the browser.** `data-motion` names what a part does. The script
  gives it `data-state="armed"` while it is out of sight, `"play"` when enough of it is in view, and
  nothing once its animations end.
- **Figures that change** keep their earlier values in the page, beside the real one
  (`data-before="18.8 L|18.6 L"`). Each `tick` animation in the stylesheet moves the figure on by one,
  so the timing is in one file, and a figure always ends on the page's own.
- **The script is not deferred.** It runs in the head, before the first paint, so nothing is shown and
  then hidden. If the page was painted first, what is on screen is left alone.
- **Tokens:** `--duration-*`, `--easing-*`, `--stagger` and `--reveal-distance` in
  `tokens/semantic.css`.

## Alternatives considered

- **GSAP:** made for long timelines tied to scrolling. The longest scene here is 3.4 seconds and plays
  on its own, so it would be a dependency for what the browser already does.
- **Lottie:** there is no vector artwork to play.
- **The browser's scroll-driven animations** (`animation-timeline: view()`): they follow the scrollbar
  back and forth, while a demonstration should play once at its own pace.
- **CSS that hides, and a script that shows:** a script that failed to load would leave the page empty.

## Consequences

- Built 2026-12-27. The page is whole without the script, without motion, and on paper.
- `tests/test_browser_motion.py` (`-m browser`, in CI) plays the page at six widths and compares it
  with the still page to the pixel. It also holds that nothing moves for more than five seconds after
  the last part starts, the layout does not shift, the keyboard never lands on something hidden, and
  axe finds nothing. `tests/test_landing_motion.py` holds what the files show: every rule inside the
  media query, nothing that repeats, no price animated, no motion on another page.
- The other browser tests open pages with reduced motion, so they judge a page that stands still.
- A new part takes one of the `data-motion` kinds. A figure on a demonstration is changed in the page,
  with its earlier values beside it.
- A price is never counted up to.
