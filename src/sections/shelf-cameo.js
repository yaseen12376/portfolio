/**
 * The collection: he goes round the jars (shelf-layers.js: the hall and the words behind him).
 *
 * He stands in a gap between two of them, hands behind his back. Point at a
 * jar (or tab to it) and he walks to it, behind the jar that's in between, so
 * the one you're looking at is never covered, and has something of his own to
 * do there: he reads the claims file with a fingertip on the glass, leans on
 * the courier's jar as one waits for a parcel, raps the tracker's and listens
 * to it ring... Left to himself he goes round the row once, then stays.
 *
 * ── How he moves ────────────────────────────────────────────────────────
 * Not a film, places to be in (as toolkit-cameo.js): he rests facing the jar
 * on his left (L) or the one on his right (R), and every set of frames begins
 * and ends at one of those (scripts/blender/character/anim/acts/shelf.py). What he
 * does next is a list of frames (`script`), and each frame says where on the
 * floor it is: the page never slides him along between two of them, or his
 * planted foot would slide too.
 *   go      out of the gap and round behind the jars
 *   walk    two steps, round and round, till he is at the next gap
 *   stop    out of there, toward you, to facing the jar on that side
 *   turn    from facing the jar on his left, past you, to the one on his right; and back
 *   you     looks round at you
 *   idle    stands there, breathing: round and round, till there's something to do
 *   <id>.in, <id>.do   to what he does at that jar, and what he does
 * The steps are the jars' distance: it comes to within 2% of a whole number
 * of them, which is taken up over the whole way.
 *   He walks at 60 frames a second and does the rest at 30: one of a screen's
 * frames to each of his, or two, never now one and now two, which would be
 * seen as a stutter (tick() keeps count of them, not of the time). So when
 * he's wanted elsewhere he lets go and turns at twice the pace, not half as
 * quick again; his walk has one pace, the one his legs have.
 *
 * ── Behind glass ────────────────────────────────────────────────────────
 * The jars are live, and see-through (shelf-jars.js): behind them he lies under
 * them, and is seen through their glass; before them he lies over them.
 * What lies under them is not bent by their glass, and his shoes, further back
 * on the floor and so higher on the page than a jar's foot, looked as if they
 * stood in it. So the part of him within a glass's outline is drawn as glass
 * shows it (through): pressed together at its edges, and lost in the dark over
 * its foot.
 *
 * Nothing here takes the pointer: the jars work as they do without him. He is
 * here with a mouse, from 1000 px, at full motion.
 */
import { isCoarsePointer } from '../core/device.js';
import { NEAR, ahead } from '../core/line.js';
import { motionLevel, onMotionChange } from '../core/motion-pref.js';
import { FrameParts, closing, lidsAt, manifest } from '../character/frames.js';
import { ShelfLayers } from './shelf-layers.js';

const BASE = '/him/shelf/';
const WIDE = '(min-width: 1000px)';

const SURE = 0.14; // s the pointer rests on a jar before he goes to it
const LINGER = 1.1; // s he stays at what he's doing after it has left
const AGAIN = [2.6, 5]; // s he looks at it before he does it again, while it's pointed at: the first time, after that
const ALONE = [4.5, 7]; // s before he goes on by himself: when he has just come, after that
const GLANCE = [5, 9]; // s between his looks round at you
const LOOK = 1.5; // s of one
const EDGE = 1.3; // units past the screen's edge, where he is out of sight
const FADE = 22; // frames, behind a jar, in which he's gone, or there
const BEHIND = 0.35; // units behind the jars' middles: from here on they are before him
const BEND = 0.13; // how much further out a glass's very edge shows what is behind it (of its radius)
const DARK = [[0, 0.02], [0.5, 0.05], [0.74, 0.16], [0.9, 0.62], [1, 0.94]]; // how much of him is lost in the dark behind the foot of a jar, from the glass's top to there (the glass itself is clear)
const FOOT = 0.735; // (where that is on the page: his units under the jar's middle)
const UNDER = 1; // (z-index: between the names in the hall and the jars...)
const OVER = 4; // (...and over all of it)
const DUE = 1e-4; // s: a frame this near its time is due
const HURRY = { out: 2, turn: 2 }; // how much quicker he goes about it when he's wanted
const FPS = 30; // what he does, but for walking

const sign = { L: -1, R: 1 };
const side = (d) => (d > 0 ? 'R' : 'L');
const other = (s) => (s === 'L' ? 'R' : 'L');
const two = (i) => String(i).padStart(2, '0');
const restAt = (face) => `rest_${two('LR'.indexOf(face))}`;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const mix = (a, b, u) => a + (b - a) * u;
const ease = (u) => u * u * (3 - 2 * u);
const rnd = ([a, b]) => a + Math.random() * (b - a);

export function initShelfCameo() {
  const shelf = document.querySelector('#work-shelf');
  if (shelf) new ShelfCameo(shelf).start();
}

class ShelfCameo {
  constructor(shelf) {
    this.shelf = shelf;
    this.mq = matchMedia(WIDE);
    this.pointer = null; // on the screen
    this.manual = false; // a test steps him itself (step)
  }

  get mode() {
    return motionLevel() === 'full' && this.mq.matches && !isCoarsePointer() ? 'live' : null;
  }

  start() {
    ShelfLayers.hold(this.shelf, !!this.mode); // (its height, at once)
    const change = () => this.mode !== this.is && this.set();
    this.mq.addEventListener('change', change);
    onMotionChange(change);
    const io = new IntersectionObserver(
      ([e]) => {
        if (!e.isIntersecting) return;
        io.disconnect();
        this.near = true;
        this.set();
      },
      { rootMargin: NEAR },
    );
    io.observe(this.shelf);
    ahead(async () => this.mode && (await this.whole()).lead('ways', this.entrance));
  }

  /** All there is of him here. */
  async whole() {
    this.M = await manifest(BASE);
    return (this.frames ||= new FrameParts(this.M, BASE, this.shelf));
  }

  /** What he comes in with, from the left as he does by himself, and stands there with. */
  get entrance() {
    const all = (set, n = this.M.sets[set].n) => Array.from({ length: n }, (_, i) => `${set}_${two(i)}`);
    return [restAt('R'), ...all('walkR'), ...all('stopR'), ...all('idleR', 24)];
  }

