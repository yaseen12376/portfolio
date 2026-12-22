/**
 * The only diorama code in the initial bundle. It imports nothing from three.js.
 *
 * It decides, per visitor, how the dioramas behave:
 *   auto  desktop-class device: a diorama goes live as its card scrolls in
 *   tap   phones, coarse pointers, modest networks, low memory: the Blender
 *         still stays until a tap on "Play in 3D" loads the live scene
 *   off   reduced motion, Save-Data, 2G, no WebGL2: stills only, which already
 *         carry the miniature blur and glow, so nothing looks missing
 *
 * and loads the engine lazily, after the page has finished loading. On auto
 * the page's own dioramas don't wait to be scrolled to: once the hero has all
 * its frames they are made one after another, so each stands ready when it is
 * reached. One that is reached first (within 300 px) is made at once, and on a
 * computer with less than 8 GB each is made only then.
 *
 * QA switches: ?3d=force (ignore the gate: headless GPUs trip the performance
 * caveat), ?3d=cal (as force, and on the dev server every diorama shows the
 * calibration scene), ?3d=off.
 */
import { isCoarsePointer } from '../core/device.js';
import { motionLevel } from '../core/motion-pref.js';
import { on } from '../core/signals.js';
import { icons } from '../core/util.js';
import { nextFrame } from './pace.js';

const q = new URLSearchParams(location.search).get('3d');

let cached = null;

function hasWebGL2() {
  try {
    const gl = document.createElement('canvas').getContext('webgl2');
    gl?.getExtension('WEBGL_lose_context')?.loseContext();
    return !!gl;
  } catch {
    return false;
  }
}

/** Forget the answer: the motion level changed. */
export const resetMode3d = () => (cached = null);

export function mode3d(tier) {
  if (cached) return cached;
  if (q === 'off') return (cached = 'off');
  if (q === 'force' || q === 'cal') return (cached = 'auto');
  const conn = navigator.connection || {};
  const starved = conn.saveData === true || ['slow-2g', '2g'].includes(conn.effectiveType);
  const level = motionLevel();
  if (level === 'off' || starved || !hasWebGL2()) return (cached = 'off');
  // Reduced: nothing plays by itself, but a diorama the visitor asks for may.
  if (level === 'reduced') return (cached = 'tap');
  if (tier === 'low') return (cached = 'off');
  const phoneLike = matchMedia('(max-width: 899.98px)').matches || isCoarsePointer();
  const lowMemory = (navigator.deviceMemory ?? 8) < 3;
  return (cached = phoneLike || lowMemory || tier !== 'high' ? 'tap' : 'auto');
}

const pageLoaded = new Promise((resolve) => {
  if (document.readyState === 'complete') resolve();
  else addEventListener('load', () => resolve(), { once: true });
}).then(() => new Promise((r) => (window.requestIdleCallback ? requestIdleCallback(() => r(), { timeout: 1500 }) : setTimeout(r, 300))));

/**
 * When the page stands still: its entrance over and nobody scrolling, or in
 * `most` ms from now. Setting the graphics up is one piece of work of 30 ms
 * and more, a hitch in whatever moves.
 */
async function atRest(most) {
  const end = performance.now() + most;
  const { classList } = document.documentElement;
  for (let y = NaN; performance.now() < end && !(y === scrollY && classList.contains('intro-done')); ) {
    y = scrollY;
    await new Promise((r) => setTimeout(r, 150));
  }
}

/** Room for all of them beside the hero's frames. (Browsers that don't say are given the benefit of the doubt.) */
const roomy = (navigator.deviceMemory ?? 8) >= 8;

/** The dioramas made ahead of the visitor, in the page's order. */
let ahead = new Promise((resolve) => on('hero:files', resolve, { replay: true })).then(() => atRest(4000));

// Every attached diorama by its media box, so a case study can pick up the
// state its card was left in.
const handles = new WeakMap();

