/**
 * A case study: he shows you the piece.
 *
 * He stands beside the big jar, hands behind his back.
 *   present  the first one you open in a visit: he leans in to look at it
 *            himself, turns to you and opens a hand toward it
 *   lift     "Lift the glass" (the button, a tap on it, Enter): he takes it by
 *            the ball on its top, carries it across and sets it down at his
 *            side, and holds it there while you look; and puts it back
 *   next     at the page's end, once a visit: out of the way of the arrow with
 *            a slight bow, his hand out toward it: after you
 *
 * On the page for an address that isn't there (not-found.js) the jar is empty:
 * he looks in, shows you, and then opens his other hand to the closest match
 * (match: from where it parts with `present`, whose frames it begins with).
 *
 * ── Two pictures, one glass ─────────────────────────────────────────────
 * He is a picture (scripts/blender/hero/build_cloche.py, packed by
 * scripts/pack_cameo_cloche.py) over the live jar (src/three/scenes/piece.js).
 * The glass is the jar's own: it goes where his hand is in each frame (the
 * manifest has the matrices), still bending the model behind it, and less and
 * less as it leaves. Only its white lights are in his pictures while it moves,
 * where they lie over his sleeve and under his fingers. For the two to be one
 * thing they have to change in the same frame of the screen, so the jar's own
 * loop moves him (step), and then asks him where it is (has).
 *
 * ── The room he needs ───────────────────────────────────────────────────
 * The jar is seen from PULL times as far as it is without him, and he and it
 * are laid out together, clear of the words on their left and the header above
 * (fit). Where there's no room for that he isn't there, and the page is as it
 * was. When a chapter takes the view closer he goes with the picture, and out
 * of it: a close-up is of the model.
 *
 * With a mouse, at full motion. Nothing here takes the pointer.
 */
import { asset } from '../core/asset.js';
import { isCoarsePointer } from '../core/device.js';
import { motionLevel, onMotionChange } from '../core/motion-pref.js';
import { FrameParts, closing, lidsAt } from '../character/frames.js';

const BASE = '/case-cameo/';
const WIDE = '(min-width: 1080px)';

/** How much further off the jar is seen from with him beside it. */
export const PULL = 1.3255;

const FPS = 30; // what he does
const EASY = 10; // his breathing, frames a second
const DUE = 1e-4; // s: a frame this near its time is due
const SOON = 0.9; // s he stands there before he presents it
const SETTLE = 0.7; // s he stands by the arrow before he shows you on
const CLEARS = 18; // frames, from where he lifts the glass off its base, in which it stops bending what is in it
const SEEN = { present: 'case-presented', next: 'case-next' }; // once a visit

// In parts of the jar's box: what of it the jar itself takes to the right of its middle, and the gaps he keeps.
const JAR_RIGHT = 0.8;
// (Over his head his pictures leave some 20 px empty themselves.)
const GAP = { words: 26, top: -8, edge: 12, foot: 14 }; // px
const UNDER = 14; // px: .pd-explorer's own margin
const LEAST = 390; // px: a smaller box than this and he would be a toy

/** The same, getting faster, up to twice his pace. */
const quicker = (list, from = FPS) => list.map((q, k) => ({ ...q, fps: Math.min(2 * FPS, from + 8 * k) }));
const three = (i) => String(i).padStart(3, '0');
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const smooth = (a, b, v) => {
  const u = clamp((v - a) / (b - a), 0, 1);
  return u * u * (3 - 2 * u);
};
const once = (key) => {
  try {
    return sessionStorage.getItem(key) !== '1';
  } catch {
    return !once[key];
  }
};
const did = (key) => {
  once[key] = true;
  try {
    sessionStorage.setItem(key, '1');
  } catch {
    /* (kept for this page only) */
  }
};

export const caseCameoWanted = () => motionLevel() === 'full' && !isCoarsePointer() && matchMedia(WIDE).matches;

