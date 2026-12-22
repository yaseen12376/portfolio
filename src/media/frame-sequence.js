/**
 * Scroll-driven canvas image sequence.
 *
 * ── Memory: a decode window on a CPU canvas ──────────────────────────────
 *
 * A decoded frame is width*height*4 bytes: 8.3 MB at 1920x1080, so the
 * desktop hero's 180 frames are 1.5 GB decoded. This keeps the compressed
 * files (~32 kB a frame, fetched once) and decodes only a window centred on
 * the playhead, RADIUS frames each side: off the main thread
 * (createImageBitmap), nearest first and the way the scroll is heading
 * first, and closed once the playhead is further away. The hero is scrubbed
 * both ways, so the frames just passed stay decoded for a reversal. Once the
 * scroll leaves the pin only the frame on show is kept.
 *
 * The canvas is a CPU one (willReadFrequently), on purpose. On an
 * accelerated canvas Chrome keeps a decoded copy of every distinct image
 * ever drawn on it in the renderer's `cc` image cache, <img> elements and
 * closed ImageBitmaps alike: the <img> version of this file left ~1 GB of
 * frames there after one scrub of the desktop hero, ~0.55 GB more in the GPU
 * process. On a CPU canvas a closed bitmap is gone, with one catch: drawing
 * an accelerated canvas onto it, even once, sends every later draw through
 * the GPU image cache, where each new bitmap is a new entry (3 GB after a
 * scrub down and back up). Nothing drawn here may be accelerated, so
 * hero-alive.js's scratch canvas is a CPU one too. (Chrome memory-infra
 * dumps, build/review/hero-mem.)
 *
 * ── Never a frozen frame ─────────────────────────────────────────────────
 *
 * Kept from the versions before: a poster paints first so nothing blocks,
 * and a frame that isn't decoded yet is stood in for by the nearest decoded
 * neighbour (within 3), then by a permanently decoded low-res ladder, so a
 * fast scroll degrades to a slightly soft frame rather than a frozen one.
 * The exact frame replaces its stand-in the tick it arrives, the scroll
 * moving or not. Decodes are deduplicated (`decoding`) and capped: an
 * earlier ImageBitmap cut decoded the same index up to 22 times in a scrub,
 * because createImageBitmap is async and `has(i)` alone doesn't stop the
 * next tick asking again.
 */
import { asset } from '../core/asset.js';
import { frameSetFor } from '../core/device.js';

/** Frames fetched at high priority up front. */
const PRIORITY_BURST = 24;
/** Decoded frames kept each side of the playhead. */
const RADIUS = 10;
/**
 * Concurrent decodes: half the logical cores, 2 to 8, so the page keeps the
 * rest. Decoding is the bottleneck in a fast scroll: a wheel notch every
 * frame (~6 frames a tick) showed 33 exact frames in 152 at 4, 63 at 8.
 */
const MAX_DECODES = Math.max(2, Math.min(8, (navigator.hardwareConcurrency || 4) >> 1));

const frameUrl = (dir, i) => asset(`${dir}/f_${String(i).padStart(4, '0')}.webp`);

export class FrameSequence {
  constructor(canvas, { tier = 'high' } = {}) {
    this.canvas = canvas;
    this.tier = tier;
    // A CPU canvas: see the top. Not `desynchronized` (the <img> version
    // was): a desynchronized CPU canvas wasn't composited at all in headless
    // Chromium, and in sync it lands in the same frame as the copy over it.
    this.ctx = canvas.getContext('2d', { alpha: false, willReadFrequently: true });

    this.manifest = null;
    this.count = 0;
    this.blobs = []; // compressed frame files, kept
    this.bitmaps = new Map(); // index -> ImageBitmap, inside the window
    this.decoding = new Set(); // in-flight decodes: the dedupe
    this.failed = new Set(); // frames that wouldn't download or decode
    this.ladder = []; // low-res stand-ins, decoded once and kept
    this.abort = new AbortController();

    this.progress = 0;
    this.direction = 1;
    this.index = 0;
    this._shown = null; // what's on the canvas: the image drawn, and for which index
    this._shownIndex = -1;
    this._parked = false;
    this._ready = false;
    this._disposed = false;
    /** Set by hero-alive.js: paint(ctx, index, scale) after each exact frame. */
    this.overlay = null;
    this.stats = { decodes: 0, closed: 0, peak: 0, standIns: 0 };
  }

