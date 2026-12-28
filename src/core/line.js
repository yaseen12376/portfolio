/**
 * What the page fetches of him waits in one line: what belongs to the section
 * nearest the middle of the window goes first, and what the next ones begin
 * with goes before what this one will only need later.
 *
 * All of it is a couple of hundred megabytes. Asked for all at once, whoever
 * went from the top straight to Contact waited for what they had jumped over,
 * and a wall of 24 KB for the 31 MB of his walks before it. So it comes in
 * files of a second of him each (clip-parts.js), and only a few of them are on
 * their way at any time.
 *
 * And what a section is first seen with is fetched ahead, as soon as the hero
 * has all of its own: its room, and his first two seconds in it. The rest comes
 * once the page gets near.
 */
import { on } from './signals.js';

/** Near enough for all of a section to be wanted: whatever is nearer still goes before it. */
export const NEAR = '300% 0px';
/** Files on their way at once. Enough to keep a fast line full from one to the next, and few enough that a jump waits for no more than these. */
const LANES = 4;
/** What a section is first seen with counts as so much nearer (windows): once it is NEAR, before all else. */
const FIRST = 3.5;
/** Nearer than this it is wanted now, and asked for as such (windows). */
const SOON = 0.5;
/** Farther than this it is out of the way of what is wanted now (windows): someone has jumped. */
const GONE = 3;

const waiting = [];
const going = new Set();
let busy = 0;

/** How far from the middle of the window it is (windows). */
function far(el) {
  if (!el.isConnected) return Infinity;
  const { top, bottom, height } = el.getBoundingClientRect();
  return height ? Math.max(top / innerHeight - 0.5, 0.5 - bottom / innerHeight, 0) : Infinity; // (no height: behind an open case study)
}

/**
 * Do it when it's its turn. job: (priority, signal) => Promise, 'high' for what
 * is wanted now; el: what it's for (null: for what is open over the page);
 * first: it is seen with this; of: a name, for whoever has to hurry it (hurry).
 */
export function inLine(el, job, { first = false, of = null } = {}) {
  return new Promise((ok, no) => {
    waiting.push({ el, job, of, ok, no, first, now: hurried.has(of) });
    next();
  });
}

const hurried = new Set();

/** Someone waits for this: before everything else. */
export function hurry(of) {
  hurried.add(of);
  for (const w of [...waiting, ...going]) if (w.of === of) w.now = true;
  next();
}

function next() {
  const at = new Map([[null, 0]]);
  const near = (w) => {
    if (w.now) return -Infinity;
    if (!at.has(w.el)) at.set(w.el, far(w.el));
    return at.get(w.el) - (w.first ? FIRST : 0);
  };
  // A browser can't be told that what it fetches is wanted sooner than it was,
  // and lets everything asked for since go past it. So it is asked for again:
  // now what has become urgent, later what was left behind in a jump. (What
  // has come of it is in the browser's cache: it goes on from there.)
  const urgent = waiting.some((w) => near(w) <= SOON);
  for (const w of going) if (w.low ? near(w) <= SOON : urgent && near(w) > GONE) w.halt.abort();
  while (busy < LANES && waiting.length) {
    let [best, least] = [0, NaN];
    waiting.forEach((w, i) => {
      const d = near(w);
      if (!(d >= least)) [best, least] = [i, d];
    });
    go(waiting.splice(best, 1)[0], least > SOON);
  }
}

function go(w, low) {
  Object.assign(w, { low, halt: new AbortController() });
  going.add(w);
  if (!busy++) from = performance.now();
  w.job(low ? 'low' : 'high', w.halt.signal)
    .then(w.ok, (e) => (w.halt.signal.aborted ? void waiting.push(w) : w.no(e)))
    .finally(() => {
      going.delete(w);
      if (!--busy) spent += performance.now() - from;
      next();
    });
}

addEventListener('scrollend', next);

let bytes = 0;
let spent = 0;
let from = 0;

/** So much of it has come. */
export function came(n) {
  bytes += n;
  if (bytes < 24e6) return;
  // (What the line did a while ago counts for less and less.)
  const now = performance.now();
  spent = (spent + now - from) / 2;
  from = now;
  bytes /= 2;
}

/** How fast it comes, bytes a second; 0 while too little has come to tell. */
export const pace = () => (bytes < 1e6 ? 0 : (1000 * bytes) / (spent + (busy ? performance.now() - from : 0)));

const { saveData, effectiveType } = navigator.connection ?? {};
/** Whoever pays for every megabyte, or waits long for one, gets nothing they haven't come near. */
const spare = !saveData && !/2g|3g/.test(effectiveType ?? '');
let ready = new Promise((r) => on('hero:files', r, { replay: true }));

/** What a section is first seen with (job), before anyone gets there: once the hero has its files, a section a picture. */
export function ahead(job) {
  if (!spare) return;
  ready = ready.then(() => new Promise(requestAnimationFrame)).then(() => void Promise.resolve(job()).catch(() => {})); // (whoever gets there asks again, and says what is wrong)
}
