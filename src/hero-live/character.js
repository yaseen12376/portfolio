/**
 * The live hero's body: public/hero/live/hero.glb (scripts/blender/hero/
 * realtime.py) with the rig, the morphs and the materials made ready, and
 * the few things the motion layers drive:
 *
 *  - bones, in Blender's own terms: a pose is XYZ Euler degrees in each
 *    bone's rest axes, as clips.py writes it (three.js names that order
 *    'ZYX'). q = rest * base * additive, so procedural layers ride on top of
 *    a clip without fighting it.
 *  - morphs: the face channels by name (face.py), the blink through its
 *    half-way shape so the lid follows its arc, the squint giving way as the
 *    lid closes (as rig.face_group does).
 *  - eyes: each eye pivot turned to look at a point, limited to the eye's
 *    range in the head (what's beyond it the head has to turn for).
 */
import {
  BufferAttribute,
  ClampToEdgeWrapping,
  Euler,
  LinearFilter,
  LinearMipmapLinearFilter,
  Matrix3,
  Matrix4,
  NoColorSpace,
  PropertyBinding,
  Quaternion,
  RepeatWrapping,
  SRGBColorSpace,
  TextureLoader,
  Vector3,
} from 'three';
import { uniform } from 'three/tsl';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

import {
  BAKED,
  CONTACT,
  EYE,
  HAIR,
  bakedMaterial,
  corneaMaterial,
  depthPrepass,
  eyeMaterial,
  hairMaterial,
  knitMaterial,
  setBakedLight,
  setHairLive,
  skinMaterial,
  standardMaterial,
} from './materials.js';
import { STRAND, attachToBone, loadStrands, strandMesh } from './strands.js';
import { loadHairSplats } from './splats.js';
import { quiet, quietly } from './quiet.js';

const DEG = Math.PI / 180;
const sanitize = (n) => PropertyBinding.sanitizeNodeName(n);
const _e = new Euler();
const _q1 = new Quaternion();
const _q2 = new Quaternion();
const _q3 = new Quaternion();
const _v1 = new Vector3();
const _m4 = new Matrix4();
const _v2 = new Vector3();

export const BONES = ['hips', 'spine', 'chest', 'neck', 'head', 'clavicle.L', 'clavicle.R', 'upper_arm.L', 'upper_arm.R',
  'forearm.L', 'forearm.R', 'hand.L', 'hand.R', 'thigh.L', 'thigh.R', 'shin.L', 'shin.R', 'foot.L', 'foot.R'];

/** Per vertex: its strand's centre, direction there, and signed half-width. */
function cardFrames(mesh) {
  const g = mesh.geometry;
  const pos = g.attributes.position.array;
  const uv = g.attributes.uv;
  const N = uv.count;
  let npts = 1;
  while (npts < N && Math.abs(uv.getX(npts) - uv.getX(0)) < 0.5) npts++;
  const per = 2 * npts;
  const nrm = g.attributes.normal.array;
  const C = new Float32Array(N * 3);
  const T = new Float32Array(N * 3);
  const S = new Float32Array(N);
  const X = new Float32Array(N * 4);
  const c = (k, j, out) => {
    const a = (k * per + j) * 3;
    const b = (k * per + j + npts) * 3;
    out[0] = (pos[a] + pos[b]) / 2;
    out[1] = (pos[a + 1] + pos[b + 1]) / 2;
    out[2] = (pos[a + 2] + pos[b + 2]) / 2;
    return out;
  };
  const p0 = [0, 0, 0];
  const p1 = [0, 0, 0];
  const m = [0, 0, 0];
  for (let k = 0; k < N / per; k++) {
    for (let j = 0; j < npts; j++) {
      const a = k * per + j;
      const b = a + npts;
      c(k, j, m);
      c(k, Math.max(0, j - 1), p0);
      c(k, Math.min(npts - 1, j + 1), p1);
      let tx = p1[0] - p0[0];
      let ty = p1[1] - p0[1];
      let tz = p1[2] - p0[2];
      const tl = Math.hypot(tx, ty, tz) || 1;
      tx /= tl;
      ty /= tl;
      tz /= tl;
      const hw = Math.hypot(pos[b * 3] - pos[a * 3], pos[b * 3 + 1] - pos[a * 3 + 1], pos[b * 3 + 2] - pos[a * 3 + 2]) / 2;
      for (const [v, sgn] of [
        [a, -1],
        [b, 1],
      ]) {
        C.set(m, v * 3);
        T[v * 3] = tx;
        T[v * 3 + 1] = ty;
        T[v * 3 + 2] = tz;
        S[v] = sgn * hw;
        // Across the strand, square to the shading normal: the direction
        // the sheen stretches. Left to three, it came from the turned
        // card's screen slopes, out of square with the normal, and the
        // highlight broke into pale streaks.
        const nx = nrm[v * 3];
        const ny = nrm[v * 3 + 1];
        const nz = nrm[v * 3 + 2];
        let ax = ny * tz - nz * ty;
        let ay = nz * tx - nx * tz;
        let az = nx * ty - ny * tx;
        const al = Math.hypot(ax, ay, az);
        if (al < 1e-4) {
          ax = 1;
          ay = az = 0;
        } else {
          ax /= al;
          ay /= al;
          az /= al;
        }
        X.set([ax, ay, az, 1], v * 4);
      }
    }
  }
  g.setAttribute('hairCenter', new BufferAttribute(C, 3));
  g.setAttribute('hairTangent', new BufferAttribute(T, 3));
  g.setAttribute('hairSide', new BufferAttribute(S, 1));
  g.setAttribute('tangent', new BufferAttribute(X, 4));
}

