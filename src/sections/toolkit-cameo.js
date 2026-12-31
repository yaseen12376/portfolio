/**
 * Toolkit: he fetches what you point at (toolkit-layers.js builds on this: the
 * room round him, and how he looks at you).
 *
 * He stands behind the line over the three lists as at a long bench, a wide
 * reading glass on a handle in his fist. Point at a tool (or tab to it) and he
 * walks along the line to it, reaches down over the line and holds the glass
 * on it. The first rows are within his reach, the third at a stretch. For a
 * lower one he strains, can't get there, and flicks his wrist: the handle's
 * tubes shoot out. When he needs it short again he pulls it up with a snap
 * and they slide home. The handle never changes length on its own.
 *
 * ── Not a film ──────────────────────────────────────────────────────────
 * The other sections play clips. Here the visitor's pointer decides, so the
 * frames are places to be in (scripts/blender/character/anim/acts/toolkit.py),
 * and every set begins and ends on a frame of another, so nothing is ever
 * dissolved into anything:
 *   path    the glass over the line, his arm bent (EASY) -> his longest
 *           stretch (END) -> pushing for a bit more, his hand where it was
 *   down    from ready to the first of path, for three ways he may be looking
 *   open    from END: the wrist cocked, the flick, back to an easier reach
 *   shut    from EASY and back: the snap upward
 *   look    ready, his head toward the pointer (rows pitch, columns yaw)
 *   walk    two steps, each way, with the ways in and out of them
 * and this file is the body that moves through them: a place on the line, a
 * depth, a gait, recomputed from where the pointer is now. All of it glides:
 * it starts, stops and turns round without a jump in speed, and it stops
 * dead on a frame rather than creeping to it.
 *
 * ── The glass is the page's ─────────────────────────────────────────────
 * The handle is in his fist in the frames. Each says where its nose is and
 * which way it points (`hold`); the tubes and the glass are elements that go
 * on from there, stiff, so they move as one with his hand. Where he tips it
 * over (`down`) or holds it up (`look`) the frame says too how the glass's
 * width lies, so it turns edge-on and over as his wrist does. In the glass is a
 * copy of the three lists, enlarged: live text, the same tool lit, and just
 * so large that the whole of it is in the glass.
 *
 * ── Memory ──────────────────────────────────────────────────────────────
 * All the frames unpacked would be half a gigabyte. The files are kept as
 * they came; unpacked are only those he can be in next (`Frames`): along the
 * way he is going, and a few steps every way he could turn off it.
 *
 * Nothing here takes the pointer: the tools work as they do without him.
 * He is here with a mouse, from 1000 px, at full motion.
 */
import { isCoarsePointer } from '../core/device.js';
import { motionLevel, onMotionChange } from '../core/motion-pref.js';
import { NEAR, ahead } from '../core/line.js';
import { BLINK, FrameFiles, Glide, closing, lidsAt, manifest } from '../character/frames.js';
import { turn } from '../character/turns.js';

const WIDE = '(min-width: 1000px)';

// His units (px below). The glass: half its outside (as toolkit_wand.py has it),
// its rim, the neck between it and the handle; what a click of the tubes adds.
export const UNIT = 88;
export const LENS = [1.56, 0.65];
const RIM = 0.085;
const NECK = 0.1;
const THIN = 0.13; // the rim's thickness to the glass's height
const CLICK = 1.4;
const CLICKS = 3;
// (two tubes to a click: each must fit in the handle)
const SLACK = 0.09; // what a tube may be short of a click, so the glass is exactly on a tool

const AWAY = 2.2; // units past the screen's edge, where he waits while he isn't here
const HOME = 92; // px from the lists' right edge to his middle, when nobody needs him
const ROOM = 1.78; // units he keeps to the window's edge there: his arm, out on the line, is all in it
const WHOLE = 0.78; // and at least, at a tool: his head is
const LINGER = 0.9; // s he stays on a tool after the pointer has left it
const SURE = 0.07; // s the pointer rests on a tool before he goes for it
const STRIDE = 2.25; // units to a step: nearly his leg's length, as a man walks who knows where he's going
const FPS = 38; // of the flick, the snap, and the ways into and out of a walk

export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const mix = (a, b, u) => a + (b - a) * u;
const DEG = Math.PI / 180;

/** Every frame's `hold`: the handle's nose x, y; its angle and a unit along it as seen; the glass's width as seen x, y; its height. */
function widen(M) {
  for (const f of Object.values(M.frames)) {
    if (f.hold.length === 7) continue;
    const [, , a, s, x, y] = f.hold;
    if (x === undefined) f.hold.push(Math.cos(a * DEG), -Math.sin(a * DEG), 1); // square to us
    else f.hold.push(Math.min(1, s));
    if (f.hold.length !== 7) throw new Error('manifest: hold');
  }
  return M;
}

