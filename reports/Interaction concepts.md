# Interaction concepts, section by section

Drafted 2026-12-12 from `reports/Pixar style portfolio interactions.md` (the research) and the site as it stands. Nothing here is built yet. The open questions are at the end; your answers decide which of these go ahead.

**The idea in one line.** He is a *witness*, not a host. He notices what you do (hover, type, send, download, wander off) and reacts mostly with his eyes, brows and head. Big full-body acts are rare, earned and tied to real events. And because this is an AI and computer-vision engineer's portfolio, his signature is being **detected and tracked**: a thin detection box, track ID and confidence score that follow him. No award site the research found uses that language.

## 1. Foundations (built first, because they decide whether every later reaction charms or annoys)

| Piece | What it is | Why first |
|---|---|---|
| **Signal bus** (`src/core/signals.js`) | One shared state object (scroll progress and speed, pointer, active section, hovered or focused element, idle, tab hidden, motion level) and named events: `project:hover`, `diorama:open`, `form:focus`, `form:typing`, `form:success`, `form:error`, `resume:click`, `section:enter`, `tab:return`, `idle:long`. The page emits them; the character and the dioramas listen. Page code never touches three.js objects. | Every contextual reaction below is just a listener on this. |
| **Behaviour layer** (extends `gaze.js` `Attention`) | Today he picks between two targets, your pointer and the camera. This makes it a scored list: pointer, hovered card, the caret in a field, a burst of scrolling, a section that has just appeared, you. Each kind of stimulus wears off when repeated (habituation), big reactions draw on a budget that shrinks if you ignore him, and four states sit on top: Idle, Attending, Reacting, Asleep. Every reaction runs four beats: **notice** (eyes jump), **evaluate** (brow or lid change, sometimes a thinking look up and away), **commit** (head follows, body winds up), **resolve** (settle, hold, look back at you). | Without it, any new clip repeats and nags. |
| **Two-tone motion tokens** (`src/core/motion.js`) | Add `micro` 0.12 s and `short` 0.22 s below the existing 0.4 / 0.7 / 1.1 s. UI feedback (hover, press, filters, form fields, copy-email) becomes calm and fast ("productive"). Only the character and a few moments (contact success, the résumé throw, the hero intro) use the slower, overshooting "expressive" tones. The tokens are mirrored into CSS custom properties so CSS and GSAP agree. | Your fastest token today is what usability research calls "very slow". |
| **Motion control** in the header | "Motion: full / reduced / off", remembered on the device and mapped onto the site's existing off / tap / auto 3D tiers. Reduced keeps fades, focus rings and success ticks; it drops parallax, scrubbed camera moves, cursor followers and his idle acts. | A visible pause for long auto-playing motion is a WCAG Level A requirement, and it doubles as the "dismiss him" switch. |

## 2. The character, section by section

### Hero (pinned scroll sequence, plus the alive and live versions)
- **Detected.** A thin emissive detection box with `person 0.98 · ID 001` follows him: in the live view from the rig's projected bounds, and on the Cycles scroll frames from bounds exported per frame from Blender. The label scrambles like a model output when the box first locks on.
- **Welcome back.** When you return to the tab after 10 s or more, he glances up as if he has just spotted you.
- **Drowsy, then asleep.** After a long idle (about 60 s, then 2–3 min) he gets heavy-lidded, then dozes. Moving the mouse brings a "caught napping" startle. It should be rare enough to feel like a discovery.
- **Clicking him.** It escalates: startle, then a sharper startle, then he gives up and turns away for a while.
- **Returning visitor.** A small nod of recognition, remembered only on the device.
- **Page fix.** Shorten the desktop pin (3.2 screen heights now) or add a "skip to work" link.

