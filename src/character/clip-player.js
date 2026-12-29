/**
 * Pre-rendered clips of him on a canvas: the frames of a few clips (one WebP
 * a frame, transparent film), played at the render's rate, cut from one to
 * another at chosen frames with a short crossfade, and held in memory only
 * around where playback is. One player per place he appears (Contact now;
 * Work, About and the footer next), so each section's cameo is only its
 * staging: where he stands, what sets him off, what the page does with it.
 *
 * ── Memory: a decode window ─────────────────────────────────────────────
 * A decoded frame is width x height x 4 bytes: 3.7 MB at Contact's
 * 986 x 928, so Contact's 461 frames would be 1.7 GB decoded. Kept as <img>
 * elements, the browser holds what fits in its decode cache and decodes the
 * rest again inside drawImage, on the main thread, as each frame is drawn.
 * Here the compressed files are fetched once, a second of them at a time
 * (clip-parts.js), and kept (~30 kB a frame), and decoded off the main
 * thread (createImageBitmap) a second ahead of the playhead along the path
 * it will take (less before he is on the screen); bitmaps behind it are closed.
 * A frame that isn't decoded in time is held, never skipped (`stats.stalls`
 * counts the holds).
 *
 * The canvas is a CPU one (willReadFrequently), on purpose. On an
 * accelerated canvas Chrome's compositor keeps its own decoded copy of every
 * distinct image ever drawn, closed bitmaps included: Contact's 461 frames
 * left 1.6 GB in it, ~2.1 GB in all, the same as with <img> elements.
 * Drawn on a CPU canvas, a closed bitmap is gone: ~0.15 GB in all (Chrome
 * memory-infra dumps, build/review/engine/mem). It costs nothing seen: the
 * page held 60 fps through Contact's idle and act (99th-percentile frame
 * 16.8 ms; build/review/engine/draw_cost.mjs).
 *
 * ── Playback ────────────────────────────────────────────────────────────
 *   loop(clip, k)     the clip he idles in, from frame k
 *   cut(clip, {when, fade, then})
 *                     a one-shot (an act): starts at the first loop frame
 *                     where when(k) is true (frames whose pose matches the
 *                     act's first), drawn over that frame at rising opacity
 *                     for `fade` frames; after its last frame playback goes
 *                     on at `then` ({clip, k}, or a function returning one)
 *   bouts(first, {pick, entry})
 *                     an idle of short moves in place of one loop: every one
 *                     starts and ends on the same frame, so they follow each
 *                     other in any order with no fade. pick(clip) names the
 *                     one after `clip`, asked a second before it's needed.
 *                     Any of them counts as the idle for a cut
 *   swap(clip, {fade, then})
 *                     on to another bout now, not at the end of this one: from
 *                     the first frame whose pose is close to the shared one
 *                     (`entry`: {clip: [frames]}), over a short crossfade.
 *                     `then` makes it a one-shot, as in cut: an act that
 *                     starts on the shared frame too
 *   pose(clip, k)     hold this one frame (an act told in stills)
 *   hold              reduced motion: the loop stays on its frame; a cut
 *                     still plays, and he holds again where it ends
 *   events            each clip's `events` ({k: name}) are sent to onEvent
 *                     as playback reaches them, with 'cut' and 'end'; the
 *                     page acts on the frame (a sheet handed over, a counter
 *                     ticking as his finger crosses a line)
 *
 * ── Loading ─────────────────────────────────────────────────────────────
 * watch(el): the files are fetched once the section is within 1.5 screens,
 * playback runs while it is on screen, and every bitmap is closed when it is
 * far away again (the compressed files stay).
 */
import { asset } from '../core/asset.js';
import { NEAR, came, hurry, inLine } from '../core/line.js';
import { PART, partName, unpack } from './clip-parts.js';

const AHEAD = 24; // frames decoded ahead of the playhead (1 s at 24 fps)
const LEAD = 8; // frames of a waiting cut decoded before it, and of a clip that isn't on the screen yet: it can begin, and the rest is quickly there
const DECODING = 3; // decodes in flight

const ORIGIN = [0, 0];

const id = (c, k) => `${c}:${k}`;

