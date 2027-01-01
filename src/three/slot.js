/**
 * A Slot is one diorama in one place on the page: a project card's media box
 * or a case study's hero. It owns a 2D <canvas> inside that box (the engine
 * copies frames into it), a label layer over it, the camera rig, the scene
 * controller and its chapters, and the pointer handling.
 *
 * State is mirrored to data attributes on the media element for CSS and QA:
 *   data-3d          idle | loading | live | paused | lost | error
 *   data-3d-toy      the scene's last reported state (e.g. "line:moved")
 *   data-3d-chapter  the chapter showing
 *   data-3d-frames   frames drawn (QA: proves the canvas is being fed)
 */
import { MathUtils, Raycaster, Vector2, Vector3 } from 'three';

import { esc } from '../core/util.js';
import { CameraRig } from './camera-rig.js';
import { Chapters } from './chapters.js';
import { getEngine } from './engine.js';
import { Labels } from './overlays/labels.js';
import { breathe } from './pace.js';
import { loadPeople } from './people.js';
import { plateNames } from './plate-names.js';
import { allBuilt } from './prepare.js';
import { loadStage } from './stage.js';
import { SCENES } from './scenes/index.js';
import { handOver } from './textures.js';

const DRAG_PX = 6;

// Safe areas: a card keeps its top edge for the chapter caption chip; a case
// study keeps every control outside the canvas, so only a breathing margin.
// A stage has no chip (its stepper sits beside it) and its edges are
// feathered into the page, so it keeps an even margin all round.
const INSETS = {
  card: { t: 0.14, r: 0.03, b: 0.04, l: 0.03 },
  case: { t: 0.04, r: 0.04, b: 0.04, l: 0.04 },
  stage: { t: 0.07, r: 0.07, b: 0.07, l: 0.07 },
  whole: { t: 0.05, r: 0.02, b: 0.04, l: 0.02 }, // (see-through: it may have all of its box)
};

/** A jar's base has its shadow on a disc of floor under it, in one mesh with it. In a room of the page's the floor is there already: without the disc. */
function liftOffFloor(scene) {
  scene.updateMatrixWorld(true);
  scene.traverse((m) => {
    if (!m.isMesh || m.material?.name !== 'baked' || !m.geometry.index) return;
    const { position } = m.geometry.attributes;
    const v = new Vector3();
    const flat = Uint8Array.from({ length: position.count }, (_, k) => Math.abs(v.fromBufferAttribute(position, k).applyMatrix4(m.matrixWorld).y) < 0.002);
    const old = m.geometry.index.array;
    const keep = [];
    for (let k = 0; k < old.length; k += 3) if (!(flat[old[k]] && flat[old[k + 1]] && flat[old[k + 2]])) keep.push(old[k], old[k + 1], old[k + 2]);
    m.geometry.setIndex(keep); // (the model is this slot's own: loaded afresh for it)
  });
}

export class Slot {
  /**
   * @param {HTMLElement} media  the .media box
   * @param {{ id: string, base: string, context: 'stage'|'card'|'case'|'shelf', tier: string, resume?: object,
   *           meta?: { chapters?: object[], tour?: string[] }, onOpen?: (chapter?: string) => void,
   *           onLive?: (slot: Slot) => void, onToy?: (key: string, value?: string) => void }} opts
   */
  constructor(media, opts) {
    this.media = media;
    this.opts = opts;
    this.engine = getEngine();
    this.active = false;
    this.inView = false;
    this.live = false;
    this.frames = 0;
    this.px = { w: 0, h: 0 };
    this.css = { w: 0, h: 0 };
    this.time = 0;
    this.abort = new AbortController();
    this.state('loading');

    this.canvas = document.createElement('canvas');
    this.canvas.className = 'media-3d';
    this.canvas.setAttribute('aria-hidden', 'true');
    this.ctx = this.canvas.getContext('2d', { alpha: !!opts.clear });
    media.appendChild(this.canvas);
    // What goes out of its box (a jar's glass, set down beside it) is drawn there too: on a canvas that much larger, which
    // takes no pointer. (To its left and over it, in parts of the box.)
    if (opts.reach) {
      this.wide = document.createElement('canvas');
      this.wide.className = 'media-3d media-3d-wide';
      this.wide.setAttribute('aria-hidden', 'true');
      const { left, top } = opts.reach;
      this.wide.style.cssText = `left:${-100 * left}%;top:${-100 * top}%;width:${100 * (1 + left)}%;height:${100 * (1 + top)}%;max-width:none;max-height:none;pointer-events:none;--left:${left};--top:${top}`;
      this.ctx = this.wide.getContext('2d');
      media.appendChild(this.wide);
    }

    const sig = { signal: this.abort.signal };
    this.ro = new ResizeObserver(() => this.resize());
    this.ro.observe(media);
    this.io = new IntersectionObserver((es, _, e = es.at(-1)) => {
      this.inView = e.isIntersecting;
      this.engine.wake();
    }, { rootMargin: '120px' });
    this.io.observe(media);
    this.bindPointer(sig);
  }

