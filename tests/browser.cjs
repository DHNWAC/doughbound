/* Shared by the browser tests: finds Edge or Chrome, opens the app in a fresh throwaway profile and records every error. */
const fs = require('node:fs'), path = require('node:path'), os = require('node:os'), { pathToFileURL } = require('node:url'), { chromium } = require('playwright-core');
const root = path.resolve(__dirname, '..');
const exe = [process.env.EDGE_PATH, process.env.CHROME_PATH, 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Google/Chrome/Application/chrome.exe', '/usr/bin/microsoft-edge', '/usr/bin/google-chrome', '/usr/bin/chromium'].find((x) => x && fs.existsSync(x));
if (!exe) throw new Error('Set EDGE_PATH or CHROME_PATH to a Chromium browser.');
const page0 = path.resolve(process.env.APP || path.join(root, 'Doughbound', 'index.html')), url = pathToFileURL(page0).href;
async function open({ size = [1366, 768], offline = true, options = {}, profile } = {}) {
  const dir = profile || fs.mkdtempSync(path.join(os.tmpdir(), 'doughbound test '));
  const ctx = await chromium.launchPersistentContext(dir, { executablePath: exe, headless: true, viewport: { width: size[0], height: size[1] }, acceptDownloads: true, ...options });
  if (offline) await ctx.setOffline(true);
  const errors = [], watch = (p) => { p.setDefaultTimeout(5000); p.on('pageerror', (e) => errors.push(e.stack)); p.on('console', (m) => m.type() === 'error' && errors.push(m.text())); p.on('requestfailed', (r) => { if (!(/(\.ogg|\.ico|\/js\/pieces\.js|\/art\/kitchen\.webp)$/.test(r.url()) && /ERR_ABORTED/.test(r.failure()?.errorText))) errors.push('missing file ' + r.url()); }); p.on('request', (r) => { if (!/^(file|data|blob):/.test(r.url())) errors.push('went online: ' + r.url()); }); p.on('dialog', (d) => { errors.push('browser dialog: ' + d.message()); d.dismiss(); }); };
  ctx.on('page', watch);
  const page = ctx.pages()[0]; watch(page);
  const go = async (p = page, hash = '') => { await p.goto(url + hash); await p.waitForFunction(() => window.document.querySelector('main')?.childElementCount && store.state === 'saved'); };
  await go();
  return { ctx, page, errors, dir, go, button: (t, exact = false) => page.getByRole('button', { name: t, exact }).first(), idle: () => page.waitForFunction(() => store.state === 'saved' && !store.dirty), close: async () => { await ctx.close(); if (!profile) fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5 }); } };
}
module.exports = { open, url, root, exe };
