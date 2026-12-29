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
