/**
 * A jar's glass: a thin clear wall. What stands in it is seen straight
 * through it, as in the picture without it; of the glass itself there is
 *
 *  - what its two walls, the near one and the far one, mirror of the room:
 *    the two tall lights beside it (scene.json piece.probe, pieces/_kit.py
 *    lights()), soft at their edges, and the hall it stands in (hall());
 *    little where one looks straight at it, more and more towards its outline
 *    (the exact Fresnel term);
 *  - its thickness: each light a second time, fainter and further in, from
 *    the wall's inner face; and at the outline, where one looks along the
 *    wall and not through it, a band as wide as the wall, dark, with a fine
 *    bright line along either side of it;
 *  - the knob, a solid ball on a neck: the hall in it upside down.
 *  - and as it is pointed at, one light that goes past: a tall streak that runs
 *    round it once, bent over the dome (gleam()).
 * It has no colour of its own. As glass is lit on a dark ground, the hall is
 * lit behind it and beside it, and dark on our side: its edges are drawn in
 * light and its middle is clear. (It was a violet hall all round, and pink
 * from a lamp at the back: every jar looked dyed.)
 *
 * It is drawn with the rest of the scene, after everything in the jar, laid
 * over it (premultiplied), so its edges are as smooth as the model's and
 * whatever the page has behind the jar is seen through it as well.
 *
 * The inside of the jar is taken once, for the model: a cube map from its
 * middle (its light from round it: piece.js), and the ground from straight
 * above, which the model mirrors (reflectGround). Both turn with the
 * turntable since they were taken.
 */
import {
  BufferGeometry,
  Color,
  ShaderChunk,
  CubeCamera,
  CustomBlending,
  DepthTexture,
  FrontSide,
  GreaterDepth,
  HalfFloatType,
  LinearMipmapLinearFilter,
  Matrix4,
  OneFactor,
  OneMinusSrcAlphaFactor,
  OrthographicCamera,
  ShaderMaterial,
  Vector2,
  Vector3,
  Vector4,
  WebGLCubeRenderTarget,
  WebGLRenderTarget,
} from 'three';

import { built, order, rehearsed } from './prepare.js';
import { ROOM_LIGHTS, roomLights } from './room-sheen.js';

/** The inside of the jar, a cube: the size of its faces. */
export const insideSize = (small) => (small ? 128 : 256);
/** The glass's own layer: the cube map's cameras leave it out. */
export const GLASS_LAYER = 3;
/** What the ground map is taken of: the model on the turntable, and the lights. */
export const GROUND_LAYER = 4;

/** What the glass has of each of the room's lights (pieces/_kit.py): how much, how soft its edges are across and along it (parts of its half size), and how much longer it is than in the render, so that it runs out down the glass and does not stop. */
const LIGHTS = { edge_l: [0.55, 0.42, 0.97, 1.75], edge_r: [0.42, 0.42, 0.97, 1.75], rim: [1, 0.5, 0.5, 1], window: [0.010, 0.95, 0.95, 1] };

