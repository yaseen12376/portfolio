# Compositing a pre-rendered (and optionally real-time) 3D character into a web page's DOM, with no frame around him

Scope: transparent video, alpha image sequences, stacked-alpha video, occlusion with DOM elements, grounding (shadows, fringes), transparent WebGPU overlay, and performance budgets. Browser state is as of late 2026 where sources allow. Each section flags what is uncertain.

Local facts measured in this repo on 2026-12-12 (used below as a baseline):
- The current hero `public/hero/desktop/` has 180 WebP frames, 1920x1080, **RGB with no alpha** (PIL reports mode `RGB`), 5,772,168 bytes in total, about **32 KB per frame**. `public/hero/mobile/` has 156 frames and 1,789,348 bytes, about **11.5 KB per frame** (the mobile frame size was not checked). Measured with `du -sb` and PIL in the repo.
- The installed three.js is **0.186.1** (`node_modules/three/package.json`).
- The local ffmpeg is **8.0.1** (Gyan full build, WinGet). It reports these alpha-capable pixel formats per encoder (`ffmpeg -h encoder=X`):
  - `libvpx-vp9`: `yuva420p`
  - `libx265`: `yuva420p`, `yuva420p10le`
  - `libwebp` and `libwebp_anim`: `bgra`, `yuva420p`
  - `libaom-av1` and `libsvtav1`: no `yuva*` format, so there is no native AV1 alpha. `libaom-av1` does have `gray` for an alpha plane encoded as a separate or stacked stream.
  - `hevc_nvenc`: accepts `bgra`/`rgba` input. No source shows that NVENC writes an alpha layer (see Gaps).

---

## Key question 1: What is the most robust cross-browser way (Chrome, Safari macOS/iOS, Firefox, Android) to show a pre-rendered character with alpha that can be played, scrubbed and switched between states instantly?

### Takeaway
No single native alpha video format plays everywhere. Safari needs HEVC-with-alpha. Chrome and Firefox need VP9-alpha WebM. Android Chrome and Firefox have had native-alpha bugs. iOS Low Power Mode blocks autoplay of any `<video>`.

The most robust option for short state clips (blink, look, wave, about 3 s) that must also scrub and switch instantly is an **alpha image sequence decoded ahead of time and drawn to a canvas**: WebP or PNG with alpha, or one atlas per state. Its costs are RAM and bytes, not compatibility. For longer clips, the best compatibility per byte comes from **stacked-alpha video** (colour on top, alpha as greyscale below, recombined in a WebGL or WebGPU shader). It uses ordinary AV1, HEVC or H.264 decoders, so it plays everywhere, and Jake Archibald measured it as the smallest option. It still inherits `<video>` autoplay and seeking limits unless frames are decoded by hand.

### Cited Findings

#### 1a. Native transparent video: what plays where
- VP9 in WebM with alpha works in Chrome (since Chrome 31, for VP8 and VP9) and Firefox. — [Chrome Developers blog: Alpha transparency in Chrome video](https://developer.chrome.com/blog/alpha-transparency-in-chrome-video/); [Jake Archibald, "Video with alpha transparency on the web" (2024)](https://jakearchibald.com/2024/video-with-transparency/)
- Safari plays VP9 but not VP9 with transparency (WebKit bug 275908). One report says the background shows grey instead of transparent. — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/); [WebKit bug 275908](https://bugs.webkit.org/show_bug.cgi?id=275908); [MDN Web video codec guide](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Formats/Video_codecs)
- Safari supports HEVC with alpha from iOS 13 and macOS Catalina, per Apple's WWDC 2019 session 506. — [Apple WWDC19 #506 "HEVC Video with Alpha"](https://developer.apple.com/videos/play/wwdc2019/506/)
- Chrome does not show HEVC with alpha (its VP9/WebM alpha path is the one that works). — [Rotato, "How to use transparent videos on the web in 2026"](https://rotato.app/blog/transparent-videos-for-the-web)
- Rotato's August 2026 update says "WebM with transparency is coming to Safari! But it's going to take a while to land", linking the Safari 27 beta (WWDC26) and WebKit bug 275908. Rotato still advises: "keep the HEVC-with-alpha source first." I found **no primary WebKit or Apple release note confirming that this has shipped**. A secondary guide in the same search said caniuse still lists Safari 27.0 as unsupported. — [Rotato](https://rotato.app/blog/transparent-videos-for-the-web); [WebKit bug 275908](https://bugs.webkit.org/show_bug.cgi?id=275908)
- Android, as of 2024:
  - Chrome Android got the alpha channel wrong for native VP9 and HEVC alpha (Chromium bug 349610465). The fix was in Canary but not yet in stable.
  - Firefox Android playback of native alpha video "often stalls" (Mozilla bug 1905878).
  — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/); [Mozilla bug 1905878](https://bugzilla.mozilla.org/show_bug.cgi?id=1905878)
- In Mozilla bug 1905878, the reporter's test file plays and loops correctly in Chrome on a Pixel 8 Pro while Firefox Android freezes. Older reports, such as Chrome 74 on Android, describe VP9 alpha turning solid black on some phones but not others, which suggests the behaviour depends on the device or GPU path. I found no 2025–26 changelog entry confirming a fix. — [Mozilla bug 1905878](https://bugzilla.mozilla.org/show_bug.cgi?id=1905878); [Chrome blog (thread context)](https://developer.chrome.com/blog/alpha-transparency-in-chrome-video/)
- Animated AVIF (AV1 colour plus a luma-only alpha stream):
  - Chrome and Firefox render it correctly but "struggle to reach 60fps on high-end laptops" and manage only a few fps on Android (Chrome bug 349566435, Firefox bug 1909646).
  - Safari's animated-AVIF transparency is broken and very slow (WebKit 275906).
  — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)
- AV1 alpha: Jake's article uses AV1 only through animated AVIF or stacked layouts, never as native alpha in `<video>`. Local ffmpeg's AV1 encoders offer no `yuva` pixel format (local check above). — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)

