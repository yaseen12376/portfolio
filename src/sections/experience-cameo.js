/**
 * Experience: he sits on the timeline, a mug in his hand.
 *
 * The timeline's first line, over the role he is in now, runs on off the
 * right of the screen like a cable: that role isn't over. He rides in on it,
 * sits where the role begins, and it hangs under his weight. Scroll, and the
 * line swings with him; the mug stays where it was on the page. Otherwise he
 * reads along: the role you are at, or what you point at. Point at him and
 * he raises the mug to you and drinks; now and then he takes a sip anyway.
 * The line is a string too: cross it with the pointer and it quivers, and
 * he feels it.
 *
 * ── Three parts of him at once ──────────────────────────────────────────
 * His head, the arm with the mug and his hanging feet don't touch one
 * another on the screen, so each has frames of its own, cut from the same
 * seated pose along soft edges that add up to 1 (scripts/
 * pack_cameo_experience.py), and the page adds them together:
 *   body            what never moves by itself
 *   look, warm, mind   his head: toward a point; a smile for you; minding the mug
 *   lev             the arm, the mug 0.01 units higher each
 *   foot            his legs, swung back .. forward
 * So the arm can take up the line's swing exactly, whatever he looks at, and
 * the feet swing on after it. Where all of him moves (the toast, the sip) he
 * is one frame but for the feet; those begin and end on frames of his parts,
 * so nothing is ever dissolved into anything.
 *
 * ── The line ────────────────────────────────────────────────────────────
 * A weight on a spring, pulled along by the page: it lags when the page
 * starts and swings on when it stops, stiffer the further it goes. A pluck
 * is a string's: the first few standing waves, each dying away at its rate.
 *
 * Nothing of him takes the pointer but a button over his body, for a click
 * or a key. Full motion, with a mouse, from 1000 px; else he sits still, and
 * with motion off he isn't here.
 */
import { asset } from '../core/asset.js';
import { isCoarsePointer } from '../core/device.js';
import { motionLevel, onMotionChange } from '../core/motion-pref.js';
import { addSpot } from '../character/spots.js';
import { BLINK, FrameFiles, Glide, closing, lidsAt } from '../character/frames.js';
import { turn } from '../character/turns.js';

const BASE = '/experience-cameo/';
const WIDE = '(min-width: 1000px)';

// His units, in px, by the screen's width; where he sits, from the timeline's right edge.
const unit = (w) => (w < 900 ? Math.min(46, 0.115 * w) : w < 1280 ? 76 : 84);
const SEAT = 1.45;
const AWAY = 2.6; // units past the screen's edge, where he waits while he isn't here
const SAG = 13; // px the line hangs under him
const HANDS = [0.62, 1.02]; // units of it he is on, left and right of his middle: from his seat to his hand
const ROOM = [0.95, 62]; // what his feet need of the text under the line: units left of his middle, px down

// The line with him on it (px, s), and how far it gives: down, up.
const SWING = { w: 2 * Math.PI * 1.35, damp: 0.17, pull: 0.13, down: 21, up: 15, lag: 0.04 };
const STRING = { w: 2 * Math.PI * 3.9, waves: 6, damp: [1.1, 0.6], most: 16 };
const LEGS = { w: 2 * Math.PI * 1.05, damp: 0.13 };

const FPS = { warm: 34, mind: 40, cheers: 40, toast: 30, sip: 30, drink: 26, done: 29 };
const SIP = [13, 22]; // s between two he takes by himself
const YOU = [9, 17]; // s between two looks at you
const READ = [1.5, 3.2]; // s on one thing he reads
const FACE = [-0.3, -2.9]; // between his eyes, units from his seat
const TALL = 4.5; // and to the top of his hair
const TOASTED = 25; // s before pointing at him gets another toast; a click always does

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const mix = (a, b, u) => a + (b - a) * u;
const rnd = ([a, b]) => a + Math.random() * (b - a);
const DEG = Math.PI / 180;
const two = (i) => String(i).padStart(2, '0');

export function initExperienceCameo() {
  const line = document.querySelector('#experience-timeline');
  if (line) new ExperienceCameo(line).start();
}

class ExperienceCameo {
  constructor(line) {
    this.line = line;
    this.mq = matchMedia(WIDE);
    this.pointer = null; // on the screen
    this.manual = false; // a test steps him itself (step)
  }

