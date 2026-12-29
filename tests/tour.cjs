/* Takes the pictures in screenshots/, with a made-up kitchen in a throwaway profile. node tests/tour.cjs [width height] */
const path = require('node:path'), { open, root } = require('./browser.cjs');
(async () => {
  const size = [Number(process.argv[2]) || 1920, Number(process.argv[3]) || 1080], a = await open({ size }), p = a.page;
  await p.evaluate(() => {
    const old = newNight({ name: 'Friday pizza night', count: 6, date: stamp(Date.now() - 6 * 864e5) }); old.id = 'old';
    old.line = ['margherita', 'pepperoni', 'mortadella', 'marinara', 'otto-ricotta-basil', 'luigi-s-pizza-bar-garlic-prawns'].map((id) => line(by(id)));
    old.line.forEach((l, j) => { l.rate = [9, 8, 7, 6, 8, 9][j]; l.note = ['The good one', '', 'More basil next time', '', '', 'Drain the prawns'][j]; });
    const next = newNight({ name: 'Six for dinner', count: 6, target: [2, 4, 1], date: stamp(new Date(new Date().setHours(19, 0, 0, 0)).getTime() + 3 * 864e5) }); next.id = 'next';
    S.nights = [next, old]; archive(old); next.line = ['margherita', 'prawn', 'eggplant', 'diavola'].map((id) => line(by(id) || MENU[0]));
    save();
    draft.ingredients = [['Tomato sauce', 65], ['Fior di latte', 80], ['Prawns', 50], ['Capsicum', 35], ['Basil', 3]]; drawer = 'Seafood';
  });
  const stops = [['kitchen', 'home'], ['collection', 'collection'], ['menu', 'nights', 'next', 'menu'], ['shopping', 'nights', 'next', 'shop'], ['timetable', 'nights', 'next', 'dough'], ['deal-me', 'deal'], ['past-night', 'nights', 'old'], ['every-bake', 'nights', 'bakes'], ['dough-lab', 'lab'], ['pizza-maker', 'maker'], ['prices', 'prices']];
  for (const [name, ...at] of stops) { await p.evaluate((x) => show(...x), at); await p.waitForTimeout(900); await p.screenshot({ path: path.join(root, 'screenshots', name + '.jpg'), type: 'jpeg', quality: 86 }); }
  await p.evaluate(() => { show('collection'); detail(by('margherita')); }); await p.waitForTimeout(700); await p.screenshot({ path: path.join(root, 'screenshots', 'recipe.jpg'), type: 'jpeg', quality: 86 });
  await a.close(); if (a.errors.length) { console.error(a.errors); process.exit(1); }
})();
