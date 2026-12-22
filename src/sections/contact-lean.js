/**
 * Contact: he leans on the "Or write here" card, forearm up its left edge,
 * ankles crossed, and idles there. The résumé lies on the floor two steps to
 * his left. Press "Download résumé" (or the sheet itself) and he goes and
 * gets it: walks over, crouches, picks it up, shows it to you and throws it
 * at you; the sheet lands in front of the page as a preview of the résumé
 * with a Download button, and he walks back and leans again.
 *
 * ── How he is drawn ─────────────────────────────────────────────────────
 * Two pre-rendered clips of him on a transparent film, from the same camera
 * (scripts/encode_contact_lean.py writes them, with manifest.json):
 *   idle  the lean's loop (288 frames, 24 fps)
 *   act   the résumé act (173 frames). Its first frame and its last are the
 *         idle's anchor frame (anim/splice_act_idle.py), so the page cuts
 *         from the idle into the act at an idle frame close to the anchor
 *         (the manifest's `entry` list: most of the loop) with a short
 *         crossfade, and after the act goes on with the idle from there.
 * The render is placed so its card proxy's front-left edge is the real
 * card's left edge, top to bottom: he leans on the page's own card.
 *
 * The sheet on the floor is the page's (paper.webp, cut from the act's first
 * frame, where it lies where the act finds it): it can be gone once he has
 * thrown it and come back when the preview closes. From the act's `handoff`
 * frame the render has no sheet: the page's flying sheet takes over from the
 * render's last one, at its corners, and lands as the preview.
 *
 * The frames play through the shared player (src/character/clip-player.js):
 * fetched once the section is near, decoded a second ahead of the playhead,
 * let go when it is far away. The manifest and the anchor frame load with
 * the page, so he (and the section's layout for him) is there at once.
 *
 * Desktop only for now (phones get the plain section and the button
 * downloads). Reduced motion: the idle holds still; the act still plays when
 * you ask for it. Motion off: he is not drawn and the button downloads.
 */
import { asset } from '../core/asset.js';
import { motionLevel, onMotionChange } from '../core/motion-pref.js';
import { isCoarsePointer } from '../core/device.js';
import { ClipPlayer } from '../character/clip-player.js';
import { addSpot } from '../character/spots.js';

const BASE = '/contact-lean/';
const FADE = 3; // frames of crossfade from the idle into the act
const WIDE = '(min-width: 900px)';

export function initContactLean() {
  const section = document.querySelector('#contact');
  const card = section?.querySelector('.form-wrap');
  const button = section?.querySelector('.contact-resume');
  if (!card || !button) return;
  if (isCoarsePointer() || !matchMedia(WIDE).matches) return;
  const lean = new Lean(section, card, button);
  lean.load().catch((err) => {
    lean.teardown();
    console.warn('[contact-lean]', err);
  });
}

class Lean {
  constructor(section, card, button) {
    this.section = section;
    this.card = card;
    this.button = button;
    this.paperGone = false;
  }

  async load() {
    const M = await fetch(asset(BASE + 'manifest.json')).then((r) => {
      if (!r.ok) throw new Error(`manifest: ${r.status}`);
      return r.json();
    });
    this.M = M;
    this.entry = new Set(M.idle.entry);
    this.build();
    this.player = new ClipPlayer({
      base: BASE,
      canvas: this.canvas,
      fps: M.fps,
      clips: {
        idle: { n: M.idle.n },
        // FADE: the act is whole over the idle, its own sheet the one in play
        act: { n: M.act.n, events: { [FADE]: 'taken', [M.act.handoff]: 'handoff' } },
      },
      // its first frames always ready: it starts the moment it's asked for
      pin: [['act', 0, FADE + 6]],
      // the idle first (he has to be there), then the act behind it
      fetch: [['idle', M.idle.anchor], ['act', 0]],
      onEvent: (name) => this.event(name),
    });
    if (import.meta.env.DEV) (window.__cameos ||= {}).contact = this.player;
    this.player.loop('idle', M.idle.anchor);
    await this.player.poster();
    this.section.classList.add('has-lean');
    this.place();
    this.player.watch(this.section);
    this.button.addEventListener('click', (e) => this.ask(e));
    this.paper.addEventListener('click', (e) => this.ask(e));
    this.offMotion = onMotionChange(() => this.applyMotion());
    this.applyMotion();
    // (a frame of him here took 126 s)
    addSpot('contact', { frame: 'two minutes', spot: () => this.spot(), hit: (x, y) => this.hit(x, y) });
  }