// A model's reflections of the ground below it, from the ground map, where
// the light from round it (a cube taken over the model) has the deck and the
// arrays: PieceGlass.reflectGround.
const ENV_LOOKUP = /(vec4 envMapColor = textureCubeUV\( envMap, envMapRotation \* reflectVec, roughness \);)\s*return envMapColor\.rgb \* envMapIntensity;/;
const ENV_GROUND = ShaderChunk.envmap_physical_pars_fragment.replace(
  ENV_LOOKUP,
  `$1
			#ifdef GROUND_REFLECT
			vec4 grSeen = groundReflect( vGroundPos, reflectVec, roughness );
			return envMapColor.rgb * envMapIntensity * ( 1.0 - grSeen.a ) + grSeen.rgb;
			#else
			return envMapColor.rgb * envMapIntensity;
			#endif`
);
const GROUND_PARS = /* glsl */ `
#ifdef GROUND_REFLECT
uniform sampler2D grMap;
uniform vec4 grBox;
uniform vec3 grProbe;
uniform vec2 grSpin;
uniform vec3 grAt; // the ground's height, the map's texel (world)
varying vec3 vGroundPos;
// Where R from P comes down on the ground (a level at its middle height),
// as the ground map has it there: blurred as far as the surface's roughness
// spreads it, alpha how much of that is ground.
vec4 groundReflect( vec3 P, vec3 R, float rough ) {
	float t = R.y < -1e-3 ? ( grAt.x - P.y ) / R.y : -1.0;
	if ( t < 0.0 ) return vec4( 0.0 );
	vec2 d = P.xz + R.xz * t - grProbe.xz;
	vec2 q = vec2( d.x * grSpin.x - d.y * grSpin.y, d.x * grSpin.y + d.y * grSpin.x );
	vec2 uv = vec2( 0.5 + q.x * grBox.x, 0.5 - q.y * grBox.x );
	float lod = log2( max( t * 1.5 * rough * rough / grAt.y, 1.0 ) );
	return textureLod( grMap, uv, lod );
}
#endif
`;

const VERT = /* glsl */ `
  varying vec3 vPos;
  varying vec3 vNormal;
  void main() {
    vec4 w = modelMatrix * vec4(position, 1.0);
    vPos = w.xyz;
    // (The node's scale is uniform: quantization keeps it so.)
    vNormal = mat3(modelMatrix) * normal;
    gl_Position = projectionMatrix * viewMatrix * w;
  }`;

