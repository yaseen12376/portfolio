/**
 * The hero's detection box. He is detected and tracked, the way the
 * projects' cameras track people (the dioramas' boxes, detect2d.js), but in
 * the hero's quieter dress: viewfinder corners and a small frosted tag,
 * `face 0.99 · ID 01` on the close-up and `person 0.97 · ID 01` once the
 * camera has pulled back far enough to see all of him. In between, while he
 * has his back to a close camera, there is no face to see and too little of
 * him for a person: the track is `lost` but keeps its ID and holds his
 * head, as a tracker's lost tracks do, and the same ID 01 is picked up
 * again when he turns round.
 *
 * ── Where ────────────────────────────────────────────────────────────────
 * /hero/track.json comes from the Blender scene the frames were rendered
 * from (build_hero.py --trackpts, then scripts/blender/hero/track_boxes.py):
 * for each source frame, his face's box, his whole figure's box, how
 * frontal the face is, and which box a detector would report ('f' face,
 * 'l' lost, 'p' person). This file
 * maps a box onto the frame as shown (the canvas's object-fit: cover and
 * object-position, and the push-in scale on its transform), then eases
 * toward it, so the box trails a little as a tracker does rather than
 * sticking to him like a sprite. While the live face is on screen the face
 * box follows his projected eyes as the head turns; while a clip plays at
 * the end (the wave, a startle), the box is the one measured on the drawing
 * on screen, so it opens out for the raised hand and jumps with him.
 *
 * ── When ─────────────────────────────────────────────────────────────────
 * It locks on once the intro has played: the corners close in from wide
 * and the tag scrambles to its reading like a model's output. It scrambles
 * again when the class changes (face to person), then rests dim. It
 * brightens while the pointer is over him. It never draws over the hero's
 * copy: where the two would overlap (narrower windows), it waits for the
 * copy to scroll away.
 *
 * ── Cost ─────────────────────────────────────────────────────────────────
 * Five small elements moved with transforms (no layout), written only when
 * they move, and nothing at all while the hero is off screen.
 * Reduced motion and the low tier never get here: they keep the poster.
 */
import { asset } from '../core/asset.js';
import { gsap } from '../core/motion.js';
// (gsap.getProperty reads the transforms GSAP itself wrote: the canvas's
// push-in and the copy's drift, without asking the browser for layout.)
import { state as page } from '../core/signals.js';
import { brain } from '../character/brain.js';

const TRAIL = 0.07; // s: how far behind the frame the box runs
const RETAG = { trail: 0.2, for: 600 }; // a change of class: the box travels (s), for ms
const LOCK = { from: 1.35, dur: 900, delay: 450 }; // the first lock-on: from 135% of the box, ms
const SCRAMBLE = { dur: 560, step: 34, glyphs: '0123456789abcdef#%<>/' };
const FADE = 0.16; // s: showing and hiding
const REACQUIRE = 700; // ms: the corners flash as the box takes a new reading
const LOST_DIM = 0.55; // a lost track's box, against a held one
const LOOK = { rest: { box: 0.62, tag: 0.82, sub: 0.34 }, over: { box: 1, tag: 1, sub: 0.62 }, tau: 0.12 };
const CLEAR = 14; // px kept clear around the hero's copy
const CONF = { every: [1400, 2800] }; // ms between confidence readings
const UNDER_WORDS = 0.35; // the box's strength while a scroll statement is up

const expoOut = (t) => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t));
const rnd = (a, b) => a + Math.random() * (b - a);

