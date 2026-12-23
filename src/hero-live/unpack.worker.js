/**
 * The live face's files, away from the page's thread: fetched, a packed one
 * unpacked (packed.js), and a hair's worked into what is drawn (hair-work.js).
 */
import { unpack } from './packed.js';
import { workHair } from './hair-work.js';

async function get(url) {
  const r = await fetch(url, { priority: 'low' });
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  const file = await r.arrayBuffer();
  return /\.pack\b/.test(url) ? unpack(file) : file;
}

self.onmessage = async ({ data: { id, url, hair, info, want } }) => {
  try {
    if (url) {
      const file = await get(url);
      return self.postMessage({ id, got: file }, [file]);
    }
    const [strands, fx, skin] = await Promise.all([hair.strands, hair.fx, hair.skin].map((u) => u && get(u)));
    const got = workHair({ strands, fx, skin }, info, want);
    self.postMessage({ id, got }, [got.data, got.fx, got.skin, got.grid.half].filter(Boolean).map((a) => a.buffer));
  } catch (err) {
    self.postMessage({ id, error: String(err?.message ?? err) });
  }
};
