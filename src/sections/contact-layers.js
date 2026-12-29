/**
 * Contact, in layers.
 *
 * The hall of the Hero and About, once more. From far to near:
 *
 *   1  the hall       a far picture and a near one
 *   2  "Get in touch"  live text, as large as the room
 *   3  the words      why to write, and where to
 *   4  the résumé     lying on the floor
 *   5  him            all of him, with his shadow and his reflection in the floor
 *   6  the form       a sheet of glass; he leans on its edge
 *   7  before the lens  a camera that watches him, the lit edge of a sheet of glass, out of focus
 *
 * A light falls on him, stronger while he gets the résumé (stage-light.js).
 *
 * Tap the résumé (or press its button) and he gets it: a step, down on one knee,
 * up with it, a look at what it says, a nod, and a flick of the wrist. The moment
 * it leaves his fingers it is the page's (contact-sheet.js): it flies at you and
 * is the résumé itself, open, with him still there beside it.
 *
 * Everything stands in em of the stage from the foot of the card's left edge, as
 * in anim/acts/contact_set.py: he leans on the page's own card whatever its size.
 *
 * Phones, touch, and motion reduced or off get a still of him, and the résumé
 * opens at once.
 */
import '../styles/contact-layers.css';
import { FrameParts, manifest } from '../character/frames.js';
import { asset } from '../core/asset.js';
import { isCoarsePointer } from '../core/device.js';
import { NEAR, ahead } from '../core/line.js';
import { motionLevel, onMotionChange } from '../core/motion-pref.js';
import { addSpot } from '../character/spots.js';
import { gsap } from '../core/motion.js';
import { dawn } from './hall-dawn.js';
import { Sheet } from './contact-sheet.js';
import { HimClips, askAll, clamp, kitOf, smooth } from './him-clips.js';
import { StageLight } from './stage-light.js';

const BASE = '/him/contact/';
const HALL = '/him/about/room';
const WIDE = '(min-width: 900px)';
const PAGE = 793.7; // px: how wide the résumé's own pages are (210 mm)
const SAYS = [0.615, 0.335]; // where his bubbles point, of his picture: by his cheek, under the title
const LATE = 2000; // ms a tap waits for his pictures before the résumé opens without him
const PDF = 'Sheik-Ahmed-Yaseen-Resume.pdf';
const el = (tag, cls, html = '') => Object.assign(document.createElement(tag), { className: cls, innerHTML: html });

/** Once nobody has scrolled for a moment: what takes a while is made ready then, and stops nothing that moves. */
const still = (ms = 450) =>
  new Promise((ok) => {
    let t = 0;
    const again = () => {
      clearTimeout(t);
      t = setTimeout(() => (window.removeEventListener('scroll', again), ok()), ms);
    };
    window.addEventListener('scroll', again, { passive: true });
    again();
  });

/** Him at the glass: he waits there, and brings the sheet when it is wanted. */
class AtTheGlass extends HimClips {
  constructor(kit, room) {
    super(kit, 'glass');
    Object.assign(this, { room, loop: 'leans', want: false, shown: 0 });
    this.near.root.remove(); // (nothing of him is before the glass)
    this.kit.here.add(this);
  }

  get layers() {
    return [this.all];
  }

  get busy() {
    return this.want || this.script?.what === 'brings';
  }

  /** Is he on his way as soon as he is asked? */
  get able() {
    return !!this.frame && this.frames.got.has('act');
  }

  decide() {
    if (!this.want || !this.able) return null;
    this.want = false;
    return { what: 'brings', f: this.run('act', 0, this.M.sets.act.n - 1), end: () => this.room.brought() };
  }

  ahead() {
    // The first of what he may be asked for: he sets off at once.
    return this.script || !this.frames.got.has('act') ? [] : this.run('act', 0, 7).map((f) => f.n);
  }

  step(real) {
    const dt = this.even(real);
    const was = this.frame;
    this.advance(dt);
    if (this.frame) this.shown += dt;
    this.alpha = smooth(0, 0.55, this.shown);
    this.draw();
    if (this.frame !== was) this.room.moved(this.frame, was);
    return dt;
  }
}

