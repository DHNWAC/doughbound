'use strict';
/* The sums behind everything: food facts, dough, cost, the menu dealer, shopping and archiving.
   No page code in here, so the tests can run it on its own. Reads the saved state from S. */

const sum = (a) => a.reduce((x, y) => x + y, 0),
  round = (n, d = 1) => Number(Number(n).toFixed(d)),
  clamp = (n, lo, hi) => Math.min(hi, Math.max(lo, Number(n) || 0)),
  clone = (x) => structuredClone(x),
  uid = () => (crypto.randomUUID ? crypto.randomUUID() : 'x' + Date.now().toString(36) + Math.random().toString(36).slice(2)),
  own = (o, k) => o != null && Object.prototype.hasOwnProperty.call(o, k),
  words = (s) => String(s || '').split(',').map((z) => z.trim().toLowerCase()).filter(Boolean),
  HOUR = 36e5;

/* ---------- time ---------- */
const stamp = (d) => { d = new Date(d); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 16); };
function tonight(lead = 0) {
  const d = new Date();
  d.setHours(19, 0, 0, 0);
  while (d < Date.now() + lead * HOUR) d.setDate(d.getDate() + 1);
  return stamp(d);
}

/* ---------- saved state ---------- */
const blank = () => ({
  version: 1, favs: [], recipes: [], nights: [], products: {}, logs: [], priceLog: [], saved: [], frozen: [],
  likes: 'Prawns, Capsicum, Eggplant', dislikes: '', sound: true, gas: 34.9, kg: 8.5, preferred: 'Caputo Pizzeria',
  ambience: false, gear: [], lab: null,
  // added in version 2 of the app. The old app ignores these, so its backups and this one stay compatible.
  sauces: [], diet: {}, house: { cool: 1.5, warm: 0.75, at: 26 }, turnEvery: 25, bakeFor: 90, bigText: false, calm: false, hidePrices: false,
});
let S = blank();

/* ---------- pizzas and ingredients ---------- */
const all = () => [...S.recipes, ...MENU],
  menuById = new Map(MENU.map((p) => [p.id, p])),
  by = (id) => S.recipes.find((p) => p.id === id) || menuById.get(id),
  lost = (id, name) => ({ id, name: name || 'Recipe no longer here', shop: 'My kitchen', city: '', style: '', ingredients: [], notes: '', finish: '', missing: true }),
  FALLBACK = [100, 2, 120, 5, 12, 6, 250, 2, 2, 1],
  prod = (k) => (own(S.products, k) ? S.products[k] : own(PRODUCTS, k) ? PRODUCTS[k] : FALLBACK),
  names = () => [...new Set([...Object.keys(PRODUCTS), ...Object.keys(S.products)])].sort((a, b) => a.localeCompare(b)),
  isFood = (k) => own(S.products, k) || own(PRODUCTS, k),
  ing = (p) => p.ingredients.map((x) => x[0]),
  toppingNames = () => names().filter((k) => (FOODS[k]?.s || 'top') !== 'dough' && k !== 'Vodka'),
  isMine = (p) => S.recipes.includes(p) || p.shop === 'My kitchen',
  isFav = (p) => S.favs.includes(p.id),
  searchText = (p) => (p.name + ' ' + p.city + ' ' + p.shop + ' ' + p.style + ' ' + ing(p).join(' ')).toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, ''),
  mentions = (p, q) => ing(p).join(', ').toLowerCase().includes(String(q).toLowerCase());

/* What is in a food. Yours wins, then a home-made batch (worked out from what went in), then the book. */
function facts(k, seen = []) {
  if (own(S.diet, k)) return { f: S.diet[k], s: FOODS[k]?.s || 'top', a: FOODS[k]?.a || 'My kitchen', mine: true };
  const batch = [...(S.sauces || [])].reverse().find((x) => x[0] === k) || (!own(FOODS, k) && SAUCES.find((x) => x[0] === k));
  if (batch && own(S.products, k) && !seen.includes(k)) {
    const parts = batch[2].map(([n]) => facts(n, [...seen, k]));
    return { f: [...new Set(parts.map((x) => (x.unknown ? 'u' : x.f)).join('').replace(/\?/g, ''))].join(''), s: FOODS[k]?.s || 'base', a: 'Sauces', batch: true };
  }
  if (own(FOODS, k)) return FOODS[k];
  return { f: 'u', s: 'top', a: 'My kitchen', unknown: true };
}
function diet(p) {
  const list = ing(p).map((k) => [k, facts(k)]), any = (c) => list.some(([, x]) => x.f.includes(c));
  const unknown = any('u') || p.missing || !list.length, pork = any('p'), meat = pork || any('m'), fish = any('f') || any('s'),
    dairy = any('d'), nuts = any('n');
  const checks = [];
  for (const [k, x] of list) {
    if (x.f.includes('u')) checks.push([k, 'You have not said what is in this one.' + (typeof store !== 'undefined' && store.guest ? '' : ' Set it in Prices.')]);
    else {
      if (x.f.includes('?')) checks.push([k, k === 'Meatballs' ? 'Often a pork and beef mix. Treated as pork until you check.' : /sausage/i.test(k) ? 'Meat, casing and fillers change by brand. Read the pack.' : 'Contents change by brand. Read the label.']);
      if (x.f.includes('r') && !meat) checks.push([k, 'Traditionally made with animal rennet, so some vegetarians avoid it.']);
    }
    if (x.f.includes('n')) checks.push([k, 'Contains or may contain nuts.']);
  }
  return {
    vegetarian: !unknown && !meat && !fish, porkFree: !unknown && !pork, seafood: fish, shellfish: any('s'), pescatarian: !unknown && fish && !meat,
    dairyFree: !unknown && !dairy, vegan: !unknown && !meat && !fish && !dairy && !any('e') && !any('b'), nuts, spicy: any('h'), unknown, checks,
  };
}
const DIET_LABELS = { vegetarian: 'Vegetarian', porkFree: 'Pork-free', seafood: 'Seafood', vegan: 'Vegan', pescatarian: 'Pescatarian', dairyFree: 'Dairy-free', shellfish: 'Shellfish', spicy: 'Spicy', nuts: 'Nuts' };
const tags = (p) => { const d = diet(p); return Object.entries(DIET_LABELS).filter(([k]) => d[k]).map(([, v]) => v); };

