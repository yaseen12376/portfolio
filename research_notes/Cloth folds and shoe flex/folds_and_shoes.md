# Procedural folds and shoe flex for a stylized skinned character

Legend: [S] = backed by a source I found; [E] = my estimate (anatomy, drawing practice, shoe construction knowledge), tune by eye. No source I found gives numeric fold angle ranges, so every angle/size number below is [E] unless marked.

Caveat on sourcing: web search returned abstracts, catalog entries, forum threads and patents, not full texts of Hogarth, the Pixar talks or the Naughty Dog talks. Claims attributed to those are limited to what the snippets said.

Units: "garment" sizes are fractions of local limb/torso circumference or height. Character: head ~1/3 height, so the torso is short; scale fold sizes to the torso, not to a realistic adult.

---

## 0. Fold vocabulary (what to model)

- Hogarth's *Dynamic Wrinkles and Drapery* names seven fold types: pipe, zigzag, spiral, half-lock, diaper, drop, inert. [S, secondary] Other teachers use variants (Proko lists pipe, diaper, half-lock, spiral, flag, compression/Z, plus inert).
  - Compression (zigzag/Z) folds: form at the inside of a bend (elbow, knee, waist). Axis perpendicular to the compression direction.
  - Spiral: wrap around a tube that is twisting (forearm, torso twist).
  - Pipe/drop: hang from a support point (sleeve hanging under arm, trouser leg hanging from the knee).
  - Half-lock: a tube changes direction (trouser leg bending at the knee, hem on shoe).
  - Diaper: between two support points across a wide surface (belly between hips and ribs when hunched; less relevant here).
  - Inert: no response to motion; ignore.
- For this character use only three displacement primitives: (a) compression ridge (a band across the bend, sinusoidal profile), (b) diagonal/spiral band (compression band rotated by twist), (c) drape/pipe vertical ridge (hangs under gravity, driven by limb orientation, not by a joint angle).
- Sources:
  - Seven folds list: https://mitpressbookstore.mit.edu/book/9780486418025 (Dover "Drawing the Draped Figure", same family of content), https://libcat.library.tamu.edu/Record/in00001095644/Description (catalog record, Dynamic Wrinkles and Drapery)
  - Proko fold lessons: https://www.proko.com/lesson/a-review-of-the-7-folds , https://www.proko.com/course-lesson/intro-to-drapery
  - Pluralsight, folds for clothing: https://www.pluralsight.com/blog/creative-professional/the-6-fold-types-every-illustrator-should-know-for-drawing-clothing
  - Anatomy of folds on costumed figure: https://www.nma.art/videolessons/the-anatomy-of-folds-on-the-costumed-figure/

## 1. Sweater and torso

