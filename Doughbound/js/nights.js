'use strict';
/* Pizza nights: pick the pizzas, shop, make dough, remember. */
const STEPS = [['menu', 'Menu', 'cards'], ['shop', 'Shop', 'cart'], ['dough', 'Dough', 'dough'], ['remember', 'Remember', 'star']];
const stepFor = (s) => (s.stage.key === 'bake' ? 'menu' : 'dough');
const nightOf = (id) => S.nights.find((n) => n.id === id);
const touch = () => { save(); refresh(); };
const lastTable = () => { const n = S.nights.find((x) => !x.quick && !x.frozen), t = n ? { people: n.people, count: n.count, target: [...n.target] } : { people: 4, count: 4, target: [0, 0, 0] }; return setMix(t, 'count', t.count); };
/* The five linked numbers, as steppers. t is a night, or the form for a new one. */
const mixSteppers = (t, set) => html`<div class="steppers">${stepper('People', t.people, (v) => set('people', v), { min: 1, max: 60 })}${stepper('Pizzas', t.count, (v) => set('count', v), { min: 1, max: 30 })}${stepper('Dough balls', t.count, (v) => set('count', v), { min: 1, max: 30 })}</div>${t.count < t.people ? note('Fewer than one pizza each.', 'bad') : ''}`;

/* ---------- starting one ---------- */
function startNight(o = {}) {
  const d = o.d || active(), f = { date: o.date || tonight(d.hours), ...lastTable(), ...o };
  /* the name follows the day until someone types one */
  const called = () => (isNaN(new Date(f.date)) ? 'Pizza night' : new Date(f.date).toLocaleDateString('en-AU', { weekday: 'long' }) + ' pizza night');
  let named = !!o.name;
  f.name = o.name || called();
  if (o.line) f.count = o.line.length;
  f.target = [...f.target];
  setMix(f, 'count', f.count);
  const go = (how) => {
    if (isNaN(new Date(f.date))) return toast('Pick a day and time first.');
    const n = newNight({ ...f, name: f.name.trim() || called(), d, line: how === 'same' ? o.line : o.p ? [line(o.p)] : [] });
    S.nights.unshift(n);
    save();
    show('nights', n.id, 'menu');
    cue('night');
  };
  const set = (k, v) => { setMix(f, k, v); drawSheet(); };
  sheet(o.line ? 'Same again' : 'New pizza night', () => html`<div class="fields two">${field('Call it', 'nname', f.name, { type: 'text', fn: (v) => { f.name = v; named = true; } })}${field('First pizza out at', 'ndate', f.date, { type: 'datetime-local', fn: (v) => { f.date = v; if (!named) { f.name = called(); $('#nname').value = f.name; } } })}</div>
    ${mixSteppers(f, set)}<h3>At least this many</h3><div class="steppers">${[['veg', 'Vegetarian'], ['pork', 'Pork-free'], ['sea', 'With seafood']].map(([k, t], j) => stepper(t, f.target[j], (v) => set(k, v), { max: 30 }))}</div>
    ${o.p ? note(o.p.name + ' is in.') : ''}
    <div class="row end">${o.line ? html`${btn('Pick new pizzas', () => go('pick'), { ic: 'cards' })}${btn('Same ' + plural(o.line.length, 'pizza'), () => go('same'), { ic: 'repeat', cls: 'gold big' })}` : btn('Pick the pizzas', () => go('pick'), { ic: 'cards', cls: 'gold big' })}</div>`);
}
const fullUp = (n) => 'That is all ' + plural(n.count, 'pizza') + '. Take one off, or raise the number of pizzas.';
/* The only way a pizza gets onto a night: never more than the number set for it. */
function putOn(n, p) {
  if (n.line.length >= n.count) { toast(fullUp(n)); return false; }
  n.line.push(line(p));
  return true;
}
function addToNight(p) {
  const a = S.nights.filter((n) => !n.done && !n.quick);
  if (!a.length) return startNight({ p });
  sheet('Add ' + p.name, () => html`<div class="list">${a.map((n) => btn(n.name + ', ' + when(n.date) + (n.line.length >= n.count ? ' (full)' : ' (' + n.line.length + ' of ' + n.count + ')'), () => { if (!putOn(n, p)) return; save(); justAdded = [n.line.at(-1)]; show('nights', n.id, 'menu'); toast('Added ' + p.name + ' to ' + n.name + '. ' + n.line.length + ' of ' + n.count + ' picked.'); }, { ic: 'plus', cls: 'full big', off: n.line.length >= n.count }))}${btn('A new night', () => startNight({ p }), { ic: 'nights', cls: 'full' })}</div>`, { cls: 'small' });
}