class Room {
  constructor(section) {
    this.section = section;
    this.mq = matchMedia(WIDE);
    this.want = { x: 0, y: 0 };
    this.at = { x: 0, y: 0 };
    this.build();
    const change = () => this.near && this.mode !== this.is && this.set();
    this.mq.addEventListener('change', change);
    onMotionChange(change);
    const io = new IntersectionObserver((es, _, e = es.at(-1)) => {
      if (!e.isIntersecting) return;
      io.disconnect();
      this.near = true;
      this.set();
    }, { rootMargin: NEAR });
    ahead(() => this.first());
    io.observe(this.stage);
    new IntersectionObserver((es, _, e = es.at(-1)) => this.show(e.isIntersecting), { rootMargin: '-1px 0px' }).observe(this.stage); // (not while it only touches the window's edge, as it does from the next section)
    addEventListener('pointermove', (e) => {
      if (e.pointerType !== 'touch') this.want = { x: (e.clientX / innerWidth) * 2 - 1, y: (e.clientY / innerHeight) * 2 - 1 };
    }, { passive: true });
    addSpot('contact', {
      frame: 'twelve seconds',
      spot: () => (this.on && this.him && !this.him.busy && !this.flying && !this.box?.open ? this.him.spot(this.stage, SAYS[0], SAYS[1], 'left') : null),
      hit: (x, y) => !!this.on && !!this.him?.hit(x, y),
    });
    if (import.meta.env.DEV) window.__contact = this;
  }

  /** 'live', or 'still': a picture of him, for narrow screens and for whoever wants less motion, or none. */
  get mode() {
    return motionLevel() === 'full' && this.mq.matches && !isCoarsePointer() ? 'live' : 'still';
  }

  /** The page's own words and form, lifted into the room. */
  build() {
    const { section } = this;
    const q = (s) => section.querySelector(s);
    section.classList.add('is-layered');
    this.stage = el('div', 'ct-stage');
    const img = (k) => `<img class="ct-room is-${k}" data-src="${HALL}/${k}.webp" alt="" decoding="async" fetchpriority="high">`;
    this.stage.innerHTML = `<div class="ct-hall" aria-hidden="true">${img('back')}${img('mid')}</div><div class="ct-shade" aria-hidden="true"></div>`;
    this.rooms = [...this.stage.querySelectorAll('.ct-room')];
    dawn(this.stage.firstChild);
    this.light = new StageLight('contact');
    this.title = q('.contact-title');
    this.copy = el('div', 'ct-copy');
    this.lede = q('.contact-copy .section-lede');
    this.card = q('.form-wrap');
    this.button = q('.contact-resume');
    this.words = el('div', 'ct-words');
    this.words.append(q('.eyebrow'), this.title);
    const own = el('li', ''); // (the résumé's button, with the other ways to him)
    own.append(this.button);
    q('.social').append(own);
    this.copy.append(q('.contact-copy'));
    // On the floor by the card: the sheet, what it is, and him.
    this.floor = el('div', 'ct-floor');
    this.paper = Object.assign(el('button', 'ct-paper', '<img alt="" draggable="false">'), { type: 'button' });
    this.paper.setAttribute('aria-label', 'Résumé: he’ll bring it to you');
    this.tag = el('p', 'ct-tag', '<span><b>Résumé</b> · <i></i></span>');
    this.tag.setAttribute('aria-hidden', 'true');
    this.pane = el('div', 'ct-pane'); // (narrow, the form is further down: what he leans on is a sheet of glass)
    this.pane.setAttribute('aria-hidden', 'true');
    this.floor.append(this.paper, this.tag, this.pane, this.card);
    this.stage.append(this.light.beam, this.words, this.copy, this.floor, this.light.near);
    q('.contact-grid').remove();
    section.append(this.stage);
    for (const b of [this.button, this.paper]) b.addEventListener('click', (e) => this.ask(e));
  }

