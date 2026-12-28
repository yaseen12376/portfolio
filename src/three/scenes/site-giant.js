/**
 * Whoever stands over the site (src/sections/work-cameo.js): CAM-02 finds the
 * one up on the boards without a hard hat, he takes one off the stack beside his
 * hand, sets it on their head, and the camera finds it there.
 *
 * The hat in his fingers is in his pictures. Until he has it, and from when he
 * lets go of it, it is the site's own; the page says when, as the frames play:
 *
 *   start    the act begins
 *   seen     he has seen who it is
 *   take     the hat is in his fingers: gone from the stack
 *   give     it is on their head, and CAM-02 takes its next frames from now
 *   check    his fingertip on it: by then it has been seen in enough of them
 *   home, end
 *   cancel   cut short (the page was resized, the context lost)
 *
 * Nothing about the check is staged: the camera's own three-frame rule turns
 * the box from red to green, and the stage's number is what it misses.
 */
const AGAIN = 50; // s until they are without one again (it goes back on the stack)
const LINGER = 4; // s the last note stays after the act
const GROW = 0.35; // s: a hat put back

const ease = (x) => 1 - (1 - x) ** 3;

/**
 * @param o.who      the figure up on the boards: { name, ppe, base, fig }
 * @param o.wear     (who, on) puts their hat on or off
 * @param o.spare    the stack's top hat
 * @param o.frameNow CAM-02 takes a frame at once, and then one every two seconds of the site's again
 * @param o.missing  how many CAM-02 sees without a hat
 */
export function siteGiant({ who, wear, spare, frameNow, missing, event, emit }) {
  const g = { on: false, note: '', tone: 'red', taken: false, given: false, ending: 0, again: 0, back: 1, wanted: 0 };
  const listeners = new Set();
  let attended = false;

  const say = (note, tone) => Object.assign(g, { note, tone });
  const bare = () => {
    g.taken = g.given = false;
    g.again = 0;
    wear(who, false);
    if (!spare.visible) g.back = 0;
    spare.visible = true;
  };
  function reset() {
    Object.assign(g, { on: false, ending: 0 });
    say('');
  }

  const cues = {
    start() {
      reset();
      g.on = true;
      if (who.ppe.hat) bare();
      frameNow();
    },
    seen: () => say('no hard hat', 'red'),
    take() {
      g.taken = true;
      spare.visible = false;
    },
    give() {
      g.given = true;
      wear(who, true);
      frameNow();
      event(`${who.name}: handed a hard hat, from above`);
      emit('hat', who.name);
    },
    check: () => say('hard hat on', 'turq'),
    end: () => Object.assign(g, { ending: LINGER, again: AGAIN }),
    cancel() {
      if (g.given) g.again = AGAIN;
      else if (g.taken) bare();
      reset();
    },
  };

  return {
    get on() {
      return g.on;
    },
    get attended() {
      return attended;
    },
    /** He stands over it: there is someone up here for him to look after. */
    set attended(on) {
      if (on === attended) return;
      attended = on;
      if (on) bare();
      else wear(who, true);
    },
    /** What the stage shows (src/sections/work-layers.js). */
    get number() {
      return missing();
    },
    who,
    /** 0..1: how far this one is the one to look at. */
    get lit() {
      return g.on || !who.ppe.hat ? 1 : 0;
    },
    /** He is about to play: a moment for the box on them to be read. */
    expect: () => (g.wanted = 0.7),
    cue: (name) => (name === 'start' || g.on) && cues[name]?.(),
    onCross(fn) {
      listeners.add(fn);
      return () => listeners.delete(fn);
    },
    update(dt) {
      if (g.wanted > 0 && (g.wanted -= dt) <= 0) for (const fn of listeners) fn();
      if (g.back < 1) {
        g.back = Math.min(1, g.back + dt / GROW);
        spare.scale.setScalar(Math.max(0.01, ease(g.back)));
      }
      if (g.ending > 0 && (g.ending -= dt) <= 0) reset();
      if (attended && !g.on && g.again > 0 && (g.again -= dt) <= 0) bare();
    },
    /** What is said of them while he is at it, or null. */
    get note() {
      return g.note ? { text: g.note, tone: g.tone } : null;
    },
  };
}
