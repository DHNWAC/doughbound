'use strict';
/* Pizza cards, the collection, one pizza up close, comparing and restaurants. */
const PIPS = [['vegetarian', 'leaf', 'Vegetarian toppings'], ['seafood', 'prawn', 'Seafood'], ['porkFree', 'pigfree', 'No pork listed'], ['spicy', 'chilli', 'Spicy'], ['nuts', 'nut', 'Nuts, or may contain them']];
const pips = (p) => { const d = diet(p); return PIPS.filter(([k]) => d[k] && !(k === 'porkFree' && (d.vegetarian || d.pescatarian))).map(([, ic, t]) => html`<i title="${t}" class="pip ${ic}">${icon(ic)}<span class="sr">${t}</span></i>`); };
const cardNo = (p) => { const n = MENU.indexOf(menuById.get(p.id)) + 1; return n ? String(n) : 'Yours'; };
/* One playing card. The colour is the sauce, the marks down the side are what is in it. */
/* What a right click on any pizza card offers. */
const cardMenu = (p) => [['Open recipe', () => detail(p), 'cards'], ['Add to a night', () => addToNight(p), 'plus'], [isFav(p) ? 'Remove from favourites' : 'Add to favourites', () => { flipFav(p); refresh(); }, 'heart'], S.recipes.includes(p) && ['Delete my pizza', () => deletePizza(p), 'bin', 'red']];
function card(p, { sub, foot, click, cls = '', heart = true, tilt = '', menu = click !== null } = {}) {
  const n = bakedCount(p.id), r = rating(p);
  const open = click === null ? '' : on(click || (() => detail(p)));
  return html`<article class="card base-${baseOf(p)} ${cls}" ${tilt && raw(`style="--tilt:${Number(tilt)}deg"`)}${open}${menu ? ctx(() => cardMenu(p)) : ''}>
    <div class="face"><div class="corner"><b>${cardNo(p)}</b>${pips(p)}</div>${heart ? html`<button type="button" class="heart ${isFav(p) ? 'on' : ''}" aria-pressed="${isFav(p) ? 'true' : 'false'}" aria-label="${isFav(p) ? 'Remove from favourites' : 'Add to favourites'}: ${p.name}"${on((e, el) => { flipFav(p); el.classList.toggle('on', isFav(p)); el.setAttribute('aria-pressed', isFav(p)); })}>${icon('heart')}</button>` : ''}${pie(p)}${n ? html`<span class="stampmark">${r ? r + '/10' : 'Baked'}${n > 1 ? ' ×' + n : ''}</span>` : ''}</div>
    <div class="plate"><h3>${open ? html`<button type="button" class="cardname"${open}>${p.name}</button>` : p.name}</h3><p>${sub ?? p.shop}</p>${foot ?? ''}</div></article>`;
}
function flipFav(p) {
  S.favs = isFav(p) ? S.favs.filter((x) => x !== p.id) : S.favs.concat(p.id);
  save();
  cue(isFav(p) ? 'fav' : 'unfav');
}
const setTint = (p) => 'base-' + baseOf(p);

