/**
 * The visitor's motion level: the one answer every "should this move?"
 * question reads.
 *
 *   full     everything plays (the default)
 *   reduced  nothing plays by itself or with the scroll: no hero sequence, no
 *            smooth scroll, no cursor followers; dioramas wait for a tap
 *   off      everything holds still: posters and stills, no transitions
 *
 * A choice made in the header's Motion switch is kept on the device and wins
 * over the system setting, both ways. With no choice made, the system's
 * "reduce motion" setting picks reduced. index.html sets
 * <html data-motion> before first paint from the same rule, so CSS never
 * shows a frame of the wrong level.
 *
 * WCAG 2.2.2 (Level A): motion that starts by itself and lasts more than 5 s
 * needs a way to pause it, decorative or not. This is that way.
 */
const KEY = 'motion';
export const LEVELS = ['full', 'reduced', 'off'];

const os = typeof matchMedia === 'function' ? matchMedia('(prefers-reduced-motion: reduce)') : null;

let held = null; // the choice, for when storage is blocked

function stored() {
  try {
    const v = localStorage.getItem(KEY);
    return LEVELS.includes(v) ? v : held;
  } catch {
    return held;
  }
}

/** 'full' | 'reduced' | 'off' */
export const motionLevel = () => stored() ?? (os?.matches ? 'reduced' : 'full');

/** True for reduced and off: anything that moves by itself stays still. */
export const isReducedMotion = () => motionLevel() !== 'full';

/** Whether the visitor chose a level, rather than inheriting the system's. */
export const motionChosen = () => stored() !== null;

const listeners = new Set();

/** Call fn(level) whenever the level changes, by the switch or the system. */
export function onMotionChange(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

function apply(level) {
  document.documentElement.dataset.motion = level;
  listeners.forEach((fn) => fn(level));
}

export function setMotionLevel(level) {
  if (!LEVELS.includes(level) || level === motionLevel()) return;
  held = level;
  try {
    localStorage.setItem(KEY, level);
  } catch {
    // Storage blocked: the choice still holds for this page.
  }
  apply(level);
}

// The system setting changing mid-visit only matters if no choice was made.
os?.addEventListener('change', () => {
  if (!motionChosen()) apply(motionLevel());
});
