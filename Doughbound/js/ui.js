'use strict';
/* The page toolkit. html`` escapes everything put into it unless it is wrapped in raw(), so typed text can never become code. */
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
class Raw { constructor(s) { this.s = s; } toString() { return this.s; } }
const raw = (s) => new Raw(String(s)),
  esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]),
  put = (v) => (v === null || v === undefined || v === false || v === true ? '' : v instanceof Raw ? v.s : Array.isArray(v) ? v.map(put).join('') : esc(v)),
  html = (t, ...v) => raw(t.reduce((a, s, j) => a + s + (j < v.length ? put(v[j]) : ''), ''));

/* ---------- words and numbers ---------- */
const priced = () => !store.guest && !S.hidePrices; // guests see no money, and Settings can hide it; ask before drawing a dollar figure
const cash = (n) => (n < -0.004 ? '-$' : '$') + Math.abs(n).toFixed(2),
  plural = (n, one, many = one + 's') => n + ' ' + (n === 1 ? one : many),
  DAY = (d) => { const a = new Date(d), b = new Date(); a.setHours(0, 0, 0, 0); b.setHours(0, 0, 0, 0); return Math.round((a - b) / 864e5); },
  clockText = (d) => new Date(d).toLocaleTimeString('en-AU', { hour: 'numeric', minute: '2-digit' }).replace(':00', '').replace(/\u202f/g, ' '),
  dayText = (d) => { const n = DAY(d); return n === 0 ? 'Today' : n === 1 ? 'Tomorrow' : n === -1 ? 'Yesterday' : new Date(d).toLocaleDateString('en-AU', n > 1 && n < 7 ? { weekday: 'long' } : { weekday: 'short', day: 'numeric', month: 'short', ...(Math.abs(n) > 300 && { year: 'numeric' }) }); },
  when = (d) => dayText(d) + ', ' + clockText(d),
  dateText = (d) => new Date(d).toLocaleDateString('en-AU', { day: 'numeric', month: 'short', year: 'numeric' }),
  away = (at, now = Date.now()) => { const m = Math.round((at - now) / 6e4), a = Math.abs(m), t = a < 60 ? plural(a, 'min', 'min') : a < 2880 ? Math.floor(a / 60) + ' h' + (a % 60 ? ' ' + (a % 60) + ' min' : '') : plural(Math.round(a / 1440), 'day'); return a < 1 ? 'now' : m > 0 ? 'in ' + t : t + ' ago'; };

