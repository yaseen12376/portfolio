/**
 * The collection, in layers (shelf-cameo.js has him, and what he does).
 *
 * From far to near, at every row:
 *   1  the hall    the back wall and its light, with the pointer a little; on its floor, the jars' shadows and what it mirrors of them
 *   2  the word    the name of the jar you point at, or he is at, as large as the row leaves room for;
 *                  at the first row, else, "The collection": the heading itself
 *   3  the jars    live (shelf-jars.js): the word, and he, when he goes round behind them, are seen through their glass
 *   4  him         the word parts where he stands for that jar: no letter is lost behind him
 *
 * The word is drawn (a canvas for each row, between the jars and him), so what
 * is read out is the document's own: the heading and the labels stay in it.
 * From 1000 px and at full motion, where he is.
 */
import { dawn } from './hall-dawn.js';
import '../styles/shelf-layers.css';
import { asset } from '../core/asset.js';
import { gsap } from '../core/motion.js';

const HALL = '/him/about/room';
const NEAR = { lit: 5, mid: 12 }; // px each layer goes with the pointer, at most
const ROOM = '(min-width: 1000px) and (min-height: 560px)';
const FACE = '"Big Shoulders Display Variable", "Big Shoulders Display", sans-serif';
const COLLECTION = 'The collection';
// (a capital in the middle of a word, or a space, is where it parts best)
const NAMES = {
  'claims-workbench': 'Claims',
  athletevision: 'AthleteVision',
  neernaadi: 'NeerNaadi',
  'mission-builder-3d': 'Mission Builder',
  courier: 'Courier',
  attendance: 'Attendance',
  'indoor-tracking': 'Indoor Tracking',
  observex: 'ObserveX',
  'kps-cleano': 'Clean-O',
  adraf: 'ADRAF',
  airdraw: 'AirDraw',
};
const FRONT = 0.868; // of a jar's picture, from its top: its base's front edge
const MIRRORED = 0.2; // ...and how far down the floor it is mirrored
const SOFT = 0.75; // the floor's pixels to one of the page's: it needn't be sharp
const TALL = 2.75; // units its capitals are high, at most
const FOOT = 3.15; // units (the jar's) above his floor it stands: behind his head and the empty tops of the glass, over what is in it
const PART = 0.3; // units it keeps from him, where he reaches farthest (manifest: clear)
const WHOLE = 0.96; // how much of the best size it may lose to stay in one piece, to one side of him
const BROKEN = 0.5; // ...and to part between two words, or at a capital, and not in the middle of one
const UP = 0.62; // s a letter takes to come up
const EACH = 0.022; // s one comes after the other, from where it parts
const OUT = 0.3; // s the word before it takes to go

/** A jar's picture, once it is here. */
const shown = (j) => {
  const im = j.m.querySelector('img');
  return im?.complete && im.naturalWidth ? im : null;
};
const out5 = (u) => 1 - (1 - u) ** 5;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

export class ShelfLayers {
  /** The shelf takes the height it has with its halls, before anything of it is there: later it would push whoever is below it down. */
  static hold(shelf, on = true) {
    on &&= matchMedia(ROOM).matches;
    shelf.classList.toggle('is-layered', on);
    shelf.previousElementSibling?.classList.toggle('is-word', on);
  }

  constructor(cameo) {
    this.mirrors = new Map(); // a jar -> how the floor mirrors it
    this.c = cameo;
    this.mq = matchMedia(ROOM);
    this.rows = [];
    this.pen = document.createElement('canvas').getContext('2d');
    this.there = this.mq.matches;
    ShelfLayers.hold(cameo.shelf);
    // (Its letters are drawn: not before they have come.)
    document.fonts.load(`800 200px ${FACE}`, COLLECTION).then(() => {
      this.type = true;
      this.rows.forEach((r) => (r.laid = null));
    });
  }

  /** The rows have been measured (shelf-cameo.js). */
  measure() {
    const { c } = this;
    if (this.mq.matches !== this.there) {
      this.there = this.mq.matches;
      ShelfLayers.hold(c.shelf);
    }
    while (this.rows.length > (this.there ? c.rows.length : 0)) {
      const r = this.rows.pop();
      this.drop(r);
    }
    if (!this.there) return;
    c.rows.forEach((row, k) => {
      const r = (this.rows[k] ??= this.make());
      const big = row.jars.reduce((a, j) => (j.w > a.w ? j : a));
      const { u } = c;
      const feet = big.oy + c.M.floor * u;
      // From over the tallest letters to the floor he stands on, as wide as the window.
      r.feet = feet;
      r.base = feet - FOOT * big.v;
      r.top = r.base - (TALL + 0.25) * u;
      r.h = FOOT * big.v + (TALL + 0.6) * u;
      const [up, down] = [r.base - (TALL + 1.1) * u, feet + 2.6 * u]; // the hall's edges
      r.up = up;
      const s = r.canvas.style;
      s.top = `${r.top}px`;
      s.width = `${c.W}px`;
      s.height = `${r.h}px`;
      const first = row.jars[0].el;
      const last = c.rows[0].jars.at(-1).el;
      r.left = c.left + first.offsetLeft;
      r.right = c.left + last.offsetLeft + last.offsetWidth;
      const wide = Math.max(1.18 * c.W, 24.5 * u);
      Object.assign(r.hall.style, { left: `${-c.left}px`, width: `${c.W}px`, top: `${up}px`, height: `${down - up}px` });
      for (const im of r.hall.querySelectorAll('img')) im.style.top = `${feet - up + 1.55 * u - wide / 2.4}px`;
      r.shaded = null;
      r.laid = null;
    });
  }

