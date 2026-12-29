/**
 * Maps that come packed as pictures, read out into plain bytes. It takes some
 * tens of ms for a file, so a worker does it (cut.js); this is what it runs.
 */
const desk = (width, height) => (typeof document === 'undefined' ? new OffscreenCanvas(width, height) : Object.assign(document.createElement('canvas'), { width, height })).getContext('2d', { willReadFrequently: true });

/**
 * Where every point of his face goes as he looks about (anim/pack_hero.py):
 * right in the left half of the picture, down in the right half, two bytes
 * each, a layer under the other. Out: the four bytes of a point together, as
 * class Him gives them to the graphics card.
 */
export async function lookMaps(blob) {
  const pic = await createImageBitmap(blob, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
  const { width, height } = pic;
  const g = desk(width, height);
  g.drawImage(pic, 0, 0);
  pic.close();
  const all = g.getImageData(0, 0, width, height).data;
  const w = width / 2;
  const data = new Uint8Array(w * height * 4);
  for (let y = 0, o = 0; y < height; y++)
    for (let x = 0; x < w; x++, o += 4) {
      const a = (y * width + x) * 4;
      const b = a + w * 4;
      data[o] = all[a];
      data[o + 1] = all[a + 1];
      data[o + 2] = all[b];
      data[o + 3] = all[b + 1];
    }
  return { width: w, height, data };
}

/**
 * The maps from one picture of a layer to the next (scripts/hero_between.py):
 * `count` of gx * gy points, one under the other, in a second column where they
 * are many; of each the way to the right in its left half, down in its right
 * half. Out: all of them in a row, the two bytes of a point together.
 */
export async function wayMaps(blob, { gx, gy, count }) {
  const pic = await createImageBitmap(blob, { colorSpaceConversion: 'none' });
  const tall = pic.height / gy;
  const g = desk(2 * gx, gy);
  const data = new Uint8Array(count * gx * gy * 2);
  let q = 0;
  for (let n = 0; n < count; n++) {
    // (Between them others get a turn: the first pictures are unpacked at the same time.)
    if (n % 8 === 7) await new Promise((r) => setTimeout(r));
    g.drawImage(pic, 2 * gx * Math.floor(n / tall), (n % tall) * gy, 2 * gx, gy, 0, 0, 2 * gx, gy);
    const one = g.getImageData(0, 0, 2 * gx, gy).data;
    for (let y = 0; y < gy; y++)
      for (let x = 0; x < gx; x++) {
        const a = 4 * (y * 2 * gx + x);
        data[q++] = one[a];
        data[q++] = one[a + 4 * gx];
      }
  }
  pic.close();
  return { data };
}
