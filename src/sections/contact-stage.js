/**
 * Contact: he stands on the section's stage, in the heading. "Get in" is
 * behind his head, "touch" and the copy in front of him, so the heading reads
 * whole and he is in among it (style.css, the stage).
 *
 * ── What he does here (the motion test) ─────────────────────────────────
 * He looks where the shared behaviour layer (src/character/brain.js) says:
 * at you, at the cursor, and, while you type in the form, at the caret as
 * it moves along the field: each field is an engage stimulus that follows
 * the caret and lapses a moment after you stop. He blinks, dozes and wakes
 * as he does in the hero.
 *
 * ── How he is drawn ─────────────────────────────────────────────────────
 * One transparent Cycles render of him (base.webp), and over it crops from
 * renders where only his look changed: a grid of head-and-eye turns, and a
 * blink in each (scripts/encode_contact.py). A crop is drawn through its
 * set's mask, base x (1 - m) + crop x m, in premultiplied alpha (the canvas
 * does it with destination-out, then lighter), so his hair can move into
 * empty background and out of it again, and outside the mask the base shows
 * exactly. His head steps toward the look a cell at a time with a short
 * crossfade; each cell's eyes are already further round than its head.
 *
 * Phones, reduced motion and Save-Data get the base alone, a held pose; the
 * Motion switch's Off hides him (style.css).
 */
import { brain } from '../character/brain.js';
import { state as page } from '../core/signals.js';
import { motionLevel, onMotionChange } from '../core/motion-pref.js';
import { isCoarsePointer } from '../core/device.js';

const MANIFEST = '/contact-stage/manifest.json';
const HEAD_STEP = 70; // ms per head cell
const HEAD_FADE = 45; // ms crossfade between head cells
// A blink as (ms, lid phase); the last entry ends it. The two drawn phases
// read as a blink at this size, as on the hero's small figure.
const BLINK = [[0, 0.55], [31, 1.0], [95, 0.55], [170, null]];
// Where his chest is, as a share of his height: the floor's horizon (the
// render's camera looks at his chest, so the floor meets the wall there).
const HORIZON = 0.5;

const rand = (a, b) => a + Math.random() * (b - a);
const deg = (r) => (r * 180) / Math.PI;

export function initContactStage() {
  const section = document.querySelector('#contact');
  const title = section?.querySelector('.contact-title');
  if (!title || !title.querySelector('.cs-front')) return;
  new Stage(section, title).load().catch((err) => {
    // No figure is a plain Contact section, not a broken one.
    section.classList.remove('has-stage');
    console.warn('[contact-stage]', err);
  });
}

class Stage {
  constructor(section, title) {
    this.section = section;
    this.title = title;
    this.fig = document.createElement('span');
    this.fig.className = 'cs-fig';
    this.fig.setAttribute('aria-hidden', 'true');
    this.canvas = document.createElement('canvas');
    this.fig.append(this.canvas);
    this.ctx = this.canvas.getContext('2d');
    this.off = document.createElement('canvas');
    this.octx = this.off.getContext('2d');
    this.cells = {};
    this.S = { cell: null, from: null, stepAt: 0, blink: null, nextBlink: 0, double: false };
    this.visible = false;
    this.raf = 0;
    this.drawn = '';
    this.slot = { id: 'contact', interests: () => [title.querySelector('.cs-front'), section.querySelector('.email-pill'), section.querySelector('.form-wrap')] };
  }

  async load() {
    const M = await fetch(MANIFEST).then((r) => {
      if (!r.ok) throw new Error(`${MANIFEST}: ${r.status}`);
      return r.json();
    });
    this.M = M;
    this.base = await image(M.base.src);
    // .cs-fig is his body's box (hair to shoes); the canvas, his render
    // with its margins, hangs around it.
    const [cw, ch] = M.base.size;
    const [fx, fy, fw, fh] = M.figure ?? [0, 0, cw, ch];
    [this.canvas.width, this.canvas.height] = [cw, ch];
    this.fig.style.aspectRatio = `${fw} / ${fh}`;
    Object.assign(this.canvas.style, { left: `${(-fx / fw) * 100}%`, top: `${(-fy / fh) * 100}%`, width: `${(cw / fw) * 100}%` });
    this.fig.style.setProperty('--cs-feet-x', `${((M.feet[0] * cw - fx) / fw) * 100}%`);
    this.fig.style.setProperty('--cs-feet-y', `${((M.feet[1] * ch - fy) / fh) * 100}%`);
    this.section.classList.add('has-stage');
    this.title.append(this.fig);
    this._draw([]);
    this._place();
    new ResizeObserver(() => this._place()).observe(this.section);

    // Moving at all: the cells, the brain, the form.
    const conn = navigator.connection;
    this.still = () => motionLevel() !== 'full' || isCoarsePointer() || conn?.saveData === true;
    onMotionChange(() => this._wake());
    new IntersectionObserver(([e]) => {
      this.visible = e.isIntersecting;
      this._wake();
    }).observe(this.canvas);
    this._listen();
  }

