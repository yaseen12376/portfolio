/**
 * The names on a model's brass plates. Blender makes the plates empty
 * (scripts/blender/kit/stand.py); these are its tour's chapters, numbered as
 * the case study numbers them, cut into the metal.
 *
 * On a stand the page writes them itself, as buttons (src/sections/work-plates.js),
 * and these are out of sight (slot.js). The posters have theirs from here too
 * (scripts/lib/plate-names.mjs): a poster and the model that comes to life
 * over it say the same thing in the same place.
 */
import { BufferAttribute, BufferGeometry, CanvasTexture, Mesh, MeshBasicMaterial, SRGBColorSpace } from 'three';

import { standOf } from '../sections/work-stands.js';

const TITLE = (px) => `560 ${px}px "Geist Variable", sans-serif`;
const NUMBER = (px) => `500 ${px}px "Geist Mono Variable", monospace`;
const INK = 'rgb(27 16 5 / 0.92)';
const EDGE = 'rgb(255 240 210 / 0.5)'; // (light catches the lower edge of what is cut in)
const PX = { full: 1024, brief: 640 }; // a plate's width in the picture they share

/** What each plate says: [number, name]. `brief`: the short names and no number, for where a plate is a thumbnail wide. */
function words(meta, brief) {
  return (meta?.tour ?? []).map((id) => {
    const i = meta.chapters.findIndex((c) => c.id === id);
    const c = meta.chapters[i];
    return c ? (brief ? ['', c.brief ?? c.title] : [String(i + 1).padStart(2, '0'), c.title]) : ['', ''];
  });
}

/** All of a model's names, one plate under the other. They are all one size: what the longest of them leaves room for. */
function draw(says, w, h, brief) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h * says.length;
  const g = c.getContext('2d');
  const pad = w * 0.062;
  const measure = (px) =>
    says.map(([n, name]) => {
      g.font = NUMBER(px * 0.74);
      const number = n ? g.measureText(n).width + px * 0.62 : 0;
      g.font = TITLE(px);
      return { number, all: number + g.measureText(name).width };
    });
  const want = h * (brief ? 0.5 : 0.4);
  const px = want * Math.min(1, (w - 2 * pad) / Math.max(...measure(want).map((m) => m.all)));
  const at = measure(px);
  g.font = TITLE(px);
  const cap = g.measureText('H').actualBoundingBoxAscent;
  says.forEach(([n, name], i) => {
    const x = brief ? (w - at[i].all) / 2 : pad;
    const y = h * i + (h + cap) / 2;
    for (const [ink, down] of [[EDGE, h * 0.016], [INK, 0]]) {
      g.fillStyle = ink;
      g.font = TITLE(px);
      g.fillText(name, x + at[i].number, y + down);
      if (!n) continue;
      g.globalAlpha = 0.78;
      g.font = NUMBER(px * 0.74);
      g.fillText(n, x, y + down);
      g.globalAlpha = 1;
    }
  });
  return c;
}

/**
 * @param {string} id  the scene's
 * @param {{ chapters: object[], tour: string[] }} meta  the project's own words (data/projects.js)
 * @returns {Promise<Mesh | null>}  null for a model without plates. `dispose()` is its own.
 */
export async function plateNames(id, meta, { brief = false, anisotropy = 8 } = {}) {
  const plates = standOf(id)?.stand.base.plates;
  const says = words(meta, brief);
  if (!plates || says.length !== plates.x.length) return null;
  // (The page's own letters: on a first visit they may still be on their way.)
  await Promise.all([TITLE(20), NUMBER(20)].map((f) => document.fonts.load(f))).catch(() => {});

  const [lo, hi] = plates.y;
  const w = PX[brief ? 'brief' : 'full'];
  const h = Math.round((w * (hi - lo)) / (plates.x[0][1] - plates.x[0][0]));
  const map = new CanvasTexture(draw(says, w, h, brief));
  map.colorSpace = SRGBColorSpace;
  map.anisotropy = anisotropy;

  const n = plates.x.length;
  const z = plates.z + 0.004;
  const position = [];
  const uv = [];
  const index = [];
  plates.x.forEach(([x0, x1], i) => {
    const [top, bottom] = [1 - i / n, 1 - (i + 1) / n];
    position.push(x0, lo, z, x1, lo, z, x1, hi, z, x0, hi, z);
    uv.push(0, bottom, 1, bottom, 1, top, 0, top);
    index.push(...[0, 1, 2, 0, 2, 3].map((k) => 4 * i + k));
  });
  const shape = new BufferGeometry();
  shape.setAttribute('position', new BufferAttribute(new Float32Array(position), 3));
  shape.setAttribute('uv', new BufferAttribute(new Float32Array(uv), 2));
  shape.setIndex(index);
  const material = new MeshBasicMaterial({ name: 'plate_names', map, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const mesh = new Mesh(shape, material);
  mesh.name = 'plate_names';
  mesh.raycast = () => {}; // (what is pressed is the plate, and the model behind it)
  mesh.dispose = () => [shape, material, map].forEach((r) => r.dispose());
  return mesh;
}
