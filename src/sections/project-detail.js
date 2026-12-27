/**
 * Project detail view.
 *
 * Every case study has an address of its own, /work/<id>/ (src/data/addresses.js),
 * and its links are links to it. On the page a click opens it as an overlay,
 * without a reload, and only the address changes: the page goes on under it.
 * Anyone who comes to that address gets the page the build wrote there
 * (vite.config.js), which opens the same overlay. The addresses from before,
 * #/project/<id> and /project/<id>/, open it too and become the new one.
 *
 * Scroll position is stored in history state and restored after ScrollTrigger
 * has re-measured, because the overlay hides #main-content while it is open.
 *
 * An address that isn't there opens here too: an empty jar, and the way to
 * what was probably meant (not-found.js).
 */
import { gsap, ScrollTrigger, EASE, revealLines, countUp } from '../core/motion.js';
import { isReducedMotion } from '../core/motion-pref.js';
import { caseAsked, workHref, workId } from '../data/addresses.js';
import { getProject, projects, liveMetrics } from '../data/projects.js';
import { scrollTo, stopScroll, startScroll, resizeScroll } from '../core/smooth-scroll.js';
import { emit } from '../core/signals.js';
import { esc, icons, brandIcons } from '../core/util.js';
import { mediaMarkup, metricMarkup, playMedia, holdMedia, stopMedia, shortTitle, pieceFor } from './projects.js';
import { attach3d, mode3d, snapshot3d } from '../three/gate.js';

/**
 * A piece whose case study can turn it in 3D: it has a live build
 * (src/data/pieces.json) and chapters to explore it by. { id, v } or null.
 */
const livePiece = (p) => {
  // (The empty jar is only live where it is so by itself: there's nothing in it to turn.)
  if (p.lost) return p.piece.live && mode3d(document.documentElement.dataset.tier || detectTier()) === 'auto' ? { id: p.piece.id, v: p.piece.live } : null;
  if (p.scene3d || !p.piece?.chapters?.length) return null;
  const pc = pieceFor(p);
  return pc?.live ? { id: pc.id, v: pc.live } : null;
};

/** Where a piece's loop is, for the live jar to take over from: { t, d } seconds and whether it plays on, or null. */
const loopPhase = (media) => {
  const v = media?.querySelector('video');
  return v && v.readyState >= 1 && Number.isFinite(v.duration) && v.duration > 0 ? { t: v.currentTime, d: v.duration, playing: !v.paused } : null;
};

// The feature explorer loads with the first case study that has one, not with the page.
let explorerModule = null;
const loadExplorer = () => (explorerModule ??= import('./explorer.js'));

// The long-form copy is its own chunk (src/data/case-copy.js): fetched when
// the browser is idle after load, or on the first open, and merged into the
// projects once. (A failed fetch is tried again on the next open.)
let copyLoaded = false;
let copyModule = null;
export const loadCaseCopy = () =>
  (copyModule ??= import('../data/case-copy.js').then(
    ({ caseCopy }) => {
      for (const p of projects) Object.assign(p, caseCopy[p.id]);
      copyLoaded = true;
    },
    (e) => {
      copyModule = null;
      throw e;
    }
  ));
import { detectTier, isCoarsePointer } from '../core/device.js';

// The page for an address that isn't there: fetched for whoever ends up on one.
let lostKit = null;

// Him, beside the jar and by the arrow at the end (case-him.js): for a mouse,
// at full motion, on a wide screen. Fetched with the copy; a case study that is
// opened before he's there waits for him a moment, then goes on without.
let cameoKit = null;
let cameoAsked = null;
const cameoMay = () => !isReducedMotion() && !isCoarsePointer() && window.matchMedia('(min-width: 1080px)').matches;
const loadCameo = () => {
  if (!cameoMay()) return Promise.resolve();
  return (cameoAsked ??= import('./case-him.js')
    .then(async (kit) => {
      await kit.loadCaseCameo();
      cameoKit = kit;
    })
    .catch((e) => {
      console.warn('[case-him]', e);
      cameoKit = {};
    }));
};
const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
const PATIENCE = 6000; // ms a case study waits for him