const FRAG = /* glsl */ `
  #define N_LIGHTS ${ROOM_LIGHTS}
  uniform float eta;  // the glass's index, for what it mirrors
  uniform float fade; // 1, or less where he who holds it comes and goes
  uniform float off;  // 0 on its base, 1 off it: the cut edge at its foot is seen
  uniform vec2 gleam; // the light that goes past: where round the jar, and how bright
  // The room's lights: rectangles (centre, unit axes, half sizes), the
  // radiance each sends, and how soft its edges are.
  uniform vec3 lPos[N_LIGHTS];
  uniform vec3 lX[N_LIGHTS];
  uniform vec3 lY[N_LIGHTS];
  uniform vec2 lHalf[N_LIGHTS];
  uniform vec3 lRad[N_LIGHTS];
  uniform vec2 lSoft[N_LIGHTS];
  // The jar: world to its own frame (origin the middle of the glass's foot,
  // y up) and back, and its inner radius, straight wall and wall.
  uniform mat4 toJar;
  uniform mat4 fromJar;
  uniform vec3 jar;
  // The knob on top (the jar's frame): where its neck starts, its ball's
  // middle (on the axis) and radius, and the neck's radius.
  uniform vec4 knob;
  varying vec3 vPos;
  varying vec3 vNormal;

  // Unpolarised Fresnel reflectance into index n.
  float fresnel(float c, float n) {
    float s2 = (1.0 - c * c) / (n * n);
    float t = sqrt(max(0.0, 1.0 - s2));
    float rs = (c - n * t) / (c + n * t);
    float rp = (n * c - t) / (n * c + t);
    return 0.5 * (rs * rs + rp * rp);
  }
  // A wall: both its surfaces, light going back and forth between them.
  float wall(float c) {
    float r = fresnel(clamp(c, 1e-3, 1.0), eta);
    return 2.0 * r / (1.0 + r);
  }

  // How much of a light there is at x along one of its axes (its edge at 1),
  // that edge as soft as s, and never sharper than a pixel.
  float within(float x, float s) {
    float w = clamp(fwidth(x), 1e-4, 4.0);
    return 1.0 - smoothstep(1.0 - s - w, 1.0 + w, x);
  }
  vec3 lightsAlong(vec3 P, vec3 R) {
    vec3 L = vec3(0.0);
    for (int i = 0; i < N_LIGHTS; i++) {
      // They face the jar along -(x cross y).
      vec3 n = cross(lX[i], lY[i]);
      float den = dot(R, n);
      float t = dot(lPos[i] - P, n) / max(den, 1e-4);
      vec3 h = P + R * t - lPos[i];
      float u = abs(dot(h, lX[i])) / lHalf[i].x;
      float v = abs(dot(h, lY[i])) / lHalf[i].y;
      L += lRad[i] * (step(1e-4, den) * step(0.0, t) * within(u, lSoft[i].x) * within(v, lSoft[i].y));
    }
    return L;
  }

  // The hall round it, that way (V: to us): its lit panels, behind the jar and
  // beside it; the dark over them, and on our side; and under them a little of
  // the brass it stands on.
  vec3 hall(vec3 d, vec3 V) {
    float a = atan(d.x, d.z);
    float panel = 0.5 + 0.5 * sin(a * 6.0 + 1.2 * sin(a * 2.0));
    float there = smoothstep(0.55, -0.35, dot(d, V));
    float lit = smoothstep(-0.35, 0.05, d.y) * (1.0 - smoothstep(0.30, 0.90, d.y)) * there;
    vec3 c = mix(vec3(0.010, 0.011, 0.014), vec3(0.46, 0.48, 0.56), panel * panel * lit);
    return c + vec3(0.10, 0.078, 0.052) * smoothstep(-0.30, -0.95, d.y) * there;
  }

  // Straight out from the jar's axis, or from its dome's middle, at p (its
  // frame); from one to the other over a few centimetres, as blown glass goes:
  // a highlight had a corner where they met.
  vec3 outward(vec3 p) {
    float up = p.y - jar.y;
    return normalize(vec3(p.x, 0.5 * (up + sqrt(up * up + 0.0036)), p.z));
  }

  // How far a ray from p (the jar's frame) goes before the far wall: the
  // straight one or the dome over it. 1e3 if it leaves by the foot.
  float exitT(vec3 p, vec3 d) {
    float r = jar.x;
    float h = jar.y;
    float t = 1e3;
    float a = dot(d.xz, d.xz);
    if (a > 1e-6) {
      float b = dot(p.xz, d.xz);
      float disc = b * b - a * (dot(p.xz, p.xz) - r * r);
      if (disc > 0.0) {
        float tw = (-b + sqrt(disc)) / a;
        float y = p.y + d.y * tw;
        if (tw > 0.0 && y >= 0.0 && y <= h) t = tw;
      }
    }
    vec3 o = p - vec3(0.0, h, 0.0);
    float b2 = dot(o, d);
    float disc2 = b2 * b2 - (dot(o, o) - r * r);
    if (disc2 > 0.0) {
      float ts = -b2 + sqrt(disc2);
      if (ts > 0.0 && p.y + d.y * ts > h) t = min(t, ts);
    }
    return t;
  }

  // The light that goes past, on the wall that faces n: soft, and a fine line
  // ahead of it. They run together over the dome, and are gone before they meet.
  float passing(vec3 n, vec3 V, float y) {
    vec3 to = normalize(vec3(V.x, 0.0, V.z));
    float a = atan(dot(n, vec3(to.z, 0.0, -to.x)), dot(n, to)) - gleam.x;
    float soft = exp(-a * a / 0.007);
    float b = (a - 0.17) / 0.020;
    float fine = exp(-b * b);
    return (soft * 0.19 + fine * 0.22) * smoothstep(0.22, 0.75, length(n.xz)) * smoothstep(0.0, 0.22 * jar.y, y);
  }

  /** Its cut edge, off its base, at a height over its foot. */
  float cut(float y) {
    float w = clamp(fwidth(y), 1e-4, 0.008);
    return 1.0 - smoothstep(0.010, 0.010 + 1.5 * w, y);
  }

  void main() {
    vec3 V = normalize(cameraPosition - vPos);
    vec3 N = normalize(vNormal);
    N = dot(N, V) < 0.0 ? -N : N;
    vec3 pj = (toJar * vec4(vPos, 1.0)).xyz;
    // (As round as it is, where the model has facets: a long highlight wavers on those.)
    vec3 round = normalize(mat3(fromJar) * outward(pj));
    N = normalize(mix(N, round, smoothstep(0.94, 0.985, dot(N, round))));
    float c = clamp(dot(N, V), 0.0, 1.0);
    vec3 R = reflect(-V, N);
    vec3 L;
    float a;
    // Through solid glass, in by N and out again across a round of it: where that comes out, and which way.
    vec3 d = refract(-V, N, 1.0 / 1.45);
    vec3 n2 = normalize(N - 2.0 * dot(N, d) * d);
    vec3 e = refract(d, n2, 1.45);
    if (dot(e, e) < 0.5) e = d;
    if (pj.y > knob.x) {
      // Solid: clear in its middle, and towards its outline more and more of the hall, bent.
      float r = fresnel(max(c, 1e-3), 1.45);
      float bent = smoothstep(0.95, 0.25, c);
      L = (lightsAlong(vPos, R) + hall(R, V)) * r + hall(e, V) * (1.0 - r) * mix(0.10, 0.85, bent);
      a = mix(0.10, 0.66, bent);
    } else {
      float r = wall(c);
      L = (lightsAlong(vPos, R) + hall(R, V)) * r;
      a = r;
      // The lights again, from the wall's inner face: in, across, back and out.
      vec3 Nj = outward(pj);
      vec3 di = refract(mat3(toJar) * -V, Nj, 1.0 / 1.45);
      vec3 pi = pj + di * (jar.z / max(-dot(di, Nj), 0.18));
      vec3 dr = reflect(di, outward(pi));
      vec3 po = pi + dr * (jar.z / max(dot(dr, outward(pi)), 0.18));
      vec3 Ri = refract(dr, -outward(po), 1.45);
      if (dot(Ri, Ri) > 0.5) L += lightsAlong(vPos, normalize(mat3(fromJar) * Ri)) * r * (1.0 - r) * 0.22;
      // Along the wall, not through it: closer to the outline than the inner
      // wall's own (s: how far in from the outline, 1 there).
      float inner = jar.x / (jar.x + jar.z);
      float s = (1.0 - sqrt(max(1.0 - c * c, 0.0))) / (1.0 - inner);
      float w = max(fwidth(s), 1e-3);
      float along = 1.0 - smoothstep(1.0 - 0.5 * w, 1.0 + 1.2 * w, s);
      float line = 1.0 - smoothstep(0.10, 0.22 + 1.3 * w, s);
      float line2 = smoothstep(1.0 - 1.4 * w - 0.12, 1.0, s) * (1.0 - smoothstep(1.0, 1.0 + 1.4 * w + 0.12, s));
      vec3 seen = hall(e, V);
      L += (seen * 0.22 + (seen * 0.9 + vec3(0.13, 0.135, 0.15)) * line + (seen * 0.35 + vec3(0.035, 0.036, 0.04)) * line2) * along * (1.0 - r);
      a = max(a, along * 0.42);
      // The far wall, through the near one.
      vec3 dj = mat3(toJar) * -V;
      float t = exitT(pj, dj);
      if (t < 1e2) {
        vec3 q = pj + dj * t;
        vec3 No = normalize(mat3(fromJar) * outward(q));
        float rf = wall(abs(dot(V, No)));
        vec3 Rf = reflect(-V, No);
        L += (lightsAlong(vPos - V * t, Rf) * 0.24 + hall(Rf, V)) * rf * (1.0 - a) * 0.7;
        a += (1.0 - a) * rf * 0.35;
        L += vec3(0.50, 0.48, 0.62) * cut(q.y) * off * 0.5;
      }
      L += vec3(0.50, 0.48, 0.62) * cut(pj.y) * off;
      if (gleam.y > 0.0) L += vec3(0.97, 0.98, 1.0) * passing(round, V, pj.y) * gleam.y;
    }
    // (No brighter than the picture can smooth the edges of.)
    gl_FragColor = vec4(min(L, vec3(1.5)), min(a, 1.0)) * fade;
  }`;

