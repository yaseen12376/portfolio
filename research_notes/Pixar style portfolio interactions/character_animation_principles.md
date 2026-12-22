# Pixar/Disney Animation Principles and Believable-Character Techniques for a Real-Time Interactive Web Character

Scope: how classic animation principles, believable-agent research, gaze models and game-animation practice apply to a live three.js (WebGPU) character of the portfolio owner that already has gaze (saccades, smooth pursuit, head-eye split), blinks, breathing, weight-shift idle, spring dynamics, FACS-style micro-expressions and authored wave and startle clips. Planned additions: pointing at projects, watching the visitor type, reacting to scroll speed, falling asleep when idle, celebrating a sent message, throwing the résumé.

Research date: December 2026. Many sources are foundational and older; years are labelled. A note on method: several PDFs (the Ruhland gaze survey, the Swartz Clippy thesis) could not be read in full, so their detailed numbers are listed under Gaps instead of being quoted from memory.

---

## Q1. How do the 12 principles translate to procedural and real-time character animation on the web?

### Takeaway
Game animators keep all 12 principles but re-weight them around one constraint: the character must respond to input. Anticipation and follow-through are shortened or decoupled from control, squash-and-stretch is suggested through pose because engines often don't scale bones, and follow-through, overlap, slow-in/out and secondary action are increasingly generated procedurally (springs, physics, noise, layered additive clips) rather than keyed. For a web character that only *reacts* (the visitor doesn't steer it), there is more room for anticipation than in a player-controlled character, but every reaction still has to start visibly within a fraction of a second.

### Cited Findings

