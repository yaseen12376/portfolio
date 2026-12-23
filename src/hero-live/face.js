/**
 * The live face on the site: the WebGPU figure (render.js, stage.js,
 * live.js) in place of the hero's first or last frame, on machines that
 * hold it. hero-alive.js decides when (which frame is on screen) and what
 * he does (the behaviour layer's answer, passed to drive()); this file owns
 * the canvas, the loop and the handoffs.
 *
 * ── Where ────────────────────────────────────────────────────────────────
 * Its own canvas, laid exactly over the hero canvas: the same box, the
 * same object-fit and object-position (style.css .hero-live), the same
 * transform (the end's push-in, copied each frame). The live render is the
 * whole frame (the figure over the frame's plate, through Blender's view
 * transform), so at rest it is the Cycles frame under it, and showing or
 * hiding it is a short crossfade.
 *
 * ── Who gets it ──────────────────────────────────────────────────────────
 * capable.js canRunLive(): WebGPU on a real adapter, a fine pointer, a wide screen,
 * the high tier, full motion, no Save-Data. Then a trial at the frame's
 * pose before he is ever shown: if a frame takes longer than TRIAL.budget
 * even at the fewest samples, the crops stay. ?live=0 never, ?live=1
 * skips the device checks and the trial (for testing).
 *
 * ── A few samples a frame ────────────────────────────────────────────────
 * A whole 16-sample frame holds the GPU for ~100 ms, and the page waits
 * behind it: everything on it (the smooth scroll, hovers) fell to 10 fps.
 * So each frame draws only TRIAL's `per` samples (~12 ms at 1080p on an
 * RTX 3050 Ti, room left for the page at 60) and shows the mean of the
 * last frames (render.js renderTemporal): still, that is the 16-sample
 * picture exactly; moving, as many recent frames as keep the blur under
 * BLUR_PX, so a saccade or a blink stays crisp. One frame in flight at a
 * time: if the GPU hasn't finished the last, this refresh is skipped.
 *
 * ── When it runs ─────────────────────────────────────────────────────────
 * Only while it is shown or fading: scrolling through the sequence, a
 * hidden tab or the hero off screen costs nothing. A lost GPU device
 * gives the frame back to the crops for good.
 */
import { LinearFilter, NoColorSpace, TextureLoader, Vector3 } from 'three/webgpu';

import { HeroRenderer } from './render.js';
import { Stage } from './stage.js';
import { LiveHero } from './live.js';
import { loadHero } from './character.js';
import { Pacer } from './pacer.js';
import { liveParam } from './capable.js';
import { STRAND } from './strands.js';
import { quietly } from './quiet.js';
import { moving, rest, turn } from '../three/pace.js';

const BASE = '/hero/live/';
// The trial: a few frames of each way in turn, keeping the first whose
// frame stays under budget (ms on the GPU; the page needs the rest of each
// 16.7 ms refresh). per: samples a frame; samples: the pattern (still, the
// picture has them all).
// 1/16 keeps 16 frames (~265 MB of video memory at 1080p) for the same
// still picture as 2/16 at half the GPU time a frame; only motion is
// grainier (fewer samples in a short window).
const TRIAL = { frames: 8, budget: 11, ways: [{ per: 2, samples: 16 }, { per: 1, samples: 16 }, { per: 1, samples: 8 }] };
// Motion blur allowed (px of the figure's movement over the frames shown).
const BLUR_PX = 2.5;
const EYE_R = 0.012; // eyeball radius (m), for how far the iris moves
const HEAD_R = 12; // a head's radius in eyeball radii, roughly: how far swinging hair moves
const MAX_H = 1080; // render height cap (px): the Cycles frames' own
const FADE_IN = 0.45; // s
const FADE_OUT = 0.14; // s: leaving is quick (a scroll, a clip taking over)
// Small darts of his own around a cursor that has stopped (degrees, ms).
const DART = { still: 3000, yaw: 2.2, pitch: 1.3, hold: [250, 700], gap: [1200, 3200] };
const rand = (a, b) => a + Math.random() * (b - a);

function plateTexture(url) {
  return quietly(new TextureLoader(), url).then((t) => {
    t.colorSpace = NoColorSpace; // display values, composited as they are (render.js)
    t.flipY = false;
    t.minFilter = t.magFilter = LinearFilter;
    t.generateMipmaps = false;
    return t;
  });
}

