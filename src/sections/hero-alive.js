/**
 * Hero-alive: while the scroll rests on the hero's first or last frame, he
 * is alive in it. On the face (top of the page) his eyes follow your cursor
 * and he blinks; on the full figure (end of the hero) his head and eyes
 * follow you, he waves hello once a visit, and he startles if you click him
 * (sharper the second time; a third and he turns away for a while).
 *
 * ── How ──────────────────────────────────────────────────────────────────
 * No second canvas, no alpha video, no WebGL. Each pose is a small crop of
 * the frame, rendered in Blender with one thing changed (the same seed and
 * samples, so everything else in it is the frame's own pixels), and each
 * set comes with one feathered mask of what its cells move
 * (scripts/encode-alive.mjs). After the sequence blits a frame, `paint`
 * draws the current crops over it on the same canvas, each through its
 * set's mask. The crops are made for one frame each, so they are drawn
 * only when that exact frame is the one on screen.
 *
 * ── Behaviour ────────────────────────────────────────────────────────────
 * What he attends to, when he dozes off, and whether he waves or startles
 * come from the behaviour layer (src/character/brain.js), shared by every
 * place he appears. This file decides how the crops show it:
 *   - Eyes move in saccades, jumps rather than glides, held at least ~90 ms.
 *     A big jump sometimes comes with a blink (gaze-evoked blinks).
 *   - Blinks every 2.6-6.2 s, occasionally doubled; they close about twice
 *     as fast as they open (~230 ms in all on the face).
 *   - The eyes lead the head: on the figure the head steps toward its
 *     target a cell at a time with a quick crossfade, while each cell's eyes
 *     already look further than the head has turned.
 *   - Drowsy lids and sleep use the blink crops held part-way or shut; on
 *     the figure his head drops to the lowest row of the grid.
 *   - Nothing at all with reduced motion or Save-Data.
 *
 * ── Live ─────────────────────────────────────────────────────────────────
 * On a machine that holds it (src/hero-live/capable.js, then a speed
 * trial), the live WebGPU face (src/hero-live/face.js) takes over both
 * frames once loaded: the same brain drives its eyes, head and lids
 * continuously instead of a grid of crops. The big acts stay Cycles clips
 * (the wave, the startle): he turns to you, the live face fades out over
 * the clip's first frame, and comes back when it ends. Until he's loaded,
 * and wherever he can't run, the crops do it all.
 */
import { gsap } from '../core/motion.js';
import { frameSetFor, isCoarsePointer } from '../core/device.js';
import { emit, state as page } from '../core/signals.js';
import { brain } from '../character/brain.js';
import { addSpot } from '../character/spots.js';
import { asset } from '../core/asset.js';
import { motionLevel } from '../core/motion-pref.js';
import { canRunLive } from '../hero-live/capable.js';

const MANIFEST = '/hero/alive/manifest.json';

// Blinks as (ms since start, lid phase); the last entry ends it. The face
// has four drawn phases, the small figure two. Keys sit a little before
// each 16.7 ms tick, or a 60 Hz display skips the phase between two.
const BLINK_TOP = [[0, 0.3], [15, 0.55], [31, 0.8], [47, 1.0], [97, 0.8], [137, 0.55], [182, 0.3], [227, null]];
const BLINK_END = [[0, 0.55], [31, 1.0], [95, 0.55], [170, null]];

const MIN_FIXATION = 90; // ms between saccades
const HEAD_STEP = 70; // ms per head cell
const HEAD_FADE = 45; // ms crossfade between head cells
const STILL = 3000; // cursor still this long: small darts of his own
const LIVE_SETTLE = 700; // ms on the end frame before the live face shows (a hello may come first)
const SHARPER = 1.4; // a second startle soon after the first: the same drawings, this much faster
const rand = (a, b) => a + Math.random() * (b - a);
const deg = (r) => (r * 180) / Math.PI;
// Where a bubble starts, beside his head (fractions of the frame); on a phone's
// tall band the only free place is over him, and only on the full figure.
const BESIDE = { top: [0.655, 0.3], end: [0.572, 0.35] };
const ABOVE = [0.5, 0.24];

