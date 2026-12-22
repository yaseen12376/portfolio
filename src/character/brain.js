/**
 * The character's behaviour layer: what he notices, what he does about it,
 * and how much. One brain for the whole site, whichever slot shows him
 * (the hero now; About, Contact and the footer later) and whichever
 * renderer draws him (the hero's Cycles crops, the live WebGPU face).
 * A renderer asks it every frame what to do and decides only how: the
 * saccade, the head's springs and the darts around a still cursor stay with
 * the renderer.
 *
 * ── Witness, not host ───────────────────────────────────────────────────
 * He reacts to what the visitor does. He never proposes, interrupts or
 * covers anything (reports/Pixar style portfolio interactions.md).
 *
 * ── Attention: a scored list (after Disney Research's gaze engine) ──────
 * Everything he might look at is a stimulus with a kind, a salience and an
 * age. You, the visitor behind the camera, are always there at a low
 * baseline (affiliative gaze); whatever scores above you pulls his gaze.
 * The current focus gets a bonus, so near-ties don't make him flick.
 * Glance kinds (a tap, a fling of the scroll, a section arriving) pull him
 * briefly; engage kinds (a hovered project, a field being typed in) hold
 * him while they last.
 *
 * ── Habituation ─────────────────────────────────────────────────────────
 * Each new stimulus of a kind leaves the next one of that kind worth less
 * (x0.6-0.9); the factor recovers over ~25 s of quiet. Scrolling earns a
 * look the first time or two, then nothing.
 *
 * ── Four beats ──────────────────────────────────────────────────────────
 * notice (the eyes jump; `notice` is set for one frame) -> evaluate (a beat;
 * for an engage kind, sometimes a thinking look up and away first) ->
 * commit (`head` rises to the kind's share: the head follows) -> resolve
 * (hold while it lasts, then back to you).
 *
 * ── Budget (LUCS 118: an agent that interjects less when ignored) ──────
 * Glances and blinks are free. A medium act (welcome back, a nod) spends a
 * token: 3 at most, one back every 40 s. One that gets no response within
 * 10 s (the pointer never comes over him, no click) shrinks the budget by
 * one and slows the refill; a response grows it back. The wave happens once
 * a session.
 *
 * ── States ──────────────────────────────────────────────────────────────
 *   idle       looking at you, glancing away now and then
 *   attending  something scores above you
 *   reacting   an act is playing (his own, or a renderer's clip)
 *   asleep     after IDLE.asleep (signals.js) with no input; heavy,
 *              drooping lids from IDLE.drowsy before that
 *
 * The numbers are the report's starting points for tuning, not findings:
 * nobody has published idle rates or cooldowns for a character like this.
 */
import { on, state as page } from '../core/signals.js';

const rnd = (a, b) => a + Math.random() * (b - a);
const smooth = (u) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * (3 - 2 * u));

/*
 * s: salience. ttl: seconds a stimulus lasts (from its last refresh).
 * hab: what each new one leaves the next one worth. head: how much the head
 * joins (0 eyes only, 1 a full turn). engage: holds him, may make him think.
 */
