/**
 * Where every point of a layer goes from one of its pictures to the next: the
 * small maps of scripts/hero_between.py, one step under the other in a picture
 * a layer (in two columns, where they are many). With them the page draws what lies between two pictures (sheet.js).
 *
 * A map is gx * gy points, two bytes each: right and down, 128 where it stays,
 * 255 as far as `most` says, in the picture's own pixels.
 */
import { asset } from '../core/asset.js';

const KEEP = 64; // maps kept, 30 KB each

export class Ways {
  /** info: { gx, gy, <layer>: { first, at: [which map, or -1], most: [px] } }. */
  constructor(info, dir) {
    Object.assign(this, { info, dir, pics: {}, made: new Map() });
    if (!info) return;
    const { gx, gy } = info;
    this.still = { map: new Uint8Array(gx * gy * 2).fill(128), most: 0, gx, gy };
    this.desk = Object.assign(document.createElement('canvas'), { width: 2 * gx, height: gy }).getContext('2d', { willReadFrequently: true });
  }

  /** Without a layer's maps its pictures are shown as they are, one after the other. */
  async load(k, priority = 'low') {
    if (!this.info) return;
    const r = await fetch(asset(`${this.dir}/between_${k}.webp`), { priority });
    if (r.ok) this.pics[k] = await createImageBitmap(await r.blob(), { colorSpaceConversion: 'none' });
  }

  one(k, i) {
    const { gx, gy } = this.info;
    const { first, at, most } = this.info[k];
    const n = at[i - first] ?? -1;
    if (n < 0) return this.still;
    const tall = this.pics[k].height / gy;
    this.desk.drawImage(this.pics[k], 2 * gx * Math.floor(n / tall), (n % tall) * gy, 2 * gx, gy, 0, 0, 2 * gx, gy);
    const { data } = this.desk.getImageData(0, 0, 2 * gx, gy);
    const map = new Uint8Array(gx * gy * 2);
    for (let y = 0, q = 0; y < gy; y++) for (let x = 0; x < gx; x++) for (const side of [0, gx]) map[q++] = data[4 * (y * 2 * gx + side + x)];
    return { map, most: most[i - first], gx, gy };
  }

  /** One way and then the other. wide: the picture's width. */
  both(a, b, wide) {
    const { gx, gy } = this.info;
    const cell = wide / gx; // (its points are square)
    const far = new Float32Array(gx * gy * 2);
    let most = 1e-3;
    for (let y = 0, q = 0; y < gy; y++) for (let x = 0; x < gx; x++, q += 2) {
      const [r, d] = [((a.map[q] - 128) / 127) * a.most, ((a.map[q + 1] - 128) / 127) * a.most];
      const p = 2 * (gx * Math.max(0, Math.min(gy - 1, Math.round(y + d / cell))) + Math.max(0, Math.min(gx - 1, Math.round(x + r / cell))));
      far[q] = r + ((b.map[p] - 128) / 127) * b.most;
      far[q + 1] = d + ((b.map[p + 1] - 128) / 127) * b.most;
      most = Math.max(most, Math.abs(far[q]), Math.abs(far[q + 1]));
    }
    return { map: Uint8Array.from(far, (v) => Math.round(128 + (127 * v) / most)), most, gx, gy };
  }

  /** From step i of layer k to step j, the next or the one after it. null: not known (yet). */
  get(k, i, j, wide) {
    if (!this.pics[k]) return null;
    const key = `${k} ${i} ${j}`;
    let m = this.made.get(key);
    if (m) this.made.delete(key);
    else m = j - i > 1 ? this.both(this.one(k, i), this.one(k, i + 1), wide) : this.one(k, i);
    this.made.set(key, m);
    if (this.made.size > KEEP) this.made.delete(this.made.keys().next().value);
    return m;
  }

  dispose() {
    Object.values(this.pics).forEach((p) => p.close());
    [this.pics, this.made] = [{}, new Map()];
  }
}