export function initHeroAlive(opts) {
  if (navigator.connection?.saveData) return null;
  const alive = new HeroAlive(opts);
  alive.init().catch((err) => {
    // No overlays is a fine state (none encoded yet, a failed fetch): the
    // hero plays as it always has. Only worth a word while developing.
    if (!alive.disposed && import.meta.env.DEV) console.warn('[hero-alive] off:', err.message || err);
  });
  return alive;
}

class HeroAlive {
  constructor({ sequence, canvas, section, tier }) {
    this.seq = sequence;
    this.canvas = canvas;
    this.section = section;
    this.tier = tier;
    this.coarse = isCoarsePointer();
    this.sets = {};
    this.layers = [];
    this.sig = '';
    this.pointer = null; // { x, y, t, touch }
    this.inView = true;
    this.ready = false;
    this.disposed = false;
    this.live = null; // the live face, once loaded and trialled
    this.facing = false; // keep to the frame's pose (hero-seen.js)
    this.held = false; // the hello can wait (hero-seen.js)
    // What each pose offers the behaviour layer: things worth an idle
    // glance (the copy beside his face), and the acts it has crops for.
    this.slots = {
      top: { id: 'hero-top', acts: [], interests: () => [section.querySelector('.hero-title'), section.querySelector('.hero-ctas .btn-primary')] },
      end: { id: 'hero-end', acts: ['wave', 'startle'] },
    };
    this.top = { cell: null, lastJump: 0, blink: null, nextBlink: 0, glance: null, nextGlance: 0, dart: null, nextDart: 0 };
    this.end = { cell: null, from: null, stepAt: 0, blink: null, nextBlink: 0, glance: null, nextGlance: 0,
                 dart: null, nextDart: 0, clip: null, queued: null, arrived: 0 };
    this._objPos = [0.5, 0.5];
    this._tick = this._tick.bind(this);
    this._onMove = this._onMove.bind(this);
    this._onOut = this._onOut.bind(this);
    this._onClick = this._onClick.bind(this);
    this._onResize = this._onResize.bind(this);
    this._toFrame = this._toFrame.bind(this);
  }

  async init() {
    const res = await fetch(asset(MANIFEST));
    if (!res.ok) throw new Error(`no ${MANIFEST} (${res.status})`);
    const m = await res.json();
    if (this.disposed) return;
    const tierName = frameSetFor(this.tier);
    const tier = m.tiers[tierName];
    const spec = this.seq.spec;
    if (!tier || !spec) throw new Error(`no overlays for the ${tierName} frames`);
    this.dir = tier.dir;
    for (const [name, s] of Object.entries(m.sets)) {
      // Which encoded frame the set sits on: by its source frame when the
      // hero manifest lists them, else by which end of the sequence it is.
      const index = spec.frames ? spec.frames.indexOf(s.frame) : s.at === 'first' ? 0 : spec.count - 1;
      if (index < 0) continue;
      this.sets[name] = { name, ...s, rect: s.rect[tierName], index, ready: false, ...indexCells(s.cells) };
    }
    if (!this.sets.top_gaze && !this.sets.end_head) throw new Error('manifest has no gaze or head sets');

    window.addEventListener('pointermove', this._onMove, { passive: true });
    window.addEventListener('pointerdown', this._onMove, { passive: true });
    document.addEventListener('pointerout', this._onOut);
    this.section.addEventListener('click', this._onClick);
    window.addEventListener('resize', this._onResize);
    this._io = new IntersectionObserver(([e]) => (this.inView = e.isIntersecting));
    this._io.observe(this.section);
    this._onResize();
    this.seq.overlay = this;
    this.ready = true;
    // (a frame of the wave took 62 s)
    this._offSpot = addSpot('hero', { frame: 'a minute', spot: () => this._spot(), hit: (x, y) => this._hit(x, y) });
    gsap.ticker.add(this._tick);

    // The face is on screen at load, so its eyes come first, once the hero's
    // own first frames have had the network to themselves. The figure's sets
    // follow when the visitor heads that way, or after a while anyway.
    const idle = window.requestIdleCallback || ((fn) => setTimeout(fn, 1200));
    // The live face after them: it's large, and the crops cover until it's in.
    idle(() => this._load('top_gaze').then(() => this._load('top_blink')).then(() => this._loadLive()), { timeout: 2500 });
    this._endLoad = () => ['end_head', 'end_blink', 'end_wave', 'end_surprise'].reduce((p, n) => p.then(() => this._load(n)), Promise.resolve());
    this._endTimer = setTimeout(() => this._loadEnd(), 10000);
  }

