'use strict';
/* Pizza pictures. Best first: a finished clay render, then one assembled here from clay pieces, then a drawing.
   ART (js/art.js) lists what exists, so the app never goes looking for files that are not there. */
const slug = (x) => String(x).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const rendered = new Set(ART.pizzas || []), pictures = new Map(), waiting = new Map();
/* The one-file and preview builds carry their pictures inside a script instead of beside the page. */
const photoOf = (id) => window.PACKED?.[id] || 'art/pizzas/' + id + '.webp';
const mascot = (pose = 'gino', cls = '') => { const src = ART.poses?.[pose] || ART.poses?.gino; return src ? html`<img class="gino ${cls}" src="${src}" alt="" draggable="false">` : ''; };
const look = (p) => ing(p).join('|') + '#' + p.id;
const pie = (p, cls = '') => {
  const ready = rendered.has(p.id) && !p.changed ? photoOf(p.id) : pictures.get(look(p));
  if (!ready) waiting.set(look(p), p);
  return html`<img class="pie ${cls}" alt="" draggable="false" ${ready ? html`src="${ready}"` : html`data-pie="${look(p)}"`} loading="lazy" decoding="async">`;
};
const pieWatch = new IntersectionObserver((list) => { for (const x of list) if (x.isIntersecting) { pieWatch.unobserve(x.target); queuePie(x.target); } }, { rootMargin: '400px' });
function fillPies(root) { for (const el of $$('[data-pie]', root)) pieWatch.observe(el); }
const pieQueue = [];
let pieBusy = false;
function queuePie(el) { pieQueue.push(el); if (!pieBusy) nextPie(); }
async function nextPie() {
  pieBusy = true;
  while (pieQueue.length) {
    const t = performance.now();
    while (pieQueue.length && performance.now() - t < 12) {
      const el = pieQueue.shift(), k = el.dataset.pie, p = waiting.get(k);
      if (!el.isConnected || !p) continue;
      let src = pictures.get(k);
      if (!src) { src = await makePie(p); pictures.set(k, src); if (pictures.size > 900) pictures.delete(pictures.keys().next().value); }
      if (el instanceof SVGElement) el.setAttribute('href', src); else el.src = src;
      el.removeAttribute('data-pie');
    }
    await new Promise(requestAnimationFrame);
  }
  pieBusy = false;
}
const seeded = (text) => { let s = [...text].reduce((x, y) => (Math.imul(x, 31) + y.charCodeAt(0)) >>> 0, 7); return () => (s = (Math.imul(1664525, s) + 1013904223) >>> 0) / 4294967296; };
async function makePie(p, size = p.id === 'draft' ? 677 : 512) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  await (ART.pieces ? assemble(p, c) : sketch(p, c));
  return c.toDataURL('image/webp', 0.9);
}
/* Puts a pizza together from the clay kit: crust, melted cheese, then every topping, low things first.
   The kit is one big script, fetched the first time something needs it. Its pictures are data, because a page opened
   from disk may not copy pixels out of picture files. */
