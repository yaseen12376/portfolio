/**
 * GSAP setup and shared motion vocabulary.
 *
 * Every GSAP plugin used here is free as of GSAP 3.13, SplitText included.
 * (The case study's opening morph is a plain tween measured in the viewport,
 * src/sections/project-detail.js, so Flip is not needed.)
 */
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SplitText } from 'gsap/SplitText';
import { CustomEase } from 'gsap/CustomEase';
import { isReducedMotion } from './motion-pref.js';

gsap.registerPlugin(ScrollTrigger, SplitText, CustomEase);

// Mobile browsers fire resize on every URL-bar collapse. Without this the pin
// spacers get recomputed mid-scroll and sections visibly jump.
ScrollTrigger.config({ ignoreMobileResize: true });

/*
 * Two tones (IBM Carbon's split). Productive motion is UI feedback: hover,
 * press, filters, form fields, copy-email. It is fast, calm and never
 * overshoots. Expressive motion belongs to the character and a few moments
 * (the hero intro, contact success, the résumé throw); it may take its time
 * and overshoot. Most UI animation should sit at 100–500 ms (NN/g calls
 * 400 ms "very slow"), so the two fast tiers are where feedback lives.
 *
 * The same values are CSS custom properties in style.css (--dur-*, --ease-*),
 * so CSS transitions and GSAP agree.
 */
CustomEase.create('standard', '0.2, 0, 0, 1'); // in-place state changes
CustomEase.create('enter', '0.05, 0.7, 0.1, 1'); // arrivals decelerate (M3 emphasized)
CustomEase.create('exit', '0.3, 0, 0.8, 0.15'); // departures accelerate, and go quicker than arrivals

export const EASE = {
  out: 'power3.out',
  in: 'power2.in',
  inOut: 'power3.inOut',
  expo: 'expo.out',
  standard: 'standard',
  enter: 'enter',
  exit: 'exit',
};

export const DUR = {
  micro: 0.12, // hover, press, toggle, focus (productive)
  short: 0.22, // chips, tooltips, inline validation, exits (productive)
  fast: 0.4, // cards, menus, an overlay's entrance
  base: 0.7, // section reveals, hero choreography
  slow: 1.1, // one-off moments only (expressive)
};

gsap.defaults({ ease: EASE.out, duration: DUR.base });

const reducedMotion = isReducedMotion;

/**
 * Split an element into masked lines and reveal them on scroll.
 * Returns the SplitText so callers can revert() it on breakpoint change;
 * leaving splits in place across a resize is what causes broken wrapping.
 */
export function revealLines(el, { trigger, start = 'top 80%', stagger = 0.06, delay = 0 } = {}) {
  if (!el) return null;
  const split = new SplitText(el, { type: 'lines', mask: 'lines', linesClass: 'line' });
  gsap.from(split.lines, {
    yPercent: 130, // (as below)
    duration: DUR.slow,
    ease: EASE.expo,
    stagger,
    delay,
    scrollTrigger: trigger === null ? undefined : { trigger: trigger || el, start, once: true },
  });
  return split;
}

/**
 * Fade-up-and-unblur entrance for blocks of content. The transition itself is
 * CSS (.reveal / .is-in in style.css); this only decides when. Elements that
 * enter together are staggered by a few frames so a grid doesn't land as one.
 */
export function revealOnScroll(selector, { start = 'top 88%' } = {}) {
  const els = gsap.utils.toArray(selector);
  if (!els.length) return;
  els.forEach((el) => el.classList.add('reveal'));
  if (reducedMotion()) {
    els.forEach((el) => el.classList.add('is-in'));
    return;
  }
  ScrollTrigger.batch(els, {
    start,
    once: true,
    onEnter: (batch) =>
      batch.forEach((el, i) => {
        el.style.transitionDelay = `${i * 80}ms`;
        el.classList.add('is-in');
        // Clear the delay once it has played, or it lags every hover state.
        setTimeout(() => (el.style.transitionDelay = ''), 1200 + i * 80);
      }),
  });
}

