/**
 * The cast: one shared rig and its bodies (public/3d/_shared/people.glb, built
 * by scripts/blender/people_build.py), cloned per figure.
 *
 *  - Colour, cloth, skin and hair: one shader for any outfit (cast-material.js).
 *  - Pieces: hair, hats, glasses and what people carry are rigid meshes
 *    parented to a bone of the figure's own skeleton (bag in the hand, hard
 *    hat on the head). A hi-vis vest is a skinned overlay on the body.
 *  - Shapes: each mesh has simpler ones for when it is far away, between the
 *    same points (scripts/lib/far.mjs). Only a machine that keeps missing
 *    frames draws them (the engine has stepped its quality down), and only
 *    where they lie within half a pixel of the whole one.
 *  - Motion: an AnimationMixer per figure, crossfading clips; walkers follow a
 *    polyline at the speed their stride covers, so feet don't slide.
 *  - Paths use the same arc-length parameter ('along', 0..1) as the Blender
 *    stills (bake_scene.py path_point), so a figure starts exactly where the
 *    poster shows it.
 */
import {
  AnimationClip,
  AnimationMixer,
  BufferAttribute,
  CanvasTexture,
  LoopOnce,
  LoopRepeat,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  PlaneGeometry,
  Quaternion,
  Vector2,
  Vector3,
  Vector4,
} from 'three';
import { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js';

import { asset } from '../core/asset.js';
import { castMaterial, makeSway, weaves } from './cast-material.js';
import { fetchJSON, loadModel } from './stage.js';
import { loadTexture } from './textures.js';

/**
 * Which bones move a vertex, as floats: Direct3D takes no plain bytes for a
 * shader's numbers, and Chrome would build the figures' shader a second time
 * for them, the page waiting, at the moment the first one is drawn.
 */
function floatBones(geometry) {
  const a = geometry.attributes.skinIndex;
  const f = new Float32Array(a.count * 4);
  for (let i = 0; i < a.count; i++) f.set([a.getX(i), a.getY(i), a.getZ(i), a.getW(i)], i * 4);
  geometry.setAttribute('skinIndex', new BufferAttribute(f, 4));
}

/** How a mesh's own y (packed into whole numbers in the file) becomes a height on the figure at rest. */
function heights(mesh) {
  const { position } = mesh.geometry.attributes;
  let lo = 0;
  let hi = 0;
  for (let i = 1; i < position.count; i++) {
    if (position.getY(i) < position.getY(lo)) lo = i;
    if (position.getY(i) > position.getY(hi)) hi = i;
  }
  const at = (i) => mesh.applyBoneTransform(i, new Vector3().fromBufferAttribute(position, i)).applyMatrix4(mesh.matrixWorld).y;
  const k = (at(hi) - at(lo)) / (position.getY(hi) - position.getY(lo));
  return new Vector2(k, at(lo) - k * position.getY(lo));
}

/** How far a simpler shape's surface may lie from the whole one's, in pixels. */
const UNSEEN = 0.5;
/** And once it is drawn, how much further before it is given up: someone at the very line would flicker. */
const KEPT = 1.15;
const view = new Vector4();

/**
 * While `slow()` says the machine falls behind, a mesh is drawn with as few triangles as do at its distance, and its
 * shadow (4 mm a pixel, and soft) with the fewest. Anywhere else it is always the whole one.
 */
function byDistance(mesh, slow) {
  const { geometry } = mesh;
  const { shapes } = geometry.userData; // [first index, how many, metres from the whole one], the whole one first
  if (!shapes) return;
  const use = ([first, count]) => geometry.setDrawRange(first, count);
  const whole = () => use(shapes[0]); // (between pictures: a click is tested against it)
  const drawn = new WeakMap(); // which one each camera had last
  mesh.onBeforeRender = (renderer, scene, camera) => {
    if (!slow()) return;
    const e = camera.matrixWorldInverse.elements;
    const at = mesh.matrixWorld.elements;
    const away = -(e[2] * at[12] + e[6] * at[13] + e[10] * at[14] + e[14]);
    const metre = (renderer.getCurrentViewport(view).w / 2) * (camera.projectionMatrix.elements[5] / Math.max(0.1, away)); // (in pixels)
    const last = drawn.get(camera) ?? 0;
    const now = shapes.findLastIndex(([, , off], i) => off * metre <= UNSEEN * (i <= last ? KEPT : 1));
    if (now !== last) drawn.set(camera, now);
    use(shapes[now]);
  };
  mesh.onBeforeShadow = () => slow() && use(shapes.at(-1));
  mesh.onAfterRender = mesh.onAfterShadow = whole;
  whole();
}

let shared = null;

export async function loadPeople(base = '/3d/_shared/') {
  if (shared) return shared;
  shared = (async () => {
    const meta = await fetchJSON(asset(`${base}people.json`));
    const url = (name) => `${base}${name}?v=${meta.hash ?? '0'}`;
    const [gltf, normal, shade] = await Promise.all([loadModel(url('people.glb')), loadTexture(url('people-normal.webp')), loadTexture(url('people-shade.webp'))]);
    normal.anisotropy = shade.anisotropy = 4;
    const cloth = { normal, shade, weave: weaves(), metres: meta.metres };
    gltf.scene.updateMatrixWorld(true);
    const clips = new Map(gltf.animations.map((c) => [c.name, c]));
    // Arms held in, hands together in front (the queueing pose's arms
    // alone, the narrowest of the clips: 20 cm to the side where the walk
    // swings 25): blended over any clip when someone squeezes past a fixture
    // or a person, so the swing doesn't clip.
    const held = clips.get('queue');
    if (held) {
      const arms = held.tracks.filter((t) => /^(upperarm|forearm|hand)[LR]\./.test(t.name));
      if (arms.length) clips.set('arms_in', new AnimationClip('arms_in', held.duration, arms));
    }
    // The rigid pieces (hair, hats, what people carry), by name.
    const pieces = new Map();
    gltf.scene.traverse((o) => {
      if (o.isSkinnedMesh) {
        floatBones(o.geometry);
        o.geometry.userData.rest = heights(o);
      }
      if (o.isMesh && !o.isSkinnedMesh && meta.attachments?.[o.name]) pieces.set(o.name, o);
    });
    return { gltf, clips, meta, pieces, cloth };
  })();
  return shared;
}

let blobTex = null;
function blob() {
  if (!blobTex) {
    const c = document.createElement('canvas');
    c.width = c.height = 64;
    // (Drawn once, so by the CPU: for the graphics card Chrome would first build a program, and the page stands still up to 0.1 s.)
    const g = c.getContext('2d', { willReadFrequently: true });
    const grd = g.createRadialGradient(32, 32, 2, 32, 32, 32);
    // Contact darkening only: the real shadow comes from the key light.
    grd.addColorStop(0, 'rgba(0,0,0,0.4)');
    grd.addColorStop(0.5, 'rgba(0,0,0,0.16)');
    grd.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = grd;
    g.fillRect(0, 0, 64, 64);
    blobTex = new CanvasTexture(c);
  }
  const m = new Mesh(new PlaneGeometry(0.46, 0.46), new MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false }));
  m.rotation.x = -Math.PI / 2;
  m.position.y = 0.016;
  m.renderOrder = 1;
  return m;
}