let kitReady;
const getKit = () => (kitReady ??= window.PIECES_READY ? Promise.resolve(PIECES) : new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'js/pieces.js'; s.onload = () => ok(PIECES); s.onerror = () => no(new Error('no kit')); document.head.append(s); }));
const stamps = new Map();
const stampOf = (files, name) => { const k = String(name).replace(/\.\w+$/, ''); if (!stamps.has(k)) stamps.set(k, !files[k] ? null : new Promise((ok) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = files[k]; })); return stamps.get(k); };
const FORMS = ['classic', 'classic', 'rustic', 'bubbled', 'canotto', 'thin', 'lopsided'], MEATY = ['pepperoni', 'salami', 'chorizo', 'ham', 'bacon', 'chicken', 'beef'];
const SPREADS = { ranch: 'white', garlic: 'white', aioli: 'white', buffalo: 'pumpkin', satay: 'pumpkin', tandoori: 'vodka', peri: 'vodka' };
/* step, if given, is called each time something has gone on, so the kitchen can build the pizza in front of you */
async function assemble(p, canvas, step) {
  let box;
  try { box = await getKit(); } catch { return sketch(p, canvas); }
  const { kit, files } = box, own_ = p.id === 'draft', r = seeded(own_ ? 'draft' : p.id + ing(p).join()), U = kit.px_per_unit, C = kit.centre;
  const E = ing(p).map((k) => kit.ingredients[k] || (facts(k).batch || !own(FOODS, k) ? { type: 'none' } : null));
  const wish = own_ || S.recipes.includes(p) ? 'classic' : /detroit|sicilian|pan/i.test(p.style) ? 'pan' : FORMS[Math.floor(r() * FORMS.length)];
  /* the biggest sauce is spread and the rest are drizzled; with no spreading sauce, ranch, garlic, buffalo and friends take its place */
  const grams_ = (e) => p.ingredients[E.indexOf(e)]?.[1] || 0, most = (list) => list.sort((x, y) => grams_(y) - grams_(x))[0];
  const main = most(E.filter((e) => e?.type === 'base')) || most(E.filter((e) => SPREADS[e?.drizzle])), sauce = main?.base || SPREADS[main?.drizzle] || 'oil';
  const keys = [...new Set(E.flatMap((e) => (e?.type === 'piece' ? e.pieces : [])))], tone = E.find((e) => e?.type === 'cheese')?.tone;
  const grated = tone && (tone === 'ched' || (tone !== 'fior' && (wish === 'thin' || wish === 'pan' || keys.some((k) => MEATY.includes(k))))), shredOf = (f) => grated && (kit.shreds[f]?.[tone] || kit.shreds[f]?.mozz);
  const shapes = [wish, 'classic', ...Object.keys(kit.crusts)].filter((f) => kit.crusts[f]?.files[sauce]), form = shapes.find((f) => !grated || shredOf(f)) || shapes[0];
  /* a kit that lacks one of these toppings would show a different pizza, so draw it instead */
  if (!form || E.includes(null) || keys.some((k) => !kit.pieces[k])) return sketch(p, canvas);
  const shred = shredOf(form), puddle = tone && (kit.puddles[tone] || kit.puddles.mozz || kit.puddles.fior);
  if (tone && !shred && !puddle) return sketch(p, canvas);
  const inside = kit.crusts[form].inside, rim = (a) => { const q = ((a / 6.283185) * 72 + 72) % 72, j = Math.floor(q); return inside[j] + (inside[(j + 1) % 72] - inside[j]) * (q - j); };
  const g = canvas.getContext('2d'), trim = kit.canvas * 0.06, k = canvas.width / (kit.canvas - trim * 2), stem = (f) => f.replace(/\.\w+$/, '');
  g.imageSmoothingQuality = 'high';
  g.setTransform(k, 0, 0, k, -trim * k, -trim * k);
  const whole = async (f) => { const i = f && (await stampOf(files, stem(f))); if (i) g.drawImage(i, 0, 0); };
  await whole(kit.crusts[form].files[sauce]);
  const named = (test, or) => p.ingredients[E.findIndex(test)]?.[0] || or, did = (name) => step?.(name, form);
  did(named((e) => e && e === main, 'Olive oil'));
  g.globalCompositeOperation = 'source-atop';
  const taken = [];
  const lay = async (set, n, s, reach, fac, small, dark = 0.45) => {
    const mine = [];
    for (let j = 0; j < n; j++) {
      let best, top = -1e9;
      for (let t = 0; t < 60; t++) {
        const a = r() * 6.283185, m = Math.sqrt(r()) * reach * (rim(a) - 0.6 * s), x = m * Math.cos(a), y = m * Math.sin(a);
        let d = 0.35, e = 0.35;
        for (const o of mine) d = Math.min(d, Math.hypot(x - o[0], y - o[1]) - 2 * s * fac);
        for (const o of taken) e = Math.min(e, Math.hypot(x - o[0], y - o[1]) - (s + o[2]) * (small ? 0.55 : 0.85));
        const v = Math.min(d, 0) * 6 + Math.min(e, 0) * 4 + 0.15 * d + (r() + r() - 1) * 0.06;
        if (v > top) { top = v; best = [x, y, s]; }
      }
      mine.push(best);
    }
    g.shadowColor = `rgba(52,18,8,${dark})`; g.shadowBlur = 6 * k; g.shadowOffsetX = 3 * k; g.shadowOffsetY = 4 * k;
    for (const [x, y] of mine) { const f = set[Math.floor(r() * set.length)], i = await stampOf(files, stem(f.file)); if (i) g.drawImage(i, Math.round(C.x + x * U - f.x), Math.round(C.y - y * U * kit.y_squash - f.y)); }
    g.shadowColor = 'transparent';
    return mine;
  };
  const list = keys.map((key) => ({ key, ...kit.pieces[key] })).sort((a, b) => a.layer - b.layer), big = list.filter((x) => !x.small).length, crowd = kit.crowd[big] ?? kit.crowd['6+'], pour = (d) => whole(d && (form === 'pan' ? d.pan : d.round));
  /* more grams, more pieces */
  const share = (key) => { const x = p.ingredients.find(([n]) => kit.ingredients[n]?.pieces?.includes(key)); return x ? clamp(Math.sqrt(x[1] / usual(x[0])), 0.5, 1.5) : 1; };
  if (shred) await whole(shred.file || shred); else if (puddle) await lay(puddle.files, big ? puddle.count : puddle.count_alone, puddle.spacing, puddle.reach, 1.1, false, 0.3);
  if (tone) did(named((e) => e?.type === 'cheese', 'Cheese'));
  let oiled = false;
  for (const x of list) {
    if (x.small && !oiled && sauce !== 'oil') { oiled = true; await pour(kit.drizzles.olive_oil); }
    const n = x.small ? Math.max(3, Math.round((x.key === 'basil' && big ? 5 : x.count * (list.length <= 2 ? 1.2 : 1)) * share(x.key))) : Math.max(1, Math.round(x.count * crowd * share(x.key)));
    taken.push(...(await lay(x.files, n, x.spacing, x.reach, x.spacing_factor, x.small)));
    did(named((e) => e?.pieces?.includes(x.key), x.key));
  }
  for (const e of E) { const d = e === main ? '' : e?.type === 'drizzle' ? e.drizzle : e?.type === 'base' && e.base !== sauce ? e.second_sauce_drizzle : ''; if (d && !(d === 'olive_oil' && oiled)) { await pour(kit.drizzles[d]); did(named((x) => x === e, d)); } }
  g.globalCompositeOperation = 'source-over';
}
/* The stand-in drawing, used only until clay pieces are present. */
function sketch(p, canvas) {
  const r = seeded(p.id), g = canvas.getContext('2d'), k = canvas.width / 420;
  g.save(); g.scale(k, k); g.translate(210, 210); g.scale(1, 0.92);
  const dot = (x, y, w, h, col, a = 0) => { g.fillStyle = col; g.beginPath(); g.ellipse(x, y, w, h, a, 0, 6.29); g.fill(); };
  const blob = (x, y, w, h, col) => { g.fillStyle = col; g.beginPath(); for (let j = 0; j < 40; j++) { const a = j * 0.157, l = 0.94 + r() * 0.1; g.lineTo(x + w * l * Math.cos(a), y + h * l * Math.sin(a)); } g.closePath(); g.fill(); };
  const under = { tomato: '#c63920', vodka: '#dd6f45', bbq: '#7d3418', pesto: '#7f9440', white: '#ecd9a8', spice: '#d9602a', sweet: '#8a5230', pumpkin: '#dd8b34', oil: '#dfae5c' }[baseOf(p)];
  blob(0, 10, 198, 198, '#8e401d'); blob(0, 0, 198, 198, '#e09a42'); blob(-2, -3, 186, 186, '#ffca70'); blob(0, 0, 162, 162, under);
  for (let j = 0; j < 120; j++) { const a = r() * 6.28, d = 157 + r() * 34; dot(Math.cos(a) * d, Math.sin(a) * d, 1 + r() ** 3 * 10, 1 + r() * 4, ['#652a16', '#b25118', '#f8db8d', '#a15624'][j % 4], a + 1.57); }
  for (const [t] of method(p).before.concat(method(p).after)) {
    const f = facts(t);
    if (f.s === 'base' || /salt|oregano/i.test(t)) continue;
    const cheese = f.a === 'Cheese', leaf = f.a === 'Herbs' || /rocket|spinach|kale/i.test(t), prawn = /prawn/i.test(t);
    const col = cheese ? '#fff2bd' : leaf ? '#36863c' : prawn ? '#fe9771' : /olive|truffle/i.test(t) ? '#413027' : /onion/i.test(t) ? '#cb6992' : /mushroom|sausage|beef|chicken|lamb/i.test(t) ? '#a4643b' : /tomato|salami|pepperoni|nduja|chilli|capsicum|chorizo/i.test(t) ? '#c5301a' : f.a === 'Deli' ? '#ed9180' : /pumpkin|potato|corn|lemon|pineapple/i.test(t) ? '#ffb839' : '#d9c07a';
    for (let j = 0, n = cheese ? 11 : 8; j < n; j++) {
      const a = 2.4 * j + r() * 0.4 + t.length, d = Math.sqrt((j + r()) / n) * 137;
      g.save(); g.translate(Math.cos(a) * d, Math.sin(a) * d); g.rotate(r() * 6.28); g.shadowColor = '#501e1499'; g.shadowOffsetY = 3; g.shadowBlur = 4;
      if (prawn) { g.lineWidth = 17; g.strokeStyle = col; g.beginPath(); g.arc(0, 0, 17, 0, 4.6); g.stroke(); }
      else if (/eggplant/i.test(t)) { dot(0, 0, 26, 18, '#542843'); dot(0, 0, 22, 14, '#d7ab67'); }
      else if (/capsicum|onion|chilli/i.test(t)) { g.lineWidth = 6; g.strokeStyle = col; g.beginPath(); g.arc(0, 0, 16, 0, 3.8); g.stroke(); }
      else if (leaf) dot(0, 0, 22, 10, col);
      else if (cheese) blob(0, 0, 27 + r() * 13, 24 + r() * 8, col);
      else { const z = /salami|pepperoni|potato/i.test(t) ? 21 : 9 + r() * 9; dot(0, 0, z, z * (0.6 + r() * 0.4), col); }
      g.restore();
    }
  }
  g.restore();
}
/* The same picture inside a drawing, for the frames on the wall. */
const pieImage = (p, x, y, size) => {
  const ready = rendered.has(p.id) && !p.changed ? photoOf(p.id) : pictures.get(look(p));
  if (!ready) waiting.set(look(p), p);
  return html`<image x="${x}" y="${y}" width="${size}" height="${size}" ${ready ? html`href="${ready}"` : html`data-pie="${look(p)}"`}/>`;
};
