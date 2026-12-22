/** A word for whoever opens the console, and hire(), which does what it says. */
import { scrollTo } from '../core/smooth-scroll.js';
import { profile } from '../data/profile.js';

export function initConsoleHello() {
  const big = 'font: 700 15px system-ui; color: #a78bfa';
  const small = 'font: 13px/1.6 system-ui; color: inherit';
  const code = 'font: 600 13px ui-monospace, monospace; color: #a78bfa';
  console.log(
    '%cHello. You read consoles too.\n%cThe store on this page is a live simulation, and I was rendered one frame at a time.\nType %chire()%c to get in touch, or %cyaseen%c on the page itself to see me the way a detector does.',
    big,
    small,
    code,
    small,
    code,
    small
  );
  window.hire = () => {
    scrollTo('#contact');
    document.querySelector('#contact-form [name="name"]')?.focus({ preventScroll: true });
    return `Good choice. The form is on screen, or write to ${profile.email}.`;
  };
}