const _v = new Vector3();
/** The light that goes past: how long it takes (s), and from where to where round the jar (radians from the middle of what we see). */
const GLEAM = { long: 1.1, from: -1.5, to: 1.5 };

export class PieceGlass {
  /**
   * @param {{ mesh: import('three').Mesh, frame: import('three').Object3D, renderer: import('three').WebGLRenderer,
   *           scene: import('three').Scene, piece: object, small?: boolean }} o
   *   mesh: the glass as loaded (drawn by its outer surface from here on).
   *   frame: the jar's own frame (origin the middle of the glass's foot, y up), moving with the glass.
   *   piece: scene.json's `piece` (jar, probe, room, ior).
   *   ground: the height of the ground inside.
   *   models: the meshes on the turntable the ground map is taken of (the model and its ground).
   */
  constructor({ mesh, frame, renderer, scene, piece, ground = null, models = [], small = false }) {
    this.renderer = renderer;
    this.scene = scene;
    this.mesh = mesh;
    this.frame = frame;
    this.models = models;
    const jar = piece.jar ?? { r: 0.42, wall: 0.011, h: 0.6 };
    this.jar = jar;
    const lights = (piece.probe?.lights ?? []).slice(0, ROOM_LIGHTS);

    // Its outer surface only: the shader has both walls.
    mesh.updateWorldMatrix(true, false);
    frame.updateWorldMatrix(true, false);
    this.geometry = outerSurface(mesh, frame, jar);
    this.source = mesh.geometry;
    mesh.geometry = this.geometry;

    const room = roomLights(piece);
    const soft = room.rad.map((rad, i) => {
      const [k, x, y, long] = LIGHTS[lights[i]?.name] ?? [1, 0.5, 0.5, 1];
      rad.multiplyScalar(k);
      room.half[i].y *= long;
      return new Vector2(x, y);
    });
    this.uniforms = {
      eta: { value: 1.3 },
      fade: { value: 1 },
      off: { value: 0 },
      gleam: { value: new Vector2() },
      lPos: { value: room.pos },
      lX: { value: room.x },
      lY: { value: room.y },
      lHalf: { value: room.half },
      lRad: { value: room.rad },
      lSoft: { value: soft },
      toJar: { value: new Matrix4() },
      fromJar: { value: new Matrix4() },
      jar: { value: new Vector3(jar.r, jar.h, jar.wall) },
      knob: { value: knobOf(this.source, mesh, frame, jar) },
    };
    mesh.material = new ShaderMaterial({
      name: 'glass',
      vertexShader: VERT,
      fragmentShader: FRAG,
      uniforms: this.uniforms,
      side: FrontSide,
      transparent: true,
      depthWrite: false,
      blending: CustomBlending,
      blendSrc: OneFactor,
      blendDst: OneMinusSrcAlphaFactor,
      blendSrcAlpha: OneFactor,
      blendDstAlpha: OneMinusSrcAlphaFactor,
    });
    mesh.renderOrder = 10; // (after all that is see-through in it)
    mesh.castShadow = false;
    mesh.receiveShadow = false;
    mesh.frustumCulled = false;
    mesh.layers.set(GLASS_LAYER);

    // What the model mirrors: the inside from its middle...
    const probe = new Vector3(...(piece.probe?.at ?? [0, jar.h / 2, 0]));
    this.cubeTarget = new WebGLCubeRenderTarget(insideSize(small), { type: HalfFloatType, generateMipmaps: true, minFilter: LinearMipmapLinearFilter });
    this.cube = new CubeCamera(0.01, 20, this.cubeTarget);
    this.cube.position.copy(probe);
    this.takenAt = 0;

    // ...and the ground from straight above, square on the turntable's axis,
    // the lowest surface that faces up winning (its own depth test,
    // GreaterDepth from a clear of 0).
    const size = small ? 256 : 512;
    const half = jar.r + 0.01;
    const top = probe.y + 2;
    const near = 0.1;
    const far = top + 0.5;
    this.groundTarget = new WebGLRenderTarget(size, size, {
      type: HalfFloatType,
      generateMipmaps: true,
      minFilter: LinearMipmapLinearFilter,
      depthTexture: new DepthTexture(size, size),
    });
    this.groundCam = new OrthographicCamera(-half, half, half, -half, near, far);
    this.groundCam.position.set(probe.x, top, probe.z);
    // (Map right is +x, map up is -z: groundReflect in the shader.)
    this.groundCam.up.set(0, 0, -1);
    this.groundCam.lookAt(probe.x, 0, probe.z);
    this.groundCam.updateMatrixWorld();
    this.groundCam.layers.set(GROUND_LAYER);
    this.groundMats = new Map();
    this.ground = {
      map: { value: this.groundTarget.texture },
      box: { value: new Vector4(1 / (2 * half), top, near, far - near) }, // 1 over its width, its camera's height, near, and far - near
      probe: { value: probe },
      spin: { value: new Vector2(1, 0) }, // how far the turntable has turned since (cos, sin)
      at: { value: new Vector3(ground ?? (piece.room?.y ?? 0) + 0.05, (2 * half) / size, 0) }, // the ground's height, a texel (world)
    };
    // The turntable's top, which the ground stands on; or, where the floor
    // is that top itself (Attendance's terrazzo: scene.json piece.discFloor),
    // the ground.
    this.floor = piece.room?.y ?? jar.y ?? 0;
    this.discFloor = !!piece.discFloor;
    for (const m of models) m.layers.enable(GROUND_LAYER);

    // Where the glass stands on its base, to tell when it is lifted.
    this.rest = frame.matrixWorld.clone();
  }