  async set() {
    if (!this.near) return;
    this.leave();
    this.is = this.mode;
    if (!this.is) return void ShelfLayers.hold(this.shelf, false);
    const on = (this.here = new AbortController());
    try {
      const frames = await this.whole();
      // Rough clay frames are for trying the movement: never on the live site.
      if (this.M.clay && !import.meta.env.DEV) return;
      if (on.signal.aborted) return;
      this.build(on.signal); // (the hall and the words don't wait for him)
      const lead = frames.lead('ways', this.entrance);
      await Promise.all([lead, frames.fetch('ways')]);
    } catch (err) {
      console.warn('[shelf-cameo]', err);
      if (on.signal.aborted) return;
      this.leave();
      ShelfLayers.hold(this.shelf, false);
    }
  }

  // ------------------------------------------------------------ the page
  build(signal) {
    const { shelf, M } = this;
    const root = (this.root = document.createElement('div'));
    this.laid = null;
    root.className = 'sh-him';
    root.setAttribute('aria-hidden', 'true');
    root.innerHTML = '<canvas class="sh-glass"></canvas><canvas class="sh-fig"></canvas><canvas class="sh-air"></canvas>';
    [this.over, this.canvas, this.air] = root.children;
    this.canvas.width = Math.round(M.box[2] * M.px);
    this.canvas.height = Math.round(M.box[3] * M.px);
    // A CPU canvas, as clip-player.js: the compositor would keep every frame.
    this.ctx = this.canvas.getContext('2d', { willReadFrequently: true });
    this.glx = this.over.getContext('2d');
    this.arx = this.air.getContext('2d');
    shelf.append(root);
    this.layers = new ShelfLayers(this);

    this.measure();
    const ro = new ResizeObserver(() => this.measure());
    ro.observe(shelf);
    ro.observe(document.documentElement);
    addEventListener(
      'pointermove',
      (e) => {
        if (e.pointerType !== 'mouse') return;
        this.pointer = { x: e.clientX, y: e.clientY };
        this.focused = null;
      },
      { passive: true, signal },
    );
    document.documentElement.addEventListener('pointerleave', () => (this.pointer = null), { signal });
    shelf.addEventListener('focusin', (e) => (this.focused = e.target.matches(':focus-visible') ? e.target.closest('.piece')?.dataset.id : null), { signal });
    shelf.addEventListener('focusout', () => (this.focused = null), { signal });

    const io = new IntersectionObserver(
      ([e]) => {
        this.visible = e.isIntersecting;
        if (this.visible) this.play();
        else {
          this.stop();
          this.frames.clear();
          this.reset();
          this.draw();
        }
      },
      { rootMargin: '60px 0px' },
    );
    io.observe(shelf);
    this.watching = [ro, io];
    this.reset();
    if (import.meta.env.DEV) (window.__cameos ||= {}).shelf = this;
  }

  /** Nowhere to be seen. */
  reset() {
    Object.assign(this, {
      t: 0,
      gone: true,
      row: null, // which row he is at
      x: 0, // where in the shelf he stands (px), and where his picture's middle is down it
      oy: 0,
      face: 'R', // L, S, R
      act: null, // the jar he is at something at
      script: null, // the frames he is on his way through
      i: 0,
      acc: 0,
      fade: 1, // how much of him is seen: less when he's left behind, almost off the screen
      frame: null,
      want: null,
      over_: null, // what the pointer is over, and since when
      seen: -9,
      since: 0, // when he last came to rest
      blink: 2,
      idle: 0, // how far round his breathing he is, in frames
      times: 0,
      tour: null,
      been: new Set(),
      pause: rnd(ALONE),
      glance: rnd(GLANCE),
      calm: 0,
      marks: [],
      stalls: 0,
    });
    this.drawn = null;
  }

  measure() {
    const { shelf, M } = this;
    // (Behind an open case study the shelf has no size, and his way along it would have no end: what was measured last still holds.)
    if (this.rows && !shelf.offsetWidth) return;
    const pieces = [...shelf.querySelectorAll(':scope > .piece')];
    const left = shelf.getBoundingClientRect().left;
    this.left = left;
    this.W = document.documentElement.clientWidth;
    const rows = [];
    for (const el of pieces) {
      const m = el.querySelector('.media');
      const a = M.acts[el.dataset.id];
      if (!m || !a) continue;
      // Where it's laid out, not where it's drawn: they slide in as they're revealed.
      const w = m.offsetWidth;
      const j = { id: el.dataset.id, el, m, a, w, cx: el.offsetLeft + m.offsetLeft + w / 2, cy: el.offsetTop + m.offsetTop + m.offsetHeight / 2, bottom: el.offsetTop + m.offsetTop + m.offsetHeight };
      const row = rows.find((r) => Math.abs(r.bottom - j.bottom) < 6);
      row ? row.jars.push(j) : rows.push({ bottom: j.bottom, jars: [j] });
    }
    this.jars = new Map();
    this.u = Math.max(...rows.flatMap((r) => r.jars.map((j) => j.w))) / M.units;
    rows.forEach((r, k) => {
      for (const j of r.jars) {
        j.row = k;
        j.v = j.w / M.units;
        j.oy = j.cy + M.floor * (j.v - this.u); // his feet on its own floor
        j.x = j.cx - sign[j.a.side] * j.a.dist * this.u;
        this.jars.set(j.id, j);
      }
      // Two he needn't reach: he does that from where he stands for the other jar of the gap.
      for (const j of r.jars) {
        const o = j.a.free && r.jars.find((q) => q !== j && !q.a.free && Math.abs(q.x - j.x) < 0.9 * this.u);
        if (o) j.x = o.x;
      }
      // ...or, alone in its gap, from where his steps to it come out even.
      for (const j of r.jars) {
        const o = r.jars.filter((q) => Math.abs(q.x - j.x) > 2).sort((a, b) => Math.abs(a.x - j.x) - Math.abs(b.x - j.x))[0];
        if (!j.a.free || !o || r.jars.some((q) => q !== j && Math.abs(q.x - j.x) < 2)) continue;
        const ends = M.sets.goR.x.at(-1) + M.sets.stopR.x.at(-1);
        const far = Math.abs(j.x - o.x) / this.u;
        const fit = ends + M.stride * Math.max(0, Math.round((far - ends) / M.stride));
        if (Math.abs(fit - far) < 0.45) j.x = o.x + Math.sign(j.x - o.x) * fit * this.u;
      }
    });
    this.rows = rows;
    this.layers?.measure();
    const laid = [left, this.W, ...[...this.jars.values()].flatMap((j) => [j.x, j.oy, j.w])].map((v) => v.toFixed(1)).join();
    if (laid === this.laid) return;
    this.laid = laid;
    const s = this.canvas.style;
    s.width = `${M.box[2] * this.u}px`;
    s.height = `${M.box[3] * this.u}px`;
    s.transformOrigin = `0 ${(M.box[1] + M.floor) * this.u}px`;
    this.root.style.left = `${-left}px`;
    this.root.style.width = `${this.W}px`;
    // Laid out anew under him: he stands where he would.
    if (!this.gone && !this.script && this.row !== null) {
      const at = this.act ? this.jars.get(this.act) : rows[this.row]?.jars.reduce((b, q) => (Math.abs(q.x - this.x) < Math.abs(b.x - this.x) ? q : b));
      if (at) [this.x, this.oy] = [at.x, at.oy];
    } else if (!this.gone && this.script) this.gone = true;
    this.drawn = null;
  }