  get priority() {
    return (this.opts.context === 'case' ? 10 : 0) + (this.pointer?.down ? 5 : 0) + (this.active ? 1 : 0);
  }

  get wantsFrames() {
    return this.live && this.active && this.inView;
  }

  state(s) {
    this.media.dataset['3d'] = s;
  }

  /**
   * Make the scene and set it going. If the graphics are lost on the way (a
   * driver's reset), what was handed to them went too: then from the start
   * again, once they are back.
   */
  async load() {
    const { losses } = this.engine;
    const lost = () => this.engine.losses !== losses;
    try {
      await this.make(lost);
    } catch (e) {
      if (!lost()) throw e;
    } finally {
      this.engine.making.delete(this);
      // (Closed while it was made: thrown away now that nothing works on it any more.)
      if (this.abort.signal.aborted && this.stage) {
        await allBuilt(this.engine.renderer);
        this.teardownScene();
      }
    }
    if (!lost() || this.abort.signal.aborted) return;
    this.engine.add(this);
    this.onContextLost();
    if (!this.engine.lost) await this.onContextRestored();
  }

  async make(lost) {
    const { id, base, context, tier, version } = this.opts;
    const piece = !!this.opts.piece;
    // (On the shelf a jar is a hand high, and a dozen stand there: half the detail, a quarter of the memory.)
    const small = tier !== 'high' || context === 'card-small' || context === 'shelf';
    this.small = small;
    const [stage, people, mod, names] = await Promise.all([
      // Live shadows where the view is big enough to show them; a card keeps the
      // baked light and each figure's contact shadow, at half the cost.
      loadStage(this.engine.renderer, base, { small, signal: this.abort.signal, shadows: context === 'shelf' ? 1024 : context === 'case' || piece ? 2048 : 0, piece, version }),
      // A jar has no figures in it.
      piece ? null : loadPeople(),
      (SCENES[id] ?? SCENES._default)(),
      // (Short ones where its still has them: projects.js mediaMarkup.)
      piece ? null : plateNames(id, this.opts.meta, { brief: context === 'stage' || innerWidth < 600 }),
    ]);
    if (this.abort.signal.aborted) {
      stage.dispose();
      return;
    }
    this.engine.making.add(this);
    this.stage = stage;
    this.scene = stage.scene;
    this.names = names;
    if (names) this.scene.add(names);
    // A test fixture describes itself; a project's words come from its data.
    const meta = this.opts.meta ?? mod.meta ?? {};
    const hasChapters = !!meta.chapters?.length;
    // A jar keeps its render camera: the turntable turns, not the view, which
    // only tilts (a vertical drag, up to 10 degrees) and leans a little toward
    // the cursor.
    this.rig = piece
      ? new CameraRig(stage.data.view, { fixed: true, maxYaw: 0, maxPitch: MathUtils.degToRad(10), parallax: 0.03, pull: this.opts.pull })
      : new CameraRig(stage.data.view, {
          ...(context === 'case' ? { maxYaw: 0.9, maxPitch: 0.25 } : {}),
          whole: !!this.opts.whole,
          insets: this.opts.insets ?? (this.opts.whole ? INSETS.whole : null) ?? (context === 'stage' ? INSETS.stage : context === 'case' || !hasChapters ? INSETS.case : INSETS.card),
        });
    this.camera = this.rig.camera;
    this.postParams = { ...stage.data.post, ...(context === 'case' ? stage.data.post?.case : null) };
    // A jar's glass is reflection over the empty dark (piece-glass.js).
    if (piece) this.postParams.premul = true;
    // It stands in a room of the page's (src/sections/case-him.js): nothing behind it but that.
    if (piece && this.opts.clear) {
      this.postParams.clear = true;
      this.postParams.vignette = 0;
      liftOffFloor(stage.scene);
    }
    // Or a stage that stands in one (src/sections/work-layers.js).
    if (!piece && this.opts.clear) {
      this.postParams.clear = true;
      this.postParams.premul = true;
      this.postParams.vignette = 0;
    }
    this.labels = new Labels(this.media);
    // Its pictures go to the graphics card a little a frame (all at once, the
    // first picture would wait for every one), while the rest is made. A jar
    // draws its own inside as it is made: that waits for them.
    const handed = handOver(this.engine.renderer, stage.pictures, this.abort.signal);
    handed.catch(() => {}); // (awaited below, and heard there)
    if (piece) await handed;
    await breathe();
    if (this.abort.signal.aborted) return;
    this.controller = await mod.create({
      stage,
      people,
      rig: this.rig,
      context,
      slot: this,
      labels: this.labels,
      emit: (k, v) => this.toy(k, v),
      // QA runs the same scene from other random starts (the bench's ?seed=).
      seed: this.opts.seed,
    });
    if (this.abort.signal.aborted) return;
    if (this.opts.resume) this.controller.resume?.(this.opts.resume);
    if (hasChapters && this.controller.chapters) {
      this.chapters = new Chapters({ rig: this.rig, list: this.controller.chapters, meta: meta.chapters, tour: meta.tour, context, onEnter: (id) => this.controller.onChapter?.(id) });
      this.chapters.on((type, data) => {
        if (type !== 'chapter') return;
        this.media.dataset['3dChapter'] = data.id;
        this.showCaption(data);
      });
      this.chapters.go(this.opts.resume?.chapter ?? meta.tour?.[0] ?? this.chapters.list[0]?.id);
    }
    this.resize();
    // Its first moment comes before the shaders: some of it is made only then
    // (a screen's text), and wants one too.
    this.update(0);
    await breathe();
    if (this.abort.signal.aborted) return;
    // All that a first picture takes, before it is seen: no stutter on arrival.
    await handed;
    if (this.abort.signal.aborted) return;
    await this.engine.prepare(this).catch((e) => lost() || console.warn('[3d] not prepared', e));
    await breathe();
    if (this.abort.signal.aborted || lost()) return;
    this.live = true;
    this.state(this.active ? 'live' : 'paused');
    this.engine.add(this);
    // Draw one frame now so the canvas has content before it fades in. (Its
    // box may have changed since the last, and a jar's loop has turned on.)
    if (piece) this.update(0);
    else this.rig.update(0);
    this.engine.draw(this);
    requestAnimationFrame(() => this.media.classList.add('is-3d-live'));
    this.opts.onLive?.(this);
  }