/**
 * A shade per card, so the hair breaks into strands and clumps instead of
 * one smooth shell. Cards are consecutive runs of vertices (one edge's
 * points, then the other's; the exporter keeps the order), so a card's
 * index is its first vertex over its size.
 */
function cardShades(mesh, seed = 7) {
  const g = mesh.geometry;
  const uv = g.attributes.uv;
  let npts = 1;
  while (npts < uv.count && Math.abs(uv.getX(npts) - uv.getX(0)) < 0.5) npts++;
  const per = 2 * npts;
  const col = new Float32Array(uv.count * 3);
  let s = seed >>> 0;
  const rnd = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
  const [lo, hi] = HAIR.spread;
  for (let c = 0; c < uv.count / per; c++) {
    const b = lo + (hi - lo) * rnd();
    const warm = 1 + (rnd() - 0.5) * 0.12; // a little red in some, less in others
    for (let i = c * per; i < Math.min(uv.count, (c + 1) * per); i++) {
      col[i * 3] = b * warm;
      col[i * 3 + 1] = b;
      col[i * 3 + 2] = b / warm;
    }
  }
  g.setAttribute('color', new BufferAttribute(col, 3));
}

export async function loadHero(base = '/hero/live/') {
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const [gltf, meta, clips] = await Promise.all([
    quietly(loader, base + 'hero.glb'),
    quiet(base + 'hero.json').then((r) => r.json()),
    quiet(base + 'clips.json').then((r) => r.json()),
  ]);
  // Contact shading maps (baked beside the GLB; glTF's occlusion slot needs
  // a special node in Blender, and three's would only dim ambient light).
  const tl = new TextureLoader();
  await Promise.all(
    Object.values(meta.parts).flatMap((p) =>
      [
        ['ao', 'aoTex'],
        ['hair_shadow', 'hairShadowTex'],
      ]
        .filter(([k]) => p[k])
        .map(async ([k, into]) => {
          const t = await quietly(tl, base + p[k]);
          t.flipY = false; // the GLB's convention: its UVs are flipped on export
          t.colorSpace = NoColorSpace;
          t.channel = 0;
          p[into] = t;
        }),
    ),
  );
  // Cycles' light on each part, per stop (stage 2: realtime.py bake_lighting).
  if (OPTS.baked) {
    const hl = new HDRLoader();
    await Promise.all(
      Object.values(meta.parts).flatMap((p) =>
        Object.entries(p.light ?? {}).map(async ([stop, file]) => {
          const t = await quietly(hl, base + file);
          t.flipY = false; // as the PNG bakes: row 0 at v = 0
          t.colorSpace = NoColorSpace;
          t.generateMipmaps = true;
          t.minFilter = LinearMipmapLinearFilter;
          t.magFilter = LinearFilter;
          t.anisotropy = 8;
          t.needsUpdate = true;
          (p.lightTex ??= {})[stop] = t;
        }),
      ),
    );
  }
  // The eyes' paint and Cycles' light on them (stage 3: realtime.py
  // eye_spheres): lat-long maps, looked up by direction (eyeMaterial).
  if (OPTS.baked && OPTS.eyes && meta.eyes) {
    const hl = new HDRLoader();
    const latlong = (t, cs) => {
      t.flipY = false; // row 0 at the pole the iris sits on (v = theta / pi)
      t.colorSpace = cs;
      t.wrapS = RepeatWrapping; // round the eye's axis: no seam
      t.wrapT = ClampToEdgeWrapping;
      t.generateMipmaps = false; // the wrap jumps u by 1: no mip to pick there
      t.minFilter = t.magFilter = LinearFilter;
      t.needsUpdate = true;
      return t;
    };
    await Promise.all(
      Object.values(meta.eyes).map(async (e) => {
        e.colorTex = latlong(await quietly(tl, base + e.color), SRGBColorSpace);
        if (e.lid) e.lidTex = latlong(await quietly(tl, base + e.lid), NoColorSpace);
        e.lightTex = {};
        for (const [stop, file] of Object.entries(e.light ?? {})) e.lightTex[stop] = latlong(await quietly(hl, base + file), NoColorSpace);
      }),
    );
  }
  // The head hair as strands (stage 3), in place of its cards.
  const strands = OPTS.strands
    ? await Promise.all(Object.values(meta.strands ?? {}).map((info) => loadStrands(base, info)))
    : [];
  // The head hair as Gaussian splats, per stop (stage 4, ?splats=1), where
  // the export has them; the strands stay for a stop without.
  const splats = {};
  if (OPTS.splats && meta.splats) {
    await Promise.all(Object.entries(meta.splats).map(async ([stop, info]) => {
      splats[stop] = await loadHairSplats(base, { ...info, stop });
    }));
  }
  return new Character(gltf.scene, meta, clips, strands, splats);
}

