/**
 * The body's life while he stands there: additive rotations (XYZ Euler
 * degrees, Blender bone axes) layered over whatever pose he's in.
 *
 *  - Breathing, ~15 a minute, each breath a little different: the chest
 *    lifts first, the shoulders follow, the head counters so it stays level
 *    (the cascade an animator keys by hand; inhale ~40% of the cycle, the
 *    exhale easing out).
 *  - Weight shift every 4-8 s: the hips roll toward the standing leg, the
 *    spine and chest counter so the head stays over the feet, the thighs
 *    counter so the legs stay planted, the free knee softens.
 *  - Sway: slow, non-repeating drift in the trunk and head (never still).
 *  - The arms hang: they lag the trunk's roll and swing back a little past
 *    it (an underdamped spring: follow-through).
 *
 * Axes, from the rig (rig.py) and the signed-off clips: upright bones turn
 * about Y, pitch about X (+X tips forward), roll about Z (forward); the
 * clavicles lift with +Z on the left and -Z on the right.
 */
import { Spring, drift } from './springs.js';

const rnd = (a, b) => a + Math.random() * (b - a);

export class Idle {
  constructor({ scale = 1 } = {}) {
    this.scale = scale;
    this.t = 0;
    this.phase = Math.random();
    this.period = rnd(3.7, 4.5);
    this.lift = new Spring(2.2, 1, 0); // shoulders after the chest
    this.level = new Spring(1.4, 1, 0); // the head's counter, later still
    this.weight = new Spring(0.2, 1, 0);
    this.wTarget = 0;
    this.nextShift = rnd(1.5, 4);
    this.armL = new Spring(0.7, 0.45, 0);
    this.armR = new Spring(0.7, 0.45, 0);
    this.out = {};
  }

  _breath() {
    const p = this.phase;
    const IN = 0.42;
    if (p < IN) return 0.5 - 0.5 * Math.cos((Math.PI * p) / IN);
    const u = (p - IN) / (1 - IN);
    return 0.5 + 0.5 * Math.cos(Math.PI * Math.pow(u, 0.8));
  }

  update(dt) {
    const s = this.scale;
    this.t += dt;
    const t = this.t;

    this.phase += dt / this.period;
    if (this.phase >= 1) {
      this.phase -= 1;
      this.period = rnd(3.6, 4.8);
    }
    const b = this._breath();
    const sh = this.lift.update(dt, b);
    const lv = this.level.update(dt, b);

    this.nextShift -= dt;
    if (this.nextShift <= 0) {
      this.nextShift = rnd(4, 8);
      const side = this.wTarget > 0.2 ? -1 : this.wTarget < -0.2 ? 1 : Math.random() < 0.5 ? -1 : 1;
      this.wTarget = Math.random() < 0.2 ? 0 : side * rnd(0.55, 1);
    }
    const w = this.weight.update(dt, this.wTarget);

    const sw = (f, seed, a) => a * drift(t * f, seed);
    const hipsZ = 1.3 * w;
    const spineZ = -0.75 * w + sw(0.12, 1, 0.25);
    const chestZ = -0.4 * w + sw(0.1, 2, 0.15);
    const trunkRoll = hipsZ + spineZ + chestZ;
    const aL = this.armL.update(dt, -0.7 * trunkRoll);
    const aR = this.armR.update(dt, -0.7 * trunkRoll);
    const freeL = Math.max(0, w);
    const freeR = Math.max(0, -w);

    const o = this.out;
    o.hips = [0, 0.6 * w, hipsZ];
    o.spine = [-0.25 * b + sw(0.13, 3, 0.25), sw(0.09, 4, 0.2), spineZ];
    o.chest = [-0.7 * b + sw(0.11, 5, 0.15), sw(0.1, 6, 0.35), chestZ];
    o.neck = [0.4 * lv, 0, -0.1 * w];
    o.head = [0.3 * lv + sw(0.15, 7, 0.3), sw(0.12, 8, 0.25), sw(0.17, 9, 0.45)];
    o['clavicle.L'] = [0, 0, 0.65 * sh];
    o['clavicle.R'] = [0, 0, -0.65 * sh];
    o['upper_arm.L'] = [sw(0.08, 10, 0.4), 0, aL];
    o['upper_arm.R'] = [sw(0.08, 11, 0.4), 0, aR];
    o['thigh.L'] = [1.0 * freeL, 0, -hipsZ];
    o['thigh.R'] = [1.0 * freeR, 0, -hipsZ];
    o['shin.L'] = [-2.0 * freeL, 0, 0];
    o['shin.R'] = [-2.0 * freeR, 0, 0];
    o['foot.L'] = [1.0 * freeL, 0, 0];
    o['foot.R'] = [1.0 * freeR, 0, 0];
    if (s !== 1) for (const k in o) o[k] = o[k].map((x) => x * s);
    return o;
  }
}
