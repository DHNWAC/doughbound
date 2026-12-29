/* Checks the sums, the menu dealer, the food labels and the backup reader without opening a browser. */
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm'), test = require('node:test'), assert = require('node:assert/strict');
const dir = path.resolve(__dirname, '../Doughbound/js');
function load() {
  const c = vm.createContext({ console, structuredClone, crypto: globalThis.crypto, setTimeout, clearTimeout, navigator: {}, indexedDB: {} });
  vm.runInContext(['data.js', 'core.js', 'store.js'].map((f) => fs.readFileSync(path.join(dir, f), 'utf8').replace(/^'use strict';/, '')).join('\n'), c);
  c.run = (s) => vm.runInContext(s, c);
  c.get = (s) => { const t = c.run('JSON.stringify(' + s + ')'); return t === undefined ? undefined : JSON.parse(t); };
  return c;
}
const A = load(), near = (a, b, d = 0.005) => assert.ok(Math.abs(a - b) <= d, a + ' should be ' + b);

test('house dough and its warm day version', () => {
  assert.equal(A.get('calc(base())').total, 1646.5);
  assert.equal(A.get('base()').h, 62.5);
  assert.equal(A.get('calc(base())').y, 1.5);
  const warm = A.get('calc({...base(),room:26})');
  near(warm.y, 0.75, 1e-9); near(warm.total, 1645.75, 1e-9);
  near(A.get('calc({...base(),room:25.9})').y, 1.5, 1e-9);
});
test('weights match the two platforms: whole grams from 200 g, tenths below', () => {
  assert.deepEqual(A.get('[1000.4,625,200,199.96,42,1.5,0.75,0.02].map(grams)'), ['1000', '625', '200', '200.0', '42.0', '1.5', '0.8', '0.1']);
});
test('starter and preferment are counted once', () => {
  const s = A.get('calc({...base(),mode:"Ball weight",weight:260,count:6,yeast:"Starter",starter:20})');
  near(s.total, 1560, 1e-6);
  near(s.f + s.starter / 2, s.F, 1e-6);
  const p = A.get('calc(preset(8))'); near(p.total, 270 * 6, 1e-6); assert.ok(p.pf < p.f && p.pw < p.w);
  const same = A.get('calc({...base(),blend:30,flour2:"Caputo Pizzeria"})'); near(same.total, 1646.5); assert.equal(same.a.filter((x) => x[0] === 'Caputo Pizzeria').length, 1);
});
test('every style gives a timetable that works', () => {
  for (let j = 0; j < A.get('PRESETS').length; j++) {
    const s = A.get(`schedule(preset(${j}))`);
    assert.deepEqual(s.wrong, [], A.get(`PRESETS[${j}][0]`));
    for (let k = 1; k < s.stages.length; k++) assert.ok(s.stages[k].at >= s.stages[k - 1].at);
  }
});
test('impossible timetables are refused', () => {
  assert.equal(A.get('schedule({...base(),hours:8,cold:6,proof:4})').wrong.length, 1);
  assert.equal(A.get('schedule({...base(),pre:80,preH:150,preTime:12})').wrong.length, 1);
  assert.equal(A.get('schedule({...base(),time:"rubbish"})').wrong.length, 1);
  assert.equal(A.get('schedule({...base(),time:stamp(Date.now()+36e5)})').notes[0].late, true);
});
test('money', () => {
  A.run('S=blank()');
  near(A.get('price("Caputo Pizzeria",1)'), 0.0045, 1e-9);
  near(A.get('price("Caputo Pizzeria",1000/6)'), 0.75, 1e-9);
  near((0.3 * 34.9) / 8.5, 1.23);
  A.run('var N=newNight({count:6,line:Array.from({length:6},()=>({...line(MENU[0]),mod:[["Tomato sauce",70]]}))})');
  const r = A.get('shopping(N).rows.find(r=>r.k==="Tomato sauce")');
  assert.equal(r.g, 420); assert.equal(r.packs, 2); near(r.buy, 4.6, 1e-9); near(r.used, 2.415, 1e-9);
  const both = A.get('shopping(N)'); A.run('N.home={"Tomato sauce":true}'); near(A.get('shopping(N).toBuy'), both.toBuy - 4.6, 1e-9);
});
test('every pizza is whole: known ingredients, real weights, unique, same ids as before', () => {
  const ids = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../data/recipe-ids.json'), 'utf8'));
  assert.deepEqual(A.get('MENU.map(p=>p.id)').sort(), [...ids].sort());
  assert.deepEqual(A.get('MENU.filter(p=>!p.ingredients.length||!p.ingredients.every(([k,g])=>g>0&&PRODUCTS[k]&&FOODS[k])||!Number.isFinite(cost(p))||!nuts(parts(p)).every(Number.isFinite)).map(p=>p.id)'), []);
  assert.equal(A.get('new Set(MENU.map(p=>p.name+"|"+p.shop)).size'), 597);
  assert.deepEqual(A.get('MENU.filter(p=>p.url&&!/^https?:/.test(p.url)).map(p=>p.id)'), []);
});
test('food labels', () => {
  const d = (a) => A.get(`diet({ingredients:${JSON.stringify(a.map((k) => [k, 10]))}})`);
  assert.equal(d(['Tomato sauce', 'Prawns']).vegetarian, false); assert.equal(d(['Tomato sauce', 'Prawns']).shellfish, true);
  assert.equal(d(['Pepperoni']).porkFree, false); assert.equal(d(['Nduja']).porkFree, false); assert.equal(d(['Beef pepperoni']).porkFree, true);
  assert.equal(d(['Tomato sauce', 'Anchovies']).pescatarian, true); assert.equal(d(['Mozzarella']).vegan, false); assert.equal(d(['Tomato sauce', 'Garlic']).vegan, true);
  assert.equal(d(['Hot honey', 'Garlic']).vegan, false);
  const odd = d(['Mystery paste']); assert.equal(odd.vegetarian, false); assert.equal(odd.porkFree, false); assert.equal(odd.unknown, true);
  assert.ok(d(['Parmesan']).checks.some(([, t]) => /rennet/.test(t)));
  assert.ok(d(['Meatballs']).checks.length); assert.equal(d(['Meatballs']).porkFree, false);
});
test('the numbers for a night pull each other along and never contradict', () => {
  const A = load();
  A.run('var T={people:4,count:6,target:[0,0,1]}');
  A.run('setMix(T,"veg",5)'); assert.deepEqual(A.get('T.target'), [5, 5, 1]);
  A.run('setMix(T,"sea",2)'); assert.deepEqual(A.get('T.target'), [4, 5, 2]);
  A.run('setMix(T,"pork",3)'); assert.deepEqual(A.get('T.target'), [3, 3, 2]);
  A.run('setMix(T,"people",6)'); assert.deepEqual(A.get('[T.people,T.count]'), [6, 8]);
  A.run('setMix(T,"count",2)'); assert.deepEqual(A.get('[T.count,T.target]'), [2, [2, 2, 0]]);
  A.run('for(var i=0;i<400;i++){setMix(T,["people","count","veg","pork","sea"][i%5],(i*7)%13)}');
  assert.equal(A.get('T.target[0]<=T.target[1] && T.target[1]<=T.count && T.target[0]+T.target[2]<=T.count && T.count>=1'), true);
});

