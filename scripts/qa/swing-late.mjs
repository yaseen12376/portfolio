/**
 * Experience, live and in real time: how often is the picture for the swinging line not there yet when it is due, and how unlike is the
 * one shown for it? (experience-film.mjs waits for them, so it cannot say.) And the store: how often his next picture is late.
 *
 *   node scripts/qa/swing-late.mjs [--discrete]
 */
import { args, gpuName, launch } from './lib.mjs';

const o = args();
const { browser, context } = await launch({ discrete: !!o.discrete });
const page = await context.newPage();
await page.setViewportSize({ width: 1440, height: 900 });
page.on('pageerror', (e) => console.log('PAGE', e.message.slice(0, 200)));
await page.goto(`${o.url}/`);
console.log(await gpuName(page));
await page.waitForFunction(() => !!window.__experience, null, { timeout: 40000 });
const to = (q) => page.evaluate((q) => { const y = document.querySelector(q).getBoundingClientRect().top + scrollY; window.__portfolio.lenis.scrollTo(y, { duration: 1.2, force: true }); }, q);
await to('#experience');
await page.waitForFunction(() => window.__experience.him?.frames.got.has('rides'), null, { timeout: 40000 });
await page.waitForTimeout(3000);
await page.evaluate(() => {
  const h = window.__experience.him;
  const t = (window.__s = { rode: 0, late: 0, far: [] });
  const { turns, force } = h.M.sets.rides;
  const at = (r, a) => [r * Math.cos(2 * Math.PI * a), r * Math.sin(2 * Math.PI * a)];
  const like = h.like.bind(h);
  h.like = (s, turn) => { const f = like(s, turn); const [x, y] = at(s, turn); const [u, v] = f?.set === 'rides' ? at(f.i / turns / force, (f.i % turns) / turns) : [0, 0]; t.late++; t.far.push(+Math.hypot(u - x, v - y).toFixed(3)); return f; };
  const step = h.advance.bind(h);
  h.advance = (dt) => { if (h.riding) t.rode++; return step(dt); };
});
await page.mouse.move(720, 450);
for (let k = 0; k < 40; k++) { await page.mouse.wheel(0, k % 16 < 8 ? 100 : -100); await page.waitForTimeout(k % 8 === 7 ? 2200 : 60); }
const s = await page.evaluate(() => ({ ...window.__s, far: window.__s.far.sort((a, b) => a - b) }));
console.log(`on the swinging line ${s.rode} pictures, ${s.late} not there in time; the ones shown for them: half within ${s.far[s.far.length >> 1] ?? 0}, all within ${s.far.at(-1) ?? 0} (one step of strength is ${(1 / 8).toFixed(3)})`);
await browser.close();