  async _loadLive() {
    const ok = await canRunLive({ tier: this.tier, coarse: this.coarse, motion: motionLevel(), wide: innerWidth >= 900 });
    if (!ok || this.disposed) return;
    try {
      const { LiveFace } = await import('../hero-live/face.js');
      if (this.disposed) return;
      const live = await LiveFace.create({ heroCanvas: this.canvas });
      if (!live) return; // too slow here: the crops stay
      if (this.disposed) return live.dispose();
      this.live = live;
      live.onShaken = () => emit('window:shake');
      if (import.meta.env.DEV) console.info('[hero-alive] live face:', live.stats);
    } catch (err) {
      if (import.meta.env.DEV) console.warn('[hero-alive] live face off:', err.message || err);
    }
  }

  _loadEnd() {
    if (this._endLoading || this.disposed) return;
    this._endLoading = true;
    clearTimeout(this._endTimer);
    this._endLoad();
  }

  _load(name) {
    const set = this.sets[name];
    if (!set || set.loading || this.disposed) return set?.loading ?? Promise.resolve();
    const img = (file) => {
      const im = new Image();
      im.decoding = 'async';
      im.fetchPriority = 'low';
      im.src = asset(`${this.dir}/${name}/${file}`);
      return im;
    };
    set.maskImg = set.mask ? img(set.mask) : null;
    set.images = Array.from({ length: set.count }, (_, k) => img(`c_${String(k).padStart(3, '0')}.webp`));
    const all = set.maskImg ? [set.maskImg, ...set.images] : set.images;
    set.loading = Promise.all(all.map((im) => im.decode().catch(() => {}))).then(() => {
      set.ready = !this.disposed;
    });
    return set.loading;
  }

  // ------------------------------------------------------------- drawing
  /** Called by FrameSequence.draw right after it blits frame `index`. */
  paint(ctx, index, s) {
    for (const L of this.layers) {
      const set = this.sets[L.set];
      if (!set || set.index !== index || (L.alpha ?? 1) <= 0.01) continue;
      const img = set.images?.[L.cell];
      if (!img?.complete || !img.naturalWidth) continue;
      const [x, y, w, h] = set.rect;
      const W = Math.round(w * s);
      const H = Math.round(h * s);
      let src = img;
      const mask = set.maskImg;
      if (mask) {
        // The cell is opaque: cut it to the set's mask on a scratch canvas
        // (copy the cell, keep it only where the mask is), then draw that.
        if (!mask.complete || !mask.naturalWidth) continue;
        const sc = (this._scratch ??= document.createElement('canvas'));
        if (sc.width !== W || sc.height !== H) {
          sc.width = W;
          sc.height = H;
        }
        // A CPU canvas, like the hero's (frame-sequence.js). Chrome would
        // accelerate one this size, and one draw from an accelerated canvas
        // sends every later frame on the hero canvas through the GPU image
        // cache, which keeps them all: +475 MB per 60 frames, measured.
        const sx = (this._scratchCtx ??= sc.getContext('2d', { willReadFrequently: true }));
        sx.globalCompositeOperation = 'copy';
        sx.drawImage(img, 0, 0, W, H);
        sx.globalCompositeOperation = 'destination-in';
        sx.drawImage(mask, 0, 0, W, H);
        src = sc;
      }
      ctx.globalAlpha = L.alpha ?? 1;
      ctx.drawImage(src, x * s, y * s, W, H);
    }
    ctx.globalAlpha = 1;
  }

