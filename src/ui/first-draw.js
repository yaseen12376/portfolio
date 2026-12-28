/**
 * Drawn once behind the curtain, so that nothing waits for it later.
 *
 * A browser draws CSS with small programs on the graphics card, and has the
 * driver build each one the first time something needs it: one for a blur of
 * this width, one for a gradient with that many colours, one for a picture
 * with round corners. Building takes 10 to 200 ms, and no new picture reaches
 * the screen meanwhile. Met on the way down the page, that was a stop in the
 * hero's first scroll, one before Contact and one at the credits.
 *
 * So one small sample of each is drawn while the opening curtain is up and
 * nothing moves. What counts is the kind of thing drawn, not its colour or
 * size, and the samples wear the page's own classes where they can, so that
 * they stay the same kind when a style changes. The browser keeps what it has
 * built: a returning visitor, who gets no curtain, doesn't need this.
 *
 * The samples lie under two covers of the curtain's own colour, each a hair
 * short of opaque: what is under a truly opaque layer isn't drawn at all. The
 * least a cover can be short of it is 1/255, and white then shows through by
 * one step of colour. The second cover takes a 255th of that step, which is
 * nothing: every pixel is the curtain's own (build/review/perf/curtain.mjs).
 *
 * To see what is built when: build/review/perf/pipes.mjs.
 */

/** Blurs, in the screen's own pixels: one from each range that has a program of its own. Copy that leaves on a blur passes through them all. */
const BLURS = [0.3, 0.5, 0.85, 1.7, 3, 3.9, 7];

/** A photo, as the halls are (WebP): colours and brightness come apart, and are put together as it is drawn. */
const PHOTO = 'data:image/webp;base64,UklGRl4AAABXRUJQVlA4IFIAAADwBACdASpgAGAAP83m8HK/t7KsIOgD8DmJZwDUUAJ76dOt+UVX21wj51i7cf+HsdAA/ubNUeqY+rMjRSSO2GvU4pvtunogDpK9BDvw3B/VgAAA';
const DISC = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='80' height='60'%3E%3Ccircle cx='30' cy='30' r='26' fill='%23fff8'/%3E%3C/svg%3E";
const DOT = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7';

/**
 * Three of each, as the blurred thing is read by another program when it
 * stands on whole pixels (steps of 4 px do at every usual screen scale), when
 * it stands between them, and when it is made of two layers.
 */
const soft = (n, i) => {
  const blur = `left:${40 + i * 56}px;filter:blur(${(n / devicePixelRatio).toFixed(3)}px)`;
  return `<p style="top:40px;${blur}">Aa</p><p style="top:80px;${blur};opacity:0.8;transform:translate(0,0.4px)">Aa</p><p style="top:120px;${blur};opacity:0.6;transform:translate(0,-7.37px)">Aa<b>Bb</b></p>`;
};

/** Off the pixel grid, as things are while they move; and turned in depth, as the sheets of About are. */
const OFF = 'transform:translate3d(0.37px,0.41px,0) scale(1.013)';
const TURNED = 'transform:perspective(900px) rotateY(20deg)';

/**
 * What the page does to its halls and to him, each in the way that needs a
 * program of its own. A layer with others in it is put together first. One that
 * hangs out of the window, gets smaller as it leaves, or lies partly under the
 * next section is read with care at its edge; a single picture is read straight.
 */
const TINTS = ['brightness(0.9)', 'brightness(0.9) saturate(0.9)'];
const TWO = 'Aa<b>Bb</b><b style="top:130px">Bb</b>';
const laid = () => `
  ${BLURS.map((n) => `<p class="fd-out" style="filter:blur(${(n / devicePixelRatio).toFixed(3)}px)">Aa</p>`).join('')}
  ${TINTS.map((tint) => [`fd-some" style="${TURNED};`, 'fd-some" style="', 'fd-out" style="', 'fd-less" style="'].map((how, i) => `<p class="${how}filter:${tint}">${i ? TWO : 'Aa'}</p>`).join('')).join('')}
  <p class="fd-less" style="opacity:0.6">${TWO}</p>
  <p class="fd-some" style="opacity:0.6;${OFF}">Aa</p>
  <p class="fd-some" style="border-radius:22px;background:#0e0a2057;backdrop-filter:blur(9px) saturate(1.25)">Aa</p>
  <div class="fd-some fd-round"><canvas width="200" height="140" style="${TURNED}"></canvas></div>`;

