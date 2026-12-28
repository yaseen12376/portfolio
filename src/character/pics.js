/**
 * His pictures in rows (the Hero's steps, About's film, his looks): a second
 * of them to a file (clip-parts.js), asked for one by one. Whoever wants
 * picture n gets it as soon as it is here, before the rest of its file.
 *
 * Put together from single pictures by scripts/publish-him.mjs.
 */
import { asset } from '../core/asset.js';
import { came, inLine } from '../core/line.js';
import { PART, partName, unpack } from './clip-parts.js';

export class Pics {
  /** el: the section they are for, where they wait for their turn with the others' (line.js); without it they are asked for at once. */
  constructor(dir, el = null) {
    Object.assign(this, { dir, el });
    this.parts = new Map();
    this.halts = new Map(); // a file -> what stops it
  }

  /** The file of picture n (from 1) of a row, as a Blob. priority: of its part, by whoever asks for it first. */
  get(row, n, priority = 'low') {
    const p = Math.floor((n - 1) / PART);
    const key = `${row}/${p}`;
    if (!this.parts.has(key)) this.parts.set(key, this.part(key, asset(`${this.dir}/${row}/${partName(p)}`), priority));
    return this.parts.get(key)((n - 1) % PART);
  }

  /** Nobody will want file p of a row any more: if it is still on its way, the line is free for others. */
  stop(row, p) {
    this.halts.get(`${row}/${p}`)?.abort();
  }

  part(key, url, priority) {
    const halt = new AbortController();
    this.halts.set(key, halt);
    const here = [];
    const due = [];
    let over = null; // why nothing more will come
    const load = (priority, sooner) => {
      const stop = new AbortController();
      for (const s of [halt.signal, sooner]) s?.addEventListener('abort', () => stop.abort(), { once: true });
      if (halt.signal.aborted) stop.abort();
      return fetch(url, { priority, signal: stop.signal }).then((r) => {
        if (!r.ok) throw new Error(`${url}: ${r.status}`);
        return unpack(r, (i, file) => {
          here[i] ??= file;
          if (this.el) came(file.size);
          due[i]?.forEach(([ok]) => ok(here[i]));
          delete due[i];
        });
      });
    };
    const read = () => (this.el ? inLine(this.el, load, { first: priority === 'high' }) : load(priority));
    const end = (why) => {
      over = why;
      due.flat().forEach(([, no]) => no(why));
      due.length = 0;
    };
    read()
      .catch((e) => {
        if (halt.signal.aborted) throw e;
        return new Promise((r) => setTimeout(r, 1200)).then(read); // once more: a phone changes networks
      })
      .then(() => end(new Error(`${url}: no such picture`)), (e) => {
        this.parts.delete(key); // (whoever wants it later asks again)
        end(e);
      });
    return (i) => {
      if (here[i]) return Promise.resolve(here[i]);
      if (over) return Promise.reject(over);
      return new Promise((ok, no) => (due[i] ??= []).push([ok, no]));
    };
  }
}

/**
 * The order a scroll's n pictures are packed in for small screens: the first
 * and every other one, then those between. A phone leaves it at the first
 * half (its scroll is short), a tablet goes on. -> [picture, picture, …]
 */
export function halfFirst(n) {
  const order = [0];
  for (let k = 1; k < n; k += 2) order.push(k);
  for (let k = 2; k < n; k += 2) order.push(k);
  return order;
}
