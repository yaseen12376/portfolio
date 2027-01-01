/**
 * The addresses of the case studies: /work/<id>/, and every one they had before.
 *
 *   npm run build && node scripts/qa/addresses.mjs [--dist dist] [--only click,old]
 *   node scripts/qa/addresses.mjs --url http://localhost:3000     the dev server
 *
 * On a build it serves it as the host does (host.mjs: vercel.json's redirects,
 * the files, 404.html) and reads every page and every old address there; then
 * visitors go in and out of case studies, each with a browser context of
 * their own, four at a time. The dev server gets the visitors alone: it has
 * neither the built pages nor the redirects. (That the host does what
 * vercel.json asks of it, only a deployment shows.)
 */
import { existsSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';

import { workHref } from '../../src/data/addresses.js';
import { projects } from '../../src/data/projects.js';
import { host } from './host.mjs';
import { ROOT, args, launch, watchConsole } from './lib.mjs';

/**
 * What was at /project/<id>/ and #/project/<id> until December 2026, and where
 * it is now. The résumés in people's hands have these on them: the list stays
 * as it is. (A project that is renamed changes its right side.)
 */
const BEFORE = Object.fromEntries(
  ['adraf', 'airdraw', 'athletevision', 'attendance', 'claims-workbench', 'constructsafe', 'courier', 'finmind', 'indoor-tracking', 'kps-cleano', 'mission-builder-3d', 'neernaadi', 'observex', 'retail-analytics'].map((id) => [id, id])
);
BEFORE.ppe = 'constructsafe';

const DEV = process.argv.includes('--url');
const opts = args();
const DIST = resolve(ROOT, String(opts.dist ?? 'dist'));
if (!DEV && !existsSync(join(DIST, 'work', 'index.html'))) throw new Error(`no pages under work/ in ${DIST}: npm run build first`);
const { base, close } = DEV ? { base: String(opts.url).replace(/\/$/, ''), close() {} } : await host(DIST, resolve(ROOT, 'vercel.json'));

let bad = 0;
let all = 0;
const check = (name, ok, detail = '') => {
  all++;
  if (!ok) bad++;
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${detail && !ok ? ` · ${typeof detail === 'string' ? detail : JSON.stringify(detail)}` : ''}`);
};
/** Many of a kind, in one line: which of them fail. */
const every = (name, list, wrong) => {
  const off = list.map((x) => [x, wrong(x)]).filter(([, w]) => w);
  check(`${name} (${list.length})`, list.length > 0 && off.length === 0, off.map(([x, w]) => `${typeof x === 'string' ? x : x.id}: ${w}`).join(' | '));
};

// ------------------------------------------------------------ the pages themselves

if (!DEV) {
  const get = async (path) => {
    const r = await fetch(base + path, { redirect: 'manual' });
    return { status: r.status, to: r.headers.get('location'), text: await r.text() };
  };
  const all = async (list) => Object.fromEntries(await Promise.all(list.map(async (path) => [path, await get(path)])));
  const page = (html) => ({
    title: html.match(/<title>([\s\S]*?)<\/title>/)?.[1],
    says: html.match(/<meta name="description" content="([^"]*)"/)?.[1],
    canonical: html.match(/<link rel="canonical" href="([^"]*)"/)?.[1],
    og: html.match(/<meta property="og:url" content="([^"]*)"/)?.[1],
    picture: html.match(/<meta property="og:image" content="([^"]*)"/)?.[1],
    twitter: html.match(/<meta name="twitter:image" content="([^"]*)"/)?.[1],
    opens: html.match(/window\.__openProject = "([^"]*)"/)?.[1],
  });
  const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const site = new URL(page((await get('/')).text).canonical).origin;

  const at = await all(projects.flatMap((p) => [workHref(p.id), workHref(p.id).slice(0, -1)]));
  every('a page for every project, with its own title, description, canonical and og:url', projects, (p) => {
    const r = at[workHref(p.id)];
    const g = page(r.text);
    const want = { title: `${esc(p.title)} | Sheik Ahmed Yaseen`, says: esc(p.short), canonical: site + workHref(p.id), og: site + workHref(p.id), opens: p.id };
    return r.status !== 200 ? r.status : Object.keys(want).filter((k) => g[k] !== want[k]).map((k) => `${k} ${g[k]}`).join();
  });
  // (In full, or a preview has no picture; and each its own.)
  const shown = Object.fromEntries(await Promise.all(['/', '/resume/', ...projects.map((p) => workHref(p.id))].map(async (path) => [path, page((at[path] ?? (await get(path))).text)])));
  every('a link to any of them shows a picture, named in full', Object.keys(shown), (path) => {
    const { picture, twitter } = shown[path];
    return (!picture?.startsWith(`${site}/`) || (twitter && twitter !== picture)) && `${picture} ${twitter}`;
  });
  every('each project its own', projects, (p) => shown[workHref(p.id)].picture !== `${site}/og/${p.id}.jpg` && shown[workHref(p.id)].picture);
  const pictures = Object.fromEntries(await Promise.all([...new Set(Object.values(shown).map((g) => g.picture))].map(async (u) => [u, await fetch(base + new URL(u).pathname)])));
  every('and the pictures are there', Object.keys(pictures), (u) => (pictures[u].status !== 200 || pictures[u].headers.get('content-type') !== 'image/jpeg') && `${pictures[u].status} ${pictures[u].headers.get('content-type')}`);
  every('the same page without the closing slash', projects, (p) => at[workHref(p.id).slice(0, -1)].text !== at[workHref(p.id)].text && 'another');

  const links = [...new Set(projects.flatMap((p) => [...at[workHref(p.id)].text.matchAll(/\s(?:href|src)="([^"]*)"/g)].map((m) => m[1])))].filter((l) => !/^(https?:|mailto:|#)/.test(l));
  every('whatever such a page asks for is asked for from the top', links, (l) => !l.startsWith('/') && 'relative');
  const files = await all(links.filter((l) => l.startsWith('/')));
  every('and is there', Object.keys(files), (l) => files[l].status !== 200 && files[l].status);

  const old = await all(Object.keys(BEFORE).flatMap((id) => [`/project/${id}`, `/project/${id}/`, `/project/${id}/?from=cv`]));
  every('every old address is sent on for good, straight to where it is now', Object.keys(old), (path) => {
    const { status, to } = old[path];
    const want = workHref(BEFORE[path.split('/')[2]]) + (path.split('?')[1] ? '?from=cv' : '');
    return status !== 308 || to !== want ? `${status} ${to}` : at[want.split('?')[0]]?.status !== 200 && 'nothing there';
  });
  const wrong = await all(['/work/atendance', '/project/atendance', '/project/atendance/', '/work/ppe', '/work/Courier/', '/work/courier/more', '/project/courier/more', '/project/', '/works']);
  every('a wrong address is answered as one, where it is', Object.keys(wrong), (path) => (wrong[path].status !== 404 || !/is-lost/.test(wrong[path].text)) && wrong[path].status);

  const work = await all(['/work', '/work/']);
  every('/work/ goes on to the work, without scripts as well', Object.keys(work), (p) => !(work[p].status === 200 && /location\.replace\('\/' \+ location\.search \+ '#projects'\)/.test(work[p].text) && /refresh" content="0; url=\/#projects"/.test(work[p].text)) && work[p].status);

  const map = [...(await get('/sitemap.xml')).text.matchAll(/<loc>([^<]*)<\/loc>/g)].map((m) => m[1]);
  check('the sitemap has them all, and no old one', projects.every((p) => map.includes(site + workHref(p.id))) && !map.some((l) => l.includes('/project/')), map.join(' '));
  const lost = (await get('/nothing/like/it')).text;
  check('404.html leads to them without scripts', projects.every((p) => lost.includes(`<a href="${workHref(p.id)}">`)) && !lost.includes('/project/'));
}

// ------------------------------------------------------------ and visitors

const { browser } = await launch({ discrete: true });
const state = (p) =>
  p.evaluate(() => ({
    url: location.pathname + location.search + location.hash,
    title: document.title,
    open: document.body.classList.contains('detail-open'),
    lost: !!document.querySelector('.pd-lost'),
    y: Math.round(scrollY),
    work: Math.round(document.querySelector('#projects').getBoundingClientRect().top),
    self: ['link[rel="canonical"]', 'meta[property="og:url"]'].map((s) => document.querySelector(s)).map((e) => e && new URL(e.href ?? e.content).pathname).join(' '),
    same: window.__same === true,
  }));
/** A case study (its title in the tab), open; or the page, back where it belongs. */
const opened = async (p, name) => {
  await p.waitForFunction((n) => document.body.classList.contains('detail-open') && document.querySelector('#pd-back') && document.title.startsWith(n), name, { timeout: 20000 });
  await p.waitForTimeout(150);
};
const closed = async (p) => {
  await p.waitForFunction(() => !document.body.classList.contains('detail-open'), null, { timeout: 8000 });
  await p.waitForTimeout(700); // (it is put back where it belongs over a few frames)
};
/** The page has made its entrance (calm() in preloader.js gives itself 0.9 s) and answers clicks itself. */
const ready = (p) => p.waitForFunction(() => !document.querySelector('#preloader') && document.readyState === 'complete', null, { timeout: 20000 }).then(() => p.waitForTimeout(1200));
const lost = (p) => p.waitForSelector('.pd-lost .nf-match', { timeout: 20000 });
const near = (a, b) => Math.abs(a - b) <= 2;
const HOME = /^Sheik Ahmed Yaseen \|/;
const cat = (id) => `#work-catalogue a[href="${workHref(id)}"]`;
/** The page, scrolled to a link of the catalogue. */
const atCatalogue = async (p, id) => {
  await ready(p);
  await p.$eval(cat(id), (a) => a.scrollIntoView({ block: 'center', behavior: 'instant' }));
  await p.waitForTimeout(500);
  await p.evaluate(() => (window.__same = true));
  return (await state(p)).y;
};

const visits = {};
const visit = (name, { calm = true, seen = true, options = {} }, fn) => {
  visits[name] = async () => {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, ...(calm ? { reducedMotion: 'reduce' } : {}), ...options });
    if (seen) await context.addInitScript(() => location.protocol === 'http:' && localStorage.setItem('portfolio-last-seen', '1'));
    const page = await context.newPage();
    const errors = watchConsole(page);
    const missing = [];
    context.on('response', (r) => r.status() >= 400 && new URL(r.url()).origin === new URL(base).origin && missing.push(`${r.status()} ${new URL(r.url()).pathname}`));
    const say = (what, ok, detail) => check(`${name}: ${what}`, ok, detail);
    try {
      await fn(page, say, { context, missing });
    } catch (e) {
      say('went through', false, e.message.split('\n')[0]);
    }
    const off = errors.filter((e) => !/WebGPU|Failed to create device|Device failed at creation|status of 404/.test(e));
    say('nothing in the console', off.length === 0, off.slice(0, 3).join(' | '));
    await context.close();
  };
};