/* Which base a pizza has decides its card colour and how it is built. */
const STAPLES = new Set(['Tomato sauce', 'Mozzarella', 'Fior di latte', 'Bocconcini', 'Olive oil', 'Oregano', 'Garlic', 'Basil']);
function baseOf(p) {
  const a = ing(p), has = (...k) => k.some((x) => a.includes(x));
  if (has('Biscoff', 'Hazelnut spread')) return 'sweet';
  if (has('BBQ sauce', 'Hoisin sauce')) return 'bbq';
  if (has('Vodka sauce')) return 'vodka';
  if (has('Tomato sauce') || a.some((k) => /tomato sauce|passata|quick tomato/i.test(k))) return 'tomato';
  if (has('Pesto') || a.some((k) => /pesto/i.test(k))) return 'pesto';
  if (has('Buffalo sauce', 'Hot sauce', 'Peri peri', 'Satay sauce', 'Tandoori paste', 'Sweet chilli sauce', 'Chipotle')) return 'spice';
  if (has('White sauce', 'Cream', 'Garlic sauce', 'Mascarpone', 'Ranch')) return 'white';
  if (has('Pumpkin cream')) return 'pumpkin';
  return 'oil';
}

/* ---------- cooking notes ---------- */
const OILY = /salami|pepperoni|chorizo|nduja|sausage|bacon|pancetta|guanciale/i, WET = /mozzarella|latte|bocconcini|ricotta|tomato$|pineapple|zucchini|spinach|mushroom|prawn|clam|mussel|seafood|calamari/i;
function isAfter(p, k) {
  const listed = String(p.finish || '').split(',').map((x) => x.trim().toLowerCase());
  return facts(k).s === 'after' || listed.includes(k.toLowerCase());
}
function prepWords(k) {
  const own_ = [...(S.sauces || [])].reverse().find((x) => x[0] === k) || (own(S.products, k) && SAUCES.find((x) => x[0] === k));
  return (own_ && own_[3]) || FOODS[k]?.p || '';
}
/* Turns a list of toppings into the job in front of you: ahead, on the bench, in the oven, after. */
function method(p) {
  const before = p.ingredients.filter(([k]) => !isAfter(p, k)), after = p.ingredients.filter(([k]) => isAfter(p, k));
  const order = (k) => { const s = facts(k).s, a = facts(k).a; return s === 'base' ? 0 : /parmesan|grana|pecorino/i.test(k) ? 1 : a === 'Cheese' ? 2 : a === 'Vegetables' || a === 'Pantry' || a === 'Fruit' ? 3 : a === 'Meat' || a === 'Seafood' ? 4 : a === 'Deli' ? 5 : 6; };
  before.sort((x, y) => order(x[0]) - order(y[0]));
  const ahead = p.ingredients.filter(([k]) => prepWords(k) && !['Parmesan', 'Grana Padano', 'Mozzarella', 'Olive oil', 'Oregano'].includes(k)).map(([k]) => [k, prepWords(k)]);
  const load = sum(before.map((x) => x[1])), wet = before.filter(([k]) => WET.test(k)).length, base = baseOf(p), tips = [];
  if (!before.length || (before.length === 1 && facts(before[0][0]).s === 'base' && /Biscoff|Hazelnut/.test(before[0][0]))) tips.push('Prick the centre with a fork, brush with oil and bake it plain.');
  if (load > 235) tips.push('That is ' + round(load, 0) + ' g on one base, which is a lot for a thin centre. Go lighter, or turn the flame down and give it longer.');
  else if (wet >= 3) tips.push('Three or more wet toppings. Pat everything dry and leave the centre thinner than the edges.');
  if (base === 'bbq' || ing(p).some((k) => /honey|sweet chilli|hoisin/i.test(k) && !isAfter(p, k))) tips.push('Sugar in the sauce darkens early. Drop the flame a little and turn sooner.');
  if (base === 'oil' && before.length) tips.push('No sauce to protect the base, so oil it right out to the rim line.');
  if (before.some(([k]) => OILY.test(k)) && before.filter(([k]) => OILY.test(k)).length > 2) tips.push('Plenty of fat here. Go easy on the cheese so it does not swim.');
  if (/detroit|pan|sicilian|grandma/i.test(p.style)) tips.push('The original is a pan pizza. This is a thin Koda version unless you use a pan dough and a much lower flame.');
  return { ahead, before, after, tips, load };
}

