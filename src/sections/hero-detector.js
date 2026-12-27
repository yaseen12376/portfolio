/**
 * What a detector sees, in the new Hero (hidden: type his name anywhere on the
 * page, or the Konami code). A scan line runs down the hero and behind it the
 * room is the machine's: grey, and only he is in colour, with a clean line
 * round him and a box about him in the room's own space. A few seconds later a
 * second line hands the picture back.
 *
 * It is laid between the Hero's layers (hero-layers.js), from far to near:
 *
 *   the grey      over the room and his name
 *   the box       its far edges, behind him
 *   him           his own pixels, tinted, and the line round them (hero-him.js:
 *                 whatever he does meanwhile, it fits him)
 *   the box       its near edges, in front of him, with what is read there
 *
 * Only where he rests, at the top and at the end; asked for elsewhere, the page
 * goes to the nearer of the two first. Scrolling on ends it. With less motion,
 * or none, there is no scan: the view is there, and then it isn't.
 */
import { gsap } from '../core/motion.js';
import { isReducedMotion } from '../core/motion-pref.js';
import { emit } from '../core/signals.js';

const WORDS = [
  ['y', 'a', 's', 'e', 'e', 'n'],
  ['arrowup', 'arrowup', 'arrowdown', 'arrowdown', 'arrowleft', 'arrowright', 'arrowleft', 'arrowright', 'b', 'a'],
];
const SLOW = 1600; // ms between keys: longer, and it isn't a word
const SCAN = { in: 1.25, hold: 4.6, out: 0.9 }; // s
const WAIT = 9000; // ms for the page to reach him, and him to finish a wave there
const READING = 'person 0.99 · mask';
const GLYPHS = '0123456789abcdef#%<>/';
// Him with a little room, in the room's units (he faces where he looks): x, y, z, each from and to.
const ROOM = {
  top: [[-0.17, 0.15], [-0.262, 0.24], [0, 1.262]],
  end: [[-0.262, 0.222], [-0.15, 0.17], [0, 1.285]],
};
// Its corners are numbered x + 2y + 4z. Which edges are far depends on where the lens stands.
const EDGES = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]];
const TICK = 0.13; // how much of an edge its corner takes

const svg = (cls) => {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('class', cls);
  s.innerHTML = '<path class="is-edge"/><path class="is-corner"/>';
  return s;
};

/**
 * scene: what hero-layers.js tells about itself.
 *   place()      'top' or 'end' while he rests there, else null
 *   ready()      nothing in the way there: no wave, no opening
 *   go()         takes the page to the nearer of the two
 *   see(x, y, z) a point of the room as the present step shows it, stage px, and how far off
 *   him          class Him: its `seen` is { from, to } (0..1 of its canvas), or null
 *   mask(place)  fetches what of the picture is him there
 *   canvas       his
 */