  /** What capture() draws with, built before it is called (prepare.js). */
  async prepareCapture() {
    await rehearsed(this.renderer, this.cubeTarget, this.scene, this.cube.children[0]);
  }

  /** Take the inside of the jar at turntable angle `angle` (the glass is on a layer the cube leaves out). */
  capture(angle = 0) {
    this.scene.add(this.cube);
    this.cube.update(this.renderer, this.scene);
    this.scene.remove(this.cube);
    this.takenAt = angle;
  }

  /** What captureGround() draws with, built before it is called. */
  async prepareGround() {
    this.asGround(() => order(this.renderer, this.groundTarget, this.scene, this.groundCam));
    await built(this.renderer);
  }

  /** Something done with the models in the materials the ground map draws them in. */
  asGround(draw) {
    if (!this.models.length) return;
    const swapped = [];
    for (const o of this.models) {
      swapped.push([o, o.material]);
      o.material = Array.isArray(o.material) ? o.material.map((m) => this.groundMaterial(m)) : this.groundMaterial(o.material);
    }
    this.scene.traverse((o) => {
      if (o.isLight) o.layers.enable(GROUND_LAYER);
    });
    draw();
    for (const [o, m] of swapped) o.material = m;
  }

  /**
   * Take the ground map, as the model is lit now (after its own light from
   * the cube is in: piece.js lightModel), at the angle of the last capture().
   */
  captureGround() {
    this.asGround(() => this.drawGround());
  }