/* ---------- the page ---------- */
views.nights = (id, step) => {
  const n = nightOf(id);
  if (!n) return PAST.some(([k]) => k && k === id) ? pastPage(id) : nightList();
  if (n.done) return recap(n);
  const steps = STEPS.filter(([k]) => !n.quick || k === 'menu' || k === 'remember'), at = steps.some(([k]) => k === step) ? step : steps[0][0];
  const sub = { menu: () => n.line.length + ' of ' + n.count, shop: () => plural(shopping(n).left, 'thing') + ' to get', dough: () => (usesFrozen(n) ? 'Ready' : nightDough(n).title), remember: () => (priced() ? 'Scores and costs' : 'Scores') };
  const [hud, stage] = { menu: menuStep, shop: shopStep, dough: doughStep, remember: rememberStep }[at](n);
  return screen(html`<section class="slab title"${ctx(() => nightMenu(n).slice(1))}><h1>${n.name}</h1><p>${when(n.date)}${n.quick ? '' : html`<br>${plural(n.people, 'person', 'people')}`}</p><div class="row">${btn('All nights', () => show('nights'), { ic: 'left', cls: 'mini' })}${btn('Edit', () => editNight(n), { ic: 'pen', cls: 'mini' })}</div></section>
    <nav class="steps" aria-label="Steps">${steps.map(([k, t, ic], j) => html`<button type="button" class="${k === at ? 'on' : ''}" ${k === at ? raw('aria-current="step"') : ''}${on(() => show('nights', n.id, k))}>${icon(ic)}<b>${t}</b><small>${sub[k]()}</small></button>`)}</nav>${hud}`, stage, 'cloth step-' + at);
};
views.nights.title = 'Pizza Nights';
views.nights.after = () => { justAdded = []; };
function nightList() {
  const live = S.nights.filter((n) => !n.done).sort((a, b) => a.date.localeCompare(b.date)), past = doneNights();
  return screen(html`${heading('Pizza Nights', 'Pick the pizzas, shop once, then keep what you learned.')}<div class="stackrow">${btn('Plan a pizza night', () => startNight(), { ic: 'plus', cls: 'gold big' })}</div>${pastTabs('')}${past.length ? slab(wells([['Nights', past.length], ['Pizzas', sum(past.map((n) => n.line.length))], priced() && ['Average pizza', cash(sum(past.map((n) => n.total)) / Math.max(1, sum(past.map((n) => n.line.length))))]])) : ''}`,
    html`${live.length ? html`<h2 class="over">Coming up</h2><div class="tables">${live.map(nightTile)}</div>` : ''}${past.length ? html`<h2 class="over">Done</h2><div class="tables">${past.map(nightTile)}</div>` : ''}${!live.length && !past.length ? nothing('The table is empty', 'Say how many are coming, then pick the pizzas.', btn('Plan a pizza night', () => startNight(), { ic: 'plus', cls: 'gold big' })) : ''}`, 'cloth');
}
function nightTile(n) {
  const a = n.line.slice(0, 5);
  return html`<article class="tile"${on(() => show('nights', n.id))}${ctx(() => nightMenu(n))}><div class="fan">${a.map((l, j) => { const p = pizzaOf(l, n); return html`<div class="mini-card base-${baseOf(p)}" style="--k:${j - (a.length - 1) / 2}">${l.photo ? html`<img src="${l.photo}" alt="">` : pie(p)}</div>`; })}${a.length ? '' : html`<p>No pizzas yet</p>`}</div>
    <h3><button type="button" class="cardname"${on(() => show('nights', n.id))}>${n.name}</button></h3><p>${when(n.date)}</p><p class="tiny">${plural(n.line.length, 'pizza')}${priced() ? ', ' + cash(n.done ? n.total : nightFood(n) + gasCost(n)) : ''}${n.done ? '' : ', still open'}</p></article>`;
}
const nightMenu = (n) => [['Open', () => show('nights', n.id), 'right'], !n.done && ['Change name or time', () => editNight(n), 'pen'], ['Delete this night', () => dropNight(n), 'bin', 'red']];
function editNight(n) {
  const f = { name: n.name, date: n.date };
  sheet('Edit night', () => html`<div class="fields two">${field('Name', 'ename', f.name, { type: 'text', fn: (v) => (f.name = v) })}${field('First pizza out at', 'edate', f.date, { type: 'datetime-local', fn: (v) => (f.date = v) })}</div>
    <div class="row spread">${btn('Delete this night', () => dropNight(n), { ic: 'bin', cls: 'red' })}${btn('Save', () => { n.name = f.name.trim() || n.name; n.date = f.date || n.date; closeSheets(); touch(); }, { cls: 'gold', ic: 'tick' })}</div>`, { cls: 'small' });
}
function dropNight(n) {
  const j = S.nights.indexOf(n);
  S.nights = S.nights.filter((x) => x !== n);
  save();
  show('nights');
  toast(n.name + ' deleted.', () => { S.nights.splice(j, 0, n); save(); refresh(); });
}

