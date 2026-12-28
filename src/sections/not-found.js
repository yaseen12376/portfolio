/**
 * The page for an address that isn't there: a jar with nothing under its
 * glass, the address that was asked for, and the way to what was probably
 * meant (src/data/closest.js).
 *
 * It is opened as a case study is, by project-detail.js, over the same home
 * page: from the build's 404.html (vite.config.js), which the host answers any
 * unknown address with, and for an unknown #/project/<id>, as addresses once
 * were (src/data/addresses.js). The jar is a piece like the others
 * (scripts/blender/pieces/notfound.py), and with a mouse, on a wide screen, at
 * full motion, he stands beside it (case-him.js). Everyone else gets the
 * jar's still.
 */
import { asset } from '../core/asset.js';
import { esc, icons } from '../core/util.js';
import { workHref } from '../data/addresses.js';
import { closest, readable } from '../data/closest.js';
import pieces from '../data/pieces.json';
import { pieceFor, shortTitle } from './projects.js';

const JAR = 'notfound';

/** What project-detail.js opens in place of a project. */
export const lostPage = (path) => ({
  id: JAR,
  title: 'Page not found',
  lost: readable(path),
  match: closest(path),
  piece: { id: JAR, live: pieces[JAR]?.live ?? null },
});

/** The small picture of a project: its jar, or its diorama. */
function picture(p) {
  const pc = pieceFor(p);
  if (pc) return `/pieces/${pc.id}/poster-720.webp?v=${pc.v}`;
  return p.poster?.startsWith('/3d/') ? asset(p.poster.replace(/poster\.webp$/, 'poster-sq.webp')) : null;
}

// Links are real addresses, for a new tab; a plain click stays on the page (project-detail.js).
const LINKS = [
  { name: 'All work', href: '/#projects' },
  { name: 'Home', href: '/' },
  { name: 'Contact', href: '/#contact' },
];

export function lostMarkup({ lost, match }, { size }) {
  const p = match?.project;
  const to = p ? { name: shortTitle(p), href: workHref(p.id) } : (match ?? LINKS[0]);
  const img = p ? picture(p) : null;
  const v = pieces[JAR]?.v ?? '';
  return `
    <article class="pd-inner pd-lost">
      <header class="pd-head pd-head-split">
        <div class="pd-head-text">
          <p class="proj-meta"><span class="num">404</span><span>Page not found</span></p>
          <h1 class="pd-title" tabindex="-1">This one’s empty.</h1>
          <p class="pd-short">There is no page at <span class="nf-path">${esc(lost)}</span>. The link may be old or mistyped.</p>
          <a class="nf-match${img ? '' : ' is-plain'}" href="${esc(to.href)}"${p ? ` data-match="${esc(p.id)}"` : ''}>
            ${img ? `<img src="${esc(img)}" alt="" width="84" height="84" decoding="async" />` : ''}
            <span class="nf-words"><span class="nf-label">${match ? 'Closest match' : 'Try instead'}</span><span class="nf-name">${esc(to.name)}</span></span>
            <span class="btn-icon">${icons.arrowRight}</span>
          </a>
          <nav class="nf-more" aria-label="Other pages">
            ${LINKS.filter((l) => l.href !== to.href).map((l) => `<a href="${l.href}">${l.name}</a>`).join('')}
          </nav>
        </div>
        <figure class="pd-piece pd-hero-media">
          <div class="media media-piece" data-piece="${JAR}">
            <img src="/pieces/${JAR}/poster-${size}.webp?v=${esc(v)}" alt="An empty glass jar. The tag on it reads: 404, not found." width="${size}" height="${size}" decoding="async" />
          </div>
          <button class="btn btn-ghost nf-lift" type="button" hidden>Lift the glass</button>
        </figure>
      </header>
    </article>`;
}

/** The jar is live: its glass comes off. */
export function bindLift(el, slot) {
  const btn = el.querySelector('.nf-lift');
  if (!btn || !slot.controller?.lift) return;
  btn.hidden = false;
  btn.addEventListener('click', () => slot.controller.lift(!slot.controller.lifted));
}

/** The glass went up, or down (whoever asked for it): the button is for the other. */
export function saysLift(el, up) {
  const btn = el.querySelector('.nf-lift');
  if (btn) btn.textContent = up ? 'Put the glass back' : 'Lift the glass';
}
