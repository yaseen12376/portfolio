/**
 * What the places where he is not a film share (toolkit-cameo.js,
 * experience-layers.js): there the visitor decides what he does next, so his
 * frames are places to be in, and these take him between them.
 */

import { versionOf } from '../core/asset.js';
import { came, hurry, inLine, pace } from '../core/line.js';
import { filesOf, partName, unpack } from './clip-parts.js';

const FPS = 30; // he goes through no more of them in a second
const SPARE = 0.75; // ...and the rest of a part has to come in this much of the time he takes to go through it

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

const manifests = new Map();

/** What there is in a folder ('/him/contact/'): its manifest, fetched once, by whoever asks first. */
export function manifest(base) {
  if (!manifests.has(base)) {
    const v = versionOf(base.slice(0, -1));
    const coming = fetch(`${base}manifest.json${v ? `?v=${v}` : ''}`).then((r) => {
      if (!r.ok || !/json/.test(r.headers.get('content-type') ?? '')) throw new Error(`manifest: ${r.status}`);
      return r.json();
    });
    coming.catch(() => manifests.delete(base)); // (whoever wants it later asks again)
    manifests.set(base, coming);
  }
  return manifests.get(base);
}

/**
 * The frames: every file as it came, and the few he can be in next unpacked.
 *
 * They come in parts (the manifest's `bins`; a frame's `in` says which; with
 * none, all are 'frames'), and a part in files of a second each. A frame can be
 * had as soon as it is here, before the rest of its file.
 */
export class FrameFiles {
  static CAP = 72e6; // bytes unpacked, at most (what he needs now is never let go)

  /** el: the section they are for: the nearer it is, the sooner they come (line.js). */
  constructor(M, base, el) {
    Object.assign(this, { M, base, el, files: new Map(), open: new Map(), busy: new Set(), queue: [], want: new Set(), bytes: 0 });
    this.v = versionOf(base.slice(0, -1));
    this.got = new Set(); // parts that are all here
    this.coming = new Map();
    this.seconds = Object.fromEntries(Object.entries(filesOf(M)).map(([part, files]) => [part, files.map((names, p) => ({ part, p, names, bytes: names.reduce((n, f) => n + M.frames[f].file[1], 0), coming: null, here: false }))]));
  }

  // ------------------------------------------------------------- on their way
  /** One second of a part; first: he is seen with it. */
  second(s, first) {
    const ask = () => inLine(this.el, (priority, signal) => this.read(s, priority, signal), { first, of: `${this.base}${s.part}` });
    s.coming ??= ask().catch(() => new Promise((r) => setTimeout(r, 1200)).then(ask)); // (once more: a phone changes networks)
    s.coming.catch(() => (s.coming = null));
    return s.coming;
  }

  async read(s, priority, signal) {
    const url = `${this.base}${s.part}/${partName(s.p)}${this.v ? `?v=${this.v}` : ''}`;
    const r = await fetch(url, { priority, signal });
    if (!r.ok) throw new Error(`${url}: ${r.status}`);
    await unpack(r, (i, file) => {
      this.files.set(s.names[i], file);
      came(file.size);
    });
    s.here = true;
  }

  /** What he is first seen in and no more: the first two seconds of a part, or those these frames are in, in that order. */
  lead(part, first) {
    const all = this.seconds[part];
    const at = new Map(all.flatMap((s) => s.names.map((n) => [n, s])));
    const need = first ? new Set(first.map((n) => at.get(n)).filter(Boolean)) : all.slice(0, 2);
    return Promise.all(Array.from(need, (s) => this.second(s, true)));
  }

  /** All of a part. */
  fetch(part) {
    if (!this.coming.has(part)) {
      const all = Promise.all(this.seconds[part].map((s) => this.second(s))).then(() => void this.got.add(part));
      all.catch(() => this.coming.delete(part));
      this.coming.set(part, all);
    }
    return this.coming.get(part);
  }

  /** Someone waits for him to do it. */
  hurry(part) {
    hurry(`${this.base}${part}`);
    return this.fetch(part);
  }

  /**
   * All of a part is asked for, and this resolves as soon as he can begin with
   * it: its first two seconds are here, and the rest comes faster than he goes
   * through it. On a slow line that is later: he would stop in the middle.
   */
  async begin(part) {
    const lead = this.lead(part);
    const all = this.fetch(part);
    await lead;
    for (const s of this.seconds[part]) {
      if (this.flows(part)) return;
      await s.coming;
    }
    await all;
  }

  /** It will be here in time, if he goes through it from its first frame on. */
  flows(part) {
    if (this.got.has(part)) return true;
    const list = this.seconds[part];
    if (!list[0].here || (list.length > 1 && !list[1].here)) return false;
    const left = list.reduce((n, s) => n + (s.here ? 0 : s.bytes), 0);
    const time = list.reduce((n, s) => n + s.names.length, 0) / FPS;
    return !left || left < pace() * time * SPARE;
  }

  // ------------------------------------------------------------- unpacked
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
    while (this.busy.size < 6 && this.queue.length) {
      const n = this.queue.shift();
      if (this.files.has(n)) this.unpack(n); // (not here yet: whoever needs it asks again)
    }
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

/** Frames that are whole pictures, each with a blink of its own (`<name>b`) where there is one. */
export class FrameParts extends FrameFiles {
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