/* ---------- 1. menu ---------- */
let dragged = -1;
document.addEventListener('dragstart', (e) => { const c = e.target.closest?.('[data-slot]'); dragged = c ? Number(c.dataset.slot) : -1; });
document.addEventListener('dragover', (e) => { if (e.target.closest?.('[data-drop]')) e.preventDefault(); });
function moveLine(n, from, to) {
  if (from < 0 || to < 0 || from === to || to >= n.line.length) return;
  n.line.splice(to, 0, ...n.line.splice(from, 1));
  cue('flip');
  touch();
}
/* Move one of the night's numbers. Fewer pizzas than are picked drops the last ones, with a way back. */
function setNight(n, key, v) {
  const before = { people: n.people, count: n.count, target: [...n.target], line: [...n.line] };
  setMix(n, key, v);
  const dropped = n.line.splice(n.count);
  touch();
  if (dropped.length) toast(plural(dropped.length, 'pizza') + ' taken off the end.', () => { Object.assign(n, before); touch(); });
}
function menuStep(n) {
  const c = nightCheck(n), full = !c.short, z = shopping(n), aim = aimFor(n), dealt = dealtOn(n);
  const rule = (w, j) => { const key = ['veg', 'pork', 'sea'][j]; return html`<div class="rule ${w.state}">${icon(w.state === 'ok' ? 'tick' : w.state === 'short' ? 'warn' : 'more')}<span>${w.label}</span><b class="num">${w.got}</b><i>of</i>${iconBtn('minus', 'Fewer ' + w.label, () => setNight(n, key, n.target[j] - 1), 'mini', !w.need)}<b class="num">${w.need}</b>${iconBtn('plus', 'More ' + w.label, () => setNight(n, key, n.target[j] + 1), 'mini', w.need >= n.count)}</div>`; };
  const bad = c.want.some((w) => w.state === 'short') || (full && c.miss.length);
  const hud = html`${slab(html`${mixSteppers(n, (k, v) => setNight(n, k, v))}${c.want.map(rule)}${priced() ? html`${wells([['Total cost', cash(c.food), 'gold'], n.line.length ? ['Shopping list', cash(z.toBuy), z.toBuy <= aim ? 'good' : 'bad'] : null])}<p class="tiny">Aim for the shopping list: about ${cash(aim)}.${z.toBuy > aim ? ' Optimise can bring it down.' : ''}</p>` : ''}`)}
    ${c.miss.length ? note(html`<b>${bad ? 'Not there yet:' : 'To go:'}</b> ${c.miss.join(', ')}.`, bad ? 'bad' : '') : note('This menu does everything you asked.', 'good')}
    <div class="stackrow">${btn(full ? 'All ' + n.count + ' picked' : 'Pick a pizza', () => addPizza(n), { ic: full ? 'tick' : 'plus', cls: 'gold big', off: full })}</div>`;
  const spots = n.line.length + c.short;
  const stage = html`<div class="stagebar"><p><b class="num">${n.line.length}</b> of ${n.count} picked.${n.line.length > 1 ? ' Drag to change the baking order. Right-click a pizza for more.' : ''}</p>${c.short ? btn(c.short === n.count ? 'Deal me all ' + n.count : c.short === 1 ? 'Deal me the last one' : 'Deal me the other ' + c.short, () => dealSpots(n), { ic: 'deal', cls: 'gold' }) : ''}${dealt.length ? btn('Deal those again', () => dealAgain(n), { ic: 'repeat' }) : ''}${dealt.length && lastDeal.said ? html`<span class="dealtnote" role="status">${lastDeal.said}${btn('Undo', lastDeal.undo, { ic: 'undo', cls: 'mini' })}</span>` : ''}${n.line.length > 1 ? btn('Optimise', () => optimise(n), { ic: 'scale' }) : ''}${n.line.length ? btn('To the shops', () => show('nights', n.id, 'shop'), { ic: 'right', cls: 'red' }) : ''}</div>
    <div class="cards hand" style="--cols:${spots < 5 ? spots : spots < 11 ? Math.ceil(spots / 2) : 6}">${n.line.map((l, j) => { const p = pizzaOf(l, n); const off = () => { const at = n.line.indexOf(l); if (at < 0) return; n.line.splice(at, 1); touch(); toast(p.name + ' is off the menu.', () => { if (n.line.length < n.count) n.line.splice(at, 0, l); touch(); }); };
      return html`<div class="slot ${justAdded.includes(l) ? 'fresh' : ''}" draggable="true" data-slot="${j}" style="--j:${j}"${onDrop((e) => { e.preventDefault(); moveLine(n, dragged, j); })}${ctx(() => [['Take off this night', off, 'x', 'red'], ['Pick another instead', () => addPizza(n, l), 'repeat'], ['Change it for tonight', () => tweak(n, l), 'pen'], by(l.id) && ['Recipe card', () => detail(by(l.id)), 'cards']])}>${card(p, { heart: false, menu: false, click: () => tweak(n, l), sub: p.shop + (p.changed ? ', changed' : ''), foot: priced() ? html`<p class="cardprice num">${cash(linePrice(l, n))}</p>` : '' })}<div class="cardtools">${iconBtn('repeat', 'Pick another instead of ' + p.name, () => addPizza(n, l))}${iconBtn('pen', 'Change ' + p.name + ' for tonight', () => tweak(n, l))}${iconBtn('x', 'Remove ' + p.name, off)}</div></div>`; })}
      ${Array.from({ length: c.short }, () => html`<button type="button" class="emptyslot"${on(() => addPizza(n))}>${icon('plus')}<span>Pick a pizza</span></button>`)}</div>`;
  return [hud, stage];
}
/* The picker. Each tap puts a pizza on, marked "Added", or takes it off again. With `swap`, the choice takes that pizza's place. */
function addPizza(n, swap) {
  if (!swap && n.line.length >= n.count) return toast(fullUp(n));
  let q = '', only = '';
  const takeOff = (l) => { const j = n.line.indexOf(l); if (j < 0) return; n.line.splice(j, 1); cue('takeoff'); touch(); toast(pizzaOf(l, n).name + ' taken off. ' + n.line.length + ' of ' + n.count + ' picked.'); };
  const take = (p) => {
    if (swap) { const j = n.line.indexOf(swap); if (j < 0) return; n.line[j] = line(p); closeSheets(); cue('flip'); touch(); return toast(p.name + ' is in.', () => { n.line[j] = swap; touch(); }); }
    const had = n.line.findLast((l) => l.id === p.id);
    if (had) return takeOff(had);
    if (!putOn(n, p)) return;
    cue('place');
    touch();
    toast('Added ' + p.name + '. ' + n.line.length + ' of ' + n.count + ' picked.');
  };
  const tray = () => (swap ? '' : html`<div class="tray ${n.line.length >= n.count ? 'full' : ''}"><b class="num">${n.line.length} of ${n.count} picked</b><div class="chips">${n.line.map((l) => { const name = pizzaOf(l, n).name; return html`<button type="button" class="chip on" aria-label="Take off ${name}" title="Take off ${name}"${on(() => takeOff(l))}>${name}${icon('x')}</button>`; })}</div>${btn('Done', closeSheets, { ic: 'tick', cls: n.line.length >= n.count ? 'gold' : '' })}</div>`);
  const list = () => { const s = q.toLowerCase().split(/\s+/).filter(Boolean), a = all().filter((p) => p.ingredients.length && (!only || diet(p)[only]) && s.every((w) => searchText(p).includes(w)) && !(swap && n.line.some((l) => l.id === p.id))).sort((a, b) => liking(b) - liking(a)); return html`<p class="tiny">${plural(a.length, 'pizza')}</p><div class="cards six">${a.slice(0, 24).map((p) => { const k = swap ? 0 : n.line.filter((l) => l.id === p.id).length; return html`<div class="pickwrap ${k ? 'picked' : ''}">${card(p, { heart: false, menu: false, click: () => take(p), foot: priced() ? html`<p class="cardprice num">${cash(cost(p, n.d))}</p>` : '' })}${k ? html`<span class="addedmark">${icon('tick')} Added${k > 1 ? ' ×' + k : ''}</span>` : ''}</div>`; })}</div>${a.length > 24 ? html`<p class="tiny">Search to narrow these down.</p>` : ''}`; };
  sheet(swap ? 'Pick another' : 'Pick your pizzas', () => html`${tray()}${field('Search', 'asearch', q, { type: 'search', fn: (v) => { q = v; redraw('alist', list); }, attrs: 'data-first data-live="1" placeholder="Pizza, topping, place"' })}${segments([['', 'All'], ['vegetarian', 'Vegetarian'], ['porkFree', 'Pork-free'], ['seafood', 'Seafood']], only, (v) => { only = v; drawSheet(); }, 'Diet')}<div id="alist" data-sub>${list()}</div>`, { cls: 'wide' });
}