const toBitmap =
  typeof createImageBitmap === 'function'
    ? (blob) => createImageBitmap(blob)
    : (blob) =>
        new Promise((res, rej) => {
          const im = new Image();
          const url = URL.createObjectURL(blob);
          im.onload = () => {
            URL.revokeObjectURL(url);
            res(im);
          };
          im.onerror = () => rej(new Error('decode failed'));
          im.src = url;
        });

const close = (bm) => bm.close?.();

export class ClipPlayer {
  /**
   * base: the folder ('/him/work/'); clips: { name: { n, dir?, events?,
   * at? } } (frames at base + dir + '/f_0000.webp'; at: [x, y], where they go
   * on the canvas when they don't fill it); fps; canvas; pin: [[clip, from,
   * count]] kept decoded whenever the player is active (an act's first
   * frames, so it starts the moment it's asked for); fetch: [[clip, from]]
   * in the order to download them; onEvent(name, clip, k).
   * over: { canvas, at: [x, y, w, h] }: every picture carries a second one,
   * packed in a corner of it, for a canvas of its own (About: what of him is
   * in front of the headline). onFrame(clip, k): each frame as it is drawn,
   * for what on the page moves with him. el: the section he is in (the
   * nearer it is, the sooner his pictures come: line.js).
   */
  constructor({ base, clips, fps, canvas, el, over = null, pin = [], fetch = [], onEvent = () => {}, onFrame = null }) {
    this.base = base;
    this.el = el;
    this.clips = clips;
    this.fps = fps;
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d', { willReadFrequently: true }); // a CPU canvas: see the top
    this.over = over && { ctx: over.canvas.getContext('2d', { willReadFrequently: true }), at: over.at };
    this.onFrame = onFrame;
    this.pins = pin;
    this.order = fetch;
    this.onEvent = onEvent;

    this.blobs = new Map();
    this.parts = new Map(); // what is coming, or came: a second of a clip each
    this.bitmaps = new Map();
    this.decoding = new Set();
    this.wanted = new Set();
    this.waiters = [];

    this.loopClip = null;
    this.idles = new Set(); // the clips he idles in: the loop, or the bouts
    this.pick = null; // bouts: what follows a bout
    this.entry = null; // bouts: {clip: Set of frames close to the shared pose}
    this.next = null; // bouts: what was picked, once asked
    this.cur = null; // { clip, k }
    this.then = null; // where the playing one-shot goes after its last frame
    this.pending = null; // a cut waiting for its frame
    this.from = null; // the loop frame a cut fades in over
    this.fade = 0;
    this.fadeN = 0;
    this.hold = false;
    this.off = false; // not shown at all (motion off): never plays
    this.posed = false; // holding one frame (pose)
    this.active = false;
    this.visible = false;
    this.raf = 0;
    this.drawn = '';
    this.stats = { stalls: 0, decodes: 0, closed: 0, peak: 0 };
  }

  url(c, k) {
    return `${this.base}${this.clips[c].dir ?? c}/f_${String(k).padStart(4, '0')}.webp`;
  }

  // ------------------------------------------------------------- loading
  /** Part `p` of `c` (clip-parts.js), its frames kept as they come. */
  part(c, p) {
    const key = id(c, p);
    if (!this.parts.has(key)) {
      const url = asset(`${this.base}${this.clips[c].dir ?? c}/${partName(p)}`);
      const coming = inLine(
        this.el,
        (priority, signal) =>
          fetch(url, { priority, signal }).then((r) => {
            if (!r.ok) throw new Error(`${url}: ${r.status}`);
            return unpack(r, (i, file) => {
              this.blobs.set(id(c, p * PART + i), file);
              came(file.size);
              this.pump();
            });
          }),
        { first: !p && c === this.order[0]?.[0], of: `${this.base}${c}` },
      );
      coming.catch(() => setTimeout(() => this.parts.delete(key), 1000)); // whoever wants it after that asks again
      this.parts.set(key, coming);
    }
    return this.parts.get(key);
  }

  /** Frame `k`'s file is here, or on its way. */
  blob(c, k) {
    return this.blobs.has(id(c, k)) ? Promise.resolve() : this.part(c, Math.floor(k / PART));
  }

