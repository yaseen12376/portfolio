/**
 * The jars on the shelf are the case studies' own, live (src/three/scenes/piece.js): each a see-through still of itself, and,
 * where there is a mouse, the model, which comes up to a slow turn while it is pointed at and runs down when it is left. It stays
 * as it stopped. What the page has behind a jar, the hall, a word, him, is seen through its glass.
 *
 * They are made one after the other while the page rests near them, the one pointed at first, and let go again once they are far
 * off: never more than a few are unpacked.
 */
import { attach3d } from '../three/gate.js';
import { watch } from '../three/pace.js';
import { projects } from '../data/projects.js';

const FAR = '45% 0px'; // from here on a jar is let go

export function initShelfJars(shelf, { tier, signal, jarOf }) {
  const jars = [...shelf.querySelectorAll('.piece')].map((el) => {
    const p = projects.find((x) => x.id === el.dataset.id);
    const media = el.querySelector('.media-piece');
    const live = media && jarOf(p);
    return live ? { el, media, p, live, h: null, on: false, mouse: false, near: false, seen: false } : null;
  }).filter(Boolean);

  const made = (j) => !!j.h?.slot?.live;
  // While one turns under the pointer nothing further off is made: it would stutter. The ones in view come first, though: a
  // pointer may rest on a jar for as long as someone reads. (And the keyboard's place may stay on one for good: it holds nothing.)
  const hold = () => {
    const all = jars.every((j) => !j.near || made(j));
    for (const j of jars) {
      const seen = all && made(j) && j.on && j.mouse;
      if (seen !== j.seen) watch((j.seen = seen) ? 1 : -1);
    }
  };
  const go = (j) => {
    hold();
    const c = made(j) && j.h.slot.controller;
    if (!c) return;
    c.spin(j.on, () => j.h?.setActive(false));
    if (j.on) j.h.setActive(true);
  };
  const take = (j) => (j.h ??= attach3d(j.media, j.p, { context: 'shelf', tier, clear: true, piece: j.live, onLive: () => go(j) }));
  const drop = (j) => {
    j.h?.destroy();
    j.h = null;
    go(j);
    j.media.classList.remove('is-3d-live');
  };
  const point = (j, on, mouse = false) => {
    j.on = on;
    j.mouse = on && mouse;
    if (on) take(j)?.wake();
    go(j);
  };

  const io = new IntersectionObserver((es) => es.forEach((e) => {
    const j = jars.find((q) => q.el === e.target);
    if (e.isIntersecting) take(j);
    else if (e.boundingClientRect.height) drop(j);
    else if (j.on) point(j, false); // (behind a case study it has no height, and is wanted again right after)
  }), { rootMargin: FAR });
  for (const j of jars) {
    io.observe(j.el);
    j.el.addEventListener('pointerenter', (e) => e.pointerType === 'mouse' && point(j, true, true), { signal });
    j.el.addEventListener('pointerleave', () => point(j, false), { signal });
    j.el.addEventListener('focusin', (e) => e.target.matches(':focus-visible') && point(j, true), { signal });
    j.el.addEventListener('focusout', () => point(j, false), { signal });
  }
  const view = new IntersectionObserver((es) => {
    for (const e of es) jars.find((q) => q.el === e.target).near = e.isIntersecting;
    hold();
  });
  for (const j of jars) view.observe(j.el);
  signal.addEventListener('abort', () => (io.disconnect(), view.disconnect(), jars.forEach(drop)), { once: true });
}