  // -------------------------------------------------------- what he's after
  point() {
    const r = this.shelf.getBoundingClientRect();
    this.top = r.top;
    let id = null;
    if (this.focused) id = this.focused;
    else if (this.pointer) {
      const [x, y] = [this.pointer.x - r.left, this.pointer.y - r.top];
      for (const j of this.jars.values()) if (x >= j.el.offsetLeft && x <= j.el.offsetLeft + j.el.offsetWidth && y >= j.el.offsetTop && y <= j.el.offsetTop + j.el.offsetHeight) id = j.id;
    }
    // Crossed on the way to another, a jar isn't asked for yet.
    if (id !== this.over_?.id) this.over_ = { id, since: this.t };
    if (id) {
      this.seen = this.t;
      this.tour = null;
      if (this.t - this.over_.since >= SURE) this.want = id;
    } else if (this.want && !this.tour && this.t - this.seen > LINGER) this.want = null;
  }

  /** How much of a row's jars is on the screen, and the row nearest its middle. */
  onScreen(k) {
    const r = this.rows[k];
    const b = this.top + r.bottom;
    const h = r.jars[0].w;
    return clamp((Math.min(b, innerHeight) - Math.max(b - h, 0)) / h, 0, 1);
  }

  middle() {
    let best = null;
    this.rows.forEach((r, k) => {
      const d = Math.abs(this.top + r.bottom - r.jars[0].w / 2 - innerHeight * 0.52);
      if (this.onScreen(k) > 0.6 && (!best || d < best.d)) best = { k, d };
    });
    return best?.k ?? null;
  }

  // ------------------------------------------------------------- his scripts
  /** Frames a..b of a set, where he is. */
  run(set, a, b, fps, more) {
    const out = [];
    for (let i = a, d = Math.sign(b - a) || 1; (b - i) * d >= 0; i += d) out.push({ n: `${set}_${two(i)}`, x: this.x, oy: this.oy, y: 0, fps, i, ...more });
    return out;
  }

  rest(face = this.face) {
    return { n: restAt(face), x: this.x, oy: this.oy, y: 0, fps: FPS };
  }

  /** Round to the jar on his other side. */
  turning(to) {
    const n = this.M.sets.turn.n - 1;
    return { what: 'turn', f: [...(to === 'R' ? this.run('turn', 1, n, FPS) : this.run('turn', n, 1, FPS)), this.rest(to)], face: to, end: () => (this.face = to) };
  }

  /** From x0 (at a gap, or along the lane) to x1 (a gap, or off the edge); along the lane no more than so many steps. */
  way(x0, x1, { from = true, to = true, most = 99, oy0 = this.oy, oy1 = this.oy, row = this.row } = {}) {
    const { M, u } = this;
    const d = Math.sign(x1 - x0);
    const s = side(d);
    const { [`go${s}`]: go, [`walk${s}`]: lane } = M.sets;
    const S = M.stride;
    const ends = d * ((from ? go.x.at(-1) : 0) + (to ? M.sets[`stop${s}`].x.at(-1) : 0));
    const far = Math.abs(x1 - x0) / u;
    // (three steps to a gap: from one to the next he needs none along the lane between, to the one after that three)
    const n = from && to ? Math.max(0, Math.round((far - ends) / S)) : clamp(Math.round((far - ends) / S), 1, most);
    // Out of a gap he comes on the foot nearest to us; after an odd number of steps he stops on the other.
    const odd = from && to && n % 2 === 1;
    const [last, stop] = this.stopping(s, odd);
    const k = from && to ? far / (ends + n * S) : 1;
    const start = from ? x0 : x1 - d * (ends + n * S) * u;
    const f = [];
    let at = 0; // (units, along the way he goes: the sets' own x is too, to the left it's below 0)
    const put = (set, i, x, y) => f.push({ n: `${set}${s}_${two(i)}`, x: start + (d * at + x) * k * u, y, fps: go.fps });
    if (from) {
      for (let i = 1; i <= go.n; i++) put('go', i, go.x[i], go.y[i]);
      at += d * go.x.at(-1);
    }
    // two steps round and round; into a gap it ends as that side's foot has landed
    const p = from ? 0 : (M.step * n) % lane.n;
    const along = (i) => Math.floor(i / lane.n) * lane.x.at(-1) + lane.x[i % lane.n];
    for (let i = 1; i <= n * M.step; i++) put('walk', (p + i) % lane.n, along(p + i) - along(p), lane.y[(p + i) % lane.n]);
    at += n * S;
    const stops = f.length;
    if (to) {
      for (let i = 1; i < stop.n; i++) put(last, i, stop.x[i], stop.y[i]);
      f.push({ n: restAt(s), x: x1, y: 0, fps: go.fps });
    }
    this.floors(f, x0, x1, oy0, oy1, row);
    return { what: to ? 'trip' : 'leave', f, face: s, d, to: x1, stops: to ? stops : 0, lane: from ? go.n : 0, odd };
  }

