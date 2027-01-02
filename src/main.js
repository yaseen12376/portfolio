/**
 * Entry point.
 *
 * Boot order matters: content is rendered from data before any ScrollTrigger is
 * created, so triggers measure real layout rather than empty containers.
 *
 * This file is the page itself, and what it needs to be read. He, and all else
 * that comes to live in it, is in a second one (rest.js), asked for at once and
 * started as soon as it is there, before the curtain goes up.
 *
 * All breakpoint and reduced-motion gating goes through gsap.matchMedia(),
 * which reverts every tween and trigger created inside its callback when the
 * query stops matching.
 */
import '@fontsource-variable/geist';
import '@fontsource-variable/geist-mono';
import '@fontsource-variable/big-shoulders-display';
import './print.css';
// (Every section's styles are the page's, whichever file its script is in: in this order, as they override each other.)
import './styles/work-layers.css';
import './styles/hero-layers.css';
import './styles/about-layers.css';
import './styles/hall-dawn.css';
import './styles/shelf-layers.css';
import './styles/toolkit-layers.css';
import './styles/experience-layers.css';
import './styles/stage-light.css';
import './styles/contact-layers.css';

import { gsap, ScrollTrigger, revealSectionHeadings } from './core/motion.js';
import { detectTier, prefersReducedMotion } from './core/device.js';
import { ahead } from './core/line.js';
import { initSmoothScroll, setSmoothScroll, bindFocusScroll, getLenis, keepPlace } from './core/smooth-scroll.js';
import { isReducedMotion, onMotionChange } from './core/motion-pref.js';
import { initSignals, state as signals, on as onSignal, emit as emitSignal } from './core/signals.js';
import { resetMode3d } from './three/gate.js';
import { icons, brandIcons } from './core/util.js';

import { initNav } from './ui/nav.js';
import { initPreloader } from './ui/preloader.js';
import { initMagnetic } from './ui/magnetic.js';
import { initMotionSwitch } from './ui/motion-switch.js';

import { playHeroIntro } from './sections/hero-intro.js';
import { renderProjects, initProjects } from './sections/projects.js';
import { renderAbout, initAbout } from './sections/about.js';
import { renderSkills, initSkills } from './sections/skills.js';
import { renderExperience, initExperience } from './sections/experience.js';
import { initContact } from './sections/contact.js';

// (A page without it is still a page: nothing below waits for it in vain.)
const LATE_MS = 5000; // how long the curtain and the hero's words wait for it
const rest = import('./rest.js').catch((e) => void console.warn('[rest]', e));

/** Static markup marks icon slots with data-icon / data-brand. */
function hydrateIcons(root = document) {
  root.querySelectorAll('[data-icon]').forEach((el) => {
    if (!el.firstElementChild) el.innerHTML = icons[el.dataset.icon] ?? '';
  });
  root.querySelectorAll('[data-brand]').forEach((el) => {
    if (!el.firstElementChild) el.innerHTML = brandIcons[el.dataset.brand] ?? '';
  });
}

/**
 * The résumé PDF is generated from this site's data (npm run gen:resume) and
 * committed. Until public/resume.pdf exists every link to it would 404, so
 * they are hidden. `__HAS_RESUME__` is set by vite.config.js from the
 * filesystem when the server or build starts.
 */
function gateResume() {
  if (__HAS_RESUME__) return;
  document.querySelectorAll('[data-resume]').forEach((el) => {
    el.hidden = true;
  });
  // The hero's second button doesn't disappear, it changes job: a lone button
  // reads as a design mistake, and the row was composed for two.
  document.querySelectorAll('[data-resume-swap]').forEach((el) => {
    el.href = el.dataset.fallbackHref;
    el.textContent = el.dataset.fallbackLabel;
    el.removeAttribute('download');
    el.removeAttribute('target');
    el.removeAttribute('rel');
  });
}

