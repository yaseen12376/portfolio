/**
 * What a detector sees (hidden: type his name anywhere on the page, or the
 * Konami code). A scan line runs down the hero, and behind it the picture
 * is the machine's: grey, with every pixel that is him filled in the
 * person class's colour, `person 0.99 · mask` on the tag. A few seconds
 * later a second line hands the picture back.
 *
 * ── Two ways to draw it ──────────────────────────────────────────────────
 * With the live face on screen, the mask is the render's own coverage, so
 * it follows every hair while he moves (render.js `seen`, which draws the
 * scan line too, so line and mask stay together). Anywhere else
 * (the frames, the poster), it is his outline on that frame, measured once
 * (scripts/make_seen_masks.py) and laid over it in CSS.
 *
 * ── Where ────────────────────────────────────────────────────────────────
 * Only on his two resting frames. Asked for elsewhere, the page goes to
 * the nearer one first (the code's own arrow keys have just scrolled it).
 * Scrolling on ends it. Reduced motion and off: no scan, the view fades.
 */
import { gsap } from '../core/motion.js';
import { isReducedMotion } from '../core/motion-pref.js';
import { emit } from '../core/signals.js';
import { scrollTo } from '../core/smooth-scroll.js';

const WORDS = [
  ['y', 'a', 's', 'e', 'e', 'n'],
  ['arrowup', 'arrowup', 'arrowdown', 'arrowdown', 'arrowleft', 'arrowright', 'arrowleft', 'arrowright', 'b', 'a'],
];
const SLOW = 1600; // ms between keys: longer, and it isn't a word
const SCAN = { in: 1.15, hold: 4.4, out: 0.85 }; // s
const WAIT = 9000; // ms for the page to reach his frame, and him to finish a wave there
const READING = 'person 0.99 · mask';

