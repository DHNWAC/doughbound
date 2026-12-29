'use strict';
/* The kitchen. js/world.js draws the living room on a canvas; the things you can click, the clock, the chalkboard and your
   pizzas in frames are laid over it here. */
const SPOTS = {
  quick_bake: ['Deal me a pizza', 'Not sure? Let chance pick', () => dealMe()], pizza_nights: ['Pizza nights', 'Pick, shop, make dough, remember', () => show('nights')],
  dough_lab: ['Dough lab', 'Weigh and time your dough', () => show('lab')], pizza_maker: ['Pizza maker', 'Build your own', () => show('maker')],
  collection: ['Collection', 'Every pizza card', () => show('collection')], ledger: ['Prices', 'What it all costs', () => show('prices')],
};
const shownSpot = (k) => k !== 'ledger' || priced();
const RW = typeof WORLD === 'undefined' ? 2520 : WORLD.view.rw, RH = typeof WORLD === 'undefined' ? 1400 : WORLD.view.rh;
/* Lays a flat W by H panel onto a leaning rectangle in the picture. */
const lean = ([tl, tr, , bl], W, H) => `matrix(${[(tr[0] - tl[0]) * RW / W, (tr[1] - tl[1]) * RH / W, (bl[0] - tl[0]) * RW / H, (bl[1] - tl[1]) * RH / H, tl[0] * RW, tl[1] * RH].map((x) => round(x, 4)).join(' ')})`;
const showRadio = () => {}; /* the radio shows it is on by the notes that rise from it (js/world.js) */
function boardLines(step) {
  if (!step) return ['Oven is free', 'Plan a night?'];
  if (step.old) return [step.n.name, 'How did it go?'];
  return [step.stage.key === 'bake' ? 'First pizza' : step.stage.title, dayText(step.stage.at), clockText(step.stage.at)];
}
const fit = (t, n) => (t.length > n ? t.slice(0, n - 1).trimEnd() + '…' : t);
function roomArt() {
  const R = WORLD, step = nextStep(), lines = boardLines(step), W = 290, H = 180;
  const shots = doneNights().flatMap((n) => n.line.filter((l) => l.photo).map((l) => ({ photo: l.photo }))).slice(0, 3);
  const walls = shots.concat([...S.favs.map(by).filter(Boolean), ...all().filter((p) => rating(p) >= 8), ...['margherita', 'eggplant', 'prawn', ...MENU.slice(0, 12).map((p) => p.id)].map(by).filter(Boolean)].filter((p, j, a) => a.indexOf(p) === j).map((p) => ({ p })));
  return html`<canvas id="world" aria-hidden="true"></canvas><svg id="room" viewBox="0 0 ${RW} ${RH}" role="img" aria-label="Your pizza kitchen">
    <g class="chalk" transform="${lean(R.chalkboard, W, H)}">${lines.map((t, j) => html`<text x="${W / 2}" y="${H / 2 + 9 + (j - (lines.length - 1) / 2) * 49}" text-anchor="middle" font-size="${j ? 38 : 48 - Math.max(0, fit(t, 22).length - 11) * 2.1}">${fit(t, 22)}</text>`)}</g>
    ${R.frames.map((f, j) => { const x = walls[j % walls.length]; if (!x) return ''; const w = Math.hypot((f[1][0] - f[0][0]) * RW, (f[1][1] - f[0][1]) * RH), h = (f[3][1] - f[0][1]) * RH, k = Math.min(w, h);
      return html`<g transform="${lean(f, w, h)}"><rect width="${w}" height="${h}" class="wallcard ${x.p ? 'base-' + baseOf(x.p) : ''}"/>${x.photo ? html`<image href="${x.photo}" width="${w}" height="${h}" preserveAspectRatio="xMidYMid slice"/>` : pieImage(x.p, (w - k * 0.88) / 2, (h - k * 0.88) / 2, k * 0.88)}</g>`; })}
    <g id="hands"></g>
    <polygon class="hit" points="${R.chalkboard.map(([x, y]) => x * RW + ',' + y * RH).join(' ')}"${on(() => (step ? show('nights', step.n.id, step.old ? 'remember' : stepFor(step)) : startNight()))}><title>${step ? 'Open ' + step.n.name : 'Plan a pizza night'}</title></polygon>
    ${['ledger', 'collection', 'pizza_maker', 'quick_bake', 'dough_lab', 'pizza_nights'].filter(shownSpot).map((k) => html`<polygon class="hit" data-spot="${k}" points="${R.spots[k].outline.map(([x, y]) => round(x * RW) + ',' + round(y * RH)).join(' ')}"${on(() => enter(k))}/>`)}
    ${R.radioBox ? html`<rect class="hit" x="${R.radioBox[0] * RW}" y="${R.radioBox[1] * RH}" width="${(R.radioBox[2] - R.radioBox[0]) * RW}" height="${(R.radioBox[3] - R.radioBox[1]) * RH}"${on(() => { Dj()?.toggleMute(); })}><title>Radio</title></rect>` : ''}
    ${R.bellBox ? html`<rect class="hit" x="${R.bellBox[0] * RW}" y="${R.bellBox[1] * RH}" width="${(R.bellBox[2] - R.bellBox[0]) * RW}" height="${(R.bellBox[3] - R.bellBox[1]) * RH}"${on(() => cue('bell'))}><title>Ding</title></rect>` : ''}
  </svg>${Object.entries(SPOTS).filter(([k]) => shownSpot(k)).map(([k, [t, sub]]) => html`<button type="button" class="sign" data-spot="${k}" style="left:${round(R.spots[k].label[0] * 100, 2)}%;top:${round(R.spots[k].label[1] * 100, 2)}%"${on(() => enter(k))}><b>${t}</b><small>${sub}</small></button>`)}`;
}
/* Leaning into the object you picked, then the page opens. */
let entering = false;
function enter(k) {
  const el = $('.roomart'), c = WORLD.spots[k].centre, go = SPOTS[k][2];
  if (entering) return;
  if (k === 'quick_bake') return go(); // a pop-up over the kitchen, so there is nowhere to lean into
  if (S.calm || !el || matchMedia('(prefers-reduced-motion: reduce)').matches) return go();
  entering = true;
  cue('door');
  el.style.transformOrigin = c[0] * 100 + '% ' + c[1] * 100 + '%';
  el.classList.add('entering');
  setTimeout(() => { entering = false; go(); }, 420);
}
function tellHands() {
  const g = $('#hands');
  if (!g) return;
  const { centre: c, twelve: t, three: h } = WORLD.clock, d = new Date(), m = d.getMinutes() / 60, hr = ((d.getHours() % 12) + m) / 12;
  const at = (turn, len) => { const s = Math.sin(turn * 6.28319) * len, k = Math.cos(turn * 6.28319) * len; return [round((c[0] + s * (h[0] - c[0]) + k * (t[0] - c[0])) * RW), round((c[1] + s * (h[1] - c[1]) + k * (t[1] - c[1])) * RH)]; };
  const hand = (turn, len, w) => { const a = at(turn, len), b = at(turn, -0.12); return `<line x1="${b[0]}" y1="${b[1]}" x2="${a[0]}" y2="${a[1]}" stroke-width="${w}"/>`; };
  g.innerHTML = hand(hr, 0.5, 10) + hand(m, 0.78, 6) + `<circle cx="${c[0] * RW}" cy="${c[1] * RH}" r="7"/>`;
}
views.home = () => html`<div class="home"><h1 class="sr">Your pizza kitchen</h1><div class="roomart">${World ? roomArt() : html`<div class="noroom">${Object.entries(SPOTS).filter(([k]) => shownSpot(k)).map(([, [t, sub, open]]) => btn(t, open, { cls: 'big', label: sub }))}</div>`}</div></div>`;
views.home.title = 'Doughbound';
let handTimer;
views.home.after = () => {
  if (!World) return;
  tellHands();
  World.mount($('#world'));
  clearInterval(handTimer);
  handTimer = setInterval(tellHands, 15000);
  const box = $('.roomart');
  const light = (k) => { World.light(k); for (const el of $$('.sign', box)) el.classList.toggle('on', el.dataset.spot === k); };
  let was = '';
  const over = (e) => { const k = e.target.closest?.('[data-spot]')?.dataset.spot || ''; if (k !== was) { was = k; light(k); } };
  box.addEventListener('pointerover', over);
  box.addEventListener('focusin', over);
  box.addEventListener('pointerleave', () => { was = ''; light(''); });
  /* Gino, the neighbour at the window, the pizza and the cat answer a click before whatever is behind them */
  const who = (e) => { const r = box.getBoundingClientRect(); return [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]; };
  box.addEventListener('pointermove', (e) => { box.classList.toggle('pointing', !!World.over(...who(e)) && !e.target.closest('.sign')); });
  box.addEventListener('click', (e) => {
    const k = !e.target.closest('.sign') && World.hit(...who(e));
    if (k) { e.preventDefault(); e.stopPropagation(); World.poke(k); }
  }, true);
};
