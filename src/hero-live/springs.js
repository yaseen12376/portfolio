/**
 * Motion primitives for the live hero: everything he does is driven through
 * these, so nothing ever steps or snaps.
 *
 *   Spring    second-order dynamics (t3ssel8r, "Giving Personality to
 *             Procedural Animations using Math"): y follows a target x like
 *             a mass on a damped spring. f is the natural frequency in Hz
 *             (how fast it responds), z the damping (1 settles without
 *             overshoot, below 1 overshoots, above 1 lags softly), r the
 *             initial response (0 eases in, 1 leads immediately, below 0
 *             anticipates). Retargeting mid-move stays smooth: velocity is
 *             carried over, never reset.
 *   minJerk   the minimum-jerk profile (Flash and Hogan): how a hand or an
 *             eye moves point to point, the speed rising and falling smoothly.
 *   noise1    smooth 1D value noise for the small drifts a body never stops
 *             making.
 */

export class Spring {
  constructor(f = 1, z = 1, r = 0, x0 = 0) {
    this.set(f, z, r);
    this.xp = x0;
    this.y = x0;
    this.yd = 0;
  }

  set(f, z = this.z ?? 1, r = this.r ?? 0) {
    this.f = f;
    this.z = z;
    this.r = r;
    const w = 2 * Math.PI * f;
    this.k1 = z / (Math.PI * f);
    this.k2 = 1 / (w * w);
    this.k3 = (r * z) / w;
    return this;
  }

  /** Jump to x at rest (no motion). */
  reset(x) {
    this.xp = this.y = x;
    this.yd = 0;
    return this;
  }

  update(dt, x, xd) {
    if (!(dt > 0)) return this.y;
    if (xd === undefined) {
      xd = (x - this.xp) / dt;
      this.xp = x;
    }
    // Clamp k2 so a long frame (a tab coming back) can't blow it up.
    const k2 = Math.max(this.k2, (dt * dt) / 2 + (dt * this.k1) / 2, dt * this.k1);
    this.y += dt * this.yd;
    this.yd += (dt * (x + this.k3 * xd - this.y - this.k1 * this.yd)) / k2;
    return this.y;
  }
}

/** Minimum-jerk position at t in [0, 1]. */
export const minJerk = (t) => {
  const u = Math.min(1, Math.max(0, t));
  return u * u * u * (10 + u * (-15 + 6 * u));
};

/** Smooth value noise in about [-1, 1]; seed picks an independent track. */
export function noise1(x, seed = 0) {
  const i = Math.floor(x);
  const f = x - i;
  const h = (n) => {
    const s = Math.sin((n + seed * 157.31) * 127.1) * 43758.5453;
    return (s - Math.floor(s)) * 2 - 1;
  };
  const u = f * f * (3 - 2 * f);
  return h(i) * (1 - u) + h(i + 1) * u;
}

/** Two octaves of noise1, for drift that doesn't look periodic. */
export const drift = (t, seed) => 0.7 * noise1(t, seed) + 0.3 * noise1(t * 2.3, seed + 11);

export const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export const DEG = Math.PI / 180;
