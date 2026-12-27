/**
 * The footage for the outtakes (reel.js), filmed off the real page (dev server) with its clock held and
 * stepped 1/30 s at a time:
 *
 *   node qa/outtakes/record.mjs [--take boom,nap,count,steam,sheet] [--url http://localhost:3000]
 *
 * Writes build/assets/character/outtakes/<take>/f_0001.jpg ... (2560x1440, the page's words and buttons left out).
 */
import { mkdir, readdir, unlink } from 'node:fs/promises';
import { join } from 'node:path';

import { ROOT, args, launch, watchConsole } from '../../scripts/qa/lib.mjs';

const opts = args();
const OUT = join(ROOT, 'build/assets/character/outtakes');
const MS = 1000 / 30;
const [W, H] = [1280, 720];

const CLOCK = () => {
  const real = { now: performance.now.bind(performance), date: Date.now.bind(Date), raf: window.requestAnimationFrame.bind(window), set: window.setTimeout.bind(window), clear: window.clearTimeout.bind(window) };
  const c = (window.__clock = { held: false, at: 0, zero: 0, real, due: new Map(), id: 1e9 });
  performance.now = () => (c.held ? c.at : real.now());
  Date.now = () => (c.held ? c.zero + c.at : real.date());
  window.requestAnimationFrame = (f) => real.raf((ts) => f(c.held ? c.at : ts));
  window.setTimeout = (f, ms = 0, ...a) => (c.held && ms >= 30 ? (c.due.set(++c.id, { at: c.at + ms, f: () => f(...a) }), c.id) : real.set(f, ms, ...a));
  window.clearTimeout = (id) => (c.due.delete(id) ? undefined : real.clear(id));
  const seen = new WeakSet();
  const raf = () => new Promise((r) => real.raf(r));
  window.__hold = () => {
    Object.assign(c, { at: real.now(), zero: real.date() - real.now(), held: true });
    document.getAnimations().forEach((a) => (seen.add(a), a.pause()));
  };
  /** ms on, and what `each` does in it. */
  window.__on = async (ms, each) => {
    c.at += ms;
    for (const [id, d] of [...c.due].sort((a, b) => a[1].at - b[1].at)) if (d.at <= c.at && c.due.delete(id)) d.f();
    for (const n of document.getAnimations()) {
      if (!seen.has(n)) seen.add(n), n.pause();
      else n.currentTime = (n.currentTime ?? 0) + ms;
    }
    await each?.();
    await raf();
    await raf();
  };
  window.__point = (x, y) => window.dispatchEvent(new PointerEvent('pointermove', { clientX: x, clientY: y, pointerType: 'mouse' }));
};
const HIDE = '.nav, header, .site-nav, .hero-content, .hero-statements, .hero-outro, .hl-name, .hero-progress, .skip-link, #cursor, .cursor { visibility: hidden !important } .hl-dark { display: none !important }';

const { browser } = await launch({ discrete: false });