#### 1b. Measured file sizes (same clip, Jake Archibald 2024; the article does not state the clip's dimensions or duration)
| Format | Size | Plays in |
|---|---|---|
| Stacked AV1 (colour top, alpha bottom, WebGL recombine) | **460 kB** (per the article, the alpha half adds very little) | Chrome, Firefox; Safari only with AV1 hardware (iPhone 15 Pro, M3 Mac or newer) |
| Animated AVIF (AV1 + alpha stream) | 504 kB | Chrome and Firefox (slow); Safari broken |
| Stacked HEVC (x265, CRF 30, veryslow) | 1.14 MB | Apple devices without AV1 hardware |
| VP9 WebM with native alpha | 1.1 MB | Chrome, Firefox |
| HEVC with native alpha (`hevc_videotoolbox`) | **3.4 MB** | Safari |

— [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)

- `hevc_videotoolbox` stores alpha as BGRA rather than YUV, so its output is about twice the size of Apple Compressor's (ffmpeg ticket 11068). — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/); [ffmpeg ticket 11068](https://trac.ffmpeg.org/ticket/11068)
- macOS `avconvert` encodes HEVC-with-alpha as yuv420p with the alpha in a separate spatial layer, not as BGRA. Ticket 11068 asks for `hevc_videotoolbox` to do the same. — [search summary of ffmpeg ticket 11068](https://trac.ffmpeg.org/ticket/11068)
- Anecdote from a CSS-Tricks commenter (not a controlled test): a Blender render of 90 JPG frames was **56 MB**, against **1.92 MB** for a 3 s 30 fps video of the same content. — [CSS-Tricks, Apple-style scroll animation (comments)](https://css-tricks.com/lets-make-one-of-those-fancy-scrolling-animations-used-on-apple-product-pages/)

#### 1c. Encoding commands (verbatim or near-verbatim from sources)
- **VP9 alpha WebM** (Jake; two-pass, CRF 45, `-b:v 0`):
  `ffmpeg -i in.mov -pix_fmt yuva420p -c:v libvpx-vp9 -b:v 0 -crf 45 -deadline good -lag-in-frames 25 -row-mt 1 -threads 4 -an out.webm` (run pass 1 and pass 2 with `-pass 1/2`). — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)
- **HEVC alpha on macOS**:
  `ffmpeg -i in.mov -c:v hevc_videotoolbox -require_sw 1 -alpha_quality 0.1 -tag:v hvc1 -q:v 35 -vf "premultiply=inplace=1" out.mov`
  `-q:v` takes 0–100 and `-alpha_quality` takes 0–1. — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)