export const KINDS = {
  pointer: { s: 0.5, ttl: 9, hab: 1, head: 1 },
  tap: { s: 0.8, ttl: 1.5, hab: 0.8, head: 0.7 },
  scroll: { s: 0.6, ttl: 0.8, hab: 0.65, head: 0.3 },
  section: { s: 0.55, ttl: 1.4, hab: 0.75, head: 0.5 },
  project: { s: 0.8, ttl: 8, hab: 0.8, head: 1, engage: true },
  field: { s: 0.85, ttl: 2.5, hab: 0.9, head: 1, engage: true },
  resume: { s: 0.95, ttl: 1.6, hab: 0.6, head: 1 },
  copy: { s: 0.7, ttl: 1.2, hab: 0.6, head: 0.6 },
};
const VIEWER = 0.3; // your baseline
const STICKY = 1.25; // the current focus's edge
const HAB_TAU = 25; // s
const COMMIT = { after: 120, over: 250 }; // ms: the head starts after the eyes, then comes round
const THINK = { p: 0.25, gap: 15000, dur: [400, 650] };
const GLANCE = { every: [2500, 7000], dur: [600, 1600], interest: 0.4 };
const BUDGET = { max: 3, refill: 40000, watch: 10000 };
const DROWSY = { level: 0.85, rise: 6, fall: 0.25, droop: [3500, 6000], look: -7 };
const ASLEEP_LOOK = -12;
const PENDING = 1500; // ms an act waits for him to be on screen
// A returning visitor. The device remembers when it last had the site open
// (localStorage; nothing leaves it); away longer than `gap` is a new visit,
// and he nods, once a session, a beat after he is first on screen.
const VISIT = { key: 'portfolio-last-seen', gap: 30 * 60e3, forget: 180 * 864e5, after: 3400 };
const TIRED = { first: 0.3, second: 0.62, up: 0.84, depth: 8 }; // shares of the act; degrees
const NOD = { depth: 9, down: 0.28, hold: 0.14, lid: 0.35 }; // degrees; shares of the act
// Clicks on him: each within `window` of the last counts up (a startle, then
// a sharper one); the third and he has had enough, and turns away (the
// sulk) until near its end, when he comes round to see if you're still there.
const ANNOY = { window: 12000, sulk: { yaw: 21, pitch: -3, back: 0.84 } };
// The delight budget (plan "Character in every section", 2026-12-14; from
// Rauno's 90/10, NN/g on delight that sours with repetition, and the Clippy
// post-mortems: it interrupted, never learned, was hard to turn off). A gag
// nobody asked for waits for the visit to settle (`quiet` ms after the page
// loads), comes at most once every `every` ms, never while a field has
// focus; each gag once a visit; at most `bubbles` bubbles a visit, asked
// for or not. Kept for the visit (sessionStorage), so a reload doesn't
// start it over.
const DELIGHT = { quiet: 5000, every: 90000, bubbles: 3, key: 'portfolio-delight' };

/*
 * Acts. cost: tokens. cooldown: ms. once: a sessionStorage key. own: played
 * by the brain itself through gaze and blinks (any renderer can show it);
 * otherwise only a slot that lists it in `acts` can.
 */
export const ACTS = {
  welcome: { own: true, cost: 1, cooldown: 60000, dur: 1400, blink: 2 },
  wake: { own: true, cost: 0, dur: 1200, blink: 2 },
  wave: { cost: 1, once: 'hero-alive-waved' },
  startle: { cost: 0, cooldown: 2600 },
  nod: { own: true, cost: 1, cooldown: 20000, dur: 1300, once: 'hero-nodded' },
  sulk: { own: true, cost: 0, dur: 6500, blink: 1 },
  tired: { own: true, cost: 0, dur: 4200, blink: 2 },
  celebrate: { cost: 1, cooldown: 30000, dur: 1600 },
  concern: { cost: 1, cooldown: 20000, dur: 1200 },
};

const once = {
  has: (k) => {
    try {
      return sessionStorage.getItem(k) === '1';
    } catch {
      return false;
    }
  },
  set: (k) => {
    try {
      sessionStorage.setItem(k, '1');
    } catch {
      /* private mode: it may repeat after a reload; harmless */
    }
  },
};

