/**
 * The page's second file: everything that lives in the page once it stands.
 * Him, in every section; the case studies, which open over it; the credits;
 * the small things in the tab and the console.
 *
 * The first (main.js) is the page itself: its words, its menu, its scrolling.
 * It asks for this one the moment it runs, and doesn't wait for it to show the
 * page: he comes a moment later, behind the curtain on a first visit, and the
 * page stands without him where he can't come.
 *
 * (Not announced in the page's head with a modulepreload: measured on a slow
 * phone line, it then took the line from the first file and the styles, and
 * everything was seen later: first paint 2.7 s for 1.9, curtain up 7.9 for 6.9.)
 */
import './data/chapters.js'; // (what the models' chapters say goes into the projects)

import { initExtras } from './character/extras.js';
import { initAboutLayers } from './sections/about-layers.js';
import { initContactLayers } from './sections/contact-layers.js';
import { initExperienceLayers } from './sections/experience-layers.js';
import { initCredits } from './sections/footer-credits.js';
import { initShelfCameo } from './sections/shelf-cameo.js';
import { initToolkitLayers } from './sections/toolkit-layers.js';
import { initConsoleHello } from './ui/console-hello.js';
import { initPrint } from './ui/print.js';
import { initTabFace } from './ui/tab-face.js';

export { brain } from './character/brain.js';
export { initHeroLayers, curtainUp } from './sections/hero-layers.js';
export { initProjectRouting } from './sections/project-detail.js';
export { initWorkCameo } from './sections/work-cameo.js';

/** What doesn't depend on how wide the window is, or how much may move: once a visit. */
export function moveIn() {
  initContactLayers();
  initAboutLayers();
  initShelfCameo();
  initToolkitLayers();
  initExperienceLayers();
  const { visit } = initExtras();
  initCredits({ take: visit });
  initTabFace();
  initPrint();
  initConsoleHello();
}
