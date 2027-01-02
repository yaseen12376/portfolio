/**
 * Simpler shapes of the cast for when it is far away (src/three/people.js).
 *
 * A figure a hundred pixels tall was drawn from ten thousand triangles, most
 * of them smaller than a pixel. Each shape in the file gets, after its own
 * list of triangles, lists with fewer: between the same points, so the cloth,
 * the folds and the colours stay where they are, and no surface is further
 * from where it was than so many millimetres. A page that keeps missing frames
 * draws the one whose millimetres are under half a pixel; any other, the whole.
 *
 * The lists lie in one index, one after the other, and the mesh says where
 * each begins (extras: shapes = [[first, count, metres], ...], the whole one
 * first).
 */
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

/** How far a surface may move, in metres; where it lies close to another (a hem, a button); and the eyes and the mouth. */
export const SHAPES = [
  { off: 0.003, close: 0.001, face: 0 },
  { off: 0.005, close: 0.0015, face: 0.0015 },
];
/** How near is close, in metres. */
export const NEAR = { metres: 0.008 };
/** What has to keep its look, as regions (cast-material.js REGIONS): eyes, white, mouth, lens. */
const FACE = new Set([0, 1, 8, 14]);
/**
 * How much each thing counts, as metres of surface moved: a bone's whole hold on a point, a normal (what makes folds and
 * shine: turned by four degrees it counts as 5 mm), a unit of looseness, of tint.
 */
export const WORTH = { bone: 0.05, normal: 0.08, loose: 0.03, tint: 0.01 };

const floats = (accessor) => {
  const n = accessor.getElementSize();
  const out = new Float32Array(n * accessor.getCount());
  const e = [];
  for (let i = 0; i < accessor.getCount(); i++) out.set(accessor.getElement(i, e), i * n);
  return out;
};

/** The same triangles in the order a graphics card draws them fastest. */
function ordered(list) {
  const own = new Uint32Array(list);
  const [remap] = MeshoptEncoder.reorderMesh(own, true, false);
  const back = new Uint32Array(remap.length);
  remap.forEach((to, from) => to !== 0xffffffff && (back[to] = from));
  return own.map((i) => back[i]);
}

/** The points that lie close to a part they are not joined to: a collar on a vest, buttons, a sleeve's end at the hand. */
function closeTo(at, all, key, near) {
  const count = at.length / 3;
  const joined = Uint32Array.from({ length: count }, (_, i) => i);
  const part = (i) => {
    while (joined[i] !== i) i = joined[i] = joined[joined[i]];
    return i;
  };
  const same = new Map();
  for (let i = 0; i < count; i++) same.has(key(i)) ? (joined[part(i)] = part(same.get(key(i)))) : same.set(key(i), i);
  for (let t = 0; t < all.length; t += 3) for (const k of [1, 2]) joined[part(all[t + k])] = part(all[t]);
  const cells = new Map();
  const cell = (i, d = [0, 0, 0]) => d.map((v, k) => Math.floor(at[i * 3 + k] / near) + v).join();
  for (let i = 0; i < count; i++) cells.set(cell(i), [...(cells.get(cell(i)) ?? []), i]);
  const around = [-1, 0, 1].flatMap((x) => [-1, 0, 1].flatMap((y) => [-1, 0, 1].map((z) => [x, y, z])));
  return Uint8Array.from({ length: count }, (_, i) =>
    around.some((d) => cells.get(cell(i, d))?.some((j) => part(j) !== part(i) && Math.hypot(at[i * 3] - at[j * 3], at[i * 3 + 1] - at[j * 3 + 1], at[i * 3 + 2] - at[j * 3 + 2]) < near)) ? 1 : 0
  );
}