class Brain {
  constructor() {
    this.stimuli = new Map();
    this.hab = {};
    this.habAt = performance.now();
    this.focus = 'viewer';
    this.focusAt = 0;
    this.think = null;
    this.lastThink = -1e9;
    this.glance = null;
    this.nextGlance = 0;
    this.pointerAt = 0;

    this.drowsy = 0;
    this.drowsyGoal = 0;
    this.asleep = false;
    this.dozedAt = 0;
    this.droop = 0;
    this.droopFor = rnd(...DROWSY.droop);

    this.act = null; // { name, t0, dur }
    this.pending = null; // { name, until }
    this.cool = {};
    this.tokens = BUDGET.max;
    this.ignored = 0;
    this.refillAt = 0;
    this.watch = 0;
    this.engagedAt = -1e9;
    this.pokes = [];
    this.annoy = 0;
    this.annoyAt = -1e9;
    this.sulkSide = 1;
    this.returning = visit();
    this.firstSeen = 0;
    this.actLid = 0;

    this.t = 0;
    this.seen = -1e9;
    this.out = {
      state: 'idle',
      act: null, // the act playing
      actT: 0, // ms into it
      cue: null, // an act that starts this frame (one frame only)
      look: null, // null: you. {x, y}: a viewport point. {yaw, pitch}: degrees off you (+ right / up)
      kind: 'viewer',
      head: 1,
      lid: 0, // the lids' floor: drowsy droop, 1 asleep
      blink: 0, // start a blink this frame: 1 single, 2 double
      blinkEvery: 1, // scales the time between blinks
      notice: false,
      drowsy: 0,
    };
    this._listen();
  }

  // ------------------------------------------------------------ stimuli
  /** Something to look at. `at`: an Element, {x, y} (viewport px), {yaw,
   * pitch}, 'pointer', or a function returning one. The same key again
   * refreshes it without counting as new. It lasts its kind's ttl at most,
   * so a lost "it's over" can't leave him staring. */
  stimulus(key, kind, at) {
    const K = KINDS[kind];
    const now = performance.now();
    this._recover(now);
    const old = this.stimuli.get(key);
    const h = old ? old.h : (this.hab[kind] ?? 1);
    if (!old) this.hab[kind] = h * K.hab;
    this.stimuli.set(key, { key, kind, at, h, end: now + K.ttl * 1000, score: 0 });
  }

  /** It's over (a hover ends, a field blurs): fade it after `linger` ms. */
  release(key, linger = 0) {
    const st = this.stimuli.get(key);
    if (!st) return;
    st.end = Math.min(st.end, performance.now() + linger + this._fade(st.kind));
  }

  _fade(kind) {
    return Math.min(500, 0.4 * KINDS[kind].ttl * 1000);
  }

  _recover(now) {
    const k = 1 - Math.exp(-(now - this.habAt) / 1000 / HAB_TAU);
    this.habAt = now;
    for (const kind in this.hab) this.hab[kind] += (1 - this.hab[kind]) * k;
  }

  _resolve(at) {
    if (typeof at === 'function') at = at();
    if (!at) return null;
    if (at === 'pointer') return { x: page.pointer.x, y: page.pointer.y };
    if (at instanceof Element) {
      const r = at.getBoundingClientRect();
      return r.width || r.height ? { x: r.left + r.width / 2, y: r.top + r.height / 2 } : null;
    }
    return at;
  }

  // ------------------------------------------------------- idle and sleep
  doze() {
    if (this.asleep) return;
    this.drowsyGoal = DROWSY.level;
    this.dozedAt = performance.now();
  }

  sleep() {
    this.asleep = true;
    this.drowsyGoal = 1;
    this.dozedAt = performance.now();
  }

  _wake(now) {
    const was = this.asleep;
    this.asleep = false;
    this.drowsyGoal = 0;
    this.droop = 0;
    // Caught napping: the lids snap open, and he looks straight at you.
    if (was) {
      this.drowsy = 0;
      this._start('wake', now);
    } else if (this.drowsy > 0.2) {
      this.out.blink = 1;
    }
  }

  // --------------------------------------------------------------- acts
  /** A renderer asks to play an act of its own (the wave). True: play it. */
  request(name, now = performance.now()) {
    const A = ACTS[name];
    if (!A || this.asleep || this.drowsy > 0.2 || this.act) return false;
    if (A.once && once.has(A.once)) return false;
    if (now < (this.cool[name] ?? 0)) return false;
    if (this.tokens < (A.cost ?? 0)) return false;
    this._spend(name, now);
    return true;
  }