/* ---------- money and nutrition ---------- */
const price = (k, g) => (g * prod(k)[1]) / prod(k)[0],
  amount = (a) => sum(a.map(([k, g]) => price(k, g))),
  nuts = (a) => Array.from({ length: 8 }, (_, j) => sum(a.map(([k, g]) => (prod(k)[j + 2] * g) / 100))),
  NUTRIENTS = ['Energy (kcal)', 'Protein (g)', 'Carbs (g)', 'Fat (g)', 'Sodium (mg)', 'Sugars (g)', 'Saturated fat (g)', 'Fibre (g)'],
  priceKind = (k) => (own(S.products, k) ? 'yours' : prod(k)[11] && /reference/.test(prod(k)[11]) ? 'looked up' : 'estimate');

/* ---------- dough ---------- */
const FLOURS = ['Caputo Pizzeria', 'Lighthouse Tipo 00', 'Bread flour', 'Wholemeal flour', 'Plain flour'];
const base = () => ({
  title: 'Overnight Neapolitan', flour: S.preferred, flour2: 'Lighthouse Tipo 00', blend: 0, weight: 274.41666667, count: 6, h: 62.5, salt: 2, oil: 0,
  yeast: 'Instant dry yeast', dose: 0.15, starter: 20, calc: 'House rule', room: 25, cold: 0, fridge: 4, hours: 23, proof: 6, mix: 'Hand', target: 24,
  ft: 23, water: 5, friction: 4, time: tonight(23), pre: 0, preH: 100, preTime: 12, mode: 'Flour weight', grams: 1000,
});
/* title, hydration, hours, cold hours, ball g, salt, oil, preferment %, its hydration, its hours, one plain line */
const PRESETS = [
  ['Overnight Neapolitan', 62.5, 23, 0, 274.42, 2, 0, 0, 100, 12, 'Your house dough. Mix at 8 pm, bake at 7 pm the next day.'],
  ['Same day', 63, 7, 0, 260, 2.5, 0, 0, 100, 12, 'Started at lunch, ready for dinner. Less flavour, still good.'],
  ['Contemporary', 70, 48, 40, 275, 2.7, 0, 0, 100, 12, 'Wetter and two days in the fridge. Big airy rim.'],
  ['New York', 63, 48, 42, 255, 2.4, 2, 0, 100, 12, 'A little oil and a cold rest. Folds without cracking.'],
  ['Detroit pan', 73, 24, 19, 400, 2.3, 3, 0, 100, 12, 'Needs a deep pan and a gentler oven than the Koda gives you flat out.'],
  ['Roman tonda', 57, 20, 14, 200, 2.5, 2, 0, 100, 12, 'Small, dry and thin. Roll it out for a crisp base.'],
  ['New Haven', 66, 24, 18, 250, 2.5, 0, 0, 100, 12, 'Thin, chewy and well charred.'],
  ['Sicilian', 72, 24, 17, 450, 2, 3, 0, 100, 12, 'Thick and soft. Needs an oiled pan.'],
  ['Poolish', 66, 24, 5, 270, 2.6, 0, 30, 100, 12, 'A loose starter batter made the night before. Light and fragrant.'],
  ['Biga', 68, 26, 4, 270, 2.5, 0, 40, 45, 12, 'A stiff starter dough made the night before. Strong and airy.'],
  ['Sourdough', 67, 25, 16, 265, 2.4, 0, 0, 100, 12, 'Raised by your own starter. Watch the dough, not the clock.'],
];
function preset(j) {
  if (!j) return base();
  const [title, h, hours, cold, weight, salt, oil, pre, preH, preTime] = PRESETS[j];
  return {
    ...base(), time: tonight(hours), title, h, hours, cold, weight, salt, oil, pre, preH, preTime,
    yeast: title === 'Sourdough' ? 'Starter' : 'Instant dry yeast', calc: 'Estimate', mode: 'Ball weight', proof: Math.min(4, hours - cold - 1 - (pre ? 2 : 0)),
  };
}
const active = () => S.lab || base(),
  YEAST = { 'Instant dry yeast': 1, 'Active dry yeast': 1.25, 'Fresh yeast': 3 };

/* Every gram of flour and water is counted once. Starter and preferment come out of the totals, never on top. */
function calc(d) {
  const sour = d.yeast === 'Starter', k = YEAST[d.yeast] || 1, H = S.house || blank().house,
    eq = Math.max(0, d.hours - d.cold) * 2 ** ((d.room - 22) / 10) + d.cold * 2 ** ((d.fridge - 22) / 10),
    estimate = k * Math.min(0.9, 1.1 / Math.max(1, eq)),
    house = ((d.room >= H.at ? H.warm : H.cool) / 10) * k,
    dose = sour ? 0 : d.calc === 'Manual' ? d.dose : d.calc === 'Estimate' ? estimate : house,
    keep = 1 - clamp(d.loss || 0, 0, 20) / 100,
    F = d.mode === 'Ball weight' ? (d.weight * d.count) / keep / (1 + (d.h + d.salt + d.oil + dose) / 100) : d.grams,
    starter = sour ? (F * d.starter) / 100 : 0, f = F - starter / 2, w = (F * d.h) / 100 - starter / 2, y = (F * dose) / 100,
    pf = sour ? 0 : (F * (d.pre || 0)) / 100, pw = (pf * d.preH) / 100, blend = clamp(d.blend || 0, 0, 100),
    mixed = [[d.flour, f * (1 - blend / 100)], [d.flour2, (f * blend) / 100], ['Water', w], ['Salt', (F * d.salt) / 100], ['Olive oil', (F * d.oil) / 100], [d.yeast, sour ? starter : y]].filter((x) => x[1] > 0);
  const a = [];
  for (const [n, g] of mixed) { const same = a.find((x) => x[0] === n); if (same) same[1] += g; else a.push([n, g]); }
  const total = sum(a.map((x) => x[1]));
  return { F, f, w, y, a, pf, pw, total, starter, ball: (total * keep) / d.count, dose, estimate, house };
}
const scale = (d, n) => ({ ...d, count: n, weight: calc(d).ball, mode: 'Ball weight' }),
  ball = (d) => calc(d).a.map(([k, g]) => [k, g / d.count]),
  parts = (p, d = active()) => [...ball(d), ...p.ingredients],
  cost = (p, d) => amount(parts(p, d));