for (const calm of [true, false]) {
  visit(calm ? 'click' : 'click at full motion', { calm }, async (p, say) => {
    await p.goto(`${base}/`);
    const y = await atCatalogue(p, 'courier');
    await p.click(cat('courier'));
    await opened(p, 'Courier');
    let s = await state(p);
    say('a click shows its address, without a reload', s.same && s.url === '/work/courier/' && s.y === 0, s);
    say('the page calls itself by it', s.self === '/work/courier/ /work/courier/', s.self);
    await p.goBack();
    await closed(p);
    s = await state(p);
    say('back is the page, where it was left', s.same && s.url === '/' && near(s.y, y) && HOME.test(s.title) && s.self === '/ /', { ...s, was: y });
    await p.goForward();
    await opened(p, 'Courier');
    s = await state(p);
    say('forward is the case study', s.same && s.url === '/work/courier/', s);
    await p.reload();
    await opened(p, 'Courier');
    s = await state(p);
    say('a reload stays there', !s.same && s.url === '/work/courier/', s);
    await p.goBack();
    await closed(p);
    s = await state(p);
    say('and back from there is the page, where it was left', s.url === '/' && near(s.y, y) && HOME.test(s.title), { ...s, was: y });
  });
}

visit('picture', {}, async (p, say) => {
  await p.goto(`${base}/?3d=off`);
  await ready(p);
  const pic = p.locator('.stage-media[data-open="constructsafe"]');
  await pic.evaluate((e) => (e.scrollIntoView({ block: 'center', behavior: 'instant' }), (window.__same = true)));
  await p.waitForTimeout(500);
  const y = (await state(p)).y;
  const from = await p.evaluate(() => history.length);
  await pic.dblclick();
  await opened(p, 'ConstructSafe');
  let s = await state(p);
  say("a stage's picture opens the same address", s.same && s.url === '/work/constructsafe/?3d=off', s);
  say('a double click is one step', (await p.evaluate(() => history.length)) === from + 1);
  await p.keyboard.press('Escape');
  await closed(p);
  s = await state(p);
  say('Escape goes back to where the page was', s.url === '/?3d=off' && near(s.y, y), { ...s, was: y });
});

