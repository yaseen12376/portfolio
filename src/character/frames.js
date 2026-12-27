/**
 * What the places where he is not a film share (toolkit-cameo.js,
 * experience-layers.js): there the visitor decides what he does next, so his
 * frames are places to be in, and these take him between them.
 */

import { asset } from '../core/asset.js';

/** A number that goes where it's sent in a given time, from whatever speed it has, and stops there. */
export class Glide {
  constructor(x) {
    this.set(x);
  }
  set(x) {
    Object.assign(this, { x, v: 0, a: 0, to: x, t: 1, T: 0 });
  }
  send(to, T) {
    if (to === this.to) return;
    const { x, v, a } = this;
    const d = to - x - v * T - 0.5 * a * T * T;
    const e = -v - a * T;
    // the quintic that ends at `to` with no speed and no push left
    this.c = [x, v, a / 2, (10 * d - 4 * e * T - 0.5 * a * T * T) / T ** 3, (-15 * d + 7 * e * T + a * T * T) / T ** 4, (6 * d - 3 * e * T - 0.5 * a * T * T) / T ** 5];
    Object.assign(this, { to, T, t: 0 });
  }
  step(dt) {
    if (this.t >= this.T) return this.x;
    this.t += dt;
    const { t, c } = this;
    if (t >= this.T) Object.assign(this, { x: this.to, v: 0, a: 0 });
    else {
      this.x = c[0] + t * (c[1] + t * (c[2] + t * (c[3] + t * (c[4] + t * c[5]))));
      this.v = c[1] + t * (2 * c[2] + t * (3 * c[3] + t * (4 * c[4] + t * 5 * c[5])));
      this.a = 2 * c[2] + t * (6 * c[3] + t * (12 * c[4] + t * 20 * c[5]));
    }
    return this.x;
  }
  get still() {
    return this.t >= this.T;
  }
}

/** The frames: every file as it came, and the few he can be in next unpacked. */
export class FrameFiles {
  static CAP = 72e6; // bytes unpacked, at most (what he needs now is never let go)

  constructor(M, files) {
    Object.assign(this, { M, files, open: new Map(), busy: new Set(), queue: [], want: new Set(), bytes: 0 });
  }

  /** All of them in one file, one after another (the manifest says where each is). */
  static async load(base, M) {
    const r = await fetch(asset(`${base}frames.bin`));
    if (!r.ok) throw new Error(`frames: ${r.status}`);
    const all = await r.blob();
    if (all.size !== M.bytes) throw new Error(`frames: ${all.size} of ${M.bytes} bytes`);
    return new this(M, new Map(Object.entries(M.frames).map(([n, { file: [at, size] }]) => [n, all.slice(at, at + size, 'image/webp')])));
  }

  get(name) {
    return this.open.get(name);
  }

  has(name) {
    return this.files.has(name);
  }

  /** A frame and what it is a patch on. */
  parts(name) {
    const on = this.M.frames[name].on;
    return on ? [...this.parts(on), name] : [name];
  }

  ready(name) {
    return this.parts(name).every((n) => this.open.has(n));
  }

  /** These, soonest first: unpacked if they aren't, and kept. */
  need(names) {
    const want = (this.want = new Set(names.flatMap((n) => this.parts(n))));
    for (const n of want) {
      const bm = this.open.get(n);
      if (bm) this.open.delete(n), this.open.set(n, bm); // used last
    }
    this.queue = [...want].filter((n) => !this.open.has(n) && !this.busy.has(n));
    this.pump();
  }

  pump() {
    while (this.busy.size < 6 && this.queue.length) this.unpack(this.queue.shift());
  }

  async unpack(n) {
    this.busy.add(n);
    const bm = await createImageBitmap(this.files.get(n)).catch(() => null);
    this.busy.delete(n);
    // (gone from the screen while it was unpacked: not kept)
    if (bm && (this.open.has(n) || !this.want.has(n))) bm.close();
    else if (bm) {
      this.open.set(n, bm);
      this.bytes += bm.width * bm.height * 4;
      for (const [o, b] of this.open) {
        if (this.bytes <= FrameFiles.CAP) break;
        if (!this.want.has(o)) this.drop(o, b);
      }
    }
    this.pump();
  }

  drop(n, bm) {
    this.open.delete(n);
    this.bytes -= bm.width * bm.height * 4;
    bm.close();
  }