/** Runs on the hero whatever draws it. Returns its dispose(). */
export function initHeroSeen({ section, canvas, getAlive = () => null, getTrack = () => null, toStop = null }) {
  const stage = section.querySelector('.hero-stage');
  let el = null; // the CSS overlay, made the first time
  let show = null; // { tl, end } while it plays
  let waiting = 0;

  function overlay(at) {
    if (!el) {
      el = document.createElement('div');
      el.className = 'hero-seen';
      el.setAttribute('aria-hidden', 'true');
      el.innerHTML = '<div class="seen-view"><i class="seen-dim"></i><i class="seen-fill"></i><i class="seen-line"></i></div><b class="seen-scan"></b>';
      section.querySelector('.hero-vignette').before(el);
    }
    el.dataset.at = at;
    el.hidden = false;
    return el;
  }

  function play(at) {
    const live = getAlive()?.live;
    const hr = live?.showing ? live.hr : null;
    const o = overlay(at);
    const view = o.firstElementChild;
    const scan = o.lastElementChild;
    const still = isReducedMotion();
    o.classList.toggle('is-live', !!hr);
    const alive = getAlive();
    if (alive) alive.facing = !hr; // the frame's outline fits the frame's pose
    const track = getTrack();
    if (!hr) {
      // Laid where the frame is and cropped as it is (a phone shows it in a
      // band), with the push-in the scroll gives it at the end.
      const pic = canvas.hidden ? section.querySelector('.hero-poster') : canvas;
      Object.assign(view.style, {
        left: `${pic.offsetLeft}px`,
        top: `${pic.offsetTop}px`,
        width: `${pic.offsetWidth}px`,
        height: `${pic.offsetHeight}px`,
        transform: pic.style.transform,
      });
      view.style.setProperty('--at', getComputedStyle(pic).objectPosition);
    }

    const p = { from: 0, to: 0 };
    // The scan's height: of the frame as it is shown (cover crops it).
    const h = stage.clientHeight;
    const frameH = Math.max(h, (stage.clientWidth * 9) / 16);
    const cut = (frameH - h) / 2 / frameH;
    const draw = () => {
      if (busy()) return end(); // startled out of it
      const { from, to } = p;
      const inFrame = (v) => cut + v * (1 - 2 * cut);
      if (hr) hr.seen = to > from ? [from <= 0 ? -1 : inFrame(from), to >= 1 ? 2 : inFrame(to)] : null;
      else view.style.setProperty('--clip', `inset(${from * 100}% 0 ${(1 - to) * 100}% 0)`);
      const edge = to < 1 ? to : from;
      scan.style.transform = `translate3d(0, ${edge * h}px, 0)`;
      scan.style.opacity = edge > 0.002 && edge < 0.998 ? 1 : 0;
    };
    const end = () => {
      show = null;
      tl.kill();
      if (hr) hr.seen = null;
      if (alive) alive.facing = alive.held = false;
      track?.read?.(null);
      o.hidden = true;
      view.style.opacity = '';
      window.removeEventListener('scroll', onScroll);
    };
    // Another frame on screen: it was about the one he was resting on.
    const from = scrollY;
    const onScroll = () => Math.abs(scrollY - from) > 60 && end();
    window.addEventListener('scroll', onScroll, { passive: true });

    const tl = gsap.timeline({ onUpdate: draw, onComplete: end });
    if (still) {
      p.to = 1;
      draw();
      tl.fromTo(view, { opacity: 0 }, { opacity: 1, duration: 0.01 }).to(view, { opacity: 0, duration: 0.01 }, SCAN.hold + 1);
    } else {
      tl.to(p, { to: 1, duration: SCAN.in, ease: 'power1.inOut' }).to(p, { from: 1, duration: SCAN.out, ease: 'power1.in' }, SCAN.in + SCAN.hold);
      tl.call(() => track?.read?.(null), null, SCAN.in + SCAN.hold + SCAN.out * 0.5);
    }
    track?.read?.(READING);
    tl.call(() => emit('hero:seen', { at }), null, SCAN.in + 1.1);
    show = { tl, end };
  }

  /** Which of his frames is on screen, if he's at rest on it. */
  const at = () => {
    const alive = getAlive();
    if (alive?.ready) return alive._at();
    return canvas?.hidden && section.getBoundingClientRect().bottom > innerHeight * 0.5 ? 'top' : null;
  };

  /** In the middle of a wave or a startle: a clip, not the frame. */
  const busy = () => !!(getAlive()?.end.clip || getAlive()?.end.queued);

  function ask() {
    if (show || waiting) return;
    // A case study, the menu or the résumé over the page: not now.
    if (document.querySelector('dialog[open]') || document.body.matches('.detail-open, .menu-open')) return;
    // On a first visit he would wave on arriving: after this, then.
    const him = getAlive();
    if (him) him.held = true;
    if (!at()) (toStop ?? (() => scrollTo(0)))();
    const t0 = performance.now();
    let y = scrollY;
    waiting = setInterval(() => {
      const where = at();
      const settled = Math.abs(scrollY - y) < 2; // the frame is up a little before the page stops
      y = scrollY;
      // The live face fades in a moment after the page arrives.
      const alive = getAlive();
      const ready = where && settled && !busy() && (!alive?.live?.ready || alive.live.alpha > 0.98);
      if (!ready && performance.now() - t0 < WAIT) return;
      clearInterval(waiting);
      waiting = 0;
      if (ready) play(where);
      else if (him) him.held = false;
    }, 80);
  }

  let typed = [];
  let last = 0;
  const onKey = (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.isComposing || !e.key) return;
    if (e.target.closest?.('input, textarea, select, [contenteditable]')) return;
    const now = performance.now();
    if (now - last > SLOW) typed = [];
    last = now;
    typed.push(e.key.toLowerCase());
    typed = typed.slice(-10);
    if (WORDS.some((w) => w.length <= typed.length && w.every((k, i) => typed[typed.length - w.length + i] === k))) {
      typed = [];
      ask();
    }
  };
  window.addEventListener('keydown', onKey);

  return {
    ask,
    dispose() {
      window.removeEventListener('keydown', onKey);
      clearInterval(waiting);
      show?.end();
      el?.remove();
    },
  };
}