  /** A card's chapter caption: what the tour is showing right now. (A stage
   *  shows it in its stepper instead, and a case study in its explorer.) */
  showCaption(info) {
    if (this.opts.context !== 'card' || !info?.title) return;
    if (!this.caption) {
      this.caption = document.createElement('div');
      this.caption.className = 'media-3d-caption';
      this.caption.setAttribute('aria-hidden', 'true');
      this.media.appendChild(this.caption);
    }
    const n = String(this.chapters.index + 1).padStart(2, '0');
    this.caption.innerHTML = `<span class="n">${n}</span><span class="t">${esc(info.title)}</span>`;
    this.caption.classList.remove('is-in');
    void this.caption.offsetWidth; // restart the entrance
    this.caption.classList.add('is-in');
    this.fitInsets();
  }

  /**
   * A card's top safe area: at least the caption chip's band. The chip is a
   * fixed size, so on a small card it takes a larger share of the height.
   */
  fitInsets() {
    if (this.opts.insets || this.opts.context === 'case' || !this.caption || !this.rig || !this.css) return;
    const band = (this.caption.offsetTop + this.caption.offsetHeight + 6) / this.css.h;
    const t = Math.max(INSETS.card.t, band);
    if (Math.abs(t - this.rig.insets.t) > 0.005) this.rig.setInsets({ ...INSETS.card, t });
  }

