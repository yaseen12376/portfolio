/**
 * Hero: pinned frame sequence with a scrubbed text choreography over it.
 *
 * ONE ScrollTrigger owns everything: the pin, the scrub, the timeline and the
 * frame index. An earlier version used two triggers over the same range (one to
 * pin, one for the timeline) with different scrub values, which let the canvas
 * and the text drift apart during fast scrolling. They cannot desync now.
 *
 * The scroll length is owned by ScrollTrigger rather than a CSS height, and
 * `end` is a function (not '+=400%') so it is recomputed on every refresh; a
 * static string is measured once against the initial viewport and goes wrong
 * the moment a mobile URL bar collapses.
 *
 * Note there is deliberately no `height` on #hero in the stylesheet: the pin
 * spacer needs to grow to the full scroll distance, and an explicit height on
 * the section caps it, which drops the next section on top of the pinned hero.
 */
import { gsap, ScrollTrigger, EASE } from '../core/motion.js';
import { emit } from '../core/signals.js';
import { FrameSequence } from '../media/frame-sequence.js';
import { initHeroAlive } from './hero-alive.js';
import { initHeroSeen } from './hero-seen.js';
import { initHeroTrack } from './hero-track.js';
import { scrollTo } from '../core/smooth-scroll.js';

// Pin length as a multiple of viewport height.
//
// This is really a frame-density setting: 180 frames over 4x a 980px viewport
// is ~22px of scroll per frame, which reads as stepped. At 3.2x it is ~17px,
// and the hero also stops feeling like a slog to scroll past.
//
// A phone gets the shortest run. Its first two screens get three quarters of
// the attention a page gets (NN/g), so the hero should not spend them, and the
// mobile sequence still advances only every few pixels of scroll.
const SCROLL_VH = { high: 3.2, mid: 2.5, phone: 1.4 };
const isPhone = () => matchMedia('(max-width: 599.98px)').matches;

