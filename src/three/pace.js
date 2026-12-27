/**
 * Setting a scene up is a few hundred milliseconds of work. So it is done in
 * short stretches, and in between the browser draws its next picture. Scenes
 * that are made at the same time take turns, so that a picture never waits for
 * more than one stretch.
 *
 * And it is done while the page rests. Not all of it can be cut: a big
 * picture's place on the graphics card takes the browser up to a tenth of a
 * second, which nobody sees while they read, and everybody while they scroll
 * or turn a scene. Until then a scene's loop plays on.
 */

/** Work in one stretch (ms): what a 60 Hz frame has to spare. */
const STRETCH = 5;
/** The page rests when nobody has moved it for this long (ms): more than from one notch of a wheel to the next. */
const REST = 250;

/** When the next picture has been drawn; the next task, where the page draws none (a hidden tab). */
export const nextFrame = () => new Promise((r) => (document.hidden ? setTimeout(r) : requestAnimationFrame(() => setTimeout(r))));

let moved = -Infinity;
const stir = () => (moved = performance.now());
addEventListener('scroll', stir, { passive: true });
// (The wheel and the finger say so a frame or two before the page moves. Heard on the way in, before anyone can keep them.)
for (const sign of ['wheel', 'touchmove']) addEventListener(sign, stir, { passive: true, capture: true });
addEventListener('pointermove', (e) => e.buttons && stir(), { passive: true, capture: true });

let watched = 0;
/** Someone looks at something that turns for them (1: from now on, -1: no longer). */
export const watch = (d) => (watched += d);

/** Someone is scrolling, or dragging something, or has something turn. */
export const moving = () => watched > 0 || performance.now() - moved < REST;

/** When nobody is. */
export async function rest() {
  while (moving()) await nextFrame();
}

let until = 0;
let turns = Promise.resolve();

/** A stretch of one's own: after a next picture, after whoever asked before, and while the page rests. */
export function turn() {
  turns = turns
    .then(nextFrame)
    .then(rest)
    .then(() => {
      until = performance.now() + STRETCH;
    });
  return turns;
}

/** Between two pieces of work: goes straight on while this stretch has time left, else waits for its turn. */
export const breathe = () => (performance.now() < until ? null : turn());
