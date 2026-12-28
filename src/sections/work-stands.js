/**
 * Work's three models on their stands: what is each one's own. The rest they
 * share: the hall and the words (work-layers.js), the brass plates
 * (work-plates.js) and him (work-cameo.js).
 *
 *   stand    how the live model is seen, and where its plates lie on its canvas
 *   him      his pictures over it, and their manifest
 *   floor    their shadow on the hall's floor
 *   counts   what its number says (the live scene's `giant.number`)
 *   moves    the chapters he has a move for, and which
 *   act      the chapter he does his own piece in, and what the button over him says
 *   flipped  it stands at the left of its page: he and the hall are mirrored
 */
import retail from '../three/scenes/retail-stand.json';
import site from '../three/scenes/constructsafe-stand.json';
import mind from '../three/scenes/finmind-stand.json';

/** Where a model is seen as he was drawn; elsewhere it is seen whole, and turns under a finger. */
export const STAND = matchMedia('(min-width: 900px)');

const ALL = {
  'retail-analytics': {
    name: 'work',
    stand: retail,
    him: '/him/work/',
    floor: '/him/work/room/floor.webp',
    counts: 'counted in so far',
    moves: { line: 'door' },
    act: 'line',
    ask: 'Watch him test the counter',
  },
  constructsafe: {
    name: 'site',
    stand: site,
    him: '/him/work-constructsafe/',
    floor: '/him/work-constructsafe/floor.webp',
    counts: 'hard hats missing',
    moves: { ppe: 'door' },
    act: 'ppe',
    ask: 'Watch him hand over a hard hat',
    flipped: true,
    draft: true,
  },
  finmind: {
    name: 'mind',
    stand: mind,
    him: '/him/work-finmind/',
    floor: '/him/work-finmind/floor.webp',
    counts: 'answers checked so far',
    moves: { tools: 'door' },
    act: 'safety',
    ask: 'Watch him try to slip in a made-up figure',
    draft: true,
  },
};

/** The project's stand, or null. (A draft shows on the dev server only.) */
export const standOf = (id) => (ALL[id] && (!ALL[id].draft || import.meta.env.DEV) ? ALL[id] : null);