  /**
   * The visitor clicked him (clicking is a response too). 0: nothing (too
   * soon, or he's sulking); 1: a startle; 2: a sharper one; 3: that's
   * enough, he turns away (the sulk, his own act; no clip).
   */
  poke(now = performance.now()) {
    this.engage(now);
    this.pokes.push(now);
    if (this.pokes.length > 20) this.pokes.shift();
    if (this.act?.name === 'sulk' || now < (this.cool.startle ?? 0)) return 0;
    this.annoy = now - this.annoyAt < ANNOY.window ? this.annoy + 1 : 1;
    this.annoyAt = now;
    if (this.annoy >= 3) {
      this.annoy = 0;
      this.sulkSide = Math.random() < 0.5 ? -1 : 1;
      this.glance = null;
      this._start('sulk', now);
      return 3;
    }
    this.cool.startle = now + ACTS.startle.cooldown;
    return this.annoy;
  }

  /** A renderer's clip is playing (he's reacting; attention waits). */
  acting(name, seconds, now = performance.now()) {
    this.act = { name, t0: now, dur: seconds * 1000 };
  }

  /** The pointer is over him: he's being noticed back. */
  engage(now = performance.now()) {
    if (now - this.engagedAt < 1500) return;
    this.engagedAt = now;
    if (this.watch) {
      this.watch = 0;
      this.ignored = Math.max(0, this.ignored - 1);
    }
  }

  /** Queue an act of the brain's (welcome) or a slot's (nod) for when he's on screen. */
  queue(name) {
    this.pending = { name, until: performance.now() + PENDING };
  }

  _spend(name, now) {
    const A = ACTS[name];
    if (A.cost) {
      this.tokens -= A.cost;
      if (!this.refillAt) this.refillAt = now + this._refillEvery();
      this.watch = now + BUDGET.watch;
    }
    if (A.cooldown) this.cool[name] = now + A.cooldown;
    if (A.once) once.set(A.once);
  }

  _start(name, now) {
    const A = ACTS[name];
    this.act = { name, t0: now, dur: A.dur ?? 1000 };
    this.out.cue = name;
    if (A.blink) this.out.blink = A.blink;
    this.glance = null;
  }

  _refillEvery() {
    return BUDGET.refill * (1 + 0.5 * this.ignored);
  }

  _budget(now) {
    if (this.watch && now > this.watch) {
      this.watch = 0;
      this.ignored = Math.min(2, this.ignored + 1);
    }
    const cap = BUDGET.max - this.ignored;
    if (this.tokens > cap) this.tokens = cap;
    if (this.tokens < cap && this.refillAt && now >= this.refillAt) {
      this.tokens += 1;
      this.refillAt = this.tokens < cap ? now + this._refillEvery() : 0;
    } else if (this.tokens < cap && !this.refillAt) {
      this.refillAt = now + this._refillEvery();
    }
  }

