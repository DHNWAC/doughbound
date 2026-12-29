'use strict';
/* The Dough Lab: what to weigh, when to do it, and what to change next time. */
let labFor = '';
const setLab = (o, full = true) => { S.lab = { ...active(), ...o }; save(); if (full) refresh(); else { redraw('labout', labOut); redraw('labhud', labHud); } };
const slipRow = (k, g, cls = '') => html`<li class="${cls}"><b class="num">${grams(g)} g</b><span>${k}</span></li>`;
/* What to put on the scale, in the order you need it. */
function weighSlip(d) {
  const z = calc(d), t = waterHelp(d), pre = z.pf > 0, flourOf = (x) => FLOURS.includes(x[0]) || x[0] === d.flour || x[0] === d.flour2, rest = z.a.filter((x) => !flourOf(x) && x[0] !== 'Water' && x[0] !== d.yeast), flours = z.a.filter(flourOf), leaven = z.a.find((x) => x[0] === d.yeast);
  const yeastRow = leaven && slipRow(d.yeast === 'Starter' ? 'Starter, fed and bubbly' : d.yeast, leaven[1]);
  /* the yeast is the one weight small enough for the scale's rounding to matter */
  const rough = leaven && d.yeast !== 'Starter' && Math.abs(Number(grams(leaven[1])) - leaven[1]) > leaven[1] * 0.1;
  return html`${pre ? html`<h4>The night before</h4><ul class="weigh big">${slipRow(d.flour, z.pf)}${slipRow('Water', z.pw)}${yeastRow}</ul><h4>Final mix</h4><ul class="weigh big">${flours.map(([k, g], j) => { const left = g - (j ? 0 : z.pf); return left > 0.05 ? slipRow(k, left) : ''; })}${slipRow('Water', Math.max(0, z.w - z.pw))}${rest.map(([k, g]) => slipRow(k, g))}</ul>` : html`<ul class="weigh big">${flours.map(([k, g]) => slipRow(k, g))}${slipRow('Water', z.w)}${yeastRow}${rest.map(([k, g]) => slipRow(k, g))}</ul>`}
    <p class="total">Makes <b>${plural(d.count, 'ball')}</b> of <b>${round(z.ball, 0)} g</b>. ${round(z.total, 1)} g in the bowl${priced() ? ', ' + cash(amount(z.a) / d.count) + ' each' : ''}.</p>
    ${rough ? html`<p class="tiny">That is so little yeast that your scale's 0.1 g step rounds it noticeably. Go by how the dough looks more than by the clock.</p>` : ''}
    <details class="trick"><summary>Water temperature</summary><p>${t.need < 0 ? 'Even ice water will not bring this down to ' + d.target + '°C. Chill the flour, or use less yeast.' : html`For a ${d.target}°C dough, use water at about <b>${round(t.need, 0)}°C</b>. With your ${d.water}°C water it should land near <b>${round(t.get, 0)}°C</b>.`}${t.ice > 5 && t.need >= 0 ? ' Swap ' + round(t.ice, 0) + ' g of the water for ice.' : ''}</p></details>`;
}
function timeline(d) {
  const s = schedule(d), now = Date.now(), next = s.stages.find((x) => x.at > now);
  if (s.wrong.length) return s.wrong.map((t) => note(t, 'bad'));
  return html`<ol class="times">${s.stages.map((x) => html`<li class="${x.at < now ? 'past' : x === next ? 'next' : ''}"><time><b>${clockText(x.at)}</b><small>${dayText(x.at)}</small></time><div><h4>${x.title}</h4>${x.detail ? html`<p>${x.detail}</p>` : ''}</div></li>`)}</ol>${labNotes(d, s)}`;
}
function labNotes(d, s = schedule(d)) {
  return s.notes.map((x) => x.late ? note(html`This needed starting ${away(d.hours && new Date(d.time) - d.hours * HOUR)}. You have ${hoursText(Math.max(0, x.spare))} left. ${x.fit >= 0 ? 'The ' + PRESETS[x.fit][0] + ' dough would fit.' : x.spare > 1 ? 'Bake later, or use a bought ball.' : ''}`, 'bad')
    : x.house ? note('Your house yeast rule was written for about 23 hours at room temperature. This timetable is different, so treat the first batch as a test, or switch yeast to Estimate.')
    : x.guess ? note('The yeast amount is a starting estimate from time and temperature. Tell the app how the dough turned out and it gets better.') : '');
}
function learnNote(d, use) {
  const l = learn(d);
  if (!l) return '';
  return l.change ? slab(html`<h3>From your last ${l.n} bakes like this</h3><p>The dough came out ${l.change < 0 ? 'too soft, so try a fifth less ' + (d.yeast === 'Starter' ? 'starter' : 'yeast') : 'too tight, so try a fifth more ' + (d.yeast === 'Starter' ? 'starter' : 'yeast')}.</p>${d.yeast === 'Starter' ? '' : btn('Use ' + round(l.dose, 3) + '%', () => use(l.dose), { cls: 'mini gold', ic: 'tick' })}`, 'tipslab') : slab(html`<h3>Trusted</h3><p>${l.n} bakes like this came out right. Keep the yeast where it is.</p>`, 'tipslab');
}
function labHud() {
  const d = active(), n = labFor && nightOf(labFor);
  return html`${n && !n.done ? slab(html`<h3>For ${n.name}</h3><p>Change what you like, then send it back.</p>${btn('Use for this night', () => { n.d = { ...scale(clone(active()), Math.max(1, n.line.length || n.count)), time: n.date }; const id = labFor; labFor = ''; save(); show('nights', id, 'dough'); toast('Dough updated.'); }, { ic: 'tick', cls: 'gold full' })}`, 'tipslab') : ''}
    ${learnNote(d, (dose) => setLab({ calc: 'Manual', dose: round(dose, 4) }))}
    <div class="stackrow">${n ? '' : btn('Plan a night with it', () => startNight({ d: active() }), { ic: 'nights', cls: 'gold big' })}${btn('Save this recipe', saveDough, { ic: 'save' })}</div>`;
}
const labOut = () => { const d = active(); return html`<div class="twoup">${paper(html`<h2>Weigh out</h2>${weighSlip(d)}`)}${paper(html`<header class="spread"><h2>Timetable</h2>${btn('Add to calendar', () => calendar(d, d.title), { ic: 'nights', cls: 'mini' })}</header>${timeline(d)}`)}</div>`; };
views.lab = () => {
  const d = active(), z = calc(d), sour = d.yeast === 'Starter', set = (k, lo, hi, more) => (v) => { if (v === '') return; setLab({ [k]: clamp(v, lo, hi), ...(more || {}) }, false); }, full = (k, more) => (v) => setLab({ [k]: v, ...(more ? more(v) : {}) });
  const style = PRESETS.findIndex((p) => p[0] === d.title);
  return screen(html`${heading('Dough Lab', d.title)}<nav class="styles" aria-label="Dough styles">${PRESETS.map((p, j) => html`<button type="button" class="${j === style ? 'on' : ''}"${on(() => { const was = S.lab; S.lab = { ...preset(j), method: active().method }; if (labFor && nightOf(labFor)) S.lab.time = nightOf(labFor).date; cue('flip'); save(); refresh(); toast(p[0] + ' loaded.', () => { S.lab = was; save(); refresh(); }); })}><b>${p[0]}</b><small>${j ? p[1] + '% water, ' + p[2] + ' h' : 'Your house dough'}</small></button>`)}${S.saved.map((s, j) => html`<div class="savedrow"${ctx(() => [['Delete ' + s.title, () => { S.saved.splice(j, 1); touch(); toast(s.title + ' deleted.', () => { S.saved.splice(j, 0, s); touch(); }); }, 'bin', 'red']])}><button type="button" class="mine ${d.title === s.title ? 'on' : ''}"${on(() => { S.lab = { ...clone(s), time: tonight(s.hours) }; save(); refresh(); })}><b>${s.title}</b><small>Saved by you</small></button>${iconBtn('bin', 'Delete ' + s.title, () => { S.saved.splice(j, 1); touch(); toast(s.title + ' deleted.', () => { S.saved.splice(j, 0, s); touch(); }); })}</div>`)}</nav><div id="labhud" data-sub>${labHud()}</div>`,
    html`${slab(html`<p class="styleline">${style >= 0 ? PRESETS[style][10] : 'Your own version.'}</p><div class="knobs">
        <div class="knob"><h3>How much</h3>${stepper('Balls', d.count, (v) => setLab({ count: v, ...(d.mode === 'Flour weight' ? { mode: 'Ball weight', weight: z.ball } : {}) }), { min: 1, max: 100 })}<div class="fields two">${field('Each ball', 'weight', round(z.ball, 1), { unit: 'g', min: 20, max: 2500, fn: set('weight', 20, 2500, { mode: 'Ball weight' }) })}${field('Total flour', 'grams', round(z.F, 1), { unit: 'g', min: 10, fn: set('grams', 10, 1e5, { mode: 'Flour weight' }) })}</div></div>
        <div class="knob"><h3>The mix</h3><div class="fields two">${field('Water', 'h', d.h, { unit: '%', min: 30, max: 120, fn: set('h', 30, 120) })}${field('Salt', 'salt', d.salt, { unit: '%', max: 8, fn: set('salt', 0, 8) })}${field('Oil', 'oil', d.oil, { unit: '%', max: 30, fn: set('oil', 0, 30) })}${choose('Mixing', 'mix', [['Hand', 'By hand'], ['Stand mixer', 'Stand mixer']], d.mix, full('mix', (v) => ({ friction: v === 'Hand' ? 4 : 8 })))}</div></div>
        <div class="knob"><h3>The rise</h3><div class="fields two">${choose('Raised with', 'yeast', ['Instant dry yeast', 'Active dry yeast', 'Fresh yeast', ['Starter', 'Sourdough starter']], d.yeast, full('yeast', (v) => (v === 'Starter' ? { pre: 0 } : {})))}${sour ? field('Starter', 'starter', d.starter, { unit: '%', min: 1, max: 50, fn: set('starter', 1, 50) }) : choose('Yeast amount', 'calc', [['House rule', 'House rule'], ['Estimate', 'Estimate from time'], ['Manual', 'I will set it']], d.calc, full('calc', (v) => (v === 'Manual' ? { dose: round(z.dose, 4) } : {})))}${!sour && d.calc === 'Manual' ? field('Yeast', 'dose', d.dose, { unit: '%', max: 10, fn: set('dose', 0, 10) }) : ''}${field('Room', 'room', d.room, { unit: '°C', min: 1, max: 45, fn: set('room', 1, 45) })}</div>${!sour && d.calc === 'House rule' ? html`<p class="tiny">${S.house.cool} g per kilo of flour, or ${S.house.warm} g once the room reaches ${S.house.at}°C.</p>` : ''}</div>
        <div class="knob"><h3>The clock</h3><div class="fields two">${choose('When to ball', 'method', METHODS, d.method || 'Bulk', full('method'), 'span')}${field('First pizza out at', 'time', d.time, { type: 'datetime-local', cls: 'span', fn: (v) => v && setLab({ time: v }, false) })}${field('Start to finish', 'hours', d.hours, { unit: 'h', min: 1, max: 168, fn: set('hours', 1, 168) })}${field('In the fridge', 'cold', d.cold, { unit: 'h', max: 168, fn: set('cold', 0, 168) })}${d.method === 'Balls' ? (d.cold ? field('Out of the fridge', 'proof', d.proof, { unit: 'h', max: 48, fn: set('proof', 0, 48) }) : '') : field('As balls', 'proof', d.proof, { unit: 'h', max: 48, fn: set('proof', 0, 48) })}${field('Fridge', 'fridge', d.fridge, { unit: '°C', max: 20, fn: set('fridge', 0, 20) })}</div></div></div>
      <details><summary>Flour, preferment and dough temperature</summary><div class="knobs"><div class="knob"><h3>Flour</h3><div class="fields two">${choose('Main flour', 'flour', FLOURS, d.flour, full('flour'))}${choose('Second flour', 'flour2', FLOURS, d.flour2, full('flour2'))}${field('Second flour share', 'blend', d.blend, { unit: '%', max: 100, fn: set('blend', 0, 100) })}${field('Lost to bowl and hands', 'loss', d.loss || 0, { unit: '%', max: 20, fn: set('loss', 0, 20) })}</div></div>
        ${sour ? '' : html`<div class="knob"><h3>Preferment</h3><div class="fields two">${field('Flour in it', 'pre', d.pre, { unit: '%', max: 90, fn: set('pre', 0, 90) })}${field('Its water', 'preH', d.preH, { unit: '%', min: 20, max: 150, fn: set('preH', 20, 150) })}${field('Made ahead by', 'preTime', d.preTime, { unit: 'h', max: 72, fn: set('preTime', 0, 72) })}</div></div>`}
        <div class="knob"><h3>Temperature</h3><div class="fields two">${field('Flour', 'ft', d.ft, { unit: '°C', min: -5, max: 45, fn: set('ft', -5, 45) })}${field('Water', 'water', d.water, { unit: '°C', max: 60, fn: set('water', 0, 60) })}${field('Dough target', 'target', d.target, { unit: '°C', min: 5, max: 40, fn: set('target', 5, 40) })}${field('Warmth from mixing', 'friction', d.friction, { unit: '°C', max: 40, fn: set('friction', 0, 40) })}</div></div>
        <div class="knob"><h3>From a recipe in grams</h3><p class="tiny">Type the flour and water it uses and the percentage is worked out.</p><div class="fields two">${field('Flour', 'rf', 1000, { unit: 'g', min: 1 })}${field('Water', 'rw', 625, { unit: 'g' })}</div>${btn('Work it out', () => { const f = num('rf', 1), w = num('rw'); setLab({ mode: 'Flour weight', grams: f, h: round((w / f) * 100, 2) }); toast(round((w / f) * 100, 2) + '% water.'); }, { cls: 'mini', ic: 'tick' })}</div></div></details>`, 'bench')}<div id="labout" data-sub>${labOut()}</div>`, 'wood');
};
views.lab.title = 'Dough Lab';
/* Keeps the ball weight and flour boxes honest while the other one is being typed in. */
document.addEventListener('input', (e) => { if (route.name !== 'lab' || !e.target.closest('.knobs')) return; const z = calc(active()); for (const [id, v] of [['weight', round(z.ball, 1)], ['grams', round(z.F, 1)]]) { const el = document.getElementById(id); if (el && el !== e.target) el.value = v; } });
function saveDough() {
  sheet('Save this dough', () => html`${field('Name', 'dtitle', active().title, { type: 'text', attrs: 'data-first' })}<div class="row end">${btn('Save', () => { const t = val('dtitle') || 'My dough'; S.lab = { ...active(), title: t }; S.saved = S.saved.filter((x) => x.title !== t); S.saved.unshift(clone(S.lab)); closeSheets(); touch(); cue('saved'); toast(t + ' is in your list of styles.'); }, { cls: 'gold', ic: 'save' })}</div>`, { cls: 'small' });
}
/* A calendar file with one reminder for each job. */
function icsText(d, name) {
  const s = schedule(d), z = (x) => new Date(x).toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z', safe = (t) => String(t).replace(/\\/g, '\\\\').replace(/[,;]/g, (c) => '\\' + c).replace(/\r?\n/g, '\\n');
  if (s.wrong.length) return '';
  const fold = (l) => { const out = []; while (l.length > 70) { out.push(l.slice(0, 70)); l = ' ' + l.slice(70); } return out.concat(l).join('\r\n'); };
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Doughbound//Pizza Night//EN', ...s.stages.flatMap((x) => ['BEGIN:VEVENT', 'UID:' + uid() + '@doughbound.local', 'DTSTAMP:' + z(Date.now()), 'DTSTART:' + z(x.at), 'DTEND:' + z(x.at + 6e5), 'SUMMARY:' + safe(x.title + ' (' + name + ')'), 'DESCRIPTION:' + safe(x.detail), 'BEGIN:VALARM', 'TRIGGER:PT0M', 'ACTION:DISPLAY', 'DESCRIPTION:' + safe(x.title), 'END:VALARM', 'END:VEVENT']), 'END:VCALENDAR'].map(fold).join('\r\n') + '\r\n';
}
function calendar(d, name) {
  const t = icsText(d, name);
  if (!t) return toast('Fix the timetable first.');
  download(slug(name || 'pizza night') + '.ics', t, 'text/calendar');
  toast('Saved. Open the file to add every step to your calendar.');
}
function download(name, data, type) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([data], { type }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
