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

import { moving, nextFrame, rest } from './pace.js';

/** Pixels handed over in one frame: 4 MB. */
const A_FRAME = 2 ** 20;
/** Frames' worth that may still be on their way when the next goes: Chrome holds 16 MB, then the page stands and waits. */
const AHEAD = 2;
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
    const file = await r.blob();
    await rest(); // (the threads that unpack it have the hero's frames to do while the page moves)
    if (signal?.aborted) throw new DOMException('aborted', 'AbortError');
    t = new Texture(await createImageBitmap(file, { ...AS_IS, ...(flipY && { imageOrientation: 'flipY' }) }));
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

let room = 0;
let line = Promise.resolve();
const onTheWay = [];

/** The next frame in which the card can take more and the page rests: the card falls behind, the page doesn't. */
async function nextRoom(gl) {
  const mark = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
  if (mark) onTheWay.push(mark); // (none from a lost context)
  gl.flush();
  const late = performance.now() + 1000; // (then all the same, should a browser never say)
  do {
    await nextFrame();
    while (onTheWay.length && gl.getSyncParameter(onTheWay[0], gl.SYNC_STATUS) !== gl.UNSIGNALED) gl.deleteSync(onTheWay.shift());
  } while (onTheWay.length > AHEAD && performance.now() < late);
  await rest();
  room = A_FRAME;
}

/**
 * Hand textures to the graphics card, A_FRAME pixels a frame at most: small
 * ones several at a time, a big one by its rows. All that three takes from a
 * texture when it uploads (its wrapping, its anisotropy) must be set by now.
 *
 * One texture at a time, whichever scenes they are for: with its first rows a
 * big one gets its memory, cleared, which takes the browser 35 ms and more in
 * one go. Were scenes to take turns by the row, those would come one on another.
 */
export async function handOver(renderer, textures, signal) {
  for (const t of textures) {
    const mine = line.then(() => hand(renderer, t, signal));
    line = mine.catch(() => {});
    await mine;
  }
}

async function hand(renderer, t, signal) {
  const gl = renderer.getContext();
  const { state, properties } = renderer;
  const { image } = t;
  const { width, height } = image;
  const wait = async (pixels) => {
    if (signal?.aborted) return false; // (its scene is gone, and the texture with it)
    if (room < pixels || moving()) await nextRoom(gl);
    room -= pixels;
    return !signal?.aborted;
  };
  if (!(await wait(Math.min(A_FRAME, width * height)))) return;
  if (!UNPACKS || width * height <= A_FRAME) return void renderer.initTexture(t);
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