function boot() {
  const reduced = prefersReducedMotion();
  document.documentElement.dataset.tier = detectTier();

  // 1. Render everything that comes from data, before triggers are created.
  renderProjects();
  renderAbout();
  renderSkills();
  renderExperience();
  hydrateIcons();
  gateResume();
  // (The year in the page is the one it was written in.)
  document.querySelectorAll('[data-year]').forEach((el) => (el.textContent = Math.max(el.textContent, new Date().getFullYear())));
  // What the visitor is doing, for anything that reacts to it (src/core/signals.js).
  initSignals();
  // ?brain shows the character's behaviour layer at work (src/character/brain-hud.js).
  if (new URLSearchParams(location.search).has('brain')) import('./character/brain-hud.js').then((m) => m.initBrainHud());

  // 2. Scroll layer.
  initSmoothScroll();
  bindFocusScroll();

  // The page's own pictures come before anyone gets to them, and before him: they are small, and what is seen first.
  ahead(() => document.querySelectorAll('main img[loading="lazy"], #footer img[loading="lazy"]').forEach((i) => (i.loading = 'eager')));

  // 3. Chrome that isn't breakpoint-dependent.
  // (Most sections are longer with him in them: whoever is further down already stays where they are.)
  const settled = rest.then((him) => keepPlace(() => settle(him))).catch((e) => console.error(e));
  // (On a line that hangs, the words don't wait for him for ever.)
  const until = Promise.race([settled, new Promise((r) => setTimeout(r, LATE_MS))]);
  const preloader = initPreloader({ reduced, until });
  initNav();
  initMotionSwitch();
  initContact();

  // The hero copy waits for the preloader curtain so the two don't play at
  // once. Routing waits too: a deep link opened under the curtain would be
  // measured against a page that hasn't been laid out yet.
  preloader.done
    .then(() => {
      playHeroIntro({ reduced });
      return rest;
    })
    .then((him) => {
      him?.curtainUp();
      him?.initProjectRouting();
    });
}

/** The rest of it, in the page (him: rest.js, or nothing when it couldn't be fetched). */
function settle(him) {
  him?.moveIn();

  // 4. Breakpoint- and motion-gated systems.
  const mm = gsap.matchMedia();
  mm.add(
    {
      desktop: '(min-width: 900px)',
      // 899.98, not 899: on fractional-DPR displays the viewport width is
      // fractional too, and between 899 and 900 neither query matched, so no
      // system initialised at all. The CSS breakpoint carries the same fix.
      mobile: '(max-width: 899.98px)',
      reduce: '(prefers-reduced-motion: reduce)',
    },
    (ctx) => {
      const { desktop } = ctx.conditions;
      // The visitor's level, not the bare system query: choosing Full in the
      // header's Motion switch overrides a system set to reduce, and back.
      // (The query stays in the conditions so a system change still re-runs.)
      const reduce = isReducedMotion();
      // Re-read on every run: the tier depends on the motion level.
      const tier = detectTier();
      document.documentElement.dataset.tier = tier;
      const opts = { tier, desktop, reduced: reduce };

      const hero = him?.initHeroLayers({ tier, reduced: reduce });
      // Kept, not discarded: matchMedia reverts the triggers on a breakpoint
      // change, but only this cleanup releases what the triggers were driving.
      const cleanupProjects = initProjects({ ...opts, cameo: him?.initWorkCameo });
      initAbout(opts);
      initSkills(opts);
      initExperience(opts);
      initMagnetic(opts);
      const cleanupHeadings = reduce ? null : revealSectionHeadings();

      return () => {
        hero?.destroy();
        cleanupProjects?.();
        cleanupHeadings?.();
      };
    }
  );

  // A new motion level applies on the spot: every gated system above is
  // reverted and re-run with it, and smooth scrolling follows.
  onMotionChange(() => {
    resetMode3d();
    setSmoothScroll(!isReducedMotion());
    gsap.matchMediaRefresh();
    ScrollTrigger.refresh();
  });

  // Fonts change metrics, which changes every trigger's start/end.
  document.fonts?.ready.then(() => ScrollTrigger.refresh());
  // (GSAP measures once more when the page has loaded. Where that has been, it is asked to.)
  if (document.readyState === 'complete') ScrollTrigger.refresh();

  if (import.meta.env.DEV) {
    window.__portfolio = { gsap, ScrollTrigger, getLenis, get lenis() { return getLenis(); }, signals, onSignal, emitSignal, brain: him?.brain };
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', boot, { once: true });
} else {
  boot();
}
