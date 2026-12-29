/**
 * The hall's lights come up as someone gets there: once for every wall, from
 * the left to the right. The wall is never dark for want of a picture: it
 * waits, dimmed, till it is in view and its picture is there.
 *
 * Nothing of the pictures is touched. A shadow lies over the wall and slides
 * off it (a transform alone, which costs no drawing while the page scrolls),
 * and is gone for good. He and the words stand in front of it.
 */
import '../styles/hall-dawn.css';

const SEEN = 0.6; // from this much of it in view (or of the window filled by it): earlier, it is over before anyone is there

export function dawn(hall) {
  if (!hall || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const night = document.createElement('i');
  night.className = 'dawn';
  night.append(document.createElement('b'));
  hall.append(night);
  const io = new IntersectionObserver(async (es) => {
    const e = es.at(-1); // (several come at once when the page is busy: how it is now)
    if (!e.isIntersecting || Math.max(e.intersectionRatio, e.intersectionRect.height / innerHeight) < SEEN) return;
    io.disconnect();
    const wall = hall.querySelector('img');
    if (wall && !(wall.complete && wall.naturalWidth)) await new Promise((r) => ['load', 'error'].forEach((k) => wall.addEventListener(k, r, { once: true })));
    night.classList.add('is-over');
    // (Hidden just then, nothing slides, and nothing says that it is over.)
    await Promise.allSettled(night.firstChild.getAnimations().map((a) => a.finished));
    night.remove();
  }, { threshold: Array.from({ length: 21 }, (_, k) => k / 20) });
  io.observe(hall);
}