  get isReady() {
    return this._ready;
  }

  async init() {
    this.manifest = await (await fetch(asset('/hero/manifest.json'))).json();
    this.spec = this.manifest.tiers[frameSetFor(this.tier)] ?? this.manifest.tiers.desktop;
    this.count = this.spec.count;
    this.resize();

    await this._loadLadder();

    // Start every frame downloading at once. The browser's scheduler orders
    // these better than a hand-rolled queue would, and they are 30-60 KB each.
    this.blobs = new Array(this.count);
    const coming = Array.from({ length: this.count }, (_, i) => {
      const priority = i < PRIORITY_BURST ? 'high' : i > PRIORITY_BURST * 3 ? 'low' : 'auto';
      return fetch(frameUrl(this.spec.dir, i), { priority, signal: this.abort.signal })
        .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(`${r.status}`))))
        .then((b) => {
          if (this._disposed) return;
          this.blobs[i] = b;
          if (Math.abs(i - this.index) <= RADIUS) this._pump();
        })
        .catch(() => {
          this.failed.add(i); // the ladder covers us
          this._onDecoded?.();
        });
    });
    /** Every file is in, or given up on. */
    this.files = Promise.all(coming);

    await this._first();
    if (this._disposed) return this;
    this._ready = true;
    this.draw(true);
    this._pump();
    return this;
  }

  /** The frame on show at load, decoded (or given up on) before anything is drawn. */
  _first() {
    return new Promise((resolve) => {
      this._onDecoded = () => {
        if (!this._disposed && !this.bitmaps.has(this.index) && !this.failed.has(this.index)) return;
        this._onDecoded = null;
        resolve();
      };
      this._pump();
      this._onDecoded?.();
    });
  }

  async _loadLadder() {
    const l = this.manifest.ladder;
    if (!l) return;
    this.ladderEvery = l.every;
    this.ladder = new Array(l.count);
    await Promise.all(
      Array.from({ length: l.count }, (_, i) =>
        fetch(frameUrl(l.dir, i), { signal: this.abort.signal })
          .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(`${r.status}`))))
          .then((b) => createImageBitmap(b))
          .then((bm) => {
            if (this._disposed) return bm.close();
            bm.src = frameUrl(l.dir, i); // which file it is (the review recorders read it)
            this.ladder[i] = bm;
          })
          .catch(() => {})
      )
    );
  }

  /** Frames kept each side of the playhead: none but its own once parked. */
  get _radius() {
    return this._parked ? 0 : RADIUS;
  }

  /**
   * The window: close what has left it, then decode what's missing from it,
   * nearest the playhead first and the way the scroll is heading first, at
   * most MAX_DECODES at a time.
   */
  _pump() {
    if (this._disposed || !this.count) return;
    const c = this.index;
    const r = this._radius;
    for (const [i, bm] of this.bitmaps) {
      if (Math.abs(i - c) <= r) continue;
      bm.close();
      this.bitmaps.delete(i);
      this.stats.closed++;
    }
    const d = this.direction;
    for (let s = 0; s <= r && this.decoding.size < MAX_DECODES; s++) {
      for (const i of s ? [c + s * d, c - s * d] : [c]) {
        if (i < 0 || i >= this.count || this.bitmaps.has(i) || this.decoding.has(i)) continue;
        const blob = this.blobs[i];
        if (!blob) continue; // still downloading: its arrival pumps again
        this._decode(i, blob);
        if (this.decoding.size >= MAX_DECODES) break;
      }
    }
  }

  _decode(i, blob) {
    this.decoding.add(i);
    createImageBitmap(blob).then(
      (bm) => {
        this.decoding.delete(i);
        if (this._disposed || Math.abs(i - this.index) > this._radius) {
          bm.close(); // the playhead moved on meanwhile
          this.stats.closed++;
        } else {
          bm.src = frameUrl(this.spec.dir, i);
          this.bitmaps.set(i, bm);
          this.stats.decodes++;
          this.stats.peak = Math.max(this.stats.peak, this.bitmaps.size);
        }
        this._pump();
        this._onDecoded?.();
      },
      () => {
        this.decoding.delete(i);
        this.failed.add(i); // undecodable: the ladder covers us
        this._onDecoded?.();
      }
    );
  }

  /**
   * Nearest drawable image for frame i: exact, then outward through decoded
   * frames, then the ladder. Never returns null once the ladder has loaded, so
   * draw() never bails and leaves a stale frame on screen.
   */
  _getDrawable(i) {
    const exact = this.bitmaps.get(i);
    if (exact) return exact;
    for (let d = 1; d <= 3; d++) {
      const n = this.bitmaps.get(i - d) ?? this.bitmaps.get(i + d);
      if (n) return n;
    }
    if (this.ladderEvery) {
      const li = Math.round(i / this.ladderEvery);
      for (let d = 0; d <= 4; d++) {
        const l = this.ladder[li - d] ?? this.ladder[li + d];
        if (l) return l;
      }
    }
    return null;
  }

  setProgress(p, direction = 1) {
    this.progress = p;
    this.direction = direction >= 0 ? 1 : -1;
    const index = Math.max(0, Math.min(this.count - 1, Math.round(p * (this.count - 1))));
    // Back inside the pin after shrink(): fill the window again. (Not at a
    // clamped 0 or 1: the update that leaves the pin can come after onLeave.)
    const wake = this._parked && p > 0 && p < 1;
    if (index === this.index && !wake) return;
    this.index = index;
    if (wake) this._parked = false;
    this._pump();
  }

  /** Called from the shared gsap.ticker, after ScrollTrigger has updated. */
  draw(force = false) {
    if (!this._ready && !force) return;
    const exact = this.bitmaps.get(this.index);
    // Already showing this frame, or a stand-in for it until it's decoded
    // (it replaces the stand-in the tick it arrives).
    if (!force && this._shownIndex === this.index && (this._shown === exact || !exact)) return;
    const img = exact ?? this._getDrawable(this.index);
    if (!img) return; // nothing at all yet: the canvas keeps what it has
    this.ctx.drawImage(img, 0, 0, this.canvas.width, this.canvas.height);
    // Overlays (hero-alive.js) are crops of one exact frame: over a
    // neighbour or ladder stand-in they would sit on the wrong picture.
    if (this.overlay && img === exact) {
      this.overlay.paint(this.ctx, this.index, this.canvas.width / (this.spec?.width ?? 1920));
    }
    if (img !== exact) this.stats.standIns++;
    this._shown = img;
    this._shownIndex = this.index;
  }

  resize() {
    // Match the display's real pixel width, capped at the source resolution so
    // the frame is never upscaled. Blitting measured at 0.01ms regardless of
    // size, so this is purely about avoiding softness.
    const srcW = this.spec?.width ?? 1920;
    const srcH = this.spec?.height ?? 1080;
    const target = Math.round(window.innerWidth * (window.devicePixelRatio || 1));
    const w = Math.max(640, Math.min(srcW, target));
    const h = Math.round(w * (srcH / srcW));
    if (this.canvas.width === w && this.canvas.height === h) return;
    this.canvas.width = w;
    this.canvas.height = h;
    this._shown = null;
    this._shownIndex = -1;
    this.draw(true);
  }

  /**
   * The scroll has left the hero: keep only the frame on show (decoded if
   * it isn't yet: a fling can overshoot the pin before it arrives; a resize
   * redraws it), close the rest. The next scroll update inside the pin
   * refills the window.
   */
  shrink() {
    this._parked = true;
    this._pump();
  }

  dispose() {
    this._disposed = true;
    this.abort.abort();
    for (const bm of this.bitmaps.values()) bm.close();
    for (const bm of this.ladder) bm?.close();
    this.bitmaps.clear();
    this.ladder.length = 0;
    this.blobs.length = 0;
    this.decoding.clear();
    this._shown = null;
    this._onDecoded?.(); // an init() still waiting on the first frame settles
  }
}