export class LiveFace {
  /** Load everything and run the trial. Resolves to a LiveFace, or null. */
  static async create({ heroCanvas }) {
    const face = new LiveFace(heroCanvas);
    try {
      await face._load();
      if (face.disposed) return null;
      const ok = await face._trial();
      if (!ok || face.disposed) {
        face.dispose();
        return null;
      }
      await face._second();
      return face.disposed ? null : face;
    } catch (err) {
      face.dispose();
      throw err;
    }
  }

  constructor(heroCanvas) {
    this.heroCanvas = heroCanvas;
    this.canvas = document.createElement('canvas');
    this.canvas.className = 'hero-live';
    this.canvas.setAttribute('aria-hidden', 'true');
    this.canvas.style.opacity = '0';
    heroCanvas.after(this.canvas);
    this.which = null; // the stop he's set up for
    this.wanted = null; // the stop to show, or null
    this.alpha = 0;
    this.shownAt = 0;
    this.rendered = false; // a frame of the wanted stop is in the canvas
    this.failed = false;
    this.disposed = false;
    this.plates = {};
    this.dart = null;
    this.nextDart = 0;
    this.pacer = new Pacer();
    this._loop = this._loop.bind(this);
    this.raf = 0;
    this.stats = { samples: 0, per: 0, trialMs: [], size: [0, 0] };
    this.busy = false; // the GPU still has our last frame
    this.since = 0; // frames drawn since he was set up for this stop
    this.window = Infinity;
    this._mid = new Vector3();
    this._p = new Vector3();
    this._prev = null;
  }

  get ready() {
    return !this.failed && !this.disposed && !!this.hero;
  }

  /** Is he on screen in place of the frame (fully, or fading in)? */
  get showing() {
    return this.alpha > 0.01;
  }

  /** Where his eyes are now, in fractions of the frame from its top-left
   * (the render is the whole frame), while he is shown; else null. The
   * detection box (hero-track.js) follows the head by them. */
  eyes() {
    if (!this.ready || !this.showing || !this.hero.stop) return null;
    this.ch.eyeMid(this._eyesW ??= new Vector3());
    const v = (this._eyesP ??= new Vector3()).copy(this._eyesW).project(this.stage.camera);
    return [(v.x + 1) / 2, (1 - v.y) / 2];
  }

  async _load() {
    const [ch, hr] = await Promise.all([loadHero(BASE), new HeroRenderer(this.canvas).init()]);
    this.hr = hr;
    if (hr.backend !== 'webgpu') throw new Error('no WebGPU backend');
    hr.renderer.onDeviceLost = () => this.fail('GPU device lost');
    const [top, end] = await Promise.all([plateTexture(`${BASE}plate_top.png`), plateTexture(`${BASE}plate_end.png`)]);
    this.plates = { top, end };
    this.ch = ch;
    this.stage = new Stage(ch.meta, ch, { keep: true });
    this.hero = new LiveHero(ch, this.stage);
    this._size();
    this._onResize = () => this._size();
    window.addEventListener('resize', this._onResize);
  }

  /** Render at the size the frame is shown (object-fit: cover), capped. */
  _size() {
    if (!this.hr) return;
    const box = this.heroCanvas;
    const W = box.clientWidth || innerWidth;
    const H = box.clientHeight || innerHeight;
    const aspect = this.ch.meta.frames.top.camera.aspect || 16 / 9;
    const shownH = Math.max(H, W / aspect) * Math.min(devicePixelRatio || 1, 2);
    const h = Math.round(Math.min(MAX_H, shownH) / 2) * 2;
    const w = Math.round((h * aspect) / 2) * 2;
    if (this.stats.size[0] === w && this.stats.size[1] === h) return;
    this.stats.size = [w, h];
    this.hr.setSize(w, h);
  }

  _setStop(which) {
    if (this.which === which) return;
    this.which = which;
    this.hero.set(which);
    this.hr.plate.value = this.plates[which];
    this.rendered = false;
  }

  /** Back to the frame's pose with no history: a fresh start for a fade-in. */
  _fresh() {
    this.hero.resetMotion();
    this.hr.resetHistory();
    this.since = 0;
    this._prev = null;
    this.rendered = false;
  }

