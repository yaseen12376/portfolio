# Work section: context-matched interactions for a present (unframed) 3D character who shows the owner's projects

Scope: the "Selected work" section only. The section is an exhibition in three parts: three full-height diorama "stages" (Retail Analytics Platform, ConstructSafe, FinMind, with `tier: 'stage'`), a "collection" shelf of ten small models under glass that turn when the pointer rests on them, and a plain catalogue of all 13, plus a project-detail overlay (local repo: `index.html` lines 162–189 and `src/data/projects.js` lines 12–13, 36, 143, 238). The staged projects already have chapter lists (for example Retail: six camera roles, coverage and blind spots, detect and track, line counting, zones and dwell, heatmap and journeys, shopping parties, till and POS, staff and consent, security review, live dashboard). The owner ruled out computer-vision detection-box styling outside the hero, so no idea below uses boxes, reticles or tracking overlays. General mascot sites, Disney principles, compositing techniques and form interactions are in the earlier notes (`research_notes/Pixar style portfolio interactions/`, `research_notes/Character present UI revamp/`) and are not repeated.

---

## 1. How do premium portfolios, product launches, exhibitions and games use a character or presenter to show off work?

### Takeaway
Portfolios with avatars (6G Studio, They Call Me Giulio, Ronin161, Joseph Santamaria, Aurélien Vigne) use the character to frame or reveal the work (work orbits him, bursts out of him, or is staged as "performances"). None of their published case studies describes the character reacting to the specific project being hovered or opened, which is the gap this portfolio can fill. The strongest non-web models are Apple's pre-recorded keynotes (a presenter hands off to the product through seamless physical transitions), museum exhibitions (a staff member explains a stage, then the visitor tries it), and game hubs and menus (Mario 64 paintings, Persona 5 per-option poses, character-select idles).

### Cited Findings

