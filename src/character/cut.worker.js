/** Unpacks pictures and cuts out of them what is asked for: see cut.js. */
const HOW = { premultiplyAlpha: 'premultiply' };

self.onmessage = async ({ data: { id, blob, cuts } }) => {
  try {
    let pics;
    if (!cuts) pics = [await createImageBitmap(blob, HOW)];
    else if (cuts.length === 1) pics = [await createImageBitmap(blob, ...cuts[0], HOW)];
    else {
      const whole = await createImageBitmap(blob, HOW);
      pics = await Promise.all(cuts.map((c) => createImageBitmap(whole, ...c, HOW)));
      whole.close();
    }
    self.postMessage({ id, pics }, pics);
  } catch (e) {
    self.postMessage({ id, error: String(e) });
  }
};
