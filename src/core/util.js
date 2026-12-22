/**
 * Small shared helpers for the string-template renderers.
 */
import arrowUpRight from '@phosphor-icons/core/assets/light/arrow-up-right-light.svg?raw';
import arrowRight from '@phosphor-icons/core/assets/light/arrow-right-light.svg?raw';
import arrowLeft from '@phosphor-icons/core/assets/light/arrow-left-light.svg?raw';
import copy from '@phosphor-icons/core/assets/light/copy-light.svg?raw';
import check from '@phosphor-icons/core/assets/light/check-light.svg?raw';
import lock from '@phosphor-icons/core/assets/light/lock-light.svg?raw';
import download from '@phosphor-icons/core/assets/light/download-light.svg?raw';
import cube from '@phosphor-icons/core/assets/light/cube-light.svg?raw';
import caretDown from '@phosphor-icons/core/assets/light/caret-down-light.svg?raw';
import pencil from '@phosphor-icons/core/assets/light/pencil-simple-light.svg?raw';
import waveSine from '@phosphor-icons/core/assets/light/wave-sine-light.svg?raw';
import pause from '@phosphor-icons/core/assets/light/pause-light.svg?raw';
import play from '@phosphor-icons/core/assets/light/play-light.svg?raw';
import again from '@phosphor-icons/core/assets/light/arrow-counter-clockwise-light.svg?raw';
import x from '@phosphor-icons/core/assets/light/x-light.svg?raw';

/**
 * Escape text for insertion into innerHTML. Every data string goes through
 * this; project copy contains ampersands, apostrophes and the odd angle bracket.
 */
export function esc(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

// Phosphor ships 256-unit SVGs with a fixed fill; normalise them so size and
// colour come from CSS (1em, currentColor) and screen readers skip them.
export const prep = (svg) =>
  svg
    .replace('<svg ', '<svg aria-hidden="true" focusable="false" width="1em" height="1em" ')
    .replace(/fill="#?[0-9a-zA-Z]+"/g, 'fill="currentColor"');

export const icons = {
  arrowUpRight: prep(arrowUpRight),
  arrowRight: prep(arrowRight),
  arrowLeft: prep(arrowLeft),
  copy: prep(copy),
  check: prep(check),
  lock: prep(lock),
  download: prep(download),
  cube: prep(cube),
  caretDown: prep(caretDown),
  pencil: prep(pencil),
  waveSine: prep(waveSine),
  pause: prep(pause),
  play: prep(play),
  again: prep(again),
  x: prep(x),
};

/** Brand marks for the two social links (single-path, from the brands' kits). */
export const brandIcons = {
  github:
    '<svg aria-hidden="true" focusable="false" width="1em" height="1em" viewBox="0 0 24 24" fill="currentColor"><path d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57A12.02 12.02 0 0 0 24 12c0-6.63-5.37-12-12-12z"/></svg>',
  linkedin:
    '<svg aria-hidden="true" focusable="false" width="1em" height="1em" viewBox="0 0 24 24" fill="currentColor"><path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 0 1-2.063-2.065 2.064 2.064 0 1 1 2.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>',
};