// What there is to show, fetched once: { M, parts }, or null when it can't be had.
let store = null;
let got = null;
export function loadCaseCameo() {
  if (!caseCameoWanted()) return Promise.resolve(null);
  return (store ??= fetch(asset(`${BASE}manifest.json`))
    .then((r) => {
      if (!r.ok || !/json/.test(r.headers.get('content-type') ?? '')) throw new Error(`manifest: ${r.status}`);
      return r.json();
    })
    // Rough clay frames are for trying the movement: never on the live site.
    .then((M) => (got = M.clay && !import.meta.env.DEV ? null : { M, parts: new FrameParts(M, BASE) }))
    .catch((e) => {
      console.warn('[case-cameo]', e);
      return null;
    }));
}

// ------------------------------------------------------------------ him
/** Him in one of the views: his picture, and which frame of it he is at. */
class Him {
  constructor(view) {
    const { M, parts } = got;
    Object.assign(this, { M, frames: parts, view: M.views[view], idle: 0, loop: null, script: null, i: 0, acc: 0, frame: null, lids: 0, blink: 1.5, alpha: 0, still: false, gaps: [], stalls: 0, manual: false });
    this.canvas = document.createElement('canvas');
    [this.canvas.width, this.canvas.height] = this.view.px;
    // A CPU canvas, as clip-player.js: the compositor would keep every frame.
    this.ctx = this.canvas.getContext('2d', { willReadFrequently: true });
    this.root = document.createElement('div');
    this.root.className = 'cc-him';
    this.root.setAttribute('aria-hidden', 'true');
    this.root.append(this.canvas);
  }

  /** Frames a..b of a set, either way round. */
  run(set, a, b, fps = FPS, by = 1) {
    const f = [];
    for (let i = a; a <= b ? i <= b : i >= b; i += a <= b ? by : -by) f.push({ n: `${set}_${three(i)}`, set, i, fps });
    return f;
  }

  /** He thinks better of it at frame i: he slows down, and goes back the way he came, faster. */
  undo(set, i, to) {
    const on = this.run(set, i + 1, Math.min(i + 3, this.M.sets[set].n - 1)).map((q, k) => ({ ...q, fps: [21, 13, 7][k] }));
    return [...on, ...quicker(this.run(set, i + on.length - 1, to), 7)];
  }

  /** Time goes by the screen's own frames (as shelf-cameo.js): a whole number of the usual one. */
  even(dt) {
    if (this.manual) return dt;
    const g = this.gaps;
    g.push(dt);
    if (g.length > 31) g.shift();
    let one = [...g].sort((a, b) => a - b)[g.length >> 1];
    for (const hz of [60, 120, 144, 240]) if (Math.abs(one * hz - 1) < 0.04) one = 1 / hz;
    return one > 0 ? Math.min(0.05, one * Math.max(1, Math.round(dt / one))) : 0;
  }

  ready(n) {
    return this.manual || this.frames.ready(n);
  }

  advance(dt) {
    if (!this.script) this.take();
    // (Paused, what he does by himself waits; what he is asked for he does.)
    if (this.script && !(this.still && this.script.own)) {
      this.acc += dt;
      while (this.acc > DUE && this.script) {
        const s = this.script;
        if (this.i >= s.f.length) {
          this.script = null;
          s.end?.();
          this.take(this.acc);
          continue;
        }
        const f = s.f[this.i];
        if (!this.ready(f.n)) {
          this.stalls++;
          this.acc = 0;
          break;
        }
        this.frame = f;
        this.acc -= 1 / f.fps;
        this.i++;
      }
    }
    if (!this.script) this.breathe(dt);
    this.wink(dt);
    this.ask();
  }

