# Layering a persistent Pixar-style character with type and UI: depth interleaving, section-to-section transitions, Contact and Footer interactions

Scope note: these notes cover depth layering with type and UI, moving one character between sections, and Contact/Footer contexts. Mascot-site surveys, Disney principles, compositing formats and the yeti login pattern were covered by earlier research and are not repeated here. Nothing below uses computer-vision detection-box styling. Where a finding comes only from a search-result snippet and not from an opened page, it is marked "(snippet)".

---

## 1. Which concrete sites/examples best show a character layered between text and UI components, and what techniques do they use?

### Takeaway
The best-documented examples do one of three things. They sandwich the character between a back type layer and a front UI layer. They lay a masked copy of the subject over the type so it "pops out" (the magazine-cover effect). Or they make the type react to the character's silhouette: text wraps around him, words split apart, or letters become windows he appears inside. In every serious build, real HTML text stays underneath any decorative copy so it can be selected and read by screen readers. I found no case study that documents per-letter front/behind interleaving of a 3D character with live HTML headings. That technique has to be assembled from print conventions, mask/z-index tutorials and Blender holdout/shadow-catcher passes.

### Cited Findings

**Live sites and case studies that layer a character with type and UI**
- **6G Studio** (live: https://6g-studio.com/, Codrops case study, Dec 2026):
  - Home: a 3D avatar of the designer falls in the centre of the page while project cards rise around him in an endless helix, so cards pass in front of and behind him. In "Zero gravity" mode the cards leave the helix and float while he tumbles.
  - About: the avatar is rendered as glass, and the body text flows around a coarse two-oval shape that follows him. He picks up faint reflections of passing cards, so the UI "lights" the character.
  - Type rule: Eurostile Bold is never distorted. Only size and letter-spacing change.
  - Easter eggs: clicking the avatar cracks his glass in stages before he reforms. Hovering the ® turns it into a spinning coin that leads to a hidden pixel game, and a pixel-art version of the character appears on the 404 page.
  - Stack: Vite + TypeScript, Three.js (WebGL 2) and GSAP. Blender for rigging, prerendered page per route, lighter textures on phones. — [Codrops: 6G Studio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- **Roman Jean-Elie portfolio** (live: https://www.romanjeanelie.com/, Codrops case study):
  - The 3D character sits inside a cube in Projects, with scroll-driven lines adding depth. Project titles are WebGL textures that stretch with scroll velocity.
  - About: a portal plane morphs into large "WHO" letters. Videos play inside the letters like shadow puppets, and the camera frames the characters as silhouettes inside them.
  - Contact: the portal expands to fullscreen, then morphs into "MEET ME" letters. The mask then collapses to reveal the DOM text underneath.
  - Alignment method: reference `<div>`s in each section define the portal's target bounds. Those bounds are normalised to viewport coordinates and fed to a shader mask uniform, so the WebGL letters line up with the real text. A resize observer keeps the bounds current.
  - Performance: the morph is drawn to a canvas through MorphSVG's `render` callback, which the author says keeps it near 60 fps. — [Codrops: Letting the Creative Process Shape a WebGL Portfolio](https://tympanus.net/codrops/?p=104256)
- **Ronin161** (live: https://www.ronin161.com/):
  - The character has 7 states, each with its own pose, facial expression and texture set. Head tracking of the cursor carried over from V01.
  - For click and select purposes, HTML text is placed under the WebGL (MSDF) text. — [Codrops: Ronin161 case study](https://tympanus.net/codrops/?p=75663)
- **"They Call Me Giulio"** (Codrops, Apr 2026): only the canvas is visible, but the DOM still handles all the sections, the text positions inside them, and scroll behaviour (snippet). — [Codrops](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/)
- **Lando Norris site** (OFF+BRAND):
  - Awwwards Site of the Day on Nov 17, 2025, and also listed in 2025 Site of the Year results (snippet). — [Awwwards: Lando Norris](https://www.awwwards.com/sites/lando-norris)
  - Reactive, blob-like overlays animate across the hero image as the cursor moves, plus a helmet archive. — [DesignRush](https://www.designrush.com/best-designs/websites/lando-norris-website-design)
  - The agency says the hero "has now become a meme" and was designed and built in under two months. It gives no technical layering detail. — [Codrops: OFF+BRAND story](https://tympanus.net/codrops/2026/08/17/creativity-at-enterprise-scale-without-compromise-the-offbrand-story/)
- **Stefanos Tsitsipas site** (https://tsitsipas.com/, OFF+BRAND): the pipeline went photogrammetry → Mixamo rig → WebGL. Shadows were baked for static poses, AO was baked, and three LODs were delivered per version. The case study does **not** describe how he is layered with type. — [Codrops: Sculpting a Digital Athlete](https://tympanus.net/codrops/2026/07/01/sculpting-a-digital-athlete-capturing-stefanos-tsitsipas-beyond-the-court/)
- **Game UI precedent (Persona 5):**
  - Menus used a spinning 3D character model that ends in a pose, and the palette held to a single dominant red. — [Siliconera, CEDEC 2017 report](https://www.siliconera.com/?p=668266)
  - Director Hashino says the menus were hard to read at first and "really annoying" to make. — [GamesRadar](https://gamesradar.com/games/jrpg/persona-director-and-jrpg-veteran-says-the-amazing-menus-in-metaphor-refantazio-were-really-annoying-to-make-just-as-persona-5s-were-impossible-to-read-at-first)
  - The UI designer is open to accessibility options for players who find the menus overstimulating. — [PC Gamer](https://pcgamer.com/games/rpg/persona-and-metaphor-refantazios-ui-designer-is-open-to-accessibility-options-for-players-who-find-the-stylish-menus-overstimulating-that-is-something-we-understand-well-need-to-work-on-and-provide-in-the-future)
  - Inverse argued the much-praised UI was hard to parse. — [Inverse](https://www.inverse.com/gaming/persona-5-tactica-user-interface)

**Print and editorial conventions (the "pop-out" grammar)**
- A subject sitting in front of the masthead and partly hiding the letters adds depth and signals that the photo matters more than the title. If the head can overlap the bottom of the masthead, let it. — [Krumzi: Magazine Covers](https://www.krumzi.com/blog/magazine-covers)
- The head overlapping the logo is more common than the logo overlapping the head. — [Longleaf: An Integrated Magazine Cover](https://longleaf.net/wp/articles-teaching/magazine-covers-cover-lines/integrated-magazine-cover/)
- The classic version has flyaway hair wrapping around the masthead letters, a technique "we never tire of". — [The Type Project, ch. 14 (O'Reilly)](https://oreilly.com/library/view/the-type-project/9780136816034/ch14.xhtml)
- The "stolen letter" effect hides the masthead's first letter and redraws it lying in the model's hand, extruded for depth. — [CreativePro](https://creativepro.com/?p=14360016)

**Web techniques**
- **Masked-duplicate pop-out** (Codrops "Layered Zoom Scroll Effect", Oct 2025):
  - Layers: the full photo sits at `z-index: -1` behind the heading. Six "front" copies of the same image each get `mask-image: url(./mask.png)`, which shows only the subject.
  - Motion: the copies start at scales 1 → 0.85 → 0.6 … 0.15 with `blur(2px)`, and GSAP brings them to scale 1 and blur 0 with a stagger.
  - Split heading: the heading is split into `.left` and `.right` spans. A `--progress` CSS variable drives `translate3d(calc(var(--progress) * (66vw - 100%)),0,0)` so the words part as the subject comes forward.
  - Libraries: ScrollTrigger (`scrub: true, pin: true`) and ScrollSmoother.
  - Accessibility: not covered. All images have alt "Image" and there is no reduced-motion handling. — [Codrops](https://tympanus.net/codrops/2025/10/29/building-a-layered-zoom-scroll-effect-with-gsap-scrollsmoother-and-scrolltrigger/)
- **Text revealed from behind a moving object:** the image gets a higher `z-index` than the text. The text is uncovered either by a shrinking overlay block or by animating a `background-clip: text` background. — [CSS-Tricks: Slide an Image to Reveal Text (Ekstrom, 2019)](https://css-tricks.com/?p=281735)
- **One canvas with views pinned to DOM boxes:** drei `<View>` uses `gl.scissor` to render several 3D views in one canvas. Each view is tied to a DOM element and follows it as it scrolls or resizes. — [drei docs: View](https://drei.docs.pmnd.rs/portals/view)
  - One anecdotal report saw a drop from 144 to about 95 fps, attributed to `getBoundingClientRect` reads. — [three.js forum](https://discourse.threejs.org/t/using-view-from-drei-decreases-performance/67831)
- **Blender passes for layering against the page:**
  - Shadow catcher setup: Object Properties › Visibility › Mask › Shadow Catcher, Film › Transparent, and the Shadow Catcher pass under View Layer › Passes.
  - Holdout (same Mask panel) renders an object as a zero-alpha hole.
  - Compositing order: multiply the background by the Shadow Catcher pass first, then alpha-over the Combined pass. Reversing it puts the shadow above the CG object.
  - Since Blender 3.0 the catcher also records indirect and environment light. The Shadow Catcher pass carries coloured indirect light and emission, which is what you need for light spill onto UI. — [iRender: Cycles Shadow Catcher & Holdout](https://irendering.net/blender-cycles-shadow-catcher-holdout-compositing/)
  - Old bug reports describe thin 1 px outlines when shadows and a holdout are combined over a transparent background. — [Blender T73309](https://developer.blender.org/T73309)
- **Accessible split text:**
  - GSAP SplitText 3.13+ has an `aria` option ("auto" | "hidden" | "none"). "auto" puts `aria-label` on the split parent and `aria-hidden` on the generated spans.
  - ARIA prohibits `aria-label` on generic `div`/`span`/`p` elements. There, use `aria: "none"` plus a visually hidden copy of the text. — [GSAP SplitText docs](https://gsap.com/docs/v3/Plugins/SplitText/); [Webflow: SplitText rewrite](https://webflow.com/blog/gsap-splittext-rewrite)
  - Adrian Roselli argues that splitting words into letters badly degrades screen-reader output, and he disputes SplitText's support claims. — [Adrian Roselli, Feb 2026](https://adrianroselli.com/2026/02/you-know-what-just-dont-split-words-into-letters.html); also [CSS IRL: How to Accessibly Split Text](https://css-irl.info/how-to-accessibly-split-text/)
- **WCAG 2.4.11 Focus Not Obscured (Minimum), AA:** a focused component must not be entirely hidden by author-created content. Sticky headers, sticky footers and non-modal overlays are the usual causes. The AAA version, 2.4.12, requires the focused item to be fully visible, and a fully hidden focus indicator would likely also fail 2.4.7. — [W3C Understanding 2.4.11](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html); [W3C 2.4.12](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-enhanced.html)
- **Reference docs for the CSS primitives** (standard behaviour; MDN pages not re-fetched this pass):
  - [mask-image](https://developer.mozilla.org/en-US/docs/Web/CSS/mask-image) and [clip-path](https://developer.mozilla.org/en-US/docs/Web/CSS/clip-path) cut holdouts.
  - [mix-blend-mode](https://developer.mozilla.org/en-US/docs/Web/CSS/mix-blend-mode) multiplies shadow layers onto cards.
  - [drop-shadow()](https://developer.mozilla.org/en-US/docs/Web/CSS/filter-function/drop-shadow) adds an alpha-aware shadow to a transparent clip.
  - [shape-outside](https://developer.mozilla.org/en-US/docs/Web/CSS/shape-outside) wraps text around an image's alpha.
  - [isolation](https://developer.mozilla.org/en-US/docs/Web/CSS/isolation) and [stacking contexts](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_positioned_layout/Stacking_context) keep z-index sandwiches local.
  - [pointer-events](https://developer.mozilla.org/en-US/docs/Web/CSS/pointer-events) lets clicks pass through the character layer.

### Inferences (recipe for this portfolio)
- **Five-plane z-sandwich per section.** Wrap each section in `isolation: isolate` so its z-indexes stay local.
  - z0: section background.
  - z1: "back" type, the heading words he stands behind.
  - z2: character layer (the alpha clip or the WebGPU face canvas), with `pointer-events: none` except on an explicit hit-area element.
  - z3: "front" type and UI, meaning the cards, buttons and words that pass in front of him.
  - z4: transient feedback such as toasts, focus rings and the flying paper.
  - This is the 6G helix logic (cards in front of and behind him) done with DOM layers instead of WebGL.
- **Split headings at the word level, not the letter level.**
  - Keep one real `<h2>` as the back layer.
  - Make the front fragments a duplicate, `aria-hidden` copy of only the words that sit in front of him.
  - Split per letter only for the one or two display letters he leans on or holds. Roselli's critique and the SplitText `aria` caveats argue for minimal splitting.
- **He leans on or sits on a letter.** Render that letter's 3D proxy in Blender at the same camera framing as the page layout.
  - Set the proxy to **Holdout**, so his forearm is cut where it passes behind the letter's stem.
  - Put a **Shadow Catcher** on the letter's top face, so his contact shadow lands on the letter.
  - Export the shadow pass as its own alpha layer and lay it over the DOM letter with `mix-blend-mode: multiply`.
  - This is the web version of the "stolen letter" and hair-around-masthead cover tricks.
- **Cards and buttons passing in front of and behind him.** Render the clip with a holdout card proxy so the occlusion is baked in. Alternatively, apply a `mask-image` (card-shaped `clip-path`) to the character layer for the frames where a card crosses him. The Codrops layered-zoom tutorial shows that a mask-image on a duplicate layer is enough for convincing pop-out.
- **Light spill.** A cheap version uses CSS variables carrying his on-screen hand or face position to drive a soft radial gradient on nearby cards. A faithful version renders the Shadow Catcher pass, which includes coloured indirect light, and screen-blends it over the card. 6G's card reflections on the avatar are the reverse direction and also worth copying, since the live three.js face could sample a card-colour uniform.
- **Text wrap around his silhouette.** For a paragraph beside a static pose, use `shape-outside: url(pose-alpha.png)` on a float, or a coarse ellipse as 6G does.
- **Readability rules:**
  - Only display-size heading letters may be occluded, never body copy, labels, links or focused controls (WCAG 2.4.11).
  - Keep 4.5:1 contrast for any text that overlaps him, for example with a subtle text halo or a plate behind the text. — [W3C 1.4.3 Contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)
  - Keep decorative layers `aria-hidden`.
  - Persona 5 is the cautionary tale: style that layers type densely was praised but hard to parse.

### Gaps
- I found no published case study that documents a 3D character standing in front of some letters of a live HTML heading and behind others. The recipe above is inferred from print conventions plus the mask and holdout techniques.
- The Lando Norris hero's layering is not technically documented anywhere I found. The Awwwards element pages (e.g., [Sgrappa depth effect](https://www.awwwards.com/inspiration/sgrappa-scroll-with-depth-effect), [Josh Warren 3D hero](https://www.awwwards.com/inspiration/3d-hero-josh-warren)) expose only tags, not the motion.
- Apple product pages were not verified for character or text interleaving in this pass. Apple layers products, not characters.
- I could not open the Blender manual directly. Collection-level holdout and view-layer splitting into front/back renders are not confirmed from primary docs here.

---

## 2. How do the best sites stage a character's move between sections without hurting scroll and scanning?

### Takeaway
There are two families. **Scrubbed travel** fits the character to a placeholder "waypoint" in each section on one scroll-linked timeline (GSAP Flip.fit + ScrollTrigger). **Triggered cuts** have the old section exit faster than the new one enters, often under a cross-fade or a character "beat" that covers the cut, such as Roman Jean-Elie's character dancing during navigation. NN/g found that scroll hijacking disorients most users. So keep native scroll, make each change visible within few scroll interactions, pin only the hero, and leave task sections like Contact stationary. For "stepping out of the hero frame", the plate and the character must be separate layers: the plate's frame clips and dissolves, and the character's layer is never clipped.

### Cited Findings
- **Consecutive scroll animations with one element** (Codrops, Nov 2024):
  - Each section has a placeholder with `data-step`, and one element is Flip-fitted to each placeholder.
  - Setup: one timeline with ScrollTrigger `start`/`end: clamp(center center)`, `endTrigger` set to the last step, `scrub: true`, `immediateRender: false`.
  - Each step is `Flip.fit(el, state)`, offset by `'+=0.5'`, with `ease: none` on the first step.
  - Responsiveness comes from styling the placeholders, not the element. — [Codrops](https://tympanus.net/codrops/2024/11/20/consecutive-scroll-animations-with-one-element); [demo](https://tympanus.net/Development/OneElementScroll/); [code](https://github.com/codrops/OneElementScroll)
- **GSAP Flip:** `absolute: true` forces absolute positioning during the flip so the target can cross-fade. A parent's movement affects its children, so set `nested: true` when nested elements overshoot. — [GSAP Flip docs](https://gsap.com/docs/v3/Plugins/Flip/)
  - Forum fixes for reparenting jumps: use `absolute: true`, and set state inside the ScrollTrigger callback so the flip survives scrolling back up. — [GSAP forum thread](https://gsap.com/community/forums/topic/39887-changing-the-parentnode-of-an-element-but-animating-between-the-two-section-using-flip-and-scrolltrigger/); [another thread](https://gsap.com/community/forums/topic/37323-flip-animation-jumping-from-one-parent-to-another-parent-while-scrolltrigger/)
- **Roman Jean-Elie: triggered section transitions:**
  - Routing: hash-based, on a single page load, with back/forward support.
  - A `useSectionTransition` hook fires exit on the outgoing section and enter on the incoming one at the same time, producing a cross-fade.
  - `pointer-events` is enabled only on the active section.
  - Eases: `power3.out`, `expo.inOut`, `back.out(1.2)`.
  - On Contact, the camera FOV animates up to 150. The character dances during navigation. — [Codrops](https://tympanus.net/codrops/?p=104256)
- **6G Studio timing rules:**
  - On arrival, elements appear after a short delay in a fixed order per page. On leaving, they exit faster than they entered.
  - The old page clears before the new one arrives.
  - Delays and durations are the same for the same element type across pages.
  - Masked elements enter from below and exit upward. — [Codrops](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- **Ronin161:** each page has its own scene, rendered into two ping-pong render targets so only active pages draw, which enables a "Slice" transition on a fullscreen plane. — [Codrops](https://tympanus.net/codrops/?p=75663)
- **View Transitions API (same-document):**
  - Trigger: pass the DOM-update function to `document.startViewTransition()`.
  - Elements with a `view-transition-name` are snapshotted separately and morph between states.
  - Names must be unique among rendered elements, or the transition is skipped.
  - The old and new elements needn't be the same DOM node. Add the name only for the duration of the transition, then remove it.
  - Unsupported browsers just apply the DOM update. — [Chrome for Developers: same-document view transitions](https://developer.chrome.com/docs/web-platform/view-transitions/same-document); [MDN view-transition-name](https://developer.mozilla.org/docs/Web/CSS/view-transition-name) (the `match-element` value is same-document only); [MDN: Using the View Transition API](https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API/Using)
- **NN/g on scrolljacking:**
  - Most participants were at least mildly disoriented, and every participant who visited Crypto.com was.
  - It was tolerated best when it progressively revealed relevant information and when few scroll interactions were needed to see a change.
  - Task-oriented users had much less patience than browsing users. — [NN/g: Scrolljacking 101](https://www.nngroup.com/articles/scrolljacking-101/)
- **Breaking the frame:**
  - `overflow-clip-margin` sets how far content may paint outside an `overflow: clip` box before it is clipped. — [MDN](https://developer.mozilla.org/docs/Web/CSS/overflow-clip-margin)
  - The viewport-unit breakout pattern lets an element escape its column. — [Cloud Four](https://cloudfour.com/thinks/breaking-out-with-viewport-units-and-calc/)
  - The "out of bounds" photo convention has the subject break the frame edge. — [Envato Tuts+](https://design.tutsplus.com/articles/captivating-and-amazing-out-of-bounds-photo-effects--psd-10080)
- **Scroll-linked without JavaScript:** CSS `animation-timeline: scroll()/view()` works for entrance and exit beats. — [MDN: CSS scroll-driven animations](https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_scroll-driven_animations)
- **Reduced motion:** `prefers-reduced-motion` ([MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion)); WCAG 2.3.3 Animation from Interactions ([W3C](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)); GSAP's accessibility guidance ([GSAP a11y](https://www.gsap.com/resources/a11y/)).

### Inferences (staging plan)
- **Step-out beat at the end of the hero.**
  - Render the last hero segment as two alpha streams: the plate/environment and the character.
  - Over the last ~10–15% of the hero scroll:
    1. Animate the plate's `clip-path: inset(... round R)` frame and opacity to 0. The plate also carries any hero-only visuals.
    2. Never clip the character layer.
    3. Let one foot cross the frame line a few frames before the plate fades (the "out of bounds" beat).
    4. Hand the character off from the scroll-scrubbed sequence to a fixed or sticky "stage" layer that plays an idle loop.
  - Blender holdout and shadow catcher let you render his contact shadow separately, so it fades with the plate or stays on the page as wanted.
- **Travel or cut?**
  - Adjacent sections with spatial continuity, such as hero → About: scrubbed **Flip.fit to a placeholder**. Keep each travel under about one viewport of scroll and finish it before the next section's reading area arrives.
  - Nav clicks and far jumps: a **triggered cut**. He plays a short exit beat (ducks or turns out, faster than the entrance), the page jumps, then he plays an entrance beat. A same-document View Transition can morph a small "him" chip or the face canvas wrapper between positions.
  - Contact: never pin it or hijack scroll there, because users are task-oriented (NN/g).
- **Hub pose.** Author every pre-rendered entrance/exit clip to start and end on one shared idle pose, so any cut lands cleanly. Ronin161's discrete pose states are the precedent.
- **Scanning safety.** While moving, he stays in the gutter or side column and never sweeps across body-text columns. Interaction layers turn on (`pointer-events`) only once he has settled, as in Roman Jean-Elie's per-section toggling.
- **Consistent timing grammar.** Use one entrance duration and one shorter exit duration per element type, applied across all sections (6G's rule), so the character's moves feel directed, not random.

### Gaps
- No Apple page or NYT/Bloomberg interactive was verified in this pass that moves a single character between sections. Apple moves products.
- I found no published measurements of how a travelling character affects reading or scanning, beyond NN/g's general scrolljacking findings.
- Cross-document view transitions (`@view-transition`) were not researched, since the site is single-page.

---

## 3. What are the strongest, premium Contact and Footer interaction ideas with references?

### Takeaway
Contact should be a small state machine that mirrors the form: idle → listening (focus) → reading (typing) → thinking (sending) → celebrate or oops. The props should leave his hand and become real UI, so the résumé paper becomes the download chip and the message becomes a paper plane, and the form card should sit physically in front of him without ever hiding a focused control. Footer ideas are best taken from film end credits: they conclude the story, recap it, and pay off one last gag. Combine that with a stage-curtain footer reveal and a single wave goodbye. None of the résumé-throw or catch-the-copied-email ideas has a documented award-winning precedent. They are design proposals built from the patterns cited below.

### Cited Findings

**Contact patterns**
- **Paper-plane send:**
  - CSS-only: the plane flies off with translate and fade, and the button turns to "Sent". — [CodePen (hiroyaiizuka)](https://codepen.io/hiroyaiizuka/pen/qvZbze/)
  - An SVG plane follows a curved path using `offset-distance`. — [CodePen (AliKlein)](https://codepen.io/AliKlein/pen/qbJyGE)
  - The plane rotates in 3D before flying. — [CodePen (wheatup)](https://codepen.io/wheatup/pen/YzVJrLL)
  - The plane takes off along a curve and a check lands in its place. — [21st.dev send button](https://21st.dev/@xevrion/components/xevrion-send-button.md)
  - The button morphs into a plane with a smoke trail. — [Framer FlyButton](https://www.framer.com/marketplace/components/flybutton/)
  - Curved flights use [offset-path (MDN)](https://developer.mozilla.org/en-US/docs/Web/CSS/offset-path).
- **Copy-to-clipboard feedback:**
  - Clipboard icon morphs to a check with spring motion. — [21st.dev Animated Copy Icon](https://21st.dev/@abushaidislam7/components/animated-copy-icon.md)
  - "Copied" label swap, ripple, or a toast that floats up beside the button. — [CSS Portal](https://www.cssportal.com/blog/?p=806); [CSS Portal](https://www.cssportal.com/blog/?p=753)
  - A distinct error state if the clipboard write fails. — [21st.dev copy button (lumesec)](https://21st.dev/@lumesec/components/ui-copy-button.md)
  - A copy popup made for email addresses that cross-fades text states and auto-resets. — [Framer Copy Popup](https://www.framer.com/marketplace/components/copy-popup/)
  - The API is [Clipboard.writeText (MDN)](https://developer.mozilla.org/en-US/docs/Web/API/Clipboard/writeText), which needs a secure context.
- **Character state machines for UI reactions:**
  - A Rive AI-assistant character uses six states: idle, thinking, confused, sad, agree, listening. — [Contra (Adewunmi)](https://contra.com/p/Qqq3Y7v2-ai-assistant-character-animation-rive-and-state-machine)
  - Rive form mascots switch to success or fail states on submit (snippet; page not opened). — [Contra: state-driven animated login flows](https://contra.com/p/ks3NMZRZ-buillt-interactive-state-driven-animated-login-flows-in-rive)
  - Boolean and number inputs (e.g., `isSpeaking`, `mouthShape`) drive mascots. — [DEV: Duolingo-style mascot with Rive](https://dev.to/uianimation/building-duolingo-style-ai-mascot-animations-with-rive-2446)
- **Contact as a staged reveal:** Roman Jean-Elie's Contact expands the portal to fullscreen, morphs it into "MEET ME" letters, widens FOV to 150, then collapses the mask to reveal the DOM text. — [Codrops](https://tympanus.net/codrops/?p=104256)
- **Prop-in-hand from type:** the "stolen letter" (a masthead letter in the model's hand). — [CreativePro](https://creativepro.com/?p=14360016)
- **Constraints:** the focused field or button must not be fully covered ([W3C 2.4.11](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html)). Status messages such as "Copied" or "Sent" should be announced through live regions ([MDN ARIA live regions](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/ARIA_Live_Regions)).

**Footer and sign-off patterns**
- **WALL·E end credits:** end-title director Jim Capobianco says their main purpose was to conclude the story. The style moves through art history from cave paintings to Van Gogh, and finishes with a pixel-art version of the characters wandering around the credits. — [Art of the Title: WALL·E](https://www.artofthetitle.com/title/walle)
- **Ratatouille:** the end of the credits crawl reveals the rat has finally got the cheese, a payoff gag in warm 2D style. — [Art of the Title: Ratatouille](https://artofthetitle.com/title/ratatouille)
- **Monsters, Inc.:** a paper-cutout, door-themed end sequence. Designer Geefwee Boedoe noted that a back-end title sequence already feels like an afterthought, which is why he saw it as a challenge. — [Art of the Title: Monsters, Inc.](https://www.artofthetitle.com/title/monsters-inc/)
- **The Incredibles:** Teddy Newton's graphic 2D end credits are described as a 2D expression of the 3D film (snippet). — [Animation Studies blog: Saving the best for last](https://blog.animationstudies.org/saving-the-best-for-last/)
- **Lightyear:** Perception describes end titles as a recap of the movie. — [AWN](https://www.awn.com/print/animationworld/perception-helps-pixar-start-and-finish-lightyear-titles)
- **6G Studio:** a pixel-art version of the avatar lives in a hidden 404 game, a "flattened" alternate form of the hero character. — [Codrops](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- **Curtain / stage footer (sticky reveal):**
  - The footer sits under the page at `z-index: -1` and fades, scales and sharpens as scroll uncovers it. — [Motion.dev Footer Reveal](https://motion.dev/ui/components/footer-reveal)
  - The CSS walkthrough. — [Piccalilli: Sticky revealing footer](https://piccalil.li/blog/sticky-revealing-footer)
  - A CSS-only version. — [Hongkiat](https://hongkiat.com/blog/css-only-on-scroll-reveal)
  - The content slides away from the footer "like a shutter on a window". — [Elegant Themes](https://www.elegantthemes.com/blog/divi-resources/how-to-create-a-sticky-footer-reveal-with-divi)
- **Awwwards footer references** (inspiration pages; motion not inspected):
  - Scroll Sentient Foundation's footer "closes the journey" instead of just parking links, with a human figure forming as the signature move (snippet). — [Awwwards](https://www.awwwards.com/inspiration/scroll-sentient-foundation)
  - Filippo Ruffini's portfolio footer has an easter-egg animation. — [Awwwards](https://www.awwwards.com/inspiration/footer-animation-filippo-ruffini-portfolio)
  - Thorgal footer, tagged page and scroll transition. — [Awwwards](https://www.awwwards.com/inspiration/footer-thorgal)
  - Playful footer. — [Awwwards](https://www.awwwards.com/inspiration/playfull-footer)

### Inferences (ranked proposals)

**Contact, ranked**
1. **"Leaning on the counter" composition.**
   - He stands behind the form card at z2, with the card at z3. His forearms rest on the card's top edge: render the arms with a card-proxy holdout, or render a separate "arms over card" layer at z3+.
   - A shadow-catcher pass gives his forearm shadow on the card, multiplied onto it.
   - His head and shoulders rise above the card and overlap the "Get in touch" heading's last word, which sits behind him (magazine-masthead overlap).
   - The fields, labels, send button and focus rings are never covered.
2. **He watches you type** (live WebGPU face).
   - Gaze follows the focused field. Read the field's rect plus the caret position and feed it to his eye and head targets.
   - States follow the Rive-style machine: idle → listening (focus) → reading (input events, slight nods) → thinking (submit pending) → celebrate (2xx) or oops (error: he looks at the invalid field, while the error text itself carries the meaning).
   - Debounce so he doesn't twitch on every keystroke.
3. **Send = paper plane he throws.**
   - On submit, a pre-rendered "fold-and-throw" clip plays. At the release frame a DOM/SVG plane spawns at his hand anchor and flies along an `offset-path` arc off-screen.
   - Success: the plane loops back and lands as a "Sent ✓" chip he catches, or he gives a thumbs-up.
   - Failure: the plane nose-dives back to the button with the error message.
   - Export per-frame hand screen coordinates from Blender (e.g., a projected empty's 2D position as JSON) so DOM props spawn exactly at his hand.
4. **Résumé hand-off.**
   - Hovering "Download résumé" makes him produce a paper from behind his back.
   - On click, he tosses it. The paper (a DOM element) arcs from his hand anchor and Flip-morphs into the download chip, which shows a squash-and-settle and file size.
   - The actual download happens on that user click only. No auto-download.
5. **Copy email: he catches it.**
   - Clicking the email pill copies it, and a ghost of the address text flies to his hand. He catches it, pockets it or winks, and the pill shows "Copied" with an `aria-live` announcement.
   - If the clipboard write fails, he shrugs and the pill shows the failure message.
6. **Stolen letter.** He holds the "@" from the email pill, or a letter of "Get in touch", as an idle prop. When the email pill is hovered, he puts the "@" back.

**Footer, ranked**
1. **End credits.**
   - The footer is styled as film credits ("Directed, modelled and rigged by …", "Rendered in Blender Cycles", "Starring …") and doubles as a recap of the projects (Lightyear's recap idea).
   - He sits on the footer's top edge with his legs dangling in front of the footer panel (front layer) and his torso behind the edge line (back layer).
2. **One wave goodbye.** When the footer first enters view (IntersectionObserver), he waves once, then idles. Never loop the wave (WCAG 2.2.2 Pause, Stop, Hide: [W3C](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)).
3. **Curtain call.** Use the sticky-reveal footer as a stage: the page "curtain" lifts to reveal him taking a bow, then he waves.
4. **Back-to-top with him.**
   - Hovering the back-to-top button makes him point up. Clicking it scrolls up smoothly.
   - With reduced motion, the jump is instant and he just glances upward.
5. **Post-credits stinger.** After the footer has been fully visible and idle for a while, play a tiny payoff gag (Ratatouille's cheese, WALL·E's pixel-art coda). For example, a pixel-art or flat 2D version of him walks across the very bottom line, like 6G's pixel avatar and the Incredibles' 2D credits.

**Fallbacks:** each Contact and Footer beat needs a static-pose equivalent under `prefers-reduced-motion`.

### Gaps
- I found no award-winning live site documented with a character who throws or hands over a résumé, catches copied text, or sits on the footer edge. These are proposals, not precedents.
- Awwwards footer and element pages give only tags or short descriptions in fetched text. I could not inspect their motion, so their character content is unverified, especially whether the Scroll Sentient Foundation figure waves.
- Game end-credits precedents beyond Pixar films were not researched in this pass.
- I found no premium character-plus-form case study beyond Rive freelancer portfolios. Earlier research on the login-character pattern should be used alongside this.