/* Weights for a two-platform scale: 1 g steps for big amounts, 0.1 g steps under 200 g. */
const grams = (g) => (g >= 200 ? String(Math.round(g)) : g > 0 && g < 0.05 ? '0.1' : (Math.round(g * 10) / 10).toFixed(1));
/* Three-part rule: room, flour and water average out, plus what mixing adds. */
function waterHelp(d) {
  const pre = d.pre && d.yeast !== 'Starter', k = pre ? 4 : 3, others = d.room + d.ft + d.friction + (pre ? d.room : 0), need = k * d.target - others, z = calc(d);
  const get = (others + d.water) / k, w = z.w - (pre ? z.pw : 0);
  let ice = 0;
  if (need < 3) ice = clamp((w * (d.water - need)) / (d.water + 80), 0, w);
  return { need, get, ice, possible: need > -25 };
}
/* The timetable, worked back from the first pizza, plus anything that cannot work. */
function schedule(d, now = Date.now()) {
  /* "bulk" is the long wait before the last stage: as one lump, or, when balled early, as balls at room temperature */
  const early = d.method === 'Balls', t = new Date(d.time).getTime(), pre = d.pre && d.yeast !== 'Starter' ? d.preTime : 0, bulk = d.hours - pre - (early ? 1.25 : 1) - d.cold - (early && !d.cold ? 0 : d.proof), stages = [], wrong = [], notes = [], z = calc(d);
  const push = (h, key, title, detail = '') => stages.push({ h, at: t - h * HOUR, key, title, detail });
  if (!isFinite(t)) wrong.push('Pick a day and time for the first pizza.');
  if (bulk < -0.001) wrong.push('The stages add up to ' + round(d.hours - bulk, 1) + ' hours but you have allowed ' + round(d.hours, 1) + '. Add time, or shorten the fridge time or the time ' + (early ? 'out of the fridge.' : 'as balls.'));
  if (z.pw > z.w + 1e-6) wrong.push('The preferment needs more water than the whole dough has. Lower its size or its hydration.');
  if (z.f <= 0 || z.w <= 0) wrong.push('There is more starter than the dough can hold. Lower the starter.');
  if (!wrong.length) {
    if (pre) push(d.hours, 'pre', 'Mix the preferment', round(z.pf, 0) + ' g flour, ' + round(z.pw, 0) + ' g water and all of the yeast. Cover and leave at room temperature.');
    push(d.hours - pre, 'mix', d.mix === 'Hand' ? 'Mix and knead by hand' : 'Mix in the stand mixer', d.mix === 'Hand' ? 'Flour and yeast first, then water a little at a time. Rest 10 minutes, add salt, then knead 15 to 20 minutes until smooth and springy.' : 'Flour and yeast first, then water on low. Rest 10 minutes, add salt, then mix on low until smooth. Stop to check the dough temperature.');
    const balls = 'Divide into ' + d.count + (d.count === 1 ? ' ball' : ' balls'), each = round(z.ball, 0) + ' g each. Oil lightly and cover.';
    if (early) {
      const after = d.hours - pre - 1.25;
      push(d.hours - pre - 0.25, 'rest', 'Cover and rest', 'Leave it out, covered, for one hour. Then ball it.');
      push(after, 'ball', balls, each + (d.cold ? '' : ' They now rise as balls for ' + hoursText(after) + '.'));
      if (d.cold) {
        push(d.proof + d.cold, 'cold', 'Balls into the fridge', (bulk > 0.05 ? 'After ' + hoursText(bulk) + ' on the bench. ' : '') + hoursText(d.cold) + ' at ' + d.fridge + '°C.');
        push(d.proof, 'out', 'Take the balls out', 'They need ' + hoursText(d.proof) + ' to warm up before stretching.');
      } else if (after > 3) push(Math.min(2.5, after / 2), 'check', 'Check the balls', 'Soft and puffy already? Put them in the fridge and take them out 30 to 45 minutes before stretching.');
    } else {
      push(d.hours - pre - 1, 'rest', 'Cover tightly', 'Leave it out of the sun. It rests for ' + hoursText(bulk) + '.');
      if (d.cold) push(d.proof + d.cold, 'cold', 'Into the fridge', hoursText(d.cold) + ' at ' + d.fridge + '°C.');
      push(d.proof, 'ball', balls, each);
      if (d.proof > 1.5) push(Math.min(2.5, d.proof / 2), 'check', 'Check the balls', 'Soft and puffy already? Put them in the fridge and take them out 30 to 45 minutes before stretching.');
    }
    push(0.5, 'heat', 'Light the Koda', 'Give it 25 to 30 minutes. The middle of the stone should read 380 to 450°C.');
    push(0, 'bake', 'First pizza');
    if (t - d.hours * HOUR < now - 9e5) {
      const spare = (t - now) / HOUR, fit = PRESETS.map((p, j) => [j, p[2]]).filter(([, h]) => h <= spare).sort((a, b) => b[1] - a[1])[0];
      notes.push({ late: true, spare, fit: fit ? fit[0] : -1 });
    }
  }
  if (d.calc === 'House rule' && d.yeast !== 'Starter' && (Math.abs(d.hours - 23) > 3 || d.cold > 0)) notes.push({ house: true });
  if (d.calc === 'Estimate' && d.yeast !== 'Starter') notes.push({ guess: true });
  return { stages, wrong, notes, bulk };
}
const METHODS = [['Bulk', 'Ball at the end'], ['Balls', 'Ball after 1 hour']];
const hoursText = (h) => (h < 1 ? Math.round(h * 60) + ' minutes' : round(h, 1) + (round(h, 1) === 1 ? ' hour' : ' hours'));