**Portfolios where an avatar presents work**
- 6G Studio (Codrops case study, 4 Dec 2026): a 3D avatar free-falls in the centre of the home page while the project cards rise around him in a helix. About 40 gallery layouts were tried before the helix was kept. A "Zero gravity" mode makes the cards leave the helix and float. — [Codrops: 6G Studio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/); live site [6g-studio.com](https://6g-studio.com/)
- 6G Studio layering detail: cards passing in front of the avatar show faintly on his body as on a glossy surface. The cards are rendered into a small cube map redrawn every frame at reflection strength 0.04, so it shows only as a card passes, and his sunglasses mirror the sky and passing cards. Avatar, gallery and reflections share one WebGL scene with the DOM UI above it, and phones get lighter textures. The article does not describe any hover or selection reaction from the avatar. — [Codrops: 6G Studio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- 6G Studio scroll response: scrolling drives his clothing through 12 cloth bones (hem, sleeves, trouser legs) plus a vertex-shader ripple. A first jiggly version was retuned to "a slow swell" of about one wave every two seconds, with hands and feet kept still. — [Codrops: 6G Studio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- They Call Me Giulio (Codrops, 14 Apr 2026): the projects appear when the avatar releases a burst of energy (the author compares it to a Super Saiyan transformation), framed as "This is what I can do." On hover over "About" the android lifts his head, curious. On click the camera glides, the world dissolves, and he stands alone under a spotlight. On Contact he stands with his back turned, breathing slowly, before a DeLorean lands. The case study does not describe how projects are arranged around him or any per-project hover. — [Codrops: They Call Me Giulio](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/); live [theycallmegiulio.com](https://www.theycallmegiulio.com/); [Awwwards listing](https://www.awwwards.com/sites/they-call-me-giulio-1)
- Giulio's stated principle is a coherent narrative where every animation serves the story rather than decoration. Only the active scene (or two during a transition) renders. Total assets are about 12.5 MB, with KTX2 textures capped at 1024 px. — [Codrops: They Call Me Giulio](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/)
- Ronin161 (Codrops case study, image paths suggest Feb 2024): the studio's 3D character has 7 states, each with its own pose, facial expression and texture set. V01 had the head follow the cursor. V02 added randomised blinks and stronger expressions. The head was cut from 4.9 MB to 2.9 MB and the textures from 3.9 MB to 1.39 MB, so new poses can be added "without much extra weight". WebGL text sits over real HTML text for accessibility. — [Codrops: Ronin161](https://tympanus.net/codrops/?p=75663); live [ronin161.com](https://www.ronin161.com/)
- Joseph Santamaria (Codrops, 28 Apr 2026): a small astronaut appears in one sequence only, with four animation states (falling, walking forward, walking backward, idle) and crossfades timed to snap-scroll beats. Clicking a project card starts a tesseract transition, and each project has its own transition style, so the project "emerges". When a project opens, the soundtrack muffles as if you had stepped into an adjacent room. On mobile, shaders run at low resolution, GSAP Observer unifies touch, mouse and trackpad input, and audio never autoplays. — [Codrops: More Than a Portfolio](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/); live [joseph-san.com](https://joseph-san.com/); [Awwwards "Works snap scroll" element](https://www.awwwards.com/inspiration/works-snap-scroll-joseph-santamaria-1)
- An earlier version of Joseph Santamaria's portfolio is an Awwwards Honorable Mention dated 21 Nov 2024. — [Awwwards: Joseph Santamaria](https://www.awwwards.com/sites/joseph-santamaria)
- Aurélien Vigne's portfolio (Codrops, 20 May 2025) is built on a theatre metaphor: "a space where different works could be presented as 'performances'". A small character explores, jumps on tables and smashes props. Transitions between the 3D game and the standard pages are "cinematic", such as a camera rising from the basement to the seats. Frame rate is capped adaptively at 60, 30 or 10 FPS. It won FWA of the Day and Awwwards Site of the Day plus the Developer Award. — [Codrops: Aurel's Grand Theater](https://tympanus.net/codrops/2025/05/20/behind-the-curtain-building-aurels-grand-theater-from-design-to-code/); live [aurelienvigne.com](https://aurelienvigne.com/)
- Somefolk Digital Goods (Jason Harvey, 2023): an illustrated character became central to the studio identity, "even flowing offline into proposals and cred docs". — [Awwwards: Somefolk](https://www.awwwards.com/somefolk-r-digital-goods.html)
- Diorama (Milan and Paris studio, Awwwards Honorable Mention): "a portal unfolds into an interactive labyrinth showcasing Diorama's innovative projects", with no character. — [Awwwards: Diorama](https://www.awwwards.com/sites/diorama)
- Toca Boca Days has an interactive Three.js 3D character built by Fully Studios. Awwwards lists it as an element but does not describe the behaviour. — [Awwwards element](https://www.awwwards.com/inspiration/interactive-3d-character-toca-boca); [tocaboca.com/kids/toca-boca-days](https://tocaboca.com/kids/toca-boca-days)

**Presenter framing: Apple's pre-recorded keynotes**
- WWDC 2023: Craig Federighi jumps through a hole in the floor of the Steve Jobs Theater and lands in an underground lab, and another shot passes through a close-up of the iPhone camera module to approach Apple Park. 9to5Mac describes the editing as "Seamless transitions, mesmerizing sci-fi-esque locations, and high-end VFX and CGI." — [9to5Mac, 21 Jun 2023](https://9to5mac.com/2023/06/21/apple-keynote-videos-transitions-and-editing/)
- WWDC 2023's transitions to filmed locations around Apple Park were made with the studio Ntropic. — [Vimeo: Apple WWDC 2023 Transitions](https://vimeo.com/926341788)
- Coverage of WWDC 2020, the first virtual keynote, praised its transitions and drone shots. It counts 20 on-screen presenters across about 13 locations and notes that dropping on-stage walk-ons and walk-offs "remove[s] a lot of time on the clock". These figures came from search snippets of these pages and were not each opened. — [TechCrunch](https://techcrunch.com/2020/06/24/apples-first-virtual-wwdc-keynote-set-a-new-standard-for-remote-presentations/); [AppleInsider](https://appleinsider.com/articles/20/06/24/apples-exceptional-wwdc-2020-keynote-should-be-a-model-for-future-shows); [Cannes Lions entry, Apple Events 2020](https://www.lovethework.com/work-awards/campaigns/apple-events-20-705135)
- Apple's September 2025 event filmed presenters at Apple Store locations across the US (the presenter is placed in a context that fits each segment). — [Appleosophy](https://appleosophy.com/2025/09/13/here-are-all-the-apple-store-locations-filmed-at-apples-awe-dropping-event/)
- A counter-view: one MacRumors forum user wrote that in the pre-recorded format "the production quality is there, but the soul is not." This is one user's opinion. — [MacRumors forum](https://forums.macrumors.com/threads/am-i-the-only-one-who-prefers-the-old-wwdc-keynotes.2391612)

**Exhibition guides that explain systems**
- The Science Behind Pixar (Museum of Science, Boston, with Pixar) has eight sections that follow production stages: modeling, rigging, surfaces, sets and cameras, animation, simulation, lighting and rendering. At each one, Pixar staff explain the process on video, then visitors try it hands-on. Sources count 40 to 50+ interactive elements. — [BU Today](https://www.bu.edu/articles/2015/the-science-behind-pixar-museum-of-science-boston/); [Storybench](https://www.storybench.org/how-a-museum-unveiled-pixars-creative-process-to-teach-the-art-and-science-of-digital-storytelling/)
- Nintendo Switch 2 Welcome Tour (5 June 2025, $9.99) is a guided museum of hardware. Players steer a tiny avatar across a large recreation of the console, past exhibits modeled on parts such as the Joy-Con 2 and the screen. — [GamingBolt](https://gamingbolt.com/nintendo-switch-2-welcome-tour-everything-you-need-to-know); [Shacknews](https://shacknews.com/article/143724/nintendo-switch-2-welcome-tour-launch-title); [Game8](https://game8.co/articles/games/nintendo-switch-2-welcome-tour); [Nintendo store page](https://www.nintendo.com/us/store/products/nintendo-switch-2-welcome-tour-switch-2/)
- Welcome Tour has roughly 170 quizzes, 20 minigames and 14 tech demos. Edge UK called it "an oddly dry and clinical package", a warning that an exhibition tour without personality feels like homework. — [Wikiwand: Welcome Tour](https://www.wikiwand.com/en/articles/Nintendo_Switch_2_Welcome_Tour); [Edge UK via Magzter](https://www.magzter.com/ja/stories/puzzle-gaming/Edge-UK/NINTENDO-SWITCH-2-WELCOME-TOUR)
- Astro's Playroom is a showcase that takes each new PS5 feature and presents it "in a fun, exciting way". Its creative director says it was designed to show off the DualSense controller. Its worlds are named after hardware (CPU Plaza, SSD Speedway, Cooling Springs, GPU Jungle). — [CGMagazine interview](https://www.cgmagonline.com/interviews/the-team-behind-the-astros-playroom); [Prima Games on the soundtrack](https://primagames.com/news/astros-playroom-composer-talks-about-making-im-your-gpu); [PlayStation Blog: cameos](https://blog.playstation.com/2021/08/31/astros-playroom-the-story-behind-those-fun-playstation-character-cameos/)

**Game hubs, level select and character-led menus**
- Super Mario 64: Peach's Castle is the hub, and its 15 levels are entered by jumping into paintings. GamesRadar notes that the game "just hangs them, like exhibits, on the wall", so it never has to build plausible transitions between hub and courses. — [GamesRadar](https://www.gamesradar.com/nintendos-most-famous-castle-mario); [Super Mario Wiki: Painting](https://mariowiki.com/Painting)
- Persona 5 menus (Atlus talk at CEDEC + KYUSHU 2017): a 3D model of the character spins and ends in a pose, made with a special tool. The palette has no sub-colours beyond HP/MP so the signature red stays pure, and central lines guide the eye. — [Siliconera](https://www.siliconera.com/what-makes-the-ui-and-menus-in-persona-games-so-good/); [PlayStation LifeStyle](https://www.playstationlifestyle.net/?p=615973)
- Director Katsura Hashino calls these menus "actually really annoying" to make: opening one runs "a whole separate program", and "It takes a lot of time." — [PC Gamer](https://www.pcgamer.com/games/rpg/persona-series-director-says-atluss-flashy-menus-are-actually-really-annoying-to-design); [Kotaku](https://kotaku.com/-metaphor-refantazio-persona-5-menu-ui-hashino-1851667088)
- A fighting-game convention: portraits stay still until the cursor lands on a character, which then plays an idle animation. (Informal forum source.) — [Unreal Engine forum](https://forums.unrealengine.com/t/fighting-game-how-to-create-a-character-selection-screen/597260)
- World of Warcraft's warband screen uses separate idles for unselected and selected characters (seated versus combat idle), and players asked to choose each one. — [Blizzard forum](https://us.forums.blizzard.com/en/wow/t/idea-allow-us-to-choose-character-animations-on-warband-screen/2074605)
- A UX critique of Super Smash Bros. Ultimate argues its character panels "take up way, way, way too much space", which shows how character presence can crowd out the actual choices. — [Super Jump / Medium](https://medium.com/super-jump/armchair-vgux-super-smash-bros-ultimate-e16bfeeea0c9)

**Streaming and brand UI, and tooling**
- Disney+ puts animated Brand Tiles (Pixar, Marvel and others) "front and center" on its home screen and refreshed them to reflect each brand's catalogue. No official documentation of hover timing was found. — [Disney Streaming on Medium](https://medium.com/disney-streaming/introducing-our-latest-ux-enhancements-for-disney-f7c93a4e38cb)
- School of Motion's guidance for portfolio interactions: project cards should have a calm resting state and a more expressive hover state, with a transition that is "quick and reversible so visitors can keep scanning". A character should have "one useful role" and stay "secondary to the work". No interaction should make visitors wait for an animation to finish. — [School of Motion: 5 Rive interactions for a portfolio site](https://schoolofmotion.com/blog/5-rive-interactions-you-can-add-to-a-portfolio-site)
- Rive state machines respond to hover and click, and page code can drive them from scroll position or any value through data binding. — [Rive: websites use case](https://rive.app/use-cases/websites); [Rive: introduction to listeners](https://rive.app/blog/introduction-to-listeners)
- Ali Sabir's "Pip" Rive character runs one state machine with 16 simultaneous layers, nine of them hover layers. This shows that per-target hover reactions are an established pattern in the tool. — [Contra: Pip](https://contra.com/p/vsmWEo2r-pip-interactive-rive-character-for-apps)
- Spline supports character animation with event and state logic, such as hover and click reactions, and offers community avatar templates. — [Spline: character animation](https://spline.design/solutions/character-animation-and-3d-avatars)

### Inferences
- The avatar portfolios split into three framings: **orbit** (work around the avatar: 6G), **reveal** (work released by the avatar: Giulio), and **venue** (the avatar lives in a place where work is performed or found: Vigne's theatre, Santamaria's world). This section already has a venue (an exhibition with stages, a shelf and a catalogue), so the fitting role is **docent/curator**, not orbit or reveal.
- Apple's keynotes are the clearest template for "presenter shows product": the presenter is in frame, the product takes over, and transitions are physical (through a floor, through a lens) instead of cuts. Translated to the web: the character hands the viewer to the diorama and steps aside. He does not stay centre stage while the work is on screen.
- The Science Behind Pixar format (staff explain on video, then the visitor tries it) maps one-to-one onto a staged diorama with chapters: the character explains the chapter in one gesture, then the diorama is the hands-on part.
- Welcome Tour's "dry and clinical" reception and the MacRumors "soul" complaint point the same way: a guide needs personality moments (a reaction, a small joke), not only exposition.
- Opportunity: none of the five avatar portfolios documents per-project reactions (gesture, prop or gaze tied to the hovered project). Persona 5 and character-select screens show that per-item poses read as premium when the motion is short, posed and graphic.

### Gaps
- None of the avatar-portfolio case studies (6G, Giulio, Ronin161, Santamaria, Vigne) describes mobile layout of the character in detail beyond texture and shader downgrades.
- No official source documents Disney+ brand-tile hover timing. Third-party design-token pages exist but are reverse-engineered and were not used.
- I did not find Nintendo or Pokémon product websites (as opposed to games) where a character presents product features on the web page itself. Only the in-game Welcome Tour was confirmed.
- The WWDC 2020 figures (20 presenters, ~13 locations) came from search snippets. I did not open each article to confirm which outlet reported which figure.

---

## 2. Scale play: a full-size character beside miniature dioramas

### Takeaway
The most credible references for "giant person beside a miniature world" come from stop-motion production (Laika builds sets at waist height so animators can lean over and reach in) and from Nintendo's diorama games (Captain Toad stages are viewed and rotated from outside, and Welcome Tour reverses the scale with a tiny avatar on a giant console). On the web, the scale effect comes mostly from tilt-shift depth of field and a fixed outside camera. I found no live site that pairs a full-size presenter with miniature dioramas, so this would be distinctive.

### Cited Findings
- Laika's sets for Kubo and the Two Strings sit about 42 inches high, so animators can walk up and reach the puppets. They are modular, and some have trap doors so animators can pose puppets from below. The puppets are about one-sixth human scale, while one village set ran 80 ft when assembled. These figures came from search snippets of set-visit reports; the sources differ on some puppet heights. — [GeekDad set visit](https://geekdad.com/2016/08/making-kubo-laika-stop-motion-animation/); [Screen Rant set visit](https://screenrant.com/kubo-two-strings-set-visit-report/); [Business Insider on the skeleton puppet](https://businessinsider.in/Heres-how-a-giant-stop-motion-skeleton-puppet-was-made-for-Kubo-and-the-Two-Strings/articleshow/55461422.cms)
- Captain Toad: Treasure Tracker turns each stage into a miniature diorama the player rotates to find hidden paths. The original prototype was "a small diorama stage" with the camera viewing it from outside. — [Wikipedia](https://en.wikipedia.org/wiki/Captain_Toad:_Treasure_Tracker); [GamesBeat review](https://gamesbeat.com/captain-toad-treasure-tracker-review-a-peak-nintendo-puzzler-for-switch/); [Nintendo printable diorama](https://play.nintendo.com/printables/uncategorized/captain-toad-treasure-tracker-printable-diorama)
- Nintendo Switch 2 Welcome Tour reverses the scale: a tiny avatar walks over a large recreation of the console, past exhibits of its parts. — [GamingBolt](https://gamingbolt.com/nintendo-switch-2-welcome-tour-everything-you-need-to-know); [Game8](https://game8.co/articles/games/nintendo-switch-2-welcome-tour)
- Astro's Playroom also puts a small character inside the hardware (worlds named CPU Plaza, SSD Speedway, GPU Jungle). — [Prima Games](https://primagames.com/news/astros-playroom-composer-talks-about-making-im-your-gpu); [CGMagazine](https://www.cgmagonline.com/interviews/the-team-behind-the-astros-playroom)
- Tilt-shift web techniques that sell a miniature: an isometric three.js pen ties camera tilt and blur strength to one zoom control, so zooming in tilts the rig toward the horizon and thickens the bokeh and the world "reads as a model you lean in on". An ASCII-diorama three.js skill keeps a sharp middle band that melts into blur above and below. — [CodePen: isometric tilt-shift](https://codepen.io/ndne/pen/RNKBqxJ); [ui-skills: ascii-diorama](https://www.ui-skills.com/skills/jdhruv14/ascii-diorama)
- A three.js "interactive 3D workspace diorama" uses baked lighting and constrained orbit controls as a base for a fixed miniature viewpoint. — [FreeFrontend](https://freefrontend.com/code/interactive-3d-workspace-diorama-2026-02-16/)
- Super Mario 64 treats its 15 levels as paintings hung "like exhibits, on the wall", small framed worlds you jump into. — [GamesRadar](https://www.gamesradar.com/nintendos-most-famous-castle-mario)
- 6G Studio's avatar is shown at full figure among small floating cards, a web example of a large figure among small work objects (cards, not dioramas). — [Codrops: 6G Studio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)

### Inferences
- The Laika image is the best fit for this owner: the person who built the system leans over the model at working height, hands on the edge of the stage. That reads as "I built this", which supports the About line "I build the whole system, not just the model." A Godzilla-style giant would read as a threat to the shoppers.
- To sell the miniature, the diorama needs tilt-shift (shallow depth of field, a sharp band at the area of interest) while the character stays sharp at a much larger scale and is lit by the same key light. The live three.js face can turn its gaze to the active chapter's 3D position projected to screen. No source covers this pairing on the web; it is inference.
- Captain Toad's camera-from-outside rule suits recruiters: keep the diorama camera outside and slightly above (a tabletop view). The character's head and hands show the viewer where to look without taking control of the camera.
- Welcome Tour's reversed scale suggests an optional Easter egg: a tiny version of the owner walking inside one diorama, such as a shopper in the retail store who waves once. It should be a reward for lingering, not the main interaction.
- "Placing the model on the table" is a natural move between stages: carry a covered model in, set it down, lift the cover. This matches the shelf's existing "model under glass" language.

### Gaps
- I found no live website (2020–2026) that composites a full-size human presenter leaning over a miniature 3D diorama. The scale-play idea rests on film and game precedent plus web tilt-shift technique.
- Exact Laika set-height and puppet-scale figures come from search snippets of set-visit reports. I did not open each article.
- No source covers matching light between a pre-rendered Cycles character plate and a live three.js WebGPU diorama. That is an engineering risk (see earlier compositing notes).

---

## 3. Interactions tied to project content (react to hover/open, point, step toward, domain prop, carry a card, open a diorama, walk into a project)

### Takeaway
The precedents point to a two-speed system. An instant, cheap acknowledgement (head or eye turn, a calm-to-expressive state change) happens on hover or focus. A short, posed, per-item gesture plays only on deliberate actions such as dwelling, clicking or reaching a stage. The bigger "walk into the project" moves borrow from Mario 64's paintings, Apple's through-the-floor and through-the-lens transitions, and Santamaria's project "emerges" transition.

### Cited Findings
- Character-select screens keep portraits still until the cursor lands, then play an idle animation. WoW uses distinct unselected and selected idles. — [Unreal Engine forum](https://forums.unrealengine.com/t/fighting-game-how-to-create-a-character-selection-screen/597260); [Blizzard forum](https://us.forums.blizzard.com/en/wow/t/idea-allow-us-to-choose-character-animations-on-warband-screen/2074605)
- In Persona 5, each menu opens with the 3D model spinning into a pose, an authored pose for each context and not a generic loop. — [Siliconera](https://www.siliconera.com/what-makes-the-ui-and-menus-in-persona-games-so-good/)
- Ronin161 built 7 discrete pose-and-expression states with per-pose textures instead of continuous animation, and kept them light enough to add more. — [Codrops: Ronin161](https://tympanus.net/codrops/?p=75663)
- Giulio's android lifts his head with curiosity on hover over "About", and on click the camera glides and he stays under a spotlight. Hover gets a small acknowledgement and click gets a scene change. — [Codrops: They Call Me Giulio](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/)
- Santamaria: clicking a project card starts a per-project transition (a tesseract) so the project "emerges", and the soundtrack muffles as if stepping into an adjacent room. — [Codrops: More Than a Portfolio](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/)
- Apple's keynote transitions move the presenter physically into the next segment (Federighi jumping through the theatre floor) and move the camera through the product (through the iPhone camera module to Apple Park). — [9to5Mac](https://9to5mac.com/2023/06/21/apple-keynote-videos-transitions-and-editing/)
- Mario 64's paintings: the player physically jumps into a framed picture of the level, the canonical "walk into a project" gesture. — [Super Mario Wiki: Painting](https://mariowiki.com/Painting); [GamesRadar](https://www.gamesradar.com/nintendos-most-famous-castle-mario)
- School of Motion recommends card hovers that are "quick and reversible" and click states for changes that should persist, and warns against making visitors wait. — [School of Motion](https://schoolofmotion.com/blog/5-rive-interactions-you-can-add-to-a-portfolio-site)
- Rive's "Pip" uses nine hover layers in one state machine, and Omar Jabr's mascot syncs hover, click and cursor-follow layers in one machine. — [Contra: Pip](https://contra.com/p/vsmWEo2r-pip-interactive-rive-character-for-apps); [Contra: Omar Jabr mascot](https://contra.com/p/FPWqRg6o-interactive-rive-character-mascot)
- 6G's cards show up physically on the avatar (reflections) as they pass in front, a passive and always-correct link between card and character. — [Codrops: 6G Studio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- The Science Behind Pixar pairs each production stage with a short explainer from the people who did the work. — [Storybench](https://www.storybench.org/how-a-museum-unveiled-pixars-creative-process-to-teach-the-art-and-science-of-digital-storytelling/)

### Inferences
- **Two-speed rule.** (a) Within about 100 ms of hover or keyboard focus, the live three.js face turns eyes, then head, toward the hovered item (cheap, always available, interruptible). (b) After a dwell of about 250–400 ms, or on click, a short pre-rendered gesture plays (≤1.2 s, cut-able). The thresholds are design inference, not from a source. They follow NN/g's rule that frequent motion must be shorter and subtler (Q5).
- **Per-project props, not boxes.** Each project gets one domain prop or gesture the owner would actually use. Retail: a shopping bag or a till receipt pulled long. ConstructSafe: puts on a hard hat. FinMind: taps a pocket calculator ("a calculator makes the numbers" is already a FinMind chapter). AthleteVision: a quick sit-up crunch or stopwatch click. NeerNaadi: a hand out to feel for rain. Mars Lander: a flat hand "landing" onto the other palm. Courier: a parcel under the arm. Attendance: a small "present" hand raise. ObserveX: checks a door. KPS Clean-O: a spray bottle. ADRAF deepfake: lifts and lowers a face mask. AirDraw: draws a stroke in the air. Claims Workbench: stamps a document. Indoor Tracking: a little indoor-map unfold. This is the Persona-style "authored pose per option", applied to content.
- **Carrying a card.** A card cannot literally leave the DOM grid without hurting scanning. A good version uses the detail overlay: on click, the card's thumbnail morphs (View Transition) into the overlay header while the character's hand plate is composited in front of its edge for a few frames, so he appears to hand it to you. He does not carry cards around the page.
- **Opening a diorama.** On reaching a stage, he lifts a glass cloche (matching the shelf's "model under glass") and the diorama "boots": lights on, shoppers start walking. The reveal is scroll-scrubbed so the visitor controls the pace (Q5).
- **Walking into a project.** On "Open case study" from a stage, he steps toward the diorama and the camera follows through the diorama's window or door into the overlay (Apple through-the-lens, Mario painting). He then stays out of the overlay or appears only as a small narrator at the top edge.

### Gaps
- No source measured whether per-item character reactions on hover improve or hurt scanning speed in portfolios. The two-speed timings above are inference.
- I found no public example of a web character handing a DOM card to the user. The idea is synthesized from View Transitions plus the plate compositing in the earlier notes.

---

## 4. Layering the character with large typography and cards, readably

### Takeaway
The proven readable patterns are: real HTML text drives or sits over the 3D (Khaby Lame, Ronin161, Giulio's in-scene `TextScene`); one signature character-versus-letter gag on the logo or heading (Pixar's Luxo Jr. squashing the "I"); and cards that pass in front of the figure with a subtle physical response on him (6G reflections at 0.04 strength). Readability comes from keeping text as the top layer for anything that must be read and using occlusion only on display-size words.

### Cited Findings
- Pixar's own logo: since Toy Story (1995), Luxo Jr. hops onto the "I" in "PIXAR" and flattens it. It is a once-per-viewing gag where the character interacts with brand letterforms. — [Wikipedia: Luxo Jr. (character)](https://en.wikipedia.org/wiki/Luxo_Jr._(character))
- ICON x Khaby Lame (Rocani Studio, 31 Jan 2023): each text module reads the headline tag's content, font family, font size and line height from the HTML and applies them to 3D text in Three.js. The 3D type stays responsive because it follows the HTML layout, and the bold headlines rotate with scroll. Video of the real person runs as WebGL textures and plays or pauses with viewport visibility. — [Awwwards case study: ICON x Khaby Lame](https://www.awwwards.com/icon-x-khaby-lame-an-interactive-editorial.html)
- They Call Me Giulio places text inside the 3D scene instead of over a dark panel. Each section's `TextScene` renders 2D text and buttons, a low-res "watercolor brush" texture of mouse history distorts the text UVs, and a subtle noise blends type with the background. — [Codrops: They Call Me Giulio](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/)
- Ronin161 keeps HTML text beneath its WebGL text for accessibility. — [Codrops: Ronin161](https://tympanus.net/codrops/?p=75663)
- 6G Studio: cards passing in front of the avatar reflect faintly on him (strength 0.04, visible only as a card passes), and the DOM UI stays above the WebGL scene. — [Codrops: 6G Studio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- Santamaria's contact menu is a full-screen 2D overlay drawn in normalized device coordinates, "of the site but outside the 3D space". Interface chrome is kept outside the world. — [Codrops: More Than a Portfolio](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/)
- Persona 5 keeps text legible on very busy layouts by restricting colour (no sub-colours besides HP/MP) and using central lines to direct the eye. — [Siliconera](https://www.siliconera.com/what-makes-the-ui-and-menus-in-persona-games-so-good/)
- Awwwards inspiration elements pair 3D characters with big type (for example "Joyful site with 3D characters and typography with personality", "Interactive type robot"), but the listings carry tags only, not documented behaviour. — [Awwwards: joyful site with 3D characters and typography](https://www.awwwards.com/inspiration/joyful-site-with-3d-characters-and-typography-with-personality); [Awwwards: interactive type robot](https://www.awwwards.com/inspiration/interactive-type-robot)

### Inferences
- **Stack order for this section** (front to back): readable copy and controls (DOM) > character "hand/forearm" plate (only when a gesture overlaps a card edge) > cards and shelf glass > character body plate > diorama canvas and stage backdrop. The heading "Selected work" can break the rule once: a duplicate of one or two display letters masked in front of his arm (Luxo Jr. style), while the real `<h2>` stays live text for screen readers and selection.
- **Display type only.** Occlusion and lean-on interplay should touch only the h2 and the stage titles (display sizes). The lede, chapter captions, catalogue rows and buttons should never be overlapped, which keeps recruiter scanning intact.
- **Cards passing in front.** In the catalogue (plain, fast to scan), use the 6G idea only passively: a faint shadow or reflected colour on him when a large card slides past during scroll, with no reaction animation. It adds physicality without adding wait.
- **The h2-driven approach** (Khaby Lame) is worth copying: read the heading's computed font metrics so any 3D or plate-aligned letters line up exactly at every breakpoint.

### Gaps
- No source quantifies readability (contrast or overlap limits) for characters overlapping headings. WCAG contrast still applies to any text drawn over character plates.
- Awwwards inspiration listings for character-plus-typography sites give tags only. Without visiting each live site I could not document their exact layering behaviour.

---

## 5. Premium versus gimmicky: frequency, timing, and keeping recruiter scanning fast

### Takeaway
Reviewers scan fast (most recruiters spend 3 minutes or less on a portfolio, and relevance of the case study matters most), and NN/g's rule is that the more often a motion is seen, the shorter and subtler it must be. Premium character work in this context means one clear role (docent), a few authored and posed moments tied to real content, user-paced (scroll-scrubbed) set pieces, and nothing that delays access to the work. Gimmicky means constant reactions, forced waits, and spectacle unrelated to the project.

### Cited Findings
- 80% of design recruiters in one survey say they spend 3 minutes or less on a portfolio. — [UX Collective: how recruiters look at your portfolio](https://uxdesign.cc/ever-wonder-how-recruiters-look-at-your-design-portfolio-cc8dd1ecb698)
- ADPList hiring-manager survey material (surfaced via search snippets, not opened in full): 65% of 100+ reviewers spend under four minutes on a first pass. 89% say a relevant case study is the most important element. Top red flags are very low visual quality (55%), confusing navigation (48%), obvious AI overuse (43%) and overly long or dense content (42%). — [ADPList blog](https://adplist.org/blog/what-is-a-hiring-manager-looking-for-in-a-design-portfolio); [ADPList Substack: "Only 30 seconds to reject your portfolio?"](https://adplist.substack.com/p/only-30-seconds-to-reject-your-portfolio)
- TheLadders' eye-tracking study found that recruiters spend about 6 seconds on an initial résumé review. It is about résumés, not portfolios, so treat it only as an analogy for the first-glance window. — [TheLadders eye-tracking study (PDF)](https://www.bu.edu/com/files/2018/10/TheLadders-EyeTracking-StudyC2.pdf)
- NN/g: "the more frequent the animation, the more subtle and shorter you'll want it to be". Motion is most often appropriate as subtle feedback for microinteractions rather than to delight or entertain, and "just because you can implement an animation, it doesn't mean that you should." — [NN/g: animation duration](https://www.nngroup.com/articles/animation-duration/); [NN/g: animation purpose](https://www.nngroup.com/articles/animation-purpose-ux/); [NN/g: animation usability](https://www.nngroup.com/articles/animation-usability/)
- School of Motion: each interaction should help visitors "navigate, understand, or enjoy the work", should not make them wait, and a character should be "secondary to the work". — [School of Motion](https://schoolofmotion.com/blog/5-rive-interactions-you-can-add-to-a-portfolio-site)
- Giulio's principle is that every animation serves the story, not decoration. — [Codrops: They Call Me Giulio](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/)
- 6G Studio retuned its scroll-driven cloth from a jiggle to "a slow swell" (about one wave every two seconds) and kept hands and feet still. The premium version was the calmer one. — [Codrops: 6G Studio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- Removing on-stage walk-ons and walk-offs shortened Apple's keynotes, a time saving explicitly noted by reviewers (search-snippet attribution). — [AppleInsider](https://appleinsider.com/articles/20/06/24/apples-exceptional-wwdc-2020-keynote-should-be-a-model-for-future-shows)
- Persona's acclaimed menus are expensive ("a whole separate program", "It takes a lot of time"). Per-item authored character moments cost real production effort. — [PC Gamer](https://www.pcgamer.com/games/rpg/persona-series-director-says-atluss-flashy-menus-are-actually-really-annoying-to-design)
- An exhibition tour with too little personality reads as "dry and clinical" (Edge on Welcome Tour). — [Edge UK via Magzter](https://www.magzter.com/ja/stories/puzzle-gaming/Edge-UK/NINTENDO-SWITCH-2-WELCOME-TOUR)
- Santamaria's site keeps audio user-controlled (never autoplays) and unifies touch, mouse and trackpad input. — [Codrops: More Than a Portfolio](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/)

### Inferences
- **Frequency budget for the Work section** (design inference built on NN/g's rule):
  - Once per session: threshold greeting at the heading; each stage's "set down and lift cloche" (scroll-scrubbed, so it costs no wall-clock time if the user scrolls fast).
  - Once per item per session: per-project gesture on the shelf (after the first time, only the gaze turn).
  - Always: gaze and head turn toward the focused item (≤150 ms to start, interruptible).
  - Never: idle fidgets that pull the eye while the user reads the catalogue. In the catalogue he is seated or reading, effectively off.
- **Premium markers:** posed, readable silhouettes (Persona), physically motivated transitions (Apple), one role (docent), calm continuous motion (6G's slow swell), and the character yielding the frame to the work. **Gimmick markers:** reactions to every pixel of pointer movement, animations that block clicks, jokes unrelated to the project, and a character that stays centre stage while the diorama plays.
- **Recruiter path stays untouched:** the "Skip to the list of all 13" link, the catalogue and the detail overlay must work instantly with the character absent, paused or reduced-motion. The character only decorates paths that already work.
- **Reduced motion and mobile:** swap all clips for single authored stills (the pose at the key frame), keep the gaze turn as a crossfade between two stills or drop it, and never autoplay sound.

### Gaps
- The portfolio-review time figures are self-reported surveys and opinion pieces. The ADPList percentages were seen in search snippets only. No controlled study of reviewer behaviour on animated or character-led portfolios was found.
- No source measures whether a character improves recall or callback rates for developer portfolios.

---

## 6. Catalogue of interaction concepts for this Work section, and shortlist

### Takeaway
The concepts below put the character in the role of docent/curator of an exhibition that already exists (stages, shelf, catalogue, detail overlay), using scale play (the builder leaning over his models), per-project props (no CV boxes), physical transitions (Apple and Mario 64), and a strict frequency budget. The shortlist is C1 Threshold docent, C2 Builder leans over the stage, C3 Set down and lift the cloche, C4 Shelf curator (gaze plus per-project gesture), C5 Step through into the case study, C6 Costume or prop per stage, C7 Quiet seat by the catalogue, and C8 (optional) the tiny self inside a diorama.

### Cited Findings
- Exhibition structure on this site: three `tier: 'stage'` dioramas (Retail Analytics Platform, ConstructSafe, FinMind), a "collection" shelf of ten "small model under glass" tiles that turn on pointer rest, a plain catalogue, a "Skip to the list of all 13" link, and a project-detail overlay. — local repo: `index.html` lines 162–189, 284; `src/data/projects.js` lines 12–13, 36, 143, 238
- Reference set used across the concepts: [6G Studio](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/), [They Call Me Giulio](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/), [Ronin161](https://tympanus.net/codrops/?p=75663), [Joseph Santamaria](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/), [Aurélien Vigne](https://tympanus.net/codrops/2025/05/20/behind-the-curtain-building-aurels-grand-theater-from-design-to-code/), [Apple keynote transitions](https://9to5mac.com/2023/06/21/apple-keynote-videos-transitions-and-editing/), [The Science Behind Pixar](https://www.storybench.org/how-a-museum-unveiled-pixars-creative-process-to-teach-the-art-and-science-of-digital-storytelling/), [Welcome Tour](https://gamingbolt.com/nintendo-switch-2-welcome-tour-everything-you-need-to-know), [Captain Toad](https://en.wikipedia.org/wiki/Captain_Toad:_Treasure_Tracker), [Mario 64 paintings](https://www.gamesradar.com/nintendos-most-famous-castle-mario), [Persona 5 menus](https://www.siliconera.com/what-makes-the-ui-and-menus-in-persona-games-so-good/), [Laika sets](https://geekdad.com/2016/08/making-kubo-laika-stop-motion-animation/), [Luxo Jr. logo](https://en.wikipedia.org/wiki/Luxo_Jr._(character)), [ICON x Khaby Lame](https://www.awwwards.com/icon-x-khaby-lame-an-interactive-editorial.html), [NN/g animation duration](https://www.nngroup.com/articles/animation-duration/), [School of Motion](https://schoolofmotion.com/blog/5-rive-interactions-you-can-add-to-a-portfolio-site).

### Inferences

#### Catalogue (C1–C12)

**C1. Threshold docent (heading interplay plus an "after you" gesture)**
- References: [Luxo Jr. and the "I"](https://en.wikipedia.org/wiki/Luxo_Jr._(character)); [ICON x Khaby Lame, HTML-driven 3D type](https://www.awwwards.com/icon-x-khaby-lame-an-interactive-editorial.html); [Science Behind Pixar, explain then try](https://www.bu.edu/articles/2015/the-science-behind-pixar-museum-of-science-boston/); [Giulio, curious head lift on hover](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/).
- Character: as "Selected work" scrolls in, he is half-hidden behind the big "W" (or leaning an elbow on the "S"), then gives one open-palm "after you" gesture toward the first stage and steps out of frame in its direction.
- UI response: the eyebrow "I Work · 13 projects", h2 and lede are visible immediately (no wait). The skip-link gets a subtle highlight as his gesture lands, since it is the fast path for recruiters.
- Why it fits: a docent opening an exhibition, the classic Pixar "character meets the wordmark" beat, done once.
- Layering: the h2 stays live DOM text. A masked duplicate of one letter sits in front of his arm, and his body plate is behind the h2.
- Mobile: a single authored still (leaning on the heading) above the h2, with no walk-off.
- Risks: reads as a gag if repeated, so once per session. Occluding letters can hurt legibility, so touch display letters only.

**C2. The builder leans over the stage (scale play plus chapter gaze)**
- References: [Laika sets at 42 in. so animators can reach in](https://geekdad.com/2016/08/making-kubo-laika-stop-motion-animation/); [Captain Toad, diorama viewed from outside](https://en.wikipedia.org/wiki/Captain_Toad:_Treasure_Tracker); [tilt-shift "model you lean in on"](https://codepen.io/ndne/pen/RNKBqxJ); [Apple presenter hand-off](https://9to5mac.com/2023/06/21/apple-keynote-videos-transitions-and-editing/).
- Character: at full (giant) scale behind and to one side of the staged diorama, forearms resting on the stage lip, peering in. As the visitor steps through chapters (for Retail: camera roles → coverage → line counting → zones/dwell → heatmap…), the live three.js face turns eyes and head to the chapter's location in the miniature, with an occasional tiny nod when a chapter completes.
- UI response: the chapter rail and captions drive his gaze target; he never drives the UI. The diorama gets tilt-shift blur outside the active area.
- Why it fits: "I built this model" literally, and the explaining-systems context matches the museum explainer format. It draws attention to the right spot without any detection boxes.
- Layering: diorama canvas in front of his torso, his hands and forearm plate in front of the stage lip, chapter captions (DOM) above everything.
- Mobile: crop to head and hands peeking over the top edge of the stage, with gaze still driven by the active chapter. On low-power devices, use a still with eyes baked toward the centre.
- Risks: he may cover diorama content (keep him outside the stage's safe area). Light mismatch between the Cycles plate and the live WebGPU scene. Uncanny scale if the shoppers are too large, so keep a strong size ratio (about 1:20 or more).

**C3. Set it down, lift the cloche (stage transition)**
- References: [shelf "model under glass" language (repo)]; [Astro's Playroom, hardware as showcase worlds](https://www.cgmagonline.com/interviews/the-team-behind-the-astros-playroom); [Apple, physically motivated transitions](https://vimeo.com/926341788); [6G, calm motion over jiggle](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/).
- Character: carries the next stage's diorama in under a glass dome, sets it down, lifts the dome off, and the miniature "boots" (lights come on, shoppers start walking, the site's hoist starts moving).
- UI response: the stage title and chapter rail fade in as the dome clears. The whole beat is scroll-scrubbed (the user's scroll is the playhead), so fast scrollers skip it.
- Why it fits: it ties the three stages into one exhibition narrative and echoes the shelf's glass-dome motif.
- Layering: dome and hands plate in front of the diorama canvas, his body behind it. The DOM title appears only after the dome passes the title area.
- Mobile: drop the carry-in. A 0.6 s dome lift on the diorama itself with no character, or a still of him holding the dome above.
- Risks: done three times it becomes repetitive, so vary the carry for each stage (carry, slide in, unveil a cloth) or do the full beat only on stage 1. Pre-rendered frame sequences are heavy, so stream per stage.

**C4. Shelf curator: gaze plus per-project gesture or prop**
- References: [character-select hover idle](https://forums.unrealengine.com/t/fighting-game-how-to-create-a-character-selection-screen/597260); [Persona 5 per-option poses](https://www.siliconera.com/what-makes-the-ui-and-menus-in-persona-games-so-good/); [Ronin161, 7 posed states](https://tympanus.net/codrops/?p=75663); [Rive Pip, nine hover layers](https://contra.com/p/vsmWEo2r-pip-interactive-rive-character-for-apps); [School of Motion, quick and reversible hovers](https://schoolofmotion.com/blog/5-rive-interactions-you-can-add-to-a-portfolio-site).
- Character: stands at the end of the shelf like a gallery attendant. Hover or focus on a model makes the live face look at it immediately. After about 300 ms of dwell, a short authored gesture plays (AirDraw: draws a stroke in the air; Mars Lander: flat-hand landing; AthleteVision: stopwatch click; Courier: parcel under arm; NeerNaadi: palm out for rain; ADRAF: lifts and lowers a mask; Attendance: "present" hand raise; KPS Clean-O: spray bottle; ObserveX: checks a door; Indoor Tracking: unfolds a small floor plan; Claims Workbench: stamps a form).
- UI response: the model under glass keeps its existing turn. The project's name and kind tag brighten in sync with the gesture's key pose.
- Why it fits: content-specific and fast, and recruiters still read the tile first.
- Layering: he stands in a bay at the shelf's end, with the shelf's front glass edge in front of his legs, so he is "in the room" behind the cases. Gesture clips are upper-body only.
- Mobile: no hover. When a tile snaps to centre in a horizontal scroller, show the gesture's key pose as a still (or a 1 s clip if data-saver is off).
- Risks: 10–13 bespoke clips is a big production budget (Persona's director calls this work time-consuming). Use one base idle plus short additive upper-body clips at small resolution. Debounce so a fast sweep across the shelf triggers only the gaze. Play each gesture once per session.

**C5. Step through into the case study ("walk into a project")**
- References: [Mario 64, jump into the painting](https://mariowiki.com/Painting); [Apple, through the floor or lens](https://9to5mac.com/2023/06/21/apple-keynote-videos-transitions-and-editing/); [Santamaria, project "emerges" and sound muffles like an adjacent room](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/); [Giulio, camera glides, world dissolves](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/).
- Character: on "Open" from a stage or a shelf model, he takes one step toward it and gestures "in", and the camera pushes through the diorama's doorway or window (stage) or through the glass dome (shelf) into the detail overlay. Inside the overlay he is absent, or appears once as a small figure at the header edge.
- UI response: a View Transition morphs the tile or diorama frame into the overlay header. Overlay content is interactive within about 300 ms whether or not the character clip finished.
- Why it fits: "opening" a project becomes physical without slowing anyone down.
- Layering: during the transition the character plate sits behind the morphing frame, and the frame passes in front of him.
- Mobile: frame morph only, no character step.
- Risks: input latency if the clip gates the overlay (it must not). Motion sickness from camera pushes, so honour reduced motion with a crossfade.

**C6. Costume or prop per stage (role change, not boxes)**
- References: [Persona 5 authored poses per menu](https://www.siliconera.com/what-makes-the-ui-and-menus-in-persona-games-so-good/); [Apple filming presenters in context-matched Apple Store locations](https://appleosophy.com/2025/09/13/here-are-all-the-apple-store-locations-filmed-at-apples-awe-dropping-event/).
- Character: at the ConstructSafe stage he wears a hard hat and hi-vis vest. At Retail he holds a long till receipt or a shopping basket. At FinMind he holds a calculator or a ledger.
- UI response: none. This is pure context.
- Why it fits: tells you the domain at a glance and signals "I've been on that site".
- Layering: same as C2.
- Mobile: the same still per stage.
- Risks: costume changes need re-renders of the stage clips (budget). Keep it to props if the rig cannot swap clothing cheaply.

**C7. Quiet seat by the catalogue (restraint mode)**
- References: [NN/g, frequent means subtler and shorter](https://www.nngroup.com/articles/animation-duration/); [School of Motion, secondary to the work](https://schoolofmotion.com/blog/5-rive-interactions-you-can-add-to-a-portfolio-site); [UX Collective, recruiters ≤3 min](https://uxdesign.cc/ever-wonder-how-recruiters-look-at-your-design-portfolio-cc8dd1ecb698).
- Character: sits on the edge of the catalogue header reading a printout (his own catalogue), with a breathing idle only. When the visitor reaches the end of the list he looks up once and nods toward the next section.
- UI response: none during scanning. The catalogue stays plain and fast.
- Why it fits: shows judgement. The most premium thing a character can do at the scan-heavy part of the page is get out of the way.
- Layering: behind the catalogue heading's right side, never overlapping rows.
- Mobile: hidden, or a small still in the header.
- Risks: almost none. It is the guard rail for the whole system.

**C8. The tiny self inside the diorama (Easter egg, reversed scale)**
- References: [Welcome Tour, tiny avatar on giant console](https://gamingbolt.com/nintendo-switch-2-welcome-tour-everything-you-need-to-know); [Astro inside the PS5](https://primagames.com/news/astros-playroom-composer-talks-about-making-im-your-gpu).
- Character: a low-poly miniature of the owner walks among the shoppers in the retail diorama (or in the site office at ConstructSafe) and waves once if the user lingers on a chapter for about 8 s. The giant version (C2) does a double-take.
- UI response: none, or an optional caption ("that's me on site").
- Why it fits: a playful scale gag that rewards attention and does not compete with the work.
- Layering: inside the WebGPU diorama scene.
- Mobile: same, since it costs one extra skinned mesh.
- Risks: likeness at tiny scale. Keep it silhouette-faithful (hair, glasses or clothing colour) rather than detailed.

**C9. Orbiting deck (6G helix): not recommended here**
- References: [6G Studio helix and card reflections](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/).
- Why it is on the list: it is the best-known avatar-plus-work layout of 2026.
- Why not for this section: it turns the catalogue into a spectacle and fights fast scanning. Borrow only the passive reflection or shadow of cards on him (C7 or C2), not the helix.

**C10. Spotlight hand-off (stage lighting follows the active project)**
- References: [Giulio, spotlight on About](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/); [Aurélien Vigne, works as "performances"](https://tympanus.net/codrops/2025/05/20/behind-the-curtain-building-aurels-grand-theater-from-design-to-code/).
- Character: as a stage becomes active, the page "house lights" dim slightly and a soft spot lands on the diorama. He steps back half a pace into shadow.
- UI response: background luminance drop of a few percent with text contrast maintained.
- Why it fits: theatre and exhibition grammar, with the work as hero.
- Mobile: lighting change only.
- Risks: dark-mode contrast. It may be redundant with C2, so treat it as a lighting layer under C2 rather than a separate concept.

**C11. Notebook narrator inside the case study (optional)**
- References: [Science Behind Pixar, staff explain each stage](https://www.storybench.org/how-a-museum-unveiled-pixars-creative-process-to-teach-the-art-and-science-of-digital-storytelling/); site voice ("I measure before I optimise, and I write down what didn't work", repo `index.html` About bio).
- Character: in the detail overlay, a small inset of him flipping a field notebook to the "what didn't work" page when the reader reaches that section.
- Risks: crowds dense case-study text. Only worth it if the overlay has a natural margin.

**C12. Scroll-scrubbed walk between stages**
- References: [Santamaria, walk forward/back states crossfaded to snap-scroll beats](https://tympanus.net/codrops/2026/04/28/more-than-a-portfolio-building-a-scroll-driven-3d-world-with-something-to-say/).
- Character: walks from stage 1 to stage 2 as the user scrolls, using forward and backward walk clips that follow scroll direction.
- Risks: pre-rendered walk cycles across the full page height are heavy and draw the eye during reading. Prefer C3's set-down beat at each stage, which has a defined start and end.

#### Shortlist (strongest 5–8 for this Work section)

1. **C2 The builder leans over the stage**: the signature scale-play image and the main way he "explains systems", by looking where each chapter happens in the model. Uses the live three.js face, so it is cheap per interaction.
2. **C4 Shelf curator (gaze immediately, authored gesture on dwell, once per item)**: the per-project, content-specific layer, with a domain prop or gesture for each of the ten models.
3. **C3 Set down and lift the cloche (scroll-scrubbed)**: links the three stages and the glass-case shelf into one exhibition story without making anyone wait.
4. **C5 Step through into the case study**: a physical "open" with the overlay never gated by the clip.
5. **C1 Threshold docent with one letter interplay**: the section's Luxo Jr. moment, once per session, pointing at the skip link for the fast path.
6. **C7 Quiet seat by the catalogue**: deliberate restraint where recruiters scan.
7. **C6 Prop or costume per stage** (fold into C2 if the budget is tight): the hard hat at ConstructSafe is the clearest single "context" cue on the page.
8. **C8 Tiny self in the retail diorama** (optional Easter egg): reversed scale, rewards lingering.

Cross-cutting rules for the shortlist: everything works with the character absent. Gaze reactions are always on, gestures play once per item, and set pieces are scroll-scrubbed and once per session. Reduced motion and phones get authored stills. No detection boxes or tracking overlays. DOM text stays on top for anything that must be read.

### Gaps
- No live example combines all of these (full-size presenter, miniature 3D dioramas, per-project gestures). The shortlist is a synthesis, so its effect on recruiter time-to-project should be tested (for example by timing a few people from page load to opening a case study, with and without the character).
- Production cost per gesture clip (Cycles render time at the needed resolution, file size of alpha sequences) was not researched here. Ronin161's numbers (head 2.9 MB, textures 1.39 MB after optimisation) are the only concrete per-pose budget found.
- I could not verify how the live sites listed (6g-studio.com, theycallmegiulio.com, joseph-san.com) behave on phones, because their case studies say little about mobile.
