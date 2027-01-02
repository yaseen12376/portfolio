# Sheik Ahmed Yaseen: portfolio

Scroll-animated personal site, hung as an exhibition. Vanilla JS + Vite, GSAP
(ScrollTrigger / SplitText) and Lenis for smooth scroll, and three.js for the
live dioramas, loaded lazily. There is no framework. Headlines are Big
Shoulders Display, everything else Geist and Geist Mono, all self-hosted via
`@fontsource-variable`; icons are Phosphor (light), imported as raw SVG.

```bash
npm install
npm run dev        # http://localhost:3000
npm run build      # -> dist/
npm run preview    # serve the build
npm run qa:3d      # every QA suite, against the running dev server
```

---

## Still needed from you

1. **Blanks only you can fill.** A value of `'TODO_'` is hidden everywhere until it is filled in:

   | Where | Needed |
   |---|---|
   | `src/data/projects.js`, Attendance | Recognition accuracy % on your enrolled set |
   | `src/data/projects.js`, Indoor Tracking | Number of beacons deployed |
   | `src/data/projects.js`, ADRAF | Accuracy on FaceForensics++ and on Celeb-DF |
   | `src/data/resume.js` | The two certificates (name, issuer, year) |

   Not in any repo, so not on the site either: the AthleteVision event and its result, NeerNaadi's BUILDX Hackathon result and its team's size, any NASA Space Apps result, and the months of the older projects (`period` in `projects.js`; without it the résumé prints the year). The freelance row in `experience.js` runs July to November 2026, from the claims workbench's commits: correct it if that is wrong.
2. **Reprint the résumé after changing its data or layout:** `npm run gen:resume`, then commit `public/resume.pdf` and `public/resume.meta.json`. The build refuses a PDF that no longer matches (see Résumé below).
3. **Contact form endpoint.** Without one, the form opens the visitor's mail client with the message filled in. To make it post:
   ```bash
   cp .env.example .env.production   # then paste your Formspree URL into VITE_CONTACT_ENDPOINT, and commit it (every visitor's browser is told it anyway)
   ```

## Content

All copy lives in `src/data/`, apart from the hero, About bio and contact text in `index.html`.

| File | Holds |
|---|---|
| `projects.js` | The fourteen projects, in exhibition order. `tier` hangs each one: `stage` (a diorama on a stage of its own) or `large` / `small` (a piece on the collection shelf). Also `kind`, `period`, `metrics`, `role`, `team`, `techStack`, `scene3d` or `piece`, `poster` and `repo`; the notes at the top of the file explain each |
| `chapters.js` | What the models' chapters say: the captions and hints of the three stages' (their titles are in `projects.js`, where the stages print them) and the whole of the jars'. It puts them into `projects` when it loads, with the page's second file; a script that wants the projects whole imports them from here |
| `case-copy.js` | Each case study's long-form copy (overview, problem, approach, what I built, results, limitations), keyed by project id. A lazy chunk, fetched when the browser is idle |
| `experience.js` | Work, client and education rows |
| `skills.js` | Toolkit groups. Each tool's `match` list maps to project `techStack` names, which is how the "used in" counts are computed |
| `profile.js` | Name, contact links, location, education |
| `resume.js` | What only the résumé needs: its summary, one or two bullets per project, education details, certifications |
| `pieces.json` | Written by `npm run build:pieces`, never by hand: each built piece's version and whether it has a loop |

Rules the renderers rely on:
- **Everything is escaped** (`esc()` in `src/core/util.js`), so write plain text.
- **No em or en dashes** in visible copy. Use commas, colons or full stops. `npm run qa:claims` checks.
- **Facts come from the repositories** (code, git history, their own docs). A number is quoted only where a repo measured it.
- **`repo`** is only set for repositories that are public. `private: true` shows "Private repository" instead.
- **`num`** is derived from array order.

## Design system

Everything is in `style.css`, with tokens at the top.
- **Colour:** dark only, because the hero frames and the work are dark. There is one UI accent, violet `#a78bfa`. Turquoise, red and amber appear only inside project media, where they mean safe, unsafe and alert.
- **Shape:** inputs are 14px and everything interactive is a full pill. Content is not boxed: the work hangs frameless on the page colour, and text sits under hairline rules like wall text.
- **Motion:** content enters with a fade-up and unblur (`revealOnScroll` in `src/core/motion.js`). Everything collapses under `prefers-reduced-motion`.

## The work, as an exhibition

