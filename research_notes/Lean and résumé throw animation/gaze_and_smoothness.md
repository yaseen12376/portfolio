# Gaze behaviour and motion smoothness for a character watching a visitor fill in a contact form

Scope: (1) what a person's eyes and head actually do while watching someone write or type beside them, and (2) how to render that smoothly, live (three.js WebGPU, springs, temporal accumulation) and pre-rendered (phones and fallback). Numbers come with citations. Anything without a source is marked as an inference or listed under Gaps. Research date: 2026-12-12.

Note on access: the Andrist ICMI/CHI 2012 PDFs and the Macdonald & Tatler 2018 PDF were binary-only to the fetch tool. Their text was pulled out locally and the numbers below were read from it directly. Several PMC pages returned a bot-check page and could not be read.

---

## Q1. Behaviour: what an observer's eyes and head do while watching someone fill in a form next to them

### Takeaway
A watcher does not track the caret letter by letter. The eyes jump about 2° at a time (7–9 characters), dwell around 200–300 ms per fixation, and tend to land ahead of the hand or text at its goal. The head barely moves for gaze shifts under about 20–25°, so following text on a form is mostly an eyes-only job. Looks back at a working partner's face are rare (about 2–4% of task time) and short (about 0.5–0.75 s). They cluster at moments of communication, such as an instruction or the end of an utterance, and these are the "pauses". Blinks drop to about a quarter of the resting rate while reading. They tend to ride on large gaze shifts, which is a free way to mask a form-to-face transition.

### Cited Findings

