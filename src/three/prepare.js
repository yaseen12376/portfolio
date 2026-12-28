/**
 * A scene's first picture, made ready in small parts.
 *
 * The first time a thing is drawn costs many times what it does after: its
 * shader is built, its shape and its pictures go to the graphics card, the
 * driver works out how to draw it. For a whole scene in one go that was a
 * second and more in which nothing on the page moved. So it is all done
 * before, a few things a frame, into a target nobody sees.
 */
import { BackSide, DoubleSide, FrontSide, MeshDepthMaterial, Scene } from 'three';

import { breathe, turn } from './pace.js';

/** Things on it are drawn alone (1, 3 and 4 are taken: overlays/lines.js, piece-glass.js). */
const ALONE = 30;
/** Things of a kind drawn already, drawn at once: a millisecond or two of work. */
const HANDFUL = 8;
const NOTHING = new Scene();

const drawn = (o) => o.isMesh || o.isPoints || o.isLine || o.isSprite;
/** Closed meanwhile (slot.js): nobody will see it. */
const closed = (scene) => !scene.children.length || !!scene.userData.closing;
const materials = (o) => [o.material].flat().filter(Boolean);
/** Solid now, but it will fade (a person who leaves: people.js): see-through it takes another shader, first needed in mid-scene. */
const fades = (o) => !!o.material?.userData?.fades && !o.material.transparent;
function seeThrough({ material }, f) {
  Object.assign(material, { transparent: true, needsUpdate: true });
  f();
  Object.assign(material, { transparent: false, needsUpdate: true });
}

/**
 * Ask for the shaders of what `camera` sees of `things`, to be drawn into
 * `target` (null: the screen). The driver's own threads build them, the page
 * going on: built() waits for them. (`scene`: whose lights fall on them,
 * where the things are not a whole scene themselves.)
 *
 * The target matters: three puts tone mapping and sRGB into a shader that
 * draws to the screen, and neither into one that draws into a target. Built
 * for the wrong one it is never used, and the first picture waits for the other.
 */
export function order(renderer, target, things, camera, scene = null) {
  drawingInto(renderer, target, () => {
    renderer.compile(things, camera, scene);
    if (!scene) orderShadows(renderer, things, camera);
  });
}

function drawingInto(renderer, target, f) {
  const was = renderer.getRenderTarget();
  renderer.setRenderTarget(target);
  f();
  renderer.setRenderTarget(was);
}

/** The same for a whole scene, a few milliseconds at a time. (into(): the target, as it is by then.) */
async function orderScene(renderer, into, scene, camera) {
  const things = [];
  scene.traverse((o) => drawn(o) && things.push(o));
  // (To three it is a scene of its own: just this, not what hangs on it.)
  const ask = (o) => order(renderer, into(), { traverse: (f) => f(o), traverseVisible() {} }, camera, scene);
  const faded = new Set();
  for (const o of things) {
    await breathe();
    if (closed(scene)) return;
    ask(o);
    if (!fades(o)) continue;
    const { id } = renderer.properties.get(o.material).currentProgram;
    if (faded.has(id)) continue;
    faded.add(id);
    seeThrough(o, () => ask(o));
    ask(o);
  }
  await breathe();
  drawingInto(renderer, into(), () => orderShadows(renderer, scene, camera));
}

/** The side three draws into a shadow, by the side a material shows. */
const CASTS = { [FrontSide]: BackSide, [BackSide]: FrontSide, [DoubleSide]: DoubleSide };
/** What the shadows' shaders were ordered with, by kind. Kept: a shader that nothing uses any more is thrown away. */
const casters = new Map();

/**
 * three draws all scenes' shadows with one material, which keeps the last picture it was given: a scene's own, thrown away
 * with it, while others go on. Only a cut-out needs one.
 */
function plainShadow(o) {
  if (o.userData.plainShadow) return;
  o.userData.plainShadow = true;
  const before = o.onBeforeShadow; // (a batch works out there what it draws)
  o.onBeforeShadow = function (...a) {
    before.apply(this, a);
    const depth = a[5];
    if (!depth.alphaTest) depth.map = depth.alphaMap = null;
  };
}

/**
 * The shaders that draw a scene's shadows. three makes its material for them
 * itself, out of reach, but takes a shader that is there already over building
 * one: so each kind is ordered with a material like it.
 */
function orderShadows(renderer, scene, camera) {
  let lit = false;
  const kinds = new Map();
  scene.traverseVisible((o) => {
    if (!o.layers.test(camera.layers)) return;
    lit ||= !!(o.isLight && o.castShadow);
    if (!drawn(o) || !o.castShadow) return;
    plainShadow(o);
    for (const m of materials(o)) {
      const side = m.shadowSide ?? CASTS[m.side];
      const cut = m.alphaToCoverage ? 0.5 : m.alphaTest;
      const { normal } = o.geometry.attributes;
      const [map, alphaMap] = cut > 0 ? [m.map, m.alphaMap] : [null, null];
      const kind = [o.type, !!(o.instanceColor ?? o._colorsTexture), !!normal, side, map?.channel, alphaMap?.channel, cut > 0].join();
      if (!kinds.has(kind)) kinds.set(kind, { o, side, map, alphaMap, alphaTest: cut });
    }
  });
  if (!lit) return;
  for (const [kind, { o, ...like }] of kinds) {
    const caster = casters.get(kind) ?? new MeshDepthMaterial();
    casters.set(kind, Object.assign(caster, like));
    const { material } = o;
    o.material = caster;
    renderer.compile(o, camera, scene);
    o.material = material;
    Object.assign(caster, { map: null, alphaMap: null }); // (its scene's own, which goes)
  }
}