/* ---------- deal me the empty spots: your own picks stay where they are ---------- */
const spot = { cheap: false };
let lastDeal = null, justAdded = [];
function dealSpots(n) {
  const k = n.count - n.line.length;
  if (k < 1) return toast(fullUp(n));
  sheet('Deal me ' + plural(k, 'pizza'), () => html`<p>${n.line.length ? 'The ' + plural(n.line.length, 'pizza') + ' you picked stay put.' : 'Set any filters you like.'}</p>${dealFilters()}${tickbox(store.guest ? 'Keep the shopping short' : 'Keep the shopping cheap', 'dcheap', spot.cheap, (v) => (spot.cheap = v), 'Leans to pizzas that share what is already on the list')}<div class="row end">${btn('Deal ' + plural(k, 'pizza'), () => dealNow(n), { ic: 'deal', cls: 'gold big' })}</div>`, { cls: 'small' });
}
function dealNow(n) {
  const added = fill(n, dealPool(), spot.cheap);
  if (!added.length) return toast('Nothing matches those filters. Loosen one and try again.');
  lastDeal = { id: n.id, lines: added, said: 'Dealt ' + plural(added.length, 'pizza') + (n.line.length < n.count ? '. Nothing else matched the filters.' : '.'), undo: () => { n.line = n.line.filter((l) => !added.includes(l)); lastDeal = null; touch(); } };
  justAdded = added;
  closeSheets();
  cue('deal');
  touch();
}
const dealtOn = (n) => (lastDeal && lastDeal.id === n.id ? lastDeal.lines.filter((l) => n.line.includes(l)) : []);
function dealAgain(n) {
  const old = dealtOn(n), before = [...n.line];
  n.line = n.line.filter((l) => !old.includes(l));
  const added = fill(n, dealPool().filter((p) => !old.some((l) => l.id === p.id)), spot.cheap, Math.random, old.map((l) => pizzaOf(l, n)));
  if (!added.length) { n.line = before; return toast('There is nothing else that matches those filters.'); }
  lastDeal = { id: n.id, lines: added, said: 'Dealt again.', undo: () => { n.line = before; lastDeal = { id: n.id, lines: old }; touch(); } };
  justAdded = added;
  cue('deal');
  touch();
}

