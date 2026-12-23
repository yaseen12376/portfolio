/**
 * Where the live hero stands: the camera, lights and floor of one of the
 * hero frames ('top': the first, the face close-up; 'end': the last, the
 * full figure), from public/hero/live/hero.json (realtime.py, glTF axes).
 *
 * The figure is drawn over a plate (that frame rendered without him, with
 * his floor shadow) by render.js, which also applies Blender's own view
 * transform. The floor here is a shadow catcher for a plate without one.
 *
 * Light units: Blender gives watts; three.js wants candela for spots (W/4pi
 * for a point that radiates evenly) and luminance for area lights. LIGHT
 * holds the factors; the QA bench calibrates `gain` against the Cycles
 * frame.
 */
import {
  Color,
  DirectionalLight,
  HemisphereLight,
  Matrix4,
  Mesh,
  Object3D,
  PerspectiveCamera,
  PlaneGeometry,
  PointLight,
  Quaternion,
  Scene,
  ShadowMaterial,
  SpotLight,
  Vector3,
} from 'three/webgpu';

export const LIGHT = {
  spot: 1 / (4 * Math.PI), // a point's W -> W/sr
  area: 1 / Math.PI, // a Lambertian panel's W -> W/sr along its normal
  // Calibrated per frame (heroQA.calibrate: the figure's mean brightness
  // matches the Cycles frame under Blender's AgX Punchy, render.js). They
  // differ (0.80 vs 1.11) by what the live lights lack, mostly the stage's
  // bounce light around the full figure; the Cycles bake replaces this.
  gain: 0.803,
  gains: { top: 0.803, end: 1.112 },
  // With Cycles' light baked into skin and cloth (stage 2) the bounce is
  // there; the live lights only add highlights and light the hair, at
  // Cycles' own strength.
  bakedGains: { top: 1, end: 1 },
  // The frames' purple world is seen by the camera only (Light Path Is
  // Camera Ray): it lights nothing. What's left is bounce, a little.
  ambient: 0.06,
  // His floor shadow is in the plates, rendered by Cycles with him unseen
  // but casting (realtime.py plates): soft, from the big key panel. The
  // catcher stays for a plate without one; above 0 it doubles the shadow.
  shadow: 0,
  // Quality first (a steady 30 fps is the floor): the key casts shadows,
  // refreshed every frame, at full size. Not the fill: in the frames it is a
  // big soft panel whose shadows hardly show, and as a spot its long side
  // shadows (hair across the face) dirty the face.
  shadows: 1,
  shadowEvery: 1,
  // The body's shadows (nose, chin, collar, arms): big smooth shapes that
  // a modest filter blurs cleanly. Hair casts none (character.js): its fine
  // cut-outs stippled under PCF's sparse kernel, and variance maps bled
  // light in sharp patches where bangs and lids overlap.
  shadowMap: 1024,
  shadowBlur: 1.5, // texels: only the map's own aliasing; the softness is the panel's (render.js samples it)
};

const _m = new Matrix4();
const _p = new Vector3();
const _q = new Quaternion();
const _s = new Vector3();

export class Stage {
  /**
   * keep: a stop's lights are made once and stay (the page, where nothing
   * about them changes; the bench makes them again at every set). three.js
   * files the programs it builds by the scene and its lights: in one scene,
   * with new lights at every stop, all of his (17) were built again each time
   * the scroll went from one end of the hero to the other, a second's wait.
   */
  constructor(meta, character, { keep = false } = {}) {
    this.meta = meta;
    this.character = character;
    this.camera = new PerspectiveCamera(30, 16 / 9, 0.02, 60);
    this.keep = keep;
    this.rooms = {};
    this.marks = {}; // what is noted on a scene is about him, who is in all of them (render.js figureBlending)
    this._room('top');
    this.which = null;
  }

  /** The stop's scene with its lights and floor, and him in it. */
  _room(which) {
    const at = this.keep ? which : 'one';
    if (!this.rooms[at]) {
      const scene = new Scene();
      scene.userData = this.marks;
      const lights = new Object3D();
      const ambient = new HemisphereLight(0x8a6a7a, 0x2a1210, LIGHT.ambient);
      const floor = new Mesh(new PlaneGeometry(40, 40), new ShadowMaterial({ opacity: LIGHT.shadow }));
      floor.rotation.x = -Math.PI / 2;
      floor.receiveShadow = true;
      scene.add(lights, ambient, floor);
      this.rooms[at] = { scene, lights, ambient, floor, lit: false };
    }
    const { scene, lights, ambient, floor } = (this.room = this.rooms[at]);
    Object.assign(this, { scene, lights, ambient, floor });
    if (this.character.root.parent !== scene) scene.add(this.character.root);
  }