  /** 'live', 'still' or null (he isn't here). */
  get mode() {
    const level = motionLevel();
    if (level === 'off') return null;
    return level === 'full' && this.mq.matches && !isCoarsePointer() ? 'live' : 'still';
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
      { rootMargin: '150% 0px' },
    );
    io.observe(this.line);
    addSpot('experience', { frame: 'half a minute', spot: () => this.spot(), hit: (x, y) => this.is === 'live' && !!this.root && this.onHim(x, y) });
  }

  async set() {
    if (!this.near) return;
    this.leave();
    const mode = (this.is = this.mode);
    if (!mode) return;
    const off = (this.off = new AbortController());
    try {
      this.M ||= await fetch(asset(`${BASE}manifest.json`)).then((r) => {
        if (!r.ok) throw new Error(`manifest: ${r.status}`);
        return r.json();
      });
      // Rough clay frames are for trying the movement: never on the live site.
      if (this.M.clay && !import.meta.env.DEV) return;
      if (mode === 'live') this.frames ||= await FrameFiles.load(BASE, this.M);
      if (off.signal.aborted) return;
      this.build(mode, off.signal);
    } catch (err) {
      console.warn('[experience-cameo]', err);
      this.leave();
    }
  }

  // ------------------------------------------------------------ the page
  build(mode, signal) {
    const { line, M } = this;
    const root = (this.root = document.createElement('div'));
    root.className = 'xp';
    const [left, top, w, h] = M.box;
    const css = `width:calc(${w} * var(--xp-u));height:calc(${h} * var(--xp-u));transform-origin:calc(${-left} * var(--xp-u)) calc(${top} * var(--xp-u))`;
    const him =
      mode === 'live'
        ? `<canvas class="xp-him" aria-hidden="true" width="${Math.round(w * M.px)}" height="${Math.round(h * M.px)}" style="${css}"></canvas><button class="xp-me" type="button" aria-label="Have him raise his mug to you"></button>`
        : `<img class="xp-him" alt="" aria-hidden="true" src="${asset(`${BASE}still.webp`)}" style="${css}">`;
    root.innerHTML = `<i class="xp-place"></i><svg class="xp-line" aria-hidden="true"><defs><linearGradient id="xp-ink" gradientUnits="userSpaceOnUse" x1="0" y1="0" y2="0"><stop offset="0"/><stop offset="0.5"/><stop offset="0.8"/><stop offset="1"/></linearGradient></defs><path fill="none" stroke="url(#xp-ink)"/></svg>${him}`;
    this.path = root.querySelector('path');
    this.ink = root.querySelector('linearGradient');
    this.him = root.querySelector('.xp-him');
    // The text of the first point runs round his feet.
    this.room = document.createElement('i');
    this.room.className = 'xp-room';
    this.room.setAttribute('aria-hidden', 'true');
    line.querySelector('.tl-point')?.prepend(this.room);
    line.append(root);
    line.classList.add('has-him');

    Object.assign(this, { x: 0, y: 0, sag: SAG, strings: [], breath: 1, tilt: 0, gone: false, shown: null, lined: null });
    this.measure();
    const ro = new ResizeObserver(() => {
      this.measure();
      if (mode === 'still') this.still();
    });
    ro.observe(line);
    ro.observe(document.documentElement);
    this.watching = [ro];
    if (mode === 'still') return this.still();

    // A CPU canvas, as clip-player.js: the compositor would keep every frame.
    this.ctx = this.him.getContext('2d', { willReadFrequently: true });
    this.button = root.querySelector('button');
    this.button.addEventListener('click', () => (this.asked = this.t), { signal });
    this.button.addEventListener('focus', () => (this.focused = this.button.matches(':focus-visible')), { signal });
    this.button.addEventListener('blur', () => (this.focused = false), { signal });
    addEventListener('pointermove', (e) => e.pointerType === 'mouse' && this.moved(e.clientX, e.clientY, performance.now()), { passive: true, signal });
    document.documentElement.addEventListener('pointerleave', () => (this.pointer = null), { signal });

    const io = new IntersectionObserver(
      ([e]) => {
        this.visible = e.isIntersecting;
        if (this.visible) this.play();
        else this.rest();
      },
      { rootMargin: '40px 0px 420px 0px' }, // whose turn it is is told from a little before he can be seen
    );
    io.observe(root.querySelector('.xp-place'));
    this.watching.push(io);
    this.reset();
    if (import.meta.env.DEV) (window.__cameos ||= {}).experience = this;
  }

  measure() {
    const g = this.line.getBoundingClientRect();
    const full = document.documentElement.clientWidth;
    const phone = full < 900;
    this.W = g.width;
    this.right = Math.max(0, full - g.right);
    this.u = unit(full);
    this.seat = this.W - (phone ? 1.25 : SEAT) * this.u;
    this.out = this.W + this.right + AWAY * this.u; // along the cable, out of sight: where he waits
    const { style } = this.line;
    style.setProperty('--xp-u', `${this.u}px`);
    style.setProperty('--xp-w', `${this.W + this.right}px`);
    style.setProperty('--xp-seat', `${this.seat}px`);
    this.ink.setAttribute('x2', this.W + this.right);
    this.room.style.cssText = phone ? 'display:none' : `width:${(this.W - this.seat + ROOM[0] * this.u).toFixed(1)}px;height:${ROOM[1]}px`;
    if (this.at && !this.ride) this.at.set(this.here ? this.seat : this.out);
    // What he reads: the roles' names and points, from the line.
    this.texts = [...this.line.querySelectorAll('.tl-org, .tl-point h4, .tl-point p')].map((el) => {
      const r = el.getBoundingClientRect();
      return { x: r.left - g.left + Math.min(r.width, 420) * 0.5, y: r.top - g.top + Math.min(r.height, 60) * 0.5 };
    });
  }

  /** One picture of him, the line hanging under it. */
  still() {
    this.x = this.seat;
    this.draw();
  }

  /** Off the screen's right edge, about to ride in. */
  reset() {
    Object.assign(this, {
      t: 0,
      here: false, // is he on the line (or on his way in along it)
      ride: false,
      gone: true,
      at: new Glide(this.out),
      ax: 0,
      y: 0, // the line under him, from where it hangs at rest: px down
      vy: 0,
      lively: 0, // how high it swings now, px
      page: null, // the timeline's top on the screen, last time
      pace: 0, // of the page, smoothed: px/s
      strings: Array.from({ length: STRING.waves }, () => [0, 0]), // each wave of a pluck: height, speed
      leg: 0, // his feet, -1 back .. 1 forward
      vleg: 0,
      bob: 0, // s left of an easy foot
      hold: 1, // how much of the swing the arm takes up (from 0 as a whole move ends)
      yaw: new Glide(this.node('mid')[0]),
      pitch: new Glide(this.node('mid')[1]),
      face: null, // 'warm' | 'mind', and how far into it
      fading: false, // it's coming off
      tired: 0,
      f: 0,
      want: null,
      seq: null, // a whole move: [set, from, to] ...
      toSip: null, // his head is on its way to where the sip begins
      calm: 0, // how much he breathes
      blink: 1.2,
      reading: null,
      since: 0,
      idle: 0,
      next: { sip: rnd([7, 11]), you: rnd(YOU), bob: rnd([4, 9]) },
      stare: 0, // s left of a look at you
      over: 0, // s the pointer has been on him
      asked: null, // when he was clicked
      greeting: null, // since when
      toasted: -99,
      toe: -9, // the feet's and the arm's frames now
      lift: -9,
      shown: null,
      drawn: null,
    });
  }

  // ----------------------------------------------------- whose turn, and where
  /** One of him on the screen: here once this line is nearer what's being read than the Toolkit's. */
  mine() {
    const vh = innerHeight;
    const tools = document.querySelector('#skills-grid')?.getBoundingClientRect();
    const mid = 0.55 * vh;
    const more = this.here ? 45 : 0; // once here he isn't sent off again at once
    const there = tools && tools.bottom > 60 && tools.top < vh ? Math.abs(tools.top + 140 - mid) : Infinity;
    if (turn.busy && this.top > 0.42 * vh) return false;
    return this.top < vh + 30 + more && Math.abs(this.top + 60 - mid) < there + more;
  }

  come(dt) {
    turn.at = this.mine() ? 'experience' : 'toolkit';
    const { at } = this;
    if (!this.here && turn.free('experience')) {
      this.here = true;
      if (this.top > -60) {
        // The cable brings him: already under way as he comes in, braking to his place.
        this.ride = true;
        if (at.still) {
          at.set(this.out);
          at.v = -520;
        }
        at.send(this.seat, 1.25);
      } else at.set(this.seat); // the line is off the top: he sits there when it comes back
    } else if (this.here && turn.at !== 'experience' && !this.seq) {
      this.here = false;
      this.ride = true;
      at.send(this.out, 0.85);
    }
    const v = at.v;
    at.step(dt);
    this.ax = dt ? (at.v - v) / dt : 0;
    if (at.still) this.ride = false;
    this.x = at.x;
    this.gone = !this.here && at.still;
    turn.seen('experience', !this.gone && this.top > -70 && this.top < innerHeight + TALL * this.u);
  }

  /** How far the line hangs at x when he is there: most in its middle, nothing at its ends. */
  hang(x) {
    const L = this.out + this.u;
    return (SAG * Math.max(0, x * (L - x))) / (this.seat * (L - this.seat));
  }

  // ------------------------------------------------------------- the line
  swing(dt) {
    const { w, damp, pull, down, up, lag } = SWING;
    // how the page moves, without the stutter of single frames
    const top = this.line.getBoundingClientRect().top;
    const v = this.page === null || dt <= 0 ? 0 : (this.page - top) / dt;
    const jump = Math.abs(v) > 14000; // by a link or a key: nothing to feel
    this.page = this.top = top;
    const was = this.pace;
    this.pace += ((jump ? 0 : v) - this.pace) * (1 - Math.exp(-dt / lag));
    const push = jump ? 0 : clamp((this.pace - was) / dt, -30000, 30000) * pull;
    const n = 4;
    const h = dt / n;
    for (let i = 0; i < n; i++) {
      const s = this.y > 0 ? down : up;
      this.vy += (push - w * w * this.y * (1 + (this.y / s) ** 2) - 2 * damp * w * this.vy) * h;
      this.y += this.vy * h;
    }
    const [lo, hi] = [this.M.lev[0] * this.u, this.M.lev.at(-1) * this.u];
    if (this.y < lo || this.y > hi) {
      this.y = clamp(this.y, lo, hi);
      this.vy *= 0.5;
    }
    this.lively = Math.hypot(this.y, this.vy / w);
    this.strings.forEach((q, i) => {
      const c = STRING.damp[0] + STRING.damp[1] * (i + 1);
      const W = STRING.w * (i + 1);
      for (let j = 0; j < n; j++) {
        q[1] += (-W * W * q[0] - 2 * c * q[1]) * h;
        q[0] += q[1] * h;
      }
    });
    // his feet swing on after it; a braking ride throws them forward; now and then an easy foot
    const L = LEGS;
    const beat = this.bob > 0 ? 0.3 * Math.sin(2 * Math.PI * 1.15 * this.bob) * Math.min(1, this.bob, 3.2 - this.bob) : 0;
    this.vleg += (-L.w * L.w * (this.leg - beat) - 2 * L.damp * L.w * this.vleg + 0.056 * this.vy - 0.008 * this.ax) * dt;
    this.leg = clamp(this.leg + this.vleg * dt, -1, 1);
  }

  /** Crossed at p (0..1 of its length from the left) at a speed: the shape of a string pulled there and let go. */
  pluck(p, v) {
    const h = clamp(v * 0.015, -STRING.most, STRING.most);
    p = clamp(p, 0.06, 0.94);
    this.strings.forEach((q, i) => {
      const k = i + 1;
      q[0] += ((2 * h) / (k * k * Math.PI * Math.PI * p * (1 - p))) * Math.sin(k * Math.PI * p);
    });
    this.vy += h * p * 5; // he feels it, more the nearer it was
  }

  /** The pointer is at x, y on the screen now (ms): over the line from one side to the other, it plucks it. */
  moved(x, y, now) {
    const was = this.pointer;
    this.pointer = { x, y, t: now };
    if (!was || !this.root) return;
    const g = this.line.getBoundingClientRect();
    const before = was.y - g.top - this.sagAt(was.x - g.left);
    const after = y - g.top - this.sagAt(x - g.left);
    const end = this.gone ? this.W + this.right : this.x - HANDS[0] * this.u;
    const at = x - g.left;
    if (before * after >= 0 || at < 0 || at > end - 12 || now - was.t > 120) return;
    const v = ((y - was.y) / Math.max(4, now - was.t)) * 1000;
    if (Math.abs(v) > 90) this.pluck(at / end, v);
  }

  /** px under its ends, at x. */
  sagAt(x) {
    if (this.gone) return 0;
    const S = this.sag + this.y;
    const a = this.x - HANDS[0] * this.u;
    const z = this.x + HANDS[1] * this.u;
    const L = this.out + this.u;
    return S * (x < a ? lean(clamp(x / a, 0, 1)) : x <= z ? 1 : lean(clamp((L - x) / (L - z), 0, 1)));
  }

  // ------------------------------------------------------------- his head
  node(name) {
    const { yaws, pitches, nodes } = this.M;
    return [yaws[nodes[name] % yaws.length], pitches[Math.floor(nodes[name] / yaws.length)]];
  }

  /** The head frame nearest a direction. */
  facing(yaw, pitch) {
    const { yaws, pitches } = this.M;
    const c = clamp(Math.round((yaw - yaws[0]) / (yaws[1] - yaws[0])), 0, yaws.length - 1);
    const r = clamp(Math.round((pitch - pitches[0]) / (pitches[1] - pitches[0])), 0, pitches.length - 1);
    return `look_${two(r * yaws.length + c)}`;
  }

  /** Which way a point is from his face (px from the line's left end): [yaw, pitch]. */
  toward(x, y) {
    const { u, M } = this;
    const dx = (x - this.x) / u - FACE[0];
    const dy = (y - this.sag) / u - FACE[1];
    return [clamp(Math.atan2(dx, 3.4) / DEG, M.yaws[0], M.yaws.at(-1)), clamp(-Math.atan2(dy, 7) / DEG, M.pitches[0], M.pitches.at(-1))];
  }

  onHim(x, y) {
    if (!this.here || this.ride) return false;
    const g = this.line.getBoundingClientRect();
    const [a, b] = [(x - g.left - this.x) / this.u, (y - g.top - this.sag - this.y) / this.u];
    const head = ((a + 0.25) / 1) ** 2 + ((b + 3.05) / 1.35) ** 2 < 1;
    return head || (a > -0.95 && a < 1 && b > -1.8 && b < 0.1) || (a > -0.6 && a < 0.45 && b > 0 && b < 0.62);
  }

  /** What has his eyes: the mug when the line swings, you, what you point at, or the role you are at. */
  mind(dt) {
    const p = this.pointer;
    const g = this.line.getBoundingClientRect();
    const on = this.focused || (!!p && this.onHim(p.x, p.y));
    this.over = on ? this.over + dt : 0;
    this.care = this.lively > (this.care ? 3.5 : 10); // worth minding the mug for
    if (this.care || this.ride) {
      this.want = 'mug';
      this.stare = 0;
      return this.node('mug');
    }
    this.next.you -= dt;
    this.stare -= dt;
    if (on || this.greeting !== null || this.asked !== null) this.stare = Math.max(this.stare, 0.6);
    else if (this.next.you < 0) {
      this.next.you = rnd(YOU);
      this.stare = rnd([1.1, 1.8]);
    }
    if (this.stare > 0) {
      this.want = 'you';
      return this.node('you');
    }
    this.want = null;
    // what's pointed at: for a while on a role, for a moment above the line
    const age = p ? performance.now() - p.t : Infinity;
    if (p && p.y - g.top > -260 && p.x < g.right + 40 && age < (p.y > g.top ? 15000 : 4000)) return this.toward(p.x - g.left, p.y - g.top);
    // or he reads along: something near the middle of the screen, then the next
    this.since -= dt;
    if (!this.reading || this.since < 0) {
      const eye = 0.5 * innerHeight - g.top;
      const near = this.texts.filter((q) => Math.abs(q.y - eye) < 0.34 * innerHeight);
      this.reading = near.length ? near[Math.floor(Math.random() * near.length)] : { x: 0.45 * this.W, y: eye };
      this.since = rnd(READ);
    }
    return this.toward(this.reading.x, this.reading.y);
  }

  /** He looks, and holds it: his head goes after a thing once it has really gone somewhere. */
  look(dt, [y, p]) {
    const { yaw, pitch, M } = this;
    const snap = (v, g) => g.reduce((a, b) => (Math.abs(b - v) < Math.abs(a - v) ? b : a));
    const dy = Math.abs(y - yaw.to);
    const dp = Math.abs(p - pitch.to);
    const exact = this.want || this.toSip; // to a frame something begins on
    this.idle = dy > 2.6 || dp > 5 ? this.idle + dt : 0;
    if (!(dy > 8 || dp > 9 || this.idle > 0.3 || (exact && (dy > 0.1 || dp > 0.1)))) return;
    const far = Math.max(Math.abs(y - yaw.x), Math.abs(p - pitch.x));
    const T = this.want === 'mug' ? 0.15 + far / 420 : 0.26 + far / 240;
    yaw.send(snap(y, M.yaws), T);
    pitch.send(snap(p, M.pitches), T);
    if (far > 22 && this.want !== 'mug' && this.blink > 0.3) this.blink = 0.06; // a far look begins with a blink
    this.idle = 0;
  }

  /** The face goes with it: a smile for you, brows up at the mug. It comes off again before his head turns away. */
  faces(dt, goal) {
    const want = this.want === 'you' ? 'warm' : this.want === 'mug' ? 'mind' : null;
    // (not for a moment's change of mind; and once it's going, it goes)
    this.tired = this.face && want !== this.face ? this.tired + dt : 0;
    if (this.face && (this.fading || this.tired > (want === 'mind' ? 0.03 : 0.16))) {
      this.fading = true;
      this.f -= FPS[this.face] * 1.3 * dt;
      if (this.f > 0) return;
      this.face = null;
      this.fading = false;
      this.f = 0;
    }
    if (!this.face) {
      this.look(dt, goal);
      if (want && this.yaw.still && this.pitch.still && this.yaw.x === goal[0] && this.pitch.x === goal[1]) this.face = want;
    }
    if (this.face) this.f = Math.min(this.M.sets[this.face], this.f + FPS[this.face] * dt);
  }

  // ------------------------------------------------------------- whole moves
  /** Seated quietly, the mug at rest: the only place a whole move can begin. */
  get quiet() {
    return this.here && !this.ride && this.lively < 2.2 && Math.abs(this.y) < 1.2;
  }

  decide(dt) {
    const { M, next } = this;
    next.sip -= dt;
    if (this.asked !== null && this.t - this.asked > 5) this.asked = null; // too late to be an answer
    // To you: pointed at for a moment, or clicked. Having just had one he only smiles.
    if (this.asked !== null || (this.over > 0.35 && this.t - this.toasted > TOASTED)) {
      this.toSip = null;
      if (this.face !== 'warm' || this.f < M.sets.warm || !this.quiet) return;
      this.asked = null;
      this.toasted = this.t;
      this.begin([['cheers', 0, M.sets.cheers], ['hold', rnd([0.75, 1.1])], ['toast', 0, M.sets.toast], ['drink', 0, M.sets.drink], ['hold', 0.85], ['drink', M.sets.drink, 0], ['done', 0, M.sets.done]]);
      return;
    }
    // By himself: his head to where the sip begins, then up with it.
    this.toSip = next.sip < 0 && this.want === null && this.quiet ? this.node('mid') : null;
    if (!this.toSip || this.face || !this.yaw.still || !this.pitch.still || this.yaw.x !== this.toSip[0] || this.pitch.x !== this.toSip[1]) return;
    this.begin([['sip', 0, M.sets.sip], ['drink', 0, M.sets.drink], ['hold', rnd([0.7, 1.1])], ['drink', M.sets.drink, 0], ['done', 0, M.sets.done]]);
  }

  begin(steps) {
    this.next.sip = rnd(SIP);
    this.seq = { steps, i: 0, set: steps[0][0], f: steps[0][1], t: 0 };
    this.toSip = this.face = null;
    this.fading = false;
    this.f = 0;
    this.blink = 9;
  }

  /** On through it; hurried if the line starts to swing. */
  go(dt) {
    const q = this.seq;
    const [set, a, b] = q.steps[q.i];
    const rush = this.lively > 12 ? 1.6 : 1;
    if (set === 'hold') {
      q.t += dt * rush;
      if (q.t < a) return;
    } else {
      const dir = Math.sign(b - a);
      q.f += dir * FPS[set] * rush * dt;
      if ((b - q.f) * dir > 0) return;
      q.f = b;
    }
    q.t = 0;
    if (++q.i < q.steps.length) {
      if (q.steps[q.i][0] !== 'hold') [q.set, q.f] = q.steps[q.i];
      else if (q.set === 'cheers') this.blink = 0.4;
      return;
    }
    // among his parts again, where the last move ends
    this.seq = null;
    this.yaw.set(this.node('mid')[0]);
    this.pitch.set(this.node('mid')[1]);
    this.hold = 0;
    this.blink = rnd([0.8, 2]);
    this.next.you = Math.max(this.next.you, 4);
  }

  /** The first time he has come: once the mug is safe he looks up at you, and lifts it a little. */
  greet() {
    if (this.greeted) return;
    if (this.greeting === null) {
      if (this.quiet) this.greeting = this.t;
    } else if (this.t - this.greeting > 2) {
      this.greeting = null;
      this.greeted = true;
    }
  }

  // ------------------------------------------------------------- his body
  /** dt seconds on. */
  step(dt) {
    this.t += dt;
    this.swing(dt);
    this.come(dt);
    this.sag = this.hang(this.x);
    if (this.gone) {
      this.shown = null;
      return;
    }
    this.next.bob -= dt;
    if (this.next.bob < 0 && this.quiet) {
      this.bob = 3.2;
      this.next.bob = rnd([9, 16]);
    }
    this.bob = Math.max(0, this.bob - dt);
    if (this.seq) this.go(dt);
    if (!this.seq) {
      this.greet();
      const goal = this.mind(dt);
      this.decide(dt);
      if (!this.seq) this.faces(dt, this.toSip || goal);
    }
    this.yaw.step(dt);
    this.pitch.step(dt);
    this.blink -= dt;
    if (this.seq && !(this.seq.set === 'cheers' && this.seq.steps[this.seq.i][0] === 'hold')) this.blink = 9;
    else if (this.blink < -BLINK[2]) this.blink = 2 + 3.5 * Math.random();
    this.hold = Math.min(1, this.hold + dt / 0.25);
    const quiet = !this.seq && !this.ride && this.lively < 3;
    this.calm += ((quiet ? 1 : 0.35) - this.calm) * (1 - Math.exp(-3 * dt));
    this.breath = 1 + 0.0042 * this.calm * Math.sin((this.t * 2 * Math.PI) / 4);
    this.tilt += (clamp(-0.0011 * this.ax, -2.2, 2.2) - this.tilt) * (1 - Math.exp(-dt / 0.06)); // braking, he leans a little
    this.pose();
  }

  /** The frames he is in now. */
  pose() {
    const { M, seq } = this;
    this.toe = settle(this.toe, clamp((this.leg + 1) * M.foot, 0, 2 * M.foot));
    const foot = `foot_${two(this.toe)}`;
    if (seq) this.shown = [this.name(seq.set, Math.round(seq.f)), foot];
    else {
      const i = Math.round(this.f);
      // the mug where it was on the page, whatever the line does; and up a little as he greets you
      const hello = this.greeting === null ? 0 : 0.1 * bump((this.t - this.greeting - 0.6) / 1.2);
      const ease = this.hold * this.hold * (3 - 2 * this.hold);
      const up = clamp((ease * this.y) / this.u + hello, M.lev[0], M.lev.at(-1));
      this.lift = settle(this.lift, (up - M.lev[0]) / (M.lev[1] - M.lev[0]));
      this.shown = [this.face && i > 0 ? `${this.face}_${two(i)}` : this.facing(this.yaw.x, this.pitch.x), `lev_${two(this.lift)}`, foot];
    }
    this.lids = lidsAt(-this.blink);
    this.soon();
  }

  /** A set's frame; before its first and after its last, the one it comes from and the one it runs into. */
  name(set, i) {
    const [from, to] = this.M.joins[set];
    return i <= 0 ? from : i >= this.M.sets[set] ? to : `${set}_${two(i)}`;
  }

  /** The arm with the mug where it rests. */
  get resting() {
    const { lev } = this.M;
    return `lev_${two(Math.round(-lev[0] / (lev[1] - lev[0])))}`;
  }

  /** The pictures he is put together from: a whole one and his feet, or a head, the body, the arm and his feet. */
  layers([a, b, c]) {
    if (c) return [a, 'body', b, c];
    return this.M.frames[a].whole ? [a, b] : [a, 'body', this.resting, b]; // (a whole move's first and last are his parts)
  }

  /** Has what he is about to need unpacked; until a picture is, he stays in the last (a few ms, if ever). */
  soon() {
    const { frames, M, seq, shown, yaw, pitch } = this;
    const key = `${shown[0]}|${seq ? seq.i : `${yaw.to}|${pitch.to}|${this.want}|${!!this.toSip}`}`;
    if (key !== this.wanted) {
      this.wanted = key;
      const way = this.layers(shown);
      const add = (n) => way.push(n);
      const run = (set, n) => Array.from({ length: n }, (_, k) => add(this.name(set, k + 1)));
      add(`${shown[0]}b`);
      if (seq) {
        // the frames to come, across the moves that follow
        let left = 16;
        seq.steps.slice(seq.i).forEach(([set, a, b], i) => {
          if (set === 'hold') return;
          const d = Math.sign(b - a);
          for (let k = i ? a : Math.round(seq.f); (b - k) * d >= 0 && left > 0; k += d, left--) add(this.name(set, k));
        });
        if (seq.set === 'cheers') add(`${this.name('cheers', M.sets.cheers)}b`);
        add(`look_${two(M.nodes.mid)}`);
      } else {
        const n = Math.round(Math.max(Math.abs(yaw.to - yaw.x) / 2.5, Math.abs(pitch.to - pitch.x) / 5));
        for (let k = 1; k <= n; k++) add(this.facing(mix(yaw.x, yaw.to, k / n), mix(pitch.x, pitch.to, k / n)));
        for (const [dy, dp] of [[2.5, 0], [-2.5, 0], [0, 5], [0, -5], [5, 0], [-5, 0]]) add(this.facing(yaw.to + dy, pitch.to + dp));
        if (this.want === 'you') run('warm', M.sets.warm), add(`${this.name('warm', M.sets.warm)}b`), run('cheers', 8);
        if (this.toSip) run('sip', 8);
        run('mind', M.sets.mind);
      }
      // the arm and the feet can be anywhere at any moment
      M.lev.forEach((_, k) => add(`lev_${two(k)}`));
      for (let k = 0; k <= 2 * M.foot; k++) add(`foot_${two(k)}`);
      add('body');
      frames.need([...new Set(way)].filter((n) => frames.has(n)));
    }
    if (this.manual) return;
    if (this.layers(shown).every((n) => frames.ready(n))) this.last = shown;
    else {
      this.stalls = (this.stalls || 0) + 1;
      this.shown = this.last; // (null as he first comes: he isn't drawn yet)
    }
  }

  // -------------------------------------------------------------- drawing
  draw() {
    const { M, frames, u, shown, ctx, him } = this;
    const px = (v) => v.toFixed(2);
    him.style.visibility = ctx && !shown ? 'hidden' : '';
    him.style.transform = `translate3d(${px(this.x + M.box[0] * u)}px, ${px(this.sag + this.y - M.box[1] * u)}px, 0) rotate(${this.tilt.toFixed(3)}deg) scale(1, ${this.breath.toFixed(5)})`;
    this.string();
    if (!ctx || !shown) return;
    const parts = this.layers(shown);
    if (!parts.every((n) => frames.ready(n))) return;
    const lids = `${shown[0]}b`;
    const twin = this.lids && frames.has(lids) && frames.ready(lids) ? this.lids : 0;
    const key = `${parts}|${twin}`;
    if (key === this.drawn) return;
    this.drawn = key;
    const put = (n) => ctx.drawImage(frames.get(n), ...M.frames[n].at);
    ctx.globalCompositeOperation = 'source-over';
    ctx.clearRect(0, 0, him.width, him.height);
    put(parts[0]);
    if (twin === 1) put(lids); // well inside his face, so simply over it
    else if (twin) closing(ctx, M.frames[lids].eyes, twin, () => put(lids));
    ctx.globalCompositeOperation = 'lighter'; // the parts' edges add up to one
    parts.slice(1).forEach(put);
  }

  /** The line as it is now. */
  string() {
    const { u, x, gone } = this;
    const S = this.sag + this.y;
    const end = this.out + u;
    const a = gone ? this.W + this.right : x - HANDS[0] * u;
    const ring = this.strings.some(([h, v]) => Math.abs(h) > 0.05 || Math.abs(v) > 1);
    const key = `${gone || S.toFixed(2)}|${x.toFixed(1)}|${this.W}|${this.right}`;
    if (!ring && key === this.lined) return;
    this.lined = ring ? null : key;
    let d = 'M0 0.5';
    const N = 64;
    for (let i = 1; i <= N; i++) {
      const q = i / N;
      const h = (gone ? 0 : S * lean(q)) + (ring ? this.strings.reduce((s, [k], j) => s + k * Math.sin((j + 1) * Math.PI * q), 0) : 0);
      d += `L${(q * a).toFixed(1)} ${(h + 0.5).toFixed(2)}`;
    }
    if (!gone) {
      const z = x + HANDS[1] * u;
      d += `L${z.toFixed(1)} ${(S + 0.5).toFixed(2)}`;
      for (let i = 1; i <= 14; i++) d += `L${mix(z, end, i / 14).toFixed(1)} ${(S * lean(1 - i / 14) + 0.5).toFixed(2)}`;
    }
    this.path.setAttribute('d', d);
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

  /** Off the screen: at rest, and only the files kept. */
  rest() {
    this.stop();
    const above = this.line.getBoundingClientRect().top <= 0;
    turn.at = above ? 'experience' : 'toolkit';
    turn.seen('experience', false);
    const here = above && this.here;
    const toasted = this.toasted - this.t;
    this.reset();
    Object.assign(this, { toasted, here, gone: !here });
    if (here) this.at.set(this.seat);
    this.frames.clear();
    this.wanted = this.last = null;
  }

  // --------------------------------------------------- for what he says
  spot() {
    if (this.is !== 'live' || !this.root || !this.here || this.ride || this.seq) return null;
    const { top } = this.line.getBoundingClientRect();
    if (top < 0 || top > innerHeight) return null;
    return { host: this.line, x: this.x - 1.2 * this.u, y: this.sag - 3 * this.u, side: 'left' };
  }

  leave() {
    this.off?.abort();
    this.stop();
    turn.at = 'toolkit';
    turn.seen('experience', false);
    this.watching?.forEach((w) => w.disconnect());
    this.frames?.clear();
    this.line.classList.remove('has-him');
    this.root?.remove();
    this.room?.remove();
    this.watching = this.root = this.ctx = this.him = this.at = this.wanted = this.last = null;
  }
}

/** The line from an end (0) to him (1): pulled tight, so nearly straight, easing into where he is. */
const lean = (q) => q + 0.16 * Math.sin(Math.PI * q) * q;

/** The nearest frame to v, but the one it was on while that is nearly as near: between two it doesn't go back and forth. */
const settle = (was, v) => (Math.abs(v - was) < 0.65 ? was : Math.round(v));

/** Up and down again, smoothly, over 0..1. */
const bump = (q) => (q <= 0 || q >= 1 ? 0 : Math.sin(Math.PI * q) ** 2);
