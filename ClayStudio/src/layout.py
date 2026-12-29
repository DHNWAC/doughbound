"""layout.py : the cook's rules. A recipe becomes one composed pizza."""
from pizza import *
import toppings as T, taxonomy
# hand-chosen direction for the twelve fixture pizzas
ART = dict(margherita=dict(form='canotto'), marinara=dict(form='rustic'), potato=dict(form='lopsided', base='oil'), prawn=dict(form='classic'), rosa=dict(form='bubbled', base='oil'), clam=dict(form='rustic', base='white'), mortadella=dict(form='canotto', base='white'), pepperoni=dict(form='thin'), eggplant=dict(form='squared'), funghi=dict(form='lopsided', base='white'), pumpkin=dict(form='bubbled', base='oil'), diavola=dict(form='classic', char=1.35))
# piece: count, spacing size, material, mode, scale range, extra. count shrinks when a pizza has many focal toppings
RULES = {
 'basil': (6, .13, 'leaf', 'drape', (.85, 1.12), {}), 'oregano': (30, .03, 'leaf', 'drape', (.8, 1.2), {}), 'parsley': (13, .055, 'leaf', 'drape', (.8, 1.15), {}), 'rosemary': (7, .1, 'leaf', 'drape', (.8, 1.1), {}), 'thyme': (9, .07, 'leaf', 'drape', (.9, 1.1), {}), 'sage': (7, .11, 'leaf', 'drape', (.8, 1.1), {}), 'spinach': (9, .11, 'leaf', 'drape', (.8, 1.1), {}), 'rocket': (11, .12, 'leaf', 'drape', (.75, 1.05), dict(avoid=.3)), 'kale': (8, .12, 'leaf', 'drape', (.8, 1.1), {}),
 'pepperoni': (13, .13, 'meat', 'drape', (.9, 1.1), {}), 'salami': (8, .165, 'meat', 'drape', (.92, 1.1), {}), 'chorizo': (14, .1, 'meat', 'drape', (.9, 1.1), {}), 'mortadella': (5, .225, 'meat', 'drape', (1.0, 1.18), dict(rmax=.9)), 'prosciutto': (6, .19, 'meat', 'drape', (.95, 1.15), {}), 'ham': (6, .19, 'meat', 'drape', (.9, 1.1), {}), 'bacon': (7, .16, 'meat', 'drape', (.75, .95), {}), 'sausage': (11, .1, 'meat', 'rigid', (.85, 1.15), {}), 'nduja': (9, .08, 'meat', 'rigid', (.8, 1.15), {}), 'chicken': (9, .12, 'meat', 'rigid', (.85, 1.1), {}), 'beef': (12, .09, 'meat', 'rigid', (.85, 1.1), {}),
 'prawn': (7, .165, 'meat', 'rigid', (1.0, 1.15), {}), 'clam': (8, .14, 'veg', 'rigid', (1.05, 1.25), {}), 'anchovy': (7, .13, 'meat', 'drape', (.9, 1.1), {}),
 'potato': (14, .14, 'veg', 'drape', (.9, 1.1), dict(space=.72)), 'eggplant': (8, .18, 'veg', 'drape', (.95, 1.12), {}), 'zucchini': (13, .1, 'veg', 'drape', (.9, 1.1), {}), 'capsicum': (8, .12, 'veg', 'drape', (.8, 1.05), {}), 'capsicum_yellow': (6, .12, 'veg', 'drape', (.8, 1.05), {}), 'capsicum_green': (6, .12, 'veg', 'drape', (.8, 1.05), {}), 'onion_red': (20, .09, 'veg', 'drape', (.85, 1.15), dict(space=.8)), 'onion_white': (11, .1, 'veg', 'drape', (.8, 1.1), {}), 'onion_caramel': (17, .075, 'veg', 'drape', (.8, 1.1), dict(space=.7)), 'garlic_slice': (12, .055, 'veg', 'drape', (.9, 1.25), {}), 'garlic_clove': (8, .07, 'veg', 'rigid', (.9, 1.15), {}), 'chilli': (13, .05, 'veg', 'drape', (.95, 1.3), {}), 'chilli_green': (12, .05, 'veg', 'drape', (.95, 1.3), {}), 'chilli_ferment': (10, .06, 'sauce', 'rigid', (.8, 1.2), {}), 'chilli_flake': (34, .025, 'veg', 'drape', (.8, 1.2), {}),
 'mushroom_slice': (9, .13, 'veg', 'drape', (.9, 1.15), {}), 'mushroom_cap': (6, .1, 'veg', 'rigid', (.95, 1.2), {}), 'mushroom_oyster': (5, .13, 'veg', 'drape', (.95, 1.2), {}), 'olive': (13, .06, 'veg', 'rigid', (.9, 1.15), {}), 'olive_green': (12, .06, 'veg', 'rigid', (.95, 1.2), {}), 'artichoke': (7, .13, 'veg', 'drape', (.95, 1.15), {}), 'pumpkin': (10, .14, 'veg', 'rigid', (1.1, 1.4), {}), 'tomato_half': (10, .085, 'veg', 'rigid', (.9, 1.15), {}), 'tomato_slice': (6, .16, 'veg', 'drape', (.9, 1.1), {}), 'tomato_sundried': (10, .07, 'veg', 'rigid', (.85, 1.15), {}), 'corn': (45, .03, 'veg', 'rigid', (.9, 1.1), {}), 'broccoli': (9, .1, 'leaf', 'rigid', (.9, 1.2), {}), 'asparagus': (8, .14, 'veg', 'drape', (.8, 1.05), {}), 'pineapple': (9, .12, 'veg', 'rigid', (.85, 1.1), {}), 'fig': (8, .11, 'veg', 'drape', (.9, 1.15), {}), 'truffle': (10, .1, 'veg', 'drape', (.8, 1.1), {}), 'caper': (17, .035, 'veg', 'rigid', (.9, 1.2), {}), 'egg': (1, .2, 'cheese', 'drape', (1.1, 1.2), dict(rmax=.15)),
 'pickle': (12, .08, 'veg', 'drape', (.9, 1.15), {}), 'apple': (11, .1, 'veg', 'drape', (.9, 1.1), {}), 'pear': (10, .1, 'veg', 'drape', (.9, 1.1), {}), 'peach': (9, .1, 'veg', 'drape', (1., 1.2), {}), 'avocado': (9, .1, 'veg', 'drape', (1., 1.15), {}), 'fennel': (13, .08, 'veg', 'drape', (.8, 1.1), {}), 'carrot': (13, .075, 'veg', 'drape', (.8, 1.1), {}), 'kimchi': (8, .13, 'leaf', 'drape', (.75, .95), {}), 'black_bean': (30, .035, 'veg', 'rigid', (.9, 1.2), {}), 'cranberry': (20, .035, 'veg', 'rigid', (.9, 1.2), {}), 'lime_slice': (5, .11, 'veg', 'drape', (.85, 1.), {}), 'octopus': (8, .13, 'meat', 'drape', (.95, 1.15), {}), 'calamari': (10, .095, 'meat', 'drape', (.95, 1.2), {}), 'salmon': (7, .16, 'meat', 'drape', (.9, 1.1), {}), 'macaroni': (42, .05, 'cheese', 'rigid', (1., 1.25), dict(space=.8)), 'sprout': (12, .07, 'leaf', 'rigid', (.95, 1.2), {}), 'banana': (12, .08, 'veg', 'drape', (.9, 1.1), {}), 'grape': (13, .06, 'veg', 'rigid', (.95, 1.15), {}), 'meatball': (9, .1, 'meat', 'rigid', (.95, 1.15), {}), 'pork': (13, .09, 'meat', 'rigid', (.85, 1.15), {}), 'green_onion': (22, .045, 'leaf', 'drape', (.9, 1.3), {}), 'mussel': (8, .14, 'veg', 'rigid', (1.0, 1.2), {}), 'capicola': (6, .19, 'meat', 'drape', (.9, 1.1), {}), 'almond': (24, .035, 'nut', 'drape', (.9, 1.2), {}), 'cream_cheese': (9, .08, 'cheese', 'rigid', (.85, 1.15), {}),
 'gorgonzola': (8, .08, 'cheese', 'rigid', (.85, 1.15), {}), 'ricotta': (7, .12, 'cheese', 'rigid', (.9, 1.15), {}), 'stracciatella': (5, .14, 'cheese', 'drape', (.95, 1.25), {}), 'burrata': (1, .22, 'cheese', 'rigid', (1.1, 1.2), dict(rmax=.1)), 'goat': (9, .075, 'cheese', 'rigid', (.85, 1.15), {}), 'feta': (12, .06, 'cheese', 'rigid', (.8, 1.1), {}), 'parmesan': (13, .07, 'cheese', 'drape', (.9, 1.3), {}), 'pecorino': (15, .065, 'cheese', 'drape', (.85, 1.2), {}),
 'lemon_zest': (10, .05, 'veg', 'drape', (.9, 1.25), {}), 'lemon_slice': (5, .13, 'veg', 'drape', (.85, 1.), {}), 'pistachio': (46, .026, 'nut', 'rigid', (.8, 1.25), {}), 'pinenut': (24, .028, 'nut', 'rigid', (.95, 1.25), {}), 'walnut': (11, .06, 'nut', 'rigid', (.8, 1.1), {}), 'crumb': (50, .02, 'nut', 'rigid', (.7, 1.2), {}), 'sesame': (60, .012, 'nut', 'rigid', (.9, 1.2), {})}
