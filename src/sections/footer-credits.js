/**
 * The end of the page: the credits, and the takes that didn't make it.
 *
 * ── The reel ─────────────────────────────────────────────────────────────
 * public/outtakes/ (scripts/build-outtakes.mjs), 31 s and silent, fetched
 * when it is first asked for. The picture is its own button: play, pause,
 * again. Nothing plays unasked, and it stops when scrolled away. What the
 * voice behind the camera says is a text track, shown as text over the
 * picture, so it stays sharp on a phone. The still has no one in it: he is
 * on screen just above, in Contact.
 *
 * ── The credits ──────────────────────────────────────────────────────────
 * Always there to read. While the reel plays on a wide screen they roll, once
 * round, and are back in their place as it ends (a copy follows them up). A
 * pointer or the keyboard on them puts them back for good, so a link never
 * has to be chased. On a phone, or with reduced motion, they stay put.
 *
 * "Take 3" is this visitor's third visit (src/character/memory.js).
 */
import { asset } from '../core/asset.js';
import { icons, esc } from '../core/util.js';
import { motionLevel } from '../core/motion-pref.js';
import { credits } from '../data/credits.js';
import { projects } from '../data/projects.js';
import { shortTitle } from './projects.js';

const REEL = '/outtakes';
const ABOUT = 'A silent forty seconds of him getting it wrong: a microphone drops into his wave, he falls asleep waiting for action and a clapperboard wakes him, he moves one finger over the store’s counting line until it has counted 380 visitors, his glasses steam up over his coffee so he never sees the clapperboard, and his résumé lands on the lens.';
const name = (n) => (typeof n === 'string' ? esc(n) : `<a href="${esc(n.href)}" target="_blank" rel="noopener noreferrer">${esc(n.text)}</a>`);
const row = (role, html, cls = '') => `<div class="cr-row${cls}"><dt>${esc(role)}</dt><dd>${html}</dd></div>`;

export function initCredits({ take = 1 } = {}) {
  const root = document.querySelector('#credits');
  if (!root) return;
  const cast = projects.map((p) => esc(shortTitle(p))).join(', ');
  root.innerHTML = `
    <h2 class="cr-title" id="credits-title">Credits</h2>
    <div class="cr-grid">
      <div class="cr-screen">
      <figure class="reel">
        <img class="reel-still" src="${asset(`${REEL}/poster.webp`)}" width="1280" height="720" alt="" loading="lazy" decoding="async" />
        <video class="reel-video" preload="none" playsinline muted width="1280" height="720" aria-hidden="true" tabindex="-1">
          <source src="${asset(`${REEL}/reel.mp4`)}" type="video/mp4" />
          <track kind="captions" src="${asset(`${REEL}/reel.vtt`)}" srclang="en" label="Behind the camera" />
        </video>
        <p class="reel-cap" aria-hidden="true"></p>
        <button class="reel-btn" type="button" aria-describedby="reel-about">
          <span class="reel-go"><i data-go="play">${icons.play}</i><i data-go="pause">${icons.pause}</i><i data-go="again">${icons.again}</i><span class="reel-word"></span></span>
        </button>
        <span class="reel-line" aria-hidden="true"><i></i></span>
        <figcaption class="sr-only" id="reel-about">${ABOUT}</figcaption>
      </figure>
      <p class="cr-take">You’re watching take ${take}.${take > 1 ? ' He’s getting better at it.' : ''}</p>
      </div>
      <div class="cr-window"><div class="cr-roll">
        <dl class="cr-list">
          ${credits.map((c) => row(c.role, c.names.map(name).join(''))).join('')}
          ${row('Also starring', cast)}
          ${row('After the credits', 'Type <kbd>yaseen</kbd> and see what a detector sees', ' cr-keys')}
        </dl>
      </div></div>
    </div>`;

  const $ = (s) => root.querySelector(s);
  const reel = $('.reel');
  const video = $('.reel-video');
  const btn = $('.reel-btn');
  const word = $('.reel-word');
  const cap = $('.reel-cap');
  const bar = $('.reel-line i');
  const win = $('.cr-window');
  const roll = $('.cr-roll');
  const list = $('.cr-list');
  const GAP = 72; // px between the credits and the copy that follows them
  let raf = 0;
  let trip = 0; // px they roll over the reel; 0: they don't

  const LABEL = {
    still: ['Play the outtakes', 'Outtakes'],
    paused: ['Play the outtakes', 'Play'],
    playing: ['Pause the outtakes', 'Pause'],
    ended: ['Play the outtakes again', 'Again'],
  };
  function set(state) {
    reel.dataset.state = state;
    btn.setAttribute('aria-label', LABEL[state][0]);
    word.textContent = LABEL[state][1];
  }

  function frame() {
    const d = video.duration || 31;
    const u = Math.min(1, video.currentTime / d);
    bar.style.transform = `scaleX(${u})`;
    // On the last frame the copy is where they were, so putting them back doesn't show.
    if (trip) roll.style.transform = `translate3d(0, ${(-u * trip).toFixed(2)}px, 0)`;
    raf = video.paused || video.ended ? 0 : requestAnimationFrame(frame);
  }
  function startRoll() {
    if (motionLevel() !== 'full' || !matchMedia('(min-width: 900px)').matches) return;
    const h = list.offsetHeight;
    win.style.height = `${h}px`;
    const copy = list.cloneNode(true);
    copy.inert = true;
    copy.setAttribute('aria-hidden', 'true');
    copy.style.marginTop = `${GAP}px`;
    roll.append(copy);
    win.classList.add('is-rolling');
    trip = h + GAP;
  }
  function settle(glide = false) {
    if (!trip) return;
    trip = 0;
    const done = () => {
      win.classList.remove('is-rolling');
      win.style.height = '';
      roll.style.transform = '';
      roll.lastElementChild !== list && roll.lastElementChild.remove();
    };
    if (!glide) return done();
    roll.animate([{ transform: roll.style.transform }, { transform: 'none' }], { duration: 500, easing: 'cubic-bezier(0.2, 0, 0, 1)', fill: 'forwards' }).finished.then((a) => {
      done();
      a.cancel();
    });
  }

  const track = video.textTracks[0];
  track.addEventListener('cuechange', () => {
    cap.textContent = [...(track.activeCues ?? [])].map((c) => c.text).join(' ');
  });

  video.addEventListener('playing', () => {
    set('playing');
    cancelAnimationFrame(raf);
    raf = requestAnimationFrame(frame);
  });
  video.addEventListener('pause', () => !video.ended && set('paused'));
  video.addEventListener('ended', () => {
    set('ended');
    cap.textContent = '';
    settle();
  });
  // Not there after all (offline, an old deploy): the credits don't need it.
  video.querySelector('source').addEventListener('error', () => {
    reel.hidden = true;
    root.classList.add('no-reel');
    settle();
  });

  btn.addEventListener('click', () => {
    if (!video.paused && !video.ended) return video.pause();
    const fresh = reel.dataset.state !== 'paused';
    if (reel.dataset.state === 'still') {
      track.mode = 'hidden'; // fetched now, timed by the browser, drawn by us
      video.load();
    } else if (fresh) video.currentTime = 0;
    if (fresh) startRoll();
    video.play().catch(() => set('paused'));
  });
  for (const e of ['pointerenter', 'focusin']) win.addEventListener(e, () => settle(true));
  if ('IntersectionObserver' in window) new IntersectionObserver((es, _, e = es.at(-1)) => !e.isIntersecting && video.pause(), { threshold: 0.2 }).observe(reel);
  document.addEventListener('visibilitychange', () => document.hidden && video.pause());
  set('still');
}