/** Arc-length parametrised polyline, three.js coordinates ([x, y, z] points). */
export class Path {
  constructor(points) {
    this.pts = points.map((p) => new Vector3(...p));
    this.lens = [];
    this.total = 0;
    for (let i = 0; i < this.pts.length - 1; i++) {
      const l = this.pts[i].distanceTo(this.pts[i + 1]);
      this.lens.push(l);
      this.total += l;
    }
  }

  /** Position and unit tangent at `along` (0..1, wraps). */
  at(along, pos = new Vector3(), tan = new Vector3()) {
    let d = (((along % 1) + 1) % 1) * this.total;
    for (let i = 0; i < this.lens.length; i++) {
      const l = this.lens[i];
      if (d <= l || i === this.lens.length - 1) {
        const t = l ? d / l : 0;
        pos.lerpVectors(this.pts[i], this.pts[i + 1], t);
        tan.subVectors(this.pts[i + 1], this.pts[i]).normalize();
        return { pos, tan };
      }
      d -= l;
    }
    return { pos: pos.copy(this.pts[0]), tan: tan.set(0, 0, 1) };
  }
}

/** three.js strips '.' and other reserved characters from node names. */
const boneName = (n) => n.replace(/[[\].:/]/g, '').replace(/\s/g, '_');

