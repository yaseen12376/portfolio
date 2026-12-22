/**
 * The page on paper (src/print.css has the rest): a business card at the
 * top with him leaning on it, as he does on the form in Contact, then the
 * work, the proof, the toolkit and the experience as plain black text.
 *
 * He is the Contact lean's anchor frame, which was rendered against a card
 * whose edges the clip's manifest knows; print.css draws the paper one
 * there. Folded blocks are opened for the print and folded again after.
 */
import { asset } from '../core/asset.js';
import { profile } from '../data/profile.js';
import { esc } from '../core/util.js';

const HIM = asset('/contact-lean/idle/f_0149.webp');

export function initPrint() {
  const main = document.querySelector('#main-content');
  if (!main) return;
  const plain = (url) => url.replace(/^https?:\/\/(www\.)?/, '').replace(/\/$/, '');
  const site = document.querySelector('link[rel="canonical"]')?.href ?? location.origin;

  const head = document.createElement('div');
  head.className = 'print-only print-head';
  head.setAttribute('aria-hidden', 'true');
  head.innerHTML = `
    <div class="print-who">
      <p class="print-name">${esc(profile.name)}</p>
      <p class="print-role">${esc(profile.role)}</p>
      <p>${esc(document.querySelector('.hero-sub')?.textContent.trim() ?? '')}</p>
    </div>
    <div class="print-lean">
      <img alt="" decoding="async" />
      <div class="print-card">
        <p class="print-card-title">Get in touch</p>
        <p>${esc(profile.email)}</p>
        <p>${esc(plain(profile.linkedin))}</p>
        <p>${esc(plain(profile.github))}</p>
        <p>${esc(profile.location)}</p>
      </div>
    </div>`;
  const foot = document.createElement('p');
  foot.className = 'print-only print-foot';
  foot.setAttribute('aria-hidden', 'true');
  foot.innerHTML = `Printed on actual paper. The moving version, with the store and the rest of him, is at <b>${esc(plain(site))}</b>`;
  main.before(head);
  (document.querySelector('#project-detail') ?? main).after(foot); // under a case study too, when one is open

  // Printing waits for nobody: his picture has to be in before the dialog.
  // Where Contact shows him it's loaded already; a phone fetches it then.
  const img = head.querySelector('img');
  const fetchHim = () => (img.src ||= HIM);
  if (matchMedia('(min-width: 900px)').matches) {
    addEventListener('load', () => setTimeout(fetchHim, 6000), { once: true });
    if (document.readyState === 'complete') setTimeout(fetchHim, 6000);
  }

  let folded = [];
  addEventListener('beforeprint', () => {
    fetchHim();
    folded = [...document.querySelectorAll('details[data-fold]:not([open])')];
    folded.forEach((d) => (d.open = true));
  });
  addEventListener('afterprint', () => {
    folded.forEach((d) => (d.open = false));
    folded = [];
  });
}
