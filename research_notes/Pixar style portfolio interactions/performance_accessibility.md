# Performance, accessibility and usability guardrails for heavy playful animation and a live WebGPU character on a developer portfolio

Research date: 12 December 2026. Stack in scope: Vite + vanilla JS, GSAP + ScrollTrigger, Lenis, three.js r186 WebGPURenderer (WebGL2 fallback), a live character at 10–30 fps on a laptop RTX 3050 Ti, Cycles-rendered image-sequence fallbacks, 3D project dioramas, device tiers off / tap / auto.

Source-quality note: W3C, MDN, web.dev, Google Search Central, the gpuweb wiki, WebKit Bugzilla and NN/g are primary sources. Recruiter and portfolio-review numbers come from small, self-selected surveys, often run by vendors, and are mostly about design portfolios, not developer portfolios. Treat them as directional.

## Accessibility: WCAG 2.2 motion criteria, prefers-reduced-motion, vestibular disorders, focus management, decorative canvases, keyboard access to 3D

### Takeaway
Two Level A criteria apply to the whole site no matter how decorative the motion is. Under 2.2.2, any auto-starting motion that lasts more than 5 s alongside other content (an idle character loop, spinning dioramas) needs a pause, stop or hide control. Under 2.3.1, nothing may flash more than 3 times a second. AAA 2.3.3 plus `prefers-reduced-motion` best practice says to remove non-essential motion triggered by interactions (parallax, zoom, character reactions that move things), while colour, opacity and blur changes are not "motion". Overlays need native `<dialog>` semantics, and the character must never fully hide a focused control (2.4.11, AA).

### Cited Findings

#### WCAG 2.2.2 Pause, Stop, Hide (Level A)
- Applies to moving, blinking or scrolling content that "starts automatically", "lasts more than five seconds" and "is presented in parallel with other content". Such content needs a mechanism to pause, stop or hide it unless it is essential. "Five seconds was chosen because it is long enough to get a user's attention." — [W3C Understanding 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)
- Note 2 (non-interference): failing content "can interfere with a user's ability to use the whole page", so all content on the page must meet the criterion, decorative content included. Decorative motion is not exempt. Only *essential* content is, meaning content whose removal "would fundamentally change the information or functionality". — [W3C Understanding 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)
- Preloaders: an animation that is not presented in parallel with other content needs no pause mechanism even if it runs longer than 5 s. Note 4 lets a preload animation count as essential if no interaction can happen during that phase. — [W3C Understanding 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)
- Auto-updating content (content that changes on a timer) has "no five second exception". — [W3C Understanding 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)
- Script-driven animation is in scope: the page lists script techniques SCR22 and SCR33, both of which need a stop or pause mechanism. Canvas is not named specifically. — [W3C Understanding 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)

#### WCAG 2.3.3 Animation from Interactions (Level AAA)
- "Motion animation triggered by interaction can be disabled, unless the animation is essential to the functionality or the information being conveyed." — [W3C Understanding 2.3.3](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)
- Definition of motion animation: "addition of steps between conditions to create the illusion of movement or to give a sense of a smooth transition". It "does not include changes of color, blurring, or opacity", unless those also change perceived size, shape or position. — [W3C Understanding 2.3.3](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)
- Parallax scrolling is the example of non-essential animation. The suggested fix is a site-wide setting that turns off non-essential animation. Sufficient techniques: C39 (CSS `prefers-reduced-motion`), SCR40 (the same query in JS), and a user preference that prevents animation. — [W3C Understanding 2.3.3](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)
- Vestibular reactions include "distraction, dizziness, headaches and nausea". Triggered reactions can include "nausea, migraine headaches, and potentially needing bed rest to recover". — [W3C Understanding 2.3.3](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)

