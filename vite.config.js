import { defineConfig } from 'vite';
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { workHref } from './src/data/addresses.js';
import { projects, liveMetrics } from './src/data/projects.js';
import { caseCopy } from './src/data/case-copy.js';
import { resumeModel } from './src/resume/content.js';
import { PART, pack, partName } from './src/character/clip-parts.js';
import { packLive, packVersion } from './scripts/lib/live-pack.mjs';
import { resumeHash } from './scripts/lib/resume.mjs';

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

/** Folders of public/ whose links carry a version (vercel.json names them too: browsers keep what is in them for a year). */
const VERSIONED = ['hero', 'about-cameo', 'work-cameo', 'contact-lean', 'shelf-cameo', 'toolkit-cameo', 'experience-cameo', 'case-cameo', 'outtakes', 'tab'];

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
      // (The live face's files are packed: another way of packing is another file.)
      for (const at in versions) if (at.startsWith('/hero/live')) versions[at] += packVersion().slice(0, 4);
      return { define: { __VERSIONS__: JSON.stringify(versions) } };
    },
    transform(code, id) {
      const out = id.endsWith('.css') ? withVersions(code) : code;
      return out === code ? null : { code: out, map: null };
    },
    transformIndexHtml: { order: 'post', handler: withVersions },
  };
}

/**
 * The clips that go to the page a second to a file (src/character/clip-parts.js),
 * and which of their frames stay files of their own as well: the ones he is
 * first seen in (ClipPlayer.poster), one of them also printed (src/ui/print.js).
 */
const CLIPS = {
  'about-cameo': ['think/f_0000.webp', 'easy/f_0000.webp'],
  'work-cameo': ['floor/f_0000.webp'],
  'contact-lean': ['idle/f_0149.webp'],
};

function clipParts() {
  const frames = (dir) => {
    const files = readdirSync(dir).filter((f) => /^f_\d+\.webp$/.test(f)).sort();
    files.forEach((f, i) => {
      if (Number(f.slice(2, -5)) !== i) throw new Error(`${dir}: frame ${i} is missing`);
    });
    return files;
  };
  const part = (dir, p) => pack(frames(dir).slice(p * PART, (p + 1) * PART).map((f) => readFileSync(join(dir, f))));
  return {
    name: 'clip-parts',
    // Packed from public/, where the encoders go on writing frames; their copies in the build go.
    async writeBundle(options) {
      const out = options.dir ?? resolve('dist');
      for (const [act, alone] of Object.entries(CLIPS)) {
        for (const clip of readdirSync(resolve('public', act), { withFileTypes: true }).filter((d) => d.isDirectory())) {
          const [from, to] = [resolve('public', act, clip.name), join(out, act, clip.name)];
          const files = frames(from);
          await mkdir(to, { recursive: true });
          for (let p = 0; p * PART < files.length; p++) await writeFile(join(to, partName(p)), Buffer.concat(part(from, p)));
          await Promise.all(files.filter((f) => !alone.includes(`${clip.name}/${f}`)).map((f) => rm(join(to, f), { force: true })));
        }
      }
    },
    configureServer(server) {
      const link = new RegExp(`^/(${Object.keys(CLIPS).join('|')})/(\\w+)/p${PART}_(\\d+)\\.bin$`);
      server.middlewares.use((req, res, next) => {
        const [, act, clip, p] = link.exec(req.url.split('?')[0]) ?? [];
        if (!act) return next();
        try {
          const file = Buffer.concat(part(resolve('public', act, clip), Number(p)));
          res.setHeader('Content-Type', 'application/octet-stream');
          res.setHeader('Cache-Control', 'no-cache');
          res.end(file);
        } catch (err) {
          next(err);
        }
      });
    },
  };
}

/** What is in public/ but no visitor's page asks for: kept in the repo, left out of the build. */
function leaveOut() {
  return {
    name: 'leave-out',
    async writeBundle(options) {
      const out = options.dir ?? resolve('dist');
      // The heading's motion test, turned down (src/sections/contact-stage.js).
      await rm(join(out, 'contact-stage'), { recursive: true, force: true });
    },
  };
}

/** The live face's files as the page gets them (src/hero-live/packed.js), in place of the ones Blender wrote. */
function livePack() {
  return {
    name: 'live-pack',
    async writeBundle(options) {
      const [from, to] = [resolve('public/hero/live'), join(options.dir ?? resolve('dist'), 'hero/live')];
      if (!existsSync(from)) return;
      const files = await packLive(from);
      await rm(to, { recursive: true, force: true });
      await mkdir(join(to, 'bake'), { recursive: true });
      await Promise.all(files.map(([name, file]) => writeFile(join(to, name), file)));
    },
  };
}

export default defineConfig({
  plugins: [projectPages(), workPage(), resumeGuard(), publicVersions(), clipParts(), leaveOut(), livePack()],
  define: {
    // Résumé links are hidden until the PDF actually exists (see src/main.js).
    // Read when the dev server or build starts; restart after adding the file.
    __HAS_RESUME__: JSON.stringify(existsSync(resolve('public/resume.pdf'))),
  },
  server: {
    port: Number(process.env.PORT) || 3000,
    host: true,
    allowedHosts: true,
  },
  build: {
    outDir: 'dist',
    // The hero frames are already compressed WebP; inlining them as base64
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