  /** How far (px of the render) the figure moved since the last frame:
   * the eyes' midpoint (the head), the irises, the lids, the brows, the hair. */
  _motion() {
    const { ch, hero, hr } = this;
    const cam = this.stage.camera;
    const W = hr.width;
    const H = hr.height;
    const px = (v) => [((v.x + 1) / 2) * W, ((1 - v.y) / 2) * H];
    ch.eyeMid(this._mid);
    const mid = px(this._p.copy(this._mid).project(cam));
    const edge = px(this._p.copy(this._mid).addScaledVector(hero.camRight, EYE_R).project(cam));
    const r = Math.hypot(edge[0] - mid[0], edge[1] - mid[1]);
    const now = { mid, eyes: [hero.eyes[0], hero.eyes[1]], lid: hero.lid ?? 0, brow: hero.brow ?? 0, swing: [hero.swing?.[0] ?? 0, hero.swing?.[1] ?? 0] };
    const prev = this._prev;
    this._prev = now;
    if (!prev) return 0;
    const head = Math.hypot(mid[0] - prev.mid[0], mid[1] - prev.mid[1]);
    const iris = Math.hypot(now.eyes[0] - prev.eyes[0], now.eyes[1] - prev.eyes[1]) * (Math.PI / 180) * r;
    const lid = Math.abs(now.lid - prev.lid) * 2 * r;
    const brow = Math.abs(now.brow - prev.brow) * 1.5 * r;
    const hair = Math.hypot(now.swing[0] - prev.swing[0], now.swing[1] - prev.swing[1]) * HEAD_R * r;
    return Math.max(head, iris, lid, brow, hair);
  }

  /** Draw a frame (a few samples over the last frames); one in flight at a time. */
  _frame() {
    const m = this._motion();
    this.window = m > 1e-3 ? Math.max(1, Math.floor(BLUR_PX / m)) : Infinity;
    this.stage.renderTemporal(this.hr, { per: this.stats.per, window: this.window });
    this.since++;
    this.busy = true;
    const dev = this.hr.renderer.backend.device;
    if (!dev) return void (this.busy = false);
    dev.queue.onSubmittedWorkDone().then(
      () => (this.busy = false),
      () => (this.busy = false)
    );
  }

  async _trial() {
    this._setStop('top');
    this.hero.frozen = true;
    this.hero.update(0);
    // (Whoever is scrolling has the graphics card to themselves until they
    // stop: turn, rest. A frame timed beside a scroll would count both.)
    await this.stage.prepare(this.hr, { per: TRIAL.ways[0].per, turn });
    const pick = (w) => {
      this.hr.samples = this.stats.samples = w.samples;
      this.stats.per = w.per;
      this.hero.frozen = false;
      return true;
    };
    if (liveParam() === '1') return pick(TRIAL.ways[0]);
    // Not counted: the frames that light the hair, a share each; then the
    // first of each way, and the first two after a scroll.
    let warm = STRAND.shares;
    for (const w of TRIAL.ways) {
      this.hr.samples = w.samples;
      const run = () => this.stage.renderTemporal(this.hr, { per: w.per });
      let times = [];
      while (times.length < TRIAL.frames) {
        if (this.disposed) return false;
        if (moving()) {
          await rest();
          times = [];
          warm = Math.max(warm, 2);
        }
        const ms = await this.hr.gpuTime(run);
        if (warm > 0) warm--;
        else if (!moving()) times.push(ms);
      }
      times.sort((a, b) => a - b);
      const median = times[Math.floor(times.length / 2)];
      this.stats.trialMs.push([`${w.per}/${w.samples}`, +median.toFixed(1)]);
      if (median <= TRIAL.budget) return pick(w);
      warm = 1;
    }
    return false;
  }

  /** His other stop made ready as well: else that is done when the scroll arrives there. */
  async _second() {
    this._setStop('end');
    this.hero.frozen = true;
    this.hero.update(0);
    await this.stage.prepare(this.hr, { per: this.stats.per, turn });
    this.hero.frozen = false;
    this._setStop('top');
  }

