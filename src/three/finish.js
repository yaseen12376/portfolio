/**
 * What the models' surfaces are made of, over the light Cycles baked for them.
 *
 * The set is drawn unlit, its colour times its baked light: right, but every
 * surface equally matt, and every plain colour a plain colour. Here each one
 * gets the relief, the wear and the gloss of a real material (enamel, rubber,
 * sawn timber, kraft paper: scripts/blender/finishes.json), from CC0 scans
 * packed into one small sheet (scripts/lib/finish.mjs):
 *
 *  - A plain colour carries the number of its finish, and the way its grain
 *    runs, in its colour's alpha (kit/finish.py). Its scan is laid on by the
 *    surface's own position, in metres, seen along whichever axis it faces.
 *  - A photo texture brings its own relief, on the photo's coordinates, and
 *    its material's roughness in that same alpha.
 *
 * A surface that is part metal (the plates) gives that part of its colour to
 * what it mirrors of the hall, and one that lights itself (a lit sign, a lamp)
 * shows its own light, whatever light lies on it.
 *
 * The relief bends the light that lies on a surface (as the key light would
 * find it) and what the surface mirrors: the scene's own panorama, and the
 * shine of its lights where the baked light says they reach.
 *
 * What is lit live (metal, moving things) takes the same relief and tone into
 * three's own physical shading.
 */
import { DataArrayTexture, LinearFilter, LinearMipmapLinearFilter, NoColorSpace, RepeatWrapping, RGBAFormat, ShaderChunk, UnsignedByteType, Vector2, Vector3, Color } from 'three';

import { breathe } from './pace.js';

