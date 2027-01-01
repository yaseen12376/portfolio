/**
 * Entry point.
 *
 * Boot order matters: content is rendered from data before any ScrollTrigger is
 * created, so triggers measure real layout rather than empty containers.
 *
 * All breakpoint and reduced-motion gating goes through gsap.matchMedia(),
 * which reverts every tween and trigger created inside its callback when the
 * query stops matching.
 */
import '@fontsource-variable/geist';
import '@fontsource-variable/geist-mono';
import '@fontsource-variable/big-shoulders-display';
import './print.css';

import { gsap, ScrollTrigger, revealSectionHeadings } from './core/motion.js';
import { detectTier, prefersReducedMotion } from './core/device.js';
import { ahead } from './core/line.js';
import { initSmoothScroll, setSmoothScroll, bindFocusScroll, getLenis } from './core/smooth-scroll.js';
import { isReducedMotion, onMotionChange } from './core/motion-pref.js';
import { initSignals, state as signals, on as onSignal, emit as emitSignal } from './core/signals.js';
import { brain } from './character/brain.js';
import { initExtras } from './character/extras.js';
import { resetMode3d } from './three/gate.js';
import { icons, brandIcons } from './core/util.js';

import { initNav } from './ui/nav.js';
import { initPreloader } from './ui/preloader.js';
import { initMagnetic } from './ui/magnetic.js';
import { initMotionSwitch } from './ui/motion-switch.js';
import { initTabFace } from './ui/tab-face.js';
import { initPrint } from './ui/print.js';
import { initConsoleHello } from './ui/console-hello.js';

import { initHeroLayers, playHeroIntro, curtainUp } from './sections/hero-layers.js';
import { renderProjects, initProjects } from './sections/projects.js';
import { renderAbout, initAbout } from './sections/about.js';
import { initAboutLayers } from './sections/about-layers.js';
import { renderSkills, initSkills } from './sections/skills.js';
import { initShelfCameo } from './sections/shelf-cameo.js';
import { initToolkitLayers } from './sections/toolkit-layers.js';
import { renderExperience, initExperience } from './sections/experience.js';
import { initExperienceLayers } from './sections/experience-layers.js';
import { initContact } from './sections/contact.js';
import { initContactLayers } from './sections/contact-layers.js';
import { initCredits } from './sections/footer-credits.js';
import { initProjectRouting } from './sections/project-detail.js';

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
  const preloader = initPreloader({ reduced });
  initNav();
  initMotionSwitch();
  initContact();
  initContactLayers();
  initAboutLayers();
  initShelfCameo();
  initToolkitLayers();
  initExperienceLayers();
  const { visit } = initExtras();
  initCredits({ take: visit });
  initTabFace();
  initPrint();
  initConsoleHello();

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

      const hero = initHeroLayers({ tier, reduced: reduce });
      // Kept, not discarded: matchMedia reverts the triggers on a breakpoint
      // change, but only this cleanup releases what the triggers were driving.
      const cleanupProjects = initProjects(opts);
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

  // The hero copy waits for the preloader curtain so the two don't play at
  // once. Routing waits too: a deep link opened under the curtain would be
  // measured against a page that hasn't been laid out yet.
  preloader.done.then(() => {
    playHeroIntro({ reduced });
    curtainUp();
    initProjectRouting();
  });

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

  if (import.meta.env.DEV) {
    window.__portfolio = { gsap, ScrollTrigger, getLenis, get lenis() { return getLenis(); }, signals, onSignal, emitSignal, brain };
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', boot, { once: true });
} else {
  boot();
}