/* ---------- drawing the page and hearing about clicks ---------- */
let handlerId = 0, collecting = null;
const handlers = new Map(), rootHandlers = new WeakMap();
const hook = (kind) => (fn) => { const id = ++handlerId; handlers.set(id, fn); collecting?.push(id); return raw(` data-${kind}="${id}"`); };
const on = hook('click'), onInput = hook('input'), onChange = hook('change'), onSubmit = hook('submit'), onDrop = hook('drop'), onMenu = hook('contextmenu');
let typingIn = null; // the box whose keystroke is being handled: redraws keep that very element, cursor and all
for (const kind of ['click', 'input', 'change', 'submit', 'drop', 'contextmenu']) document.addEventListener(kind, (e) => {
  const el = e.target.closest?.(`[data-${kind}]`);
  if (!el || el.disabled) return;
  if (kind === 'submit' || kind === 'contextmenu') e.preventDefault();
  if (kind === 'click' && el.tagName !== 'A' && el.tagName !== 'INPUT' && el.tagName !== 'LABEL') e.preventDefault();
  if (kind === 'input' && el.id && el.matches('input,textarea')) typingIn = el;
  try { handlers.get(Number(el.dataset[kind]))?.(e, el); } finally { typingIn = null; }
});
document.addEventListener('keydown', (e) => {
  if ((e.key === 'Enter' || e.key === ' ') && e.target.matches?.('[role=button][data-click]')) { e.preventDefault(); e.target.click(); }
});
/* Redraws one part of the page. The box you are typing in keeps its cursor. */
function render(root, view) {
  if (!root) return;
  const was = document.activeElement, inside = was && root.contains(was) && was !== root, key = inside && was.id, spot = inside && typeof was.selectionStart === 'number' ? [was.selectionStart, was.selectionEnd] : null, typed = inside && key && was.matches('input,textarea') ? was.value : null, outer = collecting;
  const label = inside && !key ? was.getAttribute('aria-label') || was.textContent : '';
  for (const id of rootHandlers.get(root) || []) handlers.delete(id);
  for (const el of $$('[data-sub]', root)) for (const id of rootHandlers.get(el) || []) handlers.delete(id);
  collecting = [];
  root.dataset.sub = '';
  try { root.innerHTML = put(view()); } finally { rootHandlers.set(root, collecting); collecting = outer; }
  if (inside && was === typingIn) {
    const el = document.getElementById(key);
    if (el) {
      for (const a of ['data-input', 'data-change']) if (el.hasAttribute(a)) was.setAttribute(a, el.getAttribute(a)); else was.removeAttribute(a);
      el.replaceWith(was);
      was.focus({ preventScroll: true });
      if (spot) was.setSelectionRange(...spot);
    }
  } else if (inside) {
    const el = (key && document.getElementById(key)) || (label && $$('button,[role=button]', root).find((b) => (b.getAttribute('aria-label') || b.textContent) === label));
    if (el) { el.focus({ preventScroll: true }); if (typed !== null && el.value !== typed && el.dataset.live) el.value = typed; if (spot) try { el.setSelectionRange(...spot); } catch {} }
  }
  fillPies(root);
}
const redraw = (id, view) => render(document.getElementById(id), view);

