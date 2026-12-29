/* The website: served over http with the sign-in check beside it, the way Vercel runs it. */
const test = require('node:test'), assert = require('node:assert/strict'), fs = require('node:fs'), os = require('node:os'), path = require('node:path'), http = require('node:http');
const { chromium } = require('playwright-core');
const { exe, root } = require('./browser.cjs');
const login = require('../api/login.js');

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.webp': 'image/webp', '.woff2': 'font/woff2', '.ogg': 'audio/ogg', '.ico': 'image/x-icon' };
function serve() {
  const site = path.join(root, 'Doughbound');
  const server = http.createServer((req, res) => {
    const name = decodeURIComponent(req.url.split('?')[0]);
    if (name === '/api/login') {
      let body = '';
      req.on('data', (d) => (body += d));
      req.on('end', () => {
        req.body = body ? JSON.parse(body) : {};
        res.status = (code) => { res.statusCode = code; return res; };
        res.json = (value) => res.end(JSON.stringify(value));
        login(req, res);
      });
      return;
    }
    const file = path.join(site, name === '/' ? 'index.html' : name);
    if (!file.startsWith(site + path.sep) || !fs.existsSync(file)) { res.statusCode = 404; return res.end(); }
    res.setHeader('Content-Type', TYPES[path.extname(file)] || 'application/octet-stream');
    fs.createReadStream(file).pipe(res);
  });
  return new Promise((ok) => server.listen(0, '127.0.0.1', () => ok(server)));
}

/* Walks every page and pop-up with a night on the go and a night closed: no dollars, and no talk of them. */
async function noMoney(p) {
  await p.evaluate(() => { const n = newNight({ count: 2 }); n.id = 'nx'; n.line = [line(MENU[0]), line(MENU[1])]; const d = newNight({ count: 1 }); d.id = 'dx'; d.line = [line(MENU[2])]; S.nights = [n, d]; archive(d); save(); });
  const money = () => p.evaluate(() => (document.body.innerText.match(/.{0,30}(\$\s?\d|\bprices?\b|\bcosts?\b|\bmoney\b|cheap|dollar).{0,20}/gi) || []));
  for (const at of ['home', 'collection', 'deal', 'nights', 'nights/nx/menu', 'nights/nx/shop', 'nights/nx/dough', 'nights/nx/remember', 'nights/dx', 'nights/bakes', 'nights/best', 'lab', 'maker', 'maker/fridge', 'maker/pairs', 'prices', 'ledger']) {
    await p.evaluate((at) => show(...at.split('/')), at);
    assert.deepEqual(await money(), [], at);
  }
  for (const s of ['settings()', 'detail(MENU[0])', 'nutrition(MENU[0])', 'addPizza({ ...S.nights.find((n) => n.id === "nx"), line: [] })', 'tweak(S.nights.find((n) => n.id === "nx"), S.nights.find((n) => n.id === "nx").line[0])', 'dealSpots({ ...S.nights.find((n) => n.id === "nx"), line: [] })', 'optimise(S.nights.find((n) => n.id === "nx"))', 'editProduct("")', 'editProduct("Mozzarella")', 'shelfNotes()']) {
    await p.evaluate((s) => { show('collection'); eval(s); }, s);
    assert.deepEqual(await money(), [], s);
    await p.evaluate(() => closeSheets());
  }
  await p.evaluate(() => show('home'));
  assert.equal(await p.locator('[data-spot="ledger"]').count(), 0, 'no Prices spot in the kitchen');
  await p.evaluate(() => { S.nights = []; refresh(); });
}

test('the front door: a guest keeps nothing, Me signs in and keeps it', async () => {
  process.env.ME_USERNAME = 'cook';
  process.env.ME_PASSWORD = 'a-test-password';
  const server = await serve(), url = `http://127.0.0.1:${server.address().port}/`;
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'doughbound web '));
  const ctx = await chromium.launchPersistentContext(dir, { executablePath: exe, headless: true, viewport: { width: 1366, height: 768 } });
  try {
    const p = ctx.pages()[0], errors = [];
    p.setDefaultTimeout(8000);
    p.on('pageerror', (e) => errors.push(e.stack));
    /* a refused sign-in is logged by the browser itself, and is expected here */
    p.on('console', (m) => m.type() === 'error' && !/status of (401|503)/.test(m.text()) && errors.push(m.text()));
    const button = (name) => p.getByRole('button', { name, exact: true });
    const come = async () => { await p.goto(url); await button('Continue as Me').waitFor(); };
    const inside = (state) => p.waitForFunction((s) => !document.querySelector('#door:not([hidden])') && store.state === s && document.querySelector('main').childElementCount, state);
    const favs = () => p.evaluate(() => S.favs.slice());
    const like = () => p.evaluate(() => { S.favs.push('margherita'); save(true); });
    const signIn = async (name, password) => { await p.fill('#door-name', name); await p.fill('#door-pass', password); await button('Sign in').click(); };

    await come();
    assert.equal(await p.evaluate(() => store.state), 'opening', 'nothing is opened until someone comes in');
    await button('Continue as guest').click();
    await inside('guest');
    assert.equal(await p.locator('#savestate').innerText(), 'Guest, not saved');
    await noMoney(p);
    await like();
    assert.deepEqual(await favs(), ['margherita']);
    assert.equal(await p.evaluate(async () => (await indexedDB.databases()).length), 0, 'a guest makes no database');
    await come();
    await button('Continue as guest').click();
    await inside('guest');
    assert.deepEqual(await favs(), [], 'gone after a reload');

    await come();
    await button('Continue as Me').click();
    await signIn('cook', 'wrong');
    await p.getByRole('alert').filter({ hasText: 'not right' }).waitFor();
    await signIn(' Cook ', 'a-test-password');
    await inside('saved');
    await p.evaluate(() => show('prices'));
    assert.equal(await p.evaluate(() => route.name), 'prices', 'money stays on for Me');
    assert.ok(await p.evaluate(() => priced() && /\$\d/.test(document.querySelector('main').innerText)));
    await like();
    await p.waitForFunction(() => store.state === 'saved' && !store.dirty);

    await come();
    await button('Continue as guest').click();
    await inside('guest');
    assert.deepEqual(await favs(), [], 'a guest sees nothing of mine');
    await p.evaluate(() => { S.favs.push('diavola'); save(true); });

    await come();
    await button('Continue as Me').click();
    await inside('saved');
    assert.deepEqual(await favs(), ['margherita'], 'remembered, and untouched by the guest');

    await button('Settings').click();
    await button('Sign out').click();
    await button('Continue as Me').click();
    await p.locator('#door-pass').waitFor();

    delete process.env.ME_PASSWORD;
    await signIn('cook', 'a-test-password');
    await p.getByRole('alert').filter({ hasText: 'not set up' }).waitFor();
    assert.deepEqual(errors, []);
  } finally {
    await ctx.close();
    server.close();
    fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5 });
  }
});
