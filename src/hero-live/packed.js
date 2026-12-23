/**
 * The live face's files, smaller by two thirds and the same to the last bit.
 *
 * Blender writes them plain (public/hero/live, 122 MB of it for the page).
 * The build packs them (scripts/lib/live-pack.mjs) and the page's worker
 * (unpack.worker.js) gets every byte back: numbers that lie close together
 * are stored as the steps between them, their high and low bytes apart, and
 * deflated. Pictures go as lossless WebP. The dev server and the bench
 * (qa/hero-live.html) read Blender's own files.
 *
 * A packed file: the length of its head (uint32), the head (JSON: its parts,
 * [how, bytes, ...]), then the parts one after another, deflated as one.
 */

/** A file's name in the build, by Blender's. */
export function packedName(path) {
  if (/\.(glb|hdr|bin)$/.test(path)) return `${path}.pack`;
  if (/\.png$/.test(path)) return path.replace(/png$/, 'webp');
  if (/\/hero\.json$/.test(path)) return path.replace(/hero\.json$/, 'site.json'); // without the parts the page never shows
  return path;
}

/** How a part is stored; each way below undoes its own (live-pack.mjs does it). */
export const RAW = 0; //                              as it is
export const PLANES = 1; //   [, bytes, stride]       every stride-th byte together
export const STEPS = 2; //    [, bytes, stride]       the same, each byte as the step from the last
export const SHORTS = 3; //   [, bytes, numbers]      uint16s, `numbers` to an item: steps from item to item
export const RGBE = 4; //     [, bytes, w, h]         a light map's pixels: guessed from the three beside them
export const STRANDS = 5; //  [, bytes, points, by]   uint16 x, y, z along each hair: how its step changes (by 1: from the hair before)

const undo = {
  [RAW]: (d) => d,

  [PLANES](d, stride) {
    const out = new Uint8Array(d.length);
    const n = d.length / stride;
    for (let s = 0, k = 0; s < stride; s++) for (let i = 0, o = s; i < n; i++, o += stride) out[o] = d[k++];
    return out;
  },

  [STEPS](d, stride) {
    const out = new Uint8Array(d.length);
    const n = d.length / stride;
    for (let s = 0, k = 0; s < stride; s++) for (let i = 0, o = s, v = 0; i < n; i++, o += stride) out[o] = v = (v + d[k++]) & 255;
    return out;
  },

  [SHORTS](d, numbers) {
    const n = d.length / 2;
    const out = new Uint16Array(n);
    const items = n / numbers;
    for (let c = 0, k = 0; c < numbers; c++) {
      for (let i = 0, o = c, v = 0; i < items; i++, o += numbers, k++) out[o] = v = v + unfold((d[k] << 8) | d[n + k]);
    }
    return new Uint8Array(out.buffer);
  },

  [RGBE](d, w, h) {
    const out = new Uint8Array(d.length);
    // Green first; red and blue by how they differ from it; the exponent last.
    [1, 0, 2, 3].forEach((c, p) => {
      const green = c === 0 || c === 2;
      const plane = new Uint8Array(w * h);
      for (let y = 0, k = p * w * h, i = 0; y < h; y++) {
        for (let x = 0; x < w; x++, i++, k++) {
          const a = x ? plane[i - 1] : 0;
          const b = y ? plane[i - w] : 0;
          const ab = x && y ? plane[i - w - 1] : 0;
          plane[i] = d[k] + guess(a, b, ab);
          out[i * 4 + c] = green ? plane[i] + out[i * 4 + 1] : plane[i];
        }
      }
    });
    return out;
  },

  [STRANDS](d, points, by) {
    const n = d.length / 2;
    const out = new Uint16Array(n);
    const hair = points * 3;
    const hairs = n / hair;
    for (let p = 0, k = 0; p < points; p++) {
      for (let c = 0; c < 3; c++) {
        for (let i = 0, o = p * 3 + c, last = 0; i < hairs; i++, o += hair, k++) {
          let v = unfold((d[k] << 8) | d[n + k]);
          if (by) last = v = (v + last) & 65535;
          // A hair goes on as it went: point = last + (last - the one before) + v.
          out[o] = p > 1 ? v + 2 * out[o - 3] - out[o - 6] : p ? v + out[o - 3] : v;
        }
      }
    }
    return new Uint8Array(out.buffer);
  },
};

/** A small step either way as a small number, and back. */
export const fold = (v) => ((v << 1) ^ ((v << 16) >> 31)) & 65535;
const unfold = (v) => (v >> 1) ^ -(v & 1);

/** What a pixel most likely is, by the ones to its left (a), above (b) and between those (ab). */
export function guess(a, b, ab) {
  const most = a > b ? a : b;
  const least = a > b ? b : a;
  return ab >= most ? least : ab <= least ? most : a + b - ab;
}

/** The file as Blender wrote it. */
export async function unpack(buffer) {
  const size = new DataView(buffer).getUint32(0, true);
  const { parts } = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, size)));
  const body = new Blob([new Uint8Array(buffer, 4 + size)]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
  const data = new Uint8Array(await new Response(body).arrayBuffer());
  const out = new Uint8Array(data.length);
  let at = 0;
  for (const [how, bytes, ...shape] of parts) {
    out.set(undo[how](data.subarray(at, at + bytes), ...shape), at);
    at += bytes;
  }
  if (at !== data.length) throw new Error(`${data.length - at} bytes too many`);
  return out.buffer;
}