  _tick() {
    if (this.disposed || !this.ready) return;
    if (document.hidden || !this.inView) {
      this.live?.want(null);
      return;
    }
    const now = performance.now();
    const idx = this.seq.index;
    if (!this._endLoading && this.seq.progress > 0.35) this._loadEnd();
    const live = this.live?.ready ? this.live : null;
    const atTop = !!this.sets.top_gaze && idx === this.sets.top_gaze.index;
    const atEnd = !!this.sets.end_head && idx === this.sets.end_head.index;
    let layers = [];
    if (atTop) layers = live ? this._liveTop(now) : this._top(now);
    else if (atEnd) layers = live ? this._liveEnd(now) : this._end(now);
    else this._leave();
    if (live) {
      const E = this.end;
      // On the end frame: after a moment (a hello may play first), and kept
      // through a queued clip while he turns to you; hidden over the clip.
      live.want(atTop ? 'top' : atEnd && !E.clip && (live.showing || now - E.arrived > LIVE_SETTLE) ? 'end' : null, {
        cut: !atTop && !atEnd,
      });
    }
    this.layers = layers;
    const sig = layers.map((l) => `${l.set}:${l.cell}:${(l.alpha ?? 1).toFixed(2)}`).join('|');
    if (sig !== this.sig) {
      this.sig = sig;
      this.seq.draw(true);
    }
  }

  // -------------------------------------------------------- the face (top)
  _top(now) {
    const T = this.top;
    const G = this.sets.top_gaze;
    if (!G.ready) return [];
    const B = brain.frame(now, this.slots.top);
    T.cell ??= G.centre;
    const want = this._look(B, T, G, now);
    const cell = nearest(G, want.x, want.y, T.cell);
    if (cell !== T.cell && now - T.lastJump > MIN_FIXATION) {
      const [c0] = G.pos[T.cell];
      const [c1] = G.pos[cell];
      if (Math.abs(c1 - c0) >= 3 && !T.blink && Math.random() < 0.3) T.blink = { start: now };
      T.cell = cell;
      T.lastJump = now;
    }
    const L = this.sets.top_blink;
    const lid = this._lids(T, BLINK_TOP, now, B, L);
    if (lid != null && L?.ready) {
      const [gx, gy] = G.val[T.cell];
      return [{ set: 'top_blink', cell: L.find(gx, gy, lid) }];
    }
    return T.cell === G.centre ? [] : [{ set: 'top_gaze', cell: T.cell }];
  }