  /** The air to the left of his head, as he leans. */
  spot() {
    if (!this.enabled || this.player.busy || this.dlg?.open) return null;
    const f = this.fig.getBoundingClientRect();
    const s = this.section.getBoundingClientRect();
    if (f.bottom < 0 || f.top > innerHeight) return null;
    return { host: this.section, x: f.left - s.left + 0.6 * f.width, y: f.top - s.top + 0.17 * f.height, side: 'left' };
  }

  /** On him, not on the glass around him: his frame has an alpha to ask. */
  hit(x, y) {
    if (!this.enabled) return false;
    const f = this.canvas.getBoundingClientRect();
    const u = (x - f.left) / f.width;
    const v = (y - f.top) / f.height;
    if (u < 0 || u >= 1 || v < 0 || v >= 1) return false;
    return this.canvas.getContext('2d').getImageData(Math.floor(u * this.canvas.width), Math.floor(v * this.canvas.height), 1, 1).data[3] > 200;
  }

  build() {
    const M = this.M;
    this.fig = document.createElement('div');
    this.fig.className = 'ln-fig';
    this.fig.setAttribute('aria-hidden', 'true');
    this.canvas = document.createElement('canvas');
    this.canvas.width = M.crop[2];
    this.canvas.height = M.crop[3];
    this.ctx = this.canvas.getContext('2d');
    this.fig.append(this.canvas);

    // The sheet on the floor: a real control (it does what the button does).
    this.paper = document.createElement('button');
    this.paper.type = 'button';
    this.paper.className = 'ln-paper';
    this.paper.setAttribute('aria-label', 'Résumé: he’ll bring it to you');
    this.paper.innerHTML = `<img src="${asset(`${BASE}paper.webp`)}" alt="" draggable="false">`;
    this.tag = document.createElement('p');
    this.tag.className = 'ln-tag';
    this.tag.setAttribute('aria-hidden', 'true');
    this.tag.innerHTML = 'Résumé <span>· tap it, he’ll bring it</span>';
    this.section.append(this.fig, this.paper, this.tag);

    window.addEventListener('resize', () => this.place(), { passive: true });
    if (document.fonts?.ready) document.fonts.ready.then(() => this.place());
    new ResizeObserver(() => this.place()).observe(this.card);
  }

  // Render px -> page px, from the card: the proxy's front-left edge in the
  // render is the real card's left edge, top to bottom.
  place() {
    const M = this.M;
    const sr = this.section.getBoundingClientRect();
    const cr = this.card.getBoundingClientRect();
    if (!cr.height) return;
    const s = cr.height / (M.card.bottom - M.card.top);
    const ox = cr.left - sr.left - M.card.x * s; // the render's origin, in the section
    const oy = cr.top - sr.top - M.card.top * s;
    this.T = { s, ox, oy };
    Object.assign(this.fig.style, {
      left: `${ox + M.crop[0] * s}px`,
      top: `${oy + M.crop[1] * s}px`,
      width: `${M.crop[2] * s}px`,
      height: `${M.crop[3] * s}px`,
    });
    const [px, py, pw, ph] = M.paper.box;
    Object.assign(this.paper.style, { left: `${ox + px * s}px`, top: `${oy + py * s}px`, width: `${pw * s}px`, height: `${ph * s}px` });
    Object.assign(this.tag.style, { left: `${ox + px * s}px`, top: `${oy + (py + ph) * s + 10}px` });
    // the lane beside the card: as wide as he leans out from it in the idle
    this.section.style.setProperty('--ln-lane', `${Math.round((M.card.x - M.idle.left) * s + 28)}px`);
    this.section.style.setProperty('--ln-floor', `${((cr.bottom - sr.top) / sr.height) * 100}%`);
    this.section.style.setProperty('--ln-glow-x', `${((cr.left - sr.left) / sr.width) * 100}%`);
  }

  applyMotion() {
    const lvl = motionLevel();
    const off = lvl === 'off';
    const P = this.player;
    this.section.classList.toggle('has-lean', !off);
    this.still = lvl === 'reduced';
    P.hold = this.still;
    P.off = off;
    if (this.still && !P.busy) P.seek('idle', this.M.idle.anchor); // held on the anchor: the act can start at once
    if (off) P.stop();
    else P.play();
  }

  // The act's frames: 'taken' as it is whole over the idle, 'handoff' as
  // the sheet leaves the render for the page.
  event(name) {
    if (name === 'taken') {
      this.paper.classList.add('is-taken'); // the render's own sheet has taken over
      this.tag.classList.add('is-taken');
    } else if (name === 'handoff') {
      this.handoff();
    }
  }

  get enabled() {
    return motionLevel() !== 'off' && this.section.classList.contains('has-lean');
  }

