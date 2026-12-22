/**
 * What shiny surfaces mirror, a scene's own panorama or the inside of a jar,
 * blurred step by step for rougher ones (three's PMREMGenerator), with the
 * shaders for it built before they are needed.
 *
 * The one that blurs takes 256 samples a pixel, and the graphics driver half
 * a second to build. Left to three, that is when the first panorama is
 * filtered, and the page stands still for it. Here it is asked for as the
 * first scene starts to load, and the driver's own threads build it while the
 * files are on their way. One generator a size serves every scene.
 */
import { Camera, EquirectangularReflectionMapping, Group, Mesh, PMREMGenerator } from 'three';

import { built, order } from './prepare.js';

/** Every panorama's width (scripts/build-3d.mjs, build-pieces.mjs). */
const PANORAMA = 512;

const generators = new Map(); // by the size of a face: the shaders are written for one

/**
 * Start on the shaders. three has calls for this, but only for the quick
 * ones: this goes by the generator's own names for them, and where a new
 * version of three has changed those, they are built when used.
 */
function start(renderer, face) {
  const pmrem = generators.get(face) ?? new PMREMGenerator(renderer);
  generators.set(face, pmrem);
  pmrem._setSize?.(face);
  const target = pmrem._allocateTargets?.();
  const shape = pmrem._lodMeshes?.[0]?.geometry;
  if (!target || !shape || !pmrem._ggxMaterial) {
    console.warn("reflections: three's generator has changed; its shaders are not built ahead");
    return { pmrem };
  }
  pmrem.compileEquirectangularShader();
  pmrem.compileCubemapShader();
  // With the shape they draw: a shader is written for what that has.
  const all = new Group();
  for (const m of [pmrem._equirectMaterial, pmrem._cubemapMaterial, pmrem._ggxMaterial]) all.add(new Mesh(shape, m));
  order(renderer, target, all, new Camera());
  target.dispose();
  return { pmrem, ready: built(renderer) };
}

/**
 * Begins at once; the function it returns blurs a panorama, or a cube with
 * faces of `face` pixels: the render target, for the scene to dispose of.
 */
export function reflections(renderer, face = PANORAMA / 4) {
  const { pmrem, ready } = start(renderer, face);
  return async (map) => {
    await ready;
    if (map.isCubeTexture) return pmrem.fromCubemap(map);
    map.mapping = EquirectangularReflectionMapping;
    return pmrem.fromEquirectangular(map);
  };
}
