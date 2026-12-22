/**
 * Setting a scene up is a few hundred milliseconds of work, and it falls in
 * the middle of someone's scroll. So it is done in short stretches, and in
 * between the browser draws its next picture. Scenes that are made at the same
 * time take turns, so that a picture never waits for more than one stretch.
 */

/** Work in one stretch (ms): what a 60 Hz frame has to spare while the page scrolls. */
const STRETCH = 5;

/** When the next picture has been drawn; the next task, where the page draws none (a hidden tab). */
export const nextFrame = () => new Promise((r) => (document.hidden ? setTimeout(r) : requestAnimationFrame(() => setTimeout(r))));

let until = 0;
let turns = Promise.resolve();

/** A stretch of one's own: after a next picture, and after whoever asked before. */
export function turn() {
  turns = turns.then(nextFrame).then(() => {
    until = performance.now() + STRETCH;
  });
  return turns;
}

/** Between two pieces of work: goes straight on while this stretch has time left, else waits for its turn. */
export const breathe = () => (performance.now() < until ? null : turn());
