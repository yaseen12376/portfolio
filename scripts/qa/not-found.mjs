/**
 * The page for an address that isn't there, as visitors meet it.
 *
 *   npm run build && node scripts/qa/not-found.mjs [--dist dist] [--only match,header]
 *
 * It serves the build itself, as the host does: a file, a folder's index.html,
 * and for anything else 404.html with status 404. (A dev server has neither
 * the built pages nor the status.) Every way in and out has a browser of its
 * own, all at the same time. What an address leads to: closest.mjs.
 */
import { createReadStream, existsSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { extname, join, resolve } from 'node:path';

import { ROOT, args, launch, watchConsole } from './lib.mjs';

const opts = args();
const DIST = resolve(ROOT, String(opts.dist ?? 'dist'));
if (!existsSync(join(DIST, '404.html'))) throw new Error(`no 404.html in ${DIST}: npm run build first`);

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.png': 'image/png', '.woff2': 'font/woff2', '.glb': 'model/gltf-binary', '.webm': 'video/webm', '.mp4': 'video/mp4', '.pdf': 'application/pdf' };
const server = createServer((q, a) => {
  let path = '/';
  try {
    path = decodeURIComponent(new URL(q.url, 'http://x').pathname);
  } catch {
    path = '/\u0000';
  }
  const at = path.includes('\u0000') ? '' : join(DIST, path);
  const isFile = (f) => f.startsWith(DIST) && existsSync(f) && statSync(f).isFile();
  const file = [at, join(at, 'index.html')].find((f) => f && isFile(f));
  const send = file ?? join(DIST, '404.html');
  a.writeHead(file ? 200 : 404, { 'content-type': TYPES[extname(send)] ?? 'application/octet-stream', 'content-length': statSync(send).size });
  createReadStream(send).pipe(a);
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const base = `http://127.0.0.1:${server.address().port}`;

const results = [];
const check = (name, ok, detail = '') => {
  results.push({ name, ok });
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${detail && !ok ? ` · ${detail}` : ''}`);
};

const { browser } = await launch({ discrete: true });
const DESK = { viewport: { width: 1440, height: 900 } };
const PHONE = { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true };

const state = (p) =>
  p.evaluate(() => ({
    url: location.pathname + location.hash,
    title: document.title,
    lost: !!document.querySelector('.pd-lost'),
    open: document.body.classList.contains('detail-open'),
    y: Math.round(scrollY),
    top: Object.fromEntries(['projects', 'contact'].map((id) => [id, Math.round(document.getElementById(id).getBoundingClientRect().top)])),
    seen: getComputedStyle(document.querySelector('#main-content')).visibility,
    over: document.documentElement.scrollWidth - innerWidth,
  }));
const lost = (p) => p.waitForSelector('.pd-lost .nf-match', { timeout: 20000 });
const closed = (p) => p.waitForFunction(() => !document.body.classList.contains('detail-open'), null, { timeout: 8000 }).catch(() => {});
const still = (p) => p.waitForTimeout(900); // (the page is put back where it belongs over a few frames)
/** What only a mouse at full motion gets. */
const MORE = ['canvas', '.cc-him', '.media-3d-play', '.nf-lift:not([hidden])'].map((s) => `.pd-lost ${s}`).join();
const HOME = /^Sheik Ahmed Yaseen \|/;

/** One visitor. `calm`: at reduced motion (what is asked is where they get to, not how). */
const visits = {};
const visit = (name, options, fn) => {
  visits[name] = async () => {
    const { calm, seen = true, ...o } = options;
    const context = await browser.newContext({ ...o, ...(calm ? { reducedMotion: 'reduce' } : {}) });
    if (seen) await context.addInitScript(() => localStorage.setItem('portfolio-last-seen', '1'));
    const page = await context.newPage();
    const errors = watchConsole(page);
    const got = [];
    page.on('request', (r) => got.push(new URL(r.url()).pathname));
    try {
      await fn(page, { got, context });
    } catch (e) {
      check(`${name}: went through`, false, e.message.split('\n')[0]);
    }
    // (The page itself is a 404: the browser says so. And the hero's face asks a browser without a screen for WebGPU.)
    const bad = errors.filter((e) => !/status of 404|WebGPU|Failed to create device/.test(e));
    check(`${name}: nothing in the console`, bad.length === 0, bad.slice(0, 3).join(' | '));
    await context.close();
  };
};

visit('address', { ...DESK, calm: true, seen: false }, async (p) => {
  const r = await p.goto(`${base}/project/atendance`);
  check('a wrong address is answered with 404', r.status() === 404, String(r.status()));
  await lost(p);
  const s = await state(p);
  check('it says so in the title', s.title === 'Page not found | Sheik Ahmed Yaseen', s.title);
  check('it says which address', (await p.textContent('.nf-path')) === '/project/atendance');
  check('the closest match is a real address', (await p.getAttribute('.nf-match', 'href')) === '/project/attendance/');
  check('search engines are told to leave it', (await p.locator('meta[name=robots][content=noindex]').count()) === 1);
  check('nothing sticks out sideways', s.over <= 0, `${s.over} px`);
  for (const a of ['/', '/project/attendance/', '/resume/']) {
    const q = await p.request.get(base + a);
    check(`${a} is still there`, q.status() === 200 && !/is-lost/.test(await q.text()), String(q.status()));
  }
});

visit('match', { ...DESK, calm: true }, async (p) => {
  await p.goto(`${base}/project/atendance`);
  await lost(p);
  await p.click('.nf-match');
  await p.waitForSelector('#pd-back');
  const s = await state(p);
  check('the match opens its case study', s.url === '/#/project/attendance' && /Attendance/.test(s.title), JSON.stringify(s));
  await p.click('#pd-back');
  await closed(p);
  await still(p);
  const t = await state(p);
  check('and from there All work is the work', t.url === '/' && Math.abs(t.top.projects) < 120 && HOME.test(t.title), JSON.stringify(t));
});

for (const [name, sel, id] of [['home', '.nf-more a[href="/"]', null], ['contact', '.nf-more a[href="/#contact"]', 'contact'], ['header', '.nav-links a[href="#projects"]', 'projects'], ['logo', '#nav-logo', null]]) {
  visit(name, { ...DESK, calm: true }, async (p) => {
    await p.goto(`${base}/nothing/like/it`);
    await lost(p);
    check(`${name}: nothing close: all the work instead`, (await p.textContent('.nf-name')) === 'All work');
    await p.click(sel);
    await closed(p);
    await still(p);
    const s = await state(p);
    check(`${name}: gets there`, !s.lost && s.url === '/' && s.seen === 'visible' && HOME.test(s.title) && (id ? Math.abs(s.top[id]) < 120 : s.y === 0), JSON.stringify(s));
  });
}

visit('hash', { ...DESK, calm: true }, async (p) => {
  await p.goto(`${base}/`);
  await p.waitForTimeout(800);
  await p.evaluate(() => scrollTo(0, 1500));
  await p.waitForTimeout(200);
  await p.evaluate(() => (location.hash = '#/project/finmnd'));
  await lost(p);
  check('a wrong project on the page itself', (await p.textContent('.nf-path')) === '/project/finmnd' && (await p.getAttribute('.nf-match', 'data-match')) === 'finmind');
  await p.goBack();
  await closed(p);
  check('back closes it', !(await state(p)).lost);
  await p.goto(`${base}/?a#/project/%`);
  await lost(p);
  check('a stray % is only a wrong address', (await p.textContent('.nf-path')) === '/project/%');
});

visit('case study', { ...DESK, calm: true }, async (p) => {
  await p.goto(`${base}/project/courier/`);
  await p.waitForSelector('#pd-back');
  await p.click('.nav-links a[href="#contact"]');
  await closed(p);
  await still(p);
  const s = await state(p);
  check('a case study: the header leads to the page', !s.open && Math.abs(s.top.contact) < 120 && HOME.test(s.title), JSON.stringify(s));
  await p.goBack();
  await p.waitForSelector('#pd-back', { timeout: 5000 }).catch(() => {});
  check('a case study: back is the case study', /Courier/.test((await state(p)).title));
});

visit('footer', { ...DESK, calm: true }, async (p) => {
  await p.goto(`${base}/nothing/like/it`);
  await lost(p);
  // (A link to a case study from anywhere else on the page: the wrong address goes from the bar.)
  await p.evaluate(() => document.querySelector('#footer').insertAdjacentHTML('beforeend', '<a id="any" href="#/project/courier">x</a>'));
  await p.click('#any');
  await p.waitForSelector('#pd-back');
  const s = await state(p);
  check('any link to a case study: its own address', s.url === '/#/project/courier' && /Courier/.test(s.title), JSON.stringify(s));
});

visit('markup', { ...DESK, calm: true }, async (p) => {
  await p.goto(`${base}/%3Cimg%20src=x%20onerror=%22window.hit=1%22%3E`);
  await lost(p);
  const s = await p.evaluate(() => ({ hit: window.hit, img: document.querySelectorAll('.nf-path *').length, text: document.querySelector('.nf-path').textContent }));
  check('what is in the address stays text', !s.hit && s.img === 0 && s.text.startsWith('/<img'), JSON.stringify(s));
});

visit('phone', PHONE, async (p, { got }) => {
  await p.goto(`${base}/project/atendance`);
  await lost(p);
  await p.waitForTimeout(3500);
  const s = await p.evaluate((more) => ({
    still: document.querySelector('.pd-lost .media img').complete,
    more: document.querySelectorAll(more).length,
    over: document.documentElement.scrollWidth - innerWidth,
    card: Math.round(document.querySelector('.nf-match').getBoundingClientRect().bottom),
  }), MORE);
  check('phone: the jar is a still, without him', s.still && !s.more, JSON.stringify(s));
  check('phone: none of his files, nor the live jar', !got.some((u) => /case-cameo|\/live\//.test(u)), got.filter((u) => /case-cameo|\/live\//.test(u)).join(' '));
  check('phone: the match is on the first screen', s.card <= 844 && s.over <= 0, JSON.stringify(s));
});

visit('reduced', { ...DESK, calm: true }, async (p) => {
  await p.goto(`${base}/project/atendance`);
  await lost(p);
  await p.waitForTimeout(2500);
  check('reduced motion: the still alone', (await p.locator(MORE).count()) === 0);
});

visit('no scripts', { ...DESK, javaScriptEnabled: false, seen: false }, async (p) => {
  await p.goto(`${base}/project/atendance`);
  const h = p.locator('.pd-static h1');
  check('without scripts it says so too', (await h.isVisible()) && (await h.textContent()) === 'Page not found');
  check('and leads on', (await p.locator('.pd-static a[href="/project/attendance/"]').isVisible()));
});

visit('him', DESK, async (p, { got }) => {
  await p.goto(`${base}/project/atendance`);
  await lost(p);
  check('no glimpse of the home page first', await p.evaluate(() => getComputedStyle(document.querySelector('#main-content')).display === 'none'));
  await p.waitForFunction(() => document.querySelector('.pd-lost .media').dataset['3d'] === 'live', null, { timeout: 40000 });
  await p.waitForFunction(() => document.querySelector('.cc-him canvas')?.style.opacity === '1', null, { timeout: 40000 });
  check('he is there, by the live jar', true);
  check('the hints for a full jar stay away', (await p.locator('.piece-hint.is-in, .piece-spot').count()) === 0);
  check('lifting it is not fetched before it is wanted', !got.some((u) => /case-cameo\/lift/.test(u)));
  const words = await p.evaluate(() => {
    const him = document.querySelector('.cc-him').getBoundingClientRect();
    return Math.round(him.left - Math.max(...['.pd-title', '.nf-match'].map((s) => document.querySelector(s).getBoundingClientRect().right)));
  });
  check('he stands clear of the words', words > -160, `${words} px`); // (his picture has room round him)
  // (Listening first: from this computer the file can be there before the pointer is.)
  const [came] = await Promise.all([p.waitForResponse((r) => /case-cameo\/lift/.test(r.url()), { timeout: 30000 }), p.hover('.nf-lift')]);
  const lift = await came.finished();
  check('a pointer on it fetches that', lift === null, String(lift));
  await p.waitForTimeout(600);
  await p.click('.nf-lift');
  await p.waitForFunction(() => document.querySelector('.nf-lift').textContent === 'Put the glass back', null, { timeout: 5000 });
  check('the button lifts the glass, and then is for putting it back', true);
  await p.waitForTimeout(9000);
  await p.screenshot({ path: resolve(ROOT, 'build', 'qa', 'not-found-lifted.png') });
  await p.click('.nf-lift');
  await p.waitForFunction(() => document.querySelector('.nf-lift').textContent === 'Lift the glass', null, { timeout: 5000 });
  check('and puts it back', true);
  // Off in the middle of it: nothing goes on without its page.
  await p.click('.nf-more a[href="/"]');
  await closed(p);
  await p.waitForTimeout(500);
  check('leaving in the middle of it leaves nothing behind', (await p.locator('.cc-him').count()) === 0);
});

const only = opts.only ? String(opts.only).split(',') : null;
const line = Object.entries(visits).filter(([k]) => !only || only.includes(k));
// Four at a time; the one with the live jar has the graphics card to itself first.
line.sort(([a], [b]) => (b === 'him') - (a === 'him'));
await Promise.all(Array.from({ length: 4 }, async () => {
  while (line.length) await line.shift()[1]();
}));
await browser.close();
server.close();
const bad = results.filter((r) => !r.ok);
console.log(`\n${results.length - bad.length} of ${results.length} as wanted`);
process.exit(bad.length ? 1 : 0);