const list = (items, cls) => `<ul class="${cls}">${items.map((i) => `<li>${esc(i)}</li>`).join('')}</ul>`;

function railMarkup(p) {
  const rows = [
    p.role && ['Role', esc(p.role)],
    p.team && ['Team', esc(p.team)],
    ['Year', esc(p.year)],
    p.status && ['Status', esc(p.status)],
  ].filter(Boolean);
  const code = p.repo
    ? `<a class="btn btn-ghost" href="${esc(p.repo)}" target="_blank" rel="noopener noreferrer">
         <span style="display:inline-flex;gap:8px;align-items:center">${brandIcons.github} View code</span>
         <span class="btn-icon up">${icons.arrowUpRight}</span>
       </a>`
    : `<span class="private-note">${icons.lock} Private repository${p.id === 'courier' ? ', client work' : ''}</span>`;
  return `
    <aside class="pd-rail">
      <dl>
        ${rows.map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join('')}
        <div><dt>Stack</dt><dd><div class="chips">${p.techStack.map((t) => `<span class="chip">${esc(t)}</span>`).join('')}</div></dd></div>
        <div><dt>Code</dt><dd>${code}</dd></div>
      </dl>
    </aside>`;
}

function detailMarkup(p) {
  if (p.lost) return (cameoKit?.roomMarkup?.(p) ?? '') + lostKit.lostMarkup(p, { size: desktop() ? 1080 : 720 });
  const idx = projects.findIndex((x) => x.id === p.id);
  const next = projects[(idx + 1) % projects.length];
  const metrics = liveMetrics(p);
  const room = cameoKit?.roomMarkup?.(p) ?? ''; // (the hall it stands in, and the name in it: case-him.js)
  const words = `
        <p class="proj-meta"><span class="num">${p.num}</span><span>${esc(p.year)}</span>
          ${p.status ? `<span class="chip chip-accent">${esc(p.status)}</span>` : ''}</p>
        ${room ? cameoKit.titleMarkup(p) : `<h1 class="pd-title">${esc(p.title)}</h1>`}
        <p class="pd-short">${esc(p.short)}</p>`;
  // A diorama gets the full width (its explorer sits under it); a piece sits
  // beside the words, turning until paused: live, or, where it isn't live by
  // itself (a phone), on film till it is asked for. Both are frameless.
  const head = p.scene3d
    ? `<header class="pd-head">${words}</header>
      <div class="pd-hero-media">${mediaMarkup(p, { eager: true, shape: 'hero' })}</div>
      ${p.scene3d.chapters?.length ? '<div class="pd-explorer-mount"></div>' : ''}`
    : `<header class="pd-head pd-head-split">
        <div class="pd-head-text">${words}</div>
        <figure class="pd-piece pd-hero-media">
          ${mediaMarkup(p, { eager: true, size: desktop() ? 1080 : 720, film: !room && !(livePiece(p) && mode3d(document.documentElement.dataset.tier || detectTier()) === 'auto') })}
          <button class="pd-hold" type="button" hidden><span class="hold-icon" aria-hidden="true"></span><span class="pd-hold-label">Pause</span></button>
        </figure>
      </header>
      ${livePiece(p) ? '<div class="pd-explorer-mount"></div>' : ''}`;
  return `${room}
    <article class="pd-inner">
      <div class="pd-bar">
        <button class="pd-back" id="pd-back" type="button">${icons.arrowLeft}<span>All work</span></button>
      </div>

      ${head}

      <div class="pd-layout">
        ${railMarkup(p)}
        <div class="pd-main">
          <section class="pd-block"><h2>Overview</h2><p>${esc(p.overview)}</p></section>
          <section class="pd-block pd-split">
            <div><h2>The problem</h2><p>${esc(p.problem)}</p></div>
            <div><h2>The approach</h2><p>${esc(p.solution)}</p></div>
          </section>
          <section class="pd-block"><h2>What I built</h2>${list(p.implementation, 'pd-list')}</section>
          <section class="pd-block">
            <h2>Results</h2>
            ${metrics.length ? `<div class="metrics">${metrics.map(metricMarkup).join('')}</div>` : ''}
            ${list(p.outcomes, 'pd-list')}
          </section>
          ${
            p.limitations?.length
              ? `<section class="pd-block"><h2>Limitations, stated plainly</h2><div class="pd-limits">${list(p.limitations, '')}</div></section>`
              : ''
          }
        </div>
      </div>

      <a class="pd-next" href="${esc(workHref(next.id))}">
        <span><span class="pd-next-label">Next project</span><span class="pd-next-title">${esc(next.title)}</span></span>
        <span class="btn-icon">${icons.arrowRight}</span>
      </a>
    </article>`;
}