  // The button, or the sheet: he goes and gets it. Without the act (still
  // loading, motion off) the button does what it always did: downloads.
  ask(e) {
    const P = this.player;
    if (this.enabled && P.busy) return e.preventDefault(); // he is on his way
    if (!this.enabled || this.paperGone) {
      if (e.currentTarget === this.paper) this.openPreview(null);
      return;
    }
    e.preventDefault();
    this.returnFocus = e.currentTarget;
    // The preview loads now, and once it has, it is laid out unseen while he
    // walks over: opened at the hand-off it then costs no layout. (The
    // résumé's first layout took 25–40 ms in showModal on a slow machine: a
    // hitch just as the sheet leaves his hand, where the eye is following it.)
    this.ensurePreview();
    this.wantWarm = true;
    if (this.previewLoaded) this.warm();
    // The act's files load behind the idle's; if they are not all in yet
    // (or its first frames not decoded), a moment's grace, then the preview
    // straight away (a click never does nothing).
    const late = new Promise((res) => setTimeout(() => res('late'), 2000));
    const ready = Promise.all([P.load('act'), P.ready('act', 0, FADE + 6)]);
    Promise.race([ready.then(() => 'ok'), late]).then((r) => {
      if (P.busy) return;
      if (r !== 'ok') return this.openPreview(null);
      // The act starts and ends on the idle's anchor frame: it cuts in at an
      // idle frame close to it, and the idle goes on from the anchor after.
      const { anchor, n } = this.M.idle;
      P.cut('act', {
        when: (k) => this.entry.has(k),
        fade: FADE,
        then: () => ({ clip: 'idle', k: this.still ? anchor : (anchor + 1) % n }),
      });
      P.play();
    });
  }