  drawGround() {
    const r = this.renderer;
    const target = r.getRenderTarget();
    const clear = r.getClearColor(new Color());
    const alpha = r.getClearAlpha();
    const auto = r.autoClear;
    const background = this.scene.background;
    this.scene.background = null;
    r.setRenderTarget(this.groundTarget);
    r.setClearColor(0x000000, 0);
    r.state.buffers.depth.setClear(0);
    r.clear();
    // (Back to 1 before the render: the key light's shadow map is drawn in
    // it, and cleared to 0 it would shadow everything.)
    r.state.buffers.depth.setClear(1);
    r.autoClear = false;
    r.render(this.scene, this.groundCam);
    r.autoClear = auto;
    r.setClearColor(clear, alpha);
    r.setRenderTarget(target);
    this.scene.background = background;
  }

  /**
   * A model's material as the ground map draws it: lit the same, the lowest
   * surface winning, but nothing at the turntable's top or below (the export
   * merges the disc into the model; the ground stands on it), unless that
   * top is the floor.
   */
  groundMaterial(src) {
    let m = this.groundMats.get(src);
    if (!m) {
      m = src.clone();
      m.depthFunc = GreaterDepth;
      const top = this.groundCam.position.y;
      const floor = this.discFloor ? this.floor - 0.01 : this.floor + 0.004;
      // Its own patches (the lights that only light: stage.js diffuseOnly) as well.
      const before = src.onBeforeCompile;
      m.onBeforeCompile = (shader, renderer) => {
        before.call(src, shader, renderer);
        shader.fragmentShader = shader.fragmentShader
          .replace('void main() {', `const float groundTop = ${top.toFixed(5)};\nconst float groundFloor = ${floor.toFixed(5)};\nvoid main() {`)
          .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n\tif ( groundTop - vViewPosition.z < groundFloor ) discard;');
      };
      m.customProgramCacheKey = () => `${src.customProgramCacheKey()}|ground-map-${top.toFixed(5)}-${floor.toFixed(5)}`;
      this.groundMats.set(src, m);
    }
    // (Its light from round it comes in after the first capture.)
    if (m.envMap !== src.envMap) {
      m.envMap = src.envMap;
      m.envMapIntensity = src.envMapIntensity;
      m.needsUpdate = true;
    }
    return m;
  }