  /** Round and round, till there's something to do. (While he blinks he's held.) */
  breathe(dt) {
    const { n } = this.M.sets[this.loop];
    const next = (this.idle + (this.lids || this.still ? 0 : dt * EASY)) % n;
    const f = this.run(this.loop, Math.floor(next), Math.floor(next), EASY)[0];
    if (this.frame && this.frame.n !== f.n && !this.ready(f.n)) return;
    if (!this.frame && !this.ready(f.n)) return;
    this.idle = next;
    this.frame = f;
  }

  /** What he does next, if anything (decide): from where his breathing began, the short way there. */
  take(left = 0) {
    const next = this.decide();
    if (!next) return;
    const { n } = this.M.sets[this.loop];
    const at = this.frame?.set === this.loop ? this.frame.i : 0;
    const back = [];
    if (at) for (let i = at, d = at > n / 2 ? 2 : -2; i > 0 && i < n; i += d) if (i !== at) back.push(...this.run(this.loop, i, i, 2 * FPS));
    this.script = { ...next, f: [...back, ...next.f] };
    this.idle = 0;
    this.i = 0;
    this.acc = left;
  }

  wink(dt) {
    const f = this.frame;
    if (!f) return;
    // In what he does it is where his eyes set off somewhere; waiting, now and then.
    const at = this.M.sets[f.set]?.blinks.find((b) => f.i > b && f.i <= b + this.M.span);
    if (this.script) this.lids = at == null ? 0 : lidsAt((f.i - at) / FPS);
    else {
      if (this.still) this.blink = Math.max(this.blink, 0.5);
      if (this.blink > 0 && this.blink <= dt && !this.M.frames[`${f.n}b`]) this.blink += dt;
      this.blink -= this.still ? 0 : dt;
      if (this.blink < -0.25) this.blink = 1.8 + 3.6 * Math.random();
      this.lids = lidsAt(-this.blink);
    }
  }

  /** The frames he may need next, unpacked before he does. */
  ask() {
    const names = this.frame ? [this.frame.n] : [];
    if (this.script) names.push(...this.script.f.slice(this.i, this.i + 24).flatMap((f) => (this.M.frames[`${f.n}b`] ? [f.n, `${f.n}b`] : [f.n])));
    const { n } = this.M.sets[this.loop];
    if (!this.script || this.i > this.script.f.length - 10) for (const d of [0, 1, 2, 3, 4, -2, -4, -6]) names.push(`${this.loop}_${three((Math.floor(this.idle) + d + n) % n)}`);
    names.push(...this.ahead());
    this.wants = [...new Set(names)].filter((q) => this.frames.has(q));
    if (this.wants[0] && this.frames.has(`${this.wants[0]}b`)) this.wants.splice(1, 0, `${this.wants[0]}b`);
    askAll();
  }

  ahead() {
    return [];
  }

  draw() {
    const { frame: f, canvas, ctx, M } = this;
    const on = !!f && this.alpha > 0.004;
    canvas.style.visibility = on ? 'visible' : 'hidden';
    if (!on) return;
    canvas.style.opacity = this.alpha.toFixed(3);
    const twin = this.lids && this.frames.get(`${f.n}b`) ? `${f.n}b` : null;
    const key = `${f.n}|${twin && this.lids}`;
    if (key === this.drawn || !this.frames.ready(f.n)) return;
    this.drawn = key;
    const put = (n) => ctx.drawImage(this.frames.get(n), ...M.frames[n].at);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.translate(...(this.view.from ?? [0, 0])); // (`lost` is wider than the jar's view, which its frames are measured in)
    put(f.n);
    if (twin && this.lids === 1) put(twin);
    else if (twin) closing(ctx, M.frames[twin].eyes, this.lids, () => put(twin));
  }

  leave() {
    this.root.remove();
    this.wants = [];
    here.delete(this);
    askAll();
    if (!here.size) got.parts.clear();
  }
}

// The two of him on a page (never in view together) share the frames that are unpacked.
const here = new Set();
let asked = '';
function askAll() {
  const want = [...here].flatMap((h) => h.wants ?? []);
  const key = want.join();
  if (key !== asked) (asked = key), got.parts.need(want);
}

