/**
 * The live hero's materials for three's WebGPU renderer, in TSL: the
 * WebGL version's shader patches (onBeforeCompile) rebuilt as nodes, with
 * the same constants, so the look carries over before the lighting changes.
 *
 *  - skin: wrapped diffuse past the terminator, red furthest (fake
 *    subsurface), the key dimmed by the hair's baked shadow, contact
 *    shading on the colour
 *  - hair cards: mip-aware alpha for coverage, darker roots, a shade per
 *    card, turned about their strand to face the camera, lit with the
 *    scalp's normals (no back-face flip); a depth-only twin goes first so
 *    each pixel of hair is lit once
 *  - lashes: soft partial coverage
 *  - cornea: reflections only, added over the eye
 *  - knit: sheen in the yarn's own red
 */
import {
  AdditiveBlending,
  Color,
  DoubleSide,
  Mesh,
  MeshBasicNodeMaterial,
  MeshPhysicalNodeMaterial,
  MeshStandardNodeMaterial,
  PhysicalLightingModel,
  Vector2,
} from 'three/webgpu';
import {
  BRDF_Lambert,
  F_Schlick,
  acos,
  atan,
  attribute,
  cameraPosition,
  clamp,
  cos,
  cross,
  dFdx,
  dFdy,
  diffuseContribution,
  dot,
  exp,
  float,
  length,
  log2,
  max,
  mix,
  modelWorldMatrixInverse,
  normalView,
  normalViewGeometry,
  normalize,
  positionLocal,
  positionViewDirection,
  reference,
  refract,
  roughness,
  select,
  sin,
  smoothstep,
  specularColor,
  specularF90,
  sqrt,
  texture,
  textureSize,
  uniform,
  uv,
  vec2,
  vec3,
  vec4,
} from 'three/tsl';

// How strongly each kind takes its contact shading, and how open the bake
// has to be to count as untouched.
export const CONTACT = { skin: 0.5, cloth: 0.6, teeth: 0.8, open: 0.55 };
export const HAIR = { shade: 0.6, sheen: 0.8, root: 0.5, spread: [0.42, 1.32] };

/** The baked contact shading as a colour factor: only creases darken. */
function contactFactor(aoTex, strength) {
  const ao = clamp(texture(aoTex, uv()).r.div(CONTACT.open), 0, 1);
  return mix(float(1), ao.mul(ao).mul(float(3).sub(ao.mul(2))), strength);
}

/**
 * Skin lighting: the physical model's specular and sheen, but a wrapped
 * diffuse in place of Lambert (red wraps furthest). The key light (the one
 * named 'key') is dimmed by the hair's shadow, baked by Cycles.
 */
class SkinLightingModel extends PhysicalLightingModel {
  constructor(hairShadow) {
    super(false, true); // sheen
    this.hairShadow = hairShadow;
  }

  direct(args, builder) {
    const { lightDirection, lightNode, reflectedLight } = args;
    let lightColor = args.lightColor;
    if (this.hairShadow && lightNode?.light?.name === 'key') lightColor = lightColor.mul(this.hairShadow);
    // Specular and sheen as the physical model has them; its Lambert term
    // lands in a scratch variable nobody reads.
    const scratch = vec3(0).toVar();
    super.direct({ ...args, lightColor, reflectedLight: { directDiffuse: scratch, directSpecular: reflectedLight.directSpecular } }, builder);
    const wrapW = vec3(0.46, 0.2, 0.13);
    const wrapIrr = vec3(dot(normalView, lightDirection)).add(wrapW).div(wrapW.add(1)).clamp().mul(lightColor);
    const halfDir = lightDirection.add(positionViewDirection).normalize();
    const dotVH = positionViewDirection.dot(halfDir).clamp();
    const F = F_Schlick({ f0: specularColor, f90: specularF90, dotVH });
    reflectedLight.directDiffuse.addAssign(wrapIrr.mul(BRDF_Lambert({ diffuseColor: diffuseContribution })).mul(F.oneMinus()));
  }
}

