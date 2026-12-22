/**
 * The outtakes he acts live (dev only): run on the hero bench and record
 * at 48 fps, every other frame used (qa/outtakes/reel.js).
 *
 *   const { take } = await import('/qa/outtakes/takes.js');
 *   await take(heroQA, 'nap');   // on ?which=top
 *   await take(heroQA, 'boom');  // on ?which=end
 *
 * Both are steered the way the site steers him (drive), with the pose and
 * the face under it keyed on top of the stop's own.
 */
const ease = (u) => (u <= 0 ? 0 : u >= 1 ? 1 : u * u * u * (u * (6 * u - 15) + 10));

/** Keys [[t, value], ...], eased between. */
const keyed = (keys) => (t) => {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const [t1, v1] = keys[i];
    const [t0, v0] = keys[i - 1];
    if (t <= t1) return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0));
  }
  return keys.at(-1)[1];
};

/** The stop's rest, with bones added to and face channels moved toward. */
function dress(hero, R, { pose = {}, face = {}, k = 1, wide = 0 }) {
  const p = { ...R.pose };
  for (const b in pose) p[b] = [0, 1, 2].map((j) => (R.pose[b]?.[j] ?? 0) + pose[b][j]);
  const f = { ...R.face };
  for (const c in face) f[c] = (f[c] ?? 0) + (face[c] - (f[c] ?? 0)) * k;
  const open = 1 - wide; // the lids off the irises altogether
  hero.rest = { ...R, pose: p, face: f, blink: R.blink * open, squint: R.squint.map((s) => s * open) };
}

const SHOCK = { brow_up_L: 1, brow_up_R: 1, jaw: 0.75, close: 0.4, smile_L: 0, close_smile_L: 0.1, cheek_L: 0, squint_L: 0, relax_L: 0.6, relax_R: 0.6, close_relax_L: 0.24, close_relax_R: 0.24 };

export const CLAP = 5.6; // s into the nap, the slate claps
export const TAKES = {
  // Waiting for "action". It has been a long day.
  nap: {
    which: 'top',
    seconds: 8.4,
    script(hero, R) {
      const C = CLAP;
      const lid = keyed([[0.5, 0], [1.5, 0.42], [1.9, 0.3], [2.9, 1], [3.35, 1], [3.45, 0.3], [3.75, 0.4], [4.6, 1], [C, 1], [C + 0.05, 0]]);
      // The head goes, catches itself, and goes for good.
      const nod = keyed([[1.3, 0], [3.35, 11], [3.6, 1], [3.9, 1.5], [5.2, 21], [C + 0.02, 21], [C + 0.2, -5], [C + 0.5, -2], [C + 1.6, -2], [C + 2.1, 0]]);
      const tilt = keyed([[1.5, 0], [3.3, 3], [3.6, 0.5], [5.2, 6], [C + 0.02, 6], [C + 0.2, 0]]);
      const droop = keyed([[0.8, 0], [2.6, 1], [C, 1], [C + 0.03, 0]]);
      const shock = keyed([[C, 0], [C + 0.1, 1], [C + 1.25, 1], [C + 1.75, 0]]);
      const grin = keyed([[C + 1.4, 0], [C + 1.9, 1]]);
      const { trigger } = Object.getPrototypeOf(hero.blinker);
      let blinked = false;
      return (t) => {
        // Too startled to blink; then, once, to make sure.
        hero.blinker.trigger = t > C - 0.1 && t < C + 0.7 ? () => {} : trigger;
        if (t >= C + 0.7 && !blinked) blinked = !hero.blinker.trigger(1);
        const s = shock(t);
        const d = droop(t);
        const face = s > 0 ? SHOCK : d > 0 ? { smile_L: 0.1, close_smile_L: 0.1, cheek_L: 0, close: 0.7, jaw: 0.22, relax_L: 0.5, relax_R: 0.5, brow_up_L: 0.35, brow_up_R: 0.35 } : { smile_L: 0.9, smile_R: 0.7, close_smile_L: 0.9, close_smile_R: 0.7, cheek_L: 0.5, cheek_R: 0.4, brow_up_L: 0.35, brow_up_R: 0.35 };
        dress(hero, R, { pose: { head: [nod(t) * 0.55, 0, tilt(t)], neck: [nod(t) * 0.35, 0, 0], chest: [nod(t) * 0.1, 0, 0] }, face, k: s > 0 ? s : d > 0 ? d : grin(t), wide: s });
        // Where is everybody? (and a smile, as if nothing had happened)
        const away = t > C + 0.75 && t < C + 1.35;
        hero.drive({ target: t < C && d > 0.3 ? [0, -12 * d] : away ? [24, 2] : null, head: away ? 0.35 : 0.6, lid: lid(t), every: t < C ? Infinity : 1.5 });
        hero.window = [0, t < C ? 0 : 60]; // the clap goes right through him
        return null;
      };
    },
  },
  // The wave was perfect. The microphone was in it. (The wave itself is the
  // Cycles clip, alive_wave_hero: it ends in the pose this starts from.)
  boom: {
    which: 'end',
    seconds: 3.6,
    script(hero, R) {
      const look = keyed([[0.15, 0], [0.42, 1], [1.75, 1], [2, 0]]);
      const wry = keyed([[1.8, 0], [2.15, 1]]);
      return (t) => {
        const l = look(t);
        dress(hero, R, l > 0 && t < 1.8 ? { face: { brow_up_L: 0.9, brow_up_R: 0.9, jaw: 0.25, close: 0.7, smile_L: 0.1, close_smile_L: 0.1 }, k: l } : { face: { brow_up_L: 0.75, brow_up_R: 0, smile_L: 0.1, smile_R: 0.1, close_smile_L: 0, relax_L: 0.3 }, k: wry(t) });
        const up = t > 0.1 && t < 1.7;
        hero.drive({ target: up ? [-13, 21] : null, head: 1, every: t < 1.8 ? Infinity : 1.6 });
        return null;
      };
    },
  },
};

/** Plays and posts a take. frames: only these times, as a check. */
export async function take(QA, name, { w = 1920, h = 1080, fps = 48 } = {}) {
  const T = TAKES[name];
  const { hero } = QA;
  if (hero.which !== T.which) await QA.set(T.which);
  hero.resetMotion();
  const R = hero.rest;
  const n = await QA.record(`take_${name}`, { seconds: T.seconds, fps, w, h, script: T.script(hero, R), events: T.events ?? [] });
  hero.rest = R;
  hero.driven = false;
  hero.window = null;
  delete hero.blinker.trigger;
  return n;
}
