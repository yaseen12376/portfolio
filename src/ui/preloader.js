/**
 * Branded entrance.
 *
 * The page previously just appeared. Almost every scroll-led site opens with a
 * short branded beat, and there is a natural window to fill here anyway: the
 * hero poster, the ladder and the first frames are all loading during it.
 *
 * Deliberately time-boxed. It waits on real progress but hands over after
 * MAX_MS regardless — a preloader that outstays the assets is worse than none.
 *
 * Played once: for a returning visitor index.html takes it away before the
 * first paint, and the hero's own entrance plays straight over its poster.
 */
import { gsap, EASE, ScrollTrigger } from '../core/motion.js';
import { stopScroll, startScroll } from '../core/smooth-scroll.js';
import { firstDraw } from './first-draw.js';

const MIN_MS = 900; // long enough to read the name
const MAX_MS = 2600; // hard ceiling, even on a slow connection
const DRAW_MS = 500; // the longest the curtain stays for firstDraw alone
const CALM_MS = 900; // with no curtain: the longest the name waits for the page to settle

/**
 * Loaded, its typeface in, and a moment to spare. The scroll set-up and the
 * first hero frames all land around the load event, and with no curtain over
 * them they would show as a hitch in the name rising.
 */
async function calm() {
  if (document.readyState !== 'complete') await new Promise((r) => window.addEventListener('load', r, { once: true }));
  await document.fonts.ready;
  await new Promise((resolve) => {
    if (!window.requestIdleCallback) return setTimeout(resolve, 100); // Safari
    const look = (idle) => (idle.timeRemaining() > 8 ? resolve() : requestIdleCallback(look));
    requestIdleCallback(look);
  });
}

/** until: what has to be there before the page is shown (src/main.js). The curtain still goes by itself when it takes too long. */
export function initPreloader({ reduced, until = Promise.resolve() }) {
  const el = document.querySelector('#preloader');
  if (!el) {
    if (reduced) return { done: until };
    // From the top, on a reload halfway down as well. Told to GSAP, not to
    // the browser: at each refresh GSAP sets history.scrollRestoration back
    // to what it knows, and the page would jump back down once it's laid out.
    // (project-detail.js wants it this way for the whole visit.)
    ScrollTrigger.clearScrollMemory('manual');
    window.scrollTo(0, 0);
    return { done: until.then(() => Promise.race([calm(), new Promise((r) => setTimeout(r, CALM_MS))])) };
  }

  const counter = el.querySelector('#pre-count');
  const bar = el.querySelector('#pre-bar');

  if (reduced) {
    el.remove();
    return { done: until };
  }

  stopScroll();
  window.scrollTo(0, 0);
  const drawn = firstDraw(el);

  const state = { v: 0 };
  const started = performance.now();

  // Drive the counter off real document progress where we can get it, but never
  // let it stall: it eases toward 100 on its own schedule too.
  const tick = gsap.to(state, {
    v: 100,
    duration: MAX_MS / 1000,
    ease: 'power1.inOut',
    onUpdate: () => {
      const n = Math.min(99, Math.round(state.v));
      if (counter) counter.textContent = String(n).padStart(3, '0');
      if (bar) bar.style.transform = `scaleX(${n / 100})`;
    },
  });

  let settled = false; // the lift has been decided on
  let gone = false; // and the curtain is off the page
  const done = new Promise((resolve) => {
    const end = () => {
      if (gone) return;
      gone = true;
      el.remove();
      startScroll();
      resolve();
    };

    /**
     * Hard removal, independent of GSAP.
     *
     * The curtain is opaque and covers the whole page, so anything that stops
     * the ticker — an error in another module, or simply being opened in a
     * background tab where rAF is suspended — would otherwise leave a visitor
     * staring at a black screen with no way out. This runs on a plain timer.
     */
    const bail = () => {
      settled = true;
      tick.kill();
      end();
    };
    setTimeout(bail, MAX_MS + DRAW_MS + 1200);

    const finish = () => {
      if (settled) return;
      const elapsed = performance.now() - started;
      const wait = Math.max(0, MIN_MS - elapsed);
      // (The browser's clock, not GSAP's: that one stands still through a long frame, and firstDraw's first is one.)
      setTimeout(async () => {
        await Promise.all([until, Promise.race([drawn, new Promise((r) => setTimeout(r, DRAW_MS))])]);
        if (settled) return;
        settled = true;
        tick.kill();
        if (counter) counter.textContent = '100';
        if (bar) bar.style.transform = 'scaleX(1)';

        gsap
          .timeline({ onComplete: end })
          .to(el.querySelectorAll('.pre-row'), {
            yPercent: -110,
            duration: 0.6,
            ease: EASE.expo,
            stagger: 0.06,
          })
          .to(el, { yPercent: -100, duration: 0.8, ease: EASE.expo }, '-=0.35');
      }, wait);
    };

    if (document.readyState === 'complete') finish();
    else window.addEventListener('load', finish, { once: true });
    // Belt and braces: never hold the page past the ceiling.
    setTimeout(finish, MAX_MS);
  });

  return { done };
}