let filt = { q: '', diet: '', shop: '', set: '', sort: 'Card number', view: 'Cards' }, shown = 40;
const SORTS = {
  'Card number': (a, b) => MENU.indexOf(a) - MENU.indexOf(b), Name: (a, b) => a.name.localeCompare(b.name),
  'Cheapest first': (a, b) => cost(a) - cost(b), 'Fewest toppings': (a, b) => a.ingredients.length - b.ingredients.length, 'Your rating': (a, b) => rating(b) - rating(a),
};
const QUICK = ['Prawns', 'Eggplant', 'Capsicum', 'Mushrooms', 'Pumpkin', 'Hot honey', 'Mortadella', 'Burrata'];
function found() {
  const f = filt, q = f.q.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').split(/[\s,]+/).filter(Boolean);
  return all().filter((p) => (!q.length || q.every((s) => searchText(p).includes(s))) && (!f.diet || diet(p)[f.diet]) && (!f.shop || p.shop === f.shop) &&
    (!f.set || (f.set === 'fav' ? isFav(p) : f.set === 'new' ? isNew(p.id) : f.set === 'baked' ? !isNew(p.id) : f.set === 'mine' ? S.recipes.includes(p) : !!CHECKED[p.id]))).sort(SORTS[!priced() && f.sort === 'Cheapest first' ? 'Card number' : f.sort]);
}
const setFilt = (o) => { Object.assign(filt, o); shown = 40; redraw('results', results); redraw('filthud', filterHud); cue('flip'); };
const clearFilt = () => { filt = { ...filt, q: '', diet: '', shop: '', set: '' }; };
views.collection = () => screen(html`${heading('Collection', all().length + ' pizzas from ' + (new Set(MENU.map((p) => p.shop)).size - 2) + ' kitchens, the community and you')}
    <div id="filthud" data-sub></div>`, html`<div id="results" data-sub></div>`, 'wallbg');