  // ---------------------------------------------- the full figure (end)
  _end(now) {
    const E = this.end;
    const H = this.sets.end_head;
    if (!H.ready) return [];
    const B = brain.frame(now, this.slots.end);
    E.cell ??= H.centre;
    E.arrived ||= now;

    if (E.clip) {
      const C = this.sets[E.clip];
      const k = Math.floor(((now - E.clipStart) * C.fps * (E.rate ?? 1)) / 1000);
      if (k < C.count) return [{ set: E.clip, cell: k }];
      E.clip = null;
    }
    // Woken from a nap with the figure on screen: the startle is the
    // "caught napping" beat.
    if (B.cue === 'wake' && !E.queued && this.sets.end_surprise?.ready) [E.queued, E.rate] = ['end_surprise', 1];
    // The hello: once a session, after a beat on the frame, if he's awake
    // and has it in his budget.
    if (!E.queued && !this.held && now - E.arrived > 450 && this.sets.end_wave?.ready && brain.request('wave', now)) {
      [E.queued, E.rate] = ['end_wave', 1];
    }
    // A clip starts from the frame's own pose, so the head comes round to
    // the front first (a turn to you, then the wave or the startle).
    const want = E.queued || this.facing ? { x: 0, y: 0 } : this._look(B, E, H, now);
    const goal = nearest(H, want.x, want.y, E.cell);
    if (E.queued && E.cell === H.centre && E.from == null) {
      E.clip = E.queued;
      E.clipStart = now;
      E.queued = null;
      E.blink = null;
      const C = this.sets[E.clip];
      brain.acting(E.clip === 'end_wave' ? 'wave' : 'startle', C.count / (C.fps * (E.rate ?? 1)), now);
      return [{ set: E.clip, cell: 0 }];
    }
    if (goal !== E.cell && now - E.stepAt > HEAD_STEP) {
      E.from = E.cell;
      E.cell = stepToward(H, E.cell, goal);
      E.stepAt = now;
    }
    // The head crossfades into each new cell. The centre cell is the frame
    // itself, so it has no crop: fading to it is fading the old one out.
    const t = E.from != null ? Math.min(1, (now - E.stepAt) / HEAD_FADE) : 1;
    if (t >= 1) E.from = null;
    const head = (cell, alpha) => ({ set: 'end_head', cell, alpha });
    const layers =
      E.from == null ? (E.cell === H.centre ? [] : [head(E.cell, 1)])
      : E.from === H.centre ? [head(E.cell, t)]
      : E.cell === H.centre ? [head(E.from, 1 - t)]
      : [head(E.from, 1), head(E.cell, t)];
    const L = this.sets.end_blink;
    const lid = E.queued ? null : this._lids(E, BLINK_END, now, B, L);
    if (lid != null && L?.ready) {
      const [hx, hy] = H.val[E.cell];
      layers.push({ set: 'end_blink', cell: L.find(hx, hy, lid) });
    }
    return layers;
  }

  // ------------------------------------------- the live face (both frames)
  _liveTop(now) {
    this.top.cell = null; // no crop on the frame under him
    this.top.blink = null;
    const B = brain.frame(now, this.slots.top);
    this.live.drive(B, now, this._toFrame, page.pointer.at);
    return [];
  }

  _liveEnd(now) {
    const E = this.end;
    const B = brain.frame(now, this.slots.end);
    E.arrived ||= now;
    E.cell = null;
    E.from = null;
    E.blink = null;
    if (E.clip) {
      const C = this.sets[E.clip];
      const k = Math.floor(((now - E.clipStart) * C.fps * (E.rate ?? 1)) / 1000);
      if (k < C.count) return [{ set: E.clip, cell: k }];
      E.clip = null; // the live face comes back over the frame's pose
    }
    if (B.cue === 'wake' && !E.queued && this.sets.end_surprise?.ready) [E.queued, E.rate] = ['end_surprise', 1];
    if (!E.queued && !this.held && now - E.arrived > 450 && this.sets.end_wave?.ready && brain.request('wave', now)) {
      [E.queued, E.rate] = ['end_wave', 1];
    }
    if (E.queued) {
      // A clip starts from the frame's pose: he turns to you first.
      if (this.live.showing && !this.live.front()) return [];
      E.clip = E.queued;
      E.clipStart = now;
      E.queued = null;
      const C = this.sets[E.clip];
      brain.acting(E.clip === 'end_wave' ? 'wave' : 'startle', C.count / (C.fps * (E.rate ?? 1)), now);
      return [{ set: E.clip, cell: 0 }];
    }
    this.live.drive(B, now, this._toFrame, page.pointer.at);
    return [];
  }