  // --------------------------------------------------------------- layout
  /** The stage's light and horizon follow him, and the copy column is at
   * least as tall as he is, so his feet stay on the stage. (Its height
   * doesn't move him, so setting it can't feed back into the observer.) */
  _place() {
    const s = this.section;
    const copy = this.title.parentElement;
    const sr = s.getBoundingClientRect();
    const fr = this.canvas.getBoundingClientRect();
    if (!fr.height) return;
    const M = this.M;
    s.style.setProperty('--cs-horizon', `${Math.round(fr.top - sr.top + HORIZON * fr.height)}px`);
    s.style.setProperty('--cs-x', `${Math.round(fr.left - sr.left + M.eyes[0] * fr.width)}px`);
    s.style.setProperty('--cs-y', `${Math.round(fr.top - sr.top + M.eyes[1] * fr.height)}px`);
    const need = Math.ceil(fr.top + (M.feet[1] + 0.03) * fr.height - copy.getBoundingClientRect().top);
    if (copy.style.minHeight !== `${need}px`) copy.style.minHeight = `${need}px`;
  }

  // ---------------------------------------------------------- the form
  /** Each field, while it has focus, is something to watch: the caret. */
  _listen() {
    const form = this.section.querySelector('#contact-form');
    if (!form) return;
    const fields = 'input:not([type=hidden]), textarea';
    const watch = (el) => brain.stimulus('field', 'field', () => caretPoint(el));
    form.addEventListener('focusin', (e) => e.target.matches(fields) && watch(e.target));
    for (const ev of ['input', 'keyup', 'click']) form.addEventListener(ev, (e) => e.target.matches(fields) && watch(e.target));
    document.addEventListener('selectionchange', () => {
      const el = document.activeElement;
      if (el && form.contains(el) && el.matches(fields)) watch(el);
    });
    form.addEventListener('focusout', (e) => e.target.matches(fields) && brain.release('field', 350));
    // The cursor over him is him being noticed back.
    this.section.addEventListener('pointermove', (e) => {
      if (e.pointerType !== 'mouse') return;
      const r = this.canvas.getBoundingClientRect();
      if (e.clientX > r.left && e.clientX < r.right && e.clientY > r.top && e.clientY < r.bottom) brain.engage();
    });
  }

  // ------------------------------------------------------------ the loop
  _wake() {
    const run = this.visible && !this.still() && !!this.M.head;
    if (run && !this.cells.head && this.M.head) this._loadCells();
    if (run && !this.raf) this.raf = requestAnimationFrame((t) => this._tick(t));
    if (!run && this.raf) {
      cancelAnimationFrame(this.raf);
      this.raf = 0;
      this._draw([]);
    }
  }

  async _loadCells() {
    const M = this.M;
    this.cells.head = { ready: false };
    const hm = await image(M.head.mask);
    // The head turns first (they are what moves him), the blinks after.
    const head = await Promise.all(M.head.cells.map((c) => image(c.src)));
    const xs = M.lx;
    const ys = M.ly;
    const at = new Map(M.head.cells.map((c, i) => [`${c.lx},${c.ly}`, i]));
    this.cells.head = {
      ready: true,
      mask: hm,
      imgs: head,
      xs,
      ys,
      dx: xs[1] - xs[0],
      dy: Math.abs(ys[1] - ys[0]),
      pos: M.head.cells.map((c) => [xs.indexOf(c.lx), ys.indexOf(c.ly)]),
      at: (ci, ri) => at.get(`${xs[ci]},${ys[ri]}`),
      centre: at.get('0,0'),
    };
    this.S.cell = this.cells.head.centre;
    if (!M.blink) return;
    const bm = await image(M.blink.mask);
    const blink = await Promise.all(M.blink.cells.map((c) => image(c.src)));
    const find = new Map(M.blink.cells.map((c, i) => [`${c.lx},${c.ly},${c.phase}`, i]));
    this.cells.blink = { ready: true, mask: bm, imgs: blink, phases: M.phases, find };
  }

