'use strict';
/* Build a pizza, or find out what your fridge can already make. */
const USUAL = {};
for (const p of MENU) for (const [k, g] of p.ingredients) (USUAL[k] ??= []).push(g);
const usual = (k) => { const a = USUAL[k]; if (!a) return 30; a.sort((x, y) => x - y); return a[a.length >> 1]; };
const AISLES = ['Sauces', 'Cheese', 'Vegetables', 'Deli', 'Meat', 'Seafood', 'Herbs', 'Fruit', 'Nuts', 'Pantry', 'Dairy'];
const emptyDraft = () => ({ id: 'draft', name: '', shop: 'My kitchen', city: '', style: 'Personal', url: '', kind: '', notes: '', finish: '', ingredients: [['Tomato sauce', 65], ['Fior di latte', 80]] });
let draft = emptyDraft(), editing = '', drawer = 'Cheese', have = [], matchMode = 'near';

/* Weights with sliders. Used here and for changes on a pizza night. */
function toppingRows(items, changed) {
  return html`<ul class="toppings">${items.map(([k, g], j) => { const top = Math.max(60, usual(k) * 2.5); return html`<li${ctx(() => [['Take off ' + k, () => changed(clone(items).filter((_, i) => i !== j)), 'x', 'red']])}><span>${k}</span><input type="range" min="1" max="${round(top, 0)}" step="1" value="${Math.min(top, g)}" aria-label="Weight of ${k}"${onChange((e) => { const a = clone(items); a[j][1] = Number(e.target.value); changed(a); })}><label class="grams"><input id="g${j}" type="number" min="0.1" step="any" value="${round(g, 1)}" aria-label="Grams of ${k}"${onChange((e) => { const v = clamp(e.target.value, 0, 5000), a = clone(items); if (v > 0) a[j][1] = v; else a.splice(j, 1); changed(a); })}><i>g</i></label>${iconBtn('x', 'Take off ' + k, () => { const a = clone(items); a.splice(j, 1); cue('takeoff'); changed(a); }, 'mini')}</li>`; })}${items.length ? '' : html`<li class="none">Nothing on it yet.</li>`}</ul>`;
}
function pickTopping(use) {
  let q = '';
  const list = () => { const a = toppingNames().filter((k) => k.toLowerCase().includes(q.toLowerCase())); return html`${AISLES.concat('My kitchen').map((s) => { const x = a.filter((k) => facts(k).a === s); return x.length ? html`<h3>${s}</h3><div class="chips">${x.map((k) => html`<button type="button" class="chip"${on(() => { backSheet(); cue('place'); use(k); })}>${k}</button>`)}</div>` : ''; })}${q && !a.length ? html`<p>Not in the book yet.</p>${btn('Add ' + q, () => editProduct('', q, (k) => { backSheet(); use(k); }), { ic: 'plus' })}` : ''}`; };
  sheet('Add a topping', () => html`${field('Find it', 'tq', q, { type: 'search', fn: (v) => { q = v; redraw('tlist', list); }, attrs: 'data-first data-live="1"' })}<div id="tlist" data-sub>${list()}</div>`);
}
function editPizza(p, same = false) {
  draft = { ...clone(p), id: 'draft' };
  delete draft.changed;
  if (!same) { draft.name = S.recipes.includes(p) ? p.name + ' 2' : 'My ' + p.name; draft.notes = p.shop && p.shop !== 'My kitchen' ? 'Started from ' + p.name + ' by ' + p.shop + '.' : p.notes; draft.shop = 'My kitchen'; draft.url = ''; draft.kind = ''; draft.city = ''; }
  editing = same ? p.id : '';
  show('maker', 'create');
}
function deletePizza(p) {
  const j = S.recipes.indexOf(p), open = S.nights.filter((n) => !n.done && n.line.some((l) => l.id === p.id));
  for (const n of open) for (const l of n.line) if (l.id === p.id) l.name = p.name;
  S.recipes = S.recipes.filter((x) => x !== p);
  closeSheets();
  touch();
  toast(p.name + ' deleted.' + (open.length ? ' It is still on ' + open[0].name + ', so check that menu.' : ''), () => { S.recipes.splice(j, 0, p); touch(); });
}
function savePizza() {
  draft.name = draft.name.trim();
  if (!draft.name) { $('#pname')?.focus(); return toast('Give it a name first.'); }
  if (!draft.ingredients.length) return toast('Put something on it first.');
  const p = { ...clone(draft), id: editing || uid(), finish: draft.ingredients.map((x) => x[0]).filter((k) => isAfter(draft, k)).join(', ') };
  if (editing) S.recipes = S.recipes.map((x) => (x.id === editing ? p : x)); else S.recipes.unshift(p);
  draft = emptyDraft(); editing = '';
  save(); cue('saved');
  refresh();
  detail(p);
  toast(p.name + ' is in your collection.');
}
views.maker = (tab) => (tab === 'fridge' ? fridge() : tab === 'pairs' ? pairings() : create());
views.maker.title = 'Pizza Maker';
const makerHead = (tab, sub) => html`${heading('Pizza Maker', sub)}<nav class="steps" aria-label="Pizza Maker">${[['create', 'Make one', 'pizza'], ['fridge', 'What can I make?', 'search'], ['pairs', 'What goes with it?', 'heart']].map(([k, t, ic]) => html`<button type="button" class="${k === tab ? 'on' : ''}"${on(() => show('maker', k))}>${icon(ic)}<b>${t}</b></button>`)}</nav>`;
function create() {
  const p = draft, set = (items) => { draft.ingredients = items; refresh(); }, add = (k) => { const had = draft.ingredients.find((x) => x[0] === k); cue(had ? 'takeoff' : 'place'); if (had) set(draft.ingredients.filter((x) => x !== had)); else set([...draft.ingredients, [k, usual(k)]]); }, m = method(p), z = nuts(parts(p)), like = all().filter((x) => x.id !== editing && x.ingredients.length).map((x) => [x, alike(p, x)]).sort((a, b) => b[1] - a[1])[0], shelf = toppingNames().filter((k) => facts(k).a === drawer);
  return screen(html`${makerHead('create', editing ? 'Editing one of yours' : 'Your own creation')}${slab(html`${field('Name', 'pname', p.name, { type: 'text', attrs: 'placeholder="Name your pizza" maxlength="80"', fn: (v) => (draft.name = v) })}${dietLine(p)}${wells([priced() && ['Costs', cash(cost(p))], ['Energy', round(z[0], 0) + ' kcal'], ['On the base', round(sum(p.ingredients.map((x) => x[1])), 0) + ' g', m.load > 235 ? 'bad' : '']])}<label class="field"><span class="lab">Notes</span><textarea id="pnotes" rows="3" placeholder="How to prepare it, what to remember"${onInput((e) => (draft.notes = e.target.value))}>${p.notes}</textarea></label>`)}
      ${m.tips.map((t) => note(t))}${like && like[1] >= 0.75 && p.ingredients.length > 2 ? note(html`Very close to ${like[0].name} by ${like[0].shop}.`) : ''}<div class="stackrow">${btn(editing ? 'Save changes' : 'Save to my collection', savePizza, { ic: 'save', cls: 'gold big' })}${btn('Start over', () => { const was = draft, e = editing; draft = emptyDraft(); editing = ''; refresh(); toast('Cleared.', () => { draft = was; editing = e; refresh(); }); }, { ic: 'undo' })}</div>`,
    html`<div class="makerstage"><div class="board">${pie(p, 'giant')}</div>${paper(html`<h2>On this pizza</h2>${toppingRows(p.ingredients, set)}<h4>Goes on after baking</h4><div class="chips">${p.ingredients.map(([k]) => { const a = isAfter(p, k), fixed = facts(k).s === 'after'; return html`<button type="button" class="chip ${a ? 'on' : ''}" aria-pressed="${a ? 'true' : 'false'}" ${fixed ? raw('disabled') : ''}${on(() => { const list = String(draft.finish || '').split(',').map((x) => x.trim()).filter(Boolean); draft.finish = (a ? list.filter((x) => x.toLowerCase() !== k.toLowerCase()) : [...list, k]).join(', '); refresh(); })}>${k}</button>`; })}</div>`)}</div>
      <section class="drawer"><div class="drawertabs" role="group" aria-label="Topping drawers">${AISLES.map((a) => html`<button type="button" class="${a === drawer ? 'on' : ''}"${on(() => { drawer = a; cue('flip'); refresh(); })}>${a}</button>`)}</div><div class="shelf">${shelf.map((k) => html`<button type="button" class="jar ${p.ingredients.some((x) => x[0] === k) ? 'on' : ''}"${on(() => add(k))}>${topArt(k)}<span>${k}</span></button>`)}<button type="button" class="jar new"${on(() => editProduct('', '', (k) => { closeSheets(); add(k); }))}>${icon('plus')}<span>New ingredient</span></button></div></section>`, 'stone');
}
const topArt = (k) => (ART.toppings?.[k] ? html`<img src="${ART.toppings[k]}" alt="" loading="lazy">` : html`<i class="blob b-${slug(facts(k).a)}"></i>`);
function fridge() {
  const flip = (k) => { have = have.includes(k) ? have.filter((x) => x !== k) : [...have, k]; cue('place'); refresh(); };
  const pool = all().filter((p) => p.ingredients.length), rows = have.length ? pool.map((p) => [p, missing(p, have)]).filter(([p, m]) => m.length <= (matchMode === 'near' ? 2 : 0) && ing(p).some((k) => have.includes(k) && !STAPLES.has(k))).sort((a, b) => a[1].length - b[1].length || b[0].ingredients.length - a[0].ingredients.length || liking(b[0]) - liking(a[0])) : [], next = have.length ? unlocks(have, pool).slice(0, 6) : [], ready = rows.filter((x) => !x[1].length).length;
  return screen(html`${makerHead('fridge', 'Tap what you have')}${slab(html`<h3>In the kitchen</h3><div class="chips">${have.map((k) => html`<button type="button" class="chip on"${on(() => flip(k))}>${k}${icon('x')}</button>`)}</div>${have.length ? '' : html`<p>Nothing picked yet.</p>`}<div class="row">${btn('My basics', () => { have = [...new Set([...have, 'Tomato sauce', 'Mozzarella', 'Garlic', 'Oregano', 'Parmesan'])]; refresh(); }, { cls: 'mini', ic: 'plus' })}${btn('Everything I like', () => { const l = words(S.likes); have = [...new Set([...have, ...toppingNames().filter((k) => l.includes(k.toLowerCase()))])]; refresh(); }, { cls: 'mini', ic: 'heart' })}${have.length ? btn('Clear', () => { have = []; refresh(); }, { cls: 'mini', ic: 'x' }) : ''}</div>`)}${next.length ? slab(html`<h3>Buy one more thing</h3>${next.map(([k, n]) => html`<div class="swap"><span>${k}<small>opens up ${plural(n, 'more pizza')}</small></span>${btn('Add', () => flip(k), { cls: 'mini', ic: 'plus', label: 'Add ' + k })}</div>`)}`) : ''}`,
    html`<section class="drawer open"><div class="drawertabs" role="group" aria-label="Topping drawers">${AISLES.map((a) => html`<button type="button" class="${a === drawer ? 'on' : ''}"${on(() => { drawer = a; refresh(); })}>${a}</button>`)}</div><div class="shelf">${toppingNames().filter((k) => facts(k).a === drawer).map((k) => html`<button type="button" class="jar ${have.includes(k) ? 'on' : ''}"${on(() => flip(k))}>${topArt(k)}<span>${k}</span></button>`)}</div></section>
      <div class="stagebar"><p>${have.length ? html`<b class="num">${ready}</b> you can make now${matchMode === 'near' ? html`, <b class="num">${rows.length - ready}</b> missing one or two things` : ''}` : 'Pick toppings above and matching pizzas appear here.'}</p>${segments([['near', 'Nearly there too'], ['ready', 'Only complete']], matchMode, (v) => { matchMode = v; refresh(); })}</div>
      ${have.length && !rows.length ? nothing('Nothing matches yet', 'Add a cheese or a sauce and try again.', '', 'read') : html`<div class="cards">${rows.slice(0, 48).map(([p, m]) => card(p, { sub: m.length ? 'Needs ' + m.join(' and ') : 'You have everything' }))}</div>`}`, 'stone');
}
let pairOf = '';
function pairings() {
  const k = pairOf || words(S.likes).map((x) => toppingNames().find((n) => n.toLowerCase() === x)).find(Boolean) || 'Prawns', with_ = MENU.filter((p) => ing(p).includes(k)), c = {};
  for (const x of with_.flatMap(ing)) if (x !== k && !STAPLES.has(x)) c[x] = (c[x] || 0) + 1;
  const top = Object.entries(c).sort((a, b) => b[1] - a[1]).slice(0, 12), max = top[0]?.[1] || 1;
  return screen(html`${makerHead('pairs', 'Learn from real menus')}${slab(html`${choose('Topping', 'pairof', toppingNames(), k, (v) => { pairOf = v; refresh(); })}<p>${k} is on <b>${with_.length}</b> of the ${MENU.length} pizzas. These are the things kitchens put beside it most.</p>`)}`, html`${paper(html`<h2>With ${k}</h2><ul class="bars">${top.map(([x, n]) => html`<li><button type="button" class="textlink"${on(() => { pairOf = x; refresh(); })}>${x}</button><i style="width:${round((n / max) * 100)}%"></i><b class="num">${n}</b></li>`)}</ul>${top.length ? '' : html`<p>Nobody pairs anything with it yet.</p>`}${btn('Make one with ' + k, () => { draft = emptyDraft(); draft.ingredients.push([k, usual(k)]); if (top[0]) draft.ingredients.push([top[0][0], usual(top[0][0])]); editing = ''; show('maker', 'create'); }, { ic: 'pizza', cls: 'red' })}`)}<div class="cards">${with_.slice(0, 24).map((p) => card(p))}</div>`, 'stone');
}
