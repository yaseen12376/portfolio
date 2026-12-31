/**
 * A clip's frames on their way to the page: a second of them to a file.
 *
 * About, Work and Contact have 2,215 frames between them. One download each
 * is what kept their first seconds waiting on round trips, and cost the page
 * a request's work for every picture. So <clip>/p24_00.bin holds f_0000.webp
 * to f_0023.webp, their sizes first and then the files, byte for byte.
 *
 * Clips are packed so in public/ (scripts/publish-him.mjs). The big files of
 * the places where the visitor decides what he does next (<part>.bin beside
 * their manifest.json) are cut by the build, and by the dev server when one is
 * asked for (himParts, vite.config.js).
 */
export const PART = 24; // frames in a file: a second of him
const HEAD = 4 * PART; // bytes: each frame's size (0: there is none)

/** The file frame `p * PART` starts. (Its name has PART in it: packed another way, it is another file.) */
export const partName = (p) => `p${PART}_${String(p).padStart(2, '0')}.bin`;

/**
 * The frames of a manifest whose pictures lie one after another in a few big
 * files (<part>.bin), as they come to the page: a second of them to a file here
 * too, <part>/p24_00.bin … -> { part: [[name, …], …] }, in the order they lie in it.
 */
export function filesOf(M) {
  const parts = {};
  for (const [name, f] of Object.entries(M.frames)) (parts[f.in ?? 'frames'] ??= []).push([f.file[0], name]);
  for (const [part, list] of Object.entries(parts)) {
    const names = list.sort((a, b) => a[0] - b[0]).map(([, name]) => name);
    parts[part] = Array.from({ length: Math.ceil(names.length / PART) }, (_, p) => names.slice(p * PART, (p + 1) * PART));
  }
  return parts;
}

/**
 * The order a scroll's n pictures are packed in for small screens: the first
 * and every other one, then those between. A phone leaves it at the first
 * half (its scroll is short), a tablet goes on. -> [picture, picture, …]
 */
export function halfFirst(n) {
  const order = [0];
  for (let k = 1; k < n; k += 2) order.push(k);
  for (let k = 2; k < n; k += 2) order.push(k);
  return order;
}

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