  /** The way he stops, going to that side: its name and its set. */
  stopping(s, odd) {
    const name = odd ? 'odd' : 'stop';
    return [name, this.M.sets[`${name}${s}`]];
  }

  /** From one floor to another (the small jars stand lower) while his feet are behind the jar between. */
  floors(f, x0, x1, oy0, oy1, row) {
    const jar = this.rows[row].jars.find((j) => (j.cx - x0) * (j.cx - x1) < 0);
    const r = jar ? 1.25 * jar.v : 1;
    const d = Math.sign(x1 - x0);
    for (const q of f) q.oy = jar ? mix(oy0, oy1, ease(clamp((d * (q.x - jar.cx) + r) / (2 * r), 0, 1))) : oy1;
  }

  /** On his way to one jar, and one further on is asked for: he walks on, past the gap he was going to. */
  further() {
    const { script: s, M, u } = this;
    const j = this.want && this.jars.get(this.want);
    if (!s?.stops || this.i > s.stops || !j || j.row !== this.row || s.d * (j.x - s.to) < 2 * u) return;
    const lane = M.sets[`walk${s.face}`];
    const from = s.f[s.stops - 1].x;
    const till = j.x - M.sets[`stop${s.face}`].x.at(-1) * u;
    const n = Math.max(1, Math.round(Math.abs(till - from) / u / M.stride));
    // (he goes on with the foot whose turn it is)
    const p0 = s.odd ? M.step : 0;
    const odd = s.odd !== (n % 2 === 1);
    const [last, stop] = this.stopping(s.face, odd);
    const along = (i) => Math.floor(i / lane.n) * lane.x.at(-1) + lane.x[i % lane.n];
    const f = [];
    for (let i = 1; i <= n * M.step; i++) {
      const p = (p0 + i) % lane.n;
      const x = along(p0 + i) - along(p0);
      f.push({ n: `walk${s.face}_${two(p)}`, x: from + ((till - from) * x) / (s.d * n * M.stride), y: lane.y[p], fps: lane.fps });
    }
    const stops = s.stops + f.length;
    for (let i = 1; i < stop.n; i++) f.push({ n: `${last}${s.face}_${two(i)}`, x: till + stop.x[i] * u, y: stop.y[i], fps: lane.fps });
    f.push({ n: restAt(s.face), x: j.x, y: 0, fps: lane.fps });
    this.floors(f, s.to, j.x, s.f.at(-1).oy, j.oy, this.row);
    Object.assign(s, { f: [...s.f.slice(0, s.stops), ...f], stops, odd, to: j.x, end: () => Object.assign(this, { x: j.x, oy: j.oy, face: s.face }) });
  }

  trip(j) {
    const w = this.way(this.x, j.x, { oy1: j.oy });
    return { ...w, end: () => Object.assign(this, { x: j.x, oy: j.oy, face: w.face }) };
  }

  /** The jar beside x on that side: he can be gone behind it, or come from there. */
  beside(x, s, row) {
    return this.rows[row].jars.some((j) => sign[s] * (j.cx - x) > 0 && Math.abs(j.cx - x) < 4 * this.u);
  }

  /** In from the nearer edge; or, wanted there, from behind the jar beside it, so that he ends up facing the one he's wanted at. */
  enter(row, j) {
    const dist = { R: j.x + this.left, L: this.W - this.left - j.x }; // (walking right he comes from the left)
    let s = dist.R <= dist.L ? 'R' : 'L';
    let most = 99;
    if (this.want) {
      const by = [j.a.side, other(j.a.side)].find((q) => this.beside(j.x, other(q), row));
      if (by) [s, most] = [by, 1];
    }
    const from = s === 'R' ? -this.left - EDGE * this.u : this.W - this.left + EDGE * this.u;
    const w = this.way(from, j.x, { from: false, oy0: j.oy, oy1: j.oy, row, most });
    if (!w.f.every((q) => this.frames.has(q.n))) return null; // (still on their way)
    if (most === 1) w.f.forEach((q, i) => (q.a = ease(clamp(i / FADE, 0, 1))));
    Object.assign(this, { gone: false, row, been: new Set(), pause: 1.2 });
    return { ...w, what: 'enter', quick: most === 1, end: () => Object.assign(this, { x: j.x, oy: j.oy, face: s }) };
  }

  /** Off by the nearer edge, the way he faces if he can; or, wanted in another row, round behind the jar he faces, and gone. */
  exit() {
    const [l, r] = [this.x + this.left, this.W - this.left - this.x];
    const quick = this.want && this.beside(this.x, this.face, this.row);
    const s = quick ? this.face : l < r ? 'L' : 'R';
    if (this.face !== s) return this.turning(s);
    const w = this.way(this.x, s === 'L' ? -this.left - EDGE * this.u : this.W - this.left + EDGE * this.u, { to: false });
    const script = { ...w, end: () => (this.gone = true) };
    if (quick) this.vanish(script);
    return script;
  }

  /** He's on his way off, and wanted elsewhere: two steps behind the jars are enough. */
  vanish(s, n = Math.max(this.script === s ? this.i + FADE : 0, s.lane + 2 * this.M.step)) {
    const m = Math.min(s.f.length, n);
    s.f = s.f.slice(0, m).map((q, i) => ({ ...q, a: 1 - ease(clamp((i - m + FADE + 1) / FADE, 0, 1)) }));
    s.quick = true;
  }

