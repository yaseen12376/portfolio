# Reference examples: animated characters that physically interact with UI and props (lean, hold, walk to, pick up, throw or hand to the viewer)

Scope note: Bruno Simon's portfolio, Lusion, Active Theory, Messenger by Abeto, general mascot advice and Clippy were covered in earlier research and are not repeated here. Clippy comes up once below, only as the Easter egg inside Microsoft's 2025 Mico character. All links were found through search or fetch on 2026-12-12. Rive blog pages show a page-metadata date of "Dec 8, 2026" that conflicts with their bylines; the byline dates are used below.

## 1. Award-level sites (Awwwards / FWA / CSSDA / Webby, 2022–2026) where a character touches, leans on, carries or throws UI

### Takeaway
The best verified award-context example is Ribbit's studio site (Awwwards case study, Feb 2026). Its illustrated characters walk on a small "stage" and push and pull UI elements into view, then settle into idle loops. It is built from PNG frame sequences driven by scroll, not real-time 3D. I found no award-listed site where a 3D character leans on a form card or throws a UI element at the viewer, so the brief goes beyond what the verified award examples do.

### Cited Findings
**Ribbit (Copenhagen motion studio) – Awwwards case study, 25 Feb 2026**
- What the character does: on the homepage, characters walk on a small "stage", push and pull UI elements into view, then settle into an idle loop once a reveal ends. They also carry the showreel and headline statements. In the footer, characters sleep in mouse holes and appear when visitors hover over the single coloured button, nudging them to book a meeting. Characters return in the booking flow. — [Awwwards: Ribbit case study](https://www.awwwards.com/ribbit-case-study.html)
- How it is built: the team first tried WebGL and spritesheets but "couldn't get the smooth feeling out of it in some browsers". They switched to PNG frame sequences with toggled visibility, driven by scroll listeners that check direction and progress. GSAP handles most other animation, Mux serves HLS video and Lottie is used for icons. The same renderer runs on About and Contact without scroll control. — [Awwwards: Ribbit case study](https://www.awwwards.com/ribbit-case-study.html)
- Credits: Frederik Hansen (Nyance) did strategy, identity, web design and UX. Michael Vestergaard did development. Ribbit did character illustration and animation. — [Awwwards: Ribbit case study](https://www.awwwards.com/ribbit-case-study.html)
- Why it feels premium: a character system with five archetypes (Jester, Explorer, Sage, Outlaw, Creator) and a "Zig when others zag" brand stance against the black-and-white portfolio norm. Animation is scroll-locked so users stay in control. — [Awwwards: Ribbit case study](https://www.awwwards.com/ribbit-case-study.html)
- Weaknesses: the case study gives no performance metrics. Frame sequences fix the camera angle, so the characters cannot react to arbitrary input the way a rig can (this second point is my inference). — [Awwwards: Ribbit case study](https://www.awwwards.com/ribbit-case-study.html)

**Moves (You) – Awwwards "Creative Pass" inspiration elements (by LaurensRamsenthaler)**
- A WebGL 3D character animates with scrolling and appears to climb (tags: scrollanimation, character, climbing, webgl, scrollbased). The same site has separate elements for head tracking and eye blinking on mouse movement, and a click interaction with the character. No date or build details are published. — [Awwwards inspiration: 3D animated scroll character](https://www.awwwards.com/inspiration/3d-animated-scroll-character-moves-you)

**Fiddle.Digital – "Mascot CTA" (Awwwards inspiration element)**
- Listed as a mascot tied to a call-to-action button. The tags are mascot, black, ball, new tab and secret. The image path suggests January 2023. The page does not describe what the mascot does or how it is built. — [Awwwards inspiration: Mascot CTA](https://www.awwwards.com/inspiration/mascot-cta-fiddle-digital-1)

**Woset – Awwwards Site of the Day (Feb 2022)**
- A character-driven site with custom character illustrations, animations and an interactive "play" page. The search sources do not describe the characters touching UI elements. — [Awwwards: Woset](https://www.awwwards.com/sites/woset)

**J-Vers – Awwwards case study**
- Places 3D human figures in minimal white spaces next to interface elements and data layers, with a cinematic 3D opening and 3D shapes that respond to scrolling. The figures sit beside the UI rather than handling it. — [Awwwards: Case Study J-Vers](https://www.awwwards.com/case-study-j-vers-site.html)

**Yanlin Ma – 2.5D UI interaction experiments (Awwwards case study)**
- Treats interface design in 3D in the browser. The author notes that loading 3D models into the browser "is always a heavy job". — [Awwwards: Yanlin Ma case study](https://www.awwwards.com/case-study-yanlin-mas-2-5d-ui-interaction-experiments.html)

**Developer-tutorial baseline (not award-listed): Codrops, "How to Create an Interactive 3D Character with Three.js" (Kyle Wetton, 2019)**
- The character follows the mouse and plays random animations on click. Animations come from Mixamo, the model is loaded with GLTFLoader, and clicks are detected with a raycaster. It does not cover wiring HTML buttons or panels to animation state. — [Codrops](https://tympanus.net/codrops/2019/10/14/how-to-create-an-interactive-3d-character-with-three-js/)

### Inferences
- Even premium studios fall back to pre-rendered frames (Ribbit's PNG sequences) when real-time rendering is not smooth in every browser. This supports a hybrid plan for the portfolio: baked or pre-rendered quality for the long "act" (walk, grab, throw) and a real-time rig only where reactivity is needed (gaze following typing).
- Award-site characters mostly push, reveal or frame UI and respond to hover or scroll. Full "walk to a button, grab it, throw it at the viewer" sequences did not show up on award sites in this search, so the résumé throw would be distinctive. There is also little precedent to copy, so the closest references are games, film and ads (section 3).

### Gaps
- I could not find an Awwwards, FWA, CSSDA or Webby 2022–2026 winner where a 3D character leans on a form card or throws a UI element toward the camera. Awwwards inspiration pages show only tags and video, and search could not find case studies by behaviour.
- No making-of article was found for Fiddle.Digital's Mascot CTA or for Moves (You).
- Lusion, Active Theory, Bruno Simon and Messenger (Abeto) remain the strongest real-time 3D character references from the earlier research and were not re-researched.

## 2. Product UI and apps with characters that interact with the interface

### Takeaway
The best-documented product examples are 2D and state-machine driven. In the Rive "Teddy" login, the character's eyes follow the username field and it covers its eyes for the password. Duolingo's Rive characters (Lily) use real-time blending, idle variation and "pondering" animations that hide latency. Mailchimp's Freddie hovers a sweaty hand over the Send button and gives a high five afterwards. MetaMask's fox follows the cursor. Microsoft's Mico (2025) turns into Clippy if you tap it repeatedly. In spatial computing, Apple's Encounter Dinosaurs is a premium example of a creature coming to the viewer: a butterfly lands on your finger.

### Cited Findings
**Rive "Teddy" animated login (JcToon, Rive blog, 10 Mar 2022) – a character that watches the input**
- Behaviour: Teddy's eyes follow the username field as you type, he covers his eyes while the password is typed, he is shocked by a wrong password and happy with a correct one. — [Rive blog: Animated login screen design](https://rive.app/blog/animated-login-screen-design)
- Rig: a `Ctrl_look` target drives face parts through Translation constraints at different strengths (pupils 40, eyes/mouth/brows 20, nose 25, ears negative so they move opposite). A Distance constraint stops the face breaking when the control is pushed too far. — [Rive blog: Animated login screen design](https://rive.app/blog/animated-login-screen-design)
- Animations: an Idle with slow breathing and blinks; Look left/right with keys on the eyes only, so they blend over breathing; Hands up with anticipation; Hands down; Success; Fail. — [Rive blog: Animated login screen design](https://rive.app/blog/animated-login-screen-design)
- Implementation part 2 builds the React form with Rive's React runtime. — [Rive blog: Animated login screen implementation](https://rive.app/blog/animated-login-screen-implementation). A remixable file is on the Rive marketplace. — [Rive marketplace: Login Teddy](https://rive.app/marketplace/4771-9633-login-teddy/)
- (The state machine is detailed in section 4.)

**Yeti login form (Darin Senneff, CodePen, SVG + GSAP)**
- A yeti whose eyes follow typing and who covers its eyes for the password. It is built as separate SVG elements so arms, eyes and mouth can be driven independently by code, with GSAP for interpolation. — [Character-UI breakdown](https://kunalchaudhary6006.github.io/Portfolio/project-character-ui.html); a Webflow recreation is at [Webflow: Yeti Login](https://webflow.com/website/Yeti-Login)
- Weakness noted by an imitator: a version built with plain CSS instead of GreenSock was "choppy". — [Alvaro Montoro, DEV](https://dev.to/alvaromontoro/building-an-interactive-login-form-with-html-and-css-1i2n)

**Duolingo characters (Rive)**
- Duolingo built an animation state for each character's general lesson poses and separate states just for the mouths. These feed Rive's State Machine together with mouth inputs. The app fetches the audio and its timing data and uses the timings to trigger the state machine in sync with speech. — [Duolingo blog: World character visemes](https://blog.duolingo.com/world-character-visemes)
- Lily video call (Rive blog, Valerie Veteto, 20 Mar 2025): the State Machine drives mouth, expressions, camera moves and other animation. It blends modular pieces in real time "rather than relying on pre-baked animation for every reaction". Nested artboards separate head and body. The final file is under 1 MB. Eight head and eight body idle animations are randomly combined into over 64 neutral variations to avoid repetitive idles. While the AI is processing, Lily tilts her head or appears to ponder, so the wait looks intentional. While listening, she leans in or furrows her brows. — [Rive blog: Duolingo's Lily](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)
- Designer quote: "If she was too static, learners wouldn't know how she reacted". — [Rive blog: Duolingo's Lily](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)
- Caution: many dev.to "Duolingo-style Rive" articles are written by freelance animators selling services, so their specifics (such as an unverified viseme count of 15–20) are illustrative, not confirmed Duolingo practice. — [dev.to example](https://dev.to/uianimation/how-duolingo-style-character-animations-are-built-in-rive-and-how-product-teams-integrate-them-into-2k6l)

**Mailchimp – Freddie's sweaty hand over Send, then a high five**
- Before sending a campaign, the chimp's finger hovers over the button "with a touch of stress-sweat". — [The Next Web (2015)](https://thenextweb.com/news/genius-mailchimps-sweaty-monkey-finger). Another writer describes it as a sweaty monkey hand over a big red button. — [Brandastic](https://brandastic.com/?p=11121)
- After sending, a high-five paw appears. Mailchimp calls it one of the most satisfying pieces of the Mailchimp experience and says these touches help Mailchimp "feel more human". — [Mailchimp: Designing the Freddie high five](https://mailchimp.com/resources/designing-the-freddie-high-five-animation-for-facebook-ads/)
- Repeat-interaction Easter egg: if you keep high-fiving, the hand gets "redder and redder" and finally launches a game called "Fast Fives". The post-send text began in 2008 and the illustrated version followed. — [Oral history via cur.at](https://cur.at/9AYjk5U?m=web)
- Analysis: the animation communicates empathy in a moment of uncertainty. — [Medium/MovingUI](https://medium.com/movingui/building-brand-loyalty-and-reducing-anxiety-with-ui-animation-1cf6d6307033)
- Gap/weakness: no technical breakdown was found, and it is unconfirmed whether today's app still uses the exact animation. — [search results above]

**MetaMask fox – a head that follows the cursor (open source)**
- A 3D take on the logo that runs in the browser. `setFollowMouse(true)` turns on mouse tracking. The package is now `@metamask/logo`, under the ISC licence. — [npm: @metamask/logo](https://www.npmjs.com/package/@metamask/logo); [npm: metamask-logo (deprecated)](https://npmjs.com/package/metamask-logo)
- Weakness: a React wrapper's author notes that following the mouse is "sometimes … a bit sticky". — [GitHub Gist](https://Gist.github.com/davesag/6f8644b0f278c252765b6e164b606e37)

**Microsoft Copilot "Mico" (Oct 2025) – variation on repeated taps**
- Tapping Mico rapidly (a user guide says about 12 times in voice mode) temporarily turns it into Clippy. Copilot lead Jacob Andreou hinted at it with "if you poke Mico very, very quickly". The change is cosmetic and temporary. — [Windows Central](https://www.windowscentral.com/artificial-intelligence/microsoft-copilot/microsofts-new-copilot-has-a-secret-it-can-turn-into-clippy-if-you-know-how); [TechCrunch](https://techcrunch.com/2025/10/23/microsofts-mico-is-a-clippy-for-the-ai-era); [MacRumors](https://www.macrumors.com/2025/10/24/microsoft-clippy-returns-copilot-update/)
- Conflict: Windows Central also reports a "/clippy" command. Other outlets mention only the tap method. — [Windows Central](https://www.windowscentral.com/artificial-intelligence/microsoft-copilot/microsofts-new-copilot-has-a-secret-it-can-turn-into-clippy-if-you-know-how)

**Apple Vision Pro – Encounter Dinosaurs (a character comes to the viewer)**
- A butterfly flutters in front of you and lands on your outstretched finger. Then a large dinosaur enters, senses you and follows you as you move. The experience lasts about 3 minutes. Reviewers disagree on whether they "felt" the touch; John Gruber calls it an illusion the brain accepts. — [Daring Fireball](https://daringfireball.net/2024/02/simple_tricks_and_nonsense); [UploadVR](https://www.uploadvr.com/encounter-dinosaurs-on-visionos/); [App Store listing](https://apps.apple.com/app/id6451026544)
- Apple's guide says the creatures "may respond differently based on how you interact with them". — [Apple Vision Pro User Guide](https://support.apple.com/guide/apple-vision-pro/tane01bb99a2/visionos)
- Weakness: one reviewer wanted to interact with the dinosaur but could not. — [search summary: Tom's Guide / Yahoo reviews](https://www.tomsguide.com/opinion/i-just-tried-the-apple-vision-pro-and-its-truly-amazing-and-a-bit-unsettling)

**Oculus/Meta "First Contact" (2016) and "First Steps"**
- First Contact was built as the "entryway" to Oculus Touch. Players pull, lift, shoot, spin and aim objects, and they can wave at the robot. — [Medium: What made First Contact so great](https://medium.com/virtual-library/what-made-first-contact-so-great-825034632d69); [Meta store](https://www.meta.com/experiences/1217155751659625/)
- In First Steps, Meta used static hand poses whenever the player picks up or holds an object, and the hand rig scales to the player's real hand size. — [Meta dev blog: Adding hand tracking to First Steps](https://developers.meta.com/horizon/blog/adding-hand-tracking-to-first-steps/)
- Design principle from nDreams' Sam Gage: objects should define their own behaviour depending on how they are held. — [Meta dev blog interview](https://developers.meta.com/horizon/blog/immersive-design-interview-with-sam-gage-principal-technical-designer-at-ndreams-/)

### Inferences
- The "watch what the visitor types" behaviour for the Contact form has a well-known, proven grammar. Gaze follows the active field, with horizontal gaze mapped to caret or text position. There is a distinct "privacy" reaction for sensitive fields (Teddy and the Yeti cover their eyes; the portfolio has no password field, but the email field could get a polite look-away). There are also success and fail one-shots on submit. Because the pattern is well known, it can feel like a cliché; a high-quality 3D render and subtler acting (a lean shift, raised brow, small nod, like Lily's "listening" behaviours) would set it apart.
- Mailchimp's sequence (nervous anticipation before the click, celebration after) is the closest product analogue to the résumé act. Its point is that the action itself is never delayed: the send is instant and the character frames it.
- Lily's "pondering while processing" is a template for covering PDF load time. The character's grab and wind-up can run while the PDF is fetched or prefetched, so the animation hides latency instead of adding it.

### Gaps
- Headspace, Slack, Apple product web pages and Nintendo system menus: I found no verified sources describing characters there that physically touch UI elements, so they are omitted rather than guessed.
- No source documents how Teddy's `numLook` is mapped to typed text. The Rive article leaves it to the implementer.
- I did not confirm the canonical URL of Darin Senneff's original Yeti CodePen. Only recreations and write-ups were found.

## 3. Games, film and ads: references for the specific acts (lean idle, walk-pick-throw, throw at the viewer, hand-off to the viewer)

### Takeaway
The strongest precedents for an object crossing from the character's world to the viewer are Gertie the Dinosaur (1914), the Coca-Cola "Masterpiece" ad (2023), Smash Bros' "Screen KO", Zelda's "Item Get" presentation pose, and anamorphic 3D billboards such as the Shinjuku cat. Gertie shows the real-object/virtual-object swap trick. In Masterpiece, a bottle is passed from figure to figure until it is handed to a real person. In the Screen KO, the character hits the glass and slides down. In Item Get, the character holds the item up before it is used. On the billboard, the character leans out of its frame. Commercial mocap packs show that wall-lean idles are a standard, buyable category, though a crossed-legs forearm lean is not confirmed in any listing.

### Cited Findings
**Gertie the Dinosaur (Winsor McCay, 1914) – the original real-to-virtual object hand-off**
- In the live vaudeville act (first shown 8 Feb 1914, Palace Theater, Chicago), McCay "reinforced the illusion with tricks such as tossing a cardboard apple at the screen". He pocketed it with his back to the audience, and the apple then appeared in the film for Gertie to eat. In the theatrical version it is a pumpkin. For the finale McCay walked off stage and "reappeared" in the film, and Gertie lifted the animated McCay onto her back. — [Wikipedia: Gertie the Dinosaur](https://en.wikipedia.org/wiki/Gertie_the_Dinosaur)

**Coca-Cola "Masterpiece" (March 2023, with Blitzworks; D&AD-listed) – an object handed along a chain and finally to a real person**
- A student in a museum lacks inspiration. A Coke bottle is caught and passed between figures in famous paintings (Turner, Munch's The Scream, Hiroshige, Van Gogh's Bedroom in Arles, contemporary works). Vermeer's Girl with a Pearl Earring opens it and sets it beside the student. The film runs about two minutes and was partly made with AI. — [The Coca-Cola Company](https://www.coca-colacompany.com/media-center/coca-cola-launches-masterpiece-campaign); [D&AD](https://www.dandad.org/work/d-ad-awards-archive/coca-cola-masterpiece); [The Drum](https://www.thedrum.com/news/2023/03/08/ad-the-day-andy-warhol-print-comes-life-coke-s-masterpiece-campaign); [Creative Bloq](https://www.creativebloq.com/news/coca-cola-ad-masterpiece)

**Cross Shinjuku Vision 3D cat (Tokyo, July 2021) – a character leaning out of its frame**
- A giant calico cat on a curved, three-storey LED corner screen appears to lean out over the street. The anamorphic illusion only works from certain viewing positions. Sources disagree on who made it (Yunika/Unica and MicroAd) and on its running hours. — [Designboom](https://www.designboom.com/design/3d-cat-cross-shinjuku-vision-tokyo-07-07-2021/); [Creative Bloq](https://creativebloq.com/news/3d-cat-billboard); [Time Out Tokyo](https://timeout.com/tokyo/news/a-super-realistic-giant-3d-cat-has-appeared-on-a-billboard-in-shinjuku-070621); [Colossal](https://www.thisiscolossal.com/2021/07/3d-cat-tokyo/)

**Super Smash Bros. "Screen KO" – throwing a character into the camera**
- In Smash 64, KO'd fighters fell between the stage and the camera. From Melee on, they hit the screen. On 3DS and Wii U they stick to it and slide down. Smash 4 made Screen KOs more frequent, about as common as Star KOs, and Ultimate looks similar. — [SmashWiki: Screen KO](https://www.ssbwiki.com/Screen_KO)

**The Legend of Zelda "Item Get" – presenting the object before use**
- Link briefly holds a new item over his head, usually with a jingle, a convention since Zelda II. Skyward Sword pokes fun at it when Zelda scolds Link for striking the pose during a serious moment. — [TV Tropes: Item Get](https://www.tvtropes.org/pmwiki/pmwiki.php/Main/ItemGet)
- In Ocarina of Time, the game freezes other entities while the item is being obtained, so the pose blocks play. — [ZeldaSpeedRuns: Get Item Manipulation](https://zeldaspeedruns.com/oot/tech/get-item-manipulation)

**Fourth-wall and "playable menu" conventions in games (survey sources; wiki and listicle quality)**
- Playable menus: in Fable III the pause menu is a space (with a butler) that the character walks around to manage inventory and the map. In Hard Reset, the player character uses a point-and-click upgrade menu. — [TV Tropes: Playable Menu](https://Tvtropes.org/pmwiki/pmwiki.php/Main/PlayableMenu)
- Diegetic interface: Signal Ops presents HUD elements as in-world TVs and a clipboard. Tacoma explains the HUD as an AR device. — [TV Tropes: Diegetic Interface](https://www.tvtropes.org/pmwiki/pmwiki.php/Main/DiegeticInterface)
- Steven Conway argues that some "fourth-wall breaks" actually relocate the fourth wall behind the player. That framing fits a character throwing something "out" to the viewer. — [Game Developer: Reformulating the Fourth Wall](https://www.gamedeveloper.com/game-platforms/feature-reformulating-the-fourth-wall-for-video-games-)

**Pixar production logo – a character performing on a typographic element**
- The lamp from Luxo Jr. is the hopping lamp in Pixar's logo ("This is why we have a hopping lamp in our logo"). — [Wikipedia: Luxo Jr.](https://en.wikipedia.org/wiki/Luxo_Jr.)

**Lean idle sources (mocap/animation packs)**
- An Unreal Marketplace "Leaning" pack has 43 animations, including 20 wall-lean variants (back-to-wall and side-to-wall) on the Epic skeleton. — [Unreal Marketplace: Leaning](https://docs.unrealengine.com/marketplace/ja/product/leaning)
- A Unity asset has 100 wall-lean animations: back-to-wall, left side, right side and sitting against the wall. — [Unity Asset Store](https://assetstore.unity.com/packages/3d/animations/100-wall-outdoor-animations-293955)
- MoCap Online's park pack includes "standing leaning against a wall or tree", and its sitting pack has legs crossed and uncrossed. MoCap Central's chair set includes crossed legs in multiple styles, but it is seated-focused. — [MoCap Online park pack](https://mocaponline.com/collections/new-animations/products/park)
- A Vicon mocap idle pack has 20 idles including anxious, impatient and leaning states. — [ArtStation: Idle Animations Pack 03](https://www.artstation.com/marketplace/p/jNAdN/idle-animations-pack-03-motion-capture)

### Inferences
- For the résumé throw, Gertie's trick is the key technique: swap the real object for the virtual one at a moment of occlusion. Here it runs the other way: the 3D résumé flies toward the camera, fills the frame or blurs, and at that moment the real PDF viewer, or a 2D card that becomes the PDF, takes over. This hides the swap and makes the hand-off feel continuous.
- A Screen-KO-style "hits the glass" beat could be a rare variant for a second or third press, with the résumé splatting onto the screen before turning into the PDF. Smash's frequency tuning shows these gags are deliberately rationed.
- Zelda's Item Get shows a "present the object to the viewer" beat before the hand-off. It also shows the risk: it freezes play and can look silly when repeated. Keep the presentation beat very short and drop it on repeat presses.
- The Shinjuku cat shows that a character leaning out of its frame only works from a fixed vantage point. On the web the "frame" is the glass card, and the lean contact point has to be recomputed for every layout (see section 5).
- A crossed-legs forearm lean on a card edge is a hand-keyed or custom-mocap job. Off-the-shelf lean packs give wall leans (back or side), not forearm-on-ledge leans with crossed legs, so the packs are best treated as timing and weight-shift reference.

### Gaps
- No primary production breakdown (camera, rendering, calibration) was found for the Shinjuku cat.
- I found no GDC talk or making-of that specifically covers a "walk over, pick up, throw to camera" act. First Contact's design talk was not found.
- The widely described detail that the Pixar lamp squashes the letter "I" in the logo was not confirmed in the fetched source.
- I found no verified source for a 3D-film or theme-park "object thrown at the audience" moment, such as It's Tough to Be a Bug or Muppet*Vision 3D, so these are not cited.

## 4. Rive and Lottie state machines where characters react to UI input (hover, typing, clicks)

### Takeaway
Reactive characters use layered state machines. A base idle layer, with randomised weighted idle variants, sits under additive "look" layers that are 1D or 2D blends driven by a number input. Event triggers fire one-shot reactions that return to idle via exit time. Transition durations of 200–1000 ms keep poses blending instead of snapping. Lottie now supports similar logic (dotLottie state machines) but is better suited to simpler hover/click/pressed states.

### Cited Findings
**Rive "Login Machine" (Teddy) – a concrete, published state machine**
- Two layers: "States" (main) and "Type" (look layer blended over Idle). Blending runs bottom to top, so head animations like Fail are placed in a layer that renders on top. — [Rive blog: Animated login screen design](https://rive.app/blog/animated-login-screen-design)
- Inputs: `isChecking` (Boolean, username field active), `numLook` (Number 0–100, gaze left→right via a Blend 1D state), `isHandsUp` (Boolean, password field active), `trigSuccess` and `trigFail` (Triggers). — [Rive blog: Animated login screen design](https://rive.app/blog/animated-login-screen-design)
- Transition timings: Look Idle↔Look Left 200 ms. Idle→Hands up 500 ms. Hands down→Idle uses Exit Time 100% with 1000 ms. Success uses Exit Time 100% with a 1000 ms return. Fail 500 ms. Tips: add durations so poses blend; use Exit Time 100% on one-shots so they return to idle; keep the look layer separate from idle; when something misbehaves, check transitions first. — [Rive blog: Animated login screen design](https://rive.app/blog/animated-login-screen-design)

**Rive idle variation**
- "Randomize Exit" lets a state pick among its outgoing transitions at random, with a weight per path. Transitions without conditions fire as soon as they are reached. — [Rive docs: Transitions](https://rive.app/docs/editor/state-machine/transitions)
- Community pitfall: connecting Any State to several randomised states with no conditions misbehaves. The fix is Entry → a single Idle state → random branches. — [Rive community forum](https://rive.app/community/forums/bugs/fsLjspgTHYcR/randomized-animations-in-parent-groups/ftkc674yHQY8)
- Duolingo's Lily randomly combines 8 head × 8 body idles into 64+ variations. — [Rive blog: Duolingo's Lily](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)
- Rive presents character animation as a core use case. — [Rive: Character animation use case](https://rive.app/use-cases/character-animation)

**Lottie (dotLottie) state machines**
- The state machine is stored as JSON inside the `.lottie` file and runs in the player. Hover states, click counters and form feedback can be defined there and driven from JavaScript. — [LottieFiles docs: Interactive & Themed Animations](https://docs.lottiefiles.com/en/format/dotlottie/interactivity); [dotLottie v2.4.0 state machine support](https://lottiefiles.com/blog/working-with-lottie-animations/dotlottie-v2-4-0-state-machine-support)
- Events include Click (on the canvas or a given layer), PointerDown/Up and PointerEnter/Exit. The typical pattern is Normal → Hover → Pressed with boolean inputs such as "Hovering" and "Clicking". — [LottieFiles Creator: Interactions](https://docs.lottiefiles.com/en/creator/11_interactivity-and-state-machines/interactions.md)
- On the web, call `stateMachineLoad` then `stateMachineStart`, after which pointer interactions are handled without your own listeners. — [dotlottie-web wiki: State Machines](https://github.com/lottiefiles/dotlottie-web/wiki/State-Machines)
- Version caveat: the docs cover several API versions (the JS player is labelled v0.x), so check method names. — [LottieFiles docs: State Machines](https://docs.lottiefiles.com/en/runtimes/distributions/js/v0.x/state-machines)

**Real-time 3D equivalent (three.js)**
- Codrops' tutorial uses Mixamo clips, a mouse-following head and click-triggered random animations through a raycaster. In three.js the same layering is done with an AnimationMixer and crossfades, but the tutorial does not specify crossfade times. — [Codrops 2019](https://tympanus.net/codrops/2019/10/14/how-to-create-an-interactive-3d-character-with-three-js/)

### Inferences
- A suggested state machine for the Contact character (whether rendered in Rive, three.js/WebGPU, or as baked clips with a small runtime), modelled on the Teddy and Lily structures:
  - Base layer: `LeanIdle` (forearm on the card edge, legs crossed), with randomised weighted micro-variants such as a weight shift, a foot-tap swap of crossed legs or a glance at the visitor. Use Entry → LeanIdle → random branches, not Any State.
  - Additive "attention" layer: a 2D blend driven by numbers such as `gazeX` (caret x within the active field) and `gazeY` (which field is focused), plus a boolean like `isTyping`. Lily's "leans in or furrows brows" listening behaviour is the model for subtle reactions while the visitor types.
  - One-shot triggers: `onFieldFocus`, `onSubmitSuccess`, `onSubmitFail`, `onResumePress` (the walk→grab→throw act), each returning to LeanIdle via exit time. Use 200–500 ms blends for attention changes and up to 1000 ms for the return from big acts, following Teddy's timings.
  - Repeat handling: a counter input selects a different throw variant (see section 5).
- Lottie fits the PDF-card morph or icon micro-animations better than a 3D Pixar-style character. Rive or real-time 3D is the realistic choice for blended, input-driven character acting.

### Gaps
- I found no published Rive or Lottie example of a character walking across the layout to a specific DOM element and grabbing it. Character-to-DOM choreography (measuring button position and retargeting the walk) is undocumented in these sources.
- Duolingo's exact layer and input names are not public. The Rive Lily article does not name them.

## 5. Patterns and pitfalls (timing, skippability, repeat presses, not blocking the action, mobile)

### Takeaway
UI-response research says users feel delay after about 1 second and lose attention around 10 seconds, and NN/g puts most UI animations at 100–500 ms. A multi-second character act is therefore only acceptable if the real result is not waiting on it. Start the PDF immediately, use the act to hide load time (as Lily's pondering does), make the act interruptible, vary it on repeat presses (Mailchimp's "Fast Fives", Mico's Clippy), and honour prefers-reduced-motion.

### Cited Findings
- Response-time limits: 0.1 s feels instantaneous and like direct cause; 1 s keeps flow of thought (beyond it users notice waiting); 10 s is the limit for holding attention. Nielsen says these limits have not changed since 1993. — [NN/g: 3 Response Time Limits (video)](https://www.nngroup.com/videos/3-response-time-limits-interaction-design/); [NN/g: Response times](https://www.nngroup.com/alertbox/response-times.html)
- UI animation duration: most animations should be about 100–500 ms depending on complexity and distance; 100–400 ms for most cases, with 400 ms already "very slow". Simple feedback ≈100 ms, large modal-style changes 200–300 ms. Animations are far more often too long than too short. — [NN/g: Animation duration](https://nngroup.com/articles/animation-duration)
- Covering latency with acting: Lily "tilts her head or appears to ponder" during processing so the wait looks intentional. — [Rive blog: Duolingo's Lily](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)
- Not blocking the action: Mailchimp's high five appears after the send has happened, framing the action rather than gating it. — [Mailchimp: Designing the Freddie high five](https://mailchimp.com/resources/designing-the-freddie-high-five-animation-for-facebook-ads/)
- A counter-example of a blocking presentation beat: Ocarina of Time freezes other entities during Item Get. — [ZeldaSpeedRuns](https://zeldaspeedruns.com/oot/tech/get-item-manipulation). Skyward Sword mocks the pose at a serious moment. — [TV Tropes: Item Get](https://www.tvtropes.org/pmwiki/pmwiki.php/Main/ItemGet)
- Repeat-press variation:
  - Mailchimp high fives escalate (the hand gets redder) and finally unlock the "Fast Fives" game. — [cur.at oral history](https://cur.at/9AYjk5U?m=web)
  - Mico becomes Clippy after rapid repeated taps. — [Windows Central](https://www.windowscentral.com/artificial-intelligence/microsoft-copilot/microsofts-new-copilot-has-a-secret-it-can-turn-into-clippy-if-you-know-how)
  - Smash retunes how often the special Screen KO appears. — [SmashWiki](https://www.ssbwiki.com/Screen_KO)
  - Lily's randomised idles avoid visible loops. — [Rive blog](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)
- Users stay in control: Ribbit locked its character animation to scroll "so users stay in control". — [Awwwards: Ribbit case study](https://www.awwwards.com/ribbit-case-study.html)
- Reduced motion: WCAG 2.3.3 Animation from Interactions (AAA) requires that motion triggered by interaction can be disabled unless it is essential. Sufficient techniques are CSS `prefers-reduced-motion` (C39) and checking it in JavaScript with `matchMedia` (SCR40). The preference is set at OS level. — [W3C Understanding 2.3.3](https://w3.org/WAI/WCAG21/Understanding/animation-from-interactions); [W3C SCR40](https://www.w3.org/WAI/WCAG22/Techniques/client-side-script/SCR40)
- Cross-browser smoothness: Ribbit abandoned WebGL and spritesheets for PNG sequences because some browsers were not smooth. — [Awwwards: Ribbit case study](https://www.awwwards.com/ribbit-case-study.html). Teddy-style 2D rigs stay small: Lily's whole file is under 1 MB. — [Rive blog](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)
- Viewpoint dependence: anamorphic "leaning out of the frame" only works from particular viewing positions. — [Designboom](https://www.designboom.com/design/3d-cat-cross-shinjuku-vision-tokyo-07-07-2021/)

### Inferences
These are recurring patterns across all the examples, applied to the Contact section:
1. **Frame the action, don't gate it.** Mailchimp, Lily and Ribbit all add character without delaying the real outcome. Start fetching or prefetching the PDF on hover or focus of the résumé button, or prefetch it when the Contact section enters view. The walk→grab→throw then covers network time. Keep the total résumé act to about 1.5–2.5 s, comfortably under the 10-second attention limit and near the 1-second flow limit for each beat. This is my estimate: no source gives a figure for character acts.
2. **Interruptible and skippable.** A second click, Esc, or scrolling away should cut straight to the PDF. Under `prefers-reduced-motion`, skip the walk and do a short crossfade from button to PDF (WCAG 2.3.3).
3. **Watch, don't stare.** Gaze should follow the active field (the Teddy/Yeti grammar) with small anticipations, then glance back at the visitor between bursts of typing. Add a polite look-away on the email field as a gentle nod to the password-covering gag. Make sure every reaction blends (200–500 ms), not snaps.
4. **Swap the object at occlusion.** Following Gertie, the 3D résumé leaves the character's hand, grows toward the camera and fills the screen or motion-blurs, and at that frame the real PDF view takes over. This is the "becomes the PDF" moment.
5. **Vary on repeat.** First press: the full walk, grab and throw. Second press: a shorter variant, for example the character is already nearby, a flick toss or a sigh with a smile. Third or later: a rare gag, for example the résumé hits the "glass" and slides down (Screen KO) or a playful refusal before handing it over. Weighted randomness, as with Rive's Randomize Exit, keeps idles from looping visibly.
6. **Rationed spectacle.** Big fourth-wall moments (screen hits, object to camera) work because they are rare, as Smash's frequency tuning shows. Do not let the throw replay every time.
7. **Layout-aware anchoring (mobile).** The lean contact point (forearm on the card's left edge) must be recomputed from the card's DOM rect on resize. On narrow screens, where a side-lean is impossible because the card spans the width, switch to a different pose, such as sitting on the card's top edge or peeking from behind it, rather than shrinking the desktop pose. The anamorphic-cat case shows that a fixed-viewpoint illusion breaks off-axis.
8. **Quality budget.** The highest-quality examples either pre-render (Ribbit frame sequences, ads) or keep runtime rigs light (Rive files under 1 MB). For "well animated and rendered with high quality", a hybrid of baked hero clips for the throw and a real-time layer for gaze and idles is the pattern these sources point to.

### Gaps
- No empirical study was found on how long a decorative character "act" can run before users get impatient. The numbers above are drawn from general UI response-time and animation-duration guidance, not character-specific research.
- No source was found on mobile-specific layouts for UI-leaning characters. The mobile advice is inference.
- No source was found that measures whether repeat-press variation improves satisfaction. The examples show it is common practice, not that it is proven.