/* ---------- optimise: suggestions only, you accept each one ---------- */
const thriftAim = { by: 'cost' };
function cheaperSwaps(n, z = shopping(n)) {
  return z.rows.filter((r) => !r.home && !r.got).flatMap((r) => (FOODS[r.k]?.w || []).filter((k) => isFood(k)).map((to) => ({ from: r.k, to, save: swapSaving(n, r.k, to) }))).filter((x) => x.save > 0.5).sort((a, b) => b.save - a.save).filter((x, j, a) => a.findIndex((y) => y.from === x.from) === j).slice(0, 4);
}
function optimise(n) {
  sheet('Optimise this night', () => {
    const by = priced() ? thriftAim.by : 'items', z = shopping(n), aim = aimFor(n), ideas = thrift(n, by), swaps = priced() ? cheaperSwaps(n, z) : [];
    const swapIn = (x) => { const was = n.line[x.j]; n.line[x.j] = line(x.p); justAdded = [n.line[x.j]]; cue('flip'); touch(); toast('Swapped in ' + x.p.name + '.', () => { n.line[x.j] = was; touch(); }); };
    return html`${priced() ? segments([['cost', 'Lower cost'], ['items', 'Fewer ingredients']], by, (v) => { thriftAim.by = v; drawSheet(); }, 'What to aim for') : ''}
      ${wells([priced() && ['Shopping list', cash(z.toBuy), z.toBuy <= aim ? 'good' : 'bad'], ['Toppings to buy', toppingsToBuy(n, z)]])}
      ${priced() ? field('My aim for the shopping list', 'naim', aim, { unit: '$', min: 0, fn: (v) => { n.aim = clamp(v, 0, 1e5); touch(); }, hint: 'Only a guide. It never stops you picking anything.' }) : ''}
      ${ideas.length || swaps.length ? html`<p class="tiny">Nothing changes unless you press a button.</p>` : note('This menu is already about as lean as it gets.', 'good')}
      ${ideas.map((x) => { const old = pizzaOf(n.line[x.j], n).name; return html`<div class="idea">${pie(x.p)}<div><b>${x.p.name}</b> instead of ${old}<small>${ing(x.p).join(', ')}</small><small class="gain">${[priced() && x.save >= 0.5 ? 'Saves ' + cash(x.save) : '', x.fewer > 0 ? plural(x.fewer, 'thing') + ' fewer to buy' : ''].filter(Boolean).join(', ')}</small></div>${btn('Swap', () => swapIn(x), { cls: 'mini gold', label: 'Swap ' + old + ' for ' + x.p.name })}</div>`; })}
      ${swaps.map((x) => html`<div class="idea"><span></span><div><b>${x.to}</b> instead of ${x.from}<small class="gain">Saves ${cash(x.save)}, on every pizza that has it</small></div>${btn('Use it', () => { n.swap ??= {}; n.swap[x.from] = x.to; cue('flip'); touch(); toast('Using ' + x.to + ' tonight.', () => { delete n.swap[x.from]; touch(); }); }, { cls: 'mini gold', label: 'Use ' + x.to + ' in place of ' + x.from })}</div>`)}`;
  });
}

/* Change one pizza for this night only. */
function tweak(n, l) {
  const src = by(l.id), set = (items) => { l.mod = items; save(); drawSheet(); };
  sheet(() => pizzaOf(l, n).name, () => {
    const p = pizzaOf(l, n), j = n.line.indexOf(l);
    return html`<div class="detail"><div class="left">${card(p, { cls: 'large', click: null, sub: p.shop })}<div class="row">${btn('Earlier', () => { moveLine(n, j, j - 1); }, { ic: 'left', cls: 'mini', off: j < 1 })}${btn('Later', () => { moveLine(n, j, j + 1); }, { ic: 'right', cls: 'mini', off: j >= n.line.length - 1 })}${src && !src.missing ? btn('Recipe card', () => detail(src), { ic: 'cards', cls: 'mini' }) : ''}</div></div>
      <div class="right"><p>Changes here are for ${n.name} only. The recipe card stays as it is.</p>${toppingRows(p.ingredients, set)}${wells([priced() && ['This pizza', cash(linePrice(l, n))], ['On the base', round(sum(p.ingredients.map((x) => x[1])), 0) + ' g']])}
      <div class="row">${btn('Add a topping', () => pickTopping((k) => { const items = clone(p.ingredients), had = items.find((x) => x[0] === k); if (had) had[1] += usual(k); else items.push([k, usual(k)]); set(items); }), { ic: 'plus', cls: 'gold' })}${l.mod ? btn('Back to the card', () => { delete l.mod; save(); drawSheet(); }, { ic: 'undo' }) : ''}${l.mod ? btn('Keep as my recipe', () => { editPizza({ ...p, name: p.name, changed: undefined }); }, { ic: 'save' }) : ''}</div></div></div>`;
  }, { cls: 'wide', onClose: () => setTimeout(refresh) });
}