  // ---------------------------------------------------------- what he does
  decide() {
    const { M } = this;
    const at = this.want && this.jars.get(this.want);
    const row = at ? at.row : this.middle();
    if (this.gone) {
      this.act = null;
      if (row === null || this.onScreen(row) < 0.45) return null;
      const script = this.enter(row, at || this.rows[row].jars[0]);
      if (script) this.rows[row].jars.forEach((j) => this.frames.fetch(j.id).catch(() => {}));
      return script;
    }
    if (!this.frames.got.has('ways')) {
      // (On his feet and breathing, till he has all his ways; left behind on the screen's far side, he comes in anew.)
      if (row !== null && row !== this.row && !this.onScreen(this.row)) this.gone = true;
      return null;
    }
    const rested = this.t - this.since;
    if (this.act) {
      const a = M.acts[this.act];
      if (this.want === this.act) {
        if (this.tour) {
          if (rested < 1.1) return null;
          this.tour = this.want = null;
        } else if (rested > AGAIN[Math.min(this.times - 1, 1)]) return this.doing();
        else return null;
      }
      // lets go: the way in, backwards
      const id = this.act;
      return {
        what: 'out',
        id,
        f: [...this.run(`${id}.in`, a.n - 1, 1, FPS), this.rest(a.side)],
        end: () => {
          this.act = null;
          this.face = a.side;
          this.pause = rnd(ALONE);
          this.glance = 1 + 1.6 * Math.random(); // ...and looks round: did you see that?
        },
      };
    }
    if (row !== null && row !== this.row) {
      // his row is all but gone, or another is asked for
      if (at || this.onScreen(this.row) < 0.5) return this.exit();
    }
    if (!at) {
      if (rested > this.pause && this.onScreen(this.row) > 0.7) {
        const next = this.rows[this.row].jars.filter((j) => !this.been.has(j.id)).sort((a, b) => Math.abs(a.x - this.x) - Math.abs(b.x - this.x))[0];
        if (next) {
          this.tour = this.want = next.id;
          return null;
        }
      }
      if (rested > this.glance) {
        const set = `you${this.face}`;
        const { n, whole } = M.sets[set];
        this.glance = rested + rnd(GLANCE);
        if (whole) return { what: 'you', f: [...this.run(set, 1, n, FPS), this.rest()], end: () => {}, keep: true };
        return { what: 'you', f: [...this.run(set, 1, n, FPS), ...Array.from({ length: Math.round(LOOK * FPS) }, () => this.run(set, n, n, FPS)[0]), ...this.run(set, n - 1, 1, FPS), this.rest()], end: () => {}, keep: true };
      }
      return null;
    }
    if (!this.frames.flows(at.id)) {
      this.frames.hurry(at.id).catch(() => {});
      if (Math.abs(at.x - this.x) < 2) return null;
    }
    const d = at.x - this.x;
    if (Math.abs(d) > 2) return this.face === side(d) ? this.trip(at) : this.turning(side(d));
    if (this.face !== at.a.side) return this.turning(at.a.side);
    this.been.add(at.id);
    this.times = 0;
    const { n } = at.a;
    return { what: 'in', id: at.id, f: this.run(`${at.id}.in`, 1, n, FPS), end: () => ((this.act = at.id), (this.next = this.doing())) };
  }

  doing() {
    const id = this.act;
    const a = this.M.acts[id];
    this.times++;
    this.marks = this.marks.filter((m) => m.what !== 'pen');
    return { what: 'do', id, f: [...this.run(`${id}.do`, 1, a.do - 1, FPS), { ...this.run(`${id}.in`, a.n, a.n, FPS)[0], i: a.do }], end: () => {} };
  }

  /** He was on his way to something that isn't wanted any more: the shortest way back. */
  mind() {
    const { script: s, i } = this;
    if (s?.what === 'leave' && this.want && !s.quick) this.vanish(s);
    // Still far off, coming in by himself: there's a shorter way to the one he's wanted at.
    if (s?.what === 'enter' && this.want && !this.tour && !s.quick && i < s.stops) {
      const j = this.jars.get(this.want);
      if (j.row !== this.row || Math.abs(j.x - s.f[i].x) > 8 * this.u) {
        Object.assign(s, { what: 'leave', stops: 0, end: () => (this.gone = true) });
        this.vanish(s, i + FADE);
      }
    }
    if (!s || s.turned || this.want === s.id) return;
    if (s.what === 'in') {
      const a = this.M.acts[s.id];
      const back = [...s.f.slice(0, Math.max(0, i)).reverse(), this.rest(a.side)];
      this.script = { what: 'out', f: back, turned: true, end: () => (this.face = a.side) };
      this.i = 0;
    } else if (s.what === 'do') {
      const n = s.f.length;
      const at = `${s.id}.in`;
      if (i < n / 2) (s.f = [...s.f.slice(0, i).reverse(), ...this.run(at, this.M.acts[s.id].n, this.M.acts[s.id].n, FPS)]), (this.i = 0);
      s.turned = true;
      s.rate = 2;
      this.marks = this.marks.filter((m) => m.what !== 'pen');
    } else if (s.what === 'you' && this.want) {
      const { n, whole } = this.M.sets[`you${this.face}`];
      if (whole && i > n / 2) s.rate = 2;
      else if (i < n) (s.f = [...s.f.slice(0, i).reverse(), this.rest()]), (this.i = 0);
      else if (i < s.f.length - n) this.i = s.f.length - n;
      s.turned = true;
    }
  }

