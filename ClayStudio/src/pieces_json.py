"""pieces_json.py : writes pieces.json for the app from the pictures that exist. Run through: python pieces.py -- json"""
from pieces import *
APP = os.environ.get('APP_DATA', '/mnt/project-files/doughbound/app/data')
SIMILAR = {'Lamb': 'beef', 'Leek': 'white onion', 'Coriander': 'parsley', 'Mascarpone': 'white sauce', 'Hoisin sauce': 'BBQ sauce', 'Speck': 'prosciutto', 'Pancetta': 'bacon', 'Guanciale': 'bacon'}   # drawn with another food's picture
NOTHING = {'Vodka', 'Water', 'Salt'}; GONE = object()
def size_of(p):
    with open(p, 'rb') as f: return struct.unpack('>II', f.read(24)[16:24])
def have(n): return os.path.exists(os.path.join(OUT, n))
def piece_files(k):
    out = []
    for i in range(4):
        n = f'{k}-{i+1}.png'
        if have(n): w, h = size_of(os.path.join(OUT, n)); out.append(dict(file=n, w=w, h=h, x=w / 2, y=h / 2))
    return out
def names():
    seen = {}
    for l in open(os.path.join(APP, 'foods.txt'), encoding='utf-8'):
        if l.strip() and l[0] != '#': a = [x.strip() for x in l.split('|')]; seen[a[0]] = a[6] if len(a) > 6 else ''
    d = json.load(open(os.path.join(APP, 'recipes.json'), encoding='utf-8')); d = d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list))
    for r in d:
        for n in names_of(r): seen.setdefault(n, '')
    return [n for n, stage in seen.items() if stage != 'dough']
def entry(n):
    k = None if n in NOTHING else taxonomy.look_up(n)
    if n in NOTHING or k == 'none': return dict(type='none')
    if k is None: return dict(type='missing')
    t, k = k.split(':'); e = {'base': dict(type='base', base=k), 'cheese': dict(type='cheese', tone=k), 'pour': dict(type='drizzle', drizzle='olive_oil' if k == 'oil' else k), 'top': dict(type='piece', pieces=[k])}[t]
    if t == 'base' and k in POUR: e['second_sauce_drizzle'] = k
    if k == 'mushrooms': e['pieces'] = ['mushroom_slice', 'mushroom_cap', 'mushroom_oyster']
    if k == 'seafood': e['pieces'] = ['prawn', 'calamari', 'mussel']
    if k == 'tomato_fresh': e['pieces'] = ['tomato_slice']; e['when_no_sauce'] = dict(type='base', base='tomato')
    if n in SIMILAR: e['stand_in_for_now'] = SIMILAR[n]
    return e
def write():
    crusts = {}
    for f in FORMLIST:
        fs = {b: crust_name(f, b) for b in BASES if have(crust_name(f, b))}
        if not fs: continue
        P = crust_of(f); a = np.linspace(0, 2 * np.pi, 72, endpoint=False); inside = P.Rin(a) - .012; crusts[f] = dict(files=fs, inside=[round(float(x), 3) for x in inside], inside_min=round(float(inside.min()), 3))
    ps = {}; keys = list(ORDER)
    for k in keys:
        fl = piece_files(k)
        if fl: n, size, kind, mode, sc, ex = RULES[k]; ps[k] = dict(files=fl, count=n, spacing=size, spacing_factor=ex.get('space', 1.), reach=ex.get('rmax', .98), small=k in SMALL, layer=keys.index(k), made_at=[round(baked_scale(k, i) / 1.1, 3) for i in range(4)], usual_scale=list(sc))
    pud = {t: dict(files=piece_files('cheese-' + t), count=6, count_alone=8, spacing=.15, reach=.93) for t in PUDDLES if piece_files('cheese-' + t)}
    out = dict(version=1, canvas=SIZE, px_per_unit=PPU, y_squash=round(float(SE), 4), centre=dict(x=SIZE / 2, y=round(SIZE / 2 - (LAYER_Z - .05) * CE * PPU, 1)),
        how_to=['1 unit is the pizza radius. A spot (x, y) on the pizza, y pointing away from you, is at pixel centre.x + x*px_per_unit, centre.y - y*px_per_unit*y_squash on the 768 px crust.', 'Paste every picture 1:1. The piece\'s own x,y (always the middle of its picture) goes on that spot. Do not turn pieces: the light would turn too. Pick one of the four at random instead.', 'Stack: crust, shred OR cheese puddles, pieces from low layer to high, with the olive oil drizzle just before the first piece marked small, then the other drizzles.', 'Keep a spot inside the crust: at angle a (0 = right, anticlockwise, 72 equal steps) its distance from the centre is at most inside[a] - 0.6*spacing. Also keep it within reach * that.', 'Two pieces of the same topping want their centres at least 2 * spacing * spacing_factor apart. Try about 60 random spots for each piece and keep the best one. Different toppings may overlap: about 0.85 of (spacing + other spacing), 0.55 when the new piece is small.', 'count is for a topping on its own. For toppings that are not small, multiply it by crowd[number of non-small toppings on this pizza]. Small ones are not reduced; use 1.2 times when there are one or two toppings.', 'Basil next to another big topping: 5 leaves. When an ingredient has three mushroom pieces, use all three.', 'Pictures have no shadow under them. Shred and drizzle layers are 768 px and go straight on top at 0,0.', 'Shredded cheese: use for tone mozz, ched or scam on thin or pan crusts, or with pepperoni, salami, chorizo, ham, bacon, chicken or beef. Otherwise use puddles. fior is always puddles. ched has no puddles.', 'No sauce in the recipe: use the oil base. A second sauce goes on as its second_sauce_drizzle.'],
        crowd={'0': 1.15, '1': 1.1, '2': .85, '3': .7, '4': .56, '5': .56, '6+': .46}, crusts=crusts,
        shreds={f: {t: shred_name(f, t) for t in TONES if have(shred_name(f, t))} for f in FORMLIST if any(have(shred_name(f, t)) for t in TONES)}, drizzles={k: {v: pour_name(f, k) for v, f in (('round', 'classic'), ('pan', 'pan')) if have(pour_name(f, k))} for k in ['olive_oil', *POUR] if have(pour_name('classic', k))},
        puddles=pud, pieces=ps, ingredients={n: entry(n) for n in names()})
    p = os.path.join(OUT, 'pieces.json'); open(p + '.part', 'w', encoding='utf-8').write(json.dumps(out, indent=1, ensure_ascii=False)); os.replace(p + '.part', p)
    miss = [n for n, e in out['ingredients'].items() if e['type'] == 'missing']; nopic = sorted({k for e in out['ingredients'].values() for k in e.get('pieces', []) if k not in ps}); log('pieces', len(ps), 'crusts', sum(len(c['files']) for c in crusts.values()), 'unknown names', miss, 'no picture yet', nopic, 'not on the list', {n: e for n, e in out['ingredients'].items() if e['type'] == 'none'}.keys())
write()
