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
 * its frames they are made one after another, the nearest first, so each
 * stands ready when it is reached. On a computer with less than 8 GB only
 * those are made that someone stops at (within 300 px). All of it is done
 * while the page rests (pace.js): who scrolls on sees the loop until they stop.
 *
 * QA switches: ?3d=force (ignore the gate: headless GPUs trip the performance
 * caveat), ?3d=cal (as force, and on the dev server every diorama shows the
 * calibration scene), ?3d=off.
 */
import { versionOf } from '../core/asset.js';
import { isCoarsePointer } from '../core/device.js';
import { motionLevel } from '../core/motion-pref.js';
import { on } from '../core/signals.js';
import { icons } from '../core/util.js';
import { rest, turn } from './pace.js';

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

/** When the page has made its entrance, or in `most` ms from now. */
async function entered(most) {
  const end = performance.now() + most;
  const { classList } = document.documentElement;
  while (performance.now() < end && !classList.contains('intro-done')) await new Promise((r) => setTimeout(r, 150));
}

/** Room for all of them beside the hero's frames. (Browsers that don't say are given the benefit of the doubt.) */
const roomy = (navigator.deviceMemory ?? 8) >= 8;

/**
 * The page's own dioramas still to be made. One at a time: the first is ready
 * soonest that way, and there is never more than one's pictures unpacked.
 */
const line = new Set();
/** A file that never comes doesn't hold up the others for longer (ms). */
const PATIENCE = 12000;
let ahead = false; // those that aren't near yet, too
let making = false;

/** The one nearest to the middle of the screen; none while a case study hides the page. */
function nearest() {
  let best = null;
  let least = Infinity;
  for (const h of line) {
    if (!h.near && (!ahead || h.shy)) continue;
    const { height, top, bottom } = h.media.getBoundingClientRect();
    const far = Math.abs(top + bottom - innerHeight);
    if (height && far < least) [best, least] = [h, far];
  }
  return best;
}

async function makeNext() {
  if (making) return;
  making = true;
  await pageLoaded;
  for (;;) {
    await rest(); // (nearest to where the visitor has stopped)
    const h = nearest();
    if (!h) break;
    line.delete(h);
    h.io.disconnect();
    const made = h.start().catch((e) => console.warn('[3d]', e));
    await Promise.race([made, new Promise((r) => setTimeout(r, PATIENCE))]);
  }
  making = false;
}

if (roomy) {
  new Promise((resolve) => on('hero:files', resolve, { replay: true }))
    .then(() => entered(4000))
    .then(() => {
      ahead = true;
      makeNext();
    });
}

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
 * `piece` attaches a project's jar instead: { id, v } names its live build (public/pieces/<id>/live/,
 * versioned by src/data/pieces.json), and its chapters come from the
 * project's piece.chapters. On the shelf ('shelf') those near are made while
 * the page rests, one after the other, and the one pointed at at once (wake).
 * @param {HTMLElement} media
 * @param {object} project
 * @param {{ context: 'stage'|'card'|'case'|'shelf', tier: string, onOpen?: () => void, onLive?: (slot) => void, onToy?: (key, value) => void, resume?: object,
 *           piece?: { id: string, v: string }, pull?: number, phase?: () => ({ t: number, d: number, playing: boolean } | null) }} opts
 */
export function attach3d(media, project, opts) {
  const piece = opts.piece ?? null;
  const id = piece ? 'piece' : sceneFor(project);
  if (!id || !media) return null;
  const mode = mode3d(opts.tier);
  if (mode === 'off') return null;

  const h = { media, active: false, slot: null, started: null, near: false, shy: opts.context === 'shelf', destroyed: false, io: null, btn: null };
  const where = piece
    ? { base: `/pieces/${piece.id}/live/`, version: piece.v, meta: { chapters: h.shy ? [] : project.piece?.chapters ?? [] } }
    : { base: `/3d/${id}/`, version: versionOf(`/3d/${id}`), meta: sceneMeta(project) };

  const make = async () => {
    await pageLoaded;
    await turn(); // (three.js starts in one piece, and so does the engine after it)
    if (h.destroyed) return;
    const { Slot } = await loadSlot();
    await turn();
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
  h.start = () => (h.started ??= make());

  if (mode === 'auto') {
    // (A stage is watched until its turn: it may be left and come back to.)
    const own = opts.context === 'stage' || h.shy;
    h.io = new IntersectionObserver(
      (es) => {
        h.near = es.at(-1).isIntersecting;
        if (!h.near) return;
        if (own) return void makeNext();
        h.io.disconnect();
        h.start();
      },
      { rootMargin: '300px' }
    );
    h.io.observe(media);
    if (own) line.add(h);
    if (own && ahead) makeNext();
  } else if (!h.shy) {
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
      h.start().then(() => btn.remove());
    });
    media.appendChild(btn);
    h.btn = btn;
  }

  const handle = {
    setActive(on) {
      h.active = on;
      h.slot?.setActive(on);
    },
    /** Make it now, whatever else waits. */
    wake() {
      line.delete(h);
      h.io?.disconnect();
      h.start().catch((e) => console.warn('[3d]', e));
    },
    snapshot: () => h.slot?.snapshot(),
    get slot() {
      return h.slot;
    },
    destroy() {
      h.destroyed = true;
      line.delete(h);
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
