/**
 * The names on a model's brass plates, for its posters: drawn by the page's
 * own code (src/three/plate-names.js) through the posters' own camera, on
 * nothing, to be laid over the Cycles still.
 */
import { studio } from './jar-film.mjs';

/**
 * @param {string} id
 * @param {object} view  scene.json's
 * @param {{ w: number, h: number, brief: boolean }[]} sizes
 * @returns {Promise<(Buffer | null)[]>} a PNG for each, or null for a model without plates
 */
export function platePictures(id, view, sizes) {
  return studio(async (_, __, blank) => {
    const page = await blank();
    const urls = await page.evaluate(
      async ({ id, view, sizes }) => {
        const { namesPicture } = await import('/src/three/plate-names.qa.js');
        const out = [];
        for (const s of sizes) out.push(await namesPicture({ id, view, ...s }));
        return out;
      },
      { id, view, sizes }
    );
    return urls.map((u) => u && Buffer.from(u.split(',')[1], 'base64'));
  });
}
