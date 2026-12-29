/**
 * The grain of a jar's walnut base. Its colour is baked with all of the set
 * in one small picture, 1.4 pixels to a millimetre at best, where the grain
 * was lost: the base looked like brown plastic. So it is made here, solid, as
 * the wood is: a log along x, its rings round a heart below and behind the
 * jar, and the base turned out of it, so that its top, its mouldings and its
 * edge each cut the same rings their own way. No picture to wait for.
 *
 * Its light is baked too, that of the lamp behind it in the project's own
 * colour: a pink or violet stain on the wood. On the wood it is all but white.
 *
 * What is wood is told by its place (pieces/_kit.py _base_profile) and its
 * baked colour: the paper tag that leans on it and the pad are left alone.
 */
const PARS = /* glsl */ `
  varying vec3 vWood;
  float woodHash(vec3 p) {
    p = fract(p * vec3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.x + p.y) * p.z);
  }
  float woodNoise(vec3 p) {
    vec3 i = floor(p);
    vec3 f = p - i;
    f = f * f * (3.0 - 2.0 * f);
    vec2 o = vec2(0.0, 1.0);
    vec4 a = mix(vec4(woodHash(i), woodHash(i + o.xyx), woodHash(i + o.xxy), woodHash(i + o.xyy)),
                 vec4(woodHash(i + o.yxx), woodHash(i + o.yyx), woodHash(i + o.yxy), woodHash(i + o.yyy)), f.x);
    vec2 b = mix(a.xz, a.yw, f.y);
    return mix(b.x, b.y, f.z);
  }
  // Walnut at p (m), in place of its baked colour: about as light as that on the whole.
  vec3 walnut(vec3 p) {
    float px = max(length(fwidth(p)), 1e-6);
    float bend = woodNoise(vec3(p.x * 2.2, p.yz * 6.0));
    float slow = woodNoise(vec3(p.x * 1.1 + 7.0, p.yz * 3.1));
    // Its rings: each pales slowly and ends in a dark line.
    float ring = length(p.yz - vec2(-0.20, 0.36)) * 27.0 + 3.2 * bend + 4.0 * slow + 0.16 * woodNoise(vec3(p.x * 12.0, p.yz * 80.0));
    float own = woodHash(vec3(floor(ring), 3.0, 5.0)); // (no two of them as dark)
    float f = fract(ring);
    float w = clamp(px * 60.0, 0.03, 0.45);
    float late = smoothstep(0.30, 1.0 - w, f) * (1.0 - smoothstep(1.0 - w, 1.0, f));
    // Fibres along it, and the short dark pores between them, as far as a pixel shows them.
    float fine = woodNoise(vec3(p.x * 8.0, p.yz * 210.0));
    float pores = smoothstep(0.66, 0.86, woodNoise(vec3(p.x * 26.0 + 3.0, p.yz * 330.0)));
    fine = mix(0.5, fine, 1.0 - smoothstep(0.0012, 0.0036, px));
    pores *= 1.0 - smoothstep(0.0009, 0.0026, px);
    vec3 c = mix(vec3(0.112, 0.054, 0.028), vec3(0.030, 0.013, 0.008), clamp(late * (0.30 + 0.50 * own) + (bend - 0.40) * 0.70, 0.0, 1.0));
    return c * (0.66 + 0.68 * fine) * (1.0 - 0.45 * pores);
  }
`;

/** Gives the set's baked material (its colour in `map`) the grain, where it is wood. base: its radius and height (m). */
export function addWalnut(material, { r = 0.57, h = 0.13 } = {}) {
  const before = material.onBeforeCompile;
  const beforeKey = material.customProgramCacheKey;
  material.onBeforeCompile = (shader, renderer) => {
    before.call(material, shader, renderer);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWood;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvWood = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;');
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', `#include <common>\n${PARS}`).replace(
      '#include <map_fragment>',
      `#include <map_fragment>
	float wood = 0.0;
	{
		// (Brown and dark: neither the paper nor the pad.)
		float brown = smoothstep( 1.5, 2.2, diffuseColor.r / max( diffuseColor.b, 1e-4 ) ) * ( 1.0 - smoothstep( 0.16, 0.30, diffuseColor.r ) );
		float at = step( length( vWood.xz ), ${(r + 0.002).toFixed(4)} ) * step( vWood.y, ${(h + 0.003).toFixed(4)} ) * step( -0.001, vWood.y );
		wood = brown * at;
		if ( wood > 0.0 ) diffuseColor.rgb = mix( diffuseColor.rgb, walnut( vWood ), wood );
	}`
    ).replace(
      '#include <aomap_fragment>',
      `#include <aomap_fragment>
	reflectedLight.indirectDiffuse = mix( reflectedLight.indirectDiffuse, dot( reflectedLight.indirectDiffuse, vec3( 0.2126, 0.7152, 0.0722 ) ) * vec3( 1.10, 0.98, 0.86 ), 0.8 * wood );`
    );
  };
  material.customProgramCacheKey = () => `${beforeKey.call(material)}|walnut`;
  material.needsUpdate = true;
}