/** A sheet of grey squares, three to a row (scripts/lib/finish.mjs), as one texture with a layer to each row. */
export async function loadPack(url, { px, rows, anisotropy = 4, signal }) {
  const r = await fetch(url, { signal });
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  const bmp = await createImageBitmap(await r.blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
  await breathe();
  const canvas = document.createElement('canvas');
  canvas.width = px * 3;
  canvas.height = px;
  const g = canvas.getContext('2d', { willReadFrequently: true });
  const data = new Uint8Array(px * px * 4 * rows);
  for (let row = 0; row < rows; row++) {
    g.drawImage(bmp, 0, row * px, px * 3, px, 0, 0, px * 3, px);
    const s = new Uint32Array(g.getImageData(0, 0, px * 3, px).data.buffer);
    const d = new Uint32Array(data.buffer, px * px * 4 * row, px * px);
    for (let y = 0, i = 0; y < px; y++) for (let x = 0, at = y * px * 3; x < px; x++, i++, at++) d[i] = (s[at] & 255) | ((s[at + px] & 255) << 8) | ((s[at + 2 * px] & 255) << 16) | 0xff000000;
    if (row % 4 === 3) await breathe();
  }
  bmp.close();
  const t = new DataArrayTexture(data, px, px, rows);
  t.format = RGBAFormat;
  t.type = UnsignedByteType;
  t.colorSpace = NoColorSpace;
  t.wrapS = t.wrapT = RepeatWrapping;
  t.minFilter = LinearMipmapLinearFilter;
  t.magFilter = LinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = anisotropy;
  t.needsUpdate = true;
  return t;
}

const VERTEX_PARS = /* glsl */ `
varying vec3 vFinP;
varying vec3 vFinN;
varying vec3 vFinW;
#ifdef FIN_TURNS
varying mat3 vFinR;
#endif
`;
const VERTEX = /* glsl */ `
{
	mat4 finM = modelMatrix;
	#ifdef USE_INSTANCING
	finM = finM * instanceMatrix;
	#endif
	vec3 finS = vec3( length( finM[ 0 ].xyz ), length( finM[ 1 ].xyz ), length( finM[ 2 ].xyz ) );
	vFinP = position * finS;	// metres, along its own axes
	vFinN = normal;
	vFinW = ( finM * vec4( position, 1.0 ) ).xyz;
	#ifdef FIN_TURNS
	vFinR = mat3( finM[ 0 ].xyz / finS.x, finM[ 1 ].xyz / finS.y, finM[ 2 ].xyz / finS.z );
	#endif
}
`;

const PARS = /* glsl */ `
varying vec3 vFinP;
varying vec3 vFinN;
varying vec3 vFinW;
#ifdef FIN_TURNS
varying mat3 vFinR;
#endif
uniform mediump sampler2DArray finPack;
#ifdef FIN_PHOTO
uniform vec3 finPhoto;	// its layer, relief, shine
#else
uniform vec3 finMap[ FIN_COUNT ];	// layer (-1: smooth), repeats to a metre, relief
uniform vec3 finLook[ FIN_COUNT ];	// tone, roughness, shine
#endif

// A plain colour's finish at this point: its relief (added to the surface's
// normal, along the surface's own axes), and its tone, roughness and shine.
#ifndef FIN_PHOTO
vec3 finPlain( out vec3 look ) {
	float code = floor( ( 1.0 - vColor.a ) * 63.75 + 0.5 );
	int id = int( code / 3.0 );
	look = vec3( 0.0, 1.0, 0.0 );
	if ( id <= 0 || id >= FIN_COUNT ) return vec3( 0.0 );
	look = vec3( 0.0, finLook[ id ].yz );
	vec3 map = finMap[ id ];
	if ( map.x < 0.0 ) return vec3( 0.0 );
	int grain = int( code - 3.0 * float( id ) );
	vec3 a = abs( vFinN );
	int face = a.x > a.y ? ( a.x > a.z ? 0 : 2 ) : ( a.y > a.z ? 1 : 2 );
	int u = grain != face ? grain : ( face == 0 ? 2 : 0 );
	int v = 3 - face - u;
	vec3 px = dFdx( vFinP ) * map.y, py = dFdy( vFinP ) * map.y, p = vFinP * map.y;
	vec3 t = textureGrad( finPack, vec3( p[ u ], p[ v ], map.x ), vec2( px[ u ], px[ v ] ), vec2( py[ u ], py[ v ] ) ).rgb * 2.0 - 1.0;
	vec3 lean = vec3( 0.0 );
	lean[ u ] = t.x * map.z;
	lean[ v ] = - t.y * map.z;
	look.x = t.z * finLook[ id ].x;
	look.y *= 1.0 - 0.5 * look.x;
	return lean;
}
#endif
`;

// The set: after three's own unlit colour x light, before it is written out.
const BAKED_PARS = /* glsl */ `
uniform sampler2D finEnv;
uniform float finEnvScale;
#ifndef FIN_PHOTO
uniform sampler2D finHall;	// the hall the model stands in, as its plates mirror it
uniform float finHallScale;
uniform vec2 finOwn[ FIN_COUNT ];	// metal, glow
#endif
uniform vec3 finSun;
uniform vec3 finLightDir[ FIN_LIGHTS ];
uniform vec3 finLightPower[ FIN_LIGHTS ];
vec3 finGleam( vec3 n, vec3 v, vec3 l, float rough, vec3 f0 ) {
	float a = rough * rough, a2 = a * a;
	vec3 h = normalize( l + v );
	float nl = saturate( dot( n, l ) ), nv = saturate( dot( n, v ) ) + 1e-4, nh = saturate( dot( n, h ) );
	float d = nh * nh * ( a2 - 1.0 ) + 1.0;
	float gv = nl * sqrt( a2 + ( 1.0 - a2 ) * nv * nv ), gl = nv * sqrt( a2 + ( 1.0 - a2 ) * nl * nl );
	return nl * a2 / ( PI * d * d ) * 0.5 / max( gv + gl, 1e-4 ) * ( f0 + ( 1.0 - f0 ) * pow( 1.0 - saturate( dot( v, h ) ), 5.0 ) );
}
`;
const BAKED = /* glsl */ `
{
	vec3 finG = normalize( vFinN ), finN = finG;
	vec3 finV = normalize( cameraPosition - vFinW );
	vec3 look;
	vec3 finF0 = vec3( 0.04 );
	vec2 own = vec2( 0.0 );	// metal, glow
	#ifdef FIN_PHOTO
	{
		vec3 t = texture( finPack, vec3( vMapUv, finPhoto.x ) ).rgb * 2.0 - 1.0;
		// The photo's two directions on this surface, from how its coordinates run across the screen.
		vec3 q0 = dFdx( vFinW ), q1 = dFdy( vFinW );
		vec2 s0 = dFdx( vMapUv ), s1 = dFdy( vMapUv );
		vec3 q1p = cross( q1, finG ), q0p = cross( finG, q0 );
		vec3 T = q1p * s0.x + q0p * s1.x, B = q1p * s0.y + q0p * s1.y;
		float k = inversesqrt( max( max( dot( T, T ), dot( B, B ) ), 1e-20 ) );
		finN = normalize( finG + ( T * t.x - B * t.y ) * k * finPhoto.y );
		look = vec3( 0.0, clamp( vColor.a * ( 1.0 + 0.6 * t.z ), 0.08, 1.0 ), finPhoto.z );
	}
	#else
	finN = normalize( finG + finPlain( look ) );
	own = finOwn[ min( int( floor( ( 1.0 - vColor.a ) * 63.75 + 0.5 ) / 3.0 ), FIN_COUNT - 1 ) ];
	finF0 = mix( finF0, diffuseColor.rgb, own.x );
	#endif
	vec3 finE = lightMapTexel.rgb * lightMapIntensity * RECIPROCAL_PI;
	float finL = dot( finE, vec3( 0.2126, 0.7152, 0.0722 ) );
	outgoingLight *= ( 1.0 - own.x ) * ( 1.0 + look.x ) * clamp( 1.0 + 1.1 * ( dot( finN, finSun ) - dot( finG, finSun ) ), 0.35, 1.8 );
	if ( look.z > 0.0 ) {
		float nv = saturate( dot( finN, finV ) );
		vec3 f = finF0 + ( max( vec3( 1.0 - look.y ), finF0 ) - finF0 ) * pow( 1.0 - nv, 5.0 );
		vec3 seen;
		#ifndef FIN_PHOTO
		if ( own.x > 0.0 ) seen = textureCubeUV( finHall, reflect( - finV, finN ), look.y ).rgb * finHallScale;
		else
		#endif
		seen = textureCubeUV( finEnv, reflect( - finV, finN ), look.y ).rgb * finEnvScale;
		vec3 shine = seen * f * smoothstep( 0.0, 0.55, finL );
		#ifdef FIN_GLEAMS
		// On a matt surface a lamp's highlight is spread too thin to see: it is not worked out there.
		float gleam = 1.0 - smoothstep( 0.66, 0.78, look.y );
		if ( gleam > 0.0 ) {
			float rough = max( look.y, 0.24 );
			for ( int i = 0; i < FIN_LIGHTS; i ++ ) {
				if ( dot( finN, finLightDir[ i ] ) <= 0.0 ) continue;
				// (A light shines on it as far as the baked light says it gets there.)
				float due = dot( finLightPower[ i ], vec3( 0.2126, 0.7152, 0.0722 ) ) * saturate( dot( finG, finLightDir[ i ] ) ) * RECIPROCAL_PI;
				float here = gleam * smoothstep( 0.35, 1.0, finL / max( due, 1e-3 ) );
				if ( here > 0.0 ) shine += finLightPower[ i ] * finGleam( finN, finV, finLightDir[ i ], rough, finF0 ) * here;
			}
		}
		#endif
		// (Brushed metal never flashes. The plates' upper edge, thinner than a pixel, did, and looked dotted.)
		if ( own.x > 0.0 ) shine = min( shine, finF0 * 0.35 );
		outgoingLight += shine * look.z;
	}
	// What gives its own light: that, as its colour carries it (kit/finish.py lit()).
	if ( own.y > 0.0 ) outgoingLight = diffuseColor.rgb * diffuseColor.rgb * own.y;
}
`;

/** three's own lookup into a prefiltered panorama, for materials it does not give it to. */
function panorama(height) {
  const max = Math.log2(height) - 2;
  return `#define ENVMAP_TYPE_CUBE_UV
#define CUBEUV_TEXEL_WIDTH ${1 / (3 * Math.max(2 ** max, 7 * 16))}
#define CUBEUV_TEXEL_HEIGHT ${1 / height}
#define CUBEUV_MAX_MIP ${max.toFixed(1)}
${ShaderChunk.cube_uv_reflection_fragment}
#undef ENVMAP_TYPE_CUBE_UV`;
}

/**
 * The finishes of one model.
 * @param {object} spec   scene.json `finish`
 * @param {{ pack: DataArrayTexture, relief?: DataArrayTexture, env: import('three').Texture, envScale: number,
 *   hall?: { map: import('three').Texture, scale: number }, lights: import('three').DirectionalLight[], gleams?: boolean }} o
 *   hall: what its plates mirror, the hall it stands in (without one, its own panorama)
 */
export function makeFinish(spec, { pack, relief, env, envScale, hall = { map: env, scale: envScale }, lights, gleams = true }) {
  const list = spec.list;
  const shared = {
    finMap: { value: list.map(([row, size, lean]) => new Vector3(row, 1 / size, lean)) },
    finLook: { value: list.map(([, , , tone, rough, shine]) => new Vector3(tone, rough, shine)) },
  };
  const dirs = lights.map((l) => l.position.clone().normalize());
  // The light that shows relief: the strongest, raised a little, for the walls it does not face.
  const sun = (dirs[0] ?? new Vector3(0.3, 1, 0.4)).clone().add(new Vector3(0, 0.45, 0)).normalize();
  const baked = {
    finEnv: { value: env },
    finEnvScale: { value: envScale },
    finHall: { value: hall.map },
    finHallScale: { value: hall.scale },
    finOwn: { value: list.map(([, , , , , , metal = 0, glow = 0]) => new Vector2(metal, glow)) },
    finSun: { value: sun },
    finLightDir: { value: dirs },
    finLightPower: { value: lights.map((l) => (l.userData.glossy === false ? new Color(0, 0, 0) : l.color.clone().multiplyScalar(l.intensity))) },
  };
  const patch = (material, key, change) => {
    const before = material.onBeforeCompile;
    const beforeKey = material.customProgramCacheKey;
    material.onBeforeCompile = (shader, renderer) => {
      before.call(material, shader, renderer);
      change(shader);
    };
    material.customProgramCacheKey = () => `${beforeKey.call(material)}|finish-${key}`;
  };
  const vertex = (shader, turns) => {
    const defs = turns ? '#define FIN_TURNS\n' : '';
    shader.vertexShader = shader.vertexShader.replace('#include <common>', `#include <common>\n${defs}${VERTEX_PARS}`).replace('#include <project_vertex>', `#include <project_vertex>\n${VERTEX}`);
    return defs;
  };

  return {
    /** An unlit surface of the set: plain colours, or the photo whose relief is `photo` ([row, relief, shine]). */
    set(material, photo = null) {
      if (photo && !relief) return;
      const on = gleams && dirs.length > 0;
      patch(material, `set-${photo ? 'photo' : 'plain'}-${dirs.length}-${on}`, (shader) => {
        vertex(shader, false);
        Object.assign(shader.uniforms, baked, photo ? { finPack: { value: relief }, finPhoto: { value: new Vector3(...photo) } } : { ...shared, finPack: { value: pack } });
        const defs = `#define FIN_COUNT ${list.length}\n#define FIN_LIGHTS ${Math.max(1, dirs.length)}\n${photo ? '#define FIN_PHOTO\n' : ''}${on ? '#define FIN_GLEAMS\n' : ''}`;
        shader.fragmentShader = shader.fragmentShader
          .replace('#include <lightmap_pars_fragment>', `#include <lightmap_pars_fragment>\n${defs}${PARS}${panorama(env.image.height)}\n${BAKED_PARS}`)
          .replace('#include <opaque_fragment>', `${BAKED}\n#include <opaque_fragment>`);
      });
    },
    /** Something lit live. */
    live(material) {
      if (!material.isMeshStandardMaterial || !material.vertexColors || material.transparent || material.userData.finished) return;
      material.userData.finished = true;
      patch(material, 'live', (shader) => {
        const defs = `${vertex(shader, true)}#define FIN_COUNT ${list.length}\n`;
        Object.assign(shader.uniforms, shared, { finPack: { value: pack } });
        shader.fragmentShader = shader.fragmentShader
          .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>\n${defs}${PARS}`)
          .replace('#include <color_fragment>', '#include <color_fragment>\nvec3 finL;\nvec3 finLean = finPlain( finL );\ndiffuseColor.rgb *= 1.0 + finL.x;')
          .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = clamp( roughnessFactor * ( 1.0 - 0.5 * finL.x ), 0.05, 1.0 );')
          .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\nnormal = normalize( normal + mat3( viewMatrix ) * ( vFinR * finLean ) * faceDirection );');
      });
    },
  };
}