class SkinNodeMaterial extends MeshPhysicalNodeMaterial {
  setupLightingModel() {
    return new SkinLightingModel(this.hairShadowNode ?? null);
  }
}

/** Common maps and values of a glTF (standard) material onto a node material. */
function copyStandard(m, src) {
  for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'emissiveMap', 'aoMap']) if (src[k]) m[k] = src[k];
  if (src.color) m.color.copy(src.color);
  if (src.emissive) m.emissive.copy(src.emissive);
  if (src.normalScale) m.normalScale.copy(src.normalScale);
  m.roughness = src.roughness ?? 1;
  m.metalness = src.metalness ?? 0;
  m.name = src.name;
  m.side = src.side;
  return m;
}

export function skinMaterial(src, { aoTex, hairShadowTex } = {}) {
  const m = new SkinNodeMaterial({
    roughness: 1,
    metalness: 0,
    sheen: 0.12,
    sheenRoughness: 0.45,
    sheenColor: new Color(1.0, 0.72, 0.62),
    specularIntensity: 0.55,
  });
  copyStandard(m, src);
  m.roughness = 1;
  m.metalness = 0;
  if (hairShadowTex) m.hairShadowNode = texture(hairShadowTex, uv()).r;
  if (aoTex) withContact(m, aoTex, CONTACT.skin);
  return m;
}

/** The knit: sheen in the yarn's own red (a pale sheen laid a grey film on the crimson). */
export function knitMaterial(src, { aoTex } = {}) {
  const m = new MeshPhysicalNodeMaterial({
    roughness: 1,
    metalness: 0,
    sheen: 0.7,
    sheenRoughness: 0.7,
    sheenColor: new Color(0.85, 0.05, 0.12),
    specularIntensity: 0.25,
  });
  copyStandard(m, src);
  m.roughness = 1;
  m.metalness = 0;
  if (aoTex) withContact(m, aoTex, CONTACT.cloth);
  return m;
}

/** Any other opaque part (trousers, shoes, teeth, the eye under the cornea). */
export function standardMaterial(src, { aoTex, contact } = {}) {
  const m = copyStandard(new AreaStandardNodeMaterial(), src);
  if (aoTex && contact !== undefined) withContact(m, aoTex, contact);
  return m;
}

function withContact(m, aoTex, strength) {
  const base = m.map ? texture(m.map, uv()) : vec4(1);
  m.colorNode = vec4(base.rgb.mul(m.color).mul(contactFactor(aoTex, strength)), base.a);
  m.aoNode = texture(aoTex, uv()).r;
}

/**
 * Cards are a few pixels across, so their alpha is read from small mips
 * where the strands average away: scale it up with the mip level to keep
 * the coverage (Ben Golus, anti-aliased alpha test), then alpha to coverage
 * sharpens the edge to a pixel.
 */
function mipAlphaBoost(map) {
  const tsz = vec2(textureSize(texture(map), 0));
  const p = uv().mul(tsz);
  const dx = dFdx(p);
  const dy = dFdy(p);
  const lod = max(0, log2(max(dot(dx, dx), dot(dy, dy))).mul(0.5));
  return float(1).add(lod.mul(0.3));
}

/**
 * Head-hair cards turn about their own strand to face the camera, like the
 * ribbons Cycles draws strands as. Each vertex carries its strand's centre,
 * direction and signed half-width (character.cardFrames). The cards ride
 * the head bone unskinned, so local space is the head's.
 */
function facingPosition() {
  const C = attribute('hairCenter', 'vec3');
  const T = attribute('hairTangent', 'vec3');
  const S = attribute('hairSide', 'float');
  const camL = modelWorldMatrixInverse.mul(vec4(cameraPosition, 1)).xyz;
  const s = cross(T, normalize(camL.sub(C)));
  const l = length(s);
  return select(l.greaterThan(1e-4), C.add(s.mul(S.div(max(l, 1e-4)))), positionLocal);
}