- A **non-zero** `alpha_quality` is what switches `hevc_videotoolbox` to the "HEVC Video with Alpha" profile (kept off by default for backward compatibility). The `hvc1` tag is required for Safari. — [ffmpeg-devel patch, Feb 2021](https://ffmpeg.org/pipermail/ffmpeg-devel/2021-February/276736.html); [Soft8Soft wiki](https://soft8soft.com/wiki/index.php/Video_textures_and_alpha_transparency)
- Known `hevc_videotoolbox` defect: ghosting around transparent video on some inputs (ffmpeg ticket 9531). — [ffmpeg ticket 9531](https://trac.ffmpeg.org/ticket/9531)
- Rotato publishes a libx265 command that does not need a Mac: `ffmpeg -i your-file.mov -c:v libx265 -preset slow -crf 28 -pix_fmt yuva420p output.mp4`. Jake (2024) cited x265 issue 577 as the open "alpha transparency" request, but the local ffmpeg 8.0.1 `libx265` lists `yuva420p` and `yuva420p10le`, so newer builds can encode an alpha layer. **Whether Safari and iOS composite x265-encoded alpha correctly is unverified.** — [Rotato](https://rotato.app/blog/transparent-videos-for-the-web); [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/); local `ffmpeg -h encoder=libx265`
- **Stacked AV1 or HEVC**: use the filter `format=pix_fmts=yuva444p, split, alphaextract, vstack` with `-pix_fmt yuv420p`. AV1 uses `libaom-av1 -crf 45 -cpu-used 3`. HEVC uses `libx265 -crf 30 -preset veryslow -tag:v hvc1`; HEVC "needs a much lower CRF than AV1". Add `-movflags +faststart`. — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)
- **Range and banding**: Jake encodes in limited (tv) range, which saves about 15%, but 8-bit gradients can band. The fix is 10-bit (`yuva444p10le` / `yuv444p10le`). Chrome has full-range handling bugs (Chromium 354454801). — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)

#### 1d. Serving both native formats
- HEVC must be listed **first**. Safari supports VP9 without alpha, so it would otherwise pick the WebM file and lose transparency. — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/); [Rotato](https://rotato.app/blog/transparent-videos-for-the-web)
  ```html
  <video playsinline muted autoplay loop>
    <source type="video/quicktime; codecs=hvc1.1.6.H120.b0" src="video.mov" />
    <source type="video/webm; codecs=vp09.00.41.08" src="video.webm" />
  </video>
  ```
- Stacked-alpha source order puts AV1 first and HEVC as the fallback. Jake's web component (npm `stacked-alpha-video`) does the WebGL compositing, and its internals are exported separately. Its limitation is that native `<video>` controls are missing (whatwg/html #10507). — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)
- Jake's worry is a non-Apple device that plays HEVC but ignores the alpha layer. He has not seen this happen. — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)
- Safari plays `<img src="video.mp4">`. Chrome does not (Chromium 41359195). — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)