/* Learns from "was the dough ready?" answers for doughs like this one, with about the same yeast.
   Only suggests, never changes a recipe by itself. */
function learn(d) {
  const near = [...S.nights.filter((n) => n.done && n.ready).map((n) => ({ d: n.d, ready: n.ready })), ...S.logs.filter((l) => l.ready).map((l) => ({ d: l.d, ready: l.ready }))]
    .filter((x) => x.d.yeast === d.yeast && Math.abs(x.d.room - d.room) <= 2.5 && Math.abs(x.d.hours - d.hours) <= Math.max(3, d.hours * 0.2) && Math.abs(x.d.cold - d.cold) <= 4 && (d.yeast === 'Starter' ? Math.abs(x.d.starter - d.starter) <= 3 : Math.abs(calc(x.d).dose / calc(d).dose - 1) <= 0.12)).slice(0, 5);
  if (near.length < 2) return null;
  const score = sum(near.map((x) => (x.ready === 'over' ? 1 : x.ready === 'under' ? -1 : 0))) / near.length;
  if (Math.abs(score) <= 0.5) return near.every((x) => x.ready === 'right') ? { n: near.length, change: 0 } : null;
  return { n: near.length, change: score > 0 ? -0.2 : 0.2, dose: calc(d).dose * (score > 0 ? 0.8 : 1.2) };
}

/* ---------- pizza nights ---------- */
const line = (p, lock = false) => ({ id: p.id, rate: 0, note: '', temp: '', photo: '', cooked: false, ...(lock && { lock: true }) }),
  doneNights = () => S.nights.filter((n) => n.done),
  bakedCount = (id) => sum(doneNights().map((n) => n.line.filter((l) => l.id === id).length)),
  rating = (p) => { const a = doneNights().flatMap((n) => n.line).filter((l) => l.id === p.id && l.rate > 0); return a.length ? round(sum(a.map((l) => l.rate)) / a.length) : 0; },
  isNew = (id) => !bakedCount(id),
  liking = (p) => words(S.likes).filter((t) => mentions(p, t)).length * 3 + (isFav(p) ? 2.5 : 0) + rating(p) / 4 + (CHECKED[p.id] || !p.url ? 0.6 : 0) - words(S.dislikes).filter((t) => mentions(p, t)).length * 20;

/* The pizza a line really means tonight: finished nights are frozen in time, otherwise your edits, then the night's swaps. */
function pizzaOf(l, n) {
  if (l.snapshot) return l.snapshot;
  const p = by(l.id);
  if (!p) return lost(l.id, l.name);
  let items = l.mod || p.ingredients;
  if (n && n.swap && Object.keys(n.swap).length && !l.mod) {
    const m = new Map();
    for (const [k, g] of items) { const to = own(n.swap, k) ? n.swap[k] : k; m.set(to, (m.get(to) || 0) + g); }
    items = [...m];
  }
  return items === p.ingredients ? p : { ...p, ingredients: items, changed: true };
}
const usesFrozen = (n) => !!n.frozen || String(n.source || '').startsWith('Frozen'),
  linePrice = (l, n) => cost(pizzaOf(l, n), n.d) + (n.frozen ? n.frozen.cost - amount(ball(n.d)) : 0),
  gasKg = (n) => (Number.isFinite(n.gas) ? n.gas : 0.18 + 0.014 * n.line.length),
  gasCost = (n) => (n.done ? n.gasPaid : (gasKg(n) * S.gas) / S.kg),
  nightFood = (n) => (n.done ? n.total - n.gasPaid : sum(n.line.map((l) => linePrice(l, n))));

function nightCheck(n) {
  const d = n.line.map((l) => diet(pizzaOf(l, n))), short = Math.max(0, n.count - d.length);
  const want = [['vegetarian', 'Vegetarian', n.target[0]], ['porkFree', 'Pork-free', n.target[1]], ['seafood', 'Seafood', n.target[2]]].map(([k, label, need]) => {
    const got = d.filter((x) => x[k]).length;
    /* red only when the spots that are left can no longer make up the difference */
    return { k, label, need, got, state: got >= need ? 'ok' : need - got > short ? 'short' : 'open' };
  });
  const miss = want.filter((w) => w.got < w.need).map((w) => (w.need - w.got) + ' more ' + w.label.toLowerCase());
  if (short) miss.push(short + (short === 1 ? ' pizza still to pick' : ' pizzas still to pick'));
  return { want, miss, short, food: sum(n.line.map((l) => linePrice(l, n))) };
}
/* The numbers for a night pull each other along, so they can never contradict one another.
   target is [vegetarian, pork-free, seafood]: vegetarian pizzas count as pork-free, and are never seafood. */
