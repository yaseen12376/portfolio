/**
 * The exact shape of "system," as About sets it, for the shadow his hands cast on it
 * (scripts/blender/character/anim/lay_about.py): white on nothing, cut to the box of his pictures.
 *
 *   node scripts/qa/about-word.mjs --box 4.31,-1.02,8.16,4.98 --px 180 --out build/3d/character/P/anim/about_word.png
 */
import { launch } from './lib.mjs';

const arg = (k, d) => (process.argv.includes(k) ? process.argv[process.argv.indexOf(k) + 1] : d);
const [l, t, r, b] = arg('--box', '4.31,-1.02,8.16,4.98').split(',').map(Number);
const px = Number(arg('--px', 180));
const out = arg('--out', 'build/3d/character/P/anim/about_word.png');

const { browser } = await launch();
const page = await browser.newPage({ viewport: { width: 2000, height: 1800 }, reducedMotion: 'reduce' });
await page.goto(`${process.env.QA_URL ?? 'http://localhost:3000'}/`);
await page.waitForFunction(() => !!document.querySelector('#about.is-layered .ab-word'), null, { timeout: 40000 });
await page.evaluate(() => document.fonts.ready);
await page.addStyleTag({ content: `
  #about.is-layered { --al: ${px}px !important; }
  *, *::before, *::after { visibility: hidden !important; animation: none !important; transition: none !important; }
  html, body, #about { background: transparent !important; }
  #about .ab-word, #about .ab-word * { visibility: visible !important; color: #fff !important; text-shadow: none !important; }` });
const at = async () => page.evaluate(() => {
  const q = document.querySelector('#about .ab-head').getBoundingClientRect();
  return { x: q.left, y: q.top, size: parseFloat(getComputedStyle(document.querySelector('#about .ab-head')).fontSize), scroll: scrollY };
});
for (let i = 0; i < 12; i++) {
  const { y } = await at();
  if (Math.abs(y - 400) < 1) break;
  await page.evaluate((d) => scrollBy(0, d), y - 400);
  await page.waitForTimeout(200);
}
const h = await at();
if (Math.abs(h.size - px) > 0.01) throw new Error(`the headline is ${h.size}px, not ${px}`);
await page.screenshot({ path: out, omitBackground: true, clip: { x: h.x + l * px, y: h.y + t * px, width: Math.round((r - l) * px), height: Math.round((b - t) * px) } });
console.log('WORD', out, h);
await browser.close();