#### WCAG 2.3.1 Three Flashes or Below Threshold (Level A)
- Content may flash no more than 3 times in any one-second period, unless the flash is below the general and red flash thresholds. This applies to all content on the page. — [W3C Understanding 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html)
- Area threshold: concurrent flashing area of no more than 0.006 steradians within any 10° visual field (about 25% of the field). The reference size is 341 × 256 px on a 1024 × 768 screen. — [W3C Understanding 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html)
- A general flash is a pair of opposing changes in relative luminance of 10% or more, where the darker state is below 0.80. A red flash involves saturated red, R/(R+G+B) ≥ 0.8, with a CIE 1976 u′v′ chromaticity distance greater than 0.2. — [W3C Understanding 2.3.1](https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html)
- web.dev recommends testing extreme movement or rapid light-to-dark transitions with PEAT (Photosensitive Epilepsy Analysis Tool). It cites an estimate that 3% of people with epilepsy are photosensitive. — [web.dev Learn Accessibility: Animation and motion](https://web.dev/learn/accessibility/motion)

#### Prevalence and the reduced-motion approach
- "By age 40, over 35% of adults will have experienced some form of vestibular dysfunction." web.dev cites vestibular.org. This is a cumulative figure, not a figure for people currently affected. — [web.dev Learn Accessibility: Animation and motion](https://web.dev/learn/accessibility/motion)
- web.dev lists things to avoid: dark/light flicker, quick movements, infinite animation loops, and non-essential micro-movements. It recommends a screen-level "motion off" toggle that freezes all animation. For reduced-motion users it calls dedicated play/pause controls "the most reliable method", even for animations under 5 s. It suggests considering a no-motion default, because "Even a small amount of motion on the screen can trigger dizziness, blurred vision, or worse." — [web.dev Learn Accessibility: Animation and motion](https://web.dev/learn/accessibility/motion)
- OS settings differ. macOS has "Reduce motion", Android has "Remove animations", and on Windows "Show animations" is on by default and must be turned off. Some settings are opt-in and some opt-out, so web.dev recommends letting users choose on the site as well. — [web.dev Learn Accessibility: Animation and motion](https://web.dev/learn/accessibility/motion)
- Remove "all unnecessary animations", naming parallax scrolling, zooming, background videos and animated gradients. Swap animated images for static versions. If logic depends on animations finishing, use ~1 ms durations rather than `animation: none`. JS must listen for the media query's `change` event and stop running animations. Animation CSS can be loaded conditionally with a `media` attribute. A `Sec-CH-Prefers-Reduced-Motion` client hint exists. Support: Chrome 74, Edge 79, Firefox 63, Safari 10.1. — [web.dev: prefers-reduced-motion (Thomas Steiner)](https://web.dev/articles/prefers-reduced-motion)
- In GSAP, `gsap.matchMedia()` takes a `reduceMotion: "(prefers-reduced-motion: reduce)"` condition. Animations and ScrollTriggers created inside the handler are "reverted automatically" when the query stops matching, and the handler runs again when a condition toggles. GSAP's docs say to "either serve up minimal animation, or no animation at all". — [GSAP docs: gsap.matchMedia()](https://gsap.com/docs/v3/GSAP/gsap.matchMedia())

#### Focus management for animated overlays and modals
- With `showModal()`, the browser makes the rest of the page inert, lets Esc dismiss the dialog (closing only the most recently shown one), and moves focus to the first focusable element. Use `autofocus` to choose initial focus; MDN recommends the close button if nothing else is more immediate. "The `tabindex` attribute must not be used on the `<dialog>` element." "The most robust way to ensure that all users can close the dialog is to include an explicit button." — [MDN: `<dialog>`](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/dialog)
- WCAG 2.4.11 Focus Not Obscured (Minimum), Level AA: "When a user interface component receives keyboard focus, the component is not entirely hidden due to author-created content." Sticky content that fully hides focus fails. A non-modal overlay that doesn't take focus and is positioned over focusable items is "at risk of failing". A "properly constructed modal dialog will always pass." Persistent content the user opened (like a chat widget) can pass if Esc or similar reveals the focused item. 2.4.12 (AAA) asks that no part of the focused item be obscured. — [W3C Understanding 2.4.11](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html)
- Feedback for a user action "must begin within 0.1 seconds of the initial user action." — [NN/g, Animation for Attention and Comprehension (Harley, 2014)](https://www.nngroup.com/articles/animation-usability/)

#### Screen readers, decorative canvases and keyboard access to 3D
These patterns come from search-result excerpts of forums, library docs and vendor reports, not from a W3C standard. Verify before relying on them.
- Canvas content is a "black box" to assistive tech. Text drawn inside a three.js canvas cannot be read by screen readers. — [three.js forum: Accessibility for 3D websites](https://discourse.threejs.org/t/accessibility-for-3d-websites/87092)
- For purely visual graphics, `aria-hidden` on the canvas works, provided an accessible equivalent exists elsewhere. — [Quorum: Accessible Hardware Accelerated Graphics (and WebGL)](https://quorumlanguage.com/tutorials/accessibility/accessibleGraphicsWebGL.html)
- One vendor VPAT gives its 3D canvas `role="img"` with a descriptive `aria-label` and marks decorative layers `aria-hidden="true"`. — [SeekBeak Accessibility Conformance Report](https://seekbeak.com/files/seekbeak-accessibility-conformance-report-vpat2.5-international.pdf)
- For interactive scenes, Needle Engine builds a hidden DOM tree that mirrors the interactive objects with ARIA semantics. — [Needle Engine accessibility docs](https://engine.needle.tools/docs/how-to-guides/accessibility)
- Figma's canvas uses a similar mirror DOM. — [Figma: Building accessibility into a canvas-based product](https://www.figma.com/blog/building-accessibility-into-a-canvas-based-product/)
- In Google's model-viewer testing, VoiceOver and NVDA announced `aria-label` and `aria-roledescription` as expected, but `role="application"` caused those labels to be bypassed. — [google/model-viewer issue #464](https://github.com/google/model-viewer/issues/464)
- Virtual scrolling (moving HTML with JS instead of native scroll) is a known accessibility problem. 14islands advises choosing a scroll library that keeps the native scrollbar. — [14islands: Progressive Enhancement with WebGL and React (2020)](https://14islands.com/blog/progressive-enhancement-with-webgl-and-react)

### Inferences
- **The live character and looping dioramas fall under 2.2.2 (Level A), not just AAA 2.3.3.** An idle loop that starts on load, runs more than 5 s and sits beside content needs a visible pause or stop control. A persistent site-wide "Motion: on / reduced / off" toggle in the header, mapped to the existing off / tap / auto tiers, would satisfy both 2.2.2 and the "user preference" technique for 2.3.3.
- **Mapping for `prefers-reduced-motion: reduce`:** default the tier to "off" (Cycles poster still) or "tap" (plays only on explicit activation).
  - Turn off: Lenis smoothing (it changes the OS scroll rate), parallax, scrubbed camera moves, character locomotion across the screen, and zoom or scale entrances.
  - Keep: opacity and colour crossfades, focus rings, and state feedback of about 100 ms. WCAG's definition excludes colour, opacity and blur changes from "motion".
  - Implement it with `gsap.matchMedia()` conditions so that ScrollTriggers revert automatically when the OS setting changes mid-session.
- **Overlays:** use native `<dialog>` with `showModal()` for project detail overlays, so you get inert background, Esc and initial focus for free. On close, return focus to the trigger; MDN's page did not cover this, so it has to be coded and tested. Pause the hero render loop while a modal is open.
- **Character placement:** the character must never fully cover a focusable control (2.4.11). Two ways to ensure that:
  - Keep it in reserved layout space, with `pointer-events: none` on decorative layers.
  - If it overlaps, use `scroll-padding` or move or hide it when focus lands under it.
- **Canvases:**
  - Mark the decorative hero canvas `aria-hidden="true"` and put the real content (name, role, CTA) in HTML text.
  - Dioramas that act as project links should be a real `<a>` or `<button>` wrapping or overlaying the canvas, with an accessible name. Don't make the canvas itself the focus target with `role="application"`.
  - Keyboard: every pointer-driven 3D interaction (hover-to-react, drag-to-orbit) needs a focus or keypress equivalent, or must be purely decorative.
- **Flashes:** a playful "Pixar" reaction such as a sparkle burst, impact flash or rim-light pulse must stay at or below 3 flashes a second. Large full-screen white or red pops are the risk; check them with PEAT.

### Gaps
- No W3C or MDN guidance written specifically for decorative WebGL/WebGPU canvases. The patterns above come from vendors and forums.
- MDN's `<dialog>` page does not specify where focus goes after close. Browser behaviour should be tested.
- No authoritative prevalence figure for people currently affected by vestibular disorders. The 35% figure is cumulative by age 40.
- Not verified: whether Lenis 1.x keeps the native scrollbar and accessible scroll semantics in every mode. Check the Lenis docs.

## Performance: Core Web Vitals, WebGPU availability, GPU/memory budgets, battery and thermal limits, offscreen pausing, asset budgets, progressive loading, frame pacing

### Takeaway
As of December 2026 the Core Web Vitals thresholds still appear to be LCP ≤ 2.5 s, INP ≤ 200 ms and CLS ≤ 0.1 at the 75th percentile. `<canvas>` is not an LCP-eligible element, so the LCP will be a poster `<img>` or a text block, which makes an HTML-first hero essential. WebGPU reaches about 88% of global users (caniuse/StatCounter, Nov 2026) but is still missing on Firefox for Linux and Android, many Linux Chrome configurations, and Samsung Xclipse Android GPUs. The WebGL2 fallback and image-sequence tier remain mandatory. On mobile, the binding limits are iOS canvas memory caps (roughly 224–384 MB depending on iOS version), Low Power Mode's 30 fps rAF cap, and thermal throttling.

### Cited Findings

#### Core Web Vitals (2026)
- LCP: good ≤ 2.5 s, poor > 4.0 s, measured at the 75th percentile and split by mobile and desktop. Eligible elements are `<img>`, `<image>` inside SVG, `<video>` (poster or first frame), elements with a `url()` background image, and block-level text. Canvas and WebGL are not listed. Chromium excludes opacity-0 elements, elements covering the full viewport (treated as background), and low-entropy placeholder images. Page last updated 4 Sep 2025. — [web.dev: LCP](https://web.dev/articles/lcp)
- INP: good ≤ 200 ms, needs improvement 200–500 ms, poor > 500 ms (p75). It measures input delay, processing and presentation delay for clicks, taps and key presses only; scrolling and hovering are not counted. Long main-thread tasks cause input delay. Last updated 2 Sep 2025. — [web.dev: INP](https://web.dev/articles/inp)
- CLS: good ≤ 0.1, poor > 0.25. Session windows have gaps under 1 s and last at most 5 s. Shifts within 500 ms of a discrete input are flagged `hadRecentInput`; scrolls do not count as input. Animating `transform` avoids layout shifts. — [web.dev: CLS](https://web.dev/articles/cls)
- 2026 status: credible secondary sources say the thresholds are unchanged in 2026 (2.5 s / 200 ms / 0.1) and no metric has been added since INP replaced FID in March 2024. Several SEO blogs claim a tightened LCP or a new "Smoothness" metric, but I could not verify any primary Google announcement. — [Metadigital: Core Web Vitals in 2026](https://www.metadigital.co.nz/core-web-vitals-in-2026-what-they-measure-and-whats-actually-worth-fixing/); conflicting claims in [bloggersideas](https://www.bloggersideas.com/?p=2161976) and [overthetopseo](https://www.overthetopseo.com/?p=61141)
- Load time and bounce: bounce probability rises 32% as page load time goes from 1 s to 3 s, and 90% from 1 s to 5 s (Google/SOASTA, 2017). — [Think with Google: page load time statistics](https://thinkwithgoogle.com/data/page-load-time-statistics); [Deloitte, Milliseconds Make Millions](https://www2.deloitte.com/content/dam/Deloitte/ie/Documents/Consulting/Milliseconds_Make_Millions_report.pdf)

#### WebGPU availability (with dates)
- web.dev announced on 25 Nov 2025 (François Beaufort) that WebGPU is supported in Chrome, Edge, Firefox and Safari. Even then, Linux, Firefox for Android and Intel Macs were still in progress. — [web.dev: WebGPU is now supported in major browsers](https://web.dev/blog/webgpu-supported-major-browsers)
- gpuweb Implementation Status wiki (last edited 2 Oct 2026), Chromium:
  - Windows (Direct3D 12 required, per the web.dev post), macOS and ChromeOS since Chrome 113.
  - Android 12+ on ARM, Qualcomm and Intel GPUs since Chrome 121. Imagination GPUs on Android 16+ since Chrome 139. Samsung Xclipse is "TBD".
  - Linux: Intel Gen12+ since Chrome 144; NVIDIA (driver 535.183.01+) on Wayland since Chrome 147. Everything else on Linux, and Windows ARM64, is behind a flag.
  - — [gpuweb wiki: Implementation Status](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status)
- Same wiki, Firefox and Safari:
  - Firefox: Windows since 141. Apple Silicon macOS since 145 (macOS 26+), then since 147 on all macOS versions. Intel Macs and Linux in Nightly only; Mozilla expects to ship on Linux in 2026. Android is behind a flag and off by default.
  - Safari 26: macOS, iOS, iPadOS and visionOS, enabled by default.
  - — [gpuweb wiki: Implementation Status](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status)
- caniuse (StatCounter usage data for Nov 2026): 88.46% global (86.74% full + 1.72% partial).
  - Safari desktop is marked "partial" for 26.0–27.3, with no explanation; Safari iOS 26.0–27.2 is supported.
  - Samsung Internet is supported from version 24. Firefox for Android is disabled by default.
  - Conflict: the caniuse summary lists Firefox desktop as "disabled by default", which contradicts the gpuweb wiki (shipping on Windows since 141). Treat the wiki as authoritative. caniuse may be flagging platform-partial support.
  - — [caniuse: WebGPU](https://caniuse.com/webgpu)

#### Battery, thermal limits and frame pacing
- `requestAnimationFrame` callbacks "are paused in most browsers when running in background tabs or hidden `<iframe>`s, in order to improve performance and battery life". The callback rate "will generally match the display refresh rate" (60, 75, 120 or 144 Hz). Use the timestamp argument to compute progress, "otherwise, the animation will run faster on high refresh-rate screens". — [MDN: requestAnimationFrame](https://developer.mozilla.org/en-US/docs/Web/API/Window/requestAnimationFrame)
- iOS Low Power Mode throttles rAF to about 30 fps. A WebKit engineer (2020) called this intentional, and the iOS 13 behaviour (rAF uncapped at 90 fps) a bug. — [WebKit Bug 215745](https://bugs.webkit.org/show_bug.cgi?id=215745)
- A 2024 WebKit report says CSS and WAAPI animations are also capped in Low Power Mode (30 fps; 60 fps on 120 Hz devices). Animation that steps a fixed amount per frame runs at half speed there. — [Motion: When browsers throttle requestAnimationFrame](https://motion.dev/magazine/when-browsers-throttle-requestanimationframe); [WebKit Bugzilla](https://bugs.webkit.org/show_bug.cgi?id=281429)

#### GPU and memory budgets (mobile)
- iOS "Total canvas memory use exceeds the maximum limit" is the clearest hard limit. Reported caps: 384 MB on iOS 15 (lower on older versions, possibly device-specific), 224 MB on iOS 12, and 256 MB in a WebKit bug. Setting a released canvas's width and height to 0 reportedly frees the memory. — [pqina](https://www.pqina.nl/blog/total-canvas-memory-use-exceeds-the-maximum-limit/); [Apple Developer Forums 112218](https://developer.apple.com/forums/thread/112218); [WebKit Bug 190280](https://bugs.webkit.org/show_bug.cgi?id=190280)
- Separately, the whole page can hit the iOS process limit and be killed; one report saw termination at about 1.25 GB on an iPad Air 3 (iOS 14.2). Texture-heavy WebGL pages can get stuck in kill-and-reload loops (open WebKit bug). — [WebKit Bug 195325](https://bugs.webkit.org/show_bug.cgi?id=195325); [Apple Developer Forums](https://developer.apple.com/forums/thread/668999); [WebKit Bug 300782](https://bugs.webkit.org/show_bug.cgi?id=300782)
- Forum budgets range from about 16–120 MB per scene to "hundreds of MB", and other posters dispute them. No authoritative mobile VRAM budget exists. — [three.js forum: Issues with complex scene on iOS](https://discourse.threejs.org/t/issues-with-complex-scene-on-ios/46356)

#### Asset budgets and techniques
- Codrops, "Building Efficient Three.js Scenes" (Niccolò Fanton, ~Feb 2025), demo scene and settings:
  - The scene has 27 meshes, about 40k triangles and 2.1 MB of total assets, and holds a stable frame rate.
  - DPR is capped at 1 on desktop and 1.5 on mobile via `Math.min(cap, devicePixelRatio)`, and multiplied by 0.8 when FPS drops.
  - Textures use power-of-two sizes up to 1024. `gltfjsx -S -T` (simplify + Draco + resize) cut one asset by about 90%.
  - Disable antialiasing when using post-processing or when performance drops; post-processing is the first thing to drop.
  - Use environment maps instead of many dynamic lights.
  - The render loop is toggled off when `document.hidden` is true.
  - The adaptive monitor uses FPS bounds of 30–500.
  - — [Codrops](https://tympanus.net/codrops/2025/02/11/building-efficient-three-js-scenes-optimize-performance-while-maintaining-quality/)
- Gaussian splats:
  - SPZ files are about 90% smaller than PLY (about 25 MB vs 250 MB for a "fairly rich scene"). — [Scaniverse: SPZ](https://scaniverse.com/spz)
  - SPZ 4 adds a quality setting to tune the same scene for mobile viewers, and a header readable without decompression (point count, SH degree). — [Niantic Spatial: SPZ 4](https://www.nianticspatial.com/blog/spz4)
  - Raw cost is 236 bytes per Gaussian at SH degree 3. glTF EXT_meshopt gives 4–8× compression and Qualcomm L-GSC 5–10×. For mobile, Khronos recommends partial online decoding to cut GPU memory and I/O. — [Khronos SIGGRAPH 2026: From Splats to Worlds](https://www.khronos.org/developers/linkto/from-splats-to-worlds-slides-sigg26)
  - A 3DGS compression survey notes that storage and memory demands make 3DGS "impractical" for mobile and headsets. It separates compression (bytes) from compaction (fewer Gaussians). — [arXiv 2407.09510](https://arxiv.org/abs/2407.09510)
- Device detection: 14islands found no reliable way to feature-detect a powerful device; browsers can report WebGL support and still perform poorly. They used screen size as a rough proxy, which "may or may not be true". They also note that uploading large images to the GPU causes scroll jank, and that preloaders hurt conversion. — [14islands (2020)](https://14islands.com/blog/progressive-enhancement-with-webgl-and-react)

### Inferences
- **LCP strategy:** a canvas cannot be the LCP element, so make the hero's first Cycles frame an `<img>` with `fetchpriority="high"`, explicit width and height, and opacity 1. The name and role headline in HTML is a second LCP candidate. Start the WebGPU canvas afterwards and crossfade over the poster with opacity only, so there is no layout shift. Do not start the poster at opacity 0, which makes it ineligible as LCP.
- **INP risk:** the risk is main-thread work during clicks and taps: shader and pipeline compilation on first interaction, GLB decode, GSAP timeline construction, and heavy per-frame JS in the same frame as an input.
  - Precompile materials before first interaction. three.js offers async compile helpers; check their availability and naming in r186.
  - Decode assets in workers (meshopt, KTX2 transcoder, splat decode).
  - Keep handlers to cheap state changes, and let the render loop pick up the change on the next frame.
- **CLS:** reserve each canvas's box with CSS `aspect-ratio` or fixed dimensions before load, and animate only `transform` and `opacity`.
- **WebGPU detection:** `navigator.gpu` plus a successful `requestAdapter()` is the gate; fall back to WebGL2 and then to the image sequence. Expect the fallback path on:
  - Firefox for Android and Linux
  - most Linux Chromium setups other than Intel Gen12+ and NVIDIA on Wayland
  - Samsung Xclipse phones
  - Android below 12
  - Windows ARM64 Chrome
- **Frame pacing:** the character runs at 10–30 fps on an RTX 3050 Ti laptop GPU, so a live render on mid-range phones is unlikely to be acceptable. The "auto" tier should choose the Cycles image sequence on phones and on any device that misses a frame-time target in a short warm-up window. Further guardrails:
  - Drive animation from the rAF timestamp (Low Power Mode halves the rAF rate).
  - Render on demand when the character is idle and its pose hasn't changed.
  - Cap DPR (about 1–1.5) and step it down by about 20% when FPS falls below target (the Codrops pattern).
  - Drop post-processing first.
- **Pausing:** stop the render loop (`renderer.setAnimationLoop(null)`) when:
  - the hero or diorama canvas leaves the viewport (IntersectionObserver)
  - `document.visibilityState === 'hidden'` (browsers pause rAF, but GSAP or Lenis loops and worker decoding may keep running)
  - a modal is open
  - motion is set to off

  Only one diorama should render at a time.
- **Memory budget:** keep the total GPU footprint (textures, render targets, splat buffers) well under the oldest documented iOS canvas cap of about 224 MB. Planning for about 150 MB or less on iOS leaves headroom (this is an inference, not a published number).
  - Arithmetic: a 2048² RGBA8 texture is 16 MiB uncompressed, about 21 MiB with mipmaps. KTX2 GPU-compressed formats stay compressed in VRAM, which is the main reason to use them.
  - Splats at about 236 B per Gaussian raw: 500k Gaussians is about 118 MB before compaction, too large for the phone tier.
- **Download budget (inference, no authoritative number found):** the hero's critical path should be the poster image plus HTML/CSS. The live character's GLB, KTX2 textures and splats should load only after LCP and first interaction readiness, behind tier detection.

### Gaps
- No primary Google source fetched confirming 2026 thresholds; secondary sources agree on 2.5 s / 200 ms / 0.1.
- No published, authoritative GPU memory budget for mid-range Android phones or laptops; no measured battery or thermal data comparing WebGPU vs WebGL for a character-sized scene.
- KTX2/Basis, meshopt and GLB size budgets: I found no authoritative numeric budget (e.g. "hero GLB ≤ X MB"). Don McCurdy's ["Choosing texture formats for WebGL and WebGPU applications"](https://www.donmccurdy.com/2024/02/11/web-texture-formats/) appeared in the results but was not read this session.
- Why caniuse marks desktop Safari 26–27 as "partial" was not explained on the page.
- The gpuweb wiki was last edited on 2 Oct 2026, so it may miss October–December 2026 changes, such as Firefox shipping on Linux.
- No source fetched on WebGPU-specific frame pacing in three.js r186, such as how `setAnimationLoop` behaves when the canvas is offscreen.

## Usability: how recruiters and hiring managers consume portfolios, novelty and loaders, scroll-jacking, characters covering content, how often reactions should fire

### Takeaway
Reviewers skim. In a November 2026 survey, 65% of design hiring decision-makers spent under 4 minutes on a first open, and 35% said they stop reading when a portfolio uses heavy animation or scroll effects. Only 40% said visual ambition matters, and 75% stop at a broken link. NN/g's research is consistent: scroll-jacking disorients and frustrates goal-oriented users, animation should usually run 100–500 ms, and the more often an animation fires, the shorter and subtler it should be. I found no study that sets a numeric cooldown for reactive animations, so those limits have to be inferred.

### Cited Findings

#### How reviewers consume portfolios
- UXfolio "State of UX Portfolios 2026" (article dated 27 Nov 2026; 100+ hiring decision-makers plus 8 in-depth interviews; vendor source, design roles):
  - Time and behaviour:
    - 65% spend under 4 minutes on first open; one director spends "one or two minutes" when screening 300–500 applicants.
    - 78% rely on the portfolio and case studies over CV or employers.
    - 73% open the case study closest to the role.
    - 5 of 8 interviewees review portfolios on phones.
  - Red flags:
    - 75% stop at a broken link.
    - 61% stop at a password wall with no password.
    - 55% treat low visual quality as a red flag.
    - 35% stop reading when a portfolio uses heavy animation or scroll effects.
  - Preferences: only 40% say visual ambition matters; 72% prefer a website over other formats; many want "personality added in small doses".
  - — [UXfolio blog](https://blog.uxfol.io/?p=632413)
- Other designer-oriented figures: 54% of design managers spend 5–10 minutes on a portfolio and 11% more than 10 minutes (from a search excerpt). One hiring manager reviews 10–20 portfolios in a sitting. — [UX Collective](https://uxdesign.cc/ever-wonder-how-recruiters-look-at-your-design-portfolio-cc8dd1ecb698); [Glassdoor Design](https://medium.com/glassdoor-design/nailing-the-portfolio-review-cd226a37e4e5)
- Developers: a 2021 Profy.dev survey (60+ responses from 300+ recruiters and React team leads contacted) found that "The overwhelming majority of hiring managers look at your website". The most common answer on whether lacking one hurts was "It depends". No percentages or time-on-page figures were reported. — [Profy.dev on DEV](https://dev.to/profydev/this-survey-among-60-hiring-managers-reveals-don-t-waste-your-time-on-a-react-portfolio-website-17ge)
- Résumé skim time: Ladders' 2018 eye-tracking update measured an average initial résumé screen of 7.4 s, up from about 6 s in 2012. Cluttered layouts with multiple columns and little white space performed worst. ERE criticised it for not disclosing sample size or recruiter experience. — [HR Dive](https://www.hrdive.com/news/eye-tracking-study-shows-recruiters-look-at-resumes-for-74-seconds/541582/); [ERE critique](https://www.ere.net/articles/is-the-6-second-resume-scan-a-myth)

#### Loaders and waiting
- NN/g response-time limits (Nielsen, 1993, updated 2014):
  - 0.1 s feels instant.
  - 1 s keeps flow, but delays beyond it need a "working" indicator.
  - About 10 s is the attention limit; users drift to other tasks.
  - Beyond 10 s, use a percent-done indicator and a visible way to cancel.
  - — [NN/g: Response Times, The 3 Important Limits](https://www.nngroup.com/articles/response-times-3-important-limits/)
- 14islands avoids preloaders and pre-rendered textures where speed matters, because they hurt conversion. — [14islands](https://14islands.com/blog/progressive-enhancement-with-webgl-and-react)

#### Scroll-jacking
- NN/g usability testing (Sara Paul, 6 Aug 2023):
  - Most participants were at least mildly disoriented; some clicked away or refreshed. Long and horizontal scroll-jacks were the worst.
  - Scroll rates that were too fast made users miss content; rates that were too slow tired them.
  - Animated text combined with an altered scroll rate caused the most severe problems.
  - Task-oriented users were least tolerant.
  - Guidelines: use it only for functional value, keep important content out of it, never change scroll direction, mix it with normal scrolling, avoid it on mobile, use it only below the fold, and test the scroll rate.
  - Conclusion: scroll-jacking causes more pain than benefit even when done well.
  - — [NN/g: Scrolljacking 101](https://www.nngroup.com/articles/scrolljacking-101/)
- Parallax and scroll-jacking effects are "frequently frustrating, dizzying, and annoying". — [NN/g: Animation Duration (Laubheimer, 2020)](https://www.nngroup.com/articles/animation-duration/)
- In NN/g's scroll-fading research, fades longer than 500 ms were too slow; users scrolled past elements before the fade finished. — [NN/g: Scroll Fading 101](https://www.nngroup.com/articles/scroll-fading-101/)

#### Duration, frequency and attention
- NN/g (Page Laubheimer, 9 Feb 2020) on durations:
  - Most UI animations should take 100–500 ms.
  - Simple feedback takes about 100 ms; modal-sized changes 200–300 ms. 400 ms is "very slow"; avoid 500 ms and above.
  - Entrances should be slightly longer than exits (e.g. 300 ms in, 200–250 ms out).
  - Animations are more often too long than too short.
  - — [NN/g: Animation Duration](https://www.nngroup.com/articles/animation-duration/)
- Same article on frequency and annoyance:
  - "the more frequent the animation, the more subtle and shorter you'll want it to be."
  - Hover-triggered previews need a slight delay so moving the mouse doesn't set off a flurry of animations.
  - A long animation is "very likely to be annoying with repetition".
  - At 500 ms or more animations "become cumbersome and annoying".
  - — [NN/g: Animation Duration](https://www.nngroup.com/articles/animation-duration/)
- NN/g (Aurora Harley, 21 Sep 2014) on attention:
  - Motion in peripheral vision triggers a stimulus-driven shift of attention.
  - Animations seen repeatedly become obstructions; "Users do not want to wait and watch a lengthy animation sequence over and over again."
  - "Employ animations sparingly and only when they add meaning to the interaction."
  - — [NN/g: Animation for Attention and Comprehension](https://www.nngroup.com/articles/animation-usability/)
- Moving UI elements attract attention, "often" distracting users from their primary goals. — [NN/g video: Distracting Animations](https://www.nngroup.com/videos/distracting-animations/)

### Inferences
- **Who visits:** the audience is skimming, often comparing several candidates, sometimes on phones. In design reviewers' own words, a third will abandon heavy animation or scroll effects. A developer portfolio's live character has to earn its place in the first seconds without delaying anything.
- **Within about 1 s of first paint, with no loader gate, the visitor should see:** name, role, 1–2 project entry points, and a résumé/contact CTA, all as HTML. The character loads progressively beside that, never in front of it.
- **Loaders:** never block content behind a full-screen preloader. If any asset wait is user-visible (for example, opening a diorama), show progress past about 1 s and offer a still or skip past about 10 s.
- **Scroll:**
  - Keep native scroll direction and rate on mobile.
  - Treat Lenis smoothing as mild scroll-jacking: keep lerp gentle on desktop, disable it on touch and under reduced motion.
  - Never pin or scrub through project text or CTAs. Pinned or scrubbed sequences belong below the fold, should be short, and must be skippable.
- **Reaction frequency (inference from NN/g's frequency principle; no numeric study found):**
  - Large "performances" (the character waves, jumps or comments): at most once per session per trigger, stored in `sessionStorage`. A small idle variant is fine afterwards.
  - Hover reactions: about 150–300 ms of hover intent before firing; a cooldown of several seconds per target; under about 300–400 ms each.
  - Click feedback: starts within 100 ms, every time, but subtle (squash-and-stretch on the clicked element, not a full-character routine).
  - Global cap: no more than one character reaction in flight at a time. Ignore triggers while the user is actively scrolling or typing.
- **Covering content:** a character overlapping CTAs harms task-focused skimmers and risks WCAG 2.4.11. Position it in reserved space, never over nav, project cards or the résumé button, and give decorative layers `pointer-events: none`.

### Gaps
- No rigorous study found on developer (not designer) portfolio time-on-page or on what engineering hiring managers look at first. Profy.dev (2021) gave no numbers.
- No empirical data on the optimal cooldown or repetition count for reactive mascot animations on websites. The "once per session" and cooldown numbers above are inferences from NN/g principles.
- The UXfolio 2026 survey is vendor-run with about 100 respondents, and its full methodology report was not accessed.
- I found no study on how long recruiters tolerate a WebGL preloader specifically.

## Fallback design: posters and stills, reduced low-tier experiences, no-JS content, SEO for WebGL-heavy pages

### Takeaway
Build HTML-first with progressive enhancement in three layers: readable no-JS HTML, then JS without WebGL, then full WebGPU/WebGL. Google indexes only what appears in the rendered HTML and discovers links only through `<a href>`, so anything that exists only inside a canvas is invisible to search and screen readers. Cycles poster stills serve as the LCP element, the reduced-motion and "off" tier asset, and the no-WebGPU fallback all at once.

### Cited Findings
- 14islands (David Lindkvist, 9 Oct 2020) uses three tiers:
  1. No JS: readable server-rendered HTML; the site "even renders without Javascript support".
  2. JS without WebGL: richer hovers.
  3. WebGL: full effects.

  A single persistent global canvas replaces DOM `<img>` elements with WebGL meshes on mount, keeping WebGL details out of UI components. Server-side rendering is credited for both SEO and accessibility. — [14islands](https://14islands.com/blog/progressive-enhancement-with-webgl-and-react)
- How Google handles JS pages:
  - Google renders pages with an "evergreen version of Chromium" after a render queue that can take "a few seconds or longer".
  - It "can only see content that's visible in the rendered HTML".
  - It discovers links only via `<a>` with `href`; fragment routes (`#/x`) are bad practice and the History API should be used instead.
  - Server-side or pre-rendering is "still a great idea"; "not all bots can run JavaScript".
  - — [Google Search Central: JavaScript SEO basics](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics)
- `<img>` and `<video>` posters are LCP-eligible; canvas is not listed. Full-viewport and low-entropy images are excluded. — [web.dev: LCP](https://web.dev/articles/lcp)
- For reduced motion, swap animated images for static ones and load animation CSS conditionally. — [web.dev: prefers-reduced-motion](https://web.dev/articles/prefers-reduced-motion)
- A preloader not presented alongside other content is exempt from 2.2.2. Looping hero motion beside content is not. — [W3C Understanding 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)

### Inferences
- **Tier mapping:**
  - **off:** HTML + Cycles poster stills (an `<img>`, not a full-viewport CSS background, so it can be LCP); no Lenis, no ScrollTrigger scrubs. Default for `prefers-reduced-motion`, Save-Data, no WebGPU/WebGL2, and the no-JS case.
  - **tap:** posters plus image-sequence or live playback only on explicit activation, with a visible pause.
  - **auto:** live WebGPU character after LCP, with adaptive DPR, an offscreen pause, and automatic demotion to the image sequence if a warm-up frame-time test fails.
- **No-JS / SEO checklist:**
  - All project titles, summaries, tech stacks, links (`<a href>` to real URLs, not `#` routes), résumé and contact details exist in the initial HTML.
  - Each diorama has an HTML caption and link.
  - Give poster images meaningful `alt` text, or `alt=""` if they are decorative and the adjacent text carries the meaning.
  - Use the Rich Results Test or URL Inspection to confirm the rendered HTML.
- **Image sequences:** run them at a modest frame count and resolution. Treat them as motion under 2.2.2 if they auto-play for more than 5 s.

### Gaps
- No Google source fetched that explicitly addresses canvas or WebGL content; the conclusion that canvas text is not indexed is inferred from "only content visible in the rendered HTML".
- No studio write-ups from Lusion or Active Theory on fallback tiers were found; only 14islands (2020) was retrieved.

## Testing: tools and methods for measuring all of this

### Takeaway
Measure Core Web Vitals in the field at p75, split by mobile and desktop. In the lab, use the Chrome DevTools Performance panel for long tasks and INP. Use three.js `renderer.info` for draw calls, triangles and live geometries and textures. Capture frames with Spector.js (WebGL2 path) and WebGPU Inspector (WebGPU path). Use PEAT for flashes, and emulate `prefers-reduced-motion` plus keyboard-only and screen-reader passes for accessibility.

### Cited Findings
- `renderer.info.render` reports draw calls and triangles for the current frame; `renderer.info.memory` reports active geometries and textures.
  - Counters reset on each `render()` call by default; with several passes, set `autoReset = false` and call `reset()` once per frame.
  - A May 2026 forum thread reports inflated numbers with shadow maps enabled under manual reset.
  - Memory counts are counts of uploaded objects, not bytes, and only fall after `dispose()`.
  - — [three.js docs: Info](https://threejs.org/docs/pages/Info.html); [three.js forum: WebGLRenderer.info and autoReset](https://discourse.threejs.org/t/webglrenderer-info-and-autoreset/91823); [three.js manual: How to dispose of objects](https://threejs.org/manual/en/how-to-dispose-of-objects.html)
- WebGPU Inspector (Brendan Duncan) is engine-independent:
  - Captures all WebGPU commands for a frame.
  - Plots frame times and GPU object counts over time.
  - Chrome Web Store version 1.0.1 (updated 3 Mar 2026); Firefox add-on 1.5.0 (updated 7 Jul 2026, MIT).
  - The README says it is in active development.
  - — [GitHub: webgpu_inspector](https://www.github.com/brendan-duncan/webgpu_inspector); [Chrome Web Store](https://chromewebstore.google.com/detail/holcbbnljhkpkjkhgkagjkhhpeochfal); [Firefox Add-ons](https://addons.mozilla.org/firefox/addon/webgpu-inspector/)
- Other tools used in the Codrops article:
  - Spector.js, a Chrome/Firefox extension that records each draw call and captures a frame (WebGL).
  - stats.js for FPS and frame time.
  - The Chrome DevTools Performance panel, for short CPU, GPU and memory recordings around interactions.
  - — [Codrops](https://tympanus.net/codrops/2025/02/11/building-efficient-three-js-scenes-optimize-performance-while-maintaining-quality/)
- Field metrics should be read at the 75th percentile, split by mobile and desktop. INP counts only clicks, taps and keys. — [web.dev: LCP](https://web.dev/articles/lcp); [web.dev: INP](https://web.dev/articles/inp)
- Use PEAT to test flashing and rapid light/dark transitions. — [web.dev Learn Accessibility: motion](https://web.dev/learn/accessibility/motion)
- Google's Rich Results Test and URL Inspection Tool show the rendered HTML Googlebot sees. — [Google Search Central: JavaScript SEO basics](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics)

### Inferences
- **Test matrix** (each tier × each device class):
  - Devices: RTX 3050 Ti laptop on battery and plugged in; a mid-range Android phone (Chrome; plus Firefox Android, which forces the WebGL path); an iPhone on iOS 26 in Low Power Mode; and a Linux or Firefox desktop for the non-WebGPU fallback.
  - Record in each run: LCP element and time, INP on character and diorama interactions, CLS, steady-state frame time, `renderer.info.memory` before and after navigating between dioramas (should return to baseline, proving `dispose()` works), and tab-hidden or scrolled-away CPU/GPU usage (should be about 0).
- **Accessibility pass:**
  - Toggle reduced motion with OS settings or DevTools rendering emulation; confirm GSAP and Lenis revert live.
  - Tab through the page to confirm the character never fully hides focus and that the dialog traps focus and restores it.
  - Run axe or Lighthouse accessibility audits for automated checks (not researched in this session; see Gaps).
- **Thermal test:** run the live character for 5–10 minutes on the laptop on battery and on a phone, and log frame-time drift. Throttling shows up as a gradual increase in frame time.

### Gaps
- Lighthouse, WebPageTest and axe documentation were not fetched this session, so specifics are not cited here (e.g. Lighthouse's handling of WebGL, WebPageTest's GPU and device options, and axe rules relevant to canvas).
- No source found on measuring GPU memory in bytes for WebGPU in three.js r186. `renderer.info` gives counts only.
- I found no citable methodology for measuring battery drain per minute of WebGL/WebGPU rendering in browsers.