export class HeroTrack {
  constructor({ section, canvas, sequence, getAlive }) {
    this.section = section;
    this.stage = section.querySelector('.hero-stage');
    this.canvas = canvas;
    this.seq = sequence;
    this.getAlive = getAlive;
    this.copy = section.querySelector('.hero-copy');
    // Words the scroll puts over him (the statements, the outro title).
    this.statements = [...section.querySelectorAll('.hero-statement, .hero-outro')];
    this.nav = document.getElementById('navbar');
    this.T = null;
    this.disposed = false;

    const root = document.createElement('div');
    root.className = 'hero-track';
    root.setAttribute('aria-hidden', 'true');
    const corners = (parent) => ['tl', 'tr', 'bl', 'br'].map((c) => {
      const el = document.createElement('i');
      el.className = 'trk-c';
      el.dataset.c = c;
      parent.append(el);
      return el;
    });
    const box = document.createElement('div');
    box.className = 'trk-box';
    const sub = document.createElement('div');
    sub.className = 'trk-sub';
    const tag = document.createElement('span');
    tag.className = 'trk-tag';
    tag.innerHTML = '<b></b><span></span>';
    box.append(tag);
    root.append(sub, box);
    this.el = { root, box, sub, tag, text: tag.lastChild, c: corners(box), s: corners(sub) };
    (section.querySelector('.hero-vignette') ?? this.canvas).after(root);

    this.cur = null; // the box as drawn, px of the stage {x0, y0, x1, y1}
    this.subCur = null;
    this.mode = null; // 'f' or 'p'
    this.retagAt = -1e9;
    this.lockAt = null; // when the lock-on started (ms), null before it
    this.alpha = 0; // shown, 0..1
    this.look = { ...LOOK.rest };
    this.over = false;
    this.pointerAt = 0;
    this.lastIndex = -1;
    this.scramble = null;
    this.conf = { f: 0.98, p: 0.97, next: 0 };
    this.written = new Map();
    this.L = 0;
    this.onScreen = true;

    this._tick = this._tick.bind(this);
    this._onResize = this._onResize.bind(this);
    window.addEventListener('resize', this._onResize);
    this._io = new IntersectionObserver(([e]) => (this.onScreen = e.isIntersecting));
    this._io.observe(section);
    this._onResize();

    fetch(asset('/hero/track.json'))
      .then((r) => (r.ok ? r.json() : null))
      .then((T) => {
        if (this.disposed || !T?.face?.length) return;
        this.T = T;
        gsap.ticker.add(this._tick);
      })
      .catch(() => {});
  }

  _onResize() {
    const cs = getComputedStyle(this.canvas);
    const pos = cs.objectPosition.split(/\s+/);
    const frac = (t) => (t?.endsWith('%') ? parseFloat(t) / 100 : { left: 0, top: 0, right: 1, bottom: 1 }[t] ?? 0.5);
    this.objPos = [frac(pos[0]), frac(pos[1])];
    this.box = {
      x: this.canvas.offsetLeft,
      y: this.canvas.offsetTop,
      w: this.canvas.offsetWidth,
      h: this.canvas.offsetHeight,
    };
    this.dpr = window.devicePixelRatio || 1;
    // The tag stays below the fixed nav (stage px; the stage is pinned at the top).
    this.topClear = (this.nav?.getBoundingClientRect().bottom ?? 0) + 8;
    this.phone = matchMedia('(max-width: 599.98px)').matches;
    // The copy's box in the stage, without the scroll's drift (added per frame).
    if (this.copy) {
      const s = this.stage.getBoundingClientRect();
      const y = gsap.getProperty(this.copy, 'y') || 0;
      const r = this.copy.getBoundingClientRect();
      this.copyBox = { x0: r.left - s.left, y0: r.top - s.top - y, x1: r.right - s.left, y1: r.bottom - s.top - y };
    }
    this.th = 0; // the tag's height, measured again
    this.cur = null; // snap on the next frame
  }

  /** The source frame on screen (1-based), from the sequence's index. */
  _frame() {
    const f = this.seq.spec?.frames?.[this.seq.index];
    return Math.max(1, Math.min(this.T.face.length, f ?? this.seq.index + 1));
  }

