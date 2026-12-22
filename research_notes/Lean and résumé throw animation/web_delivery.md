# Web delivery of the animated Contact-section character (lean, walk, grab, throw the résumé)

Researched 2026-12-12. Source dates are given where known. Anything from 2024 (notably Jake Archibald's article) predates later browser changes, so re-test it. "Inference" means my own reasoning or arithmetic from the cited facts, not a sourced claim.

---

## 1. Alpha video formats in late 2026: support, size, quality, and encoding on Windows

### Takeaway
No single native alpha codec plays everywhere. VP9-alpha WebM covers Chrome, Edge and Firefox. HEVC-alpha covers Safari, but the only proven encoders are Apple's (VideoToolbox or Compressor) on macOS. The approach that works in every browser and can be built on Windows is **stacked alpha**: colour and alpha in one ordinary AV1 or HEVC video, put back together in a WebGL/WebGPU shader. It was also the smallest option in Jake Archibald's test (stacked AV1 460 kB, VP9-alpha 1.1 MB, native HEVC-alpha 3.4 MB for the same clip). It also fits the site's existing WebGPU canvas.

### Cited Findings
**Browser support, per format**
- **VP9-alpha WebM**: Chrome and Firefox show transparency. As of Aug 2024, Safari played VP9 but not VP9 with transparency (WebKit bug 275908). — [Jake Archibald, "Video with alpha transparency on the web" (Aug 2024)](https://jakearchibald.com/2024/video-with-transparency/)
- **WebKit bug 275908 ("VP9 with transparency plays back incorrectly")**: status is now RESOLVED FIXED. The fix landed as 326354@main on 2026-11-10. An Oct 2026 comment reported glitches with a 774×1000 vertical video while scrolling. The bug's version field says Safari Technology Preview, and no shipping Safari release is named. — [WebKit Bugzilla 275908](https://bugs.webkit.org/show_bug.cgi?id=275908)
- Rotato's guide (updated 19 Aug 2026): "Safari supports HEVC with alpha, and Chrome does not." Safari plays plain VP9/WebM on macOS, iOS and iPadOS, but without transparency. WebM transparency in Safari "is coming" via the Safari 27 beta, but "it's going to take a while to land." It recommends listing the HEVC `<source>` first and WebM second. — [Rotato blog, "How to use transparent videos on the web in 2026"](https://rotato.app/blog/transparent-videos-for-the-web)
- A Nov 2025 WebKit bug reports a WebM VP9 test failing on iPadOS with a feature flag enabled. — [WebKit Bugzilla 302554](https://bugs.webkit.org/show_bug.cgi?id=302554) (search-result summary only)
- **HEVC-alpha** is what Safari uses. In 2024, Chrome on Android "gets the alpha channel wrong" (Chromium bug 349610465, fixed in Canary at the time), and Firefox for Android stalled playback (Mozilla bug 1905878). — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)
- Apple documents HEVC-with-alpha in Safari from iOS 13 and macOS Catalina (WWDC19 session 506). — [Making Transparent Video Work on Safari and iOS, bobbykegel.dev](https://bobbykegel.dev/blog/transparent-video-safari-ios) (search-result summary only)
- **AV1**: "AV1 itself has no transparency" as a native `<video>` alpha format. Animated AVIF has alpha, but Chrome and Firefox struggle to reach 60 fps, Android manages "a few frames per second", and Safari renders AVIF transparency wrongly and is "horrendously slow" (WebKit bug 275906). — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)
- **Stacked AV1 drawn with WebGL** works in Chrome, Firefox, and Safari on iPhone 15 Pro or M3 MacBook Pro. Other Apple devices lack AV1 decode and need a stacked HEVC fallback. — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/); [stacked-alpha-video README](https://github.com/jakearchibald/stacked-alpha-video)

**File sizes for the same clip (Jake's test; resolution and length not captured here)**

| Format | Size |
|---|---|
| Stacked AV1 (WebGL) | 460 kB |
| Animated AVIF | 504 kB |
| VP9-alpha WebM | 1.1 MB |
| Stacked HEVC | 1.14 MB |
| Native HEVC-alpha (Safari) | 3.4 MB |

- In stacked AV1, the alpha half added only about 8 kB. Semi-transparency and frequently changing alpha make the file bigger. — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)
- The stacked method doubles frame height, so the browser decodes a 2× tall video. — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)

**Quality: banding, colour range, premultiplied edges**
- Limited (TV) range, 16–235, cuts 8-bit gradient precision and can cause banding. It saves about 15% in size. The fix is 10-bit: swap `yuva444p` for `yuva444p10le` and `yuv444p` for `yuv444p10le`. Chrome has bugs with full-range video (Chromium bug 354454801). — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)
- `<stacked-alpha-video>` has a `premultipliedalpha` attribute ("use this if transparency looks too dark"). The alternative is unpremultiplying at encode time by adding `unpremultiply=inplace=1` to the filter chain. The gl-helpers export `setPremultipliedAlpha(ctx, bool)`. — [stacked-alpha-video README](https://github.com/jakearchibald/stacked-alpha-video)
- Jake's VideoToolbox HEVC command adds `-vf "premultiply=inplace=1"`. — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)

**ffmpeg commands (copied from the sources)**
- **VP9-alpha WebM, two-pass** (Jake). `EFFORT` is `good` or `best`:
  `ffmpeg -y -i in.mov -pix_fmt yuva420p -an -c:v libvpx-vp9 -crf 45 -b:v 0 -deadline good -threads 4 -lag-in-frames 25 -row-mt 1 -pass 1 -f null /dev/null`
  then the same command with `-pass 2 out.webm`. — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)