  /** All there is of him here. */
  async whole() {
    const M = (this.M = await manifest(BASE));
    return (this.kit ??= kitOf(M, new FrameParts(M, BASE, this.stage)));
  }

  /** What it is first seen with: the hall, and him. */
  async first() {
    this.rooms.forEach((i) => (i.src ||= asset(i.dataset.src)));
    if (this.mq.matches) this.light.load();
    this.paper.firstChild.src ||= asset(`${BASE}paper.webp`);
    if (this.mode === 'still') return void (new Image().src = asset(`${BASE}still.webp`));
    await (await this.whole()).parts.lead('leans');
  }

  async set() {
    this.leave();
    const mode = (this.is = this.mode);
    this.first().catch(() => {}); // (what is wrong is said below)
    this.stage.classList.toggle('is-live', mode === 'live');
    this.tag.querySelector('i').textContent = mode === 'live' ? 'tap it, he’ll bring it' : 'tap to open it';
    this.paper.setAttribute('aria-label', mode === 'live' ? 'Résumé: he’ll bring it to you' : 'Open the résumé');
    // Narrow, the ways to write and the form stand under the room.
    if (this.mq.matches) {
      this.copy.firstChild.prepend(this.lede);
      this.stage.insertBefore(this.copy, this.floor);
      this.floor.append(this.card);
    } else {
      this.words.append(this.lede);
      this.stage.after(this.copy, this.card);
    }
    try {
      const { parts } = await this.whole();
      if (this.is !== mode) return;
      this.lay();
      this.sizes ??= new ResizeObserver(() => this.clear());
      this.sizes.observe(this.stage);
      this.sizes.observe(this.copy);
      if (mode === 'still') return this.poster();
      const him = (this.him = Object.assign(new AtTheGlass(this.kit, this), { sure: false }));
      this.put(him.all.root);
      await parts.begin('leans');
      him.sure = true;
      if (this.is !== mode) return;
      await parts.fetch('act');
      await still();
      if (this.is === mode) this.ensure(); // (the résumé's page and its print, before anyone asks)
    } catch (e) {
      console.warn('[contact-layers]', e);
    }
  }

  /** The sheet on the floor, and what is written under it. */
  lay() {
    const { M } = this;
    const [x, y, w, h] = M.paper.box;
    const img = this.paper.firstChild;
    const [l, t, r, b] = M.paper.tap; // where it can be tapped, in it
    Object.assign(this.paper.style, { left: `${x + l}em`, top: `${y + t}em`, width: `${r - l}em`, height: `${b - t}em` });
    Object.assign(img.style, { left: `${-l}em`, top: `${-t}em`, width: `${w}em`, height: `${h}em` });
    this.tag.style.left = `${x + (l + r) / 2}em`;
    this.stage.classList.add('has-paper');
  }

  /** Before the lens, but not before what can be pressed. */
  clear() {
    if (this.mq.matches) this.light.keepOff([...this.copy.querySelectorAll('a, button')]);
  }

  put(root) {
    const [x, y, w, h] = this.M.views.glass.box;
    root.className = 'ct-him';
    root.style.cssText = `left:${x}em;top:${y}em;width:${w}em;height:${h}em`;
    this.tag.after(root);
    this.root = root;
  }

  poster() {
    const root = el('div', '');
    root.setAttribute('aria-hidden', 'true');
    root.append(Object.assign(new Image(), { src: asset(`${BASE}still.webp`), alt: '', decoding: 'async' }));
    this.put(root);
  }

  leave() {
    this.him?.leave();
    this.root?.remove();
    this.sheet?.dispose();
    Object.assign(this, { him: null, root: null, sheet: null, flying: false });
    this.stage.classList.remove('has-paper', 'is-taken', 'is-acting');
  }

