# Lean idle, push-off, settle-back, pickup: timing and posing rules (24 fps)

Source quality note: web search found NO dedicated tutorial on wall-lean idles or push-offs, and could not retrieve Jonathan Cooper / gameanim.com, Animation Mentor's moving-hold page (403), the GamesRadar idle article (empty), or anything from Neistadt/Haas/Roy/11 Second Club/iAnimate. Lean-specific numbers below are therefore mostly ESTIMATES derived from general principles in the cited sources and standard animation practice; they are marked [EST].

## 1. Lean idle loop (subtle, alive)

### Takeaway
Keep the lean alive with a layered, low-amplitude base (breath), a slow weight settle into the arm, and one rare secondary event (foot adjust/tap) per loop; stagger overlap hips to chest to head by 2-3 frames and match pose AND velocity at the loop seam.

### Cited Findings
- Breathing travel for a realistic character is about 1-2 cm vertical on chest/shoulders, "no more"; relaxed rate 15-20 breaths/min (a 3-4 s cycle); head bob only a few millimetres following breath. — [MoCap Online idle guide](https://mocaponline.com/blogs/mocap-news/idle-animation-game-dev-guide)
- Foot-to-foot weight shift: one cycle every 4-8 s; simple idle 2-4 s; complex idle with weight shift 8-12 s; fidgets timer-based about every 30-60 s in games. — [MoCap Online](https://mocaponline.com/blogs/mocap-news/idle-animation-game-dev-guide)
- Loop-seam rules: last frame = first frame, match joint VELOCITIES not just poses, test at 0.5x/1x/2x, watch shoulder pop, finger curl and foot slip. — [MoCap Online](https://mocaponline.com/blogs/mocap-news/idle-animation-game-dev-guide)
- Breathing starts in the belly and travels up the chest like a wave with delay; inhale slower than exhale; enable cycle in the graph editor so first/last frames match, then fix pops. — [Animation Mentor breathing blog](https://www.animationmentor.com/?p=87282)
- Layer the idle: base breathing layer, then a secondary (slight head motion, accessories), vary timing/frequency, add a macro variation over 3-6 loops, never repeat the same fidget back to back, overlap fidgets so the character is never fully still (hides the loop point). — [AnimSchool: Breathing Life into Idle Animations](https://blog.animschool.edu/2024/06/14/breathing-life-into-idle-animations)
- Moving holds break into four categories: momentum, breathing, eye darts, head support; overshoot the key pose then settle; the eyes carry much of a hold and limb overlap helps. — [AnimSchool moving holds tag](https://blog.animschool.edu/tag/moving-holds/); [Animation Mentor snippet via search](https://animationmentor.com/blog/why-all-animators-need-to-master-the-moving-hold)
- Overlap: hips drive, motion travels up spine into arms; neck/head/chest lag 2-3 frames. — [AnimSchool](https://blog.animschool.edu/2024/06/14/breathing-life-into-idle-animations); [UAL student blog](https://yufeizheng.myblog.arts.ac.uk/2021/05/01/week2-idle-animation/)
- Production idle sets use base loop + additive fidget layers, including leaning idles as base loops. — [MoCap Online](https://mocaponline.com/blogs/mocap-news/idle-animation-game-dev-guide)

### Inferences (numbers are [EST], scaled for a big-headed stylized character; breath amplitude in the cited guide is for a realistic human so scale to his ~1/3-height head and stylization)
- Loop: 12 s = 288 frames (as already settled). Breath period ~96 frames (4 s), 3 breaths per loop, inhale about 56 frames, exhale about 40 (inhale slower). Do NOT make the three breaths identical: vary amplitude 100%/80%/110%.
- Breath amplitude: chest/shoulder rise ~1-1.5 cm real-human-equivalent, i.e. about 1-1.5 degrees chest pitch back plus ~0.5-1 degree shoulder rise. Spine chain peak times staggered: pelvis 0, belly +2, chest +4, shoulders +5, head +6-7 frames. Head counter-tilt <=0.5 degree.
- Weight settle into arm: at about frame 100 (after breath 1) ease the torso an extra 1-2 degrees into the wall over ~48 frames (ease in/out), hold ~30 frames, return ~60 frames. Forearm contact point stays pinned (IK) while elbow/shoulder absorb. The lean should feel like gravity pressing, not muscle.
- Hip sway: pelvis lateral shift 1-2 cm and 1-2 degrees roll, once per loop (~144-frame half cycle), peaking 2-4 frames after the weight settle (overlap), standing foot stays planted.
- Foot event: ONE per loop, never two. Option A: tap of the crossed (top) foot, 2 taps of ~5-6 frames each (down 2, up 3-4), toe-tip pivot only, 8-12 degrees ankle, ~10 frames total; Option B: slow ankle un-cross-and-recross (~36-48 frames) at most every 2nd loop (macro variation, 24 s+). Place it at frame ~190-230 where the body is in the "return" phase so it is masked. The tapping foot needs a visible unweighting of that leg (small hip drop on the planted side, 1 degree).
- Free arm: hand hangs or in pocket, 0.5-1 degree pendulum drift following breath with +6-8 frame lag; fingers 1-2 frames behind wrist.
- Head/eyes (live-driven): body should give the head 'home' position drift of ~1-2 degrees yaw over 60-100 frames toward the fields as additive base; do not add body head-bob that fights the live driver. Keep neck chain base motion under 1 degree so live gaze reads as the main life.
- Seamless loop: make every channel's cycle length divide 288 (96, 144, 288) so curves are periodic; use cycle/periodic extrapolation; copy frame 0 to frame 288; verify velocity continuity; place the foot event so its curves are flat at the seam.
- Game "lean idles" (Mixamo, TLOU/Uncharted wall leans) could not be sourced; claim only that games typically use a base loop plus additive fidgets (source above), with transitions authored as separate in/out clips.

### Gaps
- No source found for amplitude of lean idles in TLOU/Uncharted/Mixamo or for crossed-ankle taps specifically.
- Jonathan Cooper's Game Anim material (idles, transitions) not retrievable by search.

## 2. Push-off from forearm lean into first walk step

### Takeaway
Sequence is anticipation (small), push through the forearm, weight returns over the planted leg, uncross by stepping the BACK/bottom foot out directly as step 1 (no separate uncross-then-walk), arm leaves the wall last-ish with drag, head leads then settles. Total about 20-26 frames to the first contact.

### Cited Findings
- Mechanical actions are blocked as anticipation (loads the body), action (transfers force), settle (absorbs); hips initiate and spine follows ("pelvis-first pass"). — [Cursa body-mechanics mini-shots](https://cursa.app/en/page/character-animation-starter-kit-body-mechanics-mini-shots-lift-push-sit-and-stop)
- Push: set traction first, hips drive and shoulders follow; arms alone is a mistake; load-bearing foot locked during force; motivate any foot repositioning with a visible unweighting (heel lift, toe pivot, step). — [Cursa](https://cursa.app/en/page/character-animation-starter-kit-body-mechanics-mini-shots-lift-push-sit-and-stop)
- Reference stand/sit timing at 24 fps: 18-28 frames total (anticipation 6-10, action 8-12, settle 4-6). — [Cursa](https://cursa.app/en/page/character-animation-starter-kit-body-mechanics-mini-shots-lift-push-sit-and-stop)
- Games: transitions between states cause discontinuities to be masked; recommend separate exit variants (quick vs cautious) for cover exits. — [MoCap Online TPS guide](https://mocaponline.com/blogs/mocap-news/third-person-shooter-animation-guide)

### Inferences ([EST] beat table, 24 fps, frame 0 = last idle frame; start from a frame where idle curves are mid-weight, not necessarily frame 0 of loop; blend into it over 6 frames)
- Which foot: the foot that will not be the pivot. Ankles crossed: top (front) foot is the weight-free one, bottom (back) foot bears weight. Walking away to his RIGHT with LEFT forearm on card: push-off foot logic: bearing foot (bottom) stays, and the top foot unhooks and steps out to the right as step 1 (cheapest, since it is already unweighted). Step 1 therefore lands on that foot; the former bearing foot leaves for step 2.
- Beats:
  - 0-6 f (6): Anticipation. Settle slightly further into the wall (extra 1-2 degrees lean, shoulder drops 1 cm), head turns toward the résumé/destination (eyes lead 2-3 f ahead of head). Breath gets held (chest up slightly).
  - 6-10 f (4): Push. Forearm presses (elbow extends 10-15 degrees, shoulder pushes), torso rotates away from the wall; hips move laterally off the wall over the bearing foot. Fast out of anticipation, ease into the next beat.
  - 8-14 f: Top foot uncrosses: heel lifts first, then toe swings out along an arc (knee leads, foot trails); do not slide it flat. Foot goes to ground contact for step 1 at about f 16-20.
  - 10-16 f: Forearm leaves wall: hand lags (drag) 2-3 frames behind forearm; fingers peel last; hand follows through a small arc and swings back as the free arm of the walk. Keep the hand pinned (IK) until its release frame, then unpin and bake.
  - 14-24 f: Body upright over the stepping leg: weight transfer; torso rotates to face walk direction; the lean angle (e.g. 8-12 degrees) is resolved by ~f 20; torso 2-3 f lag then settle, head 4-5 f lag; head overshoot 1-2 degrees upright then settle.
  - ~f 20-24: first contact of step 1 (walk step 12-14 f then continues). The push-off flows into the walk's passing pose, not a stand-still.
- Avoid: pushing with arm only; crossed feet unhooking symmetrically (both moving) which reads as a hop; stopping upright before walking (a "T-pose stop").
- Overlap/follow-through: head and free arm take 2-4 f lag; one visible small breath-out at ~f 14 reads as a relief.

### Gaps
- No tutorial on pushing off a wall or uncrossing legs found; all beat numbers are estimates (anchored on Cursa's 18-28 f and 6-10 / 8-12 / 4-6 split).

## 3. Walk back and settle into the lean

### Takeaway
Reverse of the push-off but slower and with deceleration: shorten the last step, turn the body to the wall, place the forearm gently, absorb weight over 10-16 frames with a damped settle (small overshoot into the wall), and cross the ankle last as a moving hold.

### Cited Findings
- Stops: the braking foot plant is the brake; do not freeze the body before the foot plant; too much settle reads as wobble, too little as robotic; define a clear contact frame (1-3 f settle). — [Cursa](https://cursa.app/en/page/character-animation-starter-kit-body-mechanics-mini-shots-lift-push-sit-and-stop)
- Motion-matching guidance: stop for a minimum of about one second in authoring, extend start/plant animations. — [Motion matching authoring guide](https://motion-matching-for-unity.readthedocs.io/en/latest/Motion%20Matching%20-%20Guide%20for%20Animation%20Authoring.pdf)
- Moving hold with overshoot pose then settle. — [Animation Mentor](https://animationmentor.com/blog/why-all-animators-need-to-master-the-moving-hold)

### Inferences ([EST], 24 fps)
- Last two steps get 14-16 f each (vs 12-14) with decreasing stride (about 80%, then 60%); no snap.
- Turn: pelvis turns first over last step, then shoulders, head leads (head arrives 3-4 f before the body): about 10-12 f total.
- Reach: free arm reaches or hand nears the card 4-6 f before touching; forearm placement is a soft contact; hand contacts first with fingertips, then forearm lays on (3-4 f).
- Weight fall: body leans in over 12-16 f ease-in (accelerating then absorbed by the arm), overshoot 1-2 degrees beyond final lean, then settle back over 6-8 f; shoulder rises ~1 cm as the arm takes load.
- Cross ankles: starting ~6 f after forearm contact, the free foot lifts and crosses over in an arc over 10-14 f, toe touch then heel lowers, weight transfers with hip shift 1-2 cm. Total approach-to-hold about 56-70 f (~2.5-3 s).
- Settle: blend into the idle loop at a frame where curves are mid-breath (inhale beginning), so no extra breath pop; fade the settle overshoot into the idle's weight-settle curve.

### Gaps
- No specific source for approach-to-wall timing; estimates only.

## 4. Smoothness and avoiding jitter

### Takeaway
Block pose-to-pose with stepped keys, add breakdowns for arcs, then spline and clean curves; avoid linear interpolation, Euler flips and loop-seam pops; use IK for planted feet and the wall hand and bake to FK.

### Cited Findings
- Euler-angle curves have discontinuities (many-to-one mapping), fixed in Maya/C4D by an Euler filter that is applied to whole curves; linear interpolation can make joints "wig out" that looked fine stepped. — [Wikipedia Euler filter](https://en.wikipedia.org/wiki/Euler_filter); [Blender dev T47554](https://developer.blender.org/T47554); [Blender Artists](https://blenderartists.org/t/im-looking-for-a-euler-filter-in-blender/1535685)
- Fix arcs by adjusting breakdown poses and tangents (weighted tangents) rather than adding fix keys on every other frame, which creates jitter in another view. — [Cursa arcs and path of action](https://cursa.app/en/page/arcs-and-path-of-action-clean-trajectories-in-3d-space)
- Loop pops: match first/last frames and velocities; feet slip and shoulder pop are the typical offenders. — [MoCap Online](https://mocaponline.com/blogs/mocap-news/idle-animation-game-dev-guide)
- Feet drifting during force: lock load-bearing foot; mark contact frame range. — [Cursa](https://cursa.app/en/page/character-animation-starter-kit-body-mechanics-mini-shots-lift-push-sit-and-stop)

### Inferences
- Use quaternion or XYZ with a continuity pass for rotations; convert to continuous euler (unwrap) before keying/baking for the web (important when baking to FK for a glTF/runtime).
- Do not key every frame; key extremes + breakdowns on 4s/6s for idle, then splined; hold-with-drift keys instead of dead holds (moving hold: 1-2 degrees of slow drift).
- Ease: slow-in/slow-out on all body-weight moves; arms/hands/feet use more overlap lag (2-4 f) than the torso; head last.
- IK-pin: wall forearm/hand and standing foot pinned during lean, release at specific frames; bake IK to FK; check foot slip per contact range.
- Baking checklist: sample at 24 fps (not 30), unwrap rotations, compare last frame to first for loops, avoid scale keys.

### Gaps
- No sourced guidance on blocking-to-spline workflow or slow-in/slow-out spacing from the named educators (Neistadt, Haas, Roy, 11 Second Club) found.

## 5. Picking up the résumé two steps away

### Takeaway
For a stylized, big-headed, short-legged character, a deep knee bend (squat, one foot slightly ahead, head looking at the object) reads best and survives the proportions; flow the walk into it by lowering the pelvis during the last step, no stop.

### Cited Findings
- A hip hinge folds at the hips with a mostly straight leg; a squat bends knees and sinks hips; the distinction maps onto animation poses. — [Stoop vs Hip Hinge vs Squat](https://apricot-dinosaur-cdds.squarespace.com/blog/stoop-vs-hip-hinge-vs-squat)
- A student pickup animation read robotic until the head looked at the object, the arm lowered with it, and fingers bent on contact. — [UAL student blog](https://blogs.ulster.ac.uk/rachelmartinn/?p=279)
- Lifts: hands contact before the object moves; hips lower slightly before the object rises; heavy object responds a few frames late. — [Cursa](https://cursa.app/en/page/character-animation-starter-kit-body-mechanics-mini-shots-lift-push-sit-and-stop)

### Inferences ([EST])
- Big head (1/3 height) plus short legs makes a hip hinge look like a top-heavy fall; a knee bend with a slight forward torso (about 30-40 degrees) and one-knee-down only if you want a dramatic read. Pick: squat with staggered feet, near knee lower.
- Flow: step 2 shortens (14 f), pelvis starts dropping at the heel-strike of step 2, head looks down 4-6 f before hands arrive; reach hand arcs down during the passing pose; grab on about f 16-20 after step 2 contact; 2-4 f hold on the grab (contact), then rise as the next anticipation for the throw. Crouch down about 10-14 f.
- Keep the planted foot pinned (IK) through the crouch and grab.

### Gaps
- No definitive animation-specific comparison of squat vs hinge found.

## Reference list (checked)
- [Animation Mentor breathing blog](https://www.animationmentor.com/?p=87282); [AnimSchool: idles](https://blog.animschool.edu/2024/06/14/breathing-life-into-idle-animations); [AnimSchool moving holds](https://blog.animschool.edu/tag/moving-holds/); [MoCap Online idle guide](https://mocaponline.com/blogs/mocap-news/idle-animation-game-dev-guide); [Cursa mechanics](https://cursa.app/en/page/character-animation-starter-kit-body-mechanics-mini-shots-lift-push-sit-and-stop).
- Not retrieved (worth the user visiting directly): Jonathan Cooper's gameanim.com and Game Anim book; Animator's Survival Kit (moving hold, weight, overlap chapters); Sir Wade Neistadt, Jean-Denis Haas, Kenny Roy, 11 Second Club breakdowns.