- **VP9-alpha, all-intra variant** (hontran.dev, 1 Sep 2026):
  `ffmpeg -i prores.mov -c:v libvpx-vp9 -pix_fmt yuva420p -crf 30 -b:v 0 -g 1 -an -row-mt 1 -auto-alt-ref 0 out.webm`
  To check that alpha survived: `ffprobe -v error -select_streams v:0 -show_entries stream_tags=alpha_mode -of csv=p=0 out.webm` should print `1`. — [hontran.dev engineering note 077](https://www.hontran.dev/blog/transparent-video-web-hevc-alpha-ffmpeg)
- **Stacked AV1, two-pass, the recommended method** (Jake):
  `ffmpeg -y -i in.mov -filter_complex "[0:v]format=pix_fmts=yuva444p[main]; [main]split[main][alpha]; [alpha]alphaextract[alpha]; [main][alpha]vstack" -pix_fmt yuv420p -an -c:v libaom-av1 -cpu-used 3 -crf 45 -pass 1 -f null /dev/null`
  then pass 2 with `-movflags +faststart av1.mp4`. CRF ranges 0–63. For `-cpu-used`, lower is slower; the author would not go below 3. — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)
- **Stacked HEVC** (Jake):
  `ffmpeg -y -i in.mov -filter_complex "[0:v]format=pix_fmts=yuva444p[main]; [main]split[main][alpha]; [alpha]alphaextract[alpha]; [main][alpha]vstack" -pix_fmt yuv420p -an -c:v libx265 -preset veryslow -crf 30 -tag:v hvc1 -movflags +faststart hevc.mp4`
  HEVC needs a much lower CRF than AV1 for the same quality. — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)