  /** Every frame of `c`, downloaded from the part with frame `from` on (wrapping). */
  load(c, from = 0) {
    const n = Math.ceil(this.clips[c].n / PART);
    const first = Math.floor(from / PART);
    return Promise.all(Array.from({ length: n }, (_, i) => this.part(c, (first + i) % n)));
  }

  /** All there is of him here, in the order given. */
  bring() {
    this.loading ||= Promise.all(this.order.map(([c, from]) => this.load(c, from))).catch((e) => console.warn('[clip-player]', e));
  }

  /**
   * The current frame, fetched, decoded and drawn: he's there before the rest
   * loads. The frames he is first seen in are files of their own as well
   * (CLIPS, vite.config.js), and on a phone that is all there is to load.
   */
  async poster() {
    const { clip, k } = this.cur;
    const r = await fetch(asset(this.url(clip, k)));
    if (r.ok) this.blobs.set(id(clip, k), await r.blob());
    await this.ready(clip, k, 1);
    this.draw(true);
  }

  /** Resolves once frames k0 .. k0+count-1 of `c` are decoded (they're kept until then). */
  ready(c, k0, count) {
    const keys = Array.from({ length: count }, (_, i) => id(c, k0 + i));
    if (keys.every((key) => this.bitmaps.has(key))) return Promise.resolve();
    return new Promise((resolve, reject) => {
      const w = { keys, resolve, c, k0, count };
      this.waiters.push(w);
      for (let i = 0; i < count; i++) this.blob(c, k0 + i).catch(reject);
      this.pump(true);
    });
  }

  has(c, k) {
    return this.bitmaps.has(id(c, k));
  }

  // ------------------------------------------------------- decode window
  /** The frames to have decoded now, most urgent first. */
  plan() {
    const order = [];
    const add = (c, k) => {
      const key = id(c, k);
      if (!this.wanted.has(key)) {
        this.wanted.add(key);
        order.push([c, k]);
      }
    };
    this.wanted.clear();
    if (this.cur) {
      let { clip: c, k } = this.cur;
      let then = this.then;
      add(c, k);
      if (this.from) add(this.from.clip, this.from.k);
      const p = this.pending;
      if (p) for (let i = 0; i < Math.min(LEAD, this.clips[p.clip].n); i++) add(p.clip, i);
      const held = this.posed || (this.hold && this.idles.has(c));
      for (let i = 0; i < (held ? 0 : this.visible ? AHEAD : LEAD); i++) {
        k++;
        if (k >= this.clips[c].n) {
          if (this.idles.has(c)) ({ clip: c, k } = this.after(c));
          else if (then) {
            ({ clip: c, k } = typeof then === 'function' ? then() : then);
            then = null;
          } else break;
        }
        add(c, k);
      }
    }
    for (const w of this.waiters) for (let i = 0; i < w.count; i++) add(w.c, w.k0 + i);
    for (const [c, from, count] of this.pins) for (let i = 0; i < count; i++) add(c, from + i);
    return order;
  }

  /** Close what's no longer wanted; start decoding what is, in order. */
  pump(force = false) {
    if (!this.active && !force && !this.waiters.length) return;
    const order = this.plan();
    for (const [key, bm] of this.bitmaps) {
      if (this.wanted.has(key)) continue;
      close(bm);
      this.bitmaps.delete(key);
      this.stats.closed++;
    }
    for (const [c, k] of order) {
      if (this.decoding.size >= DECODING) break;
      const key = id(c, k);
      if (this.bitmaps.has(key) || this.decoding.has(key)) continue;
      const blob = this.blobs.get(key);
      if (!blob) {
        if (this.active) this.blob(c, k).catch(() => {}); // pumps again when it's in
        continue;
      }
      this.decoding.add(key);
      toBitmap(blob).then(
        (bm) => {
          this.decoding.delete(key);
          if (!this.wanted.has(key)) {
            close(bm); // passed by meanwhile
          } else {
            // The file it came from (the review recorder reads it, as an <img>'s).
            bm.src = this.url(c, k);
            this.bitmaps.set(key, bm);
            this.stats.decodes++;
            this.stats.peak = Math.max(this.stats.peak, this.bitmaps.size);
            this.settle();
            // the frame on show arrived while nothing is playing (he holds): show it
            if (!this.raf && this.cur && key === id(this.cur.clip, this.cur.k)) this.draw();
          }
          this.pump();
        },
        (e) => {
          this.decoding.delete(key);
          console.warn('[clip-player]', key, e);
        },
      );
    }
  }