/** The glass as seen, as turn · squeeze · turn. Edge-on it is as thick as its rim; from behind, left and right change places. */
function tilt([, , a, , x, y, tall]) {
  const [u, v] = [Math.sin(a * DEG) * tall, Math.cos(a * DEG) * tall]; // its height
  if (x * v < y * u) [x, y] = [-x, -y];
  const [E, F, G, H] = [(x + v) / 2, (x - v) / 2, (y + u) / 2, (y - u) / 2];
  const [p, q] = [Math.hypot(E, H), Math.hypot(F, G)];
  const [m, n] = [Math.atan2(H, E), Math.atan2(G, F)];
  return `rotate(${((m + n) / 2).toFixed(4)}rad) scale(${(p + q).toFixed(4)}, ${Math.max(THIN, p - q).toFixed(4)}) rotate(${((m - n) / 2).toFixed(4)}rad)`;
}

export class ToolkitCameo {
  base = ''; // the folder of his pictures
  wand = { click: CLICK, clicks: CLICKS }; // what a click of the tubes adds, and how many there are

  constructor(grid) {
    this.grid = grid;
    this.mq = matchMedia(WIDE);
    this.pointer = null; // on the screen
    this.manual = false; // a test steps him itself (step)
  }

  get mode() {
    return motionLevel() === 'full' && this.mq.matches && !isCoarsePointer() ? 'live' : null;
  }

  start() {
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
    io.observe(this.grid);
    ahead(() => this.mode && this.whole());
  }

  /** All there is of him here. */
  async whole() {
    const M = await manifest(this.base);
    this.M ||= widen(M);
    return (this.frames ||= new Frames(this.M, this.base, this.grid));
  }

  /** What he comes in with: his walk from the right, the way he stops, and stands there. (What he is asked for takes all of them: point.) */
  get entrance() {
    const { sets } = this.M;
    return ['path_00', ...['goL', 'walkL', 'toL0', `toL${this.M.step}`, 'down0', 'down1', 'down2', 'look'].flatMap((s) => Array.from({ length: sets[s] }, (_, i) => `${s}_${two(i)}`))];
  }

  async set() {
    if (!this.near) return;
    this.leave();
    this.is = this.mode;
    if (!this.is) return;
    const on = (this.here = new AbortController());
    try {
      const frames = await this.whole();
      // Rough clay frames are for trying the movement: never on the live site.
      if (this.M.clay && !import.meta.env.DEV) return;
      const lead = frames.lead('frames', this.entrance);
      const all = frames.fetch('frames');
      await lead;
      if (on.signal.aborted) return;
      this.build(on.signal);
      await all;
    } catch (err) {
      console.warn('[toolkit-cameo]', err);
      if (on.signal.aborted) return;
      this.leave();
    }
  }

  // ------------------------------------------------------------ the page
  build(signal) {
    const { grid, M } = this;
    const root = (this.root = make('tk'));
    root.innerHTML = `<div class="tk-rod">${'<i></i>'.repeat(2 * this.wand.clicks)}</div><canvas class="tk-him"></canvas><div class="tk-lens"><b></b><div class="tk-glass"><div class="tk-copy toolkit"></div></div></div>`;
    this.rod = root.querySelector('.tk-rod');
    this.tubes = [...this.rod.children];
    this.lens = root.querySelector('.tk-lens');
    this.copy = root.querySelector('.tk-copy');
    this.canvas = root.querySelector('canvas');
    this.canvas.width = Math.round(M.box[2] * M.px);
    this.canvas.height = Math.round(M.box[3] * M.px);
    // On the page: as large as its box of units, breathing from the line.
    const css = this.canvas.style;
    css.width = `calc(${M.box[2]} * var(--tk-u))`;
    css.height = `calc(${M.box[3]} * var(--tk-u))`;
    css.transformOrigin = `0 calc(${M.box[1]} * var(--tk-u))`;
    // A CPU canvas, as clip-player.js: the compositor would keep every frame.
    this.ctx = this.canvas.getContext('2d', { willReadFrequently: true });
    grid.append(root);

    this.mirror();
    this.measure();
    const ro = new ResizeObserver(() => this.measure());
    ro.observe(grid);
    grid.querySelectorAll('.tool-group').forEach((g) => ro.observe(g));
    const mo = new MutationObserver((list) => {
      if (list.some((m) => !root.contains(m.target))) this.sync();
    });
    mo.observe(grid, { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] });

