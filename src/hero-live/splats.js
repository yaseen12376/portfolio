/**
 * The head hair as Gaussian splats (live stage 4), in place of its strands.
 *
 * Brush (github.com/ArthurBrussee/brush) trains them on Cycles' own renders
 * of the hair alone at a stop (scripts/blender/hero/splatviews.py), so the
 * stop's light is Cycles' throughout: the head's shadows, the hair's
 * self-shadowing, its multiple scattering. The views ring the stop camera;
 * the splats were trained in the strands' rest space (glTF axes, rig at
 * rest), so they hang on the head bone exactly as the strands do
 * (attachToBone).
 *
 * Colour: the training pixels were Blender's Standard view (the sRGB curve)
 * at an exposure, so each splat's colour is decoded back to linear light
 * (and the exposure undone) before it blends. Blending: a true alpha blend,
 * colour over what's behind, and the transmittance that render.js keeps in
 * alpha for the plate times (1 - alpha). three's GaussianSplat sorts them
 * back to front on the GPU and tests depth without writing it, so the head
 * covers the hair behind it (the training saw that through the hidden head).
 */
import { CustomBlending, Matrix4, OneMinusSrcAlphaFactor, SrcAlphaFactor, Vector3, ZeroFactor } from 'three/webgpu';
import { Fn, mix, pow, step, uniform, vec3, vec4 } from 'three/tsl';
import { GaussianSplatPLYLoader } from 'three/addons/loaders/GaussianSplatPLYLoader.js';
import { GaussianSplat } from 'three/addons/objects/GaussianSplat.js';
import { LAYER_SPLATS } from './render.js';
import { asset } from '../core/asset.js';

export const SPLAT = {
  // Over Cycles' light (1: as rendered).
  gain: uniform(1),
};

const srgbDecode = (c) => mix(c.div(12.92), pow(c.add(0.055).div(1.055), vec3(2.4)), step(0.04045, c));

/**
 * One stop's hair splats. info: { file, exposure } (hero.json splats[stop]),
 * base the export folder.
 */
export async function loadHairSplats(base, info) {
  const geometry = await new GaussianSplatPLYLoader().loadAsync(asset(base + info.file));
  const mesh = new GaussianSplat(geometry);
  mesh.name = `splats_${info.stop ?? 'hair'}`;
  const m = mesh.material;
  const splat = m.colorNode; // vec4(colour, alpha) per fragment
  const undo = 2 ** -(info.exposure ?? 0);
  m.colorNode = Fn(() => vec4(srgbDecode(splat.rgb.clamp(0, 1)).mul(SPLAT.gain).mul(undo), splat.a))();
  m.blending = CustomBlending;
  m.blendSrc = SrcAlphaFactor;
  m.blendDst = OneMinusSrcAlphaFactor;
  m.blendSrcAlpha = ZeroFactor;
  m.blendDstAlpha = OneMinusSrcAlphaFactor;
  m.premultipliedAlpha = false;
  m.userData.ownBlending = true; // render.js: leave it (not figure blending)
  m.needsUpdate = true;
  mesh.frustumCulled = false; // it rides the head bone
  mesh.renderOrder = 10; // after the opaque figure and the strands
  mesh.userData.count = geometry.getAttribute('position').count;
  // Drawn as a layer a few times a frame, not in every sample (render.js).
  mesh.layers.set(LAYER_SPLATS);
  // Its view-dependent colour is recomputed whenever the camera matrix
  // changes, and the renderer steps the camera across the lens for each
  // pass: a few millimetres that change no colour. Recompute only when the
  // camera has moved more than 1% of its distance, or the head has turned.
  const update = mesh.updateSphericalHarmonics.bind(mesh);
  const cam = new Vector3(Infinity, 0, 0);
  const at = new Matrix4();
  const p = new Vector3();
  const c = new Vector3();
  mesh.updateSphericalHarmonics = (renderer, camera) => {
    p.setFromMatrixPosition(camera.matrixWorld);
    c.setFromMatrixPosition(mesh.matrixWorld);
    if (p.distanceTo(cam) < 0.01 * p.distanceTo(c) && mesh.matrixWorld.equals(at)) return false;
    cam.copy(p);
    at.copy(mesh.matrixWorld);
    return update(renderer, camera);
  };
  return mesh;
}
