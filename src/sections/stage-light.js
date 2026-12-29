/**
 * What Contact, Experience and the Work store have of the hall for themselves: the light that
 * falls on him, and what stands right before the lens: a camera that watches him
 * and the lit edge of a sheet of glass, both out of focus.
 *
 * Each is laid in the hall's own picture, where it was drawn. The light stays with
 * him, the near things with the edges of the screen (stage-light.css), and they
 * move against the pointer, more than anything behind them.
 *
 * Pictures: scripts/blender/character/anim/stage_room.py and pack_rooms.py.
 */
import '../styles/stage-light.css';
import { asset } from '../core/asset.js';

const BASE = '/him/stage/';

export class StageLight {
  /** name: 'contact' or 'experience'. */
  constructor(name) {
    this.name = name;
    const part = (cls, ...kinds) => {
      const e = Object.assign(document.createElement('div'), { className: cls });
      e.setAttribute('aria-hidden', 'true');
      for (const k of kinds) e.append(Object.assign(new Image(), { className: `is-${k}`, alt: '', decoding: 'async' }));
      return e;
    };
    this.beam = part(`sl-beam is-${name}`, 'beam');
    this.near = part(`sl-near is-${name}`, 'pane', 'watch');
  }

  async load() {
    if (this.asked) return;
    this.asked = true;
    try {
      const at = await fetch(asset(`${BASE}${this.name}/stage.json`)).then((r) => (r.ok ? r.json() : Promise.reject(new Error(`stage: ${r.status}`))));
      for (const i of [...this.beam.children, ...this.near.children]) {
        const k = i.className.slice(3);
        const [x, y, w, h] = at[k].map((v) => `${v * 100}%`);
        Object.assign(i.style, { left: x, top: y, width: w, height: h });
        i.src = asset(`${BASE}${this.name}/${k}.webp`);
        i.decode().then(() => i.parentNode.classList.add('is-there'), () => {});
      }
    } catch (e) {
      console.warn('[stage-light]', e);
    }
  }

  /** The camera covers nothing that can be pressed: on a small window it stands lower, under those links, or not at all. */
  keepOff(links) {
    const cam = this.near.lastElementChild;
    const b = cam.getBoundingClientRect();
    if (!b.height) return;
    const top = b.top - new DOMMatrix(getComputedStyle(this.near).transform).m42 - (this.lower ?? 0);
    const low = Math.max(...links.map((e) => e.getBoundingClientRect()).filter((r) => r.width && r.left < b.right - 0.1 * b.width && r.right > b.left + 0.12 * b.width).map((r) => r.bottom), -1e4);
    const by = Math.max(0, Math.round(low + 26 - (top + 0.1 * b.height))); // (its edges are soft; the pointer lifts it by 11 px)
    if (by === (this.lower ?? 0)) return;
    this.lower = by;
    cam.style.marginTop = by ? `${by}px` : '';
    cam.style.visibility = by > 0.6 * b.height ? 'hidden' : '';
  }

  /** at: the pointer, -1..1; dx, dy: px on top of it. */
  move(at, dx = 0, dy = 0) {
    this.near.style.transform = `translate3d(${(at.x * -26 + dx).toFixed(2)}px, ${(at.y * -11 + dy).toFixed(2)}px, 0)`;
  }
}
