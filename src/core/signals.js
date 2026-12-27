/**
 * The page's signals: what the visitor is doing, for anything that reacts to
 * it (the character, the dioramas, small UI touches).
 *
 * The page emits; listeners react. Page code never reaches into three.js and
 * the character never reaches into the DOM, so a reaction is one listener
 * here rather than choreography written into each section.
 *
 *   state        read any time (every frame, if you like): pointer, active
 *                section, hovered project, focused field, idle, tab hidden
 *   on(type, fn) events, below. { replay: true } also delivers the last one
 *                already sent, so a late listener (the character loads after
 *                the page) doesn't miss a one-off.
 *
 * Events and their detail:
 *   section:enter   { id }                    a main section reached mid-screen
 *   project:hover   { id, el, via }           ~120 ms of hover, or keyboard focus
 *   project:leave   { id }
 *   project:open    { id }                    its case study (emitted by project-detail.js)
 *   pointer:down    { x, y, touch }           a press or a tap
 *   pointer:leave   {}                        the pointer left the window
 *   scroll:burst    { dir, speed }            a fling after a calm spell (dir 1 = down)
 *   field:focus     { name, el }              a contact form field
 *   field:typing    { name, el, length }      at most every 120 ms while typing
 *   field:blur      { name }
 *   form:sending    {}                        emitted by contact.js
 *   form:sent       {}                        the server confirmed (never on the click)
 *   form:failed     {}
 *   resume:click    { el }                    a résumé link (the download is never held)
 *   copy:email      {}
 *   idle:start      { after }                 no input for IDLE.drowsy ms
 *   idle:long       { after }                 no input for IDLE.asleep ms
 *   idle:end        { after }                 input again, after an idle
 *   window:shake    {}                        the browser window shaken about (emitted by hero-him.js)
 *   hero:seen       { at }                    the hidden detector's view has him (emitted by hero-detector.js)
 *   hero:files      {}                        every frame of the hero is in (emitted by hero.js)
 *   tab:hide        {}
 *   tab:return      { away }                  ms the tab was hidden
 *   motion:change   { level }
 */
import { workId } from '../data/addresses.js';
import { onMotionChange, motionLevel } from './motion-pref.js';

export const IDLE = { drowsy: 60_000, asleep: 150_000 };
const HOVER_INTENT = 120; // ms: a sweeping mouse shouldn't set off a flurry
const TYPING_EVERY = 120;

export const state = {
  pointer: { x: 0, y: 0, nx: 0, ny: 0, at: 0, touch: false }, // px, and -1..1 across the viewport
  input: performance.now(), // the last input of any kind (ms, performance.now)
  section: null,
  project: null, // the hovered or focused project's id
  field: null, // the focused contact field's name
  idle: false,
  hidden: document.hidden,
  motion: motionLevel(),
};

const bus = new EventTarget();
const last = new Map();

export function emit(type, detail = {}) {
  last.set(type, detail);
  bus.dispatchEvent(new CustomEvent(type, { detail }));
}

/** Listen for an event; returns the unsubscribe function. */
export function on(type, fn, { replay = false } = {}) {
  const h = (e) => fn(e.detail);
  bus.addEventListener(type, h);
  if (replay && last.has(type)) fn(last.get(type));
  return () => bus.removeEventListener(type, h);
}

let started = false;