**Jonathan Cooper (game animator), *Game Anim: Video Game Animation Explained* (CRC Press), excerpt on Game Developer, 13 May 2019**: principle-by-principle translation to games ([Game Developer](https://www.gamedeveloper.com/production/the-12-principles-of-animation-in-video-games)):
- **Squash and stretch**: used to exaggerate with volume preserved, but "many video game engines do not support scaling of bones" (memory cost), so animators suggest it by extending limbs in poses.
- **Staging**: mainly a cinematic concern, where the animator owns the camera. In gameplay, layout and lighting guide attention without taking the camera away.
- **Anticipation**: called "controversial": too little and actions have no weight, "too long and the move will feel unresponsive". Enemy (non-player) telegraphs run longer so they can be read, and bigger actions justify longer wind-ups.
- **Straight ahead vs pose to pose**: pose to pose is preferred in production because animations get revised and cut. With mocap, animators start from captured motion and key poses on top.
- **Follow-through and overlap**: parts move at different rates, and follow-through sells weight. Give control back before the follow-through ends. Physics-driven rigging adds drag to hair and cloth automatically.
- **Slow in/out**: keep the input response quick but add weight at the end of an action.
- **Arcs**: most motion follows arcs, but overly clean arcs look floaty. Deliberate breaks (a head snap on impact) read as real.
- **Secondary action**: additive and partial (masked) layers let secondary actions run longer than the primary action, but they must not muddy it.
- **Appeal**: not the same as likeability. It comes from clear silhouettes and simple, readable poses.
- **Timing**: less time between poses reads as faster and lighter. Holding a pose after an action lets it read.
- **Exaggeration**: "real life never looks real enough", so poses are pushed and held longer, at a level kept consistent across the project.
- **Solid drawing**: in 3D this means volume, balance, centre of mass and body mechanics, and the character must hold up from every angle, with no cheating to one camera.

**Anticipation vs responsiveness**:
- A 2009 Game Developer post argues that *Shadow of the Colossus* deliberately keeps anticipation, and that anticipation can give the same feeling of immediacy as an instant response. It ties this to the team's 2006 GDC lecture ([Game Developer, "Anticipation in games"](https://gamedeveloper.com/design/anticipation-in-games)).
- Wind-up animations can hide input latency, for example on charge attacks ([Game Developer opinion piece on designer input latency](https://gamedeveloper.com/design/opinion-dealing-with-designer-input-latency)).
- Normoyle and Jörg define delay introduced by the animation system as "animation responsiveness" and study its trade-off with naturalness ([paper via CORE](https://core.ac.uk/download/76389183.pdf); seen only as a search summary, full text not read).
- A video-game latency-testing patent describes longer animations as a deliberate choice between smoother motion and faster response ([USPTO patent 11020658](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11020658)).
- A real-time animation tips guide argues that more frames aren't automatically better: each frame has to support the action and land at the right moment ([Realtime animation tips: tactile response](https://sites.google.com/view/realtime-animation-tips/tutorials/animation-tactile-response)).

**Procedural approach (David Rosen, Wolfire, GDC 2014, "Animation Bootcamp: An Indie Approach to Procedural Animation")**:
- The talk shows how simple procedural techniques plus very few keyframes produce fluid motion in *Overgrowth*, *Receiver* and *Black Shades* ([GDC Vault](https://gdcvault.com/play/1020049/Animation-Bootcamp-An-Indie-Approach)).
- Community viewers report that most cycles run from 3 or 4 keyed poses, with one claiming about 13 keyframes in total. They note the system is a hybrid of keyed poses and procedural interpolation, and that a spring-damper drives crouching ([Polycount discussion](https://polycount.com/discussion/comment/2093086); [Unity discussion](https://discussions.unity.com/t/an-indie-approach-to-procedural-animation-gdc-video-talk/538228)). These are community claims, not verified against the talk.
- Rosen later built a physics-based procedural movement prototype for *Gibbon: Beyond the Trees* ([Game Developer deep dive](https://www.gamedeveloper.com/programming/deep-dive-physics-based-animation-in-i-gibbon-beyond-the-trees-i-)).

**Second-order dynamics as "personality" (t3ssel8r, "Giving Personality to Procedural Animations using Math", YouTube, June 2022)**:
- The video covers second-order systems, their implementation and stability ([Hackaday, 30 Jun 2022](https://hackaday.com/2022/06/30/a-math-based-personality-for-games)).
- It uses three parameters: frequency f, damping ζ (zeta) and response r. Negative r makes the system first move the wrong way (built-in anticipation), and r > 1 makes it overshoot ([chemicalcrux VRC docs on second-order dynamics](https://chemicalcrux.github.io/vrc-docs/docs/code/best.crux.animator-dynamics/sources/second-order-dynamics)).
- The author's notes say r scales the zero of the transfer function, so the system can reduce to plain exponential smoothing (first-order). Semi-implicit Euler was used for simplicity, and a fully implicit form is unconditionally stable. Applying it component-wise to quaternions is "not physically correct" because unnormalised quaternions aren't rotations ([t3ssel8r Patreon notes](https://www.patreon.com/posts/procedural-video-82487305)).

### Inferences
Mapping each principle to the portfolio character (implementation suggestions, not sourced facts):
- **Anticipation**: the character isn't player-controlled, so it can afford a short wind-up before big actions (résumé throw, celebration, pointing). The "no visible response" window should still stay short: have the eyes or brow react first, as a near-instant cue, then let the body wind up. This uses the *Shadow of the Colossus* argument that anticipation itself can read as immediacy.
- **Anticipation for free**: a second-order filter with **r < 0** on a target channel (head yaw towards a newly hovered project) gives a small counter-move before the move, a procedural anticipation.
- **Follow-through and overlap**: drive hair, collar, shoulders and head lag with separate second-order filters at different f values, for example torso low f, head mid, eyes highest. That gives the successive breaking of joints from parent to child. This extends the existing spring dynamics.
- **Slow in/out**: use velocity profiles that ease in and out on every procedural move (see the Andrist gaze profile in Q3). Avoid linear lerp towards targets.
- **Arcs**: procedurally driven hand paths (pointing, throwing) should go through an elevated mid-point, for example a quadratic Bézier or a pole target for the IK chain, never a straight IK line.
- **Secondary action**: typing-watch, sleep and scroll reactions should mostly be additive or masked layers (eyes, brows, head, breathing rate) over the base idle, so they never fight the primary action.
- **Staging**: the camera is fixed in the hero, so stage with silhouette. Pointing and throwing poses should be readable as silhouettes against the background, with the arm clear of the torso.
- **Straight ahead vs pose to pose**: authored clips are pose to pose, while procedural layers (noise, springs) are effectively straight ahead. That split is exactly the Rosen "few key poses plus procedural in-betweening" hybrid.
- **Exaggeration**: apply it to timing (holds, overshoot) and to face channels rather than to body proportions (see Q6).

### Gaps
- Pixar's *Inside Out* (2015) and *Inside Out 2* (2024) animation talks: no talk or paper on character animation or emotion acting from these films was found in this session. The *Elemental* SIGGRAPH 2023 talks were found (see Q6), but they are about rigging and stylising fire, not real-time interactivity.
- No GDC talk titled "The Illusion of Life in games" was located.
- The t3ssel8r transfer-function constants (k1 = ζ/(πf), k2 = 1/(2πf)², k3 = rζ/(2πf), from the video) were not re-verified from a text source in this session. Check them against the video before use.

---

## Q2. What makes interactive characters read as having personality and intent?

### Takeaway
The believable-agent literature, from CMU's Oz project and NYU's Improv (1990s) to Disney Research and Wisconsin gaze studies (2010s and 2020s), agrees that characters read as alive when they visibly *care* (emotion), *attend* (gaze that selects, habituates and glances), and *think* (gaze aversion and hesitation before acting). Motion should also never repeat mechanically. Intent is mostly carried by the eyes and head *before* the body moves.

### Cited Findings
- **Bates (1994), "The Role of Emotion in Believable Agents"** (CMU Oz project) introduced "believability" to the agent field as an "illusion of life". Drawing on film animation, he argued that portraying emotion is central, because emotion shows the agent has desires and cares about the world: "if they don't care, neither will we" (as summarised and quoted in [Gustafsson, LUCS 118, Lund University](https://www.lucs.lu.se/fileadmin/user_upload/project/lucs/LUCS-pub/LUCS-118.pdf); paper listed on the [Oz Project publications page](https://www.cs.cmu.edu/afs/cs.cmu.edu/project/oz/web/papers.html)).
- **Oz project aims**: the Oz project at CMU (Bates, 1992) aimed to build dramatically interesting virtual worlds inhabited by believable agents ([Mateas, "An Oz-Centric Review of Interactive Drama and Believable Agents", 1997](https://www.cs.cmu.edu/afs/cs.cmu.edu/project/oz/web/papers/CMU-CS-97-156.html)).
- **Oz emotion model**: the "Em" emotion system was based on the Ortony, Clore and Collins (OCC) appraisal model ([Reilly and Bates, "Emotion as part of a Broad Agent Architecture", 1993](https://www.cs.cmu.edu/~wsr/research/waume93.html)).
- **Reilly's PhD thesis (CMU, 1996)** argued for simple emotion models driven by perception and motivation rather than deep modelling of other agents ([CMU-CS-96-138](https://www.csd.cs.cmu.edu/sites/default/files/phd-thesis/CMU-CS-96-138.pdf)).
- **Perlin and Goldberg, "Improv: A System for Scripting Interactive Actors in Virtual Worlds" (SIGGRAPH 1996)**: Improv has two parts ([Improv paper, NYU MRL](https://mrl.cs.nyu.edu/~perlin/improv-paper); [PDF](https://mrl.cs.nyu.edu/publications/sig96-improv/sig96-improv.pdf)):
  - an Animation Engine that uses procedural techniques for "layered, continuous, non-repetitive motions" and smooth transitions, with coherent (Perlin) noise as a key ingredient of realism;
  - a Behavior Engine for rules about communication and decision-making.
  - The stated goal is actors with consistent personalities and changing moods that avoid mechanical repetition.
- **Disney Research, Caltech, UIUC and Walt Disney Imagineering, "Realistic and Interactive Robot Gaze" (IROS 2020)**: built for a humanoid animatronic bust with neck, eye, eyelid and brow degrees of freedom ([Disney Research](https://la.disneyresearch.com/publication/realistic-and-interactive-robot-gaze/); [IEEE Spectrum](https://spectrum.ieee.org/disney-research-robotic-gaze)).
  - The system perceives people, selects those of interest based on salient actions, chooses a gaze behaviour and executes it.
  - It borrows attention habituation and saccades from biology, and accounts for the different motion bandwidths of eyes and neck.
  - An attention engine scores stimuli. A "curiosity" score crossing a threshold triggers a **Glance** state, and stronger engagement triggers **Engage**.
  - Habituation lets a sudden stimulus (a sound) briefly pull gaze before it returns to the face.
  - Behaviours are layered in a subsumption architecture, with higher layers overriding lower ones.
- **Andrist, Mutlu and Gleicher, "Conversational Gaze Aversion for Virtual Agents" (IVA 2013)**: precise timings for speaker and listener gaze aversion were derived from video of human conversations and applied to agents ([Microsoft Research listing](https://www.microsoft.com/en-us/research/?p=557586)).
  - Agents that averted gaze were perceived as **thinking**, elicited more disclosure and regulated turn-taking ([Springer record via Unpaywall](https://unpaywall.org/10.1007%2F978-3-642-40415-3_22)).
  - A follow-up study used a "bad timing" condition: well-timed aversion mattered, not aversion per se ([SingularityHub, 2014](https://singularityhub.com/2014/05/06/this-robots-been-programmed-to-look-you-in-the-eye-at-just-the-right-times/)).
- **Andrist, Pejsa, Mutlu and Gleicher, "Designing Effective Gaze Mechanisms for Virtual Agents" (CHI 2012)**: an agent using **affiliative gaze** (high head alignment with the user, low with other things) produced stronger feelings of connection, while **referential gaze** (head aligned with the referenced object) improved recall of the referenced information ([CHI 2012 PDF](https://pages.cs.wisc.edu/~bilge/pubs/2012/CHI12-Andrist.pdf)).
- **Gaze survey literature**: Ruhland et al., "Look me in the Eyes: A Survey of Eye and Gaze Animation for Virtual Agents and Artificial Systems" (Eurographics STAR 2014), covers eyeballs, eyelids and head from a physiological perspective, plus saccades and mutual gaze ([Eurographics Digital Library](https://diglib.eg.org/items/0f9611f6-094f-414e-adbd-f193bdde7895/full)). The expanded 2015 Computer Graphics Forum version ("A Review of Eye Gaze in Virtual Agents, Social Robotics and HCI") ends with guidelines for animating eye and head from an animator's perspective ([Microsoft Research listing](https://www.microsoft.com/en-us/research/?p=557466)).
- **Evidence on whether embodied agents help at all**:
  - **Persona effect** (Lester et al., CHI 1997): a lifelike character in a learning environment, even a non-expressive one, had a strong positive effect on students' perception of their learning ([CHI 97 paper](https://chi1997.acm.org/proceedings/paper/jl.html)).
  - The evidence is mixed: Dehn and van Mulken's review ("The impact of animated interface agents: a review of empirical research", *IJHCS*, 2000) is widely cited as showing inconclusive and sometimes contradictory effects ([dblp](https://dblp.org/rec/journals/ijmms/DehnM00); characterised in [Gustafsson, LUCS 118](https://www.lucs.lu.se/fileadmin/user_upload/project/lucs/LUCS-pub/LUCS-118.pdf)).
  - Xiao, Stasko and Catrambone (2002) argue that whether embodied agents help depends on the specific behaviours, the user and the task (as summarised in [LUCS 118](https://www.lucs.lu.se/fileadmin/user_upload/project/lucs/LUCS-pub/LUCS-118.pdf)).
- **Personal space**: violating it causes discomfort (Smither, 1998, cited in [LUCS 118](https://www.lucs.lu.se/fileadmin/user_upload/project/lucs/LUCS-pub/LUCS-118.pdf)). This matters for any "lean towards the camera" or "throw at the visitor" move.

### Inferences
A practical "intent grammar" for every contextual reaction, synthesised from the findings above:
1. **Notice.** The eyes saccade to the stimulus first (cursor entering a project card, a keystroke, a scroll burst). If salience is low, *glance and return*: the Disney Glance state with habituation.
2. **Evaluate.** A brief brow and lid change, optionally a short gaze aversion upward or to the side, reads as "thinking" (Andrist 2013). This is the hesitation beat.
3. **Commit.** The head follows the eyes (head alignment rises), then the body wind-up (anticipation), then the action.
4. **Resolve.** Follow-through, a settle hold, then gaze returns to the visitor (affiliative default).

Other suggestions:
- **Pointing at projects**: use *referential* gaze. Align the head with the project card while pointing, then return to the visitor between projects. This matches the CHI 2012 finding that referential gaze improves recall of the referenced content, which is what a portfolio wants.
- **Default state**: affiliative gaze at the visitor's cursor or camera to build connection, but break it regularly with aversions so it doesn't become a stare.
- **Watching the visitor type**: rapid small saccades between the input field and the visitor, "reading along" micro-saccades on the field, then an aversion beat ("thinking") when typing pauses.
- **Habituation is the anti-annoyance mechanism for gaze**: repeated stimuli of the same kind (for example continuous scrolling) should lose salience over time, so the character stops reacting to every scroll tick.
- Keep an explicit emotion or mood state, even a single valence-arousal pair, that biases idles and reactions (Bates, Reilly). That way repeated visits to the same section get slightly different reactions, matching Improv's "consistent personality, changing moods".

### Gaps
- The full Bates 1994 *CACM* text, and Bates' "broad agents" design rules, were not retrieved. The quote above is via a secondary source.
- Specific numbers from the Andrist IVA 2013 gaze-aversion paper (aversion durations and frequencies for speaking, thinking and listening) were not retrieved. Only the abstract-level findings are available here.
- Full text of the Disney IROS 2020 paper (curiosity thresholds, habituation time constants) was not retrieved.
- The uncanny valley (Mori, 1970) was not directly sourced in this session. See Q6 for the closest evidence (Zell 2015 on eeriness, and the *Elemental* "terrifying" anecdote).

---

## Q3. Concrete timing numbers: reaction latency, anticipation, holds, idle frequency, avoiding repetition

### Takeaway
Only a handful of hard numbers came from research sources:
- deictic gaze should lead a reference by **800–1000 ms**;
- saccade duration is about **2.2 ms per degree + 21 ms**, so a 10° saccade lasts about 40–50 ms;
- the eye's oculomotor range (OMR) is about **45–55°**;
- gaze shifts use ease-in and ease-out velocity profiles, and the head's start is offset from the eyes' by a stochastic latency.

For idle-variation frequency and cooldowns, practice sources only offer patterns (weighted random pools, varied timing, no back-to-back repeats), not numbers. The starting values in the Inferences section are engineering proposals to be tuned, not sourced figures.

### Cited Findings
- **Gaze leads speech and reference by 800–1000 ms**: in the CHI 2012 study, the agent's deictic gaze shift to a map location was timed 800–1000 ms *before* the object was mentioned, following Griffin and Meyer et al. ([Andrist et al., CHI 2012](https://pages.cs.wisc.edu/~bilge/pubs/2012/CHI12-Andrist.pdf)).
- **Head-eye coordination model (Andrist et al., CHI 2012)** ([CHI 2012 PDF](https://pages.cs.wisc.edu/~bilge/pubs/2012/CHI12-Andrist.pdf)):
  - Head latency relative to the eyes is computed stochastically from target amplitude, predictability, modality (visual or auditory), saliency and vigilance, based on Zangemeister et al. Positive latency means the eyes move first while the head is still. Negative latency means the head moves first while the eyes are still.
  - Peak velocities of eyes and head scale linearly with gaze-shift amplitude. The velocity profile is piecewise: V = 2·Vmax·g for g in [0, 0.5) and V = 4·Vmax·g² − 8·Vmax·g + 4·Vmax for g in [0.5, 1], where g is the fraction of the shift completed.
  - Human OMR is about **45–55°**, and the effective OMR shrinks when the eyes start near centre and as head velocity rises.
  - Head alignment runs from 0% (the head stops when the eyes arrive, so the target is seen from the corner of the eye) to 100% (the head fully aligns while the eyes counter-rotate). Intermediate values use slerp.
  - After the eyes arrive, the vestibulo-ocular reflex (VOR) keeps them locked on target while the head finishes.
- **Saccade main sequence**: duration ≈ 2.2 × amplitude(°) + 21 ms in normal humans ([arXiv 1906.07183](https://arxiv.org/pdf/1906.07183)). A robotic-eye study gives a 10° horizontal saccade a peak velocity of about 300°/s and a duration of about 50 ms. Coefficients vary between studies and with measurement thresholds ([arXiv 2203.00488](https://arxiv.org/pdf/2203.00488)).
- **Anticipation length scales with the size of the action**: bigger actions justify longer wind-ups, and non-player telegraphs are longer than player ones. A post-action hold lets the action read ([Cooper, Game Developer 2019](https://www.gamedeveloper.com/production/the-12-principles-of-animation-in-video-games)).
- **Idle variation practice**:
  - An Animschool guide recommends varying both the timing and the frequency of fidgets, using longer-cycle variations, blending fidgets so the character is never fully still, and not repeating the same fidget several times in a row ([Animschool blog, idle loop](https://blog.animschool.edu/tag/idle-loop)).
  - Engines commonly choose idles from a pool by random or weighted random selection, for example Unreal's random sequence or montage arrays and Godot random picks ([Unreal community tutorial](https://forums.unrealengine.com/t/community-tutorial-randomise-animations-in-animation-blueprint/2064613); [Godot forum](https://forum.godotengine.org/t/idle-animations-in-no-particular-order/130450)).
  - Developer write-ups warn that any looping idle looks artificial once the viewer spots the pattern ([DEV Community, "Programming natural idle character animations"](https://dev.to/arkfuldodger/programming-natural-idle-character-animations-4l0g)).
- **Non-repetition through noise**: Improv's layered coherent noise exists to produce continuous, non-repetitive motion ([Perlin and Goldberg, 1996](https://mrl.cs.nyu.edu/~perlin/improv-paper)).
- **Rate-adaptive interjections**: an advice agent that used reinforcement learning to *reduce how often it offered suggestions* when users ignored them, and that showed its "talkativeness" through its size and position on screen, was rated as adapting to users and **less distracting** than an always-advising agent. The study had 16 participants. The difference was significant for women, while most men found neither version distracting ([Gustafsson, LUCS 118, Lund University, c. 2004](https://www.lucs.lu.se/fileadmin/user_upload/project/lucs/LUCS-pub/LUCS-118.pdf)).

### Inferences
Proposed starting values for the portfolio character. These are engineering judgment anchored on the findings above, not sourced numbers, so tune them by eye.

| Parameter | Starting value | Rationale |
|---|---|---|
| Eye-onset latency after a stimulus (cursor enters a card, keystroke) | 120–250 ms, jittered | Fast enough to feel "noticed" without looking robotic. Instant (0 ms) tracking reads as mechanical. |
| Head latency after eye onset | +50 to +150 ms (eyes first) for visual stimuli; allow head-first (negative) for loud or surprising events | Andrist/Zangemeister model: latency is stochastic and depends on stimulus type. |
| Saccade duration | 2.2·A + 21 ms (A in degrees), so about 30 ms for 5° and 65 ms for 20° | Main sequence. |
| Body reaction lead (pointing at a project) | Eyes and head on the card 300–800 ms before the arm arrives; for spoken or labelled references, gaze about 800–1000 ms before | Gaze-leads-reference finding. |
| Anticipation | Small reactions about 100–200 ms; big actions (résumé throw, celebration) about 250–500 ms | Scale with action size (Cooper). |
| Settle hold after an action | About 300–700 ms before returning to idle | "Hold so it reads" (Cooper). |
| Idle fidget interval | Random 6–20 s, never the same fidget twice in a row, weighted pool | Animschool guidance plus weighted pools. |
| Glance (low-salience stimulus) | Glance out for about 300–600 ms, then return | Disney Glance and habituation. |
| Habituation | Each repeat of the same stimulus type within about 10–30 s lowers its salience (for example multiply by 0.5–0.7). Recovers after quiet. | Disney habituation, Gustafsson rate adaptation. |
| Reaction cooldowns | Big reactions (wave, celebrate, throw) at most once per session or per meaningful event. Medium reactions (point, scroll-speed reaction) 20–60 s cooldown. Micro (glance, brow) always allowed. | Anti-Clippy (Q5). |
| Fall-asleep trigger | Drowsy after about 45–90 s with no input, asleep after about 2–3 min. Wake on input with a short startle or "caught napping" beat. | Not sourced. Keep it rare enough to be a discovery. |

Other suggestions:
- Use the Andrist velocity polynomial, or a critically damped or under-damped second-order filter, for *every* procedural move, so slow-in/out is automatic.
- Repetition-avoidance stack: weighted random pool → no-immediate-repeat rule → per-reaction cooldown → global "reaction budget" (for example at most N medium-or-big reactions per minute) → habituation of stimulus salience. Add low-amplitude coherent noise on top of every layer so that even repeated clips are never pixel-identical.
- Behaviour structure: a small hierarchical state machine is enough for a web character, for example states Idle / Attending / Reacting / Asleep with a priority interrupt. Subsumption-style priority (Disney) means a startle overrides a fidget, and a fidget overrides plain breathing.

### Gaps
- No sourced numbers were found for idle-variation frequency, cooldown lengths or a "reaction budget" in games or agents. The table values are proposals.
- Ruhland et al. (2014/2015) contain blink-rate figures (at rest, in conversation, while reading), blink durations, lid-saccade coupling and gaze-aversion statistics, but the PDF couldn't be parsed in this session. Retrieve it before quoting those numbers.
- No source was found for the ~200 ms saccade latency to a new target, or for general human visual reaction times. Both are commonly quoted, but neither was verified here.

---

## Q4. Layering authored clips with procedural layers (additive, masks, IK, springs, motion matching) in three.js

### Takeaway
Industry practice is a layer stack:
1. base loop (idle or breathing);
2. full-body or masked authored clips (wave, startle, throw);
3. additive overlays (expressions, fidgets, "secondary action" layers that outlast the primary action);
4. procedural post-processing (look-at, IK, springs and noise), applied after the clip sample each frame.

three.js supports this directly:
- `AnimationMixer` with `AnimationUtils.makeClipAdditive` and `AdditiveAnimationBlendMode` for additive layers;
- per-action weights and fades for blending;
- `CCDIKSolver` (addon) for IK;
- three-vrm's `VRMLookAt` for gaze, if the rig is VRM.

### Cited Findings
- **Additive and partial layers** let secondary actions play longer than, and on top of, the primary controlled action ([Cooper, Game Developer 2019](https://www.gamedeveloper.com/production/the-12-principles-of-animation-in-video-games)).
- **three.js additive workflow**: convert an overlay clip with `THREE.AnimationUtils.makeClipAdditive(clip, referenceFrame?, referenceClip?, fps?)`, then set the action's `blendMode` to `THREE.AdditiveAnimationBlendMode`. The official example is `webgl_animation_skinning_additive_blending` ([Salivity three.js guide](https://salivity.github.io/three.js/article/three-js-additive-animations-and-blendmode-guide)).
  - The optional reference-clip argument makes the clip additive relative to a chosen pose rather than to its own first frame ([three.js forum](https://discourse.threejs.org/t/mixamo-animation-issue/43102.md)).
  - A forum thread reports incorrect results when an action's blend mode is switched to additive (the thread title says so; the cause wasn't read) ([three.js forum](https://discourse.threejs.org/t/changing-animationactions-blendmode-to-additiveanimationblendmode-leads-to-incorrect-results/46994)).
  - Another user hit "makeClipAdditive is not a function", depending on version and import ([three.js forum](https://discourse.threejs.org/t/how-to-use-the-makeclipadditive-method/18419)).
- **`CCDIKSolver`** is an addon imported from `three/addons/animation/CCDIKSolver.js`. It takes a `SkinnedMesh` and an array of IK definitions (target bone, effector, links with optional rotation limits) and has a `blendFactor` property. The documented examples are `webgl_animation_skinning_ik` and the MMD loader examples ([three.js docs: CCDIKSolver](https://threejs.org/docs/pages/CCDIKSolver.html); [older docs mirror](https://neofixer.arizona.edu/css/CSSOrbit/asteroidJS/three/docs/examples/en/animations/CCDIKSolver.html)).
- **three-vrm `VRMLookAt`**: has `target` and `autoUpdate` (default true), so it re-aims at the target on each `update`. Calling the manual setter is overwritten while `autoUpdate` is on. Two appliers exist: `VRMLookAtBoneApplier` (rotates eye bones) and `VRMLookAtExpressionApplier` (drives look-direction blendshapes). Range maps (`VRMLookAtRangeMap`) map input angles to output ranges ([three-vrm VRMLookAt docs](https://pixiv.github.io/three-vrm/docs/classes/three-vrm.VRMLookAt.html); [VRMLookAtApplier](https://pixiv.github.io/three-vrm/docs/interfaces/three-vrm.VRMLookAtApplier.html); [VRMLookAtRangeMap](https://pixiv.github.io/three-vrm/docs/classes/three-vrm.VRMLookAtRangeMap.html)). No built-in saccade model was found in three-vrm. Its look-at is a direct aim.
- **Procedural over few keys**: *Overgrowth* blends a handful of keyed poses with procedural interpolation and spring-dampers ([GDC Vault, Rosen 2014](https://gdcvault.com/play/1020049/Animation-Bootcamp-An-Indie-Approach)). Improv layers procedural motions with smooth transitions ([Perlin and Goldberg, 1996](https://mrl.cs.nyu.edu/~perlin/improv-paper)).
- **Layered, prioritised behaviour**: the Disney gaze system uses a subsumption architecture in which higher layers override lower ones ([Disney Research](https://la.disneyresearch.com/publication/realistic-and-interactive-robot-gaze/)).
- **State machines for character animation (Rive and Duolingo)**:
  - Duolingo builds animation states for general poses and separate mouth shapes, and a Rive State Machine, "a visual representation of the logic that connects the animations", combines them using timing data synced to audio ([Duolingo blog: world character visemes](https://blog.duolingo.com/world-character-visemes)).
  - For the AI video-call character Lily, the state machine drives mouth, facial expressions, camera moves and all other animation ([Rive blog](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)).
- **Second-order dynamics** as a drop-in procedural layer with three intuitive parameters (f, ζ, r) ([t3ssel8r Patreon notes](https://www.patreon.com/posts/procedural-video-82487305); [chemicalcrux docs](https://chemicalcrux.github.io/vrc-docs/docs/code/best.crux.animator-dynamics/sources/second-order-dynamics)).

### Inferences
Suggested per-frame order for this character (the ordering is standard practice but wasn't confirmed by a source here):
1. `mixer.update(dt)`. The base idle and breathing are a normal-blend action at weight 1. Wave, startle, throw and celebrate are full-body or upper-body clips cross-faded in with `fadeIn` and `fadeOut`, while fidgets and expressions run as additive actions with their own weights.
2. Procedural body layer: weight-shift and breathing modulation (if procedural), plus Perlin noise on spine and neck, added as small rotations on top of the sampled pose.
3. Gaze layer: compute the target, run the Andrist-style eye and head split (eyes via saccade and pursuit, head via a second-order filter with head-alignment slerp), then the VOR counter-rotation. If using three-vrm, either feed `vrm.lookAt.target` with a *filtered* proxy object (so saccade and pursuit logic stays yours) or disable `autoUpdate` and call `lookAt.lookAt()` / `applier` manually.
4. IK layer: `ikSolver.update()` for the pointing or throwing arm, with an IK target driven along an arc. Ramp `blendFactor` from 0 to 1 during anticipation and back to 0 on release, so the IK blends with the authored clip.
5. Secondary dynamics: springs on hair, clothing, head lag and wrist follow-through, run last so they react to everything above.
6. Face: FACS channels (brow up and in, cheek, smile, smirk) as morph-target weights, each smoothed with its own first- or second-order filter (faster for brows, slower for smiles) to get overlapping action across the face.

Other suggestions:
- **Masks**: three.js has no first-class bone-mask object. Create upper-body-only clips by filtering `clip.tracks` to the spine, arm and head bones (for example clone the clip and keep tracks whose names match the bone list). This gives a "wave while weight-shifting" partial layer.
- **Résumé throw**: author it as a clip (anticipation, throw, follow-through). At the release frame, detach the résumé mesh and hand it to a simple ballistic or second-order flight aimed at the camera. Apply squash on the *prop*, not the character (see Q6).
- **Motion matching**: for a single stationary hero character with a few dozen clips, motion matching is likely overkill. A hierarchical state machine plus additive layers covers the needs. No three.js motion-matching library was evaluated (see Gaps).

### Gaps
- No source was found confirming a production-ready motion-matching implementation for three.js/WebGPU.
- The interplay of `CCDIKSolver` with additive actions (ordering, `blendFactor` behaviour) wasn't confirmed from a source. Read `webgl_animation_skinning_ik` and `webgl_animation_skinning_additive_blending` together before relying on it.
- Whether three.js's WebGPU renderer has any animation-system differences from WebGL wasn't researched. As far as is known the animation system is renderer-agnostic, but this wasn't verified.

---

## Q5. Lessons from failed and successful assistants and mascots

### Takeaway
Characters fail when they *interrupt*, *presume*, *repeat* and *can't be dismissed* (Clippy, and plausibly Bonzi, though it wasn't researched here). They succeed when they are *ambient*, *responsive to the user's own actions* and *mischievous on a small scale without blocking work* (Desktop Goose's "pet" framing), or when they are tightly synced, state-machine-driven performances (Duolingo). Research adds: agents that cut their own frequency of interjection when ignored are rated less distracting, and social etiquette in behaviour changes how agents are received.

### Cited Findings
- **Clippy (Microsoft Office Assistant, 1997–2007)**: synthesised from [The New Stack](https://thenewstack.io/humanity-vs-clippy-lessons-from-microsofts-failed-virtual-assistant/), [Mental Floss](https://www.mentalfloss.com/technology/computers/tragic-life-clippy-worlds-most-hated-virtual-assistant), [Neowin](https://www.neowin.net/news/microsoft-ignored-focus-group-feedback-about-clippy/) and [Tom's Hardware](https://www.tomshardware.com/software/windows/clippy-microsofts-hapless-office-assistant-was-retired-25-years-ago-today-its-irritating-spirit-lives-on-in-100-copilots). Claims weren't individually matched to each outlet, and these are journalistic secondary sources.
  - It grew out of Microsoft Research's Lumiere project (Eric Horvitz), which used probabilistic inference to guess user goals.
  - Alan Cooper called it a "tragic misunderstanding" of that research and likened it to the rudest person in the office.
  - The canonical failure was interruption: typing "Dear" triggered an unsolicited offer to help write a letter. Turning it off was buried in options many users never found.
  - Focus-group women reportedly found the characters too male and "leering", and this feedback was reportedly ignored.
  - It was off by default from Office XP (2001) and removed in 2007.
  - A 2019 Microsoft Research paper reportedly concluded that it lacked interpersonal intelligence, getting between users and their work. This was seen only secondhand ([Office Watch, 2026](https://office-watch.com/2026/microsoft-clippy-history-copilot/)).
- **Swartz, "Why People Hate the Paperclip: Labels, Appearance, Behavior, and Social Responses to User Interface Agents"** (Stanford thesis, c. 2003; year not confirmed): labels shape perception, whether the agent is depicted as a character affects responses, behaviour such as following social etiquette or telling jokes affects responses, and labels amplify the effects of appearance and behaviour ([abstract summarised at jerz.setonhill.edu](https://jerz.setonhill.edu/?p=1399)).
- **Humanlike helpers can reduce enjoyment**: a *Journal of Consumer Research* study found people enjoyed a computer game less when helped by a humanlike helper than by one construed as a mindless tool. The reported mechanism is reduced sense of autonomy ([Mental Floss](https://www.mentalfloss.com/article/80539/new-study-investigates-why-we-hate-digital-assistants-clippy); original paper not opened).
- **Adaptive frequency and "volume control"**: an agent that learned to advise less when ignored, and showed its expected talkativeness by size and position, was found less distracting ([Gustafsson, LUCS 118](https://www.lucs.lu.se/fileadmin/user_upload/project/lucs/LUCS-pub/LUCS-118.pdf)). The same paper reviews literature arguing that agents reduce user control and need to know *when (and if)* to interrupt.
- **Duolingo (Duo and the World Characters)**: character performance is built in Rive with a state machine combining pose states and mouth-shape states, triggered by timing data so animation stays synced with audio ([Duolingo blog](https://blog.duolingo.com/world-character-visemes)). The AI video-call character Lily is fully state-machine driven (mouth, expressions, camera moves) ([Rive blog](https://rive.app/blog/duolingo-s-ai-powered-video-call-brings-lily-to-life)). Many "Duolingo-style mascot" posts on DEV Community come from a freelance Rive animator marketing services, so treat them as illustrative, not authoritative (for example [DEV Community](https://dev.to/uianimation/how-duolingo-uses-rive-for-their-character-animation-and-how-you-can-build-a-similar-rive-mascot-5d19)).
- **Desktop Goose (Sam Chiet / "Samperson", fan app based on House House's *Untitled Goose Game*)**: the goose roams over any open window and gets into mischief ([ComicBook.com](https://comicbook.com/gaming/news/untitled-goose-game-fan-app-brings-chaos-to-your-desktop)). The launch tweet reportedly reached about 185K likes and 72K retweets ([SVG](https://www.svg.com/186045/unleash-the-untitled-goose-on-your-desktop)). User comments describe it as a "pet", mention the pattering of its feet, and enjoy its pranks such as attacking the cursor ([itch.io comment](https://itch.io/post/6932514)). This is anecdotal evidence.

### Inferences
Design rules for the portfolio character:
1. **Never block content or the cursor.** No speech bubble or overlay should ever cover a project, form or button. This was Clippy's core sin, and the goose gets away with cursor pranks only because users opted into chaos.
2. **React to what the visitor does; don't propose what they should do.** Reactions to the visitor's own actions (typing, scrolling, sending, hovering) read as attentive. Unprompted suggestions read as Clippy. The "Dear…" example is the anti-pattern for "watching the visitor type": watch, don't offer help.
3. **Rarity is charm.** Big reactions (sleep, celebration, résumé throw) should feel like discoveries. Use per-session caps and habituation (Q3), and lower the character's activity if the visitor ignores it, as in Gustafsson's adaptive agent.
4. **Give users control.** Provide a visible but quiet way to calm or hide the character, and respect `prefers-reduced-motion` with a minimal-motion mode. Clippy's buried off switch was a major grievance.
5. **Personality through etiquette.** Glance away politely, don't stare during typing (gaze aversion), and don't lean into personal space (Smither, via LUCS 118). Swartz found social etiquette in behaviour changes reception.
6. **Avoid over-humanising helpfulness.** The JCR result suggests a humanlike helper can undermine autonomy. The character should be a companion or witness, not a helper that does tasks for the visitor. The résumé throw works because the visitor asked (clicked download); trigger it on intent, never unprompted.
7. **Sync matters.** Duolingo's polish comes from tightly timed state transitions. Celebrations should land on the actual success event (server ack for the sent message), not on button press.

### Gaps
- Bonzi Buddy, Shimeji, Tamagotchi, Apple Memoji/Animoji: no sources were retrieved in this session. Bonzi's spyware and adware reputation, the Tamagotchi "care" loop, and Animoji's appeal as face-tracked mirroring are commonly discussed but weren't verified here.
- No Duolingo source describing Duo's *idle* behaviour or reaction cadence was found.
- No primary interview with Sam Chiet on Desktop Goose's design intent was found (a Medium interview exists but its design discussion wasn't accessible).
- The original 2019 Microsoft Research paper on Clippy's lack of "interpersonal intelligence" wasn't located.

---

## Q6. Squash-and-stretch and exaggeration on a realistic-proportion stylised 3D rig: what works and what breaks?

### Takeaway
On a realistic-proportion rig, overt bone-scaling squash and stretch tends to break the character, because the shape no longer matches the material and proportions and starts to read as eerie. Exaggerate through **timing, pose, arcs, overshoot and facial intensity**, plus squash on **props and secondary elements**, not volume deformation of the body or head. Research on stylisation shows shape drives perceived realism and expression intensity, material drives appeal, and *mismatches* between shape and material stylisation read as unappealing or eerie.

### Cited Findings
- **Zell et al., "To Stylize or Not to Stylize? The Effect of Shape and Material Stylization on the Perception of Computer-Generated Faces" (SIGGRAPH Asia 2015, *ACM TOG* 34(6))** ([TU Dortmund PDF](https://ls7-gv.cs.tu-dortmund.de/publications/2015-stylize.pdf); [Crossref record](https://api.crossref.org/works/10.1145%2F2816795.2818126)):
  - shape is the main driver of perceived realism and expression intensity;
  - material is the key factor for appeal, with realistic materials generally reducing appeal and albedo texture the dominant material factor;
  - realism alone is a poor predictor of appeal or eeriness;
  - large mismatches between shape and material stylisation appear unappealing and eerie. This last point comes via a secondary summary ([student analysis](https://static1.squarespace.com/static/6339b666337f6700f6fa546d/t/636abccb67ae92538ae7fc35/1667939531484/VR_Paper_Study.pdf)).
- **Follow-up thesis (Drexel, 2021)**: adapting 2D characters to 3D with varied shape and material realism found material decisive for perceived realism and appeal ([Drexel Research Discovery](https://researchdiscovery.drexel.edu/esploro/outputs/graduate/991015080449404721)).
- **Engines and bone scale**: many game engines don't support bone scaling, so squash and stretch is often implied through extended poses ([Cooper, Game Developer 2019](https://www.gamedeveloper.com/production/the-12-principles-of-animation-in-video-games)).
- **Exaggeration must be consistent**: one level of exaggeration across the whole project, policed by the animation lead. "Real life never looks real enough" ([Cooper](https://www.gamedeveloper.com/production/the-12-principles-of-animation-in-video-games)).
- **Pixar *Elemental* (SIGGRAPH Talks 2023)**:
  - Pixar built a framework for fully simulated, animated and stylised fire characters ([Pixar Graphics, "Creating Elemental Characters: From Sparks to Fire"](https://graphics.pixar.com/library/ElementalFire)).
  - A curvenet "shaping rig" in Presto gave fine shape controls to every fire, water and air character ([SIGGRAPH History, "Shaping the Elements"](https://history.siggraph.org/learning/shaping-the-elements-curvenet-animation-controls-in-pixars-elemental-by-quang-nguyen-talbot-sheffler-hessler-fleischer-et-al)).
  - Ember and Wade reportedly had about 10,000 animation controls each, against about 4,000 for a typical Pixar rig ([Yahoo/press coverage](https://ca.news.yahoo.com/pixar-elemental-complex-required-animation-150000364.html)).
  - Director Peter Sohn reportedly said combining realistic eyes with realistic fire "looked terrifying", so the fire was stylised to keep Ember appealing ([Screen Daily](https://www.screendaily.com/features/seven-years-and-151000-computers-the-epic-story-behind-pixars-elemental/5189240.article); [AWN](https://www.awn.com/animationworld/its-elemental-my-dear-ember)). The exact attribution between these two outlets wasn't verified.

### Inferences
What should work on the owner's realistic-proportion stylised rig:
- **Timing exaggeration**: snappier accelerations, overshoot and settle (second-order f and ζ with ζ < 1 on head and torso), and longer holds on key poses (startle peak, celebration apex, end of a point).
- **Pose exaggeration within anatomical limits**: deeper anticipation crouches, more spine curve (line of action), bigger shoulder lift on a startle. These are real joint rotations, so they don't break the volume.
- **Face**: push FACS channel intensity at the apex of reactions (brows, cheek raise, smile) and decay quickly. Zell found shape drives expression intensity, so a stronger shape change reads as more expressive.
- **Subtle volume tricks**: very small, short-lived scale on non-skeletal soft parts (cheeks puffing, chest on a big breath) or corrective morph targets, rather than scaling the head or limbs.
- **Squash and stretch on props and effects**: the thrown résumé (stretch along the flight path, squash on "landing" at the camera), confetti and sparkles on celebration, "Zzz" glyphs when asleep. These carry cartoon energy without deforming a realistic face.
- **Smear-like motion blur**: a brief stretch can be faked with motion blur or ghosting on very fast arm moves (the throw) instead of bone scaling.

What is likely to break:
- Non-uniform scaling of the head or face on a realistic face: the mismatch between realistic material and cartoon deformation.
- Squash on skinned limbs without corrective shapes, which causes candy-wrapper and volume-loss artefacts.
- Inconsistent exaggeration: a cartoony celebration next to a realistic idle makes the character feel like two characters (Cooper's consistency rule).
- Realistic eyes that stare steadily while the rest is stylised. The *Elemental* "terrifying" anecdote and Zell's mismatch finding both suggest eyes and material must match the stylisation level. Keep eye shading and gaze behaviour slightly stylised (larger catchlights, smoother pursuit, frequent soft blinks).

### Gaps
- No controlled study was found on squash-and-stretch specifically applied to realistic-proportion 3D *bodies* (as opposed to faces) in real time.
- Mori's uncanny valley essay (1970) and later empirical tests weren't directly retrieved in this session.
- The *Elemental* fire-character talk PDFs weren't opened, so their specific techniques for stylising motion (beyond shape controls and neural style transfer for fire) are unverified.