  /** dt seconds on. */
  step(dt) {
    if (!this.u) return; // (first measured while a case study was open)
    this.t += dt;
    this.point();
    // His row has gone from the screen: so has he. Almost gone, and he's wanted at another: he isn't kept waiting for.
    if (!this.gone && this.row !== null) {
      const left = this.onScreen(this.row);
      const next = this.jars.get(this.want)?.row ?? this.middle() ?? this.row;
      this.fade = left < 0.35 && next !== this.row ? Math.max(0, this.fade - dt / 0.2) : Math.min(1, this.fade + dt / 0.2);
      if (!left || !this.fade) Object.assign(this, { gone: true, script: null, next: null, act: null, marks: [], fade: 1 });
    }
    if (this.gone) this.frame = null;
    this.mind();
    this.further();
    if (!this.script) this.take();
    const going = this.script;
    if (going) {
      going.rate ||= (this.want && !this.tour && HURRY[going.what]) || 1;
      this.acc += dt * going.rate;
      // One frame after the other, each in its place: none is left out, and none shown before it's there.
      while (this.acc > DUE && this.script) {
        const s = this.script;
        if (this.i >= s.f.length) {
          if (!s.keep) this.since = this.t;
          this.script = null;
          s.end?.();
          if (!this.gone) this.take(this.acc / s.rate);
          continue;
        }
        const f = s.f[this.i];
        if (!this.manual && !this.frames.ready(f.n)) {
          this.stalls++;
          this.acc = 0;
          break;
        }
        this.frame = f;
        this.acc -= 1 / f.fps;
        this.i++;
        if (s.what === 'do' && !s.turned) this.mark(s.id, f.i);
      }
    }
    const s = this.script;
    // At a jar he may be called away at any moment: his first steps back out stay ready all the while.
    const back = s?.what === 'do' ? [1, 2, 3, 4].map((i) => `${s.id}.in_${two(this.M.acts[s.id].n - i)}`) : [];
    if (s) this.frames.ask([...s.f.slice(Math.max(0, this.i - 1), this.i + 30).map((f) => f.n), ...back, ...(this.i > s.f.length - 14 ? (s.what === 'in' ? this.run(`${s.id}.do`, 1, 8, FPS).map((f) => f.n) : this.ahead(s.face || this.face)) : [])].filter((n) => this.M.frames[n]));
    else if (!this.gone) {
      this.frame = this.act ? this.run(`${this.act}.in`, this.M.acts[this.act].n, this.M.acts[this.act].n, FPS)[0] : this.breathing(dt);
      const a = this.act && this.M.acts[this.act];
      this.frames.ask([this.frame.n, ...(a ? [1, 2, 3, 4].flatMap((i) => [`${this.act}.do_${two(i)}`, `${this.act}.in_${two(a.n - i)}`]) : [...this.ahead(this.face), ...[1, 2, 3].map((i) => `you${this.face}_${two(i)}`), ...[-6, -3, 1, 2, 3].map((i) => `idle${this.face}_${two((Math.floor(this.idle) + i + this.M.sets.idleL.n) % this.M.sets.idleL.n)}`)])].filter((n) => this.M.frames[n]));
    }
    this.calm += ((this.act && !going ? 1 : 0) - this.calm) * (1 - Math.exp(-3 * dt));
    // He blinks where there's a picture of it.
    if (this.blink > 0 && this.blink <= dt && !(this.frame && this.M.frames[`${this.frame.n}b`])) this.blink += dt;
    this.blink -= dt;
    if (this.blink < -0.25) this.blink = 1.6 + 3.4 * Math.random();
    this.lids = lidsAt(-this.blink);
    this.layers?.step(dt);
    for (const m of this.marks) m.t += dt;
    this.marks = this.marks.filter((m) => m.t < m.T);
  }

  /** At rest. (While he blinks he's held.) */
  breathing(dt) {
    const set = `idle${this.face}`;
    const { n, fps } = this.M.sets[set];
    const next = (this.idle + (this.lids ? 0 : dt * fps)) % n;
    const k = Math.floor(next);
    const f = k ? this.run(set, k, k, fps)[0] : this.rest();
    if (this.manual || this.frames.ready(f.n)) this.idle = next;
    const at = Math.floor(this.idle);
    return at === k ? f : at ? this.run(set, at, at, fps)[0] : this.rest();
  }

  /** What he does next, if anything; `left`: s of it gone by already. */
  take(left = 0) {
    for (let k = 0; k < 3 && !this.script; k++) {
      this.script = this.next || this.decide();
      this.next = null;
    }
    // He breathes out first: it all begins where his breathing does.
    const at = Math.floor(this.idle);
    if (this.script && at) {
      const { n } = this.M.sets.idleL;
      const back = [];
      const step = Math.max(3, Math.ceil(Math.min(at, n - at) / 12));
      for (let i = at, d = at > n / 2 ? step : -step; i > 0 && i < n; i += d) if (i !== at) back.push(...this.run(`idle${this.face}`, i, i, 2 * FPS));
      if (back.length) [this.next, this.script] = [this.script, { what: 'still', f: back, end: () => {}, keep: true }];
    }
    if (this.script) this.idle = 0;
    this.i = 0;
    this.acc = left;
  }

  /** The frames he may go on with when this is done: unpacked before he needs them. */
  ahead(face) {
    const j = this.want && this.jars.get(this.want);
    const own = (j) => [1, 2, 3, 4, 5, 6].map((i) => `${j.id}.in_${two(i)}`);
    const { n } = this.M.sets.turn;
    const sets = [1, 2, 3, 4, 5, 6].flatMap((i) => [`turn_${two(face === 'L' ? i : n - i)}`, `go${face}_${two(i)}`, `go${face}_${two(i + 6)}`]);
    return [restAt(face), ...(j && j.a.side === face ? own(j) : []), ...sets].filter((n) => this.frames.has(n));
  }

  /** What shows on the glass, from the frame he does it in. */
  mark(id, i) {
    const a = this.M.acts[id];
    const on = (k) => a.marks[k] === i;
    const tip = a.tip?.[i];
    if (on('ring') || on('ring2')) this.marks.push({ what: 'ring', id, at: tip, t: 0, T: 1.5, w: on('ring') ? 0.7 : 1 });
    if (on('gleam')) this.marks.push({ what: 'gleam', id, at: tip, off: a.gleam ?? [0.62, -1.25], t: 0, T: 0.9 });
    if (on('breath')) this.marks.push({ what: 'breath', id, at: a.mouth, t: 0, T: 3.4 });
    if (on('pen')) this.marks.push({ what: 'pen', id, p: [], t: 0, T: 99 });
    const pen = this.marks.find((m) => m.what === 'pen' && m.id === id);
    if (pen && i <= a.marks.up) pen.p.push(tip);
    if (pen && on('up')) (pen.t = 0), (pen.T = 2.1), (pen.done = true);
  }

  // -------------------------------------------------------------- drawing
  draw() {
    const { M, ctx, u, frame } = this;
    this.layers?.draw();
    const c = this.canvas;
    c.style.visibility = frame && !this.gone ? 'visible' : 'hidden';
    c.style.opacity = (this.fade * (frame?.a ?? 1)).toFixed(3);
    this.glass();
    this.line();
    if (!frame || this.gone) return;
    const twin = this.lids && this.frames.get(`${frame.n}b`) ? `${frame.n}b` : null;
    c.style.zIndex = frame.y > BEHIND ? UNDER : OVER;
    const glasses = frame.y > BEHIND ? this.before(frame) : [];
    const key = `${frame.n}|${twin && this.lids}|${glasses.map((g) => g.x.toFixed(1))}`;
    if (key !== this.drawn && this.frames.ready(frame.n)) {
      this.drawn = key;
      const put = (name) => {
        const { at } = M.frames[name];
        ctx.drawImage(this.frames.get(name), Math.round((at[0] - M.box[0]) * M.px), Math.round((at[1] + M.box[1]) * M.px));
      };
      ctx.clearRect(0, 0, c.width, c.height);
      put(frame.n);
      if (twin && this.lids === 1) put(twin);
      else if (twin) closing(ctx, M.frames[twin].eyes, this.lids, () => put(twin));
      if (glasses.length) this.through(glasses);
    }
    const breath = 1 + 0.0028 * this.calm * Math.sin((this.t * 2 * Math.PI) / 3.9);
    c.style.transform = `translate3d(${(this.left + frame.x + M.box[0] * u).toFixed(2)}px, ${(frame.oy - M.box[1] * u).toFixed(2)}px, 0) scale(1, ${breath.toFixed(5)})`;
  }

