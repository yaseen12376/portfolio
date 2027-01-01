/**
 * A build, served the way the host serves it (Vercel, by vercel.json and its
 * documentation), for the checks of addresses: not-found.mjs, addresses.mjs.
 *
 *   the redirects first (vercel.json; the query goes along),
 *   then a file, or a folder's index.html, with or without the closing slash,
 *   and for anything else 404.html, with status 404.
 *
 * Only what this site's redirects use is understood: a source is an exact
 * path, with :name(one|or|another) in it. Anything more is an error here
 * rather than a check that says nothing.
 */
import { createReadStream, existsSync, readFileSync, realpathSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { extname, join, sep } from 'node:path';

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.xml': 'application/xml', '.txt': 'text/plain', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.woff2': 'font/woff2', '.glb': 'model/gltf-binary', '.webm': 'video/webm', '.mp4': 'video/mp4', '.pdf': 'application/pdf' };

/** The redirects of a vercel.json as a function: pathname -> { status, to } or null. */
export function redirects(file) {
  const rules = (JSON.parse(readFileSync(file, 'utf8')).redirects ?? []).map(({ source, destination, permanent = true, ...more }) => {
    const plain = source.replace(/:\w+\([\w|-]+\)/g, '');
    if (Object.keys(more).length || /[:*+?(){}\\]/.test(plain)) throw new Error(`${file}: a redirect this can't follow: ${source}`);
    return { from: new RegExp(`^${source.replace(/:(\w+)\(([\w|-]+)\)/g, '(?<$1>$2)')}$`), destination, status: permanent ? 308 : 307 };
  });
  return (path) => {
    for (const { from, destination, status } of rules) {
      const m = from.exec(path);
      if (m) return { status, to: destination.replace(/:(\w+)/g, (_, name) => m.groups[name]) };
    }
    return null;
  };
}

/** Serve `dist` on a port of its own: { base, close }. */
export async function host(dist, config) {
  const redirect = redirects(config);
  // (The host tells AirDraw from airdraw, where a Windows disk doesn't.)
  const isFile = (f) => (f === dist || f.startsWith(dist + sep)) && existsSync(f) && statSync(f).isFile() && realpathSync.native(f).endsWith(f.slice(dist.length));
  const server = createServer((q, a) => {
    const { pathname, search } = new URL(q.url, 'http://x');
    const away = redirect(pathname);
    if (away) return void a.writeHead(away.status, { location: away.to + search }).end();
    let path = null;
    try {
      path = decodeURIComponent(pathname);
    } catch {
      /* (a stray %: no file has that name) */
    }
    const at = path === null || path.includes('\u0000') ? null : join(dist, path);
    const file = at && [at, join(at, 'index.html')].find(isFile);
    const send = file || join(dist, '404.html');
    a.writeHead(file ? 200 : 404, { 'content-type': TYPES[extname(send)] ?? 'application/octet-stream', 'content-length': statSync(send).size });
    if (q.method === 'HEAD') a.end();
    else createReadStream(send).pipe(a);
  });
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
  return { base: `http://127.0.0.1:${server.address().port}`, close: () => server.close() };
}