/* ---------- building blocks ---------- */
const btn = (text, fn, { cls = '', ic = '', label = '', off = false, id = '' } = {}) => html`<button type="button" class="btn ${cls}" ${id && raw(`id="${id}"`)} ${label ? html`aria-label="${label}" title="${label}"` : ''} ${off ? raw('disabled') : ''}${on(fn)}>${ic && icon(ic)}${text ? html`<span>${text}</span>` : ''}</button>`,
  iconBtn = (ic, label, fn, cls = '', off = false) => btn('', fn, { ic, label, cls: 'square ' + cls, off }),
  field = (label, id, value, { type = 'number', fn, min = 0, max, step = 'any', unit = '', hint = '', cls = '', attrs = '' } = {}) => {
    const outside = (v) => type === 'number' && v !== '' && (Number(v) < min || (max !== undefined && Number(v) > max));
    return html`<label class="field ${cls}"><span class="lab">${label}</span><span class="box"><input id="${id}" type="${type === 'number' ? 'text' : type}" value="${value ?? ''}" ${type === 'number' ? html`inputmode="decimal" autocomplete="off"` : ''} ${raw(attrs)}${fn ? onInput((e) => { let v = e.target.value; if (type === 'number') { v = v.trim().replace(',', '.'); if (v !== '' && !Number.isFinite(Number(v))) return; } if (!outside(v)) fn(v, e); }) : ''}${fn && type === 'number' ? onChange((e) => { const v = e.target.value; if (outside(v)) { e.target.value = Math.min(max ?? Infinity, Math.max(min, Number(v))); fn(e.target.value, e); } }) : ''}>${unit && html`<i>${unit}</i>`}</span>${hint && html`<small>${hint}</small>`}</label>`;
  },
  choose = (label, id, options, value, fn, cls = '') => html`<label class="field ${cls}">${label && html`<span class="lab">${label}</span>`}<span class="box"><select id="${id}" ${label ? '' : html`aria-label="${id}"`}${fn ? onChange((e) => fn(e.target.value, e)) : ''}>${options.map((o) => { const [v, t] = Array.isArray(o) ? o : [o, o]; return html`<option value="${v}" ${v === value ? raw('selected') : ''}>${t}</option>`; })}</select></span></label>`,
  tickbox = (label, id, value, fn, hint = '') => html`<label class="tick"><input type="checkbox" id="${id}" ${value ? raw('checked') : ''}${fn ? onChange((e) => fn(e.target.checked, e)) : ''}><span>${label}${hint && html`<small>${hint}</small>`}</span></label>`,
  segments = (options, value, fn, label = '') => html`<div class="seg" role="group" aria-label="${label}">${options.map((o) => { const [v, t] = Array.isArray(o) ? o : [o, o]; return html`<button type="button" class="${v === value ? 'on' : ''}" aria-pressed="${v === value ? 'true' : 'false'}"${on(() => fn(v))}>${t}</button>`; })}</div>`,
  stepper = (label, value, fn, { min = 0, max = 99, id = '' } = {}) => html`<div class="stepper"><span class="lab">${label}</span><div>${iconBtn('minus', 'Fewer: ' + label, () => fn(Math.max(min, value - 1)), 'mini', value <= min)}<b class="num" ${id && raw(`id="${id}"`)}>${value}</b>${iconBtn('plus', 'More: ' + label, () => fn(Math.min(max, value + 1)), 'mini', value >= max)}</div></div>`,
  slab = (inner, cls = '') => html`<section class="slab ${cls}">${inner}</section>`,
  paper = (inner, cls = '') => html`<section class="paper ${cls}">${inner}</section>`,
  well = (label, value, cls = '') => html`<div class="well ${cls}"><small>${label}</small><b class="num">${value}</b></div>`,
  wells = (list, cls = '') => html`<div class="wells ${cls}">${list.filter(Boolean).map(([l, v, c]) => well(l, v, c || ''))}</div>`,
  note = (text, cls = '') => html`<p class="note ${cls}">${cls.includes('bad') ? icon('warn') : ''}<span>${text}</span></p>`,
  table = (head, rows, cls = '') => html`<div class="tablebox"><table class="${cls}"><thead><tr>${head.map((h) => html`<th class="${/^[>]/.test(h) ? 'n' : ''}">${h.replace(/^>/, '')}</th>`)}</tr></thead><tbody>${rows.map((r) => html`<tr>${r.map((c, j) => html`<td class="${/^[>]/.test(head[j] || '') ? 'n' : ''}">${c}</td>`)}</tr>`)}</tbody></table></div>`,
  weblink = (url, text) => (/^https?:\/\//.test(url || '') ? html`<a target="_blank" rel="noopener noreferrer" href="${url}">${text}${icon('link')}</a>` : html`${text}`),
  nothing = (title, text, action = '', pose = 'gino') => html`<div class="empty">${mascot(pose)}<h2>${title}</h2><p>${text}</p>${action}</div>`,
  screen = (hud, stage, cls = '') => html`<div class="screen ${cls}"><aside class="hud">${hud}</aside><div class="stage">${stage}</div></div>`,
  heading = (title, sub = '', cls = '') => html`<section class="slab title ${cls}"><h1>${title}</h1>${sub && html`<p>${sub}</p>`}</section>`;
const val = (id) => (document.getElementById(id)?.value ?? '').trim(),
  num = (id, lo = 0, hi = 1e6) => clamp(val(id), lo, hi);

/* ---------- sound ---------- */
/* The app only says what happened. Which recording that is lives here, and sound/sound.js plays it. */
const HEARD = { open: 'open', close: 'close', saved: 'write', stamp: 'write', tick: 'on', untick: 'off', fav: 'star', unfav: 'unstar', place: 'add', takeoff: 'remove', error: 'no', night: 'cork', oven: 'launch', heat: 'oven-lit', timerTurn: 'turn', finish: 'cheers', list: 'receipt', door: 'page', page: 'page', deal: 'deal', flip: 'flip', lock: 'lock', bell: 'counter-bell' };
const STANDIN = { deal: 'page', flip: 'page', lock: 'on', 'counter-bell': 'turn' };
const Dj = () => window.DoughSound;
const cue = (name, gain) => { const d = Dj(), k = HEARD[name]; if (!d || !k) return; d.play(d.names.includes(k) ? k : STANDIN[k] || 'tap', gain ? { gain } : {}); };
function startSound() {
  if (!Dj()) return;
  S.audio ??= { effects: S.sound !== false, room: S.sound !== false, level: 0.8 };
  /* everything plays at every launch unless it was muted */
  Dj().init(S.audio, (p) => { S.audio = p; S.sound = p.effects; save(); });
  let shown;
  /* the bar button is only swapped when what it shows changes, so a tune starting never eats a click */
  Dj().onChange((a) => { showRadio(); if (a.muted !== shown) { shown = a.muted; const b = $('#soundbtn'); if (b) b.outerHTML = put(soundBtn()); } if ($('#soundsheet')) redraw('soundsheet', soundControls); });
}
const soundBtn = () => { const off = !!Dj()?.state.muted; return Dj() ? btn(off ? 'Muted' : 'Sound on', () => Dj().toggleMute(), { ic: off ? 'mute' : 'sound', label: off ? 'Turn the sound on' : 'Mute all sound', cls: 'mini soundbtn', id: 'soundbtn' }) : ''; };
function soundControls() {
  const d = Dj(), a = d?.state;
  if (!a) return html`<p>The sound files are missing from this copy.</p>`;
  return html`${tickbox('Sound', 'aud-on', !a.muted, (v) => d.set({ muted: !v }), a.muted ? 'Music and kitchen sounds are both off' : a.playing ? 'Playing ' + a.track : 'Music and kitchen sounds together')}<div class="chips">${d.tracks.map((t) => html`<button type="button" class="chip ${a.file === t.file && !a.muted ? 'on' : ''}"${on(() => d.playTrack(t.file))}>${t.title}</button>`)}</div><label class="field"><span class="lab">Volume</span><input id="aud-level" type="range" min="0" max="1" step="0.05" value="${a.level}"${onInput((e) => d.set({ level: Number(e.target.value) }))}></label>`;
}

/* ---------- toast, with an undo when there is something to undo ---------- */
let toastTimer;
function toast(text, undo) {
  const box = $('#toast');
  (dlg.open ? dlg : document.body).append(box);
  render(box, () => html`<span>${text}</span>${undo && btn('Undo', () => { undo(); box.className = ''; }, { ic: 'undo', cls: 'mini' })}`);
  box.className = 'show';
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (box.className = ''), undo ? 9000 : 3600);
}