const reel = (state, style = '') => `<div class="reel" data-state="${state}" style="${style}"><img class="reel-still" src="${DOT}" alt="" /><span class="reel-btn"><span class="reel-go">Aa</span></span></div>`;

/** Laid over the page by the browser: built side by side, two dozen in the time of the slowest. The solid ones lie lowest, as nothing is drawn of what is wholly covered. */
const together = () => `
  ${TINTS.map((tint) => `<p class="fd-all" style="filter:${tint}">${TWO}</p>`).join('')}<i class="fd-ground"></i>
  <canvas class="fd-some" width="400" height="300" style="background:#123;${OFF}"></canvas>
  ${BLURS.map(soft).join('')}
  ${laid()}
  <i class="fd-faded" style="${OFF}">Aa</i>
  ${reel('still')}${reel('paused')}${reel('paused', OFF)}`;

/** The kinds of drawing the jars' shelf does into its pictures (shelf-layers.js): a blur, a melting edge, a shadow, a word. */
function shelfKinds() {
  const c = Object.assign(document.createElement('canvas'), { width: 300, height: 300 });
  const small = Object.assign(document.createElement('canvas'), { width: 300, height: 150 });
  c.style.cssText = 'width:60px;height:60px';
  const [g, q] = [c.getContext('2d'), small.getContext('2d')];
  const fade = (f, ...stops) => (stops.forEach((s, i) => f.addColorStop(i / (stops.length - 1), s)), f);
  const dot = Object.assign(document.createElement('canvas'), { width: 300, height: 300 });
  dot.getContext('2d').fillRect(40, 40, 200, 200);
  q.filter = 'blur(1.2px)';
  q.setTransform(1.25, 0, 0, -1.25, 0, 260.3);
  q.drawImage(dot, 0, 0, 240, 240);
  q.filter = 'none';
  q.setTransform(1, 0, 0, 1, 0, 0);
  q.globalCompositeOperation = 'destination-in';
  q.fillStyle = fade(q.createLinearGradient(0, 0, 0, 150), 'rgba(0,0,0,0.36)', 'rgba(0,0,0,0)');
  q.fillRect(0, 0, 300, 150);
  g.save();
  g.scale(1, 0.24);
  g.fillStyle = fade(g.createRadialGradient(150, 150, 40, 150, 150, 120), 'rgba(3,2,8,0.92)', 'rgba(3,2,8,0.5)', 'rgba(3,2,8,0)');
  g.fillRect(20, 20, 270, 270);
  g.restore();
  g.drawImage(small, 10.4, 60.7, 240, 120);
  g.font = '800 200px "Big Shoulders Display", sans-serif';
  g.fillStyle = fade(g.createLinearGradient(0, 80, 0, 260), '#f1ecff', '#d9d0f4', 'rgba(163,146,222,0.62)');
  g.globalAlpha = 0.5;
  g.fillText('Cg', 10.3, 250.6);
  return c;
}

/**
 * Painted into the page's own pictures. What one picture needs is built side
 * by side, one picture after the other: so these are few, and come one at a
 * time, for the counter to go on in between. Curves that need smoothing change
 * how all of their picture is made, and have one to themselves.
 */
