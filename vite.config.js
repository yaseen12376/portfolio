import { defineConfig } from 'vite';
import { createHash } from 'node:crypto';
import { existsSync, openSync, closeSync, readSync, readdirSync, readFileSync } from 'node:fs';
import { mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { workHref } from './src/data/addresses.js';
import { projects, liveMetrics } from './src/data/projects.js';
import { caseCopy } from './src/data/case-copy.js';
import { resumeModel } from './src/resume/content.js';
import { resumeHash } from './scripts/lib/resume.mjs';
import { filesOf, pack, partName } from './src/character/clip-parts.js';

const SITE = 'https://portfolio-nu-swart-gv2up4w1vw.vercel.app';

const esc = (s) =>
  String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/**
 * Emit a real HTML page per project at build time.
 *
 * On the page a case study opens as an overlay, without a reload, and only the
 * address changes, to /work/<id>/ (src/sections/project-detail.js). This writes
 * what is at that address for whoever comes to it: /work/<id>/index.html, with
 * its own <title>, description and canonical (so it can be shared and indexed,
 * and has a preview card), real content in the markup for crawlers, and a tiny
 * inline script that names the project, so that the overlay opens there too.
 *
 * (The addresses until December 2026, /project/<id>/, are sent on by the host:
 * vercel.json. The dev server answers both with the page itself, which reads them.)
 */
function projectPages() {
  return {
    name: 'project-pages',
    apply: 'build',
    // writeBundle, not generateBundle: transformIndexHtml runs at the very end
    // of the build, so anything earlier sees an empty template.
    async writeBundle(options) {
      const outDir = options.dir ?? resolve('dist');
      const template = await readFile(resolve(outDir, 'index.html'), 'utf8');
      for (const card of projects) {
        const p = { ...card, ...caseCopy[card.id] };
        const title = esc(`${p.title} | Sheik Ahmed Yaseen`);
        const desc = esc(p.short);
        // What a link to it shows: its model (scripts/make-project-cards.mjs), or the home page's picture until it has one.
        const picture = existsSync(resolve('public', 'og', `${p.id}.jpg`)) ? `${SITE}/og/${p.id}.jpg` : null;
        const metrics = liveMetrics(p)
          .map((m) => `<div><dt>${esc(m.label)}</dt><dd>${esc(m.value)}</dd></div>`)
          .join('');
        const li = (items = []) => items.map((i) => `<li>${esc(i)}</li>`).join('');

        // Crawlable content. The overlay replaces it as soon as JS runs.
        const fallback = `
    <article class="pd-static">
      <p><a href="/">All work</a></p>
      <h1>${esc(p.title)}</h1>
      <p>${esc(p.short)}</p>
      <dl>${metrics}</dl>
      <h2>Overview</h2><p>${esc(p.overview)}</p>
      <h2>The problem</h2><p>${esc(p.problem)}</p>
      <h2>The approach</h2><p>${esc(p.solution)}</p>
      <h2>What I built</h2><ul>${li(p.implementation)}</ul>
      <h2>Stack</h2><p>${esc(p.techStack.join(', '))}</p>
      <h2>Results</h2><ul>${li(p.outcomes)}</ul>
      ${p.limitations?.length ? `<h2>Limitations</h2><ul>${li(p.limitations)}</ul>` : ''}
      ${p.repo ? `<p><a href="${esc(p.repo)}">View code on GitHub</a></p>` : ''}
    </article>`;

        const out = withHome(template)
          .replace(/<title>[\s\S]*?<\/title>/, `<title>${title}</title>`)
          .replace(/<meta name="description"[^>]*>/, `<meta name="description" content="${desc}" />`)
          .replace(/<meta property="og:title"[^>]*>/, `<meta property="og:title" content="${title}" />`)
          .replace(/<meta property="og:description"[^>]*>/, `<meta property="og:description" content="${desc}" />`)
          .replace(/<meta property="og:url"[^>]*>/, `<meta property="og:url" content="${SITE}${workHref(p.id)}" />`)
          .replace(/<meta property="og:image"[^>]*>/, (m) => (picture ? `<meta property="og:image" content="${picture}" />` : m))
          .replace(/<meta property="og:image:alt"[^>]*>/, (m) => (picture ? `<meta property="og:image:alt" content="${esc(`A small model of ${p.title}`)}" />` : m))
          .replace(/<meta name="twitter:image"[^>]*>/, (m) => (picture ? `<meta name="twitter:image" content="${picture}" />` : m))
          .replace(/<link rel="canonical"[^>]*>/, `<link rel="canonical" href="${SITE}${workHref(p.id)}" />`)
          // Seed the overlay from the path, and give crawlers real prose.
          .replace(
            '<div id="project-detail" class="project-detail hidden" aria-hidden="true"></div>',
            `<div id="project-detail" class="project-detail hidden" aria-hidden="true"></div>
    <noscript>${fallback}</noscript>
    <script>window.__openProject = ${JSON.stringify(p.id)};</script>`
          );

        await mkdir(resolve(outDir, 'work', p.id), { recursive: true });
        await writeFile(resolve(outDir, 'work', p.id, 'index.html'), out);
      }
      await writeFile(resolve(outDir, 'work', 'index.html'), workHtml(template));

      await writeFile(resolve(outDir, '404.html'), lostHtml(template));

      const urls = ['/', ...projects.map((p) => workHref(p.id)), '/resume/']
        .map((u) => `  <url><loc>${SITE}${u}</loc><changefreq>monthly</changefreq></url>`)
        .join('\n');
      // writeFile, not this.emitFile: emitFile is a generateBundle-phase API
      // and is a silent no-op this late.
      await writeFile(
        resolve(outDir, 'sitemap.xml'),
        `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`
      );
    },
  };
}

/**
 * /work/, the case studies' addresses without a case study: the page's Work
 * section. It goes straight on to it, and says as much to whoever only reads
 * the head of it (a preview card, a search engine).
 */
function workHtml(template) {
  const head = template.match(/<title>[\s\S]*?<\/title>|<meta (?:charset|name|property)=[^>]*>|<link rel="(?:canonical|icon)"[^>]*>/g);
  return `<!DOCTYPE html>
<html lang="en" style="background: #09090b">
<head>
  ${head.join('\n  ')}
  <script>location.replace('/' + location.search + '#projects')</script>
  <noscript><meta http-equiv="refresh" content="0; url=/#projects" /></noscript>
</head>
<body></body>
</html>
`;
}

/** And on the dev server. */
function workPage() {
  return {
    name: 'work-page',
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        if (!/^\/work\/?$/.test(req.url.split('?')[0])) return next();
        res.setHeader('Content-Type', 'text/html');
        res.end(workHtml(readFileSync(resolve('index.html'), 'utf8')));
      });
    },
  };
}

