/**
 * His small text bubbles (decision 4: short, occasional, never over
 * content). One at a time on the whole page; whoever shows one asks
 * brain.delight(key, { bubble: true }) first, so there are three a visit
 * at most.
 *
 *   say(text, { host, x, y, side, ms, link })
 *     host   the positioned element it lives in, so it scrolls with him
 *     x, y   the point its tail touches, in host px (by his head)
 *     side   'right' or 'left' of that point (it flips if it would leave
 *            the host or the screen), or 'above' it, kept on the screen
 *     ms     how long it stays (default: by its length, 2.4-5 s)
 *     link   { href, label }: a real link in it (the memory card's "jump
 *            there") and a button to close it. Then it is read out
 *            (role status), it stays while it is hovered or has focus, and
 *            Escape in it closes it.
 *   Returns a function that takes it away.
 *
 * A plain bubble is flavour: aria-hidden, like his figure. Reduced motion
 * and off: no pop, it just appears and goes (style.css).
 */
import { icons } from '../core/util.js';

let current = null;

export function say(text, { host, x, y, side = 'right', ms, link = null } = {}) {
  current?.(true);
  const el = document.createElement('div');
  el.className = 'cameo-bubble';
  const p = document.createElement('p');
  p.textContent = text;
  el.append(p);
  if (link) {
    el.setAttribute('role', 'status');
    const a = document.createElement('a');
    a.href = link.href;
    a.textContent = link.label;
    if (link.onClick) a.addEventListener('click', link.onClick);
    const x = document.createElement('button');
    x.type = 'button';
    x.className = 'cameo-bubble-x';
    x.setAttribute('aria-label', 'Dismiss');
    x.innerHTML = icons.x;
    x.addEventListener('click', () => away());
    el.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape') return;
      e.preventDefault();
      away();
    });
    el.append(a, x);
  } else {
    el.setAttribute('aria-hidden', 'true');
  }
  host.append(el);

  // Which side: as asked, unless that leaves the host or the screen.
  const w = el.offsetWidth;
  const h = el.offsetHeight;
  const hr = host.getBoundingClientRect();
  const GAP = 10;
  const fits = (s) => {
    const left = s === 'right' ? x + GAP : x - GAP - w;
    return left >= 0 && left + w <= hr.width && hr.left + left >= 8 && hr.left + left + w <= innerWidth - 8;
  };
  const s = side === 'above' || fits(side) ? side : fits(side === 'right' ? 'left' : 'right') ? (side === 'right' ? 'left' : 'right') : side;
  el.dataset.side = s;
  const over = Math.max(12 - hr.left, Math.min(innerWidth - 12 - hr.left - w, x - w / 2));
  el.style.left = `${s === 'above' ? over : s === 'right' ? x + GAP : x - GAP - w}px`;
  el.style.top = `${Math.max(0, y - h - 8)}px`;
  requestAnimationFrame(() => el.classList.add('is-in'));

  const stay = ms ?? (link ? 9000 : Math.min(5000, Math.max(2400, 1500 + 60 * text.length)));
  let held = false;
  let timer = setTimeout(() => !held && away(), stay);
  const hold = (v) => {
    held = v;
    if (!v) {
      clearTimeout(timer);
      timer = setTimeout(away, 1500);
    }
  };
  if (link) {
    el.addEventListener('pointerenter', () => hold(true));
    el.addEventListener('pointerleave', () => hold(false));
    el.addEventListener('focusin', () => hold(true));
    el.addEventListener('focusout', () => hold(false));
  }
  function away(now = false) {
    clearTimeout(timer);
    if (current === away) current = null;
    if (now) return el.remove();
    el.classList.remove('is-in');
    el.classList.add('is-out');
    setTimeout(() => el.remove(), 400);
  }
  current = away;
  return away;
}
