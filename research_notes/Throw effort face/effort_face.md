# Effort and power on the face during an overhand throw

Written for keying on the portfolio rig (close, jaw, smile_L/R, cheek_L/R, squint_L/R, brow_up_L/R, blink, gaze).
Legend: [S] = backed by a cited source. [C] = common animation craft / my synthesis, not directly sourced. [E] = my numeric estimate, tune by eye.
Honest caveat: I found no single source that gives frame counts for an effort face in a throw. Frame numbers below are estimates built from the 24 fps beats you gave.

## 1. What the sources actually support

- Perceived exertion on the face is mostly carried by MOUTH OPEN and JAW DROP. In a 113-person incremental cycling test, mouth open (AU25-like) explained ~16% of within-person variance in effort ratings (r=.70) and jaw drop ~5% (r=.51). Brow/lip-press were tested but were weaker predictors. [S] https://pmc.ncbi.nlm.nih.gov/articles/PMC7012425
- Resistance-exercise study: AU12 (lip corner puller) rose from first to last rep at both 50% and 85% 1RM, and was higher at 85% on the first rep. So a pulled-back, grimacing "smile" is part of real strain; it is not only happiness. [S] https://pmc.ncbi.nlm.nih.gov/articles/PMC6298643 (small study, 11 men, only AU12 scored)
- Strain/pain faces share AU4 (brow lowerer, corrugator: brows lowered and pulled together), lid tightening and upper-lip raise. Effort and pain overlap; that is the root of the "looks in pain" mistake. [S] pain AU table https://pmc.ncbi.nlm.nih.gov/articles/PMC7347182/table/pone.0235545.t001 ; FACS visual reference https://facsref.ucsd.edu/
- Athletes in peak moments show strongly coded expressions; winners smiled right after the final match (13 of 14 gold medallists), i.e. a satisfied grin AFTER effort is natural. [S] https://www.apa.org/monitor/nov06/expressions ; https://link.springer.com/article/10.1007/s10919-009-0071-4
- FACS describes which AUs occur, not their intensity. So intensity numbers are always the animator's call. [S] https://en.wikipedia.org/wiki/Facial_Action_Coding_System

