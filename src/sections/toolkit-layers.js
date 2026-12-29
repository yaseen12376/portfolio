/**
 * The Toolkit, in layers. From far to near:
 *
 *   1  the hall        the other sections' room, a far picture and a near one
 *   2  "Toolkit"       live text as wide as the page, standing on the line
 *   3  him             he walks along behind the line, in front of the word
 *   4  the bench       the line is its edge; its front hides his legs
 *   5  the lists       on the bench's front, as they always were
 *   6  the glass       over everything, on its handle in his fist
 *
 * What he does is toolkit-cameo.js's: you point at a tool, he fetches it. New is
 * how he looks at you and at what you point at: his head was drawn for the cells
 * of a grid, and hero-him.js moves between them, so it glides. When you point at
 * nothing for a while he looks up at you.
 *
 * As he walks the room behind him shifts a little, the far things least.
 *
 * His pictures: scripts/blender/character/anim/pack_toolkit.py.
 */
import '../styles/toolkit-layers.css';
import { asset } from '../core/asset.js';
import { Pics } from '../character/pics.js';
import { NEAR, ahead } from '../core/line.js';
import { dawn } from './hall-dawn.js';
import { ToolkitCameo, clamp } from './toolkit-cameo.js';
import { Him, readMaps } from './hero-him.js';
import { picture } from './him-looks.js';

const HALL = '/him/about/room';
const EYES = 2.45; // units over the line
const FOLLOW = 7.5; // how quickly his head comes after the pointer (rad/s, critically damped)
const ALONE = [5, 9]; // s the pointer rests till he looks at you instead, for GLANCE s
const GLANCE = [1.8, 2.8];
const BESIDE = 2.05; // units the word leaves free at the right, where he stands
const SHIFT = { lit: 34, mid: 22, word: 7 }; // px a layer goes along with him, from one end to the other
const between = (a, b) => a + Math.random() * (b - a);
const el = (tag, cls, html = '') => Object.assign(document.createElement(tag), { className: cls, innerHTML: html });

export function initToolkitLayers() {
  const grid = document.querySelector('#skills-grid');
  if (grid) new ToolkitHim(grid, new Room(grid)).start();
}

/** What is behind him and under him. */
class Room {
  constructor(grid) {
    this.grid = grid;
    const section = (this.section = document.querySelector('#skills'));
    section.classList.add('is-layered');
    const img = (k) => `<img class="tl-room is-${k}" data-src="${HALL}/${k}.webp" alt="" decoding="async" fetchpriority="high">`;
    this.hall = el('div', 'tl-hall', `${img('lit')}${img('mid')}<div class="tl-shade"></div>`);
    this.bench = el('div', 'tl-bench');
    for (const e of [this.hall, this.bench]) e.setAttribute('aria-hidden', 'true');
    section.prepend(this.hall, this.bench);
    dawn(this.hall);
    this.rooms = Object.fromEntries([...this.hall.querySelectorAll('img')].map((i) => [i.classList.contains('is-lit') ? 'lit' : 'mid', i]));
    this.title = section.querySelector('.section-title');
    this.word = el('div', 'tl-word');
    this.title.before(this.word);
    this.word.append(this.title);
    this.at = this.was = 1;
    const fit = () => this.fit();
    new ResizeObserver(fit).observe(section);
    document.fonts?.ready.then(fit);
    const bring = () => Object.values(this.rooms).forEach((i) => (i.src ||= asset(i.dataset.src)));
    new IntersectionObserver((es, io, e = es.at(-1)) => {
      if (!e.isIntersecting) return;
      io.disconnect();
      bring();
    }, { rootMargin: NEAR }).observe(section);
    ahead(bring);
    new IntersectionObserver((es, _, e = es.at(-1)) => this.show(e.isIntersecting)).observe(section);
    fit();
  }

