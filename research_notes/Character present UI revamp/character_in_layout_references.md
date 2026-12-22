# Characters that inhabit the page layout and touch its UI: reference catalogue and layout patterns

Scope note: these are references where a character stands, sits, peeks, walks or reacts among live UI elements, not inside a framed portrait or video box. Borderline cases are flagged. Research date: 2026-12-12. Live status was not checked in a browser for every site. Where it was not, the entry says "live status unverified".

## Which award-winning or well-known sites and products put a character among live UI elements? (the catalogue)

### Takeaway
There are few strong, documented examples of a character *physically touching* DOM UI on award-winning sites. Most 2025–2026 award-level character portfolios do one of two things. Some put the UI inside the character's 3D world: text rendered into the scene, links as objects, project cards orbiting the avatar. Others couple the character's reactions to UI events: hover leads to anticipation, click leads to a payoff. The most literal "touching the UI" work is in product micro-interactions (Mailchimp's hand over Send), login-form characters (the Yeti, the Rive Teddy) and DOM-perching libraries and desktop pets (Piixpal, Shimeji, Desktop Goose).

### Cited Findings

#### A. Personal and studio portfolios with a 3D character (2025–2026, documented case studies)

1. **They Call Me Giulio**: https://www.theycallmegiulio.com/ by Giulio Collesei (creative technologist).
   - **Character:** A self-avatar described as "an important part of my personal brand". It is a Sketchfab base body customised, rigged and animated in Blender, exported as .glb clips and played in real time through `THREE.AnimationMixer` — [Codrops case study, 2026-04-14](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/)
   - **What he does with UI:** Hovering the About button makes the avatar lift his head, "curious". On click the camera moves and he stays alone under a spotlight. In Works he releases a glowing energy burst, after which the project selection appears. In Contact he stands with his back turned, breathing slowly. The case study does not describe him leaning on, holding or pointing at UI — [Codrops](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/)
   - **Layout:** There is no "classic hero section". Text is rendered into the same 3D scene ("It becomes part of the scene"). Each section is a separate Three.js scene with its own 2D text layer, blended in post-processing. Shader transitions run between sections, and scroll snapping triggers at 30% of viewport height — [Codrops](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/)
   - **Tech:** Three.js with WebGPU and TSL (WGSL, with a GLSL/WebGL fallback). It moved from R3F to plain Three.js for render-target control, and uses GSAP, Lenis, KTX2 and AVIF. The full experience is about 12.5 MB. Mobile is not covered in the article — [Codrops](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/)
   - **Why it matters here:** This is the closest tech match to a "live WebGPU face plus Blender-authored clips" setup.

2. **6G Studio**: https://6g-studio.com/. Built by Evan Fasquelle, a freelance web designer and Awwwards jury member, for a Seoul/Paris graphic designer.
   - **Character:** A glass avatar in a free-fall pose, sitting in the centre of the home page — [Codrops, 2026-12-04](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
   - **What he does with UI:** Project cards form a helix around him, passing in front of and behind him. Passing cards faintly reflect on his glass front. Each click cracks the glass further (cracks, more cracks, fully cracked, pieces) before he returns whole. The author wanted it "to crack as part of the page, not as an easter egg". A "Zero gravity" switch makes him tumble while the cards leave the helix and float. It was chosen "to reinforce the concept: the avatar is falling, and the switch takes gravity away" — [Codrops](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
   - **Layout:** Three.js renders the avatar, gallery and reflections in one WebGL scene. Client logos, filters and the menu sit in the DOM on top. **On the About page, text flows around a coarse two-oval shape over him, not his exact outline.** In Zero gravity this wrap shape is re-measured five times a second — [Codrops](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
   - **Mobile:** Phones get lighter textures, and Three.js loads in its own chunk. No other layout change is described — [Codrops](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)

3. **Roman Jean-Elie portfolio**: https://www.romanjeanelie.com/ by Roman Jean-Elie, a front-end developer and former film and theatre director. This one is borderline because the character lives inside a "portal".
   - **Character:** A Mixamo character inside a central portal screen. Early versions talked with subtitles. The final version dances during navigation, in "a void ambiance with just the character alone in a big space" — [Codrops, 2025-11-27](https://tympanus.net/codrops/2025/11/27/letting-the-creative-process-shape-a-webgl-portfolio/)
   - **Layout:** Each section has a reference `div` whose DOM bounds are normalised and mapped to the portal's shader mask, which GSAP animates between sections. The 3D window is therefore driven by the DOM layout. On Contact the portal expands to fullscreen and morphs into "MEET ME" letters with DOM text underneath — [Codrops](https://tympanus.net/codrops/2025/11/27/letting-the-creative-process-shape-a-webgl-portfolio/)
   - **Tech:** Next.js, R3F, GSAP and MorphSVG. Mobile is not addressed beyond resize responsiveness — [Codrops](https://tympanus.net/codrops/2025/11/27/letting-the-creative-process-shape-a-webgl-portfolio/)

4. **Joseph Santamaria portfolio**: https://joseph-san.com/ by Joseph Santamaria.
   - **Character:** A small astronaut in a rose field. The ground cracks beneath him and he drifts through statues, debris and lava cracks — [Codrops, 2026-04-28](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/)
   - **Section hand-off:** "Snap-block scrolling" locks four beats, and the astronaut has four states (falling, walking forward, walking backward, idle). The crossfades use custom curves timed to each beat. The author calls this "probably the hardest part". The hero line sits over the 3D environment, and the contact menu is a 2D WebGL overlay outside the 3D space — [Codrops](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/)
   - **Mobile:** Low-resolution shaders, atmospheric passes rendered to a smaller target, and frustum culling. The site reportedly holds a steady frame rate on mid-range phones — [Codrops](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/)

5. **Bruno Simon, folio 2025**: https://bruno-simon.com/ (code at github.com/brunosimon/folio-2025, MIT). The character is a jeep rather than a person, but it is the canonical "UI as props in the world" portfolio.
   - **What it does:** Social links are small temple-like objects. Driving into one knocks it over, but its link stays clickable. Keyboard controls are shown on a board near the start point. There are 38 achievements, a leaderboard and one-per-visitor "whisper" messages — [GeekNews/HN summary, 2025-12-10](https://news.hada.io/topic?id=24963)
   - **Tech:** Three.js with TSL, so it runs on WebGPU when available, plus Rapier and Howler — [GeekNews](https://news.hada.io/topic?id=24963); [Gitee mirror metadata](https://gitee.com/hoppin/folio-2025)
   - **Mobile:** Touch and gamepad input are supported. One commenter found it "surprisingly playable" on iPhone, while another said iOS long-press menus interrupt driving — [GeekNews/HN](https://news.hada.io/topic?id=24963)

6. **ULTRAGRID** (Thibaut Oung). A 3D desk is the navigation: modelled in Blender, animated in Spline, wired into Webflow. This is the "UI as props" pattern with no character body — [Codrops on X](https://x.com/codrops/status/2105317727078318252). Only the X post was seen, not the full case study.

7. **Messenger by Abeto**: https://messenger.abeto.co
   - **Awards:** Awwwards SOTD on 2025-11-10 with a score of 7.92 (Design 8.04, Usability 7.46, Creativity 8.23, Content 8.15). Dev Award 8.21, with Animations/Transitions 9.00 and Responsive Design 8.40. The listed elements are "Character Navigation", "NPCs" and "Character Configuration" — [Awwwards](https://www.awwwards.com/sites/messenger)
   - **Character:** A young mail carrier delivering letters and parcels around a tiny planet, built in Three.js/WebGL by Vicente Lucendo and Michael Sungaila — [Wikipedia](https://en.wikipedia.org/wiki/Messenger_(video_game)). A lap takes about 30 seconds, and it "works perfectly on mobile" — [Korben](https://korben.info/en/abeto-messenger-mail-carrier-mini-planet.html)
   - **Relevance:** Its "delivering" premise is the closest award-level precedent for a character carrying and handing over documents.

8. **MetaMask**: https://metamask.io/ by Antinomy Studio with Ingamana for Consensys. Awwwards SOTD on 2025-08-13 with 7.39, and Dev Award 8.14. The listed elements include "3D Fox Mascot Mouse Interactions", "Bento Box" and "Hover State". Tech tags include Blender and Next.js — [Awwwards](https://www.awwwards.com/sites/metamask). Exactly where the fox sits relative to the bento UI is not documented on the award page.

9. **Robby Leonardi interactive résumé** (2013), historical. A character resembling Leonardi, wearing a red cape, runs, swims and flies through Super-Mario-style sections (skills, interests, job timeline, published work) as you scroll — [Rappler](https://www.rappler.com/life-and-style/134289-robby-leonardi-interactive-resume/); [Kotaku](https://kotaku.com/a-resume-thatll-get-you-any-job-in-the-mushroom-kingdo-1453403102); [TNW](https://thenextweb.com/news/guys-resume-style-super-mario-world-probably-best-youll-see-long-time). Leonardi called Super Mario Bros "a very big inspiration" — [Rappler](https://www.rappler.com/life-and-style/134289-robby-leonardi-interactive-resume/). Live URL and status are unverified; the commonly cited address is rleonardi.com/interactive-resume.

10. **Karkoub Folio** (Awwwards Market template, not an award winner). A portfolio "built around a living 3D character" whose eyes follow the cursor — [Awwwards Market](https://www.awwwards.com/market/product_6b11e3251c5f2924793282)

#### B. Products where the character touches live product UI

11. **Mailchimp, Freddie's hand over the Send button.**
    - **The moment:** In the send step, a chimp finger "hovers over the button, dripping with a tasteful amount of stress-sweat" — [TNW, Martin Bryant, 2015-01-30](https://thenextweb.com/news/genius-mailchimps-sweaty-monkey-finger). Mailchimp describes Freddie's hand as "poised over the large red send button", shaking nervously, with a high five after the send — [Mailchimp, 2017-04-19](https://mailchimp.com/resources/designing-the-freddie-high-five-animation-for-facebook-ads/)
    - **History:** The high five reportedly began as copy in 2008, then became a static illustration, then the sweaty-button version. Customers reportedly posted videos of themselves high-fiving their screens — [Drift blog](https://www.drift.com/blog/how-mailchimp-grew/). These are secondary claims.
    - **Brand rule:** Freddie "never speaks" — [Mailchimp style guide](https://styleguide.mailchimp.com/voice-and-tone/)
    - **Current status:** Whether it is still in the 2025–2026 Mailchimp UI is unverified.

12. **Duolingo World Characters.** Characters appear in most exercises and "speak" the sentence being translated. Each has a unique correct-answer animation, and "mid-lesson animations" reward streaks — [Duolingo blog, Greg Hartman, 2020-11-10](https://blog.duolingo.com/building-character/). Viseme lip-sync is used across 40+ languages — [Duolingo blog](https://blog.duolingo.com/world-character-visemes). The Lily AI video call — [Rive blog](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life) — is framed in a call window, so it is excluded as a layout reference.

13. **Microsoft Office Assistant ("Clippy")**, Office 97 to Office 2003, removed in Office 2007. Agent characters were "not enclosed within a boxed window" and floated over the document. It triggered on context ("It looks like you're writing a letter. Would you like help?") — [Wikipedia](https://en.wikipedia.org/wiki/Office_Assistant)

14. **Microsoft Copilot "Mico"** (October 2025). An optional animated avatar that is meant to react to conversation rather than interrupt it. Poking it quickly turns it into Clippy — [Windows Central](https://www.windowscentral.com/artificial-intelligence/microsoft-copilot/microsofts-new-copilot-has-a-secret-it-can-turn-into-clippy-if-you-know-how); [MacRumors](https://www.macrumors.com/2025/10/24/microsoft-clippy-returns-copilot-update/); [TechCrunch](https://techcrunch.com/2025/10/23/microsofts-mico-is-a-clippy-for-the-ai-era)

15. **Chrome Dino** (September 2014; Sebastien Gabriel, Alan Bettes, Edward Jung). A pixel T-rex sits on the "No internet" error page itself and becomes a game: press Space or ↑ on desktop, or tap the dinosaur on mobile — [Wikipedia](https://en.wikipedia.org/wiki/Dinosaur_Game)

16. **League of Legends client login screens** (Riot Motion Graphics, led by Anthony Possobon, 2016). Animated champion splash art fills the login screen. The art is puppet-rigged in After Effects and loops for about 5 seconds, aiming for "motion in every pixel on the screen". The goal is to turn "a functional checkpoint into a chance for storytelling". The article describes no character–form interaction — [Riot Games](https://www.riotgames.com/en/work-with-us/disciplines/art/illustrations-come-to-life-in-leagues-login-screens)

#### C. Login-form characters (the canonical "character holds and reads a field" genre)

17. **Darin Senneff's Yeti login.** Original: https://codepen.io/dsenneff/pen/QajVxO, built in SVG and GSAP. The yeti "gets more and more excited as you type" — [Mastery Games](https://mastery.games/post/character-animation/). It covers its eyes at the password field — [CodeMyUI](https://codemyui.com/signup-password-field-reaction-yeti-mascot-login-form/). It spawned many recreations:
    - LoginCritter (Swift), with neutral, active, ecstatic and shy states — [GitHub mirror](https://identichosting.duckdns.org/hackenbacker/LoginCritter)
    - A Webflow Yeti Login — [Webflow](https://webflow.com/made-in-webflow/website/yeti-login)

18. **Rive "Login Teddy"**, credited to JcToon. Community file: https://rive.app/marketplace/2244-4437-animated-login-screen/ (CC BY).
    - **Behaviour:** Teddy "looks at the text field and follows with his eyes" and "covers his eyes when you're typing your password". He shows a happy pose on success and a "shocked" head movement on failure — [Rive blog](https://rive.app/blog/animated-login-screen-design)
    - **State machine inputs:** `isChecking`; `numLook` (0 = look left, 100 = look right, a 1D blend); `isHandsUp`; `trigSuccess`; `trigFail`. Layer order matters so that the fail head shake displays correctly — [Rive blog](https://rive.app/blog/animated-login-screen-design)
    - **Implementation:** React wiring is in part 2 — [Rive blog](https://rive.app/blog/animated-login-screen-implementation). In another implementation, password focus/blur toggles `hands_up`, and the Rive canvas is a sibling block of the form with `Fit.Cover` — [Marmelab](https://marmelab.com/blog/2023/01/30/rive-animation-state-machine)
    - **Variants:** A cat login whose eyes close and paws cover them — [Rive community](https://rive.app/community/files/9713-18596-cute-cat-login), and a bunny — [Rive marketplace](https://rive.app/marketplace/8314-15930-animated-login-bunny-character)

#### D. Characters that live on the DOM or window edges (libraries and desktop pets)

19. **Piixpal**: https://piixpal.dvkk.dev/ (MIT, GitHub diiviikk5/Piixpal). Tiny pixel creatures that anchor to real DOM elements — [Piixpal](https://piixpal.dvkk.dev/):
    - **Pip** perches on buttons. Hovering its perch makes it fly a loop and land on the next one.
    - **Lurk** hides behind cards and peeks over the edge, with eyes that follow the cursor.
    - **Bitbug** "walks the real glyph contours" of headings.
    - **Moss** naps on paragraphs.
    - **Thread** dangles from the nav and swings on scroll.
    - **Boing** bounces along the footer.
    - **Peeper** covers its eyes when a password is typed.
    - **Beep** panics when a robot checkbox is ticked.
    - **API:** `on=` (CSS selector target); `at=` (0–1 position along the element); `edge="text|box"` (glyph outline or the element's top edge); `do="perch|peek"`; a `piix:poke` event; and `--piix-z` to sit under a sticky header.
    - **Behaviour rules:** Pals "never block a click", "respect reduced motion" and are "hidden from screen readers". One shared loop pauses off-screen.

20. **Desktop Goose** (samperson): https://samperson.itch.io/desktop-goose. A goose walks the desktop, steals the cursor, drags meme windows and "Goose Notepad" notes onto the screen, and "gets mad when you close them" — [PC Gamer](https://pcgamer.com/the-horrible-goose-can-now-live-on-your-desktop-and-steal-your-cursor); [GamesRadar](https://www.gamesradar.com/untitled-goose-game-but-the-goose-wreaks-havoc-on-your-computer). This is the purest precedent for a character carrying a document window and delivering it into view.

21. **Shimeji-ee**. Desktop mascots climb up and down the edges of open windows — [SourceForge](https://sourceforge.net/app/shimeji-ee/). Behaviour varies by port: Shijima-Qt reportedly ignores windows and uses only screen edges — [itch.io comments](https://pixelomer.itch.io/shijima/comments)

### Inferences
- Award juries reward characters that are integrated into the site's concept: the 6G avatar falls, so the UI loses gravity; Messenger's character *delivers*. Characters added on top of a normal site get less credit. Messenger's 9.00 for animations and 8.40 for responsive design show that character-led navigation can still score well on usability-adjacent criteria.
- For an AI/CV engineer portfolio with a Pixar-style self-avatar, the strongest models are Giulio (self-avatar, poses per section, hover anticipation, WebGPU/TSL) and 6G Studio (text wraps around the avatar, cards interleave in depth, click causes a physical reaction). Mailchimp's hand over Send is the best precedent for a character pressing a button. Desktop Goose and Messenger are the best precedents for carrying or delivering a document.

### Gaps
- No award-level portfolio was found whose case study documents the owner's 3D avatar *leaning on a form*, *sitting on a heading* or *handing over a résumé PDF*. Those exact interactions appear in libraries (Piixpal), login demos and desktop pets, not in documented award sites.
- MetaMask's fox placement and Messenger's UI chrome (HUD, delivery prompts) were not described in any fetched source. The Awwwards Messenger case study (awwwards.com/messenger.html) is paywalled.
- Whether Mailchimp's sweaty hand and high five still ship in the current product was not verified.
- Notion's character work (BUCK's "Notion Faces", https://buck.co/work/notion-faces) was found but not read, so it is not catalogued.

## How do characters interact with forms, buttons and documents/downloads specifically?

### Takeaway
Form characters bind gaze to the field and caret, hide their eyes on password focus, and give a success or fail payoff. Button characters use a two-beat structure: anticipation while hovering or about to commit, then a payoff after the click. Document or download interactions are almost entirely undocumented on websites; the precedents come from desktop pets (Desktop Goose dragging windows) and delivery games (Messenger).

### Cited Findings
- **Gaze to field:** Teddy's look direction is a 1D blend input `numLook` from 0 to 100 (left to right), driven while `isChecking` is true. It is fed from the caret or text length so his eyes follow the typing — [Rive blog](https://rive.app/blog/animated-login-screen-design). The Yeti's motion is driven by JavaScript tracking input length — [build walkthrough](https://kunalchaudhary6006.github.io/Portfolio/project-character-ui.html)
- **Password privacy gesture:** `isHandsUp` raises Teddy's hands over his eyes — [Rive blog](https://rive.app/blog/animated-login-screen-design). Toggling on focus and blur — [Marmelab](https://marmelab.com/blog/2023/01/30/rive-animation-state-machine). Piixpal's Peeper does the same — [Piixpal](https://piixpal.dvkk.dev/)
- **Emotional range across fields:** LoginCritter states are "neutral, active, ecstatic, shy" — [LoginCritter](https://identichosting.duckdns.org/hackenbacker/LoginCritter)
- **Known bug class:** If Login is clicked right after focusing the password field, the success or fail animation may not play, because the state machine has not returned to a state that listens for the trigger — [OutSystems Forge](https://www.outsystems.com/forge/component-versions/24664)
- **Button anticipation (pre-commit):** Freddie's hand is poised over, and shakes above, the big red Send button — [Mailchimp](https://mailchimp.com/resources/designing-the-freddie-high-five-animation-for-facebook-ads/). It "does a brilliant job of making you think", pushing you to check "one more time" because "once it's sent, there's no going back" — [TNW](https://thenextweb.com/news/genius-mailchimps-sweaty-monkey-finger)
- **Button payoff (post-commit):** A high five follows the send. Mailchimp calls it "one of the most satisfying pieces of the Mailchimp experience", and its Facebook Ads variant uses a slingshot for a "launch and wait" feeling — [Mailchimp](https://mailchimp.com/resources/designing-the-freddie-high-five-animation-for-facebook-ads/)
- **Hover to character attention:** The Giulio avatar lifts his head, "curious", when the About button is hovered — [Codrops](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/). Pip flies to the next button when its perch is hovered — [Piixpal](https://piixpal.dvkk.dev/)
- **Click to physical consequence:** Each click on the 6G glass avatar cracks it progressively, then he resets whole — [Codrops](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/). Poking Mico rapidly turns him into Clippy — [Windows Central](https://www.windowscentral.com/artificial-intelligence/microsoft-copilot/microsofts-new-copilot-has-a-secret-it-can-turn-into-clippy-if-you-know-how). Tapping the Chrome dino starts the game on mobile — [Wikipedia](https://en.wikipedia.org/wiki/Dinosaur_Game)
- **Documents and windows carried in:** Desktop Goose drags meme windows and Notepad notes onto the screen — [PC Gamer](https://pcgamer.com/the-horrible-goose-can-now-live-on-your-desktop-and-steal-your-cursor). Messenger's whole loop is a character delivering letters and parcels — [Wikipedia](https://en.wikipedia.org/wiki/Messenger_(video_game))
- **Checkbox reaction:** Piixpal's Beep "panics when a robot checkbox is ticked" — [Piixpal](https://piixpal.dvkk.dev/)

### Inferences
- With pre-rendered Cycles clips plus a live face, the Teddy recipe maps cleanly:
  - Use the live WebGPU face for continuous gaze (the `numLook`-style value from caret position or the hovered element's centre).
  - Use pre-rendered clips for discrete beats: hands up, success, fail.
  - Gate triggers on "the state machine is ready" to avoid the OutSystems bug.
- For a "Download CV" button, the Mailchimp two-beat structure fits a pre-rendered pipeline well. Hover is a short anticipation loop (reaching toward or holding the document). Click is a one-shot "hand-over" clip whose last frame matches a DOM toast or file chip appearing at the hand's position. This is a design proposal; no documented site does exactly this.

### Gaps
- No primary source was found that describes the original Yeti's exact placement relative to the email field (for example whether it is in a circular badge above the input or peeks over the card edge). The CodePen itself was not rendered.
- No documented website case study shows a character handing over a downloadable file.

## How do these sites structure the page around the character (grid, z-layers, floor lines, safe areas)? The recurring layout patterns

### Takeaway
Documented techniques fall into a small set: a DOM UI layer stacked over one WebGL scene; DOM-measured anchors that drive where 3D things appear; text wrap around a coarse character silhouette as a safe area; card or prop interleaving in depth around the character; scroll-snapped "beats" that hand off character states; and elements' top edges or glyph contours used as walkable floors. None of the case studies describes a formal grid system tied to the character.

### Cited Findings
- **DOM over one WebGL scene:** At 6G, the avatar, gallery and reflections are in one Three.js scene, with logos, filters and menu in the DOM on top. A full-page `difference` blend layer uses `pointer-events: none` so it never blocks clicks — [Codrops](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- **Safe area by text wrap:** Text flows around "a coarse two-oval shape over him, not his exact outline". It is re-measured five times a second while he tumbles — [Codrops](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- **DOM-measured anchors drive the 3D:** Each section's reference `div` bounds are normalised and mapped to the WebGL portal mask — [Codrops](https://tympanus.net/codrops/2025/11/27/letting-the-creative-process-shape-a-webgl-portfolio/). Piixpal pals "read the page for themselves" (letter outlines, edges, buttons, scroll) using `on=`, `at=` and `edge=` attributes, so "you never position anything manually" — [Piixpal](https://piixpal.dvkk.dev/)
- **Element edges as floor:** Piixpal `edge="box"` walks an element's top edge, and `edge="text"` walks glyph outlines — [Piixpal](https://piixpal.dvkk.dev/). Shimeji climbs window edges — [SourceForge](https://sourceforge.net/app/shimeji-ee/)
- **Text inside the character's world:** Giulio renders text into the 3D scene and blends a per-section 2D text layer in post — [Codrops](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/). Bruno Simon's links are physical objects and his controls are a board in the world — [GeekNews](https://news.hada.io/topic?id=24963)
- **Overlay escape hatch:** Santamaria keeps the contact menu as a 2D overlay outside the 3D space, with the hero line over the 3D environment — [Codrops](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/)
- **Section hand-offs:**
  - Snap-scroll beats with timed character crossfades — [Codrops (Santamaria)](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/)
  - Shader transitions plus a new pose per section, with snapping at 30% of viewport height — [Codrops (Giulio)](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/)
  - The character dances during navigation while the mask morphs — [Codrops (Jean-Elie)](https://tympanus.net/codrops/2025/11/27/letting-the-creative-process-shape-a-webgl-portfolio/)
  - The character runs through résumé sections as you scroll — [Rappler (Leonardi)](https://www.rappler.com/life-and-style/134289-robby-leonardi-interactive-resume/)
- **Stacking under sticky chrome:** Piixpal exposes `--piix-z` to keep pals under a sticky header — [Piixpal](https://piixpal.dvkk.dev/)
- **Full-bleed stage behind a form:** League's login is a full-screen animated illustration behind the login UI, with "motion in every pixel" — [Riot](https://www.riotgames.com/en/work-with-us/disciplines/art/illustrations-come-to-life-in-leagues-login-screens)

### Inferences
These patterns are distilled from the findings above. Each lists its strongest example(s).

1. **Persistent companion docked at a viewport edge** (Clippy, Mico, Piixpal's Thread on the nav and Boing on the footer). It has the highest gimmick risk: Clippy is the warning case. It works only if the companion reacts rather than interrupts, and is optional (Mico's stated design).
2. **Character standing on a section baseline or floor line** (Piixpal `edge="box"`, Shimeji, Chrome Dino, Leonardi's side-scroller). Implement it by measuring an element's top edge with `getBoundingClientRect` and positioning the pre-rendered cell's foot pivot there. Treat the heading or card top as the floor.
3. **Peeking over or behind a panel edge** (Piixpal Lurk, login Teddy and Yeti). Put the character behind the card in z-order and clip it at the card's top edge with a mask or `overflow: hidden` wrapper, so only head and hands show. This is a natural fit for alpha WebM or WebP cells.
4. **Occlusion and interleaving in depth** (6G cards passing in front of and behind the avatar). This needs either a single WebGL scene, or a DOM "front" layer and "back" layer sandwiching the character canvas.
5. **Text wraps around the character as a safe area** (6G two-oval wrap). With CSS `shape-outside` on a float, or a JS-measured exclusion, text never sits under him. A coarse shape reads better than an exact silhouette.
6. **UI as props in the character's world** (Bruno Simon's link temples and control board, ULTRAGRID desk, Giulio's in-scene text, Messenger deliveries). Keep links clickable even when the prop is "knocked over", as Bruno Simon does.
7. **Full-bleed stage with UI floating in his space** (Giulio sections, League login, Santamaria hero), with a 2D overlay for critical UI such as contact.
8. **Section hand-offs where he moves between sections** (Santamaria's snap beats, Giulio's poses, Jean-Elie's dance, Leonardi's run). Blending between states is the hard part ("probably the hardest part").
9. **Two-beat UI coupling:** hover means anticipation, click means payoff (Mailchimp, Giulio, 6G cracks). It reads as premium when the payoff reinforces the concept, and as a gimmick when it is an unrelated easter egg.

### Gaps
- No case study documents a column grid or "character lane" (for example reserving N columns for the character) or explicit floor-line tokens. Patterns 2, 3 and 5 are inferred from library APIs and one case study, not from documented award-site grids.

## How do they handle the character on mobile?

### Takeaway
Mobile handling is thinly documented. Where documented, sites keep the character but cut rendering cost: lighter textures, low-resolution passes, code-split Three.js. They map interactions to tap. No source documented re-docking the character or switching to a smaller pose on mobile.

### Cited Findings
- 6G Studio: phones get lighter textures, and Three.js loads in its own chunk; the author reviewed the site on a phone — [Codrops](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- Santamaria: low-resolution shaders, atmospherics rendered to a smaller target, and frustum culling, holding a steady frame rate on mid-range mobile — [Codrops](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/)
- Messenger works on mobile with no install — [Korben](https://korben.info/en/abeto-messenger-mail-carrier-mini-planet.html), and scored 8.40 for Responsive Design — [Awwwards](https://www.awwwards.com/sites/messenger)
- Bruno Simon: touch and gamepad input; "surprisingly playable" on iPhone, but iOS long-press menus interrupt driving — [GeekNews/HN](https://news.hada.io/topic?id=24963)
- Chrome Dino: tapping the dinosaur replaces the Space key — [Wikipedia](https://en.wikipedia.org/wiki/Dinosaur_Game)
- Piixpal: reduced motion respected, pals hidden from screen readers, never block clicks. Mobile behaviour is not documented — [Piixpal](https://piixpal.dvkk.dev/)
- Giulio and Jean-Elie case studies do not cover mobile — [Codrops (Giulio)](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/); [Codrops (Jean-Elie)](https://tympanus.net/codrops/2025/11/27/letting-the-creative-process-shape-a-webgl-portfolio/)

### Inferences
- Hover-based anticipation (Mailchimp, Giulio) has no mobile equivalent. On touch it should move to focus or in-view triggers: a button entering the thumb zone, or a field gaining focus.
- On touch, disable long-press and callout behaviour (`-webkit-touch-callout: none`, `user-select: none`) on character hit areas. This addresses the issue reported on Bruno Simon's site.
- Text-wrap safe areas (pattern 5) collapse on narrow screens. The practical move is to re-dock the character to a top or bottom band between sections, standing on the section baseline. This is untested against any documented site.

### Gaps
- No documented example of a site switching the character to a different pose, crop (head and shoulders peeking from the bottom edge) or dock position on mobile was found.

## Which were praised or criticised, and why?

### Takeaway
Praise goes to characters whose behaviour serves the UI's purpose or the site's concept: the sweaty finger makes you re-check, the falling avatar justifies zero gravity, the login screen becomes storytelling. Criticism targets characters that interrupt, misread context or replace usable navigation: Clippy, Mico scepticism, and Bruno Simon's 3D navigation versus a conventional portfolio.

### Cited Findings
- **Clippy:**
  - Alan Cooper called the concept a "tragic misunderstanding", saying the face became "an annoying interloper" distracting users from their main task — [Wikipedia](https://en.wikipedia.org/wiki/Office_Assistant)
  - Smithsonian called it "one of the worst software design blunders in the annals of computing" — [Wikipedia](https://en.wikipedia.org/wiki/Office_Assistant)
  - Critics faulted it for interrupting users with advice not adapted to their situation — [Wikipedia](https://en.wikipedia.org/wiki/Office_Assistant)
- **Mico:**
  - PC Gamer argued that Clippy's flaws (overbearing, popping up when not needed, misunderstanding the task) describe current AI assistants too — [PC Gamer](https://www.pcgamer.com/software/ai/microsoft-resurrects-clippy-in-copilot-presumably-because-its-intrusive-doesnt-understand-context-and-is-god-damn-annoying)
  - Microsoft positions Mico as reacting instead of interrupting, with the avatar optional — [Windows Central](https://www.windowscentral.com/artificial-intelligence/microsoft-copilot/microsofts-new-copilot-has-a-secret-it-can-turn-into-clippy-if-you-know-how)
- **Mailchimp:**
  - Praised because the anxiety animation prompts a final check before an irreversible send — [TNW](https://thenextweb.com/news/genius-mailchimps-sweaty-monkey-finger)
  - Mailchimp says such touches help it "feel more human" — [Mailchimp](https://mailchimp.com/resources/designing-the-freddie-high-five-animation-for-facebook-ads/)
- **Bruno Simon folio 2025:**
  - Some HN commenters found it well made but not innovative, and said 3D navigation does not improve on a conventional portfolio's usability — [GeekNews/HN](https://news.hada.io/topic?id=24963)
  - Others reported Chrome freezes and loading taking longer than the progress indicator suggests — [GeekNews/HN](https://news.hada.io/topic?id=24963)
- **Messenger:** Awwwards jury scores were high on Creativity (8.23) and Animations (9.00) but lower on Usability (7.46). There are no written jury comments on the page — [Awwwards](https://www.awwwards.com/sites/messenger). A secondary source claims Developer Site of the Year; this is not verified.
- **MetaMask:** SOTD at 7.39; no written jury comments — [Awwwards](https://www.awwwards.com/sites/metamask)
- **Robby Leonardi:** Widely praised as "the most creative online resume yet" — [Digiday](https://digiday.com/marketing/this-is-the-most-creative-resume-yet)
- **Designer self-assessments:**
  - Santamaria: snap-scroll tuning is "one of those things nobody notices when it works, and everybody feels when it does not" — [Codrops](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/)
  - 6G: the glass should "crack as part of the page, not as an easter egg" — [Codrops](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
  - Giulio: every animation must be "a tool in service of the story" — [Codrops](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/)
- **Riot:** Small inconsistencies break the illusion: "any one little thing that's off will pull you out" — [Riot](https://www.riotgames.com/en/work-with-us/disciplines/art/illustrations-come-to-life-in-leagues-login-screens)

### Inferences
- **Premium** comes from three things: the character's action carries meaning for the UI (re-check before send, privacy while typing a password, the concept of falling); reactions are physical and continuous with the scene (reflections, cracks, gaze); and links and controls stay usable (Bruno's knocked-over links stay clickable; 6G's overlay passes clicks through).
- **Gimmick** comes from interrupting the task (Clippy), decorative easter eggs unrelated to the concept, or making navigation depend on playing the character (the Bruno Simon usability critique).

### Gaps
- No written Awwwards jury comments were available for Messenger or MetaMask. Codrops case studies are self-authored, so they report intent rather than independent critique.
- No FWA, CSS Design Awards or Webby citations specifically for character-in-layout sites were found in this pass.