// -------------------------------------------------------- beside the jar
/** Beside the empty jar his other hand reaches further out. */
const jarView = (lost) => (lost && got.M.views.lost ? 'lost' : 'jar');

class ByTheJar extends Him {
  constructor(figure, cameo) {
    super(jarView(cameo.lost));
    this.lost = cameo.lost;
    this.asks = new Promise((ok) => (this.wanted = ok));
    for (const e of ['pointerenter', 'focusin']) figure.addEventListener(e, this.wanted, { once: true });
    Object.assign(this, { figure, cameo, loop: 'stands', want: false, holds: false, t: 0, shown: 0, slot: null, away: false, inView: true });
    const { box } = this.view;
    this.root.style.cssText = `left:${100 * box[0]}%;top:${100 * box[1]}%;width:${100 * box[2]}%;height:${100 * box[3]}%`;
    figure.append(this.root);
    this.lift = this.M.sets.lift;
    here.add(this);
    this.io = new IntersectionObserver(([e]) => (this.inView = e.isIntersecting));
    this.io.observe(figure);
    this.load();
    let last = performance.now();
    const tick = (now) => {
      this.raf = requestAnimationFrame(tick);
      const dt = (now - last) / 1000;
      last = now;
      // (Once the jar is live its own loop moves him: the two must change together.)
      if (this.slot || this.manual || dt <= 0 || !this.inView) return;
      this.step(dt);
    };
    this.raf = requestAnimationFrame(tick);
  }

  async load() {
    try {
      await this.frames.fetch('stands');
      const first = this.untold;
      if (first) await Promise.all(this.telling.map((part) => this.frames.fetch(part)));
      // (Few stay to lift the glass off nothing: its 32 MB wait till he has shown them, or for a pointer on the jar.)
      if (this.lost) {
        await this.asks;
        if (!here.has(this)) return;
      }
      await this.frames.fetch('lift');
      if (!first) this.frames.fetch('present').catch(() => {});
    } catch (e) {
      console.warn('[case-cameo]', e);
    }
  }

  has_(part) {
    return this.frames.got.has(part);
  }

  /** What he shows by himself is still to be shown: a piece, once a visit; an empty jar, each time. */
  get untold() {
    return this.lost ? !this.cameo.told : once(SEEN.present);
  }

  /** The parts it is in. */
  get telling() {
    return this.lost && this.M.sets.match ? ['present', 'match'] : ['present'];
  }

  attach(slot) {
    if (!slot.controller?.setHands) return;
    this.slot = slot;
    this.home = null;
    slot.controller.setHands({ take: (on) => this.asked(on), step: (dt) => this.step(dt), has: () => this.has() });
  }

  // ------------------------------------------------------------ the glass
  /** Asked to take it off, or to put it back. Yes, if he's there to. */
  asked(on) {
    if (this.away || !this.frame || this.alpha < 0.5) return false;
    if (on ? !this.has_('lift') : !this.holds && !this.want) return false;
    this.want = on;
    const s = this.script;
    const f = this.frame;
    if (s?.what === 'present' && on) {
      // He's wanted: he straightens up again, or closes his hand, and comes.
      const { turns, offered, at_ease } = this.M.sets.present.at;
      const { n } = this.M.sets.present;
      const on = [...this.run('present', turns, offered), ...this.run('present', offered + 1, at_ease - 1, FPS, 4), ...this.run('present', at_ease, n - 1)];
      if (f.set === 'match') {
        const { here: there, rests } = this.M.sets.match.at;
        const rest = [...this.run('match', 0, there), ...this.run('match', there + 1, rests - 1, FPS, 4), ...this.run('match', rests, this.M.sets.match.n - 1)];
        this.now({ what: 'coming', f: quicker(rest.filter((q) => q.i > f.i)) });
      } else this.now({ what: 'coming', f: f.i <= turns ? this.undo('present', f.i, 0) : quicker(on.filter((q) => q.i > f.i)) });
    } else if (s?.what === 'off' && !on && f.set === 'lift' && f.i < this.lift.moves[0]) {
      // Not touched yet: never mind, then.
      this.now({ what: 'never mind', f: this.undo('lift', f.i, 0) });
    } else if (s?.what === 'off' && !on && f.set === 'lift') {
      // On its way across: down with it, and up again. (As it stands at `shown` is as it does at `take`.)
      const { shown, take } = this.lift.at;
      this.now({ ...s, f: f.i <= shown ? this.run('lift', f.i + 1, shown) : quicker(f.i - shown < take - f.i ? this.run('lift', f.i - 1, shown) : this.run('lift', f.i + 1, take)) });
    } else if (s?.what === 'back' && on && f.set === 'lift' && f.i > this.lift.moves[1]) this.now({ ...s, f: quicker(this.run('lift', f.i, this.lift.n - 1)) });
    return true;
  }

