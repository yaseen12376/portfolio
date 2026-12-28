/**
 * A link to a file in public/, with a version of the folder it is in.
 *
 * Renders are made again under the same names, and a browser keeps the ones
 * it has (vercel.json). Without a version, someone who was here last week
 * gets some frames of the new hero and some of the old one. The build hands
 * over a hash of what is in each such folder (publicVersions, vite.config.js),
 * so a folder that has changed has new links. In development there are none:
 * the dev server has the browser check every file anyway.
 */
const VERSIONS = typeof __VERSIONS__ === 'undefined' ? {} : __VERSIONS__;

export function asset(path) {
  const v = versionOf(path.slice(0, path.lastIndexOf('/')));
  return v ? `${path}?v=${v}` : path;
}

/** That version alone, of a folder ('/3d/finmind'); undefined in development. */
export function versionOf(folder) {
  return VERSIONS[folder];
}