const reducedMotion = isReducedMotion;
const desktop = () => window.matchMedia('(min-width: 900px)').matches;

/**
 * A piece turns in its case study on every device, with Pause beside it: live,
 * or on film till it is. Reduced motion and Save-Data keep the still. Once the
 * jar is live, Pause holds the live jar (its film is stopped by then).
 */
let pieceHeld = false;
function playPiece(el, media) {
  pieceHeld = false;
  const btn = el.querySelector('.pd-hold');
  if (!btn || !media || reducedMotion() || navigator.connection?.saveData === true) return;
  const label = btn.querySelector('.pd-hold-label');
  btn.hidden = !media.querySelector('video');
  btn.addEventListener('click', () => {
    pieceHeld = !pieceHeld;
    btn.classList.toggle('is-held', pieceHeld);
    if (label) label.textContent = pieceHeld ? 'Play' : 'Pause';
    const jar = caseDiorama?.slot?.live ? caseDiorama.slot.controller : null;
    if (jar?.hold) jar.hold(pieceHeld);
    else if (pieceHeld) holdMedia(media);
    else playMedia(media);
    cameo?.hold(pieceHeld);
  });
  playMedia(media);
}

/**
 * The live jar took over, from the film at the film's own pose (gate.js passes
 * loopPhase). It keeps the Pause state, and once its canvas has faded in over
 * the film (0.7 s in style.css) that stops: nothing decodes unseen.
 */
function pieceWentLive(slot, media) {
  slot.controller?.hold?.(pieceHeld);
  const btn = media.parentElement?.querySelector('.pd-hold');
  if (btn && !reducedMotion()) btn.hidden = false;
  setTimeout(() => {
    if (slot.live && media.isConnected) holdMedia(media);
  }, 1000);
}

/** A jar as it stands on the shelf now, turned as it was left: what its case study shows till its own is live. */
function stillOf(media) {
  const live = media?.matches('.media-piece.is-3d-live') && media.querySelector('canvas.media-3d');
  if (!live?.width) return null;
  const c = document.createElement('canvas');
  c.className = 'media-still';
  [c.width, c.height] = [live.width, live.height];
  c.getContext('2d').drawImage(live, 0, 0);
  return c;
}

const detail = () => document.querySelector('#project-detail');
const main = () => document.querySelector('#main-content');
// (The built pages under other addresses carry the home page's title with them: vite.config.js.)
const siteTitle = document.documentElement.dataset.home || document.title;

/** A case study's address on this visit: with what the visit's own said after a ?, as on any page. */
const addressOf = (id) => workHref(id) + location.search;

/** The address the page gives of itself (a phone's Share takes this one, not the bar's). */
function callItself(path) {
  for (const [sel, at] of [['link[rel="canonical"]', 'href'], ['meta[property="og:url"]', 'content']]) {
    const el = document.querySelector(sel); // (404.html has neither)
    if (el) el[at] = new URL(path, el[at]).href;
  }
}

let isOpen = false;
let opening = null; // the project on its way: asked for, and not yet on the screen
let lost = false; // what is open is the page that isn't there
let splits = [];
let returnFocus = null;