  set(which) {
    this.which = which;
    this._room(which);
    const fr = this.meta.frames[which];
    const c = fr.camera;
    _m.fromArray(c.matrix).decompose(_p, _q, _s);
    const cam = this.camera;
    cam.position.copy(_p);
    cam.quaternion.copy(_q);
    cam.aspect = c.aspect;
    const half = Math.atan(c.sensor / 2 / c.lens);
    const vertical = c.sensor_fit === 'VERTICAL' || (c.sensor_fit === 'AUTO' && c.aspect < 1);
    cam.fov = (2 * (vertical ? half : Math.atan(Math.tan(half) / c.aspect)) * 180) / Math.PI;
    cam.updateProjectionMatrix();
    cam.updateMatrixWorld(true);

    const gains = this.character.baked ? LIGHT.bakedGains : LIGHT.gains;
    if (gains?.[which] !== undefined && !LIGHT.gainLocked) LIGHT.gain = gains[which];
    this.character.setStop?.(which);
    if (!this.room.lit) this._light(fr);
    this.room.lit = this.keep;
    this.ambient.intensity = LIGHT.ambient;
    this.floor.material.opacity = LIGHT.shadow;
    this.floor.visible = LIGHT.shadow > 0;
    // The floor: where his soles are (the root bone stands on it).
    const root = this.character.bone('root');
    this.character.root.updateMatrixWorld(true);
    this.floor.position.y = root ? root.getWorldPosition(_p).y + 0.001 : 0;
    const v = this.meta.render;
    this._exposure = Math.pow(2, v.exposure || 0);
    this._strandsLit = false; // the hair's self-shadowing, at the next render
  }

  /** The stop's lights, as Blender has them. */
  _light(fr) {
    const cam = this.camera;
    this.lights.clear();
    for (const [name, L] of Object.entries(fr.lights)) {
      const col = new Color().setRGB(L.color[0], L.color[1], L.color[2]);
      let light;
      if (L.type === 'SPOT') {
        light = new SpotLight(col, L.energy * LIGHT.spot * LIGHT.gain, 0, L.spot_size / 2, Math.min(1, L.spot_blend), 2);
        light.position.fromArray(L.position);
        light.target.position.fromArray(L.position).add(new Vector3().fromArray(L.direction).multiplyScalar(5));
        this.lights.add(light.target);
        light.userData.soft = 3;
        // Blender's default spot radius (the export doesn't carry it yet).
        light.userData.radius = L.shadow_soft_size ?? 0.25;
      } else if (L.type === 'POINT') {
        light = new PointLight(col, L.energy * LIGHT.spot * LIGHT.gain, 0, 2);
        light.position.fromArray(L.position);
      } else if (L.type === 'AREA') {
        // A soft spot from the panel's place, along its normal: three's
        // area lights cast no shadows, and the face needs them (nose, hair
        // on the forehead, collar on the neck). Shadow softness grows with
        // the panel's size over its distance.
        light = new SpotLight(col, L.energy * LIGHT.area * LIGHT.gain, 0, Math.PI / 3.2, 1, 2);
        light.position.fromArray(L.position);
        light.target.position.fromArray(L.position).add(new Vector3().fromArray(L.direction).multiplyScalar(5));
        this.lights.add(light.target);
        const dist = light.position.length();
        light.userData.soft = Math.min(12, 2 + (40 * L.size) / Math.max(dist, 1));
        // The panel itself: render.js spreads the light over it, one point
        // per sample, for its soft shadows and broad highlights.
        light.userData.radius = L.size / 2;
      } else if (L.type === 'SUN') {
        light = new DirectionalLight(col, L.energy * LIGHT.gain);
        light.position.fromArray(L.position);
        light.target.position.fromArray(L.position).add(new Vector3().fromArray(L.direction));
        this.lights.add(light.target);
      }
      if (light) {
        light.name = name;
        light.userData.energy = L.energy;
        light.visible = light.intensity > 0;
        this.lights.add(light);
      }
    }
    // Shadows from the strongest lights only (each costs a depth pass).
    // Rank by what reaches him (a light aimed away, like the wall wash, gets
    // nothing), and fit each shadow's cone to the figure, not the light's
    // whole cone, so the map's pixels land on him.
    this.character.root.updateMatrixWorld(true);
    const centre = this.character.bone('chest').getWorldPosition(new Vector3());
    const reach = (l) => {
      const to = centre.clone().sub(l.position);
      const d = to.length();
      const aim = l.target.position.clone().sub(l.position).normalize();
      return (Math.max(0, to.normalize().dot(aim)) * l.intensity) / (d * d);
    };
    // What a light does for the picture: its reach, weighted by how much it
    // lights the side facing the camera (a rim light's shadows fall where
    // the camera can't see them).
    const toCam = cam.position.clone().sub(centre).normalize();
    const shapes = (l) => reach(l) * (0.25 + 0.75 * Math.max(0, l.position.clone().sub(centre).normalize().dot(toCam)));
    const spots = this.lights.children.filter((l) => l.isSpotLight && l.visible);
    const most = Math.max(...spots.map(reach));
    // A light that reaches nothing of him (the wall wash) only costs shading.
    for (const l of spots) if (reach(l) < 1e-3 * most) l.visible = false;
    const lit = spots.filter((l) => l.visible).sort((a, b) => shapes(b) - shapes(a));
    lit.forEach((l, i) => {
      l.castShadow = i < LIGHT.shadows && reach(l) > 0;
      if (!l.castShadow) return;
      const d = l.position.distanceTo(centre);
      // three sets the shadow cone to 2 * angle * focus every frame.
      l.shadow.focus = Math.min(1, (2 * Math.atan(3.2 / d)) / (2 * l.angle));
      l.shadow.mapSize.set(LIGHT.shadowMap, LIGHT.shadowMap);
      l.shadow.bias = -0.0003;
      l.shadow.normalBias = 0.015;
      l.shadow.radius = LIGHT.shadowBlur;
      l.shadow.camera.near = 0.2;
      l.shadow.camera.far = 40;
    });
  }