function setMix(t, key, v) {
  const fit = (x, lo, hi) => Math.min(hi, Math.max(lo, Math.round(x) || 0));
  if (key === 'people') { const was = t.people; t.people = fit(v, 1, 60); key = 'count'; v = t.count + t.people - was; }
  let [veg, pork, sea] = t.target;
  if (key === 'count') t.count = fit(v, 1, 30);
  if (key === 'veg') { veg = fit(v, 0, t.count); pork = Math.max(pork, veg); sea = Math.min(sea, t.count - veg); }
  if (key === 'pork') { pork = fit(v, 0, t.count); veg = Math.min(veg, pork); }
  if (key === 'sea') { sea = fit(v, 0, t.count); veg = Math.min(veg, t.count - sea); }
  veg = Math.min(veg, t.count); sea = Math.min(sea, t.count - veg); pork = fit(pork, veg, t.count);
  t.target = [veg, pork, sea];
  return t;
}


/* How alike two pizzas are, ignoring the things nearly every pizza has. 0 = nothing shared, 1 = the same. */
function alike(a, b) {
  const x = ing(a).filter((k) => !STAPLES.has(k)), y = new Set(ing(b).filter((k) => !STAPLES.has(k)));
  if (!x.length && !y.size) return 1;
  const both = x.filter((k) => y.has(k)).length;
  return both / (x.length + y.size - both);
}

/* One list for the whole night: exact need, whole packs, and what you would save with a swap. */
function shopping(n) {
  const need = new Map();
  const put = (k, g, who) => { const r = need.get(k) || { k, g: 0, who: new Set() }; r.g += g; r.who.add(who); need.set(k, r); };
  for (const l of n.line) {
    const p = pizzaOf(l, n);
    for (const [k, g] of p.ingredients) put(k, g, p.name);
    if (!usesFrozen(n)) for (const [k, g] of ball({ ...n.d })) put(k, g, 'Dough');
  }
  const rows = [...need.values()].filter((r) => r.k !== 'Water').map((r) => {
    const z = prod(r.k), packs = Math.max(1, Math.ceil(r.g / z[0] - 1e-7)), home = !!(n.home && n.home[r.k]);
    return { ...r, who: [...r.who], pack: z[0], packPrice: z[1], packs, used: price(r.k, r.g), buy: packs * z[1], home, got: !!(n.checks && n.checks[r.k]), aisle: facts(r.k).a || 'My kitchen', kind: priceKind(r.k) };
  });
  return { rows, used: sum(rows.map((r) => r.used)), all: sum(rows.map((r) => r.buy)), toBuy: sum(rows.filter((r) => !r.home).map((r) => r.buy)), left: rows.filter((r) => !r.home && !r.got).length };
}
/* The checkout price if every use of one ingredient tonight became another. */
function swapSaving(n, from, to) {
  const now = shopping(n).toBuy, then = shopping({ ...n, swap: { ...(n.swap || {}), [from]: to }, home: n.home }).toBuy;
  return now - then;
}

/* ---------- keeping a night affordable ---------- */
const TARGETS = ['vegetarian', 'porkFree', 'seafood'];
/* The shopping total to aim for. Only a guide: nothing is ever blocked. */
const aimFor = (n) => (n.aim > 0 ? n.aim : Math.round((20 + 6 * n.count) / 5) * 5);
const doughOf = (n) => (usesFrozen(n) ? [] : ball(n.d));
/* Toppings still to be bought: the list without the dough ingredients and without what is at home. */
function toppingsToBuy(n, z = shopping(n)) {
  const dough = new Set(doughOf(n).map(([k]) => k));
  return z.rows.filter((r) => !r.home && !dough.has(r.k)).length;
}
/* Prices "these pizzas plus one more" without writing the whole list again each time. */
function basket(n, lines) {
  const dough = doughOf(n), isDough = new Set(dough.map(([k]) => k)), need = new Map(), has = (k) => k !== 'Water' && !n.home?.[k];
  for (const l of lines) for (const [k, g] of pizzaOf(l, n).ingredients) need.set(k, (need.get(k) || 0) + g);
  for (const [k, g] of dough) need.set(k, (need.get(k) || 0) + g * (lines.length + 1));
  const buy = (k, g) => { const z = prod(k); return Math.max(1, Math.ceil(g / z[0] - 1e-7)) * z[1]; };
  let total = 0, tops = 0;
  for (const [k, g] of need) if (has(k)) { total += buy(k, g); if (!isDough.has(k)) tops++; }
  return (p) => {
    let t = total, c = tops;
    const extra = new Map();
    for (const [k, g] of p.ingredients) if (has(k)) extra.set(k, (extra.get(k) || 0) + g);
    for (const [k, g] of extra) { const was = need.get(k); t += buy(k, (was || 0) + g) - (was === undefined ? 0 : buy(k, was)); if (was === undefined && !isDough.has(k)) c++; }
    return { total: t, tops: c };
  };
}
/* One-for-one swaps that would make the night cheaper (by 'cost') or need fewer things (by 'items'),
   without losing anything the night asks for. Nothing is changed here. */
