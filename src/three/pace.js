/**
 * Setting a scene up is a few hundred milliseconds of work, and it falls in
 * the middle of someone's scroll. So it is done in short stretches, and in
 * between the browser draws its next picture.
 */

/** Work in one stretch (ms): what a 60 Hz frame has to spare while the page scrolls. */
const STRETCH = 5;

/** When the next picture has been drawn; the next task, where the page draws none (a hidden tab). */
export const nextFrame = () => new Promise((r) => (document.hidden ? setTimeout(r) : requestAnimationFrame(() => setTimeout(r))));

let until = 0;

/** Between two pieces of work: goes straight on while this stretch has time left, else after the next picture. */
export async function breathe() {
  if (performance.now() < until) return;
  await nextFrame();
  until = performance.now() + STRETCH;
}