views.collection.title = 'Collection';
views.collection.after = () => { redraw('filthud', filterHud); redraw('results', results); };
function filterHud() {
  const f = filt, shops = [...new Set(MENU.map((p) => p.shop))].sort((a, b) => a.localeCompare(b)), busy = f.q || f.diet || f.shop || f.set;
  return html`${slab(html`<label class="field"><span class="lab">Search</span><span class="box">${icon('search')}<input id="q" type="search" value="${f.q}" placeholder="Pizza, topping, place" data-live="1"${onInput((e) => { filt.q = e.target.value; shown = 40; redraw('results', results); $('#clearall').hidden = false; })}></span></label>
      <div class="chips">${QUICK.map((k) => html`<button type="button" class="chip ${f.q.toLowerCase() === k.toLowerCase() ? 'on' : ''}"${on(() => setFilt({ q: f.q.toLowerCase() === k.toLowerCase() ? '' : k }))}>${k}</button>`)}</div>`)}
    ${slab(html`${choose('Eating', 'fdiet', [['', 'Anything'], ...['vegetarian', 'porkFree', 'seafood', 'pescatarian', 'vegan', 'dairyFree', 'spicy'].map((k) => [k, DIET_LABELS[k]])], f.diet, (v) => setFilt({ diet: v }))}
      ${choose('Show', 'fset', [['', 'All cards'], ['fav', 'Favourites'], ['new', 'Not baked yet'], ['baked', 'Baked before'], ['mine', 'My own pizzas'], ['checked', 'Checked against the menu']], f.set, (v) => setFilt({ set: v }))}
      ${choose('Kitchen', 'fshop', [['', 'All kitchens'], ...shops], f.shop, (v) => setFilt({ shop: v }))}
      ${choose('Order', 'fsort', Object.keys(SORTS).filter((k) => priced() || k !== 'Cheapest first'), f.sort, (v) => setFilt({ sort: v }))}<div id="clearall" ${busy ? '' : raw('hidden')}>${btn('Clear filters', () => { clearFilt(); setFilt({}); }, { ic: 'undo', cls: 'full' })}</div>`)}
    <div class="stackrow">${btn('Deal me a pizza', () => show('deal'), { ic: 'deal', cls: 'gold big' })}${btn('Browse by kitchen', kitchens, { ic: 'shop' })}</div>`;
}
function results() {
  const a = found(), part = a.slice(0, shown), url = filt.shop && a[0]?.url;
  return html`<div class="stagebar"><p><b class="num">${a.length}</b> ${a.length === 1 ? 'pizza' : 'pizzas'}${url ? html` · ${weblink(url, a[0].city + ', see the menu')}` : ''}</p>${segments(['Cards', 'Cookbook', 'Table'], filt.view, (v) => setFilt({ view: v }), 'How to show them')}</div>
    ${!a.length ? nothing('No pizza like that', 'Try fewer words, or make it yourself in the Pizza Maker.', html`<div class="row mid">${btn('Clear filters', () => { clearFilt(); setFilt({}); }, { ic: 'undo' })}${btn('Open Pizza Maker', () => show('maker', 'create'), { ic: 'pizza', cls: 'gold' })}</div>`, 'read')
    : filt.view === 'Table' ? paper(table(['Pizza', 'Kitchen', 'Toppings', priced() && '>Ingredients', ''].filter((x) => x !== false), part.map((p) => [html`<b>${p.name}</b>`, p.shop, ing(p).join(', '), priced() && cash(cost(p)), btn('Open', () => detail(p), { cls: 'mini' })].filter((x) => x !== false))))
    : filt.view === 'Cookbook' ? html`<div class="cookbook">${part.map((p) => paper(html`<div class="cbhead ${setTint(p)}">${pie(p)}</div><h2>${p.name}</h2><p class="from">${p.shop}, ${p.city}</p>${recipeSlip(p, true)}${btn('Full recipe', () => detail(p), { cls: 'mini' })}`))}</div>`
    : html`<div class="cards">${part.map((p) => card(p))}</div>`}
    ${part.length < a.length ? html`<div class="more" id="more"></div>` : ''}${(queueMicrotask(watchMore), '')}`;
}
/* More cards arrive as you scroll. */
let moreWatch;
function watchMore() {
  moreWatch?.disconnect();
  const el = $('#more');
  if (!el) return;
  moreWatch = new IntersectionObserver((x) => { if (x[0].isIntersecting) { shown += 40; redraw('results', results); } }, { rootMargin: '900px' });
  moreWatch.observe(el);
}
/* A kitchen's own logo, when js/logos.js has one. That file can simply be deleted before the app is ever shared. */
const logoFor = (shop) => { const l = window.LOGOS?.[shop]; return l ? html`<div class="klogo ${l.dark ? 'dark' : ''}"><img src="${l.src}" alt="" loading="lazy"></div>` : ''; };
function kitchens() {
  let q = '';
  const groups = [...new Set(MENU.map((p) => p.shop))].map((shop) => {
    const a = MENU.filter((p) => p.shop === shop), c = {};
    for (const k of a.flatMap(ing)) if (!STAPLES.has(k)) c[k] = (c[k] || 0) + 1;
    return { shop, a, city: a[0].city, url: a[0].url, tried: a.filter((p) => !isNew(p.id)).length, checked: a.filter((p) => CHECKED[p.id]).length, key: Object.entries(c).sort((x, y) => y[1] - x[1]).slice(0, 4).map((x) => x[0]) };
  }).sort((x, y) => y.a.length - x.a.length);
  const listing = () => html`<div class="kitchens">${groups.filter((g) => (g.shop + ' ' + g.city + ' ' + g.key.join(' ')).toLowerCase().includes(q.toLowerCase())).map((g) => paper(html`${logoFor(g.shop)}<h3>${g.shop}</h3><p class="from">${g.city}</p><p>${g.key.join(', ')}</p><p class="tiny">${plural(g.a.length, 'card')}, ${g.tried} baked${g.checked ? ', ' + g.checked + ' checked' : ''}</p><div class="row">${btn('See cards', () => { clearFilt(); filt.shop = g.shop; show('collection'); }, { cls: 'mini', ic: 'cards' })}${g.url ? weblink(g.url, 'Menu') : ''}</div>`))}</div>`;
  sheet('Kitchens', () => html`<p>Every restaurant card is a home version, made from what that kitchen lists on its menu. Weights and method are ours.</p>${field('Find a kitchen, city or topping', 'kq', q, { type: 'search', fn: (v) => { q = v; redraw('klist', listing); }, attrs: 'data-first data-live="1"' })}<div id="klist" data-sub>${listing()}</div>`, { cls: 'wide' });
}
/* ---------- one pizza ---------- */
const dietLine = (p) => { const d = diet(p), good = ['vegetarian', 'vegan', 'pescatarian', 'porkFree', 'dairyFree'].filter((k) => d[k] && !(k === 'porkFree' && d.vegetarian)).map((k) => DIET_LABELS[k]); return html`<div class="chips flat">${d.unknown ? html`<span class="chip warn">${icon('warn')}Contents unknown</span>` : ''}${good.map((t) => html`<span class="chip good">${t}</span>`)}${d.seafood ? html`<span class="chip">${d.shellfish ? 'Shellfish' : 'Fish'}</span>` : ''}${d.spicy ? html`<span class="chip">Spicy</span>` : ''}${d.nuts ? html`<span class="chip warn">Nuts</span>` : ''}</div>`; };
/* The working part of a recipe: what to have ready, in what order. */
function recipeSlip(p, short = false) {
  const m = method(p), li = (a) => html`<ul class="weigh">${a.map(([k, g]) => html`<li><b>${round(g, 1)} g</b><span>${k}</span></li>`)}</ul>`;
  return html`<div class="slip"><h4>On before baking</h4>${m.before.length ? li(m.before) : html`<p>Nothing. Bake the base plain.</p>`}${m.after.length ? html`<h4>On after baking</h4>${li(m.after)}` : ''}
    ${short ? '' : html`${m.ahead.length ? html`<h4>Get ready first</h4><dl class="ahead">${m.ahead.map(([k, t]) => html`<dt>${k}</dt><dd>${t}</dd>`)}</dl>` : ''}
    <h4>Bake</h4><p>${/Prick/.test(m.tips[0] || '') ? '' : 'Stretch one ball to 28 to 30 cm, thinner in the middle. '}Launch when the middle of the stone reads 380 to 450°C. Turn every ${S.turnEvery} seconds until the rim is evenly spotted, about ${S.bakeFor} seconds in all.</p>${m.tips.map((t) => html`<p class="tipline">${t}</p>`)}`}</div>`;
}
function menuWords(p) {
  const c = CHECKED[p.id];
  if (S.recipes.includes(p) || p.shop === 'My kitchen') return html`<p>Your own recipe.${p.notes ? ' ' + p.notes : ''}</p>`;
  if (!p.url) return html`<p>${p.kind === 'Doughbound original' ? 'A house recipe made for this app.' : p.kind + '.'} ${p.notes}</p>`;
  if (!c) return html`<p>Inspired by ${weblink(p.url, p.shop)}. We could not find this one on their current menu page, so it may have been a special or gone.</p>`;
  return html`<p>${weblink(p.url, p.shop)} listed <b>${c.printed.join(', ')}</b> when we read the menu on ${dateText(c.checked)}.</p>
    ${c.swap ? html`<p>Closest match used: ${c.swap.map(([a, b]) => b.toLowerCase() + ' for ' + a).join(', ')}.</p>` : ''}${c.added ? html`<p>Our addition: ${c.added.join(', ')}.</p>` : ''}${c.left ? html`<p>Left out: ${c.left.join(', ')}.</p>` : ''}<p class="tiny">The weights and method are ours, not theirs.</p>`;
}
function detail(p) {
  sheet(p.name, () => {
    const d = diet(p), z = nuts(parts(p)), past = doneNights().flatMap((n) => n.line.filter((l) => l.id === p.id).map((l) => ({ n, l }))), mine = S.recipes.includes(p);
    return html`<div class="detail"><div class="left">${card(p, { cls: 'large', click: null })}
        <div class="stackrow">${btn('Add to a night', () => addToNight(p), { ic: 'plus', cls: 'gold big' })}</div>
        <div class="row">${btn(mine ? 'Edit' : 'Make my version', () => editPizza(p, mine), { ic: 'pen', cls: 'mini' })}${mine ? btn('Delete', () => deletePizza(p), { ic: 'bin', cls: 'mini' }) : ''}</div>
        ${past.length ? slab(html`<h3>Your bakes</h3>${past.map(({ n, l }) => html`<button type="button" class="lineitem"${on(() => show('nights', n.id))}><b>${l.rate ? l.rate + '/10' : 'No score'}</b><span>${n.name}, ${dateText(n.date)}${l.note ? html`<small>${l.note}</small>` : ''}</span></button>`)}`) : ''}</div>
      <div class="right">${paper(html`${dietLine(p)}${recipeSlip(p)}`)}
        ${d.checks.length || d.unknown ? slab(html`<h3>${icon('warn')}Check before you serve</h3><ul class="plain">${dedupe(d.checks).map(([k, t]) => html`<li><b>${k}.</b> ${t}</li>`)}</ul><p class="tiny">These labels come from the ingredient list. They are not an allergy guarantee, and pork-free does not mean halal.</p>`, 'warnslab') : html`<p class="tiny">These labels come from the ingredient list. They are not an allergy guarantee, and pork-free does not mean halal.</p>`}
        ${slab(html`<div class="spread"><h3>${priced() ? 'Cost and nutrition' : 'Nutrition'}</h3>${btn('Servings', () => nutrition(p), { cls: 'mini', ic: 'scale' })}</div>${wells([priced() && ['Ingredients', cash(cost(p))], ['Energy', round(z[0], 0) + ' kcal'], ['Protein', round(z[1], 0) + ' g']])}
          ${priced() ? html`<details><summary>Where the money goes</summary>${table(['Ingredient', '>Grams', '>Cost', 'Price is'], parts(p).filter((x) => x[0] !== 'Water').map(([k, g]) => [k, round(g, 1), cash(price(k, g)), priceKind(k)]))}</details>` : ''}`)}
        ${slab(html`<h3>What the menu says</h3>${menuWords(p)}`)}</div></div>`;
  }, { cls: 'wide' });
}
const dedupe = (a) => { const m = new Map(); for (const [k, t] of a) m.set(k, m.has(k) && !m.get(k).includes(t) ? m.get(k) + ' ' + t : t); return [...m]; };
function nutrition(p) {
  const a = parts(p), raw_ = sum(a.map((x) => x[1]));
  let v = { serve: 'Whole pizza', slices: 6, weight: round(raw_ * 0.9, 0), g: 150 };
  const view = () => {
    const m = { 'Whole pizza': 1, Half: 0.5, 'One slice': 1 / Math.max(1, v.slices), 'Per 100 g': 100 / Math.max(1, v.weight), 'By weight': v.g / Math.max(1, v.weight) }[v.serve], z = nuts(a);
    return html`${wells([['Energy', round(z[0] * m, 0) + ' kcal'], ['Kilojoules', round(z[0] * m * 4.184, 0) + ' kJ'], priced() && ['Cost', cash(cost(p) * m)]])}${paper(table(['Nutrient', '>Amount'], NUTRIENTS.slice(1).map((k, j) => [k.replace(/ \(.*/, ''), round(z[j + 1] * m, 1) + (k.includes('mg') ? ' mg' : ' g')])))}`;
  };
  const set = (o) => { Object.assign(v, o); redraw('nut', view); };
  sheet('Servings', () => html`<p>${p.name}</p>${segments(['Whole pizza', 'Half', 'One slice', 'Per 100 g', 'By weight'], v.serve, (x) => { v.serve = x; drawSheet(); }, 'Serving')}<div class="fields three">${field('Slices per pizza', 'slices', v.slices, { min: 1, fn: (x) => set({ slices: clamp(x, 1, 100) }) })}${field('Weight once baked', 'finished', v.weight, { unit: 'g', min: 1, fn: (x) => set({ weight: clamp(x, 1, 1e5) }), hint: 'Starts at raw weight less 10%' })}${field('My serving', 'portion', v.g, { unit: 'g', fn: (x) => set({ g: clamp(x, 0, 1e5) }) })}</div><div id="nut" data-sub>${view()}</div><p class="tiny">Worked out from typical values for each ingredient.${store.guest ? '' : ' Copy the panel from your own packs in Ledger, Prices for a closer figure.'}</p>`);
}