test('a night says what is still to come, and goes red only when it cannot be met', () => {
  const A = load();
  A.run('var N=newNight({count:2,target:[2,2,0]})');
  assert.deepEqual(A.get('nightCheck(N).want.map(w=>w.state)'), ['open', 'open', 'ok']);
  A.run('N.line=[line(by("prawn"))]');
  assert.deepEqual(A.get('nightCheck(N).want.map(w=>w.state)').slice(0, 1), ['short']);
  assert.ok(A.get('nightCheck(N).miss.join()').includes('1 pizza still to pick'));
});

test('a closed night never changes again', () => {
  A.run('S=blank();var N=newNight({count:2,line:[line(by("prawn")),line(by("margherita"))]});N.gasBefore=8.5;N.gas=0.3;S.nights.push(N);archive(N)');
  const was = A.get('N'); near(was.gasPaid, 1.23);
  A.run('S.products["Prawns"]=[100,99,0,0,0,0,0,0,0,0];S.gas=500');
  assert.deepEqual(A.get('N'), was); assert.equal(A.get('gasCost(N)'), was.gasPaid); assert.equal(A.get('nightFood(N)'), was.total - was.gasPaid);
});
test('an old night made from a frozen ball still closes properly, and uses the ball up', () => {
  A.run('S=blank();S.frozen=[{id:"f1",d:base(),date:stamp(Date.now()),cost:0.8}];var N=newNight({quick:true,count:1,frozen:S.frozen[0],line:[line(by("prawn"))]});S.nights=[N]');
  A.run('S.nights=[N];archive(N)'); assert.equal(A.get('S.frozen.length'), 0);
  assert.equal(A.get('N.line[0].prices[0][0]'), 'Ready-made dough');
  assert.equal(A.get('shopping({...N,done:false}).rows.some(r=>r.k==="Caputo Pizzeria")'), false);
});
test('learns from what you said about the dough, only after two answers', () => {
  A.run('S=blank();var L={d:base(),ready:"over"};S.logs=[L]'); assert.equal(A.get('learn(base())'), null);
  A.run('S.logs=[L,L]'); assert.equal(A.get('learn(base()).change'), -0.2); near(A.get('learn(base()).dose'), 0.12, 1e-9);
  assert.equal(A.get('learn({...base(),room:32})'), null);
  assert.equal(A.get('learn({...base(),calc:"Manual",dose:0.12})'), null, 'does not keep cutting after you took the advice');
  A.run('S.logs=[L,{...L,ready:"right"}]'); assert.equal(A.get('learn(base())'), null, 'mixed answers prove nothing');
});