  /** The word as wide as the lists, but for the place where he stands, its letters on the line. */
  fit() {
    const { word, title, grid, section } = this;
    const W = grid.clientWidth;
    if (!W || (W === this.W && title.style.fontSize && innerHeight === this.H)) return;
    [this.W, this.H] = [W, innerHeight];
    const room = W - (grid.classList.contains('has-him') || W > 900 ? BESIDE * 88 : 0);
    title.style.fontSize = '100px';
    const range = document.createRange();
    range.selectNodeContents(title);
    const size = clamp((100 * room) / range.getBoundingClientRect().width, 40, innerHeight * 0.4);
    title.style.fontSize = `${size.toFixed(2)}px`;
    // where its letters stand
    const foot = Object.assign(document.createElement('span'), { style: 'display:inline-block;width:0;height:0' });
    title.append(foot);
    const under = title.getBoundingClientRect().bottom - foot.getBoundingClientRect().bottom;
    foot.remove();
    word.style.marginBottom = `${(-under).toFixed(2)}px`;
    section.style.setProperty('--beside', `${W - room}px`);
    section.style.setProperty('--line', `${(grid.getBoundingClientRect().top - section.getBoundingClientRect().top).toFixed(1)}px`);
  }

  show(on) {
    cancelAnimationFrame(this.raf);
    if (!on) return;
    const tick = () => {
      this.raf = requestAnimationFrame(tick);
      this.draw();
    };
    this.raf = requestAnimationFrame(tick);
  }

  /** For the glass: the same word in the same place, seen from the lists (which begin at the line). */
  copy() {
    const w = this.word.cloneNode(true);
    w.className = 'tl-word tl-again';
    w.querySelectorAll('[id]').forEach((n) => n.removeAttribute('id'));
    return w;
  }

  /** x: where he is, 0 at the lists' left end .. 1 at their right. */
  go(x, dt) {
    this.at += (clamp(x, -0.1, 1.1) - this.at) * (1 - Math.exp(-dt / 0.35));
  }

  draw() {
    const top = this.section.getBoundingClientRect().top;
    const key = `${top.toFixed(1)} ${this.at.toFixed(4)}`;
    if (key === this.drawn) return;
    this.drawn = key;
    const c = this.at - 0.5;
    const up = clamp(top / innerHeight, -1.2, 1.2);
    for (const [k, i] of Object.entries(this.rooms)) i.style.transform = `translate3d(${(c * SHIFT[k]).toFixed(2)}px, ${(-up * (k === 'lit' ? 86 : 58)).toFixed(2)}px, 0)`;
    this.word.style.transform = `translate3d(${(c * SHIFT.word).toFixed(2)}px, 0, 0)`;
  }
}

class ToolkitHim extends ToolkitCameo {
  base = '/him/toolkit/';

  constructor(grid, room) {
    super(grid);
    this.room = room;
  }

  build(signal) {
    this.wand = this.M.wand;
    super.build(signal);
    this.tubes.forEach((t, i) => (t.style.width = `calc(${(0.118 - (0.07 * i) / (this.tubes.length - 1)).toFixed(4)} * var(--tk-u))`));
    this.face = el('canvas', 'tk-him tk-face');
    Object.assign(this.face, { width: this.canvas.width, height: this.canvas.height });
    this.face.style.cssText = this.canvas.style.cssText;
    this.canvas.after(this.face);
    this.near = true;
    this.looks(signal).catch((e) => signal.aborted || console.warn('[toolkit-layers]', e));
  }

  /** His head in every cell of the grid, and how he moves from one to the next. */
  async looks(signal) {
    const { M, base, face } = this;
    const { look } = M;
    const him = new Him(face, { width: face.width, height: face.height, look });
    him.onback = () => (this.faced = null);
    signal.addEventListener('abort', () => {
      him.gl?.getExtension('WEBGL_lose_context')?.loseContext();
      this.crops?.forEach((c) => c?.close());
      this.crops = this.him = null;
    });
    const pics = new Pics(base.slice(0, -1), this.grid);
    const n = look.gx * look.gy;
    const crops = Array(n * look.lids).fill(null);
    const [maps, ready] = await Promise.all([
      readMaps(asset(`${base}look/flow_ready.webp`), n, look.places.ready.flow),
      fetch(asset(`${base}look/ready.webp`), { priority: 'low', signal }).then((r) => (r.ok ? r.blob() : Promise.reject(new Error(`ready: ${r.status}`)))).then(picture),
      ...crops.map(async (_, i) => (crops[i] = await picture(await pics.get('look', i + 1)))),
    ]);
    if (signal.aborted) return;
    him.map('ready', maps);
    Object.assign(this, { him, crops, straight: ready, faced: null });
  }

