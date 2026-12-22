/**
 * A scene's pictures, on the graphics card without the page standing still.
 *
 * three's TextureLoader goes through an <img>, which the browser unpacks on
 * the page's own thread the moment it is handed over: a project's baked light
 * is 4096 x 4096, 64 MB unpacked, and each was a freeze in the middle of a
 * scroll. An <img> that isn't on the page is also the last thing a browser
 * fetches, behind every frame of the character. So the file is fetched as
 * data, unpacked off the thread (createImageBitmap), and handed over some
 * rows a frame. What arrives on the card is the same.
 */
import { NoColorSpace, SRGBColorSpace, Texture, TextureLoader } from 'three';

import { nextFrame } from './pace.js';

/** Pixels handed over in one frame: 4 MB. */
const A_FRAME = 2 ** 20;
/** The file's own values, as three asks of an <img>. */
const AS_IS = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' };

/** Where three's own GLTFLoader trusts createImageBitmap with that: not in Safari before 17, nor Firefox before 98. */
const UNPACKS = (() => {
  if (typeof createImageBitmap !== 'function') return false;
  const ua = navigator.userAgent;
  const version = (re) => Number(re.exec(ua)?.[1] ?? 0);
  if (/^((?!chrome|android).)*safari/i.test(ua)) return version(/Version\/(\d+)/) >= 17;
  return !/Firefox\//.test(ua) || version(/Firefox\/(\d+)/) >= 98;
})();
const images = new TextureLoader();

/** A picture file as a texture. flipY: its first row at the top (v = 1), three's own way; glTF's is the other. */
export async function loadTexture(url, { srgb = false, flipY = false, signal } = {}) {
  let t;
  if (UNPACKS) {
    const r = await fetch(url, { signal });
    if (!r.ok) throw new Error(`${url}: ${r.status}`);
    t = new Texture(await createImageBitmap(await r.blob(), { ...AS_IS, ...(flipY && { imageOrientation: 'flipY' }) }));
    t.flipY = false; // unpacked the right way up already
    // On the card, the copy here goes. (A lost context loads its scene again from the files: slot.js.)
    t.onUpdate = () => t.source.dataReady && t.image.close();
    t.needsUpdate = true;
  } else {
    t = await images.loadAsync(url);
    t.flipY = flipY;
  }
  t.colorSpace = srgb ? SRGBColorSpace : NoColorSpace;
  return t;
}

/**
 * Hand textures to the graphics card, A_FRAME pixels a frame at most: small
 * ones several at a time, a big one by its rows. All that three takes from a
 * texture when it uploads (its wrapping, its anisotropy) must be set by now.
 */
export async function handOver(renderer, textures, signal) {
  const gl = renderer.getContext();
  const { state, properties } = renderer;
  let room = 0;
  const wait = async (pixels) => {
    if (room < pixels) {
      await nextFrame();
      room = A_FRAME;
    }
    room -= pixels;
    return !signal?.aborted; // (its scene is gone, and the texture with it)
  };
  for (const t of textures) {
    const { image } = t;
    const { width, height } = image;
    if (!(await wait(Math.min(A_FRAME, width * height)))) return;
    if (!UNPACKS || width * height <= A_FRAME) {
      renderer.initTexture(t);
      continue;
    }
    // Its place first, empty; then its rows; its smaller copies once the last are in.
    // (three's copyTextureToTexture would do, but it asks the card what is set
    // before the first, and waits for the answer behind all that is queued.)
    t.source.dataReady = false;
    renderer.initTexture(t);
    const rows = Math.floor(A_FRAME / width);
    for (let y = 0; y < height; y += rows) {
      if (!(await wait(A_FRAME))) return;
      state.bindTexture(gl.TEXTURE_2D, properties.get(t).__webglTexture);
      state.pixelStorei(gl.UNPACK_SKIP_ROWS, y);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, y, width, Math.min(rows, height - y), gl.RGBA, gl.UNSIGNED_BYTE, image);
      state.pixelStorei(gl.UNPACK_SKIP_ROWS, 0);
    }
    if (t.generateMipmaps) gl.generateMipmap(gl.TEXTURE_2D);
    state.unbindTexture();
    t.source.dataReady = true;
    image.close();
  }
}
