/**
 * The live face's files, asked for behind everything else. They are 116 MB
 * and nothing on screen waits for them: the crops stand in until they're in
 * (hero-alive.js). Asked for like the rest they shared the line with whatever
 * the visitor had scrolled on to, and that came late.
 */
import { asset } from '../core/asset.js';

export async function quiet(path) {
  const r = await fetch(asset(path), { priority: 'low' });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r;
}

/** For three.js's loaders, which can't be given a priority: the file first, then the loader reads it from memory. */
export async function quietly(loader, path) {
  const url = URL.createObjectURL(await (await quiet(path)).blob());
  try {
    return await loader.loadAsync(url);
  } finally {
    URL.revokeObjectURL(url);
  }
}
