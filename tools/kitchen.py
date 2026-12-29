"""Packs the kitchen's lights, depth and markings for the app and writes Doughbound/js/kitchen-art.js.

    python tools/kitchen.py <folder with kitchen.exr and kitchen.json>        (needs numpy, OpenEXR and Pillow)

The render holds the light of the fire, of the lamps and of the evening outside as three pictures, plus how far away
everything is. js/stage.js mixes them, so the fire can flicker and Gino can throw real shadows."""
import base64, io, json, sys
from pathlib import Path
import numpy as np
import OpenEXR
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1])
APP = ROOT / 'Doughbound'
STATIONS = ('quick_bake', 'pizza_maker', 'dough_lab', 'ledger', 'pizza_nights', 'collection')
TOP, GAMMA = 6., 2.6            # brightest light kept, and how the steps are spread (js/stage.js undoes both)
NEAR, FAR = 28., 56.
rng = np.random.default_rng(1)


def layer(ch, name):
    for k, v in ch.items():
        if k.split('.')[0] == name:
            p = np.asarray(v.pixels, np.float32)
            if p.ndim == 3: return p[..., :3]
    ks = [k for k in ch if k.startswith(name + '.')]
    if len(ks) == 1: return np.asarray(ch[ks[0]].pixels, np.float32)
    return np.stack([np.asarray(ch[next(k for k in ks if k.endswith('.' + c))].pixels, np.float32) for c in 'RGB'], -1)


def uri(img, **k):
    b = io.BytesIO(); img.save(b, 'WEBP', method=6, **k)
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode(), len(b.getvalue())


def main():
    ch = OpenEXR.File(str(SRC / 'kitchen.exr')).channels()
    info = json.loads((SRC / 'kitchen.json').read_text())
    data, sizes = {}, {}
    for n in ('fire', 'lamps', 'window'):
        c = np.clip(np.nan_to_num(layer(ch, n)), 0, TOP) / TOP
        e = c ** (1 / GAMMA) * 255 + rng.uniform(-.5, .5, c.shape)      # a little noise hides the steps in the dark
        data[n], sizes[n] = uri(Image.fromarray(np.clip(np.round(e), 0, 255).astype(np.uint8)), quality=90)
    z, ids = layer(ch, 'depth'), layer(ch, 'index')
    z, ids = (a[..., 0] if a.ndim == 3 else a for a in (z, ids))
    d = np.clip((z - NEAR) / (FAR - NEAR), 0, 1); q = np.round(d * 4095).astype(np.uint16)
    pic = np.stack([(q >> 4).astype(np.uint8), ((q & 15) * 16).astype(np.uint8), (np.round(ids) * 20).astype(np.uint8)], -1)
    data['depth'], sizes['depth'] = uri(Image.fromarray(pic), lossless=True, exact=True)
    st, v = info['stations'], info['view']
    h, w = z.shape
    spots = {k: {'centre': st[k]['centre'], 'label': st[k]['label'], 'outline': st[k]['outline'], 'id': info['ids'].index(k) + 1} for k in STATIONS}
    for k, xy in {'quick_bake': (.135, .415), 'pizza_nights': (.832, .915)}.items(): spots[k]['label'] = list(xy)
    world = {'view': {'w': v['width'], 'h': v['height'], 'vmid': v['vmid'], 'sin': round(v['sin'], 6), 'cos': round(v['cos'], 6), 'rw': 2520, 'rh': 1400},
             'light': {'top': TOP, 'gamma': GAMMA, 'near': NEAR, 'far': FAR, 'dist': 40}, 'spots': spots, 'chalkboard': info['chalkboard'], 'frames': info['frames'], 'clock': info['clock'],
             'radioBox': st['radio']['box'], 'bellBox': st['bell']['box'], 'points': info['points'], 'bench': info['bench'], 'window': info['window']}
    out = APP / 'js' / 'kitchen-art.js'
    out.write_text('// Built by tools/kitchen.py from the kitchen render.\nconst WORLD = ' + json.dumps(world, separators=(',', ':')) + ';\nconst KITCHEN_LIGHT = ' + json.dumps(data, separators=(',', ':')) + ';\n')
    print(f'{w} x {h}', {k: f'{s // 1024} KB' for k, s in sizes.items()}, f'total {out.stat().st_size / 1e6:.1f} MB')


main()