  // -------------------------------------------------------------- frame
  /**
   * What to do now. Called by the renderer showing him, every frame it
   * draws; asking is also how the brain knows he's on screen. `slot`:
   * { id, acts?: names it can play, interests?: () => Elements worth an
   * idle glance }. Returns the same object each time: read, don't keep.
   */
  frame(now, slot = {}) {
    const o = this.out;
    if (now === this.t) return o;
    const dt = this.t ? Math.max(0, now - this.t) : 16;
    this.t = now;
    this.seen = now;
    this.firstSeen ||= now;
    o.blink = 0;
    o.cue = null;
    o.notice = false;
    this._recover(now);
    this._budget(now);

    // The cursor counts while it moves and a while after (touch has taps).
    const p = page.pointer;
    if (p.at > this.pointerAt && !p.touch) {
      this.pointerAt = p.at;
      this.stimulus('pointer', 'pointer', 'pointer');
      this.stimuli.get('pointer').end = p.at + KINDS.pointer.ttl * 1000;
    }

    // Idle, drowsy, asleep. Any input since he dozed off wakes him.
    if ((this.drowsyGoal > 0 || this.asleep) && page.input > this.dozedAt) this._wake(now);
    const tau = this.drowsyGoal > this.drowsy ? DROWSY.rise : DROWSY.fall;
    this.drowsy += (this.drowsyGoal - this.drowsy) * (1 - Math.exp(-dt / 1000 / tau));
    if (!this.drowsyGoal && this.drowsy < 0.005) this.drowsy = 0;
    o.drowsy = this.drowsy;

    // A returning visitor: the nod, once, a beat after he's first seen.
    if (this.returning && !this.act && now - this.firstSeen > VISIT.after) {
      if (once.has(ACTS.nod.once)) this.returning = false;
      else if (this.request('nod', now)) {
        this.returning = false;
        this._start('nod', now);
      }
    }

    // An act waiting for him to be seen.
    if (this.pending) {
      const { name, until } = this.pending;
      const A = ACTS[name];
      const able = A.own || slot.acts?.includes(name);
      if (now > until) this.pending = null;
      else if (able && !this.act && !this.asleep && now >= (this.cool[name] ?? 0) && this.tokens >= (A.cost ?? 0)) {
        this.pending = null;
        this._spend(name, now);
        this._start(name, now);
      }
    }
    if (this.act && now > this.act.t0 + this.act.dur) this.act = null;
    o.act = this.act?.name ?? null;
    o.actT = this.act ? now - this.act.t0 : 0;

    // Attention.
    let best = null;
    let top = VIEWER * (this.focus === 'viewer' ? STICKY : 1);
    for (const st of this.stimuli.values()) {
      if (now >= st.end) {
        this.stimuli.delete(st.key);
        continue;
      }
      const fade = smooth((st.end - now) / this._fade(st.kind));
      st.score = KINDS[st.kind].s * st.h * fade * (st.key === this.focus ? STICKY : 1);
      if (st.score > top) {
        best = st;
        top = st.score;
      }
    }
    const key = best ? best.key : 'viewer';
    if (key !== this.focus) {
      this.focus = key;
      this.focusAt = now;
      o.notice = true;
      this.think = null;
      if (best && KINDS[best.kind].engage && now - this.lastThink > THINK.gap && Math.random() < THINK.p) {
        const side = Math.random() < 0.5 ? -1 : 1;
        this.think = { until: now + rnd(...THINK.dur), at: { yaw: side * rnd(9, 14), pitch: rnd(6, 10) } };
        this.lastThink = now;
      }
      this.glance = null;
      this.nextGlance = now + rnd(...GLANCE.every);
    }
    const commit = smooth((now - this.focusAt - COMMIT.after) / COMMIT.over);

    if (this.act) {
      // He's doing something: he does it to you (or, sulking, away from you).
      o.look = this._actLook(now);
      o.kind = this.act.name === 'sulk' ? 'sulk' : 'viewer';
      o.head = 1;
    } else if (this.asleep) {
      o.look = { yaw: 0, pitch: ASLEEP_LOOK * this.drowsy };
      o.kind = 'asleep';
      o.head = 1;
    } else if (this.think && now < this.think.until) {
      o.look = this.think.at;
      o.kind = 'think';
      o.head = 0.35;
    } else if (best) {
      o.look = this._resolve(best.at);
      o.kind = best.kind;
      o.head = KINDS[best.kind].head * commit;
    } else if (this.drowsy > 0.05) {
      o.look = { yaw: 0, pitch: DROWSY.look * this.drowsy };
      o.kind = 'drowsy';
      o.head = 1;
    } else {
      // You, with a glance away now and then: sometimes at something the
      // slot offers (the title beside him), as if reading over your shoulder.
      if (!this.glance && now > this.nextGlance) {
        const els = slot.interests?.().filter(Boolean) ?? [];
        const at =
          els.length && Math.random() < GLANCE.interest
            ? els[Math.floor(Math.random() * els.length)]
            : { yaw: (Math.random() < 0.5 ? -1 : 1) * rnd(5, 13), pitch: rnd(-6, 4) };
        this.glance = { at, until: now + rnd(...GLANCE.dur) };
      }
      if (this.glance && now > this.glance.until) {
        this.glance = null;
        this.nextGlance = now + rnd(...GLANCE.every);
      }
      o.look = this.glance ? this._resolve(this.glance.at) : null;
      o.kind = this.glance ? 'glance' : 'viewer';
      o.head = this.glance ? 0.4 : 1;
    }

    // Lids: heavy while drowsy, sinking and jerking back open as he fights
    // it; shut once asleep.
    if (this.act && this.actLid) {
      o.lid = this.actLid;
    } else if (this.asleep) {
      o.lid = Math.max(this.drowsy, 0.6);
    } else if (this.drowsy > 0.02) {
      this.droop += Math.min(dt, 100) / this.droopFor;
      if (this.droop >= 1) {
        this.droop = 0;
        this.droopFor = rnd(...DROWSY.droop);
        o.blink = o.blink || 1;
      }
      o.lid = this.drowsy * (0.25 + 0.75 * smooth(this.droop));
    } else {
      o.lid = 0;
    }
    o.blinkEvery = this.asleep ? Infinity : this.drowsy > 0.2 ? 0.8 : best ? 1.3 : 1;
    o.state = this.act ? 'reacting' : this.asleep ? 'asleep' : best || o.kind === 'think' ? 'attending' : 'idle';
    return o;
  }

