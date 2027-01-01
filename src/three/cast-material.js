/**
 * What the figures are made of (people.js): skin, wool, denim, leather, hair.
 *
 * Every vertex carries a code in COLOR_0: r is the region of the figure it
 * belongs to (top, hair, skin ...) times sixteen plus what that is made of
 * (STUFF), g how loosely it hangs, b a tint (blush, the light in an eye) and a
 * which hand it is and whether that hand is open or closed. One shader draws
 * them all, in any outfit:
 *
 *  - The folds, ribs, seams and strands come from one pair of pictures the
 *    whole cast shares (scripts/blender/folk/build.py): a normal map, and how
 *    much light reaches into each crease.
 *  - Over those lies the weave, drawn here once: stitches for a sweater, cords
 *    for denim, nap for a hoodie. It fades into the cloth as it gets smaller.
 *  - Loose cloth trails behind a step and swings on when it stops (makeSway).
 *  - Of each pair of hands, open and closed, only the one in use is drawn.
 */
import { Color, DataArrayTexture, LinearFilter, LinearMipmapLinearFilter, MeshStandardMaterial, RepeatWrapping, RGBAFormat, Vector3, Vector4 } from 'three';

export const REGIONS = ['eyes', 'white', 'skin', 'top', 'bottom', 'shoes', 'sole', 'hair', 'mouth', 'accent', 'trim', 'vest', 'strip', 'badge', 'lens', 'belt'];
// The same defaults and fallbacks as people.py resolve_outfit(): stills and live agree.
const DEFAULT = {
  eyes: '#5b3620', white: '#f3efe8', skin: '#e2b79a', top: '#6f7f94', bottom: '#2d3340', shoes: '#1b1b1e', sole: '#d9d4cb',
  hair: '#221c19', mouth: '#6b2a27', accent: '#f59e0b', lens: '#15171b', belt: '#2e2622',
};
export function resolveOutfit(outfit = {}) {
  const o = { ...DEFAULT, ...outfit };
  o.trim ??= o.top;
  o.badge ??= o.top;
  o.vest ??= o.top;
  o.strip ??= o.vest;
  o.second ??= o.top;
  return o;
}

/** The weaves, in the order of their layers, and how steep each one is (people.py palette_material: its heights). */
const WEAVES = { knit: 0.06, plain: 0.03, twill: 0.024, fleece: 0.045, grain: 0.007, bead: 0.005 };
/** As in people.py: how rough, which weave, at how many metres a repeat; then how much fuzz catches the light at its edge. */
const STUFF = {
  skin: [0.52, null, 1, 0.1], knit: [0.88, 'knit', 0.052, 0.55], fine: [0.86, 'knit', 0.026, 0.4], twill: [0.84, 'twill', 0.02, 0.15], weave: [0.84, 'plain', 0.016, 0.2],
  hair: [0.56, null, 1, 0], leather: [0.5, 'grain', 0.04, 0], rubber: [0.62, null, 1, 0], glass: [0.3, 'bead', 0.018, 0], metal: [0.28, null, 1, 0], gloss: [0.3, null, 1, 0],
  paper: [0.9, 'grain', 0.07, 0], glow: [0.2, null, 1, 0], fleece: [0.92, 'fleece', 0.03, 0.55],
};
const PATTERNS = { stripes: 1, band: 2 };

const N = 128;
/** One repeat of a cloth's surface, as heights 0..1 (people.py weave()). */
function heights(kind) {
  const h = new Float32Array(N * N);
  const set = (f) => {
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) h[j * N + i] = f((i + 0.5) / N, 1 - (j + 0.5) / N); // (rows run down here, up in Blender)
    return h;
  };
  const TAU = 2 * Math.PI;
  if (kind === 'knit') {
    return set((x, y) => {
      const fx = (x * 4) % 1;
      const fy = (y * 4) % 1;
      let top = 0;
      for (let row = -1; row <= 1; row++) {
        for (const side of [-1, 1]) {
          const u = (fx - 0.5) * side - 0.25;
          const v = fy + row - 0.5 - u * 1.5;
          top = Math.max(top, 1 - (u / 0.245) ** 2 - (v / 0.72) ** 2);
        }
      }
      return Math.sqrt(top);
    });
  }
  if (kind === 'twill') return set((x, y) => 0.5 + 0.5 * Math.cos(TAU * 8 * (x - y)) * (0.75 + 0.25 * Math.cos(TAU * 16 * y)));
  if (kind === 'plain') {
    return set((x, y) => {
      const a = Math.cos(TAU * 8 * x);
      const b = Math.cos(TAU * 8 * y);
      return 0.5 + 0.25 * (b > 0 ? a : b) + 0.15 * a * b;
    });
  }
  // Nap, grain, beads: waves of about one size in every direction.
  const [lo, hi] = { fleece: [5, 22], grain: [7, 15], bead: [18, 26] }[kind];
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const cos = Float32Array.from({ length: N }, (_, i) => Math.cos((TAU * i) / N));
  const waves = 48;
  for (let w = 0; w < waves; w++) {
    const k = lo + (hi - lo) * Math.sqrt(rnd());
    const a = TAU * rnd();
    const kx = Math.round(k * Math.cos(a)) + N;
    const ky = Math.round(k * Math.sin(a)) + N;
    const at = Math.floor(rnd() * N);
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) h[j * N + i] += cos[(kx * i + ky * j + at) % N];
  }
  const sd = Math.sqrt(waves / 2);
  return h.map((v) => Math.max(0, Math.min(1, 0.5 + v / (5 * sd))));
}