export function hairMaterial(src, kind) {
  const isHair = kind === 'hair';
  let m;
  if (isHair) {
    // A band of light across the strands, in the hair's own pigment
    // (orange-red on brown), darker than the strand colour alone.
    const tint = src.color.clone().multiplyScalar(1 / Math.max(src.color.r, 1e-3)).lerp(new Color(1, 1, 1), 0.1);
    m = new MeshPhysicalNodeMaterial({
      roughness: 0.45,
      metalness: 0,
      anisotropy: 0.6,
      anisotropyRotation: 0,
      specularIntensity: HAIR.sheen,
      specularColor: tint,
      vertexColors: true, // each card's own shade
    });
    m.map = src.map;
    m.color.copy(src.color).multiplyScalar(HAIR.shade);
    m.name = src.name;
  } else {
    m = copyStandard(new MeshStandardNodeMaterial(), src);
  }
  m.side = DoubleSide;
  m.transparent = false;
  m.depthWrite = true;
  m.alphaToCoverage = true;
  m.metalness = 0;
  m.roughness = isHair ? 0.45 : 0.6;
  if (m.map) m.map.anisotropy = 8;

  if (kind === 'lash') {
    // Lash cards are already a pixel or two wide: partial coverage, no boost.
    m.alphaTest = 0.12;
    m.opacityNode = float(0.6);
    return m;
  }
  m.alphaTest = 0.45;
  m.opacityNode = m.map ? mipAlphaBoost(m.map) : float(1);
  if (isHair) {
    // Darker toward the roots (v runs tip to root after the export's flip).
    const tex = texture(m.map, uv());
    const roots = mix(float(HAIR.root), float(1), smoothstep(0, 0.55, float(1).sub(uv().y)));
    m.colorNode = vec4(tex.rgb.mul(m.color).mul(roots), tex.a);
    m.positionNode = facingPosition();
    // Lit with the scalp's normals, as they come: no flip on back faces,
    // or half the strands light from inside in pale streaks.
    m.normalNode = normalViewGeometry;
  }
  return m;
}

/**
 * A depth-only twin drawn first with the same alpha test and coverage
 * (cheap); the lit pass then keeps only fragments at that depth, so each
 * hair pixel is shaded once. Shares geometry and morph weights.
 */
export function depthPrepass(mesh) {
  const m = mesh.material;
  const pre = new MeshBasicNodeMaterial({ side: DoubleSide, colorWrite: false });
  pre.map = m.map;
  pre.alphaTest = m.alphaTest;
  pre.alphaToCoverage = true;
  pre.opacityNode = m.opacityNode;
  pre.positionNode = m.positionNode;
  if (m.colorNode) pre.colorNode = m.colorNode;
  const twin = new Mesh(mesh.geometry, pre);
  twin.name = mesh.name + '_prepass';
  twin.renderOrder = -1;
  twin.frustumCulled = false;
  twin.castShadow = false;
  twin.receiveShadow = false;
  if (mesh.morphTargetInfluences) {
    twin.morphTargetInfluences = mesh.morphTargetInfluences;
    twin.morphTargetDictionary = mesh.morphTargetDictionary;
  }
  mesh.add(twin);
  m.depthWrite = false; // LessEqual against the twin's depth
}

/**
 * Lights reflect as disks, not points. render.js spreads a light over its
 * panel one point per sample, and gives each point the share of the panel it
 * stands for (userData.beta: the angular radius of a sub-disk, as seen from
 * him). A smooth surface (cornea, shoe leather) would show 16 dots; here each
 * sample's specular reflects the nearest point of its sub-disk (Karis'
 * representative point), its lobe energy normalised, so the sub-disks tile
 * the panel: a crisp highlight of the panel's shape, as Cycles draws it.
 * Diffuse (and sheen) stay lit from the point itself.
 */
