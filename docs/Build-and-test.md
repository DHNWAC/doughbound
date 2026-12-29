# Build and test

Needs Node 20 or newer, Python 3.10 or newer, and Edge or Chrome. Run `npm install` once.

    npm run check          the pizza list, ingredient book and menu notes agree
    npm test               sums (no browser), then the app in a throwaway browser profile, offline
    python tools/art.py <masters folder>    shrink new art and list it
    python tools/build.py                   builds/Doughbound-Windows.zip and the one-file version
    python tools/build.py --project         also the whole editable project as one zip
    node tests/tour.cjs                     new pictures in screenshots/

Set `EDGE_PATH` or `CHROME_PATH` if the browser is somewhere unusual. Set `APP` to test another copy, such as an unpacked zip:

    APP="/some folder/Doughbound/index.html" npm test

The tests never use your own browser profile. `builds/Doughbound-Windows-original.zip` is the first version and must stay as it is.