  /** The jars he passes behind: where their middles are in his picture (px), and how large a unit of them is there. */
  before(frame) {
    const { M, u } = this;
    const row = this.rows.find((r) => r.jars.some((j) => Math.abs(j.oy - frame.oy) < 2)) ?? this.rows[this.row];
    const k = M.px / u;
    const wide = M.box[2] * M.px;
    return (row?.jars ?? [])
      .map((j) => ({ x: (j.cx - frame.x) * k - M.box[0] * M.px, y: (j.cy - frame.oy) * k + M.box[1] * M.px, s: j.v * k }))
      .filter((g) => g.x > -1.5 * g.s && g.x < wide + 1.5 * g.s);
  }

  /** What of him is within those glasses, as they show it. */
  through(glasses) {
    const { M, ctx, canvas: c } = this;
    const as = (this.plain ||= document.createElement('canvas'));
    if (as.width !== c.width || as.height !== c.height) [as.width, as.height] = [c.width, c.height];
    const a = as.getContext('2d');
    a.clearRect(0, 0, as.width, as.height);
    a.drawImage(c, 0, 0);
    const R = Math.max(...M.dome.map(([x]) => x));
    const top = Math.min(...M.dome.map(([, y]) => y));
    for (const g of glasses) {
      const [x0, y0, r] = [g.x - R * g.s, g.y + top * g.s, R * g.s];
      const h = (FOOT + 1 - top) * g.s;
      ctx.save();
      ctx.beginPath();
      M.dome.forEach(([x, y], k) => ctx[k ? 'lineTo' : 'moveTo'](g.x + x * g.s, g.y + y * g.s));
      ctx.closePath();
      ctx.clip();
      ctx.clearRect(x0 - 1, y0 - 1, 2 * r + 2, h + 2);
      // Upright slices, each from where a ray through that part of the glass goes on to: many at its edges, one for its middle.
      const from = (t) => g.x + r * (t + BEND * t * Math.abs(t) ** 5);
      const cuts = [-1, -0.985, -0.965, -0.94, -0.91, -0.875, -0.835, -0.79, -0.73, -0.66, -0.56, -0.4, 0.4, 0.56, 0.66, 0.73, 0.79, 0.835, 0.875, 0.91, 0.94, 0.965, 0.985, 1];
      for (let i = 1; i < cuts.length; i++) {
        const [t0, t1] = [cuts[i - 1], cuts[i]];
        const [s0, s1] = [Math.max(0, from(t0)), Math.min(as.width, from(t1))];
        if (s1 - s0 < 0.5) continue;
        const at = (s) => g.x + r * (t0 + ((s - from(t0)) / (from(t1) - from(t0))) * (t1 - t0));
        ctx.drawImage(as, s0, Math.max(0, y0), s1 - s0, h, at(s0), Math.max(0, y0), at(s1) - at(s0) + 0.6, h);
      }
      const dark = ctx.createLinearGradient(0, y0, 0, g.y + FOOT * g.s);
      for (const [at, k] of DARK) dark.addColorStop(at, `rgba(9, 7, 18, ${k})`);
      ctx.globalCompositeOperation = 'source-atop';
      ctx.fillStyle = dark;
      ctx.fillRect(x0 - 1, y0 - 1, 2 * r + 2, h + 2);
      ctx.restore();
    }
  }

  /** The glass's answers: it rings, it mists, it gleams. */
  glass() {
    const { over, glx: g, M } = this;
    const marks = this.marks.filter((m) => m.what !== 'pen');
    const j = marks.length && this.jars.get(marks[0].id);
    over.style.visibility = j ? 'visible' : 'hidden';
    if (!j) return;
    const dpr = Math.min(2, devicePixelRatio || 1);
    const w = Math.round(j.w * dpr);
    if (over.width !== w) over.width = over.height = w;
    over.style.width = over.style.height = `${j.w}px`;
    over.style.transform = `translate3d(${this.left + j.cx - j.w / 2}px, ${j.cy - j.w / 2}px, 0)`;
    g.setTransform(dpr, 0, 0, dpr, w / 2, w / 2);
    g.clearRect(-j.w, -j.w, 2 * j.w, 2 * j.w);
    const spot = ([x, y]) => [j.x + x * this.u - j.cx, j.oy + y * this.u - j.cy]; // from the jar's middle
    for (const m of marks) {
      const q = m.t / m.T;
      g.save();
      if (m.what === 'ring') {
        const [x, y] = spot(m.at);
        const r = mix(0.3, 4.2, 1 - (1 - q) ** 2) * j.v;
        const a = m.w * (1 - q) ** 1.6;
        const c = g.createRadialGradient(x, y, 0, x, y, r);
        for (const [at, al] of [[0, 0.28], [0.62, 0.5], [0.86, 1], [1, 0]]) c.addColorStop(at, `rgba(236, 230, 255, ${(al * a).toFixed(3)})`);
        g.beginPath();
        M.dome.forEach(([px, py], k) => g[k ? 'lineTo' : 'moveTo'](px * j.v, py * j.v));
        g.closePath();
        g.strokeStyle = c;
        g.lineWidth = 2;
        g.shadowColor = `rgba(196, 181, 253, ${a.toFixed(3)})`;
        g.shadowBlur = 12;
        g.stroke();
        g.stroke();
      } else if (m.what === 'breath') {
        const [x, y] = spot(m.at);
        const a = 0.34 * Math.min(1, q / 0.12) * (1 - ease(clamp((q - 0.3) / 0.7, 0, 1)));
        g.beginPath();
        M.dome.forEach(([px, py], k) => g[k ? 'lineTo' : 'moveTo'](px * j.v, py * j.v));
        g.clip();
        g.translate(x - 0.12 * j.v, y);
        g.scale(0.62, 1);
        const r = mix(0.3, 0.62, Math.min(1, q / 0.25)) * j.v;
        const c = g.createRadialGradient(0, 0, 0, 0, 0, r);
        c.addColorStop(0, `rgba(226, 232, 246, ${a})`);
        c.addColorStop(0.6, `rgba(226, 232, 246, ${0.6 * a})`);
        c.addColorStop(1, 'rgba(226, 232, 246, 0)');
        g.fillStyle = c;
        g.fillRect(-r, -r, 2 * r, 2 * r);
      } else if (m.what === 'gleam') {
        const [x, y] = spot(m.at);
        const a = Math.sin(Math.PI * q) ** 1.2;
        g.translate(x + m.off[0] * j.v, y + m.off[1] * j.v);
        g.rotate(0.5 * q);
        const r = mix(0.1, 0.36, a) * j.v;
        g.globalAlpha = a;
        g.fillStyle = '#fffaf0';
        g.shadowColor = '#ffe9c2';
        g.shadowBlur = 14;
        g.beginPath();
        for (let k = 0; k < 4; k++) {
          const t = (k * Math.PI) / 2;
          g[k ? 'lineTo' : 'moveTo'](r * Math.sin(t), -r * Math.cos(t));
          g.quadraticCurveTo(0, 0, r * Math.sin(t + Math.PI / 2), -r * Math.cos(t + Math.PI / 2));
        }
        g.fill();
      }
      g.restore();
    }
  }