  settle() {
    this.waiters = this.waiters.filter((w) => {
      if (!w.keys.every((key) => this.bitmaps.has(key))) return true;
      w.resolve();
      return false;
    });
  }

  /** Near: decode around the playhead. */
  activate() {
    if (this.active) return;
    this.active = true;
    this.bring();
    this.pump();
  }

  /** Far away: every bitmap closed (the downloaded files stay). */
  release() {
    this.active = false;
    this.stop();
    for (const bm of this.bitmaps.values()) close(bm);
    this.stats.closed += this.bitmaps.size;
    this.bitmaps.clear();
    this.drawn = '';
  }

  /** Fetch on the way there, decode near the screen, play on it, let go far from it. */
  watch(el, { near = '150% 0px', margin = '120px' } = {}) {
    this.io = [
      new IntersectionObserver((es, _, e = es.at(-1)) => e.isIntersecting && this.bring(), { rootMargin: NEAR }),
      new IntersectionObserver((es, _, e = es.at(-1)) => (e.isIntersecting ? this.activate() : this.release()), { rootMargin: near }),
      new IntersectionObserver(
        ([e]) => {
          this.visible = e.isIntersecting;
          if (this.visible) this.play();
          else this.stop();
          this.pump();
        },
        { rootMargin: margin },
      ),
    ];
    this.io.forEach((io) => io.observe(el));
  }

  // ------------------------------------------------------------ playback
  loop(c, k = 0) {
    this.loopClip = c;
    this.idles = new Set([c]);
    this.pick = this.entry = this.next = null;
    this.seek(c, k);
  }

  bouts(first, { pick, entry }) {
    this.loopClip = first;
    this.idles = new Set(Object.keys(entry));
    this.entry = Object.fromEntries(Object.entries(entry).map(([c, ks]) => [c, new Set(ks)]));
    this.pick = pick;
    this.next = null;
    this.seek(first, 0);
  }

  /** Where the idle goes after the last frame of `c`: round again, or on to the next bout. */
  after(c) {
    if (!this.pick) return { clip: c, k: 0 };
    this.next ||= this.pick(c);
    return { clip: this.next, k: 0 };
  }

  swap(c, { fade = 3, then = null } = {}) {
    if (this.busy || (this.cur?.clip === c && !this.pending)) return; // an act is on, or he's at it
    const lead = Array.from({ length: LEAD }, (_, i) => i);
    // its first frames have to be decoded: until they are he goes on with this one
    const when = (k, at) => k < this.clips[at].n - fade && this.entry[at].has(k) && lead.every((i) => this.has(c, i));
    this.cut(c, { when, fade, then });
  }

  /** Every file of `c` is here: it would play through. */
  loaded(c) {
    for (let k = 0; k < this.clips[c].n; k++) if (!this.blobs.has(id(c, k))) return false;
    return true;
  }

  /** Straight to a frame, no fade (a held pose changing, a reset). */
  seek(c, k) {
    this.cur = { clip: c, k };
    this.posed = false;
    this.pending = null;
    this.then = null;
    this.from = null;
    this.fade = 0;
    this.drawn = '';
    this.pump();
    this.draw();
  }

  /** One frame, held until the next pose or seek: nothing plays. */
  async pose(c, k) {
    await this.ready(c, k, 1);
    this.seek(c, k);
    this.posed = true;
    this.stop();
  }

  cut(c, { when = () => true, fade = 0, then = null } = {}) {
    this.pending = { clip: c, when, fade, then };
    hurry(`${this.base}${c}`);
    this.pump();
  }

  /** A one-shot playing or waiting to: he's busy. (On from one bout to another is not.) */
  get busy() {
    return (!!this.pending && !this.idles.has(this.pending.clip)) || (!!this.cur && !this.idles.has(this.cur.clip));
  }