/* ---------- the right-click menu: a list of [words, what to do, picture, colour] ---------- */
const closeMenu = () => $('.ctx')?.remove();
function popup(e, items) {
  closeMenu();
  const list = items.filter(Boolean), box = document.createElement('div');
  if (!list.length) return;
  box.className = 'ctx';
  ($('dialog').open ? $('dialog') : document.body).append(box);
  render(box, () => list.map(([text, fn, ic, cls = '']) => btn(text, () => { closeMenu(); fn(); }, { ic, cls: 'mini ' + cls })));
  const at = e.target.getBoundingClientRect(), x = e.clientX || at.left + 24, y = e.clientY || at.top + 24;
  box.style.left = Math.max(4, Math.min(x, innerWidth - box.offsetWidth - 8)) + 'px';
  box.style.top = Math.max(4, Math.min(y, innerHeight - box.offsetHeight - 8)) + 'px';
  box.firstElementChild.focus({ preventScroll: true });
}
/* Put ${ctx(() => [...])} on anything that should answer a right click. */
const ctx = (items) => onMenu((e) => popup(e, items()));
document.addEventListener('pointerdown', (e) => { if (!e.target.closest?.('.ctx')) closeMenu(); }, true);
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && $('.ctx')) { e.preventDefault(); e.stopPropagation(); closeMenu(); } }, true);
addEventListener('scroll', closeMenu, true);
addEventListener('resize', closeMenu);

