/**
 * Where a see-through picture holds anything at all: up to a few upright
 * strips, each as high as what is in it. The page unpacks, sends and draws
 * only those (src/character/sheet.js); the rest of the picture is nothing.
 *
 * Any trace counts, however faint, and each strip has a rim of nothing round
 * it, so that a picture drawn smaller or larger is the same to its last pixel
 * as one drawn whole. All sizes are whole multiples of 3: the pictures for
 * phones and tablets are two thirds as wide, and the strips fit those too.
 */
import sharp from 'sharp';

const RIM = 6; // px of nothing round a strip, at least
const GAP = 48; // px of nothing that are worth a cut
const STEP = 3;

/** files: the same picture in its sizes, the largest first -> [x, y, width, height, x, y, …] in pixels of the first. */
export async function filled(files) {
  let W = 0;
  let H = 0;
  let from; // for each column: its first and its last row that hold something
  let to;
  for (const file of files) {
    const { data, info } = await sharp(file).ensureAlpha().extractChannel(3).raw().toBuffer({ resolveWithObject: true });
    if (!W) {
      [W, H] = [info.width, info.height];
      from = new Int32Array(W).fill(H);
      to = new Int32Array(W).fill(-1);
    }
    const s = W / info.width;
    for (let y = 0, i = 0; y < info.height; y++)
      for (let x = 0; x < info.width; x++, i++) {
        if (!data[i]) continue;
        for (let c = Math.floor(x * s); c < (x + 1) * s; c++) {
          from[c] = Math.min(from[c], Math.floor(y * s));
          to[c] = Math.max(to[c], Math.ceil((y + 1) * s) - 1);
        }
      }
  }
  const strips = [];
  for (let c = 0; c < W; c++) {
    if (to[c] < 0) continue;
    const s = strips.at(-1);
    if (s && c - s[1] <= GAP) [s[1], s[2], s[3]] = [c, Math.min(s[2], from[c]), Math.max(s[3], to[c])];
    else strips.push([c, c, from[c], to[c]]);
  }
  const low = (v) => Math.floor(Math.max(v - RIM, 0) / STEP) * STEP;
  const high = (v, most) => Math.min(Math.ceil((v + 1 + RIM) / STEP) * STEP, most);
  return strips.flatMap(([l, r, t, b]) => [low(l), low(t), high(r, W) - low(l), high(b, H) - low(t)]);
}