  /** Camera home, the current chapter restarted, fixtures where Blender put them. */
  reset() {
    this.controller?.reset?.();
    const ch = this.chapters?.current;
    if (ch) {
      ch.exit?.();
      ch.enter?.();
      this.rig.setShot(ch.shot ?? null);
    } else this.rig?.reset();
    this.toy('reset');
  }

  toggleFullscreen() {
    if (document.fullscreenElement === this.media) document.exitFullscreen?.();
    else this.media.requestFullscreen?.().catch(() => {});
  }

  toy(key, value) {
    this.media.dataset['3dToy'] = value == null ? key : `${key}:${value}`;
    this.opts.onToy?.(key, value);
  }

  setActive(on) {
    this.active = on;
    if (this.live) this.state(on ? 'live' : 'paused');
    this.engine.wake();
  }

  dpr() {
    const q = this.engine.quality;
    // A jar is one small model that turns: finer than the screen, or the small
    // print in it would glitter (the quality loop takes it down where the GPU
    // cannot keep up).
    if (this.opts.piece) return Math.max(1, Math.min((devicePixelRatio || 1) * [1.6, 1.25, 1.25, 1][q], 2.25));
    const cap = this.opts.context === 'case' ? 1.75 : 1.5;
    const drop = q >= 3 ? 0.5 : q >= 1 ? 0.25 : 0;
    return Math.max(1, Math.min(devicePixelRatio || 1, cap) - drop);
  }

  resize() {
    // Layout size, not the bounding rect: a pinned stack card is scaled by a
    // transform while the next one slides over it, and that must not resize
    // (and re-render) the diorama every scroll frame.
    const cw = this.media.clientWidth;
    const ch = this.media.clientHeight;
    if (!cw || !ch) return;
    this.css = { w: cw, h: ch };
    // Before the size check: the observer's first call comes before the rig
    // exists, so the rig must still get the aspect when load() calls this.
    if (this.opts.stand && this.rig) {
      this.rig.setStand(this.opts.stand());
      // (Sharp from edge to edge: he and the hall round it are.)
      this.postParams.blur = !this.rig.stand;
      if (this.names) this.names.visible = !this.rig.stand; // (there the page writes them: work-plates.js)
    }
    this.rig?.frame(cw / ch);
    this.fitInsets();
    const d = this.dpr();
    const w = Math.round(cw * d);
    const h = Math.round(ch * d);
    if (w === this.px.w && h === this.px.h) return;
    this.px = { w, h };
    this.canvas.width = w;
    this.canvas.height = h;
    if (this.wide) {
      this.side = { x: Math.round(w * this.opts.reach.left), y: Math.round(h * this.opts.reach.top) };
      this.wide.width = w + this.side.x;
      this.wide.height = h + this.side.y;
    }
    if (this.live) {
      this.engine.ensureCanvas(w + (this.side?.x ?? 0), h + (this.side?.y ?? 0));
      this.engine.draw(this);
    }
  }

  onQuality() {
    this.px = { w: 0, h: 0 };
    this.resize();
  }

  update(dt) {
    this.time += dt;
    this.labels?.begin();
    this.controller?.update(dt, this.time);
    this.chapters?.update(dt);
    this.rig.update(dt);
    // Anything the controller lays over the canvas, placed with this frame's camera.
    this.controller?.afterRig?.(this.camera, this.css.w, this.css.h);
    this.labels?.end(this.camera, this.css.w, this.css.h);
    this.drawPip(dt);
    this.hoverPick();
    this.media.dataset['3dFrames'] = String(this.frames);
  }

  /** Over the backdrop: a drag turns the diorama, unless its view is held (a click still opens the case study). */
  get restCursor() {
    return this.rig?.held && this.opts.context !== 'case' ? 'pointer' : 'grab';
  }