    const at = (e) => {
      if (e.pointerType !== 'mouse') return;
      this.pointer = { x: e.clientX, y: e.clientY };
      this.focused = null;
    };
    addEventListener('pointermove', at, { passive: true, signal });
    document.documentElement.addEventListener('pointerleave', () => (this.pointer = null), { signal });
    grid.addEventListener('focusin', (e) => (this.focused = e.target.closest('.tool:focus-visible')), { signal });
    grid.addEventListener('focusout', () => (this.focused = null), { signal });

    const io = new IntersectionObserver(
      ([e]) => {
        this.visible = e.isIntersecting;
        if (this.visible) this.play();
        else {
          this.stop();
          turn.seen('toolkit', false);
          turn.busy = false;
          this.frames.clear();
          this.drawn = this.asked = this.last = null;
        }
      },
      { rootMargin: '0px 0px 360px 0px' }, // he stands over the lists, so scrolling down he's seen before they are
    );
    io.observe(grid);
    this.watching = [ro, mo, io];

    this.reset();
    grid.classList.add('has-him');
    if (import.meta.env.DEV) (window.__cameos ||= {}).toolkit = this;
  }

  /** Off the screen's right edge, about to walk in. */
  reset() {
    Object.assign(this, {
      t: 0,
      x: this.W + this.right + AWAY * this.u,
      shift: null, // a glide of x: his weight from foot to foot
      q: new Glide(0), // where he is along down (below 0) and path
      walk: null,
      act: null, // open or shut, while he does it
      clicks: 0, // how far the tubes are out, and as seen now (units)
      ext: 0,
      trim: new Glide(0),
      aside: new Glide(0), // px from the glass's middle to that of what it shows
      tries: 0, // flicks so far: the first time he finds out, later he knows
      held: 0, // s at his longest stretch
      push: 0,
      yaw: new Glide(0),
      pitch: new Glide(-14),
      from: 1, // which of the downs
      aim: null,
      next: null,
      seen: -9, // when a tool was last pointed at
      zoom: 1.2,
      calm: 0, // how much he breathes
      blink: 1.5,
    });
  }

  measure() {
    const g = this.grid.getBoundingClientRect();
    this.W = g.width;
    this.right = Math.max(0, document.documentElement.clientWidth - g.right);
    this.u = UNIT;
    this.grid.style.setProperty('--tk-u', `${this.u}px`);
    this.grid.style.setProperty('--tk-right', `${this.right}px`);
    this.copy.style.width = `${g.width}px`;
    // Where they are laid out, not where they're drawn: they slide in as they're revealed.
    this.tools = [...this.grid.querySelectorAll(':scope > .tool-group .tool')].map((el) => {
      const { offsetLeft: l, offsetTop: t } = el;
      const name = el.querySelector('span');
      // (a tool still sliding in is its name's offset parent; one at rest isn't)
      const nl = name.offsetLeft + (name.offsetParent === el ? l : 0);
      return { el, l, r: l + el.offsetWidth, t, b: t + el.offsetHeight, nl, nr: nl + name.offsetWidth };
    });
  }

  /** The glass's copy of the lists, and keeping it as they are. */
  mirror() {
    this.copy.replaceChildren(
      ...[...this.grid.querySelectorAll(':scope > .tool-group')].map((g) => {
        const c = g.cloneNode(true);
        c.querySelectorAll('[id]').forEach((n) => n.removeAttribute('id'));
        c.querySelectorAll('[aria-live]').forEach((n) => n.removeAttribute('aria-live'));
        return c;
      }),
    );
    this.root.inert = true;
  }

  sync() {
    const a = this.grid.querySelectorAll(':scope > .tool-group .tool, :scope > .tool-group h3');
    const b = this.copy.querySelectorAll('.tool, h3');
    a.forEach((el, i) => b[i] && b[i].className !== el.className && (b[i].className = el.className));
    const w = this.copy.querySelectorAll('.tool-where');
    this.grid.querySelectorAll(':scope > .tool-group .tool-where').forEach((el, i) => w[i] && w[i].innerHTML !== el.innerHTML && (w[i].innerHTML = el.innerHTML));
  }

  // -------------------------------------------------------- what he's after
  /** The tool under the pointer (or nearly), and where on it the lens goes. */
  point() {
    const g = this.grid.getBoundingClientRect();
    this.top = g.top;
    const p = (this.p = this.pointer && { x: this.pointer.x - g.left, y: this.pointer.y - g.top });
    let tool = null;
    if (!this.frames.got.has('frames')) this.next = null; // (he can't reach for it yet)
    else if (this.focused) tool = this.tools.find((t) => t.el === this.focused);
    else if (p) {
      let best = 16;
      for (const t of this.tools) {
        const d = Math.hypot(Math.max(t.l - p.x, 0, p.x - t.r), Math.max(t.t - p.y, 0, p.y - t.b)) - (t === this.aim?.tool ? 4 : 0);
        if (d < best) [best, tool] = [d, t];
      }
    }
    // Crossed on the way to another, a tool isn't asked for yet.
    if (tool !== this.next?.tool) this.next = { tool, since: this.t };
    if (tool) {
      this.seen = this.t;
      if (tool !== this.aim?.tool && this.t - this.next.since >= SURE) this.aim = { tool, x: 0.5 * (tool.l + tool.r), y: 0.5 * (tool.t + tool.b) };
    } else if (this.aim && this.t - this.seen > LINGER) this.aim = null;
  }

  /** Where the glass's middle is from his place, his hand at `hold`, the tubes out by `ext` (units). */
  glass([x, y, a, s, , , tall = 1], ext) {
    const d = (NECK + ext) * s + LENS[1] * tall;
    return [x + Math.sin(a * DEG) * d, y + Math.cos(a * DEG) * d];
  }

  /** How he gets the glass to y (units under the line): the clicks it takes (as it is now, if that will do), how deep, what's left over. */
  plan(y) {
    const { M, clicks, wand } = this;
    const at = (i, c) => this.glass(M.frames[`path_${two(i)}`].hold, c * wand.click)[1];
    const fits = (c) => y > at(0, c) - SLACK && y < at(M.end, c) + SLACK;
    let c = clicks;
    if (!fits(c)) for (c = 0; c < wand.clicks && y >= at(M.end, c) + SLACK; ) c++;
    let i = 0;
    while (i < M.end && at(i + 1, c) < y) i++;
    if (i < M.end && y - at(i, c) > at(i + 1, c) - y) i++;
    if (y > at(M.end, c) - 0.06) i = M.end;
    const [x, gy] = this.glass(M.frames[`path_${two(i)}`].hold, c * wand.click);
    return { c, q: i, x, trim: clamp(y - gy, -SLACK, SLACK) };
  }

  // ------------------------------------------------------------- his body
  /** dt seconds on. */
  step(dt) {
    this.t += dt;
    this.point();
    turn.busy = !!this.aim;
    if (this.away()) return;
    const { aim, u, q, M } = this;
    const plan = (this.goal = aim && this.plan(aim.y / u));
    const to = aim ? aim.x - plan.x * u : 0;
    const want = aim ? clamp(to, 0.9 * u, this.W + this.right - WHOLE * u) : turn.at === 'toolkit' ? Math.min(this.W - HOME, this.W + this.right - ROOM * u) : this.W + this.right + AWAY * u;
    // At a tool too near the edge he stops short of it, and the glass, held off its middle, shows it all the same.
    this.aside.send(aim ? clamp(to - want, -0.9 * u, 0.9 * u) : 0, 0.3);
    this.aside.step(dt);

    if (this.act) this.flick(dt);
    else if (this.walk) this.stride(dt, want);
    else {
      const err = want - this.x;
      const far = Math.abs(err) > (aim && q.x > 8 ? 0.8 : 0.45) * u;
      if (this.clicks > (plan ? plan.c : 0)) {
        if (this.depth(0)) this.act = { name: 'shut', f: 0, c: plan ? plan.c : 0 };
      } else if (far) {
        const v = ((this.shift?.v ?? 0) * Math.sign(err)) / u; // what's left of the last walk
        if (this.depth(0) && v > -0.3) this.setOff(err, Math.max(0, v));
      } else {
        this.settle(want);
        if (!plan) this.ready();
        else if (plan.c > this.clicks) this.stretch(dt, plan.c);
        else if (this.depth(plan.q) && plan.q === M.end) this.strain(dt);
      }
      if (!plan || plan.q !== M.end) this.push = 0;
    }
    if (this.shift) {
      this.x = this.shift.step(dt);
      if (this.shift.still) this.shift = null;
    }
    this.trim.send(plan && plan.c === this.clicks && !this.act && !this.walk ? plan.trim : 0, 0.2);
    this.trim.step(dt);
    q.step(dt);

    this.look(dt);
    this.blink -= dt;
    if (this.blink < -BLINK[2]) this.blink = 2 + 3.5 * Math.random();
    const quiet = !this.walk && !this.act && q.still;
    this.calm += ((quiet ? 1 : 0) - this.calm) * (1 - Math.exp(-5 * dt));

    this.pose();
    this.hang(dt);
  }

  /** Is he off the edge, and to stay there (he is in the next section, turns.js)? */
  away() {
    const off = this.x >= this.W + this.right + (AWAY - 0.5) * this.u;
    turn.seen('toolkit', !off && this.top > 0 && this.top < innerHeight + 4 * this.u);
    if (!off || turn.free('toolkit') || this.aim) return false;
    if (!this.walk && !this.act) {
      if (this.kind !== 'look') this.pose(), this.hang(0); // (so there is something to draw)
      return true;
    }
    return false;
  }

  /** Send him to a depth; true once he's there. */
  depth(to) {
    const { q, M } = this;
    if (q.x < 0 && to >= 0 && q.x <= -M.down && !this.facing()) return false;
    if (q.to !== to) {
      const d = Math.abs(to - q.x);
      // down past the middle is an effort; up is quick
      const T = to > M.end ? 0.4 : to > q.x ? 0.18 + 0.0045 * d + (to > 0.7 * M.end ? 0.08 : 0) : 0.14 + 0.003 * d;
      q.send(to, T + (Math.min(q.x, to) < 0 ? 0.12 : 0));
    }
    return q.still && q.x === to;
  }

  /** Before the glass comes down his head turns to where that begins. */
  facing() {
    const { M, yaw, pitch } = this;
    this.off = this.t; // (and it isn't after the pointer now)
    const v = M.ways.map((a) => Math.abs(a - yaw.x));
    this.from = v.indexOf(Math.min(...v));
    yaw.send(M.ways[this.from], 0.12);
    pitch.send(M.level, 0.12);
    return yaw.still && pitch.still;
  }

  ready() {
    const { q, M } = this;
    if (q.to !== -M.down) {
      const v = M.ways.map((a) => Math.abs(a - this.toward()[0]));
      if (q.x >= 0) this.from = v.indexOf(Math.min(...v));
      this.yaw.set(M.ways[this.from]);
      this.pitch.set(M.level);
    }
    this.depth(-M.down);
  }

  /** Out of reach: to his longest stretch, a push, and then the flick. */
  stretch(dt, c) {
    const { M } = this;
    if (this.held > 0 || this.depth(M.end)) {
      this.held += dt;
      const first = this.tries === 0;
      if (first) this.depth(this.held < 0.3 ? M.end + M.push : M.end);
      if (this.held > (first ? 0.62 : 0.03) && this.depth(M.end)) {
        this.act = { name: 'open', f: 0, c };
        this.held = 0;
        this.tries++;
      }
    }
  }

  /** At his longest with the glass on it: now and then he pushes a bit more. */
  strain(dt) {
    const { M, q } = this;
    this.push += dt;
    const beats = [[0.1, 1], [0.75, 0.3], [1.25, 0.8], [1.8, 0]];
    const b = beats.filter(([t]) => this.push % 4.2 > t).pop();
    const to = M.end + Math.round(M.push * (b ? b[1] : 0));
    if (q.to !== to) q.send(to, to > q.x ? 0.42 : 0.5);
  }

  settle(want) {
    const to = this.shift ? this.shift.to : this.x;
    if (Math.abs(want - to) < 0.3) return;
    if (!this.shift) this.shift = new Glide(this.x);
    this.shift.send(want, 0.26 + 0.2 * Math.min(1, Math.abs(want - this.x) / this.u));
  }

  /** Where the pointer is from his face: [yaw, pitch]. */
  toward() {
    const { p, u, M } = this;
    if (!p) return [0, M.level];
    const { yaws, pitches } = M;
    return [clamp(Math.atan2((p.x - this.x) / u, 3.4) / DEG, yaws[0], yaws.at(-1)), clamp(-Math.atan2(p.y / u + 1.6, 5) / DEG, pitches[0], pitches.at(-1))];
  }

  /** He looks, and holds it: his head goes after the pointer once it has really gone somewhere. */
  look(dt) {
    const { yaw, pitch, q, M } = this;
    if (q.x <= -M.down && q.to === -M.down && this.off !== this.t) {
      const [y, p] = this.toward();
      const snap = (v, g) => g.reduce((a, b) => (Math.abs(b - v) < Math.abs(a - v) ? b : a));
      const dy = Math.abs(y - yaw.to);
      const dp = Math.abs(p - pitch.to);
      this.idle = dy > 2.6 || dp > 5 ? (this.idle || 0) + dt : 0;
      if (dy > 8 || dp > 9 || this.idle > 0.3) {
        const T = 0.24 + Math.max(Math.abs(y - yaw.x), Math.abs(p - pitch.x)) / 260;
        yaw.send(snap(y, M.yaws), T);
        pitch.send(snap(p, M.pitches), T);
        this.idle = 0;
      }
    }
    yaw.step(dt);
    pitch.step(dt);
  }

  // --- the handle: out with a flick, home with a snap
  flick(dt) {
    const { act, M } = this;
    const [n, go, end] = M[act.name];
    act.f += dt * FPS;
    if (act.f >= go) {
      // the hand has stopped; what's in the handle hasn't
      act.from ??= this.ext;
      act.since = (act.since ?? (act.f - go) / FPS - dt) + dt;
      const to = act.c * this.wand.click;
      const D = Math.abs(to - act.from);
      const T = 0.06 + 0.022 * D;
      const s = clamp(act.since / T, 0, 1);
      const back = act.since > T ? 0.05 * Math.exp(-(act.since - T) / 0.045) * Math.sin((act.since - T) * 46) : 0;
      this.ext = mix(act.from, to, act.name === 'open' ? 1 - (1 - s) ** 2 : s * s) + (act.name === 'open' ? -Math.abs(back) : Math.abs(back));
      this.clicks = act.c;
    }
    if (act.f < n) return;
    this.ext = act.c * this.wand.click;
    this.act = null;
    this.q.set(end);
  }

  // --- walking: in, steps, and out
  setOff(err, v) {
    this.shift = null;
    this.walk = { side: err < 0 ? 'L' : 'R', dir: Math.sign(err), part: 'go', f: 0, s: 0, foot: 0, steps: 1, v, w: v };
  }

  /** Units a second with this far (units) to go: longer steps when it's far, no hurry (130 a minute at most). */
  pace(far) {
    return mix(3.2, 5.0, clamp((far - 1) / 4, 0, 1));
  }

  stride(dt, want) {
    const { u, M } = this;
    const w = this.walk;
    const R = ((want - this.x) * w.dir) / u;
    // how fast: up to a pace for how far it is, and no faster than he can stop from
    const top = Math.min(this.pace(Math.max(R, 0)), Math.sqrt(2 * 10 * Math.max(R - 0.02, 0)));
    w.v += clamp(top - w.v, -22 * dt, 14 * dt);
    w.w += (w.v - w.w) * (1 - Math.exp(-dt / 0.04));
    this.x += w.dir * w.w * u * dt;
    if (w.part === 'go') {
      w.f += dt * FPS;
      if (w.f >= M.go) Object.assign(w, { part: 'walk', s: 0, steps: Math.max(1, Math.round((R - 0.4) / STRIDE)) });
    } else if (w.part === 'walk') {
      const left = Math.max(R - 0.4, 0.05);
      w.s += dt * clamp((w.w * (w.steps - w.s)) / left, 1.6, 2.3);
      if (w.s >= 1) {
        w.s -= 1;
        w.foot = w.foot ? 0 : 1;
        if (R < 0.8) Object.assign(w, { part: 'to', f: 0 });
        else w.steps = Math.max(1, Math.round((R - 0.4) / STRIDE));
      }
    } else {
      w.f += dt * FPS;
      if (w.f >= M.to) {
        this.walk = null;
        this.shift = new Glide(this.x);
        this.shift.v = w.dir * w.w * u;
        this.shift.send(Math.abs(R) < 0.6 ? want : this.x + w.dir * 0.12 * w.w * u, 0.22);
        this.q.set(0);
      }
    }
  }

  /** Which of the looks is nearest. */
  cell(yaw, pitch) {
    const { yaws, pitches } = this.M;
    const c = Math.round((yaw - yaws[0]) / (yaws[1] - yaws[0]));
    const r = Math.round((pitch - pitches[0]) / (pitches[1] - pitches[0]));
    return r * yaws.length + c;
  }

  /** Which picture stands for a moment between two. */
  nearest(i) {
    return this.act || this.walk ? Math.floor(i) : Math.round(i);
  }

  /** The frame he is in now, and where his hand is between it and the next. */
  pose() {
    const { walk: w, act, q, M } = this;
    let set;
    let i;
    if (act) [set, i] = [act.name, act.f];
    else if (w) {
      if (w.part === 'walk') [set, i] = [`walk${w.side}`, (w.foot + w.s) * M.step];
      else [set, i] = [w.part === 'go' ? `go${w.side}` : `to${w.side}${w.foot * M.step}`, w.f];
    } else if (q.x <= -M.down) {
      [set, i] = ['look', this.cell(this.yaw.x, this.pitch.x)];
    } else if (q.x < 0) [set, i] = [`down${this.from}`, q.x + M.down];
    else [set, i] = ['path', q.x];
    const near = this.nearest(i);
    this.kind = set;
    this.shown = this.name(set, near);
    const a = this.frame(set, Math.floor(i)).hold;
    const b = set === 'look' ? a : this.frame(set, Math.floor(i) + 1).hold;
    const k = i - Math.floor(i);
    this.hold = a.map((v, j) => mix(v, b[j], k));
    if (q.x < 0 && a !== b) {
      // pointing at you the handle has no angle to speak of: go by its end
      const [x, y] = [Math.sin, Math.cos].map((f) => mix(f(a[2] * DEG) * a[3], f(b[2] * DEG) * b[3], k));
      [this.hold[2], this.hold[3]] = [Math.atan2(x, y) / DEG, Math.hypot(x, y)];
    }
    this.soon(set, near);
    this.lids = lidsAt(-this.blink);
  }

  /** Has the frames he is about to need unpacked; until this one is, he stays in the last (a few ms, if ever). */
  soon(set, i) {
    const { q, M, frames, shown } = this;
    if (shown !== this.asked) {
      this.asked = shown;
      const way = [shown];
      let steps = 5;
      if (set === 'look') {
        const { yaw, pitch } = this;
        const n = Math.round(Math.max(Math.abs(yaw.to - yaw.x) / 2.5, Math.abs(pitch.to - pitch.x) / 5));
        for (let k = 1; k <= n; k++) {
          way.push(this.name('look', this.cell(mix(yaw.x, yaw.to, k / n), mix(pitch.x, pitch.to, k / n))));
        }
        steps = n ? 1 : 2;
      } else if (!this.act && !this.walk) {
        const to = Math.round(q.to);
        const d = Math.sign(to - q.x);
        for (let k = 1, a = Math.round(q.x) + d; d && k <= 16 && (to - a) * d >= 0; k++, a += d) way.push(a < 0 ? this.name(`down${this.from}`, a + M.down) : this.name('path', a));
      }
      frames.ask([...new Set(way)], steps);
    }
    if (this.manual) return;
    if (frames.ready(shown)) this.last = shown;
    else if (this.last && frames.ready(this.last)) {
      this.stalls = (this.stalls || 0) + 1;
      this.shown = this.last;
      this.hold = M.frames[this.last].hold;
    }
  }

  /** A set's frame; before its first and after its last, the one it comes from and the one it runs into. */
  name(set, i) {
    const { M } = this;
    const n = M.sets[set];
    const j = M.joins[set];
    if (j) return i <= 0 ? j[0] : i >= n ? j[1] : `${set}_${two(i)}`;
    return `${set}_${two(set.startsWith('walk') ? i % n : clamp(i, 0, n - 1))}`;
  }

  frame(set, i) {
    return this.M.frames[this.name(set, i)];
  }

  // ------------------------------------------------------------- the glass
  hang(dt) {
    const { u, aim, goal } = this;
    // breathing: he grows and shrinks by a hair from the line up, the hand with him
    this.breath = 1 + 0.0045 * this.calm * Math.sin((this.t * 2 * Math.PI) / 3.8);
    const h = this.hold;
    const [gx, gy] = this.glass(h, this.ext + this.trim.x);
    this.nose = [this.x + h[0] * u, h[1] * this.breath * u, h[2] * DEG, (NECK + this.ext + this.trim.x) * h[3] * u];
    this.lx = this.x + gx * u;
    this.ly = (gy + h[1] * (this.breath - 1)) * u;
    // just so large that all of the tool is in the glass
    const t = aim?.tool;
    const z = t ? clamp(Math.min((2 * (LENS[0] - RIM) * u - 16) / (t.r - t.l), 1.45), 1, 1.45) : 1.25;
    this.zoom += (z - this.zoom) * (1 - Math.exp(-9 * dt));
    this.on = !!goal && goal.c === this.clicks && !this.act && !this.walk && (this.q.still || this.q.x >= this.M.end) && Math.hypot(this.lx + this.aside.x - aim.x, this.ly - aim.y) < 3;
  }

  // -------------------------------------------------------------- drawing
  draw() {
    const { ctx, M, frames, u, shown } = this;
    const twin = this.lids && frames.get(`${shown}b`) ? `${shown}b` : null;
    const key = `${shown}|${twin && this.lids}`;
    if (key !== this.drawn && frames.ready(shown)) {
      this.drawn = key;
      const put = (name, over) => {
        const { at, on } = M.frames[name];
        const bm = frames.get(name);
        const [x, y] = [Math.round((at[0] - M.box[0]) * M.px), Math.round((at[1] + M.box[1]) * M.px)];
        if (on && !over) ctx.clearRect(x, y, bm.width, bm.height); // a patch on another frame
        ctx.drawImage(bm, x, y);
      };
      ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
      const { on } = M.frames[shown];
      if (on) put(on);
      put(shown);
      if (twin && this.lids === 1) put(twin);
      else if (twin) closing(ctx, M.frames[twin].eyes, this.lids, () => put(twin, true));
    }
    const px = (v) => v.toFixed(2);
    this.canvas.style.transform = `translate3d(${px(this.x + M.box[0] * u)}px, ${px(-M.box[1] * u)}px, 0) scale(1, ${this.breath.toFixed(5)})`;
    const [X, Y, a, len] = this.nose;
    const turn = `rotate(${(-a).toFixed(4)}rad)`;
    this.rod.style.transform = `translate3d(${px(X)}px, ${px(Y)}px, 0) ${turn}`;
    // the thinnest tube, by the glass, comes out first
    let top = 0;
    const n = this.tubes.length;
    const each = len > 0 ? (this.wand.clicks * this.wand.click * u * this.hold[3]) / n : 1;
    const out = len - NECK * this.hold[3] * u;
    this.tubes.forEach((el, i) => {
      const h = clamp(out - (n - 1 - i) * each, 0, each);
      el.style.transform = `translate(-50%, ${px(top)}px)`;
      el.style.height = `${px(h)}px`;
      el.style.visibility = h > 0.5 ? '' : 'hidden';
      top += h;
    });
    const [w, h] = [LENS[0] * u, LENS[1] * u];
    this.lens.style.transform = `translate3d(${px(this.lx - w)}px, ${px(this.ly - h)}px, 0) ${tilt(this.hold)}`;
    this.copy.style.transform = `translate3d(${px(w - RIM * u)}px, ${px(h - RIM * u)}px, 0) rotate(${a.toFixed(4)}rad) scale(${this.zoom.toFixed(4)}) translate(${px(-this.lx - this.aside.x)}px, ${px(-this.ly)}px)`;
  }

  play() {
    if (this.raf || this.manual || !this.visible) return;
    let last = performance.now();
    const tick = (now) => {
      this.raf = requestAnimationFrame(tick);
      const dt = Math.min(0.05, (now - last) / 1000);
      last = now;
      if (dt <= 0) return;
      this.step(dt);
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
    turn.seen('toolkit', false);
    this.watching?.forEach((w) => w.disconnect());
    this.watching = null;
    this.grid.classList.remove('has-him');
    this.frames?.clear();
    this.drawn = this.asked = this.last = null;
    this.root?.remove();
    this.root = null;
  }
}

