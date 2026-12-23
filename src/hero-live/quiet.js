/**
 * The live face's files, asked for behind everything else. They are 116 MB
 * and nothing on screen waits for them: the crops stand in until they're in
 * (hero-alive.js). Asked for like the rest they shared the line with whatever
 * the visitor had scrolled on to, and that came late.
 */
import { asset } from '../core/asset.js';
import { turn } from '../three/pace.js';

export async function quiet(path) {
  const r = await fetch(asset(path), { priority: 'low' });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r;
}

/** A file's bytes, handed over in a turn of its own: taking them apart is work on the page's thread, so while nobody scrolls, and one file a picture. */
export async function bytes(path) {
  const file = await (await quiet(path)).arrayBuffer();
  await turn();
  return file;
}

/**
 * For three.js's loaders, which can't be given a priority: the file first,
 * then the loader reads it from memory, in a turn of its own. (His fourteen
 * light maps used to be read in one go: 0.15 s, wherever the visitor was.)
 */
export async function quietly(loader, path) {
  const url = URL.createObjectURL(await (await quiet(path)).blob());
  await turn();
  try {
    return await loader.loadAsync(url);
  } finally {
    URL.revokeObjectURL(url);
  }
}