/* ---------- 2. shop ---------- */
function shopStep(n) {
  if (!n.line.length) return ['', nothing('Nothing to buy yet', 'Pick some pizzas first, and the list writes itself.', btn('To the menu', () => show('nights', n.id, 'menu'), { ic: 'cards', cls: 'gold' }), 'ledger')];
  const z = shopping(n), order = ['Vegetables', 'Fruit', 'Herbs', 'Deli', 'Meat', 'Seafood', 'Cheese', 'Dairy', 'Sauces', 'Pantry', 'Nuts', 'Flour', 'Baking'], buying = z.rows.filter((r) => !r.home), have = z.rows.filter((r) => r.home);
  const aisles = [...new Set(buying.map((r) => r.aisle))].sort((a, b) => (order.indexOf(a) + 99) % 99 - (order.indexOf(b) + 99) % 99);
  const swaps = priced() ? cheaperSwaps(n, z) : [], done = priced() ? Object.entries(n.swap || {}) : [];
  const text = () => aisles.map((a) => a.toUpperCase() + '\n' + buying.filter((r) => r.aisle === a && !r.got).map((r) => '- ' + r.k + ': ' + r.packs + ' x ' + r.pack + ' g (need ' + round(r.g, 0) + ' g)').join('\n')).filter((s) => s.includes('- ')).join('\n\n') + (priced() ? '\n\nTotal: ' + cash(z.toBuy) : '');
  const haveIt = (r, yes) => { n.home ??= {}; if (yes) n.home[r.k] = true; else delete n.home[r.k]; cue(yes ? 'tick' : 'untick'); touch(); toast(yes ? r.k + ' is now under "Already at home".' : r.k + ' is back on the list.', () => haveIt(r, !yes)); };
  const row = (r) => html`<li class="${r.home ? 'home' : r.got ? 'got' : ''}"${ctx(() => [[r.home ? 'Put back on the list' : 'Already at home', () => haveIt(r, !r.home), r.home ? 'undo' : 'tick'], priced() && ['Change the price', () => editProduct(r.k), 'cart']])}>${r.home ? html`<span class="tick"><span><b>${r.k}</b><small>${r.who.length > 3 ? plural(r.who.length, 'pizza') : r.who.join(', ')}</small></span></span>` : tickbox(html`<b>${r.k}</b><small>${r.who.length > 3 ? plural(r.who.length, 'pizza') : r.who.join(', ')}</small>`, 'got-' + slug(r.k), r.got, (v) => { n.checks ??= {}; if (v) n.checks[r.k] = true; else delete n.checks[r.k]; cue(v ? 'tick' : 'untick'); touch(); })}<span class="num need">${grams(r.g)}</span><span class="num packs">${r.home ? '' : r.packs + ' × ' + (r.pack >= 1000 ? r.pack / 1000 + ' kg' : r.pack + ' g')}</span>${r.home || !priced() ? html`<span></span>` : html`<button type="button" class="num cost textlink" title="Change the price" aria-label="Change the price of ${r.k}, now ${cash(r.buy)}"${on(() => editProduct(r.k))}>${cash(r.buy)}</button>`}${btn(r.home ? 'Need it' : 'Have it', () => haveIt(r, !r.home), { cls: 'mini', label: (r.home ? 'Put back on the list: ' : 'Already at home: ') + r.k })}</li>`;
  return [html`${slab(html`${wells([priced() && ['Total to buy', cash(z.toBuy), 'gold'], priced() && ['Used on the night', cash(z.used)], ['Still to get', z.left], ['At home', have.length]])}${priced() ? html`<p class="tiny">The total buys whole packs. "Used on the night" counts only the grams that go on the pizzas.</p>` : ''}`)}
      ${swaps.length || done.length ? slab(html`<h3>Cheaper swaps</h3>${done.map(([a, b]) => html`<div class="swap"><span>${b} for ${a}</span>${btn('Undo', () => { delete n.swap[a]; touch(); }, { ic: 'undo', cls: 'mini' })}</div>`)}${swaps.map((x) => html`<div class="swap"><span>${x.to} for ${x.from}<small>saves ${cash(x.save)}</small></span>${btn('Swap', () => { n.swap ??= {}; n.swap[x.from] = x.to; cue('flip'); touch(); }, { cls: 'mini', label: 'Use ' + x.to + ' in place of ' + x.from })}</div>`)}`) : ''}
      <div class="stackrow">${btn('Copy list', async () => { try { await navigator.clipboard.writeText(text()); toast('List copied. Paste it into a message or note.'); } catch { sheet('Shopping list', () => html`<textarea rows="16" readonly data-first>${text()}</textarea>`, { cls: 'small' }); } }, { ic: 'note' })}${btn('Print list', () => print(), { ic: 'print' })}${btn('To the dough', () => show('nights', n.id, 'dough'), { ic: 'right', cls: 'red' })}</div>`,
    paper(html`<header class="paperhead"><h2>Shopping list</h2><p>${n.name}, ${when(n.date)}. ${plural(n.line.length, 'pizza')}.</p></header>${aisles.map((a) => html`<section class="aisle"><h3>${a}</h3><ul class="shoplist">${buying.filter((r) => r.aisle === a).map(row)}</ul></section>`)}
      <p class="shoptotal"><span>Total shopping list: ${plural(buying.length, 'thing')}</span>${priced() ? html`<b class="num">${cash(z.toBuy)}</b>` : ''}</p>
      ${have.length ? html`<section class="aisle athome"><h3>Already at home</h3><ul class="shoplist">${have.map(row)}</ul></section>` : ''}
      ${priced() ? html`<p class="tiny">Most prices are our estimates until you type in your own. Click a price to change it. ${btn('Open the price list', () => show('prices'), { cls: 'mini', ic: 'cart' })}</p>` : ''}`, 'receipt wide')];
}