  // ------------------------------------------------------------- each frame
  show(on) {
    if (on === this.on) return;
    this.on = on;
    if (on) {
      let last = performance.now();
      const tick = (now) => {
        this.raf = requestAnimationFrame(tick);
        const dt = (now - last) / 1000;
        last = now;
        if (dt > 0 && !this.manual) this.step(dt);
      };
      this.raf = requestAnimationFrame(tick);
    } else {
      cancelAnimationFrame(this.raf);
      if (!this.him) return;
      this.him.wants = [];
      askAll(this.kit);
    }
  }

  step(dt) {
    const k = 1 - Math.exp(-Math.min(dt, 0.06) / 0.19);
    const live = this.is === 'live';
    for (const a of ['x', 'y']) this.at[a] += ((live ? this.want[a] : 0) - this.at[a]) * k;
    const r = this.stage.getBoundingClientRect();
    this.drift(live ? clamp((r.top + r.height / 2 - innerHeight / 2) / innerHeight, -1.2, 1.2) : 0);
    const s = this.him?.step(dt) ?? dt;
    if (!this.flying || !s) return;
    const there = this.sheet.step(s);
    this.veil.style.opacity = smooth(0.05, 0.8, this.sheet.e); // (the room goes dark as the page comes near)
    if (there) this.landed();
  }

  /** Far things lag behind the page and go a little with the pointer; the words before him run ahead of it. He, his sheet and the glass are one. */
  drift(p) {
    const { x, y } = this.at;
    const set = (e, dx, dy, k) => (e.style.transform = `translate3d(${(x * dx).toFixed(2)}px, ${(y * dy - p * k).toFixed(2)}px, 0)`);
    set(this.rooms[0], 15, 5, 70);
    set(this.rooms[1], 8, 3, 34);
    set(this.words, 5, 2, 24);
    this.light.move(this.at, 0, p * 96);
    if (this.mq.matches) set(this.copy, -5, -2, -12);
    else this.copy.style.transform = '';
  }

  // ------------------------------------------------------------ the résumé
  /** The button, or the sheet itself. */
  ask(e) {
    if (!this.is) return; // (without him the button is a download)
    e.preventDefault();
    const busy = !!this.him?.busy;
    if (this.box?.open || (busy && !this.gone)) return; // (he is on his way with it)
    this.from = e.currentTarget;
    this.ensure();
    if (this.is !== 'live' || !this.him || busy) return this.open(); // (busy: shut again before he is back up)
    this.him.want = true;
    clearTimeout(this.late);
    this.late = setTimeout(() => {
      if (!this.him?.want) return;
      this.him.want = false; // his pictures aren't here yet: a tap is never for nothing
      this.open();
    }, LATE);
  }

  /** He is in another picture than before. */
  moved(frame, was) {
    const act = frame.set === 'act';
    if (act !== (was?.set === 'act')) this.stage.classList.toggle('is-acting', act);
    if (act && was?.set !== 'act') this.stage.classList.add('is-taken'); // (from here the sheet is in his pictures)
    if (act && !this.gone && frame.i > this.M.sheet.frame) {
      this.gone = true;
      this.open(true);
    }
  }

  brought() {
    this.gone = false;
  }

  /** The résumé's own page, framed; and the print that flies there. */
  ensure() {
    if (!this.box) {
      const d = (this.box = el('dialog', 'ct-open is-warm')); // (laid out, unseen, from the start: opening it then costs nothing)
      d.setAttribute('aria-labelledby', 'ct-open-title');
      d.innerHTML = `
        <div class="ct-veil"></div>
        <div class="ct-page"><iframe src="/resume/?embed" title="Résumé" tabindex="0"></iframe></div>
        <div class="ct-bar">
          <p id="ct-open-title">Résumé <span>· two pages</span></p>
          <a class="btn btn-primary" href="/resume.pdf" download="${PDF}"><span>Download PDF</span><span class="btn-icon">${this.button.querySelector('.btn-icon')?.innerHTML ?? ''}</span></a>
          <button class="btn ct-close" type="button">Close</button>
        </div>`;
      const frame = d.querySelector('iframe');
      this.page = d.querySelector('.ct-page');
      this.veil = d.querySelector('.ct-veil');
      this.page.style.backgroundImage = `url(${asset(`${BASE}print.webp`)})`;
      frame.addEventListener('load', async () => {
        // Its first page fills the frame to the edge, as the sheet does that lands there.
        frame.contentDocument.head.append(Object.assign(document.createElement('style'), { textContent: 'html{scrollbar-width:none;background:#1a1626}.resume{padding:0!important;gap:18px!important;zoom:1!important}.sheet{box-shadow:none!important}' }));
        await frame.contentWindow.__resume?.ready;
        d.classList.add('is-loaded');
      });
      const fit = () => frame.style.setProperty('--fit', this.page.clientWidth / PAGE);
      new ResizeObserver(fit).observe(this.page);
      d.querySelector('.ct-close').addEventListener('click', () => this.shut());
      d.addEventListener('click', (e) => e.target === d && this.shut());
      d.addEventListener('cancel', (e) => (e.preventDefault(), this.shut()));
      d.addEventListener('close', () => this.closed());
      document.body.append(d);
    }
    if (this.is === 'live' && !this.sheet) this.print();
  }