// Page switches for comparisons (?baked=0, ?strands=0 or a share to keep,
// ?hairshadow=0: the skin's baked hair shadow only, not moved live; ?eyes=0:
// the eyeballs without their stage 3 paint, light and refraction).
const OPTS = (() => {
  const q = typeof location !== 'undefined' ? new URLSearchParams(location.search) : new URLSearchParams();
  const s = q.get('strands');
  if (s !== null && s !== '0' && Number(s) > 0) STRAND.keep = Number(s);
  const sp = q.get('split');
  if (sp !== null && Number(sp) >= 1) STRAND.split = Number(sp);
  return {
    baked: q.get('baked') !== '0',
    strands: s !== '0',
    hairShadow: q.get('hairshadow') !== '0',
    eyes: q.get('eyes') !== '0',
    splats: q.get('splats') === '1',
  };
})();

export class Character {
  constructor(root, meta, clips, strands = [], splats = {}) {
    this.root = root;
    this.meta = meta;
    this.clips = clips;
    this.bones = {};
    this.rest = {};
    root.traverse((o) => {
      if (o.isBone) {
        this.bones[o.name] = o;
        this.rest[o.name] = o.quaternion.clone();
      }
    });
    this.morphs = {};
    this.parts = {};
    root.traverse((o) => {
      if (!o.isMesh) return;
      if (o.morphTargetDictionary) {
        for (const [k, i] of Object.entries(o.morphTargetDictionary)) (this.morphs[k] ??= []).push([o, i]);
      }
      const info = meta.parts[o.name] ?? meta.parts[o.parent?.name] ?? null;
      if (info) this.parts[o.name] = { mesh: o, ...info };
      o.frustumCulled = false; // skinned bounds don't follow the pose
    });
    this._materials();
    this.baked = Object.values(this.parts).some((p) => p.lightTex);
    this.strands = this._strands(strands);
    // Splat hair, hung on the head bone like the strands (same rest space).
    this.splats = splats;
    for (const mesh of Object.values(splats)) {
      attachToBone(mesh, this.root, this.bone('head'));
      mesh.visible = false;
    }
    this.pivots = meta.pivots.map((n) => {
      const p = root.getObjectByName(sanitize(n));
      return { node: p, rest: p.quaternion.clone() };
    });
    this.hands = {
      fist: root.getObjectByName('rt_hand_R'),
      open: root.getObjectByName('rt_hand_open_R'),
      openL: root.getObjectByName('rt_hand_open_L'),
    };
    if (this.hands.openL) this.hands.openL.visible = false;
    this.setHand('fist');
    // Bone axes: the exporter keeps Blender's (Y along the bone, Z forward on
    // the upright ones) unless it converted them for Y-up too. Check on the
    // head: its local Y should point up.
    root.updateMatrixWorld(true);
    const head = this.bone('head');
    head.getWorldQuaternion(_q1);
    const upY = _v1.set(0, 1, 0).applyQuaternion(_q1).y;
    const upZ = _v2.set(0, 0, 1).applyQuaternion(_q1).y;
    this.swizzled = upZ > upY;
    if (this.swizzled) console.warn('[hero-live] bone axes converted to Y-up; swizzling poses');
    this.missing = new Set();
  }