function representativePoint(args, spread = null) {
  let beta = reference('userData.beta', 'float', args.lightNode.light);
  if (spread) beta = beta.mul(spread);
  const L = args.lightDirection;
  const R = positionViewDirection.negate().reflect(normalView);
  const c = dot(R, L);
  const cb = cos(beta);
  const perp = R.sub(L.mul(c));
  const edge = L.mul(cb).add(perp.div(max(length(perp), 1e-5)).mul(sin(beta)));
  const l = select(c.greaterThanEqual(cb), R, edge).normalize();
  const a = roughness.mul(roughness);
  const norm = a.div(clamp(a.add(beta.mul(0.5)), 1e-4, 1)).pow(2);
  return { l, norm };
}

class AreaLightingModel extends PhysicalLightingModel {
  constructor(...a) {
    super(...a);
    this.spread = null; // the sub-disk's size over its share of the panel
  }

  direct(args, builder) {
    if (!args.lightNode?.light) return super.direct(args, builder);
    const { reflectedLight } = args;
    const scratch = vec3(0).toVar();
    // Diffuse (and sheen) from the light's point.
    super.direct({ ...args, reflectedLight: { directDiffuse: reflectedLight.directDiffuse, directSpecular: scratch } }, builder);
    // Specular from the nearest point of its sub-disk.
    const { l, norm } = representativePoint(args, this.spread);
    const { sheen, clearcoat } = this;
    this.sheen = false;
    this.clearcoat = false;
    const scratch2 = vec3(0).toVar();
    super.direct({ ...args, lightDirection: l, lightColor: args.lightColor.mul(norm), reflectedLight: { directDiffuse: scratch2, directSpecular: reflectedLight.directSpecular } }, builder);
    this.sheen = sheen;
    this.clearcoat = clearcoat;
  }
}

class AreaStandardNodeMaterial extends MeshStandardNodeMaterial {
  setupLightingModel() {
    return new AreaLightingModel();
  }
}

class CorneaNodeMaterial extends MeshPhysicalNodeMaterial {
  setupLightingModel() {
    const m = new AreaLightingModel();
    m.spread = EYE.catchSpread;
    return m;
  }
}

export const EYE = {
  // Each sample lights the cornea from its own point of the panel, as a disk
  // of the panel's 1/n share (render.js beta). On so smooth a surface the 16
  // disks left gaps: a flower of dots where Cycles has one soft catchlight.
  // Widened to overlap (the energy is kept: representativePoint's norm):
  // 2 joins them into one soft spot the size of Cycles' (top stop; 3 and
  // more wash it out).
  catchSpread: uniform(2.0),
  // The upper lid's shadow on the white, moved with the blink. The light is
  // baked with the stop's own lid (blink ~0.12); lower the lid and its shadow
  // must come down with it, or the white under a half-closed lid stays as
  // bright as an open eye's. Along the lid's travel U (realtime.py
  // eye_lid_map: 0 at the open edge, 1 where the lids meet) the top stop's
  // bake rises from black to its full light as 1 - exp(-(x - edge) / soft),
  // x the distance below the lid's edge: 43% of full at x 0.13, 72% at 0.23,
  // 85% at 0.33. Closed further, the lid's shadow falls longer (lidGrow per
  // unit of closing past the bake): Cycles' frame 10 (lid 0.42) shades about
  // the top third of the white grey, ~0.22 here; the bake's 0.12 left a
  // thin line. lid: (the lid now, the lid in the bake), set per frame.
  lid: uniform(new Vector2(0.12, 0.12)),
  lidEdge: uniform(0.06),
  lidSoft: uniform(0.12),
  lidGrow: uniform(0.35),
};

/**
 * Stage 2: Cycles' own diffuse light. Each stop's light on a part (direct
 * and bounced, the skin's subsurface glow in it) is baked in that frame's
 * pose, expression and lights without the surface colour (realtime.py
 * bake_lighting); the colour map times it is the part's diffuse, added up as
 * Cycles adds it. The live lights give only what a bake can't hold: the
 * highlights (specular, coat, sheen), which move with the eye. No contact
 * shading on top: the bake has its own occlusion.
 */