#### 1e. Scrubbing and seeking accuracy
- Seeking with `currentTime` is only fast and exact on keyframes. With a normal GOP, a 10 s clip with one keyframe per second gives only about 10 distinct scrub positions. Encoding all-intra with `-g 1` makes every seek exact, but in the example the file grows to about **8 MB as MP4, against 1–2 MB** for a normal encode. — [hontran.dev, scroll-scrubbed video stutters fix](https://www.hontran.dev/blog/scroll-scrubbed-video-stutters-fix)
- Two anecdotal tests rank browsers differently: Safari scrubbed best, then Chrome; Firefox was choppy with H.264 MP4. — [muffinman.io](https://muffinman.io/blog/scrubbing-videos-using-javascript/); [engineered.at](https://engineered.at/articles/scrubbing-videos-using-javascript)
- An older Mozilla bug says Chrome was less frame-accurate than Firefox and started playback from the keyframe. It may be outdated. — [Mozilla bug 1232652](https://bugzilla.mozilla.org/show_bug.cgi?id=1232652)
- The `scrolly-video` README says the approach is smooth when scrolling forward but poor in reverse, and needs keyframe interval 1 (a larger or lower-quality file). — [scrolly-video README](https://app.unpkg.com/scrolly-video@0.0.24/files/README.md)
- Apple's AirPods Pro scroll hero uses 148 JPG frames drawn to a `<canvas>`, not a video. A commenter reports that Apple's newer pages use "synchronized video scrolling". — [CSS-Tricks](https://css-tricks.com/lets-make-one-of-those-fancy-scrolling-animations-used-on-apple-product-pages/)

#### 1f. Autoplay, muted, playsinline, Low Power Mode, poster
- In iOS **Low Power Mode**, WebKit disables autoplay even for `muted playsinline` video and shows the play button instead. WebKit maintainers said autoplay is disabled "to conserve battery". A WebKit bug reports `NotAllowedError` from `play()` in Low Power Mode. Apple forum threads report the issue as late as Dec 2024, and some say tapping play does nothing. — [WebKit bug 216887](https://bugs.webkit.org/show_bug.cgi?id=216887); [WebKit bug 219889](https://bugs.webkit.org/show_bug.cgi?id=219889); [Apple Developer Forums 709821](https://developer.apple.com/forums/thread/709821); [Apple Developer Forums 813352](https://developer.apple.com/forums/thread/813352); [Webflow forum](https://discourse.webflow.com/t/autoplay-video-not-playing-on-low-power-mode/215057)
- Suggested workarounds are a poster or still fallback, or a Lottie animation. — [Webflow forum](https://discourse.webflow.com/t/play-button-doesnt-work-on-background-video-for-low-power-mode-on-ios-devices/158379)

#### 1g. Image sequences and atlases on canvas
- In the Apple-style canvas sequence, each scroll event calls `requestAnimationFrame` and then `drawImage`. Images must be preloaded into an array. Reassigning `img.src` in the draw loop re-requests in Chrome. The full demo sequence was **1,609 requests and 55.8 MB**. On slow 3G, Apple's page loads only 8 of 111 requests (347 KB of 2.6 MB), which implies a single-still fallback. — [CSS-Tricks](https://css-tricks.com/lets-make-one-of-those-fancy-scrolling-animations-used-on-apple-product-pages/)
- Sprite sheets were judged "probably not ideal" for long sequences, because the whole file must download before the first frame can draw. — [CSS-Tricks](https://css-tricks.com/lets-make-one-of-those-fancy-scrolling-animations-used-on-apple-product-pages/)
- The local ffmpeg `libwebp` and `libwebp_anim` accept `yuva420p` and `bgra`, so lossy WebP with alpha can be produced directly from a Cycles RGBA EXR or PNG sequence. — local `ffmpeg -h encoder=libwebp`

#### 1h. Stacked-alpha shader approach
- The fragment shader samples colour from the top half and reads the red channel of the bottom half as alpha, outputting `vec4(color.rgb, alpha)`. `<video>` still does the fetching, so it can start loading before JS runs. Jake calls it efficient but gives no GPU timing. — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)

### Inferences
- **Recommended tiering for this site** (inference from the support matrix above):
  1. **State clips under 4 s that must scrub and switch instantly** (idle, blink, head turns, "watching you type", the lean pose): use per-state **alpha image sequences** (lossy WebP + alpha, at 1x and 2x) decoded into `ImageBitmap`s ahead of use and drawn to one canvas. This is the only path here with no autoplay policy (Low Power Mode), no seek inaccuracy, no Android alpha bugs and no Safari VP9 gap. Switching states is just choosing another array index. This also matches how the current hero works (WebP to canvas), so the code change is small: frames gain alpha and get cropped to the character.
  2. **One-shot longer clips** (throwing the résumé past the camera, 3–6 s): use **stacked-alpha video** (AV1 first, HEVC or H.264 second) through a WebGL or WebGPU shader. This is the most compatible per byte. Encode short GOPs, or `-g 1` if it must scrub. Show the first frame from a still alpha WebP until `play()` resolves, so Low Power Mode degrades to a pose rather than a play button.
  3. **Native dual-source alpha** (`.mov` HEVC first, then VP9 WebM) is simplest for autoplay loops that never scrub. It is the largest on Safari (3.4 MB against 460 kB stacked AV1 in Jake's test) and has Android caveats.
- **Stacked H.264**, which the brief calls "most compatible", is technically decodable on every browser and phone. No source here measured its size. Expect it to be larger than stacked HEVC at equal quality, since HEVC is the more efficient codec. A stacked frame of 600x1500 (two 600x750 halves) is within normal H.264 level limits.
- **Decoded memory** (arithmetic): one 600x750 RGBA frame is 600 × 750 × 4 = **1.8 MB**. A 3 s 24 fps clip (72 frames) is **about 130 MB** decoded. At 2x DPR (1200x1500) it is 7.2 MB per frame and **about 518 MB per clip**, which is unworkable on phones.
  - Keep only the active state, plus the likely next one, as decoded `ImageBitmap`s.
  - Hold everything else as compressed `Blob`s and decode on demand with `createImageBitmap(blob)`.
  - Or render at 1x CSS-pixel scale on mobile.
  - Video keeps only a few decoded frames in its pipeline, so its memory cost is far lower. That is its main advantage over sequences.
- **Bytes for a 3 s 24 fps 600x750 alpha clip** (estimates, not measurements; see Gaps):
  - The current RGB hero averages about 32 KB per 1920x1080 frame. A 600x750 crop is about 22% of the pixels. If the character fills more of the crop, plus about 10–30% for the alpha plane, a lossy WebP + alpha frame plausibly lands around **8–20 KB**, so about **0.6–1.4 MB per 72-frame clip**.
  - Video is likely several times smaller. In Jake's test the ratios were stacked AV1 : VP9-alpha : stacked HEVC : HEVC-alpha (videotoolbox) = 1 : 2.4 : 2.5 : 7.4.
  - Measure with the real Cycles RGBA output before committing (commands in 1c).
- **The straight-alpha source must not be premultiplied twice.** Jake's HEVC command premultiplies on purpose (`premultiply=inplace=1`), which implies Apple's HEVC-alpha path expects premultiplied colour. VP9 and WebP paths take straight alpha. Feeding the same premultiplied master to both would darken edges in one of them (see Q3, grounding).
- **Windows authoring:** `hevc_videotoolbox` and `avconvert` are macOS-only. On this Windows machine, the Safari asset options are libx265 alpha (needs testing on a real iPhone) or the stacked-HEVC route (plain libx265, no alpha layer needed, so the least risky).

### Gaps
- **Clip dimensions and duration** behind Jake's size table are not stated, so the numbers give ratios, not absolutes. No source measured a 600x750, 3 s, 24 fps alpha clip in each format. This needs a local benchmark on a real Cycles RGBA render. ffmpeg 8.0.1 is installed, but the repo has no RGBA character frames yet (existing frames are RGB).
- **Safari 27 WebM alpha**: announced as "coming" by a vendor blog (Rotato, Aug 2026). Not confirmed in WebKit or Apple release notes. Treat it as not shipped.
- **Chrome Android native-alpha bug 349610465**: fix status in stable as of 2025–26 is not confirmed.
- **x265 or `hevc_nvenc` alpha output in Safari**: whether Safari or iOS recognise x265's alpha layer as Apple "HEVC with alpha" is unverified. No source shows NVENC writing an alpha layer.
- **`avconvert` preset names** for alpha (e.g. an "…WithAlpha" HEVC preset) were not verified from Apple documentation in this session.
- **`canPlayType` pitfalls**: Jake does not discuss them. Note that `canPlayType('video/webm; codecs=vp09…')` returns "probably" on Safari even though alpha is ignored, so feature detection cannot tell whether alpha works. This is an inference from Safari supporting VP9 but not its alpha; no source tested it directly.
- **Prior knowledge not verified this session** (check before relying on it): `requestVideoFrameCallback` availability, used for frame-exact sync of a video-driven canvas, in Firefox (believed shipped about v132) and Safari (about 15.4); WebCodecs `VideoDecoder` and `ImageDecoder` in Safari. Decoding with WebCodecs into a canvas would bypass `<video>` autoplay rules and give exact seeks.
- **Per-frame WebP decode time** on a phone: not measured by any source found.

---

## Key question 2: How do production sites (Apple product pages, Rive/Lottie alternatives, game studios' sites) handle alpha video and layering?

### Takeaway
The best-documented production pattern is Apple's: **canvas image sequences** for scroll-scrubbed heroes (AirPods Pro: 148 JPG frames), with low-bandwidth stills as a fallback. Newer Apple pages are reported, anecdotally, to use scroll-synced video. For alpha video, practitioners and tools (Rotato, Figma Sites, Jake Archibald's `stacked-alpha-video`) converge on **dual-source HEVC-alpha + VP9-alpha** or **stacked alpha with a shader**. I found no primary documentation on how Rive or Lottie studios, or game-studio sites, composite a photoreal pre-rendered character. Vector runtimes (Lottie, Rive) are not suited to Cycles-rendered skin and hair.

### Cited Findings
- Apple's AirPods Pro hero is an image sequence drawn to a fixed canvas on a 500vh scroll track, with frame = floor(scrollFraction × frameCount). DevTools "often can't see past a `<canvas>`". — [CSS-Tricks](https://css-tricks.com/lets-make-one-of-those-fancy-scrolling-animations-used-on-apple-product-pages/)
- On slow 3G, Apple's page loads 8 of 111 requests (347 KB of 2.6 MB), meaning it degrades to a still. The article also suggests smaller assets for some devices and a user toggle to stop the sequence. — [CSS-Tricks](https://css-tricks.com/lets-make-one-of-those-fancy-scrolling-animations-used-on-apple-product-pages/)
- A commenter reports that Apple's newer product pages use "synchronized video scrolling" instead of image sequences. This is unverified. — [CSS-Tricks comments](https://css-tricks.com/lets-make-one-of-those-fancy-scrolling-animations-used-on-apple-product-pages/)
- Rotato (product-mockup tool, 2026) and Figma Sites ship dual-source HEVC + WebM transparent video. Figma's transparent videos only play on a published or previewed site, not in the editor. — [Rotato](https://rotato.app/blog/transparent-videos-for-the-web)
- Jake Archibald published `stacked-alpha-video`, a web component that draws stacked AV1 or HEVC to WebGL, as his recommended production approach, because it is the smallest and works on all engines. — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)
- Lottie is suggested as a fallback when iOS Low Power Mode blocks video autoplay, and the CSS-Tricks article points to Lottie (After Effects to JSON) for sequences. — [Webflow forum](https://discourse.webflow.com/t/autoplay-video-not-playing-on-low-power-mode/215057); [CSS-Tricks](https://css-tricks.com/lets-make-one-of-those-fancy-scrolling-animations-used-on-apple-product-pages/)
- Soft8Soft (Verge3D, a Blender/3ds Max-to-web toolkit) documents the same dual-format approach for alpha video textures: HEVC with `alpha_quality` plus the `hvc1` tag, and VP9 WebM. — [Soft8Soft wiki](https://soft8soft.com/wiki/index.php/Video_textures_and_alpha_transparency)

### Inferences
- Production practice splits by need. **Scroll-scrubbed or interactive content tends to use frame sequences on canvas**, which give exact frames, reverse play and no autoplay policy. **Ambient loops tend to use `<video>`**, which is cheap to deliver. For a character whose states switch on user events (focus on a form field, typing, hover), the canvas-sequence model fits better. The video model suits non-interactive set pieces.
- Lottie and Rive animate vectors or meshes. They cannot reproduce Cycles strand hair or SSS skin. At most they could drive UI props such as a paper airplane or the résumé sheet. Alternatively, Rive could serve as a low-power-mode fallback if the character is redrawn in a flat style, which is a design change.

### Gaps
- No primary engineering write-ups were found (in the 15-call budget) from Apple, game studios (e.g. Riot, Blizzard, Supercell landing pages) or Shopify/Mux on alpha character layering. Mux and Shopify alpha-video posts named in the brief were not located.
- How Apple's current pages implement scroll-synced video (codec, GOP, alpha use) is undocumented here.
- No measured comparison of Rive or Lottie against video or sequences for a character asset.

---

## Key question 3: How do you keep hands aligned with live DOM elements on every screen size, and make the character occlude, be occluded by and sit grounded among the UI? (covers occlusion, grounding, premultiplied alpha and the real-time hybrid)

### Takeaway
Treat the character as a **fixed-aspect "stage" anchored to the DOM element he touches**. Size and position the stage from that element's box (`getBoundingClientRect` or ResizeObserver), using contact-point coordinates baked into the render in normalised stage units. Never position against the viewport.

For occlusion, render **separate layers from Blender** (e.g. "behind-the-card" body and "in-front" hand or forearm, using holdouts or view layers). Stack them as two canvases in a z-index sandwich around the real DOM element, or cut one canvas with a CSS `mask-image`, which has been Baseline since Dec 2023. For grounding, bake a **shadow-catcher pass** as its own semi-transparent layer, multiplied onto the page, and keep alpha **straight** from file to canvas to avoid halos.

A transparent three.js WebGPU canvas over the DOM is easy, since r186 defaults to it. Use it for light, cheap elements such as the existing live face, props and particles, and not for strand hair or Cycles skin on a 3050 Ti laptop, let alone a phone.

### Cited Findings

#### 3a. Occlusion layers from Blender
- In Cycles, a **holdout** object renders as a zero-alpha hole. A real foreground object marked holdout lets CG pass "behind" it. The recommended workflow is a simple proxy of the real set, with the floor as shadow catcher and foreground objects as holdouts. — [iRender, Cycles shadow catcher and holdout compositing (Nov 2026)](https://irendering.net/blender-cycles-shadow-catcher-holdout-compositing/)
- Known artifacts: a Blender bug report describes thin outlines when shadow catcher or holdout is combined with transparency, and another notes artifacts when alpha-overing a path-traced result on a real background. — [Blender T56477 "Weird outline with shadow catcher"](https://developer.blender.org/T56477); [Blender T73309 "Holdout function not working properly"](https://developer.blender.org/T73309)
- CSS `mask-image` is unprefixed in all engines and Baseline since **December 2023**. web.dev still pairs `-webkit-mask-image` with `mask-image` for older browsers. Chromium's intent-to-ship followed WebKit's existing prefixed-plus-unprefixed pattern. — [MDN mask-image](https://developer.mozilla.org/docs/Web/CSS/mask-image); [web.dev CSS masking](https://web.dev/articles/css-masking); [blink-dev Intent to Prototype: CSS Masking](https://groups.google.com/a/chromium.org/g/blink-dev/c/ihw9gYY2ko0)

#### 3b. Grounding: shadow catcher, film transparent
- Setup: mark a ground or proxy object **Shadow Catcher** (Object Properties › Visibility), enable **Film › Transparent**, and enable the **Shadow Catcher pass** in View Layer passes. — [iRender](https://irendering.net/blender-cycles-shadow-catcher-holdout-compositing/); [Creative Bloq](https://www.creativebloq.com/3d/how-to-set-up-a-shadow-catcher-in-blender)
- Since Blender 3.0, the Shadow Catcher pass is **multiplied** with the background plate and the Combined pass is then alpha-overed on top. The pass carries coloured indirect light and shadow, which the Combined output alone does not. The old Shadow pass was removed in 3.5, so use the Shadow Catcher pass. These are Blender 3.0 and 3.5 release notes as quoted by iRender; I could not fetch the primary docs (HTTP 403). — [iRender](https://irendering.net/blender-cycles-shadow-catcher-holdout-compositing/)

#### 3c. Straight vs premultiplied alpha, and fringes
- Jake's HEVC-alpha command applies `premultiply=inplace=1` before encoding, so the Apple path is fed premultiplied colour. — [Jake Archibald](https://jakearchibald.com/2024/video-with-transparency/)
- Exporting WebGL `readPixels` data to PNG gives black fringes, because readback is premultiplied while PNG expects straight alpha. — [webgl-dev-list thread](https://groups.google.com/g/webgl-dev-list/c/-Fnsi15Mzug)
- Scaling a WebP with alpha in ffmpeg produced "ugly edges" from premultiplied edge pixels (ticket 9872). — [ffmpeg ticket 9872](https://trac.ffmpeg.org/ticket/9872)
- A Mozilla bug reports that canvas un-premultiply results differ by about 1 unit between x86 (SSE2) and ARM (NEON). The difference is confined to anti-aliased or alpha-blended fringe pixels. A separate Mozilla canvas bug, not identified by number here, describes rounding drift when premultiplied pixels are read back and re-imported. — [Mozilla bug 2046791](https://bugzilla.mozilla.org/show_bug.cgi?id=2046791)

#### 3d. Transparent real-time overlay (three.js r186 WebGPU)
- WebGPU canvas `alphaMode` defaults to **`'opaque'`**, where alpha is "cleared to 1.0 when … displayed". `'premultiplied'` means "color values are premultiplied by their alpha value", e.g. 50% red is `[0.5,0,0,0.5]`. — [MDN GPUCanvasContext.configure](https://developer.mozilla.org/en-US/docs/Web/API/GPUCanvasContext/configure)
- In the installed three.js 0.186.1:
  - `Renderer` defaults to `alpha = true` (`src/renderers/common/Renderer.js` line 98).
  - The clear alpha is 0 when `alpha` is true (line 465).
  - `WebGPUBackend` configures the canvas with `alphaMode: parameters.alpha ? 'premultiplied' : 'opaque'` (`src/renderers/webgpu/WebGPUBackend.js` line 354).
  - The WebGL fallback always creates the context with `alpha: true` "for performance reasons" (`webgl-fallback/WebGLBackend.js` line 225).
  — local source, `node_modules/three`
- Forum guidance: `renderer.setClearColor(0x000000, 0)` gives a transparent background, and `premultipliedAlpha` is "not applicable for WebGPURenderer". — [three.js forum: transparent background with WebGPU post-processing](https://discourse.threejs.org/t/how-to-use-transparent-background-when-adding-post-processing-after-using-webgpu/78323); [three.js forum: WebGPU migration](https://discourse.threejs.org/t/webgpu-migration-transforms-broke-when-swapping-webglrenderer-for-webgpurenderer/70356)
- `configure()` needs a secure context and is marked "Limited availability" (not Baseline) on MDN. — [MDN](https://developer.mozilla.org/en-US/docs/Web/API/GPUCanvasContext/configure)

### Inferences
- **Anchoring hands to a DOM element** (design pattern):
  1. Render each "touching" clip with a fixed camera and a **known pixel scale**, e.g. 1 Blender unit equals N px at a 600x750 stage.
  2. Export the contact points (palm on the card's top edge, fingertip on the input) as **normalised stage coordinates** (0–1) in a JSON manifest. They can come from a Blender script projecting empties with `world_to_camera_view`.
  3. At runtime, wrap the target element and the stage in a `position: relative` container. Compute the stage's CSS size from the target's width (e.g. `stageWidth = card.width × k`, with a fixed `aspect-ratio: 600/750`).
  4. Translate the stage so its contact point lands on the target's edge, and recompute on `ResizeObserver` and `resize`.
  5. Because the stage only scales uniformly, the hand-to-edge relationship holds at every width.
  6. Use breakpoints where the layout changes shape, for example when the form goes full-width on phones. There, swap to a different clip or pose (a separate render) rather than distorting.
  7. Clamp DPR to 1.5–2 for the stage canvas to bound memory (see Q1 memory math).
- **Occlusion "sandwich"**: back canvas (body, `z-index: 1`) → the real DOM card (`z-index: 2`, a stacking context) → front canvas (hand and fingers, `z-index: 3`). Both canvases share the stage transform. The front layer is a Blender render of only the overlapping hand. Either use a view layer with the body as holdout, or render once with the card as a holdout proxy to get a "behind" layer and invert it for the "front" layer.
  - A **single canvas + CSS `mask-image`** (a mask rendered from the card's silhouette in Blender) works too. The two-canvas approach keeps pointer events and focus on the real card, because the front canvas can stay `pointer-events: none`.
  - `clip-path` is enough when the occluding edge is a straight card edge.
- **Grounding**: render the contact shadow (Shadow Catcher pass) as its own greyscale or alpha layer. Draw it with `mix-blend-mode: multiply` on a separate element *under* the DOM card's text but over the page background. Then it darkens the real page colour, whatever theme, instead of baking in a background colour.
  - CSS `filter: drop-shadow()` is only a fallback silhouette shadow with no contact occlusion.
  - Match key-light direction and colour temperature to the page's CSS shadows, or set the CSS shadows to match the render.
- **Fringes**: keep Cycles output as straight-alpha RGBA (PNG or EXR, Film Transparent) and encode WebP or VP9 from straight alpha. Draw to a canvas 2D context (which stores premultiplied internally and handles conversion). In WebGL or WebGPU shaders, sample the texture and premultiply once (`rgb *= a`) before output, because the canvas is `premultiplied`.
  - If edges look dark: something premultiplied twice, or hair was rendered over a black world that leaked into edge colour. Fix the second with Film Transparent and no background contribution.
  - If edges look bright or haloed: premultiplied data is being treated as straight.
- **Real-time vs pre-rendered**: keep strand hair, SSS skin and full-body motion pre-rendered (Cycles quality is the point). Use the transparent three.js canvas for:
  - the existing live face overlay (already shipped);
  - cheap reactive layers such as eye glints, a cursor-following highlight, props like the résumé sheet or a paper airplane flying "past the camera", and particles.
  Put it in the same stage container so it shares the anchor transform. Give it `pointer-events: none` and forward pointer data from `document`.
- A single **"stage manager"** in JS should own position, scale, DPR, visibility (IntersectionObserver to pause off-screen stages and release decoded frames) and layer order, so every layer stays locked together.

### Gaps
- No measured source compared the per-frame cost of stacked canvases against a single masked canvas for compositing. The two-canvas plus z-index approach is inferred from standard CSS stacking, not benchmarked here.
- Blender manual pages (shadow catcher, holdout, view layers, film transparent) returned HTTP 403. Details come from the iRender summary of the 3.0 and 3.5 release notes and need checking against docs.blender.org.
- No primary source found on `ResizeObserver` timing or jitter with GSAP/Lenis smooth scroll when re-anchoring each frame. Lenis transforms the scroll, so anchoring should use layout boxes inside the scrolled content rather than viewport coordinates. This is an inference.
- No source quantified WebGPU overlay cost on an RTX 3050 Ti laptop or a phone for a strand-hair character. The claim that real-time hair is out of budget rests on the existing project decision (memory notes say 10–15 fps "absolute quality"), not on a measurement here.