  _leave() {
    this.top.blink = null;
    this.top.cell = null;
    const E = this.end;
    E.blink = E.clip = E.queued = E.from = null;
    E.cell = null;
    E.arrived = 0;
    if (this._hand) {
      this.section.style.cursor = '';
      this._hand = false;
    }
  }

  // ------------------------------------------------------------ behaviour
  /** Where the brain wants him to look, in the set's degrees (right, up). */
  _look(B, S, G, now) {
    const anchor = G.anchors?.eyes ?? [0.5, 0.45];
    const L = B.look;
    const a = !L ? { x: 0, y: 0 } : 'x' in L ? this._angles(anchor, L.x, L.y) : { x: L.yaw, y: L.pitch };
    // A still cursor: small darts of his own around it, then back.
    if (B.kind === 'pointer' && now - page.pointer.at > STILL) {
      if (!S.dart && now > S.nextDart) S.dart = { dx: rand(-1, 1) * G.dx, dy: rand(-0.6, 0.6) * G.dy, until: now + rand(250, 700) };
      if (S.dart && now > S.dart.until) {
        S.dart = null;
        S.nextDart = now + rand(1200, 3200);
      }
      if (S.dart) return { x: a.x + S.dart.dx, y: a.y + S.dart.dy };
    } else {
      S.dart = null;
    }
    return a;
  }

  /** The lid to draw (a phase of the blink set), or null for open: his own
   * blinks, the brain's (a double on waking), and the drowsy floor. */
  _lids(S, track, now, B, set) {
    if (B.blink && !S.blink) {
      S.blink = { start: now };
      S.double = B.blink === 2;
    }
    const lid = B.lid >= 0.95 ? null : this._blink(S, track, now, B.blinkEvery);
    const v = Math.max(lid ?? 0, B.lid);
    // Below the set's first drawn phase the open frame is nearer.
    return v >= 0.6 * (set?.phases?.[0] ?? 0.3) ? v : null;
  }

  _blink(S, track, now, every = 1) {
    if (!S.blink && now >= S.nextBlink && Number.isFinite(every)) {
      if (S.nextBlink) S.blink = { start: now };
      else S.nextBlink = now + rand(1200, 3000); // the first one comes soon
    }
    if (!S.blink) return null;
    const t = now - S.blink.start;
    let lid = null;
    for (const [ms, ph] of track) if (t >= ms) lid = ph;
    if (lid == null) {
      S.blink = null;
      const double = S.double || Math.random() < 0.12;
      S.double = false;
      S.nextBlink = now + (double ? rand(180, 320) : rand(2600, 6200) * every);
    }
    return lid;
  }

  // ------------------------------------------------------------- geometry
  /** A point of the frame (fractions, top-left) in viewport pixels, through
   * the canvas's object-fit: cover and object-position (which differ per
   * breakpoint) and any transform on it (the end's push-in). */
  _screen([u, v]) {
    const r = this.canvas.getBoundingClientRect();
    const k = Math.max(r.width / this.canvas.width, r.height / this.canvas.height);
    const dw = this.canvas.width * k;
    const dh = this.canvas.height * k;
    return { x: r.left + (r.width - dw) * this._objPos[0] + u * dw, y: r.top + (r.height - dh) * this._objPos[1] + v * dh };
  }

  /** A viewport point in the live face's frame pixels (the inverse of
   * _screen, at the live render's size). */
  _toFrame(x, y) {
    const r = this.canvas.getBoundingClientRect();
    const k = Math.max(r.width / this.canvas.width, r.height / this.canvas.height);
    const dw = this.canvas.width * k;
    const dh = this.canvas.height * k;
    const [w, h] = this.live?.stats.size ?? [this.canvas.width, this.canvas.height];
    const u = (x - r.left - (r.width - dw) * this._objPos[0]) / dw;
    const v = (y - r.top - (r.height - dh) * this._objPos[1]) / dh;
    return { x: u * w, y: v * h, w, h };
  }

