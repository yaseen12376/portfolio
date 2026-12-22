# Section-contextual character interactions: About, Toolkit, Experience

Scope: interaction ideas for a Pixar-style 3D character of the owner, present in the page itself in the About, Toolkit (skills) and Experience (timeline) sections of an AI/CV engineer's portfolio. He is built from Blender Cycles pre-rendered clips with alpha plus a live three.js WebGPU face. Hard constraint from the owner: **no computer-vision detection-box styling outside the hero** (no bounding boxes, labels-on-boxes, confidence scores or HUD brackets). This supersedes the earlier "make him detect the hovered card (box + label)" idea in `research_notes/Character present UI revamp/interaction_patterns.md`.

Research notes: researched 2026-12-12. Game UI Database (gameuidatabase.com) returned HTTP 403 and could not be used. Robby Leonardi's live résumé returned an expired TLS certificate. Several game references therefore rely on fan wikis and press coverage, as flagged below.

---

## Q1. About / personal story: how do premium sites and media use a character to say "who I am", and what should he do around the heading, the facts list and the proof grid?

### Takeaway
The strongest "who I am" precedents are short, authored introductions rather than long performances. Examples: a freeze-frame title card (Borderlands), a character interacting with the brand's own typography (Pixar's Luxo Jr. on the "I"), and a page element that reacts physically to him (6G Studio's About glass that cracks and text that wraps around him). For proof metrics, Duolingo's own process found that "Duo holding the number" was too weak. They switched to a transformation that treats a milestone like a power-up. This argues for one energetic, once-only moment on a single hero metric, with glances and leans for the rest.

### Cited Findings
**Character × typography (heading interplay)**
- Luxo Jr. is Pixar's primary mascot. In the logo the lamp hops in and jumps on the "I" in PIXAR until the letter flattens, echoing the ball flattened in the 1986 short — [Wikipedia: Luxo Jr. (character)](https://en.wikipedia.org/wiki/Luxo_Jr._(character)); [Computer History Museum: Pixar's Luxo Jr.](https://computerhistory.org/blog/pixars-luxo-jr/)
- The logo gag varies per film; in WALL-E the robot changes Luxo Jr.'s light bulb instead. The typographic beat is reused but re-staged in context — [Wikipedia: Luxo Jr. (character)](https://en.wikipedia.org/wiki/Luxo_Jr._(character))

**Character introductions (title cards)**
- Borderlands is known for its "slightly overblown freeze-frame subtitle for each character as they get introduced" — [GamesRadar: silliest video game intros](https://www.gamesradar.com/silliest-video-game-intros); the device is catalogued as a general film/TV/game trope — [TV Tropes: Freeze Frame Introduction](https://tvtropes.org/pmwiki/pmwiki.php/Main/FreezeFrameIntroduction); see also the series' title design — [Art of the Title: Borderlands](https://www.artofthetitle.com/title/borderlands)
- Gearbox: Borderlands title cards were always "cool, upbeat, or funny". The character Angel at first got no card because the tone didn't fit, and one was added later. The card's tone has to match the character's moment — [Gearbox: Inside the Box, Introducing Angel](https://www.gearboxsoftware.com/?p=10226) (seen in search results; page not fetched)

**Portfolio "About" sections with a self-avatar or physical text**
- 6G Studio About page: the avatar is rendered as glass and the text flows around a coarse two-oval shape approximating him, not his exact outline. Each click advances the glass through crack stages to pieces, then he reassembles whole. Author: "I wanted the glass to crack as part of the page, not as an easter egg." — [Codrops, 2026-12-04](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/); live: [6g-studio.com](https://6g-studio.com/)
- 6G: cards passing in front of the avatar reflect faintly on him (reflection strength set low so it only shows when a card passes). Layering is signalled by light, not only by z-order — [Codrops](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- ULTRAGRID: a 3D desk where each object maps to a page (photo frame to About, monitor to Work). A prospect's feedback that shaped it: "Make your website more about you as a person so it's easy to get to know the person that we're dealing with." Also: "depth carries more emotion than a flat image ever could." — [Codrops: A Desk That Speaks Before I Do](https://tympanus.net/codrops/?p=123114); live: [ultragrid.studio](https://ultragrid.studio/)
- Stas Bondar '25: the About text is split with GSAP SplitText. Each character gets a Matter.js body and falls and collides when a ScrollTrigger fires (375% on desktop, 300% otherwise). Visitors can push the letters with scroll momentum, and "Creative Developer" is highlighted in a different colour. Awards and achievements sit on an interactive 3D cube. No reduced-motion handling is described — [Codrops, 2025-03-25](https://tympanus.net/codrops/2025/03/25/stas-bondar-25-the-code-techniques-behind-a-next-level-portfolio/); live: [stabondar.com](https://stabondar.com/)
- Giulio's portfolio treats the rigged self-avatar as "an important part of my personal brand" (glb clips via AnimationMixer) — [Codrops, 2026-04-14](https://tympanus.net/codrops/2026/04/14/they-call-me-giulio-the-making-of-a-cinematic-cyberpunk-portfolio/)

**Character × numbers (proof metrics)**
- Duolingo streak milestones: the original design had Duo holding number-shaped balloons (50, 100, 365). The team found it "Cute, but not quite celebratory enough, energy-wise" and replaced it with Duo transforming into a phoenix, treating milestones like video-game "power ups". It plays only on milestone days (1 week, 1 month, 100 days, 1 year+). "Timing is everything in animation": they ran several rough-animation passes before refining rhythm — [Duolingo blog: streak milestone design](https://blog.duolingo.com/streak-milestone-design-animation)
- Duolingo Year in Review: stats were brainstormed, then only the "most compelling" technically feasible ones were featured, condensed onto a shareable card that has to work across screen sizes and languages — [Duolingo blog: Year in Review behind the scenes](https://blog.duolingo.com/year-in-review-behind-the-scenes)

**Live face / expression systems**
- Duolingo built Rive state machines with general-pose states plus separate mouth-shape states, triggered by audio timing data — [Duolingo: World character visemes](https://blog.duolingo.com/world-character-visemes)
- Lily (Video Call): the state machine drives mouth, expressions and camera moves. "Instead of pre-baking every reaction" it blends animations in real time — [Rive blog: Lily](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)
- Duolingo places characters "in places where learners spent most of their time", with unique per-character reactions to correct answers — [Duolingo: Building character](https://blog.duolingo.com/building-character/)

### Inferences
**Catalogue: About (A1–A8)**

**A1. Title-card introduction ("freeze-frame hello")**
- Refs: [GamesRadar](https://www.gamesradar.com/silliest-video-game-intros), [TV Tropes](https://tvtropes.org/pmwiki/pmwiki.php/Main/FreezeFrameIntroduction), [Gearbox](https://www.gearboxsoftware.com/?p=10226)
- What he does: when About first enters (once per session), a 1.2–1.8 s pre-rendered clip of a signature personal gesture plays, such as pushing glasses up, a two-finger salute, or turning from his desk. It ends in a held pose.
- How the UI responds: a small caption appears beside the pose, set in the site's display type (e.g. "Yaseen — AI & computer vision engineer, builds end to end"). The facts list fades in after the hold.
- Why it fits: About is the character's introduction. The title card is the canonical "meet this person" device in games and film.
- Layering: the caption sits *behind* his raised arm or shoulder (DOM text under an alpha-matted "front" clip layer), so the card feels pinned into his space. The H2 stays above everything.
- Mobile: the held pose as a still image plus the caption stacked above the facts. No clip needed.
- Risks: reads as gimmicky if repeated (play once and keep the held pose afterwards); tone has to match (Gearbox's lesson); the caption must not duplicate the H2.

**A2. Luxo-style heading interplay ("the whole system")**
- Refs: [Luxo Jr.](https://en.wikipedia.org/wiki/Luxo_Jr._(character)), [CHM](https://computerhistory.org/blog/pixars-luxo-jr/)
- What he does: he interacts with *one* word of "I build the whole system, not just the model." Options: (a) he slides the word "model" a few px aside with one hand to make room for "whole system"; (b) he leans an elbow on "whole"; (c) he steps out from behind "system", peeking.
- How the UI responds: the word nudges, squashes 2–4% and settles (DOM transform only). The rest of the heading never moves.
- Why it fits: the heading is his thesis, and physically "handling" the key word demonstrates it without new copy.
- Layering: split the H2 into spans with z-index above or below the character canvas, giving a word-level sandwich (one word in front of his hand, the next behind his body).
- Mobile: the heading wraps differently, so anchor to a word-span bounding rect at runtime, or fall back to (c), a peek from behind the heading block.
- Risks: obscuring heading text (never cover more than a fraction of one word, and always return to the rest state); text must stay real, selectable DOM (no baked text in clips); per-breakpoint alignment work.

**A3. Lean on the proof grid (glance, not perform)**
- Refs: [6G reflections and layering](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/), [Duolingo placement principle](https://blog.duolingo.com/building-character/)
- What he does: idle pose with a forearm resting on the top edge of one proof card (or sitting on the grid's corner). When a metric card is hovered or focused, the live face turns eyes and head toward it with a small nod.
- How the UI responds: the hovered card lifts 2–4 px with a soft shadow, and its number does a short count-up on first view only.
- Why it fits: proof is where recruiters linger, and a glance directs attention to evidence without hiding it.
- Layering: forearm *in front* of the card's top border, torso *behind* the grid plane; card shadows fall on him (a faint DOM shadow or a matching tint in the clip).
- Mobile: the grid becomes 2 columns; he sits above the grid's top-right corner with a glance-only response, triggered by scroll-into-view because there is no hover.
- Risks: numbers must be readable with no interaction; the arm must not cover digits; count-ups must not delay reading (≤600 ms, once).

**A4. "Power-up" the hero metric (one energetic moment)**
- Refs: [Duolingo phoenix vs. balloons](https://blog.duolingo.com/streak-milestone-design-animation)
- What he does: for the single best metric (e.g. accuracy gain or deployment scale), he pushes the card into place or "plugs it in" to the grid with a satisfying beat. The card snaps and the grid settles with a micro-bump.
- Why it fits: Duolingo found that simply holding a number lacked energy. A transformation or "power-up" beat reads as celebration.
- Layering: hands in front of the card and body behind the neighbouring cards.
- Mobile: skip the action and show a static "proud" pose next to the card.
- Risks: a trophy cliché; doing it on more than one card dilutes it.

**A5. Behind-the-scenes reveal (his own pipeline)**
- Refs: [6G staged click states](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/), [ULTRAGRID "depth carries emotion"](https://tympanus.net/codrops/?p=123114)
- What he does: an opt-in toggle or long-hover on him ("how he's made") steps him through render stages: clay → base colour → final Cycles lighting → live face. Then he snaps back.
- How the UI responds: a one-line caption per stage ("Blender Cycles", "three.js WebGPU face").
- Why it fits: "I build the whole system, not just the model" is shown with the character itself as the system he built.
- Layering: in place, with the same footprint.
- Mobile: a tap cycles stages. Reduced motion: crossfade stills.
- Risks: wireframe or HUD overlays can drift into the forbidden "CV detection" look, so use shading passes, not boxes or labels; it is an easter egg, so keep it opt-in.

**A6. Facts list as conversation (live face)**
- Refs: [Duolingo visemes](https://blog.duolingo.com/world-character-visemes), [Rive Lily](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)
- What he does: as each fact row enters the viewport, the live face glances down the list (eyes lead, head follows) and gives a micro-expression per fact (e.g. a raised brow on the location fact).
- Why it fits: it feels like him telling you, at low cost.
- Layering: the face stays in its body clip, and the facts list sits beside him, never overlapped.
- Mobile: disable per-row glances and keep one glance at section entry.
- Risks: uncanny if overdone; no lip-sync without audio.

**A7. Text wraps around him**
- Refs: [6G About](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- What he does: stands or sits *inside* the About paragraph column, and the paragraph flows around a coarse shape (CSS `shape-outside` with two ellipses).
- Why it fits: he is "in" his own story.
- Mobile: disable the wrap and place him above the text.
- Risks: ragged text measure hurts readability; re-measure only on resize (6G re-measures at 5 Hz only in its special mode).

**A8. Personal prop moment**
- Refs: [ULTRAGRID photo frame → About](https://tympanus.net/codrops/?p=123114)
- What he does: a single object that says who he is (e.g. the camera or sensor rig he started with, or a notebook) is set down on the facts list's edge.
- Risks: prop overload, and extra modelling per prop.

**Shortlist: About**
1. **A2 Heading interplay** (once on entry, ~1 s): the most Pixar-like and directly expresses the thesis.
2. **A3 Lean on proof + glance on hover/focus**: frequent, subtle, cheap (live face), and keeps metrics scannable.
3. **A1 Title-card hello**: once per session, held pose afterwards.
4. **A4 Power-up one hero metric**: the single energetic beat in About.
5. **A5 Behind-the-scenes passes**: opt-in, and only if it can avoid any HUD or box look.

### Gaps
- No primary case study was found showing a character physically interacting with *stat cards* on a premium portfolio; A3 and A4 are synthesized from Duolingo's milestone work and 6G's layering.
- Pixar character reels, Headspace onboarding and award-winning personal portfolios with "about" avatars beyond 6G, ULTRAGRID, Giulio and Stas Bondar were not researched in depth in this pass.
- Gearbox's Angel post was seen only via search snippet (not fetched).

---

## Q2. Toolkit / skills: how can he interact with tools as props, react to filters, and still keep a skills grid scannable?

### Takeaway
Game "armory" and "perk chart" patterns map well onto skills. Hades makes the hero pick **one** weapon from a physical rack before each run. Fallout's Vault Boy gives each perk a pose that explains it at a glance. Persona's menus build identity into every screen, but the team had to fight legibility. The scannability evidence (practitioner consensus, not research) is clear: avoid skill bars and percentages, keep filter chips short, in one row, with obvious selected and reset states, and make filtering work instantly whatever the character is doing.

### Cited Findings
**Game armory / loadout / perk references**
- Hades: the weapons (Infernal Arms) are kept in the Courtyard, the last room before each escape attempt. Zagreus picks one weapon per run (no switching mid-run). There are six weapons, each with four "Aspects" changeable at run start — [Hades Wiki (Fextralife): Infernal Arms](https://hades.wiki.fextralife.com/Infernal+Arms); [Pro Game Guides: each Infernal Arm](https://progameguides.com/hades/what-does-each-infernal-arm-do-in-hades/)
- Fallout 4: each S.P.E.C.I.A.L. stat has a perk per rank 1–10, selectable in any order (not a strict tree), each illustrated by a Vault Boy pose. Pre-release coverage read the illustrations as visual hints of what each perk does (e.g. Vault Boy in a pool suggesting underwater breathing), and the chart was animated — [Fallout Wiki: Fallout 4 perks](https://fallout.fandom.com/wiki/Fallout_4_perks); [GamesRadar: perk chart explained](https://www.gamesradar.com/fallout-4-perk-chart-character-advancement); [GameRevolution: Perk Up](https://www.gamerevolution.com/?p=11880); official overview: [Bethesda: Fallout 4's character system](https://bethesda.net/en-AU/news/fallout-4's-character-system)
- Persona: director Katsura Hashino said each of a game's menus has a different layout ("a list, a grid, a dial") — [PC Gamer](https://www.pcgamer.com/games/rpg/persona-series-director-says-atluss-flashy-menus-are-actually-really-annoying-to-design); [Kotaku](https://kotaku.com/metaphor-refantazio-persona-5-menu-ui-hashino-1851667088)
- Persona 5 legibility: Hashino said the UI "was impossible to read at first", which led to extensive tweaking — [GamesRadar](https://www.gamesradar.com/games/jrpg/persona-director-and-jrpg-veteran-says-the-amazing-menus-in-metaphor-refantazio-were-really-annoying-to-make-just-as-persona-5s-were-impossible-to-read-at-first). A CEDEC 2017 talk (reported secondhand) said red was kept as the dominant accent and central lines guide the gaze — [Siliconera](https://www.siliconera.com/?p=668266). A critic says the UI was hard to parse and that Tactica's more readable font is the more accessible follow-up — [Inverse](https://inverse.com/gaming/persona-5-tactica-user-interface)
- Persona 5 combat: "the available actions circle the chosen character. This is similar to action or dialogue bubbles in manga." (Cory Dinkel) — [Siliconera: What makes Persona UI so good](https://www.siliconera.com/what-makes-the-ui-and-menus-in-persona-games-so-good/)
- Generic inventory UI: display at any time, navigate by category, and see the items in each category, while balancing how much information is on screen — [Packt: Designing an inventory interface](https://packtpub.com/en-dk/product/building-an-rpg-with-unity-2018-second-edition-9781788623469/chapter/inventory-system-6/section/designing-an-inventory-interface-ch06lvl1sec42). A typical layout is a backpack grid plus an equipment-slot column plus a hotbar — [S&box UI tutorial: inventory screen](https://kikozl1.github.io/sbox-ui-designer/tutorials/inventory-screen/)

**Portfolio precedents**
- Sidequest (Framer template): on scroll, a character walks through Hello, Skills, Work, Projects and Contact. In Skills, "each skill is a flag that climbs a pole to a level from 1 to 5". Looping animations pause off-screen and switch off for reduced-motion users. A plain résumé page "prints cleanly to PDF" — [Framer Marketplace: Sidequest](https://www.framer.com/marketplace/templates/sidequest/)
- ULTRAGRID: objects on a desk are the navigation (workbench metaphor). Hover is handled per object in Spline, and DOM buttons outside the canvas toggle scene variables — [Codrops](https://tympanus.net/codrops/?p=123114)
- Physics-driven type (Matter.js bodies per character, triggered on scroll) — [Codrops: Stas Bondar](https://tympanus.net/codrops/2025/03/25/stas-bondar-25-the-code-techniques-behind-a-next-level-portfolio/)

**Scannability of skills and filters**
- Practitioner consensus against skill bars and percentages: skill level can't be measured accurately, 80% in Figma isn't comparable to 80% in JS, low bars draw attention to weaknesses, and projects should demonstrate level instead (descriptors like "basic" or "experienced" if needed) — [DEV: Do not put skill bars on your resume](https://dev.to/tim012432/do-not-put-skill-bars-on-your-resume-lh6); [DEV: Don't use progress bars in your CV](https://dev.to/iamzoka/don-t-use-progress-bars-in-your-cv-feb); [Scrimba: web developer portfolio mistakes](https://scrimba.com/articles/web-developer-portfolio-mistakes/). A dissenting view (percentages can be honest for juniors) — [Web Designer Depot](https://webdesignerdepot.com/?p=28257). These are opinion pieces, not research.
- Filter chips: clearly show selected value(s) and an obvious way to reset; use a single row and don't stack or wrap — [eBay Playbook: filter chip](https://playbook.ebay.com/design-system/components/filter-chip). Labels short, no second line — [CMS Design System: filter chip](https://design.cms.gov/components/filter-chip). Chips removable independently — [Volvo Cars design system: chips](https://designsystem.volvocars.com/web/components/chips/usage/). Minimum recommended touch target 48×48 dp — [Android for Cars: chips](https://developer.android.com/design/ui/cars/guides/components/chips/chips)
- Feedback should begin within 0.1 s. The more frequent an animation, the subtler and shorter it should be, and ~500 ms starts to feel like a drag — [NN/g: animation usability](https://www.nngroup.com/articles/animation-usability/); [NN/g: animation duration](https://www.nngroup.com/articles/animation-duration/)

### Inferences
**Catalogue: Toolkit (T1–T8)**

**T1. Armory pick (Hades courtyard → filter chips as the rack)**
- Refs: [Hades Infernal Arms](https://hades.wiki.fextralife.com/Infernal+Arms), [Pro Game Guides](https://progameguides.com/hades/what-does-each-infernal-arm-do-in-hades/)
- What he does: stands at the end of the filter row. Picking a category plays a ≤700 ms clip of him taking that category's signature prop and holding it in an idle "ready" pose. Example props: a camera lens or sensor for Computer Vision, a GPU card for Training/Infra, a terminal-keyboard for MLOps, a notebook for Research, a phone for Edge/Mobile.
- How the UI responds: chips filter **immediately** (FLIP reorder ≤300 ms). Non-matching chips dim to ~35% rather than disappearing, so the grid keeps its shape and remains scannable.
- Why it fits: the toolkit is "what I reach for to do this job". One tool per run equals one filter at a time.
- Layering: his hand and prop overlap the active chip's edge (in front), and his body sits behind the grid's top edge.
- Mobile: the filter row becomes a horizontal scroller. He shrinks to a bust beside it and only the prop swaps (still frames, ~1 KB poses), with no full-body clip.
- Risks: a prop per category is modelling and render cost, so cap at ~5–6 categories (Hades has 6); clip latency, so preload the poses; the filter must never wait for the animation.

**T2. Perk-card poses (Vault Boy → category vignettes)**
- Refs: [Fallout Wiki perks](https://fallout.fandom.com/wiki/Fallout_4_perks), [GameRevolution](https://www.gamerevolution.com/?p=11880), [GamesRadar](https://www.gamesradar.com/fallout-4-perk-chart-character-advancement)
- What he does: each category header gets a small render of him doing that category (squinting through a lens, cradling a GPU, sketching an architecture), mostly static, with an optional 1-loop micro-move on hover.
- How the UI responds: the pose explains the category at a glance, like Vault Boy pictograms.
- Why it fits: it makes abstract categories human without adding words.
- Layering: the vignette sits inside the header row, left of the label, with chips below.
- Mobile: static stills only.
- Risks: many renders; looping vignettes become noise, so animate on hover or focus only.

**T3. Workbench / desk scene (ULTRAGRID)**
- Refs: [ULTRAGRID](https://tympanus.net/codrops/?p=123114)
- What he does: the grid is laid on a workbench surface and he works at one end. Hovering a chip makes him glance at it, and occasionally he picks the hovered tool up.
- Why it fits: it is literally a "toolkit".
- Risks: a heavy scene competing with the grid; the perspective surface distorts chips (keep chips flat DOM and only the bench edge in 3D).

**T4. Nudge and sort on filter change (physics flavour, restrained)**
- Refs: [Stas Bondar Matter.js](https://tympanus.net/codrops/2025/03/25/stas-bondar-25-the-code-techniques-behind-a-next-level-portfolio/)
- What he does: when a filter is applied, he gives the last-moving chip a small push or "toss" as the grid reflows.
- How the UI responds: chips FLIP into new positions, and one or two pass in front of or behind him (z-index swap mid-flight) to sell depth.
- Why it fits: it feels like him organising his own tools.
- Mobile: no toss; plain reorder.
- Risks: chaos and lost scan position; keep total ≤400 ms and never physics-simulate the whole grid. Reduced motion means an instant reorder.

**T5. Core loadout (RPG equipment screen / Persona's ring of actions), desktop only**
- Refs: [S&box equipment column](https://kikozl1.github.io/sbox-ui-designer/tutorials/inventory-screen/), [Siliconera on Persona actions circling the character](https://www.siliconera.com/what-makes-the-ui-and-menus-in-persona-games-so-good/)
- What he does: a hero row shows him centred with his ~6 "daily driver" tools in slots around him (equipped). The full skills grid below is the "backpack".
- Why it fits: it separates core stack from long tail, which helps scanning.
- Mobile: a linear "Daily drivers" row; no radial layout.
- Risks: radial layouts are slower to scan (Hashino's legibility lesson); keep labels horizontal and short.

**T6. Expression reactions to filter state**
- Refs: [Rive Lily blended states](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)
- What he does: on "All" he gives a small open-hands gesture; on a narrow filter, a focused nod; on an empty result (if possible), a shrug.
- Risks: noise if it fires on every click; throttle to one reaction per 2–3 s.

**T7. Flag-climb levels (Sidequest): avoid**
- Ref: [Sidequest](https://www.framer.com/marketplace/templates/sidequest/)
- What it is: skills rise to a level from 1 to 5. Charming, but it is a skill bar in costume, and it conflicts with the practitioner consensus against self-rated levels. Prefer qualitative tags such as "in production", "daily" or "research", or links to the projects that used each tool.

**T8. Hover/focus glance (live face only)**
- Refs: [NN/g frequency → subtle](https://www.nngroup.com/articles/animation-duration/)
- What he does: eyes lead and head follows toward the hovered or focused chip (keyboard focus too), within 0.1 s.
- Why it fits: the most frequent interaction should be the cheapest and subtlest.
- Mobile: glance toward the active filter only.

**Shortlist: Toolkit**
1. **T1 Armory pick tied to filters** (with instant filtering and dimmed non-matches): the signature, context-unique moment.
2. **T8 Hover/focus glance** (live face): constant low-cost presence.
3. **T2 Category pose vignettes** (static or hover-only): human, scannable category headers.
4. **T4 Nudge on reorder**: one physical touch on filter change, ≤400 ms.
5. **T5 Core loadout row** (desktop only), if the owner wants a "daily drivers" tier.

### Gaps
- Game UI Database (gameuidatabase.com) returned 403; specific screenshots of RPG inventory/equipment screens with the character model (e.g. Zelda or Persona equipment screens) could not be linked from a UI database.
- A search snippet claimed Persona 5's menus use a 3D model that spins and ends in a pose; this could not be confirmed from a fetched source, so it is not used.
- No NN/g article specifically on filter chips was found; chip guidance comes from design systems (eBay, CMS, Volvo, Android).
- No measured data on whether character reactions to filters help or hurt skill-finding speed.

---

## Q3. Experience / timeline: how do characters travel a career timeline, and what are the premium, restrained versions?

### Takeaway
The "travel" lineage runs from Robby Leonardi's 2013 platformer résumé, through Super Mario World's overworld map and Duolingo's single vertical path, to 2026 scroll-walk templates (Sidequest) and level-per-section résumé games (Samurai Greg). The research on game résumés stresses keeping them short and easy. Timeline UX guidance stresses large dates, light entries and progressive disclosure. The premium answer is therefore restraint: he lives at the *current* role and glances back at milestones, with at most one scroll-scrubbed descent along the line, never pinned or scroll-jacked.

### Cited Findings
**Character travelling a career**
- Robby Leonardi's interactive résumé (launched 10 Oct 2013): a character walks, jumps, swims and flies through screens of his qualifications and work history, in the style of a Super Mario platformer. He was a 2014 net Awards nominee for Best Online Portfolio — [Business Insider India](https://www.businessinsider.in/Need-inspiration-for-a-new-resume-This-Super-Mario-inspiredinteractive-CV-will-pump-you-up/articleshow/52397229.cms); [Creative Bloq interview](https://creativebloq.com/netmag/robby-leonardi-his-zigzagging-path-success-31410874); [Kotaku](https://kotaku.com/a-resume-thatll-get-you-any-job-in-the-mushroom-kingdo-1453403102); [The Next Web](https://thenextweb.com/news/guys-resume-style-super-mario-world-probably-best-youll-see-long-time). Live URL [rleonardi.com/interactive-resume](https://rleonardi.com/interactive-resume/) returned an expired TLS certificate on 2026-12-12. Critics: it "simply won't work" for some industries, and interactive résumés are better as side projects — [The Muse](https://www.themuse.com/advice/this-is-it-the-best-resume-weve-ever-seen); [DEV discussion](https://dev.to/_bigblind/what-do-you-think-about-interactive-resumes-1154)
- Academic framing (Tyler B. Wright, *Press Start* 10(1), 2024): game résumés are designed to be short (under five minutes) and easy ("player immortality"), with scoring, power-ups, health bars and inventory "intentionally kept light or even omitted altogether". It credits Leonardi with the first publicly available game résumé — [Press Start: Play My Resume](https://press-start.gla.ac.uk/press-start/article/view/317)
- Sidequest (2026 Framer template): the character follows the scroll, turns around when you scroll back and hops over rocks. Work entries are buildings showing years, role, company and a note. A chapter bar lets visitors jump to any section, the day turns to night across the walk, loops pause off-screen and are disabled under reduced motion, and a plain printable résumé is included — [Framer Marketplace: Sidequest](https://www.framer.com/marketplace/templates/sidequest/)
- Samurai Greg (Phaser 4, 2026): each level is a résumé section (Education Foundation, Core Technologies, Professional Experience…), and power-ups unlock "codexes" with career details — [Phaser news](https://phaser.io/news/2026/07/samurai-greg-phaser-resume-game)
- Other career-as-world builds: buildings as companies and statues as tech stack — [DEV: Svetlina's Quest](https://dev.to/svet_62385e9/svetlinas-quest-a-gamified-portfolio-14bh); [Towards Data Science: Turning my CV into a video game](https://towardsdatascience.com/cv-video-game/) (anecdotal, not fetched)

**Level-map and path models**
- Duolingo path: a single vertical route followed "step by step". Completed levels turn gold, units have headers, and stories sit on the path as book icons. A floating arrow (bottom-right) returns you to your spot if you scroll away, and characters "cheer you along your learning path" — [Duolingo blog: new home screen design](https://blog.duolingo.com/new-duolingo-home-screen-design/)
- Super Mario World is played "equally within its levels and the wider world they inhabit", unlike SMB3's rigid map/level split — [GamesRadar](https://www.gamesradar.com/are-old-school-sonic-and-mario-really-that-good/2). Its overworld design is analysed in [Game Developer: Touring Super Mario World in 2014](https://gamedeveloper.com/design/touring-super-mario-world-in-2014); for how a map changes a game's feel, see [Retroware: DKC3, how a map makes all the difference](https://articles.retroware.com/2021/07/30/donkey-kong-country-3-how-a-map-makes-all-the-difference/)

**Scroll-path implementation**
- A Codrops tutorial exports a curve from Blender as JSON, rebuilds it in three.js and advances along it with GSAP on scroll ("each scroll input moves the camera further along the path") — [Codrops, 2026-07-07](https://tympanus.net/codrops/2026/07/07/building-a-scroll-driven-3d-gallery-using-a-blender-camera-path-with-three-js-and-gsap/)
- A character walking a curve needs the curve tangent (`getTangentAt`) to face along the path — [three.js forum](https://discourse.threejs.org/t/threejs-move-along-complex-path-animation/34600)

**Timeline UX**
- Large year labels make timelines easier to scan, and sequence matters more than exact time spacing — [CreativePro: How to Design Timelines](https://creativepro.com/how-to-design-timelines/)
- Common mistakes: overloading each point with long text, inconsistent spacing, and "assuming animations automatically qualify as interactivity" — [Visme](https://visme.co/blog/how-to-make-a-timeline/)
- Progressive disclosure for details — [Eleken: timeline UI design](https://eleken.co/blog-posts/timeline-ui-design); collapsible cards — [Telerik Timeline usage](https://www.telerik.com/design-system/docs/components/timeline/usage); vertical timelines suit mobile and scroll — [Venngage](https://venngage.com/blog/vertical-timeline)
- Scrolljacking hurts task-focused users most — [NN/g: Scrolljacking 101](https://www.nngroup.com/articles/scrolljacking-101/)

### Inferences
**Catalogue: Experience (E1–E8)**

**E1. Descend alongside the line (scrubbed, never pinned)**
- Refs: [Robby Leonardi coverage](https://kotaku.com/a-resume-thatll-get-you-any-job-in-the-mushroom-kingdo-1453403102), [Sidequest](https://www.framer.com/marketplace/templates/sidequest/), [Codrops path tutorial](https://tympanus.net/codrops/2026/07/07/building-a-scroll-driven-3d-gallery-using-a-blender-camera-path-with-three-js-and-gsap/)
- What he does: a position-sticky figure beside the timeline line plays a scroll-scrubbed, pre-rendered frame sequence (same tech as the hero's `f_XXXX.webp` frames). He steps down a short stair or ledge cycle between roles and comes to rest at each node (pose-hold zones of ~20% of the gap). He turns to face the user on scroll-up, as in Sidequest.
- How the UI responds: the timeline line "draws" to his current position (CSS scroll-driven animation or ScrollTrigger), and node dots fill as he passes.
- Why it fits: a career is a path, and he is literally walking his own record.
- Layering: the line runs *behind* his feet and *in front* of the background. Role cards are on the opposite side, so he never covers text.
- Mobile: no walk. A small still of him sits at the line's top and "jumps" (crossfades) to the node nearest the viewport centre.
- Risks: walking *down* a vertical line can read as falling, so use stairs or a ladder; frame weight (reuse a short loop, not a unique clip per gap); scrolljacking (never pin the section, and scroll speed is the user's).

**E2. One prop per role (costume-light)**
- Refs: [Hades one weapon per run, as prop logic](https://hades.wiki.fextralife.com/Infernal+Arms), [Samurai Greg codexes](https://phaser.io/news/2026/07/samurai-greg-phaser-resume-game)
- What he does: at each role node his still pose holds one item that summarises that role, e.g. an inspection camera for an industrial CV role, a lanyard or notebook for a research lab, a laptop with a sticker for a startup.
- How the UI responds: none beyond the node; the prop *is* the visual summary.
- Why it fits: it shows progression and context without extra text.
- Layering: the prop slightly overlaps the node dot (in front), and his body is behind the line.
- Mobile: one still per node at ~64–96 px.
- Risks: render count (N roles × 1 still is affordable; full costume changes are not); cliché props; consistency of lighting across stills (render all from one Cycles scene).

**E3. Current-role presence + backward glances (premium restraint)**
- Refs: [Duolingo "back to your spot" arrow and characters along path](https://blog.duolingo.com/new-duolingo-home-screen-design/), [Duolingo placement principle](https://blog.duolingo.com/building-character/)
- What he does: he is seated or working at the **top (current) node only**. As the user scrolls past older roles, the live face turns to look down at the role now in view (eyes lead, head follows, ≤300 ms). At the oldest role he gives a small nostalgic smile.
- How the UI responds: an optional "Back to now" chip appears once he is off-screen (Duolingo's floating arrow).
- Why it fits: it says "this is where I am now", and recruiters read reverse-chronologically anyway.
- Layering: his body overlaps the first card's corner (he leans on it). Older cards are untouched.
- Mobile: he sits above the first card, and glances can be dropped.
- Risks: almost none (cheapest option); the only risk is a glance that is too slow or too frequent.

**E4. Level-map lite (Duolingo/SMW path language without gamification)**
- Refs: [Duolingo path](https://blog.duolingo.com/new-duolingo-home-screen-design/), [GamesRadar on SMW map](https://www.gamesradar.com/are-old-school-sonic-and-mario-really-that-good/2)
- What it is: the timeline line becomes a gently winding path with role "stations". Past stations are filled (Duolingo gold equals done) and he stands at the latest. No scores, lives or coins (Press Start: keep game elements light).
- Risks: reads "gamey" for an AI engineer; winding lines waste width on desktop and are awkward on mobile, so straight on mobile.

**E5. Milestone glance or point**
- Refs: [Duolingo milestone-days-only rule](https://blog.duolingo.com/streak-milestone-design-animation)
- What he does: one or two bullets flagged as milestones (a promotion, a shipped system) get a tiny marker. When one enters view, he glances or points at it once.
- Risks: overuse; cap at 2 per page.

**E6. Holding the line (the timeline as a physical thread)**
- Refs: [6G layering via reflections](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- What he does: at the top he holds the end of the timeline line like a cable and walks it out. The line "unspools" (draws) as the user scrolls.
- Layering: the line passes in front of one hand and behind the other (two DOM lines clipped by alpha mattes of the hands), which makes him physically "there".
- Mobile: static pose holding the line's start.
- Risks: the mattes must align per breakpoint; skip if the line position is fluid.

**E7. Era lighting (day → night) or wardrobe drift**
- Ref: [Sidequest day → night](https://www.framer.com/marketplace/templates/sidequest/)
- What it is: subtle background or lighting temperature shift from the oldest role to the newest.
- Risks: contrast on darker "night" segments; meaning is unclear to recruiters, so keep it very subtle or skip.

**E8. Chapter or jump navigation for fast scanning**
- Ref: [Sidequest chapter bar](https://www.framer.com/marketplace/templates/sidequest/)
- What it is: a compact year index (large years, per CreativePro) beside the timeline. Clicking a year scrolls there, and he glances to that role.
- Why it fits: it keeps the timeline scannable regardless of animation.

**Shortlist: Experience**
1. **E3 Current-role presence + glances**: premium, cheap, and best for recruiters.
2. **E2 One prop per role** (stills at nodes): storytelling without motion cost.
3. **E1 Descend alongside the line**: scroll-scrubbed, not pinned, desktop only, if a single "journey" moment is wanted.
4. **E6 Holding the line**: the strongest "physically present" layering idea, if line geometry is stable.
5. **E8 Year index + glance**: scannability insurance.

### Gaps
- No live premium portfolio was found that uses the "character only at the current role" pattern (E3); it is synthesized from Duolingo's path and placement principles.
- Robby Leonardi's live site could not be verified (TLS certificate expired); its mechanics are documented through press coverage only. The *Press Start* full PDF was not read (only the abstract page).
- No usability or eye-tracking data on character-guided timelines; timeline guidance comes from practitioner and design-system sources (CreativePro, Visme, Eleken, Telerik, Venngage).
- Mario Odyssey-style costume changes were considered but no source was fetched; E2 deliberately uses props instead.

---

## Q4. Layering with typography and components, scroll-linked vs triggered, frequency and timing, reduced motion and mobile

### Takeaway
"Physically there" comes from three cheap tricks used by the references: a DOM-over-canvas sandwich with per-element z-order (6G, ULTRAGRID), text that reacts to his body (6G's wrap, Luxo's squash), and light or shadow that crosses between UI and character (6G's card reflections). Timing rules: one authored "performance" per section, played once; continuous presence through subtle glances under ~300 ms; scroll-scrubbed motion only where the user controls speed, never pinned. Every section must read fully as static text. Reduced motion should swap to held poses, not hide him.

### Cited Findings
- 6G: the avatar, gallery and reflections share one three.js scene, with logos, filters and menu as DOM on top. Text wraps around a coarse shape of him, and passing cards reflect faintly on him. Phones get lighter textures, and three.js loads in its own chunk — [Codrops](https://tympanus.net/codrops/2026/12/04/6g-studio-portfolio/)
- ULTRAGRID: the Spline scene lives in a dedicated canvas element and starts only after the homepage loader. DOM buttons outside the canvas toggle scene state via a Spline variable — [Codrops](https://tympanus.net/codrops/?p=123114)
- Stas Bondar: scroll trigger thresholds differ by device (375% vs 300%), and the case-study grid changes columns by breakpoint (1/3/5). No reduced-motion handling — [Codrops](https://tympanus.net/codrops/2025/03/25/stas-bondar-25-the-code-techniques-behind-a-next-level-portfolio/)
- Sidequest: loops pause off-screen and turn off under reduced motion, there is a chapter bar for direct jumps, and a printable plain résumé — [Framer](https://www.framer.com/marketplace/templates/sidequest/)
- Game résumés should be completable in under 5 minutes, easy, with game mechanics kept light — [Press Start, 2024](https://press-start.gla.ac.uk/press-start/article/view/317)
- Duolingo reserves the big celebration for milestone days only — [Duolingo blog](https://blog.duolingo.com/streak-milestone-design-animation); it places characters where users already spend time — [Duolingo: Building character](https://blog.duolingo.com/building-character/)
- NN/g: feedback within 0.1 s; frequent animations should be subtler and shorter; ~500 ms starts to drag; unskippable repeated animations become "downright annoying" — [NN/g animation usability](https://www.nngroup.com/articles/animation-usability/); [NN/g duration](https://www.nngroup.com/articles/animation-duration/). Scrolljacking harms task-focused users — [NN/g](https://www.nngroup.com/articles/scrolljacking-101/)
- Persona 5's stylised UI was "impossible to read at first" and needed many legibility passes — [GamesRadar](https://www.gamesradar.com/games/jrpg/persona-director-and-jrpg-veteran-says-the-amazing-menus-in-metaphor-refantazio-were-really-annoying-to-make-just-as-persona-5s-were-impossible-to-read-at-first)
- Scroll-linked progress (e.g. timeline line draw) can be done natively with CSS scroll-driven animations (`animation-timeline: scroll()/view()`) — [Chrome for Developers: scroll-driven animations](https://developer.chrome.com/docs/css-ui/scroll-driven-animations); honour `prefers-reduced-motion` — [MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion); motion triggered by interaction should be disableable — [WCAG 2.3.3 Animation from Interactions](https://www.w3.org/WAI/WCAG21/Understanding/animation-from-interactions.html); auto-playing motion over 5 s needs pause/stop/hide — [WCAG 2.2.2](https://www.w3.org/WAI/WCAG21/Understanding/pause-stop-hide.html)

### Inferences
**Layering recipes (applies to all three sections)**
- *Word or element sandwich:* render the pre-rendered clip on its canvas or `<img>` layer at z = 2. Put "behind" DOM (cards, timeline line, chips) at z = 1 and selected "front" DOM (one heading word, a caption) at z = 3. For a hand that must sit *in front of* a card while the body is *behind* it, export a separate alpha-matted "occluder" pass for the hand or forearm (e.g. a Blender view layer or holdout render of only the hand; a standard Blender capability, not sourced here) and stack it at z = 4 over the card.
- *Contact cues sell presence more than overlap does:* a soft DOM shadow under his elbow on the stat card, a 2–4 px card dip when he leans, a faint reflection or tint when a card passes (6G).
- *Text stays real DOM and never baked into clips.* Characters can deform a word only via transforms that return to rest.
- *Coarse safe areas:* wrap or avoid text with 1–2 ellipses (6G), not exact silhouettes. Re-measure on resize, not per frame.

**Scroll-linked vs triggered (per section)**
- About: triggered (on enter, once) for the title card or heading gag. Hover/focus glances on proof.
- Toolkit: triggered by filter clicks (the prop pick) and hover/focus glances. No scroll-linked character motion; the grid should be still while scanning.
- Experience: the one place where scroll-linked motion fits (line draw plus optional descent), because the content itself is a sequence. Scrubbed, never pinned.

**Frequency and timing budget (recruiter-safe)**
- Per section: ≤1 authored performance (0.8–1.8 s, once per session, skippable by simply scrolling). Unlimited micro-glances, each ≤300 ms, eyes leading the head.
- Content must be readable during and without any animation. Filters apply in under 100 ms whatever the clip state.
- Never more than one character animation competing with a content animation at once (e.g. not during the chip FLIP).

**Reduced motion and mobile**
- `prefers-reduced-motion: reduce`: replace clips with the held key pose of each moment (still WebP), stop the live-face idle (keep a static neutral expression), draw the timeline line fully, and make filter reorder instant. He stays present; only motion goes.
- Mobile (<768 px): no word-level heading sandwich (use peek-from-behind); the proof grid uses scroll-into-view glances instead of hover; the toolkit uses a bust with prop stills next to the filter scroller; experience uses a current-role still plus per-node prop stills with no scrubbed walk. Load the live WebGPU face only where supported and on capable devices, with a still fallback.

**Section identity check (no CV-box styling)**
- All shortlisted ideas use gesture, props, gaze, lean and contact shadows. None uses bounding boxes, detection labels or confidence numbers, so they keep the hero's CV language exclusive to the hero, as the owner asked.

### Gaps
- No quantitative data was found on how character presence affects recruiter scan time on portfolio pages; the timing budget above is derived from NN/g animation guidance and game-résumé research, not portfolio-specific tests.
- The hand-occluder-pass technique is an inference from compositing practice; no portfolio case study documenting it with pre-rendered alpha clips was found in this pass (earlier notes in `research_notes/Character present UI revamp/compositing_techniques.md` may cover adjacent techniques).
