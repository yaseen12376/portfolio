/**
 * The résumé as Contact shows it: he holds the sheet out, and a tap on it opens both pages over the site.
 *
 *   node scripts/qa/resume-preview.mjs [--shots build/qa]
 *
 * On a computer, on one with less motion, and on a phone:
 *  1. a tap on the sheet opens it, and the page behind stays where it is
 *  2. both pages are laid out as on /resume/ itself, and nothing runs over
 *     the end of one (laid out in a dialog that is still closed, every page
 *     measures as empty, and all of it would end up on the first)
 *  3. its Download has the PDF and its name
 *  4. Close shuts it, and so does Escape, and the page hasn't moved
 */
import { mkdir } from 'node:fs/promises';
import { join } from 'node:path';

import { args, launch } from './lib.mjs';

const o = args();
const { browser } = await launch();
const computer = { viewport: { width: 1440, height: 900 } };
const phone = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true };
if (o.shots) await mkdir(o.shots, { recursive: true });

let failed = 0;
let passed = 0;

/** How much is on each page of a résumé, and how far it runs over its end. */
const sheets = (doc) => [...doc.querySelectorAll('.sheet-body')].map((b) => ({ blocks: b.childElementCount, over: Math.max(0, b.scrollHeight - b.clientHeight) }));

async function visit(name, options) {
  const check = (what, ok, detail = '') => {
    ok ? passed++ : failed++;
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}: ${what}${detail ? ` · ${detail}` : ''}`);
  };
  const context = await browser.newContext(options);
  const page = await context.newPage();
  const wrong = [];
  page.on('pageerror', (e) => wrong.push(e.message.slice(0, 160)));
  try {
    await page.goto(`${o.url}/resume/`);
    await page.evaluate(() => window.__resume.ready);
    const real = await page.evaluate(`(${sheets})(document)`);

    await page.goto(`${o.url}/`);
    await page.waitForFunction(() => document.body && !document.querySelector('#preloader'), null, { timeout: 40000 });
    // (What lies above may still change its height as it comes.)
    for (let i = 0; i < 5; i++) {
      await page.evaluate(() => scrollTo({ top: document.querySelector('#contact').getBoundingClientRect().top + scrollY, behavior: 'instant' }));
      await page.waitForTimeout(400);
    }
    const paper = page.locator('.ct-paper');
    await paper.waitFor({ state: 'visible', timeout: 40000 });
    await page.waitForFunction(() => document.querySelector('.ct-open.is-loaded'), null, { timeout: name === 'phone' ? 1 : 15000 }).catch(() => {}); // (a phone makes it only when it is tapped)
    await paper.scrollIntoViewIfNeeded();
    await page.waitForTimeout(1500);

    const at = await page.evaluate(() => Math.round(scrollY));
    const open = async () => {
      await paper.click();
      await page.waitForFunction(() => document.querySelector('.ct-open')?.open && document.querySelector('.ct-open.is-loaded'), null, { timeout: 20000 });
      await page.waitForTimeout(1200); // (he hands it over, and it flies there)
    };
    const shut = () => page.waitForFunction(() => !document.querySelector('.ct-open').open, null, { timeout: 5000 }).then(() => true, () => false);
    const moved = async () => Math.abs((await page.evaluate(() => Math.round(scrollY))) - at);

    await open();
    check('a tap on the sheet opens it, the page behind stays', (await moved()) <= 1, `moved ${await moved()} px`);
    const seen = await page.evaluate(`(${sheets})(document.querySelector('.ct-open iframe').contentDocument)`);
    check('two pages, both with something on them', seen.length === 2 && seen.every((s) => s.blocks > 0), seen.map((s) => `${s.blocks} blocks`).join(' and '));
    check('nothing runs over the end of a page', seen.every((s) => s.over <= 1), seen.map((s) => `${s.over} px`).join(' and '));
    check('laid out as on /resume/', JSON.stringify(seen.map((s) => s.blocks)) === JSON.stringify(real.map((s) => s.blocks)), `there ${real.map((s) => s.blocks).join(' and ')}`);
    const pdf = await page.evaluate(() => { const a = document.querySelector('.ct-open a[download]'); return a && [a.getAttribute('href'), a.download]; });
    check('its Download has the PDF, with a name', pdf?.[0] === '/resume.pdf' && /\.pdf$/.test(pdf[1]), String(pdf));
    if (o.shots) await page.screenshot({ path: join(o.shots, `resume-preview-${name.replace(/\W+/g, '-')}.jpg`), type: 'jpeg', quality: 85 });

    await page.locator('.ct-close').click();
    check('Close shuts it', await shut(), `moved ${await moved()} px`);
    await page.waitForTimeout(1500);
    await open();
    await page.keyboard.press('Escape');
    check('it opens again, and Escape shuts it', await shut());
    await page.waitForTimeout(600);
    check('and the page is where it was', (await moved()) <= 1, `moved ${await moved()} px`);
    check('no errors', wrong.length === 0, wrong.join(' | '));
  } catch (e) {
    check('got through', false, String(e).split('\n')[0]);
  } finally {
    await context.close();
  }
}

await Promise.all([visit('computer', computer), visit('less motion', { ...computer, reducedMotion: 'reduce' })]);
await visit('phone', phone);
await browser.close();

console.log(`\n${passed}/${passed + failed} passed`);
process.exit(failed ? 1 : 0);