/* ---------- backups ---------- */
const good = () => ({ version: 1, favs: ['prawn'], recipes: [], nights: [], products: {}, logs: [], priceLog: [], saved: [], frozen: [], likes: 'Prawns', dislikes: '', sound: true, gas: 34.9, kg: 8.5, preferred: 'Caputo Pizzeria', ambience: false, gear: [], lab: null });
const read = (z, strict = true) => { A.z = JSON.parse(JSON.stringify(z)); return A.get(`clean(z,${strict})`); };
test('a backup from the first version of the app loads', () => {
  const z = good(); z.nights = [{ id: 'n1', name: 'Old night', date: '2026-11-01T19:00', people: 4, count: 1, d: A.get('base()'), target: [0, 0, 0], budget: 0, types: 0, fresh: false, checks: {}, notes: 'x', done: true, gas: 0.2, gasPaid: 0.82, total: 5.82, line: [{ id: 'prawn', rate: 8, note: 'Yes', temp: '420', photo: '', cooked: true, price: 5, prices: [['Prawns', 50, 2]], nut: [1, 2, 3, 4, 5, 6, 7, 8], snapshot: { id: 'prawn', name: 'Prawn', shop: 'Mama', city: '', style: 'Neapolitan', url: '', kind: '', notes: '', finish: '', ingredients: [['Prawns', 50]] } }] }];
  const s = read(z); assert.equal(s.nights[0].total, 5.82); assert.equal(s.nights[0].line[0].rate, 8); assert.deepEqual(s.favs, ['prawn']); assert.equal(s.version, 1);
  assert.deepEqual(read(s), s, 'saving and loading again changes nothing');
});
test('broken or foreign files are refused', () => {
  for (const z of [null, [], 'hello', 5, {}, { version: 2 }, { ...good(), version: 3 }, { ...good(), nights: undefined }, { ...good(), nights: {} }, { ...good(), products: [] }, { ...good(), nights: [{ nope: 1 }] }, { ...good(), recipes: ['x'] }, { ...good(), recipes: [{ id: 'a' }, { id: 'a' }] }]) assert.throws(() => read(z), (e) => /backup/i.test(e.message));
});
test('a tampered backup cannot carry code, bad links or impossible numbers', () => {
  const z = good(), evil = '"><img src=x onerror=alert(1)>';
  z.recipes = [{ id: 'r1', name: evil, shop: evil, url: 'javascript:alert(1)', ingredients: [['Prawns', '1e999'], ['Prawns', -5], [evil, 20], 'junk'] }];
  z.products = { Prawns: [0, 5], Ham: [100, -4, 'x'], constructor: [1, 1] };
  z.gas = 'NaN'; z.kg = 0; z.lab = { hours: 1e9, count: -3 };
  z.nights = [{ id: 'n1', people: -2, count: 1e9, line: [{ id: 'prawn', rate: 99, photo: 'data:image/svg+xml;base64,PHN2Zz4=' }, { id: 'prawn', photo: 'https://evil.example/x.png' }] }];
  const s = read(z);
  assert.equal(s.recipes.length, 1); assert.equal(s.recipes[0].url, ''); assert.ok(s.recipes[0].ingredients.every(([, g]) => g > 0 && g <= 1e6));
  assert.equal(s.products.Prawns, undefined); assert.equal(s.products.Ham[1], 0); assert.equal(Object.keys(s.products).includes('constructor'), false);
  assert.ok(s.gas > 0 && s.kg > 0); assert.ok(s.lab.hours <= 200 && s.lab.count >= 1);
  assert.equal(s.nights[0].line[0].rate, 10); assert.ok(s.nights[0].line.every((l) => l.photo === '')); assert.ok(s.nights[0].count <= 64 && s.nights[0].people >= 1);
});
test('our own damaged data is rescued as far as possible', () => {
  const s = read({ version: 1, nights: [{ id: 'ok', line: [] }, { bad: 1 }, null], favs: 'x' }, false);
  assert.equal(s.nights.length, 1); assert.deepEqual(s.favs, []);
});