/**
 * Count a display figure up when it arrives.
 *
 * Only the leading number moves; any prefix or suffix is preserved, so "2.4×",
 * "143 FPS", "±3 m" and "+8.1%" all survive. Values with no digits at all
 * ("JWT", "ArcFace") are left alone. The real value stays in the DOM until the
 * count actually starts, so a figure that is never scrolled to still reads
 * correctly, and so does the crawler's copy.
 *
 * The true value is kept in data-value, so a second call (a breakpoint change
 * re-runs every section) never reads a half-counted "0.0×" as its target. The
 * count is its own rAF loop, not a GSAP tween: a scroll-triggered tween could
 * be left at its first frame (showing 0) when the page restored its scroll
 * position on reload. Whatever happens, the last frame writes the real text.
 */
const counting = new WeakMap();

export function countUp(el, { start = 'top 90%', immediate = false } = {}) {
  el.dataset.value ??= el.textContent.trim();
  const value = el.dataset.value;
  counting.get(el)?.();
  el.textContent = value;
  if (reducedMotion()) return;
  const match = value.match(/^(\D*?)(-?[\d.]+)(\D*)$/);
  if (!match) return;
  const [, pre, digits, post] = match;
  const target = parseFloat(digits);
  if (!isFinite(target)) return;
  const decimals = (digits.split('.')[1] ?? '').length;
  const ease = gsap.parseEase(EASE.expo);
  const DURATION = 1300;

  let raf = 0;
  let timer = 0;
  let trigger = null;
  const stop = () => {
    cancelAnimationFrame(raf);
    clearTimeout(timer);
    trigger?.kill();
    el.textContent = value;
    counting.delete(el);
  };
  counting.set(el, stop);

  const run = () => {
    let t0 = 0;
    const frame = (now) => {
      t0 ||= now;
      const p = Math.min(1, Math.max(0, (now - t0) / DURATION));
      if (p >= 1) return stop();
      el.textContent = `${pre}${(target * ease(p)).toFixed(decimals)}${post}`;
      raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);
  };

  // The case study builds its figures inside a view that is swapped in
  // wholesale, so there is nothing to scroll into: those run on a delay.
  if (immediate) timer = setTimeout(run, 350);
  else trigger = ScrollTrigger.create({ trigger: el, start, once: true, onEnter: run });
}

/** Line-masked reveal for every section heading plus its lede. */
export function revealSectionHeadings() {
  const splits = [];
  gsap.utils.toArray('.section-head, .about-copy, .al-words').forEach((header) => {
    const title = header.querySelector('.section-title');
    title?.classList.remove('is-risen');
    const sub = header.querySelector('.section-lede, .about-bio');

    if (title) {
      const split = new SplitText(title, { type: 'lines', mask: 'lines', linesClass: 'line' });
      splits.push(split);
      gsap.from(split.lines, {
        yPercent: 130, // the mask is a little taller than the line (.line-mask in style.css)
        duration: DUR.slow,
        ease: EASE.expo,
        stagger: 0.08,
        scrollTrigger: { trigger: header, start: 'top 85%', once: true },
        onComplete: () => {
          // About's "system," turns on its line, so the masks have to go and
          // the heading is its own markup again. (Not everywhere: Contact's
          // heading has had his figure put in it since it was split.)
          if (title.closest('.ab-head')) split.revert();
          title.classList.add('is-risen');
          title.dispatchEvent(new Event('risen'));
        },
      });
    }
    if (sub) {
      gsap.fromTo(
        sub,
        { autoAlpha: 0, y: 16 },
        {
          autoAlpha: 1, y: 0, duration: DUR.base, ease: EASE.out, delay: 0.2,
          scrollTrigger: { trigger: header, start: 'top 85%', once: true },
        }
      );
    }
  });
  return () => splits.forEach((s) => s.revert());
}

export { gsap, ScrollTrigger, SplitText };