/* ---------- 3. dough ---------- */
function doughStep(n) {
  if (usesFrozen(n)) return ['', nothing('Dough is sorted', 'This one uses a ready-made ball. Give it 2 to 3 hours on the bench before stretching.', '', 'sleep')];
  const d = nightDough(n), options = [['', 'Keep: ' + n.d.title], ['lab', 'Dough Lab: ' + active().title], ...PRESETS.map((p, j) => ['p' + j, 'Style: ' + p[0]]), ...S.saved.map((s, j) => ['s' + j, 'Saved: ' + s.title])];
  return [html`${slab(html`${choose('Dough for this night', 'nd', options, '', (v) => { if (!v) return; const pick = v === 'lab' ? active() : v[0] === 'p' ? preset(Number(v.slice(1))) : S.saved[Number(v.slice(1))]; n.d = { ...scale(clone(pick), Math.max(1, n.line.length || n.count)), method: v[0] === 'p' ? n.d.method : pick.method, time: n.date }; touch(); toast('Now using ' + n.d.title + '.'); })}${choose('When to ball', 'nmethod', METHODS, n.d.method || 'Bulk', (v) => { n.d.method = v; touch(); })}${wells([['Balls', d.count], ['Each', round(calc(d).ball, 0) + ' g'], priced() && ['Dough cost', cash(amount(calc(d).a))]])}
      <div class="fields two">${field('Room', 'nroom', n.d.room, { unit: '°C', min: 1, max: 45, fn: (v) => { if (v) { n.d.room = clamp(v, 1, 45); touch(); } } })}${field('Total hours', 'nhours', n.d.hours, { unit: 'h', min: 1, max: 168, fn: (v) => { if (v) { n.d.hours = clamp(v, 1, 168); touch(); } } })}</div>${btn('Change it in the Dough Lab', () => { S.lab = clone(d); labFor = n.id; save(); show('lab'); }, { ic: 'dough', cls: 'full' })}`)}${learnNote(n.d, (dose) => { n.d.calc = 'Manual'; n.d.dose = round(dose, 4); touch(); })}<div class="stackrow">${btn('Add to calendar', () => calendar(d, n.name), { ic: 'nights' })}${btn('Print', () => print(), { ic: 'print' })}${btn(priced() ? 'Scores and costs' : 'Scores', () => show('nights', n.id, 'remember'), { ic: 'right', cls: 'red' })}</div>`,
    html`<div class="twoup">${paper(html`<h2>Weigh out</h2>${weighSlip(d)}`)}${paper(html`<h2>Timetable</h2>${timeline(d)}`)}</div>`];
}

/* ---------- photos and scores ---------- */
function takePhoto(l) {
  const f = document.createElement('input');
  f.type = 'file'; f.accept = 'image/*';
  f.onchange = () => f.files[0] && keepPhoto(l, f.files[0]);
  f.click();
}
async function keepPhoto(l, file) {
  try {
    const pic = await createImageBitmap(file, { imageOrientation: 'from-image' }), k = Math.min(1, 1100 / Math.max(pic.width, pic.height)), c = document.createElement('canvas');
    c.width = Math.round(pic.width * k); c.height = Math.round(pic.height * k);
    c.getContext('2d').drawImage(pic, 0, 0, c.width, c.height);
    l.photo = c.toDataURL('image/jpeg', 0.84);
    cue('stamp');
    touch();
  } catch { toast('That file is not a photo this app can read. Try a JPG or PNG.'); }
}
const rater = (v, fn, name) => html`<div class="rater" role="group" aria-label="Score for ${name}">${Array.from({ length: 10 }, (_, j) => html`<button type="button" class="${j < v ? 'on' : ''}" aria-label="${j + 1} out of 10" aria-pressed="${j + 1 === v ? 'true' : 'false'}"${on(() => { cue('stamp'); fn(j + 1 === v ? 0 : j + 1); })}>${j + 1}</button>`)}</div>`;
const photoBox = (l, name) => html`<div class="photobox" data-drop="1"${onDrop((e) => { e.preventDefault(); const f = e.dataTransfer.files[0]; if (f) keepPhoto(l, f); })}>${l.photo ? html`<img src="${l.photo}" alt="Your ${name}">${btn('Change', () => takePhoto(l), { cls: 'mini', ic: 'camera' })}${btn('Remove', () => { const was = l.photo; l.photo = ''; touch(); toast('Photo removed.', () => { l.photo = was; touch(); }); }, { cls: 'mini', ic: 'x' })}` : btn('Add a photo', () => takePhoto(l), { ic: 'camera' })}</div>`;

/* ---------- 4. remember ---------- */
const READY = [['under', 'Too tight'], ['right', 'Just right'], ['over', 'Too soft']];
const setGas = (n) => { if (Number.isFinite(n.gasBefore) && Number.isFinite(n.gasAfter) && n.gasBefore >= n.gasAfter) n.gas = round(n.gasBefore - n.gasAfter, 3); };
const resultRow = (n, l, j) => { const p = pizzaOf(l, n); return paper(html`<div class="resulthead">${l.photo ? '' : pie(p)}<div><h3>${p.name}</h3><p>${p.shop}${l.secs ? ', ' + l.secs + ' s in the oven' : ''}</p></div>${priced() ? html`<b class="num">${cash(n.done ? l.price : linePrice(l, n))}</b>` : ''}</div>${photoBox(l, p.name)}${rater(l.rate, (v) => { l.rate = v; touch(); }, p.name)}<label class="field"><span class="lab">Note</span><textarea id="note${j}" rows="2"${onInput((e) => { l.note = e.target.value; save(); })}>${l.note}</textarea></label>${field('Stone temperature', 'temp' + j, l.temp, { unit: '°C', fn: (v) => { l.temp = v; save(); } })}
    ${n.done ? html`<details><summary>Exactly what went on it</summary>${table(['Item', '>Grams', priced() && '>Cost'].filter((x) => x !== false), (l.prices || []).map(([k, g, v]) => [k, grams(g), priced() && cash(v)].filter((x) => x !== false)))}</details>` : btn('We did not make this', () => { n.line.splice(j, 1); touch(); toast(p.name + ' taken off.', () => { n.line.splice(j, 0, l); touch(); }); }, { cls: 'mini', ic: 'x' })}`, 'result'); };