# bottom to top: heavy cooked things first, then accents, herbs and nuts last
ORDER = 'eggplant potato zucchini tomato_slice spinach macaroni salami pepperoni chorizo ham bacon onion_caramel onion_white onion_red capsicum capsicum_yellow capsicum_green pumpkin mushroom_oyster mushroom_slice mushroom_cap artichoke broccoli asparagus pineapple fig apple pear peach banana avocado fennel kimchi sprout pickle black_bean chicken beef pork meatball sausage tomato_half tomato_sundried prosciutto capicola salmon mortadella mussel clam octopus calamari prawn gorgonzola goat cream_cheese feta ricotta stracciatella burrata egg nduja anchovy olive olive_green corn grape cranberry carrot garlic_clove garlic_slice caper chilli chilli_green chilli_ferment truffle lemon_slice lime_slice kale rocket sage rosemary thyme basil parmesan pecorino green_onion parsley oregano lemon_zest pinenut almond walnut pistachio crumb chilli_flake sesame'.split()
SMALL = set('garlic_slice garlic_clove chilli chilli_green chilli_ferment chilli_flake basil oregano parsley rosemary thyme sage parmesan pecorino lemon_zest pistachio pinenut almond walnut crumb sesame caper olive olive_green corn nduja black_bean cranberry carrot fennel green_onion almond grape'.split())
# drizzles: colour, strokes, width, zigzag
POUR = dict(honey=('#DB8E1C', 9, .0125, 0), maple=('#A8551A', 9, .0125, 0), balsamic=('#3A1A16', 8, .012, 0), ranch=('#F8F1DE', 11, .015, 1), aioli=('#F4E2A8', 11, .015, 1), garlic=('#F6EBC8', 10, .014, 1), buffalo=('#DE5F22', 11, .015, 1), hot=('#C22C1A', 10, .012, 1), satay=('#B57A38', 11, .015, 1), peri=('#CF4A22', 11, .014, 1), mustard=('#DCA51E', 10, .012, 1), tandoori=('#C9482A', 11, .016, 1), chipotle=('#CF7140', 11, .014, 1), choc=('#4A2618', 12, .015, 1), biscoff=('#A5652E', 11, .014, 1), bbq=('#5E2114', 11, .014, 1), pesto=('#5F8537', 10, .016, 0), white=('#FAF2DE', 9, .017, 0))
def names_of(rec):
    out = []
    for g in rec.get('ingredients') or []:
        n = g if isinstance(g, str) else g.get('name') if isinstance(g, dict) else g[0] if isinstance(g, (list, tuple)) and g else None
        if n: out.append(str(n))
    return out