- **Stages, 01 to 03.** Retail Analytics, ConstructSafe and FinMind are live three.js dioramas (`src/three/`), each on a full-height stage beside its words. The stepper under the words follows the diorama's tour (`src/three/chapters.js`): a step fills as its chapter plays, clicking one takes the scene there, and Pause holds it. Phones get the Blender still and a tap to play; reduced motion and Save-Data get the still.
- **The collection, 04 to 13.** The other ten are pieces under glass: a small model of the project under a bell jar on a walnut base, rendered in Blender. Hovering a tile turns it (the loop is fetched on the first hover, never on touch, under reduced motion or with Save-Data, which show the poster). Its case study plays the larger loop, with a Pause button.
- **Live jars.** Every piece's case study goes further: its jar runs in three.js, exported from the same Blender scene (`npm run build:pieces -- <id> --stages live`), and takes over from the loop at the loop's own pose. Drag turns it. A tap on the glass lifts it clean out of the frame, and the camera comes in on what was under it: a resting pointer names the part under it, a tap on a part opens its chapter with the camera in on it, and "Put the glass back" sets it down. The explorer's buttons and the arrow and Enter keys do the same. Phones get a "Turn it in 3D" button first. Each jar has three to six numbered spots, every caption a real feature with numbers from the project's own repo (or the site's own words where its code is not on this machine). What the render animates in materials (a pulse, a ripple, a ticket changing colour) plays live from tracks sampled off the render (`src/three/piece-tracks.js`); what neither the clip nor the tracks can carry has a small module of the piece's own (`src/three/pieces/`). With the glass on, each spot's dot sits where its part shows through the dome, which bends the view (`PieceGlass.apparent()` in `src/three/piece-glass.js`), and what is see-through inside (bubbles, rain, a signal's links) is drawn by the glass alone, so the bent view passes through it and nothing shows twice (`PieceGlass.seeThrough()`). Rough parts under the glass take the light the render's glass passes on to them, from the room's strips and the spot (Cycles' glossy blur; `addGlassGlow()` in `src/three/room-sheen.js`), with one pair of weights swept over all ten jars against their posters. The many small parts the clip moves one by one (a track's trail of dots, a cloud's drops) are drawn as one batch per material (`src/three/piece-batch.js`). The models wear scanned surfaces (ambientCG, CC0: a sports hall's boards, a mat's vinyl grain, wet asphalt, bark, cardboard, brushed steel, painted wood, terrazzo, warehouse concrete, red oxide, brick, interlocking pavers, a lawn, teak, powder-coated steel), through `scripts/blender/pieces/_scans.py`; Mission Builder's arrays wear scanned cells and a scanned dust that each brush sweeps off by the game's own rule, the same in the live jar (`src/three/piece-dust.js`) as in the render.
- **Catalogue.** A plain list of all fourteen after the shelf, for reading at a glance.

## Asset pipelines

```bash
npm run publish:him     # the character's pictures: build/assets/character/ -> public/him/
npm run build:3d        # the three dioramas, baked in Blender into public/3d/<id>/
npm run build:pieces    # the ten pieces under glass, rendered in Blender into public/pieces/<id>/
npm run gen:resume      # public/resume.pdf, printed from the site's data
npm run gen:brand       # favicons, robots.txt
```

- **Outtakes.** The footer's reel is filmed from `qa/outtakes/` into `public/outtakes/` by `node scripts/build-outtakes.mjs`. It needs the dev server, ffmpeg and the footage, which `qa/outtakes/record.mjs` films off the page itself. The credits are in `src/data/credits.js`; the line about his movement there is what its library asks for, so it stays.
- **The character.** `scripts/blender/character/` builds him (head, hair, clothes, skeleton) and `anim/` moves him: one file an act in `anim/acts/`, over recordings from CMU's motion capture library, with the cloth simulated for each act. The packers (`anim/pack_*.py`, `scripts/build_shelf_glass.py`, `scripts/make-tab-faces.mjs`) write WebP pictures to `build/assets/character/`, which is git-ignored; `publish:him` puts them into `public/him/`, a folder a section. Pictures that belong in a row go a second to a file there (`src/character/clip-parts.js`, read by `src/character/pics.js`): one download each would be about 2,400 a visit. A phone gets the Hero at 1280 px and half the steps of its turn.
- **The character before him** was last on the site at commit `2ba5aca`. His Blender files (`scripts/blender/hero/`) stay because the new one's render guard and materials come from there; `scripts/encode-*.mjs` and the `pack_cameo_*.py` packed his pictures.
- **Shared link.** `node scripts/make-share-card.mjs` photographs the Hero into `public/og-image.jpg` (needs the dev server). A case study's link shows its own model: `node scripts/make-project-cards.mjs [ids]` makes `public/og/<id>.jpg` from the model's picture and the project's own words; run it again after either changes.
- **Pieces.** `scripts/blender/pieces/<id>.py` builds each model on a shared kit (`_kit.py`: the jar, brass rim, walnut base, paper tag and the museum light). `build-pieces.mjs` renders a poster still and a 144-frame turn (6 s at 24 fps) in Cycles, takes the lighter of each pixel and the page colour `#09090b` so the background is exactly the page (no alpha video, no blend modes), and encodes VP9 and H.264 loops at 720 and 1080 px plus WebP posters, failing any file over budget (tile loop 600 KB, header loop 1.4 MB, posters 90 and 160 KB). Work whose inputs have not changed is skipped, and an interrupted loop resumes where it stopped: `npm run build:pieces -- courier --stages still,loop,encode`. Needs Blender 5.2 on a CUDA GPU (40 to 55 minutes for a piece's loop on an RTX 3050 Ti); run one build at a time, since two at once render the same frames and each rewrites `public/pieces/manifest.json` from what it read at its start. The models borrowed from other repos are listed in `scripts/blender/pieces/sources.json` and copied into `build/` first; where they are on your machine goes in the git-ignored `sources.local.json` beside it (or the env variables it names).
- **Résumé.** `/resume/` is the résumé as a page (`resume/index.html`, `src/resume/`): two A4 sheets laid out from the site's own data. `gen:resume` prints it in Chromium to `public/resume.pdf`, which is committed because Vercel's build has no browser, and records a hash of its inputs in `public/resume.meta.json`; the build fails when they no longer match. The phone number is on the PDF and nowhere else: `gen:resume` reads it from the git-ignored `resume.local.json` (copy `resume.local.example.json`) and hands it to the page only while printing, so no page, script or committed source carries it (`npm run qa:resume` checks, and `vercel.json` keeps the PDF out of search results). `--no-phone` prints without it. The input hash leaves the number out, because a hash of a phone number is easily reversed, so after changing it run `gen:resume` yourself. `/resume/?edit=1` adds checkboxes for leaving projects out of a tailored print.

## QA

`npm run qa:3d` (with `npm run dev` running) runs every suite in `scripts/qa/` and prints one line each: the crowd engine, the scenes' features and simulation, parity (each diorama and live jar against its render, a jar at quality 0 whatever step the GPU had taken it to; five jars have bars of their own, each named with its score in `parity.mjs`) and framing, the page end to end (stages and steppers, the shelf's hover-play, case studies, the live jar, leaks), who gets 3D and the entry bundle (90 KB gzip at most), frame cost and pacing, the pieces as shipped (budgets, backdrops, loop seams), the forbidden-strings check and the résumé PDF. `--skip perf,parity` leaves suites out. Each suite also runs on its own, for example `npm run qa:pieces`.

To see a live jar move, `node scripts/qa/record.mjs --project mission-builder-3d` films its case study on a computer and on a phone into `build/qa/rec/<id>/` (MP4s and stills). The films are stepped frame by frame (`scripts/qa/smooth.mjs`): 60 frames to each second of the page's own time, every device pixel, the pointer drawn in, however long a frame takes to capture. A screen recording of the same page drops frames and judders where the page does not. It needs ffmpeg with libx264.

## Architecture notes

- The page's script comes in two files. `src/main.js` is the page itself: its words, menu, scrolling and curtain, within 90 KB gzip with what it imports (`scripts/qa/gate.mjs` checks). `src/rest.js` is everything that lives in it once it stands: him in every section, the case studies, the credits. The first asks for the second the moment it runs, and the curtain waits for both, for five seconds at most; if the second can't be fetched, the page works without him. Each section's styles are imported in `main.js`, whichever file its script is in, because they override each other in that order. Something new belongs in `rest.js` unless the page can't be read without it.
- `keepPlace()` in `src/core/smooth-scroll.js`: most sections are longer with him in them, so on a slow line the page grows under whoever has already scrolled down. They stay where they are, in the middle of a scroll too.
- `src/core/smooth-scroll.js`: Lenis and ScrollTrigger share one rAF loop in a fixed order. Don't add `scroll-behavior: smooth`; it fights Lenis.
- `src/sections/hero-layers.js`: the Hero is a room in layers (the set, his name, him, what stands in front), each on a canvas of its own and moved a little differently by the pointer. One ScrollTrigger owns the pin, the scrub and the step, with `refreshPriority: 1` so every trigger below measures against its spacer. The poster stands in until the first pictures are there; with reduced motion one still is all there is. Of him and of what is in front only the parts that hold something are unpacked (`src/character/cut.js`, in a worker) and sent to the graphics card (`src/character/sheet.js`): `publish:him` measures where they are and writes it into `hero.json`. The steps come a few files at a time, the nearest to where the visitor is first; whoever scrolls on before the opening can play goes without it.
- `src/sections/*-layers.js`, `case-him.js`: the same idea in the other sections, each with a style sheet in `src/styles/`. They read their pictures as they are needed, stop when they are off the screen, and leave the section readable without him.
- `src/sections/projects.js`: nothing below the hero is pinned. A diorama is made before its stage is reached and runs only while it is on screen.
- `src/sections/project-detail.js`: the case study is an overlay. Its media grows out of the tile that opened it, a plain GSAP tween measured in the viewport.
- `src/three/gate.js` and its clock `pace.js` are the only diorama code in the entry bundle and import nothing from three.js; the gate decides per visitor whether dioramas run live, on a tap, or not at all. Where they run live, the page's own are made one at a time as soon as the hero has its pictures, the nearest to the screen first (with less than 8 GB of memory, only those someone stops at).
- `src/three/slot.js` sets a scene up in stretches of about 5 ms with a picture in between, and only while the page rests (nothing scrolled or dragged for 250 ms), so nobody sees it done; until then its loop plays on. Scenes made at the same time take turns. What adds to a scene's set-up keeps to that: `await breathe()` between pieces of work (`pace.js`), `await rest()` before what goes on outside the page's thread, models through `loadModel()` (`stage.js`), pictures through `loadTexture()` (`textures.js`: unpacked off the thread, handed over some rows a frame, one picture at a time for the whole page: a 4096 px one takes the browser 35 ms and more just to set aside its memory), and any shader ordered for the very target it will draw into, then waited for, before it is used (`prepare.js`; three writes a different shader for the screen than for a target). The first picture is rehearsed out of sight: everything is drawn once into a single pixel, a few things at a time. `reflections.js` goes by names inside three's `PMREMGenerator`; after an update of three, look for its warning in the console.
- `src/three/engine.js`: one WebGL renderer draws every live view. Each frame steps by the browser's own frame time, and where frames keep coming late (a quarter of them, twice running, or more than one in twelve over three seconds) it steps quality down by itself: pixel density first, then a cheaper look through a jar's glass, and at the last step a jar's shadow map half as fine. After half a minute without late frames it tries a step back up (the slowness may have been another tab or app on the same GPU); a step up that brings late frames is undone within two seconds, and then it stays put for the visit. The GPU timer, where there is one, only says how far over (a GPU with work to spare clocks down, and its time fills the frame).
- `body` uses `overflow-x: clip`, **not** `hidden`. `hidden` makes body a scroll container and silently breaks sticky positioning and every pin.
- `vite.config.js` emits a real `/work/<id>/index.html` per project at build time, with its own title, description, canonical and a `<noscript>` copy of the case study, plus `sitemap.xml` (which lists `/resume/` too). `vercel.json` sends the old `/project/<id>` addresses there, and the retired `/project/ppe` to ConstructSafe.
- Links to files under `public/him/` and `public/outtakes/` (`VERSIONED` in `vite.config.js`) carry a version, a hash of what is in their folder, worked out by the build (`publicVersions`; `src/core/asset.js` adds it to the links scripts make). So `vercel.json`, which names the same folders, lets browsers keep those files for a year, and a new render under the same file names still reaches everyone at once. A new script that loads from one of them has to go through `asset()`.

## Deploy

Static. `npm run build`, then serve `dist/`. The site lives at `https://portfolio-nu-swart-gv2up4w1vw.vercel.app`, and that address is written in six places: `vite.config.js` (`SITE`: the project pages' canonicals and the sitemap), `src/resume/content.js` (`SITE`: the résumé's links), the canonical in `index.html` and `resume/index.html`, and the sitemap line in `public/robots.txt` and `scripts/gen-brand.mjs`. If the site moves to a domain of its own, change all six and reprint the résumé.