  /** Degrees (right, up) from the frame point `anchor` to a viewport point,
   * as if his eyes sat a little behind the glass. */
  _angles(anchor, x, y) {
    const e = this._screen(anchor);
    const D = 0.8 * Math.max(window.innerWidth, window.innerHeight);
    return { x: deg(Math.atan2(x - e.x, D)), y: -deg(Math.atan2(y - e.y, D)) };
  }

  _inFigure(x, y, set = this.sets.end_surprise) {
    const f = set?.anchors?.figure;
    if (!f) return false;
    const a = this._screen([f[0], f[1]]);
    const b = this._screen([f[2], f[3]]);
    const pad = 0.04 * (b.x - a.x);
    return x > a.x - pad && x < b.x + pad && y > a.y - pad && y < b.y + pad;
  }

  /** Which of his two frames is on screen, if either. */
  _at() {
    if (this.disposed || !this.ready || !this.inView || document.hidden) return null;
    if (this.seq.index === this.sets.top_gaze?.index) return 'top';
    return this.seq.index === this.sets.end_head?.index ? 'end' : null;
  }

  _spot() {
    const at = this._at();
    const wide = innerWidth >= 900;
    if (!at || this.end.clip || (!wide && at === 'top')) return null;
    const host = this.canvas.parentElement;
    const h = host.getBoundingClientRect();
    const p = this._screen(wide ? BESIDE[at] : ABOVE);
    return { host, x: p.x - h.left, y: p.y - h.top, side: wide ? 'right' : 'above' };
  }

  _hit(x, y) {
    const at = this._at();
    return !!at && this._inFigure(x, y, at === 'top' ? this.sets.top_gaze : this.sets.end_surprise);
  }

  // --------------------------------------------------------------- events
  _onMove(e) {
    this.pointer = { x: e.clientX, y: e.clientY, t: performance.now(), touch: e.pointerType !== 'mouse' && e.pointerType !== 'pen' };
    if (e.type === 'pointerdown' && !this.pointer.touch) return;
    // The pointer over him is him being noticed back (the brain's budget
    // grows when he isn't ignored).
    const top = this.sets.top_gaze;
    if (top && this.seq.index === top.index && this._inFigure(e.clientX, e.clientY, top)) brain.engage();
    // A hand over him at the end, where a click startles him.
    const atEnd = this.sets.end_surprise?.ready && this.seq.index === this.sets.end_surprise.index;
    const over = atEnd && !this.pointer.touch && this._inFigure(e.clientX, e.clientY);
    if (over) brain.engage();
    if (over !== !!this._hand) {
      this._hand = over;
      this.section.style.cursor = over ? 'pointer' : '';
    }
  }

  _onOut(e) {
    if (!e.relatedTarget) this.pointer = null;
  }

  _onClick(e) {
    const S = this.sets.end_surprise;
    if (!S?.ready || this.seq.index !== S.index) return;
    if (e.target.closest('a, button, input, textarea, select, label')) return;
    if (!this._inFigure(e.clientX, e.clientY)) return;
    const E = this.end;
    if (E.clip || E.queued) return;
    // Once: a startle. Again soon after: a sharper one (the same drawings,
    // faster). A third time and he has had enough: the brain turns him away
    // (its sulk), with no clip.
    const level = brain.poke();
    if (level === 1 || level === 2) {
      E.queued = 'end_surprise';
      E.rate = level === 2 ? SHARPER : 1;
    }
  }

  _onResize() {
    const pos = getComputedStyle(this.canvas).objectPosition.split(/\s+/);
    const frac = (t) => (t?.endsWith('%') ? parseFloat(t) / 100 : { left: 0, top: 0, right: 1, bottom: 1 }[t] ?? 0.5);
    this._objPos = [frac(pos[0]), frac(pos[1])];
  }

