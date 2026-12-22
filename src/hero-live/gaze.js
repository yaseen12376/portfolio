/**
 * Where he looks and when he blinks, after how people do it.
 *
 * Gaze (angles in degrees, [yaw, pitch], measured from looking at the
 * viewer; + is toward screen right / up):
 *  - The eyes move in saccades: a jump with a minimum-jerk profile whose
 *    duration follows the main sequence, D = 21 ms + 2.2 ms/deg (a little
 *    slower here so it reads at 60 fps), launched after a reaction latency
 *    of 120-200 ms once the target is off the fovea.
 *  - A moving target is followed by smooth pursuit (gain ~0.9, at most
 *    ~30 deg/s); the error pursuit leaves builds up and catch-up saccades
 *    close it (Wikipedia "Smooth pursuit"; de Brouwer et al. on catch-up
 *    saccades).
 *  - The head takes part of the shift, more of a big one than a small one,
 *    and never so little that the eyes would leave their range (Andrist,
 *    Pejsa, Mutlu & Gleicher 2012, "A Head-Eye Coordination Model for
 *    Animating Gaze Shifts of Virtual Characters"). It aims where the eyes
 *    are going, so it starts with the saccade and arrives after it; the
 *    eyes, aimed at the point itself every frame, counter-rotate as it
 *    comes round (the vestibulo-ocular reflex).
 *
 * Blinks: every 2-6 s (people blink ~15-20 times a minute, fewer while
 * attending), closing in ~80 ms and opening in ~170 ms; a big gaze shift
 * often brings one (gaze-evoked blinks), and now and then a double.
 */
import { minJerk, clamp, drift } from './springs.js';