Animation-side sources (general, not throw-specific):
- Anticipation can be a breath, weight shift, glance or grip change, and a throw coil keeps head and eyes locked on the target while the torso turns away. [S] https://cursa.app/en/page/anticipation-and-clear-intent-preparing-the-audience-for-motion ; face-as-breath-before-a-dive: https://brush.ninja/glossary/animation/anticipation
- Hold after the wind-up makes the pitch readable (Toon Boom): https://learn.toonboom.com/modules/animation-principles/topic/anticipation-principle
- Emotion starts with the body pose; face polish comes after (Animation Mentor): https://www.animationmentor.com/?p=99675
- Face expressions are usually not given overlap/anticipation except when exaggerated (Blender book): https://www.oreilly.com/library/view/animating-with-blender/9780080928111/9780080928111_ch11lev2sec8.html
- Determined/focused look = eye area compresses inward, brows angled down, whole eye mask squashes/stretches (AnimSchool): https://blog.animschool.edu/tag/facial-expressions/ ; also warns not to copy real expressions literally.
- Bloop has dedicated lessons on exertion mouth shapes (breathing, clenched teeth) and eyes/eyebrows: https://www.bloopanimation.com/lesson/mouth-shapes-2 , https://www.bloopanimation.com/lesson/eyes-and-eyebrows-2
- Appeal in facial animation: https://www.cgchannel.com/2023/04/5-expert-tips-to-bring-appeal-to-your-facial-animation
- Timing reference book: Whitaker & Halas, Timing for Animation (cited at https://en.wikipedia.org/wiki/Anticipation_(animation)).
- I could not open the Animation Mentor facial-expressions tutorial (403) or find Pixar/Disney throw breakdowns with numbers. Pixar-style claims below are [C].

## 2. Why the current face reads casual

A smile (smile up, cheeks up) is the "friendly, relaxed" signal. Smile at wind-up tells the viewer no load. Big open grin at release reads delighted/playful, not forceful. The fix: replace the smile with a determined, compressed face during the load, and move the mouth from "happy open" to "exhale open".

## 3. Per-phase recommendations (24 fps, your frame numbers)

Control values 0..1. Mark: all [E] unless noted.

### Frame 69, "show you" (friendly)
Keep the friendly smile: smile 0.5, cheek 0.3, brows up 0.2, gaze to camera. This is the contrast baseline; the shift to effort reads stronger because he was friendly first. [C]

### 69 -> 77, wind-up / anticipation
- Beat 1 (about f70-72): inhale and set. Mouth closes (close 0.8), smile drops to ~0.0-0.1 (do not go negative yet), brows go from up to neutral then slightly down. Optional: tiny pre-blink or brief blink 0.6 at f71-72 (hides the pop, reads as "focus"). [C][E]
- By f77: "the load". Smile ~0 to -0.2 (corners pressed/slightly down = lip press look), close 1.0 or jaw 0.05, squint 0.4-0.5 (lids tighten, AU7), cheek 0.2-0.3 (keeps the eye mask compressed, not grim), brows DOWN and in (AU4; with only brow_up this means brow_up at -0.3 to -0.4 if the control allows negatives, else 0). Gaze: locked on the camera/target, no wandering. Head slightly down/chin tucked, eyes looking up under the brows reads as "aiming". [C][E]
- Face reaches its set pose about 2-3 frames before the arm is fully cocked (f74-75) and then holds. Face can lead the body slightly; it should not be a late arrival. [C]

### 77 -> 81, stride (the load/peak tension)
Hold the set face; add a small build (+0.1 on squint, brow lowering, lip press), not a new pose. Optionally a nostril flare / jaw clench pulse at f79-81. A held, slowly tightening face is what says "stored power". Do not blink here. Eyes on target. [C][E]

### 81 -> 84, release
- Face SNAPS with the body, not after it. Sequence: f81-82 tension max (squint 0.6-0.7, brows lowest). f83-84 mouth blows open: jaw 0.5-0.7 (an "HUP/HAH" exhale), teeth visible if the rig allows, corners pulled back and slightly down/horizontal rather than up (smile -0.1 to +0.1, never a happy grin). Keep squint 0.5-0.7 and brows low through the open mouth: tight eyes + open mouth = effort shout; wide eyes + open mouth = surprise/joy. [S for mouth-open/jaw-drop as the strongest effort cue; C for the rest]
- Mouth change in 2 frames (f82->f84), i.e. a fast pop; the eye/brow hold is what keeps it from looking like a laugh. [E]
- Breath: inhale during wind-up, exhale/grunt at release. If there is audio, the vocal peak lands on f83-85. [C]
- Optional: one-frame blink right at f84-85 (eyes closing on the whip is a natural reflex and sells force; keep it to 2-3 frames). [C][E]

### 84 -> 90, follow-through
Hold the effort face for ~3-4 frames after release (to about f87-88): mouth still open but jaw easing 0.7 -> 0.4, squint easing 0.6 -> 0.4, gaze follows the thrown paper for a beat (or stays on camera, your call; following the paper is more natural). Face drags slightly behind the body (overlap, ~2 frames). [C][E]

### 90 -> 99, recover
- f90-93: exhale finishes, jaw closes toward 0.1, brows release to neutral/slightly up, squint 0.3 -> 0.1. A small breath/relief.
- f93-99: smile returns, ramping 0 -> 0.5-0.7 with cheek 0.4. Satisfied/proud grin is allowed AFTER the arm has finished sweeping, roughly 6-9 frames (0.25-0.4 s) after release, not before. Late smile = "I meant it" (supported by athletes smiling after effort, [S] above). Gaze back to the camera at ~f96-99. [E]
- Summary of timings: face change into effort ~6-8 frames; release mouth pop 2 frames; effort hold after release 3-4 frames; relax 4-6 frames; smile re-onset ≥ f93. [E]

## 4. Pixar-style appeal: pushing effort without angry / pain / constipated

[C] (general craft knowledge, no source with numbers)
- Angry vs effort: anger = brows down AND eyes staring wide with mouth frown/lip tight, held steadily at the viewer. Effort = eyes squinted from BELOW (lower lid up, cheek up), brows lowered but mouth is open or pulled wide, and it is temporary and rhythmic with the body. So keep cheek/squint up and make the mouth do an exhale.
- Pain: eyes tightly shut, brow inner corners pulled UP (sadness-brow), upper lip raised, mouth stretched square. Avoid closing the eyes for more than the 2-3 frame release blink, and keep the brow inners DOWN, not up.
- Constipated: held lip-press + brow knit + puffed cheeks over many frames with no mouth release. Avoid by (a) keeping the held tension short (about 4-6 frames of peak) and (b) releasing into the open-mouth exhale.
- Still casual: usually asymmetric to nothing; face too soft, smile remnants. Remove ALL smile in the load; do not rely on the arm alone.
- Appeal tricks: asymmetry (one brow slightly lower, mouth corner pulled more on one side, e.g. 0.1-0.2 difference), a clean big shape in the eyebrow/eyelid line that reads at thumbnail size on a big head, brief and pose-to-pose, strong silhouette of the jaw opening. Because the head is a third of body height, read the face from 3 m away: the key reads are brow angle, eye squint and mouth open/closed.
- Moustache/goatee: lip tension is hard to see under a moustache, so rely on jaw open, brow, and eye squint (not lip press) for the read. Same for teeth: a visible upper-teeth bar in the release is the cheapest strong read.

## 5. Extra controls ranked by value

1. brow_lower / brow_down (AU4, corrugator; separate L/R, or allow negative brow_up). Biggest single change from "smile" to "determined". Without it, the face cannot go from friendly to focused. (If brow_up goes negative, that is enough.)
2. Mouth open shape with corners pulled back ("exhale" / lip stretcher AU20 blended into jaw AU26/27). The exertion-open mouth is the best-supported cue in the research ([S] PMC7012425). Cheap workaround: jaw 0.6 + smile ~0 + squint high.
3. Lip press / lip tighten (AU23/24) for the wind-up and stride. Lower priority than 1-2; hidden somewhat by the moustache. Workaround: close 1.0 + smile slightly negative.
4. Teeth clench / upper-teeth bar (AU10, with jaw slightly open). A strong effort read, and the second best for the release grimace. Add if you add one mouth shape.
5. Nose wrinkle / nostril flare (AU9 / AU38). Nice finishing detail; low priority.
6. Lip funnel ("hoo" / puff). Only if you want a blown-breath exhale after the throw (for a follow-through breath); low priority.
7. Head/neck: chin tuck and slight head shake at release are body-rig, not face, but they add much of the "power" read for free.

Without adding anything you can already do ~70%: smile 0 / slightly negative, squint 0.5, cheek 0.25, brow_up 0, gaze locked, then jaw pop at release. Adding brow_lower alone gets you most of the remaining 30%.

## 6. Quick keying table (estimates [E])

| Frame | smile | jaw | close | squint | cheek | brow_up (neg = lowered) | blink | gaze |
|---|---|---|---|---|---|---|---|---|
| 69 | 0.5 | 0.05 | 0.3 | 0.1 | 0.3 | +0.2 | 0 | camera |
| 72 | 0.1 | 0 | 0.8 | 0.2 | 0.1 | 0 | 0.5 blink | camera |
| 75-77 | -0.1 | 0 | 1.0 | 0.45 | 0.25 | -0.35 | 0 | camera/target |
| 79-81 | -0.15 | 0.05 | 1.0 | 0.6 | 0.3 | -0.45 | 0 | target |
| 83-84 | 0.05 | 0.6 | 0 | 0.65 | 0.3 | -0.4 | 0.3-0.5 (2-3 f) | target |
| 87-88 | 0.0 | 0.4 | 0.1 | 0.4 | 0.2 | -0.15 | 0 | follows paper |
| 93 | 0.2 | 0.1 | 0.6 | 0.2 | 0.25 | 0 | 0 | camera |
| 99 | 0.6 | 0.05 | 0.3 | 0.3 | 0.4 | +0.2 | 0 | camera |

Test: scrub the shot muted at half-size. If frame 77 does not look "braced" in a still, push squint and brow first, then remove smile residue, not the mouth.