  /** A box in frame fractions -> px of the stage, as the canvas shows it. */
  _place([u0, v0, u1, v1], du = 0, dv = 0) {
    const { x, y, w, h } = this.box;
    const iw = this.canvas.width || 16;
    const ih = this.canvas.height || 9;
    const s = Math.max(w / iw, h / ih);
    const dw = iw * s;
    const dh = ih * s;
    const ox = x + (w - dw) * this.objPos[0];
    const oy = y + (h - dh) * this.objPos[1];
    const k = Number(gsap.getProperty(this.canvas, 'scale')) || 1;
    const cx = x + w / 2;
    const cy = y + h / 2;
    const px = (u) => cx + (ox + (u + du) * dw - cx) * k;
    const py = (v) => cy + (oy + (v + dv) * dh - cy) * k;
    return { x0: px(u0), y0: py(v0), x1: px(u1), y1: py(v1) };
  }

  _tick(time, deltaTime) {
    if (this.disposed || !this.T || !this.onScreen || !this.seq.isReady) return;
    const now = performance.now();
    const dt = Math.min(deltaTime || 16, 100) / 1000;
    const T = this.T;
    const f = this._frame();
    const i = f - 1;
    const mode = T.mode[i];

    // A clip on screen (the end's wave or startle): that drawing's boxes.
    const alive = this.getAlive?.();
    const layer = alive?.layers?.find((l) => T.clips?.[l.set]);
    const C = layer && T.clips[layer.set];
    const k = C && Math.min(layer.cell, C.person.length - 1);
    // The live face: shift the face box by how far his eyes have moved.
    let du = 0;
    let dv = 0;
    const live = alive?.live;
    const eyes = !C && live?.showing ? live.eyes?.() : null;
    if (eyes && T.eyes?.[i]) {
      du = eyes[0] - T.eyes[i][0];
      dv = eyes[1] - T.eyes[i][1];
    }
    const face = this._place(C ? C.face[k] : T.face[i], du, dv);
    const whole = mode === 'p' || this.reading;
    const target = whole ? this._place(C ? C.person[k] : T.person[i]) : face;
    const subTarget = whole && T.vis[i] > 0.2 ? face : null;
    if (this.reading) this._inside(target); // the close-up: what the screen holds of him

    if (mode !== this.mode) {
      if (this.mode !== null) this.retagAt = now;
      this.mode = mode;
      this.el.root.dataset.mode = mode;
      this.conf.f = Math.min(0.99, 0.9 + 0.09 * T.vis[i]);
      if (this.lockAt !== null) this._scrambleTo(this._label(), now);
    }

    // Trail the target; snap on the first frame and after a jump.
    const jump = Math.abs(this.seq.index - this.lastIndex) > 24;
    this.lastIndex = this.seq.index;
    const tau = now - this.retagAt < RETAG.for ? RETAG.trail : TRAIL;
    const a = 1 - Math.exp(-dt / tau);
    const ease = (c, t) => {
      if (!c || jump) return { ...t };
      for (const k of ['x0', 'y0', 'x1', 'y1']) c[k] += (t[k] - c[k]) * a;
      return c;
    };
    this.cur = ease(this.cur, target);
    this.subCur = subTarget ? ease(this.subCur, subTarget) : null;

    // Never over the copy: wait for it to leave.
    const blocked = !this.reading && this._blocked(this.cur);
    if (this.lockAt === null && !blocked && document.documentElement.classList.contains('intro-done')) {
      this.lockAt = now + LOCK.delay;
      this.conf.next = now + LOCK.delay + LOCK.dur + rnd(...CONF.every);
      this._scrambleTo(this._label(), this.lockAt);
    }
    const locking = this.lockAt !== null && now >= this.lockAt;
    const want = locking && !blocked ? 1 : 0;
    this.alpha += (want - this.alpha) * (1 - Math.exp(-dt / FADE));
    if (Math.abs(want - this.alpha) < 0.003) this.alpha = want;

    // Lock-on: the corners close in from wide, brightest as they land.
    const lt = locking ? Math.min(1, (now - this.lockAt) / LOCK.dur) : 0;
    const grow = LOCK.from + (1 - LOCK.from) * expoOut(lt);
    const flash = locking ? Math.max(0, 1 - Math.max(0, lt - 0.35) / 0.65) : 0;

    // Under the pointer: brighter.
    this._hover(this.cur);
    const goal = this.over || this.reading ? LOOK.over : LOOK.rest;
    const la = 1 - Math.exp(-dt / LOOK.tau);
    for (const k of ['box', 'tag', 'sub']) this.look[k] += (goal[k] - this.look[k]) * la;

    // He jumped (a startle): motion blur costs the detector a moment's
    // confidence, then it recovers on the next reading.
    const act = brain.out.act;
    if (act !== this.act) {
      this.act = act;
      if (act === 'startle' && locking && mode === 'p' && !this.scramble) {
        this.conf.p = rnd(0.63, 0.76);
        this.el.text.textContent = this._label();
        this.conf.next = now + 650;
      }
    }

    // Confidence: a fresh reading now and then.
    if (locking && now > this.conf.next && !this.scramble && mode !== 'l' && !this.reading) {
      this.conf.next = now + rnd(...CONF.every);
      const vis = T.vis[i];
      this.conf.f = Math.min(0.99, 0.9 + 0.09 * vis + rnd(-0.012, 0.004));
      this.conf.p = rnd(0.955, 0.985);
      this.el.text.textContent = this._label();
    }
    this._scrambleStep(now);

    // A new reading (face to lost to person): the corners flash once.
    const re = this.lockAt !== null && now - this.retagAt < REACQUIRE ? 1 - (now - this.retagAt) / REACQUIRE : 0;
    const dim = mode === 'l' ? LOST_DIM : 1;
    // Words over him (a statement, the outro title): the box steps back.
    let words = 0;
    for (const el of this.statements) words = Math.max(words, parseFloat(el.style.opacity || '0'));
    const under = 1 - (1 - UNDER_WORDS) * words;
    this._draw(this.cur, grow, Math.max(this.look.box * dim, flash, re * 0.95) * this.alpha * under, this.look.tag * this.alpha * under);
    this._drawSub(this.subCur, this.look.sub * this.alpha * under * (locking ? lt : 0));
  }

