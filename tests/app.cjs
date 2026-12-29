/* Uses the app the way a person would. Each test gets its own empty browser profile and no internet. */
const test = require('node:test'), assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path'), { open } = require('./browser.cjs');
const run = (name, fn, o) => test(name, { concurrency: true }, async () => { const a = await open(o); try { await fn(a); assert.deepEqual(a.errors, []); } finally { await a.close(); } });
const evil = '"><img src=x onerror="window.hacked=1"><script>window.hacked=1</script>';

run('a whole pizza night, picking every pizza, to the photo wall, and it survives a restart', async ({ page: p, button, idle, go }) => {
  const num = (label) => p.locator('.hud .stepper', { hasText: label }).locator('b').innerText();
  await p.locator('#bar nav a', { hasText: 'Pizza Nights' }).click();
  await button('Plan a pizza night').click();
  await p.fill('#nname', 'Birthday & "friends"');
  await button('Pick the pizzas').click();
  await p.locator('.hud').getByRole('button', { name: 'More: Pizzas' }).click(); await p.locator('.hud').getByRole('button', { name: 'More: People' }).click();
  assert.deepEqual([await num('People'), await num('Pizzas'), await num('Dough balls')], ['5', '6', '6']);
  assert.equal(await p.locator('.emptyslot').count(), 6);
  await p.getByRole('button', { name: 'More Vegetarian' }).click();
  assert.deepEqual(await p.evaluate(() => S.nights[0].target), [1, 1, 0]);
  await p.locator('.emptyslot').first().click();
  for (let j = 0; j < 6; j++) await p.locator('#alist .cardname').nth(j).click();
  assert.equal(await p.locator('.addedmark').count(), 6, 'what is on is marked');
  assert.match(await p.locator('.tray b').innerText(), /6 of 6/);
  await p.locator('#alist .cardname').nth(0).click(); assert.equal(await p.evaluate(() => S.nights[0].line.length), 5, 'a second tap takes it off');
  await p.locator('#alist .cardname').nth(0).click(); await p.locator('#alist .cardname').nth(7).click();
  assert.equal(await p.evaluate(() => S.nights[0].line.length), 6, 'never more than the night holds');
  await button('Done').click();
  assert.equal(await p.locator('.hand .slot').count(), 6);
  assert.ok(await p.getByRole('button', { name: 'All 6 picked' }).isDisabled());
  await p.evaluate(() => addPizza(S.nights[0])); assert.equal(await p.evaluate(() => S.nights[0].line.length), 6);
  const before = await p.locator('.hand .cardname').allTextContents();
  await p.getByRole('button', { name: /^Pick another instead of/ }).first().click(); await p.locator('#alist .cardname').first().click();
  assert.notEqual((await p.locator('.hand .cardname').allTextContents())[0], before[0]);
  await p.locator('.hud').getByRole('button', { name: 'Fewer: Pizzas' }).click();
  assert.equal(await p.locator('.hand .slot').count(), 5);
  await p.locator('#toast').getByRole('button', { name: 'Undo' }).click();
  assert.equal(await p.locator('.hand .slot').count(), 6);
  await p.locator('.steps button', { hasText: 'Shop' }).click();
  const total = () => p.locator('.shoptotal b').innerText(), cost = await total(), things = await p.locator('.aisle:not(.athome) .shoplist li').count();
  await p.locator('.shoplist').first().getByRole('button', { name: /^Already at home/ }).first().click();
  assert.equal(await p.locator('.athome .shoplist li').count(), 1);
  assert.equal(await p.locator('.aisle:not(.athome) .shoplist li').count(), things - 1);
  assert.notEqual(await total(), cost);
  assert.match(await p.locator('#toast').innerText(), /Already at home/);
  await p.locator('.athome').getByRole('button', { name: /^Put back/ }).click(); assert.equal(await total(), cost);
  await p.locator('.shoplist input').nth(2).check();
  assert.equal(await p.locator('.shoplist li.got').count(), 1);
  await p.locator('.shoplist .cost').first().click(); await p.fill('#pp0', '99'); await button('Save', true).click();
  assert.match(await p.locator('.shoplist .cost').first().innerText(), /99/);
  await p.locator('.steps button', { hasText: 'Dough' }).click();
  await p.waitForSelector('.times');
  const [ics] = await Promise.all([p.waitForEvent('download'), button('Add to calendar').click()]);
  const text = fs.readFileSync(await ics.path(), 'utf8');
  assert.match(text, /^BEGIN:VCALENDAR\r\n/); assert.equal(text.match(/BEGIN:VEVENT/g).length, text.match(/END:VEVENT/g).length); assert.ok(text.split('\r\n').every((l) => l.length <= 75));
  assert.equal(await p.locator('.steps button', { hasText: 'Bake' }).count(), 0);
  await p.locator('.steps button', { hasText: 'Remember' }).click();
  await p.locator('.result').first().locator('.rater button').nth(8).click();
  await p.fill('#note0', 'Best one yet');
  const [pick] = await Promise.all([p.waitForEvent('filechooser'), p.getByRole('button', { name: 'Add a photo' }).first().click()]);
  await pick.setFiles(path.join(__dirname, '../Doughbound/art/poses/gino.webp'));
  await p.waitForSelector('.photobox img');
  await p.locator('summary', { hasText: 'bottle' }).click();
  await p.fill('#gb', '8.5'); await p.fill('#ga', '8.2');
  assert.match(await p.locator('#money').innerText(), /\$1\.23/);
  await button('Just right').click();
  await button('Close the night').click();
  await p.waitForSelector('.polaroid, .results');
  await idle();
  const paid = await p.evaluate(() => S.nights[0].total);
  await go();
  assert.equal(await p.evaluate(() => S.nights[0].total), paid);
  assert.equal(await p.evaluate(() => S.nights[0].line[0].rate), 9);
  assert.match(await p.evaluate(() => S.nights[0].line[0].photo.slice(0, 22)), /image\/jpeg/);
  await p.locator('#bar nav a', { hasText: 'Pizza Nights' }).click(); await button('Every bake').click();
  assert.equal(await p.locator('.polaroid').count(), 6); assert.match(await p.locator('.polaroid').first().innerText(), /Best one yet/);
  await p.locator('.polaroid .cardname').first().click();
  await button('Do this one again').click(); await button('Same 6 pizzas').click();
  assert.equal(await p.locator('.hand .slot').count(), 6);
  assert.equal(await p.evaluate(() => S.nights.length), 2);
});
run('Deal Me keeps to its filters', async ({ page: p, button }) => {
  assert.equal(await p.locator('#bar nav a', { hasText: 'Deal Me' }).count(), 0, 'no tab');
  await p.locator('#bar nav a', { hasText: 'Collection' }).click();
  await p.locator('.hud').getByRole('button', { name: 'Deal me a pizza' }).click();
  await p.waitForSelector('dialog[open] .dealpop');
  await p.selectOption('#ddiet', 'vegetarian'); await p.fill('#dwith', 'mushroom'); await p.fill('#dwithout', 'olives');
  for (let j = 0; j < 8; j++) {
    await p.locator('dialog').getByRole('button', { name: j ? 'Deal another' : 'Deal me a pizza' }).click();
    assert.ok(await p.evaluate(() => { const x = by(dealer.id); return diet(x).vegetarian && mentions(x, 'mushroom') && !mentions(x, 'olives'); }));
  }
  await button('Add to a night').click(); await button('Pick the pizzas').click();
  assert.equal(await p.locator('.hand .slot').count(), 1);
});
run('prices can be hidden everywhere, and come back', async ({ page: p, button, go, idle }) => {
  await p.evaluate(() => { const n = newNight({ count: 2 }); n.id = 'nx'; n.line = [line(MENU[0]), line(MENU[1])]; const d = newNight({ count: 1 }); d.id = 'dx'; d.line = [line(MENU[2])]; S.nights = [n, d]; archive(d); save(); settings(); });
  await p.locator('#hp').check(); await p.keyboard.press('Escape'); await idle(); await go();
  const dollars = () => p.evaluate(() => (document.body.innerText.match(/.{0,30}\$\s?\d.{0,10}/g) || []));
  for (const at of ['home', 'collection', 'deal', 'nights', 'nights/nx/menu', 'nights/nx/shop', 'nights/nx/dough', 'nights/nx/remember', 'nights/dx', 'nights/bakes', 'nights/best', 'lab', 'maker', 'maker/fridge', 'maker/pairs', 'prices']) {
    await p.evaluate((at) => show(...at.split('/')), at); assert.deepEqual(await dollars(), [], at);
  }
  for (const s of ['detail(MENU[0])', 'nutrition(MENU[0])', 'addPizza({ ...S.nights.find((n) => n.id === "nx"), line: [] })', 'tweak(S.nights.find((n) => n.id === "nx"), S.nights.find((n) => n.id === "nx").line[0])', 'dealSpots({ ...S.nights.find((n) => n.id === "nx"), line: [] })', 'optimise(S.nights.find((n) => n.id === "nx"))']) {
    await p.evaluate((s) => { show('collection'); eval(s); }, s); assert.deepEqual(await dollars(), [], s); await p.evaluate(() => closeSheets());
  }
  await p.evaluate(() => show('home')); assert.equal(await p.locator('.sign', { hasText: 'Prices' }).count(), 0);
  await p.evaluate(() => settings()); await p.locator('#hp').uncheck(); await p.keyboard.press('Escape');
  await p.evaluate(() => show('nights', 'nx', 'shop')); assert.ok((await dollars()).length > 3);
});
run('one switch mutes everything, and it is remembered', async ({ page: p, go, idle }) => {
  assert.equal(await p.evaluate(() => DoughSound.state.muted), false);
  /* where the browser holds sound back, the first press lets it start; the switch works from then on */
  await p.keyboard.press('Shift'); await p.waitForTimeout(700);
  await p.getByRole('button', { name: 'Mute all sound' }).click(); await idle(); await go();
  assert.equal(await p.evaluate(() => DoughSound.state.muted), true);
  await p.getByRole('button', { name: 'Turn the sound on' }).click(); await idle(); await go();
  assert.equal(await p.evaluate(() => DoughSound.state.muted), false);
});
run('numbers can be typed in order, even past a smallest value', async ({ page: p }) => {
  await p.evaluate(() => { const n = newNight({ count: 2 }); n.id = 'nx'; n.line = [line(MENU[0])]; S.nights = [n]; show('nights', 'nx', 'dough'); });
  const type = async (sel, text) => { await p.locator(sel).click(); await p.keyboard.press('Control+A'); await p.keyboard.type(text, { delay: 20 }); return p.locator(sel).inputValue(); };
  assert.equal(await type('#nroom', '23'), '23'); assert.equal(await p.evaluate(() => S.nights[0].d.room), 23);
  assert.equal(await type('#nhours', '48'), '48'); assert.equal(await p.evaluate(() => S.nights[0].d.hours), 48);
  await p.evaluate(() => show('lab'));
  assert.equal(await type('#weight', '285'), '285'); assert.equal(await p.evaluate(() => Math.round(calc(active()).ball)), 285);
  assert.equal(await type('#h', '64'), '64'); assert.equal(await p.evaluate(() => active().h), 64);
  await type('#room', '99'); await p.keyboard.press('Tab'); assert.equal(await p.locator('#room').inputValue(), '45');
});
run('right click takes a pizza off a night and deletes a night, both with a way back', async ({ page: p, button }) => {
  await p.evaluate(() => { const n = newNight({ count: 2 }); n.id = 'nx'; n.name = 'Friday'; n.line = [line(MENU[0]), line(MENU[1])]; S.nights = [n]; show('nights', 'nx', 'menu'); });
  await p.locator('.hand .slot').first().click({ button: 'right' }); await button('Take off this night').click();
  assert.equal(await p.locator('.hand .slot').count(), 1);
  await p.locator('#toast').getByRole('button', { name: 'Undo' }).click(); assert.equal(await p.locator('.hand .slot').count(), 2);
  await p.locator('.hand .slot').first().click({ button: 'right' }); await p.keyboard.press('Escape'); assert.equal(await p.locator('.ctx').count(), 0);
  await p.evaluate(() => show('nights'));
  await p.locator('.tile').click({ button: 'right' }); await button('Delete this night').click();
  assert.equal(await p.evaluate(() => S.nights.length), 0);
  await p.locator('#toast').getByRole('button', { name: 'Undo' }).click(); assert.equal(await p.evaluate(() => S.nights.length), 1);
});
run('dealing the empty spots keeps your own picks, and Optimise only changes what you accept', async ({ page: p, button }) => {
  await p.evaluate(() => { const n = newNight({ count: 5, target: [3, 3, 0] }); n.id = 'nx'; n.line = [line(by('prawn')), line(by('pepperoni') || MENU[2])]; S.nights = [n]; show('nights', 'nx', 'menu'); });
  const ids = () => p.evaluate(() => S.nights[0].line.map((l) => l.id));
  const mine = await ids();
  await button('Deal me the other 3').click(); await p.locator('#dcheap').uncheck(); await button('Deal 3 pizzas').click();
  let now = await ids();
  assert.equal(now.length, 5); assert.deepEqual(now.slice(0, 2), mine); assert.equal(new Set(now).size, 5);
  assert.equal(await p.evaluate(() => nightCheck(S.nights[0]).miss.length), 0, 'the targets are met');
  await button('Deal those again').click();
  const again = await ids(); assert.deepEqual(again.slice(0, 2), mine); assert.notDeepEqual(again, now);
  await p.getByRole('button', { name: 'Optimise' }).click();
  const total = () => p.evaluate(() => shopping(S.nights[0]).toBuy), before = await total(), menu = await ids();
  await p.waitForSelector('.idea'); assert.deepEqual(await ids(), menu, 'looking changes nothing');
  await p.locator('.idea .btn').first().click();
  assert.ok(await total() < before);
  assert.equal(await p.evaluate(() => nightCheck(S.nights[0]).miss.length), 0, 'and still does what was asked');
  await p.getByRole('button', { name: 'Fewer ingredients' }).click(); await p.fill('#naim', '75');
  assert.equal(await p.evaluate(() => S.nights[0].aim), 75);
});
run('the Dough Lab is one page of weights for a two-platform scale, and keeps old notes and frozen balls hidden', async ({ page: p, go, idle }) => {
  await p.evaluate(() => { S.frozen = [{ id: 'f', d: base(), date: stamp(Date.now()), cost: 1 }]; S.logs = [{ d: base(), date: stamp(Date.now()), title: 'Old batch note', dough: 24, stone: 420, rate: 7, notes: 'Fine', ready: 'right' }]; S.lab = { ...base(), count: 2 }; save(true); });
  await idle(); await go(); await p.evaluate(() => show('lab', 'freezer'));
  const text = await p.locator('main').innerText();
  assert.doesNotMatch(text, /freez|frozen|Old batch|Write up|small scale|stir/i);
  const weights = await p.locator('.weigh.big b').allTextContents();
  assert.ok(weights.length >= 4 && weights.every((w) => /^(\d+ g|\d{1,3}\.\d g)$/.test(w) && (parseFloat(w) < 200 ? w.includes('.') : !w.includes('.'))), weights.join(', '));
  assert.deepEqual(await p.evaluate(() => [S.frozen.length, S.logs[0].title]), [1, 'Old batch note']);
});
run('making, editing and deleting a pizza of your own', async ({ page: p, button, idle, go }) => {
  await p.evaluate(() => show('maker'));
  await p.locator('.drawertabs button', { hasText: 'Seafood' }).click(); await p.locator('.jar', { hasText: 'Prawns' }).click();
  await p.fill('#g0', '55'); await p.press('#g0', 'Tab');
  await p.fill('#pname', evil); await button('Save to my collection').click();
  await p.waitForSelector('dialog[open] .detail'); assert.match(await p.locator('#sheettitle').innerText(), /<img/);
  await button('Edit', true).click(); await p.fill('#pname', 'Beach pizza'); await button('Save changes').click();
  await idle(); await go();
  assert.deepEqual(await p.evaluate(() => [S.recipes.length, S.recipes[0].name, S.recipes[0].ingredients[0][1], ing(S.recipes[0]).includes('Prawns'), window.hacked]), [1, 'Beach pizza', 55, true, undefined]);
  await p.evaluate(() => detail(S.recipes[0])); await button('Delete').click(); assert.equal(await p.evaluate(() => S.recipes.length), 0);
  await p.locator('#toast').getByRole('button', { name: 'Undo' }).click(); assert.equal(await p.evaluate(() => S.recipes.length), 1);
});
run('finding pizzas', async ({ page: p, button }) => {
  await p.evaluate(() => show('collection'));
  await p.fill('#q', 'prawn garlic'); await p.waitForFunction(() => +document.querySelector('.stagebar .num').textContent < 60);
  assert.equal(await p.evaluate(() => document.activeElement.id), 'q');
  await p.selectOption('#fdiet', 'vegetarian'); await p.waitForSelector('.empty'); await p.locator('.stage').getByRole('button', { name: 'Clear filters' }).click();
  assert.equal(await p.locator('.stagebar .num').innerText(), '597');
  for (const v of ['Cookbook', 'Table', 'Cards']) { await button(v, true).click(); await p.waitForSelector(v === 'Table' ? 'table' : v === 'Cards' ? '.cards' : '.cookbook'); }
  await p.locator('.heart').first().click(); assert.equal(await p.evaluate(() => S.favs.length), 1);
  assert.equal(await p.getByRole('button', { name: /Compare/ }).count(), 0);
  await p.locator('.cardname').first().click(); await p.waitForSelector('dialog[open] .detail'); assert.equal(await p.getByRole('button', { name: /Compare/ }).count(), 0);
  await p.keyboard.press('Escape'); await p.waitForFunction(() => !dlg.open);
});
run('Browse by kitchen shows logos only where there are some, names everywhere, and Pizza Bros', async ({ page: p, button }) => {
  await p.evaluate(() => { show('collection'); kitchens(); });
  const card = (name) => p.locator('.kitchens .paper, .kitchens > *').filter({ has: p.getByRole('heading', { name, exact: true }) }).first();
  const logos = await p.evaluate(() => !!window.LOGOS);
  assert.equal(await card('Bella Brutta').locator('.klogo img').count(), logos ? 1 : 0);
  assert.equal(await card('Pizza Bros').locator('.klogo').count(), 0);
  assert.match(await card('Pizza Bros').innerText(), /Erskineville[\s\S]*9 cards/);
  const sizes = logos && await p.evaluate(async () => Promise.all(Object.entries(LOGOS).map(([k, l]) => { const i = new Image(); i.src = l.src; return i.decode().then(() => [k, i.naturalWidth > 30, MENU.some((x) => x.shop === k)]); })));
  if (logos) assert.ok(sizes.length >= 38 && sizes.every(([, big, known]) => big && known));
  await card('Pizza Bros').getByRole('button', { name: 'See cards' }).click();
  assert.equal(await p.locator('.stagebar .num').innerText(), '9');
  await p.evaluate(() => { delete window.LOGOS; kitchens(); }); assert.equal(await p.locator('.klogo').count(), 0); assert.ok(await p.locator('.kitchens h3').count() > 40);
});
run('prices: a new pack price changes every cost, and is remembered', async ({ page: p, button, idle }) => {
  await p.evaluate(() => show('prices'));
  const was = await p.evaluate(() => cost(by('prawn')));
  await p.fill('#pq', 'prawns'); await p.getByRole('button', { name: 'Edit Prawns' }).click();
  await p.fill('#pp0', '99'); await button('Save', true).click(); await idle();
  assert.ok(await p.evaluate((w) => cost(by('prawn')) > w && S.priceLog.length === 1 && priceKind('Prawns') === 'yours', was));
  await button('New ingredient').click(); await p.fill('#pk', evil); await button('Save', true).click(); await p.waitForSelector('#plist'); await p.fill('#pq', 'img');
  assert.equal(await p.locator('#plist tbody tr').count(), 1); assert.equal(await p.evaluate(() => window.hacked), undefined);
  assert.equal(await p.evaluate((k) => diet({ ingredients: [[k, 5]] }).unknown, evil), true);
});
run('backup, restore, undo, and a poisoned file does no harm', async ({ page: p, button, idle, dir }) => {
  await p.evaluate(() => { S.favs = ['prawn']; save(); settings(); });
  const [d] = await Promise.all([p.waitForEvent('download'), button('Save a backup').click()]); const file = path.join(dir, 'b.json'); await d.saveAs(file);
  const z = JSON.parse(fs.readFileSync(file)); assert.equal(z.version, 1);
  z.favs = ['margherita', 'prawn']; z.recipes = [{ id: 'r9', name: evil, shop: evil, city: evil, style: evil, notes: evil, url: 'javascript:window.hacked=1', ingredients: [[evil, 20], ['Prawns', 30]] }];
  z.nights = [{ id: 'nn', name: evil, notes: evil, date: '2026-12-30T19:00', line: [{ id: 'r9', note: evil, name: evil }, { id: 'gone', name: evil }] }]; z.saved = [{ title: evil }]; z.logs = [{ title: evil, notes: evil, d: {} }]; z.gear = [{ name: evil, cost: 5 }]; z.sauces = [[evil, 100, [[evil, 5]], evil]];
  fs.writeFileSync(file, JSON.stringify(z));
  const load = async (f) => { const [c] = await Promise.all([p.waitForEvent('filechooser'), button('Load a backup').click()]); await c.setFiles(f); };
  const bad = path.join(dir, 'bad.json'); fs.writeFileSync(bad, '{"version":1,"nights":'); await load(bad); await p.waitForSelector('text=Nothing here was changed'); assert.deepEqual(await p.evaluate(() => S.favs), ['prawn']); await button('Back').click();
  await load(file); await button('Load it').click(); await p.waitForFunction(() => S.favs.length === 2);
  for (const [a, b, c] of [['home'], ['collection'], ['nights'], ['nights', 'nn', 'menu'], ['nights', 'nn', 'shop'], ['nights', 'nn', 'dough'], ['deal'], ['nights', 'nn', 'remember'], ['lab'], ['maker'], ['maker', 'fridge'], ['maker', 'pairs'], ['prices'], ['prices', 'compare'], ['prices', 'sauces'], ['prices', 'gas'], ['nights', 'bakes'], ['nights', 'best']]) await p.evaluate((x) => show(...x), [a, b || '', c || '']);
  await p.evaluate(() => detail(S.recipes[0])); await p.waitForTimeout(200);
  assert.equal(await p.evaluate(() => window.hacked), undefined); assert.equal(await p.locator('a[href^="javascript"]').count(), 0); assert.equal(await p.locator('img[src="x"]').count(), 0);
  await p.evaluate(() => { closeSheets(); return undoRestore(); }); await p.waitForFunction(() => S.favs.length === 1); await idle();
});
run('two windows: the second one cannot quietly wipe the first', async ({ ctx, page: p, go, idle }) => {
  const q = await ctx.newPage(); await go(q);
  await p.evaluate(() => { S.favs = ['prawn']; save(true); }); await idle();
  await q.evaluate(() => { S.favs = ['margherita']; save(true); }); await q.waitForSelector('#alarm:not([hidden])');
  assert.match(await q.locator('#alarm').innerText(), /another window/);
  await q.getByRole('button', { name: 'Load the newer version' }).click(); await q.waitForFunction(() => S.favs[0] === 'prawn');
  await q.evaluate(() => { S.favs.push('margherita'); save(true); }); await q.waitForFunction(() => store.state === 'saved'); await p.evaluate(async () => { if (await store.wake()) refresh(); }); assert.equal(await p.evaluate(() => S.favs.length), 2);
});
run('data from the first version of the app is picked up, kept safe and still loads', async ({ page: p, go }) => {
  await p.evaluate(async () => { const old = { version: 1, favs: ['prawn'], recipes: [], nights: [{ id: 'old', name: 'Old', date: '2026-10-01T19:00', people: 2, count: 1, d: base(), target: [0, 0, 0], budget: 0, types: 0, fresh: false, checks: {}, notes: '', line: [{ id: 'prawn', rate: 0, note: '', temp: '', photo: '', cooked: false }] }], products: {}, logs: [], priceLog: [], saved: [], frozen: [], likes: 'Prawns', dislikes: '', sound: false, gas: 30, kg: 8.5, preferred: 'Caputo Pizzeria', ambience: false, gear: [], lab: null }; store.dirty = false; await store.tx('readwrite', (s) => { s.clear(); s.put(old, 'main'); }); store.rev = -1; });
  await go(); assert.deepEqual(await p.evaluate(() => [S.gas, S.nights[0].name, S.sound]), [30, 'Old', false]); assert.equal(await p.evaluate(async () => (await store.get('before2')).data.gas), 30);
});
run('a full disk is reported, and nothing is lost on screen', async ({ page: p, button }) => {
  await p.evaluate(() => { const put_ = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (...a) { if (window.full) throw new DOMException('full', 'QuotaExceededError'); return put_.apply(this, a); }; window.full = true; S.favs = ['prawn']; save(true); });
  await p.waitForSelector('#alarm:not([hidden])'); assert.match(await p.locator('#savestate').innerText(), /Not saved/);
  await p.evaluate(() => (window.full = false)); await button('Try again').click(); await p.waitForFunction(() => store.state === 'saved'); assert.equal((await p.evaluate(() => store.get('main'))).favs[0], 'prawn');
});
run('keyboard only: open a card, walk the dialog, get back to where you were', async ({ page: p }) => {
  await p.keyboard.press('/'); await p.waitForFunction(() => document.activeElement.id === 'q');
  await p.keyboard.type('margherita'); await p.waitForFunction(() => +document.querySelector('.stagebar .num').textContent < 80);
  await p.locator('.cardname').first().focus(); const name = await p.evaluate(() => document.activeElement.textContent);
  await p.keyboard.press('Enter'); await p.waitForSelector('dialog[open]'); assert.equal(await p.locator('#sheettitle').innerText(), name);
  for (let j = 0; j < 25; j++) await p.keyboard.press('Tab'); assert.ok(await p.evaluate(() => document.activeElement === document.body || dlg.contains(document.activeElement)));
  await p.keyboard.press('Escape'); await p.waitForFunction(() => !dlg.open); assert.equal(await p.evaluate(() => document.activeElement.textContent), name);
  await p.evaluate(() => show('home')); await p.locator('.sign').first().focus(); await p.keyboard.press('Enter'); await p.waitForSelector('dialog[open] .dealpop');
});
/* Nothing may stick out sideways, overlap the bar or lose its label, at any size, with big text too. */
for (const [w, h, big] of [[1920, 1080], [1366, 768], [1280, 720], [1280, 720, true], [1024, 700], [700, 900]]) run(`every page fits at ${w} by ${h}${big ? ' with big text' : ''}`, async ({ page: p }) => {
  await p.evaluate((b) => { S.bigText = !!b; const n = newNight({ id: 'x', count: 7, target: [2, 4, 1] }); n.id = 'nx'; n.line = MENU.slice(0, 6).map((x) => line(x)); const d = newNight({ count: 3 }); d.id = 'dx'; d.line = MENU.slice(6, 9).map((x) => line(x)); d.line.forEach((l, j) => (l.rate = j + 6)); S.nights = [n, d]; archive(d); S.frozen = [{ id: 'f', d: base(), date: stamp(Date.now()), cost: 1 }]; S.logs = [{ d: base(), date: stamp(Date.now()), title: 'Test', dough: 24, stone: 420, rate: 7, notes: 'Fine' }]; have = ['Prawns', 'Tomato sauce', 'Mozzarella', 'Capsicum', 'Garlic']; draw(); }, big);
  for (const at of ['home', 'collection', 'nights', 'nights/nx/menu', 'nights/nx/shop', 'nights/nx/dough', 'deal', 'nights/nx/remember', 'nights/dx', 'lab', 'maker', 'maker/fridge', 'maker/pairs', 'nights/bakes', 'nights/best', 'prices', 'prices/compare', 'prices/sauces', 'prices/gas']) {
    const bad = await p.evaluate((at) => { show(...at.split('/')); const W = document.documentElement.clientWidth, z = document.body.classList.contains('bigtext') ? 1.18 : 1, out = []; if (document.documentElement.scrollWidth > W + 1) out.push('page is ' + document.documentElement.scrollWidth + ' wide'); for (const el of document.querySelectorAll('main .btn, #bar a, #bar .btn, main .plate, main h1:not(.sr), main h2, main .well, main .chip')) { if (el.closest('#bar nav') && W < 1001) continue; const r = el.getBoundingClientRect(); if (r.width && (r.right > W + 2 || r.left < -2)) out.push('off the side: ' + el.textContent.trim().slice(0, 30)); if (el.scrollWidth > el.clientWidth + 3 && el.clientWidth && getComputedStyle(el).display !== 'inline') out.push('text spills: ' + el.textContent.trim().slice(0, 30)); } for (const b of document.querySelectorAll('button,a,input:not([type=file]),select,textarea')) if (!(b.textContent.trim() || b.getAttribute('aria-label') || b.labels?.length)) out.push('no label: ' + b.outerHTML.slice(0, 80)); return [...new Set(out)].slice(0, 5); }, at);
    assert.deepEqual(bad, [], at);
  }
  for (const s of ['settings()', 'kitchens()', 'startNight()', 'addPizza(S.nights[0])', 'dealSpots(S.nights[0])', 'optimise(S.nights[0])', 'detail(by("prawn"))', 'editProduct("Prawns")', 'tweak(S.nights[0],S.nights[0].line[0])', 'pickTopping(()=>{})', 'nutrition(by("prawn"))']) assert.ok(await p.evaluate((s) => { eval(s); const ok = dlg.scrollWidth <= dlg.clientWidth + 1; closeSheets(); return ok; }, s), s);
}, { size: [w, h] });
/* the kitchen is drawn by the graphics card; a test machine without one draws it slowly in software */
const GPU = { args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] };
run('the living kitchen: Gino cooks your picked pizza, serves it, and a neighbour or a pizza opens its card', async ({ page: p }) => {
  await p.waitForFunction(() => World.ready, null, { timeout: 30000 });
  await p.evaluate(() => { window.requestAnimationFrame = () => 1; const n = newNight({ count: 2 }); n.id = 'k'; n.line = ['prawn', 'margherita'].map((i) => line(by(i))); S.nights.push(n); save(); show('home'); });
  const seen = new Set(), names = new Set();
  let opened = false;
  for (let j = 0; j < 220 && !(seen.has('served') && opened); j++) {
    const z = await p.evaluate(() => { World.skip(0.4, 1 / 30, true); return World.state; });
    if (z.order) names.add(z.order);
    if (z.onBench) seen.add('bench');
    if (z.inOven) seen.add('oven');
    if (z.holding) seen.add('carried');
    if (seen.has('carried') && !z.customer) seen.add('served');
    if (z.order && !opened) { await p.evaluate(() => World.poke('customer')); await p.waitForSelector('dialog[open]'); assert.equal(await p.locator('#sheettitle').innerText(), z.order); await p.keyboard.press('Escape'); opened = true; }
    await p.waitForTimeout(30);
  }
  assert.deepEqual([...seen].sort(), ['bench', 'carried', 'oven', 'served']);
  const picked = await p.evaluate(() => S.nights[0].line.map((l) => by(l.id).name));
  assert.ok([...names].every((n) => picked.includes(n)), 'only the pizzas picked for the night: ' + [...names]);
  await p.evaluate(() => show('collection')); await p.evaluate(() => show('home'));
  assert.equal(await p.locator('#world').count(), 1);
}, { options: GPU });
run('Gino is always there: no flash, no blank picture, and he never jumps from pose to pose', async ({ page: p }) => {
  await p.waitForFunction(() => World.ready, null, { timeout: 30000 });
  const r = await p.evaluate(async () => {
    window.requestAnimationFrame = () => 1;
    const c = document.createElement('canvas'); c.width = 90; c.height = 50; const g = c.getContext('2d', { willReadFrequently: true });
    const bright = () => { g.drawImage($('#world'), 0, 0, 90, 50); const d = g.getImageData(0, 0, 90, 50).data; let t = 0; for (let j = 0; j < d.length; j += 4) t += d[j] + d[j + 1] + d[j + 2]; return t / (d.length * 0.75); };
    let was = null, jump = 0, low = 255, high = 0, reach = 0, hand = null;
    for (let j = 0; j < 1500; j++) {
      const show_ = j % 12 < 2; World.skip(1 / 30, 1 / 60, !show_);
      const v = World.gino.v, h = [v.Lx, v.Ly, v.Lz, v.Rx, v.Ry, v.Rz]; if (hand) reach = Math.max(reach, ...h.map((x, k) => Math.abs(x - hand[k]))); hand = h;
      if (show_) { const b = bright(); low = Math.min(low, b); high = Math.max(high, b); if (j % 12 === 1) jump = Math.max(jump, Math.abs(b - was)); was = b; }
      if (j % 30 === 0) await new Promise((ok) => setTimeout(ok, 20));
    }
    return { jump, low, high, reach };
  });
  assert.equal(await p.evaluate(() => World.trouble), 0, 'the graphics card accepts every instruction');
  assert.ok(r.low > 20, 'never dark or empty ' + JSON.stringify(r)); assert.ok(r.high < r.low * 1.35, 'never white ' + JSON.stringify(r));
  assert.ok(r.jump < 2.5, 'no flash between two pictures ' + JSON.stringify(r)); assert.ok(r.reach < 0.6, 'hands travel, they never teleport ' + JSON.stringify(r));
}, { options: GPU });
run('without 3D drawing the kitchen is a still picture that still works', async ({ page: p }) => {
  await p.evaluate(() => { HTMLCanvasElement.prototype.getContext = ((real) => function (k, ...a) { return k === 'webgl2' ? null : real.call(this, k, ...a); })(HTMLCanvasElement.prototype.getContext); });
  await p.evaluate(() => show('home')); await p.locator('.sign', { hasText: 'Collection' }).click(); await p.waitForFunction(() => route.name === 'collection');
});
run('with less movement the kitchen holds still', async ({ page: p }) => {
  await p.waitForFunction(() => World.ready && World.state.customer, null, { timeout: 30000 }); await p.waitForTimeout(1500);
  const a = await p.evaluate(() => World.state); await p.waitForTimeout(600); assert.deepEqual(await p.evaluate(() => World.state), a);
}, { options: { reducedMotion: 'reduce', ...GPU } });
run('less movement is respected', async ({ page: p }) => { await p.locator('.sign', { hasText: 'Prices' }).click(); await p.waitForFunction(() => route.name === 'prices', null, { timeout: 300 }); }, { options: { reducedMotion: 'reduce' } });