**Reading-like eye movements (what "looking at the text" looks like)**
- In reading, fixations typically last 200–300 ms (range 50–500 ms). Saccades move the eyes forward 7–9 character spaces, about 2°. Saccade length in characters stays constant when viewing distance or font size changes — [Pitt (Perfetti) course summary of Rayner's work](https://sites.pitt.edu/~perfetti/Eye%20Movements%20During%20Reading.htm); review source: [Rayner 1998, Psychological Bulletin, "Eye movements in reading and information processing: 20 years of research"](https://pubmed.ncbi.nlm.nih.gov/9849112/)
- An average reading fixation of 250 ms is the standard modelling value, after Rayner 1978 — [Schotter, Angele & Rayner 2012, Attention, Perception & Psychophysics](https://link.springer.com/content/pdf/10.3758/s13414-011-0219-2.pdf)
- A 2° reading saccade takes about 30 ms — [Rayner 2009, 35th Bartlett Lecture, "Eye movements and attention in reading, scene perception, and visual search"](https://pages.ucsd.edu/~bkbergen/cogs200/Rayner-Bartlett.pdf)
- When text gets harder, mean fixation duration rises and so does the number of regressions (backward saccades) — [Pitt summary](https://sites.pitt.edu/~perfetti/Eye%20Movements%20During%20Reading.htm)

**Saccade kinematics (the "main sequence")**
- Rule of thumb: duration ≈ 2.2 ms/° × amplitude + 21 ms. Peak velocity ≈ 500°/s × (1 − e^(−A/14)) — [arXiv 1906.07183 (eye-gaze metrics for ADHD)](https://arxiv.org/pdf/1906.07183)
- Linear main-sequence fits use an intercept of 20–30 ms, for example Collewijn's a = 23 ms and b = 2.7 ms/°. No methodological consensus exists on how to measure the main sequence — [Gibaldi & Sabatini 2021, Behavior Research Methods, "The saccade main sequence revised"](https://link.springer.com/10.3758/s13428-020-01388-2)
- Worked numbers from those fits: a 2° reading saccade lasts about 25 ms. An 8° saccade lasts about 39 ms and peaks near 217°/s. A 30° saccade lasts about 87 ms and peaks near 440°/s. These are calculations from the formula above, not separately measured.

**How observers follow a hand or writer: proactive, not reactive**
- When watching someone else act, observers fixate the goal location before the hand arrives. They do the same when performing the action themselves, so gaze is predictive rather than pure visual tracking — [Flanagan & Johansson 2003, Nature, "Action plans used in action observation"](https://www.nature.com/articles/nature01861)
- In a computational model of action observation, saccades become proactive whenever context allows accurate prediction. Uncertainty switches the observer to a reactive strategy that tracks the movement — [computational action-observation model, Cortex 2017 (UCL repository; authors not verified this session)](https://discovery-pp.ucl.ac.uk/id/eprint/1543320/1/1-s2.0-S0010945217300308-main.pdf)

**Smooth pursuit vs catch-up saccades (for a moving target such as the caret)**
- Catch-up saccades are less likely when the eye-crossing time is 40–180 ms. Eye-crossing time is the time pursuit alone would need to land on the target: −position error ÷ retinal slip (de Brouwer et al.) — [Nachmani et al. 2020, eNeuro, "Predicted position error triggers catch-up saccades during sustained smooth pursuit"](https://pmc.ncbi.nlm.nih.gov/articles/PMC6964921/)
- The saccade-or-not decision trades sustained position error against the brief loss of vision during a saccade (saccadic suppression). The paper models the trigger as a confidence threshold on predicted future error — [Nachmani et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC6964921/)

**Glancing back at the partner's face during a shared task**
- In a natural collaborative task (two people baking in a real kitchen, both wearing eye trackers), partner gaze filled only 1.8–3.7% of task time. Mean partner-gaze instances lasted 540–740 ms: 660/740 ms with defined roles and 560/540 ms without. Participants were more likely than not to look at their partner when receiving an instruction — [Macdonald & Tatler 2018, QJEP, "Gaze in a real-world social interaction: a dual eye-tracking study"](https://researchonline.ljmu.ac.uk/id/eprint/12350/)
- Same study: when one person fixated an object, the partner joined that object (shared gaze) 713–1,227 ms later on average. The lag was shorter with defined roles (713–833 ms) than without (1,033–1,227 ms). Shared gaze covered 21–26% of task time — [Macdonald & Tatler 2018](https://researchonline.ljmu.ac.uk/id/eprint/12350/)
- In conversation, speakers look at a listener 20–65% of the time and listeners look at a speaker 30–80%. Speakers look at their partner as they are about to end a phrase (Kendon 1967) — [Ho, Foulsham & Kingstone 2015, PLoS ONE, "Speaking and listening with the eyes"](https://pmc.ncbi.nlm.nih.gov/articles/PMC4550266)
- People look at faces far less when the other person is actually present than lab studies with static images suggest (Laidlaw et al. 2011, as discussed in Macdonald & Tatler) — [Macdonald & Tatler 2018](https://researchonline.ljmu.ac.uk/id/eprint/12350/)

**Eye-head coordination**
- Andrist et al. head-eye model:
  - Head latency relative to eye onset is sampled between −100 ms (head-first) and +100 ms (eyes-first).
  - Eyes lead the head most often for visual targets. The head leads more often for auditory targets.
  - Human oculomotor range (OMR) is 45–55°. The effective OMR shrinks when the eyes start near centre (OMR_eff = OMR·(IEP/360 + 0.75)) and as head velocity rises (OMR_eff = OMR_IEP·(−HV/600 + 1)).
  - Eye peak velocity grows with amplitude and saturates near 500°/s at or beyond the OMR. Head peak velocity also grows with amplitude: a 24° gaze shift gives about 50°/s head peak.
  - Eyes and head both follow an ease-in/ease-out velocity profile, written as a function of the fraction of the shift completed, g: V = 2·Vmax·g for g < 0.5, and V = 4·Vmax·g² − 8·Vmax·g + 4·Vmax for g ≥ 0.5.
  - After the eyes reach the target, the VOR counter-rotates them while the head finishes.
  - Head alignment runs from 0% (the head stops when the eyes arrive) to 100% (the head turns all the way to the target).
  - Idle gaze uses the Lee et al. "Eyes Alive" saccade model. Gaze-evoked and idle blinks follow Peters.
  - In the user study, these gaze shifts communicated targets as accurately as real humans and were rated more natural than the head-propensity model.
  - Source: [Andrist, Pejsa, Mutlu & Gleicher 2012, ICMI GazeIn workshop, "A head-eye coordination model for animating gaze shifts of virtual characters"](https://pages.cs.wisc.edu/~bilge/pubs/2012/ICMI12-W-Andrist.pdf)
- Head alignment is highly individual. Andrist et al. suggest "affiliative" gaze: high head alignment toward the conversational partner and low toward everything else. "Referential" gaze is the reverse: high head alignment toward the thing being referred to. Partial alignment is a slerp between the two — [Andrist et al. 2012, CHI, "Designing effective gaze mechanisms for virtual agents"](https://pages.cs.wisc.edu/~bilge/pubs/2012/CHI12-Andrist.pdf)
- Head amplitude drops when the eyes start off-centre toward the target, because the eyes then do more of the shift — [Andrist et al. 2012 ICMI](https://pages.cs.wisc.edu/~bilge/pubs/2012/ICMI12-W-Andrist.pdf)
- Head contribution vs amplitude, based on a search snippet only (the host page blocked fetching). Freedman & Sparks 1997 (J Neurophysiol 77:2328–2348) are quoted as finding that head contribution is "small, practically nil" for gaze shifts under 20–25°, and grows with amplitude above that. Also, from 20° to 60°, peak eye velocity fell while head velocity rose — [PubMed search: Freedman & Sparks 1997](https://pubmed.ncbi.nlm.nih.gov/?term=Freedman+Sparks+1997+eye-head+coordination+rhesus)
- Head-only look-at looks unnatural. Spread the rotation along the spine-to-head chain and smooth it over time so the head does not snap to new targets each frame — [Vulkan glTF tutorial, "Look-At Controllers"](https://docs.vulkan.org/tutorial/latest/Advanced_glTF/Procedural_Animation_IK/05_look_at.html)

**Blinks**
- 150 healthy adults: blink rate averaged about 17/min at rest, 26/min in conversation and 4.5/min while reading. Reading cut the rate by about 55% vs rest and conversation raised it by about 100% — [Bentivoglio et al. 1997, Movement Disorders](https://pubmed.ncbi.nlm.nih.gov/9399231/)
- Gaze-evoked blinks: large gaze shifts come with blinks that begin at head and/or eye movement onset. A reflex blink just before a voluntary gaze shift shortened head-movement latency — [Evinger et al. 1994, "Not looking while leaping"](https://researchconnect.stonybrook.edu/en/publications/not-looking-while-leaping-the-linkage-of-blinking-and-saccadic-ga/)
- Blink probability rises with gaze amplitude, and faster when the head is free to move (monkey data). On blink trials head velocity is not reduced; it peaks slightly later and higher — [Gandhi lab, Exp Brain Res 2011 (Pitt PDF)](https://sites.pitt.edu/~neg8/rajimages/pdf/EBR-11-0590R1.pdf)

**Micro-motions of a "still" face**
- Microsaccades happen about 1–2 times per second during attempted fixation. They are usually under 0.5° and occasionally reach 1° or more. Slow drift fills the time between them — [Alexander, Macknik & Martinez-Conde 2018, Frontiers in Neurology](https://www.frontiersin.org/journals/neurology/articles/10.3389/fneur.2018.00144/pdf)
- "Eyes Alive" builds separate saccade models for talking and listening, covering magnitude, direction, duration, velocity and inter-saccade interval. Minimum inter-saccade intervals are about 50–100 ms — [Lee, Badler & Badler 2002, SIGGRAPH, "Eyes Alive"](https://www.cis.upenn.edu/~badler/papers/EyesAlive.pdf)
- SmartBody's defaults, adapted from Eyes Alive: mean inter-saccade interval 237.5 ms when listening vs 93.9 ms when talking. Saccade magnitude caps at 10° (listening) and 12° (talking) — [SmartBody docs, "Configuring Eye Saccades"](https://smartbody.ict.usc.edu/HTML/documentation/SB/Configuring-Eye-Saccades_20709915.html)
- Duolingo layers idle behaviours on top of its Rive character states: head nods, blinking, eyebrow movement — [Duolingo blog, "World character visemes"](https://blog.duolingo.com/world-character-visemes)

### Inferences
- **Map reading behaviour onto caret-following.** The character should fixate word-sized chunks, about 7–9 characters per jump, and hold each fixation for at least 200–250 ms. It should not move every keystroke. In the character's own visual field one word is only a degree or two, so most re-fixations are eyes only. This follows from the 2° and 200–300 ms reading numbers plus Freedman's near-zero head contribution below 20–25°.
- **Lead the text, don't trail it.** Following Flanagan & Johansson, aim at the end of the word being typed, or a few characters ahead of the caret, rather than the caret itself. When a line wraps, jump early to the start of the next line. That is the "proactive" mode. If typing is erratic (deleting, jumping around with the mouse), fall back to reactive following: re-fixate only after the caret settles.
- **Eyes may step; the head must not.** By the main sequence, an 8° eye saccade lasts about 39 ms, which is 2–3 frames at 60 Hz. Discrete, near-instant eye jumps are therefore physiologically correct. Head motion runs at tens of °/s (Andrist: about 50°/s peak for a 24° shift) with ease-in/ease-out, so it has to be continuous. The rejected grid stepped the head and eyes together, 8° every 70 ms, roughly 114°/s in visible jumps. That is the core of the "jitter".
- **Look-back budget.** Real collaborators look at each other's faces rarely and briefly: 2–4% of task time, about 0.55–0.75 s per look, clustered around instructions and utterance ends. A good mapping: glance back on (a) a typing pause, (b) finishing a field (blur, Tab), (c) Submit. Each glance should last about 0.5–1 s, longer when the visitor is idle. Constant eye contact would read as staring.
- **Joining the visitor's focus.** When the visitor focuses a new field, a human partner joins that location about 0.7–1.2 s later (Macdonald & Tatler shared-gaze lag). A lag of a few hundred milliseconds up to about 1 s reads as attention, not as a robot. Instant snapping reads as mechanical.
- **Blink schedule.** While "reading" the form, blink sparsely: about 4–5/min, roughly one every 12–15 s. During eye contact or idle, blink more: about 17–26/min. Trigger a blink on large shifts (form ↔ visitor face, which likely exceeds 20–30° and engages the head). That matches gaze-evoked blink physiology and hides the fastest part of the transition.
- **Upper-body share.** The hero's 0.2/0.3/0.5 spine/neck/head split fits the Vulkan advice and the Andrist head-alignment concept. For a character reading a form beside it, use low head alignment toward the form (eyes do the work, "referential" side). Use high head alignment toward the visitor ("affiliative"), so turning to the visitor is a whole-head-and-neck event and reading is mostly eyes.

### Gaps
- No study was found on observers watching someone type or handwrite specifically: pursuit gain on a caret, fixation durations when watching text being produced. The mapping from reading research and action observation is an inference.
- Smooth-pursuit steady-state gain vs target speed (commonly quoted as about 0.9 for slow targets, falling at higher speeds) and pursuit onset latency (a snippet suggested 100–300 ms) could not be pinned to a source I opened.
- Perceptual span (commonly cited as about 3–4 characters left and 14–15 right of fixation, McConkie & Rayner) was not verified this session.
- The Argyle figures (listeners about 75%, speakers about 40% gaze) appeared only in secondary snippets. The verified Ho et al. 2015 paper gives the 20–65% / 30–80% ranges instead.
- A 2022 in-situ blink study (reading about 10.7/min vs conversation about 32.4/min; cross-study ranges of 4–14 reading and 11–36 conversation) appeared in a search snippet, but I could not tie it to a URL I opened.
- No primary number was found for blink duration or lid-closure timing. No numeric upper-body (torso) contribution from Pejsa et al. 2015 was retrieved.
- Freedman & Sparks' 20–25° threshold comes from a secondary snippet; the primary was not opened.

---

## Q2. Why discrete pose stepping with crossfades looks jittery, and what step size or frame rate reads as continuous

### Takeaway
Judder is a per-frame displacement problem, not just a frame-rate problem. Once the jump between successive images passes a spatial threshold, the visual system sees temporal aliasing (stepping, double images) instead of motion. A crossfade between two poses 8° apart does not create intermediate positions. It superimposes two displaced images: the nose, eyes and silhouette edge each exist twice at half opacity. The rejected design combined three problems: large steps (8°/6°), a low update rate (about 14 Hz), and head and eyes moving as one locked unit. Human head motion is continuous and eased, with a peak around 50°/s for a 24° shift. At 60 Hz that is under 1° per displayed frame.

### Cited Findings
- Stroboscopic displays have a spatial displacement threshold between image updates beyond which temporal aliasing occurs (attributed to Bex et al.) — [eScholarship paper on stroboscopic display artifacts](https://cloudfront.escholarship.org/dist/prd/content/qt7vc8b2tx/qt7vc8b2tx.pdf)
- Low temporal sampling leaves gaps in apparent position that break smooth motion. Raising the sampling rate pushes the artefacts out of visibility — [York University (Allison lab) high-frame-rate study](https://www.eecs.yorku.ca/~rallison/papers/marionovski%20hfr.pdf)
- A sampled (stroboscopic) stimulus looks smooth, without flicker, only when all its spectral aliases fall outside the "window of visibility" — [PMC3092720](https://pmc.ncbi.nlm.nih.gov/articles/PMC3092720)
- Apparent-motion research defines a minimum (Dmin) and a maximum (Dmax) displacement for motion to be perceived at all — [USP course material on apparent motion](https://edisciplinas.usp.br/mod/resource/view.php?id=4445784)
- Lower contrast or luminance raises the motion-rate threshold for seeing judder-induced edge flicker. The threshold is not a single fixed displacement — [NASA NTRS report](https://ntrs.nasa.gov/api/citations/20060007566/downloads/20060007566.pdf)
- Human head motion during a 24° gaze shift peaks at about 50°/s with ease-in/ease-out. Eye peak velocity saturates near 500°/s — [Andrist et al. 2012 ICMI](https://pages.cs.wisc.edu/~bilge/pubs/2012/ICMI12-W-Andrist.pdf)
- Head-only look-at snapping to a new target each frame reads as unnatural. Temporal smoothing and spreading the rotation down the chain are needed — [Vulkan "Look-At Controllers"](https://docs.vulkan.org/tutorial/latest/Advanced_glTF/Procedural_Animation_IK/05_look_at.html)

### Inferences
- **Per-frame budget (calculated).** A natural head peak of 50°/s at 60 Hz is about 0.83° per frame, or 1.7° per frame at 30 fps. Mean speed over the move is lower because of easing. The rejected system moved 8° per 70 ms step, about 10× the per-frame displacement of natural motion at 60 Hz and about 2× the natural peak speed, so it read as jumps.
- **Why crossfade ghosts.** For a head silhouette about 300 px across, an 8° yaw change moves the nose tip and near-cheek edge by very roughly 15–20 px (r·sin 8° with r ≈ 150 px; an estimate, not measured). A 45 ms opacity crossfade of two images that far apart shows two half-transparent noses and two eye sets: classic ghosting. Blending only hides displacement when neighbouring images are within roughly a feature width (a few px) of each other. At that point the blend reads as slight blur rather than a double image.
- **Rough continuity threshold (engineering estimate, not from psychophysics).** For a pre-rendered head at portfolio size, aim for at most about 1–2° of head rotation between any two images ever shown blended, and at least 30 fps of distinct images during a move (60 fps preferred). On desktop at 60 Hz, at most 1° per displayed frame at peak speed. This lines up with the Andrist speeds and the Dmax/judder literature, but no paper gives a "degrees of head yaw per frame" threshold.
- **Eyes are the exception.** Eye saccades are 25–90 ms events, so an eye-only change across 1–3 frames is correct even if discrete. Crossfading the eyes slowly (45 ms of half-opacity double irises) is worse than an instant swap. Iris swaps should be instant, or blended within a single frame, and ideally masked by eyelids or a blink on large shifts.
- **Frozen body plus stepping head is doubly bad.** With nothing else moving, every head step is the only motion on screen, so each discontinuity stands out. The hero fix (breathing, weight shifts) supplies continuous low-amplitude motion that the eye reads as "alive" and that hides small residual steps.

### Gaps
- No psychophysics paper was found that states a degrees-per-frame threshold for rotating a rendered head (or any rotating 3D object) to look continuous. Bex et al. and Dmax values are for translating patterns, and their specific numbers weren't retrieved. The 1–2° figure above is my engineering estimate.
- No study was found specifically on perceived ghosting from opacity crossfades between displaced images vs blur tolerance.

---

## Q3. Techniques to make pre-rendered gaze smooth (phones and fallback)

### Takeaway
Don't grid the head. Split the character into (a) a head/body layer that only changes through short, continuously rendered transition clips between a few attention zones, (b) a separate eye/iris layer moved in 2D under eyelid masks (the Live2D and Rive approach) for all the small reading saccades, and (c) blink and idle overlays. If more in-between frames are needed, interpolate rendered frames. Prefer the renderer's own exact motion vectors; otherwise use RIFE or newer neural interpolators. Use 4-neighbour bilinear blending only on a dense grid (≤ 2°).

### Cited Findings
- **Live2D eye rigs.**
  - Live2D has standard parameters ParamEyeBallX/Y (range −1…1, + = look right) and ParamEyeLOpen/ROpen for lids. Open values can go above 1 for wide eyes and below 0 for a tight close — [Live2D Standard Parameter List](https://docs.live2d.com/en/cubism-editor-manual/standard-parameter-list/)
  - The eyeball is moved by a warp deformer keyed at −1, 0, 1 on Eyeball X and on Eyeball Y, giving a 3×3 grid of 9 keyforms that the runtime interpolates continuously between — [Live2D "Keyforms (Make X, Y Movements)"](https://docs.live2d.com/en/cubism-editor-manual/keyform-xydirection/)
  - Live2D recommends leaving Eyeball X/Y at default in expressions and controlling eye line from motion — [Live2D Facial Expression Mechanism](https://docs.live2d.com/en/cubism-editor-manual/facial-expression-system/)
  - The SDK auto-blinks any model with the standard eye-open parameters — [Live2D SDK "Automatic Eye-blinking Settings"](https://docs.live2d.com/en/cubism-sdk-tutorials/eyeblink/)
  - The SDK has a separate eye-tracking (look-at) tutorial — [Live2D SDK "Eye tracking settings"](https://docs.live2d.com/en/cubism-sdk-tutorials/lookat/)
- **Rive state machines (Duolingo).** Duolingo's characters use Rive's State Machine, the logic linking animation states, with separate states for poses and for mouth shapes, plus idle nods, blinks and eyebrows — [Duolingo blog](https://blog.duolingo.com/world-character-visemes). The State Machine drives Lily's mouth, expressions, camera moves and all other animation in the AI video call — [Rive blog: Duolingo Lily](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)
- **Neural frame interpolation.**
  - RIFE needs about 3 GB of GPU memory for 1080p video and is the efficiency reference — [Huang et al., RIFE, arXiv 2011.06294](https://arxiv.org/pdf/2011.06294)
  - One comparison table gives EMA-VFI-base 132 ms and 65.7M parameters per frame vs RIFE 10 ms and 10M parameters. On one Xiph set EMA-VFI scored 36.64 dB PSNR vs RIFE's 35.61 dB — [SGM-VFI, "Sparse Global Matching for VFI with Large Motion", arXiv 2404.06913](https://arxiv.org/pdf/2404.06913)
  - GIMM-VFI models motion implicitly and can interpolate at arbitrary timestamps — [GIMM-VFI, arXiv 2407.08680](https://arxiv.org/html/2407.08680v5)
  - A 2025 survey finds GIMM-VFI cuts blur on extreme motion but still shows geometric distortions under very long-range displacement — [AceVFI survey, arXiv 2506.01061](https://arxiv.org/pdf/2506.01061)
  - Newer sequential-motion VFI work exists (Aug 2026 arXiv) — [arXiv 2608.22861](https://arxiv.org/pdf/2608.22861) (not evaluated)
- **Velocity profile to bake into clips.** Andrist's ease-in/ease-out piecewise velocity profile, with eyes leading the head by up to 100 ms for visual targets and the VOR holding the eyes on target while the head finishes — [Andrist et al. 2012 ICMI](https://pages.cs.wisc.edu/~bilge/pubs/2012/ICMI12-W-Andrist.pdf)

### Inferences
- **Recommended fallback architecture (attention-zone state machine).**
  1. Define about 4–6 zones: visitor (camera), name field, email field, message field (left, centre, right, or by line band), plus an idle or away zone.
  2. Render a short clip for each transition that matters (visitor↔each field, field↔field neighbours) at 30–60 fps, 0.4–0.9 s long, with head, neck and spine moving per Andrist and the body continuing its breathing loop. Holds become short looping idles (breathing, sway) of 2–4 s, rendered so they loop seamlessly.
  3. Render the eyes as a separate layer: iris/pupil sprites translated in 2D (or a 3×3 keyform warp like Live2D) under an eyelid mask, with lids as their own sprites or frames for blinks. All within-field "reading" saccades (about 1–5° each) are iris moves only. They are instant (1–2 frames) and cost nothing, so the head layer stays still or follows its slow idle.
  4. Trigger a blink on every zone-to-zone clip whose amplitude exceeds about 20°. It is physiologically correct and hides any seam between the clip start and the current idle frame.
- **Grid with bilinear blending works only if it's dense.** If a pose grid is kept for head look-at, space it at 2° or less within the reading zone (where eyes do most of the work, so the head barely moves anyway). Blend the 4 neighbours with continuous weights (no stepping), and move the blend point along a spring or eased path, not in cell steps. A ±10° × ±6° reading zone at 2° spacing is 11 × 7 = 77 frames. That costs about as much as the old 54-pose grid but covers a much smaller angle densely. Large moves (to the visitor) use clips, not the grid.
- **Use the renderer's own motion vectors instead of guessing flow.** Since the frames are rendered (Blender or the project's own renderer), a vector or motion pass gives exact per-pixel flow. Warping with it (forward or backward reprojection plus occlusion handling) is more reliable than RIFE or GIMM estimating flow, especially for eyelids and silhouettes. Neural VFI is the fallback when only beauty frames exist. RIFE is light enough to run offline in bulk; GIMM-VFI is the higher-quality choice for 4–8× in-betweens. Never interpolate across an 8° step (large-motion artefacts per the survey). Render at ≤ 2–3° spacing and interpolate ×2–×4. Do all of this at build time and ship frames or video; there is no need for on-phone inference.
- **Ship transitions as short video or sprite atlases, not per-frame image swaps on timers.** Driving playback from the display refresh (requestVideoFrameCallback or rAF with a frame index from elapsed time) avoids timer jitter. setTimeout at 70 ms steps adds its own uneven timing. (Inference; no source fetched.)
- **Eye layer and lighting.** A 2D iris translation under a fixed eyelid works for small moves (Live2D does exactly this). For a path-traced Pixar look, pre-render the iris/sclera as its own pass so specular highlights stay fixed relative to the light rather than sliding with the iris. A fixed catch-light is a known realism cue; I did not find a citation for this.

### Gaps
- No benchmark was found that tests neural VFI on stylized 3D character head turns specifically, or on CG with exact motion vectors vs estimated flow.
- No public write-up was found for how Pixar, Nintendo or Valve implement layered eye sprites or eye shaders for pre-rendered or fallback contexts.
- No numbers were found for a minimum clip frame rate in character transition clips specifically (the 30–60 fps above is an inference).

---

## Q4. Smoothing and anticipation in the live (three.js WebGPU) controller

### Takeaway
Use three separate controllers. (1) A target selector with explicit priorities and debouncing. (2) An eye controller that makes discrete saccades on the main sequence, plus microsaccades and drift, with no spring. (3) Head, neck and spine look-at driven by critically damped or second-order springs, with an Andrist-style head latency and partial head alignment. Because the renderer accumulates samples over several frames, keep head amplitude small during reading. Eyes-only shifts under about 20° are physiologically right anyway. Treat the eye region (fast saccades) as a place where temporal history must be reset or reprojected.

### Cited Findings
- **t3ssel8r second-order dynamics.** Parameters: f (natural frequency, ω = 2πf), ζ (damping) and r (initial response, which moves the system's zero). r = 0 reduces to the plain second-order system. r also sets the initial response, so the model covers first-order smoothing too — [t3ssel8r Patreon write-up](https://www.patreon.com/posts/procedural-video-82487305) / [video "Giving Personality to Procedural Animations using Math"](https://www.youtube.com/watch?v=KPoeNZZ6H4s)
  - Constants: k1 = ζ/(πf), k2 = 1/(2πf)², k3 = r·ζ/(2πf). Semi-implicit update: y += dt·ẏ; ẏ += dt·(x + k3·ẋ − y − k1·ẏ)/k2_stable. Stability clamp: k2_stable = max(k2, dt²/2 + dt·k1/2, dt·k1) — [Andicraft gist port (C#)](https://gist.github.com/Andicraft/ab605dda924a0321e755abf8f573ebd7)
  - Ports note: r > 1 overshoots; ζ = 0 never stops vibrating. A quaternion version flips the target's sign when its dot product with the current value is negative, then renormalises — [Andicraft gist](https://gist.github.com/Andicraft/ab605dda924a0321e755abf8f573ebd7)
- **Daniel Holden "Spring-It-On".**
  - Critically damped spring parameterised by half-life: damping = 4·ln2/halflife, stiffness = d²/4.
  - Exact closed-form update: y = d/2; j0 = x − c; j1 = v + j0·y; x = e^(−y·dt)(j0 + j1·dt) + c; v = e^(−y·dt)(v − j1·y·dt).
  - Springs keep velocity as state, so a goal change gives smooth acceleration instead of an instant reversal.
  - A "double spring" (two chained springs, each with half the half-life) gives an S-shaped response with a gentler start and stop than one spring, which starts very steeply.
  - A "timed spring" offsets its intermediate target by lag = halflife/ln2 so it arrives near a requested time.
  - Source: [Holden, "Spring-It-On: The Game Developer's Spring-Roll-Call"](https://theorangeduck.com/page/spring-roll-call)
- **Andrist model components to reuse.** Head latency −100…+100 ms (eyes-first for visual targets). Eyes and head on ease-in/out profiles. Effective OMR that shrinks with head speed. Head alignment 0–100% via slerp. VOR after the eyes land. Gaze-evoked plus idle blinks. Eyes Alive-style idle saccades between shifts — [Andrist et al. 2012 ICMI](https://pages.cs.wisc.edu/~bilge/pubs/2012/ICMI12-W-Andrist.pdf), [Andrist et al. 2012 CHI](https://pages.cs.wisc.edu/~bilge/pubs/2012/CHI12-Andrist.pdf)
- **Catch-up logic.** Skip a corrective saccade when the eye-crossing time (−position error ÷ slip) is 40–180 ms, because pursuit will arrive on its own. Otherwise saccade — [Nachmani et al. 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC6964921/)
- **Caret position in pixels.** Getting the caret's position in a `<textarea>` or `<input>` needs the mirror-div technique: copy the element's styles into an off-screen div, insert the text up to the caret plus a span, and read the span's offsets. `textarea-caret` (formerly component/textarea-caret-position) does this with pixel precision across padding, border and line-height combinations, plus RTL — [npm textarea-caret](https://www.npmjs.com/package/textarea-caret), [component/textarea-caret-position](https://github.com/component/textarea-caret-position)
- **Main-sequence timing for eye saccades.** Duration ≈ 2.2A + 21 ms; peak ≈ 500(1 − e^(−A/14)) °/s — [arXiv 1906.07183](https://arxiv.org/pdf/1906.07183)
- **Idle eyes.** Microsaccades 1–2 Hz, usually < 0.5° — [Frontiers in Neurology 2018](https://www.frontiersin.org/journals/neurology/articles/10.3389/fneur.2018.00144/pdf). Listening-mode inter-saccade interval about 237 ms mean, magnitude cap about 10° — [SmartBody](https://smartbody.ict.usc.edu/HTML/documentation/SB/Configuring-Eye-Saccades_20709915.html)

### Inferences (proposed controller, with starting numbers to tune)

**Target selection (priority, highest first)**

| Priority | Target | When | How |
|---|---|---|---|
| 1 | Event reactions | Submit pressed, validation error, field cleared | Brief head and eye shift, then a look at the visitor |
| 2 | Typing target | `input` events in the last ~600–800 ms | Aim at the mirror-div caret position plus a lead (below), bucketed to word chunks |
| 3 | Look-back to visitor | Typing pause > ~0.8–1.2 s, field blur or Tab, Submit | Look at the camera for about 0.6–1.0 s (Tatler mean 0.54–0.74 s; longer while the visitor stays idle), then return to the field if it still has focus |
| 4 | Mouse cursor | Only when it is over or near the card, moves > a threshold, and no typing is happening | Mostly eyes only; do not let cursor jitter override the typing target |
| 5 | Idle | Nothing focused | Mostly the visitor, with occasional averted glances (Eyes Alive listening mode) |

**Debounce and anticipation**
- **Lead.** Aim at the end of the current word, or the caret plus about 4–8 characters' width, clamped to the line end. When the caret is within about 1 word of the right edge, pre-aim at the start of the next line. This is the proactive gaze from Flanagan & Johansson.
- **Re-fixation rule.** Saccade only when the angle from the eye's current fixation to the target exceeds about 1–1.5° (or the target is beyond the current word), and at least about 200–250 ms (Rayner fixation) has passed since the last saccade. Otherwise let the eyes drift slowly, as pursuit: a slow spring on the eye target with a 40–180 ms crossing-time rule.
- **Caret teleports** (click elsewhere, paste, Backspace burst). Wait about 100–150 ms for the caret to settle, then make one saccade. Never chase intermediate positions.
- **Field change.** Start the gaze shift about 150–400 ms after the new focus event, not instantly. Humans join a partner's focus about 0.7–1.2 s after the partner, and visitors read that delay as attention.

**Motion layers**
- **Eyes.** Discrete saccades with the main-sequence duration and a minimum-jerk or ease-in/out position profile (25–90 ms). No spring on the eye angle itself, because springs give slow, rubbery eyes. Add 1–2 Hz microsaccades of ≤ 0.3–0.5° and slow drift during fixations. Keep the lids coupled to the eye's vertical angle (upper lid follows pitch); this is a standard rig convention, not sourced here.
- **Head, neck and spine.** Drive from a "head target" that only updates when the gaze target moves more than the eyes-only budget: about 15–20° from current head direction (Freedman), or always for the visitor zone. Use Andrist head latency: eyes-first, about +50…+100 ms for visual targets. Suggested smoothing: a double critically damped spring with half-life about 0.12–0.2 s for the head, about 0.25–0.35 s for neck and spine (chain 0.2/0.3/0.5 as in the hero). Equivalently, t3ssel8r f ≈ 1.5–2.5 Hz, ζ ≈ 0.9–1.0, r ≈ 0–0.5 for the head and f ≈ 0.8–1.2 Hz for the spine. Head alignment about 20–40% toward the form (referential, eyes do the rest) and about 80–100% toward the visitor (affiliative).
- **Body.** Keep breathing (12–20/min is the typical adult resting rate; not sourced here) and a slow weight shift every ~4–8 s as additive layers. Add a small torso counter-motion on large head turns.
- **Blinks.** Reading mode about 4.5/min, conversation and idle about 17–26/min (Bentivoglio), with jitter. Force a blink at the onset of shifts > ~20° (Evinger) and after Submit.

**Temporal-accumulation renderer**
- At 50°/s head peak, a history window of e.g. 4 frames (67 ms at 60 Hz) spans about 3° of motion. Expect smear or ghosting on silhouettes during head turns unless history is reprojected with motion vectors or reset where motion is large.
- Practical rules:
  - (a) Keep reading-phase head motion under about 2–5° total (eyes do the work).
  - (b) Cap head speed for the visitor look-back at about 40–60°/s.
  - (c) On every eye saccade, reset or clamp history in the eye and lid region (fast, small, high-contrast motion), or render the eyes in a non-accumulated pass.
  - (d) Let idle and breathing motion stay sub-pixel to a few px per frame so accumulation converges.
- These are engineering inferences tied to the project's renderer, not from a source.

### Gaps
- No source was found comparing critically damped springs, second-order dynamics and minimum-jerk on perceived naturalness of gaze specifically. Minimum-jerk literature wasn't retrieved this session.
- t3ssel8r's note that r < 0 gives anticipation (wind-up) is my recollection of the video. The pages I opened confirm only r = 0, r > 1 overshoot, and r controlling the initial response.
- No GDC, Valve, Naughty Dog or Pixar talk on look-at or gaze was found in search results (the GDC Vault wasn't searched directly). The Vulkan tutorial and Andrist were the closest technical sources.
- Pejsa et al. 2015 (TiiS, "Gaze and attention management for embodied conversational agents", which adds torso participation) was found but not opened, so no torso-share numbers are given — [project page](https://peopleandrobots.wisc.edu/publications/Gaze-and-Attention-Management-for-Embodied-Conversational-agents/)

---

## Q5. Examples of "character watches you type" done well, and what makes them feel alive

### Takeaway
The best-known web example is Darin Senneff's "Yeti" login form (CodePen, SVG + GSAP). It works because many independent facial parts (eyes, mouth, nose, ears, hair) shift by different amounts in response to text length, and it has a strong, readable state change: covering its eyes on the password field. That gives parallax and personality from cheap 2D layers. Production character systems (Duolingo on Rive, Live2D VTuber rigs) use state machines plus continuously interpolated parameters (eyeball X/Y, eye-open, head angle) with idle layers (blinks, nods, eyebrows, breathing). The common thread is continuous parameters, not discrete poses, plus idle micro-motion.

### Cited Findings
- **Yeti login.** The Yeti is an SVG with separately animatable parts driven by GSAP. Input events change its expression and eye tracking, and focus/blur on the password field triggers a covering-eyes animation. One description credits GSAP TweenMax and MorphSVG and labels it a Pen by Darin (Senneff) on CodePen. These details come from third-party recreations; the original CodePen returned 403 to the fetcher — [Webflow "Yeti Login" recreation](https://webflow.com/made-in-webflow/website/yeti-login); [Alvaro Montoro tutorial inspired by Senneff's form](https://alvaromontoro.com/blog/67856/building-an-interactive-login-form-with-html-and-css)
- **Duolingo / Rive.** State Machine logic links pose states and mouth-shape states. Idle behaviours (head nods, blinking, eyebrow movement) are layered on top — [Duolingo blog](https://blog.duolingo.com/world-character-visemes); the State Machine drives mouth, expressions, camera and all other animation for Lily's video call — [Rive blog](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)
- **Live2D.** Continuous ParamEyeBallX/Y and eye-open parameters, 3×3 keyform interpolation for eyeball position, auto-blink and an SDK look-at feature — [Live2D standard parameters](https://docs.live2d.com/en/cubism-editor-manual/standard-parameter-list/), [keyforms](https://docs.live2d.com/en/cubism-editor-manual/keyform-xydirection/), [eye tracking settings](https://docs.live2d.com/en/cubism-sdk-tutorials/lookat/)
- **Virtual agents.** Andrist's model, which includes idle micro-saccades from Eyes Alive and gaze-evoked blinks, was rated more natural than the prior head-propensity model while communicating targets as accurately as humans — [Andrist et al. 2012 ICMI](https://pages.cs.wisc.edu/~bilge/pubs/2012/ICMI12-W-Andrist.pdf)

### Inferences
- **What the good ones share.**
  1. Continuous parameter interpolation (eyeball X/Y, head angle) instead of discrete pose swaps.
  2. Several parts responding at different rates (eyes fastest, head slower, ears, hair and body lag), which reads as depth and mass.
  3. Idle layers that never stop (blink, breathe, nod).
  4. At least one expressive, story-like state change tied to a form event (Yeti covering its eyes for the password). For a contact form the equivalent might be a small nod or smile when a valid email is entered, a glance at the visitor on Submit, or a reaction to a long message. This is a design suggestion.
- The Yeti's 2D-layer approach maps directly onto the pre-rendered fallback in Q3. Render the 3D character's body and head clips, then overlay separately positioned iris and eyelid layers. That gives Yeti-like responsiveness with Pixar-like rendering.

### Gaps
- No primary or analytical sources were found on the Wii Mii Channel, Animal Crossing, Clippy or the "animated bear login" (Dribbble/CodePen variants) behaviour, so no claims are made about them.
- Senneff's original code (tween durations, how far each part moves per character) could not be read (CodePen 403). Only third-party descriptions were used.
- Duolingo's exact blink timing and eye-tracking implementation are not public in the sources found.