// The case study's live diorama, if this visitor gets one. It picks up the toy
// state its card was left in, and is torn down with the overlay.
let caseDiorama = null;
let explorer = null;
let cameo = null; // him, on this case study
const detach3d = () => {
  cameo?.destroy();
  cameo = null;
  explorer?.destroy();
  explorer = null;
  caseDiorama?.destroy();
  caseDiorama = null;
};

/**
 * The explorer under the hero: from the project's data, or from the live
 * scene's own chapters (test fixtures). Resolves to null when there are none.
 */
async function explorerFor(el, p, slot) {
  if (explorer) return explorer;
  const chapters = p.scene3d?.chapters?.length
    ? p.scene3d.chapters
    : livePiece(p)
      ? p.piece.chapters
      : slot?.chapters?.list.length
        ? slot.chapters.list.map((c) => slot.chapters.info(c))
        : null;
  if (!chapters) return null;
  const { bindExplorer, explorerMarkup } = await loadExplorer();
  if (explorer || !el.isConnected) return explorer;
  let root = el.querySelector('.pd-explorer');
  if (!root) {
    const markup = explorerMarkup(chapters, { piece: !p.scene3d && !!p.piece });
    const mount = el.querySelector('.pd-explorer-mount');
    if (mount) mount.outerHTML = markup;
    else el.querySelector('.pd-hero-media')?.insertAdjacentHTML('afterend', markup);
    root = el.querySelector('.pd-explorer');
  }
  explorer = root ? bindExplorer(root, chapters) : null;
  return explorer;
}

// The case study's markup is thrown away on every open and close, so anything
// scroll-driven inside it has to be killed with it or it accumulates triggers
// pointing at elements that no longer exist.
let detailTriggers = [];
const killDetailTriggers = () => {
  detailTriggers.forEach((t) => t?.kill());
  detailTriggers = [];
};

/**
 * Cross-fade between page and case study. Only opacity on the way out: a
 * transform on #main-content would re-anchor the pinned hero (a position:fixed
 * descendant) to the transformed ancestor and visibly jump it.
 */
function swapViews(from, swap) {
  if (reducedMotion() || !from) {
    swap();
    return;
  }
  gsap.to(from, {
    autoAlpha: 0,
    duration: 0.28,
    ease: EASE.in,
    onComplete: () => {
      gsap.set(from, { clearProps: 'opacity,visibility' });
      swap();
    },
  });
}

/**
 * Grow the clicked picture into the case study's header. Both boxes are
 * measured in the viewport, one before the page swaps and one after, so the
 * scroll reset in between is not taken for movement. Only between boxes of
 * the same shape (a square tile into a square header): a square stretched
 * into a wide box would distort on the way, so that one simply fades in.
 * Returns whether it runs.
 *
 * `pull`: the header shows its jar this many times as small in its box as the
 * tile did (he stands beside it), so the box starts out that much larger.
 */
function morphFrom(rect, media, pull = 1) {
  if (!rect || !media || reducedMotion() || rect.bottom <= 0 || rect.top >= innerHeight) return false;
  const to = media.getBoundingClientRect();
  if (!to.width || !to.height || Math.abs(rect.width / rect.height - to.width / to.height) > 0.05) return false;
  gsap.fromTo(
    media,
    {
      x: rect.left - to.left - ((pull - 1) / 2) * rect.width,
      y: rect.top - to.top - ((pull - 1) / 2) * rect.height,
      scale: (pull * rect.width) / to.width,
      transformOrigin: '0 0',
    },
    { x: 0, y: 0, scale: 1, duration: 0.8, ease: EASE.inOut, clearProps: 'transform,transformOrigin' }
  );
  return true;
}