test('ball fermentation: a short rest, balls early, then the long wait', () => {
  const A = load();
  const keys = (d) => A.get('schedule(' + d + ').stages.map(x=>x.key)');
  assert.deepEqual(keys('{...base(),time:tonight(40),method:"Balls"}'), ['mix', 'rest', 'ball', 'check', 'heat', 'bake']);
  assert.deepEqual(keys('{...base(),time:tonight(60),hours:48,cold:36,proof:3,method:"Balls"}'), ['mix', 'rest', 'ball', 'cold', 'out', 'heat', 'bake']);
  assert.ok(A.get('(function(){var s=schedule({...base(),time:tonight(60),hours:48,cold:36,proof:3,method:"Balls"}).stages;return s.every((x,i)=>!i||x.at>=s[i-1].at)})()'), 'in order');
  assert.ok(A.get('schedule({...base(),hours:10,cold:9,method:"Balls"}).wrong.length'), 'says when it does not fit');
  assert.deepEqual(keys('{...base(),time:tonight(40)}').slice(0, 3), ['mix', 'rest', 'ball']);
});

test('a dealt hand is varied: no two with the same main topping, and dealing again brings something else', () => {
  const A = load();
  A.run('var seed=7;var rnd=()=>((seed=(seed*48271)%2147483647)/2147483647)');
  A.run('var deal=(keep,before=[],cheap=false)=>{const n=newNight({count:5,target:[0,0,0]});fill(n,MENU.filter(p=>p.ingredients.length&&baseOf(p)!=="sweet"&&keep(diet(p))),cheap,rnd,before);return n.line.map(l=>by(l.id))}');
  for (const keep of ['() => true', 'd => d.vegetarian', 'd => d.porkFree', 'd => d.spicy', 'd => !d.vegetarian && !d.seafood', 'd => d.seafood']) {
    /* where the filter leaves few kinds of pizza, the next hand is allowed to repeat some */
    const kinds = A.get(`new Set(MENU.filter(p=>(${keep})(diet(p))).map(p=>seenAs(p).head)).size`), spare = kinds < 12 ? 4 : 0;
    const same = A.get(`(()=>{let bad=0;for(let h=0;h<40;h++){const a=deal(${keep},[],h%4===0),b=deal(${keep},a),heads=new Set(a.map(p=>seenAs(p).head));if(heads.size<a.length)bad++;if(b.filter(p=>heads.has(seenAs(p).head)).length>${spare})bad++}return bad})()`);
    assert.ok(same <= 2, keep + ': ' + same + ' hands with a repeat');
  }
  assert.ok(A.get('twins(by("margherita"),by("marinara"))'));
  assert.equal(A.get('deal(d=>d.vegan).length'), A.get('Math.min(5,MENU.filter(p=>diet(p).vegan&&baseOf(p)!=="sweet").length)'), 'too few to vary still deals what there is');
});
test('the quick price matches the real list, swaps save what they say, and filling keeps your picks', () => {
  const A = load();
  A.run('var N=newNight({count:5});N.line=[line(by("prawn")),line(MENU[1]),line(MENU[30]),line(MENU[60])]');
  near(A.get('basket(N,N.line)(MENU[90]).total'), A.get('shopping({...N,line:[...N.line,line(MENU[90])]}).toBuy'));
  const ideas = A.get('thrift(N,"cost").map(x=>({save:x.save,real:shopping(N).toBuy-shopping({...N,line:N.line.map((l,j)=>j===x.j?line(x.p):l)}).toBuy}))');
  assert.ok(ideas.length); ideas.forEach((x) => near(x.save, x.real));
  A.run('N=newNight({count:5,target:[4,4,1]});N.line=[line(by("prawn"))];fill(N,all(),true)');
  assert.equal(A.get('N.line.length'), 5); assert.equal(A.get('N.line[0].id'), 'prawn');
  assert.deepEqual(A.get('nightCheck(N).miss'), []);
  assert.equal(A.get('aimFor(N)'), 50);
});