  /** The stop's pose is the one Cycles baked: what the live hair shadow is measured from. */
  reference() {
    const lights = this.lights.children.filter((l) => l.isLight);
    for (const m of this.character.strands ?? []) m.userData.reference?.(lights);
  }

  /** One frame, through hr (render.js HeroRenderer): Cycles' camera, Blender's view. */
  render(hr, { settle = false } = {}) {
    hr.render(this.scene, this.camera, this.meta.frames[this.which].camera, this._prep(hr, settle));
  }

  /** One frame a few samples at a time, over the frames before it
   * (render.js renderTemporal; temporal: { per, window }). The hair's light
   * is never redone whole here, a share a frame even after a stop change
   * (a whole pass is one long GPU job the page would wait behind):
   * STRAND.shares frames to settle. */
  renderTemporal(hr, temporal) {
    this._strandsLit = true;
    hr.renderTemporal(this.scene, this.camera, this.meta.frames[this.which].camera, this._prep(hr, false), temporal);
  }

  /** All that his first picture needs, made ready a piece at a time (render.js prepare). */
  async prepare(hr, { per, turn }) {
    this._strandsLit = true; // (its light comes a share a frame: renderTemporal)
    for (const m of this.character.strands ?? []) {
      await turn();
      await m.userData.prepare?.(hr.renderer);
    }
    const lights = this.lights.children.filter((l) => l.isLight);
    await hr.prepare(this.scene, this.camera, this.meta.frames[this.which].camera, { lights, shadows: lights.filter((l) => l.castShadow) }, { per, turn });
  }

  _prep(hr, settle) {
    hr.exposure.value = this._exposure;
    const lights = this.lights.children.filter((l) => l.isLight);
    // The hair's light where he is now: its self-shadowing in full after a
    // stop change or for a still (settle), a share a frame as he moves;
    // its shadow on the skin.
    const whole = !this._strandsLit || settle;
    this._strandsLit = true;
    for (const m of this.character.strands ?? []) m.userData.light?.(hr.renderer, lights, whole);
    const shadows = this.lights.children.filter((l) => l.castShadow);
    return { shadows, lights };
  }
}