  async print() {
    const { M } = this;
    try {
      const pic = await createImageBitmap(await (await fetch(asset(`${BASE}print.webp`))).blob());
      if (this.is !== 'live' || this.sheet) return;
      const s = new Sheet(M.sheet, M.camera, pic);
      pic.close();
      if (!s.gl) return;
      this.sheet = s;
      this.veil.after(s.canvas);
    } catch (e) {
      console.warn('[contact-layers]', e);
    }
  }

  /** thrown: it is on its way from his hand; else it is simply there. */
  open(thrown = false) {
    const { box } = this;
    if (box.open) return;
    this.stage.classList.add('is-taken', 'is-open');
    box.classList.remove('is-there');
    const fly = thrown && this.sheet;
    box.classList.toggle('is-flying', !!fly);
    box.showModal();
    box.querySelector('.btn-primary').focus({ preventScroll: true });
    if (!fly) return void requestAnimationFrame(() => box.classList.add('is-there'));
    const f = this.floor.getBoundingClientRect();
    this.sheet.throw_([f.left, f.bottom], parseFloat(getComputedStyle(this.floor).fontSize), this.page.getBoundingClientRect());
    this.flying = true;
  }

  landed() {
    this.flying = false;
    const { box, sheet } = this;
    box.classList.remove('is-flying');
    box.classList.add('is-there');
    this.veil.style.opacity = '';
    // (the page itself comes up over its print, and the print goes)
    this.gone_ = setTimeout(() => sheet.clear(), 400);
  }

  /** It goes as gently as it came. */
  shut() {
    const { box } = this;
    if (!box.open || box.classList.contains('is-leaving')) return;
    if (this.flying || motionLevel() !== 'full') return box.close();
    clearTimeout(this.gone_);
    this.sheet?.clear();
    this.stage.classList.remove('is-open');
    box.classList.add('is-leaving');
    setTimeout(() => box.close(), 290);
  }

  closed() {
    clearTimeout(this.gone_);
    this.veil.style.opacity = '';
    this.flying = false;
    this.sheet?.clear();
    this.box.classList.remove('is-there', 'is-flying', 'is-leaving');
    // A new one lies on the floor again.
    this.stage.classList.remove('is-taken', 'is-open');
    this.paper.classList.add('is-back');
    setTimeout(() => this.paper.classList.remove('is-back'), 700);
    (this.from ?? this.button).focus({ preventScroll: true });
  }

  /** The two words come in from behind him, to either side. */
  enter() {
    if (motionLevel() !== 'full') return;
    [...this.title.children].forEach((w, i) => gsap.from(w, { xPercent: i ? -9 : 9, opacity: 0, duration: 1.2, delay: 0.08 * i, ease: 'expo.out', clearProps: 'transform,opacity', scrollTrigger: { trigger: this.stage, start: 'top 55%', once: true } }));
  }
}

export function initContactLayers() {
  const section = document.querySelector('#contact');
  if (section?.querySelector('.form-wrap')) new Room(section).enter();
}