  now(script) {
    this.script = script;
    this.i = 0;
  }

  decide() {
    const { at, n } = this.lift;
    if (this.want && !this.holds) return { what: 'off', f: this.run('lift', 1, at.take), end: () => this.hold(true) };
    if (!this.want && this.holds) return { what: 'back', f: this.run('lift', at.take + 1, n - 1), end: () => this.hold(false) };
    if (!this.holds && this.due()) {
      if (this.lost) this.cameo.told = true;
      else did(SEEN.present);
      return { what: 'present', own: true, f: this.showing(), end: this.wanted };
    }
    return null;
  }

  showing() {
    const { present, match } = this.M.sets;
    if (!this.lost || !match) return this.run('present', 1, present.n - 1);
    return [...this.run('present', 1, match.at.from - 1), ...this.run('match', 0, match.n - 1)];
  }

  hold(yes) {
    this.holds = yes;
    this.loop = yes ? 'holds' : 'stands';
    this.idle = 0;
  }

  due() {
    return this.shown > SOON && !this.want && this.alpha > 0.98 && !this.still && (this.slot ? !this.slot.controller.lifted : this.shown > 3.5) && this.telling.every((part) => this.has_(part)) && this.untold;
  }

  /** Which frame of 'lift' the glass is as in. */
  get at() {
    return this.frame?.set === 'lift' ? this.frame.i : this.holds ? this.lift.at.shown : 0;
  }

  /** Where he has it (piece.js setHands). */
  has() {
    const i = this.at;
    const { moves: [m0, m1], clear: [c0, c1], glass } = this.lift;
    const off = i >= m0 && i <= m1;
    const q = glass[i];
    return {
      m: [q[0], q[1], q[2], 0, q[3], q[4], q[5], 0, q[6], q[7], q[8], 0, q[9], q[10], q[11], 1],
      x: i <= c0 ? clamp((i - m0) / (c0 - m0), 0, 1) : i < c1 ? 1 : clamp((m1 - i) / (m1 - c1), 0, 1),
      // (Gone while it goes straight up, before he tips it: of what a tipped glass bends, the frame holds only scraps.)
      bend: i <= c0 ? 1 - smooth(m0, m0 + CLEARS, i) : i < c1 ? 0 : smooth(m1 - CLEARS, m1, i),
      own: !off,
      done: !this.want && !off && !this.holds,
    };
  }

