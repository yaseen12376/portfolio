/**
 * What he remembers of a visitor, on this device only (localStorage;
 * nothing is sent anywhere): how many visits, and where the last one
 * stopped. A visit is new after half an hour away; after half a year he has
 * forgotten. The nod for a returning visitor is the brain's own (VISIT in
 * brain.js); this is for the things he says.
 */
import { on, state as page } from '../core/signals.js';

const KEY = 'portfolio-visits';
const GAP = 30 * 60e3;
const FORGET = 180 * 864e5;

const read = () => {
  try {
    return JSON.parse(localStorage.getItem(KEY));
  } catch {
    return null;
  }
};

/**
 * Counts this visit and follows where it goes. Returns { n, stop }: which
 * visit this is, and where the one before it stopped:
 *   { kind: 'case' | 'stage', id } a project (its case study, or its stage)
 *   { kind: 'section', id }        a section
 *   null                           never past the hero
 */
export function remember() {
  const was = read();
  const now = Date.now();
  const known = was && now - was.at < FORGET;
  const same = known && now - was.at < GAP; // a reload, or a link followed back
  const me = same
    ? { ...was, at: now }
    : { n: (known ? was.n : 0) + 1, at: now, stop: null, before: known ? was.stop : null };

  const save = () => {
    me.at = Date.now();
    try {
      localStorage.setItem(KEY, JSON.stringify(me));
    } catch {
      /* storage off: he doesn't know you, and that's fine */
    }
  };
  const at = (kind, id) => {
    me.stop = { kind, id };
    save();
  };
  // The hero isn't a place to go back to: everyone starts there.
  on('section:enter', ({ id }) => !['hero', 'projects', 'footer'].includes(id) && at('section', id));
  on('project:open', ({ id }) => at('case', id));
  // Which of the three stages: the one across the middle of the screen.
  const stages = document.querySelectorAll('.stage[data-id]');
  if (stages.length && 'IntersectionObserver' in window) {
    const io = new IntersectionObserver(
      (es) => es.forEach((e) => e.isIntersecting && at('stage', e.target.dataset.id)),
      { rootMargin: '-50% 0px -50% 0px' }
    );
    stages.forEach((s) => io.observe(s));
  }
  save();
  addEventListener('pagehide', save);
  on('tab:hide', save);
  return { n: me.n, stop: me.before, again: same, section: () => page.section };
}
