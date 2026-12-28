// every triangle of the store in three.js metres, with its material's colour
import { createRequire } from 'node:module';
const req = createRequire('C:/Users/asus/Desktop/repos/MINE/portfolio/package.json');
const { pathToFileURL } = await import('node:url');
const imp = (m) => import(pathToFileURL(req.resolve(m)).href);
const core = await imp('@gltf-transform/core'); const NodeIO = core.NodeIO ?? core.default.NodeIO;
const ext = await imp('@gltf-transform/extensions'); const ALL_EXTENSIONS = ext.ALL_EXTENSIONS ?? ext.default.ALL_EXTENSIONS;
const mo = await imp('meshoptimizer'); const MeshoptDecoder = mo.MeshoptDecoder ?? mo.default.MeshoptDecoder;
import fs from 'node:fs';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(`public/3d/${process.argv[3] ?? 'retail-analytics'}/scene.glb`);
const mul = (a, b) => { const o = new Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c * 4 + r] += a[k * 4 + r] * b[c * 4 + k]; return o; };
const trs = (t, q, s) => { const [x, y, z, w] = q; return [(1 - 2 * (y * y + z * z)) * s[0], 2 * (x * y + z * w) * s[0], 2 * (x * z - y * w) * s[0], 0, 2 * (x * y - z * w) * s[1], (1 - 2 * (x * x + z * z)) * s[1], 2 * (y * z + x * w) * s[1], 0, 2 * (x * z + y * w) * s[2], 2 * (y * z - x * w) * s[2], (1 - 2 * (x * x + y * y)) * s[2], 0, t[0], t[1], t[2], 1]; };
const P = [], C = [], names = [];
for (const n of doc.getRoot().listNodes()) {
  const m = n.getMesh(); if (!m) continue;
  const W = n.getWorldMatrix(); const inst = n.getExtension('EXT_mesh_gpu_instancing');
  let Ms = [W];
  if (inst) { const T = inst.getAttribute('TRANSLATION'), R = inst.getAttribute('ROTATION'), S = inst.getAttribute('SCALE'); Ms = []; const N = (T || R || S).getCount(); for (let i = 0; i < N; i++) Ms.push(mul(W, trs(T ? T.getElement(i, []) : [0, 0, 0], R ? R.getElement(i, []) : [0, 0, 0, 1], S ? S.getElement(i, []) : [1, 1, 1]))); }
  for (const p of m.listPrimitives()) {
    if (p.getMode() !== 4) continue;
    const a = p.getAttribute('POSITION'), ix = p.getIndices(), mat = p.getMaterial(); const f = mat ? mat.getBaseColorFactor() : [1, 1, 1, 1];
    const n3 = ix ? ix.getCount() : a.getCount(); const v = [];
    for (const M of Ms) for (let i = 0; i < n3; i++) { a.getElement(ix ? ix.getScalar(i) : i, v); P.push(M[0] * v[0] + M[4] * v[1] + M[8] * v[2] + M[12], M[1] * v[0] + M[5] * v[1] + M[9] * v[2] + M[13], M[2] * v[0] + M[6] * v[1] + M[10] * v[2] + M[14]); if (i % 3 === 0) { C.push(...f); names.push(n.getName() + '|' + (mat ? mat.getName() : '')); } }
  }
}
const uniq = [...new Set(names)]; const id = new Map(uniq.map((x, i) => [x, i]));
fs.writeFileSync(process.argv[2] + '/store_p.f32', Buffer.from(new Float32Array(P).buffer)); fs.writeFileSync(process.argv[2] + '/store_c.f32', Buffer.from(new Float32Array(C).buffer));
fs.writeFileSync(process.argv[2] + '/store_n.json', JSON.stringify({ names: uniq, ids: names.map((x) => id.get(x)) }));
console.log(P.length / 9, 'triangles', uniq.length, 'parts');