class BakedLightingModel extends AreaLightingModel {
  constructor(light, hairShadow, hairLive, ...flags) {
    super(...flags);
    this.light = light;
    this.hairShadow = hairShadow;
    this.hairLive = hairLive; // strands.js hairOnSkin: the hair's shadow as he moves
  }

  direct(args, builder) {
    const scratch = vec3(0).toVar();
    // The key's highlight goes dark under the hair (Cycles' bake of the
    // hair's shadow: the strands stay out of the shadow map), moved with
    // the light as he turns.
    let lightColor = args.lightColor;
    if (args.lightNode?.light?.name === 'key') {
      let hs = this.hairShadow;
      if (this.hairLive) hs = (hs ?? float(1)).add(this.hairLive.delta).clamp(0, 1);
      if (hs) lightColor = lightColor.mul(hs);
    }
    super.direct({ ...args, lightColor, reflectedLight: { directDiffuse: scratch, directSpecular: args.reflectedLight.directSpecular } }, builder);
  }

  indirectDiffuse(builder) {
    const light = this.hairLive ? this.light.mul(this.hairLive.diffuse) : this.light;
    builder.context.reflectedLight.indirectDiffuse.addAssign(light.mul(diffuseContribution));
  }
}

class BakedNodeMaterial extends MeshPhysicalNodeMaterial {
  setupLightingModel() {
    return new BakedLightingModel(this.bakedLightNode, this.hairShadowNode ?? null, this.hairLive ?? null, this.useClearcoat, this.useSheen, false, this.useAnisotropy);
  }
}

/**
 * Stage 3 eyes, as Cycles builds them (build_hero): a painted sphere (the
 * white, iris and pupil) under a clear shell whose dome over the iris
 * refracts it. Per pixel, in the eye's own frame: the camera's ray, bent
 * where it enters the dome (the dome is a sphere `offset` along the gaze;
 * where it isn't proud of the eyeball the shell is too thin to matter),
 * lands on the painted sphere. Its paint is looked up there by direction
 * (lat-long about the eye's axis: it turns with the gaze), and Cycles' light
 * by the same direction in the head's frame (the lids' shadow and occlusion
 * stay with the head as the eye turns): realtime.py eye_spheres. No
 * highlight of its own (inside the shell, nearly index-matched); the cornea
 * mesh adds the reflections.
 *  toPivot: Matrix4, the mesh's local frame to its pivot's (the eye's).
 *  gaze: uniform Matrix3, the eye's turn from rest (Character.aimEyes).
 */
