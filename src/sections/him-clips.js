/**
 * Him as pictures that a page can ask for one at a time: loops he waits in, and
 * what he does from there (the case study: case-him.js; Contact: contact-layers.js).
 * A subclass says what comes next (decide) and what may (ahead).
 */
export const FPS = 30; // what he does
const GLANCE = 60; // pictures a second on his way back to where he rests
const DUE = 1e-4; // s: a frame this near its time is due

export const three = (i) => String(i).padStart(3, '0');
export const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
export const smooth = (a, b, v) => {
  const u = clamp((v - a) / (b - a), 0, 1);
  return u * u * (3 - 2 * u);
};

/** Him in one of the views: his picture, and which frame of it he is at. */
export class HimClips {
  /** kit: what there is of him, { M, parts } (kitOf); view: which of its views. */
  constructor(kit, view) {
    const { M, parts } = kit;
    Object.assign(this, { kit, M, frames: parts, view: M.views[view], idle: 0, loop: null, script: null, i: 0, acc: 0, frame: null, alpha: 0, still: false, gaps: [], stalls: 0, manual: false, sure: true });
    // All of him, and what of him is nearer than the jar.
    [this.all, this.near] = ['cr-him', 'cr-him is-near'].map((cls) => {
      const canvas = document.createElement('canvas');
      [canvas.width, canvas.height] = this.view.px;
      const root = document.createElement('div');
      root.className = cls;
      root.setAttribute('aria-hidden', 'true');
      root.append(canvas);
      // A CPU canvas, as clip-player.js: the compositor would keep every frame.
      return { root, canvas, ctx: canvas.getContext('2d', { willReadFrequently: true }), drawn: null };
    });
  }

  get layers() {
    return [this.all, this.near];
  }

  /** Frames a..b of a set, either way round. */
  run(set, a, b) {
    const f = [];
    const fps = FPS / (this.M.sets[set].every ?? 1);
    for (let i = a; a <= b ? i <= b : i >= b; i += a <= b ? 1 : -1) f.push({ n: `${set}_${three(i)}`, set, i, fps });
    return f;
  }

  /**
   * From where he is in it to its nearer end, by how far he moves and not by how
   * many pictures it is: a turned head comes back as a glance does, setting off and
   * arriving gently, and from a breath he is there at once.
   */
  nearest(f, first = 0) {
    const { n, way } = this.M.sets[f.set];
    const to = way[f.i] - way[first] <= way[n - 1] - way[f.i] ? first : n - 1;
    const by = way[to] - way[f.i];
    const steps = Math.ceil((0.1 + 0.05 * Math.sqrt(Math.abs(by))) * GLANCE);
    const list = [];
    for (let k = 1, i = f.i; k <= steps; k++) {
      const at = way[f.i] + by * smooth(0, steps, k);
      if (k === steps) i = to;
      else if (by < 0) while (i > to && way[i - 1] >= at) i--;
      else while (i < to && way[i + 1] <= at) i++;
      list.push({ ...this.run(f.set, i, i)[0], fps: GLANCE });
    }
    return list;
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

  /** A frame, and what of it lies over the jar. */
  both(n) {
    return this.M.frames[`${n}o`] ? [n, `${n}o`] : [n];
  }

  ready(n) {
    return this.manual || this.both(n).every((q) => this.frames.ready(q));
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
    this.ask();
  }

  /** Round and round, till there's something to do. (Not `sure`: his first picture is here, and the rest not yet as fast as he goes through it. He is there, and holds it.) */
  breathe(dt) {
    const { n, every } = this.M.sets[this.loop];
    const next = (this.idle + (this.still || !this.sure ? 0 : (dt * FPS) / every)) % n;
    const f = this.run(this.loop, Math.floor(next), Math.floor(next))[0];
    if (this.frame?.n !== f.n && !this.ready(f.n)) return;
    this.idle = next;
    this.frame = f;
  }

  /** What he does next, if anything (decide): from where his breathing began, the short way there. */
  take(left = 0) {
    const next = this.decide();
    if (!next) return;
    const back = this.frame?.set === this.loop && this.frame.i ? this.nearest(this.frame, 1) : [];
    this.script = { ...next, f: [...back, ...next.f] };
    this.idle = 0;
    this.i = 0;
    this.acc = left;
  }

  /** The frames he may need next, unpacked before he does. */
  ask() {
    const names = this.frame ? [this.frame.n] : [];
    if (this.script) names.push(...this.script.f.slice(this.i, this.i + 24).map((f) => f.n));
    const { n } = this.M.sets[this.loop];
    if (!this.script || this.i > this.script.f.length - 10) for (const d of [0, 1, 2, 3, 4, 5, -1, -2, -3]) names.push(`${this.loop}_${three((Math.floor(this.idle) + d + n) % n)}`);
    names.push(...this.ahead());
    this.wants = [...new Set(names.flatMap((q) => this.both(q)))].filter((q) => this.frames.has(q));
    askAll(this.kit);
  }

  ahead() {
    return [];
  }

  draw() {
    const { frame: f, M } = this;
    const on = !!f && this.alpha > 0.004;
    const both = on ? this.both(f.n) : [];
    this.layers.forEach((l, k) => {
      l.canvas.style.visibility = on && (!k || both[k]) ? 'visible' : 'hidden';
      if (!both[k]) return;
      l.canvas.style.opacity = this.alpha.toFixed(3);
      if (l.drawn === both[k] || !this.ready(f.n)) return;
      l.drawn = both[k];
      l.ctx.setTransform(1, 0, 0, 1, 0, 0);
      l.ctx.clearRect(0, 0, l.canvas.width, l.canvas.height);
      l.ctx.drawImage(this.frames.get(both[k]), M.frames[both[k]].at[0] - this.view.from[0], M.frames[both[k]].at[1] - this.view.from[1]);
    });
  }

  /** Is this point of the window on him? (His picture knows: it is on nothing.) */
  hit(x, y) {
    const { canvas, ctx } = this.all;
    const b = canvas.getBoundingClientRect();
    const [u, v] = [(x - b.left) / b.width, (y - b.top) / b.height];
    if (!(this.alpha > 0.5) || !(u >= 0 && u < 1 && v >= 0 && v < 1)) return false;
    return ctx.getImageData(Math.floor(u * canvas.width), Math.floor(v * canvas.height), 1, 1).data[3] > 200;
  }

  /** For a bubble (src/character/spots.js): u, v of his picture, by his head, in the px of the host. */
  spot(host, u, v, side) {
    const b = this.all.canvas.getBoundingClientRect();
    if (this.alpha < 0.9 || b.bottom < 0 || b.top + v * b.height < 0 || b.top + v * b.height > innerHeight) return null;
    const h = host.getBoundingClientRect();
    return { host, side, x: b.left + u * b.width - h.left, y: b.top + v * b.height - h.top };
  }

  leave() {
    this.layers.forEach((l) => l.root.remove());
    this.wants = [];
    this.kit.here.delete(this);
    askAll(this.kit);
    if (!this.kit.here.size) this.kit.parts.clear();
  }
}

/** All there is of him in one place: M, its manifest; parts, its pictures (FrameParts); here, who draws from them now. */
export const kitOf = (M, parts) => ({ M, parts, here: new Set(), asked: '' });

/** Those of him that are on a page (never in view together) share the frames that are unpacked. */
export function askAll(kit) {
  const want = [...kit.here].flatMap((h) => h.wants ?? []);
  const key = want.join();
  if (key !== kit.asked) (kit.asked = key), kit.parts.need(want);
}
