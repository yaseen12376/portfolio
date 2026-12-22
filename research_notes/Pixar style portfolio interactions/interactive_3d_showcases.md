# Interactive 3D project showcases on the web, and how a host character can interact with them

Research date: 12 December 2026. Sources weighted to 2023–2026. Every fact below has an inline source. Items marked "API reference" cite stable three.js documentation pages that I did not re-fetch this session. Where a source is the studio's own write-up, it is labelled as such.

---

## Q1. Which award-winning sites present work or products as interactive 3D scenes or dioramas, and which interactions do they use?

### Takeaway
The leading 2024–2026 examples (Igloo Inc, Messenger and Summer Afternoon by Abeto, Bruno Simon's 2025 folio, Lusion's Oryzo and v3, 6G Studio) keep each project in one persistent three.js scene. Scroll moves the camera or drives the reveals, the cursor triggers small reactive effects, and clicks change the state of objects. Studios build much of the UI inside WebGL rather than the DOM. They get their look from custom shaders (SDF text, outlines, palette atlases, chromatic-aberration transitions) more than from heavy generic post-processing, and they cut expensive effects such as depth of field on mobile.

### Cited Findings

**Igloo Inc (Abeto with Bureaux). Awwwards Site of the Year and Developer Site of the Year 2024**
- Won both Site of the Year and Developer Site of the Year at the Awwwards Annual Awards 2024. A juror praised how it blends "an immersive 3d experience with an easy to navigate, scroll interaction." — [Awwwards SOTY 2024](https://www.awwwards.com/annual-awards-2024/site-of-the-year); [Developer SOTY 2024](https://awwwards.com/annual-awards-2024/developer-site-of-the-year)
- Also a Webby winner or nominee (2026) for Best Visual Design – Aesthetic. Bureaux entered it and Abeto is credited on the team. — [Webby Awards](https://winners.webbyawards.com/2026/websites-and-mobile-sites/features-design/best-visual-design-aesthetic/361001/igloo-inc)
- Stack: three.js, three-mesh-bvh, Svelte, GSAP, Vite and vanilla JS. Houdini and Blender for 3D. The case study does not mention WebGPU. — [Awwwards Igloo Inc case study](https://awwwards.com/igloo-inc-case-study.html)
- Interaction model: navigation is scroll-driven, and each project is an object encased in ice that you scroll past. In the links section, selecting an external link makes the particles form a different volume shape. Particles change colour with their speed, and sound is synced to particle movement. — [Awwwards Igloo Inc case study](https://awwwards.com/igloo-inc-case-study.html)
- Scene transitions combine chromatic aberration, a "tech displacement" and a frost effect. Camera moves are planned with "previs" animations, for example the camera's journey to the footer particles. — [Awwwards Igloo Inc case study](https://awwwards.com/igloo-inc-case-study.html)
- UI is rendered in WebGL: glitch effects come from a simple shader, which avoids HTML/CSS clipping and masking. Text scrambles work by "adjusting the offset of the SDF texture," which avoids style recalculation on every change. The page says "Implementing UI in WebGL can unlock a range of high-performance effects." — [Awwwards Igloo Inc case study](https://awwwards.com/igloo-inc-case-study.html)
- Custom tooling: a procedural ice-crystal growth algorithm, a VDB volume exporter that is more compact than image slices, a fluid simulation, and in-browser tools to hot-update shaders, textures and models. Textures and shaders are loaded and compiled in the background. — [Awwwards Igloo Inc case study](https://awwwards.com/igloo-inc-case-study.html)
- Abeto also posted the landing page to the three.js forum's showcase. — [three.js forum: Landing Site – Igloo Inc](https://discourse.threejs.org/t/landing-site-igloo-inc/67249)

**Messenger by Abeto (2025), a tiny-planet "miniature world"**
- A browser game set on a small sphere you can walk around. Its areas include a neighbourhood, a beach, a forest and a factory. The world was modelled as an unwrapped cube and then mapped to a sphere to reduce distortion. A physics system "constantly pulls you toward the planet's core." — [Awwwards Messenger case study](https://www.awwwards.com/messenger.html)
- Camera: an over-the-shoulder "smart camera" with collision so it doesn't clip walls in narrow alleys. Input is one finger on mobile and mouse-only on desktop. — [Awwwards Messenger case study](https://www.awwwards.com/messenger.html)
- NPCs walk around, talk in speech bubbles and have 3D positional sound. A guitar-playing NPC gets louder as you approach, which helps you find him. Clothes change colour when wet and dry gradually. — [Awwwards Messenger case study](https://www.awwwards.com/messenger.html)
- Look: a custom outline system controls "thickness, color, and transparency" per pixel for a hand-drawn feel. A 16×16 colour-atlas texture holds every colour, so the mood of the whole world can change at once. — [Awwwards Messenger case study](https://www.awwwards.com/messenger.html)
- UI is built directly in WebGL. Text glyphs are generated with WebAssembly and rendered by the GPU instead of MSDF fonts. — [Awwwards Messenger case study](https://www.awwwards.com/messenger.html)
- Performance: a four-level custom LOD that preserves silhouettes. Unused assets are cleared from memory because iOS Safari kills pages over its memory limit. Character model updates are "dripped" over several frames to avoid stutter. — [Awwwards Messenger case study](https://www.awwwards.com/messenger.html)
- Stack (secondary sources): three.js and three-mesh-bvh, Houdini and Blender, no game engine. Runs on desktop and mobile at messenger.abeto.co. — [Korben (DE)](https://korben.info/de/messenger-abeto-brieftraeger-mini-planet.html); [GamingPH](https://gamingph.com/2025/09/messenger-a-free-short-game-where-a-kid-delivers-messages-in-a-small-round-world-playable-in-browser); [Latent Space notes](https://nbaradar.github.io/the-latent-space/Notes-+-Research/Philosophy-+-Sociology/Messenger---Web-Browser-Game)

**Bruno Simon, folio 2025 (Awwwards case study, March 2026)**
- Projects are split into client work and "the Lab." The interface is built from 3D models rather than HTML, so menus live in the scene. Clicking, scrolling, keyboard, touch and gamepad are all re-implemented in 3D, with sound cues for UI actions. — [Awwwards: Bruno's portfolio case study](https://www.awwwards.com/brunos-portfolio-case-study.html)
- Written in TSL. It runs on WebGPU "when available" and falls back otherwise. — [Awwwards: Bruno's portfolio case study](https://www.awwwards.com/brunos-portfolio-case-study.html)
- Authoring trick: Blender naming conventions and Empties define physics bodies, collision shapes, respawn points and area boundaries. Leaves in front of the car shrink so the path ahead stays visible. — [Awwwards: Bruno's portfolio case study](https://www.awwwards.com/brunos-portfolio-case-study.html)
- Performance: instancing, about 78,400 single-triangle grass blades merged into one geometry, colours from a palette texture via UVs, ETC1S/UASTC textures and Draco. On mobile the preset disables water blur and depth of field and uses smaller shadow maps. — [Awwwards: Bruno's portfolio case study](https://www.awwwards.com/brunos-portfolio-case-study.html)

**Lusion: v3 site and Oryzo (2025–2026)**
- Lusion v3's Awwwards inspiration entries show a scroll animation and a "reactive cursor interaction" on the home page. — [Awwwards inspiration: Lusion v3 home](https://www.awwwards.com/inspiration/home-page-lusion-v3)
- Forum users report the whole lusion.co site is built in three.js/WebGL, but I found no authoritative implementation write-up. — [three.js forum: mouse effect like lusion.co](https://discourse.threejs.org/t/mouse-effet-at-the-top-of-three-js-like-on-https-lusion-co/57385)
- Oryzo is a satirical launch site for a fictional "AI-era" cork coaster, built as a year-long internal project and documented in a seven-part behind-the-scenes series. It was Awwwards Site of the Month for April 2026. — [Codrops: Lusion feature (Apr 2026)](https://tympanus.net/codrops/2026/04/13/lusion-where-digital-craft-meets-ambitious-experimentation/); [Lusion BTS part 1](https://blog.lusion.co/oryzo-bts-part-1-7-concept-and-creative-direction); [Awwwards Lusion profile](https://www.awwwards.com/lusion/)
- Oryzo design principles (Lusion's own write-up): "A realistic image," "The product at the centre," "Seamless transitions," "Humour." The hero is a "creative work desk" diorama rather than an abstract product study. The page flow is hero shot → key benefit → usage → specs → reviews → comparisons → purchase. — [Lusion BTS part 3](https://blog.lusion.co/oryzo-bts-part-3-7-website-ux-ui-and-illustrations)
- Lusion Labs runs monthly R&D experiments such as "My Little Storybook," which combines WebGL, hand-built 3D environments and illustrated animation. — [Codrops: Lusion feature](https://tympanus.net/codrops/2026/04/13/lusion-where-digital-craft-meets-ambitious-experimentation/)

**6G Studio portfolio (Codrops, 4 Dec 2026): an avatar plus a "helix of work"**
- One three.js (WebGL 2) scene draws the avatar, the gallery and its reflections, with the UI in the DOM on top. GSAP handles UI animation and page transitions. About 40 gallery layouts were tried before a helix won. — [Codrops: 6G Studio portfolio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)

**Codrops tutorials relevant to the stack (WebGPU/TSL, vanilla)**
- "Interactive Text Destruction with Three.js, WebGPU, and TSL" (22 Jul 2025). — [Codrops](https://tympanus.net/codrops/2025/07/22/interactive-text-destruction-with-three-js-webgpu-and-tsl/)
- "Creating an Interactive 3D Cluster with Three.js, TSL and Three Start" (12 Aug 2026), covering noise, interaction and post-processing on WebGPU. — [Codrops](https://tympanus.net/codrops/2026/08/12/creating-an-interactive-3d-cluster-with-three-js-tsl-and-three-start/)
- "Interactive 3D with Three.js BatchedMesh and WebGPURenderer" (Oct 2024), with TSL post-processing. — [Codrops](https://tympanus.net/codrops/?p=81678)
- WebGPU-tagged demo index. — [Codrops demos: webgpu](https://tympanus.net/codrops/demos/?tag=webgpu)

**Post-processing in WebGPURenderer/TSL (selective bloom)**
- BloomNode applies to the whole image by default. Selective bloom is done through the material's emissive output using MRT: a scene `pass()` with `setMRT(mrt({ output, emissive }))`, reading back `getTextureNode('output')` and `'emissive'`. — [three.js docs: BloomNode](https://threejs.org/docs/pages/BloomNode.html)
- TSL MRT can store per-fragment `output`, `velocity`, `normalView` or `emissive` in attachments. Forum answers point to the `webgpu_postprocessing_bloom_emissive` example as the reference. — [three.js manual: Post-Processing with WebGPURenderer](https://threejs.org/manual/pages/webgpu-postprocessing.html); [three.js forum: WebGPU bloom grain](https://discourse.threejs.org/t/how-to-remove-webgpu-bloomnode-grain/72711)
- A cheap glow alternative from the Trionn site: layered `THREE.Line` geometry instead of a bloom pass. — [Codrops: Architecture behind Trionn](https://tympanus.net/codrops/?p=117096)

### Inferences
- Across these sites the recurring interaction set is: **scroll drives the camera or progress**, the **cursor drives a small local reaction** (particles, ripple, reflection, light), and a **click changes an object's state** (Igloo's links reshape particles; 6G's avatar cracks further with each click). Big camera fly-tos are scroll-driven, not click-driven. For the diorama "chapters" this supports scroll-scrubbed camera tours, with clicks used for state toggles (turning a CV overlay on or off, advancing a tracker) rather than free navigation.
- Selective bloom through the `emissive` MRT channel fits the CV overlays (detection boxes, tracking lines, coverage cones). Give overlay materials an emissive colour and they glow, while the diorama stays clean, with no second scene or layer mask. This applies directly to vanilla three.js r186 WebGPURenderer.
- The Messenger 16×16 colour atlas and Bruno's palette-texture UVs are both a "one texture recolours the world" technique. It would let every project diorama share one stylised palette and shift mood per chapter (for example a "detection" palette versus an "idle" palette) cheaply.
- Every studio scales down on mobile: Bruno turns off DOF and blur, Messenger uses LOD and memory eviction, 6G ships lighter textures. Plan a quality tier per device from the start.

### Gaps
- I found no recent technical write-ups for **Active Theory** (searches returned only a 2019 fan page), **Prior Holdings**, **Spline showcase sites** or **Apple product pages**, so their interaction specifics are not verified here.
- Lusion v3's and Oryzo's implementation details (scroll camera, physics, post-processing) are not described in any source I could read. The Oryzo BTS series has seven parts, but the part I fetched is design-only, and I did not find a dev-focused part.
- Igloo's case study does not cover hover or cursor behaviour, DOF or bloom.
- I could not confirm the current name of the WebGPU post-processing class in r186 (`PostProcessing` versus a newer name). Check the r186 changelog.

---

## Q2. How can a character interact with scene objects and with DOM content?

### Takeaway
The best documented 2026 example (6G Studio) ties a hero avatar to the page through **shared signals**: scroll velocity moves cloth bones, clicks advance a state machine, the avatar's silhouette is measured to reflow DOM text, and nearby cards are reflected in the avatar's material. All of it runs in **one scene with DOM on top**. For pointing and looking, the standard building blocks are: project a pointer or DOM position into 3D, head/neck look-at with a body follow-through, and three.js `CCDIKSolver` for arm reach, with the target clamped to the arm's reach. No source documents a character literally pointing at DOM cards, so that remains an engineering pattern (see Inferences).

### Cited Findings

**6G Studio (Codrops, Dec 2026): avatar-to-UI coupling**
- Twelve cloth bones were added in Blender at the hem, sleeves and trouser legs. They "flap and lift when you scroll," while hands and feet stay still. The motion settles into a slow swell, plus a vertex-shader ripple on the cloth only. — [Codrops: 6G Studio portfolio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- Click as a state machine: on the About page each click advances the glass avatar's breaking (cracks → more cracks → full cracking → pieces), then he reassembles. — [Codrops: 6G Studio portfolio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- The avatar shapes the DOM: in a "Zero gravity" state, text flows around a coarse two-oval shape, and "that shape is measured from him five times a second" while he tumbles. The work cards leave the helix and float. — [Codrops: 6G Studio portfolio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- The scene reflects onto the avatar: "the cards round him are drawn small into a cube map," with "its side facing us redrawn every frame." His shader mirrors that side onto his front at a strength of 0.04, so a reflection appears when a card passes. — [Codrops: 6G Studio portfolio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- Pipeline: an image generated in ChatGPT → converted to 3D in Meshy (the free-fall pose was generated directly after a T-pose version was rejected) → rigged by running Blender from the command line. The article does not mention Mixamo, look-at or IK. — [Codrops: 6G Studio portfolio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)

**Cursor-tracking characters (classic vanilla pattern)**
- Codrops tutorial by Kyle Wetton (2019): a rigged character tracks the mouse and plays random animations on click. It is the reference vanilla three.js implementation. — [Codrops: How to Create an Interactive 3D Character with Three.js](https://tympanus.net/codrops/2019/10/14/how-to-create-an-interactive-3d-character-with-three-js/embed)
- Forum guidance: project the mouse into 3D and use the head bone's `lookAt`. Turning only the head "would look pretty weird/unnatural," so distribute the rotation into the neck and body. — [three.js forum: specific part of model follows mouse](https://discourse.threejs.org/t/specific-part-of-3d-model-to-follow-mouse/59229)
- Eyes-only look-at is a separate, documented variant. — [three.js forum: make only eyes move with mouse](https://discourse.threejs.org/t/make-only-eyes-move-with-look-at-the-mouse-cursor/61166.md)

**IK for pointing and reaching**
- `CCDIKSolver` (import from `three/addons/animation/CCDIKSolver.js`) works with a `SkinnedMesh`. Each IK entry is `{ target, effector, links: [{ index }, …] }`. — [three.js docs: CCDIKSolver](https://threejs.org/docs/pages/CCDIKSolver.html); [CCDIKHelper](https://threejs.org/docs/pages/CCDIKHelper.html)
- Gotcha: the target bone must be parented to the mesh for the solver to work. — [three.js forum: CCDIKSolver with a generic SkinnedMesh](https://discourse.threejs.org/t/example-of-how-to-use-ccdiksolver-with-a-generic-skinnedmesh/9571)
- An unreachable target makes the effector jitter, so increase iterations or "clamp target to chain's reach." CCD chains can flip when the target passes through the root, so use FABRIK or hysteresis as alternatives. (Third-party tutorial; less authoritative.) — [Three.js From Zero: Inverse Kinematics](https://masterallarts.pages.dev/learn/threejs-from-zero/s3-04-inverse-kinematics/)
- Third-party IK libraries exist (THREE.IK, FABRIK-based), but they are older community projects. — [w-okada/THREE.IK](https://github.com/w-okada/THREE.IK); [three-ik on npm](https://www.npmjs.com/package/three-ik)

**Characters and scene objects in game-like worlds**
- Messenger: NPCs with speech bubbles and positional audio, a smart follow camera with collision, and per-character state (wet or dry clothes). — [Awwwards Messenger case study](https://www.awwwards.com/messenger.html)
- Bruno Simon: interaction zones and boundaries are authored as Blender Empties, and occluding foliage shrinks in front of the vehicle. — [Awwwards: Bruno's portfolio case study](https://www.awwwards.com/brunos-portfolio-case-study.html)
- Trionn: cross-component choreography through custom DOM events (`trionn:about-lion-start`), with a `dataset` flag so a late listener doesn't miss an event that already fired. Scroll, hover and hold feed one `explodeAmt` value, combined with `Math.max()`. — [Codrops: Architecture behind Trionn](https://tympanus.net/codrops/?p=117096)

**Other portfolios with avatars (lighter documentation)**
- The dsgnbyhl.com portfolio (three.js forum, 8 Oct 2026) uses three.js for navigation, not just as a background, with a 3D avatar, scene transitions, a solvable Rubik's cube and writing in sand. The post gives no implementation details. — [three.js forum: Interactive portfolio built around multiple Three.js scenes](https://discourse.threejs.org/t/interactive-portfolio-built-around-multiple-three-js-scenes/95100)
- A scroll-driven 3D résumé with a character (R3F and postprocessing, framer-motion for the HTML layer). — [three.js forum: Scroll-driven 3D résumé](https://discourse.threejs.org/t/scroll-driven-3d-resume/93373.md)

**API references for DOM-to-3D projection (not re-fetched)**
- `Vector3.project(camera)` and `Vector3.unproject(camera)` convert between world space and NDC. `Raycaster.setFromCamera(ndc, camera)` casts a ray from a screen point. — [three.js docs: Vector3](https://threejs.org/docs/#api/en/math/Vector3); [three.js docs: Raycaster](https://threejs.org/docs/#api/en/core/Raycaster)

### Inferences (patterns to apply in the vanilla stack)
- **Pointing at a hovered DOM card.** On `pointerenter`, take the card's `getBoundingClientRect()` centre and convert it to NDC. Then `Raycaster.setFromCamera(ndc, camera)` and intersect a plane at the character's depth, for example a plane through the chest bone facing the camera. Use that point as the target for (a) head/neck look-at with damping and (b) the right-arm `CCDIKSolver` target, clamped to arm length. Blend IK weight 0→1 over about 200 ms on enter and back on leave so the base animation keeps playing. Re-project every frame while hovered, because Lenis keeps scrolling. Hysteresis (dwell about 120 ms before committing) avoids twitching between neighbouring cards.
- **Signals, not choreography.** Follow 6G and Trionn: derive a small set of scalar signals (scroll velocity, section progress, hover target, click count) and have the character subscribe to them, with `Math.max`-style merging. This keeps the character decoupled from each section's DOM code. Use custom events with a persisted flag (Trionn) for one-shot reactions ("peek in when chapter 2 starts").
- **Character "carrying" UI.** No source documented this. The closest analogues are Bruno's in-scene 3D menus and Messenger's WebGL speech bubbles. A practical approach is to attach a DOM element to a hand bone by projecting the bone's world position to screen each frame and applying a CSS transform. That keeps text crisp and accessible; with WebGL text you lose both.
- **Character reacting to scene content.** The 6G cube-map reflection (redraw only the camera-facing face, low strength) is a cheap way to make the character feel present in a diorama: project cards or CV overlays reflect on his eyes or glasses. Measuring his silhouette a few times per second to reflow DOM text is a distinctive "character affects layout" trick that would suit a hero-to-section hand-off.
- **Walking between scenes.** Given one shared renderer with scene slots, keep the character in a persistent "actor layer" (its own scene or slot, rendered last in a full-viewport pass). Move it between DOM anchors (hero → projects → case study) with GSAP timelines scrubbed by ScrollTrigger, rather than re-instantiating it per section. This matches the persistent-Experience pattern in Q5.

### Gaps
- I found no published case study of a 3D character pointing at DOM elements via IK, carrying DOM UI, or using portals or hand-offs between canvases. These are inferred patterns, not verified examples.
- I found no source comparing CCDIK with FABRIK quality for humanoid arms in three.js. The one source is a third-party tutorial.

---

## Q3. How do these sites keep DOM and WebGL in sync?

### Takeaway
Three proven patterns exist. (1) **One fixed, shared canvas** behind the DOM, with DOM "proxy" elements tracked by cached rects plus IntersectionObserver/ResizeObserver, and the scroll position driven on the main thread by Lenis so WebGL and DOM move in lockstep (14islands r3f-scroll-rig). (2) A **canvas that scrolls with the page** (`position:absolute` plus a per-frame offset and overscan padding), so native scroll between frames can't cause drift (Lusion's WebGL-Scroll-Sync). (3) **Scissor or viewport rendering** of several scenes into one canvas, each aligned to a DOM element (the three.js multiple-elements pattern, drei `<View>`). All three run on a single clock (`gsap.ticker` driving Lenis and the render) with on-demand rendering when nothing is visible.

### Cited Findings

**14islands r3f-scroll-rig (React, but the pattern is framework-agnostic)**
- A single shared `<GlobalCanvas/>` "stays in between page loads." Components "tunnel" WebGL children into it while mounted (`<UseCanvas/>` / `useCanvas()`). — [r3f-scroll-rig README](https://app.unpkg.com/@14islands/r3f-scroll-rig@8.15.0/files/README.md)
- The camera is locked to a 50° FOV, and its distance is computed from screen height so that one world unit maps to DOM pixels. — [r3f-scroll-rig README](https://app.unpkg.com/@14islands/r3f-scroll-rig@8.15.0/files/README.md)
- `ScrollScene` tracks a DOM element and passes `scale` and position to its children so meshes match the element. `ViewportScrollScene` renders "as a separate render pass" with its own camera, through `renderViewport()`, so it is unaffected by global post-processing. — [r3f-scroll-rig README](https://app.unpkg.com/@14islands/r3f-scroll-rig@8.15.0/files/README.md)
- Tracking: `getBoundingClientRect()` "once on mount," then IntersectionObserver and ResizeObserver. A ResizeObserver on `document.body` height triggers `reflow()`. "Everything is synchronized in lockstep with the scrollbar position on the main thread." — [r3f-scroll-rig README](https://app.unpkg.com/@14islands/r3f-scroll-rig@8.15.0/files/README.md)
- Uses Lenis ("accessible smooth scrolling"). The virtual scrollbar moves the DOM with JS and lerp "to match the speed of objects moving on the fixed GlobalCanvas." — [r3f-scroll-rig README](https://app.unpkg.com/@14islands/r3f-scroll-rig@8.15.0/files/README.md); [skypack mirror](https://skypack.dev/view/@14islands/r3f-scroll-rig)
- Performance: `frameloop="demand"` to "avoid rendering when no meshes are in the viewport." Scenes call `requestRender()` when visible. The README suggests disabling smooth scroll and scrolling WebGL elements on mobile. — [r3f-scroll-rig README](https://app.unpkg.com/@14islands/r3f-scroll-rig@8.15.0/files/README.md)
- Progressive enhancement: HTML/CSS own the layout, WebGL is layered on top, and elements get defined aspect ratios to prevent layout shift. — [r3f-scroll-rig README](https://app.unpkg.com/@14islands/r3f-scroll-rig@8.15.0/files/README.md); [Codrops: Progressively Enhanced WebGL Lens Refraction (14islands)](https://tympanus.net/codrops/2023/10/10/progressively-enhanced-webgl-lens-refraction/)

**Lusion WebGL-Scroll-Sync (vanilla demo, MIT)**
- Root cause: "Native scrolling doesn't run on the same thread as requestAnimationFrame." A fixed canvas reading `scrollY` per frame gets stale values, so 3D lags the DOM, and scroll-jacking became the usual workaround. — [lusionltd/WebGL-Scroll-Sync](https://github.com/lusionltd/WebGL-Scroll-Sync)
- Fix: give the canvas `position:absolute` so it scrolls with the page, and offset it each frame to the current scroll. To hide clipping during fast scrolls, add about 25% top and bottom overscan padding, or render to a full-screen framebuffer with edge fading. Both cost extra pixels. The author calls it "imperfect" and says it "won't magically fix the rAF desync." — [lusionltd/WebGL-Scroll-Sync](https://github.com/lusionltd/WebGL-Scroll-Sync)

**Scissor / view rendering**
- `react-three-scissor` is deprecated in favour of drei's `<View />`, which renders several scenes into one canvas aligned to DOM elements. — [npm: react-three-scissor (deprecated)](https://www.npmjs.com/package/react-three-scissor)
- The vanilla equivalent is the three.js "multiple elements" example: one canvas, a loop over DOM elements, `getBoundingClientRect()`, then `renderer.setViewport` + `setScissor` + `setScissorTest(true)` per element. (API reference; my attempts to fetch the manual page returned 404 this session.) — [three.js example: webgl_multiple_elements](https://threejs.org/examples/#webgl_multiple_elements)

**Vanilla GSAP + Lenis + three.js coordination (Trionn, Codrops 2026)**
- "Lenis is driven directly from `gsap.ticker`." One shared `scrollProgressRef` (0–1) drives an image sequence, particles, cards, palette shift and outro, with sub-ranges derived from it. — [Codrops: Architecture behind Trionn](https://tympanus.net/codrops/?p=117096)
- Scrubbing: a ScrollTrigger `onUpdate` calls `renderTick()` directly, and a GSAP timeline is scrubbed with `tl.progress(explodeT)`. — [Codrops: Architecture behind Trionn](https://tympanus.net/codrops/?p=117096)
- Render on demand: the helix subscribes to `gsap.ticker` only while within one viewport and while effects are still settling. Warm-up with `renderer.compile()` plus one render before the section appears. — [Codrops: Architecture behind Trionn](https://tympanus.net/codrops/?p=117096)
- Readability: DOM text over the canvas uses `mix-blend-mode: difference`. — [Codrops: Architecture behind Trionn](https://tympanus.net/codrops/?p=117096)
- Retrospective: "a shared `canvasManager` from the start would have simplified" managing multiple WebGL experiences. The team chose raw three.js over R3F for "direct control over the shared render loop." — [Codrops: Architecture behind Trionn](https://tympanus.net/codrops/?p=117096)

**Other sync examples**
- Stefan Vitasović's 2025 portfolio uses a shared scroll engine so the WebGL video grid (projects page) and the DOM motion (about page) feel the same. — [Codrops: Stefan Vitasović Portfolio case study](https://tympanus.net/codrops/?p=88357)
- Codrops "Scroll-Revealed WebGL Gallery with GSAP, Three.js, Astro and Barba.js" (2 Feb 2026). — [Codrops](https://tympanus.net/codrops/2026/02/02/building-a-scroll-revealed-webgl-gallery-with-gsap-three-js-astro-and-barba-js/)

### Inferences
- The portfolio already has "one shared renderer and scene slots," which matches the r3f-scroll-rig and Trionn `canvasManager` approach. The concrete vanilla recipe: one fixed canvas; each slot registers a DOM proxy; cache rects on mount and resize (ResizeObserver on the body); compute screen rect = cached rect − Lenis scroll each frame; render visible slots with `setViewport`/`setScissor` (IntersectionObserver gates them); run the whole thing from `gsap.ticker`, with `lenis.raf` inside it, so DOM and WebGL read the same scroll value in the same frame.
- Post-processing per slot (bloom on CV overlays) needs separate passes, as r3f-scroll-rig's `ViewportScrollScene` shows. Either give post-processing only to the "active chapter" slot, or run one full-screen post pass over everything. Per-slot bloom inside scissor rects multiplies the cost.
- If drift is still visible with Lenis on (for example on touch devices where Lenis is often disabled), the Lusion absolute-canvas-plus-overscan trick is the fallback.

### Gaps
- I couldn't fetch the three.js manual "multiple scenes" page (404 at both URLs I tried), so the exact manual wording on the fixed-canvas and translate trick and on WebGL context limits isn't quoted.
- I found no source specific to WebGPURenderer scissor/viewport performance with many slots.

---

## Q4. How can computer vision become a visual language: sites or demos that show ML/CV playfully and with polish?

### Takeaway
Sources here were thin. The best-documented "playful ML" precedent is still Google Creative Lab's **Teachable Machine** (webcam-in, live confidence bars, explicit train versus test modes). Browser CV runtimes such as **MediaPipe** supply real detections (box, category, score) that can drive overlays. Most CV-visualisation tooling (W&B, Roboflow, Voxel51) is built for annotation and debugging, not aesthetics, which leaves room for a stylised treatment. I found no award-winning site that uses detection boxes, tracking or segmentation as its main visual language.

### Cited Findings
- Teachable Machine (2017, Google Creative Lab with PAIR and outside studios) was designed to help people see how machine learning "learns." An early idea was separate training and inference modes in the interface. It uses the webcam as input, so no code is needed. — [design.google: Geek chic / teachable computers](https://design.google/library/geek-chic-teachable-computers); [Google blog launch post](https://www.blog.google/topics/machine-learning/now-anyone-can-explore-machine-learning-no-coding-required/)
- The CHI 2020 paper lists the design and technical decisions as guidance for future interactive ML tools. A later study with 27 UX practitioners found hands-on interactive ML helped them work through ML design challenges. — [Google Research: Teachable Machine paper](https://research.google/pubs/teachable-machine-approachable-web-based-tool-for-exploring-machine-learning-classification); [arXiv 2302.11843](https://ar5iv.labs.arxiv.org/html/2302.11843)
- Teachable Machine 2.0 runs on TensorFlow.js in the browser. — [Hackster](https://hackster.io/news/google-s-teachable-machine-uses-tensorflow-js-to-bring-code-free-machine-learning-to-the-browser-53ffcdec0099); [VentureBeat](https://venturebeat.com/2019/11/07/google-teachable-machine-2-ai-machine-learning/)
- The site build for Teachable Machine is credited to Use All Five. — [Use All Five: Teachable Machine](https://www.useallfive.com/work/teachable-machine)
- MediaPipe Object Detector for Web returns detections with a bounding box, category and score, and the codelab draws boxes over live webcam video. — [MediaPipe object detector web guide](https://developers.google.com/edge/mediapipe/solutions/vision/object_detector/web_js); [MediaPipe codelab](https://codelabs.developers.google.com/mp-object-detection-web)
- Weights & Biases interactive bounding boxes let you log every box and filter by confidence afterwards in the dashboard. Roboflow exposes confidence and class sliders in a Streamlit playground. Voxel51 notes most bounding-box tools are "designed with annotation in mind." — [W&B: Debugging bounding boxes](https://wandb.ai/wandb_fc/articles/reports/Debugging-Bounding-Boxes-with-Interactive-Visualizations--Vmlldzo1NDI2MzMy); [Roboflow + Streamlit](https://blog.roboflow.com/streamlit-for-computer-vision-with-roboflow/); [Voxel51: visualizing object detections](https://medium.com/voxel51/visualizing-object-detections-9d0ed766297c)
- Igloo Inc's WebGL UI techniques (SDF text scramble by texture offset, shader glitch instead of CSS masking) are a premium "machine-readout" vocabulary that transfers to CV labels. — [Awwwards Igloo Inc case study](https://awwwards.com/igloo-inc-case-study.html)
- Orfeo AI is listed on Awwwards as a WebGL + GSAP AI-company site. The listing does not confirm any CV-specific visuals. — [Awwwards: Orfeo AI](https://www.awwwards.com/sites/orfeoai)

### Inferences
- A strong, premium pattern for the dioramas: make the **confidence threshold a scrubbable control**, the W&B "log everything, filter later" idea turned into an interaction. Scroll or drag lowers the threshold and more boxes fade in, with box opacity mapped to score. Pair this with Teachable Machine's explicit **"train / infer" mode split** as two chapter states.
- Draw CV overlays as world-space geometry in the diorama: boxes as thin emissive line quads, tracks as fading ribbons, coverage cones as additive transparent meshes. Render them through the `emissive` MRT channel for selective bloom (Q1). Put labels in SDF or DOM-projected text, which stays crisp. A label scramble via SDF offset (Igloo) reads as "model output updating."
- The host character can take part: it gets a detection box and track ID that follow it in the hero (it is "being tracked"), it steps into a diorama's coverage cone and triggers an alert state, or it is segmented (a rim mask from the emissive or normal MRT channel). A real in-browser MediaPipe demo on the visitor's own webcam would be the "Teachable Machine" moment, but it needs a camera permission prompt and should be opt-in.

### Gaps
- I found no reliable sources on Runway's or Hugging Face's showcase design, or on creative-coding pieces (Kyle McDonald, Zach Lieberman and others) that visualise detection or tracking. Searches surfaced tooling, not creative work.
- I found no award-winning (Awwwards or FWA) AI or CV company site whose visual language is detection, tracking or segmentation.
- Google AI Experiments and Chrome Experiments galleries were not fetched this session.

---

## Q5. How do you transition from a showcase card into a full case study?

### Takeaway
The robust pattern in 2026 vanilla stacks is a **persistent WebGL canvas outside the swapped page content** (Barba.js container swap, or SPA routing). The single "Experience" instance survives navigation, and a GSAP timeline moves the camera to the new page's target **in parallel** with the DOM enter animation, which gives camera continuity. Grid-to-fullscreen WebGL plane morphs give the "card expands into page" shared-element effect. The native View Transitions API can animate DOM snapshots, but cross-document transitions only expose the pseudo-element tree in the destination document, so a live WebGL scene does not carry across. Keep the canvas alive (SPA or Barba) instead.

### Cited Findings
- Mael Ruffini's Codrops tutorial (18 Mar 2026): the `<canvas class="webgl">` "should sit outside the Barba container so it never gets swapped." The Experience "is created once and reused for the whole session," in Barba's `once` hook. — [Codrops: Building Seamless 3D Transitions with Webflow, GSAP, and Three.js](https://tympanus.net/codrops/2026/03/18/building-seamless-3d-transitions-with-webflow-gsap-and-three-js/)
- Camera continuity: a `cameraPositionsByNamespace` map links each Barba namespace to a camera X position. `animateCameraToNamespace` tweens `camera.position.x` over 2 s with `expo.inOut`, run in parallel with the DOM `transitionIn`. `transitionOut` returns a Promise so Barba waits for it. `preventRunning: true` blocks overlapping navigations. — [Codrops: Seamless 3D Transitions](https://tympanus.net/codrops/2026/03/18/building-seamless-3d-transitions-with-webflow-gsap-and-three-js/)
- Grounding 3D on the page: a `ShadowMaterial` plane (opacity 0.3) catches only shadows, and the canvas uses `multiply` blending over a paper texture, so models appear to sit on the DOM page. Hover effects sit inside `gsap.matchMedia` with `prefers-reduced-motion: no-preference`. — [Codrops: Seamless 3D Transitions](https://tympanus.net/codrops/2026/03/18/building-seamless-3d-transitions-with-webflow-gsap-and-three-js/)
- 6G Studio's transition rules: elements appear after a short delay in a set order per page, leaving is faster than entering, and old-page elements always leave before new-page elements arrive (GSAP). — [Codrops: 6G Studio portfolio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- Igloo Inc's scene transitions layer chromatic aberration, a "tech displacement" and a frost effect, which carries the brand's look into the transition itself. — [Awwwards Igloo Inc case study](https://awwwards.com/igloo-inc-case-study.html)
- Trionn reuses one "stripe wipe" transition across sections by scrubbing a paused timeline with `.progress()` over the last part of each scroll range, with `gsap.matchMedia()` for desktop and mobile values. — [Codrops: Architecture behind Trionn](https://tympanus.net/codrops/?p=117096)
- Grid-to-fullscreen WebGL demos (Daniel Velasquez) cover the card-expands-to-fullscreen technique. — [GitHub: Anemolo/GridToFullscreenAnimations](https://www.github.com/Anemolo/GridToFullscreenAnimations)
- Codrops 2025 demo highlights include "Repeating Image Transition" (28 Apr 2025, grid + GSAP + page transition + WebGL). — [Codrops 2025 demo highlights](https://tympanus.net/codrops/hub/2025-demo-highlights/)
- View Transitions: in cross-document transitions "the pseudo-element tree is made available in the destination document only." The API is same-origin only. — [W3C CSS View Transitions Level 2](https://www.w3.org/TR/css-view-transitions-2/); [W3C TAG review #851](https://tag-github-bot.w3.org/gh/w3ctag/design-reviews/851); [MDN: Using the View Transition API](https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API/Using); [caniuse: cross-document view transitions](https://caniuse.com/cross-document-view-transitions)
- Lusion lists "Seamless transitions" as one of four core principles for Oryzo. — [Lusion BTS part 3](https://blog.lusion.co/oryzo-bts-part-3-7-website-ux-ui-and-illustrations)

### Inferences
- For the catalogue → case study explorer: keep the shared renderer alive across routes. On click, (1) capture the card's DOM rect, (2) tween the diorama slot's viewport and scissor rect from the card rect to full screen while tweening the slot camera from "thumbnail framing" to "chapter 1 framing," (3) swap the DOM underneath, then fade in the case-study text after the camera lands (6G rule: old leaves before new arrives). This gives a true shared-element transition, because the same scene is reused, not a screenshot.
- The host character can make the hand-off: it points at the card (Q2 IK pattern), then "steps into" the expanding viewport. One option is to render it in the actor layer on top and tween its world position toward the diorama slot's camera frustum during the expand. Another is a portal: render the diorama to a render target mapped onto a plane the character walks through. The portal costs one extra scene render per frame while it is visible.
- Use View Transitions only for DOM-only parts (headings, metadata chips) via `view-transition-name`, and leave the canvas outside them.
- Respect `prefers-reduced-motion`: cut the camera tween to a short crossfade, as the Codrops tutorial's `matchMedia` suggests.

### Gaps
- I found no source showing a live WebGL canvas captured as a View Transition snapshot, or combining the View Transitions API with three.js.
- I found no documented example of a character walking through a portal between canvases or scenes on a portfolio site. The portal and render-target hand-off is inferred.
- The Repeating Image Transition and Grid-to-Fullscreen sources were not fetched, so their exact implementation (shader morph versus plane scaling) isn't quoted.
