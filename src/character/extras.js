/**
 * The little things he says. Each once a visit, through the same budget as
 * everything else he does unprompted (brain.delight): nothing in the first
 * five seconds, three bubbles a visit at most.
 *
 *   on arrival, one of (the first that fits):
 *     from LinkedIn        a short way to the projects
 *     visits 3, 5 and 10   where you stopped last time, with a link there
 *     midnight to five     he's struggling to stay awake too
 *   woken from a nap       "Just resting my eyes."
 *   the window shaken      "I felt that." (where the live face sways with it)
 *   the detector's view    he disputes its confidence (hero-detector.js)
 *   a right-click on him   how long that frame took to render. The browser's
 *                          own menu opens as always.
 */
import { on, IDLE } from '../core/signals.js';
import { scrollTo } from '../core/smooth-scroll.js';
import { workHref } from '../data/addresses.js';
import { getProject } from '../data/projects.js';
import { shortTitle } from '../sections/projects.js';
import { say } from '../ui/bubble.js';
import { brain } from './brain.js';
import { remember } from './memory.js';
import { spotAt, spotNow } from './spots.js';

const CARD_ON = [3, 5, 10]; // the visits he mentions where you stopped
const ARRIVAL = 75e3; // ms: past this nobody is arriving any more
const SECTIONS = { about: 'About', skills: 'the toolkit', experience: 'Experience', contact: 'Contact' };
const COUNT = ['no', 'one', 'two', 'three', 'four', 'five'];

let up = null; // { name, away } of the bubble showing

function speak(text, at, link = null) {
  up = { name: at.name, away: say(text, { ...at, link }) };
}

/** A link in a bubble that glides there, as the header's do. */
const jump = (el, label) => ({
  href: `#${el.id || 'projects'}`,
  label,
  onClick: (e) => {
    e.preventDefault();
    up?.away();
    scrollTo(el);
    // the keyboard goes along
    el.tabIndex = el.tabIndex < 0 ? -1 : el.tabIndex;
    el.focus({ preventScroll: true });
  },
});

function fromLinkedIn() {
  // The app's own browser says so in its own way.
  return /^(https?:\/\/([a-z0-9-]+\.)*(linkedin\.com|lnkd\.in)\/|android-app:\/\/com\.linkedin\.)/i.test(document.referrer);
}

/** What he has to say to this visitor, if anything. */
function greeting({ n, stop }) {
  if (fromLinkedIn()) {
    const main = document.querySelector('#projects');
    const stages = document.querySelectorAll('#work-stages .stage').length;
    if (main && stages) {
      const count = COUNT[stages] ?? stages;
      return { key: 'linkedin', text: `Short on time? The ${count} main projects are one click away.`, link: () => jump(main, 'Show me') };
    }
  }
  if (CARD_ON.includes(n) && stop) {
    const p = stop.kind === 'section' ? null : getProject(stop.id);
    const el = p ? document.querySelector(`.stage[data-id="${CSS.escape(p.id)}"]`) : document.getElementById(stop.id);
    const name = p ? shortTitle(p) : SECTIONS[stop.id];
    if (name && (el || p)) {
      const link = () => (stop.kind === 'case' || !el ? { href: workHref(p.id), label: 'Open it again', onClick: () => up?.away() } : jump(el, 'Take me there'));
      return { key: 'memory', text: `Back again. Last time you stopped at ${name}.`, link };
    }
  }
  if (new Date().getHours() < 5) return { key: 'late', text: 'It’s late there too.', tired: true };
  return null;
}

/** Returns which visit this is. */
export function initExtras() {
  const me = remember();

  // Hello again, once he's there to say it.
  const hello = me.again ? null : greeting(me);
  if (hello) {
    const waiting = setInterval(() => {
      if (performance.now() > ARRIVAL || (me.section() && me.section() !== 'hero')) return clearInterval(waiting);
      const at = spotNow('hero');
      if (!at || document.hidden || !brain.delight(hello.key, { bubble: true })) return;
      clearInterval(waiting);
      if (hello.tired) brain.queue('tired');
      speak(hello.text, at, hello.link?.());
    }, 400);
  }

  // Caught napping.
  on('idle:end', ({ after }) => {
    if (after < IDLE.asleep || !spotNow('hero')) return;
    setTimeout(() => {
      const at = spotNow('hero');
      if (at && brain.delight('resting', { bubble: true })) speak('Just resting my eyes.', at);
    }, 900); // after the start he wakes with
  });

  // Shaken about, or looked at by a detector: both asked for, once each.
  const answer = (key, text, after) => () =>
    setTimeout(() => {
      const at = spotNow('hero');
      if (at && brain.delight(key, { asked: true, bubble: true })) speak(text, at);
    }, after);
  on('window:shake', answer('shaken', 'I felt that.', 700));
  on('hero:seen', answer('seen', '0.99? I’m right here.', 0));

  // A right-click on him: the menu is the browser's, the remark is his.
  document.addEventListener('contextmenu', (e) => {
    const at = spotAt(e.clientX, e.clientY);
    if (!at) return;
    const time = brain.delight('right-click', { asked: true, repeat: true, bubble: true });
    if (time === 1) speak(`That frame took ${at.frame} to render. Be gentle.`, at);
    else if (time === 2) speak('Gentle, I said.', at);
  });

  // A bubble belongs to him: where he goes or is busy, it goes.
  addEventListener(
    'scroll',
    () => {
      if (!up || spotNow(up.name)) return;
      up.away();
      up = null;
    },
    { passive: true }
  );
  return { visit: me.n };
}
