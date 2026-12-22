# Premium Motion Systems and Contextual Micro-interactions (2024–2026), for a Vite + vanilla JS + GSAP 3.15 + Lenis + three.js r186 portfolio

Research date: 12 December 2026. Browser-support facts are dated; several changed in Oct–Dec 2026, so re-check them before shipping.

## 1. What makes motion feel "premium"? Easing, durations, choreography, motion tokens and site-wide consistency

### Takeaway
"Premium" motion comes from a small, consistent token set rather than from ad-hoc values. That means a few durations, which every system surveyed keeps in roughly the 50–1000 ms band, and a few curves, mostly fast-out/decelerate for entrances and accelerate for exits. Motion should be brief, purposeful, interruptible and scaled to distance. Use it sparingly on high-frequency interactions and save the expressive, playful moves for rare, important moments.

### Cited Findings
**Duration and easing tokens from major design systems**
- **IBM Carbon durations.** `duration-fast-01` 70 ms (button/toggle), `fast-02` 110 ms (fade), `moderate-01` 150 ms (small expansion, short moves), `moderate-02` 240 ms (expansion, toast), `slow-01` 400 ms (large expansion), `slow-02` 700 ms (background dimming). — [Carbon Motion](https://carbondesignsystem.com/elements/motion/overview/)
- **IBM Carbon curves.** Carbon defines two styles. "Productive" is for task focus: standard `cubic-bezier(0.2, 0, 0.38, 0.9)`, entrance `(0, 0, 0.38, 0.9)`, exit `(0.2, 0, 1, 0.9)`. "Expressive" is for important moments: standard `(0.4, 0.14, 0.3, 1)`, entrance `(0, 0, 0.3, 1)`, exit `(0.4, 0.14, 1, 1)`. — [Carbon Motion](https://carbondesignsystem.com/elements/motion/overview/)
- **IBM Carbon guidance.** "Reserve expressive motion for occasional, important moments." Duration scales non-linearly with distance or size change. The checklist says micro-interactions should use ease-out on user input and "fall within a static duration ranging from 90–120 ms". That range conflicts slightly with Carbon's own 70 ms and 150 ms tokens. Elements that stay nearby and can be recalled, such as side panels, use standard easing rather than exit easing. — [Carbon Motion](https://carbondesignsystem.com/elements/motion/overview/)
- **Material 3 curves (Android reference implementation).**
  - Standard `(0.2, 0, 0, 1)`, standard-decelerate `(0, 0, 0, 1)`, standard-accelerate `(0.3, 0, 1, 1)`.
  - Emphasized-decelerate `(0.05, 0.7, 0.1, 1)`, emphasized-accelerate `(0.3, 0, 0.8, 0.15)`.
  - "Emphasized" itself is a two-segment path, not one cubic-bezier: `M 0,0 C 0.05,0 0.133333,0.06 0.166666,0.4 C 0.208333,0.82 0.25,1 1,1`.
  - Source: [material-components-android Motion.md](https://github.com/material-components/material-components-android/blob/master/docs/theming/Motion.md)
- **Material 3 durations.** Short1–4 = 50/100/150/200 ms; Medium1–4 = 250/300/350/400; Long1–4 = 450/500/550/600; ExtraLong1–4 = 700/800/900/1000. Longer durations suit larger areas of movement. — [material-components-android Motion.md](https://github.com/material-components/material-components-android/blob/master/docs/theming/Motion.md)
- **Microsoft Fluent tokens.**
  - Durations: ultraFast 50, faster 100, fast 150, normal 200, gentle 250, slow 300, slower 400, ultraSlow 500 ms. — [Fluent UI durations.ts](https://github.com/microsoft/fluentui/blob/master/packages/tokens/src/global/durations.ts)
  - Curves: decelerateMax `(0.1,0.9,0.2,1)`, decelerateMid `(0,0,0,1)`, decelerateMin `(0.33,0,0.1,1)`, accelerateMax `(0.9,0.1,1,0.2)`, accelerateMid `(1,0,1,1)`, accelerateMin `(0.8,0,0.78,1)`, easyEase `(0.33,0,0.67,1)`, easyEaseMax `(0.8,0,0.2,1)`, linear. — [Fluent UI curves.ts](https://github.com/microsoft/fluentui/blob/master/packages/tokens/src/global/curves.ts)

**Principles: Apple and practitioner essays**
- **Apple HIG on purpose:** "Add motion purposefully, supporting the experience without overshadowing it." "Don't add motion for the sake of adding motion. Gratuitous or excessive animation can distract people and may make them feel disconnected or physically uncomfortable." — [Apple HIG Motion](https://developer.apple.com/design/human-interface-guidelines/motion)
- **Apple HIG on brevity, frequency and interruption:** "Aim for brevity and precision in feedback animations." "In apps, generally avoid adding motion to UI interactions that occur frequently." "Let people cancel motion… don't make people wait for an animation to complete before they can do anything." — [Apple HIG Motion](https://developer.apple.com/design/human-interface-guidelines/motion)
- **Apple HIG on optional motion and frame rate.** Make motion optional and never the only channel for important information; supplement it with haptics or audio. For games, "maintaining a consistent frame rate of 30 to 60 fps typically results in a smooth, visually appealing experience." — [Apple HIG Motion](https://developer.apple.com/design/human-interface-guidelines/motion)
- **Emil Kowalski.** UI animations "should also usually be shorter than 300ms". Use `ease-out` for snappy UI, since it "starts fast and slows down at the end". Don't animate keyboard-initiated actions, which may repeat "hundreds of times a day". Animations must be interruptible. Animate only `transform`/`opacity`. Respect `prefers-reduced-motion`, e.g. by swapping a bounce for a fade. — [Emil Kowalski, "Great animations"](https://emilkowal.ski/ui/great-animations)
- **Rauno Freiberg, "Invisible Details of Interaction Design"**
  - Interruptibility: an animation you must wait through "would feel broken".
  - Spatial consistency: motion should show where content comes from. Dynamic Island apps launch from their icon.
  - Frequency: command menus are used "hundreds of times a day", so drop animation there. macOS context menus appear instantly but fade out on dismiss.
  - Responsiveness: apply the user's input immediately, e.g. the pinch scale delta, and animate only after a threshold.
  - Fidgetability: playful repeatable interactions, such as the AirPods case, add satisfaction.
  - Kinetic physics: gestures keep their momentum, and "lighter" objects bounce less.
  - Source: [rauno.me](https://rauno.me/craft/interaction-design)

**Classic animation principles ("Pixar-like fun")**
- **Origin.** The 12 classic principles come from Johnston and Thomas's *The Illusion of Life* (1981). — [IxDF](https://ixdf.org/literature/article/ui-animation-how-to-apply-disney-s-12-principles-of-animation-to-ui-design)
- **In UI.** A button's pressed state is a "squash". Squash/stretch should preserve volume: stretching thins and squashing widens. Anticipation signals the next action and its direction. — [IxDF](https://ixdf.org/literature/article/ui-animation-how-to-apply-disney-s-12-principles-of-animation-to-ui-design)
- **IBM's caution.** IBM's design language advises "precision and accuracy" over cartoonish playfulness. — [IBM Design Language, classic principles](https://www.ibm.com/design/language/animation/classic-principles)

**Choreography and reversal**
- **Exits differ from entrances (GSAP 3.15 `easeReverse`).** It gives the backward playhead its own ease. GSAP's suggested snappier close is `isOpen ? tl.timeScale(1).play() : tl.timeScale(1.5).reverse()`. — [GSAP 3.15 release](https://gsap.com/blog/3-15/)
- **Codrops lesson.** A reverse that reuses the open ease "can feel sluggish". Keep speed (`timeScale`) and character (`easeReverse`) as separate controls, and support mid-animation interruption. — [Codrops, A Playful Clip Menu with GSAP's easeReverse (22 Apr 2026)](https://tympanus.net/codrops/2026/04/22/a-playful-clip-menu-with-gsaps-easereverse/)

### Inferences
**A consolidated token scale (synthesis of Carbon, M3 and Fluent)**
- **Durations:**
  - `instant` 0 for keyboard and high-frequency actions.
  - `micro` 100–150 ms for hover, press and toggle.
  - `short` 200–250 ms for tooltips, chips and inline validation.
  - `medium` 300–400 ms for cards, menus and modals.
  - `long` 500–700 ms for section reveals and hero choreography.
  - `xl` 800–1000 ms only for one-off "moments": the hero intro, the contact-success celebration, a page transition with a WebGL morph.
- **Curves:**
  - Entrances: decelerate. Candidates are M3 emphasized-decelerate `(0.05,0.7,0.1,1)`, Fluent decelerateMax `(0.1,0.9,0.2,1)` or GSAP `expo.out` / `power3.out`.
  - Exits: accelerate. Candidates are `(0.3,0,0.8,0.15)` or GSAP `power2.in`. Make exits about 20–35% shorter.
  - State changes in place: standard `(0.2,0,0,1)`.

**Implementation as a single `motion.js` module**
- Write the tokens to CSS custom properties, register them in GSAP, and import them everywhere so nothing uses literal numbers:
  ```js
  // src/motion/tokens.js
  import { gsap } from 'gsap';
  import { CustomEase } from 'gsap/CustomEase';
  gsap.registerPlugin(CustomEase);

  export const DUR = { micro: 0.12, short: 0.22, medium: 0.36, long: 0.6, xl: 0.9 };
  export const EASE = {
    enter:    CustomEase.create('enter',    '0.05,0.7,0.1,1'),   // M3 emphasized-decelerate
    exit:     CustomEase.create('exit',     '0.3,0,0.8,0.15'),   // M3 emphasized-accelerate
    standard: CustomEase.create('standard', '0.2,0,0,1'),        // M3 standard
    playful:  'back.out(1.7)',                                     // "Pixar" overshoot; rare
  };
  gsap.defaults({ duration: DUR.medium, ease: EASE.standard });

  // Mirror to CSS so CSS transitions and GSAP agree
  const root = document.documentElement.style;
  root.setProperty('--ease-enter', 'cubic-bezier(0.05,0.7,0.1,1)');
  root.setProperty('--ease-exit',  'cubic-bezier(0.3,0,0.8,0.15)');
  root.setProperty('--ease-standard', 'cubic-bezier(0.2,0,0,1)');
  Object.entries(DUR).forEach(([k, v]) => root.setProperty(`--dur-${k}`, `${v * 1000}ms`));
  ```
- **Tone, "premium with Pixar-like fun":** use the "productive vs expressive" split from Carbon.
  - Productive (calm, fast, no overshoot): nav, résumé download, form fields, toolkit filters.
  - Expressive (overshoot, squash and stretch, anticipation): the hero character, project-card "pick-up", contact success, easter eggs.
  - This keeps the site from reading as "a cartoon" (IBM's caution) while still letting the character's personality show.

**Choreography rules for consistency**
1. One "lead" element moves first; supporting elements follow with a 40–80 ms stagger. Cap total stagger time at about 400 ms so long lists don't drag.
2. Motion originates from the trigger: menus grow from their button, case studies expand from the clicked card (Rauno's spatial consistency).
3. Every toggleable timeline gets `easeReverse` plus `timeScale(1.3–1.6)` on close.

### Gaps
- I could not open the official m3.material.io pages (JS-rendered). The **M3 Expressive** spring tokens come from the Android components doc, which doesn't use the "Expressive" label, and from third-party Flutter packages that disagree. One gives expressive default-spatial stiffness 380 / damping 0.8 ([m3e_slider](https://pub.dev/documentation/m3e_slider/0.0.2/common_m3e_common/M3EMotion-class.html)); another gives 380 / 0.73 ([material_expressive](https://pub.dev/documentation/material_expressive/0.8.0/)). Treat these as unverified.
- No first-party, published motion specs were found for Linear, Stripe or Vercel marketing pages. The closest sourced proxies are practitioner essays (Kowalski, Freiberg).
- Apple's HIG Motion page does not name "Reduce Motion" directly. It links to general accessibility guidance.

## 2. Springs vs tweens: spring physics on the web and when each feels better

### Takeaway
Springs are defined by physics (stiffness, damping, mass, velocity) rather than by a duration. They preserve momentum when interrupted and feel organic for spatial motion: position, scale, rotation, cursor-followers, drag-release. Tweens with cubic-bezier curves remain better for opacity and color, for timeline choreography and scrubbing, and for anything that must finish at a known time. M3 encodes exactly this split: "spatial" springs may overshoot, "effects" springs (color/opacity) use damping 1 and never overshoot.

### Cited Findings
**Material 3 spring tokens (damping ratio / stiffness)**

| Token | Damping ratio | Stiffness |
|---|---|---|
| FastSpatial | 0.9 | 1400 |
| DefaultSpatial | 0.9 | 700 |
| SlowSpatial | 0.9 | 300 |
| FastEffects | 1 | 3800 |
| DefaultEffects | 1 | 1600 |
| SlowEffects | 1 | 800 |

- Source: [material-components-android Motion.md](https://github.com/material-components/material-components-android/blob/master/docs/theming/Motion.md)
- **How M3 assigns springs.** Pick the speed by size: small components get fast, full-screen gets slow. Use spatial springs for position and effects springs for color/opacity, "since those shouldn't overshoot". Use one spring per property, e.g. a fast spatial spring for a button's shape plus a fast effects spring for its color. — [material-components-android Motion.md](https://github.com/material-components/material-components-android/blob/master/docs/theming/Motion.md)

**Josh W. Comeau on spring physics**
- **Parameters.** Springs are modeled with mass, tension/stiffness ("snappy, bouncy" when high) and friction/damping (high gives smooth "molasses" motion). His sandbox defaults are mass 1.75, tension 200, friction 12. — [Josh W. Comeau, A Friendly Introduction to Spring Physics](https://www.joshwcomeau.com/animation/a-friendly-introduction-to-spring-physics/)
- **Where he uses them.** He reserves springs for motion and does not use them for color or opacity. Springs need JavaScript, so main-thread jank is a risk. Outside Safari, the CSS `linear()` timing function can approximate spring motion. — [Josh W. Comeau](https://www.joshwcomeau.com/animation/a-friendly-introduction-to-spring-physics/)

**Motion (motion.dev) springs in vanilla JS**
- **Usage.** `animate(el, { transform: "translateX(100px)" }, { type: spring, bounce: 0.3, duration: 0.8 })` via `motion/mini` + `spring` from `motion`. — [motion.dev spring docs](https://motion.dev/docs/spring)
- **Options and defaults:**
  - `duration` 800 ms and `bounce` 0.25. `bounce` runs from −1 to 1; 0 is critically damped and negative values overdamp.
  - `visualDuration` sets the time to visually reach the target and accounts for interrupted velocity.
  - `stiffness` 1, `damping` 10, `mass` 1.
  - `velocity` defaults to the current velocity.
  - `restSpeed` 0.1, `restDelta` 0.01.
  - Setting any physics option overrides the time options. `damping: 0` never settles.
  - Source: [motion.dev spring docs](https://motion.dev/docs/spring)
- **Use outside Motion.** `spring()` returns a generator, `generator.next(tMs)` gives `{value, done}`, so you can sample it to precompute values. It can also emit a CSS transition string: `element.style.transition = "all " + spring(0.5)`. — [motion.dev spring docs](https://motion.dev/docs/spring)

**CSS and GSAP support for spring-like curves**
- **CSS `linear()` easing.** This is the cross-browser way to bake a sampled spring into CSS. It is **Baseline Widely Available since 11 June 2026**: Chrome/Edge 113 (May 2023), Firefox 112 (Apr 2023), Safari 17.2 (Dec 2023). — [web-features explorer: linear-easing](https://web-platform-dx.github.io/web-features-explorer/features/linear-easing/)
- **GSAP has no true spring.** It uses overshoot eases instead: `back.out(1.7)` appears in the 3.15 examples, and Codrops uses `elastic.out(0.3)` as a playful reverse ease. — [GSAP 3.15](https://gsap.com/blog/3-15/), [Codrops easeReverse](https://tympanus.net/codrops/2026/04/22/a-playful-clip-menu-with-gsaps-easereverse/)
- **`gsap.quickTo()` for follow motion.** It reuses one tween and "restarts" it toward each new value, giving smooth follow behavior for pointer input. The canonical follower uses `duration: 0.4, ease: "power3"`. Its velocity is not physically preserved, though; each call simply restarts the tween. — [gsap.quickTo docs](https://gsap.com/docs/v3/GSAP/gsap.quickTo())
- **All GSAP plugins are free since 3.13.** This includes the formerly paid Club plugins, even for commercial use. — [GSAP 3.13](https://gsap.com/blog/3-13/), [Webflow: GSAP becomes free](https://webflow.com/blog/gsap-becomes-free)

### Inferences
**When to use which**
- **Spring (JS):** cursor follower, magnetic buttons, drag-and-release, the three.js character's head or eye "look-at" the pointer, card tilt, toolkit chips that "jiggle". These are continuous or interruptible inputs where velocity carry-over matters.
- **Tween (GSAP timeline):** hero intro sequence, section reveals, scroll-scrubbed storytelling, page transitions, text reveals, success choreography. These are authored, finite and sequenceable.
- **CSS transition + `linear()` spring:** hover/press states on many elements, with no JS cost per element.

**A custom spring is about 20 lines.** It runs on `gsap.ticker` so it shares the frame with Lenis and three.js. This is a damped harmonic oscillator integrated with semi-implicit Euler, my implementation rather than a cited source. With mass = 1, stiffness k and damping ratio ζ, the damping coefficient is c = 2ζ√k.
```js
// src/motion/spring.js — critically/under-damped follower for any numeric target
export function createSpring({ stiffness = 700, damping = 0.9, mass = 1, value = 0 } = {}) {
  let x = value, v = 0, target = value;
  const c = 2 * damping * Math.sqrt(stiffness * mass);
  return {
    set(t) { target = t; },
    get value() { return x; }, get velocity() { return v; },
    step(dt) {                       // dt in seconds; clamp to avoid explosions after tab switch
      dt = Math.min(dt, 1 / 30);
      const a = (-stiffness * (x - target) - c * v) / mass;
      v += a * dt; x += v * dt;
      return x;
    },
  };
}
// usage: gsap.ticker.add((t, dtMs) => { el.style.transform = `translateX(${s.step(dtMs/1000)}px)` })
```
- Use the M3 values (stiffness 1400 / 700 / 300, damping 0.9) as starting presets for spatial springs. For "Pixar" bounce, lower damping to about 0.5–0.65, but only on the character and on celebration moments.

**Baking a spring into CSS.** Precompute spring presets to `linear()` strings at build time, either with Motion's generator or by sampling the function above in a Vite plugin/script. Then use `transition: transform var(--dur-short) var(--ease-spring-snappy)` on hover states.

**Prefer `quickTo` for performance-critical followers.** It avoids allocating a new tween per mousemove. Use the custom spring only where overshoot/momentum is wanted.

### Gaps
- I did not verify the current bundle size of Motion's `animate` (mini), or whether Motion's vanilla `spring()` can emit a `linear()` string directly. The docs mention `linear()` generation but give no format details.
- Josh Comeau's article says native CSS spring physics exists only in Safari. I did not verify the current state of any standard CSS `spring()` timing function.

## 3. Scroll storytelling: ScrollTrigger pinning, scrubbing and batching; Lenis; CSS scroll-driven animations (support as of Dec 2026); avoiding scroll-jacking

### Takeaway
As of 27 October 2026, CSS scroll-driven animations (`animation-timeline: scroll()/view()`) are Baseline Newly Available in all engines: Chrome/Edge 115, Safari 26, Firefox 159. That makes them a viable, main-thread-free option for simple progress bars and reveals. ScrollTrigger remains the right tool for pinning, scrubbed multi-step timelines, batching and driving WebGL. Lenis smooths wheel input while keeping native scroll, so sticky, anchors, accessibility and CSS scroll timelines still work. NN/g research warns that changing scroll speed or direction, especially over text and on mobile, disorients users.

### Cited Findings
**CSS scroll-driven animations: support**
- **Status.** Baseline **Newly Available since 2026-10-27**, expected Widely Available 2029-04-27. Chrome 115 (2023-07-18), Edge 115 (2023-07-21), Safari 26 (2025-09-15), Firefox 159 (2026-10-27). — [web-features explorer: scroll-driven-animations](https://web-platform-dx.github.io/web-features-explorer/features/scroll-driven-animations/)
- **Firefox 159.** InfoQ reports it shipped `animation-timeline`, `scroll()` and `view()` enabled by default, plus named timelines (`scroll-timeline-name`, `view-timeline-name`). The feature had been behind `layout.css.scroll-driven-animations.enabled` since Firefox 111. — [InfoQ, Dec 2026](https://infoq.com/news/2026/12/firefox-159-scroll-animations)
- **Possibly stale MDN note.** MDN's Firefox experimental-features page still lists the flag and says `timeline-scope` and `animation-range-*` were not supported. That page may predate 159. — [MDN Firefox experimental features](https://developer.mozilla.org/Firefox/Experimental_features)

**Lenis (smooth wheel scrolling)**
- **Version and GSAP integration.** v1.3.30 at time of reading. Canonical integration: `lenis.on('scroll', ScrollTrigger.update); gsap.ticker.add(t => lenis.raf(t * 1000)); gsap.ticker.lagSmoothing(0);`. — [Lenis README](https://github.com/darkroomengineering/lenis)
- **Options and defaults:**
  - `lerp` 0.1; `duration` 1.2 s (ignored when `lerp` is set).
  - `smoothWheel` true; `syncTouch` false, so touch stays native by default.
  - `autoRaf` false; `anchors` false.
  - `allowNestedScroll` false (enabling it can hurt performance).
  - `respectReducedMotion` true: with `prefers-reduced-motion: reduce`, `lerp` is forced to 1 and `scrollTo`/anchors jump instantly.
  - Source: [Lenis README](https://github.com/darkroomengineering/lenis)
- **Controls.** `data-lenis-prevent` (plus `-wheel`/`-touch`/`-vertical`/`-horizontal` variants) excludes nested scrollers. `stop()`/`start()` pause and resume scrolling. `lock()`/`unlock()` block only wheel and touch. `velocity`, `lastVelocity` and `direction` (1/−1) are exposed. — [Lenis README](https://github.com/darkroomengineering/lenis)
- **Limitations.** No CSS scroll-snap (use `lenis/snap`). Capped at 60 fps on Safari and 30 fps in Safari low-power mode. Smoothing breaks over iframes. `position: fixed` may lag on pre-M1 macOS Safari. Lenis keeps scroll native, so `position: sticky`, anchors and accessibility features keep working. — [Lenis README](https://github.com/darkroomengineering/lenis)

**ScrollTrigger tools**
- **`ScrollTrigger.batch()`.** It creates one trigger per element and groups callbacks firing within `interval` (default about one frame), capped by `batchMax`. Callbacks receive `(targets, scrollTriggers)` arrays. `animation`, `scrub`, `snap` and `toggleActions` aren't allowed. Use `overwrite: true` to avoid enter/leave conflicts. Initial transforms can skew refresh measurements; reset them in `refreshInit`. Canonical example: `ScrollTrigger.batch(".image", { onEnter: b => gsap.to(b, { autoAlpha: 1, stagger: 0.2, duration: 1, ease: "sine.out" }) })`. — [ScrollTrigger.batch docs](https://gsap.com/docs/v3/Plugins/ScrollTrigger/static.batch())
- **`getVelocity()`.** `self.getVelocity()` returns scroll velocity in **pixels per second**, typically read in `onUpdate`. — [ScrollTrigger getVelocity docs](https://gsap.com/docs/v3/Plugins/ScrollTrigger/getVelocity())
- **`easeReverse` default.** It defaults to `true` for anything with a ScrollTrigger, so scrolling back up uses an adapted reverse ease automatically in 3.15. — [GSAP docs gsap.to()](https://gsap.com/docs/v3/GSAP/gsap.to%28%29.md), via search summary

**NN/g research on scrolljacking**
- **Definition.** Scrolljacking changes scroll speed or direction.
- **What testing found:** disorientation (some users assumed the page was broken) and frustration ("That was a full swipe, and it moved nowhere"). The worst case is changing rate or direction while users read text. Horizontal sections leave users unsure how to get back. Mobile problems are amplified.
- **Guidelines:**
  - Use it only for functional value.
  - Test the scroll rate.
  - Balance it with normal scrolling.
  - Avoid direction changes.
  - Keep important text out of scrolljacked sections.
  - Avoid it on mobile or design a mobile-specific version.
  - Place it below the fold.
  - Keep sticky navigation as an escape route.
- Source: [NN/g, Scrolljacking 101](https://www.nngroup.com/articles/scrolljacking-101/)

**Examples**
- **Igloo Inc (Awwwards 2024).** The jury praised it because it "combines an immersive 3d experience with an easy to navigate, scroll interaction". — [Awwwards 2024 Site of the Year](https://www.awwwards.com/annual-awards-2024/site-of-the-year)
- **Codrops 2026 scroll tutorials:** an infinite gallery with parallax, reveals and Flip fullscreen transitions (30 Jul 2026), scroll-driven ghost trails (13 Oct 2026), and scroll-driven SVG map animations (21 May 2026). — [Codrops Jul 2026](https://tympanus.net/codrops/2026/07/), [Codrops Oct 2026](https://tympanus.net/codrops/2026/10/), [Codrops May 2026](https://tympanus.net/codrops/2026/05/)

### Inferences
**Who owns what**
- **ScrollTrigger:** anything that pins, scrubs a multi-step timeline, drives three.js uniforms or camera, or needs callbacks (section-aware state). Examples are the hero character scrub, the project showcase and the experience timeline.
- **CSS `animation-timeline: view()`:** "fire-and-forget" decorative reveals and the reading-progress bar. It doesn't need ScrollTrigger refreshes and keeps working when JS is busy.
- **Wrap CSS scroll timelines in `@supports (animation-timeline: view())`.** Older Firefox (<159) and pre-26 Safari remain in the long tail until about 2029.

**Lenis setup for this stack.** Keep `syncTouch: false` (native touch inertia on phones) and `respectReducedMotion: true`. Drive `lenis.raf` from `gsap.ticker`, as the README integration does, and render three.js from the same ticker so scroll, DOM and WebGL update in one frame. Add `data-lenis-prevent` on any scrollable code block, modal or project-gallery overflow.

**Anti-scroll-jacking rules for the portfolio**
1. Don't change scroll speed. Lenis `lerp` 0.1 only smooths.
2. Pin only one or two sections: hero and maybe the project showcase. Keep each pin under roughly 1.5–2 viewport heights.
3. No horizontal-scroll hijack for the experience timeline on mobile. Use a vertical timeline with a scrubbed progress line instead.
4. Keep paragraphs of text out of pinned and scrubbed regions.
5. Keep the nav sticky so visitors can always escape.

**Scroll-velocity reactions.** Pipe `lenis.velocity` (or `self.getVelocity()`) through clamp + `quickTo`/spring into:
- a subtle skew (±3–6°) on project cards;
- motion-blur or a squash uniform on the three.js character ("Pixar" squash and stretch: stretch along the scroll direction when fast, settle with overshoot when it stops);
- marquee speed in the footer.

Always clamp the input and decay it to 0 at rest.

**ScrollTrigger housekeeping**
- Use `ScrollTrigger.batch()` for toolkit/skills chips and project cards: one trigger setup with staggered entrance and no per-element tween proliferation.
- Call `ScrollTrigger.refresh()` after fonts and three.js canvases load, since layout shifts break start/end positions.

### Gaps
- I couldn't confirm whether Firefox 159 also ships `animation-range`, `timeline-scope` and `view-timeline-inset`. The sources conflict or are silent. Test `animation-range` in Firefox before relying on it.
- No authoritative source was found that quantifies whether CSS scroll-driven animations run off-main-thread for `transform`/`opacity` in every engine. This is widely claimed for Chromium but was not verified in this session.

## 4. View Transitions API (same-document and cross-document) for project → case-study transitions; support in Dec 2026 and fallbacks

### Takeaway
Same-document view transitions (`document.startViewTransition`) have been Baseline since Firefox 144 (Oct 2025). Cross-document (MPA) view transitions (`@view-transition { navigation: auto; }`) became **Baseline Newly Available on 8 Dec 2026** with Firefox 162, four days before this research. That makes both usable as progressive enhancement for a project card → case study morph. Newer extras are not yet cross-engine: view-transition types (initially missing in Firefox), nested groups and element-scoped transitions (Chromium-first). Fallback is simply "no animation" or a GSAP Flip.

### Cited Findings
**Browser support**
- **Cross-document transitions.** Baseline **Newly Available since 2026-12-08**, expected Widely Available 2029-06-08. Chrome 126 (2024-06-11), Edge 126 (2024-06-13), Safari 18.2 (2024-12-11), Firefox 162 (2026-12-08). — [web-features explorer: cross-document-view-transitions](https://web-platform-dx.github.io/web-features-explorer/features/cross-document-view-transitions/)
- **Caniuse.** It lists Firefox 144–161 as "partial support" for cross-document transitions. — [caniuse: cross-document view transitions](https://caniuse.com/cross-document-view-transitions)
- **Same-document transitions.** Became Baseline Newly Available with Firefox 144 (web.dev post, 16 Oct 2025). — [web.dev](https://web.dev/blog/same-document-view-transitions-are-now-baseline-newly-available)

**Per-feature support (Chrome's 2025 roundup)**

| Feature | Chrome / Edge | Firefox | Safari |
|---|---|---|---|
| Same-document transitions | 111 | 144 | 18 |
| `view-transition-name: match-element` | 137 | 144 | 18.4 |
| `document.activeViewTransition` | 142 | 147 | 26.2 |
| Nested view-transition groups | 140 | No | No |
| Element-scoped view transitions | 147 (flag in 140) | No | No |

- Source: [Chrome for Developers, View transitions in 2025](https://developer.chrome.com/blog/view-transitions-in-2025)
- **Other notes from that roundup.** Firefox's initial implementation lacks view-transition *types*, and Chrome recommends a `transitionHelper` for progressive enhancement. `match-element` only works for same-document transitions. `ViewTransition.waitUntil()` was announced. — [Chrome for Developers](https://developer.chrome.com/blog/view-transitions-in-2025)

**API surface (MDN)**
- `document.startViewTransition()` returns a `ViewTransition`, which you can react to (ready, finished) or skip.
- `@view-transition` opts both documents into MPA transitions.
- `pageswap` fires on the outgoing document and `pagereveal` on the incoming one.
- `<link rel="expect">` marks critical content for first paint.
- CSS hooks: `view-transition-name`, `view-transition-class`, `view-transition-scope`, `:active-view-transition`, `:active-view-transition-type()`.
- Pseudo-tree: `::view-transition` → `::view-transition-group()` → `::view-transition-image-pair()` → `::view-transition-old()` (static snapshot) / `::view-transition-new()` (live).
- Source: [MDN View Transition API](https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API)
- **Default animation.** A cross-fade between old and new states. — [Smashing Magazine, Part 1](https://www.smashingmagazine.com/2023/12/view-transitions-api-ui-animations-part1/)

**Codrops references**
- 2026 page-transition tutorials use Barba.js + GSAP, or Astro's router ("Interlude" starter with 21 transitions). — [Codrops, Barba + GSAP in Astro (8 Apr 2026)](https://tympanus.net/codrops/2026/04/08/creating-custom-page-transitions-in-astro-with-barba-js-and-gsap/), [Codrops, Interlude](https://tympanus.net/codrops/?p=123511)
- Persistent WebGPU canvas across page transitions in vanilla JS. — [Codrops, Building Persistent Page Transitions with WebGPU and Vanilla JavaScript](https://tympanus.net/codrops/?p=116944)
- Infinite gallery using **Flip-powered fullscreen transitions**. — [Codrops Jul 2026](https://tympanus.net/codrops/2026/07/)

### Inferences
**Recommended pattern for this site**
- If case studies live on the same page (overlay or route), use same-document transitions. Give the clicked card's image `view-transition-name: project-hero` (set dynamically on click, then removed) and the case-study header image the same name.
- If case studies are separate HTML pages (Vite multi-page), add `@view-transition { navigation: auto; }` to both pages and give the shared image matching names. Now that Firefox 162 is in, this works across all current engines.

**Wrapper with fallback and reduced motion**
```js
// src/motion/transition.js
export async function transitionTo(updateDOM, { types = [] } = {}) {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!document.startViewTransition || reduce) { await updateDOM(); return; }
  lenis?.stop();                                   // freeze smooth scroll during snapshot
  let vt;
  try { vt = document.startViewTransition({ update: updateDOM, types }); }   // types: Chromium/Safari; may throw in older Firefox
  catch { vt = document.startViewTransition(updateDOM); }
  await vt.finished.catch(() => {});
  lenis?.start(); ScrollTrigger.refresh();
}
```
```css
::view-transition-group(project-hero) { animation-duration: 600ms; animation-timing-function: cubic-bezier(0.05,0.7,0.1,1); }
@media (prefers-reduced-motion: reduce) {
  ::view-transition-group(*), ::view-transition-old(*), ::view-transition-new(*) { animation: none !important; }
}
```

**Fallback for complex or WebGL-involved morphs: GSAP Flip.** Flip is free since 3.13 and is what the Codrops 2026 gallery uses. View transitions snapshot the DOM, including canvases, as flat images. A three.js scene therefore can't "keep animating" through a VT; it gets frozen in the old snapshot. For transitions where the WebGL character should react, keep the canvas persistent outside the swapped region, set `view-transition-name: none` on it, and animate it with GSAP in parallel.

**MPA navigations.** Use `pagereveal` to start the incoming page's entrance timeline, so the case-study text staggers in after the image morph lands.

### Gaps
- The Firefox 162 cross-document support date comes from the web-features explorer (data updated 8 Dec 2026). I did not find Firefox 162 release notes confirming which sub-features (types, `pageswap`/`pagereveal`, `<link rel=expect>`) are included. Verify on MDN BCD.
- I did not find an authoritative source documenting the "GSAP inside the view-transition pseudo-elements" pattern. The WAAPI `document.documentElement.animate(..., { pseudoElement: '::view-transition-new(root)' })` approach is widely used, but here it rests on the fetch tool's general-knowledge sample rather than MDN text.

## 5. Contextual micro-interactions: cursor/magnetic, hover intent, kinetic type, forms, clipboard, loading, tab-visibility "welcome back", idle, easter eggs, scroll velocity, opt-in sound

### Takeaway
Contextual micro-interactions respond to the visitor's current state: pointer position and speed, scroll velocity, focus, idle time, tab visibility, success or failure. They feel premium when:
- they respond immediately to input and animate only after a threshold;
- they are short and interruptible;
- they are skipped on high-frequency or keyboard paths;
- they are gated by device capability (`hover: hover`, `pointer: fine`) and `prefers-reduced-motion`.

Sound and big "fun" moments must be opt-in, and the site must stay fully usable without them.

### Cited Findings
**Cursor and magnetic buttons**
- **Codrops "Magnetic Buttons" (5 Aug 2020).** Buttons that follow the pointer, with hover animations, inspired by Cuberto. MIT-licensed repo. — [Codrops Magnetic Buttons](https://tympanus.net/codrops/2020/08/05/magnetic-buttons)
- **Codrops "Custom Cursor Effects".** A magnetic noisy-circle cursor (Paper.js + Simplex noise). — [Codrops Custom Cursor Effects](https://tympanus.net/codrops/?p=37356)
- **Follower pattern.** `gsap.quickTo(el, "x", { duration: 0.4, ease: "power3" })` per axis, fed from `mousemove`. Pass a start value on first move so the follower doesn't glide in from its old position. Use direct property names (`x`, not `translateX`). Values can be piped through `gsap.utils.pipe(clamp, snap, xTo)`. — [gsap.quickTo docs](https://gsap.com/docs/v3/GSAP/gsap.quickTo())

**Responsiveness, gestures and frequency**
- **Responsiveness.** Apply input immediately and animate after a threshold. Lightweight actions can trigger mid-gesture; destructive ones wait for release. — [Rauno Freiberg](https://rauno.me/craft/interaction-design)
- **Frequency.** Remove animation from very frequent actions (command menus, bookmarking). — [Rauno Freiberg](https://rauno.me/craft/interaction-design); Apple says the same: "generally avoid adding motion to UI interactions that occur frequently". — [Apple HIG](https://developer.apple.com/design/human-interface-guidelines/motion)

**Text and kinetic type**
- **GSAP SplitText.** Rewritten in 3.13: "50% smaller", 14 new features, free. It is one of the few plugins usable without GSAP core and is the basis for Webflow's GSAP text interactions. — [GSAP 3.13](https://gsap.com/blog/3-13/), [Webflow, SplitText rewrite](https://webflow.com/blog/gsap-splittext-rewrite)
- **Codrops "5 Creative Demos Using Free GSAP Plugins".** SplitText to MorphSVG. — [Codrops](https://tympanus.net/codrops/?p=93244)

**Toggleable UI: menus, drawers, modals, tooltips**
- Give dismissal its own ease (`easeReverse`), and reverse quickly when the user interrupts (`timeScale(n).reverse()`). — [Codrops easeReverse](https://tympanus.net/codrops/2026/04/22/a-playful-clip-menu-with-gsaps-easereverse/), [GSAP 3.15](https://gsap.com/blog/3-15/)

**Tab visibility and background behavior**
- `document.visibilityState` is `visible` or `hidden`, and `visibilitychange` fires on `document`. Most browsers stop `requestAnimationFrame` callbacks in background tabs and throttle timers (Chrome after 10 s, others after 30 s). MDN's own use cases are to pause carousels, polling and sound when hidden. — [MDN Page Visibility API](https://developer.mozilla.org/en-US/docs/Web/API/Page_Visibility_API)

**Opt-in sound (Josh W. Comeau, `use-sound`)**
- **Why.** Sound is rare on the web, so it "can be quite impactful" and makes products "feel more tangible and real".
- **Controls.** Provide a sticky mute/"Disable sounds" toggle reachable by keyboard. "Sites should remain 100% usable without sound", and critical information must never be sound-only.
- **Preparation.** Trim leading silence, normalize volumes (his demos use 0.25–0.5) and use MP3. Audio sprites (one file plus offsets) avoid many requests.
- **Tooling.** Built on Howler (about 10 kB, loaded async).
- Source: [Josh W. Comeau, use-sound](https://www.joshwcomeau.com/react/announcing-use-sound-react-hook/)
- **Bruno Simon's 2025 portfolio uses Howler.js for audio** (and Rapier for physics). — [GeekNews summary](https://news.hada.io/topic?id=24963)

**Character animation in SVG + GSAP**
- Codrops' "Reverse-Engineering Claude AI's Mascot Animations with SVG and GSAP" (5 May 2026) rebuilt four mascot animations: walking, flag waving, confetti, gym. The character is built only from `rect` elements. Walking is pure continuous GSAP tweens; the gym animation uses 36 illustrated frames. This is a good reference for Pixar-like mascot micro-interactions. — [Codrops](https://tympanus.net/codrops/2026/05/05/reverse-engineering-claude-ais-mascot-animations-with-svg-and-gsap/), [daily.dev summary](https://app.daily.dev/posts/reverse-engineering-claude-ai-s-mascot-animations-with-svg-and-gsap-o6e4w9lxw)

### Inferences
Section-by-section plan for this portfolio. These are design recommendations synthesized from the findings above, not sourced facts.

| Section | Contextual trigger | Interaction | Motion spec |
|---|---|---|---|
| Hero (three.js character) | pointer position; scroll progress; scroll velocity; idle; tab return | Head/eyes track the pointer (spring, stiffness ~300, damping ~0.7). Squash/stretch on fast scroll. A blink or yawn after ~20 s idle. A "welcome back" wave on `visibilitychange` → visible after ≥10 s away. | Springs for look-at. GSAP timelines for one-off acts. Never block scroll. |
| Project showcase | hover intent (pointer rests ≥120–150 ms); click | Card lifts (translateY −6px, scale 1.02, shadow); the media starts a muted loop only after hover intent; magnetic "View case study" button. Click runs a view-transition morph into the case study. | micro 120 ms in / 90 ms out; VT 500–600 ms emphasized-decelerate. |
| About | `view()` entering | Kinetic headline via SplitText (lines/words, y: 100% → 0, stagger 0.04–0.06 s); portrait parallax via CSS `view()` timeline. | long 0.6–0.8 s expo.out, once. |
| Toolkit / skills | batch enter; hover; filter click | `ScrollTrigger.batch` staggered chip pop (`back.out(1.7)`). Filter changes use GSAP Flip to reflow chips. On hover, a tiny "jiggle" (rotation ±3°, spring). | short 220 ms; stagger ≤ 0.03 s per chip, total ≤ 400 ms. |
| Experience timeline | scroll progress | Scrubbed progress line (CSS `scroll()`/`view()` or ScrollTrigger `scrub: 0.5`); each role's dot "pops" when the line reaches it. Vertical only; no horizontal hijack on mobile. | scrub; pops use effects springs (no overshoot) for color, spatial for scale. |
| Contact form | focus; input; validate on blur; submit | Focus: label floats + underline draws (150 ms). Error: gentle 3-cycle shake (x ±6px, 300 ms total) + message slides in; no shake under reduced motion. Success: button morphs to a check, the hero character does a celebratory jump, optional confetti. | Never animate per keystroke. Success is the one "xl" moment. |
| Résumé download | click | Button shows progress fill then a check. The icon does a small "drop into tray" arc (anticipation: lift 2px, then drop). Optional opt-in sound "click". | ≤ 400 ms total; don't delay the actual download. |
| Copy email / clipboard | click | Text swaps to "Copied ✓" with a 200 ms crossfade, reverts after 1.5–2 s. `aria-live="polite"` announces it. | effects only (opacity/color). |
| Footer | velocity; reaching end | Marquee speed bound to scroll velocity. An easter egg (e.g. clicking the character 5×, or the Konami code) triggers a playful sequence. A "back to top" magnet. | Easter eggs are opt-in by nature; respect reduced motion. |
| Preloader | asset loading | Keep it short. Show real progress (three.js `LoadingManager` + image decode), then hand off into the hero intro so it doesn't feel like a wall. | Skip entirely on repeat visits (sessionStorage). |

**Capability gating**
- Only enable cursor followers and magnetic buttons under `gsap.matchMedia({ fine: '(hover: hover) and (pointer: fine)' })`. Touch users get tap feedback (scale 0.97 press "squash") instead.
- Under reduced motion, hide the custom cursor, keep the native cursor, and turn the character's idle animations into static poses or slow blinks.

**Magnetic button core**
```js
mm.add({ fine: '(hover: hover) and (pointer: fine)', reduce: '(prefers-reduced-motion: reduce)' }, ({ conditions }) => {
  if (!conditions.fine || conditions.reduce) return;
  document.querySelectorAll('[data-magnetic]').forEach(btn => {
    const xTo = gsap.quickTo(btn, 'x', { duration: 0.5, ease: 'elastic.out(1, 0.4)' });
    const yTo = gsap.quickTo(btn, 'y', { duration: 0.5, ease: 'elastic.out(1, 0.4)' });
    const move = e => { const r = btn.getBoundingClientRect();
      xTo((e.clientX - (r.left + r.width / 2)) * 0.35); yTo((e.clientY - (r.top + r.height / 2)) * 0.35); };
    const leave = () => { xTo(0); yTo(0); };
    btn.addEventListener('pointermove', move); btn.addEventListener('pointerleave', leave);
    return () => { btn.removeEventListener('pointermove', move); btn.removeEventListener('pointerleave', leave); };
  });
});
```
- Caveat: calling `getBoundingClientRect` on every move can cause layout work. Cache the rect on `pointerenter` and on Lenis scroll instead.

**Welcome back**
- On `visibilitychange` → `visible`, if hidden for at least 10 s, play the character wave plus a one-line toast ("Welcome back").
- Optionally swap `document.title` while the tab is hidden (e.g. "👀 come back"). This is a common, slightly gimmicky pattern; keep it subtle.
- rAF already stops in the background, so the three.js loop doesn't need extra pausing. Still pause Howler and any `setInterval` work.

**Idle**
- Reset a timer on `pointermove`, `keydown` and `scroll`. After about 20–30 s, play a low-key idle act; repeat at most every 60 s. Never run idle acts while the contact form has focus.

**Sound**
- Off by default, with a visible toggle (persist it in `localStorage`).
- Load a single sprite lazily after the first user gesture (browser autoplay policy, unverified here).
- Use for: résumé click, success chime, easter egg. Not for hover. Volume ≤ 0.3.

### Gaps
- No authoritative research was found on optimal hover-intent delays. The 120–150 ms suggestion above is a common practitioner heuristic, not a sourced number.
- No 2024–2026 source was found specifically on tab-visibility "welcome back" or idle-state patterns; only the underlying API (MDN) is sourced.
- Browser autoplay-policy details for Web Audio were not verified in this session.

## 6. Real exemplary sites and demos (Awwwards, Codrops, GSAP) and what to learn from each

### Takeaway
The most relevant references for an AI/CV engineer's playful three.js portfolio are:
- Bruno Simon's 2025 game-like portfolio (fun plus physics plus sound, WebGPU with WebGL fallback);
- Igloo Inc (Awwwards Site of the Year 2024: immersive 3D with easy scroll navigation);
- the Lando Norris site by OFF+BRAND (reported Awwwards Site of the Year 2025 with a Developer Award);
- the 2026 Codrops tutorials on easeReverse, Flip galleries, scroll-driven trails, persistent WebGPU page transitions and SVG mascot animation.

### Cited Findings
**Awwwards award winners**
- **Igloo Inc (Abeto + Igloo).** Awwwards Site of the Year 2024 and Developer Site of the Year 2024. The jury said it "combines an immersive 3d experience with an easy to navigate, scroll interaction". *Lesson:* heavy 3D can coexist with plain, predictable scrolling. — [Awwwards SOTY 2024](https://www.awwwards.com/annual-awards-2024/site-of-the-year), [Developer SOTY 2024](https://awwwards.com/annual-awards-2024/developer-site-of-the-year), [Awwwards: Igloo Inc](https://www.awwwards.com/sites/igloo-inc)
- **Lando Norris (landonorris.com) by OFF+BRAND.** The OFF+BRAND agency profile on Awwwards lists a Developer Award and "Site Of The Year 2025". It was Site of the Day on 17 Nov 2025 (score 8.18). A Brazilian outlet describes Webflow, motion and 3D. *Lesson:* a personality-driven personal site with strong motion identity. — [Awwwards: Lando Norris](https://www.awwwards.com/sites/lando-norris), [Awwwards: OFF+BRAND](https://www.awwwards.com/offbrand/), [Máquina do Esporte](https://maquinadoesporte.com.br/mercado/design-como-performance-o-site-que-traduz-a-identidade-de-lando-norris/)

**Bruno Simon's folio 2025**
- **What it is.** A rebuild started in early 2025, written up in Codrops' "Self Doubt and the Quest for Fun: How I Ended up Turning my Portfolio into a Game" (6 Oct 2025).
- **Stack.** It uses Three.js TSL so it runs on WebGPU when available and falls back to WebGL. It reportedly uses Rapier physics and Howler audio, and the source is public (brunosimon/folio-2025, MIT).
- **Lessons.** It is the canonical "fun developer portfolio": physics-driven interactions, sound and easter eggs. The TSL approach is relevant to three.js r186.
- **Sources:** [Codrops](https://tympanus.net/codrops/2025/10/06/self-doubt-and-the-quest-for-fun-how-i-ended-up-turning-my-portfolio-into-a-game/), [Awwwards: Bruno's Portfolio](https://www.awwwards.com/sites/brunos-portfolio), [GeekNews summary](https://news.hada.io/topic?id=24963)

**Codrops 2026 tutorials and showcases**
- **"Brice Deguigne '26: A Three.js and WebGPU 3D Portfolio Built Like a Simulation"** — a recent dev-portfolio case study. — [Codrops](https://tympanus.net/codrops/?p=126514)
- **"A Playful Clip Menu with GSAP's easeReverse" (22 Apr 2026).** Forward `expo` at 0.7 s with reverse `elastic.out(0.3)`, random rotation of ±30°, a `clip-path` polygon reveal from the center, and `timeScale().reverse()` on interrupt. — [Codrops](https://tympanus.net/codrops/2026/04/22/a-playful-clip-menu-with-gsaps-easereverse/)
- **"Reverse-Engineering Claude AI's Mascot Animations with SVG and GSAP" (5 May 2026).** Character micro-animations. — [Codrops](https://tympanus.net/codrops/2026/05/05/reverse-engineering-claude-ais-mascot-animations-with-svg-and-gsap/)
- **Infinite GSAP gallery with parallax, reveals and Flip fullscreen transitions (30 Jul 2026); scroll-driven ghost trails (13 Oct 2026).** — [Codrops Jul 2026](https://tympanus.net/codrops/2026/07/), [Codrops Oct 2026](https://tympanus.net/codrops/2026/10/)
- **"Building Persistent Page Transitions with WebGPU and Vanilla JavaScript."** Directly relevant to keeping a three.js canvas alive across route changes. — [Codrops](https://tympanus.net/codrops/?p=116944)
- **Yearly portfolio rebuild (29 Sep 2026)** combining Webflow, GSAP, WebGL and AI into a playful experience. — [Codrops Sep 2026](https://tympanus.net/codrops/2026/09/)

**Classic references and discovery hubs**
- **Magnetic Buttons (Codrops, 2020; inspired by Cuberto).** It remains the reference implementation for the magnetic-button pattern. — [Codrops](https://tympanus.net/codrops/2020/08/05/magnetic-buttons)
- **Awwwards inspiration filters for GSAP and transitions.** Use these for discovery. — [Awwwards GSAP](https://www.awwwards.com/inspiration_search/gsap/), [Awwwards transitions](https://www.awwwards.com/inspiration_search/transitions/)
- **Josh W. Comeau's site.** A living example of springs plus opt-in sound with a "Disable sounds" toggle. — [use-sound article](https://www.joshwcomeau.com/react/announcing-use-sound-react-hook/)

### Inferences
**What to borrow from each**
- **From Igloo:** keep native scroll feel even while 3D is heavy. The scroll should drive the story, not fight the user.
- **From Bruno Simon:** fun comes from physics, sound and discoverable secrets, not from more tweens. A single, well-tuned physical character (with the site's existing hero) beats many decorative animations.
- **From the easeReverse demo:** every open/close in the site (nav, project overlay, contact modal) should have a distinct, faster, characterful close.
- **From the persistent WebGPU transitions tutorial:** keep the three.js renderer mounted once, outside the content area that changes between views. This pairs well with view transitions (Q4).

### Gaps
- Individual 2026 developer-portfolio Site-of-the-Day winners could not be reliably enumerated. Listing snippets mention, e.g., "Pacôme Pertant Portfolio" (SOTD 9 Jun 2026) and "Artem Shcherban Portfolio" (SOTD 5 Apr 2026) on [Awwwards developer inspiration](https://www.awwwards.com/inspiration_search/developer/), but I did not open those pages.
- The Lando Norris "Site of the Year 2025" attribution rests on Awwwards listing and agency pages, not on an official 2025 annual-awards announcement page.
- I did not open Lusion, Active Theory, Linear, Stripe or Apple product pages in this session, so no claims about their techniques are made here.

## 7. Implementation patterns: orchestration layer/event bus between DOM and WebGL, `gsap.matchMedia`, `gsap.context` cleanup, performance (compositor-only properties, will-change, layout thrash, INP)

### Takeaway
Run one clock and one source of truth. `gsap.ticker` drives Lenis, ScrollTrigger and the three.js render. A tiny state/event layer turns DOM signals (scroll progress and velocity, pointer, active section, hover/focus, idle, visibility, success events) into values the WebGL scene reads each frame. Wrap every section's setup in `gsap.matchMedia()`, which creates a `gsap.context()` internally, for automatic breakpoint and reduced-motion revert. Animate only `transform`/`opacity` in the DOM, keep event handlers tiny to protect INP (good ≤ 200 ms at p75), and use `will-change` sparingly.

### Cited Findings
**GSAP setup and cleanup**
- **`gsap.matchMedia()`:**
  - `mm.add({ isDesktop: '(min-width: 800px)', isMobile: '(max-width: 799px)', reduceMotion: '(prefers-reduced-motion: reduce)' }, (context) => { const { isDesktop, reduceMotion } = context.conditions; … })`.
  - Animations and ScrollTriggers created inside revert automatically when the conditions stop matching, and the handler re-runs when any condition toggles.
  - Return a function only for custom cleanup (e.g. removing listeners).
  - `gsap.matchMediaRefresh()` re-runs matches, e.g. for a user-facing reduced-motion toggle.
  - It creates a `gsap.context()` internally.
  - Source: [gsap.matchMedia docs](https://gsap.com/docs/v3/GSAP/gsap.matchMedia())
- **`gsap.context()` (v3.11+):**
  - It collects animations and ScrollTriggers for `ctx.revert()` and scopes selector text to an element.
  - `self.add('onClick', fn)` registers handlers whose animations are collected too.
  - Callbacks can return cleanup functions, and `self.ignore()` excludes animations from revert.
  - A context is for cleanup and scoping, not playback control.
  - Source: [gsap.context docs](https://gsap.com/docs/v3/GSAP/gsap.context())
- **Lenis integration.** Drive Lenis from `gsap.ticker` with `lagSmoothing(0)`. — [Lenis README](https://github.com/darkroomengineering/lenis)

**Performance and INP**
- **Compositor-only properties.** web.dev: "restrict animations to `opacity` and `transform`". In its test, animating `top`/`left` dropped 50% of frames versus about 1% with `transform`.
- **`will-change`.** Don't use it early ("layer creation can cause other performance issues"). Apply it only when you see graphics issues, ideally just before a change, and remove it after.
- Source: [web.dev animations guide](https://web.dev/articles/animations-guide)
- **INP thresholds (at the 75th percentile, mobile and desktop separately).** Good ≤ 200 ms; needs improvement 200–500 ms; poor > 500 ms. Phases are input delay, processing duration and presentation delay. — [web.dev INP](https://web.dev/articles/inp)
- **Background tabs.** Browsers stop rAF there, so a gsap.ticker-driven loop naturally pauses. — [MDN Page Visibility API](https://developer.mozilla.org/en-US/docs/Web/API/Page_Visibility_API)
- **Lenis frame cap.** Lenis is capped at 60 fps on Safari (30 fps in low-power mode), so don't assume 120 Hz on Safari. — [Lenis README](https://github.com/darkroomengineering/lenis)
- **Frame-rate target.** Apple: 30–60 fps consistent frame rate for game-like motion, and let people customize visuals for performance or battery. — [Apple HIG](https://developer.apple.com/design/human-interface-guidelines/motion)

### Inferences
**Orchestration layer for this stack**
This is my proposed design; no single source prescribes it.
```js
// src/motion/bus.js — tiny shared state + events between DOM and WebGL
export const state = {
  scroll: { progress: 0, velocity: 0, direction: 1 },
  pointer: { x: 0, y: 0, nx: 0, ny: 0, fine: false },   // nx/ny in -1..1 for shaders
  section: 'hero', idle: false, hidden: false, reduced: false, sound: false,
};
const bus = new EventTarget();
export const on   = (type, fn) => (bus.addEventListener(type, fn), () => bus.removeEventListener(type, fn));
export const emit = (type, detail) => bus.dispatchEvent(new CustomEvent(type, { detail }));
// events: 'section:enter', 'project:hover', 'project:open', 'form:error', 'form:success',
//         'resume:download', 'idle', 'welcome-back', 'easter-egg'
```
```js
// src/motion/loop.js — one clock for everything
import { gsap } from 'gsap'; import { ScrollTrigger } from 'gsap/ScrollTrigger'; import Lenis from 'lenis';
import { state } from './bus.js';
gsap.registerPlugin(ScrollTrigger);
export const lenis = new Lenis({ lerp: 0.1, smoothWheel: true, syncTouch: false }); // respectReducedMotion defaults true
lenis.on('scroll', (l) => { ScrollTrigger.update(); state.scroll.velocity = l.velocity; state.scroll.direction = l.direction; state.scroll.progress = l.progress; });
gsap.ticker.lagSmoothing(0);
gsap.ticker.add((time, deltaMs) => {
  lenis.raf(time * 1000);
  world.update(deltaMs / 1000, state);   // three.js: springs, uniforms, character state machine
  renderer.render(scene, camera);        // instead of renderer.setAnimationLoop → single rAF
});
```
- **DOM → WebGL.** DOM code never touches three.js objects directly. It `emit('form:success')`, and the character's state machine (idle / look / celebrate / wave / sleep) subscribes and plays the right clip or tween. WebGL reads `state.pointer` and `state.scroll` every frame. This keeps the coupling one-way and testable.
- **WebGL → DOM.** Only via events, e.g. `emit('character:ready')` to release the preloader.

**Per-section module pattern**
Each section exports `init(root)` returning a `gsap.matchMedia` instance. Conditions are `desktop`, `mobile`, `reduce` and `fine` (`(hover: hover) and (pointer: fine)`). Pointer listeners are added inside and removed in the returned cleanup. This guarantees breakpoint changes and reduced-motion toggles cleanly revert ScrollTriggers, pins and SplitText (call `split.revert()` in cleanup).

**Reduced motion as a first-class mode, not "animations off"**
- **Keep:** opacity fades (≤ 200 ms), color changes, focus rings, the success check.
- **Remove:** parallax, pins with scrub, cursor followers, squash/stretch, large translations, view-transition morphs (the VT CSS media query), and auto-playing idle acts.
- **Lenis:** it automatically disables smoothing.
- **User toggle:** a site-level "Reduce motion" toggle stored in `localStorage` lets visitors opt in or out. Use `gsap.matchMediaRefresh()` after toggling.

**Performance checklist**
1. Animate `transform`/`opacity` (GSAP `x`, `y`, `scale`, `rotation`, `autoAlpha`). Avoid animating `top`/`left`/`width`/`height`/`filter: blur()` on large elements. For `clip-path` reveals, test on low-end devices.
2. Use `gsap.quickTo`/`quickSetter` for pointer-driven updates; never create tweens per `mousemove`.
3. Read layout (`getBoundingClientRect`) once, on enter/resize/refresh, never inside a per-frame write loop. Batch reads before writes.
4. Keep click/submit handlers tiny. Update the UI state (class/aria) synchronously, then start the animation. Defer heavy work (three.js clip loading, analytics) with `requestAnimationFrame` → `setTimeout(0)` or `scheduler.yield()` where available. This keeps INP processing and presentation delay low.
5. Apply `will-change: transform` only on the cursor follower and active pinned layers, and remove it after.
6. Throttle three.js when off-screen: once the hero ScrollTrigger leaves the viewport, drop the render rate or pause. rAF already stops in hidden tabs.
7. Cap the DPR for the canvas (e.g. `Math.min(devicePixelRatio, 1.5–2)`), and lower it adaptively if frame time stays above about 20 ms. This fits the existing RTX 3050 Ti target while protecting laptops on battery.

### Gaps
- No authoritative (GSAP/three.js) source was found prescribing a DOM↔WebGL event bus. The pattern above is an engineering synthesis.
- `gsap.context`'s `contextSafe` is not covered on the vanilla docs page (it appears in React's `useGSAP`). For vanilla code, `self.add('name', fn)` is the documented way to include event-handler animations.
- I did not fetch the web.dev "Optimize INP" guide, so the specific yielding recommendations (`scheduler.yield`, breaking up long tasks) are not sourced in these notes.
- Whether three.js r186's `WebGPURenderer` interacts differently with an external `gsap.ticker`-driven render call, versus `renderer.setAnimationLoop`, was not verified. WebGPURenderer may require `await renderer.init()` before the first render.