  /** Where an act of his own has him look (null: at you); sets actLid. */
  _actLook(now) {
    const { name, t0, dur } = this.act;
    const u = Math.min(1, (now - t0) / dur);
    this.actLid = 0;
    if (name === 'nod') {
      // Down quickly, a beat, up again slower: a nod, not a bow; the lids
      // soften at the bottom of it.
      const { down, hold } = NOD;
      const d = u < down ? smooth(u / down) : u < down + hold ? 1 : 1 - smooth((u - down - hold) / (1 - down - hold));
      this.actLid = NOD.lid * d;
      return { yaw: 0, pitch: -NOD.depth * d };
    }
    if (name === 'tired') {
      // The lids sink and catch themselves, then go all the way; the head
      // follows them down, and he comes to with a start.
      const { first, second, up } = TIRED;
      const one = u < first ? 0.6 * Math.sin((Math.PI * u) / first) : 0;
      const two = u > first && u < up ? smooth((u - first) / (second - first)) : u >= up ? 1 - smooth((u - up) / 0.07) : 0;
      this.actLid = Math.max(one, two);
      return { yaw: 0, pitch: -TIRED.depth * Math.max(0.5 * one, two) };
    }
    if (name === 'sulk') {
      const S = ANNOY.sulk;
      const away = u < S.back ? smooth(u / 0.07) : 1 - smooth((u - S.back) / (1 - S.back));
      this.actLid = 0.22 * away;
      return { yaw: this.sulkSide * S.yaw * away, pitch: S.pitch * away };
    }
    return null;
  }

  // ------------------------------------------------------------ delight
  /**
   * May he do a little thing now (a gag, a bubble)? key: the gag. asked:
   * the visitor set it off (a right-click on him, the Konami code): no
   * waiting, no spacing. repeat: an asked gag that may come again this
   * visit (the caller makes each repeat shorter). bubble: it shows one.
   * typing: it may come while a field has focus (Contact's watch of the
   * form). Returns 0 (not now) or which time this is (1: the first).
   * A yes is counted.
   */
  delight(key, o = {}) {
    if (!this.mayDelight(key, o)) return 0;
    const { asked = false, bubble = false } = o;
    const d = this._delight();
    const n = d.keys[key] ?? 0;
    if (!asked) d.last = Date.now();
    d.keys[key] = n + 1;
    if (bubble) d.bubbles += 1;
    try {
      sessionStorage.setItem(DELIGHT.key, JSON.stringify(d));
    } catch {
      /* private mode: kept for this page only */
    }
    return n + 1;
  }

