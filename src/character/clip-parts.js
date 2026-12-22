/**
 * A clip's frames on their way to the page: a second of them to a file.
 *
 * About, Work and Contact have 2,215 frames between them. One download each
 * is what kept their first seconds waiting on round trips, and cost the page
 * a request's work for every picture. So <clip>/p24_00.bin holds f_0000.webp
 * to f_0023.webp, their sizes first and then the files, byte for byte.
 *
 * public/ keeps the frames as the encoders write them: the build packs them
 * (clipParts, vite.config.js), and the dev server packs what is asked for.
 */
export const PART = 24; // frames in a file: a second of him
const HEAD = 4 * PART; // bytes: each frame's size (0: there is none)

/** The file frame `p * PART` starts. (Its name has PART in it: packed another way, it is another file.) */
export const partName = (p) => `p${PART}_${String(p).padStart(2, '0')}.bin`;

/** The pieces of a file: the sizes, then `frames` (Uint8Arrays, PART at most). */
export function pack(frames) {
  const head = new DataView(new ArrayBuffer(HEAD));
  frames.forEach((f, i) => head.setUint32(4 * i, f.length, true));
  return [new Uint8Array(head.buffer), ...frames];
}

/**
 * Reads a file as it comes in: each(i, blob) for every frame in it, as soon
 * as its last byte is here, so the first can play while the rest are on
 * their way. Rejects if it stops short.
 */
export async function unpack(response, each) {
  const reader = response.body.getReader();
  let chunks = [];
  let have = 0;
  const take = (n) => {
    const out = [];
    have -= n;
    while (n > 0) {
      const c = chunks[0];
      if (c.length > n) chunks[0] = c.subarray(n);
      else chunks.shift();
      out.push(c.subarray(0, n));
      n -= Math.min(n, c.length);
    }
    return out;
  };
  let head = null;
  let i = 0;
  const size = () => (i < PART ? head.getUint32(4 * i, true) : 0);
  for (let r = await reader.read(); !r.done; r = await reader.read()) {
    chunks.push(r.value);
    have += r.value.length;
    if (!head && have >= HEAD) head = new DataView(await new Blob(take(HEAD)).arrayBuffer());
    while (head && size() && have >= size()) {
      const file = new Blob(take(size()), { type: 'image/webp' });
      each(i++, file);
    }
  }
  if (!head || size() || have) throw new Error('it stopped short');
}
