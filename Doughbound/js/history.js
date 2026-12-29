'use strict';
/* Looking back: every bake and the best scores. These are the tabs beside the list of nights. */
const PAST = [['', 'Nights', 'nights'], ['bakes', 'Every bake', 'camera'], ['best', 'Best scores', 'star']];
const bakedPies = () => doneNights().flatMap((n) => n.line.map((l) => ({ n, l })));
const pastTabs = (t) => html`<nav class="steps" aria-label="Pizza nights">${PAST.map(([k, x, ic]) => html`<button type="button" class="${k === t ? 'on' : ''}"${on(() => show('nights', k))}>${icon(ic)}<b>${x}</b></button>`)}</nav>`;
function pastPage(t) {
  const pies = bakedPies(), scored = pies.filter((x) => x.l.rate), [hud, stage] = { bakes: bakesPage, best: bestPage }[t](pies, scored);
  return screen(html`${heading('Pizza Nights', pies.length ? plural(pies.length, 'pizza') + ' over ' + plural(doneNights().length, 'night') : 'Your own pizza history')}${pastTabs(t)}${hud}`, stage, 'cloth');
}
function bakesPage(pies, scored) {
  return [pies.length > 1 ? slab(wells([['Different pizzas', new Set(pies.map((x) => x.l.id)).size], scored.length ? ['Average score', round(sum(scored.map((x) => x.l.rate)) / scored.length, 1)] : null, ['With a photo', pies.filter((x) => x.l.photo).length]])) : '',
    (pies.length ? html`<div class="polaroids">${pies.map(({ n, l }, j) => html`<article class="polaroid" style="--r:${((j * 37) % 7) - 3}deg"${on(() => show('nights', n.id))}${ctx(() => [['Open that night', () => show('nights', n.id), 'right'], ['Delete that whole night', () => dropNight(n), 'bin', 'red']])}><div class="shot base-${baseOf(l.snapshot)}">${l.photo ? html`<img src="${l.photo}" alt="">` : pie(l.snapshot)}</div><h3><button type="button" class="cardname"${on(() => show('nights', n.id))}>${l.snapshot.name}</button></h3><p>${dateText(n.date)}${l.rate ? html`, <b>${l.rate}/10</b>` : ''}</p>${l.note ? html`<p class="hand">${l.note}</p>` : ''}</article>`)}</div>` : nothing('Nothing baked yet', 'Close a pizza night and each pizza gets a photo card here, with your photo, score and notes.', btn('Deal a pizza night', () => startNight(), { ic: 'deal', cls: 'gold' }), 'read'))];
}
function bestPage(pies, scored) {
  return ['', (scored.length ? html`<div class="cards">${[...new Set(scored.map((x) => x.l.id))].map((id) => by(id)).filter(Boolean).sort((a, b) => rating(b) - rating(a)).map((p) => card(p, { sub: rating(p) + ' out of 10, baked ' + (bakedCount(p.id) === 1 ? 'once' : bakedCount(p.id) + ' times') }))}</div>` : nothing('No scores yet', 'Score a pizza out of ten and your favourites line up here.', '', 'proud'))];
}