  /** A resting mouse's pick, once a frame at most (a model's thousands of triangles are not tested per event). */
  hoverPick() {
    const e = this.hoverAt;
    if (!e || !this.pick) return;
    this.hoverAt = null;
    const h = this.pick(e);
    this.canvas.style.cursor = h ? (h.kind === 'drag' ? 'grab' : 'pointer') : this.restCursor;
    this.controller?.onHover?.(h, e);
  }

  /** The explorer's picture-in-picture canvas (null to stop). */
  setPip(canvas) {
    this.pip = canvas ? { canvas, ctx: canvas.getContext('2d', { alpha: false }), clock: Infinity } : null;
  }

  /**
   * A store camera's own picture, at that camera's frame rate: the scene
   * through the camera the controller names, with the CCTV look, then the
   * controller's 2D overlay (boxes and IDs, the way the product draws them).
   * Or, when the controller hands over an image (a screen's own canvas), that
   * image, fitted: legible where the screen in the scene is a few pixels.
   */
  drawPip(dt) {
    const view = this.pip && this.controller?.pip?.();
    if (!view) return;
    const p = this.pip;
    p.clock += dt;
    if (p.clock < 1 / (view.fps ?? 15)) return;
    p.clock = 0;
    const d = Math.min(devicePixelRatio || 1, 1.5);
    const w = Math.round(p.canvas.clientWidth * d);
    const h = Math.round(p.canvas.clientHeight * d);
    if (!w || !h) return;
    if (p.canvas.width !== w || p.canvas.height !== h) {
      p.canvas.width = w;
      p.canvas.height = h;
    }
    if (view.image) {
      const g = p.ctx;
      const s = Math.min(w / view.image.width, h / view.image.height);
      const iw = view.image.width * s;
      const ih = view.image.height * s;
      g.fillStyle = '#0b0b0e';
      g.fillRect(0, 0, w, h);
      g.drawImage(view.image, (w - iw) / 2, (h - ih) / 2, iw, ih);
      return;
    }
    view.camera.aspect = w / h;
    view.camera.updateProjectionMatrix();
    this.engine.drawView(this.scene, view.camera, p.ctx, w, h, { blur: false, cctv: 1, vignette: 0.55, sat: 1 });
    view.draw2d?.(p.ctx, w, h);
  }

  // ---------------------------------------------------------------- pointer

