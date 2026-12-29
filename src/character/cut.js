/**
 * Pictures unpacked beside the page, not on it (cut.worker.js).
 *
 * The browser decodes a picture on a thread of its own, but cutting a part out
 * of it, and giving back the 8 MB it stood in, it does on the thread that
 * asked. For the Hero's three layers that was 3 to 4 ms of every picture the
 * page draws while it is scrolled. So a worker asks. (Close what it sends as
 * usual: what is under it goes back to the worker by itself.)
 *
 * And for WebGL it hands them over as bytes (raw), where the browser lets it.
 * A browser has its pictures the other way round, blue first, and turns them,
 * dot by dot, on the thread that sends them to the graphics card: 4 to 8 ms for
 * 1920 x 1080, and the Hero sends three in one picture of the page. As bytes
 * they go as they are, in 1 ms, and the shader takes red for blue (sheet.js).
 *
 * Where there can be no worker the page does it itself.
 */
import { lookMaps, wayMaps } from './maps.js';

const HOW = { premultiplyAlpha: 'premultiply' };
const here = (blob, cuts) => Promise.all((cuts ?? [[]]).map((c) => createImageBitmap(blob, ...c, HOW)));

/** A picture as bytes, four to a dot in the order it says (RGBA, BGRX …), times its alpha, from the top left. Sheet.put takes it. */
export class Raw {
  constructor({ bytes, width, height, order }) {
    Object.assign(this, { data: new Uint8Array(bytes, 0, 4 * width * height), width, height, order });
  }

  /** Its memory goes back to a worker, for the next one. */
  close() {
    if (this.data && helpers) next().postMessage({ done: this.data.buffer }, [this.data.buffer]);
    this.data = null;
  }
}

const MANY = (navigator.hardwareConcurrency || 4) >= 8 ? 2 : 1; // workers: the second is worth it where there are cores to spare
let helpers; // null: there can be none
let count = 0;
const asked = new Map(); // id -> { here: the same on the page, ok, no }

/** They take turns. */
let turn = 0;
const next = () => helpers[(turn = (turn + 1) % helpers.length)];

function start() {
  const over = () => {
    helpers?.forEach((w) => w.terminate());
    helpers = null;
    for (const a of asked.values()) a.here().then(a.ok, a.no);
    asked.clear();
  };
  const said = ({ data: { id, pics, got, error } }) => {
    const a = asked.get(id);
    asked.delete(id);
    pics = pics?.map((p) => (p.bytes ? new Raw(p) : p));
    if (!a) return pics?.forEach((b) => b.close());
    if (pics || got) a.ok(pics ?? got);
    else a.no(new Error(error));
  };
  try {
    helpers = [];
    for (let i = 0; i < MANY; i++) helpers.push(Object.assign(new Worker(new URL('./cut.worker.js', import.meta.url), { type: 'module' }), { onerror: over, onmessage: said }));
  } catch {
    over();
  }
}

/** A worker does it, or the page itself (here), where there is none. */
function ask(job, here) {
  if (helpers === undefined) start();
  if (!helpers) return here();
  return new Promise((ok, no) => {
    const id = ++count;
    asked.set(id, { here, ok, no });
    next().postMessage({ id, ...job });
  });
}

/** The parts of a picture as ImageBitmaps (or, with raw, as Raws). cuts: [[x, y, width, height], …] in its own pixels, or null for all of it. */
export function cut(blob, cuts = null, raw = false) {
  if (cuts && !cuts.length) return Promise.resolve([]);
  return ask({ blob, cuts, raw }, () => here(blob, cuts));
}

/** Maps out of the pictures they are packed in (maps.js). (A Safari before 16.4 has no canvas for a worker: there the page does it.) */
const maps = (job, here) => ask(job, here).catch(here);
export const looks = (blob) => maps({ blob, look: true }, () => lookMaps(blob));
export const ways = (blob, info) => maps({ blob, ways: info }, () => wayMaps(blob, info));