/** The toy state of the diorama in `media`, if it has one. */
export const snapshot3d = (media) => (media ? handles.get(media)?.snapshot() ?? null : null);

let slotModule = null;
const loadSlot = () => (slotModule ??= import('./slot.js'));

/** ?3d=cal swaps every diorama for the calibration scene, on the dev server only. */
const cal = import.meta.env.DEV && q === 'cal';

/** Which diorama a project shows. */
export const sceneFor = (project) => (cal ? '_calibration' : project?.scene3d?.id ?? null);

/** The words for a project's diorama (chapters, tour), from its data. */
export const sceneMeta = (project) => (cal ? null : project?.scene3d ?? null);

/**
 * Attach a diorama to a project's media box. Returns a handle, or null when
 * this visitor gets stills only.
 *
 * `piece` attaches a project's jar instead (its case study only: the shelf
 * never goes live): { id, v } names its live build (public/pieces/<id>/live/,
 * versioned by src/data/pieces.json), and its chapters come from the
 * project's piece.chapters.
 * @param {HTMLElement} media
 * @param {object} project
 * @param {{ context: 'stage'|'card'|'case', tier: string, onOpen?: () => void, onLive?: (slot) => void, resume?: object,
 *           piece?: { id: string, v: string }, pull?: number, phase?: () => ({ t: number, d: number, playing: boolean } | null) }} opts
 */
export function attach3d(media, project, opts) {
  const piece = opts.piece ?? null;
  const id = piece ? 'piece' : sceneFor(project);
  if (!id || !media) return null;
  const mode = mode3d(opts.tier);
  if (mode === 'off') return null;

  const h = { active: false, slot: null, started: null, destroyed: false, io: null, btn: null };
  const where = piece
    ? { base: `/pieces/${piece.id}/live/`, version: piece.v, meta: { chapters: project.piece?.chapters ?? [] } }
    : { base: `/3d/${id}/`, meta: sceneMeta(project) };

  const make = async () => {
    await pageLoaded;
    if (h.destroyed) return;
    const { Slot } = await loadSlot();
    await nextFrame(); // (three.js has just started, and the engine is next)
    if (h.destroyed) return;
    h.slot = new Slot(media, { id, ...where, ...opts });
    h.slot.setActive(h.active);
    try {
      await h.slot.load();
    } catch (e) {
      if (e?.name === 'AbortError') return;
      console.warn('[3d]', id, e);
      media.dataset['3d'] = 'error';
    }
  };
  const start = () => (h.started ??= make());

  if (mode === 'auto') {
    h.io = new IntersectionObserver(
      ([e]) => {
        if (!e.isIntersecting) return;
        h.io.disconnect();
        start();
      },
      { rootMargin: '300px' }
    );
    h.io.observe(media);
    if (opts.context === 'stage' && roomy) ahead = ahead.then(start).catch(() => {});
  } else {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'media-3d-play';
    // (setAttribute takes the title as text: no escaping, or an ampersand
    // would be read out as "amp".)
    btn.setAttribute('aria-label', piece ? `Turn the ${project.title} model in 3D` : `Play the ${project.title} diorama in 3D`);
    btn.innerHTML = `<span class="media-3d-play-icon" aria-hidden="true">${icons.cube}</span><span>${piece ? 'Turn it in 3D' : 'Play in 3D'}</span>`;
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      e.stopPropagation();
      btn.disabled = true;
      btn.classList.add('is-loading');
      h.active = true;
      start().then(() => btn.remove());
    });
    media.appendChild(btn);
    h.btn = btn;
  }

  const handle = {
    setActive(on) {
      h.active = on;
      h.slot?.setActive(on);
    },
    snapshot: () => h.slot?.snapshot(),
    get slot() {
      return h.slot;
    },
    destroy() {
      h.destroyed = true;
      h.io?.disconnect();
      h.btn?.remove();
      h.slot?.destroy();
      h.slot = null;
      if (handles.get(media) === handle) handles.delete(media);
    },
  };
  handles.set(media, handle);
  return handle;
}
