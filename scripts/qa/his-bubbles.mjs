/** A right-click on him in every new section: he says how long that took to render, by his head.   node scripts/qa/his-bubbles.mjs <dir for the pictures> [--only hero,about,experience,contact] */
import { mkdir } from 'node:fs/promises';
import { join } from 'node:path';
import { args, launch } from './lib.mjs';

const o = args();
const out = process.argv[2];
const only = (o.only ?? 'hero,about,experience,contact').split(',');
await mkdir(out, { recursive: true });
const { browser } = await launch();
const ON = {
  hero: { ready: () => window.__hero?.looker && !document.querySelector('#preloader'), at: () => { const b = document.querySelector('.hl-him').getBoundingClientRect(); return [b.left + b.width * 0.585, b.top + b.height * 0.6]; } },
  about: { ready: () => window.__about?.phase === 'rest' && !!window.__about.looker, at: () => { const b = document.querySelector('.al-him.is-under').getBoundingClientRect(); return [b.left + b.width * 0.62, b.top + b.height * 0.4]; } },
  experience: { ready: () => window.__experience?.him?.alpha > 0.95 && window.__experience.there, at: () => { const b = document.querySelector('.xl-him').getBoundingClientRect(); return [b.left + b.width * 0.62, b.top + b.height * 0.4]; } },
  contact: { ready: () => window.__contact?.him?.alpha > 0.95, at: () => { const b = document.querySelector('.ct-him').getBoundingClientRect(); return [b.left + b.width * 0.78, b.top + b.height * 0.42]; } },
};
for (const name of only) {
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage(); // (a remark comes once a visit: each its own)
  page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 300)));
  await page.goto(`${o.url}/${name === 'hero' ? '' : `#${name}`}`);
  try {
    await page.waitForFunction(ON[name].ready, null, { timeout: 120000 });
    await page.waitForTimeout(name === 'hero' ? 4000 : 1500); // (in the Hero he answers once his opening movement is over)
    const [x, y] = await page.evaluate(ON[name].at);
    await page.mouse.click(x, y, { button: 'right' });
    await page.waitForFunction(() => document.querySelector('.cameo-bubble.is-in'), null, { timeout: 5000 }).catch(() => {});
    console.log(name, 'at', Math.round(x), Math.round(y), JSON.stringify(await page.evaluate(() => { const b = document.querySelector('.cameo-bubble'); const r = b?.getBoundingClientRect(); return b && { says: b.innerText, side: b.dataset.side, x: Math.round(r.left), y: Math.round(r.top) }; })));
  } catch (e) { console.log(name, 'not there:', e.message.split('\n')[0]); }
  await page.screenshot({ path: join(out, `${name}.png`) });
  await page.context().close();
}
await browser.close();