export function eyeMaterial(src, { colorTex, lightTex, lidTex, toPivot, gaze, cornea, radius }) {
  const m = new BakedNodeMaterial({ metalness: 0, roughness: 1, specularIntensity: 0 });
  m.name = src.name;
  m.side = src.side;
  const M = uniform(toPivot);
  const pE = M.mul(vec4(positionLocal, 1)).xyz; // the eye's frame, its centre at 0, the gaze +Z
  const cam = M.mul(modelWorldMatrixInverse.mul(vec4(cameraPosition, 1))).xyz;
  const dir = normalize(pE.sub(cam));
  // Into the dome.
  const C = vec3(0, 0, cornea.offset);
  const oc = cam.sub(C);
  const b = dot(oc, dir);
  const disc = b.mul(b).sub(dot(oc, oc).sub(cornea.radius * cornea.radius));
  const q = cam.add(dir.mul(b.negate().sub(sqrt(max(disc, 0)))));
  const r = refract(dir, normalize(q.sub(C)), 1 / cornea.ior);
  // Through it to the paint.
  const qb = dot(q, r);
  const d2 = qb.mul(qb).sub(dot(q, q).sub(radius * radius));
  const pR = q.add(r.mul(qb.negate().sub(sqrt(max(d2, 0)))));
  const bent = disc.greaterThan(0).and(length(q).greaterThan(cornea.eye_r)).and(d2.greaterThan(0));
  const dE = normalize(select(bent, pR, pE));
  const latlong = (d) => vec2(atan(d.y, d.x).div(2 * Math.PI).fract(), acos(clamp(d.z, -1, 1)).div(Math.PI));
  m.colorNode = texture(colorTex, latlong(dE));
  const head = latlong(gaze.mul(dE));
  const light = texture(lightTex, head);
  m.bakedLightNode = light.rgb;
  if (lidTex) {
    const U = texture(lidTex, head).r.mul(2).sub(0.5);
    const shade = (lid, soft) => clamp(float(1).sub(exp(U.sub(lid).sub(EYE.lidEdge).div(soft.negate()))), 0, 1);
    const softNow = EYE.lidSoft.add(EYE.lidGrow.mul(max(EYE.lid.x.sub(EYE.lid.y), 0)));
    // The shadow at the lid now over the one baked in (floored: under the
    // baked lid the bake is black, and nothing brightens black).
    const k = shade(EYE.lid.x, softNow).div(max(shade(EYE.lid.y, EYE.lidSoft), 0.08)).clamp(0, 2.5);
    m.bakedLightNode = light.rgb.mul(k);
    m.lidNode = EYE.lid; // a node among its properties: see corneaMaterial
  }
  m.userData.bakedLight = light;
  return m;
}

/** The head hair's live shadow (strands.js hairOnSkin nodes) on a baked skin material. */
export function setHairLive(material, nodes) {
  if (!(material instanceof BakedNodeMaterial)) return false;
  material.hairLive = nodes;
  material.needsUpdate = true;
  return true;
}

// The highlights of the Cycles materials (build_hero.py): skin (mat_skin:
// IOR 1.4, coat 0.16 at 0.27, sheen 0.25 at 0.5), knit (mat_knit: sheen 0.85
// at 0.35, specular level 0.3), trousers (sheen 0.36 at 0.45).
export const BAKED = {
  skin: {
    ior: 1.4,
    specularIntensity: 1,
    clearcoat: 0.16,
    clearcoatRoughness: 0.27,
    sheen: 0.25,
    sheenRoughness: 0.5,
    sheenColor: new Color(1.0, 0.82, 0.72),
  },
  // No live sheen on the cloth: set against Cycles (both stops), the baked
  // light already gives the knit and trousers their value; three's sheen on
  // top turned the trousers grey and the sleeves' edges pink.
  knit: { specularIntensity: 0.6 },
  trousers: {},
  plain: {},
};

/**
 * A part lit by its bakes: lightTex the stop's bake (swap with
 * setBakedLight as the stop changes), look one of BAKED.
 */
export function bakedMaterial(src, lightTex, look, { hairShadowTex } = {}) {
  const m = new BakedNodeMaterial({ metalness: 0, ...look });
  copyStandard(m, src);
  m.metalness = 0;
  if (hairShadowTex) m.hairShadowNode = texture(hairShadowTex, uv()).r;
  const node = texture(lightTex, uv());
  m.bakedLightNode = node.rgb;
  m.userData.bakedLight = node;
  return m;
}

export function setBakedLight(m, tex) {
  if (m.userData.bakedLight && tex) m.userData.bakedLight.value = tex;
}

/** The cornea adds only its reflections (the catchlights). */
export function corneaMaterial() {
  const m = new CorneaNodeMaterial({
    color: 0x000000,
    metalness: 0,
    roughness: 0.07,
    specularIntensity: 1,
    ior: 1.376,
    transparent: true,
    blending: AdditiveBlending,
    depthWrite: false,
  });
  // A node among its properties: three r186 re-uploads a draw's uniforms only
  // when it sees the object, material or lights change, unless the material
  // holds a node (NodeMaterialObserver.containsNode). With none, the eye held
  // still kept EYE's old values.
  m.catchSpreadNode = EYE.catchSpread;
  return m;
}
