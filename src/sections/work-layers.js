/**
 * The Retail store's stage, in layers.
 *
 * From far to near:
 *   1  the hall       the back wall, then the columns before it, then the light that falls on him
 *   2  the count      how many have come in: the store's own counter, as large as the room
 *   3  the store      live and see-through (src/three/slot.js, opts.clear), and him behind it (work-cameo.js)
 *   4  the camera     hangs from the ceiling and looks at the store, as the project's own do (stage-light.js)
 *   5  the words      the title and what it is at the left, what it reached along the floor
 *
 * The count is the store's (scenes/retail-giant.js `entries`): it goes up when
 * a shopper comes in, and by one, once, when he puts a finger over the line.
 *
 * The page's own words stay where they are in the document; the styles place
 * them (work-layers.css). Under 1100 px, or on a low screen, the stage keeps its
 * two columns, in the hall.
 */
import '../styles/work-layers.css';
import { asset } from '../core/asset.js';
import { StageLight } from './stage-light.js';
import { gsap } from '../core/motion.js';
import { motionLevel } from '../core/motion-pref.js';

const HALL = '/him/about/room';
const NEAR = { back: 5, mid: 12, near: 26 }; // px each layer goes with the pointer, at most

const el = (tag, cls, html = '') => Object.assign(document.createElement(tag), { className: cls, innerHTML: html });

/** What the store, or he, keeps of the light on the floor: a picture as large as the store's square (1000 to its side), so it costs nothing to show. */
const ground = (cls, inside) =>
  Object.assign(new Image(), { className: `wl-ground ${cls}`, alt: '', src: `data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" width="1000" height="1000"><defs>${[4, 12, 22, 46].map((b) => `<filter id="b${b}" x="-60%" y="-200%" width="220%" height="500%"><feGaussianBlur stdDeviation="${b}"/></filter>`).join('')}</defs><g fill="#05030d">${inside}</g></svg>`)}` });
const foot = (x, y, w) => `<ellipse cx="${x}" cy="${y}" rx="${w * 1.7}" ry="${w * 0.42}" filter="url(#b12)" opacity="0.62"/><ellipse cx="${x}" cy="${y - 1}" rx="${w * 1.02}" ry="${w * 0.17}" filter="url(#b4)" opacity="0.9"/>`;
const SLAB = 'M300 470 L84 540 L696 772 L894 512 Z';

const ROLL = 'power3.inOut'; // (as large as it is, it sets off softly too)

export function initWorkLayers(stage, media, { signal }) {
  const img = (k) => `<img class="wl-room is-${k}" src="${asset(`${HALL}/${k}.webp`)}" alt="" loading="lazy" decoding="async">`;
  const hall = el('div', 'wl-hall', `${img('back')}${img('mid')}`);
  const shade = el('div', 'wl-shade');
  const count = el('div', 'wl-count', '<span class="wl-digits"></span><span class="wl-label">counted in so far</span>');
  const light = new StageLight('work');
  for (const x of [hall, shade, count]) x.setAttribute('aria-hidden', 'true');
  stage.prepend(hall, light.beam, shade, count); // (the shade over the light: both go dark at the stage's edges)
  stage.append(light.near);
  media.before(
    ground('is-store', `<path d="${SLAB}" transform="translate(-6 44)" filter="url(#b46)" opacity="0.8"/><path d="${SLAB}" transform="translate(0 13)" filter="url(#b12)" opacity="0.75"/>`),
    ground('is-his', foot(872, 693, 34) + foot(806, 684, 30))
  );
  stage.classList.add('is-layered');
  const digits = new Digits(count.querySelector('.wl-digits'));
  let frame = 0;
  let store = null;

  // Its number, whenever it is another one: looked at once a frame, only while the store is on.
  const look = () => {
    frame = requestAnimationFrame(look);
    if (store && !document.hidden) digits.show(store.entries);
  };
  const io = new IntersectionObserver(([e]) => {
    cancelAnimationFrame(frame);
    if (!e.isIntersecting) return;
    look();
    if (matchMedia('(min-width: 1100px) and (min-height: 640px)').matches) light.load();
  });
  io.observe(stage);
  // Its words come in once there is enough of the room to see them in.
  const seen = new IntersectionObserver(([e]) => {
    if (!e.isIntersecting) return;
    stage.classList.add('is-seen');
    seen.disconnect();
  }, { threshold: 0.4 });
  seen.observe(stage);

  // The hall goes a little with the pointer, what is nearer more.
  const rooms = [...hall.children].map((x) => {
    const to = gsap.quickTo(x, 'x', { duration: 1.1, ease: 'power3.out' });
    return [to, x.classList.contains('is-mid') ? NEAR.mid : NEAR.back];
  });
  rooms.push([gsap.quickTo(light.near, 'x', { duration: 1.1, ease: 'power3.out' }), NEAR.near]);
  const words = gsap.quickTo(count, 'x', { duration: 1.1, ease: 'power3.out' });
  stage.addEventListener(
    'pointermove',
    (e) => {
      if (e.pointerType !== 'mouse' || motionLevel() !== 'full') return;
      const u = e.clientX / innerWidth - 0.5;
      for (const [to, far] of rooms) to(-2 * u * far);
      words(-2 * u * 18);
    },
    { signal }
  );
  signal.addEventListener('abort', () => {
    cancelAnimationFrame(frame);
    io.disconnect();
    seen.disconnect();
  });

  return {
    live(slot) {
      store = slot.controller?.giant ?? null;
      if (!store) return;
      digits.show(store.entries, true);
      count.classList.add('is-on');
    },
  };
}

/** A number whose figures roll over, each only when it changes. */
class Digits {
  constructor(host) {
    this.host = host;
    this.now = '';
  }

  show(n, at = false) {
    const s = String(n).padStart(2, '0');
    if (s === this.now) return;
    const was = this.now;
    this.now = s;
    if (s.length !== was.length) {
      this.host.replaceChildren(...[...s].map((c) => el('span', 'wl-digit', `<b>${c}</b>`)));
      return;
    }
    [...s].forEach((c, i) => {
      if (c === was[i]) return;
      const cell = this.host.children[i];
      const old = cell.querySelector('b:last-child');
      if (at || motionLevel() !== 'full') {
        old.textContent = c;
        return;
      }
      const next = el('b', '', c);
      const wide = cell.offsetWidth;
      cell.append(next);
      // (a 1 is narrower than a 0: its place goes with it, or the number would jump once the old one is gone)
      gsap.fromTo(cell, { width: wide }, { width: next.offsetWidth, duration: 0.85, ease: ROLL, overwrite: true, clearProps: 'width' });
      gsap.fromTo(next, { yPercent: 104 }, { yPercent: 0, duration: 0.85, ease: ROLL });
      gsap.to(old, { yPercent: -104, duration: 0.85, ease: ROLL, overwrite: true, onComplete: () => old.remove() });
    });
  }
}
