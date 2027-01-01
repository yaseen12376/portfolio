/**
 * Dev only: the names on a model's plates and nothing else, seen as its poster
 * sees it. scripts/lib/plate-names.mjs lays this over the Cycles still.
 */
import '@fontsource-variable/geist';
import '@fontsource-variable/geist-mono';
import { Scene, WebGLRenderer } from 'three';

import { projects } from '../data/projects.js';
import { CameraRig } from './camera-rig.js';
import { plateNames } from './plate-names.js';

/** @returns {Promise<string | null>} a see-through PNG of w x h, as a data URL */
export async function namesPicture({ id, view, w, h, brief }) {
  const names = await plateNames(id, projects.find((p) => p.scene3d?.id === id)?.scene3d, { brief, anisotropy: 16 });
  if (!names) return null;
  const rig = new CameraRig(view);
  rig.frame(w / h, true);
  const renderer = new WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setSize(w, h, false);
  renderer.setClearColor(0, 0);
  const scene = new Scene();
  scene.add(names);
  renderer.render(scene, rig.camera);
  const url = renderer.domElement.toDataURL('image/png');
  names.dispose();
  renderer.dispose();
  return url;
}