  _materials() {
    for (const [name, p] of Object.entries(this.parts)) {
      const mesh = p.mesh;
      const src = mesh.material;
      const maps = { aoTex: p.aoTex, hairShadowTex: p.hairShadowTex };
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      const lit = p.lightTex?.top ?? p.lightTex?.end;
      if (lit && (p.kind === 'skin' || p.kind === 'cloth')) {
        const look =
          p.kind === 'skin' ? BAKED.skin : /sweater|sleeves/.test(name) ? BAKED.knit : /trousers/.test(name) ? BAKED.trousers : BAKED.plain;
        mesh.material = bakedMaterial(src, lit, look, maps);
        if (p.hidden) mesh.visible = false;
        continue;
      }
      switch (p.kind) {
        case 'skin':
          mesh.material = skinMaterial(src, maps);
          break;
        case 'eye': {
          const side = name.match(/eye_inner_(-?1)/)?.[1];
          const e = side !== undefined ? this.meta.eyes?.[side] : null;
          if (e?.colorTex && e.lightTex?.top) {
            mesh.updateMatrix();
            const gaze = uniform(new Matrix3());
            mesh.material = eyeMaterial(src, {
              colorTex: e.colorTex,
              lightTex: e.lightTex.top,
              lidTex: e.lidTex,
              toPivot: mesh.matrix.clone(),
              gaze,
              cornea: this.meta.cornea,
              radius: e.radius,
            });
            p.lightTex = e.lightTex; // setStop swaps it with the rest
            (this.eyeGaze ??= {})[side] = gaze;
          } else {
            mesh.material = standardMaterial(src);
          }
          break;
        }
        case 'cornea':
          mesh.material = corneaMaterial();
          mesh.castShadow = false;
          mesh.renderOrder = 2;
          break;
        case 'hair':
        case 'facial_hair':
          mesh.material = hairMaterial(src, p.kind);
          if (p.kind === 'hair') {
            cardShades(mesh);
            cardFrames(mesh);
          }
          depthPrepass(mesh);
          // Hair shades the skin through the baked contact shading and the
          // baked hair shadow (it rides the head, so the bakes hold as he
          // turns). As shadow-map casters its cut-outs stipple.
          mesh.castShadow = false;
          break;
        case 'lash':
          mesh.material = hairMaterial(src, p.kind);
          mesh.castShadow = false;
          break;
        case 'cloth':
          mesh.material = /sweater|sleeves/.test(name) ? knitMaterial(src, maps) : standardMaterial(src, { ...maps, contact: CONTACT.cloth });
          break;
        case 'teeth':
          mesh.material = standardMaterial(src, { ...maps, contact: CONTACT.teeth });
          break;
        default:
          mesh.material = standardMaterial(src);
          break;
      }
      if (p.hidden) mesh.visible = false;
    }
  }

  /** The strand sets (head and facial hair), hung on their bone; their cards hidden. */
  _strands(list) {
    const out = [];
    for (const s of list) {
      const bone = this.bone(s.info.bone ?? 'head');
      if (!bone) continue;
      const mesh = strandMesh(s);
      attachToBone(mesh, this.root, bone);
      out.push(mesh);
      // Its cards hidden: the parts made from the same strand object.
      const from = s.info.file.replace(/^strands_|\.bin$/g, '');
      for (const p of Object.values(this.parts)) if (p.from === from) p.mesh.visible = false;
      if (mesh.userData.skinShadow) this.headHair = mesh;
      // The head hair's shadow on the skin, live, as he turns.
      if (mesh.userData.skinShadow && OPTS.hairShadow) {
        for (const p of Object.values(this.parts)) if (p.kind === 'skin') setHairLive(p.mesh.material, mesh.userData.skinShadow);
      }
    }
    return out;
  }

  /** The stop's bakes on every baked part ('top' | 'end'). */
  setStop(which) {
    for (const p of Object.values(this.parts)) {
      if (p.lightTex?.[which]) setBakedLight(p.mesh.material, p.lightTex[which]);
    }
    // The lid the eyes' light was baked with (the frame's own).
    EYE.lid.value.y = this.meta.frames?.[which]?.blink ?? 0;
    // The stop's splat hair in place of the head hair's strands, where it
    // has some. The strands' light compute still runs (stage.render): their
    // shadow on the skin comes from the hair's density grid either way.
    const sp = this.splats?.[which];
    for (const [stop, mesh] of Object.entries(this.splats ?? {})) mesh.visible = stop === which;
    if (this.headHair) this.headHair.visible = !sp;
  }

  bone(name) {
    return this.bones[sanitize(name)];
  }

