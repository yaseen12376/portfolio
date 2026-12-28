/**
 * The brass plates on the store's base are the tour's buttons: the list from
 * beside the store (projects.js tourMarkup), each step laid on its plate the way
 * the plate is seen. Under 900 px the store is seen from elsewhere, and the list
 * stands under it as a list.
 */

/** The matrix from a w x h box to four corners (top left, top right, bottom right, bottom left), by least squares: a plate's far end is a pixel lower than its near one, which nobody sees, and letters stay sharp without the perspective. */
function lie([a, b, c, d], k) {
  const mid = (p, q, i) => ((p[i] + q[i]) / 2) * k;
  const across = [0, 1].map((i) => mid(b, c, i) - mid(a, d, i));
  const down = [0, 1].map((i) => mid(d, c, i) - mid(a, b, i));
  const w = Math.hypot(...across);
  const h = Math.hypot(...down);
  const o = [0, 1].map((i) => (mid(a, c, i) + mid(b, d, i)) / 2 - (across[i] + down[i]) / 2);
  return { w, h, m: [...across.map((v) => v / w), ...down.map((v) => v / h), ...o] };
}

/** @param {{ plates, size }} stand  where the plates lie on its canvas (scenes/*-stand.json) */
export function layPlates(stage, media, wide, { plates, size }, { signal }) {
  const tour = stage.querySelector('.tour');
  const at = tour?.nextElementSibling;
  if (!tour || !at) return;
  const steps = [...tour.querySelectorAll('.tour-step')];
  const lay = () => {
    const on = wide.matches;
    if (on !== tour.classList.contains('is-plates')) {
      tour.classList.toggle('is-plates', on);
      if (on) media.after(tour);
      else at.before(tour);
    }
    const k = media.clientWidth / size[0];
    if (!on || !k) return;
    tour.style.setProperty('--k', k.toFixed(4));
    tour.classList.toggle('is-brief', k < 0.8); // (a short name each, where the plates are small)
    steps.forEach((li, i) => {
      const { w, h, m } = lie(plates[i], k);
      Object.assign(li.style, { width: `${w.toFixed(2)}px`, height: `${h.toFixed(2)}px`, transform: `matrix(${m.map((v) => v.toFixed(5)).join()})` });
      // (or where its own is longer than its plate)
      li.classList.remove('is-short');
      const [n, t] = ['.tour-n', '.tour-t'].map((q) => li.querySelector(q).offsetWidth);
      li.classList.toggle('is-short', n + t + 30 * k > w);
    });
  };
  const ro = new ResizeObserver(lay);
  ro.observe(media);
  lay();
  // (The picture around them opens the case study.)
  tour.addEventListener('click', (e) => tour.classList.contains('is-plates') && e.stopPropagation(), { signal });
  signal.addEventListener('abort', () => ro.disconnect());
}