- **Native HEVC-alpha, macOS only** (VideoToolbox):
  `ffmpeg -i in.mov -c:v hevc_videotoolbox -require_sw 1 -alpha_quality 0.1 -tag:v hvc1 -q:v 35 -vf "premultiply=inplace=1" out.mov`
  This goes through BGRA and roughly doubles file size compared with Apple Compressor (about £50). — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)
  The 2026 variant: `ffmpeg -i prores.mov -c:v hevc_videotoolbox -allow_sw 1 -alpha_quality 0.9 -tag:v hvc1 -g 1 -an -movflags +faststart out.mp4`. Safari plays `hvc1`-tagged MP4; `hev1` tagging stops playback. ffprobe reports `yuv420p` even when HEVC alpha is present, so it cannot confirm HEVC alpha. Check with an AVFoundation 32BGRA frame read, or a canvas `getImageData` corner pixel that should read 0. — [hontran.dev (Sep 2026)](https://www.hontran.dev/blog/transparent-video-web-hevc-alpha-ffmpeg)

**HEVC-alpha without a Mac: the state as of Dec 2026**
- FFmpeg's Changelog lists "libx265 alpha layer encoding" under version 8.0. — [FFmpeg Changelog](https://github.com/FFmpeg/FFmpeg/blob/master/Changelog)
- An FFmpeg trac ticket (#11331, "X265 HEVC Alpha transparency support") says upstream x265 had added alpha but FFmpeg had not yet wired it up. The page itself was blocked by bot protection, so this is a search-result summary. — [FFmpeg trac #11331](https://trac.ffmpeg.org/ticket/11331)
- Verge3D's wiki (last edited 8 Jun 2026) first said stock libx265 did not support transparency. An undated later update says transparent video "can now be processed with the built-in ffmpeg libx265 encoder": `ffmpeg -vcodec libvpx-vp9 -i texture-webm.webm -c:v libx265 -tag:v hvc1 texture-hevc.mp4`. The `-vcodec libvpx-vp9` before `-i` forces the libvpx decoder, which reads WebM alpha. The page does not confirm that Safari or iOS shows it transparent. — [Verge3D wiki](https://www.soft8soft.com/wiki/index.php/Video_textures_and_alpha_transparency)
- Rotato suggests `ffmpeg -i your-file.mov -c:v libx265 -preset slow -crf 28 -pix_fmt yuva420p output.mp4` and warns it may not work on Windows. — [Rotato (Aug 2026)](https://rotato.app/blog/transparent-videos-for-the-web)
- Contradicting reports: an ffmpeg.wasm issue says libx265 "does not support encoding videos with alpha transparency using the yuva420p pixel format". Developer posts (search-result summaries) say libx265 silently drops the alpha plane and FFmpeg decodes HEVC-alpha as fully opaque. — [ffmpeg.wasm issue #816](https://github.com/ffmpegwasm/ffmpeg.wasm/issues/816); [dev.to transparent-video test](https://dev.to/_df88eb1337eb23b75c94ba/why-your-transparent-video-turns-black-i-tested-webm-alpha-prores-4444-and-hevc-alpha-in-chrome-52po)
- NVENC route: `johnhe4/nvenc_h265_transparency` encodes HEVC with an alpha layer via the NVIDIA Video Codec SDK, but outputs a raw `.265`. The author says "muxers don't support HEVC alpha layers yet", it "will not play in standard players", and Safari is never mentioned. It is not usable for the web today. — [GitHub johnhe4/nvenc_h265_transparency](https://github.com/johnhe4/nvenc_h265_transparency)
- Rotato Converter is a free tool that produces both alpha formats in one pass. Its Windows availability was not confirmed. — [Rotato (Aug 2026)](https://rotato.app/blog/transparent-videos-for-the-web)

### Inferences
- **Recommended for this project:** stacked alpha, built entirely on Windows.
  - Sources: `av1.mp4` (libaom-av1 or libsvtav1) for Chrome, Edge, Firefox and AV1-capable Apple devices, plus `hevc.mp4` (libx265, `-tag:v hvc1`) for other Safari. No Mac and no alpha-capable HEVC encoder needed.
  - Upload each video frame as a texture into the existing three.js WebGPU or WebGL canvas. Colour is the top half; alpha is the bottom half's luma.
  - The same encode serves every browser, so frame timing, anchors and layering need one code path.
  - Optionally add a third H.264 stacked source (libx264) as a last-resort fallback. Every browser decodes H.264 (general knowledge, not re-verified).
- **The stack for a 1000×1250 character is 1000×2500.** A side-by-side 2000×1250 layout (`hstack`) is the alternative if a hardware decoder dislikes very tall frames. Not tested.
- **Native dual-format `<video>` (HEVC-alpha first, VP9 WebM second) is the path to avoid.**
  - It needs Mac-only encoding for Safari.
  - Native HEVC-alpha files are about 3× bigger.
  - Pixels can't be post-processed: no splitting into front and back layers, no premultiply fix.
- **Optional experiment on Windows:** FFmpeg 8.x built with x265 alpha support, input `yuva420p`, output `-tag:v hvc1` MP4. Treat it as experimental until a real iPhone shows a transparent corner pixel. ffprobe cannot tell you.
- **Image sequences (the current method) cost much more memory and bandwidth.**
  - One decoded 1000×1250 RGBA frame is 1000 × 1250 × 4 B = 5.0 MB. A 3 s throw at 30 fps is 90 frames, about 450 MB if pre-decoded, so frames must be decoded as they stream, on the CPU.
  - The existing gaze set averages 2.7 MB / 162 ≈ 17 kB per cell. At that rate a 30 fps full-body clip would be about 0.5 MB/s even if cells stayed that small, and full-body cells will be larger.
  - A video decoder holds only a few frames and decodes in hardware.
  - Keep image cells only for small, pose-indexed content (gaze), not timed clips.
- **Edges, banding and frame size:**
  - Blender writes PNGs with straight (unassociated) alpha (general Blender knowledge, not re-verified). Chroma subsampling at 4:2:0 then bleeds background colour into edge pixels, which shows as dark halos.
  - Fix A: premultiply at encode (`premultiply=inplace=1`) and composite as premultiplied in the shader.
  - Fix B: render over a colour close to the hair and skin edge colour.
  - Use 10-bit (`yuv420p10le`) to cut banding on soft Pixar skin and backgrounds.
  - Keep the frame size modest: a 3/4-height crop or 720–900 px wide may look identical at the CSS display size. Rotato notes 720p is often enough for short clips.

### Gaps
- Whether Safari 27 stable (Dec 2026) shows VP9-alpha WebM correctly. The fix landed in WebKit main on 2026-11-10, but no release note confirming it was found.
- Whether FFmpeg 8.x `libx265` alpha-layer output plays transparent in Safari/iOS. No independent verified test found. Typical Windows FFmpeg builds may not ship an alpha-enabled x265.
- Absolute bitrates at 1000×1250 / 24–30 fps for each format. Jake's test clip resolution and length weren't captured, so only the size ratios are reliable. Measure with the real clips.
- Whether AV1 native alpha in `<video>` has gained any browser support since 2024. No 2026 source found.
- Current status of the Chrome Android HEVC-alpha bug (349610465) and the Firefox Android stall (1905878).

---

## 2. Frame-accurate playback, DOM sync, instant start, seamless clip chaining, pinning to layout

### Takeaway
`requestVideoFrameCallback` (rVFC) has been Baseline since Firefox 132 (Oct 2024) and gives each presented frame's `mediaTime`. That is enough to fire DOM events (hide the button, launch the paper) on the right frame, but it is best-effort and seeking is not frame-accurate. WebCodecs `VideoDecoder` gives exact frame control and is Baseline on desktop (Safari 26.x), but it is still missing on Firefox for Android and cannot decode alpha. Stacked alpha avoids the alpha problem because it is an ordinary video. For instant, gapless chaining, draw into a canvas that holds the last frame while the next pre-loaded clip starts, instead of swapping `<video>` elements on screen.

### Cited Findings
- **rVFC support:** Baseline "Newly available" since 2024-10-29. Chrome and Edge 83, Firefox 132, Safari and iOS Safari 15.4, Chrome Android 83, Firefox Android 132. "Widely available" is expected 2027-04-29. — [web-features explorer: request-video-frame-callback](https://web-platform-dx.github.io/web-features-explorer/features/request-video-frame-callback); [Mozilla bug 1919367](https://bugzilla.mozilla.org/show_bug.cgi?id=1919367)
- **rVFC metadata and caveats** — [web.dev, "Perform efficient per-video-frame operations"](https://web.dev/articles/requestvideoframecallback-rvfc)
  - Fields: `presentationTime`, `expectedDisplayTime`, `width`, `height`, `mediaTime` (the frame's presentation timestamp), `presentedFrames`, `processingDuration`.
  - Sync is "best effort"; "the browser doesn't offer any strict guarantees."
  - The rate is "the lesser rate between the video's rate and the browser's rate."
  - Compare `presentedFrames` between callbacks to detect dropped frames.
  - "The `mediaTime` is what you should use if you want to exactly identify frames in a reproducible way."
  - The callback may run one vsync before the frame appears.
  - Seeking is not frame-accurate; the article points to WebCodecs for frame-accurate work.
- **WebCodecs `VideoDecoder` support** — [caniuse WebCodecs](https://caniuse.com/webcodecs); [caniuse VideoDecoder](https://caniuse.com/mdn-api_videodecoder); [Mozilla bug 1746557](https://bugzilla.mozilla.org/show_bug.cgi?id=1746557)
  - Firefox desktop has it from 130.
  - caniuse lists Safari 16.4–18.7 as partial and 26.0+ as supported. Another source (search summary) says WebCodecs as a whole reached Baseline with Safari 26.4 in March 2026. The two differ: video support likely came earlier and the full API in 26.4.
  - Firefox for Android: not supported. A Mozilla bug says Android is "all that's left" and is being worked on; no ship date.
- **WebCodecs and alpha:** a WebCodecs GitHub issue notes `VideoDecoder` has no way to decode alpha, with a proposed `hasAlpha` flag. No sign it was adopted. Browsers store VP9 alpha in WebM as a side stream (BlockAdditions), per Mozilla bug discussion. — [w3c/webcodecs issue #200](https://github.com/w3c/webcodecs/issues/200); [Mozilla bug 944117](https://bugzilla.mozilla.org/show_bug.cgi?id=944117)
- **`<stacked-alpha-video>` usage** — [stacked-alpha-video README](https://github.com/jakearchibald/stacked-alpha-video)
  - Wrap an inner `<video autoplay crossorigin muted playsinline loop>` holding an AV1 `<source>` (`type="video/mp4; codecs=av01.0.08M.08.0.110.01.01.01.1"`) and an HEVC `<source>` (`codecs=hvc1.1.6.H120.b0`).
  - Playback is controlled through the inner `<video>`, which can start fetching before JS loads.
  - Exports `setupGLContext(canvas)`, `setPremultipliedAlpha`, and `drawVideo(ctx, video)` (call per frame).
  - About 2 kB, Apache-2.0.
  - Set an `aspect-ratio` to avoid layout shift.
- All-intra encoding (`-g 1`) appears in the 2026 alpha workflow for both VP9 and HEVC, which makes every frame a keyframe. — [hontran.dev (Sep 2026)](https://www.hontran.dev/blog/transparent-video-web-hevc-alpha-ffmpeg)
- Animated AVIF in `<img>` plays choppily on slow connections because Chrome shows frames as soon as data arrives. — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)

### Inferences
- **Render loop:** draw every clip into one persistent canvas: the stacked-alpha shader inside the existing three.js renderer, or a dedicated WebGL2 canvas.
  - Each `<video>` stays offscreen (hidden, not `display:none` on iOS; keep it 1 px or opacity 0, to be tested).
  - The canvas keeps showing the last drawn frame, so a clip switch can never show a blank or "pop" frame. Swap the texture source only once the next video's rVFC fires with `presentedFrames ≥ 1`.
- **State machine:** `idleLoop → stepOut → walk → grab → throw → walkBack → settle → idleLoop`.
  - Render each clip in Blender so its first frame is identical to the previous clip's last frame: shared pose and camera.
  - Encode each clip separately, with a keyframe at frame 0.
  - Loop `idleLoop` by drawing frames, not relying on the `loop` attribute. The loop attribute can stall on some browsers at the wrap. Alternatively, re-trigger on the `ended` frame.
  - Branch out of idle only at "exit-ready" frames, for example every 12 frames. Render those exit poses as the stepOut start, or render 2–3 short stepOut variants from different idle phases.
- **Click to throw in under 100 ms:**
  - Before the user reaches Contact (IntersectionObserver with a generous rootMargin), fetch every Contact clip as a Blob (`fetch → blob → URL.createObjectURL`). Then no network is involved at click.
  - Assign each Blob to a `<video preload="auto">`, call `play()` then `pause()` once to warm the decoder (inside a user gesture where needed, though muted video is allowed), and seek to 0.
  - On click, `play()` the pre-warmed `stepOut` clip. The first frame is already decoded.
  - With WebCodecs available, pre-decode the first 6–10 frames of `stepOut` into `VideoFrame`s or `ImageBitmap`s and present those while the `<video>` spins up. Always `close()` frames you are done with.
- **DOM events on exact frames:**
  - Each clip carries a JSON cue list from Blender, e.g. `{grab: 47, release: 71}`.
  - In the rVFC callback, fire the cue when `Math.round(metadata.mediaTime * fps) ≥ cueFrame`, using `presentedFrames` to catch skipped frames.
  - Because the callback can run one vsync early, apply DOM changes in that callback or the next rAF. One frame of slop at 30 fps is 33 ms, which is invisible if the rendered button and the DOM button overlap exactly.
- **Single "atlas" video:** one long video with all clips plus seeking is simpler to load. But seeking is not frame-accurate and has variable latency even with `-g 1`, so prefer separate clips for the interactive branches.
- **Pinning to layout:**
  - Put the character canvas inside the Contact section as `position:absolute` next to the card, so it moves with native scroll. Lenis drives native scroll by default; verify the setup.
  - Size the canvas with CSS (`aspect-ratio`, a width tied to the card's height).
  - Recompute on `ResizeObserver(card)`: canvas left = card.left − (fraction of render width where the forearm contact sits), so the rendered forearm always lands on the card edge.
  - Below a breakpoint where the card is too narrow, switch to a different render: character above or beside the card, no lean. Mobile needs its own composition.
- **Memory:** a decoded stacked frame (1000×2500, I420) is about 3.75 MB. Never keep more than a handful of `VideoFrame`s alive. The decoder stalls if frames are not closed (general WebCodecs behaviour, not re-verified).

### Gaps
- Measured `play()`-to-first-frame latency for pre-warmed Blob-backed `<video>` on iOS Safari and Firefox; no sources found.
- Whether hidden or offscreen `<video>` elements keep decoding on iOS Safari when used only as a WebGL texture source. Older reports exist but nothing current was found.
- Official WebCodecs ship versions for Chrome Android (sources disagree: 80 vs 147).

---

## 3. Layering the character with HTML (arm in front of the card, body behind), contact shadows, background matching

### Takeaway
No sources were found that address this composition directly, so the approach is inferred from how CSS stacking, backdrop-filter and stacked alpha work. Render two mattes from Blender (full alpha, plus a "front" matte for the forearm) and draw the same video frame twice: once below the glass card, once above it, masked to the forearm. That keeps the arm over the card, lets the body show blurred through the frosted card, and needs no second synced video.

### Cited Findings
- In stacked AV1 the alpha plane is very cheap (about 8 kB for a whole clip in Jake's test), so extra grayscale mattes add little bitrate. They do add decode area: a stack of N planes is N× the height. — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)
- The stacked layout is just a filter graph (`alphaextract`, `vstack`), so more grayscale planes can be stacked the same way. — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)

### Inferences
- **Blender side** (needs verification by the Blender research):
  - View Layer A: the full character with transparent film. Alpha A covers everything visible.
  - View Layer B: the same render, but the body (and the card proxy, if modelled) is a holdout or "indirect only", so only the forearm and hand pixels that should sit in front of the card stay opaque. Alpha B is the front matte.
  - Model a thin invisible "card proxy" plane in Blender at the card's position. Use it as a holdout for the parts of the body behind the card, and as a shadow catcher for the contact shadow of the forearm on the card.
- **Encoding:**
  - Stack three planes: colour (top), alpha A (middle), alpha B (bottom). That makes 1000×3750, which may be too tall for some hardware decoders.
  - Or keep 2 planes and put alpha B at half resolution beside alpha A: colour 1000×1250 on top, and a 1000×1250 bottom row split into alpha A and alpha B at 500×1250 each, upscaled in the shader. A soft front matte tolerates half resolution.
- **DOM side:**
  - One `<canvas class="char-back">` sits below the card in z-order. The shader outputs colour × alphaA × (1 − alphaB).
  - One `<canvas class="char-front">` sits above the card with `pointer-events:none`. It outputs colour × alphaB.
  - Both draw the same video frame (two texture uploads per frame), or use one WebGPU device rendering to two canvas contexts. In WebGPU one device can configure several canvases, which avoids double upload (to confirm in three.js r186).
  - The frosted card uses `backdrop-filter`, so it blurs whatever is painted beneath it, including the back canvas. The body seen through the glass is blurred for free.
  - Do not put `opacity`, `filter`, `mask`, `clip-path`, `mix-blend-mode` or `will-change` on a common ancestor between the card and the back canvas. These create a backdrop root or new stacking context, which can stop the blur from seeing the canvas (Filter Effects Level 2; not re-verified).
  - Use `isolation:isolate` only on the Contact section wrapper, so the z-order stays local.
- **Static front-matte variant:** during the idle lean the forearm hardly moves, so a static CSS `mask-image` on the front canvas may be enough, a PNG mask exported from Blender. Swap to "all behind" or "all in front" during the walk and throw, when the character is off the card.
- **Contact shadows:**
  - Render the floor and card contact shadow with a Cycles shadow catcher into the same RGBA, as semi-transparent black. It composites correctly over any page background with normal "over" blending.
  - Or keep it as a separate grayscale plane drawn with `multiply` on the back canvas. Avoid CSS `mix-blend-mode` on the canvas, because it creates a stacking context.
  - Expect semi-transparent shadow alpha to raise bitrate, per Jake's note that semi-transparency grows files.
- **Background matching:** render on transparent film, never on a baked background. The page background then shows through, and theme or colour changes need no re-render. Match light direction and colour temperature to the page's art direction.

### Gaps
- No published case study found of a shipped site doing "rendered character in front of and behind a DOM element" with split mattes. The approach above is engineering inference.
- Not verified: backdrop-root rules in all three engines; WebGPU multi-canvas rendering cost in three.js r186.

---

## 4. Handing the prop from the rendered character to a DOM element (button → paper → PDF)

### Takeaway
Export per-frame 2D anchors (hand, paper corners) from Blender to JSON with `world_to_camera_view`, and drive the DOM from them on rVFC frames.

1. At the grab frame, hide the real button (`visibility:hidden`, keeping layout and focus semantics). From then on the paper is part of the render.
2. At a late throw frame, replace the rendered paper with a DOM element at the exported anchor rectangle.
3. Animate that element to the viewer (GSAP), and morph it into the PDF preview with FLIP or a same-document View Transition. These are Baseline since Firefox 144 (Oct 2025).

### Cited Findings
- **Blender anchors:** an After Effects export add-on uses `bpy_extras` `world_to_camera_view`. It loops `scene.frame_set(i)`, converts world positions to normalized camera coordinates, and writes them to JSON or TXT. Multiply by `render.resolution_x` and `resolution_y` for pixels; the y axis is bottom-up. — [autour_de_minuit gp_render OP_export_to_ae.py](https://git.autourdeminuit.com/autour_de_minuit/gp_render/src/branch/main/OP_export_to_ae.py); [gist tomrunia (pattern)](https://gist.github.com/tomrunia/14c42babbdcc733ed29cdbad80e9ab90)
- `world_to_camera_view` had a bug with camera shift / off-axis projection (T74577), fixed upstream. Check this if the render camera uses lens shift to frame the character. — [Blender T74577](https://developer.blender.org/T74577); [fix commit](https://developer.blender.org/rB7fcf2e7d4af1429b461dec92b6d66ff09e9be9f3)
- **Same-document View Transitions:** Baseline Newly available since Firefox 144 (14 Oct 2025). Chrome and Edge 111, Safari 18. Firefox 144 supports `view-transition-name`, `view-transition-class` and `:active-view-transition`, but not view-transition types or nested groups. `view-transition-name: match-element` is in Chrome 137 and Safari 18.4. — [web.dev, Same-document view transitions are Baseline (16 Oct 2025)](https://web.dev/blog/same-document-view-transitions-are-now-baseline-newly-available); [Chrome, What's new in view transitions (2025)](https://developer.chrome.com/blog/view-transitions-in-2025)
- rVFC `mediaTime` is the reproducible frame identifier for triggering cues. — [web.dev rVFC](https://web.dev/articles/requestvideoframecallback-rvfc)

### Inferences
- **Blender export script:** per clip, write `anchors.json` as `{fps, width, height, frames: [{f, hand:[x,y], paper:[[x,y]×4] | null, button:[x,y,w,h] | null}], cues: {grab, release, handoff}}`.
  - Use the same camera that renders the clip.
  - Convert to top-left-origin pixels.
  - Track empties parented to the hand bone and to the paper's corners.
- **Runtime mapping:** CSS px = canvasRect.left + (x / renderWidth) × canvasRect.width, and the same for y. Recompute the rect on resize and scroll. The canvas moves with scroll, so `getBoundingClientRect` in the rVFC callback is enough.
- **Button hand-off:**
  - Model the résumé button in Blender to match its CSS look: size, radius, colour, label. Keep a fixed button size and breakpoint so the render matches.
  - The grab clip's first frames show the rendered button exactly over the real one.
  - On the `grab` cue: `button.style.visibility='hidden'`. Don't use `display:none`, which would reflow. Keep it focusable via a proxy, or move focus to the status message (see section 6).
  - Restore it on the `walkBack` end cue, or at the end of the animation if the user scrolls away.
- **Throw toward the viewer:** in the render, the paper flies at the camera and fills perhaps 40–60% of the frame. At the `handoff` cue, place a DOM `<div class="paper">` (styled like the rendered sheet, or holding a screenshot of PDF page 1) on the four exported corners with a CSS `matrix3d`, or on the bounding box. Hide the rendered paper in later frames: render the remaining frames without it, or use a separate "paper" matte plane.
- **Then morph the DOM paper into the PDF preview:**
  - Option 1: GSAP Flip (GSAP 3.15 is in the stack; Flip is part of the now-free plugin set; not re-verified here).
  - Option 2: `document.startViewTransition()`, with `view-transition-name: resume` on the paper and then on the preview card or dialog.
  - Prefer GSAP for this one element. View Transitions snapshot the old state, which would freeze the character canvas for the transition unless it gets its own `view-transition-name`. They also block hit-testing while running.
- **FLIP (First, Last, Invert, Play):** measure the paper rect (First), apply the final layout (Last), apply the inverse transform, then animate to identity. GSAP Flip automates this. Reference: Paul Lewis, "FLIP your animations" (aerotwist.com), a well-known article, not re-fetched.
- **Simpler alternative without corner tracking:** cross-fade over 2–3 frames from the rendered paper to the DOM paper at an anchor bounding box. At 30 fps that is 66–100 ms, which hides small misalignment while the paper is moving fast.

### Gaps
- No studio write-up found of a rendered-to-DOM prop hand-off. The technique is assembled from parts.
- Whether GSAP Flip is included free in the 3.15 package used was not re-verified in this session.

---

## 5. Switching between the live WebGPU character and pre-rendered clips without a pop

### Takeaway
No sources were found on live/pre-rendered character switching for the web, so this section is inference.

- Use live WebGPU for idle and gaze, where small motion keeps the accumulation quality high and interactivity is needed. Use pre-rendered clips for walk, grab and throw, where big motion degrades accumulation.
- Cut only on poses that both sides can show identically: the exact rest pose of the idle loop.
- Use a short crossfade (2–4 frames) or a cut timed with motion onset.
- Match colour by using the same view transform and exposure in Cycles and in three.js tone mapping.

### Cited Findings
- No sources found specific to this question (see Gaps). The stacked-alpha clips can be drawn as a texture inside the same three.js renderer, so both representations can share one canvas and one compositing path. — [stacked-alpha-video gl-helpers](https://github.com/jakearchibald/stacked-alpha-video)

### Inferences
- **Same camera:** render the clips with the same camera (focal length, sensor, shift, position) that the live renderer uses for the Contact framing. Export the camera from the same .blend the GLB comes from. Then the live character and the clip occupy identical pixels at the switch.
- **Cut points:**
  - Every clip that leaves idle starts on a canonical pose P0. Every clip that returns ends on P0.
  - Before switching live → clip, ease the live rig to P0 over about 200–300 ms: blend breathing, gaze and morphs back to neutral. Then switch at a frame boundary.
  - The reverse: show the clip's last frame (P0), then hand over to live, which starts at P0 and ramps the idle back in.
- **Crossfade:** for identical poses, 2–4 frames (66–133 ms at 30 fps) hides residual shading differences without doubling. Avoid long fades: doubled silhouettes read as ghosting.
  - Alternatively, switch on the first frame of visible motion (the step-out), where motion masks differences.
- **Colour and lighting:**
  - Use the same view transform. If Cycles uses AgX, set three.js `toneMapping` to its AgX equivalent and match exposure. Verify on a still: render the GLB pose live and the same frame in Cycles, then compare per-channel histograms.
  - The live character already uses Cycles-baked lighting (per the project context), which helps.
  - Output both as sRGB. Video decoding converts YUV (BT.709, limited range by default) to RGB, so render a grey-ramp test clip to check for range shifts. Jake flags Chrome full-range bugs.
- **Hair is the weak point:** strands in WebGPU versus Cycles curves will differ slightly. Keep the crossfade where the head is small in frame, or lock the hair to a matching groom.
- **Gate the hybrid on capability:** on non-WebGPU or mobile devices, use clips plus the existing gaze cells for idle. The cut-point logic is identical, which keeps one state machine.

### Gaps
- No case studies or measurements found for live and pre-rendered character switching on the web. Crossfade lengths above are rules of thumb, not sourced.
- three.js r186 AgX versus Blender AgX equivalence was not verified in this session.

---

## 6. Phones, autoplay, battery, reduced motion, Save-Data, and accessibility (the résumé must never wait)

### Takeaway
- Treat the character as decoration on top of a fully working, instant résumé link. The `<a href="resume.pdf">` works on click with no dependency on the animation. The animation plays alongside, and is skipped under `prefers-reduced-motion`, Save-Data, iOS Low Power Mode (where autoplay is refused) or failed decode.
- Mark the canvas and videos `aria-hidden`. Announce the result through a live region, and keep focus on the button or the preview.

### Cited Findings
- iOS Safari: muted video with `playsinline` may autoplay inline (WebKit's video policy, 2016, still the basis). — [WebKit, "New `<video>` Policies for iOS" (2016)](https://webkit.org/blog/6784/new-video-policies-for-ios/) (older, still cited)
- **Low Power Mode** (search-result summaries; the Apple engineer's quote comes from one of the two WebKit bugs cited, not confirmed which):
  - iOS disables autoplay in Low Power Mode even when the video is muted and `playsinline`: "Autoplay is disabled when in low power mode to conserve battery."
  - `play()` from script rejects with `NotAllowedError`.
  - Playback needs a user gesture.
  - — [WebKit Bugzilla 216887](https://bugs.webkit.org/show_bug.cgi?id=216887); [WebKit Bugzilla 219889](https://bugs.webkit.org/show_bug.cgi?id=219889); [Apple Developer Forums thread 691839](https://developer.apple.com/forums/thread/691839)
- **Save-Data:** `navigator.connection.saveData` is Chromium-only (Chrome 65, Edge 79, Opera 52, Samsung 9.0). It is not in Firefox, and not in Safari or iOS through 27.x. The `Save-Data` request header is also unsupported in iOS Safari. Feature-detect, and treat absence as "unknown". — [caniuse saveData](https://caniuse.com/mdn-api_networkinformation_savedata); [caniuse Save-Data header](https://caniuse.com/mdn-http_headers_save-data); [web.dev Save-Data](https://web.dev/articles/optimizing-content-efficiency-save-data)
- AV1 decode on Apple is limited to iPhone 15 Pro / M3 and later, so older iPhones take the HEVC stacked source. — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)
- Animated AVIF runs at "a few frames per second" on Android, which rules it out for clips. — [Jake Archibald (2024)](https://jakearchibald.com/2024/video-with-transparency/)

### Inferences
- **Résumé first:**
  - The button is a real `<a href="/resume.pdf" download="Firstname-Lastname-Resume.pdf">`, or opens in a new tab. Pick one behaviour and say it in the label.
  - The click handler must not `preventDefault` and wait for the animation. Let the default download start immediately, and run the throw as a celebratory overlay.
  - For "open in viewer" behaviour, call `window.open` synchronously inside the click handler. Popup blockers require transient user activation, which a 2–3 s animation would outlast.
  - Pre-fetch the PDF (`<link rel="prefetch">`) when Contact nears the viewport.
  - `download` only works for same-origin URLs (MDN; general knowledge).
- **Focus:** after the click, keep focus on the button. While the button is visually "taken", it remains focusable: hide it with `opacity:0` plus a visible focus ring proxy, or move focus to the preview card's heading or "Open PDF" link once it appears. Announce "Résumé downloading" via `aria-live="polite"`.
  - Never trap focus during the animation. Esc and any click on the page should skip to the end state.
- **Screen readers:** the character `canvas` and `video` elements get `aria-hidden="true"`, and the `video` elements get `tabindex="-1"` and no controls. The card and form keep normal semantics. The "looks at the field being typed" behaviour is purely visual.
- **prefers-reduced-motion: reduce:**
  - Show a still lean pose: one frame from the idle loop, or a slow crossfade between 2–3 poses.
  - No walk or throw. The button works immediately, and the PDF preview appears with a simple fade.
  - Also respect a site-level motion toggle if one exists.
- **Low Power Mode and autoplay failure:** wrap every `play()` in `try/catch`. On `NotAllowedError`, show a still poster frame, a WebP of the lean pose. On the résumé click (a user gesture) you may try `play()` for the throw again. If that fails, skip straight to the preview.
- **Battery and CPU:**
  - Pause the idle loop when the Contact section is off-screen (IntersectionObserver) and on `visibilitychange`.
  - Cap the decode area on phones: render a ~600 px-wide mobile variant.
  - Skip the live WebGPU path on phones, per the existing plan.
  - On mobile, consider drawing the stacked video via WebGL2 rather than WebGPU for broader support (to verify on target devices).
- **Save-Data or slow connections** (`navigator.connection?.saveData` or `effectiveType` in `['slow-2g','2g']`, Chromium only): serve the poster frame only, and load clips on demand at click.
- **Budget suggestion** (inference, not sourced):
  - Idle loop 3–4 s plus four action clips of about 1–2 s each at ~900 px wide, 30 fps, stacked AV1.
  - Likely in the low single-digit MB total. Measure per clip, with a hard cap of about 3 MB for the whole Contact interaction.
  - Lazy-load everything after the hero, and never block LCP.

### Gaps
- No current (2026) official Apple documentation on video decode-instance limits or concurrent `<video>` element limits in iOS Safari was found. Test how many pre-warmed `<video>` elements iOS keeps decoded at once (older anecdotal limits exist, unsourced here).
- No 2026 data found on WebGL video-texture upload cost for a 1000×2500 frame on mid-range phones.