  // ------------------------------------------------------------- each frame
  step(real) {
    const dt = this.even(real);
    this.t += dt;
    const rig = this.slot?.rig;
    // He's in the picture while it is of the two of them.
    let seen = 1;
    if (rig) {
      const busy = this.script && (this.script.what === 'off' ? this.at < this.lift.at.shown : this.script.what === 'back' && this.at <= this.lift.moves[1]);
      rig.setHeld(!!busy);
      const off = Math.max(Math.abs(1 - rig.zoom.x), 0.6 * Math.hypot(...rig.focus.map((s, i) => s.x - rig.home.target.getComponent(i))));
      seen = busy && !this.away ? 1 : (1 - smooth(0.03, 0.2, off)) * (1 - smooth(0.04, 0.11, Math.abs(rig.pitch.x)));
    }
    // (Full screen is of the jar alone.)
    if (rig && document.fullscreenElement) seen = 0;
    if (seen === 0 && !this.away) {
      this.away = true;
      this.script = null;
      rig.setHeld(false);
      this.slot.controller.handOver(false);
    }
    if (this.away) {
      const c = this.slot.controller;
      if (!seen || !c.settled) {
        this.alpha = 0;
        this.draw();
        return;
      }
      // Back in the picture: as the glass is now.
      const off = c.lifted && this.has_('lift');
      this.want = off;
      this.hold(off);
      this.frame = null;
      this.away = false;
      if (off) c.handOver(true);
    }
    this.advance(dt);
    if (this.frame) this.shown += dt;
    this.alpha = seen * smooth(0, 0.55, this.shown);
    if (rig) this.follow(rig);
    this.draw();
  }

  /** The view moves in: he stays where he stands beside the jar. */
  follow(rig) {
    const { w, h } = this.slot.css;
    if (!w) return;
    const P = rig.camera.position.constructor;
    const on = (cam) => FOOT.map((p) => {
      const v = new P(...p).project(cam);
      return [((v.x + 1) / 2) * w, ((1 - v.y) / 2) * h];
    });
    if (this.home?.w !== w || this.home?.h !== h) {
      const cam = rig.camera.clone();
      cam.position.copy(rig.home.target).addScaledVector(rig.dir, rig.home.distance);
      cam.lookAt(rig.home.target);
      cam.updateMatrixWorld(true);
      this.home = { w, h, p: on(cam) };
    }
    rig.camera.updateMatrixWorld();
    const [a, b] = on(rig.camera);
    const [a0, b0] = this.home.p;
    const s = Math.hypot(b[0] - a[0], b[1] - a[1]) / Math.hypot(b0[0] - a0[0], b0[1] - a0[1]);
    const box = this.view.box;
    const x = a[0] - s * a0[0] + (s - 1) * box[0] * w;
    const y = a[1] - s * a0[1] + (s - 1) * box[1] * h;
    this.root.style.transform = Math.abs(x) + Math.abs(y) + 400 * Math.abs(s - 1) < 0.12 ? '' : `translate(${x.toFixed(2)}px, ${y.toFixed(2)}px) scale(${s.toFixed(5)})`;
  }

  ahead() {
    // The first frames of what he may be asked for next: he sets off at once.
    const s = this.script;
    if (s && this.i < s.f.length - 14) return [];
    const { take } = this.lift.at;
    const first = (s ? s.what === 'off' : this.holds) ? this.run('lift', take + 1, take + 6) : this.run('lift', 1, 6);
    if (!s && this.untold) first.push(...this.run('present', 1, 6));
    return first.map((f) => f.n);
  }

  leave() {
    cancelAnimationFrame(this.raf);
    this.io.disconnect();
    if (this.slot?.live) {
      this.slot.rig.setHeld(false);
      this.slot.controller.setHands(null);
    }
    this.slot = null;
    super.leave();
  }
}
// Where he stands, and a point over it (the jar's world: metres, y up).
const FOOT = [[-1.18, 0, 0], [-1.18, 1.7, 0]];

