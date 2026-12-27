/**
 * The credits in the footer. Facts only.
 *
 * The movement's line is not decoration: his movement began as recordings
 * from CMU's motion capture library, which asks to be named. Everything else
 * borrowed is CC0. The render time is measured: the case studies' scene, all
 * eight takes of it.
 */
const link = (text, href) => ({ text, href });

export const credits = [
  { role: 'Directed by', names: ['Sheik Ahmed Yaseen'] },
  { role: 'Starring', names: ['Sheik Ahmed Yaseen, as himself'] },
  { role: 'Modelled and rigged', names: ['In Blender'] },
  { role: 'Lit and rendered', names: ['In Cycles, on one laptop graphics card'] },
  { role: 'Longest scene', names: ['12 hours to render, one minute to watch'] },
  {
    role: 'Movement',
    names: [
      'Posed by hand, over recordings from ',
      link('mocap.cs.cmu.edu', 'http://mocap.cs.cmu.edu/'),
      ' (made with funding from NSF EIA-0196217)',
    ],
  },
  { role: 'Hair', names: ['His own: every strand placed by code'] },
  { role: 'First shapes', names: ['Blender Studio’s human base meshes'] },
  { role: 'Scanned surfaces', names: ['Poly Haven and ambientCG'] },
  { role: 'Page', names: ['GSAP, Lenis and Vite, with Phosphor icons'] },
  { role: 'Lettering', names: ['Big Shoulders Display, Geist and Geist Mono'] },
];