/** His frames, and which of them he can be in next. */
class Frames extends FrameFiles {
  constructor(...all) {
    super(...all);
    const { M } = this;
    // where each frame can go from here: [names]
    this.ways = new Map(Object.keys(M.frames).map((n) => [n, []]));
    const way = (a, b, back) => {
      this.ways.get(a).push(b);
      if (back) this.ways.get(b).push(a);
    };
    for (const [set, n] of Object.entries(M.sets)) {
      const at = (i) => `${set}_${two(i)}`;
      const ends = M.joins[set];
      if (ends) {
        const line = [ends[0], ...Array.from({ length: n - 1 }, (_, i) => at(i + 1)), ends[1]];
        for (let i = 1; i < line.length; i++) way(line[i - 1], line[i], set.startsWith('down'));
      } else if (set === 'path') for (let i = 1; i < n; i++) way(at(i - 1), at(i), true);
      else if (set.startsWith('walk')) for (let i = 0; i < n; i++) way(at(i), at((i + 1) % n));
      else {
        const w = M.yaws.length;
        for (let i = 0; i < n; i++) {
          if ((i + 1) % w) way(at(i), at(i + 1), true);
          if (i + w < n) way(at(i), at(i + w), true);
        }
      }
    }
  }

  /** What he needs: `way`, the frames he is on his way through, then `steps` from there on every side. */
  ask(way, steps) {
    const want = [...way];
    if (this.has(`${way[0]}b`)) want.push(`${way[0]}b`);
    const near = new Set(way);
    let edge = [way[0], way.at(-1)];
    for (let k = 0; k < steps; k++) {
      edge = edge.flatMap((n) => this.ways.get(n)).filter((n) => !near.has(n) && near.add(n));
      want.push(...edge);
    }
    this.need(want);
  }
}

const two = (i) => String(i).padStart(2, '0');

function make(cls) {
  const el = document.createElement('div');
  el.className = cls;
  el.setAttribute('aria-hidden', 'true');
  return el;
}