// ------------------------------------------------------- at the page's end
class ByTheArrow extends Him {
  constructor(card) {
    super('arrow');
    Object.assign(this, { card, loop: 'waits', shown: 0, full: 0 });
    const { px, box, unit } = this.view;
    this.root.style.width = `${box[2]}px`;
    this.root.style.height = `${(box[2] * px[1]) / px[0]}px`;
    this.unit = unit;
    card.append(this.root);
    this.place();
    here.add(this);
    this.io = new IntersectionObserver(([e]) => {
      this.full = e.isIntersecting ? e.intersectionRatio : 0;
      if (e.isIntersecting && !this.near) (this.near = true), this.frames.fetch('next').catch((x) => console.warn('[case-cameo]', x));
      if (this.full && this.fits) this.play();
      else this.stop();
    }, { threshold: [0, 0.2, 0.6, 0.95, 1], rootMargin: '0px' });
    this.io.observe(card);
    this.nearby = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return;
      this.nearby.disconnect();
      this.near = true;
      this.frames.fetch('next').catch((x) => console.warn('[case-cameo]', x));
    }, { rootMargin: '100% 0px' });
    this.nearby.observe(card);
  }

  /** On the card's lower edge, before the arrow, if the title leaves him the room. */
  place() {
    const r = this.card.getBoundingClientRect();
    const arrow = this.card.querySelector('.btn-icon').getBoundingClientRect();
    const title = document.createRange();
    title.selectNodeContents(this.card.querySelector('.pd-next-title'));
    const { box, reach } = this.view;
    const x = arrow.left + arrow.width / 2 - 143 + box[0];
    this.fits = title.getBoundingClientRect().right + 20 < x + reach[0] * box[2];
    this.root.style.left = `${x - r.left - this.card.clientLeft}px`;
    this.root.style.top = `${this.card.clientHeight - 2.8 * this.unit + box[1]}px`;
    this.root.style.display = this.fits ? '' : 'none';
  }

  decide() {
    if (this.shown < SETTLE || this.full < 0.95 || !once(SEEN.next)) return null;
    did(SEEN.next);
    return { what: 'next', f: this.run('next', 1, this.M.sets.next.n - 1) };
  }

  ahead() {
    return !this.script && once(SEEN.next) ? this.run('next', 1, 6).map((f) => f.n) : [];
  }

  step(real) {
    const dt = this.even(real);
    this.advance(dt);
    if (this.frame) this.shown += dt;
    this.alpha = smooth(0, 0.5, this.shown);
    this.draw();
  }

  play() {
    if (this.raf || this.manual) return;
    let last = performance.now();
    const tick = (now) => {
      this.raf = requestAnimationFrame(tick);
      const dt = (now - last) / 1000;
      last = now;
      if (dt > 0) this.step(dt);
    };
    this.raf = requestAnimationFrame(tick);
  }

  stop() {
    cancelAnimationFrame(this.raf);
    this.raf = 0;
    this.wants = [];
    if (got) askAll();
  }

  leave() {
    this.stop();
    this.io.disconnect();
    this.nearby.disconnect();
    super.leave();
  }
}

// ------------------------------------------------------------- on the page
/**
 * Him on one case study's page (its markup is in place), or null where he
 * isn't wanted or there's nothing to show. `jar`: it has a live jar to stand by;
 * `lost`: there's nothing in it.
 */
export function caseCameo(el, { jar, lost = false }) {
  return got && caseCameoWanted() ? new CaseCameo(el, jar, lost) : null;
}

class CaseCameo {
  constructor(el, jar, lost) {
    this.el = el;
    this.lost = lost;
    this.told = false;
    this.figure = jar ? el.querySelector('.pd-piece') : null;
    this.card = el.querySelector('.pd-next');
    this.held = false;
    this.off = new AbortController();
    const again = () => this.set();
    addEventListener('resize', again, { signal: this.off.signal });
    document.addEventListener('fullscreenchange', () => this.view(), { signal: this.off.signal });
    this.unsubscribe = onMotionChange(again);
    document.fonts?.ready.then(() => !this.off.signal.aborted && this.set());
    this.set();
  }

  /** Whether the jar is seen from further off, for him. */
  get pull() {
    return this.by && !document.fullscreenElement ? PULL : 1;
  }

