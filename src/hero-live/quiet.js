/**
 * The live face's files, asked for behind everything else. They are 40 MB
 * (122 before they were packed) and nothing on screen waits for them: the
 * crops stand in until they're in (hero-alive.js). Asked for like the rest
 * they shared the line with whatever the visitor had scrolled on to, and that
 * came late.
 */
import { asset } from '../core/asset.js';
import { turn } from '../three/pace.js';
import { packedName } from './packed.js';

const link = (path) => asset(import.meta.env.PROD ? packedName(path) : path);

export async function quiet(path) {
  const r = await fetch(link(path), { priority: 'low' });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r;
}

let worker = null;
let left = 0; // files it still has
let ids = 0;
const waiting = new Map();

/** One worker for them all, gone when it has had nothing to do for a while. */
function unpacked(url) {
  if (!worker) {
    worker = new Worker(new URL('./unpack.worker.js', import.meta.url), { type: 'module' });
    worker.onmessage = ({ data: { id, file, error } }) => {
      const { yes, no } = waiting.get(id);
      waiting.delete(id);
      if (error) no(new Error(error));
      else yes(file);
      if (!--left) setTimeout(() => left || (worker?.terminate(), (worker = null)), 5000);
    };
    worker.onerror = (e) => {
      for (const { no } of waiting.values()) no(new Error(`unpacking: ${e.message}`));
      waiting.clear();
      left = 0;
      worker = null;
    };
  }
  left++;
  return new Promise((yes, no) => {
    const id = ids++;
    waiting.set(id, { yes, no });
    worker.postMessage({ id, url: new URL(url, location.href).href });
  });
}

const file = async (path) => (/\.pack\b/.test(link(path)) ? unpacked(link(path)) : (await quiet(path)).arrayBuffer());

/** A file's bytes, handed over in a turn of its own: taking them apart is work on the page's thread, so while nobody scrolls, and one file a picture. */
export async function bytes(path) {
  const b = await file(path);
  await turn();
  return b;
}

/**
 * For three.js's loaders, which can't be given a priority: the file first,
 * then the loader reads it from memory, in a turn of its own. (His fourteen
 * light maps used to be read in one go: 0.15 s, wherever the visitor was.)
 */
export async function quietly(loader, path) {
  const url = URL.createObjectURL(/\.png$/.test(path) ? await (await quiet(path)).blob() : new Blob([await file(path)]));
  await turn();
  try {
    return await loader.loadAsync(url);
  } finally {
    URL.revokeObjectURL(url);
  }
}
