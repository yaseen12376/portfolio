# Character and UI coupling: interaction patterns for a portfolio built around an on-page character

Scope: how an animated character and the page's UI react to each other (forms, buttons, downloads, layout, gaze, a companion across sections), with evidence on what delights and what annoys. General mascot/Disney/motion-system material is deliberately left out (covered elsewhere). Research date 2026-12-12.

Source note: CodePen pages returned HTTP 403 to automated fetching, so Darin Senneff's original Yeti pen is described from a faithful gist copy of its code (cited). Several academic papers could only be verified at abstract level; where findings come from abstracts or summaries, that is stated.

---

## 1. Character and form coupling: watching the caret, covering eyes, reacting to validation, nervous at submit, celebrating only on confirmed success

### Takeaway
The canonical pattern (Senneff's Yeti, Rive's "Login Teddy") is a small state machine: *idle → look (gaze driven by caret x) → hands-up on password focus → success/fail triggers fired by the app after the server answers*. Gaze is computed from caret geometry using a **mirror-div measurement**, because browsers do not expose caret rectangles inside `<input>`/`<textarea>`. Success should be fired only on confirmed server success; optimistic celebration is wrong for a contact form because its failure is costly and not binary-trivial.

### Cited Findings

**The Yeti login (Darin Senneff, 2018), as reconstructed from a gist copy of the pen's code**
- Gaze follows the **text caret, not the mouse**. `getCoord()` reads `email.selectionEnd`, builds a hidden `div` that copies the input's computed styles, fills it with the text up to the caret, appends a `span` holding the rest (or a `.`), then walks the `offsetParent` chain of that span and of the input to get page coordinates (`caretPos`); the div is then removed — [gist copy "Yeti Login from Darin S"](https://gist.github.com/BlackBox-cmd/1429909223fe138aec425180d92c52bd)
- Each facial feature (eyes, nose, mouth) gets an angle via `Math.atan2` from the feature toward a point at (caret x, input y + 25); offsets are `cos(angle) × horizontalMax` and `sin(angle) × verticalMax`. Ears and hair move/scale in the **opposite** direction to sell head turn (parallax). All moves are 1 s `Expo.easeOut` tweens (GSAP `TweenMax`); on blur, `resetFace()` returns to neutral — [gist copy](https://gist.github.com/BlackBox-cmd/1429909223fe138aec425180d92c52bd)
- Typing state changes the expression: empty input → small mouth; any text → medium mouth and eyes scaled to 0.85; text containing "@" → large mouth, tooth shown, eyes scaled to 0.65. The code's own comment calls it "very crude email validation" — [gist copy](https://gist.github.com/BlackBox-cmd/1429909223fe138aec425180d92c52bd)
- Password focus → `coverEyes()` raises both arms over the eyes, with the right arm starting 0.1 s after the left (staggered, so it reads as a gesture, not a mechanism); blur → `uncoverEyes()` drops them. This copy has no show-password peek — [gist copy](https://gist.github.com/BlackBox-cmd/1429909223fe138aec425180d92c52bd)
- Original pen URL (not fetchable by bots, HTTP 403): [codepen.io/dsenneff/pen/QajVxO](https://codepen.io/dsenneff/pen/QajVxO). Recreations credit "the wonderful Yeti Login Codepen by Darin S." — [Webflow "Yeti Login"](https://webflow.com/made-in-webflow/website/yeti-login)
- Alvaro Montoro's HTML/CSS rebuild adds a **"show password" variation: the character closes its eyes when "Show Password" is checked**; his follow-up notes that Senneff's version moves the whole head while following the text input, and that his plain-CSS SVG animation was choppy so he moved to GreenSock — [Montoro, building an interactive login form](https://alvaromontoro.com/blog/67856/building-an-interactive-login-form-with-html-and-css); [Montoro, form interactivity](https://alvaromontoro.com/blog/67861/building-an-interactive-form-interactivity); [DEV mirror](https://dev.to/alvaromontoro/building-an-interactive-login-form-with-html-and-css-1i2n)
- Awwwards keeps a "No peeking" login micro-interaction in its inspiration library — [Awwwards inspiration](https://www.awwwards.com/inspiration/no-peeking-codepen-login-form-microinteraction)

**Rive "Login Teddy" (state-machine version of the same pattern)**
- States: Idle (slow breathing + 1–2 blinks), Look (Look Left / Look Right mixed in a **1D blend**), Hands up / Hands down, Success (happy, upward stretch), Fail (shocked, sideways head move) — [Rive blog: Animated login screen design](https://rive.app/blog/animated-login-screen-design)
- Inputs: `isChecking` (bool, enters Look while the username field is in use), `numLook` (number 0 = left … 100 = right, drives the blend), `isHandsUp` (bool, password), `trigSuccess` / `trigFail` (**triggers**, chosen because they "activate an animation at a specific moment") — [Rive blog](https://rive.app/blog/animated-login-screen-design)
- Transition timings: look in/out 200 ms; idle → hands up 500 ms; hands down → idle 1000 ms; success → idle 1000 ms; fail → idle 500 ms; success/fail return to idle only after the reaction completes (exit time 100 %) — [Rive blog](https://rive.app/blog/animated-login-screen-design)
- Layering: the States layer sits above the Look layer so the Fail head shake is not overridden by gaze. Rig: translation constraint strengths pupils 40, nose 25, eyes/mouth/brows 20, ears **negative** (move opposite the look); a Distance constraint clamps the look target "so the face doesn't break" — [Rive blog](https://rive.app/blog/animated-login-screen-design)
- In the Rive write-up, eyes follow the field as a whole ("Teddy's eyes move and follow the text"); it does not specify a caret-to-`numLook` mapping — [Rive blog](https://rive.app/blog/animated-login-screen-design)
- Source files: Rive community "Animated login screen" — [rive.app/community/2244-4437-animated-login-screen](https://rive.app/community/2244-4437-animated-login-screen); marketplace remix "login machineteddy" (credited as a remix of "Auth Teddy", originally "Animated Login Character" by JcToon, CC BY) — [Rive marketplace](https://rive.app/marketplace/17307-32468-login-machineteddy/)
- React wiring with `useRive` and a named state machine — [Marmelab: Rive, animate web UIs with state machines](https://marmelab.com/blog/2023/01/30/rive-animation-state-machine.html)

**Caret geometry APIs**
- The mirror-div technique is packaged as `textarea-caret` (component/textarea-caret-position): a hidden div styled like the field, text up to the caret copied in, returns `{top, left, height}` for a caret index — [npm textarea-caret](https://npmjs.com/package/textarea-caret); [README](https://unpkg.com/textarea-caret@3.1.0/README.md)
- A `getBoundingClientRect()`-on-marker-span variant is shown in a tutorial — [DEV: calculate the coordinates of the cursor in a text area](https://dev.to/phuocng/calculate-the-coordinates-of-the-current-cursor-in-a-text-area-cle)
- Browsers do not expose selection bounds for `<input>`/`<textarea>`; Chromium has an Intent to Prototype for `getSelectionBoundingClientRect()` on those elements, so the mirror approach is still needed today — [blink-dev intent](https://groups.google.com/a/chromium.org/g/blink-dev/c/TYc-kViyDyc)
- For ordinary page text (not form fields), `Range.getBoundingClientRect()` gives the rectangle of a text range directly — [MDN Range.getBoundingClientRect](https://developer.mozilla.org/en-US/docs/Web/API/Range/getBoundingClientRect)

**Optimistic vs confirmed feedback (when to celebrate)**
- Optimistic UI fits stable APIs with ~97–99 % success, simple binary outcomes, **non-critical** elements, and responses under ~2 s; failures must be communicated within the ~2 s flow and proportionally (a quiet revert for a "like", not a big error) — [Mishunov, "True Lies of Optimistic User Interfaces", Smashing Magazine](https://www.smashingmagazine.com/2016/11/true-lies-of-optimistic-user-interfaces/)
- The same article: "the interface should catch potential errors and problems before a request is sent", and acknowledge input within ~100 ms — [Smashing](https://www.smashingmagazine.com/2016/11/true-lies-of-optimistic-user-interfaces/)

### Inferences
- **Field geometry mapping for this site (three.js live face):** on `input`/`selectionchange`/`keyup`/`click` in Name/Email/Message, compute the caret's client rect (mirror div for `<input>`/`<textarea>`), convert it to a world-space target by unprojecting the caret's screen point onto a plane at the face's depth, then drive head yaw/pitch (small, about 30 % weight) and eyes (full weight) toward it with a clamp like Rive's Distance constraint. Smooth with a critically damped spring (roughly Rive's 200 ms look blend) so per-keystroke jumps don't jitter; the Yeti's 1 s ease-out is too slow for a live 3D face that is also tracking a caret on every keystroke.
- **Textarea (Message) specifics:** the caret wraps to new lines, so the target also moves vertically; scale pitch down so he doesn't nod every line. When the caret leaves the visible part of a scrolled textarea, clamp to the textarea's rect.
- **Expression ladder, not a binary:** reuse the Yeti idea of progressive expression from field content, mapped to *validity*, not character count: neutral while typing the email → small brighten when `input.validity.valid` first becomes true (once per field, not per keystroke) → no reaction for the name field beyond gaze.
- **Password-field equivalent:** this site has no password, so the "cover eyes" gag has no natural slot. Plausible analogues: look away (polite) when the Message field is focused and over ~N characters (privacy courtesy), or a tiny "I'll read it later" glance away. Keep it one-shot per session.
- **Validation errors:** on blur with an invalid email, he can look at the error text (gaze target = the error message's rect), with a small concerned brow, while the error text itself carries the meaning (see §5). Don't use a "shocked" fail reaction for field-level errors; save stronger reactions for the submit result.
- **Submit sequence:** click → button disables and shows "Sending…" immediately (<100 ms) → he goes "nervous/attentive" (looks at the button, small fidget) only if the request exceeds ~300–400 ms (avoids a flash of anxiety on fast responses) → `trigSuccess` only on a 2xx from the form endpoint → on failure, a sympathetic reaction plus a visible error with a retry and a mailto fallback. The contact form is a critical, non-trivial action, so per Mishunov it should not be optimistic.
- Use **triggers** (one-shot) for outcomes and **booleans/numbers** for continuous states (focus, gaze), as Teddy does; in three.js that becomes a small finite-state machine with a priority-layered blend (outcome layer above gaze layer).

### Gaps
- Whether Senneff published a later "v2" with a show-password peek, and any write-up by Senneff himself; none found (only the code copy and third-party rebuilds).
- The Rive implementation post (`/blog/animated-login-screen-implementation`) returned 404, so the exact code mapping of text to `numLook` could not be confirmed.
- No user study found that measures whether caret-watching characters change form completion or error rates; evidence is practitioner and showcase-level only.

---

## 2. Character and button/document coupling: handing over the résumé, pressing buttons, carrying content between sections, while keeping the action instant

### Takeaway
Run the character's "hand-off" in parallel with the real action, never in front of it: the browser download or navigation fires on the click itself, and the animation is a non-blocking, skippable flourish. NN/g documents that animations users must sit through on every use become annoying by the third viewing and push people off the site.

### Cited Findings
- Feedback must begin within 0.1 s of the user's action to keep the feeling of direct manipulation — [NN/g, The Role of Animation and Motion in UX](https://www.nngroup.com/articles/animation-usability/)
- NN/g's Newton Running example: a menu animation that cannot be skipped once triggered; "the second viewing is tiresome, and the third is downright annoying"; "Gratuitous, purposeless animations discourage the user from interacting further with the website" — [NN/g animation usability](https://www.nngroup.com/articles/animation-usability/)
- "The more frequent the animation, the more subtle and shorter" it should be; at ~500 ms animations start to feel like a drag — [NN/g, Executing UX Animations: Duration and Motion Characteristics](https://www.nngroup.com/articles/animation-duration/)
- NN/g frames animation as most appropriate for subtle feedback on micro-interactions, not to "induce delight" — [NN/g, The Role of Animation and Motion in UX (purpose)](https://www.nngroup.com/articles/animation-purpose-ux/)
- Microsoft's agent guidelines: use the character "as an enhancement, rather than a replacement of, the primary interface. Avoid implementing any feature or operation that exclusively requires a character." — [Microsoft Agent: Be Non-Exclusive](https://learn.microsoft.com/en-us/windows/win32/lwef/be-non-exclusive)
- The HTML `download` attribute on `<a>` triggers a file download natively from the link, with no script needed — [MDN `<a>` download attribute](https://developer.mozilla.org/en-US/docs/Web/HTML/Element/a#download)
- Bruno Simon's folio placed the car beside the title so that bumping "BRUNO SIMON" at the start would "maximise understandability of elements being moveable": the character's first physical action teaches what the UI affords — [Bruno Simon, portfolio case study](https://medium.com/@bruno_simon/bruno-simon-portfolio-case-study-960402cc259b)

### Inferences
- **Résumé download:** keep it a real `<a href="/resume.pdf" download>` so the file starts on click (and still works with JS off, keyboard, and middle-click). On `click`, fire a ≤600 ms "hand-over" in parallel: he pulls a document from off-frame and holds it toward the button, or a paper-plane sprite flies from his hand to the browser's download area (top-right in Chromium). Never `preventDefault()` and `setTimeout` the download behind the animation.
- **Pre-baked clips vs live face:** the hand-over is a body action, so it suits a short pre-rendered Cycles clip (webm/alpha or image sequence) cross-faded in while the live face keeps tracking. Preload it on hover/focus of the button (desktop) or when Contact enters the viewport (mobile), so the reaction starts within 100 ms.
- **Pressing buttons:** for the main CTA, an "anticipation" pose on hover/focus (he leans toward it) is cheap and informative; the actual press feedback is the button's own state change. Do not make the character press it *for* the user; that adds latency and steals agency (Microsoft's "keep the user in control").
- **Carrying content between sections:** as a scroll transition (e.g. he carries a project diorama from Work into About), tie it to scroll position (scrubbed, reversible), never to a timed sequence that locks scrolling (see §4 on scrolljacking).
- **Navigation clicks:** a nav click should scroll or route immediately; at most he turns to look toward the destination as it happens.

### Gaps
- No controlled study found on "character performs the action" vs "character reacts to the user's action" for download/CTA conversion. Recommendations above are inferred from NN/g's latency and repetition findings and Microsoft's agent guidelines.

---

## 3. UI that reacts to the character: nudged, lit or shadowed elements, text that makes room, gaze-led attention

### Takeaway
There is solid evidence that **a face's gaze steers viewers' attention to what it looks at** (eye-tracking on ads), which justifies "UI follows his gaze": have him look at the thing you want read (a CTA, a project title). Technically, "text makes room" is now practical with per-line width layout (Pretext, 2026) or `shape-outside`; physical "nudging" of UI by the character is proven in Bruno Simon's folio.

### Cited Findings
- **Gaze cueing in layout:** in James Breeze's eye-tracking of 106 people, a baby looking out of the page drew fixations to the face at the expense of the headline; when the baby faced the headline, the headline and copy got far more attention. A commenter notes there was no face-free control — [Neuromarketing: baby heat maps](https://www.neurosciencemarketing.com/blog/articles/baby-heat-maps.htm)
- Academic replication on banner ads: with mutual (direct) gaze, attention stayed on the face rather than text/product, weakening memory for the brand and message; averted gaze toward the product helped — [Sajjacholapunt & Ball 2014, Frontiers in Psychology](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2014.00166/pdf)
- Gaze direction toward a product also influenced product judgments — [Palcu et al., "Judgments at Gaze Value", Frontiers in Psychology (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5454066/)
- **Text that makes room:** Pretext (Cheng Lou, 2026) lays out text with a different width per line (`layoutNextLineRange`), enabling text to reflow around moving obstacles at 60 fps; official demos at chenglou.me/pretext — [Pretext README](https://cdn.jsdelivr.net/npm/@chenglou/pretext@0.0.9/README.md); [VentureBeat on Pretext](https://venturebeat.com/technology/midjourney-engineer-debuts-new-vibe-coded-open-source-standard-pretext-to)
- A community demo flows article text around a **moving video silhouette** (foreground matte extracted from video), i.e. exactly "text makes room for a moving character" — [MatteFlow write-up](https://nullkdev.github.io/blog/pretext/matteflow)
- CSS `shape-outside` (static or per-frame updated) wraps inline text around a float's shape, including an image's alpha channel — [MDN shape-outside](https://developer.mozilla.org/en-US/docs/Web/CSS/shape-outside)
- **Physical nudging:** Bruno Simon's 3D title letters are physics objects that the car bumps; a deliberate teaching device (see §2) — [Bruno Simon case study](https://medium.com/@bruno_simon/bruno-simon-portfolio-case-study-960402cc259b)
- **"He looks where you look":** Codrops tutorial for a three.js character whose head follows the mouse and plays random animations on click (Kyle Wetton, 2019) — [Codrops: How to Create an Interactive 3D Character with Three.js](https://tympanus.net/codrops/2019/10/14/how-to-create-an-interactive-3d-character-with-three-js/); three.js forum guidance to make the head a separate child object and use `.lookAt` — [three.js forum](https://discourse.threejs.org/t/specific-part-of-3d-model-to-follow-mouse/59229)
- Awwwards inspiration entries for head tracking plus eye blinking on mouse movement, and for a mascot attached to a CTA — [cesarolvr.com head tracking](https://www.awwwards.com/inspiration/head-tracking-and-eye-blinking-with-mouse-movement-cesarolvr-com); [Mascot CTA, Fiddle Digital](https://www.awwwards.com/inspiration/mascot-cta-fiddle-digital-1); [Dave Holloway portfolio, mouse-follow hero](https://www.awwwards.com/inspiration/interactive-hero-illustration-with-mouse-follow-gold-mode-dave-holloway-portfolio)
- NN/g: motion in the periphery "triggers a stimulus-driven shift in visual attention"; elements that change position attract attention faster than slow fades — [NN/g animation usability](https://www.nngroup.com/articles/animation-usability/)

### Inferences
- **Gaze as a pointer, used sparingly:** in each section's resting state, aim his eyes at the one thing a recruiter should read next (the project title in Work, the role line in Experience, the Send button once the form is valid). Avoid sustained **direct eye contact** with the viewer while text needs reading; the ad research shows mutual gaze holds attention on the face.
- **Two-way gaze loop:** cursor/focus → he looks at it (follows you); then on idle (no pointer movement ~3–5 s), he looks at the next CTA (you follow him). Keyboard focus should count as "where you look" so keyboard users get the same behaviour.
- **Light/shadow coupling (cheap, high-impact):** since the Cycles lighting is baked, fake his influence on the DOM with a CSS radial-gradient "spill" or `drop-shadow` on nearby cards, positioned from his projected screen bounds each frame; or let cards he stands near get a slight rim highlight. This reads as him being *in* the page rather than in a frame. Keep it to opacity/color, which WCAG does not count as motion (see §5).
- **Text makes room:** use Pretext or `shape-outside` with his projected silhouette only for short display text (a section intro), not body copy, so reading lines don't change length while being read (NN/g's worst scrolljacking case is moving text while reading, §4).
- **CV-themed coupling:** the hero's bounding box already treats him as a detected object; extend that vocabulary: hovering a project could make him "detect" it (box + label appear around the card, his head turns to it), which links his persona (CV engineer) to the UI.

### Gaps
- No usability study found specifically on DOM elements reacting to an on-page character (nudge/light/shadow); this part rests on showcase examples and attention research.
- Gaze-cue evidence comes from static ads; no web study found on animated, cursor-following characters and click-through.

---

## 4. Companion patterns across a page: persistent docked character vs per-section appearances; hand-offs; how often he should act

### Takeaway
The research record (Clippy, Microsoft Agent guidance, Horvitz's mixed-initiative principles) agrees: an agent harms when it **interrupts**, **repeats**, **misjudges timing** and **can't be dismissed**; it helps when it is user-controllable, varied, and placed where users already spend time. Animated agents reliably improve *subjective* ratings (likeability, engagement) but have only small effects on *task performance*. Repeated identical stimuli habituate fast; variation slows habituation.

### Cited Findings

**Clippy and Microsoft Agent**
- Office 97 beta testers inside and outside Microsoft warned about Clippy; the key complaint was that he couldn't be properly switched off ("Don't show me this tip again" was usually ignored); he gave the same tips to a first-day temp and a 20-year veteran; typing "Dear" + Enter triggered a letter-writing prompt — [Office Watch, Clippy at 30](https://office-watch.com/2026/microsoft-clippy-history-copilot/)
- Byron Reeves (Stanford researcher whose work inspired Clippy): "the worst thing about Clippy… was that he interrupted" — [Office Watch](https://office-watch.com/2026/microsoft-clippy-history-copilot/)
- Clippy was off by default from Office XP (2001); Microsoft's own 2001 ad campaign mocked him as "useless. Obsolete." — [Office Watch](https://office-watch.com/2026/microsoft-clippy-history-copilot/)
- Commentary on triggers vs meaning (help based on surface triggers, not context) and repetition — [5 Lessons from Microsoft's Clippy (Medium)](https://medium.com/twentybn/5-lessons-from-clippys-failure-efc69297eac1); [The New Stack](https://thenewstack.io/humanity-vs-clippy-lessons-from-microsofts-failed-virtual-assistant/)
- Microsoft Agent guidelines: let users choose when to interact; a user should be able to dismiss the character "and have it return only with the user's permission. Forcing character interaction on users can have a serious negative effect." — [Be Non-Exclusive](https://learn.microsoft.com/en-us/windows/win32/lwef/be-non-exclusive)
- Vary animation and speech: a character that always does the same thing is perceived as "boring, disinterested, or even rude"; assign several animations per state and pick randomly; branching probabilities within animations — [Use Natural Variation](https://learn.microsoft.com/en-us/windows/win32/lwef/use-natural-variation)
- Idle animations should "communicate the state of the character, but not to distract the user"; large movements are not suited to idle; idle escalates through levels (deepest: sleeping, listening to music with headphones); big motion is for getting attention, particularly outside the user's current focus — [Microsoft Agent: Agent States](https://learn.microsoft.com/en-us/windows/win32/lwef/agent-states)

**Mixed-initiative timing (Horvitz, CHI '99, Microsoft Research)**
- Key problems with interface agents include "poor guessing about the goals and needs of users, inadequate consideration of the costs and benefits of automated action, poor timing of action"; the paper's principles include considering the status of the user's attention when timing services, allowing efficient direct invocation and termination, minimizing the cost of poor guesses about action and timing, socially appropriate behaviour, and maintaining working memory of recent interactions — [Horvitz, Principles of Mixed-Initiative User Interfaces (PDF)](https://www.erichorvitz.com/chi99horvitz.pdf); [Microsoft Research page](https://www.microsoft.com/en-us/research/publication/principles-mixed-initiative-user-interfaces/)

**Persona effect and meta-analyses**
- Lester et al. (CHI 1997), 100 middle-school students with "Herman the Bug": lifelike agents were perceived as helpful, credible and entertaining, the effect held even for **highly muted** agents, and more expressive agents were rated more positively — [CHI 97 paper](https://chi1997.acm.org/proceedings/paper/jl.html); [PDF](https://www.inf.ed.ac.uk/teaching/courses/irm/reviews/old-papers/lester.pdf)
- Dehn & van Mulken (2000) review: empirical studies of animated agents were "small in number" and differed in the effects measured; the field was driven by speculated effects on motivation and cognition — [IJHCS 52(1), dblp record](https://dblp.org/rec/journals/ijmms/DehnM00)
- Yee, Bailenson & Rickertsen (CHI 2007) meta-analysis (46 studies reviewed, 25 meta-analysed): effects of adding a face were **larger for subjective measures than for behavioural/task performance**; *including* an agent mattered more than making it more realistic; overall effect small (~2.5 % of variance) — [Stanford VHIL](https://vhil.stanford.edu/publications/avatars-and-agents/meta-analysis-impact-inclusion-and-realism-human-faces-user)
- Schroeder, Adesope & Gilbert (2013) meta-analysis of pedagogical agents (43 studies, 3,088 participants): small but significant learning effect; larger for K-12 than post-secondary; agents communicating via on-screen text outperformed narration — [WSU repository record](https://rex.libraries.wsu.edu/esploro/outputs/journalArticle/How-Effective-are-Pedagogical-Agents-for/99900601056901842)

**Habituation (why repetition decays and variation helps)**
- fMRI and field studies (BYU, Vance, Anderson, Jenkins et al.): attention to repeated warnings drops sharply over a work week with partial overnight recovery; **polymorphic** (visually varying) warnings resisted habituation; in a 3-week field study adherence fell much more slowly with polymorphic warnings — [MIS Quarterly 42(2), 2018](https://aisel.aisnet.org/misq/vol42/iss2/3); [Schneier summary](https://www.schneier.com/?p=6844)

**Duolingo's character system**
- Each World Character has a unique animation that plays when a learner answers correctly; separate "mid-lesson" interstitials reward streaks of correct answers; characters were placed "in places where learners spent most of their time" — [Duolingo blog: Building character](https://blog.duolingo.com/building-character/)
- Duolingo runs in-lesson characters on Rive state machines; viseme mouth shapes were plugged into Rive's state machine for lip-sync across ten characters — [Duolingo: World character visemes](https://blog.duolingo.com/world-character-visemes); Lily's video-call version uses nested artboards so head and body move independently — [Rive: Duolingo's Lily](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)

**Scroll choreography**
- NN/g testing: scrolljacking threatened user control, discoverability, attention, efficiency and task success; task-oriented users had much less patience than explorers; worst case is altered scroll rate plus changing text; best tolerated when it progressively discloses relevant information with few scroll steps per change — [NN/g Scrolljacking 101](https://www.nngroup.com/articles/scrolljacking-101/); scroll-triggered reveals that don't override scroll speed are a separate, milder pattern — [NN/g Scroll Fading 101](https://www.nngroup.com/articles/scroll-fading-101/)

### Inferences
- **Docked vs per-section:** prefer a **single persistent character who relocates between section-specific "marks"** (hero centre → beside the Work grid → corner of About → beside the form) over a fixed floating widget. A fixed corner dock invites the Clippy reading ("assistant overlay") and risks covering content or focus (WCAG 2.4.11, §5). Section marks keep him in the layout grid, not on top of it.
- **Hand-offs:** move him between marks with scroll-scrubbed transitions (position = function of scroll), so scrolling stays native and reversible; a cut (he exits one side, enters the next section) is cheaper and avoids long tweens. Never pin and hold the page to finish a transition.
- **Frequency budget (proposed, derived from the sources above):** (a) continuous low-amplitude behaviours (breathing, blinks, gaze) are always allowed; (b) **reactive** micro-gestures to user actions ≤ ~600 ms, start < 100 ms, at most one per user action; (c) **big** reactions (celebration, hand-over, sympathy) only on meaningful outcomes (send success/fail, résumé download), once per outcome; (d) **self-initiated** actions (he does something unprompted) at most once per section visit with a cooldown (e.g. ≥ 20–30 s, and never while the user is typing, scrolling, or the pointer is moving across text); (e) track what he has already done this session ("working memory", per Horvitz) and do not repeat the same self-initiated bit; rotate 2–4 variants per state (Microsoft Agent, polymorphic-warning evidence).
- **Idle ladder (Microsoft Agent model):** level 1 (3–5 s no input) small look-around; level 2 (~15–20 s) a character-appropriate idle (e.g. checks a detection box, adjusts glasses); level 3 (~60 s or tab hidden) settle/sleep pose and **pause rendering**. Any input wakes him with a small acknowledgement, not a big performance.
- **Off switch:** give a visible, persistent "Hide him / Still mode" control (stored in `localStorage`), honoring Microsoft's "return only with the user's permission".
- **Expectation from research:** he will likely raise perceived likeability/memorability (subjective) more than speed of finding information (behavioural); so his job is to not cost time while adding character, not to "help" recruiters do tasks.

### Gaps
- The Valve "dynamic dialog" GDC 2012 talk (rule database with world-state memory, used for context-sensitive barks) looks like a good model for reaction selection and anti-repetition, but the slide PDF was too large to fetch and the summaries found don't describe its repetition-avoidance; not cited as evidence — [GDC Vault listing](https://gdcvault.com/play/1015528/AI-driven-Dynamic-Dialog-through)
- van Mulken, André & Müller (1998) "The Persona Effect: How Substantial Is It?" exists ([dblp](https://dblp.uni-trier.de/rec/conf/bcshci/MulkenAM98.html)) but its findings could not be retrieved; not summarized here.
- A widely repeated claim that a Microsoft engineer said the Office Assistant was "optimized for first-time use" could not be traced to a primary source.
- No published numeric frequency caps for mascot reactions on websites were found; the budget above is an inference.
- No study found on character-led portfolios and recruiter outcomes.

---

## 5. Accessibility and mobile

### Takeaway
Treat the character as **decorative and redundant**: `aria-hidden`, never the only carrier of status, never steals focus, never covers the focused element, honours `prefers-reduced-motion` with a still or near-still alternative, gives a pause/hide control for anything moving more than 5 s, and stops rendering when off-screen or the tab is hidden. On touch devices, hover reactions become tap/focus/scroll reactions.

### Cited Findings
- **WCAG 2.3.3 Animation from Interactions (AAA):** motion triggered by interaction can be disabled unless essential; "motion animation" excludes color, blur and opacity changes; extra animation added to scrolling (e.g. parallax) should be optional; sufficient techniques include CSS `prefers-reduced-motion` (C39) and the same query in JS (SCR40) — [Understanding 2.3.3](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html); [Technique C39](https://www.w3.org/WAI/WCAG22/Techniques/css/C39)
- **WCAG 2.2.2 Pause, Stop, Hide (A):** moving content that starts automatically, lasts more than five seconds and is presented alongside other content needs a mechanism to pause, stop or hide it — [Understanding 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)
- **WCAG 4.1.3 Status Messages (AA):** status messages (e.g. "Message sent", errors after submit) must be programmatically determinable via role/properties (live regions) without receiving focus — [Understanding 4.1.3](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html); [MDN aria-live](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Attributes/aria-live)
- **WCAG 3.3.1 Error Identification (A):** input errors must be identified and described to the user in text — [Understanding 3.3.1](https://www.w3.org/WAI/WCAG22/Understanding/error-identification.html)
- **WCAG 3.2.1 On Focus (A):** receiving focus must not trigger a change of context — [Understanding 3.2.1](https://www.w3.org/WAI/WCAG22/Understanding/on-focus.html)
- **WCAG 2.4.11 Focus Not Obscured (Minimum) (AA, new in 2.2):** the focused component must not be entirely hidden by author-created content (e.g. sticky/fixed overlays) — [Understanding 2.4.11](https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html)
- **WCAG 1.4.13 Content on Hover or Focus (AA):** content shown on hover/focus (e.g. a speech bubble) must be dismissible, hoverable and persistent — [Understanding 1.4.13](https://www.w3.org/WAI/WCAG22/Understanding/content-on-hover-or-focus.html)
- Microsoft Agent: no feature should exclusively require the character; users can override character output options — [Be Non-Exclusive](https://learn.microsoft.com/en-us/windows/win32/lwef/be-non-exclusive)
- NN/g: scrolljacking is especially hard for assistive-tech users (also noted in Webflow's accessibility checklist) — [NN/g Scrolljacking 101](https://www.nngroup.com/articles/scrolljacking-101/); [Webflow: avoid scrolljacking](https://webflow.com/accessibility/checklist/task/avoid-scrolljacking)
- APIs: `prefers-reduced-motion` — [MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion); `hover`/`pointer` media features to detect touch-primary devices — [MDN hover](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/hover), [MDN pointer](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/pointer); Page Visibility API (pause when tab hidden) — [MDN](https://developer.mozilla.org/en-US/docs/Web/API/Page_Visibility_API); Intersection Observer (pause when off-screen) — [MDN](https://developer.mozilla.org/en-US/docs/Web/API/Intersection_Observer_API); `navigator.connection.saveData` / `Save-Data` (data budget) — [MDN saveData](https://developer.mozilla.org/en-US/docs/Web/API/NetworkInformation/saveData); `inert` — [MDN inert](https://developer.mozilla.org/en-US/docs/Web/HTML/Global_attributes/inert)

### Inferences
- **Screen readers:** the canvas/video layer gets `aria-hidden="true"` and is never focusable. Every character reaction that carries meaning has a text twin: field errors as text tied with `aria-describedby`; submit outcome in a polite live region; download needs no announcement (native). Don't give him a speech bubble that is the only place information appears.
- **Focus:** his reactions follow focus but never move it. No auto-scroll to bring him into view on focus. Check with a fixed-position dock that a focused field or button near him is never fully covered (2.4.11); section marks in normal flow avoid the issue.
- **Reduced motion:** map `prefers-reduced-motion: reduce` to a still pose per section (a single best frame from each Cycles clip) plus **non-motion** coupling only: expression swaps as crossfades, and light/shadow spill via opacity (2.3.3 excludes opacity/color). Gaze tracking is small motion; safest is to disable it or quantize it to a few held poses that crossfade.
- **Pause control:** the breathing/idle loop runs indefinitely, so if it's visible beside content, a "Pause animation" toggle satisfies 2.2.2 and doubles as the Clippy off switch (§4).
- **Touch (no hover):** substitute hover triggers with (a) focus (fields work the same on mobile, including the caret-watching, which is a highlight on phones because typing is focused), (b) tap on him for a one-shot reaction with a cooldown, (c) scroll-position triggers. On touch, have him look at the focused field or the section's main CTA, not at a nonexistent cursor.
- **Small screens:** at narrow widths, put him *in flow* at each section head at reduced size (head-and-shoulders crop), not floating; during form typing on mobile the on-screen keyboard eats half the viewport, so place a small face above the form (or in the form's header) so it remains visible near the caret without covering fields.
- **Battery/data:** gate the live three.js face behind capability checks (WebGPU/WebGL2, `deviceMemory`, `saveData`, `prefers-reduced-motion`); fall back to the pre-rendered stills/clips. Stop the render loop when he's off-screen or the tab is hidden; cap frame rate during idle; load each section's clips lazily when its section nears the viewport.

### Gaps
- No empirical data found on battery cost of always-on WebGL characters on phones; budget numbers must come from the project's own profiling.
- `prefers-reduced-data` is experimental and not covered here as a shipping option.

---

## 6. Full UI revamp ideas: sites designed around a character, and how to keep a portfolio scannable for recruiters

### Takeaway
Character-first sites fall on a spectrum from **world-as-navigation** (Bruno Simon: you drive a car through the portfolio; acclaimed, but criticized as slow and hard to use as a homepage) to **narrator/guide over a conventional layout** (Eddie, BilloDesign: a character guides through bento/sections). For a recruiter audience, the evidence (agents help subjective impressions more than task speed; scrolljacking hurts task-focused users) favours the second: a real, scannable document structure with the character as the *staging and reaction layer*.

### Cited Findings
- **World as navigation:** Bruno Simon's folio is a 3D world where you drive a car between projects; it won Awwwards Site of the Year 2020 and has had 400,000+ visits; the 2025 rebuild kept the concept, uses TSL and runs on WebGPU when available — [Bruno Simon case study](https://medium.com/@bruno_simon/bruno-simon-portfolio-case-study-960402cc259b); [Awwwards case study](https://www.awwwards.com/brunos-portfolio-case-study.html); [Usepastel on 400k visitors](https://usepastel.com/blog/how-a-design-portfolio-got-the-attention-of-400-000-visitors)
- A Hacker News commenter found the rebuild impressive as art but "slow as molasses and difficult to navigate" as a homepage (single anecdotal comment) — [HN thread](https://news.ycombinator.com/item?id=46206531)
- Awwwards inspiration catalogues game-like project navigation in Bruno Simon's site — [Awwwards inspiration](https://www.awwwards.com/inspiration/3d-game-project-navigation-bruno-simon)
- **Character as guide over a structured layout:** "Eddie" (Awwwards Site of the Day) combines bento grids and 3D animation with a personalized character that guides users — [Awwwards: Eddie](https://www.awwwards.com/sites/eddie)
- **Character as explorer/avatar:** Mike Fernandez's portfolio has a little knight exploring islands where visitors uncover more about the owner — [Awwwards: Mike Fernandez portfolio](https://www.awwwards.com/sites/mike-fernandez-portfolio)
- **Narrator character:** BilloDesign uses a 3D orb that "talks" through typing animations and guides visitors through sections — [Webflow showcase: BilloDesign](https://webflow.com/made-in-webflow/website/billodesign)
- **Voice/narration:** Exo Ape's v2 integrated real audio stories and personal voices — [Codrops: Exo Ape](https://tympanus.net/codrops/2026/02/09/exo-ape-crafting-unforgettable-digital-journeys/)
- Codrops case on an avatar-led studio site (glass avatar, helix of work, hidden pixel game) — [Codrops: 6G Studio](https://tympanus.net/codrops/?p=127671)
- **Duolingo's placement principle:** put characters where users already spend time, tied to their actions — [Duolingo: Building character](https://blog.duolingo.com/building-character/)
- **Scannability evidence:** web users scan in patterns (e.g. F-pattern) rather than read linearly — [NN/g F-shaped pattern](https://www.nngroup.com/articles/f-shaped-pattern-reading-web-content/); pages must communicate value quickly because many visits are very short — [NN/g How long do users stay on web pages](https://www.nngroup.com/articles/how-long-do-users-stay-on-web-pages/)
- Agents raise subjective ratings more than task performance — [Yee et al. 2007](https://vhil.stanford.edu/publications/avatars-and-agents/meta-analysis-impact-inclusion-and-realism-human-faces-user); scrolljacking hurts task-oriented users most — [NN/g Scrolljacking 101](https://www.nngroup.com/articles/scrolljacking-101/)

### Inferences
- **Recommended architecture: "the page is his workbench, the text is the document."** Keep a normal DOM document (headings, real text, links, a sticky minimal nav with Work/About/Experience/Contact/Résumé) that is fully readable without him. He occupies a *stage column or band* in each section and reacts to that section's UI; he never owns navigation.
- **Per-section staging (fits the CV-engineer persona):**
  - Hero: already the strongest idea (he's "detected and tracked"). Make the detection overlay the site's visual language: labels, boxes and confidence scores later reused on project cards, skills and the form.
  - Work: dioramas in a grid; on hover/focus he turns to the card, and a detection box with the project's label snaps around it (the UI "acknowledges" his attention). Clicking opens the project at once.
  - About/Experience: he stands at the edge of the timeline; as you scroll, his gaze tracks the active role (scroll-linked, no pinning), and text can flow around his silhouette for the section intro only.
  - Contact: the form is where coupling pays off most (caret-watching, error glances, nervous-then-confirmed send, résumé hand-over), because it's where users spend focused time (Duolingo's placement principle).
- **Recruiter safeguards:** first screen shows name, role ("AI / Computer Vision Engineer"), and two CTAs (View work, Download résumé) as text within ~1 s, before any heavy asset; no intro animation gate; résumé link in the persistent nav; all project titles and one-line outcomes readable as text; a "Still mode" toggle. Measure time-to-first-CTA and LCP with and without the character.
- **Avoid the Bruno Simon trade-off:** game-world navigation makes for a memorable portfolio but adds friction for task-focused visitors; an "explore mode" could exist as an optional layer (e.g. "Walk with me" button), never as the default IA.

### Gaps
- No published A/B or recruiter study found comparing character-driven portfolios to conventional ones on contact/response rates.
- Awwwards entries above were verified from listing descriptions only; their live behaviour (and whether they still exist) was not checked.

---

## Key question A: Which concrete, linkable examples best demonstrate each pattern?

### Takeaway
Form coupling: Senneff's Yeti (caret-tracked gaze via mirror div, cover eyes) and Rive's Login Teddy (state-machine inputs and timings). Gaze/cursor: Codrops three.js character. UI reacting to the character: Bruno Simon's bumpable title, Pretext/MatteFlow text around moving silhouettes. Companion/reward rhythm: Duolingo's World Characters. IA around a character: Bruno Simon (world), Eddie and BilloDesign (guide/narrator).

### Cited Findings
- Yeti code (caret mirror + atan2 gaze + arms cover eyes) — [gist copy](https://gist.github.com/BlackBox-cmd/1429909223fe138aec425180d92c52bd); original [CodePen](https://codepen.io/dsenneff/pen/QajVxO)
- Show-password eye-closing variant — [Alvaro Montoro](https://alvaromontoro.com/blog/67856/building-an-interactive-login-form-with-html-and-css)
- Rive Login Teddy state machine and timings — [Rive blog](https://rive.app/blog/animated-login-screen-design); [Rive community file](https://rive.app/community/2244-4437-animated-login-screen); [marketplace remix](https://rive.app/marketplace/17307-32468-login-machineteddy/)
- Caret measurement library — [textarea-caret](https://npmjs.com/package/textarea-caret)
- Mouse-following three.js character — [Codrops 2019](https://tympanus.net/codrops/2019/10/14/how-to-create-an-interactive-3d-character-with-three-js/)
- Character physically affecting UI (title letters) — [Bruno Simon case study](https://medium.com/@bruno_simon/bruno-simon-portfolio-case-study-960402cc259b)
- Text reflowing around moving shapes/silhouettes — [Pretext README](https://cdn.jsdelivr.net/npm/@chenglou/pretext@0.0.9/README.md); [MatteFlow](https://nullkdev.github.io/blog/pretext/matteflow)
- Reactions reserved for correct answers and streaks — [Duolingo: Building character](https://blog.duolingo.com/building-character/)
- Head + body as independently driven layers — [Rive: Duolingo's Lily](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)
- Character-guided layouts — [Eddie](https://www.awwwards.com/sites/eddie); [BilloDesign](https://webflow.com/made-in-webflow/website/billodesign); [Mike Fernandez](https://www.awwwards.com/sites/mike-fernandez-portfolio)
- Mascot tied to a CTA — [Awwwards: Fiddle Digital mascot CTA](https://www.awwwards.com/inspiration/mascot-cta-fiddle-digital-1)

### Inferences
- The Lily case (head and body as separate nested rigs) is the closest published analogue to this site's split of a **live three.js face** over **pre-rendered body clips**: the face layer can keep gaze/expressions continuous while body clips swap underneath.

### Gaps
- No public example found of a character "handing over" a downloaded file in a web UI; this pattern would be original.
- No Lottie example was found that couples to form-field caret geometry; Lottie appears suited to one-shot reactions, while Rive or code-driven rigs handle continuous inputs.

---

## Key question B: When does a character help vs harm task completion and perceived professionalism?

### Takeaway
Helps: subjective impressions (likeability, credibility, entertainment), even when the agent is muted; feedback tied to the user's own actions in places they already spend time. Harms: interruption, repetition, inability to dismiss, poor timing, blocking or slowing the task, scroll hijacking, attention held on the face instead of content (direct gaze). Effects on task performance are small at best.

### Cited Findings
- Persona effect: lifelike agents perceived as helpful, credible, entertaining, even when muted — [Lester et al. 1997](https://chi1997.acm.org/proceedings/paper/jl.html)
- Subjective effects > behavioural effects; inclusion > realism; small overall — [Yee, Bailenson & Rickertsen 2007](https://vhil.stanford.edu/publications/avatars-and-agents/meta-analysis-impact-inclusion-and-realism-human-faces-user)
- Small but significant learning effect overall; moderated by audience and modality — [Schroeder et al. 2013](https://rex.libraries.wsu.edu/esploro/outputs/journalArticle/How-Effective-are-Pedagogical-Agents-for/99900601056901842)
- Evidence base early on was small and inconsistent — [Dehn & van Mulken 2000](https://dblp.org/rec/journals/ijmms/DehnM00)
- Interruption as Clippy's worst trait; couldn't be switched off; generic tips regardless of expertise — [Office Watch](https://office-watch.com/2026/microsoft-clippy-history-copilot/)
- Poor timing, poor goal inference, ignored costs of automated action — [Horvitz 1999](https://www.erichorvitz.com/chi99horvitz.pdf)
- Forced interaction "can have a serious negative effect"; character as enhancement, not replacement — [Microsoft Agent: Be Non-Exclusive](https://learn.microsoft.com/en-us/windows/win32/lwef/be-non-exclusive)
- Repeated, unskippable animations become annoying and push people away — [NN/g animation usability](https://www.nngroup.com/articles/animation-usability/)
- Direct gaze holds attention on the face, weakening memory for message — [Sajjacholapunt & Ball 2014](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2014.00166/pdf)
- Scrolljacking harms task-focused users most — [NN/g Scrolljacking 101](https://www.nngroup.com/articles/scrolljacking-101/)
- Game-world homepage criticized as slow and hard to navigate (anecdotal) — [HN](https://news.ycombinator.com/item?id=46206531)

### Inferences
- For perceived professionalism with recruiters, the risk is less "a character is unprofessional" and more "the character costs me time." Keeping every task path (read projects, get résumé, send message) as fast as a plain site, while the character reacts around it, captures the subjective upside without the Clippy downside.
- A CV-engineer persona gives a professional rationale for the character (detection, tracking, gaze estimation); coupling reactions to that vocabulary makes the character read as a portfolio piece, not a mascot.

### Gaps
- No study found that measures perceived professionalism of a personal portfolio with vs without a 3D self-character.
- Lester et al. studied middle-school students; generalization to adult professional visitors is untested.

---

## Key question C: Recommended frequency and timing rules for character reactions

### Takeaway
The sources give hard numbers for latency (start < 100 ms), duration (frequent animations short; ~500 ms starts to drag), and qualitative rules for frequency (vary, don't repeat, idle subtly, reserve big reactions for meaningful outcomes, let users dismiss). Explicit numeric cooldowns for mascots were not found and must be set by testing.

### Cited Findings
- Reaction must begin within 0.1 s of the user action — [NN/g animation usability](https://www.nngroup.com/articles/animation-usability/)
- More frequent → subtler and shorter; ~500 ms starts to feel like a drag — [NN/g animation duration](https://www.nngroup.com/articles/animation-duration/)
- Second viewing tiresome, third annoying (for repeated, unskippable animation) — [NN/g animation usability](https://www.nngroup.com/articles/animation-usability/)
- Rive Teddy transitions: look 200 ms; hands up 500 ms; hands down 1000 ms; success → idle 1000 ms; fail → idle 500 ms; outcome plays to completion before returning — [Rive blog](https://rive.app/blog/animated-login-screen-design)
- Yeti: 1 s ease-out gaze/feature tweens; 0.1 s stagger between arms — [gist copy](https://gist.github.com/BlackBox-cmd/1429909223fe138aec425180d92c52bd)
- Multiple variants per state, random choice; avoid exact repetition — [Microsoft Agent: Use Natural Variation](https://learn.microsoft.com/en-us/windows/win32/lwef/use-natural-variation)
- Idle should not distract; no large idle movements; escalating idle levels — [Microsoft Agent: Agent States](https://learn.microsoft.com/en-us/windows/win32/lwef/agent-states)
- Variation resists habituation; attention to identical repeats drops within days — [MISQ 2018](https://aisel.aisnet.org/misq/vol42/iss2/3)
- Big reactions for correct answers and streak milestones, not every interaction — [Duolingo: Building character](https://blog.duolingo.com/building-character/)
- Consider user attention when timing; minimize cost of mistimed actions; working memory of recent interactions — [Horvitz 1999](https://www.erichorvitz.com/chi99horvitz.pdf)
- Optimistic feedback window ~2 s; acknowledge within ~100 ms — [Smashing: True Lies of Optimistic UIs](https://www.smashingmagazine.com/2016/11/true-lies-of-optimistic-user-interfaces/)

### Inferences (proposed rule set for this site, to validate by testing)
- **Latency:** every reaction to user input starts ≤ 100 ms (preloaded clips; face rig always live).
- **Durations:** gaze retarget 150–250 ms spring; micro-reactions (focus, hover acknowledgement) ≤ 400 ms; outcome reactions (send success, hand-over) 600–1200 ms and never blocking; return-to-idle blends 500–1000 ms (Rive values).
- **Delay before "nervous":** only if the submit request is still pending after ~300–400 ms; success/fail fired only on the server response.
- **Rate limits:** ≤ 1 reaction per user action; hover-triggered reactions per element once per session (gaze still follows thereafter); self-initiated bits ≤ 1 per section visit, ≥ 20–30 s apart, suppressed while typing/scrolling/reading; 2–4 variants per reaction, no immediate repeats.
- **Idle ladder:** ~3–5 s small look-around → ~15–20 s persona idle → ~60 s or hidden tab: rest pose and pause rendering.
- **User control:** persistent "Still mode / Hide" toggle; `prefers-reduced-motion` defaults to still mode.

### Gaps
- No primary source gives numeric cooldowns for character reactions on websites; the ranges above are inferences from the cited latency/duration/habituation work and need user testing (e.g., 5 to 8 recruiter-like participants, timed tasks: find a project, download résumé, send a message, with and without the character).
