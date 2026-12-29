/** Unpacks pictures and cuts out of them what is asked for: see cut.js. */
import { lookMaps, wayMaps } from './maps.js';

const HOW = { premultiplyAlpha: 'premultiply' };
const MB = 2 ** 20;
const ORDERS = ['RGBA', 'BGRA', 'RGBX', 'BGRX']; // (X: a picture without holes, whose fourth byte means nothing)

/** Memory the page has done with: some 13 MB a step of the Hero, too much to throw away each time. */
const spare = [];
function memory(size) {
  let best = -1;
  spare.forEach((b, i) => b.byteLength >= size && b.byteLength <= 2 * size + MB && !(b.byteLength >= spare[best]?.byteLength) && (best = i));
  return best < 0 ? new ArrayBuffer(Math.ceil(size / MB) * MB) : spare.splice(best, 1)[0];
}

/**
 * The bytes of a picture's parts just as the browser has them, times their
 * alpha: order says how a dot's lie (which way round costs the page's shader
 * nothing). cuts: [[x, y, width, height], …], null for all of it.
 */
async function read(pic, cuts) {
  const frame = new VideoFrame(pic, { timestamp: 0 });
  try {
    const order = frame.format;
    if (!ORDERS.includes(order)) throw new Error(`a frame in ${order}`);
    return await Promise.all(
      (cuts ?? [[0, 0, pic.width, pic.height]]).map(async (c) => {
        const [x, y, width, height] = c.map(Math.trunc); // (as createImageBitmap has it)
        const rect = { x, y, width, height };
        const size = 4 * width * height;
        if (frame.allocationSize({ rect }) !== size) throw new Error('not four bytes to a dot');
        const bytes = memory(size);
        await frame.copyTo(new Uint8Array(bytes, 0, size), { rect });
        return { bytes, width, height, order };
      })
    );
  } finally {
    frame.close();
  }
}

/** Does this browser give the bytes of a picture, and are they the picture's own? (What it does with see-through dots isn't written down anywhere.) */
const reads = (async () => {
  try {
    const dots = [10, 20, 30, 255, 200, 100, 50, 255, 255, 255, 255, 128, 0, 0, 0, 0];
    const pic = await createImageBitmap(new ImageData(new Uint8ClampedArray(dots), 4, 1), HOW);
    const [all, part] = await read(pic, [[0, 0, 4, 1], [1, 0, 2, 1]]);
    const at = [...'RGBA'].map((c) => all.order.indexOf(c));
    const right = ({ bytes, width }, from) => {
      const got = new Uint8Array(bytes, 0, 4 * width);
      return got.every((_, i) => got[4 * (i >> 2) + at[i % 4]] === (i >> 2 === 2 - from ? 128 : dots[4 * from + i]));
    };
    return at.every((k) => k >= 0) && right(all, 0) && right(part, 1);
  } catch {
    return false;
  }
})();

self.onmessage = async ({ data: { id, blob, cuts, raw, look, ways, done } }) => {
  if (done) return void (spare.length < 6 && spare.push(done));
  try {
    if (look || ways) {
      const got = await (look ? lookMaps(blob) : wayMaps(blob, ways));
      return self.postMessage({ id, got }, [got.data.buffer]);
    }
    let pics = null;
    if (raw && (await reads)) {
      const whole = await createImageBitmap(blob, HOW);
      pics = await read(whole, cuts).catch(() => null);
      whole.close();
    }
    // (Each from the file: what Firefox cuts out of a bitmap, it sends to WebGL whole.)
    pics ??= await Promise.all((cuts ?? [[]]).map((c) => createImageBitmap(blob, ...c, HOW)));
    self.postMessage({ id, pics }, pics.map((p) => p.bytes ?? p));
  } catch (e) {
    self.postMessage({ id, error: `${e} (${blob?.size} bytes, ${JSON.stringify(cuts)})` });
  }
};