  make() {
    const { c } = this;
    const hall = document.createElement('div');
    hall.className = 'sl-hall';
    hall.setAttribute('aria-hidden', 'true');
    hall.innerHTML = ['lit', 'mid'].map((k) => `<img class="sl-room is-${k}" src="${asset(`${HALL}/${k}.webp`)}" alt="" decoding="async" fetchpriority="high">`).join('') + '<canvas class="sl-shade"></canvas>';
    c.shelf.prepend(hall);
    const canvas = document.createElement('canvas');
    canvas.className = 'sl-word';
    c.root.prepend(canvas);
    const to = [...hall.querySelectorAll('img')].map((im) => [gsap.quickTo(im, 'x', { duration: 1.1, ease: 'power3.out' }), im.classList.contains('is-mid') ? NEAR.mid : NEAR.lit]);
    const shade = hall.lastElementChild;
    dawn(hall);
    return { hall, canvas, shade, ctx: canvas.getContext('2d'), dark: shade.getContext('2d'), to, now: null, old: null };
  }

  drop(r) {
    r.canvas.remove();
    r.hall.remove();
  }

  /** What a row says, and where he stands when it does. */
  says(k) {
    const { c } = this;
    const id = [c.want, c.act].find((i) => i && c.jars.get(i)?.row === k);
    if (id) return { text: NAMES[id] ?? id, x: c.jars.get(id).x, by: c.jars.get(id).a.clear };
    if (k) return null;
    const still = !c.gone && c.row === 0 && !c.script;
    return { text: COLLECTION, x: still ? c.x : (this.rows[0].now?.text === COLLECTION ? this.rows[0].now.at : c.rows[0].jars[0].x) };
  }

  step(dt) {
    const { c } = this;
    if (!this.there || !this.type) return;
    const u = c.pointer ? c.pointer.x / innerWidth - 0.5 : 0;
    this.rows.forEach((r, k) => {
      if (!c.rows[k]) return;
      const y = c.top + r.top;
      r.on = y < innerHeight + 40 && y + r.h > -40;
      if (!r.on) return;
      for (const [to, far] of r.to) if (r.u !== u) to(-2 * u * far);
      r.u = u;
      const s = this.says(k);
      const key = s ? `${s.text}|${Math.round(s.x)}` : null;
      if (key !== (r.now?.key ?? null)) {
        if (r.now && r.now.t > 0.05) r.old = { ...r.now, gone: 0 };
        // (Said already, and he only stands elsewhere now: it moves over, it isn't said again.)
        r.now = s ? { key, text: s.text, at: s.x, by: s.by, t: r.now?.text === s.text ? 9 : r.old ? -0.12 : 0 } : null;
        r.laid = null;
      }
      if (r.now) r.now.t += dt;
      if (r.old && (r.old.gone += dt) > OUT) (r.old = null), (r.laid = null);
    });
  }

  /** Where each letter goes: as large as fits to both sides of him, parted where that is largest. */
  lay(r, w) {
    const { c, pen } = this;
    const { u } = c;
    pen.font = `800 100px ${FACE}`;
    pen.letterSpacing = '-1.5px';
    const n = w.text.length;
    const to = Array.from({ length: n + 1 }, (_, i) => pen.measureText(w.text.slice(0, i)).width / 100); // em, up to each letter
    const cap = pen.measureText('H').actualBoundingBoxAscent / 100;
    const most = (TALL * u) / cap;
    const x = w.at + c.left;
    const [near, far] = (w.by ?? c.M.clear).map((v, i) => x + (v + (i ? PART : -PART)) * u);
    let best = null;
    for (let i = 0; i <= n; i++) {
      const gap = w.text[i] === ' ';
      const [a, b] = [to[i], to[n] - to[gap ? i + 1 : i]];
      if (w.text[i - 1] === ' ') continue;
      const f = Math.min(most, a ? (near - r.left) / a : 1e9, b ? (r.right - far) / b : 1e9);
      const good = f * (!i || i === n ? WHOLE : gap || (/[a-z]/.test(w.text[i - 1]) && /[A-Z]/.test(w.text[i])) ? 1 : BROKEN);
      if (!best || good > best.good) best = { good, f, i, gap };
    }
    const { f, i, gap } = best;
    const letters = [];
    for (let k = 0; k < n; k++) {
      if (w.text[k] === ' ') continue;
      letters.push({ s: w.text[k], x: k < i ? near - (to[i] - to[k]) * f : far + (to[k] - to[gap ? i + 1 : i]) * f, far: k < i ? i - 1 - k : k - i - (gap ? 1 : 0) });
    }
    return { f, cap: cap * f, letters };
  }

