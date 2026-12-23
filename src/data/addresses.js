/**
 * The addresses of the case studies: /work/<id>/, a page of its own for each
 * (vite.config.js writes them; on the page they open without a reload,
 * src/sections/project-detail.js).
 *
 * Until December 2026 they were /project/<id>/, and #/project/<id> on the page
 * itself. Those were shared, indexed and printed on the résumé, so they are
 * understood for good: the host sends the first on (vercel.json), the page
 * reads both.
 */
const OLD = '#/project/';
const PAGE = /^\/(work|project)\/([^/]+)(?:\/(?:index\.html)?)?$/;

/** Names a project went by before: an old address may still use them (vercel.json has them too). */
export const ONCE = new Map([['ppe', 'constructsafe']]);

/** A case study's address. */
export const workHref = (id) => `/work/${id}/`;

/** The id in /work/<id>/, or null. */
export const workId = (path) => {
  const [, at, id] = PAGE.exec(path) ?? [];
  return at === 'work' ? plain(id) : null;
};

/** As it was written, without its %s. (A stray % is no reason to fail.) */
function plain(s) {
  try {
    return decodeURIComponent(s);
  } catch {
    return s;
  }
}

/**
 * The case study an address asks for, whether or not there is one:
 * { id, path }, the path as it was asked for; or null.
 */
export function caseAsked({ pathname, hash }) {
  // The hash first: /project/one/#/project/another was the other, opened from the one.
  const old = hash.startsWith(OLD) ? plain(hash.slice(OLD.length)) : null;
  const [, at, name] = PAGE.exec(pathname) ?? [];
  if (old === null && !name) return null;
  const id = old === null ? plain(name) : old.replace(/\/$/, '');
  return {
    id: old === null && at === 'work' ? id : (ONCE.get(id) ?? id),
    path: old === null ? pathname : `/project/${old}`,
  };
}