visit('next', {}, async (p, say) => {
  await p.goto(`${base}/`);
  const y = await atCatalogue(p, projects[0].id);
  await p.click(cat(projects[0].id));
  await opened(p, projects[0].title.split(':')[0]);
  await p.click('.pd-next');
  await opened(p, projects[1].title.split(':')[0]);
  let s = await state(p);
  say('the next project has its own address', s.same && s.url === workHref(projects[1].id) && s.self.startsWith(workHref(projects[1].id)), s);
  await p.click('#pd-back');
  await closed(p);
  s = await state(p);
  say('All work is one step back', s.same && s.url === '/' && near(s.y, y), { ...s, was: y });
  await p.click(cat('courier'));
  await opened(p, 'Courier');
  await p.focus('.skip-link');
  await p.keyboard.press('Enter');
  await closed(p);
  s = await state(p);
  say('the skip link leads to the page', s.same && s.url === '/#main-content' && !s.open, s);
  await p.goBack();
  await opened(p, 'Courier');
  say('and back to the case study', (await state(p)).url === '/work/courier/');
});

visit('tabs', {}, async (p, say, { context }) => {
  await p.goto(`${base}/`);
  const y = await atCatalogue(p, 'courier');
  for (const [how, press] of [['a middle click', { button: 'middle' }], ['Ctrl and a click', { modifiers: ['Control'] }]]) {
    const [tab] = await Promise.all([context.waitForEvent('page'), p.click(cat('courier'), press)]);
    await opened(tab, 'Courier');
    const [s, here] = [await state(tab), await state(p)];
    say(`${how} opens it in a tab of its own`, s.url === '/work/courier/' && here.url === '/' && !here.open && near(here.y, y), { s, here });
    await tab.click('#pd-back');
    await tab.waitForURL(`${base}/`);
    await tab.waitForFunction(() => !document.body.classList.contains('detail-open') && document.querySelector('#hero'));
    say('and All work there is the page', !(await state(tab)).open);
    await tab.close();
  }
  await p.goto(`${base}/work/courier/?from=mail`);
  await opened(p, 'Courier');
  const s = await state(p);
  say('pasted, with something after a ?: as it is', s.url === '/work/courier/?from=mail' && s.self.startsWith('/work/courier/ '), s);
});