  // The render's sheet, at its last frame, becomes the page's: it flies on
  // toward you and lands as the preview.
  handoff() {
    const { s, ox, oy } = this.T;
    const sr = this.section.getBoundingClientRect();
    const at = ([x, y]) => [sr.left + ox + x * s, sr.top + oy + y * s];
    const M = this.M;
    const sh = M.act.sheet; // the render's sheet as it leaves off (render px; R in CSS axes)
    let from;
    if (sh) {
      const perMs = (s * M.fps) / 1000; // render px a frame -> CSS px a ms
      from = { c: at(sh.c), long: sh.long * s, R: sh.R, persp: sh.fpx * s, v: (sh.v || [0, 0]).map((x) => x * perMs), grow: (sh.grow || 0) * perMs };
    } else {
      // only its corners: face-on, turned in the plane (its long side, 0 to 1, along the page sheet's height)
      const pts = M.act.quad.map(at);
      const c = [0, 1].map((k) => pts.reduce((t, p) => t + p[k], 0) / 4);
      const a = Math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0]) - Math.PI / 2;
      const [co, si] = [Math.cos(a), Math.sin(a)];
      from = { c, long: Math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]), R: [[co, -si, 0], [si, co, 0], [0, 0, 1]], persp: 1400, v: [0, 0], grow: 0 };
    }
    this.paperGone = true;
    this.openPreview(from);
  }

  // Lay the closed preview out, unseen, at its open size (style.css
  // .is-warm), in a frame of its own.
  warm() {
    requestAnimationFrame(() => {
      if (this.wantWarm && !this.dlg.open) this.dlg.classList.add('is-warm');
    });
  }

  ensurePreview() {
    if (this.dlg) return this.dlg;
    const d = document.createElement('dialog');
    d.className = 'ln-preview';
    d.setAttribute('aria-labelledby', 'ln-preview-title');
    d.innerHTML = `
      <div class="ln-preview-sheet"><iframe src="/resume/?embed" title="Résumé"></iframe></div>
      <div class="ln-preview-bar">
        <p class="ln-preview-title" id="ln-preview-title">Résumé</p>
        <a class="btn btn-primary" href="/resume.pdf" download="Sheik-Ahmed-Yaseen-Resume.pdf"><span>Download PDF</span><span class="btn-icon" data-icon="download"></span></a>
        <button class="btn ln-preview-close" type="button">Close</button>
      </div>`;
    const icon = this.button.querySelector('[data-icon="download"]');
    if (icon) d.querySelector('[data-icon="download"]').innerHTML = icon.innerHTML;
    // Laid out only after its document has loaded: an iframe given a box
    // before then cost a ~100 ms frame of its own.
    d.querySelector('iframe').addEventListener('load', () => {
      this.previewLoaded = true;
      if (this.wantWarm) this.warm();
    });
    d.querySelector('.ln-preview-close').addEventListener('click', () => d.close());
    d.addEventListener('click', (e) => {
      if (e.target === d) d.close(); // the backdrop
    });
    d.addEventListener('close', () => this.closed());
    document.body.append(d);
    this.dlg = d;
    return d;
  }

  // from: the thrown sheet as the render leaves it (null: just open): its
  // centre on screen, its long side's length face-on, its turn (a rotation
  // in CSS axes), the render camera's focal length (CSS px), and how it is
  // moving: its velocity and how fast its long side grows (CSS px a ms).
  openPreview(from) {
    const d = this.ensurePreview();
    this.wantWarm = false;
    d.classList.remove('is-warm');
    d.showModal();
    d.querySelector('.btn-primary').focus({ preventScroll: true });
    const sheet = d.querySelector('.ln-preview-sheet');
    if (!from || this.still || motionLevel() !== 'full') return;
    const to = sheet.getBoundingClientRect();
    const dx = from.c[0] - (to.left + to.width / 2);
    const dy = from.c[1] - (to.top + to.height / 2);
    const sc = from.long / to.height; // the page sheet's height is the paper's long side
    // its turn as an axis and an angle (rotate3d), unwound as it flies
    const R = from.R;
    const ang0 = (Math.acos(Math.min(1, Math.max(-1, (R[0][0] + R[1][1] + R[2][2] - 1) / 2))) * 180) / Math.PI;
    let ax = [R[2][1] - R[1][2], R[0][2] - R[2][0], R[1][0] - R[0][1]];
    const an = Math.hypot(...ax);
    ax = an > 1e-6 ? ax.map((v) => +(v / an).toFixed(5)) : [0, 0, 1];
    // Thrown at you, as paper. It carries on as the render left it, at its
    // speed (a sheet that stopped in the air would look caught), the air
    // slowing it as it does paper (TC), while a pull to the preview's centre
    // builds from nothing (a quintic: no sudden turn) and lands it at rest.
    // It closes on you at the rate it was, so
    // it grows as 1/distance (fastest as it arrives); it turns its face to
    // you from the start, rocking on the air, the rocking dying out as it
    // lands, a touch past full size.
    const DUR = 780;
    const LAND = 0.82;
    const TL = DUR * LAND; // ms to land
    const STEPS = 40;
    const TC = 200; // ms: how fast the air takes the throw's speed off it
    const P = Math.round(Math.max(600, from.persp));
    const d0 = 1 / Math.max(sc, 0.05);
    const m0 = Math.min(0, -d0 * d0 * (from.grow / to.height) * TL); // its approach, in distance per flight
    const m1 = 1 - d0;
    const kf = [];
    for (let k = 0; k <= STEPS; k++) {
      const u = k / STEPS;
      const t = Math.min(1, u / LAND);
      const h00 = 2 * t ** 3 - 3 * t ** 2 + 1;
      const h10 = t ** 3 - 2 * t ** 2 + t;
      const h01 = 1 - h00;
      const h11 = t ** 3 - t ** 2;
      const pull = t ** 3 * (10 - 15 * t + 6 * t * t);
      const drift = TC * (1 - Math.exp((-t * TL) / TC));
      const ox = (1 - pull) * (dx + from.v[0] * drift);
      const oy = (1 - pull) * (dy + from.v[1] * drift);
      const dist = Math.max(1, h00 * d0 + h10 * m0 + h01 + h11 * m1);
      const scl = u <= LAND ? 1 / dist : 1 + 0.03 * Math.sin(((u - LAND) / (1 - LAND)) * Math.PI);
      const turn = ang0 * (1 - t) ** 2;
      const env = Math.sin(Math.PI * t);
      const ph = 2 * Math.PI * 1.4 * t;
      const rx = 24 * env * Math.sin(ph);
      const ry = -15 * env * Math.sin(ph + 1.1);
      kf.push({
        transform: `perspective(${P}px) translate(${ox}px, ${oy}px) rotate3d(${ax.join(', ')}, ${turn}deg) scale(${scl}) rotateX(${rx}deg) rotateY(${ry}deg)`,
      });
    }
    kf[STEPS] = { transform: 'none' };
    sheet.animate(kf, { duration: DUR, easing: 'linear' });
    d.querySelector('.ln-preview-bar').animate(
      [{ opacity: 0, transform: 'translateY(8px)' }, { opacity: 1, transform: 'none' }],
      { duration: 320, delay: 640, easing: 'cubic-bezier(0.2, 0, 0, 1)', fill: 'backwards' },
    );
  }

  // The preview closed: a new sheet lies on the floor again, and focus goes
  // back where it came from.
  closed() {
    if (this.paperGone) {
      this.paperGone = false;
      this.paper.classList.remove('is-taken');
      this.tag.classList.remove('is-taken');
      this.paper.classList.add('is-back');
      setTimeout(() => this.paper.classList.remove('is-back'), 700);
    }
    (this.returnFocus || this.button).focus({ preventScroll: true });
  }

  teardown() {
    this.player?.destroy();
    this.section.classList.remove('has-lean');
    this.fig?.remove();
    this.paper?.remove();
    this.tag?.remove();
  }
}