/** The weaves as one stack of pictures: how the surface leans across and down, and how high it is. */
export function weaves() {
  const names = Object.keys(WEAVES);
  const data = new Uint8Array(N * N * 4 * names.length);
  names.forEach((name, l) => {
    const h = heights(name);
    for (let j = 0; j < N; j++) {
      for (let i = 0; i < N; i++) {
        const at = (x, y) => h[((y + N) % N) * N + ((x + N) % N)];
        const o = (l * N * N + j * N + i) * 4;
        // (A slope of up to 32 a repeat fits; the steepness is the shader's.)
        data[o] = Math.max(0, Math.min(255, 128 + (((at(i + 1, j) - at(i - 1, j)) * N) / 2) * 4));
        data[o + 1] = Math.max(0, Math.min(255, 128 + (((at(i, j + 1) - at(i, j - 1)) * N) / 2) * 4));
        data[o + 2] = at(i, j) * 255;
        data[o + 3] = 255;
      }
    }
  });
  const t = new DataArrayTexture(data, N, N, names.length);
  t.format = RGBAFormat;
  t.wrapS = t.wrapT = RepeatWrapping;
  t.minFilter = LinearMipmapLinearFilter;
  t.magFilter = LinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

const list = (values) => `float[${values.length}](${values.map((v) => Number(v).toFixed(4)).join(', ')})`;
const stuffs = Object.values(STUFF);
const index = (s) => Object.keys(STUFF).indexOf(s);

const VERTEX_TOP = /* glsl */ `#include <common>
attribute vec4 color;
flat varying float vCode;
varying float vTint;
varying float vRest;
uniform float uHands[6];
uniform vec3 uSway;
uniform vec3 uSwayHair;
uniform vec2 uRest;`;

const VERTEX_END = /* glsl */ `#include <project_vertex>
vCode = color.r;
vTint = color.b;
vRest = position.y * uRest.x + uRest.y;
{
  float code = floor( color.r * 255.0 + 0.5 );
  bool strand = floor( code / 16.0 ) == ${REGIONS.indexOf('hair')}.0;
  mvPosition.xyz += ( viewMatrix * vec4( ( strand ? uSwayHair : uSway ) * color.g, 0.0 ) ).xyz;
  gl_Position = projectionMatrix * mvPosition;
  // A hand not in use, or cloth that a vest covers: out of the picture.
  if ( uHands[ int( floor( color.a * 5.1 + 0.5 ) ) ] < 0.5 ) gl_Position = vec4( 0.0, 0.0, 2.0, 1.0 );
}`;

const FRAGMENT_TOP = (metres) => /* glsl */ `#include <common>
precision mediump sampler2DArray;
uniform vec3 uPalette[16];
uniform vec3 uSecond;
uniform vec4 uPattern;
uniform sampler2DArray uWeave;
flat varying float vCode;
varying float vTint;
varying float vRest;
const float ROUGH[${stuffs.length}] = ${list(stuffs.map((s) => s[0]))};
const float LAYER[${stuffs.length}] = ${list(stuffs.map((s) => (s[1] ? Object.keys(WEAVES).indexOf(s[1]) : -1)))};
const float TIMES[${stuffs.length}] = ${list(stuffs.map((s) => metres / s[2]))};
const float STEEP[${stuffs.length}] = ${list(stuffs.map((s) => WEAVES[s[1]] ?? 0))};
const float FUZZ[${stuffs.length}] = ${list(stuffs.map((s) => s[3]))};
// A stripe's edge, as soft as a pixel.
float within( float d, float w ) { float e = fwidth( d ) * 0.75 + 1e-5; return 1.0 - smoothstep( w - e, w + e, abs( d ) ); }`;

const COLOUR = /* glsl */ `
int code = int( floor( vCode * 255.0 + 0.5 ) );
int region = code / 16;
int stuff = code - region * 16;
vec3 base = uPalette[ region ];
if ( region == 2 ) base *= mix( vec3( 1.0 ), vec3( 1.0, 0.50, 0.46 ), 0.75 * vTint ); // blush
else if ( region == 0 ) base *= 2.0 * vTint;                                            // an iris is lighter below
else if ( region == 8 ) base = mix( base, vec3( 0.694, 0.185, 0.150 ), vTint );         // the tongue
else if ( region == 3 && uPattern.x > 0.5 ) {
  float z = vRest;
  float on = uPattern.x < 1.5
    ? within( fract( z / 0.046 ) - 0.5, 0.17 ) * step( 0.60, z ) * step( z, 0.905 )
    : max( within( z - 0.800, 0.020 ), max( within( z - 0.838, 0.0055 ), within( z - 0.762, 0.0055 ) ) );
  base = mix( base, uSecond, on );
}
vec3 weave = vec3( 0.0, 0.0, 1.0 );
if ( LAYER[ stuff ] >= 0.0 ) {
  weave = texture( uWeave, vec3( vNormalMapUv * TIMES[ stuff ], LAYER[ stuff ] ) ).xyz;
  weave.xy = ( weave.xy * 255.0 - 128.0 ) * 0.25 * STEEP[ stuff ];
  base *= 1.0 - min( 1.0, STEEP[ stuff ] * 9.0 ) * ( 1.0 - weave.z ) * 0.55; // less light between the threads
}
vec4 diffuseColor = vec4( base, opacity );`;

// Light gets through skin: its creases are red, not grey.
const SHADE = /* glsl */ `
float shade = texture2D( map, vMapUv ).r;
diffuseColor.rgb *= region == 2 ? pow( vec3( shade ), vec3( 0.55, 1.05, 1.15 ) ) : vec3( shade );`;

const NORMAL = /* glsl */ `
vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;
mapN.xy -= weave.xy * mapN.z;
normal = normalize( tbn * mapN );`;

/**
 * A figure's material. `cloth`: what loadPeople() made ready ({ normal, shade, weave, metres }).
 * `rest`: how the mesh's own y becomes the height on the figure at rest (for stripes).
 */
export function castMaterial(cloth, outfit, rest) {
  const o = resolveOutfit(outfit);
  const m = new MeshStandardMaterial({ roughness: 0.6, metalness: 0, map: cloth.shade, normalMap: cloth.normal });
  m.weave = cloth.weave; // (one of its pictures: prepare.js)
  const u = {
    uPalette: { value: REGIONS.map((r) => new Color(o[r])) },
    uSecond: { value: new Color(o.second) },
    uPattern: { value: new Vector4(PATTERNS[o.pattern] ?? 0) },
    uWeave: { value: cloth.weave },
    uHands: { value: [1, 1, 0, 1, 0, 1] },
    uSway: { value: new Vector3() },
    uSwayHair: { value: new Vector3() },
    uRest: { value: rest },
  };
  Object.assign(m.userData, { palette: u.uPalette.value, cast: u });
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', VERTEX_TOP).replace('#include <project_vertex>', VERTEX_END);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', FRAGMENT_TOP(cloth.metres))
      .replace('vec4 diffuseColor = vec4( diffuse, opacity );', COLOUR)
      .replace('#include <map_fragment>', SHADE)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = ROUGH[ stuff ];')
      .replace('#include <metalnessmap_fragment>', `float metalnessFactor = stuff == ${index('metal')} ? 1.0 : 0.0;`)
      .replace('#include <normal_fragment_maps>', NORMAL)
      .replace('#include <emissivemap_fragment>', `if ( stuff == ${index('glow')} ) totalEmissiveRadiance += region == 1 ? vec3( 0.8 ) : vec3( 0.28, 0.44, 0.8 );`)
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
float edge = 1.0 - saturate( dot( normal, geometryViewDir ) );
reflectedLight.directDiffuse *= 1.0 + FUZZ[ stuff ] * edge * edge * edge;
reflectedLight.indirectDiffuse *= 1.0 + 2.0 * FUZZ[ stuff ] * edge * edge * edge;`);
  };
  m.customProgramCacheKey = () => 'diorama-cast';
  return m;
}

/**
 * Loose cloth (or a ponytail) on a figure: a weight on a spring that hangs
 * from a bone. `out` is how far it is behind, in metres; the shader moves each
 * vertex by as much of it as it is loose.
 */
export function makeSway(out, { hertz = 2.4, damp = 0.22, most = 0.03 } = {}) {
  const at = new Vector3();
  const v = new Vector3();
  const d = new Vector3();
  const w = 2 * Math.PI * hertz;
  let set = false;
  return (bone, dt) => {
    d.setFromMatrixPosition(bone.matrixWorld);
    // (Put somewhere else, not walked there: it hangs still.)
    if (!set || dt <= 0 || d.distanceToSquared(at) > 0.09) {
      if (!set || dt > 0) at.copy(d), v.set(0, 0, 0), out.set(0, 0, 0);
      set = true;
      return;
    }
    const steps = Math.ceil(dt / 0.012);
    const h = Math.min(dt, 0.1) / steps;
    for (let i = 0; i < steps; i++) {
      // Pulled to where it hangs from; held back a little by the air.
      v.addScaledVector(out.subVectors(d, at), w * w * h).multiplyScalar(Math.exp(-2 * damp * w * h));
      at.addScaledVector(v, h);
    }
    out.subVectors(at, d);
    const l = out.length();
    if (l > most) out.multiplyScalar(most / l);
  };
}