visit('old', {}, async (p, say) => {
  for (const [from, to, name] of [
    ['/project/courier/', '/work/courier/', 'Courier'],
    ['/project/courier', '/work/courier/', 'Courier'],
    ['/work/courier', '/work/courier/', 'Courier'],
    ['/project/ppe', '/work/constructsafe/', 'ConstructSafe'],
    ['/#/project/courier', '/work/courier/', 'Courier'],
    ['/#/project/ppe', '/work/constructsafe/', 'ConstructSafe'],
    ['/project/courier/#/project/finmind', '/work/finmind/', 'FinMind'],
  ]) {
    await p.goto('about:blank');
    await p.goto(base + from);
    await opened(p, name);
    const s = await state(p);
    say(`${from} is ${to}`, s.url === to && !s.lost, s);
  }
  // On a page that is open: typed, or pasted.
  await p.goto(`${base}/`);
  await ready(p);
  await p.evaluate(() => ((window.__same = true), (location.hash = '#/project/courier')));
  await opened(p, 'Courier');
  let s = await state(p);
  say('#/project/<id> on an open page', s.same && s.url === '/work/courier/', s);
  await p.evaluate(() => (location.hash = '#/project/finmind'));
  await opened(p, 'FinMind');
  s = await state(p);
  say('and over a case study', s.same && s.url === '/work/finmind/', s);
  await p.evaluate(() => (location.hash = '#/project/finmnd'));
  await lost(p);
  say('a wrong one there is the page for that', (await p.textContent('.nf-path')) === '/project/finmnd');
  await p.goBack();
  await opened(p, 'FinMind');
  await p.goBack();
  await opened(p, 'Courier');
  await p.goBack();
  await closed(p);
  say('and back, one by one, to the page', (await state(p)).url === '/');
});

