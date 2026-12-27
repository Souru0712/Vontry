/* Motion on the landing page (C-124, ADR-0114). The page is complete without this file: it only
   hides a part that is still out of sight, and shows it again when the visitor reaches it.
   A part has a state while it takes part in the motion, and none once it is finished:
     data-state="armed"  waiting, not visible yet
     data-state="play"   arriving; css/surfaces/landing-motion.css holds every duration and delay
   It loads in the head without `defer`, so nothing is painted first and then hidden. */
(() => {
  "use strict";
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  if (calm.matches || !("IntersectionObserver" in window) || !document.getAnimations) return;
  const root = document.documentElement;
  root.classList.add("motion");

  // How much of a part must be in view before it plays. A demonstration waits for more of itself.
  const SHARE = { stock: 0.35, note: 0.35, loop: 0.35 };
  const STEPS = Array.from({ length: 21 }, (_, i) => i / 20);

  // What arrives together: the part itself, its children, or both. On a phone the children of a
  // row are stacked, so each one waits to be reached.
  const ROWS = new Set(["line", "loop", "frame", "cards"]);
  const unitsOf = (part, phone) => {
    const kind = part.dataset.motion;
    const children = [...part.children].filter((child) => !child.dataset.motion);
    if (kind === "group" || (phone && ROWS.has(kind))) return children;
    if (kind === "line" || kind === "cards") return children;
    if (kind === "loop" || kind === "frame") return [part, ...children];
    return [part];
  };

  // Figures that change: data-before holds what an element read earlier ("18.8 L|18.6 L"), and each
  // `tick` animation the stylesheet gives it moves it on by one, ending on the page's own figure.
  const figures = new Map();
  const rewind = (unit) => {
    for (const figure of unit.querySelectorAll("[data-before]")) {
      const before = figure.dataset.before.split("|");
      const ticks = figure.getAnimations().filter((a) => a.animationName === "tick");
      if (ticks.length !== before.length) continue; // no counting here (a phone)
      figures.set(figure, [...before.slice(1), figure.textContent]);
      figure.textContent = before[0];
    }
  };
  document.addEventListener("animationstart", (event) => {
    const left = event.animationName === "tick" && figures.get(event.target);
    if (left && left.length) event.target.textContent = left.shift();
  });

  // The delivery note's two notes open where they stand: until each does, the lines below it sit
  // higher up, so the page keeps its layout and nothing leaves a gap.
  const makeRoom = (note) => {
    const enter = getComputedStyle(root).getPropertyValue("--easing-enter").trim();
    for (const opening of note.querySelectorAll(".callout, .flag")) {
      const { effect } = opening.getAnimations()[0];
      const { delay, duration } = effect.getTiming();
      const room = opening.nextElementSibling.offsetTop - opening.offsetTop
        + parseFloat(getComputedStyle(opening).marginTop);
      for (let line = opening.nextElementSibling; line; line = line.nextElementSibling) {
        line.animate([{ transform: `translateY(${-room}px)`, easing: enter }, { transform: "none" }],
          { delay, duration, fill: "backwards", composite: "add" });
      }
    }
  };

  const settle = (unit) => {
    unit.removeAttribute("data-state");
    for (const [figure, left] of figures) {
      if (!unit.contains(figure)) continue;
      if (left.length) figure.textContent = left[left.length - 1];
      figures.delete(figure);
    }
  };

  const play = (unit) => {
    if (unit.dataset.state !== "armed") return;
    unit.dataset.state = "play";
    rewind(unit);
    if (unit.dataset.motion === "note") makeRoom(unit);
    const running = unit.getAnimations({ subtree: true });
    Promise.allSettled(running.map((a) => a.finished)).then(() => settle(unit));
  };

  const waiting = new Map(); // what is watched -> the units it starts
  const watcher = new IntersectionObserver((entries) => {
    for (const { target, isIntersecting, intersectionRect, boundingClientRect } of entries) {
      const part = target.closest("[data-motion]");
      const share = SHARE[part.dataset.motion] || 0.25;
      const enough = share * Math.min(boundingClientRect.height, innerHeight);
      if (!isIntersecting || intersectionRect.height < enough) continue;
      watcher.unobserve(target);
      waiting.get(target).forEach(play);
      waiting.delete(target);
    }
  }, { threshold: STEPS });

  const start = () => {
    const phone = matchMedia("(max-width: 760px)").matches;
    const painted = performance.getEntriesByType("paint").length > 0;
    for (const part of document.querySelectorAll("[data-motion]")) {
      // Already seen, on a slow connection: leave it as it is rather than hide it again.
      if (painted && part.getBoundingClientRect().top < innerHeight) continue;
      const units = unitsOf(part, phone);
      const alone = phone && ROWS.has(part.dataset.motion);
      for (const unit of units) unit.dataset.state = "armed";
      for (const seen of alone ? units : [part]) {
        waiting.set(seen, alone ? [seen] : units);
        watcher.observe(seen);
      }
    }
  };

  // The header's link to the section that crosses the middle of the screen is the current one.
  const links = new Map();
  const reader = new IntersectionObserver((entries) => {
    for (const { target, isIntersecting } of entries) {
      if (isIntersecting) links.get(target).setAttribute("aria-current", "location");
      else links.get(target).removeAttribute("aria-current");
    }
  }, { rootMargin: "-50% 0px -50% 0px" });
  const follow = () => {
    for (const link of document.querySelectorAll('.site-nav a[href^="#"]')) {
      const section = document.querySelector(link.hash);
      links.set(section, link);
      reader.observe(section);
    }
  };

  const settleAll = () => document.querySelectorAll("[data-state]").forEach(settle);
  document.addEventListener("DOMContentLoaded", () => { start(); follow(); });
  // The keyboard never lands on something that cannot be seen.
  document.addEventListener("focusin", (event) => {
    const unit = event.target.closest("[data-state]");
    if (unit) settle(unit);
  });
  calm.addEventListener("change", () => {
    if (!calm.matches) return;
    watcher.disconnect();
    reader.disconnect();
    links.forEach((link) => link.removeAttribute("aria-current"));
    root.classList.remove("motion");
    settleAll();
  });
})();
