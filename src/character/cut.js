/**
 * Pictures unpacked beside the page, not on it (cut.worker.js).
 *
 * The browser decodes a picture on a thread of its own, but cutting a part out
 * of it, and giving back the 8 MB it stood in, it does on the thread that
 * asked. For the Hero's three layers that was 3 to 4 ms of every picture the
 * page draws while it is scrolled. So a worker asks. (Close what it sends as
 * usual: what is under it goes back to the worker by itself.)
 *
 * Where there can be no worker the page does it itself.
 */
const HOW = { premultiplyAlpha: 'premultiply' };
const here = (blob, cuts) => Promise.all((cuts ?? [[]]).map((c) => createImageBitmap(blob, ...c, HOW)));

let worker; // null: there is none
let count = 0;
const asked = new Map(); // id -> { blob, cuts, ok, no }

function start() {
  const over = () => {
    worker?.terminate();
    worker = null;
    for (const a of asked.values()) here(a.blob, a.cuts).then(a.ok, a.no);
    asked.clear();
  };
  try {
    worker = new Worker(new URL('./cut.worker.js', import.meta.url), { type: 'module' });
    worker.onerror = over;
    worker.onmessage = ({ data: { id, pics, error } }) => {
      const a = asked.get(id);
      asked.delete(id);
      if (!a) return pics?.forEach((b) => b.close());
      if (pics) a.ok(pics);
      else a.no(new Error(error));
    };
  } catch {
    over();
  }
}

/** The parts of a picture as ImageBitmaps. cuts: [[x, y, width, height], …] in its own pixels, or null for all of it. */
export function cut(blob, cuts = null) {
  if (cuts && !cuts.length) return Promise.resolve([]);
  if (worker === undefined) start();
  if (!worker) return here(blob, cuts);
  return new Promise((ok, no) => {
    const id = ++count;
    asked.set(id, { blob, cuts, ok, no });
    worker.postMessage({ id, blob, cuts });
  });
}