  set() {
    const wanted = caseCameoWanted();
    const fits = wanted && this.figure && this.fit();
    if (fits && !this.by) {
      this.by = new ByTheJar(this.figure, this);
      this.by.still = this.held;
      if (this.slot) this.attach(this.slot);
    } else if (!fits && this.by) {
      const { by } = this;
      this.by = null;
      this.unfit();
      this.view();
      by.leave();
    }
    if (wanted && this.card && !this.end) this.end = new ByTheArrow(this.card);
    else if (!wanted && this.end) this.end = this.end.leave();
    this.end?.place();
    if (import.meta.env.DEV) window.__cameos = { ...window.__cameos, caseJar: this.by, caseNext: this.end, case: this };
  }

  unfit() {
    this.figure.classList.remove('has-him');
    for (const k of ['width', 'left', 'top', '--foot', '--end']) this.figure.style.removeProperty(k);
    this.figure.closest('.pd-head').style.paddingBottom = '';
  }

  /** Him and the jar, clear of the words and the header; false where there's no room. */
  fit() {
    const { figure, el } = this;
    const { reach } = got.M.views[jarView(this.lost)];
    this.unfit();
    const was = figure.getBoundingClientRect();
    // (It may be on its way up, as the page comes in.)
    const rise = new DOMMatrix(getComputedStyle(figure).transform).m42;
    const y = scrollY - rise;
    const words = [...el.querySelectorAll('.pd-title, .pd-short, .pd-head .proj-meta')].map((q) => {
      const r = document.createRange();
      r.selectNodeContents(q);
      return Math.max(...[...r.getClientRects()].map((b) => b.right));
    });
    const card = el.querySelector('.nf-match');
    if (card) words.push(card.getBoundingClientRect().right);
    const left = Math.max(...words) + GAP.words;
    const right = document.documentElement.clientWidth - GAP.edge;
    const top = (document.querySelector('.nav-island')?.getBoundingClientRect().bottom ?? 62) + GAP.top;
    // (The empty jar has its button under it: in view as well, where the window isn't too low for that.)
    const foot = this.lost ? clamp(innerHeight - 620, GAP.foot, 62) : GAP.foot;
    const P = Math.min(was.width, (right - left) / (JAR_RIGHT - reach[0]), (innerHeight - foot - top) / (reach[3] - reach[1]));
    if (!(P >= LEAST)) return false;
    figure.classList.add('has-him');
    figure.style.width = `${P}px`;
    const now = figure.getBoundingClientRect();
    const x = clamp(Math.max(now.left + 0.1187 * P, left - P * reach[0]), 0, right - JAR_RIGHT * P);
    const down = Math.max(0, top - P * reach[1] - (now.top + y));
    figure.style.left = `${x - now.left}px`;
    figure.style.top = `${down}px`;
    // What comes under it starts lower, over the empty foot of the jar's picture; what is laid on that foot, and at
    // its end, moves in as far.
    const head = figure.closest('.pd-head');
    const under = 0.07 * P;
    const lower = now.top - rise + down + P - under - head.getBoundingClientRect().bottom - UNDER;
    head.style.paddingBottom = `${Math.max(0, lower)}px`;
    figure.style.setProperty('--foot', `${under + Math.min(0, lower)}px`);
    figure.style.setProperty('--end', `${Math.max(0, x + P - head.getBoundingClientRect().right)}px`);
    return true;
  }

  /** The jar's camera, as far off as it should be. */
  view() {
    const { slot } = this;
    if (slot?.live) slot.rig.setPull(this.pull);
  }

  attach(slot) {
    this.slot = slot;
    this.view();
    this.by?.attach(slot);
  }

  /** Pause: he stands still too. */
  hold(on) {
    this.held = on;
    if (this.by) this.by.still = on;
  }

  /** The jar is still on its way to its place: he's there when it is. */
  late(s) {
    if (this.by) this.by.shown = -s;
  }

  destroy() {
    this.off.abort();
    this.unsubscribe();
    this.by?.leave();
    this.end?.leave();
    this.by = this.end = this.slot = null;
  }
}