  /** What he draws in the air hangs there, before him: a line of light from his fingertip. */
  line() {
    const { air, arx: g, u } = this;
    const m = this.marks.find((q) => q.what === 'pen' && q.p.length > 1);
    air.style.visibility = m ? 'visible' : 'hidden';
    if (!m) return;
    const j = this.jars.get(m.id);
    const dpr = Math.min(2, devicePixelRatio || 1);
    // (Room round all he draws, for its light.)
    const xs = j.a.tip.slice(j.a.marks.pen, j.a.marks.up + 1);
    const [x0, x1, y0, y1] = [Math.min(...xs.map((q) => q[0])), Math.max(...xs.map((q) => q[0])), Math.min(...xs.map((q) => q[1])), Math.max(...xs.map((q) => q[1]))];
    const pad = 0.75;
    const [w, h] = [(x1 - x0 + 2 * pad) * u, (y1 - y0 + 2 * pad) * u];
    if (air.width !== Math.round(w * dpr) || air.height !== Math.round(h * dpr)) [air.width, air.height] = [Math.round(w * dpr), Math.round(h * dpr)];
    air.style.width = `${w}px`;
    air.style.height = `${h}px`;
    air.style.transform = `translate3d(${(this.left + j.x + (x0 - pad) * u).toFixed(2)}px, ${(j.oy + (y0 - pad) * u).toFixed(2)}px, 0)`;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, w, h);
    const at = m.p.map(([x, y]) => [(x - x0 + pad) * u, (y - y0 + pad) * u]);
    const q = m.done ? m.t / m.T : 0;
    g.globalAlpha = 1 - ease(clamp((q - 0.62) / 0.38, 0, 1));
    g.lineJoin = g.lineCap = 'round';
    g.beginPath();
    g.moveTo(...at[0]);
    // (Through the middles between where his finger was in each picture: a line, not a row of corners.)
    for (let k = 1; k < at.length - 1; k++) g.quadraticCurveTo(...at[k], (at[k][0] + at[k + 1][0]) / 2, (at[k][1] + at[k + 1][1]) / 2);
    g.lineTo(...at.at(-1));
    const flash = m.done ? Math.max(0, 1 - m.t / 0.5) : 0; // (it is whole: it lights up)
    for (const [wide, colour, blur] of [[0.1 + 0.05 * flash, 'rgba(34, 211, 238, 0.3)', 0.32], [0.062, '#22d3ee', 0.16], [0.024, '#eafcff', 0]]) {
      g.lineWidth = wide * u;
      g.strokeStyle = colour;
      g.shadowColor = '#22d3ee';
      g.shadowBlur = blur * u * dpr;
      g.stroke();
    }
    g.shadowBlur = 0;
    if (m.done) return;
    // His fingertip, while it draws.
    const [x, y] = at.at(-1);
    const c = g.createRadialGradient(x, y, 0, x, y, 0.2 * u);
    c.addColorStop(0, 'rgba(234, 252, 255, 0.95)');
    c.addColorStop(0.3, 'rgba(103, 232, 249, 0.6)');
    c.addColorStop(1, 'rgba(34, 211, 238, 0)');
    g.fillStyle = c;
    g.fillRect(x - 0.2 * u, y - 0.2 * u, 0.4 * u, 0.4 * u);
  }

  play() {
    if (this.raf || this.manual || !this.visible) return;
    let last = performance.now();
    const gaps = [];
    const tick = (now) => {
      this.raf = requestAnimationFrame(tick);
      const gap = (now - last) / 1000;
      last = now;
      if (gap <= 0) return;
      // Time goes by the screen's own frames: how long one is is the middle of the last few, and how many went by a whole number.
      gaps.push(gap);
      if (gaps.length > 31) gaps.shift();
      let one = [...gaps].sort((a, b) => a - b)[gaps.length >> 1];
      for (const hz of [60, 120, 240]) if (Math.abs(one * hz - 1) < 0.04) one = 1 / hz;
      this.step(Math.min(0.05, one * Math.max(1, Math.round(gap / one))));
      this.draw();
    };
    this.raf = requestAnimationFrame(tick);
  }

  stop() {
    cancelAnimationFrame(this.raf);
    this.raf = 0;
  }

  leave() {
    this.here?.abort();
    this.stop();
    this.watching?.forEach((w) => w.disconnect());
    this.watching = null;
    this.frames?.clear();
    this.layers?.leave();
    this.layers = null;
    this.root?.remove();
    this.root = null;
  }
}
