'use strict';
// Checks the recipe and ingredient data, and with --sync rebuilds the files the app loads.
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(root, f), 'utf8'), json = (f) => JSON.parse(read(f));
const write = (f, s) => fs.writeFileSync(path.join(root, f), s);
const str = (o) => JSON.stringify(o).replaceAll('\u2028', '\\u2028').replaceAll('\u2029', '\\u2029');
const sauces = json('data/sauces.json'), menu = json('Doughbound/recipes.json'), check = json('data/menu-check.json');
const AISLES = ['Flour', 'Tap', 'Pantry', 'Baking', 'Sauces', 'Dairy', 'Cheese', 'Deli', 'Meat', 'Seafood', 'Vegetables', 'Herbs', 'Fruit', 'Nuts'];
// Prices someone actually looked up. Everything else is an estimate and the app says so.
const REFERENCE = json('data/price-references.json');

const products = {}, foods = {};
for (const l of read('data/foods.txt').split(/\r?\n/)) {
  if (!l.trim() || l.startsWith('#')) continue;
  const [name, aisle, pack, price, nut, flags, stage, prep, swaps = ''] = l.split('|').map((s) => s.trim());
  assert(name && !(name in products), 'Repeated ingredient ' + name);
  assert(AISLES.includes(aisle), 'Unknown aisle on ' + name);
  assert(['dough', 'base', 'top', 'after'].includes(stage), 'Unknown stage on ' + name);
  assert(/^[pmfsdreznghba? ]*$/.test(flags), 'Unknown flag on ' + name);
  const n = nut.split(/\s+/).map(Number), z = [Number(pack), Number(price), ...n];
  assert(z.length === 10 && z[0] > 0 && z.every((x) => Number.isFinite(x) && x >= 0), 'Bad numbers on ' + name);
  products[name] = [...z, ...(REFERENCE[name] || [])];
  foods[name] = { a: aisle, f: flags.replace(/ /g, ''), s: stage, ...(prep && { p: prep }), ...(swaps && { w: swaps.split(',').map((s) => s.trim()) }) };
}
for (const [k, f] of Object.entries(foods)) for (const w of f.w || []) assert(products[w], k + ' swaps to unknown ' + w);
for (const k of Object.keys(REFERENCE)) assert(products[k], 'Price reference for unknown ' + k);

const pairs = (a, key) => {
  assert(Array.isArray(a) && a.length > 0, key + ' needs ingredients');
  assert.equal(new Set(a.map((x) => x[0])).size, a.length, key + ' lists an ingredient twice');
  for (const [name, grams] of a) {
    assert(Object.hasOwn(products, name), key + ' uses unknown ingredient ' + name);
    assert(Number.isFinite(grams) && grams > 0, key + ' has a bad weight for ' + name);
  }
};
for (const [k, y, a] of sauces) { assert(y > 0, k); pairs(a, k); }
const ids = new Set(), sets = new Map(), sources = new Map();
for (const p of menu) {
  assert(/^[a-z0-9_-]+$/.test(p.id) && !ids.has(p.id), 'Duplicate or invalid ID ' + p.id);
  ids.add(p.id);
  pairs(p.ingredients, p.id);
  const k = p.ingredients.map((a) => a[0]).sort().join('|');
  assert(!sets.has(k), 'Same toppings twice: ' + p.id + ' and ' + sets.get(k));
  sets.set(k, p.id);
  assert(p.name && p.shop && p.city && p.kind && p.style, 'Missing fields on ' + p.id);
  if (p.url) {
    assert(['http:', 'https:'].includes(new URL(p.url).protocol), 'Bad link on ' + p.id);
    if (!sources.has(p.url)) sources.set(p.url, { shop: p.shop, city: p.city, url: p.url, recipeIds: [] });
    sources.get(p.url).recipeIds.push(p.id);
  }
}
for (const id of Object.keys(check)) assert(ids.has(id), 'Menu check for unknown recipe ' + id);
const frozenIds = json('data/recipe-ids.json');
for (const id of frozenIds) assert(ids.has(id), 'Recipe ID removed: ' + id + '. Saved nights and art depend on it.');

const files = {
  'Doughbound/js/data.js': '// Built by tools/catalogue.cjs. Edit data/foods.txt, data/sauces.json or recipes.json instead.\n' +
    'const PRODUCTS = ' + str(products) + ';\nconst FOODS = ' + str(foods) + ';\nconst SAUCES = ' + str(sauces) +
    ';\nconst CHECKED = ' + str(check) + ';\nconst MENU = [\n' + menu.map(str).join(',\n') + '\n];\n',
  'data/products.json': JSON.stringify(products, null, 1) + '\n',
  'data/sources.json': JSON.stringify([...sources.values()], null, 2) + '\n',
};
if (process.argv.includes('--sync')) {
  fs.mkdirSync(path.join(root, 'Doughbound/js'), { recursive: true });
  for (const [f, s] of Object.entries(files)) write(f, s);
}
for (const [f, s] of Object.entries(files)) assert.equal(read(f), s, f + ' is out of date. Run: node tools/catalogue.cjs --sync');
console.log(`Catalogue is good: ${ids.size} pizzas, ${Object.keys(products).length} ingredients, ${sauces.length} sauces, ${sources.size} menu links, ${Object.keys(check).length} recipes compared with their menus.`);