### Work: the project dioramas (Retail Analytics, ConstructSafe, FinMind) and catalogue pieces
- **He looks where you look.** When a project gets about 120 ms of hover or keyboard focus, his eyes reach it first, then his head turns, and he returns to you between cards. This only happens while he's on screen; it's the "referential gaze" that research links to better recall.
- **Opening a diorama.** He gives a curious look on open and a thinking look while it loads, instead of a bare spinner.
- **Inside the dioramas** (no character needed):
  - *Train / infer* states for the chapter tours.
  - A confidence-threshold scrub that fades in more boxes as you lower it, each box's opacity set by its score.
  - Overlay glow from an emissive channel only, so the scenes stay clean.
- **Fun cameo (optional):** a small version of him walks into the Retail store among the existing walking people, and the store's cameras pick him up as `ID 001`. It's the "detected" idea carried into your own work.
- **Catalogue cards:** hover intent before media plays, and a card lift on the new `micro` token.

### About
- **Cameo portrait** in a reserved slot, so it can't cover anything. It's made the cheap way (`hero-alive.js` crops of Cycles frames), and his eyes follow the cursor.
- One warm expression when the section first appears.
- Body-copy reveals shorten to 0.6–0.7 s.

### Toolkit and Experience (no character; calm and fast)
- **Toolkit:**
  - chips pop in with the total stagger capped near 0.4 s;
  - filters re-flow smoothly (GSAP Flip) on the `short` token;
  - a small spring jiggle on hover.
- **Experience:**
  - a progress line drawn by the scroll (CSS `view()` timeline);
  - each dot pops as the line reaches it;
  - vertical only.

### Contact
- **He watches you type** (the classic login-yeti trick). His eyes follow the caret along the email field with small reading saccades and look away for a beat when you pause.
- **Nervous at send.** He glances at the button.
- **Celebrates only when the server confirms**, never on the button press, so he can't celebrate a failed send. On an error he gives a sympathetic wince.
- **Page side:**
  - floating labels on `micro`;
  - a soft error shake, which reduced motion drops;
  - the send button morphs into a tick.

### Résumé button
- **On click** he picks the résumé up and tosses it past the camera. It's the paper that squashes and stretches, not him. The download starts at once and is never delayed. It plays once per session, and the other résumé links download as normal.

### Footer and 404
- A sign-off wave when you reach the bottom. The CC BY hair credit lives here too.
- **Later:** a small computer-vision mini-game on the 404 page.

## 3. Which engine performs what

The live three.js rig runs at 10–15 fps at full quality. Eyes, brows, blinks and slow head turns read well at that rate. Fast full-body arcs (the throw, a big wave, a jump) would stutter. So the proposal is to keep the **live rig for eyes, face and head**, and use **pre-rendered Cycles clips** for big body acts. The crop-and-mask pipeline in `hero-alive.js` already makes those cheap. Wherever a diorama is rendering, he isn't live at the same time.

## 4. Suggested order

1. **Foundations:** signal bus, motion tokens, motion control, behaviour layer.
2. **Hero:** the detection box, welcome back, drowsy and asleep, escalating clicks.
3. **Contact and résumé:** typing watch, send, celebration; the résumé throw (a Cycles clip).
4. **Work:** looking where you look, engage and ponder on dioramas; train / infer, the threshold scrub, emissive glow.
5. **The rest:** About cameo, Toolkit and Experience motion, footer wave; path routes for case studies (`/work/<id>` instead of `#/project/<id>`, so search engines can index them); the 404 game.

Each step ends with a preview for your sign-off before the next.

## 5. Decisions (2026-12-12)

1. **Where he lives:** cameo slots (hero, an About portrait, a Contact corner, the footer), in reserved layout space.
2. **Engine split:** the live rig for eyes, face and head; pre-rendered Cycles clips for big body acts.
3. **Signature:** all three: detected and tracked, the résumé throw, and pointing at projects.
4. **Speech:** small text bubbles, short and occasional, placed where they never cover content.
5. **Tone:** expressive overshoot on the character and a few moments only; the UI stays calm and fast.
6. **Default motion level:** full, with a visible Motion: full / reduced / off switch in the header.
7. **Sound:** none.
8. **Memory:** returning-visitor recognition plus a few secrets (escalating clicks, easter eggs, a 404 computer-vision game), kept only on the visitor's device.
