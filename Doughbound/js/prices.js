'use strict';
/* Prices: what things cost, sauces you make, gas and equipment. Opened from the till, the shopping list and Settings. */
views.prices = (tab) => {
  if (!priced()) return screen(heading('Prices', 'Hidden just now'), nothing('Prices are hidden', 'Untick "Hide prices and dollar figures" in Settings to see them again.', btn('Open Settings', settings, { ic: 'gear', cls: 'gold' }), 'gino'), 'cloth');
  const pages = { list: pricesPage, sauces: saucePage, gas: gasPage, compare: priceCompare }, t = pages[tab] ? tab : 'list', page = pages[t]();
  return screen(html`${heading('Prices', 'Everything in Australian dollars')}<nav class="steps" aria-label="Prices">${[['list', 'Price list', 'cart'], ['sauces', 'Made at home', 'dough'], ['gas', 'Gas and gear', 'fire'], ['compare', 'Which is cheaper?', 'compare']].map(([k, x, ic]) => html`<button type="button" class="${k === t ? 'on' : ''}"${on(() => show('prices', k))}>${icon(ic)}<b>${x}</b></button>`)}</nav>${page[0]}`, page[1], 'desk');
};
views.prices.title = 'Prices';
let priceQ = '', priceOnly = '';
function pricesPage() {
  const list = () => { const a = names().filter((k) => k !== 'Water' && k.toLowerCase().includes(priceQ.toLowerCase()) && (!priceOnly || priceKind(k) === priceOnly)); return html`<p class="tiny">${plural(a.length, 'item')}</p>${table(['Item', '>Pack', '>Price', '>Per 100 g', 'Price is', ''], a.map((k) => { const z = prod(k); return [html`<b>${k}</b>${facts(k).unknown ? html`<small>contents not set</small>` : ''}`, z[0] >= 1000 ? z[0] / 1000 + ' kg' : z[0] + ' g', cash(z[1]), cash(price(k, 100)), html`<span class="tag ${priceKind(k).replace(' ', '')}">${priceKind(k)}</span>`, btn('Edit', () => editProduct(k), { cls: 'mini', label: 'Edit ' + k })]; }))}`; };
  setTimeout(() => redraw('plist', list));
  const mine = names().filter((k) => priceKind(k) === 'yours').length;
  return [html`${slab(html`<p>Prices marked <b>estimate</b> are our guess for a Sydney supermarket. Type in what you really paid and every cost in the app follows.</p>${wells([['Yours', mine], ['Looked up', names().filter((k) => priceKind(k) === 'looked up').length]])}`)}<div class="stackrow">${btn('New ingredient', () => editProduct(''), { ic: 'plus', cls: 'gold' })}</div>${S.priceLog.length ? slab(html`<h3>Price changes</h3>${S.priceLog.slice(-8).reverse().map((l) => html`<p class="lineitem flat"><b>${l.k}</b><span>${cash(l.old[1])} for ${l.old[0]} g, now ${cash(l.z[1])} for ${l.z[0]} g<small>${dateText(l.date)}</small></span></p>`)}`) : ''}`,
    paper(html`<div class="fields two">${field('Find an item', 'pq', priceQ, { type: 'search', fn: (v) => { priceQ = v; redraw('plist', list); }, attrs: 'data-live="1"' })}${choose('Show', 'ponly', [['', 'Everything'], ['yours', 'My prices'], ['looked up', 'Looked up'], ['estimate', 'Estimates']], priceOnly, (v) => { priceOnly = v; redraw('plist', list); })}</div><div id="plist" data-sub></div>`)];
}
const FLAGS = [['p', 'Pork'], ['m', 'Other meat'], ['f', 'Fish'], ['s', 'Shellfish'], ['d', 'Dairy'], ['e', 'Egg'], ['n', 'Nuts, or may contain'], ['g', 'Gluten'], ['h', 'Spicy'], ['b', 'Honey or gelatine']];
function editProduct(k, name = '', then) {
  const old = k ? prod(k) : [100, 2, ...FALLBACK.slice(2)], f = facts(k), known = k && !f.unknown, set = new Set(known ? f.f.replace(/[u?]/g, '') : '');
  let told_ = !!known;
  sheet(k || 'New ingredient', () => html`${k ? '' : field('Name', 'pk', name, { type: 'text', attrs: 'data-first maxlength="80"', fn: (v) => (name = v) })}<div class="fields two">${field('Pack size', 'pg0', old[0], { unit: 'g', min: 0.01, hint: 'What you can use. Drained weight for jars.' })}${store.guest ? '' : field('Pack price', 'pp0', old[1], { unit: '$' })}</div>
    <h3>What is in it?</h3><p class="tiny">This decides whether a pizza counts as vegetarian, pork-free and so on. Read the label.</p><div class="ticks">${FLAGS.map(([c, t]) => tickbox(t, 'fl-' + c, set.has(c), (v) => { if (v) set.add(c); else set.delete(c); told_ = true; const e = $('#fl-none'); if (e) e.checked = !set.size; }))}${tickbox('None of these', 'fl-none', told_ && !set.size, (v) => { told_ = true; if (v) { set.clear(); for (const [c] of FLAGS) $('#fl-' + c).checked = false; } })}</div>
    <details><summary>Nutrition per 100 g</summary><div class="fields three">${NUTRIENTS.map((t, j) => field(t, 'n' + j, round(old[j + 2], 2)))}</div></details><div class="fields two">${field('Shop', 'pshop', old[10] || '', { type: 'text' })}${field('Link', 'plink', old[12] || '', { type: 'url' })}</div>
    <div class="row spread">${k && own(S.products, k) && own(PRODUCTS, k) ? btn('Back to ours', () => { delete S.products[k]; delete S.diet[k]; closeSheets(); touch(); }, { ic: 'undo' }) : html`<span></span>`}${btn('Save', () => {
      const key = k || name.trim();
      if (!key || ['__proto__', 'constructor', 'prototype'].includes(key)) return toast('Give it a name.');
      if (!k && names().some((x) => x.toLowerCase() === key.toLowerCase())) return toast('There is already one called ' + key + '.');
      const g = num('pg0'), link = val('plink');
      if (!(g > 0)) return toast('The pack size has to be more than zero.');
      if (link && !/^https?:\/\//.test(link)) return toast('A link starts with https://');
      const z = [g, store.guest ? old[1] : num('pp0'), ...NUTRIENTS.map((_, j) => num('n' + j)), val('pshop'), 'yours', link];
      if (k && (z[0] !== old[0] || z[1] !== old[1])) S.priceLog.push({ k, date: stamp(Date.now()), old: [...old, '', '', ''].slice(0, 13), z });
      S.products[key] = z;
      if (told_) S.diet[key] = [...set].join('') + (set.has('p') && !set.has('m') ? 'm' : '');
      save(); cue('saved');
      if (then) then(key); else { closeSheets(); refresh(); }
      toast(key + ' saved.');
    }, { cls: 'gold', ic: 'save' })}</div>`);
}
let cmpA = 'Fior di latte', cmpB = 'Mozzarella', cmpG = 80, cmpN = 6;
function priceCompare() {
  const out = () => { const row = [cmpA, cmpB].map((k) => { const need = cmpG * cmpN, packs = Math.max(1, Math.ceil(need / prod(k)[0])); return { k, need, packs, used: price(k, need), buy: packs * prod(k)[1] }; }), win = (key) => (Math.abs(row[0][key] - row[1][key]) < 0.005 ? '' : row[0][key] < row[1][key] ? row[0].k : row[1].k);
    return html`<div class="versus">${row.map((r) => html`<div class="${win('buy') === r.k ? 'win' : ''}"><h3>${r.k}</h3><b class="num">${cash(r.buy)}</b><p>${r.packs} × ${prod(r.k)[0]} g at the checkout</p><p>${cash(r.used)} of it used, ${cash(price(r.k, 100))} per 100 g</p></div>`)}</div><p class="bigline">${win('buy') ? win('buy') + ' saves ' + cash(Math.abs(row[0].buy - row[1].buy)) + ' at the checkout.' : 'They cost the same at the checkout.'}</p>${win('buy') !== win('used') && win('used') ? html`<p>By weight ${win('used')} is cheaper, so it wins if you will use the leftovers.</p>` : ''}`; };
  const set = (f) => (v) => { f(v); redraw('versus', out); };
  return ['', paper(html`<h2>Which is cheaper?</h2><div class="fields two">${choose('This', 'ca', names(), cmpA, set((v) => (cmpA = v)))}${choose('Or this', 'cb', names(), cmpB, set((v) => (cmpB = v)))}${field('Grams on each pizza', 'cg', cmpG, { fn: set((v) => (cmpG = clamp(v, 0, 5000))) })}${field('Pizzas', 'cn', cmpN, { fn: set((v) => (cmpN = clamp(v, 0, 500))) })}</div><div id="versus" data-sub>${out()}</div>`)];
}
let batch = null;
const loadBatch = (x) => ({ name: x[0], g: x[1], items: clone(x[2]), how: x[3] || '' });
function saucePage() {
  const bookOf = () => { const m = new Map(); for (const x of SAUCES.concat(S.sauces)) m.set(x[0], x); return [...m.values()]; }, book = bookOf();
  batch ??= loadBatch(book[0]);
  const b = batch, total = amount(b.items);
  return [html`<nav class="styles">${book.map((x) => html`<button type="button" class="${b.name === x[0] ? 'on' : ''}"${on(() => { batch = loadBatch(x); refresh(); })}><b>${x[0]}</b><small>${x[1]} g, ${cash(amount(x[2]))}</small></button>`)}<button type="button"${on(() => { batch = { name: '', g: 200, items: [], how: '' }; refresh(); $('#sn')?.focus(); })}><b>New one</b><small>Sauce, oil or spread</small></button></nav>`,
    paper(html`<div class="fields two">${field('Name', 'sn', b.name, { type: 'text', fn: (v) => (b.name = v) })}${field('How much it makes', 'sy', b.g, { unit: 'g', min: 1, hint: 'Weigh it when finished. Reduced sauces weigh less.', fn: (v) => { if (v) { b.g = clamp(v, 1, 1e5); redraw('scost', () => wells([['Batch', cash(amount(b.items))], ['Per 100 g', cash((amount(b.items) / b.g) * 100)]])); } } })}</div>${toppingRows(b.items, (a) => { b.items = a; refresh(); })}${btn('Add an ingredient', () => pickAny((k) => { b.items.push([k, 20]); refresh(); }), { ic: 'plus' })}<label class="field"><span class="lab">How to make it</span><textarea id="show" rows="3"${onInput((e) => (b.how = e.target.value))}>${b.how}</textarea></label><div id="scost" data-sub>${wells([['Batch', cash(total)], ['Per 100 g', cash((total / b.g) * 100)]])}</div>
      <p class="tiny">Saving makes it an ingredient, so pizzas use your real cost, nutrition and contents.</p><div class="row">${btn('Save as an ingredient', () => { const k = b.name.trim(); if (!k || !b.items.length || ['__proto__', 'constructor', 'prototype'].includes(k)) return toast('Give it a name and at least one ingredient.'); if (b.items.some((x) => x[0] === k)) return toast('It cannot contain itself.'); S.products[k] = [b.g, amount(b.items), ...nuts(b.items).map((x) => (x / b.g) * 100), 'Home', 'Made at home', '']; S.sauces = S.sauces.filter((x) => x[0] !== k).concat([[k, b.g, clone(b.items), b.how]]); delete S.diet[k]; touch(); cue('saved'); toast(k + ' is ready to use on pizzas.'); }, { ic: 'save', cls: 'gold big' })}${S.sauces.some((x) => x[0] === b.name) ? btn('Remove mine', () => { S.sauces = S.sauces.filter((x) => x[0] !== b.name); if (own(PRODUCTS, b.name)) delete S.products[b.name]; batch = null; touch(); }, { ic: 'bin' }) : ''}</div>`)];
}
function pickAny(use) {
  let q = '';
  const list = () => html`<div class="chips">${names().filter((k) => k.toLowerCase().includes(q.toLowerCase())).slice(0, 80).map((k) => html`<button type="button" class="chip"${on(() => { backSheet(); use(k); })}>${k}</button>`)}</div>`;
  sheet('Add an ingredient', () => html`${field('Find it', 'aq', q, { type: 'search', fn: (v) => { q = v; redraw('aqlist', list); }, attrs: 'data-first data-live="1"' })}<div id="aqlist" data-sub>${list()}</div>`);
}
function gasPage() {
  const used = doneNights().filter((n) => Number.isFinite(n.gas)), kg = sum(used.map((n) => n.gas)), pies = sum(used.map((n) => n.line.length)), gear = sum(S.gear.map((g) => g.cost));
  return [slab(wells([['Gas per kilo', cash(S.gas / S.kg)], ['A typical night', cash((0.264 * S.gas) / S.kg)], ['Gear', cash(gear)]])),
    html`<div class="twoup">${paper(html`<h2>Gas bottle</h2><div class="fields two">${field('Swap price', 'gp', S.gas, { unit: '$', fn: (v) => { if (v) { S.gas = clamp(v, 0, 1e4); save(); } } })}${field('Gas in it', 'gk', S.kg, { unit: 'kg', min: 0.1, fn: (v) => { if (v > 0) { S.kg = clamp(v, 0.1, 500); save(); } } })}</div><p>${kg ? html`You have burned about <b>${round(kg, 1)} kg</b> over ${plural(pies, 'pizza')}. A full bottle has room for roughly <b>${Math.max(0, Math.floor((S.kg / kg) * pies))}</b> pizzas at that rate.` : 'Weigh the bottle before and after a night to get a real figure.'}</p>`)}
    ${paper(html`<h2>Gear</h2><p class="tiny">Kept apart from the cost of a pizza.</p>${S.gear.map((g, j) => html`<div class="swap"><span>${g.name}</span><b class="num">${cash(g.cost)}</b>${iconBtn('x', 'Remove ' + g.name, () => { S.gear.splice(j, 1); touch(); toast(g.name + ' removed.', () => { S.gear.splice(j, 0, g); touch(); }); }, 'mini')}</div>`)}<div class="fields two">${field('Item', 'gn', '', { type: 'text' })}${field('Cost', 'gc', '', { unit: '$' })}</div>${btn('Add it', () => { if (!val('gn')) return toast('What is it called?'); S.gear.push({ name: val('gn'), cost: num('gc') }); touch(); for (const id of ['gn', 'gc']) $('#' + id).value = ''; }, { ic: 'plus' })}`)}</div>`];
}