  /** Show him for this stop ('top' | 'end'), or null to give the frame back:
   * a quick fade when the frame under him is his own (a clip takes over),
   * a cut when it is already moving away (cut: the scroll left the stop),
   * or a faint frozen face would hang over the moving sequence. */
  want(which, { cut = false } = {}) {
    if (!this.ready) return;
    if (!which && cut && this.alpha > 0) {
      this.alpha = 0;
      this.canvas.style.opacity = '0';
    }
    if (which !== this.wanted) {
      this.wanted = which;
      if (which) {
        // Coming in: from the frame's own pose, nothing in motion, so the
        // crossfade is between two pictures of the same moment. A jump
        // straight to the other stop (one tick from top to end) cuts.
        if (which !== this.which && this.alpha > 0) {
          this.alpha = 0;
          this.canvas.style.opacity = '0';
        }
        if (this.alpha <= 0.01) {
          this._setStop(which);
          this._fresh();
        }
        this.shownAt = performance.now();
      }
    }
    if ((which || this.alpha > 0) && !this.raf) {
      this.pacer = new Pacer();
      this.raf = requestAnimationFrame(this._loop);
    }
  }

  /**
   * Apply the behaviour layer's answer (brain.frame()) for this frame.
   * `toFrame(x, y)` maps a viewport point to frame px ({x, y, w, h}).
   */
  drive(B, now, toFrame, pointerAt) {
    if (!this.ready || !this.hero.stop) return;
    let target = null;
    const L = B.look;
    if (L && 'x' in L) {
      const p = toFrame(L.x, L.y);
      if (p) target = this.hero.angleAt(p.x, p.y, p.w, p.h);
    } else if (L) {
      target = [L.yaw, L.pitch];
    }
    // A cursor that has stopped: small darts of his own around it, then back.
    if (target && B.kind === 'pointer' && now - pointerAt > DART.still) {
      if (!this.dart && now > this.nextDart) {
        this.dart = { dy: rand(-1, 1) * DART.yaw, dp: rand(-1, 1) * DART.pitch, until: now + rand(...DART.hold) };
      }
      if (this.dart && now > this.dart.until) {
        this.dart = null;
        this.nextDart = now + rand(...DART.gap);
      }
      if (this.dart) target = [target[0] + this.dart.dy, target[1] + this.dart.dp];
    } else {
      this.dart = null;
    }
    this.hero.drive({ target, head: B.head, lid: B.lid, every: B.blinkEvery, blink: B.blink });
  }

  /** Turn to the viewer and hold still; true once the head has come round
   * (a Cycles clip can then take over from the frame's pose). */
  front() {
    if (!this.ready) return true;
    this.hero.drive({ target: [0, 0], head: 1 });
    return this.hero.headOff < 0.6;
  }

  _loop(now) {
    this.raf = 0;
    if (this.disposed || this.failed) return;
    // The GPU still busy with our last frame: let this refresh go (the
    // page's own frame comes first), and judge the pace by it.
    const dt = this.busy ? 0 : this.pacer.tick(now);
    if (dt && !document.hidden) {
      // Fade toward the wanted state; in only once his picture has
      // settled (the ring of frames full, the hair's light redone).
      const goal = this.wanted && this.rendered ? 1 : 0;
      const rate = goal > this.alpha ? dt / FADE_IN : dt / FADE_OUT;
      this.alpha = goal > this.alpha ? Math.min(goal, this.alpha + rate) : Math.max(goal, this.alpha - rate);
      if (this.wanted) {
        this.hero.window = [window.screenX, window.screenY];
        this.hero.update(dt);
        if (this.hero.shaken) this.onShaken?.();
        this._frame();
        if (this.since >= Math.max(Math.ceil(this.stats.samples / this.stats.per), STRAND.shares)) this.rendered = true;
      }
      const t = this.heroCanvas.style.transform;
      if (this.canvas.style.transform !== t) this.canvas.style.transform = t;
      this.canvas.style.opacity = String(this.alpha);
    }
    if (this.wanted || this.alpha > 0) this.raf = requestAnimationFrame(this._loop);
  }

  fail(why) {
    if (this.failed) return;
    this.failed = true;
    if (import.meta.env.DEV) console.warn('[live-face] off:', why);
    this.canvas.style.opacity = '0';
    this.alpha = 0;
  }

  dispose() {
    this.disposed = true;
    cancelAnimationFrame(this.raf);
    window.removeEventListener('resize', this._onResize);
    for (const t of Object.values(this.plates)) t.dispose();
    this.hr?.renderer.dispose();
    this.canvas.remove();
  }
}