  /**
   * Let a model's material mirror the ground below it from the ground map
   * (where Cycles had it: a gold foil under the lander's deck shows the
   * shadowed ground round the lander's feet, orange and dark), not from its
   * light from round it, a cube taken over the model, which sees the deck
   * and the arrays from up there. The ground map's own copy of the material
   * leaves it out (it would read the map it draws).
   */
  reflectGround(material) {
    if (!ENV_GROUND.includes('groundReflect')) {
      console.warn('piece-glass: the envmap chunk has changed; no ground in the model');
      return;
    }
    const { ground: g } = this;
    material.defines = { ...(material.defines ?? {}), GROUND_REFLECT: '' };
    const before = material.onBeforeCompile;
    const beforeKey = material.customProgramCacheKey;
    material.onBeforeCompile = (shader, renderer) => {
      before.call(material, shader, renderer);
      Object.assign(shader.uniforms, { grMap: g.map, grBox: g.box, grProbe: g.probe, grSpin: g.spin, grAt: g.at });
      shader.vertexShader = shader.vertexShader
        .replace('#include <common>', '#include <common>\n#ifdef GROUND_REFLECT\nvarying vec3 vGroundPos;\n#endif')
        .replace('#include <project_vertex>', '#include <project_vertex>\n#ifdef GROUND_REFLECT\n\tvGroundPos = ( modelMatrix * vec4( transformed, 1.0 ) ).xyz;\n#endif');
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', `#include <common>\n${GROUND_PARS}`)
        .replace('#include <envmap_physical_pars_fragment>', ENV_GROUND);
    };
    material.customProgramCacheKey = () => `${beforeKey.call(material)}|ground-reflect`;
    material.needsUpdate = true;
  }

  /** A light goes past it, once. */
  gleam() {
    this.past ??= 0;
  }

  /** Each frame: where the glass stands, and the turn since the capture. */
  update(angle, dt = 0) {
    const u = this.uniforms;
    if (this.past != null) {
      const k = Math.min(1, (this.past += dt / GLEAM.long));
      u.gleam.value.set(GLEAM.from + (GLEAM.to - GLEAM.from) * k * k * (3 - 2 * k), Math.sin(Math.PI * k) ** 0.8);
      if (k >= 1) {
        this.past = null;
        u.gleam.value.y = 0;
      }
    }
    this.frame.updateWorldMatrix(true, false);
    u.fromJar.value.copy(this.frame.matrixWorld);
    u.toJar.value.copy(this.frame.matrixWorld).invert();
    const d = angle - this.takenAt;
    this.ground.spin.value.set(Math.cos(d), Math.sin(d));
    // (Its cut edge comes to light in the first centimetres.)
    u.off.value = Math.min(1, Math.abs(this.frame.matrixWorld.elements[13] - this.rest.elements[13]) / 0.03);
  }