  /** Reduced motion, and nothing but the idle to play: he keeps still. */
  get resting() {
    if (this.posed) return true;
    return this.hold && !this.pending && this.idles.has(this.cur.clip);
  }

  play() {
    if (this.raf || this.off || !this.visible || !this.cur) return;
    if (this.resting) return this.draw(); // he holds
    this.last = performance.now();
    this.acc = 0;
    const tick = (now) => {
      this.raf = requestAnimationFrame(tick);
      this.acc += Math.min(250, now - this.last);
      this.last = now;
      const step = 1000 / this.fps;
      while (this.acc >= step) {
        this.acc -= step;
        this.advance();
      }
      this.draw();
      if (this.resting) this.stop(); // back to holding
      else this.pump();
    };
    this.raf = requestAnimationFrame(tick);
  }

  stop() {
    cancelAnimationFrame(this.raf);
    this.raf = 0;
  }

  emit(c, k) {
    const name = this.clips[c].events?.[k];
    if (name) this.onEvent(name, c, k);
  }

  advance() {
    const cur = this.cur;
    let { clip: c, k } = cur;
    let then = this.then;
    if (!(this.hold && this.idles.has(c))) {
      k++;
      if (k >= this.clips[c].n) {
        if (this.idles.has(c)) ({ clip: c, k } = this.after(c));
        else if (then) {
          ({ clip: c, k } = typeof then === 'function' ? then() : then);
          then = null;
        } else k = this.clips[c].n - 1; // nowhere to go: it holds its last frame
      }
    }
    const p = this.pending;
    if (p && this.idles.has(c) && p.when(k, c)) {
      if (!this.has(p.clip, 0) || !this.has(c, k)) return this.stats.stalls++;
      this.pending = null;
      this.next = null;
      this.from = p.fade ? { clip: c, k } : null;
      this.fade = this.fadeN = p.fade;
      this.cur = { clip: p.clip, k: 0 };
      this.then = p.then;
      this.onEvent('cut', p.clip, 0);
      this.emit(p.clip, 0);
      return;
    }
    if (!this.has(c, k)) return this.stats.stalls++; // held, not skipped
    const left = c !== cur.clip ? cur.clip : null;
    if (k === 0 && this.idles.has(c)) this.next = null; // on the next bout: what follows it isn't known yet
    this.cur = { clip: c, k };
    this.then = then;
    if (this.fade > 0 && --this.fade === 0) this.from = null;
    this.emit(c, k);
    if (left) this.onEvent('end', left, k);
  }

  draw(force = false) {
    const { clip, k } = this.cur ?? {};
    if (clip == null) return;
    const key = this.fade ? `${id(clip, k)}~${this.fade}` : id(clip, k);
    if (!force && key === this.drawn) return;
    const bm = this.bitmaps.get(id(clip, k));
    if (!bm) return; // not decoded yet: what's on the canvas stays
    const under = this.fade && this.from ? this.bitmaps.get(id(this.from.clip, this.from.k)) : null;
    const { ctx, canvas } = this;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    // the crossfade: the loop's frame goes as the cut's comes, the two added
    // up (laid over each other they would thin him out half way)
    const a = under ? 1 - this.fade / (this.fadeN + 1) : 1;
    if (under) {
      ctx.globalAlpha = 1 - a;
      ctx.drawImage(under, ...(this.clips[this.from.clip].at ?? ORIGIN));
      ctx.globalCompositeOperation = 'lighter';
    }
    ctx.globalAlpha = a;
    ctx.drawImage(bm, ...(this.clips[clip].at ?? ORIGIN));
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = 'source-over';
    if (this.over) {
      const o = this.over.ctx;
      const [x, y, w, h] = this.over.at;
      o.clearRect(0, 0, w, h);
      o.drawImage(canvas, x, y, w, h, 0, 0, w, h);
      ctx.clearRect(x, y, w, h);
    }
    this.drawn = key;
    this.onFrame?.(clip, k);
  }

  destroy() {
    this.io?.forEach((io) => io.disconnect());
    this.release();
    this.waiters = [];
  }
}