function thrift(n, by = 'cost', limit = 4) {
  const now = shopping(n), tops = toppingsToBuy(n, now), on = new Set(n.line.map((l) => l.id)), never = words(S.dislikes);
  const pool = all().filter((p) => p.ingredients.length && !on.has(p.id) && baseOf(p) !== 'sweet' && !never.some((k) => mentions(p, k))).map((p) => { const q = pizzaOf({ id: p.id }, n); return { p, q, d: diet(q), like: Math.min(3, liking(p)) }; });
  const mine = n.line.map((l) => diet(pizzaOf(l, n))), got = TARGETS.map((k) => mine.filter((d) => d[k]).length), found = [];
  n.line.forEach((l, j) => {
    const price_ = basket(n, n.line.filter((x) => x !== l)), base_ = baseOf(pizzaOf(l, n));
    for (const c of pool) {
      if (!TARGETS.every((k, i) => got[i] - mine[j][k] + c.d[k] >= Math.min(got[i], n.target[i]))) continue;
      const r = price_(c.q), save = now.toBuy - r.total, fewer = tops - r.tops;
      if (by === 'cost' ? save < 0.5 : fewer < 1 || save < -2) continue;
      found.push({ j, p: c.p, save, fewer, score: (by === 'cost' ? save + fewer * 0.3 : fewer * 10 + save * 0.2) - (baseOf(c.q) === base_ ? 0 : 1.5) + c.like * 0.2 });
    }
  });
  const out = [];
  for (const x of found.sort((a, b) => b.score - a.score)) if (out.length < limit && !out.some((y) => y.j === x.j || y.p.id === x.p.id)) out.push(x);
  return out;
}
/* ---------- variety: a hand should not be the same pizza five times ---------- */
/* Toppings that look and taste the same in a hand count as one thing. */
const KIN = [[/pepperoni|salami/i, 'salami'], [/\bham$/i, 'ham'], [/prosciutto|speck/i, 'prosciutto'], [/bacon|pancetta|guanciale/i, 'bacon'], [/sausage|meatball/i, 'sausage'], [/chicken(?! ham)/i, 'chicken'], [/olives/i, 'olives'], [/onion|leek/i, 'onion']];
const kin = (k) => KIN.find(([re]) => re.test(k))?.[1] || k;
/* What nearly every pizza has, or what you would hardly notice: it never makes two pizzas different. */
const QUIET = new Set(['Water', 'Salt', 'Olive oil', 'Tomato sauce', 'Tomato', 'Cherry tomato', 'Mozzarella', 'Fior di latte', 'Bocconcini', 'Cheese blend', 'Provolone', 'Parmesan', 'Grana Padano', 'Pecorino', 'Garlic', 'Chilli']);
const PROTEIN = new Set(['Meat', 'Deli', 'Seafood']);
const seenCache = new WeakMap();
/* head is the main thing on it ('plain' when there is nothing but sauce, cheese and herbs), has is everything you notice */
function seenAs(p) {
  let v = seenCache.get(p.ingredients);
  if (v) return v;
  const seen = p.ingredients.map(([k, g]) => ({ k, g, a: facts(k).a })).filter((x) => !QUIET.has(x.k) && !['Herbs', 'Nuts', 'Sauces', 'Flour', 'Baking'].includes(x.a));
  const drizzle = /honey|syrup|balsamic|truffle|breadcrumbs|hot sauce/i, weigh = (a) => [...a].sort((x, y) => y.g - x.g)[0];
  const main = weigh(seen.filter((x) => PROTEIN.has(x.a) || x.k === 'Anchovies')) || weigh(seen.filter((x) => x.a !== 'Cheese' && x.a !== 'Dairy' && !drizzle.test(x.k))) || weigh(seen.filter((x) => x.a === 'Cheese'));
  v = {
    head: main ? kin(main.k) : 'plain', has: new Set(seen.filter((x) => !drizzle.test(x.k)).map((x) => kin(x.k))),
    meat: new Set(seen.filter((x) => PROTEIN.has(x.a)).map((x) => kin(x.k))), base: baseOf(p), bare: !main || main.a === 'Cheese', // nothing but sauce, cheese and herbs
  };
  seenCache.set(p.ingredients, v);
  return v;
}
const overlap = (a, b) => { let n = 0; for (const x of a) if (b.has(x)) n++; return n / (a.size + b.size - n || 1); };
/* two pizzas that would feel like the same one: the same main topping, mostly the same toppings, or just cheese on the same base */
const twins = (p, q) => { const a = seenAs(p), b = seenAs(q); return a.head === b.head || overlap(a.has, b.has) >= 0.5 || (a.bare && b.bare && a.base === b.base); };
function closeness(p, q) {
  const a = seenAs(p), b = seenAs(q);
  return (twins(p, q) ? 10 : 0) + 4 * overlap(a.has, b.has) + ([...a.meat].some((x) => b.meat.has(x)) ? 1.5 : 0) + (a.base === b.base ? 0.5 : 0);
}
/* Picks one of `pool` to go beside `hand`, leaning away from `before` (what was dealt last time). When the filters leave
   only look-alikes, it takes the least alike. */