export function initDetector({ stage, scene }) {
  let el = null;
  let show = null; // { end, tl } while it plays
  let waiting = 0;

  function build() {
    const dim = Object.assign(document.createElement('div'), { className: 'hd-dim' });
    const far = svg('hd-box is-far');
    const near = svg('hd-box is-near');
    const tag = Object.assign(document.createElement('div'), { className: 'hd-tag', innerHTML: '<b></b><span></span>' });
    const scan = Object.assign(document.createElement('div'), { className: 'hd-scan' });
    const all = [dim, far, near, tag, scan];
    all.forEach((e) => (e.setAttribute('aria-hidden', 'true'), (e.hidden = true)));
    scene.canvas.before(dim, far);
    scene.canvas.after(near, tag, scan);
    return { dim, far, near, tag, scan, all };
  }

  /** The box as the lens sees it now: far edges, near edges, and where the reading goes. */
  function box(place) {
    const [x, y, z] = ROOM[place];
    const c = [];
    for (const k of z) for (const j of y) for (const i of x) c.push(scene.see(i, j, k));
    const mid = scene.see((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2).z;
    const path = (part) => {
      const near = part === el.near;
      const mine = EDGES.filter(([a, b]) => ((c[a].z + c[b].z) / 2 < mid) === near);
      const line = (p, q) => `M${p[0].toFixed(1)} ${p[1].toFixed(1)}L${q[0].toFixed(1)} ${q[1].toFixed(1)}`;
      const at = (a, b, t) => [c[a].x + (c[b].x - c[a].x) * t, c[a].y + (c[b].y - c[a].y) * t];
      part.firstElementChild.setAttribute('d', mine.map(([a, b]) => line(at(a, b, 0), at(a, b, 1))).join(''));
      part.lastElementChild.setAttribute('d', mine.map(([a, b]) => line(at(a, b, 0), at(a, b, TICK)) + line(at(b, a, 0), at(b, a, TICK))).join(''));
    };
    path(el.far);
    path(el.near);
    // On the near corner that is up and to the left.
    const [p] = c.filter((q, i) => i > 3 && q.z < mid).sort((a, b) => a.x - b.x);
    const { offsetHeight: h, offsetWidth: w } = el.tag;
    const top = parseFloat(getComputedStyle(stage).getPropertyValue('--hd-top')) || 84; // the header keeps its room
    el.tag.style.transform = `translate(${Math.max(8, Math.min(p.x, stage.clientWidth - w - 8)).toFixed(1)}px, ${Math.max(top, p.y - h - 7).toFixed(1)}px)`;
  }

  function play(place) {
    el ??= build();
    const { him, canvas } = scene;
    const still = isReducedMotion();
    el.all.forEach((e) => (e.hidden = false));
    const words = el.tag.lastElementChild;
    words.textContent = READING;
    box(place);
    const H = stage.clientHeight;
    const p = { from: 0, to: 0, read: 0 };
    const draw = () => {
      if (!still && !scene.ready()) return end(); // called away
      const { from, to } = p;
      const cut = `inset(${(from * 100).toFixed(2)}% 0 ${((1 - to) * 100).toFixed(2)}% 0)`;
      for (const e of [el.dim, el.far, el.near]) e.style.clipPath = cut;
      const v = (u) => (u * H - canvas.offsetTop) / canvas.offsetHeight;
      him.seen = to > from ? { from: from <= 0 ? -1 : v(from), to: to >= 1 ? 2 : v(to), place } : null;
      const edge = to < 1 ? to : from;
      el.scan.style.transform = `translate3d(0, ${(edge * H).toFixed(1)}px, 0)`;
      el.scan.style.opacity = !still && edge > 0.002 && edge < 0.998 ? 1 : 0;
      // The reading settles from its first characters on, as a model's output does.
      const n = Math.round(p.read * READING.length);
      words.textContent = [...READING].map((ch, i) => (i < n || ch === ' ' ? ch : GLYPHS[(Math.random() * GLYPHS.length) | 0])).join('');
      el.tag.style.opacity = p.read > 0 && from < 0.12 ? 1 : 0;
    };
    const again = () => box(place);
    const from = scrollY;
    const onScroll = () => Math.abs(scrollY - from) > 60 && end();
    const end = () => {
      if (!show) return;
      show = null;
      tl.kill();
      him.seen = null;
      el.all.forEach((e) => (e.hidden = true));
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', again);
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', again);
    const tl = gsap.timeline({ onUpdate: draw, onComplete: () => end() });
    show = { end, tl };
    if (still) {
      Object.assign(p, { to: 1, read: 1 });
      tl.to({}, { duration: SCAN.hold + 1 });
      draw();
    } else {
      tl.to(p, { to: 1, duration: SCAN.in, ease: 'power1.inOut' })
        .fromTo(p, { read: 0.01 }, { read: 1, duration: 0.6, ease: 'none', immediateRender: false }, SCAN.in * 0.35)
        .to(p, { from: 1, duration: SCAN.out, ease: 'power1.in' }, SCAN.in + SCAN.hold);
    }
    tl.call(() => emit('hero:seen', { at: place }), null, SCAN.in + 1.1);
  }

  async function ask() {
    if (show || waiting) return;
    // A case study, the menu or the résumé over the page: not now.
    if (document.querySelector('dialog[open]') || document.body.matches('.detail-open, .menu-open')) return;
    waiting = -1;
    if (!scene.place()) scene.go();
    const t0 = performance.now();
    let y = scrollY;
    waiting = setInterval(async () => {
      const settled = Math.abs(scrollY - y) < 2;
      y = scrollY;
      const place = scene.place();
      if (!(place && settled && scene.ready()) && performance.now() - t0 < WAIT) return;
      clearInterval(waiting);
      if (place && scene.ready()) {
        await scene.mask(place).catch(() => {});
        if (scene.place() === place) play(place);
      }
      waiting = 0;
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
    get on() {
      return !!show;
    },
    /** Its timeline while it plays, for the tests to step. */
    get tl() {
      return show?.tl ?? null;
    },
    dispose() {
      window.removeEventListener('keydown', onKey);
      clearInterval(waiting);
      show?.end();
      el?.all.forEach((e) => e.remove());
    },
  };
}