  /** The detector's view (hero-seen.js): all of him under one reading;
   * null: back to his own. */
  read(text) {
    if (text === (this.reading ?? null)) return;
    this.reading = text;
    this.el.root.toggleAttribute('data-seen', !!text);
    const now = performance.now();
    this.retagAt = now;
    this.conf.next = now + rnd(...CONF.every);
    if (this.lockAt !== null) this._scrambleTo(this._label(), now);
  }

  _inside(b) {
    const m = 16;
    b.x0 = Math.max(m, b.x0);
    b.y0 = Math.max(this.topClear + 26, b.y0);
    b.x1 = Math.min(this.box.x + this.box.w - m, b.x1);
    b.y1 = Math.min(this.box.y + this.box.h - m, b.y1);
  }

  _label() {
    if (this.reading) return this.reading;
    if (this.mode === 'l') return 'lost · ID 01';
    const f = this.mode === 'f';
    return `${f ? 'face' : 'person'} ${(f ? this.conf.f : this.conf.p).toFixed(2)} · ID 01`;
  }

  _blocked(b) {
    const c = this.copyBox;
    if (!c || !b) return false;
    const op = parseFloat(this.copy.style.opacity || '1');
    if (op < 0.02 || this.copy.style.visibility === 'hidden') return false;
    const y = Number(gsap.getProperty(this.copy, 'y')) || 0;
    return b.x0 - CLEAR < c.x1 && b.x1 + CLEAR > c.x0 && b.y0 - CLEAR < c.y1 + y && b.y1 + CLEAR > c.y0 + y;
  }