  _local(q) {
    // Blender bone-local rotation to the exported bone's local frame.
    if (this.swizzled) q.set(q.x, q.z, -q.y, q.w);
    return q;
  }

  /** base, add: [x, y, z] Euler degrees (Blender XYZ) in the bone's rest axes. */
  applyBone(name, base, add) {
    const b = this.bone(name);
    if (!b) {
      if (!this.missing.has(name)) {
        this.missing.add(name);
        console.warn('[hero-live] no bone', name);
      }
      return;
    }
    _q1.setFromEuler(_e.set(base[0] * DEG, base[1] * DEG, base[2] * DEG, 'ZYX'));
    _q2.setFromEuler(_e.set(add[0] * DEG, add[1] * DEG, add[2] * DEG, 'ZYX'));
    b.quaternion.copy(this.rest[b.name]).multiply(this._local(_q1)).multiply(this._local(_q2));
  }

  setMorph(name, v) {
    const list = this.morphs[name];
    if (!list) return false;
    for (const [m, i] of list) m.morphTargetInfluences[i] = v;
    return true;
  }

  /** The face: channel weights, blink 0..1, squint [L, R]. */
  setFace(face, blink, squint) {
    for (const k of Object.keys(this.morphs)) {
      if (k.startsWith('Blink') || k.startsWith('Squint')) continue;
      this.setMorph(k, face[k] ?? 0);
    }
    const b = Math.min(1, Math.max(0, blink));
    // Neutral -> half -> closed, piecewise: the lid moves on an arc, the
    // morphs in straight lines; through the half shape it stays on the ball.
    const lids = {
      Blink_half: b <= 0.5 ? 2 * b : 2 - 2 * b,
      Blink: b <= 0.5 ? 0 : 2 * b - 1,
      SquintL: (squint?.[0] ?? 0) * (1 - b),
      SquintR: (squint?.[1] ?? 0) * (1 - b),
    };
    for (const [k, v] of Object.entries(lids)) this.setMorph(k, v);
    EYE.lid.value.x = b; // the lid's shadow on the whites follows it
    // The strands take the same weights (the lashes their lids').
    const all = { ...face, ...lids };
    for (const m of this.strands ?? []) m.userData.setFace?.(all);
  }

  setHand(which) {
    if (!this.hands.open) return; // (the page's file has the closed one only: scripts/lib/live-pack.mjs)
    if (this.hands.fist) this.hands.fist.visible = which !== 'open';
    if (this.hands.open) this.hands.open.visible = which === 'open';
  }

  /** The head hair's swing: how far its longest strands' tips are pushed
   * (world directions, in scalp radii). Zero: the hair as it was styled. */
  setHairSwing(v) {
    for (const m of this.strands ?? []) m.userData.setSwing?.(v);
  }

  /** Eye centres (world), averaged: where gaze is measured from. */
  eyeMid(out) {
    out.set(0, 0, 0);
    for (const p of this.pivots) out.add(p.node.getWorldPosition(_v1));
    return out.multiplyScalar(1 / this.pivots.length);
  }

  /**
   * Turn both eyes to look at `target` (world), each from its own centre (so
   * they converge on near points), within maxDeg [yaw, pitch] of looking
   * straight out of the head. Returns the mean [yaw, pitch] in degrees.
   */
  aimEyes(target, maxDeg = [32, 22]) {
    let sy = 0;
    let sp = 0;
    for (const p of this.pivots) {
      const { node, rest } = p;
      node.parent.getWorldQuaternion(_q1);
      _q3.copy(_q1).multiply(rest); // the eye looking straight ahead, as the head is now
      node.getWorldPosition(_v1);
      _v2.copy(target).sub(_v1).applyQuaternion(_q3.clone().invert());
      let yaw = Math.atan2(_v2.x, _v2.z) / DEG;
      let pitch = Math.atan2(_v2.y, Math.hypot(_v2.x, _v2.z)) / DEG;
      yaw = Math.max(-maxDeg[0], Math.min(maxDeg[0], yaw));
      pitch = Math.max(-maxDeg[1], Math.min(maxDeg[1], pitch));
      _q2.setFromEuler(_e.set(-pitch * DEG, yaw * DEG, 0, 'YXZ'));
      node.quaternion.copy(rest).multiply(_q2);
      // The eye's turn from rest, for its light (fixed to the head).
      const g = this.eyeGaze?.[node.name.match(/eye_pivot_(-?1)/)?.[1]];
      if (g) g.value.setFromMatrix4(_m4.makeRotationFromQuaternion(_q2));
      sy += yaw;
      sp += pitch;
    }
    const n = this.pivots.length || 1;
    return [sy / n, sp / n];
  }
}