  bindPointer(sig) {
    const c = this.canvas;
    const ray = new Raycaster();
    ray.layers.enableAll(); // overlay handles (zone corners, line ends) are pickable too
    const ndc = new Vector2();
    this.pointer = { down: false, x: 0, y: 0, dragging: false, hit: null };
    const toNdc = (e) => {
      const r = c.getBoundingClientRect();
      ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      return r;
    };
    const pick = (e) => {
      if (!this.live) return null;
      toNdc(e);
      ray.setFromCamera(ndc, this.camera);
      const hits = ray.intersectObjects(this.controller?.pickables?.() ?? [], true);
      for (const h of hits) {
        let o = h.object;
        while (o && !o.userData?.pick) o = o.parent;
        if (!o) continue;
        const r = { object: o, point: h.point, instanceId: h.instanceId, kind: o.userData.pick };
        // The nearest thing hit decides: a controller can say more about it
        // (which part of a model) or that it opens nothing (null).
        return this.controller?.refinePick ? this.controller.refinePick(r, h) : r;
      }
      return null;
    };
    this.pick = pick;

    c.addEventListener('pointermove', (e) => {
      if (!this.live) return;
      const r = toNdc(e);
      const p = this.pointer;
      if (!p.down) {
        if (e.pointerType === 'mouse') {
          this.rig.setHover(ndc.x, ndc.y);
          this.hoverAt = e; // picked in the next frame (hoverPick)
        }
        this.engine.wake();
        return;
      }
      const dx = e.clientX - p.x;
      const dy = e.clientY - p.y;
      if (!p.dragging && Math.hypot(dx, dy) > DRAG_PX) {
        p.dragging = true;
        // A controller can take every drag (a jar turns its turntable).
        p.own = p.hit?.kind === 'drag' || !!this.controller?.dragAll;
        if (p.own) this.controller?.onDrag?.('start', p.hit, e, ray);
        else this.rig.beginDrag();
        if (p.own || !this.rig.held) c.style.cursor = 'grabbing';
      }
      if (p.dragging) {
        if (p.own) {
          toNdc(e);
          ray.setFromCamera(ndc, this.camera);
          this.controller?.onDrag?.('move', p.hit, e, ray);
        } else {
          this.rig.dragBy(dx / r.width, dy / r.height);
        }
      }
      this.engine.wake();
    }, sig);

    c.addEventListener('pointerdown', (e) => {
      if (!this.live || e.button > 0) return;
      const p = this.pointer;
      p.down = true;
      p.x = e.clientX;
      p.y = e.clientY;
      p.dragging = false;
      p.hit = pick(e);
      // (A move just before the press must not pick again after it: the tap may move the camera.)
      this.hoverAt = null;
      try {
        c.setPointerCapture(e.pointerId);
      } catch {
        /* synthetic pointers can't be captured */
      }
    }, sig);

    const up = (e) => {
      const p = this.pointer;
      if (!p.down) return;
      p.down = false;
      // The browser's own click follows this pointerup. The diorama has
      // already decided what the gesture meant (a drag, a toy, or opening the
      // case study), so that click must not also reach the card around it.
      const swallow = (ev) => {
        ev.stopPropagation();
        ev.preventDefault();
      };
      c.addEventListener('click', swallow, { capture: true, once: true });
      setTimeout(() => c.removeEventListener('click', swallow, { capture: true }), 0);
      if (p.dragging) {
        if (p.own) this.controller?.onDrag?.('end', p.hit, e, ray);
        else this.rig.endDrag();
      } else if (p.hit) {
        this.controller?.onClick?.(p.hit, e);
      } else if (this.opts.context !== 'case') {
        this.opts.onOpen?.(this.chapters?.current?.id);
      }
      p.dragging = false;
      c.style.cursor = this.restCursor;
      this.engine.wake();
    };
    c.addEventListener('pointerup', up, sig);
    c.addEventListener('pointercancel', up, sig);
    // The card's tour holds still while someone is looking closely.
    c.addEventListener('pointerenter', () => this.chapters?.pauseTour(true), sig);
    c.addEventListener('pointerleave', () => {
      this.hoverAt = null;
      this.rig?.setHover(0, 0);
      this.controller?.onHover?.(null);
      this.chapters?.pauseTour(false);
    }, sig);
  }

  // ---------------------------------------------------------------- lifecycle

  onContextLost() {
    // (What nobody has seen yet starts as ever.)
    if (this.live) this.opts.resume = this.controller?.snapshot?.() ?? this.opts.resume;
    this.live = false;
    this.media.classList.remove('is-3d-live');
    this.state('lost');
  }

  async onContextRestored() {
    this.engine.remove(this); // (until it is live again)
    this.teardownScene();
    this.state('loading');
    try {
      await this.load();
    } catch (e) {
      console.warn('[3d] restore failed', e);
      this.state('error');
    }
  }

  snapshot() {
    if (!this.controller) return null;
    return { ...this.controller.snapshot?.(), chapter: this.chapters?.current?.id };
  }

  teardownScene() {
    this.pip = null;
    this.chapters?.dispose();
    this.controller?.dispose?.();
    this.labels?.dispose();
    this.names?.dispose();
    this.stage?.dispose();
    this.chapters = null;
    this.controller = null;
    this.labels = null;
    this.names = null;
    this.stage = null;
  }

  destroy() {
    this.abort.abort();
    this.ro.disconnect();
    this.io.disconnect();
    this.engine.remove(this);
    if (this.engine.making.has(this)) this.scene.userData.closing = true; // (load() throws it away)
    else this.teardownScene();
    this.media.classList.remove('is-3d-live');
    this.canvas.remove();
    this.wide?.remove();
    this.caption?.remove();
    if (document.fullscreenElement === this.media) document.exitFullscreen?.();
    delete this.media.dataset['3d'];
    delete this.media.dataset['3dFrames'];
    delete this.media.dataset['3dToy'];
    delete this.media.dataset['3dChapter'];
    this.live = false;
  }
}