  /** In someone's hands (src/sections/case-him.js), who comes and goes: how much of it is there. */
  held(alpha = 1) {
    this.uniforms.fade.value = alpha;
  }

  dispose() {
    this.mesh.geometry = this.source;
    this.geometry.dispose();
    this.mesh.material.dispose();
    this.cubeTarget.dispose();
    this.groundTarget.depthTexture.dispose();
    this.groundTarget.dispose();
    for (const m of this.groundMats.values()) m.dispose();
    for (const o of this.models) o.layers.disable(GROUND_LAYER);
    this.mesh.layers.set(0);
  }
}

/** The glass's outer surface: the triangles on or outside the middle of its wall. */
function outerSurface(mesh, frame, jar) {
  const g = mesh.geometry;
  const pos = g.attributes.position;
  const toJar = new Matrix4().copy(frame.matrixWorld).invert().multiply(mesh.matrixWorld);
  const mid = jar.r + jar.wall / 2;
  const outer = new Uint8Array(pos.count);
  for (let i = 0; i < pos.count; i++) {
    _v.fromBufferAttribute(pos, i).applyMatrix4(toJar);
    const d = _v.y <= jar.h ? Math.hypot(_v.x, _v.z) : _v.set(_v.x, _v.y - jar.h, _v.z).length();
    outer[i] = d > mid ? 1 : 0;
  }
  const src = g.index ? g.index.array : Array.from({ length: pos.count }, (_, i) => i);
  const keep = [];
  for (let t = 0; t < src.length; t += 3) {
    if (outer[src[t]] && outer[src[t + 1]] && outer[src[t + 2]]) keep.push(src[t], src[t + 1], src[t + 2]);
  }
  const out = new BufferGeometry();
  for (const [k, a] of Object.entries(g.attributes)) out.setAttribute(k, a);
  out.setIndex(keep);
  return out;
}

/**
 * The knob on the dome (pieces/_kit.py _jar_profile: a short solid neck, then
 * a solid ball), from the glass as loaded, in the jar's frame: where the neck
 * starts, the ball's middle (on the axis) and radius, and the neck's radius.
 * The ball is fitted to its vertices above the neck (a circle through them,
 * turned about the axis). None: never (x far above).
 */
function knobOf(geometry, mesh, frame, jar) {
  const pos = geometry.attributes.position;
  const toJar = new Matrix4().copy(frame.matrixWorld).invert().multiply(mesh.matrixWorld);
  const apex = jar.h + jar.r + jar.wall;
  // rho^2 + y^2 = 2 c y + k, by least squares over the ball's vertices.
  let n = 0, sy = 0, syy = 0, sw = 0, syw = 0;
  let neck = Infinity;
  let foot = Infinity;
  const near = [];
  for (let i = 0; i < pos.count; i++) {
    _v.fromBufferAttribute(pos, i).applyMatrix4(toJar);
    const rho = Math.hypot(_v.x, _v.z);
    if (_v.y > apex + 0.03) {
      const w = rho * rho + _v.y * _v.y;
      n++;
      sy += _v.y;
      syy += _v.y * _v.y;
      sw += w;
      syw += _v.y * w;
    } else if (_v.y > apex - 0.002 && rho > 0.005 && rho < 0.04) {
      neck = Math.min(neck, rho);
      near.push(rho, _v.y);
    }
  }
  const den = n * syy - sy * sy;
  if (n < 8 || !Number.isFinite(neck) || Math.abs(den) < 1e-12) return new Vector4(1e3, 0, 0, 0);
  const slope = (n * syw - sy * sw) / den;
  const c = slope / 2;
  const k = (sw - slope * sy) / n;
  const r = Math.sqrt(Math.max(k + c * c, 0));
  for (let i = 0; i < near.length; i += 2) if (Math.abs(near[i] - neck) < 0.002) foot = Math.min(foot, near[i + 1]);
  return new Vector4(foot + 0.0005, c, r, neck);
}