/** The page under another address: it keeps the home page's title for when what is over it closes (project-detail.js). */
const withHome = (html) => html.replace('<html lang="en"', `<html lang="en" data-home="${html.match(/<title>([\s\S]*?)<\/title>/)[1].trim()}"`);

/**
 * 404.html: what the host answers any unknown address with. The home page
 * again, with the page for an address that isn't there opened over it
 * (src/sections/not-found.js), and without the entrance: whoever lands here is
 * told at once. It says as much without scripts.
 */
function lostHtml(template) {
  const steps = [
    [/<html lang="en"/, '<html class="is-lost" lang="en"'],
    [/<title>[\s\S]*?<\/title>/, '<title>Page not found | Sheik Ahmed Yaseen</title>\n  <meta name="robots" content="noindex" />'],
    [/<meta name="description"[^>]*>/, '<meta name="description" content="There is no page at this address." />'],
    [/<link rel="canonical"[^>]*>\n?/, ''],
    [/<meta property="og:url"[^>]*>\n?/, ''],
    [/<meta property="og:title"[^>]*>/, '<meta property="og:title" content="Page not found | Sheik Ahmed Yaseen" />'],
    [/<script>try\{if\(localStorage\.getItem\('portfolio-last-seen'\)\)/, '<script>try{if(true)'],
    [
      /<div id="project-detail" class="project-detail hidden" aria-hidden="true"><\/div>/,
      (div) => `${div}
    <noscript>
      <article class="pd-static">
        <h1>Page not found</h1>
        <p>There is no page at this address. The link may be old or mistyped.</p>
        <ul>${projects.map((p) => `<li><a href="${esc(workHref(p.id))}">${esc(p.title)}</a></li>`).join('')}</ul>
        <p><a href="/">Home</a></p>
      </article>
    </noscript>`,
    ],
  ];
  return steps.reduce((html, [what, by]) => {
    if (!what.test(html)) throw new Error(`404.html: nothing in index.html like ${what}`);
    return html.replace(what, by);
  }, withHome(template));
}

/**
 * Refuse to ship a résumé PDF that no longer matches the site's data.
 *
 * public/resume.pdf is printed by scripts/gen-resume.mjs (Vercel's build has
 * no browser to print it), which records in public/resume.meta.json a hash of
 * what it printed. If the data or the résumé's layout has changed since, the
 * build stops; the dev server only warns. (The generator's own dev server
 * skips the check: it is about to print a new one.)
 */
function resumeGuard() {
  let command = 'serve';
  return {
    name: 'resume-guard',
    configResolved(config) {
      command = config.command;
    },
    buildStart() {
      if (process.env.RESUME_GEN || !existsSync(resolve('public/resume.pdf'))) return;
      const metaPath = resolve('public/resume.meta.json');
      const meta = existsSync(metaPath) ? JSON.parse(readFileSync(metaPath, 'utf8')) : {};
      if (meta.inputs === resumeHash(resolve('.'), resumeModel())) return;
      const msg = 'public/resume.pdf no longer matches the site data: run `npm run gen:resume` and commit the new PDF.';
      if (command === 'build') this.error(msg);
      else this.warn(msg);
    },
  };
}

/** Folders of public/ whose links carry a version (vercel.json: browsers keep what is in the first two for a year, the models for a week and more). */
const VERSIONED = ['him', 'outtakes', '3d'];

/** Every folder with files in it (and those inside it) -> a short hash of those files, names and all. */
function folderVersions(dir, at, out = {}) {
  const hash = createHash('sha256');
  let files = 0;
  for (const f of readdirSync(dir, { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1))) {
    if (f.isDirectory()) folderVersions(join(dir, f.name), `${at}/${f.name}`, out);
    else {
      hash.update(`${f.name}\n`).update(readFileSync(join(dir, f.name)));
      files++;
    }
  }
  if (files) out[at] = hash.digest('hex').slice(0, 8);
  return out;
}

/**
 * Versions in the links to files in public/ (why: src/core/asset.js, which
 * puts them in the links scripts make). The ones in the page and in the
 * styles get theirs here. The styles before they are bundled, so that their
 * own hashed name changes too: under the old name a browser would go on using
 * the old links for a year.
 */
function publicVersions() {
  const versions = {};
  const link = new RegExp(`(?<=["'(])/(?:${VERSIONED.join('|')})/[\\w./-]+\\.\\w+(?=["')])`, 'g');
  const withVersions = (text) =>
    text.replace(link, (path) => {
      const v = versions[path.slice(0, path.lastIndexOf('/'))];
      return v ? `${path}?v=${v}` : path;
    });
  return {
    name: 'public-versions',
    enforce: 'pre',
    config(_, { command }) {
      const folders = command === 'build' ? VERSIONED.filter((d) => existsSync(resolve('public', d))) : [];
      for (const d of folders) folderVersions(resolve('public', d), `/${d}`, versions);
      return { define: { __VERSIONS__: JSON.stringify(versions) } };
    },
    transform(code, id) {
      const out = id.endsWith('.css') ? withVersions(code) : code;
      return out === code ? null : { code: out, map: null };
    },
    transformIndexHtml: { order: 'post', handler: withVersions },
  };
}

/** The manifest beside his big files in a folder of public/him/, if it has any there. */
function bigFiles(dir) {
  const path = join(dir, 'manifest.json');
  if (!existsSync(path)) return null;
  const M = JSON.parse(readFileSync(path, 'utf8'));
  const parts = Object.values(M.frames ?? {}).some((f) => f.file) ? filesOf(M) : {};
  return { M, parts: Object.fromEntries(Object.entries(parts).filter(([part]) => existsSync(join(dir, `${part}.bin`)))) };
}

/** Of a big file, the frames of this name, packed as a clip's second is (clip-parts.js). */
function cut(dir, M, part, names) {
  const f = openSync(join(dir, `${part}.bin`), 'r');
  try {
    return Buffer.concat(
      pack(
        names.map((n) => {
          const [at, size] = M.frames[n].file;
          const b = Buffer.alloc(size);
          if (readSync(f, b, 0, size, at) !== size) throw new Error(`${part}.bin ends before ${n}`);
          return b;
        })
      )
    );
  } finally {
    closeSync(f);
  }
}

/**
 * His big files (public/him/<place>/<part>.bin) reach the page in seconds,
 * <part>/p24_00.bin …: what he is first seen in doesn't wait for all of it, and
 * what is near goes before what is far (src/core/line.js). public/ keeps them
 * whole, as the packers write them (scripts/pack_cameo_*.py); the build puts
 * the seconds in their place, and the dev server cuts what is asked for.
 */
function himParts() {
  let base = '';
  return {
    name: 'him-parts',
    configResolved: (config) => void (base = config.publicDir),
    async writeBundle(options) {
      const him = join(base, 'him');
      const out = join(options.dir ?? resolve('dist'), 'him');
      for (const { name } of readdirSync(him, { withFileTypes: true }).filter((d) => d.isDirectory())) {
        const from = join(him, name);
        const big = bigFiles(from);
        for (const [part, files] of Object.entries(big?.parts ?? {})) {
          await mkdir(join(out, name, part), { recursive: true });
          for (const [p, names] of files.entries()) await writeFile(join(out, name, part, partName(p)), cut(from, big.M, part, names));
          await rm(join(out, name, `${part}.bin`), { force: true });
        }
      }
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const [, name, part, p] = /^\/him\/([\w-]+)\/([\w-]+)\/p\d+_(\d+)\.bin(?:\?|$)/.exec(req.url) ?? [];
        const dir = name && join(base, 'him', name);
        if (!dir || !existsSync(join(dir, `${part}.bin`))) return next();
        const { M, parts } = bigFiles(dir);
        const names = parts[part]?.[Number(p)];
        if (!names) return next();
        res.setHeader('Content-Type', 'application/octet-stream');
        res.setHeader('Cache-Control', 'no-cache');
        res.end(cut(dir, M, part, names));
      });
    },
  };
}