/** The page for an address that isn't there. */
function openLost(path) {
  Promise.all([import('./not-found.js'), Promise.race([loadCameo(), wait(PATIENCE)])]).then(
    ([kit]) => {
      lostKit = kit;
      show(kit.lostPage(path), { push: false });
    },
    (e) => {
      console.warn('[not found]', e);
      document.documentElement.classList.remove('is-lost'); // (the home page is better than nothing)
    }
  );
}

export function openProject(id, { push = true, waited = false } = {}) {
  const p = getProject(id);
  if (!p || !detail()) return;
  if (push && !waited && opening === id) return; // (a double click is one visit, and one step back)
  opening = id;
  if (!copyLoaded || (!waited && !cameoKit && cameoMay())) {
    Promise.all([loadCaseCopy(), Promise.race([loadCameo(), wait(PATIENCE)])]).then(() => openProject(id, { push, waited: true }), (e) => {
      opening = null;
      console.warn('[case study]', e);
    });
    return;
  }
  show(p, { push });
}

function show(p, { push }) {
  const el = detail();
  if (!el) return;
  if (!p.lost) emit('project:open', { id: p.id });
  const scrollY = isOpen ? history.state?.scrollY ?? 0 : window.scrollY;
  const sourceMedia = !isOpen ? main().querySelector(`.media[data-id="${p.id}"]`) : null;
  const resume = snapshot3d(sourceMedia);
  const still = stillOf(sourceMedia);
  const from = sourceMedia?.getBoundingClientRect() ?? null;
  if (!isOpen) returnFocus = document.activeElement;

  stopScroll();
  if (push) {
    history.replaceState({ ...history.state, scrollY }, '');
    history.pushState({ project: p.id, scrollY }, '', addressOf(p.id));
  }

  swapViews(isOpen ? el : main(), () => {
    opening = null;
    el.querySelectorAll('.media').forEach(stopMedia);
    detach3d();
    killDetailTriggers();
    el.innerHTML = detailMarkup(p);
    el.classList.remove('hidden');
    el.setAttribute('aria-hidden', 'false');
    main().style.display = 'none';
    document.body.classList.add('detail-open');
    document.title = `${shortTitle(p)} | Sheik Ahmed Yaseen`;
    if (!p.lost) callItself(workHref(p.id));
    document.documentElement.classList.remove('is-lost');
    lost = !!p.lost;
    window.scrollTo(0, 0);
    const media = el.querySelector('.pd-hero-media .media');
    const jar = livePiece(p);
    if (still && jar && media?.classList.contains('media-piece')) media.classList.add('has-still'), media.append(still);
    cameo = cameoKit?.caseCameo?.(el, { jar: !!media?.classList.contains('media-piece'), lost }) ?? null;
    resizeScroll();
    ScrollTrigger.refresh();
    playPiece(el, media);

    // Shared-element morph: the picture that was clicked becomes the header's.
    const morph = morphFrom(from, media, cameo?.pull);
    if (morph) cameo?.late(0.7);

    // The live diorama fades in over the poster once the morph has landed, so
    // the two never move at once. A piece's live jar fades in over its loop.
    if (!lost) explorerFor(el, p, null);
    const attach = () => {
      if (!isOpen || !media?.isConnected || caseDiorama) return;
      if (jar ? !media.classList.contains('media-piece') : !media.hasAttribute('data-scene')) return;
      caseDiorama = attach3d(media, p, {
        context: 'case',
        tier: document.documentElement.dataset.tier || detectTier(),
        resume,
        ...(jar ? { piece: jar, phase: () => loopPhase(media), pull: cameo?.pull, clear: cameo?.clear, reach: cameo?.reach } : {}),
        ...(lost ? { onToy: (key, value) => key === 'lift' && lostKit.saysLift(el, value === 'up') } : {}),
        onLive: (slot) => {
          if (lost) lostKit.bindLift(el, slot);
          else explorerFor(el, p, slot).then((x) => x?.attach(slot));
          if (jar) cameo?.attach(slot);
          if (jar) pieceWentLive(slot, media);
        },
      });
      caseDiorama?.setActive(true);
    };
    if (morph) gsap.delayedCall(0.85, attach);
    else requestAnimationFrame(attach);

    el.querySelectorAll('.pd-main .metric-value').forEach((m) => countUp(m, { immediate: true }));

    splits.forEach((s) => s.revert());
    splits = [];
    if (!reducedMotion()) {
      cameoKit?.enterRoom?.(el);
      const title = el.querySelector('.pd-title');
      if (title) splits.push(revealLines(title, { trigger: null }));
      // (A header picture that morphs in is already moving; it doesn't rise too.)
      gsap.from(el.querySelectorAll(`.pd-head .proj-meta, .pd-short, .nf-match, .nf-more${morph ? '' : ', .pd-hero-media'}`), {
        autoAlpha: 0, y: 22, duration: 0.7, stagger: 0.07, delay: 0.1,
      });
      if (!lost) {
        const blocks = gsap.from(el.querySelectorAll('.pd-block'), {
          autoAlpha: 0, y: 30, duration: 0.7, stagger: 0.06,
          scrollTrigger: { trigger: el.querySelector('.pd-layout'), start: 'top 85%', once: true },
        });
        detailTriggers.push(blocks.scrollTrigger);

        // The facts rail fills in row by row beside the prose.
        gsap.from(el.querySelectorAll('.pd-rail dl > div'), {
          autoAlpha: 0, x: 14, duration: 0.6, stagger: 0.05, delay: 0.4,
        });
      }
      // (No parallax on the header picture: a live diorama or a playing loop
      // sits exactly over it, and a drifting poster would show at the seams.)
    }

    el.querySelector('#pd-back')?.addEventListener('click', () => {
      // In a tab of its own there is no history to pop.
      if (history.length <= 1) window.location.href = '/';
      else history.back();
    });
    el.querySelector(lost ? '.pd-title' : '#pd-back')?.focus({ preventScroll: true });
    isOpen = true;
    startScroll();
  });
}