/* ---------- dialogs, which stack: Escape goes back one ---------- */
const dlg = $('dialog');
let sheets = [];
function sheet(title, view, { cls = '', onClose } = {}) {
  const from = document.activeElement;
  sheets.push({ title, view, cls, onClose, from });
  drawSheet(true);
  cue('open');
}
function drawSheet(top = false) {
  const s = sheets.at(-1), y = dlg.scrollTop;
  if (!s) return;
  if ($('#toast', dlg)) document.body.append($('#toast'));
  dlg.className = s.cls;
  render(dlg, () => html`<header class="sheethead">${sheets.length > 1 ? iconBtn('left', 'Back', backSheet) : ''}<h2 id="sheettitle">${typeof s.title === 'function' ? s.title() : s.title}</h2>${iconBtn('x', 'Close', closeSheets)}</header><div class="sheetbody">${s.view()}</div>`);
  if (!dlg.open) dlg.showModal();
  dlg.scrollTop = top ? 0 : y;
  if (top) (($('[data-first]', dlg) || $('.sheethead .btn:last-child', dlg))?.focus({ preventScroll: true }));
}
function backSheet() {
  const s = sheets.pop();
  s?.onClose?.();
  if (sheets.length) drawSheet(); else closeSheets();
  s?.from?.isConnected && s.from.focus({ preventScroll: true });
}
function closeSheets(quiet) {
  const first = sheets[0]?.from;
  while (sheets.length) sheets.pop().onClose?.();
  if ($('#toast', dlg)) document.body.append($('#toast'));
  if (dlg.open) { dlg.close(); if (!quiet) cue('close'); }
  dlg.innerHTML = '';
  first?.isConnected && first.focus({ preventScroll: true });
}
dlg.addEventListener('cancel', (e) => { e.preventDefault(); backSheet(); });
dlg.addEventListener('mousedown', (e) => { if (e.target === dlg && !sheets.at(-1)?.cls.includes('must')) { const r = dlg.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) backSheet(); } });
function ask(title, text, yes, { danger = false, no = 'Cancel' } = {}) {
  return new Promise((ok) => {
    let answer = false;
    sheet(title, () => html`<p class="big">${text}</p><div class="row end">${btn(no, () => backSheet())}${btn(yes, () => { answer = true; backSheet(); }, { cls: danger ? 'red' : 'gold' })}</div>`, { cls: 'small', onClose: () => setTimeout(() => ok(answer)) });
  });
}

/* ---------- pages ---------- */
const views = {};
let route = { name: 'home', a: '', b: '' };
function show(name, a = '', b = '', { keep = false, push = true } = {}) {
  /* names used by older links */
  if (name === 'ledger') name = 'prices';
  if (name === 'prices' && store.guest) name = 'home';
  /* Deal Me is a pop-up over the Collection now; older links still find it */
  if (name === 'deal') { show('collection', '', '', { push }); return dealMe(); }
  if (name === 'journal') [name, a] = [a === 'freezer' || a === 'batches' ? 'lab' : 'nights', a || 'bakes'];
  if (name === 'lab') a = undefined;
  if (!views[name]) name = 'home';
  const y = scrollY, moved = name !== route.name || a !== route.a || b !== route.b;
  const was = route.name;
  closeMenu();
  closeSheets(true);
  route = { name, a, b };
  const hash = '#' + [name, a, b].filter(Boolean).map(encodeURIComponent).join('/');
  if (moved && name !== was) cue('page');
  if (push && location.hash !== hash) try { history.pushState(null, '', hash); } catch {}
  draw();
  scrollTo(0, keep || !moved ? y : 0);
}
function draw() {
  document.body.dataset.page = route.name;
  document.body.classList.toggle('bigtext', !!S.bigText);
  document.body.classList.toggle('calm', !!S.calm);
  drawBar();
  render($('main'), () => views[route.name](route.a, route.b));
  document.title = (views[route.name].title || 'Doughbound') + (route.name === 'home' ? '' : ' · Doughbound');
  views[route.name].after?.();
}
const refresh = () => { const y = scrollY; draw(); scrollTo(0, y); if (sheets.length) drawSheet(); };
function fromHash() {
  const [name, a, b] = location.hash.slice(1).split('/').map((x) => { try { return decodeURIComponent(x); } catch { return ''; } });
  show(name || 'home', a, b, { push: false });
}
addEventListener('popstate', fromHash);