/**
 * One figure from a scene.json cast entry:
 *   { body: 'body_a' | 'body_a+vest', hair?: 'quiff', wear?: ['hat', 'glasses'],
 *     carry?: ['bag'], outfit, clip, path?, along?, at?, face?, phase?, speed?, scale? }
 * `slow()`: does the machine fall behind, now (byDistance above)?
 */
export function makeFigure(people, entry, paths, slow = () => false) {
  const root = cloneSkinned(people.gltf.scene);
  const [bodyName, extra] = String(entry.body).split('+');
  const material = castMaterial(people.cloth, entry.outfit, root.getObjectByName(bodyName)?.geometry.userData.rest ?? new Vector2(1, 0));
  material.userData.fades = true; // (setFade() below; made ready for by prepare.js)
  const vestName = extra === 'vest' ? `vest_${bodyName.split('_')[1]}` : null;
  const rigid = people.meta.attachments ?? {};
  let mesh = null;
  const drop = [];
  root.traverse((o) => {
    if (o.isSkinnedMesh) {
      if ((o.name === bodyName && !mesh) || o.name === vestName) {
        if (o.name === bodyName) mesh = o;
        o.material = material;
        o.frustumCulled = false; // bounds don't follow the pose
        o.castShadow = true;
        byDistance(o, slow);
      } else drop.push(o);
    } else if (o.isMesh && rigid[o.name]) {
      drop.push(o); // re-added below, on its bone, if this figure has it
    }
  });
  drop.forEach((o) => o.removeFromParent());
  if (!mesh) throw new Error(`no body ${bodyName} in people.glb`);
  root.updateMatrixWorld(true); // the clone is at rest and at the origin: bone matrices are rest poses

  // Hair and pieces: the shared geometry, placed on the bone with that bone's
  // inverse bind matrix, so each sits exactly where Blender modelled it at
  // rest and moves with the bone from then on.
  const pieces = [entry.hair && `hair_${entry.hair}`, ...(entry.wear ?? []), ...(entry.carry ?? [])].filter(Boolean);
  for (const name of pieces) {
    const src = people.pieces.get(name);
    const bone = mesh.skeleton.getBoneByName(boneName(rigid[name] ?? ''));
    if (!src || !bone) continue;
    const m = new Mesh(src.geometry, material);
    // In the figure's own space, at rest: the piece where Blender put it (its
    // node matrix also carries meshopt's dequantisation), seen from the bone.
    // Not the skin's inverse bind matrices: those absorb the body's own
    // quantisation, which is not the piece's.
    src.updateMatrix();
    new Matrix4().copy(bone.matrixWorld).invert().multiply(src.matrix).decompose(m.position, m.quaternion, m.scale);
    m.castShadow = false; // the body's shadow is enough; hair and pieces would double the pass
    m.name = name;
    byDistance(m, slow);
    bone.add(m);
  }
  if (entry.scale) root.scale.setScalar(entry.scale);

  // A hand closes round what it holds: what it holds comes and goes (the scenes show and hide it).
  const { uHands, uSway, uSwayHair } = material.userData.cast;
  const holds = ['L', 'R'].map((s) => (mesh.skeleton.getBoneByName(boneName(`hand.${s}`))?.children ?? []).filter((o) => o.isMesh && people.meta.gripped?.includes(o.name)));
  const vest = vestName ? root.getObjectByName(vestName) : null;
  const hands = () => {
    uHands.value[5] = vest?.visible ? 0 : 1; // the cloth under a vest is drawn without it
    holds.forEach((things, i) => {
      const shut = things.some((o) => o.visible) ? 1 : 0;
      uHands.value[1 + 2 * i] = 1 - shut;
      uHands.value[2 + 2 * i] = shut;
    });
  };
  hands();

  const shadow = blob();
  root.add(shadow);

  // The head turns toward what the person is looking at, on top of whatever
  // the clip does: undone before each mixer update, so it never accumulates.
  const head = mesh.skeleton.getBoneByName('head');
  const lookQ = new Quaternion();
  const undoQ = new Quaternion();
  const up = new Vector3(0, 1, 0);
  let lookYaw = 0;
  let lookWant = 0;
  const right = new Vector3(1, 0, 0);
  const upQ = new Quaternion();
  let lookUp = 0;
  let upWant = 0;
  // The shoulders turn to squeeze past someone (the chest about the spine);
  // the head turns back by as much, so the gaze stays where it was.
  const chest = mesh.skeleton.getBoneByName('chest');
  const twistQ = new Quaternion();
  let twistYaw = 0;
  let twistWant = 0;

  const hips = mesh.skeleton.getBoneByName('hips');
  const swayCloth = makeSway(uSway.value);
  const swayHair = makeSway(uSwayHair.value, { hertz: 1.7, damp: 0.14, most: 0.09 });

  const mixer = new AnimationMixer(root);
  const actions = new Map();
  const action = (name) => {
    if (!actions.has(name)) {
      const c = people.clips.get(name);
      if (!c) throw new Error(`no clip ${name}`);
      const a = mixer.clipAction(c);
      // A fall and a getting-up happen once and hold their last pose.
      if (people.meta.clips?.[name]?.loop === false) {
        a.setLoop(LoopOnce, 1);
        a.clampWhenFinished = true;
      } else a.setLoop(LoopRepeat, Infinity);
      actions.set(name, a);
    }
    return actions.get(name);
  };
  let current = action(entry.clip);
  current.play();
  // Arms in: weighted over the clip (0, not at all, while there's room).
  const armsIn = people.clips.has('arms_in') ? mixer.clipAction(people.clips.get('arms_in')) : null;
  let tuckK = 0;
  let tuckWant = 0;
  if (armsIn) {
    armsIn.setLoop(LoopRepeat, Infinity);
    armsIn.setEffectiveWeight(0);
    armsIn.play();
  }
  // Start exactly at the poster's pose.
  current.time = (entry.phase ?? 0) * current.getClip().duration;

  const path = entry.path ? new Path(paths[entry.path]) : null;
  const stride = people.meta.walkStride ?? 1.0;
  const walkSecs = people.clips.get('walk')?.duration ?? 1.07;
  let along = entry.along ?? 0;
  const pos = new Vector3();
  const tan = new Vector3();
  if (path) {
    path.at(along, pos, tan);
    root.position.copy(pos);
    root.rotation.y = Math.atan2(tan.x, tan.z);
  } else if (entry.at) {
    root.position.set(entry.at[0], 0, entry.at[2]);
    root.rotation.y = ((entry.face ?? 0) * Math.PI) / 180;
  }

  return {
    root,
    mesh,
    material,
    contact: shadow,
    vest,
    get along() {
      return along;
    },
    get clip() {
      return current.getClip().name;
    },
    play(name, fade = 0.3) {
      const next = action(name);
      if (next === current) return;
      next.reset().setEffectiveTimeScale(1).play();
      current.crossFadeTo(next, fade, false);
      current = next;
    },
    /** The hand with nothing in it, the right one first: 'R', 'L', or null (both full, or a box held). */
    get freeHand() {
      if (current.getClip().name === 'carry' || mesh.skeleton.getBoneByName('chest')?.children.some((o) => o.isMesh && o.visible)) return null;
      return ['R', 'L'].find((s) => !mesh.skeleton.getBoneByName(boneName(`hand.${s}`))?.children.some((o) => o.isMesh && o.visible)) ?? null;
    },
    /**
     * Fade the whole figure (body, hair, what they carry, contact shadow):
     * 0 gone, 1 solid. Used only inside portals, so nobody pops in or out.
     */
    setFade(k) {
      const see = k < 0.999;
      if (material.transparent !== see) {
        material.transparent = see;
        material.needsUpdate = true;
      }
      material.opacity = k;
      shadow.material.opacity = (shadow.userData.base ??= shadow.material.opacity) * k;
      mesh.castShadow = k > 0.5;
    },
    /** Playback rate of the current clip (the crowd paces the walk by speed). */
    setTimeScale(s) {
      current.setEffectiveTimeScale(s);
    },
    /** Head yaw (radians, relative to the body) and how far up it looks, eased toward. */
    look(yaw, lift = 0) {
      lookWant = Math.max(-0.9, Math.min(0.9, yaw));
      upWant = Math.max(0, Math.min(0.75, lift));
    },
    /** Shoulders turned (radians about the spine, relative to the hips), eased toward. */
    twist(yaw) {
      twistWant = Math.max(-0.6, Math.min(0.6, yaw));
    },
    /** Arms held in, 0 (swinging freely) to 1 (hands together in front, most of the way), eased toward. */
    tuck(k) {
      tuckWant = Math.max(0, Math.min(1, k));
    },
    update(dt) {
      // Undo last frame's additions before the clip poses the bones again.
      if (head && lookUp) head.quaternion.multiply(upQ.setFromAxisAngle(right, lookUp));
      if (head && lookYaw - twistYaw) head.quaternion.multiply(undoQ.setFromAxisAngle(up, -(lookYaw - twistYaw)));
      if (chest && twistYaw) chest.quaternion.multiply(undoQ.setFromAxisAngle(up, -twistYaw));
      if (armsIn) {
        tuckK += (tuckWant - tuckK) * (1 - Math.exp(-dt * 8));
        if (tuckK < 1e-3) tuckK = 0;
        // Blended with the clip by weight, w / (1 + w) of the way to the held
        // arms: three quarters at half a tuck, all but a little at a full one.
        armsIn.setEffectiveWeight(12 * tuckK * tuckK);
      }
      mixer.update(dt);
      lookYaw += (lookWant - lookYaw) * (1 - Math.exp(-dt * 5));
      lookUp += (upWant - lookUp) * (1 - Math.exp(-dt * 8));
      if (lookUp < 1e-3) lookUp = 0;
      twistYaw += (twistWant - twistYaw) * (1 - Math.exp(-dt * 6));
      if (Math.abs(lookYaw) < 1e-3) lookYaw = 0;
      if (Math.abs(twistYaw) < 1e-3) twistYaw = 0;
      if (chest && twistYaw) chest.quaternion.multiply(twistQ.setFromAxisAngle(up, twistYaw));
      if (head && lookYaw - twistYaw) head.quaternion.multiply(lookQ.setFromAxisAngle(up, lookYaw - twistYaw));
      if (head && lookUp) head.quaternion.multiply(upQ.setFromAxisAngle(right, -lookUp));
      if (path && current.getClip().name === 'walk') {
        // The distance one walk cycle covers, over the time it takes.
        const speed = (stride / walkSecs) * (entry.speed ?? 1) * current.getEffectiveTimeScale();
        along += (speed * dt) / path.total;
        path.at(along, pos, tan);
        root.position.copy(pos);
        const want = Math.atan2(tan.x, tan.z);
        let dy = want - root.rotation.y;
        dy = Math.atan2(Math.sin(dy), Math.cos(dy));
        root.rotation.y += dy * Math.min(1, dt * 8); // turn corners, don't snap
      }
      hands();
      // (From where the last picture had them: the bones move on when the next is drawn.)
      if (hips) swayCloth(hips, dt);
      if (head) swayHair(head, dt);
    },
    /** Seconds left in a one-shot clip (0 once it has finished, or for a loop). */
    get remaining() {
      const c = current.getClip();
      return current.loop === LoopOnce ? Math.max(0, c.duration - current.time) : 0;
    },
    dispose() {
      mixer.stopAllAction();
      mixer.uncacheRoot(root);
      // Each clone has its own skeleton, and three keeps its bones in a GPU
      // texture that only skeleton.dispose() releases.
      root.traverse((o) => o.isSkinnedMesh && o.skeleton.dispose());
      material.dispose();
      shadow.geometry.dispose();
      shadow.material.dispose();
    },
  };
}