/* ---------- Deal Me: for when you can't decide. Planning a night never does this for you. ---------- */
const dealer = { diet: '', shop: '', set: '', with: '', without: '', id: '' };
function dealPool() {
  const f = dealer, must = words(f.with), never = words(f.without).concat(words(S.dislikes));
  return all().filter((p) => p.ingredients.length && (!f.diet || diet(p)[f.diet]) && (!f.shop || p.shop === f.shop) &&
    (!f.set || (f.set === 'fav' ? isFav(p) : f.set === 'new' ? isNew(p.id) : f.set === 'baked' ? !isNew(p.id) : S.recipes.includes(p))) &&
    must.every((k) => mentions(p, k)) && !never.some((k) => mentions(p, k)) && (must.length || baseOf(p) !== 'sweet'));
}
function dealOne() {
  const pool = dealPool(), a = pool.length > 1 ? pool.filter((p) => p.id !== dealer.id) : pool;
  if (!a.length) return toast('Nothing matches those filters. Loosen one and try again.');
  dealer.id = a[Math.floor(Math.random() * a.length)].id;
  cue('deal');
  redraw('dealt', dealtCard);
}
const dealtCount = () => html`<p class="tiny"><b class="num">${dealPool().length}</b> pizzas to choose from</p>`;
function dealtCard() {
  const p = dealer.id && by(dealer.id);
  if (!p) return nothing('Not sure what to make?', 'Set any filters you like, then press Deal me a pizza.', btn('Deal me a pizza', dealOne, { ic: 'deal', cls: 'gold big' }), 'gino');
  return html`<div class="dealt-one">${card(p, { cls: 'large', sub: p.shop })}<div class="dealt-side">${paper(recipeSlip(p, true))}<div class="row mid">${btn('Deal another', dealOne, { ic: 'repeat', cls: 'gold big' })}${btn('Add to a night', () => addToNight(p), { ic: 'plus', cls: 'red' })}${btn('Full recipe', () => detail(p), { ic: 'cards' })}</div></div></div>`;
}
/* The filters, used on the Deal Me page and when a night asks for its empty spots to be dealt. */
function dealFilters() {
  const shops = [...new Set(MENU.map((p) => p.shop))].sort((a, b) => a.localeCompare(b));
  const set = (k) => (v) => { dealer[k] = v; redraw('dealcount', dealtCount); };
  return html`${choose('Eating', 'ddiet', [['', 'Anything'], ...['vegetarian', 'porkFree', 'seafood', 'pescatarian', 'vegan', 'dairyFree', 'spicy'].map((k) => [k, DIET_LABELS[k]])], dealer.diet, set('diet'))}
    ${choose('Cards', 'dset', [['', 'All cards'], ['fav', 'Favourites'], ['new', 'Not baked yet'], ['baked', 'Baked before'], ['mine', 'My own pizzas']], dealer.set, set('set'))}
    ${choose('Kitchen', 'dshop', [['', 'All kitchens'], ...shops], dealer.shop, set('shop'))}
    ${field('Must have', 'dwith', dealer.with, { type: 'text', attrs: 'data-live="1" placeholder="prawns, garlic"', fn: set('with') })}
    ${field('Leave out', 'dwithout', dealer.without, { type: 'text', attrs: 'data-live="1" placeholder="olives, anchovies"', fn: set('without') })}
    <div id="dealcount" data-sub>${dealtCount()}</div>`;
}
views.deal = () => screen(html`${heading('Deal Me', 'Let chance pick one when you can\'t decide')}${slab(dealFilters())}<div class="stackrow">${btn('Deal me a pizza', dealOne, { ic: 'deal', cls: 'gold big' })}</div>`, html`<div id="dealt" data-sub>${dealtCard()}</div>`, 'wallbg');
views.deal.title = 'Deal Me';