  /** (In his glass is the word as well.) */
  mirror() {
    super.mirror();
    if (this.room) this.copy.append(this.room.copy());
  }

  reset() {
    super.reset();
    this.pitch.set(0);
    this.moved = 0; // when the pointer last went somewhere
    this.glance = between(...ALONE);
  }

  nearest(i) {
    return Math.round(i);
  }

  /** In a flick his hand is a long way on from one picture to the next: the glass goes where it is in this one, or it comes off its handle. */
  pose() {
    super.pose();
    if (this.act) this.hold = this.M.frames[this.shown].hold;
  }

  /** (He is in no hurry, and still soon there.) */
  pace(far) {
    return 2.9 + 2.7 * clamp((far - 1) / 5, 0, 1);
  }

  cell(yaw) {
    const v = this.M.ways.map((a) => Math.abs(a - yaw));
    return v.indexOf(Math.min(...v));
  }

  facing() {
    const { M, yaw, pitch } = this;
    this.off = this.t;
    this.from = this.cell(yaw.x);
    const far = Math.max(Math.abs(M.ways[this.from] - yaw.x), Math.abs(M.level - pitch.x));
    yaw.send(M.ways[this.from], 0.13 + far / 260);
    pitch.send(M.level, 0.13 + far / 260);
    return yaw.still && pitch.still;
  }

  /** Where he looks: at the pointer; at you, when there is none, or when it has not gone anywhere for a while. */
  toward() {
    const { p, u, M } = this;
    const { yaws, pitches } = M.look;
    if (!p || this.t - this.moved > this.glance) return [0, 0];
    return [clamp(Math.atan2((p.x - this.x) / u, 3.6) / (Math.PI / 180), yaws[0], yaws[1]), clamp(-Math.atan2(p.y / u + EYES, 6.5) / (Math.PI / 180), pitches[1], pitches[0])];
  }

  look(dt) {
    const { yaw, pitch, q, M, p } = this;
    if (p && Math.hypot(p.x - (this.px ?? 0), p.y - (this.py ?? 0)) > 3) {
      if (this.t - this.moved > this.glance + between(...GLANCE) || this.t - this.moved < this.glance) this.moved = this.t;
      [this.px, this.py] = [p.x, p.y];
    }
    if (this.t - this.moved > this.glance + GLANCE[1]) [this.moved, this.glance] = [this.t, between(...ALONE)];
    if (q.x <= -M.down && q.to === -M.down && this.off !== this.t) {
      const [y, v] = this.toward();
      for (const [g, to] of [[yaw, y], [pitch, v]]) {
        const e = Math.exp(-FOLLOW * dt);
        const d = g.x - to;
        const k = (g.v + FOLLOW * d) * dt;
        const x = to + (d + k) * e;
        const s = (g.v - FOLLOW * k) * e;
        g.set(x);
        g.v = s;
      }
    }
    yaw.step(dt);
    pitch.step(dt);
  }

  step(dt) {
    super.step(dt);
    this.room?.go(this.x / this.W, dt);
  }

  draw() {
    super.draw();
    const { him, crops, face, canvas } = this;
    face.style.transform = canvas.style.transform;
    const on = !!him && this.kind === 'look';
    if (on) {
      const { look } = this.M;
      const [[a, b], [c, d]] = [look.yaws, look.pitches];
      const [x, y] = [((this.yaw.x - a) / (b - a)) * 2 - 1, ((this.pitch.x - c) / (d - c)) * 2 - 1].map((v) => clamp(v, -1, 1));
      const lid = Math.round((this.lids || 0) * (look.lids - 1));
      const key = `${x.toFixed(4)} ${y.toFixed(4)} ${lid}`;
      if (key !== this.faced) {
        this.faced = key;
        him.draw(this.straight, { place: 'ready', x, y, crops, lid }, null);
      }
    }
    if (on === this.shows) return;
    this.shows = on;
    face.style.visibility = on ? 'visible' : 'hidden';
    canvas.style.visibility = on ? 'hidden' : 'visible';
  }
}
