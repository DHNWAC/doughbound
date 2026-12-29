'use strict';
/* Settings, backups and the short reference shelf. */
const VERSION = '2.3';
function settings() {
  sheet('Settings', () => html`<div class="twoup">
    <section><h3>Taste</h3>${field('We love', 'likes', S.likes, { type: 'text', hint: 'Commas between them. These come up first when you pick pizzas.', fn: (v) => { S.likes = v; save(); } })}${field('Never', 'dislikes', S.dislikes, { type: 'text', hint: 'Deal Me never picks these. This is taste, not allergy protection.', fn: (v) => { S.dislikes = v; save(); } })}
      <h3>House dough rule</h3><div class="fields three">${field('Usual yeast', 'hc', S.house.cool, { unit: 'g/kg', fn: (v) => { if (v) { S.house.cool = clamp(v, 0, 50); save(); } } })}${field('On warm days', 'hw', S.house.warm, { unit: 'g/kg', fn: (v) => { if (v) { S.house.warm = clamp(v, 0, 50); save(); } } })}${field('Warm means', 'ha', S.house.at, { unit: '°C', fn: (v) => { if (v) { S.house.at = clamp(v, 10, 45); save(); } } })}</div>${choose('Usual flour', 'pf', FLOURS, S.preferred, (v) => { S.preferred = v; save(); })}
      <h3>At the oven</h3><div class="fields two">${field('Turn every', 'te', S.turnEvery, { unit: 's', fn: (v) => { if (v) { S.turnEvery = clamp(v, 5, 300); save(); } } })}${field('Whole bake', 'bf', S.bakeFor, { unit: 's', fn: (v) => { if (v) { S.bakeFor = clamp(v, 20, 1800); save(); } } })}</div></section>
    <section><h3>Sound and screen</h3><div id="soundsheet" data-sub>${soundControls()}</div>${tickbox('Bigger text', 'bt', S.bigText, (v) => { S.bigText = v; save(); document.body.classList.toggle('bigtext', v); })}${tickbox('Less movement', 'cm', S.calm, (v) => { S.calm = v; save(); document.body.classList.toggle('calm', v); })}
      ${store.guest ? '' : html`<h3>Money</h3>${tickbox('Hide prices and dollar figures', 'hp', S.hidePrices, (v) => { S.hidePrices = v; save(); refresh(); }, 'Nicer for showing friends. Your prices are kept and come back when you untick this.')}${priced() ? html`<div class="row">${btn('Prices, sauces and gas', () => show('prices'), { ic: 'cart' })}</div>` : ''}`}
      ${Door.web ? html`<h3>${store.guest ? 'You are a guest' : 'Signed in as Me'}</h3><p class="tiny">${store.guest ? 'Nothing is kept once you close or reload this page.' : 'What you save stays in this browser on this device.'}</p><div class="row">${btn(store.guest ? 'Back to the start' : 'Sign out', () => Door.leave())}</div>` : ''}
      <h3>Your data</h3><p class="tiny">${store.guest ? 'You can still save a backup file of this visit.' : 'Everything stays on this computer. Keep a backup somewhere else too, such as a USB stick or your cloud folder.'}</p><div class="row">${btn('Save a backup', exportBackup, { ic: 'save', cls: 'gold' })}${btn('Load a backup', loadBackup, { ic: 'load' })}${btn('Earlier copies', earlierCopies, { ic: 'undo' })}</div>
      <h3>Help</h3><div class="row">${btn('Pizza notes', shelfNotes, { ic: 'book' })}${btn('Where the pizzas come from', kitchens, { ic: 'shop' })}</div><p class="tiny">Doughbound ${VERSION}. Sound credits are in sound/SOUND-CREDITS.txt. Fonts: Jersey 10 and Atkinson Hyperlegible Next, both under the Open Font License.</p></section></div>`, { cls: 'wide', onClose: () => setTimeout(refresh) });
}
function exportBackup() {
  try { download('Doughbound backup ' + stamp(Date.now()).slice(0, 10) + '.json', JSON.stringify(S), 'application/json'); toast('Backup saved to your Downloads folder.'); cue('saved'); } catch { toast('The backup could not be made. Try again after closing other programs.'); }
}
function loadBackup() {
  const f = document.createElement('input');
  f.type = 'file'; f.accept = '.json,application/json';
  f.onchange = async () => {
    if (!f.files[0]) return;
    try {
      if (f.files[0].size > 4e8) throw new BackupError('That file is far too big to be a Doughbound backup.');
      let z;
      try { z = JSON.parse(await f.files[0].text()); } catch { throw new BackupError('That file is not a Doughbound backup, or it was cut short.'); }
      preview(clean(z, true), f.files[0].name);
    } catch (e) { if (!(e instanceof BackupError)) console.error(e); cue('error'); sheet('Could not load that', () => html`<p class="big">${e instanceof BackupError ? e.message : 'That file could not be read.'}</p><p>Nothing here was changed.</p>`, { cls: 'small' }); }
  };
  f.click();
}
function preview(next, from) {
  const line_ = (s) => [s.nights.length, s.nights.filter((n) => n.done).length, s.recipes.length, s.favs.length, Object.keys(s.products).length, s.nights.flatMap((n) => n.line).filter((l) => l.photo).length], a = line_(S), b = line_(next);
  sheet('Load this backup?', () => html`<p>${from}</p>${table(['', '>Here now', '>In the backup'], ['Pizza nights', 'Finished nights', 'Own pizzas', 'Favourites', 'Own prices', 'Photos'].map((t, j) => [t, a[j], b[j]]).filter(([t]) => !store.guest || t !== 'Own prices'))}${next._lost?.photos ? note(plural(next._lost.photos, 'photo') + ' in it cannot be read and will be left out.') : ''}<p>It replaces what is here. You can undo it afterwards from Earlier copies.</p><div class="row end">${btn('Keep what I have', () => closeSheets())}${btn('Load it', async () => { try { await store.replace(next); closeSheets(); refresh(); cue('saved'); toast('Loaded.', undoRestore); } catch { toast('It could not be saved, so nothing was changed.'); } }, { cls: 'gold', ic: 'load' })}</div>`);
}
async function undoRestore() {
  const u = await store.get('undo').catch(() => null);
  if (!u) return toast('There is nothing to go back to.');
  try { await store.replace(clean(u.data)); closeSheets(); refresh(); toast('Back to how it was.'); } catch { toast('It could not be saved, so nothing was changed.'); }
}
async function earlierCopies() {
  const list = store.db ? await store.copies() : [];
  sheet('Earlier copies', () => html`<p>The app keeps one copy for each of the last seven days, without photos, plus whatever a loaded backup replaced.</p>${list.length ? table(['Kept', 'What', '>Nights', ''], list.map((c) => [when(c.at), c.key === 'undo' ? 'Before the last load' : c.key === 'before2' ? 'Before this new version' : 'Daily copy, no photos', c.nights, btn('Look', async () => { const x = await store.get(c.key); preview(clean(x.data), 'Copy from ' + when(c.at)); }, { cls: 'mini' })])) : html`<p><b>No copies yet.</b> The first is made the next time you change something.</p>`}`);
}
const SHELF = [
  ['Flour', '00 tells you how finely it was milled, not how strong it is. Strength decides how long a dough can rest. Caputo Pizzeria suits a day at room temperature. Lighthouse pasta flour is its own experiment.'],
  ['Water', 'Divide water by flour and multiply by 100. Your 625 g to 1 kg is 62.5%. Wetter dough bakes lighter but is harder to handle.'],
  ['Stretching', 'If it springs back, cover it for ten minutes and try again. Press from the middle outwards and leave the rim alone.'],
  ['Yeast and heat', 'More yeast, a warmer room and a warmer dough all speed the rise. Watch for soft and puffy, not for the clock.', 'https://www.pizzanapoletana.org/en/371-i_lieviti_in_pizzeria', 'AVPN on yeast'],
  ['Starters and preferments', 'A starter fed with equal flour and water is half of each, and both halves count. Poolish is runny, biga is stiff. The Dough Lab takes them out of the main mix for you.', 'https://ooni.com/blogs/recipes/sourdough-pizza-dough/', 'Ooni on sourdough'],
  ['Koda 12', 'Read the middle of the stone with the thermometer. 380 to 450°C is right. Turn every 20 to 30 seconds and let the stone recover between pizzas.', 'https://ooni.com.au/pages/koda-12-getting-started', 'Ooni Koda 12 guide'],
  ['Wet centres', 'Drain fresh mozzarella for half an hour, roast eggplant and capsicum first, and go light on sauce. Three wet toppings is plenty.'],
  ['Styles', 'Neapolitan is fast, soft and spotted. Roman tonda is thin and crisp. New York folds. Detroit needs a pan and a much gentler flame than the Koda at full.'],
];
const shelfNotes = () => sheet('Pizza notes', () => html`<div class="twoup shelfnotes">${SHELF.map(([t, x, u, n]) => html`<section><h3>${t}</h3><p>${x}</p>${u ? weblink(u, n) : ''}</section>`)}</div>`, { cls: 'wide' });