  dispose() {
    this.disposed = true;
    this.live?.dispose();
    this.live = null;
    gsap.ticker.remove(this._tick);
    window.removeEventListener('pointermove', this._onMove);
    window.removeEventListener('pointerdown', this._onMove);
    document.removeEventListener('pointerout', this._onOut);
    this.section.removeEventListener('click', this._onClick);
    window.removeEventListener('resize', this._onResize);
    this._io?.disconnect();
    this._offSpot?.();
    clearTimeout(this._endTimer);
    if (this.seq.overlay === this) this.seq.overlay = null;
    this.section.style.cursor = '';
    for (const s of Object.values(this.sets)) {
      s.images?.forEach((img) => (img.src = ''));
      if (s.maskImg) s.maskImg.src = '';
    }
    this._scratch = this._scratchCtx = null;
  }
}

// ------------------------------------------------------------- cell grids
/** Lookups for a set's cells: a grid (gaze or head turn), or blinks by
 * (x, y, lid phase). Clips need none. */
function indexCells(cells) {
  const c0 = cells[0] ?? {};
  const kx = 'gx' in c0 ? 'gx' : 'hx' in c0 ? 'hx' : null;
  if (!kx) return {};
  const ky = kx === 'gx' ? 'gy' : 'hy';
  const xs = [...new Set(cells.map((c) => c[kx]))].sort((a, b) => a - b);
  const ys = [...new Set(cells.map((c) => c[ky]))].sort((a, b) => b - a);
  const key = new Map(cells.map((c, i) => [`${c[kx]},${c[ky]},${c.phase ?? ''}`, i]));
  const out = {
    xs,
    ys,
    phases: [...new Set(cells.map((c) => c.phase).filter((p) => p != null))].sort((a, b) => a - b),
    dx: xs.length > 1 ? (xs[xs.length - 1] - xs[0]) / (xs.length - 1) : 1,
    dy: ys.length > 1 ? (ys[0] - ys[ys.length - 1]) / (ys.length - 1) : 1,
    val: cells.map((c) => [c[kx], c[ky]]),
    pos: cells.map((c) => [xs.indexOf(c[kx]), ys.indexOf(c[ky])]),
    at: (ci, ri) => key.get(`${xs[ci]},${ys[ri]},`),
    centre: key.get(`0,0,`),
  };
  // Blinks: the drawn phase nearest the wanted lid, at the drawn gaze
  // nearest the eyes' (blinks are drawn on a coarser grid).
  const phases = [...new Set(cells.map((c) => c.phase).filter((p) => p != null))].sort((a, b) => a - b);
  out.find = (x, y, lid) => {
    const bx = closest(xs, x);
    const by = closest(ys, y);
    const ph = closest(phases, lid);
    return key.get(`${bx},${by},${ph}`);
  };
  return out;
}

const closest = (arr, v) => arr.reduce((b, a) => (Math.abs(a - v) < Math.abs(b - v) ? a : b), arr[0]);

/** The grid cell for a target, keeping the current one while the target is
 * within 0.65 of a step of it (so a hovering cursor doesn't make him flick
 * between two cells). */
function nearest(G, x, y, cur) {
  const ci = idxOf(G.xs, x);
  const ri = idxOf(G.ys, y);
  if (cur != null) {
    const [cc, cr] = G.pos[cur];
    const keepC = Math.abs(x - G.xs[cc]) < 0.65 * G.dx;
    const keepR = Math.abs(y - G.ys[cr]) < 0.65 * G.dy;
    return G.at(keepC ? cc : ci, keepR ? cr : ri) ?? cur;
  }
  return G.at(ci, ri);
}

const idxOf = (arr, v) => arr.reduce((b, a, i) => (Math.abs(a - v) < Math.abs(arr[b] - v) ? i : b), 0);

function stepToward(G, from, to) {
  const [c0, r0] = G.pos[from];
  const [c1, r1] = G.pos[to];
  return G.at(c0 + Math.sign(c1 - c0), r0 + Math.sign(r1 - r0)) ?? to;
}