  _tick(now) {
    this.raf = requestAnimationFrame((t) => this._tick(t));
    const B = brain.frame(now, this.slot);
    const H = this.cells.head;
    if (!H?.ready) return;
    const S = this.S;
    const want = this._look(B);
    const goal = nearest(H, want.x, want.y, S.cell);
    if (goal !== S.cell && now - S.stepAt > HEAD_STEP) {
      S.from = S.cell;
      S.cell = stepToward(H, S.cell, goal);
      S.stepAt = now;
    }
    const t = S.from != null ? Math.min(1, (now - S.stepAt) / HEAD_FADE) : 1;
    if (t >= 1) S.from = null;
    const layers = S.from == null ? [[S.cell, 1]] : [[S.from, 1 - t], [S.cell, t]];
    const lid = this._lids(B, now);
    let blink = null;
    const L = this.cells.blink;
    if (lid != null && L?.ready) {
      const ph = L.phases.reduce((b, p) => (Math.abs(p - lid) < Math.abs(b - lid) ? p : b));
      const c = this.M.head.cells[S.cell];
      blink = L.find.get(`${c.lx},${c.ly},${ph}`);
    }
    const key = `${layers.map(([c, a]) => `${c}:${a.toFixed(2)}`).join('|')}/${blink}`;
    if (key === this.drawn) return;
    this.drawn = key;
    this._draw(layers, blink);
  }

  /** The brain's look as degrees off looking at you (+ right / up). */
  _look(B) {
    const L = B.look;
    if (!L) return { x: 0, y: 0 };
    if (!('x' in L)) return { x: L.yaw, y: L.pitch };
    const r = this.canvas.getBoundingClientRect();
    const ex = r.left + this.M.eyes[0] * r.width;
    const ey = r.top + this.M.eyes[1] * r.height;
    const D = 0.8 * Math.max(innerWidth, innerHeight);
    return { x: deg(Math.atan2(L.x - ex, D)), y: -deg(Math.atan2(L.y - ey, D)) };
  }

  /** The lid to draw, or null for open: his own blinks, the brain's (a
   * double on waking), and the drowsy floor. */
  _lids(B, now) {
    const S = this.S;
    if (B.blink && !S.blink) {
      S.blink = { start: now };
      S.double = B.blink === 2;
    }
    if (!S.blink && now >= S.nextBlink && Number.isFinite(B.blinkEvery)) {
      if (S.nextBlink) S.blink = { start: now };
      else S.nextBlink = now + rand(1200, 3000);
    }
    let lid = null;
    if (S.blink) {
      const t = now - S.blink.start;
      for (const [ms, ph] of BLINK) if (t >= ms) lid = ph;
      if (lid == null) {
        S.blink = null;
        const double = S.double || Math.random() < 0.12;
        S.double = false;
        S.nextBlink = now + (double ? rand(180, 320) : rand(2600, 6200) * B.blinkEvery);
      }
    }
    const v = Math.max(lid ?? 0, B.lid);
    return v >= 0.33 ? v : null;
  }

  // ------------------------------------------------------------- drawing
  /** The base, then each set's crops through its mask. layers: [cell, alpha]. */
  _draw(layers, blink = null) {
    const { ctx, M } = this;
    ctx.globalCompositeOperation = 'copy';
    ctx.globalAlpha = 1;
    ctx.drawImage(this.base, 0, 0);
    ctx.globalCompositeOperation = 'source-over';
    const H = this.cells.head;
    if (!H?.ready || !layers.length) return;
    if (!(layers.length === 1 && layers[0][0] === H.centre && blink == null)) {
      this._through(M.head.rect, H.mask, layers.map(([c, a]) => [c === H.centre ? null : H.imgs[c], a]));
    }
    if (blink != null) this._through(M.blink.rect, this.cells.blink.mask, [[this.cells.blink.imgs[blink], 1]]);
  }