const IN_TURN = [
  `<div class="fd-flat">
    <i class="fd-room"></i>
    <div class="fd-clip"><img src="${DOT}" alt="" /></div>
    <div class="fd-clip"><b>Aa</b></div>
    <div class="fd-clip"><img src="${DISC}" alt="" decoding="sync" style="inset:4px auto auto 4px;width:40px;height:30px" /></div>
    <div class="fd-clip"><img src="${PHOTO}" alt="" decoding="sync" style="opacity:1;border-radius:0" /></div>
    <img class="fd-faded" src="${DOT}" alt="" width="20" height="20" />
    <img src="${PHOTO}" alt="" width="60" height="40" decoding="sync" />
    <i class="fd-box" style="background:radial-gradient(#fff4,#fff2 50%,#fff0)"></i>
    <i class="fd-box" style="background:#2228;box-shadow:inset 0 0 6px #fff4,0 26px 54px #000a"></i>
    <i class="fd-box" style="height:2px;border-radius:0;background:#e9e2ff;box-shadow:0 0 0 1.5px #a78bfa40,0 0 22px 3px #a78bfa80"></i>
    <b style="font-size:40px;text-shadow:0 2px 120px #000c">Aa</b>
  </div>`,
  '<div class="fd-flat"><i class="fd-box fd-card"></i></div>', // one of Experience's cards
  `<div class="fd-flat">${['200px;height:110px;box-shadow:0 6px 18px', '130px;height:90px;box-shadow:0 3px 9px'].map((size) => `<i class="fd-box" style="background:#222;width:${size} #000"></i>`).join('')}</div>`,
  `<svg width="30" height="30" viewBox="0 0 24 24"><path fill="#fff6" d="M12 0C5 0 0 5 0 12c0 5 3 10 8 11 1 0 1 0 1-1v-3c-4 1-4-1-4-1l5-9zM14 3l6 9-8 4z" /><path fill="none" stroke="#fff8" stroke-width="1.5" d="M4 12c4-9 12-9 16 0" /></svg><textarea tabindex="-1"></textarea>`, // an icon; the corner by which Contact's message is resized
  ['', 'is-small'].map((k, i) => `<div class="is-layered"><span class="hl-word ${k}" style="visibility:visible;opacity:0.5;font-size:${[230, 88][i]}px;transform:matrix3d(0.98,0.01,0,0.00012,0.02,0.99,0,0.00004,0,0,1,0,${[-20, 6][i]}.3,${[-90, -40][i]}.4,0,1)">Compu\nbg.</span></div>`).join(''), // the Hero's words, which stand in the room
  '<div class="tk-lens" style="--tk-u:36px"><b></b><div class="tk-glass"></div></div>', // the reading glass of the Toolkit
  shelfKinds,
];

/** Resolves when all of it has been drawn, or was not needed. */
export function firstDraw(curtain) {
  // A phone's page has few of these, and its graphics chip more to do for each.
  if (!matchMedia('(min-width: 900px)').matches) return Promise.resolve();
  const sheet = document.createElement('div');
  sheet.className = 'first-draw';
  sheet.inert = true;
  sheet.innerHTML = `${together()}<div class="fd-cover"></div><div class="fd-cover"></div>`;
  sheet.querySelectorAll('canvas').forEach((c, i) => c.getContext('2d', { willReadFrequently: !i }).fillRect(20, 20, 90, 70));
  const cover = sheet.querySelector('.fd-cover');
  return new Promise((resolve) => {
    let n = -2;
    const next = () => {
      // Two pictures more: the last sample is on its way to the screen for that long.
      if (n >= IN_TURN.length + 2 || !curtain.isConnected) return resolve();
      // The name first, on a picture of its own: it doesn't wait for any of this.
      if (n === -1) curtain.prepend(sheet);
      if (n === 3) sheet.classList.add('is-less');
      if (n >= 0 && n < IN_TURN.length) {
        const drawn = typeof IN_TURN[n] === 'function' ? IN_TURN[n]() : IN_TURN[n];
        cover.insertAdjacentHTML('beforebegin', `<div class="fd-turn" style="left:${40 + n * 110}px">${typeof drawn === 'string' ? drawn : ''}</div>`);
        if (typeof drawn !== 'string') cover.previousElementSibling.append(drawn);
      }
      n++;
      requestAnimationFrame(next);
    };
    requestAnimationFrame(next);
  });
}