/** Back to the page: where it was left, or `to` a section of it. */
export function closeProject({ restoreY = 0, to = null } = {}) {
  const el = detail();
  if (!el || !isOpen) return;
  stopScroll();

  swapViews(el, () => {
    el.querySelectorAll('.media').forEach(stopMedia);
    detach3d();
    killDetailTriggers();
    el.classList.add('hidden');
    el.setAttribute('aria-hidden', 'true');
    el.innerHTML = '';
    main().style.display = '';
    document.body.classList.remove('detail-open');
    document.title = siteTitle;
    callItself('/');
    splits.forEach((s) => s.revert());
    splits = [];
    isOpen = false;
    lost = false;

    // While the detail was open #main-content was display:none, so the
    // document had collapsed to the overlay's height. Flush layout to get the
    // full height back BEFORE refreshing and restoring, or the restore is
    // clamped to the shorter page (lands ~1700px short with the hero pin).
    void document.documentElement.scrollHeight;
    ScrollTrigger.refresh();
    resizeScroll();

    const restore = () => {
      resizeScroll();
      scrollTo((to && document.querySelector(to)) || restoreY, { immediate: true });
    };
    requestAnimationFrame(() => {
      restore();
      // Pin spacers can settle a frame late; re-assert once they have.
      requestAnimationFrame(() => {
        restore();
        if (!to) returnFocus?.focus?.({ preventScroll: true });
      });
    });
    startScroll();
  });
}