const rnd = (a, b) => a + Math.random() * (b - a);
const smooth01 = (a, b, x) => {
  const t = clamp((x - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};

export class Gaze {
  constructor(opts = {}) {
    this.o = {
      headShare: [0.55, 0.35], // of a big shift, yaw / pitch
      headMax: [30, 16],
      eyeMax: [30, 20],
      slow: 1.25, // saccades this much slower than real
      ...opts,
    };
    this.g = [0, 0];
    this.sac = null;
    this.since = 1;
    this.wait = 0;
    this.lat = rnd(0.12, 0.2);
    this.tv = [0, 0];
    this.tp = null;
    this.head = [0, 0];
    this.headScale = 1;
    this.launched = 0; // amplitude of a saccade launched this frame
  }

  reset() {
    this.g = [0, 0];
    this.sac = null;
    this.tv = [0, 0];
    this.tp = null;
    this.head = [0, 0];
  }

  /** T: target [yaw, pitch]. Returns { gaze, head } (head: the goal the
   * body's springs chase). */
  update(dt, T) {
    const o = this.o;
    this.launched = 0;
    if (this.tp) {
      const k = 1 - Math.exp(-dt / 0.08);
      for (let i = 0; i < 2; i++) this.tv[i] += ((T[i] - this.tp[i]) / dt - this.tv[i]) * k;
    }
    this.tp = [T[0], T[1]];
    this.since += dt;
    const sp = Math.hypot(this.tv[0], this.tv[1]);

    if (this.sac) {
      const s = this.sac;
      s.t += dt;
      const u = minJerk(s.t / s.dur);
      this.g = [s.from[0] + (s.to[0] - s.from[0]) * u, s.from[1] + (s.to[1] - s.from[1]) * u];
      if (s.t >= s.dur) {
        this.sac = null;
        this.since = 0;
        this.wait = 0;
        this.lat = rnd(0.12, 0.2);
      }
    } else {
      if (sp > 3) {
        // Smooth pursuit: follow the target's motion, not its position.
        let vx = this.tv[0] * 0.9;
        let vy = this.tv[1] * 0.9;
        const v = Math.hypot(vx, vy);
        if (v > 30) {
          vx *= 30 / v;
          vy *= 30 / v;
        }
        this.g[0] += vx * dt;
        this.g[1] += vy * dt;
      }
      const ex = T[0] - this.g[0];
      const ey = T[1] - this.g[1];
      const err = Math.hypot(ex, ey);
      const thr = sp > 3 ? 2.2 : 0.9;
      if (err > thr) {
        this.wait += dt;
        if (this.wait >= this.lat && this.since > 0.09) this._launch(T);
      } else {
        this.wait = 0;
        // Fixation: the eyes settle the last fraction of a degree.
        const k = 1 - Math.exp(-dt * 6);
        this.g[0] += ex * k;
        this.g[1] += ey * k;
      }
    }

    // The head aims where the eyes are going: a share of the shift that
    // grows with its size, and at least enough to keep the eyes in range.
    // headScale (0-1): how much the head may join, from whoever drives him
    // (the site's behaviour layer: eyes only for a glance, all for a look).
    const aim = this.sac ? this.sac.to : this.g;
    for (let i = 0; i < 2; i++) {
      const a = aim[i];
      const share = o.headShare[i] * this.headScale * smooth01(2, 14, Math.abs(a));
      let h = a * share;
      h = clamp(h, a - o.eyeMax[i], a + o.eyeMax[i]);
      this.head[i] = clamp(h, -o.headMax[i], o.headMax[i]);
    }
    return { gaze: this.g, head: this.head };
  }

  _launch(T) {
    const o = this.o;
    // Aim where the target will be when the eyes land.
    let to = [T[0], T[1]];
    for (let it = 0; it < 2; it++) {
      const A = Math.hypot(to[0] - this.g[0], to[1] - this.g[1]);
      const dur = ((21 + 2.2 * A) / 1000) * o.slow;
      to = [T[0] + this.tv[0] * dur, T[1] + this.tv[1] * dur];
    }
    const lim = [o.headMax[0] + o.eyeMax[0], o.headMax[1] + o.eyeMax[1]];
    to = [clamp(to[0], -lim[0], lim[0]), clamp(to[1], -lim[1], lim[1])];
    const A = Math.hypot(to[0] - this.g[0], to[1] - this.g[1]);
    const dur = Math.max(0.035, ((21 + 2.2 * A) / 1000) * o.slow);
    this.sac = { from: [this.g[0], this.g[1]], to, t: 0, dur };
    this.launched = A;
  }
}

export class Blinker {
  constructor() {
    this.t = -1;
    this.next = rnd(1.2, 3.5);
    this.queue = 0;
    this.every = 1; // scales the gap between blinks (Infinity: none)
    this.close = 0.08;
    this.hold = 0.03;
    this.open = 0.17;
  }

  /** Ask for a blink soon (a big gaze shift, a startle). */
  trigger(p = 1) {
    if (this.t < 0 && Math.random() < p) this.next = Math.min(this.next, rnd(0, 0.04));
  }

  update(dt) {
    if (this.t < 0) {
      this.next -= dt;
      if (this.next <= 0) {
        this.t = 0;
        this.next = rnd(2, 6) * this.every;
        if (Math.random() < 0.12) this.queue = 1; // a double blink
      }
      return 0;
    }
    this.t += dt;
    const { close, hold, open } = this;
    let v;
    if (this.t < close) {
      const u = this.t / close;
      v = u * u; // accelerating shut
    } else if (this.t < close + hold) {
      v = 1;
    } else if (this.t < close + hold + open) {
      const u = (this.t - close - hold) / open;
      v = (1 - u) * (1 - u) * (1 + 0.6 * u); // quick to start, easing into open, as lids do
    } else {
      this.t = -1;
      v = 0;
      if (this.queue) {
        this.queue = 0;
        this.next = rnd(0.08, 0.14);
      }
    }
    return clamp(v, 0, 1);
  }
}

/**
 * What he attends to: the pointer while it's moving or has moved lately
 * (he keeps looking where it stopped), otherwise you: the camera, with a
 * glance away now and then (a few degrees, held about a second).
 * Returns the target as [yaw, pitch] degrees off the camera.
 */
export class Attention {
  constructor() {
    this.pointer = null; // [yaw, pitch]
    this.lastMove = -1e9;
    this.glance = null;
    this.nextGlance = rnd(2.5, 5);
    this.t = 0;
  }

  setPointer(T) {
    this.pointer = T;
    this.lastMove = this.t;
  }

  leave() {
    this.pointer = null;
  }

  update(dt, { patience = 5 } = {}) {
    this.t += dt;
    const following = this.pointer && this.t - this.lastMove < patience;
    if (following) {
      this.glance = null;
      this.nextGlance = rnd(2.5, 5);
      return this.pointer;
    }
    if (this.glance) {
      this.glance.left -= dt;
      if (this.glance.left <= 0) this.glance = null;
    } else {
      this.nextGlance -= dt;
      if (this.nextGlance <= 0) {
        const side = Math.random() < 0.5 ? -1 : 1;
        this.glance = { at: [side * rnd(5, 13), rnd(-6, 4)], left: rnd(0.6, 1.4) };
        this.nextGlance = rnd(3, 7);
      }
    }
    // Idle fixation isn't frozen: a slow drift of a fraction of a degree.
    const d = [0.35 * drift(this.t * 0.25, 3), 0.25 * drift(this.t * 0.25, 7)];
    const base = this.glance ? this.glance.at : [0, 0];
    return [base[0] + d[0], base[1] + d[1]];
  }
}
