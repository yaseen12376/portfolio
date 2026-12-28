/**
 * The stages' stills, see-through, taken from the live dioramas as they stand
 * there (src/sections/projects.js): what is seen first is what comes to life.
 *
 *   node scripts/stage-stills.mjs [ids...]      public/3d/<id>/stage.webp
 */
import { join } from 'node:path';

import sharp from 'sharp';

import { ROOT } from './lib/blender.mjs';
import { studio } from './lib/jar-film.mjs';

const [W, H] = [1748, 1088]; // (twice the canvas of a stand: src/three/scenes/*-stand.json)
const ids = process.argv.slice(2);

await studio(async (_, bench) => {
  for (const id of ids.length ? ids : ['retail-analytics', 'constructsafe', 'finmind']) {
    const page = await bench(`id=${id}&clear&w=${W}&h=${H}&seed=1`, W, H);
    // (Its people have set off, and nothing is written over them yet.)
    const png = await page.evaluate(() => {
      const { slot, engine } = window.qa;
      slot.setActive(false);
      slot.camera.layers.disable(1);
      if (slot.controller) slot.controller.draw2d = null;
      slot.rig.setHeld(true);
      for (let i = 0; i < 600; i++) slot.rig.update(1 / 60);
      engine.draw(slot);
      return window.qa.png().split(',')[1];
    });
    await page.context().close();
    const file = join(ROOT, 'public', '3d', id, 'stage.webp');
    const { size } = await sharp(Buffer.from(png, 'base64')).webp({ quality: 84, alphaQuality: 100, effort: 6 }).toFile(file);
    console.log(id, Math.round(size / 1024), 'KB');
  }
});
