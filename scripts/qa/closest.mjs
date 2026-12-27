/**
 * What an address that isn't there leads to (src/data/closest.js).
 *   node scripts/qa/closest.mjs
 */
import { closest, readable } from '../../src/data/closest.js';

const WANT = {
  // a slip in a project's address
  '/work/atendance': 'attendance',
  '/work/attendence/': 'attendance',
  '/work/attendance-system': 'attendance',
  '/work/constuctsafe': 'constructsafe',
  '/work/ppe': 'constructsafe',
  '/work/fin-mind': 'finmind',
  '/work/retial-analytics': 'retail-analytics',
  '/work/mission-builder/': 'mission-builder-3d',
  '/work/AirDraw/': 'airdraw',
  '/work/couriers.html': 'courier',
  // or in the one it had before
  '/project/atendance': 'attendance',
  '/project/attendence/': 'attendance',
  '/project/attendance-system': 'attendance',
  '/project/face-recognition-attendance': 'attendance',
  '/project/constuctsafe': 'constructsafe',
  '/project/construct-safe': 'constructsafe',
  '/ppe': 'constructsafe',
  '/project/finmnd': 'finmind',
  '/project/fin-mind': 'finmind',
  '/finmind.html': 'finmind',
  '/project/neernadi': 'neernaadi',
  '/retail': 'retail-analytics',
  '/project/retail_analytics': 'retail-analytics',
  '/project/retial-analytics': 'retail-analytics',
  '/project/mission-builder': 'mission-builder-3d',
  '/missionbuilder3d': 'mission-builder-3d',
  '/project/kpscleano': 'kps-cleano',
  '/project/observe-x': 'observex',
  '/project/airdrow': 'airdraw',
  '/project/AirDraw': 'airdraw',
  '/project/athlete': 'athletevision',
  '/project/indoor': 'indoor-tracking',
  '/project/claims': 'claims-workbench',
  '/project/couriers': 'courier',
  '/deepfake': 'adraf',
  // a place on the page
  '/about-me': 'About',
  '/contcat': 'Contact',
  '/projects': 'All work',
  '/works': 'All work',
  '/my-work': 'All work',
  '/work/about': 'About',
  '/portfolio/': 'All work',
  '/experiance': 'Experience',
  '/skills': 'Toolkit',
  '/cv.pdf': 'Résumé',
  '/r%C3%A9sum%C3%A9': 'Résumé',
  // nothing like anything
  '/': null,
  '/asdfghjkl': null,
  '/project/': null,
  '/project/system': null,
  '/work/system': null,
  '/work/asdfghjkl/': null,
  '/blog': null,
  '/login': null,
  '/wp-admin/setup.php': null,
  '/wp-content/uploads/2024': null,
  '/.env': null,
  '/%': null,
  '/%E0%A4%A': null,
};

let bad = 0;
for (const [path, want] of Object.entries(WANT)) {
  const m = closest(path);
  const got = m?.project?.id ?? m?.name ?? null;
  if (got !== want) bad++;
  console.log(`${got === want ? 'ok  ' : 'FAIL'} ${path} -> ${got}${got === want ? '' : ` (wanted ${want})`}`);
}
const long = readable(`/${'a'.repeat(400)}`);
if (long.length !== 64) bad++, console.log('FAIL a long address is cut', long.length);
if (readable('/%') !== '/%') bad++, console.log('FAIL a stray %');
console.log(bad ? `\n${bad} wrong` : '\nall as wanted');
process.exit(bad ? 1 : 0);