/** A section of the page, by the address's #name. */
const hashPlace = () => (/^#[a-z][\w-]*$/i.test(location.hash) && document.querySelector(location.hash) ? location.hash : null);
/** Not the page's own address, nor one of the pages the build writes. */
const offThePage = () => !window.__openProject && !/^\/(index\.html)?$/.test(location.pathname);

/** What the address asks for: { id } a project, { path } one that isn't there, or null. */
function asked() {
  const it = caseAsked(location);
  if (it) return getProject(it.id) ? { id: it.id } : { path: it.path };
  return offThePage() ? { path: location.pathname } : null;
}

/** Off to a section of the page (or its top) from what is open over it. */
function leaveFor(to) {
  // (The address that isn't there isn't one to come back to.)
  history[lost ? 'replaceState' : 'pushState']({ to, scrollY: 0 }, '', '/');
  closeProject({ to });
}

export function initProjectRouting() {
  history.scrollRestoration = 'manual';

  document.addEventListener('click', (e) => {
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return; // (a new tab, a new window, a download: the browser's)
    if (isOpen) {
      // The header's links are for sections of the page this is over.
      const nav = e.target.closest('a[data-nav][href^="#"], #nav-logo');
      if (nav && !nav.hash.startsWith('#/')) return void (e.preventDefault(), leaveFor(nav.hash || null));
      const other = lost && e.target.closest('.nf-more a, .nf-match:not([data-match])');
      if (other && other.pathname === '/') return void (e.preventDefault(), leaveFor(other.hash || null));
    }
    const id = workId(e.target.closest('a[href^="/work/"]')?.getAttribute('href') ?? '');
    if (!id || !getProject(id)) return;
    e.preventDefault();
    if (lost) {
      // The address that isn't there gives way to the page, at its work: that is what's behind the case study.
      history.replaceState({ to: '#projects', scrollY: 0 }, '', '/');
      history.pushState({ project: id, scrollY: 0 }, '', addressOf(id));
      openProject(id, { push: false });
    } else if (isOpen) {
      // Next-project link from inside a detail view: replace, don't stack.
      history.replaceState({ project: id, scrollY: history.state?.scrollY ?? 0 }, '', addressOf(id));
      openProject(id, { push: false });
    } else {
      openProject(id);
    }
  });

  // Back/forward, and also an old #/project/<id> typed or pasted on a page that
  // is already open: that is a same-document navigation, which fires popstate
  // with no state. Falling back to the address is what makes it open the
  // project instead of being treated as "close".
  window.addEventListener('popstate', (e) => {
    // (A section asked for from a case study, by the skip link say, is the page's.)
    const place = !e.state && getProject(workId(location.pathname)) ? hashPlace() : null;
    if (place) history.replaceState({ to: place, scrollY: 0 }, '', `/${location.search}${place}`);
    const { id, path } = e.state?.project ? { id: e.state.project } : (asked() ?? {});
    if (id && getProject(id)) {
      if (!e.state) history.replaceState({ project: id, scrollY: window.scrollY }, '', addressOf(id));
      openProject(id, { push: false });
    } else if (path) {
      openLost(path);
    } else {
      closeProject({ restoreY: e.state?.scrollY ?? 0, to: e.state?.to ?? (e.state ? null : hashPlace()) });
    }
  });

  document.addEventListener('keydown', (e) => {
    // Escape leaves full screen first (the browser handles that), and a toy
    // that used the key has marked it handled.
    // (And from the page that isn't there, back may be out of the site.)
    if (e.key !== 'Escape' || !isOpen || lost || e.defaultPrevented || document.fullscreenElement) return;
    history.back();
  });

  const idle = window.requestIdleCallback ?? ((f) => setTimeout(f, 1200));
  const prefetch = () => idle(() => (loadCaseCopy().catch(() => {}), loadCameo()), { timeout: 4000 });
  if (document.readyState === 'complete') prefetch();
  else addEventListener('load', prefetch, { once: true });

  // Entry points: the address, by /work/<id>/ or as it was before, else the page
  // the build wrote for a project (window.__openProject), wherever it is shown.
  // Any other address than the page's own isn't there: the build's 404.html.
  const { id, path } = asked() ?? { id: window.__openProject };
  if (id && getProject(id)) {
    history.replaceState({ project: id, scrollY: 0 }, '', addressOf(id));
    openProject(id, { push: false });
  } else if (path) openLost(path);
  // An address with a section in it: the browser has gone there itself, unless the page came up too late for it.
  else if (hashPlace() && scrollY < 2) scrollTo(hashPlace(), { immediate: true });
}