/** `metres`: how many of them one unit of the mesh's own points is. */
function simpler(prim, metres, { off, close, face }) {
  const at = floats(prim.getAttribute('POSITION'));
  const normal = floats(prim.getAttribute('NORMAL'));
  const colour = floats(prim.getAttribute('COLOR_0'));
  const all = new Uint32Array(prim.getIndices().getArray());
  const count = at.length / 3;
  const region = (i) => Math.floor(Math.round(colour[i * 4] * 255) / 16);

  // What may not change from one end of an edge to the other: the normal, how loose, how tinted, whose bone.
  const joints = prim.getAttribute('JOINTS_0') && floats(prim.getAttribute('JOINTS_0'));
  const weights = joints && floats(prim.getAttribute('WEIGHTS_0'));
  const bones = joints ? Math.max(...joints) + 1 : 0;
  const width = 5 + bones;
  const more = new Float32Array(count * width);
  for (let i = 0; i < count; i++) {
    more.set(normal.subarray(i * 3, i * 3 + 3), i * width);
    more[i * width + 3] = colour[i * 4 + 1];
    more[i * width + 4] = colour[i * 4 + 2];
    for (let k = 0; k < (joints ? 4 : 0); k++) more[i * width + 5 + joints[i * 4 + k]] += weights[i * 4 + k];
  }
  const worth = [WORTH.normal, WORTH.normal, WORTH.normal, WORTH.loose, WORTH.tint, ...Array(bones).fill(WORTH.bone)].map((m) => m / metres);

  // The face by itself, and what lies close to something, each to its own measure. Where one meets another, neither moves.
  const key = (i) => `${at[i * 3]},${at[i * 3 + 1]},${at[i * 3 + 2]}`;
  const tight = closeTo(at, all, key, NEAR.metres / metres);
  const parts = [[], [], []];
  for (let t = 0; t < all.length; t += 3) {
    const three = all.subarray(t, t + 3);
    parts[FACE.has(region(three[0])) ? 2 : three.some((i) => tight[i]) ? 1 : 0].push(...three);
  }
  const seen = parts.map((list) => new Set(list.map(key)));
  const out = parts.map((list, p) => {
    const most = [off, close, face][p];
    if (!list.length || !most) return list;
    const fixed = Uint8Array.from({ length: count }, (_, i) => (seen.some((s, q) => q !== p && s.has(key(i))) ? 1 : 0));
    return [...MeshoptSimplifier.simplifyWithAttributes(Uint32Array.from(list), at, 3, more, width, worth, fixed, 0, most / metres, ['ErrorAbsolute'])[0]];
  });
  return ordered(out.flat());
}

/** A glTF step: after the points are packed and the triangles ordered (gltf.mjs optimise), before the file is written. */
export function farShapes(shapes = SHAPES) {
  return async (doc) => {
    await MeshoptSimplifier.ready;
    await MeshoptEncoder.ready;
    const sums = Array(shapes.length + 1).fill(0);
    for (const node of doc.getRoot().listNodes()) {
      for (const prim of node.getMesh()?.listPrimitives() ?? []) {
        if (prim.getExtras().shapes) continue;
        // (A skinned mesh is unpacked by its bones, another by its node.)
        const unpack = node.getSkin()?.getInverseBindMatrices().getElement(0, []);
        const metres = unpack ? Math.hypot(unpack[0], unpack[1], unpack[2]) : node.getScale()[0];
        const whole = prim.getIndices().getArray();
        const lists = [whole];
        const said = [[0, whole.length, 0]];
        for (const shape of shapes) {
          const list = simpler(prim, metres, shape);
          // (Not worth a list of its own: the last one goes on.)
          if (list.length > 0.85 * lists.at(-1).length) continue;
          said.push([lists.reduce((n, l) => n + l.length, 0), list.length, shape.off]);
          lists.push(list);
        }
        const joined = new whole.constructor(lists.reduce((n, l) => n + l.length, 0));
        let to = 0;
        for (const list of lists) joined.set(list, to), (to += list.length);
        prim.getIndices().setArray(joined);
        prim.setExtras({ ...prim.getExtras(), shapes: said });
        [0, ...shapes.map((s) => s.off)].forEach((off, i) => (sums[i] += (said.findLast(([, , m]) => m <= off)[1]) / 3));
        if (process.env.FAR_LIST) console.log(`    ${node.getName().padEnd(14)} ${said.map(([, n, m]) => `${n / 3} (${m * 1000} mm)`).join(', ')}`);
      }
    }
    console.log(`  far shapes: ${sums.join(' -> ')} triangles`);
  };
}
