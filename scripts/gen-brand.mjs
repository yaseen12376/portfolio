/**
 * Generate brand assets: the favicons and robots.txt.
 * (The picture a shared link shows is the Hero itself: scripts/make-share-card.mjs.)
 *
 * Run: npm run gen:brand
 */
import sharp from 'sharp';
import { mkdir, writeFile } from 'node:fs/promises';

const OUT = 'public';
const TEAL = '#06d6a0';
const PURPLE = '#a78bfa';
const BG = '#070709';

/** Monogram mark, used for every favicon size and as an inline SVG favicon. */
const mark = (size = 512) => {
  const r = Math.round(size * 0.22);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 512 512">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="${PURPLE}"/>
      <stop offset="100%" stop-color="${TEAL}"/>
    </linearGradient>
  </defs>
  <rect width="512" height="512" rx="${(r / size) * 512}" fill="${BG}"/>
  <rect x="8" y="8" width="496" height="496" rx="${(r / size) * 512 - 6}" fill="none" stroke="url(#g)" stroke-width="10" opacity="0.5"/>
  <text x="50%" y="52%" text-anchor="middle" dominant-baseline="central"
        font-family="'Space Grotesk',system-ui,sans-serif" font-size="188" font-weight="700"
        letter-spacing="-6" fill="url(#g)">SAY</text>
  <circle cx="404" cy="352" r="18" fill="${TEAL}"/>
</svg>`;
};


async function main() {
  await mkdir(OUT, { recursive: true });

  await writeFile(`${OUT}/favicon.svg`, mark());
  const png = (n) => sharp(Buffer.from(mark())).resize(n, n).png().toFile(`${OUT}/favicon-${n}.png`);
  await Promise.all([png(32), png(180), png(512)]);
  console.log('  favicon.svg + 32/180/512 png');

  await writeFile(
    `${OUT}/robots.txt`,
    'User-agent: *\nAllow: /\n\nSitemap: https://portfolio-nu-swart-gv2up4w1vw.vercel.app/sitemap.xml\n'
  );
  console.log('  robots.txt');
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
