/**
 * The header's Motion switch: full / reduced / off.
 *
 * Markup is in index.html (a button and a native popover holding three real
 * radio buttons), so keyboard, screen-reader and Esc behaviour come from the
 * browser. This file only keeps the radios, the button's icon and its label
 * in step with the level, and places the panel under the button.
 */
import { motionLevel, setMotionLevel, onMotionChange } from '../core/motion-pref.js';
import { icons } from '../core/util.js';

const ICON = { full: icons.waveSine, reduced: icons.waveSine, off: icons.pause };

export function initMotionSwitch() {
  const btn = document.querySelector('#nav-motion');
  const panel = document.querySelector('#motion-panel');
  if (!btn || !panel) return;
  // No popover support (very old browsers): the switch would do nothing, so
  // it isn't offered. The system setting still applies.
  if (!('popover' in HTMLElement.prototype)) {
    btn.hidden = true;
    return;
  }

  const radios = [...panel.querySelectorAll('input[name="motion-level"]')];
  const icon = btn.querySelector('.nav-motion-icon');

  const sync = (level) => {
    radios.forEach((r) => (r.checked = r.value === level));
    icon.innerHTML = ICON[level];
    btn.dataset.level = level;
    btn.setAttribute('aria-label', `Motion settings: ${level}`);
  };
  sync(motionLevel());
  onMotionChange(sync);

  radios.forEach((r) => r.addEventListener('change', () => r.checked && setMotionLevel(r.value)));

  // Under the button, its right edge on the button's, kept on screen.
  panel.addEventListener('beforetoggle', (e) => {
    if (e.newState !== 'open') return;
    const b = btn.getBoundingClientRect();
    panel.style.top = `${Math.round(b.bottom + 10)}px`;
    panel.style.right = `${Math.max(8, Math.round(innerWidth - b.right))}px`;
  });

  // Keyboard users land on the current choice; arrows then move between them.
  panel.addEventListener('toggle', (e) => {
    btn.setAttribute('aria-expanded', String(e.newState === 'open'));
    if (e.newState === 'open') (radios.find((r) => r.checked) ?? radios[0]).focus({ preventScroll: true });
  });

  // The nav slides away on scroll; the panel shouldn't hang there alone.
  addEventListener(
    'scroll',
    () => {
      if (panel.matches(':popover-open')) panel.hidePopover();
    },
    { passive: true }
  );
}