/**
 * Every shader ordered so far is built, and three has asked the driver what is
 * in it, which it does on first use, a few milliseconds each. (three's own
 * compileAsync waits for one shader a material, and a see-through one drawn
 * from both sides has two.)
 */
export async function built(renderer) {
  const ordered = new Set(renderer.info.programs);
  // (Some may go meanwhile: with their scene, or all of them with a lost context.)
  const there = () => renderer.info.programs.filter((p) => ordered.has(p));
  while (!there().every((p) => p.isReady())) await new Promise((r) => setTimeout(r, 10));
  for (const p of ordered) {
    await breathe();
    if (!renderer.info.programs.includes(p)) continue;
    p.getUniforms();
    p.getAttributes();
  }
}

/** Until the driver has no shader on its way: one thrown away before it is built, Chrome goes on asking for. */
export async function allBuilt(renderer) {
  const late = performance.now() + 3000;
  while (performance.now() < late && !renderer.info.programs.every((p) => p.isReady())) await new Promise((r) => setTimeout(r, 10));
}

/** The pictures a material is drawn with. */
const pictures = (m) => [...Object.values(m), ...Object.values(m.uniforms ?? {}).map((u) => u?.value)].filter((v) => v?.isTexture && !v.isRenderTargetTexture && !v.isDepthTexture);
/** How a shape is laid out in memory, which the driver builds a shader's input for. */
const layout = (g) => Object.entries(g.attributes).map(([k, a]) => `${k}${(a.array ?? a.data.array).constructor.name}${a.itemSize}${a.normalized}`).join();

/** Hand over what pictures are left, then draw all there is for `camera` into into(), a little at a time. */
async function rehearse(renderer, into, scene, camera) {
  scene.updateMatrixWorld();
  const kinds = new Map();
  const things = [];
  const lights = [];
  const left = new Set();
  const figures = [];
  scene.traverseVisible((o) => {
    if (!o.layers.test(camera.layers)) return;
    if (o.isLight) lights.push(o);
    if (!drawn(o)) return;
    things.push(o);
    if (o.isSkinnedMesh && !o.boundingSphere) figures.push(o);
    for (const m of materials(o)) {
      pictures(m).forEach((t) => left.add(t));
      const kind = `${renderer.properties.get(m).currentProgram?.id} ${o.castShadow} ${layout(o.geometry)}`;
      if (!kinds.has(kind)) kinds.set(kind, o);
    }
  });
  for (const t of left) {
    await breathe();
    if (closed(scene)) return;
    renderer.initTexture(t);
  }
  // Where each figure is, for three to sort by: it goes through its every vertex.
  for (const f of figures) {
    await breathe();
    if (closed(scene)) return;
    f.computeBoundingSphere();
  }
  const draw = (some) => {
    const target = into();
    const { texture, viewport } = target;
    const { mask } = camera.layers;
    const { x, y, z, w } = viewport;
    const { generateMipmaps } = texture;
    // (Out of the picture now, a thing comes into it with the first turn.)
    const culled = some.map((o) => o.frustumCulled);
    for (const o of some) o.frustumCulled = false;
    for (const o of [...some, ...lights]) o.layers.enable(ALONE);
    camera.layers.set(ALONE);
    viewport.set(0, 0, 1, 1); // (one pixel will do)
    texture.generateMipmaps = false;
    renderer.setRenderTarget(target);
    renderer.render(scene, camera);
    renderer.setRenderTarget(null);
    texture.generateMipmaps = generateMipmaps;
    viewport.set(x, y, z, w);
    camera.layers.mask = mask;
    for (const o of [...some, ...lights]) o.layers.disable(ALONE);
    some.forEach((o, i) => (o.frustumCulled = culled[i]));
  };
  // One of each kind (its shader, its layout) by itself: the driver's work is in those.
  const first = new Set(kinds.values());
  for (const o of first) {
    await breathe();
    if (closed(scene)) return;
    draw([o]);
    if (fades(o)) seeThrough(o, () => draw([o]));
  }
  // Then the others, whose shapes go to the card.
  const others = things.filter((o) => !first.has(o));
  while (others.length) {
    await breathe();
    if (closed(scene)) return;
    draw(others.splice(0, HANDFUL));
  }
}

/** For a picture a scene takes of itself while it is made (a jar's inside), before it is taken. */
export async function rehearsed(renderer, target, scene, camera) {
  await orderScene(renderer, () => target, scene, camera);
  await built(renderer);
  await rehearse(renderer, () => target, scene, camera);
}

/** For a scene about to be drawn through post.js at w x h. */
export async function prepare(post, scene, camera, w, h) {
  const { renderer } = post;
  post.ensure(w || 1, h || 1); // (a box may have no size yet: any target will do)
  await orderScene(renderer, () => post.rtScene, scene, camera);
  if (closed(scene)) return;
  post.order();
  await built(renderer);
  if (closed(scene)) return;
  // The targets: their memory is taken when they are first drawn into.
  await turn();
  post.render(NOTHING, camera, 1, 1);
  await rehearse(renderer, () => post.rtScene, scene, camera);
}