def compose(rec):
    """recipe -> Pizza with every layer placed. returns (pizza, unknown ingredient names)"""
    pid = rec['id']; keys, unknown = [], []
    for n in names_of(rec):
        k = taxonomy.look_up(n)
        if k is None: unknown.append(n)
        elif k != 'none' and k not in keys: keys.append(k)
    A = dict(ART.get(pid, {})) if rec.get('_fixture') or pid in ART else {}; r0 = rng_of(pid, 'form'); text = (str(rec.get('name', '')) + ' ' + str(rec.get('style', '')) + ' ' + pid).lower(); style = str(rec.get('style', '')).lower()
    form = A.get('form') or ('pan' if any(w in text for w in ('detroit', 'pan ', 'pan-', 'sicilian', 'grandma', 'al taglio', 'roman tray')) or style == 'pan' else 'thin' if any(w in text for w in ('new york', 'new-york', 'ny ', 'ny-', 'tavern', 'thin', 'new haven', 'roman')) or style == 'american' else 'rustic' if style == 'flatbread' else str(r0.choice(['classic', 'canotto', 'lopsided', 'bubbled', 'squared', 'rustic', 'thin'], p=([.22, .2, .16, .14, .12, .16, 0] if style in ('neapolitan', 'sourdough', 'wood-fired', 'italian') else [.21, .12, .15, .13, .13, .12, .14]))))
    has_base = any(k.startswith('base:') for k in keys)
    keys = [('top:tomato_slice' if has_base or 'top:tomato_half' in keys else 'base:tomato') if k == 'top:tomato_fresh' else k for k in keys]; keys = [q for k in keys for q in (['top:prawn', 'top:calamari', 'top:mussel'] if k == 'top:seafood' else [k])]; keys = list(dict.fromkeys(keys))
    P = Pizza(pid, form, A.get('char', float(r0.uniform(.75, 1.3)))); r = P.r; tops = [k[4:] for k in keys if k.startswith('top:')]; bases = [k[5:] for k in keys if k.startswith('base:')]; ch = [k[7:] for k in keys if k.startswith('cheese:')]; pours = [k[5:] for k in keys if k.startswith('pour:')]
    big = [t for t in tops if t not in SMALL]; base = A.get('base') or (bases[0] if bases else 'oil')
    if 'tomato' in bases and 'white' in bases and not A.get('base'): base = 'tomato'
    pours += [b for b in bases if b != base and b in ('bbq', 'pesto', 'white')]   # a second sauce becomes a drizzle
    P.sauce(base); crowd = {0: 1.15, 1: 1.1, 2: .85, 3: .7}.get(len(big), .56 if len(big) < 6 else .46)
    if 'ched' in ch and not A.get('base'): P.cheddar = True
    ch = [c for c in ch if c != 'ched'] or (['mozz'] if 'ched' in ch else [])
    shredded = ('mozz' in ch) and ('fior' not in ch) and (form in ('thin', 'pan') or any(t in tops for t in ('pepperoni', 'salami', 'chorizo', 'ham', 'bacon', 'chicken', 'beef')) or getattr(P, 'cheddar', 0))
    if shredded:
        P.shreds(.66 if 'salami' in tops else .78, 'ched' if getattr(P, 'cheddar', 0) else 'mozz')
        if form == 'pan' and base == 'tomato': P.oil(3, '#B52A1A', 'Sauce_stripes', .05, 1, 'sauce')   # Detroit: sauce goes over the cheese
    elif 'scam' in ch and 'fior' not in ch: P.shreds(.6, 'scam')
    elif ch:
        solo = len(big) == 0; n = int(r.integers(6, 8)) if solo else int(r.integers(5, 7)); pts = P.spots(n, .17 if solo else .15, .93, 1.1, key='cheese', avoid=0); bl = []
        for (x, y) in pts:
            q = r.uniform(.1, .185) * (1.05 if solo else .95); bl.append((x, y, q))
            if r.random() < .6: a = r.uniform(0, 6.28); bl.append((x + q * 1.05 * np.cos(a), y + q * 1.05 * np.sin(a), q * r.uniform(.4, .75)))
        P.cheese(bl, .034, {'fior': 'fior', 'mozz': 'mozz', 'scam': 'scam'}[ch[0]], brown=.45 if 'fior' in ch else .8)
        if not solo: P.taken = [t for t in P.taken if t[3] != 'cheese']
    pend = [t for t in ORDER if t in tops or (t in ('mushroom_slice', 'mushroom_cap', 'mushroom_oyster') and 'mushrooms' in tops)]; focal = None
    oiled = 'oil' not in pours and base != 'oil'
    for t in pend:
        if not oiled and t in SMALL: P.oil(6); oiled = True   # oil goes under the finishing herbs
        n, size, kind, mode, sc, ex = RULES[t]; ex = dict(ex)
        if t not in SMALL: n = max(int(round(n * crowd * r.uniform(.92, 1.1))), 1)
        else: n = max(int(round(n * (1.2 if len(tops) <= 2 else 1.) * r.uniform(.9, 1.1))), 3)
        if t == 'basil' and big: n = 5
        if t.startswith('mushroom') and 'mushrooms' in tops: n = max(6, int(n * 1.25))
        near = focal if t in ('pistachio', 'crumb', 'parsley', 'pinenut') and focal else None; avoid = ex.pop('avoid', .55 if t in SMALL else .85)
        pts = P.scatter(getattr(T, t), n, size, kind, t.replace('_', '').capitalize(), mode, sc, 5 if t not in ('burrata', 'egg') else 1, near=near, avoid=avoid, space=ex.pop('space', 1.), tilt=(-9, 9) if mode == 'rigid' and t not in ('burrata', 'clam', 'tomato_half') else (0, 0), rmax=ex.pop('rmax', .98))
        if t in ('mortadella', 'stracciatella', 'prawn', 'clam', 'ricotta') or focal is None and t not in SMALL: focal = pts if focal is None else focal + pts
    if not oiled: P.oil(6)
    for k in pours:
        if k in POUR: P.oil(POUR[k][1], POUR[k][0], k.capitalize(), POUR[k][2], POUR[k][3], 'oil' if k in ('honey', 'maple') else 'sauce')
    return P, unknown
def pizza_camera(margin=.065):
    camera(67, (0, 0, .05), 2.3)
def render_pizza(rec, path, size=768, samples=72, blend=None):
    reset(); P, unk = compose(rec); P.build(); rig(1.05); pizza_camera(); render(path, size, size, samples, frame=dict(margin=.065))
    if blend: save_blend(blend)
    return P, unk