/** Start the built-in signals. Cheap: passive listeners and one observer. */
export function initSignals() {
  if (started) return;
  started = true;

  // Pointer: kept as numbers only; nothing runs per move beyond the writes.
  const track = (e) => {
    const p = state.pointer;
    p.x = e.clientX;
    p.y = e.clientY;
    p.nx = (e.clientX / innerWidth) * 2 - 1;
    p.ny = (e.clientY / innerHeight) * 2 - 1;
    p.at = performance.now();
    p.touch = e.pointerType === 'touch';
  };
  addEventListener('pointermove', track, { passive: true });
  addEventListener(
    'pointerdown',
    (e) => {
      track(e);
      emit('pointer:down', { x: e.clientX, y: e.clientY, touch: state.pointer.touch });
    },
    { passive: true }
  );
  document.addEventListener('pointerout', (e) => {
    if (!e.relatedTarget) emit('pointer:leave');
  });

  // Scroll bursts: a fling after a calm spell, not every wheel tick.
  let lastY = scrollY;
  let lastT = performance.now();
  let vel = 0; // px/s, smoothed
  let calmSince = lastT - 1000;
  let flinging = false;
  let calm = 0;
  addEventListener(
    'scroll',
    () => {
      const now = performance.now();
      const dy = scrollY - lastY;
      vel = 0.7 * vel + 0.3 * ((dy / Math.max(1, now - lastT)) * 1000);
      lastY = scrollY;
      lastT = now;
      if (!flinging && Math.abs(vel) > 900 && now - calmSince > 700) {
        flinging = true;
        emit('scroll:burst', { dir: Math.sign(vel), speed: Math.abs(vel) });
      }
      clearTimeout(calm);
      calm = setTimeout(() => {
        flinging = false;
        vel = 0;
        calmSince = performance.now();
      }, 250);
    },
    { passive: true }
  );

  // Idle: any input resets it.
  let lastInput = performance.now();
  let level = 0; // 0 awake, 1 drowsy, 2 asleep
  const wake = () => {
    const now = performance.now();
    if (level > 0) {
      state.idle = false;
      emit('idle:end', { after: now - lastInput });
    }
    level = 0;
    lastInput = state.input = now;
  };
  ['pointermove', 'pointerdown', 'keydown', 'wheel', 'touchstart', 'scroll'].forEach((t) =>
    addEventListener(t, wake, { passive: true, capture: true })
  );
  setInterval(() => {
    if (document.hidden) return;
    const after = performance.now() - lastInput;
    if (level < 1 && after >= IDLE.drowsy) {
      level = 1;
      state.idle = true;
      emit('idle:start', { after });
    }
    if (level < 2 && after >= IDLE.asleep) {
      level = 2;
      emit('idle:long', { after });
    }
  }, 1000);

  // Tab away and back.
  let hiddenAt = 0;
  document.addEventListener('visibilitychange', () => {
    state.hidden = document.hidden;
    if (document.hidden) {
      hiddenAt = performance.now();
      emit('tab:hide');
    } else {
      emit('tab:return', { away: hiddenAt ? performance.now() - hiddenAt : 0 });
      lastInput = performance.now(); // coming back isn't idling
    }
  });

  // The section under the middle of the screen.
  const sections = [...document.querySelectorAll('main > section[id], #footer')];
  if (sections.length && 'IntersectionObserver' in window) {
    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (!e.isIntersecting) continue;
          const id = e.target.id;
          if (id && id !== state.section) {
            state.section = id;
            emit('section:enter', { id });
          }
        }
      },
      { rootMargin: '-50% 0px -50% 0px' } // a line across the middle
    );
    sections.forEach((s) => io.observe(s));
  }

  // Projects: hover with intent, or keyboard focus. Delegated, so it covers
  // the stages, the shelf and the catalogue, and anything rendered later.
  const projectOf = (t) => t?.closest?.('[data-id].stage, [data-id].piece, .cat-row a[href^="/work/"]');
  const idOf = (el) => el.dataset.id ?? workId(el.getAttribute('href'));
  let intent = 0;
  let pending = null;
  const enter = (el, via) => {
    const id = idOf(el);
    if (id === state.project) return;
    if (state.project) emit('project:leave', { id: state.project });
    state.project = id;
    emit('project:hover', { id, el, via });
  };
  const leave = () => {
    clearTimeout(intent);
    pending = null;
    if (!state.project) return;
    const id = state.project;
    state.project = null;
    emit('project:leave', { id });
  };
  document.addEventListener('pointerover', (e) => {
    if (e.pointerType === 'touch') return;
    const el = projectOf(e.target);
    if (!el) return leave();
    if (el === pending || idOf(el) === state.project) return;
    clearTimeout(intent);
    pending = el;
    intent = setTimeout(() => enter(el, 'pointer'), HOVER_INTENT);
  });
  document.addEventListener('focusin', (e) => {
    const el = projectOf(e.target);
    if (el) enter(el, 'focus');
  });
  document.addEventListener('focusout', (e) => {
    if (projectOf(e.target) && !projectOf(e.relatedTarget)) leave();
  });

  // Contact fields: focus, typing (throttled), blur.
  const form = document.querySelector('#contact-form');
  if (form) {
    let typed = 0;
    form.addEventListener('focusin', (e) => {
      const el = e.target.closest('input, textarea');
      if (!el) return;
      state.field = el.name;
      emit('field:focus', { name: el.name, el });
    });
    form.addEventListener('input', (e) => {
      const el = e.target;
      const now = performance.now();
      if (now - typed < TYPING_EVERY) return;
      typed = now;
      emit('field:typing', { name: el.name, el, length: el.value.length });
    });
    form.addEventListener('focusout', (e) => {
      const el = e.target.closest('input, textarea');
      if (!el) return;
      if (state.field === el.name) state.field = null;
      emit('field:blur', { name: el.name });
    });
  }

  // Résumé links and copy-email: noticed, never held up.
  document.addEventListener('click', (e) => {
    const r = e.target.closest?.('[data-resume] a, a[data-resume], a[download][href$=".pdf"]');
    if (r) emit('resume:click', { el: r });
    if (e.target.closest?.('#copy-email')) emit('copy:email');
  });

  onMotionChange((level) => {
    state.motion = level;
    emit('motion:change', { level });
  });
}
