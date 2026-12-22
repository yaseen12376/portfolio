/**
 * The credits in the footer. Facts only.
 *
 * The hair's line is not decoration: it is CC BY 4.0, which asks for the
 * maker, the work, the licence and that it was changed, wherever he is
 * shown. Everything else borrowed is CC0 (scripts/blender/assets.json).
 * The render time is measured: 259 frames in 32,859 s (the Work act).
 */
const link = (text, href) => ({ text, href });

export const credits = [
  { role: 'Directed by', names: ['Sheik Ahmed Yaseen'] },
  { role: 'Starring', names: ['Sheik Ahmed Yaseen, as himself'] },
  { role: 'Modelled and rigged', names: ['In Blender'] },
  { role: 'Lit and rendered', names: ['In Cycles, on one laptop graphics card'] },
  { role: 'His live face', names: ['In three.js, on WebGPU'] },
  { role: 'Longest scene', names: ['9 hours to render, 11 seconds to watch'] },
  {
    role: 'Hair',
    names: [
      link('Realtime male Fashion Hair collection 07', 'https://sketchfab.com/3d-models/bf63cecf02aa4af7a5768529299c9cca'),
      ' by Vincent Freelance, ',
      link('CC BY 4.0', 'https://creativecommons.org/licenses/by/4.0/'),
      ', restyled',
    ],
  },
  { role: 'Scanned surfaces', names: ['Poly Haven and ambientCG'] },
  { role: 'Page', names: ['GSAP, Lenis and Vite, with Phosphor icons'] },
  { role: 'Lettering', names: ['Big Shoulders Display, Geist and Geist Mono'] },
];
