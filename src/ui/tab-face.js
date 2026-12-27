/**
 * The tab's icon is his face. Leave for another tab and he looks off to the
 * side; stay away a minute and he nods off; come back and he's awake.
 *
 * The icons are his own render (scripts/make-tab-faces.mjs). They take over
 * from the site's monogram once the page is quiet, so they cost the first
 * load nothing, and with motion off he just looks at you.
 */
import { asset } from '../core/asset.js';
import { on } from '../core/signals.js';
import { motionLevel } from '../core/motion-pref.js';

const DIR = '/him/tab';
const FACES = ['awake', 'aside', 'drowsy', 'asleep'];
const NOD_OFF = 60_000;

export function initTabFace() {
  const idle = window.requestIdleCallback ?? ((f) => setTimeout(f, 2000));
  idle(() => start().catch(() => {}), { timeout: 8000 });
}

async function start() {
  // As data, so a face shows the moment it's asked for, even in a tab the
  // browser has put to sleep.
  const src = Object.fromEntries(
    await Promise.all(
      FACES.map(async (f) => {
        const blob = await fetch(asset(`${DIR}/${f}.png`)).then((r) => (r.ok ? r.blob() : Promise.reject(new Error(f))));
        return [f, await new Promise((res) => Object.assign(new FileReader(), { onload: (e) => res(e.target.result) }).readAsDataURL(blob))];
      })
    )
  );
  const link = Object.assign(document.createElement('link'), { rel: 'icon', type: 'image/png' });
  document.querySelectorAll('link[rel="icon"]').forEach((l) => l.remove()); // a browser would pick the SVG over him
  document.head.append(link);

  let timers = [];
  const face = (f) => (link.href = src[f]);
  const later = (f, ms) => timers.push(setTimeout(face, ms, f));
  const clear = () => {
    timers.forEach(clearTimeout);
    timers = [];
  };
  const away = () => {
    clear();
    if (motionLevel() === 'off') return;
    later('aside', 400); // not for a tab flicked past
    later('drowsy', NOD_OFF);
    later('asleep', NOD_OFF + 4000);
  };
  face('awake');
  on('tab:hide', away);
  on('tab:return', ({ away: ms }) => {
    clear();
    if (motionLevel() !== 'off' && ms > NOD_OFF) {
      face('drowsy'); // he comes to
      later('awake', 700);
    } else face('awake');
  });
  if (document.hidden) away(); // opened in the background
}
