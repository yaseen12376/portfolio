# Authoring Pixar-grade lean / walk / grab / throw animation in Blender 5.x (research notes, 12 Dec 2026)

Scope: (a) a lean idle loop with forearm/elbow on the left edge of a tall panel and ankles crossed; (b) step out, walk 2–4 steps, grab a sheet (the résumé), throw it toward camera; (c) walk back and settle into the lean. The rig is custom FK (root, hips, spine, chest, neck, head, clavicle/upper_arm/forearm/hand, thigh/shin/foot), with no finger bones and hand-pose meshes swapped by keyed visibility. Rendered in Cycles, authored from Python, on an RTX 3050 Ti 4 GB laptop.

Note on method: some sites blocked fetching (docs.blender.org and developer.blender.org returned 403; mocap.cs.cmu.edu had a certificate error). For those I relied on search snippets of the official pages or on mirrors, and say so where it applies. Prices from aggregator sites are flagged as unverified.

---

## 1. Motion sources and licences (late 2026): which libraries are safe for a public portfolio, and which have lean / crossed-leg idle, walk, pick-up and throw clips?

### Takeaway
For a public personal site, the licence-clean free libraries are Mixamo (royalty-free for personal and commercial work, no attribution, but no redistribution of the raw files), CMU mocap (may be used in commercial products, not resold), Rokoko's free packs (commercial use allowed, registration needed) and ActorCore free motions (commercial use allowed; interactive or real-time apps need a free Mass Distribution licence). Bandai Namco's dataset is non-commercial (CC BY-NC 4.0 per the official README; an older article says BY-NC-ND), so avoid it unless the site is clearly non-commercial. No source I found confirms a ready-made "lean on a wall with crossed ankles" clip in any free library, so expect to build the lean idle by hand or capture it yourself. Walk and throw clips do exist.

