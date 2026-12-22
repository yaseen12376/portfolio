/**
 * Even frame pacing for the live hero. Motion reads smooth when every frame
 * is the same length; a rate wandering between 40 and 60 judders more than a
 * steady 30. So: run at the display's 60, and if frames keep coming late
 * (the GPU can't hold it), drop to an even 30, a frame every other refresh,
 * and stay there. Motion advances by whole frame intervals of real time, so
 * a rare missed frame doesn't slow him down.
 *
 *   const pacer = new Pacer();
 *   function loop(now) {
 *     const dt = pacer.tick(now);
 *     if (dt) { hero.update(dt); render(); }
 *     requestAnimationFrame(loop);
 *   }
 */
export class Pacer {
  constructor({ fps = 60, floor = 30, window = 2, lateShare = 0.1 } = {}) {
    this.fps = fps;
    this.floor = floor;
    this.window = window; // s of frames judged at a time
    this.lateShare = lateShare; // late frames that drop the rate
    this.last = null;
    this.frames = 0;
    this.late = 0;
    this.judged = 0;
  }

  get interval() {
    return 1000 / this.fps;
  }

  /** On each animation frame: the step to take (s), or 0 to skip this one. */
  tick(now) {
    if (this.last === null) {
      this.last = now;
      return 1 / this.fps;
    }
    const iv = this.interval;
    const el = now - this.last;
    // Wait for the next slot (a few ms early is the same refresh).
    if (el < iv - 4) return 0;
    const steps = Math.max(1, Math.min(3, Math.round(el / iv)));
    this.last += steps * iv;
    if (now - this.last > iv) this.last = now; // fell far behind (a hidden tab): start over
    this._judge(steps > 1);
    return (steps * iv) / 1000;
  }

  _judge(late) {
    if (this.fps <= this.floor) return;
    this.frames++;
    if (late) this.late++;
    this.judged += this.interval / 1000;
    if (this.judged < this.window) return;
    if (this.late / this.frames > this.lateShare) this.fps = this.floor;
    this.frames = this.late = 0;
    this.judged = 0;
  }
}
