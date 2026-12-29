# How it is built

Plain HTML, CSS and JavaScript. No framework, no build step, no server. The app is opened from disk in an Edge app window, and pages opened from disk cannot use JavaScript modules, so the files are ordinary scripts that share one scope. `Doughbound/index.html` lists them in order.

| File | Job |
| --- | --- |
| `js/data.js` | Pizzas, ingredients, sauces, menu checks. Built by `tools/catalogue.cjs`. Do not edit. |
| `js/art.js`, `js/pieces.js` | Which pictures exist, and the clay topping kit. Built by `tools/art.py`. |
| `js/core.js` | Every sum: dough, cost, diet labels, a night's numbers, shopping, closing a night. No page code, so tests run it alone. |
| `js/store.js` | Saving, daily copies, two-window check, and `clean()`, which reads any saved data or backup safely. |
| `js/ui.js` | `html` templates that escape everything, clicks, dialogs, pages, sound cues. |
| `js/pie.js` | Pizza pictures: finished render, else assembled from clay pieces, else a drawing. |
| `js/stage.js` | Draws the kitchen with WebGL2: the room from three light pictures and a depth picture, live fire, shadows, rain, glow, then the film look. Falls back to `art/kitchen.webp`. |
| `js/puppets.js` | Gino, the neighbours, the cat, dough and pizzas as jointed clay models. Every joint is a spring chasing an aim (`to`), so nothing ever snaps. `MOODS` holds the faces. |
| `js/world.js` | The story: who does what, and how they feel. Written as generators, one step at a time. `World.skip(seconds, step, blind)` and `World.state` drive it in tests. |
| `js/kitchen-art.js`, `js/gino-mesh.js`, `js/folk-mesh.js` | Built, do not edit. The room: `python ClayStudio/src/world/trattoria.py -- 2520 80 <folder>`, then `python tools/kitchen.py <folder>`. The models: `ginomesh.py` and `folkmesh.py` in the same place, each with `-- <the .js file>`. |
| `js/home.js` and the rest | One file for each page. |
| `sound/` | The player, the recordings, and the radio's music. |

## Rules that matter

- Never put text into a page except through `` html`...` ``. It escapes. `raw()` is only for our own markup.
- Saved data keeps `version: 1`, the database name `Doughbound` and the record `main`, so old backups load and the old app still opens. Add fields; do not rename them. Any new field must be read in `clean()`, or it is dropped on the next start.
- All pages opened from disk share one store in the same Edge profile. A copy of the app in another folder sees the same data.
- Recipe IDs in `data/recipe-ids.json` are frozen. Nights and favourites point at them.
- A closed night is a snapshot. Never recalculate it.
- Pictures loaded from disk cannot be copied out of a canvas. That is why the topping kit is a script full of data, not a folder of files.
- `n.people` and `n.count` are separate. `l.mod` is a change for one night. `n.swap` replaces an ingredient all night. `n.home` is "have it", `n.checks` is "in the trolley". `n.clock`, `lock`, `budget`, `types` and `fresh` are left over from 2.0 and no longer used.
- A night never holds more pizzas than `n.count`; add them with `putOn()`. `setMix()` keeps people, pizzas and the three diet numbers consistent.
- Every dollar figure on screen must sit behind `priced()`, so the Settings switch hides it. A test walks the pages.
- Music is on unless `S.audio.musicOff` is set, which only `sound.js` writes.

## Where facts come from

`data/menu-notes.txt` is what each kitchen's own page listed on 28 December 2026. `tools/menu-check.cjs` compares it with `Doughbound/recipes.json`. `data/foods.txt` holds each ingredient's pack, price, nutrition, dietary flags, preparation and swaps. Prices and nutrition are estimates unless `data/price-references.json` has a source.

After editing any of those: `node tools/catalogue.cjs --sync`.