const NAV = [['home', 'Kitchen', 'home'], ['collection', 'Collection', 'cards'], ['nights', 'Pizza Nights', 'nights'], ['lab', 'Dough Lab', 'dough'], ['maker', 'Pizza Maker', 'pizza']];
const SAVE_WORDS = { opening: '', saving: 'Saving', saved: 'Saved', full: 'Not saved', off: 'Not saving', clash: 'Open twice', guest: 'Guest, not saved' };
function drawBar() {
  render($('#bar'), () => html`<a class="brand" href="#home" aria-label="Doughbound, back to the kitchen"${on(() => show('home'))}>${ginoFace()}<span>Doughbound</span></a>
    <nav aria-label="Main">${NAV.map(([k, t, ic]) => html`<a href="#${k}" class="${route.name === k ? 'on' : ''}" ${route.name === k ? raw('aria-current="page"') : ''}${on(() => show(k))}>${icon(ic)}<span>${t}</span></a>`)}</nav>
    <div class="tools"><span id="savestate" role="status" class="${store.state}">${SAVE_WORDS[store.state]}</span>${soundBtn()}${iconBtn('gear', 'Settings', settings)}</div>`);
}
/* Gino in pixels, drawn by hand at 22 by 22 (tools/logo.py) */
const ginoFace = () => raw('<svg viewBox="0 0 22 22" class="logo" shape-rendering="crispEdges" aria-hidden="true"><path fill="#2a1730" d="M6 0h4v1h-4zM12 0h4v1h-4zM4 1h2v1h-2zM10 1h2v1h-2zM16 1h2v1h-2zM3 2h1v1h-1zM18 2h1v1h-1zM3 3h1v1h-1zM18 3h1v1h-1zM3 4h1v1h-1zM18 4h1v1h-1zM4 5h1v1h-1zM17 5h1v1h-1zM4 6h1v1h-1zM17 6h1v1h-1zM4 7h1v1h-1zM17 7h1v1h-1zM3 8h1v1h-1zM18 8h1v1h-1zM2 9h1v1h-1zM19 9h1v1h-1zM2 10h1v1h-1zM6 10h2v1h-2zM14 10h2v1h-2zM19 10h1v1h-1zM1 11h1v1h-1zM6 11h2v1h-2zM14 11h2v1h-2zM20 11h1v1h-1zM1 12h1v1h-1zM20 12h1v1h-1zM1 13h1v1h-1zM20 13h1v1h-1zM1 14h1v1h-1zM20 14h1v1h-1zM1 15h1v1h-1zM20 15h1v1h-1zM2 16h1v1h-1zM19 16h1v1h-1zM2 17h1v1h-1zM19 17h1v1h-1zM3 18h1v1h-1zM18 18h1v1h-1zM4 19h1v1h-1zM17 19h1v1h-1zM4 20h1v1h-1zM17 20h1v1h-1zM5 21h12v1h-12z"/><path fill="#fffaf2" d="M6 1h4v1h-4zM12 1h4v1h-4zM4 2h14v1h-14zM4 3h13v1h-13zM4 4h12v1h-12zM6 5h9v1h-9zM5 6h11v1h-11z"/><path fill="#d5cbe0" d="M17 3h1v1h-1zM16 4h2v1h-2zM5 5h1v1h-1zM15 5h2v1h-2zM16 6h1v1h-1zM5 7h12v1h-12z"/><path fill="#f8e4bf" d="M4 8h14v1h-14zM3 9h2v1h-2zM8 9h6v1h-6zM17 9h2v1h-2zM3 10h3v1h-3zM8 10h6v1h-6zM16 10h3v1h-3zM2 11h4v1h-4zM8 11h2v1h-2zM12 11h2v1h-2zM16 11h4v1h-4zM2 12h2v1h-2zM6 12h3v1h-3zM13 12h3v1h-3zM18 12h2v1h-2zM2 13h1v1h-1zM4 13h3v1h-3zM15 13h3v1h-3zM19 13h1v1h-1zM2 14h1v1h-1zM19 14h1v1h-1zM2 15h2v1h-2zM10 15h2v1h-2zM18 15h2v1h-2zM4 16h14v1h-14z"/><path fill="#6a3720" d="M5 9h3v1h-3zM14 9h3v1h-3zM3 13h1v1h-1zM7 13h3v1h-3zM12 13h3v1h-3zM18 13h1v1h-1zM3 14h16v1h-16zM4 15h5v1h-5zM13 15h5v1h-5z"/><path fill="#ef9a86" d="M10 11h2v1h-2zM4 12h2v1h-2zM9 12h4v1h-4zM16 12h2v1h-2zM10 13h2v1h-2z"/><path fill="#e3bf8d" d="M9 15h1v1h-1zM12 15h1v1h-1zM3 16h1v1h-1zM18 16h1v1h-1z"/><path fill="#e8432f" d="M3 17h16v1h-16zM5 18h12v1h-12zM9 19h4v1h-4zM10 20h2v1h-2z"/><path fill="#a92a22" d="M4 18h1v1h-1zM17 18h1v1h-1zM7 19h2v1h-2zM13 19h2v1h-2zM9 20h1v1h-1zM12 20h1v1h-1z"/><path fill="#2f6b45" d="M5 19h2v1h-2zM15 19h2v1h-2zM5 20h4v1h-4zM13 20h4v1h-4z"/></svg>');
/* A line across the top that stays until the problem is gone. */
function drawAlarm() {
  const box = $('#alarm'), st = store.state;
  render(box, () => st === 'full' ? html`${icon('warn')}<p><b>Your last change is not saved.</b> The browser is out of room or refused the write. Export a backup now, then try again.</p>${btn('Export backup', exportBackup, { ic: 'save', cls: 'mini' })}${btn('Try again', () => { store.dirty = true; store.flush(); }, { cls: 'mini' })}`
    : st === 'off' ? html`${icon('warn')}<p><b>Nothing can be saved in this window.</b> Private browsing or blocked storage does this. You can still cook, but export a backup before closing.</p>${btn('Export backup', exportBackup, { ic: 'save', cls: 'mini' })}`
    : st === 'clash' ? html`${icon('warn')}<p><b>Doughbound is open in another window, and that one saved after this one.</b> Load the newer version to carry on here.</p>${btn('Load the newer version', async () => { await store.reload(); refresh(); }, { cls: 'mini gold' })}` : '');
  box.hidden = !['full', 'off', 'clash'].includes(st);
}
store.onChange = (st) => { const s = $('#savestate'); if (s) { s.textContent = SAVE_WORDS[st]; s.className = st; } drawAlarm(); };

/* Cards lean towards the pointer. */
let leaning;
document.addEventListener('pointermove', (e) => {
  if (S.calm || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const c = e.target.closest?.('.card');
  if (leaning && leaning !== c) { leaning.style.removeProperty('--rx'); leaning.style.removeProperty('--ry'); }
  leaning = c;
  if (!c) return;
  const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
  c.style.setProperty('--ry', round(x * 16, 1) + 'deg');
  c.style.setProperty('--rx', round(-y * 12, 1) + 'deg');
}, { passive: true });
