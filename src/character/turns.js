/**
 * There is one of him. The Toolkit and the Experience are close enough on the
 * page for both lines to be on the screen, so the one he isn't needed at lets
 * him go: he walks off the right edge there, and comes in by it here.
 *
 * Experience decides whose turn it is (it knows both lines); each says
 * whether he can be seen there, and neither brings him in before the other
 * has seen him off.
 */
const seen = new Set();

export const turn = {
  /** 'toolkit' | 'experience' */
  at: 'toolkit',
  /** Is a tool being pointed at? Then he stays with it. */
  busy: false,
  /** Say whether he can be seen there now. */
  seen(place, yes) {
    yes ? seen.add(place) : seen.delete(place);
  },
  /** May he come in there? */
  free(place) {
    return this.at === place && ![...seen].some((p) => p !== place);
  },
};
