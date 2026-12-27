/**
 * The picture on About's first sheet of glass (src/sections/about-layers.js):
 * ten seconds at the store's entrance, filmed in the site's own store
 * (src/three/scenes/retail-analytics.js), and where each person is in every
 * frame, for the other sheets to draw.
 *
 *   node scripts/qa/about-camera.mjs [--url http://localhost:3000] [--out build/3d/character/P/about_cam] [--seed 3] [--from 20.5] [--secs 11] [--fps 15] [--probe]
 *
 * Boxes are measured, not guessed: a second, flat drawing of every frame gives
 * each person a colour of their own, and the box is what of that colour is in
 * it (seen through glass, but not through walls). With --probe: a few frames only.
 * Writes f_0001.png … and cam.json ({ fps, w, h, people: per frame [id, x0, y0,
 * x1, y1, foot x, foot y], in or out: [frame, id, +1 | -1], line }), all 0..1.
 */
import { mkdir, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';

import { ROOT, args, bench, launch } from './lib.mjs';

const o = args();
const out = resolve(ROOT, o.out ?? 'build/3d/character/P/about_cam');
const FPS = Number(o.fps ?? 15);
const N = Math.round(Number(o.secs ?? 11) * FPS);
const [W, H] = [774, 864];
await mkdir(out, { recursive: true });
const { browser } = await launch();
const page = await (await browser.newContext({ deviceScaleFactor: 1 })).newPage();
await bench(page, o.url ?? 'http://localhost:3000', 'retail-analytics', { w: 640, h: 360, seed: Number(o.seed ?? 3), context: 'case' });

await page.evaluate(async ({ W, H, from }) => {
  const T = await import('/@id/three');
  const { slot, engine } = window.qa;
  slot.setActive(false);
  const cam = new T.PerspectiveCamera(50, W / H, 0.05, 40);
  cam.position.set(-1.5, 2.35, 0.85);
  cam.lookAt(2.4, 0.34, 0.1);
  cam.updateMatrixWorld();
  const cv = Object.assign(document.createElement('canvas'), { width: W, height: H });
  const w2 = W / 2;
  const h2 = H / 2;
  const target = new T.WebGLRenderTarget(w2, h2);
  const px = new Uint8Array(w2 * h2 * 4);
  const flat = (c, side) => new T.MeshBasicMaterial({ color: c, side, toneMapped: false, fog: false });
  const dark = flat(0, T.DoubleSide);
  const agents = new Map(); // figure -> who
  const roots = [];
  slot.scene.traverse((q) => q.isSkinnedMesh && roots.push(q.parent));
  const colours = roots.map((_, i) => {
    const m = flat(0, T.DoubleSide);
    m.color.setRGB((40 + i * 10) / 255, 0, 0, T.LinearSRGBColorSpace);
    return m;
  });
  const line = 2.0; // the mat inside the doors
  const was = new Map();
  for (let t = 0; t < from; t += 1 / 30) slot.update(1 / 30);
  window.__shot = (steps) => {
    for (let i = 0; i < steps; i++) slot.update(1 / 30);
    slot.scene.updateMatrixWorld();
    slot.controller.pickables().forEach((q) => q.userData.agent && agents.set(q.parent, q.userData.agent));
    engine.drawView(slot.scene, cam, cv.getContext('2d'), W, H, { blur: false });
    const pic = cv.toDataURL('image/png').split(',')[1];
    // who is where
    const back = [];
    const swap = (q, m) => (back.push([q, q.material]), (q.material = m));
    slot.scene.traverse((q) => {
      if (!q.isMesh && !q.isLine && !q.isPoints && !q.isSprite) return;
      const r = roots.findIndex((f) => { for (let u = q; u; u = u.parent) if (u === f) return true; return false; });
      const m = [q.material].flat()[0];
      if (q.userData.pick) return void (back.push([q, null, q.visible]), (q.visible = false)); // what is only there to be clicked
      if (r >= 0 && !m.transparent) swap(q, colours[r]);
      else if (m.transparent || m.opacity < 1 || m.transmission > 0 || !q.isMesh) (back.push([q, null, q.visible]), (q.visible = false));
      else swap(q, dark);
    });
    const bg = slot.scene.background;
    slot.scene.background = null;
    const { renderer } = engine;
    const old = renderer.getRenderTarget();
    renderer.setRenderTarget(target);
    renderer.setClearColor(0, 1);
    renderer.clear();
    renderer.render(slot.scene, cam);
    renderer.readRenderTargetPixels(target, 0, 0, w2, h2, px);
    renderer.setRenderTarget(old);
    slot.scene.background = bg;
    back.forEach(([q, m, v]) => (m === null ? (q.visible = v) : (q.material = m)));
    const b = new Map();
    for (let y = 0; y < h2; y++) for (let x = 0; x < w2; x++) {
      const c = px[(y * w2 + x) * 4];
      if (c < 35) continue;
      const i = Math.round((c - 40) / 10);
      const r = b.get(i) ?? [w2, h2, 0, 0, 0];
      const t = h2 - 1 - y;
      b.set(i, [Math.min(r[0], x), Math.min(r[1], t), Math.max(r[2], x + 1), Math.max(r[3], t + 1), r[4] + 1]);
    }
    const who = [];
    const passed = [];
    roots.forEach((f, i) => {
      const a = agents.get(f);
      const v = f.position.clone().project(cam);
      const now = Math.sign(f.position.x - line);
      if (was.has(i) && was.get(i) !== now && Math.abs(f.position.z - 0) < 1.2) passed.push([a?.track ?? i, -now]);
      was.set(i, now);
      const r = b.get(i);
      if (!r || r[4] < 260) return;
      who.push([a?.track ?? i, r[0] / w2, r[1] / h2, r[2] / w2, r[3] / h2, (v.x + 1) / 2, (1 - v.y) / 2, r[4], a?.role ?? '?']);
    });
    return { pic, who, passed };
  };
}, { W, H, from: Number(o.from ?? 20.5) });

const people = [];
const events = [];
const every = o.probe ? 15 : 1;
for (let f = 0; f < N; f += every) {
  const r = await page.evaluate((n) => window.__shot(n), Math.round((30 / FPS) * every));
  await writeFile(join(out, `f_${String(f / every + 1).padStart(4, '0')}.png`), Buffer.from(r.pic, 'base64'));
  people.push(r.who.map((p) => p.map((v) => (typeof v === 'number' ? +v.toFixed(4) : v))));
  r.passed.forEach(([id, d]) => events.push([f, id, d]));
}
await writeFile(join(out, 'cam.json'), JSON.stringify({ fps: FPS, w: W, h: H, people, events }));
console.log('CAMERA', people.length, 'frames; at most', Math.max(...people.map((p) => p.length)), 'people; through the door', JSON.stringify(events));
await browser.close();
