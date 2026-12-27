/**
 * He feels the window move. Drag the browser window about and his head and
 * hair stay behind for a moment, swing past and settle, like a bobblehead
 * on a dashboard: each part is a mass on a spring that follows the window's
 * place on the desktop, the trunk stiffest, then the neck, the head, and
 * last the hair on the head. What shows is how far each is behind.
 *
 * The page isn't told when its window moves, but `screenX` and `screenY`
 * are live; the live face reads them each frame it draws (face.js), so this
 * costs nothing while he isn't on screen.
 *
 * Screen axes: x right, y down, in CSS px of the desktop.
 */
import { Spring } from './springs.js';

// bone, Hz, damping, and the most it rolls (sideways) and pitches (up and
// down), in degrees. The shares add up along the spine.
const BODY = [
  ['spine', 1.7, 0.55, 1.2, 0.6],
  ['chest', 1.5, 0.45, 2, 1],
  ['neck', 1.35, 0.32, 4, 3],
  ['head', 1.2, 0.24, 8, 6],
];
const ARMS = { f: 0.95, z: 0.22, roll: 9 }; // hanging: they swing like pendulums
const HAIR = { f: 2.1, z: 0.17, most: 0.3, soft: 70 }; // most: at the tips, in scalp radii
const SOFT = 120; // px behind at which a part has ~3/4 of its most
const STEP = 90; // px a frame at most: a window that jumps (snapped, maximised) is a jolt, not a throw
const REST = 0.02; // px: behind by less than this is at rest
// Shaken: this many turns back within `within` ms, each after `travel` px.
const SHAKE = { turns: 4, within: 1800, travel: 70 };
const JOLT = { speed: 1100, calm: 1.4 }; // px/s after this many s of calm: he blinks

const soft = (v, at) => Math.tanh(v / at);

/** A part's x and y on springs that follow the window. */
class Part {
  constructor(f, z) {
    this.s = [new Spring(f, z, 0), new Spring(f, z, 0)];
    this.lag = [0, 0]; // how far it is from where it belongs, px
  }

  follow(dt, at) {
    for (let i = 0; i < 2; i++) {
      const s = this.s[i];
      let d = s.update(dt, at[i]) - at[i];
      if (Math.abs(d) < REST && Math.abs(s.yd) < 1) {
        s.reset(at[i]);
        d = 0;
      }
      this.lag[i] = d;
    }
    return this.s.map((s) => s.y);
  }
}

export class Carry {
  constructor() {
    this.body = BODY.map(([bone, f, z, roll, pitch]) => ({ bone, roll, pitch, part: new Part(f, z) }));
    this.arms = new Part(ARMS.f, ARMS.z);
    this.hair = new Part(HAIR.f, HAIR.z);
    this.at = [0, 0]; // the window's travel since he appeared
    this.was = null; // its place last frame
    this.calm = 99; // s since it last moved fast
    this.turns = [];
    this.run = { dir: 0, px: 0 };
    this.out = { moving: false, jolt: false, shaken: false, add: {}, hair: [0, 0] };
  }

  /** x, y: the window's place now. Returns the rotations to add (degrees,
   * Blender bone axes), the hair's swing at its tips (scalp radii, screen
   * right and up), and whether this was a jolt, or a proper shake. */
  update(dt, x, y, now = performance.now()) {
    const o = this.out;
    const was = (this.was ??= [x, y]);
    const d = [x - was[0], y - was[1]].map((v) => Math.max(-STEP, Math.min(STEP, v)));
    was[0] = x;
    was[1] = y;
    this.at[0] += d[0];
    this.at[1] += d[1];

    const speed = dt > 0 ? Math.hypot(d[0], d[1]) / dt : 0;
    o.jolt = speed > JOLT.speed && this.calm > JOLT.calm;
    this.calm = speed > JOLT.speed ? 0 : this.calm + dt;
    o.shaken = this._shaken(d, now);

    o.moving = false;
    for (const b of this.body) {
      const at = b.part.follow(dt, this.at);
      const [lx, ly] = b.part.lag;
      if (lx || ly) o.moving = true;
      // Behind to the right: the top of him tips right (-Z). Low: he nods (+X).
      o.add[b.bone] = [b.pitch * soft(ly, SOFT), 0, -b.roll * soft(lx, SOFT)];
      this.head = at; // the last is the head
    }
    this.arms.follow(dt, this.at);
    const arm = ARMS.roll * soft(this.arms.lag[0], SOFT); // hands behind to the right: they swing right
    o.add['upper_arm.L'] = [0, 0, arm];
    o.add['upper_arm.R'] = [0, 0, arm];
    this.hair.follow(dt, this.head);
    o.hair[0] = HAIR.most * soft(this.hair.lag[0], HAIR.soft);
    o.hair[1] = -HAIR.most * soft(this.hair.lag[1], HAIR.soft);
    if (this.hair.lag[0] || this.hair.lag[1]) o.moving = true;
    return o;
  }

  /** Back and forth, several times, quickly: once each time it happens. */
  _shaken(d, now) {
    const along = Math.abs(d[0]) >= Math.abs(d[1]) ? d[0] : d[1];
    if (!along) return false;
    const dir = Math.sign(along);
    const r = this.run;
    if (dir === r.dir) {
      r.px += Math.abs(along);
      return false;
    }
    const far = r.px > SHAKE.travel;
    r.dir = dir;
    r.px = Math.abs(along);
    if (!far) return false;
    this.turns = this.turns.filter((t) => now - t < SHAKE.within);
    this.turns.push(now);
    if (this.turns.length < SHAKE.turns) return false;
    this.turns = [];
    return true;
  }
}