export default defineConfig({
  plugins: [projectPages(), workPage(), resumeGuard(), publicVersions(), himParts()],
  define: {
    // Résumé links are hidden until the PDF actually exists (see src/main.js).
    // Read when the dev server or build starts; restart after adding the file.
    __HAS_RESUME__: JSON.stringify(existsSync(resolve('public/resume.pdf'))),
  },
  server: {
    port: Number(process.env.PORT) || 3000,
    host: true,
    allowedHosts: true,
    // (Blender's working files: gigabytes that the page never loads, rewritten while a render runs.)
    watch: { ignored: ['**/build/3d/**', '**/build/review/**'] },
  },
  build: {
    outDir: 'dist',
    // The pictures are already compressed WebP; inlining them as base64
    // would only make them bigger and unfetchable on demand.
    assetsInlineLimit: 4096,
    // The manifest lets scripts/qa check what the entry chunk pulls in.
    manifest: true,
    rollupOptions: {
      // Two pages: the site, and the résumé the PDF is printed from.
      input: {
        main: resolve('index.html'),
        resume: resolve('resume/index.html'),
      },
      output: {
        // three.js in a chunk of its own: only the dioramas import it, lazily,
        // so it must never end up in the entry bundle.
        manualChunks: (id) => (id.includes('node_modules/three/') ? 'three' : undefined),
      },
    },
  },
});