  _hover(b) {
    const p = page.pointer;
    if (p.touch || !b) {
      this.over = false;
      return;
    }
    // Again when the pointer moves, and now and then as the box moves under
    // a still one.
    this._hoverN = (this._hoverN ?? 0) + 1;
    if (p.at === this.pointerAt && this._hoverN % 8) return;
    this.pointerAt = p.at;
    const s = this.stage.getBoundingClientRect();
    const x = p.x - s.left;
    const y = p.y - s.top;
    this.over = this.alpha > 0.5 && x > b.x0 && x < b.x1 && y > b.y0 && y < b.y1;
  }

  _scrambleTo(text, at) {
    this.scramble = { text, at, last: 0 };
  }

  _scrambleStep(now) {
    const S = this.scramble;
    if (!S || now < S.at) return;
    if (now - S.last < SCRAMBLE.step) return;
    S.last = now;
    const t = (now - S.at) / SCRAMBLE.dur;
    const n = S.text.length;
    let out = '';
    for (let k = 0; k < n; k++) {
      const ch = S.text[k];
      const settled = t >= 0.2 + (0.8 * k) / n;
      out += settled || ch === ' ' || ch === '·' ? ch : SCRAMBLE.glyphs[(Math.random() * SCRAMBLE.glyphs.length) | 0];
    }
    this.el.text.textContent = out;
    if (t >= 1) {
      this.el.text.textContent = S.text;
      this.scramble = null;
    }
  }

  /** Write a transform or opacity only when it changed. */
  _set(el, prop, v) {
    const key = el;
    const m = this.written.get(key) ?? {};
    if (m[prop] === v) return;
    m[prop] = v;
    this.written.set(key, m);
    el.style[prop] = v;
  }

  _snap(v) {
    return Math.round(v * this.dpr) / this.dpr;
  }

  _corners(els, b, L, opacity) {
    const { x0, y0, x1, y1 } = b;
    const at = [
      [x0, y0],
      [x1 - L, y0],
      [x0, y1 - L],
      [x1 - L, y1 - L],
    ];
    const op = opacity.toFixed(3);
    els.forEach((el, k) => {
      this._set(el, 'transform', `translate3d(${this._snap(at[k][0])}px,${this._snap(at[k][1])}px,0)`);
      this._set(el, 'opacity', op);
    });
  }

  _draw(b, grow, boxOp, tagOp) {
    if (!b) return;
    const cx = (b.x0 + b.x1) / 2;
    const cy = (b.y0 + b.y1) / 2;
    const hw = ((b.x1 - b.x0) / 2) * grow;
    const hh = ((b.y1 - b.y0) / 2) * grow;
    const g = { x0: cx - hw, y0: cy - hh, x1: cx + hw, y1: cy + hh };
    // Corner arms: about a tenth of the shorter side, within reason.
    const L = Math.round(Math.max(9, Math.min(22, Math.min(hw, hh) * 0.2)));
    if (L !== this.L) {
      this.L = L;
      this.el.box.style.setProperty('--L', `${L}px`);
    }
    this._corners(this.el.c, g, L, boxOp);
    // The tag above the top-left corner, or just inside it, clear of the nav.
    const th = (this.th ||= this.el.tag.offsetHeight || 20);
    const gap = 6;
    const ty = g.y0 - th - gap >= this.topClear ? g.y0 - th - gap : Math.max(this.topClear, g.y0 + gap);
    this._set(this.el.tag, 'transform', `translate3d(${this._snap(g.x0)}px,${this._snap(ty)}px,0)`);
    this._set(this.el.tag, 'opacity', tagOp.toFixed(3));
  }

  _drawSub(b, op) {
    if (!b || op < 0.01) {
      this.el.s.forEach((el) => this._set(el, 'opacity', '0'));
      return;
    }
    this._corners(this.el.s, b, 7, op);
  }

  dispose() {
    this.disposed = true;
    gsap.ticker.remove(this._tick);
    window.removeEventListener('resize', this._onResize);
    this._io?.disconnect();
    this.el.root.remove();
  }
}

export function initHeroTrack(opts) {
  return new HeroTrack(opts);
}