const doughAfter = (n) => slab(html`<h3>How was the dough?</h3>${segments(READY, n.ready || '', (v) => { if (n.ready === v) delete n.ready; else n.ready = v; touch(); }, 'Dough')}<p class="tiny">Two or more answers and the Dough Lab starts suggesting a better yeast amount for days like this.</p>${field('Dough temperature after mixing', 'dtemp', n.temp || '', { unit: '°C', fn: (v) => { n.temp = v; save(); } })}<label class="field"><span class="lab">Notes on the night</span><textarea id="nnotes" rows="4"${onInput((e) => { n.notes = e.target.value; save(); })}>${n.notes || ''}</textarea></label>`);
function rememberStep(n) {
  const money = () => wells([['Ingredients', cash(nightFood(n))], ['Gas', cash(gasCost(n))], ['Total', cash(nightFood(n) + gasCost(n)), 'gold'], ['Each pizza', cash((nightFood(n) + gasCost(n)) / Math.max(1, n.line.length))], ['Each person', cash((nightFood(n) + gasCost(n)) / Math.max(1, n.people))]]), again = () => { save(); redraw('money', money); };
  return [html`${priced() ? slab(html`<h3>What it cost</h3><div id="money" data-sub>${money()}</div>${field('Gas used', 'gas', n.gas ?? '', { unit: 'kg', hint: n.gas === undefined ? 'Guessing ' + round(gasKg(n), 2) + ' kg' : 'From your scale', fn: (v) => { if (v === '') delete n.gas; else n.gas = clamp(v, 0, 100); again(); } })}<details><summary>Work it out from the bottle</summary><div class="fields two">${field('Before', 'gb', n.gasBefore ?? '', { unit: 'kg', fn: (v) => { if (v === '') delete n.gasBefore; else n.gasBefore = clamp(v, 0, 100); setGas(n); const g = $('#gas'); if (g) g.value = n.gas ?? ''; again(); } })}${field('After', 'ga', n.gasAfter ?? '', { unit: 'kg', fn: (v) => { if (v === '') delete n.gasAfter; else n.gasAfter = clamp(v, 0, 100); setGas(n); const g = $('#gas'); if (g) g.value = n.gas ?? ''; again(); } })}</div></details>`) : ''}
      ${doughAfter(n)}
      ${btn('Close the night', async () => { if (!n.line.length) return toast('There is nothing to keep. Delete the night instead.'); archive(n); save(true); cue('finish'); show('nights', n.id); toast('Kept in your journal, with the recipes as they were tonight.'); }, { ic: 'tick', cls: 'gold big full', off: !n.line.length })}`,
    n.line.length ? html`<div class="results">${n.line.map((l, j) => resultRow(n, l, j))}</div>` : nothing('No pizzas on this night', 'Pick them in Menu, or delete this night with Edit.', '', 'sleep')];
}
function recap(n) {
  const scores = n.line.filter((l) => l.rate), best = [...scores].sort((a, b) => b.rate - a.rate)[0];
  return screen(html`<section class="slab title"${ctx(() => nightMenu(n).slice(1))}><h1>${n.name}</h1><p>${when(n.date)}<br>${plural(n.people, 'person', 'people')}, ${plural(n.line.length, 'pizza')}</p><div class="row">${btn('All nights', () => show('nights'), { ic: 'left', cls: 'mini' })}${btn('Print', () => print(), { ic: 'print', cls: 'mini' })}${btn('Delete', () => dropNight(n), { ic: 'bin', cls: 'mini' })}</div></section>
    ${btn('Do this one again', () => startNight({ name: n.name, d: n.d, people: n.people, target: [...n.target], line: n.line.map((l) => { const p = by(l.id), x = line(p || l.snapshot, true); if (p && l.snapshot && JSON.stringify(p.ingredients) !== JSON.stringify(l.snapshot.ingredients)) x.mod = clone(l.snapshot.ingredients); return x; }).filter((x) => by(x.id)) }), { ic: 'repeat', cls: 'gold big full' })}
    ${priced() || best ? slab(html`${wells([...(priced() ? [['Total', cash(n.total), 'gold'], ['Ingredients', cash(n.total - n.gasPaid)], ['Gas', cash(n.gasPaid)], ['Each pizza', cash(n.total / Math.max(1, n.line.length))], ['Each person', cash(n.total / Math.max(1, n.people))]] : []), best ? ['Best score', best.rate + '/10'] : null])}`) : ''}
    ${doughAfter(n)}${slab(html`<h3>Dough used</h3><p>${usesFrozen(n) ? 'Ready-made ball' : n.source || n.d.title}, ${n.d.h}% water, ${n.d.hours} h, ${n.d.room}°C room</p><details><summary>Weights</summary>${table(['Item', '>Grams'], calc(scale(n.d, Math.max(1, n.line.length))).a.map(([k, g]) => [k, grams(g)]))}</details>${btn('Load in the Dough Lab', () => { S.lab = { ...scale(clone(n.d), Math.max(1, n.line.length)), time: tonight(n.d.hours) }; save(); show('lab'); }, { ic: 'dough', cls: 'mini' })}`)}`,
    html`<div class="results">${n.line.map((l, j) => resultRow(n, l, j))}</div>`, 'cloth');
}
