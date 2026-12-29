/**
 * The stage of a model that stands in the hall, in layers. (Three do: work-stands.js.)
 *
 * From far to near:
 *   1  the hall       the glowing wall, then the columns before it
 *   2  the count      the model's own number, as large as the room: how many have come in, say
 *   3  the floor      what he and the model do to it: their shadow, and the brass in its shine
 *   4  the model      live and see-through (src/three/slot.js, opts.clear), and him behind it (work-cameo.js)
 *   5  the words      the title and what it is at the left, what it reached along the floor,
 *                     and the tour on the model's own brass plates (work-plates.js)
 *
 * All of it was drawn through one camera (scripts/blender/character/anim/acts/work_set.py),
 * and from 900 px on the live model is seen through it too (scenes/*-stand.json).
 *
 * The number is the live scene's (`giant.number`): the store's goes up when a
 * shopper comes in, and by one, once, when he puts a finger over the line.
 *
 * The page's own words stay where they are in the document; the styles place
 * them (work-layers.css). Under 1100 px, or on a low screen, the stage keeps its
 * two columns, in the hall.
 */
import '../styles/work-layers.css';
import { asset } from '../core/asset.js';
import { layPlates } from './work-plates.js';
import { STAND } from './work-stands.js';
import { gsap } from '../core/motion.js';
import { motionLevel } from '../core/motion-pref.js';

const HALL = '/him/work/room';
const NEAR = { back: 5, mid: 11, words: 18 }; // px each layer goes with the pointer, at most

const el = (tag, cls, html = '') => Object.assign(document.createElement(tag), { className: cls, innerHTML: html });

const ROLL = 'power3.inOut'; // (as large as it is, it sets off softly too)

/** @param on  its stand (work-stands.js) */
export function initWorkLayers(stage, media, on, { signal }) {
  const img = (k) => `<img class="wl-room is-${k}" src="${asset(`${HALL}/${k}.webp`)}" alt="" loading="lazy" decoding="async" fetchpriority="high">`;
  const hall = el('div', 'wl-hall', `${img('back')}${img('mid')}`);
  const shade = el('div', 'wl-shade');
  const count = el('div', 'wl-count', `<span class="wl-digits"></span><span class="wl-label">${on.counts}</span>`);
  for (const x of [hall, shade, count]) x.setAttribute('aria-hidden', 'true');
  stage.prepend(hall, shade, count);
  const floor = Object.assign(new Image(), { className: 'wl-floor', alt: '', loading: 'lazy', decoding: 'async', fetchPriority: 'high', src: asset(on.floor) });
  floor.onerror = () => floor.remove();
  media.before(floor);
  stage.classList.add('is-layered');
  layPlates(stage, media, STAND, on.stand, { signal });
  const digits = new Digits(count.querySelector('.wl-digits'));
  let frame = 0;
  let store = null;

  // Its number, whenever it is another one: looked at once a frame, only while the store is on.
  const look = () => {
    frame = requestAnimationFrame(look);
    if (store && !document.hidden) digits.show(store.number);
  };
  const io = new IntersectionObserver((es, _, e = es.at(-1)) => {
    cancelAnimationFrame(frame);
    if (e.isIntersecting) look();
  });
  io.observe(stage);
  // Its words come in once there is enough of the room to see them in.
  const seen = new IntersectionObserver((es, _, e = es.at(-1)) => {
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
  const words = gsap.quickTo(count, 'x', { duration: 1.1, ease: 'power3.out' });
  stage.addEventListener(
    'pointermove',
    (e) => {
      if (e.pointerType !== 'mouse' || motionLevel() !== 'full') return;
      const u = e.clientX / innerWidth - 0.5;
      for (const [to, far] of rooms) to((on.flipped ? 2 : -2) * u * far); // (mirrored: so is which way it goes)
      words(-2 * u * NEAR.words);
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
      digits.show(store.number, true);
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
