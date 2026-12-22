/**
 * Can this machine run the live face (face.js)? Kept apart from it so the
 * answer costs no download: face.js pulls in three's WebGPU renderer.
 * The speed trial comes later, in face.js, once he is loaded.
 *
 * ?live=0 never; ?live=1 skips everything but WebGPU itself (testing).
 */
export const liveParam = () => new URLSearchParams(location.search).get('live');

export async function canRunLive({ tier, coarse, motion, wide }) {
  const f = liveParam();
  if (f === '0' || !navigator.gpu) return false;
  if (f !== '1') {
    // Not the tier itself: 'mid' also means a '3g' network estimate, which
    // Chrome reports on good Wi-Fi (device.js). A desktop, a wide screen,
    // and no data saver or truly slow link; the trial judges the GPU.
    if (tier === 'low' || coarse || motion !== 'full' || !wide) return false;
    const conn = navigator.connection || {};
    if (conn.saveData || ['slow-2g', '2g'].includes(conn.effectiveType)) return false;
    if (navigator.deviceMemory && navigator.deviceMemory < 8) return false;
  }
  try {
    const adapter = await navigator.gpu.requestAdapter();
    return !!adapter && !(adapter.info?.isFallbackAdapter || adapter.isFallbackAdapter);
  } catch {
    return false;
  }
}