export function initHero({ tier, reduced }) {
  const section = document.querySelector('#hero');
  const stage = section?.querySelector('.hero-stage');
  const canvas = document.querySelector('#hero-canvas');
  const poster = section?.querySelector('.hero-poster');
  if (!section || !stage) return null;

  // Low tier and reduced motion never fetch the sequence at all: the poster
  // is the hero, and the copy is simply visible.
  // Hidden, not removed: the Motion switch can bring the sequence back later.
  if (reduced || tier === 'low' || !canvas) {
    if (canvas) canvas.hidden = true;
    gsap.set(poster, { clearProps: 'opacity,visibility' });
    gsap.set(section.querySelectorAll('.reveal-hero'), { clearProps: 'all' });
    const seen = canvas ? initHeroSeen({ section, canvas }) : null;
    return { destroy: () => seen?.dispose() };
  }
  canvas.hidden = false;

  const sequence = new FrameSequence(canvas, { tier });
  let resizeRaf;
  let destroyed = false;
  let alive = null;
  let track = null;

  sequence
    .init()
    .then(() => {
      // init() can resolve after a breakpoint change has already torn this
      // instance down; refreshing then would measure a hero that's gone.
      if (destroyed) return;
      sequence.files.then(() => destroyed || emit('hero:files'));
      gsap.to(poster, { autoAlpha: 0, duration: 0.6, ease: 'none' });
      ScrollTrigger.refresh();
      // He comes alive on the first and last frames (reduced motion and the
      // low tier never get here: they keep the poster).
      alive = initHeroAlive({ sequence, canvas, section, tier });
      // And he's detected: a tracker's box follows him through the scroll.
      track = initHeroTrack({ section, canvas, sequence, getAlive: () => alive });
      if (import.meta.env.DEV) Object.assign(window, { __heroAlive: alive, __heroTrack: track, __heroSeen: seen });
    })
    .catch((err) => console.warn('[hero] sequence failed, keeping poster', err));

  // The blit runs last in the tick, after ScrollTrigger has updated and GSAP has
  // written this frame's transforms, so the composited result is coherent.
  //
  // Named so destroy() can remove it. An anonymous listener here was never
  // removed, so every breakpoint change stacked another blit per frame.
  const draw = () => sequence.draw();
  gsap.ticker.add(draw);

  // Everything that belongs to frame 0 moves and leaves together.
  const frame0 = [
    section.querySelector('.hero-copy'),
    section.querySelector('.hero-meta'),
    section.querySelector('.hero-index'),
  ].filter(Boolean);
  const progress = section.querySelector('.hero-progress');
  const progressBar = progress?.querySelector('i');
  const setProgress = progressBar ? gsap.quickSetter(progressBar, 'scaleX') : null;
  const outro = section.querySelector('.hero-outro');
  const vignette = section.querySelector('.hero-vignette');
  const statements = gsap.utils.toArray('#hero .hero-statement');

  const tl = gsap.timeline({
    scrollTrigger: {
      trigger: section,
      start: 'top top',
      end: () => '+=' + window.innerHeight * (isPhone() ? SCROLL_VH.phone : SCROLL_VH[tier] ?? 4),
      pin: stage,
      pinSpacing: true,
      anticipatePin: 1,
      invalidateOnRefresh: true,
      // This pin inserts ~3x viewport of spacer, so every trigger below it
      // depends on it having been measured first. Without this the nav and
      // stack triggers keep the positions they had before the spacer existed.
      refreshPriority: 1,
      // A little catch-up smoothing on top of Lenis. Not enough to let the
      // canvas visibly lag the copy, which is what a larger value would do.
      scrub: 0.5,
      onUpdate: (self) => {
        sequence.setProgress(self.progress, self.direction);
        setProgress?.(self.progress);
      },
      onLeave: () => sequence.shrink(),
      onLeaveBack: () => sequence.shrink(),
    },
  });

  // 0.05 - 0.28  the copy drifts up with the scroll
  tl.to(frame0, { y: -44, duration: 0.23, ease: 'none' }, 0.05);

  // The progress hairline joins once you have committed to scrolling, and
  // retires before the handoff so it doesn't follow you into the next section.
  tl.fromTo(progress, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.04 }, 0.06)
    .to(progress, { autoAlpha: 0, duration: 0.04 }, 0.9);

  // Blur is the costliest thing to animate, worst on a phone's GPU: there the
  // copy and statements fade and move without it.
  const soft = isPhone() ? () => ({}) : (px) => ({ filter: `blur(${px}px)` });

  // 0.28 - 0.40  copy exits on blur
  tl.to(frame0, { yPercent: -14, autoAlpha: 0, ...soft(9), duration: 0.12, ease: EASE.in, stagger: 0.015 }, 0.28);

  // (He is "detected" all the way through now: hero-track.js follows him
  // with a tracker's box instead of brackets that flashed mid-sequence.)

  // 0.44 - 0.70  two statements carry the middle of the sequence
  statements.forEach((el, i) => {
    const at = 0.44 + i * 0.14;
    tl.fromTo(
      el,
      { autoAlpha: 0, y: 26, ...soft(8) },
      { autoAlpha: 1, y: 0, ...soft(0), duration: 0.05, ease: EASE.out },
      at
    ).to(el, { autoAlpha: 0, y: -22, ...soft(8), duration: 0.04, ease: EASE.in }, at + 0.09);
  });

  // 0.68 - 0.96  slow push in, vignette closes, handoff title arrives
  tl.to(canvas, { scale: 1.05, duration: 0.26, ease: 'none' }, 0.68)
    .to(vignette, { opacity: 0.6, duration: 0.26, ease: 'none' }, 0.68)
    .fromTo(outro, { autoAlpha: 0, y: 44 }, { autoAlpha: 1, y: 0, duration: 0.08 }, 0.8)
    .to(outro, { autoAlpha: 0, y: -30, duration: 0.05 }, 0.95);

  // The hidden view of him: what a detector sees (hero-seen.js).
  const seen = initHeroSeen({
    section,
    canvas,
    getAlive: () => alive,
    getTrack: () => track,
    // The nearer of his two frames: the top, or the end of the pinned run.
    toStop: () => {
      const st = tl.scrollTrigger;
      scrollTo(scrollY > (st.start + st.end) / 2 ? Math.round(st.end) : 0);
    },
  });

  // Width-only resize handling. Height-only changes are the mobile URL bar and
  // must not trigger a refresh, or sections jump on every scroll reversal.
  let lastWidth = window.innerWidth;
  const onResize = () => {
    cancelAnimationFrame(resizeRaf);
    resizeRaf = requestAnimationFrame(() => {
      sequence.resize();
      if (Math.abs(window.innerWidth - lastWidth) > 40) {
        lastWidth = window.innerWidth;
        ScrollTrigger.refresh();
      }
    });
  };
  window.addEventListener('resize', onResize);

  return {
    sequence,
    destroy() {
      destroyed = true;
      seen.dispose();
      alive?.dispose();
      track?.dispose();
      gsap.ticker.remove(draw);
      window.removeEventListener('resize', onResize);
      tl.scrollTrigger?.kill();
      tl.kill();
      sequence.dispose();
      // The poster faded out when the frames arrived; whatever runs next
      // (reduced motion, another breakpoint) starts from it again.
      gsap.killTweensOf(poster);
      gsap.set(poster, { clearProps: 'opacity,visibility' });
    },
  };
}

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