Thick chunky knit behaves differently from woven shirt cloth: high bending stiffness relative to its weight, large radius of curvature, resists sharp creases, and has stretch. Result: fewer, rounder, wider, softer folds; folds look like rolls/pillows rather than creases. [E; consistent with Pixar's note that rounder folds and stiffer cloth were used for a chunky/miniature look in Up, see Kutt talk below]

### Forward bend and crouch (torso flexed ~35° plus hip flexion ~120-140° in the crouch)

| Fold | Location | Type / axis | Count | Size | Driver [E] |
|---|---|---|---|---|---|
| Belly/waist compression | front, between lowest ribs and hem, centered on the navel | horizontal compression roll, axis = left-right, slightly curved (smile-shaped, ends drooping toward the sides) | 1 main + 1 smaller below it (2 total max; add a third only for a very loose hem) | main roll ~12-18% of torso width tall (crest to trough), spanning ~60-70% of the torso width, fading to zero at the sides; depth (displacement) ~3-5% of torso width; the roll overhangs downward | spine+hip flexion sum (waist crease angle). Starts at ~15°, full at ~70-90° of combined trunk-over-thigh flexion. In the crouch the thighs fold up so the sweater front pushes against the thighs, adding a second roll lower |
| Side-hip fold | hip sides, diagonal from the iliac crest toward the groin | short diagonal compression ridge, 1 per side | 1 | ~25% of torso width long, depth 2% | hip flexion, 40° to 110° |
| Back stretch | upper and lower back | taut, no folds; fabric smooths (negate any existing noise), tiny vertical tension lines at most | 0 | | forward lean; fade existing back detail by ~50% |
| Hem ride-up at back | back hem | hem rides up 3-6% of torso height, may expose a thin gap of trouser waist when crouched deeply; the hem forms a shallow upward arc | | | trunk flexion 25° to 60°. For a loose sweater at the hips, hem lift at back plus the front hem dropping onto the thighs |
| Front hem | front | hem sags and bunches onto the thighs, a soft double-layer roll along the hem | 1 | ~5% torso height | hip flexion >70° |
| Roll neck | collar | the roll neck is a tube; on forward head tilt the back of the tube stretches, the front compresses into 1-2 soft horizontal rolls under the chin | 1-2 | rolls ~20% of neck height | neck flexion (head pitch down) 20° to 45° |

Twist (throw: torso rotates ~30-45° relative to the pelvis): spiral/diagonal tension folds from the hip on the lagging side toward the opposite ribs, 2-3 soft diagonal ridges, angled ~30-45° from horizontal, spanning front-and-side, depth ~2-3% torso width, driven by spine yaw. Stretch folds (tension "pulls") rather than compression folds on the side opposite the twist. [E]

Knit specifics for the displacement fields [E]: use low-frequency sine profiles with wide, rounded crests and slightly tighter troughs; keep wavelength ≥ 10-12% of torso height; avoid sharp creases; add a faint stitch-scale normal/bump independent of the folds. Folds in the front should be asymmetric (left slightly different from right) so they don't look mirrored.

Sources:
- Pixar "Adding Style, Folds, and Energy to the Costumes of Soul" (Kutt, Fong, Klohn, SIGGRAPH 2021 talk): https://history.siggraph.org/?p=76795 and PDF https://history.siggraph.org/wp-content/uploads/2022/06/2021-Talks-Kutt_Costumes-of-Soul.pdf. Per snippet: Soul uses clean lines and few folds; Up used rounder folds and stiff cloth; forcing specific folds with rigs and constraints tended to look stiff.
- Pixar "Art Directed Costumes at Pixar" course notes: https://history.siggraph.org/wp-content/uploads/2025/09/2018-SA_Courses_Kutt_Art-Directed-Costumes-at-Pixar-Design-Tailoring-and-Simulation-in-Production.pdf
- Pixar Coco garments: https://graphics.pixar.com/library/CocoGarmentsTalk/paper.pdf
- Hypertextural garments on Soul: https://history.siggraph.org/?p=76945

## 2. Sleeves

Chunky knit sleeves are fairly loose tubes, bunched at the wrist/forearm because they are longer than the arm when relaxed.

| Fold | Location | Type | Count / size | Driver [E] |
|---|---|---|---|---|
| Inner-elbow compression | inside of elbow, on the forearm side just below the crease and upper-arm side just above | horizontal-ish ridges across the arm (axis perpendicular to the limb), curving slightly so ends angle toward the elbow point | 2 (one main, one smaller) per elbow; at deep flexion add a third. Crest height ~10-15% of local sleeve diameter, spacing ~0.4-0.6 sleeve diameters | elbow flexion starts ~40°, peak ~130°. Under 40° nothing |
| Outer elbow | point of elbow | stretch: smooth, slight pull lines radiating from the point (1-2 faint) | 0-2 | elbow >90° |
| Forearm bunching | forearm toward the cuff | 2-3 soft rings (accordion/push-up) around the tube, spacing ~0.5 sleeve diameter, depth 8-12% of sleeve diameter | 2-3 | present at rest if the sleeve is long; increases by ~30% when elbow flexes >90° and when the wrist hangs below the shoulder is relaxed. Static weight 0.3, to 1.0 with elbow flexion |
| Spiral on forearm twist | forearm | diagonal bands, 1-2 turns max | | forearm pronation/supination beyond ±45°; keep subtle |
| Armpit/shoulder fold, arm raised overhead (throw wind-up) | underarm, front of the shoulder, side of the torso | the sleeve and sweater body pull up: diagonal compression folds converging into the armpit, 3-4 radial creases fan from the armpit down the upper arm and side of chest; the body hem is dragged up on that side ~5-8% torso height | 3 radial; length ~30% of upper arm; depth 3-5% | shoulder abduction/flexion 60° starts, full at 150-170° |
| Pipe/drape fold | underside of the upper arm when the arm is held out | hanging pipe fold, vertical-in-world | 1-2 | upper arm angle from vertical, 30° to 90° |

## 3. Trousers (dark, slim-ish)

Slim trousers have little spare fabric: folds are short, crisp-ish, fewer and shallower than the sweater; mostly stretch/tension at the front of the knee and compression behind.

| Fold | Location | Type | Count / size | Driver [E] |
|---|---|---|---|---|
| Behind-knee compression | back of knee (popliteal) | horizontal ridges across the leg, converging toward the crease | 2-3 stacked, tighter spacing than sweater: ~0.25-0.35 of local leg diameter; depth ~6-10% of leg diameter | knee flexion starts 30°, full ~120° (deep crouch peaks near 140-150°; hold at max) |
| Front-of-knee stretch | kneecap | fabric pulls tight over the patella; 2-3 faint radial tension lines around the cap, the cloth lifts off the thigh slightly above the knee giving a small tent | 2-3 shallow, 3% depth | knee >60°; peak 140° |
| Shin "lap" folds | lower shin just below the knee (front) | a pair of diagonal slack folds as the slack from the thigh collapses | 1-2 | knee >100° |
| Groin/hip crease | front of the hip | strong diagonal compression folds running from the outer hip across the front of the thigh toward the groin ("hip fold"); the main crease lies along the inguinal line | 2 main + 1 minor, length ~50% of the thigh circumference, depth ~8-12% leg diameter | hip flexion starts ~25°, mid at 70°, peak ~120-140° (deep crouch) |
| Seat/back-of-thigh stretch | buttocks, back of thigh | stretched taut; a horizontal tension band under the buttock at deep crouch | 1 faint | hip >90° |
| Thigh lap | top of thigh against belly | when the thigh lifts, the trouser front bunches up against the torso; combine with the sweater's front hem roll | | hip >100° |
| Hem break | ankle | half-lock: 1-2 soft horizontal folds of the trouser bottom resting on the shoe (the "break"); hem sits on top of the shoe vamp, covers the shoe collar by ~15-25% of leg thickness | 1-2 | static; deepens with ankle dorsiflexion >15° (crouch) where the front of the hem rides up/slides up the shin and the back of the hem drops over the heel counter |

Hem behavior [E]: slim trousers are anchored by fit, so on dorsiflexion the front of the hem lifts 10-20% of hem height up the shin and the sock/shoe collar shows; on plantarflexion (toe off) the hem drops back over the ankle. Implementation: treat the hem as a loop that follows the shin bone with only partial (~50%) influence from the foot bone, plus an outward offset (radial) so it always sits outside the shoe collar. Build a "no-go" collision proxy: a slightly oversized foot/ankle ellipsoid; push any hem or ankle vertex out to the shoe collar's radius (Section 4).

## 4. Shoes (black leather, chunky round-toe derby)

### Real shoe behavior
- Vamp creasing occurs where the shoe bends at the metatarsophalangeal joints (ball of foot); a patent on wrinkle-minimizing shoes confirms the vamp wrinkles when the toe-cap seam does not overlie those joints and the heel is raised in walking. https://patents.google.com/patent/US2572948 ; also https://www.gentlemansgazette.com/anatomy-of-a-dress-shoe/ (vamp creasing inevitable, parts glossary).
- Flex point: sole bends at a flex line at the ball, a reduced-thickness section is often used to enable it (athletic shoe patent, https://patents.google.com/patent/US4354319). 
- Heel counter: the stiffest part at the back, cups the heel, stays rigid (Gentleman's Gazette link above; counter stability patent https://patentimages.storage.googleapis.com/ea/77/f7/612ce5fa499f7a/US4736531.pdf).
- Nike parts-of-a-shoe: https://www.nike.com/sg/a/parts-of-shoe-anatomy (vamp, quarter, collar, tongue vocabulary).

### Toe break [E for numbers]
- Location: across the vamp at the ball of the foot, at ~65-72% of the shoe length from the heel (the flex line is slightly angled: the outer (little-toe) side is a bit further back than the big-toe side? In practice the metatarsal line is oblique ~10-15° from the shoe's lateral axis). Use the oblique line.
- Shape: 2-4 parallel creases for leather (1 main deep crease + 1-2 fine), but for a stylized chunky shoe use 1 broad crease plus 1 shallow one behind it. Crease is an arc concave toward the toe (curving like a shallow smile when seen from above, ends pointing toward the heel).
- Size: main crease width ~15-20% of shoe width... (the crease spans the full width of the vamp, ~90% of the shoe width), depth ~4-6% of shoe height (stylized: up to 8%), crease wavelength ~ 8-10% of shoe length.
- Driver: ball (toe) joint flexion (dorsiflexion of the toes relative to the forefoot). Start at ~10°, full at ~35-45°. The upper at the crease is compression on top, stretch on the sole side: the sole bends but does not crease; the welt/side wall shows a small notch.
- Sole: bends only at the ball, rest flat. Skin the sole to the foot bone fully except the 10-15% of shoe length around the flex line where weight blends between foot and toe bones. A stiff shank keeps midfoot rigid.
- Heel counter: weights 100% foot bone; no deformation. Heel lifts with the heel and stays rigid.
- Collar/topline: the opening gives with ankle motion; on dorsiflexion the front of the collar/tongue is pressed by the shin; on plantarflexion the back of the collar opens from the Achilles. Displace the collar rim outward ~3-5% of ankle width on the pressed side; keep a 1-2 mm margin so the leg never passes through; the collar should squeeze (compress ~5%) at the sides.
- Tongue: sits under the laces; in dorsiflexion, a small bulge/fold appears at the front of the ankle where the tongue meets the shin (1 soft ridge), driver ankle dorsiflexion >15° (peak ~35°). Keep laces on a flat top surface (derby, open throat).

### Behavior in a deep crouch and walk [E]
- Deep crouch with hips near heels: ankle dorsiflexion ~25-35°, and for a short-legged big-head character the heels may lift or stay flat; assume heels stay on the ground until ~30° dorsiflexion, past that, either the heel lifts (rises up on the ball) with the toe bending ~30-50°, or you hold flat feet. Real people with normal ankle mobility often rise onto the balls of the feet in a deep squat if the torso is leaning forward and not holding on. For this act (hips near heels, 35° trunk lean) I recommend heels lifted ~1-2 cm worth (stylized) with the ball joint bending 30-45° (strong toe break, strong sole bend).
- Walk cycle: heel strike (ankle ~0°, toe up ~10-15°, no toe bend), foot flat (0), heel off (heel rises, toe joint extends 20-30°), toe off (toe joint extends 40-60° briefly before leaving ground). The toe break forms between heel off and toe off; it is smooth and released at swing. For a 2-step walk a toe bend of 30-35° peak is enough.
- Ankle cross, leaning (end pose): one foot rests on the toe tip; toe joint bend ~20-30° with a light toe break and shoe side rolled; the crossed ankle's collar presses lightly, add a soft dimple.

### Rigging practice
- A separate toe/ball bone is standard (character rigs and game rigs use a "ball" joint). A forum answer notes shoes can bend by being weighted to the figure's toe body part; positioning the bend axis at the ball line and using an inner/outer falloff region for weights is the practice (old Poser/DAZ threads, low quality): https://api.renderosity.com/forums/threads/2765339/sp3s-rig?page=2
- Corrective shape for the toe break: driven by ball bone rotation (RBF/pose-space, see §5). Epic's rig editing docs describe RBF solvers driving corrective joints from driver joint rotation: https://dev.epicgames.com/documentation/metahuman/metahuman-stylized-character-body-rig-editing and https://dev.epicgames.com/documentation/metahuman/maya-pose-editor
- Trouser-hem collision: either offset-and-clamp (project the hem verts radially out of an ankle ellipsoid) or bake the hem into a shape key driven by ankle angle. Not found documented; my method. [E]

## 5. Production practice for skinned clothing without sim

- Pose-space deformation (Lewis, Cordner, Fong, SIGGRAPH 2000): store corrective displacement for key poses; interpolate with radial basis functions over pose (joint angle) space, fixes collapsing joints and gives you pose-dependent shapes. Paper: https://www.scribblethink.org/Work/PSD/PSD.pdf , DOI 10.1145/344779.344862, https://dblp.org/rec/conf/siggraph/LewisCF00 , overview https://en.wikipedia.org/wiki/Pose_space_deformation , SIGGRAPH history https://history.siggraph.org/?p=118265
- MetaHuman: RBF solvers on driver joints blend corrective joints and shapes, wrinkle triggering is hooked to materials externally: https://dev.epicgames.com/documentation/metahuman/metahuman-dna-rig-definition-and-rig-operation
- Wrinkle maps: neutral normal map plus contraction/extension maps blended by joint rotation; one patent exposes regions of a wrinkle map by joint position: https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8115774 ; forum: https://forums.unrealengine.com/t/wrinkle-maps-tension-maps-how-do-you-set-them-up-workflow-requirements/51011 ; CryEngine blend-control joints: https://www.cryengine.com/docs/static/engines/cryengine-5/categories/23756816/pages/44959598 ; Unity The Blacksmith (blendshape-driven wrinkle maps): https://unity.com/blog/technology/wrinkle-maps-in-the-blacksmith . I did not find Naughty Dog / Spider-Verse / Fortnite specifics; do not rely on those.
- Stylized practice (Pixar Soul talk above): few clean folds, art-directed; forcing folds via rigid constraints can look stiff, so add secondary motion. 
- Typical activation curves [E]: drive weight w = smoothstep(a, b, angle), where a = start and b = full. Examples: elbow inner folds smoothstep(40°, 130°); knee back folds smoothstep(30°, 120°) (user's example; keep); hip crease smoothstep(25°, 120°); ankle dorsiflexion tongue smoothstep(12°, 32°); toe break smoothstep(10°, 40°); neck roll smoothstep(15°, 45°); shoulder fold smoothstep(60°, 160°). Use an ease-in so folds don't "pop"; use a one-pole smoothing filter (time constant ~2-3 frames at 24 fps) on weights; include hysteresis of ~5° if the angle jitters. A second-stage fold (second ridge) fades in at ~60-70% of the first's range.
- Common mistakes [E]: (1) folds that pop: a hard threshold on angle; use smoothstep and precompute weights from a smoothed curve. (2) Too many small wrinkles that read as noise, especially on thick knit: cap at 2-3 folds per region and wavelength ≥ 8% of limb length. (3) Folds that slide across the body: define fold fields in rest-pose bone space (UV/bone-local coordinates), anchored to a bone, not to world or screen. (4) Mirrored/identical folds on both sides: vary by 10-20%. (5) Folds that ignore gravity (hem should hang). (6) Displacement larger than the garment thickness so it interpenetrates the body; clamp displacement against the underlying body offset surface (knit sweater thickness ~1-2% torso width as minimum offset). (7) Normal-map-only folds at silhouette: need real displacement where the fold is on the silhouette (crouch side view).

## 6. Linear blend skinning problems and fixes

- Candy-wrapper twist at the forearm and shoulder; elbow/knee collapse (volume loss on bends near 180°); groin/hip crush in a deep crouch; shoulder collapse when the arm goes overhead.
- Dual quaternion skinning (Kavan et al. 2007): avoids candy wrapper and collapse but introduces bulging at bent joints; implement by blending dual quaternions: https://www.cs.utah.edu/~ladislav/kavan07skinning/kavan07skinning.pdf ; Disney's extension: https://media.disneyanimation.com/uploads/production/publication_asset/98/asset/dualQ.pdf ; optimized centers of rotation (Le and Hodgins): https://la.disneyresearch.com/wp-content/uploads/Real-time-Skeletal-Skinning-with-Optimized-Centers-of-Rotation-Paper.pdf . In Blender the Armature modifier has a Preserve Volume option (dual quaternion). Use it on limbs but test with weights, because bulging can fight with the fold fields.
- Twist/helper bones: spread the forearm twist over 2-3 bones (weights 0.33/0.66/1.0 of the wrist roll), same for upper arm; reduces the candy wrapper without removing it: https://autodesk.com/learn/ondemand/curated/realtime-rigging-twist-and-roll-joints/5ZgzmWz7kGjceEzcRKMiEY , https://polycount.com/discussion/comment/1354546 ; stretchable and twistable bones: https://history.siggraph.org/?p=197630 .
- Volume-preserving correctives: a corrective shape per joint (elbow, knee, hip, shoulder) driven by pose space (PSD). For the knee, a "bulge" shape inflates the sides of the knee outward ~5-8% as the knee bends past 90° (vendor claims ~85% knee cross-section retention at 120°, https://superhivemarket.com/products/joint-fix/docs, vendor, treat as marketing). For the hip crouch: a corrective that pushes the groin and front thigh outward and the buttock back, since LBS crushes the front-of-hip. Shoulder overhead: add a helper bone in the armpit and a deltoid corrective, driven by arm elevation angle.
- Recommendation for your setup [E]: use LBS (or DQ with Preserve Volume only on limbs), twist bones on forearms and upper arms, then add corrective shape keys for elbow, knee, hip crouch and shoulder overhead, then add fold displacement on top. Do the volume correctives first, folds second, so folds ride on a healthy volume.

## 7. Implementation sketch (Geometry Nodes, rest-pose bone space)

For each fold: define in rest pose a local frame (bone head, bone axis), center position c, direction axis a, width w, wavelength λ, count n, amplitude A. Displacement along the vertex normal: d = weight(θ) * A * profile((p - c)·a / λ) * mask(p). Profile: for knit, 0.5(1 - cos(2π t)) with a rounded top; for trousers, sharper (|sin|^0.7). Mask: smooth radial/band falloff so folds fade at the sides (no hard edges). Weights keyed per frame from joint angles with smoothstep(a, b) and a low-pass filter. Fold amplitudes fade near the silhouette-contact surfaces (thigh/belly contact) to avoid intersection.

---

## Reference list (all links)
- Pose space deformation: https://www.scribblethink.org/Work/PSD/PSD.pdf , https://dblp.org/rec/conf/siggraph/LewisCF00 , https://history.siggraph.org/?p=118265
- Kavan dual quaternions: https://www.cs.utah.edu/~ladislav/kavan07skinning/kavan07skinning.pdf
- Disney DQ: https://media.disneyanimation.com/uploads/production/publication_asset/98/asset/dualQ.pdf
- Pixar Soul costumes: https://history.siggraph.org/?p=76795 , https://history.siggraph.org/wp-content/uploads/2022/06/2021-Talks-Kutt_Costumes-of-Soul.pdf
- Pixar art directed costumes: https://history.siggraph.org/wp-content/uploads/2025/09/2018-SA_Courses_Kutt_Art-Directed-Costumes-at-Pixar-Design-Tailoring-and-Simulation-in-Production.pdf
- Pixar Coco: https://graphics.pixar.com/library/CocoGarmentsTalk/paper.pdf
- MetaHuman DNA/RigLogic: https://dev.epicgames.com/documentation/metahuman/metahuman-dna-rig-definition-and-rig-operation
- MetaHuman Pose Editor: https://dev.epicgames.com/documentation/metahuman/maya-pose-editor
- Wrinkle maps: https://forums.unrealengine.com/t/wrinkle-maps-tension-maps-how-do-you-set-them-up-workflow-requirements/51011 , https://unity.com/blog/technology/wrinkle-maps-in-the-blacksmith , https://www.cryengine.com/docs/static/engines/cryengine-5/categories/23756816/pages/44959598 , https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8115774
- Shoes: https://www.gentlemansgazette.com/anatomy-of-a-dress-shoe/ , https://patents.google.com/patent/US2572948 , https://patents.google.com/patent/US4354319 , https://patentimages.storage.googleapis.com/ea/77/f7/612ce5fa499f7a/US4736531.pdf , https://www.nike.com/sg/a/parts-of-shoe-anatomy
- Shoe rigging (weak): https://api.renderosity.com/forums/threads/2765339/sp3s-rig?page=2
- Twist bones: https://autodesk.com/learn/ondemand/curated/realtime-rigging-twist-and-roll-joints/5ZgzmWz7kGjceEzcRKMiEY , https://polycount.com/discussion/comment/1354546 , https://history.siggraph.org/?p=197630
- Fold drawing: https://www.proko.com/lesson/a-review-of-the-7-folds , https://www.proko.com/course-lesson/intro-to-drapery , https://www.pluralsight.com/blog/creative-professional/the-6-fold-types-every-illustrator-should-know-for-drawing-clothing , https://www.nma.art/videolessons/the-anatomy-of-folds-on-the-costumed-figure/ , https://libcat.library.tamu.edu/Record/in00001095644/Description
- Joint Fix (vendor): https://superhivemarket.com/products/joint-fix/docs
