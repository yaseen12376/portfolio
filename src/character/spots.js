/**
 * Where he is on the page. Every place that shows him (the hero, the store,
 * Contact) adds itself here and answers two questions; whatever wants to
 * put a bubble by his head, or know whether a click was on him, asks
 * without knowing who draws him or how.
 *
 *   spot()      { host, x, y, side } for a bubble (src/ui/bubble.js): a point
 *               by his head in the host's px, and the free side. null while
 *               he isn't on screen, or is in the middle of something.
 *   hit(x, y)   is this viewport point on him?
 *   frame       about how long one frame of him took to render there ("a
 *               minute"), as measured: for the line that says so
 */
const places = new Map();

/** Returns the function that takes the place away again. */
export function addSpot(name, place) {
  places.set(name, place);
  return () => places.get(name) === place && places.delete(name);
}

const found = (name, place) => {
  const at = place.spot();
  return at && { name, frame: place.frame, ...at };
};

/** Where he can be spoken for now; only: a name, or any. */
export function spotNow(only) {
  for (const [name, place] of places) {
    if (only && name !== only) continue;
    const at = found(name, place);
    if (at) return at;
  }
  return null;
}

/** The place whose figure is under a viewport point. */
export function spotAt(x, y) {
  for (const [name, place] of places) if (place.hit(x, y)) return found(name, place);
  return null;
}