  /** base x (1 - m) + sum(crop x alpha) x m over rect. A null crop is the
   * base itself (the centre cell is the base render). */
  _through([x, y, w, h], mask, layers) {
    const { ctx, octx, off } = this;
    if (off.width !== w || off.height !== h) [off.width, off.height] = [w, h];
    layers.forEach(([img, a], i) => {
      octx.globalCompositeOperation = i ? 'lighter' : 'copy';
      octx.globalAlpha = a;
      if (img) octx.drawImage(img, 0, 0);
      else octx.drawImage(this.canvas, x, y, w, h, 0, 0, w, h);
    });
    octx.globalCompositeOperation = 'destination-in';
    octx.globalAlpha = 1;
    octx.drawImage(mask, 0, 0);
    ctx.globalCompositeOperation = 'destination-out';
    ctx.drawImage(mask, x, y);
    ctx.globalCompositeOperation = 'lighter';
    ctx.drawImage(off, x, y);
    ctx.globalCompositeOperation = 'source-over';
  }
}

// ----------------------------------------------------------------- helpers
function image(src) {
  const img = new Image();
  img.decoding = 'async';
  img.src = src;
  return img.decode().then(() => img);
}

function nearest(G, x, y, cur) {
  const ci = idxOf(G.xs, x);
  const ri = idxOf(G.ys, y);
  if (cur != null) {
    const [cc, cr] = G.pos[cur];
    const keepC = Math.abs(x - G.xs[cc]) < 0.65 * G.dx;
    const keepR = Math.abs(y - G.ys[cr]) < 0.65 * G.dy;
    return G.at(keepC ? cc : ci, keepR ? cr : ri) ?? cur;
  }
  return G.at(ci, ri);
}

const idxOf = (arr, v) => arr.reduce((b, a, i) => (Math.abs(a - v) < Math.abs(arr[b] - v) ? i : b), 0);

function stepToward(G, from, to) {
  const [c0, r0] = G.pos[from];
  const [c1, r1] = G.pos[to];
  return G.at(c0 + Math.sign(c1 - c0), r0 + Math.sign(r1 - r0)) ?? to;
}

// The caret in a field, in viewport px: where he reads.
const ruler = document.createElement('canvas').getContext('2d');
let mirror = null;
let memo = { el: null, key: '', dx: 0, dy: 0 };

function caretPoint(el) {
  const r = el.getBoundingClientRect();
  let end = null;
  try {
    end = el.selectionEnd; // null (or a throw) on type=email: the caret is at the end
  } catch {
    /* fall through */
  }
  if (end == null) end = el.value.length;
  const key = `${el.value.length}:${end}:${el.scrollLeft}:${el.scrollTop}:${r.width}`;
  if (memo.el !== el || memo.key !== key) {
    const cs = getComputedStyle(el);
    let dx;
    let dy;
    if (el.tagName === 'TEXTAREA') {
      [dx, dy] = textareaCaret(el, end, cs);
    } else {
      ruler.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
      const pad = parseFloat(cs.paddingLeft) + parseFloat(cs.borderLeftWidth);
      dx = Math.min(r.width - 8, pad + ruler.measureText(el.value.slice(0, end)).width - el.scrollLeft);
      dy = r.height / 2;
    }
    memo = { el, key, dx, dy };
  }
  return { x: r.left + memo.dx, y: r.top + memo.dy };
}

const COPY = ['boxSizing', 'width', 'paddingTop', 'paddingRight', 'paddingBottom', 'paddingLeft', 'borderTopWidth', 'borderRightWidth', 'borderBottomWidth', 'borderLeftWidth', 'fontFamily', 'fontSize', 'fontWeight', 'fontStyle', 'letterSpacing', 'lineHeight', 'textTransform', 'wordSpacing', 'tabSize'];

function textareaCaret(el, end, cs) {
  if (!mirror) {
    mirror = document.createElement('div');
    mirror.setAttribute('aria-hidden', 'true');
    Object.assign(mirror.style, { position: 'absolute', top: '0', left: '-9999px', visibility: 'hidden', whiteSpace: 'pre-wrap', overflowWrap: 'break-word', borderStyle: 'solid' });
  }
  for (const k of COPY) mirror.style[k] = cs[k];
  mirror.textContent = el.value.slice(0, end);
  const mark = document.createElement('span');
  mark.textContent = '​';
  mirror.append(mark);
  if (!mirror.isConnected) document.body.append(mirror);
  const r = el.getBoundingClientRect();
  return [Math.min(r.width - 8, mark.offsetLeft - el.scrollLeft), Math.min(r.height - 8, mark.offsetTop - el.scrollTop + mark.offsetHeight / 2)];
}
