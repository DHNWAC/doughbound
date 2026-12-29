'use strict';
// Compares every recipe with what its kitchen's own menu page listed (data/menu-notes.txt)
// and writes data/menu-check.json. Run: node tools/menu-check.cjs
const fs = require('node:fs'), path = require('node:path');
const root = path.resolve(__dirname, '..'), read = (f) => fs.readFileSync(path.join(root, f), 'utf8');
const MENU = JSON.parse(read('Doughbound/recipes.json'));
const DATE = '2026-12-28';
const norm = (s) => s.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/[’'`.™“”]/g, '').replace(/&/g, 'and').replace(/\b(the|pizza)\b/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
// one family per printed word, so "smoked ham" and "Ham" count as the same thing
const FAMILY = {
  'Tomato sauce': 'tomato|yellow tomato|tomato pesto|miso', Mozzarella: 'mozzarella|fior di latte|buffalo mozzarella|bocconcini|vegan mozzarella',
  'Truffle oil': 'black truffle', 'Olive oil': 'garlic oil', Garlic: 'confit garlic', Salami: 'salami|salami cotto',
  Capsicum: 'capsicum|roasted peppers|spicy peppers|hot banana peppers|hot banana pepper|banana peppers|sweet peppers|pickled peppers|pepperoncini|hot pepper',
  Mushrooms: 'mushroom|mushrooms', Tomato: 'fresh tomato|pico de gallo', 'Cherry tomato': 'cherry tomato', Prawns: 'prawn|prawns', 'Jalapeño': 'jalapeno',
  Ham: 'ham|smoked ham', Kale: 'kale|cavolo nero', Chilli: 'chilli|fermented chilli', Olives: 'olives', 'Black olives': 'black olives', 'Green olives': 'green olives',
  'Roast potato': 'potato|roast potato', Bacon: 'bacon', Sausage: 'sausage|cabanossi|linguica', 'Spicy salami': 'spicy salami', Pepperoni: 'pepperoni|spicy pepperoni|vegan pepperoni',
  'Fennel seed': 'fennel seed|fennel', Fennel: 'fennel', 'White sauce': 'white sauce', Cream: 'cream', Pesto: 'pesto|truffle pesto', Pistachios: 'pistachio|pistachios',
  Artichoke: 'artichoke', 'Hot honey': 'hot honey', Honey: 'honey', Seafood: 'seafood', Pork: 'pork|pulled pork', 'Pulled pork': 'pulled pork|pork', Beef: 'beef', Meatballs: 'meatballs',
  Balsamic: 'balsamic', Provolone: 'provolone|asiago|gruyere|swiss cheese|pepper jack', Fontina: 'fontina', Feta: 'feta|cotija', 'Blue cheese': 'blue cheese', Macaroni: 'macaroni|penne|ravioli', Cranberry: 'cranberry',
  Walnuts: 'walnuts|hazelnuts', Almonds: 'almonds', 'Hot sauce': 'hot sauce|sweet chilli|gochujang', Aioli: 'aioli|mayonnaise', 'Satay sauce': 'satay sauce', 'Tandoori paste': 'tandoori sauce|tikka masala', Yoghurt: 'yoghurt|cucumber yoghurt|tzatziki', 'Hoisin sauce': 'hoisin', 'Sweet chilli sauce': 'sweet chilli', Peanuts: 'peanuts|nuts',
};
const SAME = [['Mozzarella', 'Fior di latte', 'Bocconcini', 'Cheese blend'], ['Olives', 'Black olives', 'Green olives'], ['Onion', 'Red onion', 'Caramelised onion'], ['Salami', 'Spicy salami'], ['Honey', 'Hot honey'], ['Tomato', 'Cherry tomato'], ['Beef', 'Meatballs'], ['Pulled pork', 'Pork'], ['Prosciutto', 'Ham'], ['Gorgonzola', 'Blue cheese'], ['Fennel', 'Fennel seed'], ['Garlic', 'Garlic sauce', 'Garlic butter'], ['Cream', 'White sauce'], ['Parsley', 'Oregano'], ['Pepperoni','Salami'], ['Parmesan','Pecorino','Grana Padano'], ['Bacon','Pancetta','Ham'], ['Ranch','Aioli'], ['Pepperoni', 'Beef pepperoni'], ['Chilli','Hot sauce','Peri peri','Hot honey'], ['Chilli','Capsicum','Jalapeño'], ['Provolone','Cheese blend','Fontina','Gouda']];
const words = {};
for (const [k, v] of Object.entries(FAMILY)) for (const w of v.split('|')) (words[w] ??= []).push(k);
const names = [...new Set(MENU.flatMap((p) => p.ingredients.map((x) => x[0])))];
for (const n of names) if (!(words[n.toLowerCase()] || []).includes(n)) (words[n.toLowerCase()] ??= []).push(n);
const out = {}, odd = {};
let shop = '', url = {};
MENU.forEach((p) => (url[p.id] = p.url));
for (const raw of read('data/menu-notes.txt').split('\n')) {
  const l = raw.trim();
  if (l.startsWith('## ')) { shop = l.slice(3); continue; }
  if (!l.includes(' | ')) continue;
  const [name, list] = l.split(' | '), printed = list.split(',').map((s) => s.trim()).filter((w, i, a) => !(w === 'fennel' && a.includes('sausage')));
  for (const p of MENU.filter((p) => p.shop === shop && norm(p.name) === norm(name))) {
    const ours = p.ingredients.map((x) => x[0]), used = new Set(), left = [], swap = [];
    for (const w of printed) {
      const want = words[w] || [];
      const direct = ours.find((o) => want.includes(o));
      if (direct) { used.add(direct); if (direct.toLowerCase() !== w && !w.startsWith(direct.toLowerCase().replace(/s$/, '')) && !['tomato', 'mushroom', 'fresh tomato', 'jalapeno', 'potato', 'roast potato', 'prawn', 'pistachio'].includes(w)) swap.push([w, direct]); continue; }
      const near = ours.find((o) => SAME.some((g) => g.includes(o) && want.some((k) => g.includes(k))));
      if (near) { used.add(near); swap.push([w, near]); continue; }
      left.push(w); if (!want.length) (odd[w] ??= []).push(p.id);
    }
    const added = ours.filter((o) => !used.has(o));
    out[p.id] = { checked: DATE, printed, ...(added.length && { added }), ...(left.length && { left }), ...(swap.length && { swap }) };
  }
}
fs.writeFileSync(path.join(root, 'data/menu-check.json'), '{\n' + Object.entries(out).map(([k, v]) => JSON.stringify(k) + ':' + JSON.stringify(v)).join(',\n') + '\n}\n');
const v = Object.values(out), exact = v.filter((x) => !x.added && !x.left).length;
console.log(`${v.length} of ${MENU.length} recipes compared with the kitchen's own menu. ${exact} have every listed topping and nothing extra.`);
if (process.argv.includes('--report')) for (const [k, x] of Object.entries(out)) if (x.added || x.left) console.log(k, '| added:', (x.added || []).join(', '), '| left out:', (x.left || []).join(', '));
if (process.argv.includes('--report')) console.log('words with no matching ingredient:', Object.keys(odd).join(', '));
