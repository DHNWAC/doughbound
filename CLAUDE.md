# Doughbound

A pizza-making companion that runs in the browser. The live code is in `Doughbound/`: plain HTML, CSS and JavaScript, both source and runnable app. It runs two ways: as a website (Vercel serves `Doughbound/`, see `vercel.json`) and opened from disk on Windows.

## Start here

1. Read `docs/Engineering.md`. `CHANGELOG.md` says what changed.
2. Run `npm install`, `npm run check` and `npm test`. See `docs/Build-and-test.md`.
3. Keep every recipe ID, `version: 1` backups, prices at time of bake and frozen batch references working.
4. The look: a cosy rainy-evening pizzeria, playing cards, chunky pixel lettering, plain words. No game rewards, no sarcasm, no casino language.
5. Art comes from the ClayStudio scripts. Masters go through `tools/art.py`; never hand-edit `js/art.js`.

## Publishing

This repository and its website may be public. Never commit saved data or backups, personal details, reference pictures, or restaurant logos (`Doughbound/js/logos.js` is ignored on purpose).

Commit as the repository owner and leave out `Co-Authored-By` lines: Vercel's free plan can refuse to deploy a private repository with other commit authors.

Never use the developer's everyday browser profile for automated tests, and never clear their saved app data.

Quantities, nutrition, dietary flags and methods need independent checks before anyone relies on them.