### Cited Findings
**Mixamo (Adobe)**
- Adobe's official FAQ says characters and animations can be used "royalty free for personal, commercial, and non-profit projects" (films, video games). The service is free with no extra purchase. It is not available for Enterprise or Federated IDs, or for users with a China country code. — [Adobe Mixamo FAQ](https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html)
- Attribution is not required. Raw character or animation files may not be redistributed (no asset packs or templates, no sharing files with customers or non-team members). The one excluded research use is training machine-learning models. This comes from a 2022 Adobe community FAQ, written when Mixamo was a "technology preview", so it may be dated. The terms in force at the time of use govern. — [Adobe community Mixamo FAQ: licensing, royalties, ownership, EULA and TOS](https://community.adobe.com/t5/mixamo-discussions/mixamo-faq-licensing-royalties-ownership-eula-and-tos/td-p/13234775)
- Forum reports name a Mixamo "Throw object" clip and several throw variants (e.g. "Goalkeeper Overhand Throw"), and a commonly used "Standing Idle". These names come from forums; I found no official clip list. — [Unreal forum: lift up and throw](https://forums.unrealengine.com/t/looking-for-a-character-lift-up-and-throw-animation/1243258); [three.js forum](https://discourse.threejs.org/t/mixamo-animation-issue/43102.md)
- Users say Mixamo idles such as "Breathing Idle" slide or drift a little in place. — [Adobe community thread on sequencing idles](https://community.adobe.com/t5/mixamo-discussions/sequencing-animations-from-idle-to-gestures-don-t-have-same-feet-position/m-p/14495636); [Unity forum](https://forum.unity.com/threads/how-can-i-avoid-from-the-player-being-moving-when-using-the-mixamo-idle-animation.1163342/)

**CMU Graphics Lab Motion Capture Database**
- Licence text, as quoted on mirrors: "This data is free for use in research projects. You may include this data in commercially-sold products, but you may not resell this data directly, even in converted form." (The CMU site itself could not be fetched: certificate error.) — [UPenn mocap page quoting CMU terms](https://fling.seas.upenn.edu/~mocap/cgi-bin/i.php); [Papers with Code: CMU Mocap](https://paperswithcode.com/dataset/cmu-motion-capture)
- Watch for conversions that carry different terms. A 2024 FBX conversion of CMU on 4TU.ResearchData is CC BY-NC 4.0 (non-commercial), so use the original BVH/ASF-AMC, or check which conversion you download. — [4TU FBX conversion of CMU](https://data.4tu.nl/datasets/0448aab2-3332-449f-a8e2-d208cb58c7df)

**Bandai Namco Research Motion dataset**
- The official GitHub README lists both datasets under **CC BY-NC 4.0** and the Blender visualisation scripts under MIT. Data is BVH, post-processed for noise removal, proportion alignment and clipping. Dataset 1 has 17 content types (daily activities, fighting, dancing), 15 styles (e.g. active, tired, happy) and 36,673 frames. Dataset 2 has 10 content types "mainly focusing on locomotion and hand actions", 7 styles and 384,931 frames. — [Bandai Namco Research Motiondataset README](https://github.com/BandaiNamcoResearchInc/Bandai-Namco-Research-Motiondataset/blob/master/README.md)
- **Conflict:** Automaton (2022) reported **CC BY-NC-ND 4.0** and "cannot be used commercially". The ND (no derivatives) clause would block retargeting and editing. The current README says BY-NC. The per-dataset LICENSE files were not read. — [Automaton, 2022](https://automaton-media.com/en/news/20220430-12213/); [Krita Artists thread on the ND problem](https://krita-artists.org/t/bandai-namco-motion-datasets-repository/43132)
- Paper describing the dataset: [arXiv 2306.08861](https://arxiv.org/pdf/2306.08861)

**Rokoko free assets**
- Rokoko's page offers 263 free assets "you can use in any animation, VFX, game, 3D project you want, including for commercial use". Download needs a sign-up form (name, email, creator type, main 3D tool). The page does not list the motion categories and gives no redistribution terms. — [Rokoko free mocap assets](https://www.rokoko.com/mocap/free-mocap-assets)
- The "10 free everyday idle animations" pack is FBX on a Mixamo skeleton at 30 fps, with finger motion, usable "from passion project to commercial use". The page also calls the pack "everyday walk cycles", which conflicts with its title, and does not list individual clips. — [Rokoko: 10 free everyday idle animations](https://www.rokoko.com/resources/rokoko-mocap-10-free-everyday-idle-animations)
- In 2020 coverage, free moves were licensed for commercial projects, and paid assets had a 3-year licence (the old model). — [CG Channel 2020](https://www.cgchannel.com/2020/03/get-150-free-mocap-moves-from-rokokos-motion-library); [fxguide](https://www.fxguide.com/?p=243997)

**ActorCore (Reallusion)**
- The Reallusion Content EULA grants a "Royalty-Free, non-exclusive, worldwide, limited commercial license". — [Reallusion Content EULA](https://www.reallusion.com/Content/EULA/EULA.htm)
- Free ActorCore assets are licensed for commercial use. Games or interactive applications need a free "Mass Distribution" licence, applied for from Reallusion. Edited motions may not be resold. These points come from 2022 coverage and forum posts. — [CG Channel 2022](https://www.cgchannel.com/?p=121885); [Reallusion forum](https://forum.reallusion.com/541812/Forum20.aspx)

**Lean and crossed-leg idles**
- I found no free-library clip confirmed as "lean against a wall with legs crossed". Paid packs exist: a Unity Asset Store pack of 100 wall-lean animations (back, left-side and right-side leaning, plus sitting against a wall), and a Misery Studio Unreal idle pack with wall-lean variations. Neither confirms crossed ankles. — [Unity Asset Store: 100 wall animations](https://assetstore.unity.com/packages/3d/animations/100-wall-outdoor-animations-293955); [Misery Studio idle pack](https://forums.unrealengine.com/t/misery-studio-idle-animation-pack/2708262)
- A Reallusion forum workaround for crossed-leg or folded-arm idles: mask the hips and legs, and layer upper-body idle motion over a held base pose, with "reach targets" for hips and feet. — [Reallusion forum: Idle sitting motions](https://forum.reallusion.com/360458/Idle-Sitting-seated-MOTIONS)

### Inferences
- The hero is shipped as pre-rendered Cycles frames (`public/hero/desktop/f_*.webp`). Only rendered pixels are distributed, never the FBX/BVH, so Mixamo's "no raw-file redistribution" rule and ActorCore's mass-distribution clause would not bite. If any of this motion is ever shipped as real-time data (glTF in a WebGPU hero), that counts as an "interactive application": re-check ActorCore (needs the free Mass Distribution licence), and prefer CMU, Rokoko, Mixamo or self-captured data.
- Bandai Namco: a job-seeking portfolio is arguably promotional, and so not clearly "NonCommercial". With the ND conflict on top, avoid it.
- Practical split: take **walk and throw** from Mixamo, Rokoko or CMU as a base, or as reference only. **Build the lean idle by hand** (pose-to-pose plus layered procedural breathing; see section 5), or capture it yourself (section 2). No library has the exact panel-edge, forearm-contact pose, and the stylised proportions would break a realistic lean anyway.

### Gaps
- No official, current Mixamo clip list. Search the live Mixamo site for "lean", "wall", "pick up", "throw", "toss" (an Adobe ID is needed).
- CMU's own FAQ page was not readable (certificate error). Its specific trials (e.g. "pick up", "throw") were not verified.
- The Truebones free packs' licence and content were not researched in this session.
- The Rokoko free-pack clip names are not listed on the pages fetched.
- The current ActorCore free-motion list and the Mass Distribution terms (2026) were not verified on Reallusion's site.

---

## 2. Video-to-motion from the owner's own phone footage: open-source and hosted options (quality, 4 GB VRAM, formats, licences)

### Takeaway
The strongest open-source route in late 2026 is **ExMR** (Oct 2026; world-grounded SMPL-X body, hands and feet, with BVH, FBX and Blender export, ground snapping and foot contacts). It is built on GVHMR and wrapped, with GVHMR, PromptHMR, FlowHMR and others, in the free **RGB MoCap** Windows GUI. But ExMR is tested at about 8 GB of VRAM, and every one of these model weights is research or non-commercial, except NVIDIA **GEM-X** (Apache-2.0 code, NVIDIA Open Model License weights; lower fidelity by one tester's account). On 4 GB, the realistic options are: the free ExMR Hugging Face Space (clips up to 20 s), RGB MoCap's FlowHMR (adaptive batching cut VRAM to about 2.8 GiB), a rented or Colab GPU, or a hosted tool. QuickMagic's commercial-use tier starts at about $14.90/mo; Move One Starter is $18/mo; DeepMotion starts at about $9/mo; Rokoko Vision has a free plan.

### Cited Findings
**Open-source methods**
- **ExMR** (Wehrbein & Rosenhahn; arXiv 2610.26213; a journal extension of FootMR, 3DV 2026; "a derivative of GVHMR"):
  - Pipeline: an initial whole-body estimator, then FootMR and HandMR predict residual rotations for the extremities. It uses YOLO11 with ByteTrack, Sapiens2 or RTMW 2D keypoints, SAM 3D Body and HaMeR features, and SimpleVO or DPVO camera motion.
  - Outputs: SMPL-X `results.npz`, a world-frame AMASS `.npz` "used for Blender", FBX via Blender, and `.bvh`. `--export_fps` resamples (e.g. to 24).
  - Ground and contacts: `--snap_to_ground` keeps the body touching the ground at least every 0.5 s and assumes one flat floor. v0.1.5 added foot contacts. `-s` flags a static camera.
  - Hands: no hand-accuracy numbers are published.
  - Hardware: tested on Linux with about 8 GB of GPU memory. An RTX 4090 processed a 37 s clip in 1 min 3 s (fast mode) or 2 min 58 s (accurate mode).
  - Licence: "educational, research and non-profit purposes only". YOLO is AGPL-3.0. SAM 3D Body weights are gated (manual approval).
  - Access: a Hugging Face Space handles videos up to 20 s with no install.
  - [ExMR GitHub](https://github.com/twehrbein/ExMR); [ExMR arXiv 2610.26213](https://arxiv.org/pdf/2610.26213)
- **GVHMR** (zju3dv; TPAMI 2026 version):
  - Licence: "educational, research and non-profit purposes only"; "Any modification based on this work must be open-source and prohibited for commercial use". Commercial use needs contact with the authors. The licence says nothing about outputs.
  - Speed: the network processes a 1430-frame (about 45 s) video in about 280 ms on an RTX 4090, excluding preprocessing.
  - Updates: on 2025-03-08, SimpleVO replaced DPVO as the default, and an `f_mm` focal-length option was added.
  - No VRAM figure is published.
  - [GVHMR LICENSE](https://raw.githubusercontent.com/zju3dv/GVHMR/main/LICENSE); [GVHMR README](https://raw.githubusercontent.com/zju3dv/GVHMR/HEAD/README.md); [GVHMR arXiv](https://arxiv.org/html/2409.06662v1); [TPAMI 2026](https://www.computer.org/csdl/journal/tp/2026/10/11548685/2h328mPhmA8)
- **Foot-skating comparison** (third-party diagnostic study, arXiv 2610.19729, EMDB-2; lower is better): WHAM 4.4, **TRAM 23.4** (the outlier), GVHMR 3.5, PromptHMR-Vid 3.5. — [A Diagnostic Study of World-Space Human Recovery Under High Camera Dynamics](https://arxiv.org/pdf/2610.19729)
- **WHAM** predicts foot-ground contact probability and refines root orientation and velocity from contacts. Its code is "available for research purposes" (licence page on the project site). — [WHAM arXiv](https://arxiv.org/html/2312.07531v2); [WHAM project](https://wham.is.tuebingen.mpg.de/)
- **PromptHMR-Vid** combines a temporal model with metric SLAM for world coordinates, following TRAM. — [PromptHMR arXiv 2504.06397](https://arxiv.org/html/2504.06397v2)
- **SAM 3D Body** (Meta): promptable single-image full-body HMR with a hand decoder.
  - Licence: the "SAM License", not MIT. It permits redistribution, including commercial, but bars military, nuclear, espionage and weapons uses. Weights are gated on Hugging Face.
  - Output: Meta's Momentum Human Rig (MHR; the mirror says Apache 2.0).
  - [SAM 3D GitHub](https://github.com/facebookresearch/sam-3d); [HF model card](https://huggingface.co/facebook/sam-3d-body-dinov3/blob/main/README.md); [arXiv 2602.15989](https://arxiv.org/abs/2602.15989v1)
- **NVIDIA GEM-X**: Apache 2.0 code; the model is under the NVIDIA Open Model License. NVIDIA says its training data was bought with licences to train and distribute. A third-party mirror says a GEM-SMPL variant keeps an NVIDIA non-commercial licence: a conflict to check. — [NVlabs/gem-x](https://github.com/NVlabs/gem-x); [HF nvidia/GEM-X](https://huggingface.co/nvidia/GEM-X/blob/main/README.md); [GENMO (related NVIDIA work)](https://github.com/NVlabs/GENMO)
- **RGB MoCap** (toyxyz; MIT-licensed GUI; article dated 9 Nov 2026):
  - Free and local on Windows (64-bit, NVIDIA GPU, OpenGL 4.3). The full install is about **70.9 GB**.
  - Backends: ExMR, FlowHMR, GVHMR (with the optional **HandFlow** add-on for finger motion), MAMMA (multi-view), PromptHMR (no fingers), PEAR (live preview), and GEM-X ("its model license permits commercial use, but the maintainer reports lower motion fidelity").
  - Memory: adaptive batching cut FlowHMR VRAM from 6.10 to **2.77 GiB**.
  - Contact correction reduces foot sliding.
  - Exports FBX, BVH and VMD, plus portable Blender projects with retargeting to Mixamo, VRM and PMX rigs.
  - The maintainer found ExMR's motion better overall than PromptHMR's.
  - [AlphaSignal article](https://alphasignal.ai/news/rgb-mocap-turns-phone-video-into-3d-animation-without-cloud-services); repo: https://github.com/toyxyz/toyxyz_RGBMocap
- **The body-model licence matters too.** The SMPL-X model licence grants use "for the sole purpose of performing non-commercial scientific research, non-commercial education, or **non-commercial artistic projects**". It bars "incorporation in a commercial product, use in a commercial service" and "production of other artifacts for commercial purposes". Commercial licences come via Meshcapade. — [SMPL-X model licence](https://smpl-x.is.tue.mpg.de/modellicense.html)
- Meshcapade commercial body-model licences: €2,000/yr (micro enterprise) and €10,000/yr (SME); R&D tiers at €600 and €3,000; a 30-day trial. A claim that Epic acquired Meshcapade in 2026 is unverified (single DEV Community post). — [Meshcapade avatar tech pricing](https://meshcapade.com/assets/avatar-tech); [DEV post (unverified claim)](https://dev.to/arkadiuss/a-3d-body-scan-for-nine-cents-without-smpl-4me1)

**Hosted tools** (prices change; verify on vendor pages before paying)
- **QuickMagic** (aggregator figures, inconsistent):
  - Free: 50 credits, 30 s max video, FBX only, 15-day storage, **no commercial use**.
  - Paid: Basic about $14.90/mo ($11.90/mo annual), with 200 credits/mo, 60 s videos and commercial use; Pro $49.90; Max $179.90; Studio $499.90. Some listings show $9.90–$9.99 entry prices instead.
  - Hand and finger tracking is offered, but degrades fastest on low-resolution video.
  - [iTechGuides review 2026](https://www.itechguides.com/products/quickmagic/); [QuickMagic's own comparison page](https://www.quickmagic.ai/Learning/getting-started/Best-AI-Motion-Capture-Tools-2026-Comparison)
- **Move One** (Move AI; single iPhone camera):
  - Official docs: Starter $18/mo + VAT with 60 credits/mo; Advanced $490/mo with 700 credits; overage billed per credit.
  - Credits per second of processed video: s1 (Gen 1) 6, s2 (Gen 2) 12. Taken literally, 60 credits covers only about 5–10 s of footage, so verify.
  - [Move One pricing (docs)](https://docs.move.ai/knowledge/move-one-pricing); [Move AI credits](https://docs.move.ai/knowledge/move-ai-pricing-plans-credits)
- **DeepMotion Animate 3D**: from about $9/mo, with higher tiers at $17, $39 and $83 (aggregators). A free plan has limited credits. — [Kreatli comparison](https://kreatli.com/blog/best-ai-powered-motion-capture-tools); [Film Threat](https://filmthreat.com/features/10-best-ai-tools-for-turning-video-into-3d-character-motion/)
- **Rokoko Vision** ("Vision 3.0"; browser-based webcam or video capture; dual-camera mode for more accuracy):
  - Rokoko's pricing page lists a free-forever **Starter** plan with recording and export, clean-up filters and FBX export.
  - Paid tiers conflict across sources ($20/m and $50/m yearly; or Plus $20 and Pro $50). One page lists "Vision AI video processing: 30s/month" for a tier.
  - [Rokoko pricing](https://rokoko.com/pricing/); [Rokoko Vision](https://rokoko.com/products/video)
- A 2026 roundup of AI mocap tools exists, from a vendor (Uthana), so it is not neutral. — [Uthana: Best AI Motion Capture Tools 2026](https://uthana.com/resources/best-ai-motion-capture-tools)

### Inferences
- **4 GB reality check.** ExMR (about 8 GB tested) and the full SAM 3D Body + HaMeR + Sapiens stack will probably not fit on a 3050 Ti 4 GB without offloading. Options in order of cost:
  1. The ExMR Hugging Face Space: free, 20 s cap, which is enough because each act is under 20 s.
  2. RGB MoCap with the FlowHMR backend (2.77 GiB after the batching fix), or GVHMR + HandFlow, run locally. Test GVHMR's real peak memory yourself.
  3. A rented cloud GPU or Colab for an hour.
  4. A hosted tool such as QuickMagic Basic, which states commercial use.
- **Licence posture for a personal portfolio.** All the strong open-source methods (ExMR, GVHMR, WHAM) are research or non-profit software, and SMPL-X is non-commercial, though it explicitly allows "non-commercial artistic projects". A personal portfolio with no sales is defensible as a non-commercial artistic use, but it is promotional (job-seeking), so it is a grey zone, not a clear yes. The cleanest options are:
  - (i) Use the capture **as reference only**. Key the motion by hand on the custom rig while watching the overlaid video. No model output is shipped, which is also the classic feature-animation practice of filming yourself for reference.
  - (ii) Use GEM-X (permissive weights, lower fidelity).
  - (iii) Use a paid hosted tool whose terms grant commercial use.
  - Since the result will be heavily re-keyed and stylised anyway (section 6), option (i) plus a capture-derived timing and arc track is both safe and good for quality.
- **Quality expectations for this sequence:**
  - Walk and weight shift: good, with world-grounded methods (GVHMR/ExMR/PromptHMR-Vid foot-skating around 3.5).
  - Throw: arm speed peaks over 2–4 frames, so it will smear or under-shoot. Film at 60 fps, export at 60, then retime to 24 by hand.
  - Hands: low-confidence. Your rig has no finger bones anyway, so read only the hand-pose *timing* (open, pinch, release) from the video, and swap the hand meshes on those frames.
  - The lean contact: monocular methods do not know the panel exists, so the elbow will float or penetrate. Re-pin it by hand (section 4).
- **Filming checklist** (derived from the methods' assumptions: static camera with the `-s` flag, single flat ground, full-body visibility):
  - Tripod, landscape, full body including feet in every frame, 1080p or higher at 60 fps, even lighting, fitted dark-on-light clothing.
  - A real door frame or panel to lean on, and a real table with paper.
  - Perform each act separately: lean idle about 15 s; step-out-walk-grab-throw about 8–10 s; walk-back-settle about 8 s.
  - Shoot a second, side-on angle for animator reference.
  - Perform *bigger* than natural: clear anticipation and held extremes. Section 6 cites research that mocap can yield cartoon motion "as long as the conditions are right".
- **On-brand for a CV engineer:** run ExMR/GVHMR yourself, export the AMASS `.npz` or BVH, then write a small Python retarget from SMPL-X joint rotations to the 17-bone rig. The rig is a subset of SMPL's kinematic tree, so the mapping is direct. Bake to F-curves with existing tooling.

### Gaps
- No published VRAM figures for GVHMR, WHAM, TRAM or PromptHMR. Peak memory on a 4 GB card is untested; measure it.
- TRAM's and PromptHMR's code licences were not found in this session.
- The full NVIDIA Open Model License text (commercial wording) and GEM-X's body-model dependency (SMPL vs SOMA) were not read.
- Plask's current status and pricing were not researched. Official QuickMagic and DeepMotion pricing pages were not fetched (aggregator figures only).
- No head-to-head throw or fast-arm benchmark was found for any method.

---

## 3. Retargeting onto a custom, non-standard armature in Blender 5.x (proportions, root motion, foot sliding)

### Takeaway
Blender 5.x still has **no built-in retargeting UI**. Its layered-action internals are not exposed in the UI. Use one of:
- **Auto-Rig Pro's Remap** (paid, about $50; lists support up to Blender 5.3; maps bones of differing names and orientations; has a Mixamo preset).
- The free, new **Bulletproof Retarget** (GPL-3.0; Blender 5.1+; heuristic auto-mapping for custom humanoids; hip travel scaled by leg length; root motion Full / In-place / None; editable JSON bone maps; but only 16 stars and minimal track record).
- The free **Rokoko plugin**, whose updates lag Blender releases.
- A **Python retarget of your own**. Given the 17-bone rig and Python-keyed pipeline, this is the most controllable option.

Short stylised legs need hip travel scaled by the leg-length ratio, plus foot re-planting with IK.

### Cited Findings
- **Bulletproof Retarget (v1.3.5, GPL-3.0-or-later):**
  - Mapping: auto-detects rig standards (Mixamo, Rigify, UE4/5, OptiTrack, Auto-Rig Pro, Daz, VRM, CC, MMD). Unknown skeletons go through a "Heuristic Auto-Guess" that tokenises bone names and walks parent/child chains. Missing target joints are skipped. A Bone Mapping panel allows per-joint fine-tune rotations and save/load of the mapping as JSON.
  - Proportions: hip travel is scaled by leg length (pelvis height), with a manual Motion Scale option. Chains are re-aimed at source joints. Rigid limbs cannot stretch, so it warns when hands or feet can't land.
  - Root motion: Full, In Place or None. Travel goes on the root or the hips. The root follows the pelvis centre to reduce foot slide.
  - Floor toggle: clamps pelvis height so feet stay above ground. There is no dedicated foot-lock.
  - Versions and maturity: Blender 5.0 is "allowed but untested"; 5.1+ is required. 9 commits, 16 stars. It writes a new action and never overwrites the source.
  - [Bulletproof Retarget GitHub](https://github.com/MondRubberduck/Bulletproof-Retarget)
- **Auto-Rig Pro:** the Remap module retargets between armatures with different bone names and orientations and has a Mixamo preset. Superhive lists Blender 2.93–5.3. A review gives the price as $50 (as of 29 Sep 2026). — [Superhive: Auto-Rig Pro](https://superhivemarket.com/products/auto-rig-pro/); [CGDive review](https://addons.cgdive.com/tools/auto-rig-pro); [CGDive retargeting add-ons compared](https://addons.cgdive.com/sub-categories/blender-retargeting-addons)
- **Rokoko Studio Live for Blender** (free, GitHub) does retargeting to custom rigs. Guides say it "has not yet been updated to fully work with the latest Blender version" and its update cycle lags. — [Rokoko Blender plugin GitHub](https://github.com/Rokoko/rokoko-studio-live-blender); [CGDive: Rokoko addon](https://addons.cgdive.com/tools/rokoko-addon)
- **Blender core (5.x):**
  - Slotted actions arrived in 4.4.
  - In 5.1, actions store data in layers and strips internally, but this "isn't exposed in the UI yet". It is exposed in the Python API, and it is "purely in preparation for future animation features". Action evaluation got much faster for armatures with many keyed bones.
  - `ANIM_OT_convert_legacy_action` was removed (all actions are layered).
  - [Blender 5.1 Animation & Rigging release notes](https://developer.blender.org/docs/release_notes/5.1/animation_rigging/); [Blender 5.1 manual: Actions](https://docs.blender.org/manual/en/5.1/animation/actions.html); [Layered Actions dev docs](https://developer.blender.org/docs/features/animation/animation_system/layered/)
- **Copy Global Transform became core in 5.0.** It is "no longer an add-on, but is fully integrated into Blender itself". Operator IDs are unchanged, and its properties moved to `scene.tool_settings`. It gained "Fix to Camera" and "Relative" copy-paste in 4.2. — [Blender 5.0 Animation & Rigging release notes (via search snippet; page 403 to fetch)](https://developer.blender.org/docs/release_notes/5.0/animation_rigging/); [Copy Global Transform manual (4.5)](https://docs.blender.org/manual/en/4.5/addons/animation/copy_global_transform.html); [4.2 release notes](https://developer.blender.org/docs/release_notes/4.2/animation_rigging/)
- **Expy Kit:** appears in retargeting roundups, but no details on Blender 5.x support were found. — [CGDive retargeting add-ons compared](https://addons.cgdive.com/sub-categories/blender-retargeting-addons)

### Inferences
- **Recommended path for this rig: retarget in Python, not with an add-on.** Your armature (root, hips, spine, chest, neck, head, clavicle/upper_arm/forearm/hand, thigh/shin/foot) maps one-to-one onto a subset of SMPL/Mixamo joints. A script can:
  1. Build a source and target rest-pose correspondence.
  2. Per frame, convert each source bone's world rotation into the target bone's local space: `target_local = inv(target_parent_world) @ (source_world @ rest_offset)`, where `rest_offset` corrects for differing rest orientations.
  3. Key quaternions on your existing per-frame pose functions.
  4. Optionally fold spine1/2/3 into spine/chest by splitting the rotation, e.g. slerp 50/50.

  This matches how you already author (Python, PCHIP), keeps everything deterministic, and avoids add-on version lag. Use Bulletproof Retarget as a cross-check, or as a quick path for Mixamo or Rokoko FBX.
- **Proportions** (short legs, big head):
  - Scale root/hip translation by `target_leg_length / source_leg_length`. That covers both vertical bob and forward travel; Bulletproof does the same.
  - Reduce spine bend amplitude by about 10–20%, because a big head amplifies the head's arc.
  - Keep arm rotations but re-aim the hands in world space for contacts (the paper, the panel).
  - Expect the stride to be "too long" for short legs even after scaling. Re-time the walk to more, shorter steps (e.g. 3 instead of 2), rather than stretching legs.
- **Root motion:** keep travel on `root` (ground-projected pelvis XY + yaw) and the bob on `hips`. Root animates the path panel → object → panel. Author it as a simple spline path with eased speed, then lock feet.
- **Foot sliding fix (no foot IK in the rig yet):**
  1. Add IK controllers: an empty per foot, an IK constraint on `shin` with chain length 2, and a pole target in front of the knee.
  2. Detect contacts. Use ExMR or WHAM contact flags, or a velocity threshold (foot world speed < about 2 cm/frame and height < about 2 cm).
  3. During each contact span, key the IK target at the foot's mean world position; outside contacts, let it follow the retargeted foot.
  4. Blend IK influence over 2–3 frames at contact boundaries, then bake to FK with visual keying so the final rig stays FK-only.

  Copy Global Transform's "paste to selected keys" / relative copy (now core in 5.0) is the interactive equivalent for pinning a planted foot over a key range.

### Gaps
- The Auto-Rig Pro Remap price and 5.2 compatibility should be confirmed on the live Superhive listing.
- I could not fetch Blender's own manual (403) to confirm Copy Global Transform's 5.x UI location.
- The Expy Kit 5.x status is unknown.
- Whether Rokoko's plugin currently works on 5.2 is unconfirmed.

---

## 4. Contacts and constraints: pinning the elbow on the panel edge, crossed legs on a stylised body, hand-to-prop attachment

### Takeaway
Treat every contact as a world-space target, then bake to FK:
- **Elbow on the panel edge:** an IK constraint on `upper_arm` with chain length 2 (so `clavicle` absorbs breathing), targeting an empty parented to the panel. A second aim or Copy Rotation keeps the forearm along the edge.
- **Crossed ankles:** foot IK targets on the floor plus pole targets, then "cheat to camera". Fix thigh and trouser interpenetration with **corrective shape keys driven by thigh rotation**.
- **Paper grab and release:** a **Child Of** constraint from the paper to `hand`, with influence keyed 0→1 at the grab frame (constant interpolation), "Set Inverse" at that frame, and a visual-transform key plus influence 1→0 at release, followed by a keyed or simulated flight.

### Cited Findings
- **Copy Global Transform** (core in 5.0) copies and pastes world-space transforms. "Fix to Camera" (4.2+) keeps a bone or object fixed relative to the camera across frames. "Relative" copy-paste (4.2+) pastes relative to another object. — [Copy Global Transform manual (4.5)](https://docs.blender.org/manual/en/4.5/addons/animation/copy_global_transform.html); [Blender 4.2 release notes](https://developer.blender.org/docs/release_notes/4.2/animation_rigging/)
- **Copy Transforms** matches location, rotation and scale to a target, with mix modes "Before Original (Full)" and "Split Channels" and selectable target/owner spaces. "Remove Target Shear" avoids shear when parents are scaled non-uniformly. — [Blender manual: Copy Transforms (5.3)](https://docs.blender.org/manual/de/5.3/animation/constraints/transform/copy_transforms.html)
- A forum technique for crossed-leg or folded idles: hold hips and feet with "reach targets" (IK goals) and layer only upper-body motion. — [Reallusion forum](https://forum.reallusion.com/360458/Idle-Sitting-seated-MOTIONS)

### Inferences
These are the recommended technical setup; standard Blender rigging practice, not verified against the 5.2 manual in this session because the manual returned 403.

- **Elbow pin while the body breathes:**
  1. Create an empty `panel_elbow_pin` parented to the panel object at the edge contact point.
  2. Add an IK constraint on `upper_arm` with target `panel_elbow_pin`, chain_count 2 (upper_arm + clavicle), and a pole target behind or outside the elbow for a stable plane. The IK solves the upper-arm tail (the elbow) to the pin, so chest breathing and hip sway move the shoulder while the elbow stays put. The clavicle shrugs slightly, which reads as natural.
  3. For the forearm lying along the edge, add a Damped Track (or Locked Track) on `forearm` toward a second empty further up the edge. Alternatively, leave the forearm FK for small hand gestures and limit it with a Limit Rotation.
  4. To keep the *contact surface* (sleeve, not bone) on the edge, offset the pin by sleeve thickness along the panel normal, and check from the camera.
  5. Bake: Pose > Animation > Bake Action with "Visual Keying" and "Clear Constraints", or `bpy.ops.nla.bake(visual_keying=True, clear_constraints=True)`. Bake per act, so the final Cycles render uses plain FK keys.
- **Weight distribution in the lean:**
  - Most weight is on the panel elbow and the *standing* (panel-side) leg, so the hips tilt down toward the support side.
  - The spine is a C-curve toward the panel, the head tilts away (counter-balance), and the free leg crosses in front with the toe resting.
  - Line of action: one clean diagonal from foot to elbow. A lean that is too vertical reads as standing.
- **Crossed ankles on stylised short legs:**
  1. Drive each foot by IK (as in section 3), with targets on the floor. The crossing foot sits slightly forward and on its toe-ball (foot pitched 15–30°).
  2. Thigh interpenetration is likely with bulky wool trousers. Fix it in this order:
     - (a) **Cheat to camera.** Open the knees or rotate the hips 5–10° so the overlap hides behind the front leg in the hero camera. The pose only needs to read from one angle.
     - (b) **Corrective shape keys** on the trouser mesh, sculpted at the crossed pose and driven by the thigh's rotation (driver variable of type Rotational Difference, or the thigh's local Z/X rotation, mapped 0→1 between rest and crossed angles).
     - (c) Avoid cloth sim for trousers in an idle loop: sim jitter breaks seamless loops. If you need it, sim once and bake, then loop-blend the ends.
  3. Your procedural skin weights will pinch at the hip crease and the knee back. One corrective shape key for "hip flexion + adduction" and one for "knee flex" covers both the crossed pose and the walk.
- **Hand-to-paper attachment:**
  - Paper rest: the paper is an object parented to the table/world.
  - Grab frame `G`:
    - Child Of (target = armature, subtarget = `hand`). Key influence 0 at `G-1` and 1 at `G`, with *constant* interpolation.
    - At frame `G`, click "Set Inverse" (in Python: set the constraint's `inverse_matrix` to the inverse of the hand's world matrix at `G`, then `constraint.set_inverse_pending`, or compute it directly) so the paper doesn't jump.
    - Swap the hand mesh to the "pinch/grip" pose on the same frame (your keyed-visibility system; constant interpolation).
  - Release frame `R`:
    - Snapshot the paper's world matrix (Apply Visual Transform, or Copy Global Transform), key it, and key Child Of influence to 0 at `R`.
    - Swap the hand to an "open/flick" pose at `R` or `R+1`.
    - Animate the flight from `R` onward.
  - Alternative: two Child Of constraints (world empty and hand) with complementary keyed influences. That is easier to edit later.
- **The paper's flight toward camera:**
  - A flat sheet is hard to read and flutters unpredictably. Either keep it a single sheet with a keyed tumble (1–2 rotations, slight S-curve), or let it fold in the air.
  - Cloth sim on a subdivided plane (pinned to the hand until `R`, then unpinned via vertex-group weight keyed to 0) gives a natural flutter. Bake it and art-direct the end frames so the sheet fills the lens.
  - Use Cycles motion blur (shutter about 0.5) on the release frames so the arm snap reads at 24 fps.

### Gaps
- I could not fetch the Blender 5.x manual pages for Child Of / IK (HTTP 403). The constraint behaviour above comes from long-standing Blender practice and is not re-verified for 5.2.
- No source was found for corrective-shape-key or driver specifics for trousers on crossed legs.

---

## 5. Animation craft for this exact sequence: timing at 24 fps, anticipation, overlap, arcs, a living lean idle, seamless looping

### Takeaway
At 24 fps, a natural walk is "on 12s" (one step per 12 frames, two steps a second). For a short-legged stylised character on a relaxed stroll, use about 12–14 frames per step, so 2–4 steps is about 24–56 frames.

The throw needs a slower, readable wind-up with a brief hold at the top, a release of only 2–4 frames, and a follow-through and settle longer than the release.

An idle feels alive through layers with different periods:
- breathing (subtle; inhale slower than exhale; a wave from belly to chest);
- a weight shift over a longer 8–12 s cycle;
- small head and foot accents, overlapped so the character never fully stops.

Each layer's period should divide the loop length, so the loop is seamless.

### Cited Findings
- **Walk timing:** "most people walk 'on 12s'", i.e. a step every 12 frames, about 2 steps per second at 24 fps. A gait range of 8–16 frames per step is cited.
  - Be careful with the units: some sources quote frames per *cycle* (2 steps), others per *step*. A 16-frame *cycle* is a slow run or "cartoon" walk (6 frames per step in that table, as given).
  - These are secondary sources on Richard Williams-style timing; the book text itself was not retrieved.
  - [SIGGRAPH Education: Learning to Walk](https://education.siggraph.org/static/HyperGraph/animation/character_animation/walking/learning_to_walk.htm); [Monmouth University: Walk Cycle](https://animation.monmouth.edu/instruct/?p=351); [Pluralsight: 12 steps to a great walk cycle](https://www.pluralsight.com/blog/tutorials/12-steps-walk-cycle-animation)
- **Throw:**
  - The wind-up builds propulsion; a bigger wind-up gives a bigger payoff. A brief pause at the top of the wind-up makes the action read clearly. Anticipation makes the following action feel more forceful. Follow-through carries the hand or object past its end point, and loose parts (cloth, hair) lag.
  - Wind-up, throw and follow-through are named as the three phases.
  - At 24 fps, a half-second wind-up is about 12 frames. Short strikes read better with a longer preparation and a hold after the hit.
  - Several of these are general tutorials, not authoritative frame tables.
  - [StudioBinder](https://www.studiobinder.com/blog/what-are-the...); [Animating Kids: Recipe 13 – Throw](https://animatingkids.squarespace.com/white-hat/recipe-13-throw); [Wikipedia: Anticipation (animation)](https://Www.Wikipedia.org/wiki/Anticipation_(animation)); [PremiumBeat](https://www.premiumbeat.com/blog/animation-easing-anticipation-follow-through/); [WikiDocs (Korean) on short strikes](https://wikidocs.net/461484)
- **Idle "alive" craft:**
  - Animation Mentor: breathing often starts in the belly and moves up through the chest "almost like a wave". The inhale is often slower than the exhale, and each body part reacts with a slight delay. — [Animation Mentor blog](https://www.animationmentor.com/?p=87282)
  - AnimSchool (June 2024): build idles in layers. A base breathing up/down, then a slight head movement, then accessories, overlapped so the character never fully stops. — [AnimSchool: Breathing Life into Idle Animations](https://blog.animschool.edu/2024/06/14/breathing-life-into-idle-animations)
  - MoCap Online game-dev guide:
    - Breathing travel should be subtle, about **1–2 cm** of vertical chest travel. No visible breathing looks frozen.
    - **8–12 s** cycles can carry a more complex weight shift.
    - The head floats a few millimetres with the breath.
    - Blend in from locomotion over **0.2–0.4 s**.
    - Fidgets every 30–60 s.

    All of these are single-source figures. — [MoCap Online: Idle animation guide](https://mocaponline.com/blogs/mocap-news/idle-animation-game-dev-guide)
  - Breathing can be driven from the hips, with the chest following on the inhale (informal forum advice). A cycle must start and end on the same pose. — [Blender Artists: character breathing](https://blenderartists.org/t/character-breathing/1208159)
  - Adobe Character Animator's "Breathe" behaviour parameterises breathing as breaths-per-minute between min and max chest scale, a useful mental model for a procedural layer. — [Adobe Character Animator: Body behaviours](https://helpx.adobe.com/adobe-character-animator/desktop/behaviors/learn-more-about-behaviors/body--auto-animating-.html)

### Inferences
These are derived timing recommendations for this character at 24 fps. They are practitioner rules of thumb assembled from the cited principles, not sourced frame tables, so tune them by eye.

**Act (b): step out, walk, grab, throw** (total about 5–7 s, 120–170 frames)

| Beat | Frames @24 | Notes |
|---|---|---|
| Thought or "decision" beat in the lean (eyes/head turn to the paper first) | 8–12 | Eyes lead by about 2–4 frames, then head, then chest: overlap. |
| Anticipation: sink slightly, push off the panel with the elbow | 6–10 | The hips drop 1–2 cm, then shift over the standing foot. Uncross the feet here. |
| Push-off and first step (catching the fall away from the panel) | 10–14 | The first step is a "falling" step, faster than the rest. |
| Walk 2–4 steps | 12–14 per step (24–56 total) | Short legs: favour more, shorter steps. Hip bob on the passing position. Arms counter-swing with a 2–3 frame drag at the hands. |
| Decelerate, plant, reach for the paper | 8–12 | The last step is shorter. Weight goes forward. The hand leads the reach on an arc, not a straight line. |
| Grab (contact, pinch) and small "lift-check" | 3–6 hold, then 6–10 lift | Swap the hand mesh at contact. Slight drag in the wrist on the lift. |
| Turn toward camera / reposition | 8–12 | Line of action toward the lens. |
| Throw wind-up (arm and shoulder back, chest counter-rotates, weight on the back foot) | 10–16 | Ease into a **moving hold** of 3–6 frames at the top (a small drift, never a dead freeze). |
| Release (acceleration) | **2–4** | The fastest beat: the hips lead, then chest, shoulder, elbow, wrist (successive breaking of joints). Swap to the open hand at release. Motion blur on. |
| Follow-through (arm crosses the body, weight onto the front foot) | 8–12 | Overshoot past the end pose by about 5–10%. |
| Settle / "watch it fly" hold | 12–24 | A slight recovery and breath. The head follows the paper's arc. |

**Act (c): walk back and settle into the lean** (about 3–4.5 s, 72–110 frames)
- A turn on the spot (8–12), then 2–4 steps at 12–14 each.
- Approach the panel and reach the elbow out early. The contact is the *anticipation* of the lean.
- Weight transfers onto the elbow over about 6–10 frames, with a small compression (the shoulder rises).
- Cross the free foot over in about 8–12 frames, ending on the toe-ball.
- Final settle with a decaying wobble: 12–20 frames, ending exactly on frame 0 of the idle loop's pose, so it blends into the cycle.

**Act (a): lean idle loop.** Choose a loop length L = 288 frames (12 s), within MoCap Online's 8–12 s band. Make every layer's period divide L:
- **Breath:** a 96-frame period (4 s; three breaths per loop). A typical resting adult rate is roughly 12–20 breaths/min, i.e. a 3–5 s period; that physiology range was not verified in this session.
  - Inhale about 55% of the period, exhale about 45%, per the "inhale slower" note.
  - Chest rise 1–2 cm at real scale. Scale to your character's height, and exaggerate slightly for stylisation.
  - The belly leads the chest by 3–4 frames; the shoulders and clavicle lag 2–3 frames.
  - Head counter-motion of a few millimetres.
- **Weight shift:** one 288-frame cycle. Over about 40 frames, the hips slide about 1–2 cm toward the panel and the support knee locks; hold; then return.
- **Accent layer**, once per loop at different times, e.g.:
  - a foot tap or toe roll on the crossed foot at about frame 150 (10–14 frames);
  - a head tilt or glance toward camera at about 60 (16–24 frames, with an eye-dart blink);
  - a fingertip drum is impossible without finger bones, so use a wrist roll instead.

  Accents must start and end at zero offset within the loop.
- **Seamless looping in Blender:**
  - Author each layer as a periodic F-curve with a Cycles modifier, or generate it in Python as a sum of periodic functions with integer cycles per L.
  - Make sure frames 0 and L match in value *and* tangent.
  - For hand-keyed accents, key the frame-0 pose again at frame L and use Cycles "Repeat with Offset" only on root channels that need it (none here).
  - Check by rendering L+24 frames and scrubbing across the seam.
- **Pixar-flavour principles to apply throughout:**
  - Arcs on the hands and head: check with Motion Paths.
  - Overlap and successive breaking of joints on the throw and walk-arm swings.
  - Slow-in/slow-out everywhere except the release.
  - Asymmetry: never mirror left and right timing exactly.
  - "Moving holds" instead of frozen poses: small drift of 1–2% between key poses.
  - Strong silhouette readability from the hero camera on each extreme.

### Gaps
- Primary text of Richard Williams' *Animator's Survival Kit* (walk on 12s and 16s, throw timing) was not retrieved; the walk timing above comes via secondary teaching pages.
- No Pixar or Disney talk with specific idle-breath or throw frame counts was found.
- Blender Studio course content (e.g. its animation fundamentals or "walk cycle" courses) and iAnimate material were not reached.
- The resting breath-rate range (12–20/min) is general knowledge, not verified here.

---

## 6. Polishing mocap into stylised, Pixar-like motion (exaggeration, noise removal, retiming, pose-to-pose over mocap)

### Takeaway
Treat captured or library motion as *timing and weight reference*, not final animation:
1. Smooth the noise (Blender's Graph Editor Butterworth filter).
2. Reduce it to key poses and breakdowns.
3. Rebuild pose-to-pose with pushed extremes, stronger arcs and contrastive timing (fast release, longer holds).
4. Optionally run a cartoon-style filter (an inverted Laplacian-of-Gaussian adds anticipation and follow-through automatically) on the stylised layer.

Research (a QUT PhD) finds mocap can yield cartoon motion "as long as the conditions are right", which mostly means performing it big and clear in the capture.

### Cited Findings
- **Butterworth smoothing** in Blender's Graph Editor (merged July 2023; Key ▸ Smooth ▸ Butterworth Smooth; the slider is a frequency cutoff). — [Blender PR #106952](https://projects.blender.org/blender/blender/pulls/106952); [Manual PR #104511](https://projects.blender.org/blender/blender-manual/pulls/104511)
- Autodesk notes that a Butterworth filter avoids "over-averaging" mocap and removes noise without affecting curve minima and maxima, so it keeps extremes. — [Maya: Smooth Filter (Butterworth)](https://help.autodesk.com/cloudhelp/2023/ENU/Maya-Animation/files/GUID-8EB80B47-6181-43DF-B2EA-E20D0A547C84.htm)
- Dense mocap curves are hard to edit. Automatic keyframe reduction (pattern matching) leaves the final polish to the animator. — [SciTePress 2017: Adding Cartoon-like Motion to Realistic Animations](https://www.scitepress.org/Papers/2017/61740)
- The **Cartoon Animation Filter** (Wang et al. 2006) applies an inverted Laplacian of a Gaussian to the motion signal, adding anticipation, follow-through, exaggeration and squash-and-stretch. Uniform exaggeration across all motions can look repetitive, so animator input is still needed. — [Wang et al. 2006, The Cartoon Animation Filter (PDF)](https://grail.cs.washington.edu/wp-content/uploads/2015/08/wang-2006-tca.pdf); [SciTePress 2017](https://www.scitepress.org/Papers/2017/61740/61740.pdf)
- "Stylizing Motion with Drawings" (Li, Gleicher, Xu, Shum, SCA 2003): the animator redraws silhouette features on rendered frames, and the edits are propagated back into the motion. This is a model for "drawover" passes. — [Li et al. 2003 (PDF)](https://research.cs.wisc.edu/graphics/Papers/Gleicher/Mocap/StylizingMotionWithDrawings.pdf)
- Rubber-like exaggeration (Kwon & Lee 2007) exaggerates trajectories while allowing link-length violation (stretch). — summarised in [search results; Kwon & Lee 2007](https://cga.yonsei.ac.kr/63894afa-fd34-4731-9e37-e229f8aa090b)
- QUT PhD (Steven Mohr): mocap "can, in fact, be an effective tool in creating cartoon-style motion as long as the conditions are right". — [QUT eprint 132351](https://eprints.qut.edu.au/132351)
- More exaggeration gives a more stylised, cartoony look; less stays closer to realism. — [Pluralsight: exaggeration](https://www.pluralsight.com/resources/blog/upskilling/pushing-rigs-limit-using-exaggeration-appealing-animation)

### Inferences
**Pipeline recommended for this project.** It combines the cited techniques with your existing Python and PCHIP authoring.

1. **Capture or source** at 60 fps (your own video via ExMR, GVHMR or RGB MoCap, or Mixamo, Rokoko or CMU clips). Export BVH or AMASS NPZ.
2. **Retarget** with your own Python mapping (section 3). Resample to 24 fps *after* smoothing, so the throw's peak isn't aliased.
3. **Clean.** Butterworth smooth per channel: a low cutoff on the torso, a higher one on the arms so throw velocity survives. Re-plant feet with IK contacts, re-pin the elbow on the panel, and bake.
4. **Extract key poses.** Pick extremes where angular-velocity magnitude crosses zero or is at a minimum (contacts, passing positions, wind-up top, release, follow-through end). This is the same idea as the cited keyframe reduction. Keep about 1 key per 4–8 frames as breakdowns.
5. **Rebuild pose-to-pose** on those keys with your PCHIP splines:
   - Push extremes 10–25%: deeper wind-up, bigger follow-through, more hip tilt in the lean, more head tilt.
   - Simplify silhouettes, and make arcs explicit (check Motion Paths).
   - Retime for contrast: stretch anticipations and holds, compress the release to 2–4 frames.
6. **Overlap layer.** Add offsets of 2–4 frames for head, hands and chest relative to the hips (successive breaking of joints). Put the breathing layer on top of the idle.
7. **Optional procedural stylisation.** Implement the Cartoon Animation Filter on selected channels: convolve the rotation curves (log-quaternion or Euler) with an inverted LoG, kernel σ about 2–4 frames at 24 fps, and a gain chosen per beat (strong on the throw, none in the idle). Never apply it uniformly; the cited caveat is repetitiveness.
8. **Secondary.** Sleeve and turtleneck overlap via corrective shapes or a short cloth bake. The paper's flutter is simulated. Hand-mesh swaps are timed to contacts.
9. **Review loop.** Playblast (Viewport Render Animation) with motion paths on hands and head, onion-skin by eye, and compare side by side with the reference video. Then do the final Cycles render with motion blur.

- **Why not ship raw mocap:** realistic mocap on a big-head, short-leg Pixar proportion reads as "uncanny / floaty". Proportion changes alter the perceived weight, and the eye expects stylised characters to have stylised timing (clear holds, snappy accents). Using capture as the *timing and weight skeleton* and re-keying the poses fixes this. It also sidesteps the non-commercial-licence question, if you treat the video only as reference.

### Gaps
- No current, practical studio guide (2025–2026) for a "pose-to-pose over mocap" workflow in Blender specifically was found. The workflow above is synthesised from research papers and general practice.
- Blender Graph Editor operators beyond Butterworth (Decimate, Scale from Neutral, Blend to Neighbor, etc.) were not verified for 5.2 in this session, because the manual was blocked.
- No Pixar or Disney talk on stylising mocap was located. Autodesk MotionMaker's "bring your own data" stylisation is Maya-only and paid, and was not evaluated. — [Autodesk blog](https://blogs.autodesk.com/media-and-entertainment/motionmaker-bring-your-own-data-amplifies-stylized-animation/)