visit('wrong', {}, async (p, say) => {
  for (const at of ['/work/atendance', '/project/atendance/']) {
    await p.goto(base + at);
    await lost(p);
    say(`${at}: the closest match`, (await p.textContent('.nf-path')) === at && (await p.getAttribute('.nf-match', 'href')) === '/work/attendance/' && (await state(p)).url === at);
  }
  await p.click('.nf-match');
  await opened(p, 'Automated Attendance');
  say('which opens at its address', (await state(p)).url === '/work/attendance/');
  await p.goBack();
  await closed(p);
  const s = await state(p);
  say('with the work behind it', s.url === '/' && Math.abs(s.work) < 120, s);
});

for (const [name, o] of [['work', {}], ['work with the entrance', { calm: false, seen: false }]]) {
  visit(name, o, async (p, say) => {
    await p.goto(`${base}/resume/`);
    for (const at of ['/work', '/work/?from=mail']) {
      await p.goto(base + at);
      await p.waitForURL(/#projects$/);
      await ready(p);
      const s = await state(p);
      say(`${at} is the Work section`, !s.lost && !s.open && Math.abs(s.work) < 120 && s.url === (at.includes('?') ? '/?from=mail#projects' : '/#projects'), s);
      await p.goBack();
      say('and back is where one came from', /\/resume\/$|#projects$/.test(p.url()) && !/\/work/.test(p.url()), p.url());
    }
  });
}

visit('links', {}, async (p, say) => {
  await p.goto(`${base}/`);
  await ready(p);
  const got = await p.evaluate(() => [...document.querySelectorAll('a[href]')].map((a) => a.getAttribute('href')));
  const ours = got.filter((h) => h.startsWith('/work/'));
  every('links: every project has one, a real address', projects, (p) => !ours.includes(workHref(p.id)) && 'none');
  every('links: each leads to a project', [...new Set(ours)], (h) => !projects.some((p) => workHref(p.id) === h) && 'nowhere');
  say('no old one is left', !got.some((h) => h.includes('/project/')), got.filter((h) => h.includes('/project/')).join(' '));
  await p.locator('#skills .tool').first().scrollIntoViewIfNeeded();
  await p.locator('#skills .tool').first().hover();
  say("the toolkit's are too", (await p.locator('.tool-where a').count()) > 0 && (await p.$$eval('.tool-where a', (as) => as.every((a) => a.getAttribute('href').startsWith('/work/')))));
  if (!DEV) return;
  await p.$eval(cat('courier'), (a) => a.scrollIntoView({ block: 'center', behavior: 'instant' }));
  await p.hover(cat('courier'));
  await p.waitForTimeout(400);
  say('the page knows which one is pointed at', (await p.evaluate(() => window.__portfolio.signals.project)) === 'courier');
});

// Everything on, the live jar as well: whatever a case study fetches, from two levels down.
visit('files', { calm: false }, async (p, say, { missing }) => {
  await p.goto(`${base}/work/courier/`);
  await opened(p, 'Courier');
  await p.waitForFunction(() => document.querySelector('#project-detail .media-piece')?.dataset['3d'] === 'live', null, { timeout: 45000 }).catch(() => {});
  say('the jar goes live', (await p.getAttribute('#project-detail .media-piece', 'data-3d')) === 'live');
  await p.click('#pd-back').catch(() => {}); // (from a page of its own: whatever was before it)
  await p.goto(`${base}/work/retail-analytics/`);
  await opened(p, 'Retail');
  await p.click('.nav-links a[href="#about"]');
  await closed(p);
  await p.waitForTimeout(2500);
  const s = await state(p);
  say('the header leads to the page', s.url === '/' && !s.open && s.self === '/ /' && HOME.test(s.title), s);
  say('no file was asked for that is not there', missing.length === 0, [...new Set(missing)].slice(0, 6).join(' | '));
});

if (!DEV)
  visit('no scripts', { options: { javaScriptEnabled: false } }, async (p, say) => {
    await p.goto(`${base}/work/courier/`);
    say('the case study is there to read', await p.locator('.pd-static h1').isVisible());
    await p.goto(`${base}/work/`);
    await p.waitForURL(`${base}/#projects`, { timeout: 5000 });
    say('/work/ goes on to the page', true);
  });

const only = opts.only ? String(opts.only).split(',') : null;
const line = Object.entries(visits).filter(([k]) => !only || only.includes(k));
line.sort(([a], [b]) => (b === 'files') - (a === 'files')); // (the longest first)
await Promise.all(Array.from({ length: 4 }, async () => {
  while (line.length) await line.shift()[1]();
}));
await browser.close();
close();
console.log(`\n${all - bad} of ${all} as wanted`);
process.exit(bad ? 1 : 0);