  /** He's gone from the screen: keep the files only. */
  clear() {
    this.queue = [];
    this.want = new Set();
    for (const [n, bm] of this.open) this.drop(n, bm);
  }

  /** (for the tests) these, unpacked */
  async all(names) {
    const all = names.flatMap((n) => this.parts(n)).filter((n) => !this.open.has(n));
    all.forEach((n) => this.want.add(n));
    await Promise.all(all.map((n) => this.unpack(n)));
  }
}

/** Frames in parts, each a file of its own, fetched when it's wanted (the manifest's `bins`; a frame's `in` says which). */
export class FrameParts extends FrameFiles {
  constructor(M, base) {
    super(M, new Map());
    this.base = base;
    this.got = new Set();
    this.coming = new Map();
  }

  fetch(part) {
    if (!this.coming.has(part)) this.coming.set(part, this.add(part).catch((e) => (this.coming.delete(part), Promise.reject(e))));
    return this.coming.get(part);
  }

  async add(part) {
    const r = await fetch(asset(`${this.base}${part}.bin`));
    if (!r.ok) throw new Error(`${part}: ${r.status}`);
    const all = await r.blob();
    if (all.size !== this.M.bins[part]) throw new Error(`${part}: ${all.size} of ${this.M.bins[part]} bytes`);
    for (const [n, f] of Object.entries(this.M.frames)) if (f.in === part) this.files.set(n, all.slice(f.file[0], f.file[0] + f.file[1], 'image/webp'));
    this.got.add(part);
  }

  /** A blink is only laid over its frame when it's wanted. */
  parts(n) {
    return [n];
  }

  ask(names) {
    const want = names.filter((n) => this.files.has(n));
    if (this.files.has(`${want[0]}b`)) want.splice(1, 0, `${want[0]}b`);
    const key = want.join();
    if (key !== this.asked) (this.asked = key), this.need(want);
  }

  clear() {
    this.asked = null;
    super.clear();
  }
}

/**
 * A blink. Only his eyes open and his eyes shut are drawn; in between his lids
 * travel: the shut eyes are laid over the open ones as far down as the lids
 * have come (the manifest says where each eye opens: scripts/eye_lids.py).
 */
export const BLINK = [0.07, 0.11, 0.22]; // s: his lids are down, go up again, are up

/** How far down they are, `t` seconds into it: 0 open, 1 shut. */
export function lidsAt(t) {
  const [down, rise, up] = BLINK;
  const u = t <= 0 || t >= up ? 0 : t < down ? t / down : t < rise ? 1 : (up - t) / (up - rise);
  return Math.round(u * u * (3 - 2 * u) * 24) / 24; // in steps: he is drawn again only when it shows
}

/**
 * `put` draws the shut eyes; this lets as much of them be seen as the lids
 * cover: inside an eye's opening down to the lid's edge, and the skin round it
 * going over from the one picture to the other.
 */
export function closing(ctx, eyes, lids, put) {
  if (!eyes?.length) {
    if (lids > 0.5) put();
    return;
  }
  const { width, height } = ctx.canvas;
  // an edge runs from corner to corner; its middle is where the eye opens (0), where it shuts (1), or between
  const edge = ([x0, y0, x1, y1, top, low], u, back) => {
    const mid = [(x0 + x1) / 2, 2 * (top + (low - top) * u) - (y0 + y1) / 2];
    if (back) ctx.quadraticCurveTo(...mid, x0, y0);
    else ctx.moveTo(x0, y0), ctx.quadraticCurveTo(...mid, x1, y1);
  };
  const within = (u, rule) => {
    ctx.beginPath();
    if (rule) ctx.rect(0, 0, width, height);
    for (const e of eyes) edge(e, 0), edge(e, u, true);
    ctx.clip(rule || 'nonzero');
    put();
  };
  ctx.save();
  ctx.globalAlpha = lids;
  within(1, 'evenodd');
  ctx.restore();
  ctx.save();
  within(lids);
  ctx.restore();
  // and his lashes along the lid
  ctx.save();
  ctx.strokeStyle = 'rgb(74, 36, 30)';
  ctx.globalAlpha = 0.5;
  for (const e of eyes) {
    ctx.lineWidth = (e[2] - e[0]) * 0.024;
    ctx.beginPath();
    edge(e, lids);
    ctx.stroke();
  }
  ctx.restore();
}