async function open(hide = '') {
  const context = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 2 });
  const page = await context.newPage();
  const log = watchConsole(page);
  await page.addInitScript(CLOCK);
  await page.addInitScript(() => {
    let three;
    Object.defineProperty(window, '__three', { configurable: true, get: () => three, set(v) { three = v; if (window.__stepped) v.hold(true); } });
  });
  await page.goto(`${opts.url}/`);
  await page.addStyleTag({ content: HIDE + hide });
  let dir = null;
  let n = 0;
  return {
    page, log,
    async to(take) {
      dir = join(OUT, take);
      await mkdir(dir, { recursive: true });
      for (const f of await readdir(dir)) await unlink(join(dir, f));
      n = 0;
    },
    async shot() {
      await page.screenshot({ path: join(dir, `f_${String(++n).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 93, scale: 'device', animations: 'allow', caret: 'initial' });
    },
    async close(what) {
      console.log(what, n, 'pictures', log.length ? log.slice(0, 4) : 'no errors');
      await context.close();
    },
  };
}
const soft = (t) => { const x = Math.min(1, Math.max(0, t)); return x * x * (3 - 2 * x); };
/** Where the pointer is on picture i: [[i, x, y], ...], eased between them. */
const along = (list, i) => {
  const k = list.findIndex((w) => w[0] >= i);
  if (k < 1) return (k < 0 ? list.at(-1) : list[0]).slice(1);
  const [a, b] = [list[k - 1], list[k]];
  const t = soft((i - a[0]) / (b[0] - a[0]));
  return [a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
};

/** Him in the Hero, at rest: n pictures, the pointer's way, and what is done to him on which picture. */
async function hero(take, { place, n, way, does }) {
  const o = await open();
  await o.page.waitForFunction(() => !!window.__hero?.looker?.clips.slip && !document.querySelector('#preloader'), null, { timeout: 120000 });
  await o.page.evaluate((p) => window.scrollTo({ top: p === 'end' ? window.__hero.tl.scrollTrigger.end - 1 : 0, behavior: 'instant' }), place);
  await o.page.waitForFunction((p) => window.__hero.layers.shown === window.__hero.info.look.places[p].step, place, { timeout: 60000, polling: 200 });
  await o.page.waitForTimeout(6500); // (his own wave first, once a visit)
  await o.page.evaluate(() => window.__hold());
  await o.to(take);
  for (let i = -20; i < n; i++) {
    await o.page.evaluate(([ms, [x, y], what]) => window.__on(ms, () => { window.__point(x, y); const l = window.__hero.looker; if (what) l[what[0]](what[1], performance.now()); }), [MS, along(way, i), does[i] ?? null]);
    if (i >= 0) await o.shot();
  }
  await o.close(take);
}

const TAKES = {
  // He waves, sees the microphone, and looks back at you.
  boom: () => hero('boom', { place: 'end', n: 200, way: [[0, 660, 250], [104, 660, 250], [114, 20, -140], [152, 20, -140], [166, 660, 250]], does: { 20: ['play', 'wave'] } }),
  // He waits for the word, and nods off; the clap wakes him.
  nap: () => hero('nap', { place: 'top', n: 252, way: [[0, 760, 330], [168, 760, 330], [172, 1400, 520], [198, 1400, 520], [212, 760, 330]], does: { 62: ['doze', 1], 102: ['doze', 2], 169: ['doze', 0] } }),

  // His finger on the counting line, with a counter that has no fix: the number in the hall behind him is what it says.
  async count() {
    const o = await open('.wl-label, .stage-text, .stage-text *, .wl-digits:not(.is-mine) { visibility: hidden !important } .wl-count { left: calc(50% + 0.75 * var(--wl)) !important } .wl-digits.is-mine { position: absolute; left: 0; top: 0 }');
    const { page } = o;
    await page.evaluate(() => { window.__stepped = true; window.__three?.hold(true); });
    const there = () => page.evaluate(() => { const r = document.querySelector('#work-stages .stage')?.getBoundingClientRect(); if (!r) return 9; if (Math.abs(r.top) > 1) window.scrollTo({ top: r.top + scrollY, behavior: 'instant' }); return Math.round(r.top); });
    for (let i = 0, still = 0, live = false; i < 250 && !(live && still > 5); i++) {
      still = (await there()) === 0 ? still + 1 : 0;
      live = await page.evaluate(() => !!document.querySelector('#work-stages .stage .media.is-3d-live') && !!window.__cameos?.work?.loaded?.('act'));
      await page.waitForTimeout(400);
    }
    await page.evaluate(async () => {
      window.__hold();
      const E = window.__three;
      const slot = [...E.slots].find((s) => s.media === document.querySelector('#work-stages .stage .media'));
      const draw = E.draw.bind(E);
      E.draw = (s) => (window.__see ? draw(s) : undefined);
      slot.chapters.holdTour(true);
      for (let i = 0; i < 30 * 30; i++) { E.frame(1 / 30); if (i % 60 === 0) await new Promise((r) => window.__clock.real.raf(r)); }
      slot.chapters.holdTour(false);
      const giant = slot.controller.giant;
      // (its own figures, that turn over one at a time, can't keep up with this)
      const mine = Object.assign(document.createElement('span'), { className: 'wl-digits is-mine' });
      document.querySelector('.wl-count').append(mine);
      window.__say = (n) => (mine.textContent = n);
      window.__say(0);
      Object.defineProperty(giant, 'entries', { configurable: true, get: () => 0 });
      window.__see = true;
    });
    await o.to('count');
    const RUN = [1, 2, 4, 9, 21, 58, 147, 380];
    const M = await page.evaluate(() => fetch('/build/assets/character/work/manifest.json').then((r) => r.json()));
    const turns = Object.entries(M.act.events).filter(([, e]) => e === 'naive').map(([i]) => Number(i));
    let [k, seen] = [-1, 0];
    for (let i = 0; i < 30 * 40 && k < 318; i++) {
      const said = turns.filter((t) => t <= k).length;
      const [a, b] = [RUN[said - 1] ?? 0, RUN[said] ?? RUN.at(-1)];
      const since = said ? k - turns[said - 1] : 0;
      // (it goes on by itself between two turns of his finger: that is what is wrong with it)
      const next = turns[said] ?? turns[said - 1] + 12;
      const says = said < 3 ? a : Math.round(a + (b - a) * 0.6 * soft(since / Math.max(1, next - turns[said - 1])));
      k = await page.evaluate(async ([ms, says]) => {
        window.__say(says);
        const P = window.__cameos.work;
        for (let j = 0; j < 200 && P.decoding.size; j++) await new Promise((r) => window.__clock.real.set(r, 4));
        await window.__on(ms, () => window.__three.frame(ms / 1000));
        return P.cur.clip === 'act' ? P.cur.k : -1;
      }, [MS, said >= RUN.length ? RUN.at(-1) : says]);
      if (k >= 84) seen++, await o.shot();
    }
    console.log('turns of his finger at', turns.join(' '), '| pictures', seen);
    await o.close('count');
  },

  // He raises the mug, drinks, and sees nothing.
  async steam() {
    const o = await open('.xl-words .eyebrow, .xl-mask, .xl-mask * { visibility: hidden !important }');
    const { page } = o;
    await page.waitForFunction(() => !!window.__experience, null, { timeout: 40000 });
    const top = () => page.evaluate(() => { const t = document.querySelector('#experience').getBoundingClientRect().top + scrollY; window.scrollTo({ top: t, behavior: 'instant' }); return t; });
    for (let i = 0, was = 0, same = 0; i < 40 && same < 5; i++) { const now = await top(); same = now === was ? same + 1 : 0; was = now; await page.waitForTimeout(350); }
    await page.waitForFunction(() => { const c = window.__experience; return c.him?.frames.got.has('toasts') && c.rooms.every((i) => i.complete && i.naturalWidth); }, null, { timeout: 60000 });
    await page.waitForTimeout(6000); // (the line is still again)
    await page.evaluate(() => { const c = window.__experience; c.manual = c.him.manual = true; window.__hold(); c.him.want = true; });
    await o.to('steam');
    // (blind a little longer than in the section: back and forth over pictures in which he only breathes)
    let back = null;
    for (let i = 0, k = -1; i < 700 && k < 252; i++) {
      k = await page.evaluate(async ([ms, back]) => {
        const c = window.__experience;
        c.him.ask();
        await c.him.frames.all(c.him.wants.slice(0, 16));
        await window.__on(ms, async () => {
          if (back === null) c.step(ms / 1000);
          else { const f = c.him.run('toasts', back, back)[0]; await c.him.frames.all([f.n]); c.him.frame = f; c.him.draw(); }
        });
        return c.him.frame.set === 'toasts' ? c.him.frame.i : -1;
      }, [MS, back]);
      if (k >= 62) await o.shot();
      if (back !== null) back = back > 141 ? back - 1 : (await page.evaluate(() => { const s = window.__experience.him; if (s.script) s.i = s.script.f.findIndex((f) => f.i === 141); }), 'done');
      else if (k === 164 && !o.been) (o.been = true), (back = 163);
      if (back === 'done') back = null;
    }
    await o.close('steam');
  },

  // The résumé, dealt like a card: at the lens.
  async sheet() {
    const o = await open('.ct-veil, .ct-page, .ct-page *, .ct-bar, .ct-bar *, .ct-copy, .ct-copy *, .form-wrap *, .ct-tag, .ct-tag *, .ct-words, .ct-words * { visibility: hidden !important } dialog::backdrop { background: none !important }');
    const { page } = o;
    await page.waitForFunction(() => !!window.__contact, null, { timeout: 40000 });
    const top = () => page.evaluate(() => { const t = document.querySelector('.ct-stage').getBoundingClientRect().top + scrollY; window.scrollTo({ top: t, behavior: 'instant' }); return t; });
    for (let i = 0, was = 0, same = 0; i < 40 && same < 5; i++) { const now = await top(); same = now === was ? same + 1 : 0; was = now; await page.waitForTimeout(350); }
    await page.evaluate(() => window.__contact.ensure());
    await page.waitForFunction(() => { const c = window.__contact; return c.him?.frames.got.has('act') && !!c.sheet; }, null, { timeout: 60000 });
    await page.waitForTimeout(1500);
    await page.evaluate(() => {
      const c = window.__contact;
      c.manual = c.him.manual = true;
      const throw_ = c.sheet.throw_.bind(c.sheet);
      // (what it is thrown at: the glass before the lens, so near that the sheet is larger than the picture)
      c.sheet.throw_ = (foot, em) => { window.__thrown = true; throw_(foot, em, { left: 215, top: 196, width: 800, height: 1131 }); };
      c.landed = () => (c.flying = false);
      window.__hold();
      c.him.want = true;
    });
    await o.to('sheet');
    for (let i = 0, n = 0, k = -1; i < 700 && n < 184; i++) {
      const [j, e] = await page.evaluate(async ([ms, since]) => {
        const c = window.__contact;
        c.him.ask();
        await c.him.frames.all(c.him.wants.slice(0, 6));
        await window.__on(ms, () => { c.step(ms / 1000); if (c.flying) c.sheet.step((ms / 1000) * 1.3); });
        // It sticks, thinks about it, peels off and goes. (Not quite straight, and too near to be sharp.)
        const soft = (t) => { const x = Math.min(1, Math.max(0, t)); return x * x * (3 - 2 * x); };
        const off = Math.max(0, (since - 34) / 20) ** 2;
        const e = c.sheet.e ?? 0;
        Object.assign(c.sheet.canvas.style, { transformOrigin: '48% 60%', transform: `translateY(${22 * soft((since - 12) / 18) + 1100 * off}px) rotate(${-6 * soft(e * 1.2) - 2.5 * soft((since - 12) / 18) - 12 * off}deg)`, filter: e > 0.55 ? `blur(${(1.6 * soft((e - 0.55) / 0.45)).toFixed(2)}px)` : 'none' });
        return [c.him.frame.set === 'act' ? c.him.frame.i : -1, c.sheet.e];
      }, [MS, o.hit ? n - o.hit : 0]);
      k = j;
      if (k >= 96 || n) await o.shot(), n++;
      if (e >= 1 && !o.hit) (o.hit = n), console.log('at the lens on picture', n);
    }
    await o.close('sheet');
  },
};

for (const t of String(opts.take ?? Object.keys(TAKES).join(',')).split(',')) await TAKES[t]();
await browser.close();
