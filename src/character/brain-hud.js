/**
 * The behaviour layer, made visible: add ?brain to the address. A panel
 * shows his state, what he's attending to, habituation and the budget; a
 * ring marks the point he's looking at; buttons fake the slow or awkward
 * signals (dozing off takes a minute of stillness for real).
 *
 * Loaded only with ?brain, so it costs the site nothing.
 */
import { brain, KINDS } from './brain.js';
import { emit } from '../core/signals.js';

const CSS = `
.bh{position:fixed;left:12px;bottom:12px;z-index:400;width:290px;padding:10px 12px;border-radius:14px;
  background:rgba(10,10,14,.9);border:1px solid rgba(255,255,255,.14);color:#e9e9ee;
  font:11px/1.45 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px)}
.bh b{color:#c4b5fd;font-weight:600}.bh .dim{color:#8b8b96}
.bh .row{display:flex;justify-content:space-between;gap:8px}
.bh .bar{height:4px;border-radius:2px;background:rgba(255,255,255,.1);margin:2px 0 5px;overflow:hidden}
.bh .bar i{display:block;height:100%;background:#a78bfa}
.bh .hab{display:grid;grid-template-columns:62px 1fr;gap:0 8px;align-items:center}
.bh .btns{display:flex;flex-wrap:wrap;gap:4px;margin-top:8px}
.bh button{font:inherit;color:inherit;padding:3px 7px;border-radius:8px;border:1px solid rgba(255,255,255,.18);background:rgba(255,255,255,.05);cursor:pointer}
.bh button:hover{background:rgba(167,139,250,.2)}
.bh-ring{position:fixed;z-index:399;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;
  border:2px solid #a78bfa;box-shadow:0 0 0 2px rgba(0,0,0,.5);pointer-events:none;transition:opacity .15s}
`;

export function initBrainHud() {
  const style = document.createElement('style');
  style.textContent = CSS;
  document.head.append(style);
  const box = document.createElement('div');
  box.className = 'bh';
  box.setAttribute('aria-hidden', 'true');
  const view = document.createElement('div');
  const btns = document.createElement('div');
  btns.className = 'btns';
  box.append(view, btns);
  const ring = document.createElement('div');
  ring.className = 'bh-ring';
  document.body.append(box, ring);

  const firstProject = () => document.querySelector('article.stage[data-id]');
  const email = () => document.querySelector('#contact-form input[name="email"]');
  const B = {
    'Doze off': () => emit('idle:start', { after: 60000 }),
    Sleep: () => emit('idle:long', { after: 150000 }),
    'Tab back': () => {
      emit('tab:hide');
      emit('tab:return', { away: 12000 });
    },
    'Hover project': () => {
      const el = firstProject();
      if (!el) return;
      emit('project:hover', { id: el.dataset.id, el, via: 'hud' });
      setTimeout(() => emit('project:leave', { id: el.dataset.id }), 3000);
    },
    'Type in form': () => {
      const el = email();
      if (!el) return;
      emit('field:focus', { name: 'email', el });
      let n = 0;
      const t = setInterval(() => {
        emit('field:typing', { name: 'email', el, length: ++n });
        if (n >= 12) {
          clearInterval(t);
          setTimeout(() => emit('field:blur', { name: 'email' }), 1200);
        }
      }, 150);
    },
    'Scroll fling': () => emit('scroll:burst', { dir: 1, speed: 1500 }),
  };
  for (const [label, fn] of Object.entries(B)) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    b.addEventListener('click', fn);
    btns.append(b);
  }

  const bar = (v) => `<div class="bar"><i style="width:${Math.round(Math.min(1, Math.max(0, v)) * 100)}%"></i></div>`;
  const draw = () => {
    const s = brain.inspect();
    const tokens = '●'.repeat(s.tokens) + '○'.repeat(Math.max(0, s.cap - s.tokens)) + '<span class="dim">' + '×'.repeat(3 - s.cap) + '</span>';
    const look = !s.look ? 'you' : 'x' in s.look ? `${Math.round(s.look.x)}, ${Math.round(s.look.y)} px` : `${s.look.yaw.toFixed(0)}°, ${s.look.pitch.toFixed(0)}°`;
    view.innerHTML = `
      <div class="row"><span><b>${s.state}</b>${s.act ? ` · ${s.act}` : ''}${s.pending ? ` <span class="dim">(waiting: ${s.pending})</span>` : ''}</span>
        <span class="dim">${s.onScreen ? 'on screen' : 'off screen'}</span></div>
      <div class="row"><span>looking at <b>${s.kind}</b></span><span class="dim">${look}</span></div>
      <div class="row"><span>head</span><span class="dim">${s.head.toFixed(2)}</span></div>${bar(s.head)}
      <div class="row"><span>lids</span><span class="dim">drowsy ${s.drowsy.toFixed(2)}</span></div>${bar(s.lid)}
      <div class="row"><span>budget ${tokens}</span><span class="dim">ignored ${s.ignored}${s.watching ? ` · watching ${Math.ceil(s.watching / 1000)} s` : ''}</span></div>
      <div class="row"><span>delight</span><span class="dim">bubbles ${s.delight.bubbles}/3 · ${Object.entries(s.delight.keys).map(([k, n]) => (n > 1 ? `${k}×${n}` : k)).join(', ') || 'no gags yet'}</span></div>
      <div class="dim" style="margin-top:4px">habituation (next one is worth)</div>
      <div class="hab">${Object.keys(KINDS)
        .map((k) => `<span class="dim">${k}</span>${bar(s.hab[k])}`)
        .join('')}</div>
      <div class="dim">${s.stimuli.map((x) => `${x.key} ${x.score.toFixed(2)}`).join(' · ') || 'no stimuli'}</div>`;
  };
  setInterval(draw, 100);
  draw();

  const follow = () => {
    const L = brain.out.look;
    const on = brain.onScreen && L && 'x' in L;
    ring.style.opacity = on ? '1' : '0';
    if (on) ring.style.transform = `translate(${L.x}px, ${L.y}px)`;
    requestAnimationFrame(follow);
  };
  ring.style.left = ring.style.top = '0';
  follow();
}