function pickVaried(pool, hand, before = [], rnd = Math.random) {
  let a = pool.filter((p) => !hand.some((q) => twins(p, q)));
  if (!a.length) {
    const score = pool.map((p) => sum(hand.map((q) => closeness(p, q)))), least = Math.min(...score);
    a = pool.filter((p, j) => score[j] <= least + 0.5);
  }
  const fresh = a.filter((p) => !before.some((q) => twins(p, q)));
  if (fresh.length) a = fresh;
  /* each main topping gets a fair go, so the many ham and pepperoni pizzas do not crowd out the rest */
  const many = new Map();
  for (const p of a) many.set(seenAs(p).head, (many.get(seenAs(p).head) || 0) + 1);
  const weight = a.map((p) => 1 / Math.sqrt(many.get(seenAs(p).head)) / (1 + sum(hand.map((q) => closeness(p, q)))) ** 2);
  let r = rnd() * sum(weight);
  return a.find((p, j) => (r -= weight[j]) < 0) || a.at(-1);
}

/* Fills the empty spots from `from`, meeting what the night asks for first, and keeping the hand varied. `cheap` leans to
   what is already on the list, among pizzas that are still different. `before` is the hand being dealt again. */
function fill(n, from, cheap, rnd = Math.random, before = []) {
  const added = [];
  while (n.line.length < n.count) {
    const on = new Set(n.line.map((l) => l.id)), hand = n.line.map((l) => pizzaOf(l, n)), mine = hand.map(diet);
    let a = from.filter((p) => !on.has(p.id));
    for (const i of [0, 2, 1]) if (mine.filter((d) => d[TARGETS[i]]).length < n.target[i]) { const b = a.filter((p) => diet(pizzaOf({ id: p.id }, n))[TARGETS[i]]); if (b.length) { a = b; break; } }
    if (!a.length) break;
    let p = pickVaried(a, hand, before, rnd);
    if (cheap) {
      const price_ = basket(n, n.line), some = [p, ...Array.from({ length: 5 }, () => pickVaried(a, hand, before, rnd))];
      p = some.map((x) => [price_(pizzaOf({ id: x.id }, n)).total, x]).sort((x, y) => x[0] - y[0])[0][1];
    }
    const l = line(p);
    n.line.push(l);
    added.push(l);
  }
  return added;
}

/* Closes a night. Everything needed to read it back later is copied in, so later price or recipe edits cannot change it. */
function archive(n) {
  const gas = gasKg(n);
  n.line.forEach((l) => {
    const p = clone(pizzaOf(l, n));
    delete p.changed;
    l.snapshot = p;
    l.price = cost(p, n.d) + (n.frozen ? n.frozen.cost - amount(ball(n.d)) : 0);
    l.nut = nuts(parts(p, n.d));
    l.prices = n.frozen ? [['Ready-made dough', calc(n.d).ball, n.frozen.cost], ...p.ingredients.map(([k, g]) => [k, g, price(k, g)])] : parts(p, n.d).map(([k, g]) => [k, g, price(k, g)]);
    l.cooked = true;
  });
  n.gas = gas;
  n.gasPaid = (gas * S.gas) / S.kg;
  n.total = sum(n.line.map((l) => l.price)) + n.gasPaid;
  n.count = n.line.length;
  n.done = true;
  n.closed = stamp(Date.now());
  delete n.clock;
  if (n.frozen) S.frozen = S.frozen.filter((f) => f.id !== n.frozen.id);
  return n;
}
function newNight(o = {}) {
  const count = Math.max(1, Math.round(o.count || 6)), d = scale(o.d || active(), count);
  return { id: uid(), name: o.name || 'Pizza night', date: o.date || tonight(), people: o.people || count, count, d: { ...d, time: o.date || d.time }, target: o.target || [0, 0, 0], budget: o.budget || 0, types: o.types || 0, fresh: !!o.fresh, line: o.line || [], checks: {}, home: {}, swap: {}, notes: '', ...(o.quick && { quick: true }), ...(o.frozen && { frozen: clone(o.frozen) }), ...(o.source && { source: o.source }) };
}
const nightDough = (n) => ({ ...scale(n.d, Math.max(1, n.line.length || n.count)), time: n.date });

/* Your ingredients against a pizza. Fresh mozzarellas stand in for each other. */
const MOZZ = ['Mozzarella', 'Fior di latte', 'Bocconcini'], ALWAYS = ['Olive oil', 'Salt', 'Water'];
const missing = (p, have) => ing(p).filter((k) => !ALWAYS.includes(k) && !have.includes(k) && !(MOZZ.includes(k) && have.some((h) => MOZZ.includes(h))));
function unlocks(have, pool = all()) {
  const c = {};
  for (const p of pool) { const m = missing(p, have); if (m.length === 1) c[m[0]] = (c[m[0]] || 0) + 1; }
  return Object.entries(c).sort((a, b) => b[1] - a[1]);
}

/* What should I be doing right now? Used by the home screen. */
function nextStep(now = Date.now()) {
  const live = S.nights.filter((n) => !n.done).sort((a, b) => a.date.localeCompare(b.date));
  for (const n of live) {
    if (usesFrozen(n) || n.quick) { if (new Date(n.date).getTime() > now - 6 * HOUR) return { n, stage: { key: 'bake', title: n.quick ? pizzaOf(n.line[0] || {}, n).name : 'First pizza', at: new Date(n.date).getTime() } }; continue; }
    const s = schedule(nightDough(n), now).stages.find((x) => x.at > now - 20 * 6e4);
    if (s) return { n, stage: s };
    if (new Date(n.date).getTime() > now - 12 * HOUR) return { n, stage: { key: 'bake', title: 'Service is on', at: new Date(n.date).getTime() } };
  }
  return live.length ? { n: live[live.length - 1], old: true } : null;
}
