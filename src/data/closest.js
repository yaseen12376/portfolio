/**
 * What someone was probably looking for, from an address that isn't there.
 *
 * The address is taken apart into its words, and each word is held against the
 * words of every project (its id and its name) and of the page's sections. A
 * letter missed, doubled or swapped still counts for most of a word; the start
 * of a word for some of it. A word that several projects share ("system") says
 * little about which one was meant, so it counts for less the more of them
 * have it. Below ENOUGH nothing was close, and that is the answer: null.
 */
import { ONCE } from './addresses.js';
import { projects } from './projects.js';

const ENOUGH = 0.64;
const CLOSE = 0.72; // a word less like another than this isn't that word misspelt
const START = 3; // letters: the start of a word, from here
const ALSO = 0.7; // what the words of a name's second half count for (whole ones only)

const PLACES = [
  { name: 'All work', href: '/#projects', words: ['work', 'works', 'projects', 'portfolio', 'case studies'] },
  { name: 'About', href: '/#about', words: ['about', 'bio'] },
  { name: 'Toolkit', href: '/#skills', words: ['toolkit', 'skills', 'stack'] },
  { name: 'Experience', href: '/#experience', words: ['experience', 'career', 'jobs'] },
  { name: 'Contact', href: '/#contact', words: ['contact', 'email', 'hire'] },
  { name: 'Résumé', href: '/resume/', words: ['resume', 'cv'] },
];

const FILLER = new Set(['a', 'ai', 'an', 'and', 'for', 'html', 'htm', 'index', 'me', 'my', 'of', 'on', 'one', 'php', 'project', 'the', 'to', 'us', 'www']);

const plain = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase();
const words = (s) => plain(s).split(/[^a-z0-9]+/).filter((w) => w.length > 1 && !FILLER.has(w));
const whole = (s) => plain(s).replace(/[^a-z0-9]+/g, '');

/** How many letters to change, drop, add or swap with their neighbour to get from one word to the other. */
export function slips(a, b) {
  let before = [];
  let last = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    const row = [i];
    for (let j = 1; j <= b.length; j++) {
      row[j] = Math.min(last[j] + 1, row[j - 1] + 1, last[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) row[j] = Math.min(row[j], before[j - 2] + 1);
    }
    [before, last] = [last, row];
  }
  return last[b.length];
}

/** How much one word is another: 1 the same, 0 not at all. */
function alike(a, b) {
  if (a === b) return 1;
  const like = 1 - slips(a, b) / Math.max(a.length, b.length);
  const start = Math.min(a.length, b.length) >= START && (b.startsWith(a) || a.startsWith(b)) ? 0.6 + (0.4 * Math.min(a.length, b.length)) / Math.max(a.length, b.length) : 0;
  return Math.max(like >= CLOSE ? like : 0, start);
}

const known = projects.map((p) => {
  const [name, more = ''] = p.title.split(':');
  const also = [...ONCE].filter(([, id]) => id === p.id).map(([was]) => was);
  return {
    project: p,
    whole: [p.id, name, ...also].map(whole),
    words: [...new Set([...words(p.id), ...words(name), ...also])],
    more: words(more),
  };
});
const shared = new Map();
for (const k of known) for (const w of k.words) shared.set(w, (shared.get(w) ?? 0) + 1);

/** The address as it was asked for, readable: '/work/atendance'. (A stray % in it is no reason to fail.) */
export function readable(path) {
  let s = path;
  try {
    s = decodeURIComponent(path);
  } catch {
    /* as it came */
  }
  s = s.replace(/[\u0000-\u001f\u007f\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g, '');
  return s.length > 64 ? `${s.slice(0, 63)}…` : s;
}

/**
 * The project or the place nearest to an address: { project } or { name, href }, or null.
 */
export function closest(path) {
  // (A file's ending, and what comes after the address, say nothing; nor does
  // /work/ before a name, where every case study is.)
  const asked = readable(path).replace(/[?#].*$/, '').replace(/\.[a-z0-9]{2,5}$/i, '').replace(/^\/work\/(?=[^/])/i, '/');
  const said = words(asked);
  if (!said.length) return null;
  const joined = said.join('');
  let best = null;
  const offer = (score, what) => {
    if (score >= ENOUGH && score > (best?.score ?? 0)) best = { score, ...what };
  };

  for (const k of known) {
    const each = said.map((s) =>
      Math.max(
        0,
        ...k.words.map((w) => alike(s, w) / Math.sqrt(shared.get(w))),
        ...k.more.map((w) => (w === s ? ALSO : 0))
      )
    );
    // The best word decides; the others say whether the rest fits as well.
    const byWord = 0.8 * Math.max(...each) + (0.2 * each.reduce((a, b) => a + b, 0)) / each.length;
    const inOne = Math.max(...k.whole.map((w) => alike(joined, w)));
    offer(Math.max(byWord, inOne), { project: k.project });
  }
  // (A place's name is a short, everyday word: it has to be nearly right.)
  for (const { words: names, ...place } of PLACES) {
    const like = Math.max(...said.flatMap((s) => names.map((n) => 1 - slips(s, whole(n)) / Math.max(s.length, whole(n).length))));
    if (like >= 0.8) offer(like, place);
  }
  return best && (best.project ? { project: best.project } : { name: best.name, href: best.href });
}
