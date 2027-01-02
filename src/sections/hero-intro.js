import { gsap, EASE } from '../core/motion.js';

/** Entrance animation for the hero copy, played once on load. */
export function playHeroIntro({ reduced }) {
  const lines = gsap.utils.toArray('#hero .hero-name-line');
  const items = gsap.utils.toArray('#hero .reveal-hero');
  if (reduced) {
    gsap.set([...lines, ...items], { clearProps: 'all', autoAlpha: 1, y: 0 });
    document.documentElement.classList.add('intro-done');
    return;
  }
  // fromTo, not from: the .js CSS guard pre-hides these, and gsap.from() would
  // read that hidden state as the animation's END value.
  //
  // No clearProps either, for the same reason: clearing the inline transform
  // would hand control back to the CSS guard and snap the name off-screen
  // again. The guard is switched off with .intro-done once we're done.
  const tl = gsap.timeline({
    delay: 0.15,
    onComplete: () => document.documentElement.classList.add('intro-done'),
  });
  // `y: 0` is not redundant: GSAP parses the CSS translateY(110%) guard into an
  // internal pixel `y`, and animating only yPercent would leave that offset
  // behind for good.
  tl.fromTo(
    lines,
    { yPercent: 115, y: 0 },
    { yPercent: 0, y: 0, duration: 1.05, ease: EASE.expo, stagger: 0.08 },
    0
  ).fromTo(
    items,
    { autoAlpha: 0, y: 26 },
    { autoAlpha: 1, y: 0, duration: 0.8, ease: EASE.out, stagger: 0.07 },
    0.25
  );
  return tl;
}