  /** The same question, with nothing counted (he is getting ready for one). */
  mayDelight(key, { asked = false, repeat = false, bubble = false, typing = false } = {}) {
    const d = this._delight();
    if (d.keys[key] && !(asked && repeat)) return false;
    if (bubble && d.bubbles >= DELIGHT.bubbles) return false;
    if (asked) return true;
    return performance.now() >= DELIGHT.quiet && Date.now() - d.last >= DELIGHT.every && (!page.field || typing);
  }

  _delight() {
    if (!this._d) {
      try {
        this._d = JSON.parse(sessionStorage.getItem(DELIGHT.key));
      } catch {
        this._d = null;
      }
      this._d ||= { keys: {}, bubbles: 0, last: 0 };
    }
    return this._d;
  }

  /** Is he on screen (has a renderer asked in the last moment)? */
  get onScreen() {
    return performance.now() - this.seen < 300;
  }

  /** A snapshot for the ?brain panel. */
  inspect() {
    const o = this.out;
    return {
      ...o,
      focus: this.focus,
      tokens: this.tokens,
      cap: BUDGET.max - this.ignored,
      ignored: this.ignored,
      watching: this.watch ? Math.max(0, this.watch - performance.now()) : 0,
      hab: Object.fromEntries(Object.keys(KINDS).map((k) => [k, this.hab[k] ?? 1])),
      stimuli: [...this.stimuli.values()].map((s) => ({ key: s.key, kind: s.kind, score: s.score })),
      pokes: this.pokes.length,
      onScreen: this.onScreen,
      pending: this.pending?.name ?? null,
      annoy: this.annoy,
      returning: this.returning,
      delight: this._delight(),
    };
  }

  _listen() {
    on('pointer:down', (d) => d.touch && this.stimulus('tap', 'tap', { x: d.x, y: d.y }));
    on('pointer:leave', () => this.release('pointer', 300));
    on('scroll:burst', ({ dir }) => this.stimulus('scroll', 'scroll', { yaw: 0, pitch: dir > 0 ? -9 : 7 }));
    on('section:enter', ({ id }) => {
      const el = document.getElementById(id);
      if (el) this.stimulus(`section:${id}`, 'section', el.querySelector('h1, h2') ?? el);
    });
    on('project:hover', ({ id, el }) => this.stimulus(`project:${id}`, 'project', el));
    on('project:leave', ({ id }) => this.release(`project:${id}`, 350));
    on('field:focus', ({ name, el }) => this.stimulus(`field:${name}`, 'field', el));
    on('field:typing', ({ name, el }) => this.stimulus(`field:${name}`, 'field', el));
    on('field:blur', ({ name }) => this.release(`field:${name}`, 200));
    on('resume:click', ({ el }) => this.stimulus('resume', 'resume', el));
    on('copy:email', () => this.stimulus('copy', 'copy', document.querySelector('#copy-email')));
    on('idle:start', () => this.doze());
    on('idle:long', () => this.sleep());
    on('tab:return', ({ away }) => away >= 10000 && this.queue('welcome'));
    on('form:sent', () => this.queue('celebrate'));
    on('form:failed', () => this.queue('concern'));
  }
}

/**
 * Was the site open on this device before, and long enough ago to count as
 * a new visit? Remembers now, and again whenever the page is left, so the
 * gap is time away, not time since the last load.
 */
function visit() {
  const mark = () => {
    try {
      localStorage.setItem(VISIT.key, String(Date.now()));
    } catch {
      /* storage off: no memory, no nod */
    }
  };
  let last = 0;
  try {
    last = Number(localStorage.getItem(VISIT.key)) || 0;
  } catch {
    return false;
  }
  mark();
  addEventListener('pagehide', mark);
  document.addEventListener('visibilitychange', () => document.hidden && mark());
  const away = Date.now() - last;
  return last > 0 && away > VISIT.gap && away < VISIT.forget;
}

/** The one brain. */
export const brain = new Brain();
