/** Fetches a packed file of the live face and hands its bytes back whole (packed.js), without the page's thread. */
import { unpack } from './packed.js';

self.onmessage = async ({ data: { id, url } }) => {
  try {
    const r = await fetch(url, { priority: 'low' });
    if (!r.ok) throw new Error(`${url}: ${r.status}`);
    const file = await unpack(await r.arrayBuffer());
    self.postMessage({ id, file }, [file]);
  } catch (err) {
    self.postMessage({ id, error: String(err?.message ?? err) });
  }
};