  /** The floor under a row's jars: each in its own shadow, and mirrored in the polish, as far as it is lit. */
  ground(r, row) {
    const { c } = this;
    const { dark: g, shade } = r;
    const [w, h] = [c.W, r.hall.offsetHeight];
    const px = SOFT;
    [shade.width, shade.height] = [Math.round(w * px), Math.round(h * px)];
    g.setTransform(px, 0, 0, px, 0, 0);
    for (const j of row.jars) {
      const [x, y] = [c.left + j.cx, j.cy - j.w / 2 + FRONT * j.w - r.up]; // the middle of its front edge
      g.save();
      g.translate(x, y - 0.035 * j.w);
      g.scale(1, 0.24);
      const s = g.createRadialGradient(0, 0, 0.16 * j.w, 0, 0, 0.42 * j.w);
      s.addColorStop(0, 'rgba(3, 2, 8, 0.92)');
      s.addColorStop(0.45, 'rgba(3, 2, 8, 0.5)');
      s.addColorStop(1, 'rgba(3, 2, 8, 0)');
      g.fillStyle = s;
      g.fillRect(-0.45 * j.w, -0.45 * j.w, 0.9 * j.w, 0.9 * j.w);
      g.restore();
      const m = this.mirrored(j);
      if (m) g.drawImage(m, x - j.w / 2, y, j.w, MIRRORED * j.w);
    }
  }

  /** A jar as the floor mirrors it. It is kept: its picture is big, and unpacked on the spot. null: that isn't here yet. */
  mirrored(j) {
    const im = shown(j);
    if (!im) return null;
    const of = `${im.currentSrc} ${j.w}`;
    if (this.mirrors.get(j.m)?.of === of) return this.mirrors.get(j.m).m;
    const px = SOFT;
    const m = document.createElement('canvas');
    [m.width, m.height] = [Math.round(j.w * px), Math.round(MIRRORED * j.w * px)];
    const q = m.getContext('2d');
    q.filter = 'blur(1.2px)';
    q.setTransform(px, 0, 0, -px, 0, FRONT * j.w * px);
    q.drawImage(im, 0, 0, j.w, j.w);
    q.filter = 'none';
    q.setTransform(1, 0, 0, 1, 0, 0);
    q.globalCompositeOperation = 'destination-in';
    const f = q.createLinearGradient(0, 0, 0, m.height);
    f.addColorStop(0, 'rgba(0, 0, 0, 0.36)');
    f.addColorStop(1, 'rgba(0, 0, 0, 0)');
    q.fillStyle = f;
    q.fillRect(0, 0, m.width, m.height);
    this.mirrors.set(j.m, { of, m });
    return m;
  }

  draw() {
    const { c } = this;
    if (!this.there || !this.type) return;
    this.rows.forEach((r, k) => {
      const row = c.rows[k];
      if (!row || !r.on) return;
      const seen = row.jars.map((j) => +!!shown(j)).join();
      if (seen !== r.shaded) {
        // One jar to a picture of the page, and the floor when they are all done: it is still below the window then.
        const next = c.raf && row.jars.find((j) => shown(j) && !this.mirrors.has(j.m));
        if (next) this.mirrored(next);
        else (r.shaded = seen), this.ground(r, row);
      }
      const moving = r.old || (r.now && r.now.t < UP + 16 * EACH + 0.1);
      const key = `${r.now?.key}`;
      if (!moving && key === r.laid) return;
      r.laid = key;
      const dpr = Math.min(1.5, devicePixelRatio || 1);
      const { canvas, ctx } = r;
      const [w, h] = [Math.round(c.W * dpr), Math.round(r.h * dpr)];
      if (canvas.width !== w || canvas.height !== h) [canvas.width, canvas.height] = [w, h];
      canvas.style.visibility = r.now || r.old ? 'visible' : 'hidden';
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, c.W, r.h);
      const base = r.base - r.top;
      for (const t of [r.old, r.now]) {
        if (!t) continue;
        const L = (t.lay ??= this.lay(r, t));
        ctx.font = `800 ${L.f}px ${FACE}`;
        const g = ctx.createLinearGradient(0, base - L.cap, 0, base);
        g.addColorStop(0, '#f1ecff');
        g.addColorStop(0.45, '#d9d0f4');
        g.addColorStop(1, 'rgba(163, 146, 222, 0.62)');
        ctx.fillStyle = g;
        for (const q of L.letters) {
          const e = t.gone === undefined ? out5(clamp((t.t - q.far * EACH) / UP, 0, 1)) : 1;
          ctx.globalAlpha = 0.94 * e * (t.gone === undefined ? 1 : 1 - clamp(t.gone / OUT, 0, 1));
          if (ctx.globalAlpha > 0.004) ctx.fillText(q.s, q.x, base + (1 - e) * 0.42 * L.cap);
        }
      }
      ctx.globalAlpha = 1;
    });
  }

  leave() {
    this.rows.forEach((r) => this.drop(r));
    this.rows = [];
    ShelfLayers.hold(this.c.shelf, false);
  }
}
