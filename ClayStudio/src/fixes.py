"""fixes.py : three corrections to how sauces are read, found while checking the first finished pizzas.
1. two sauces on one pizza: the larger amount is spread, the smaller is drizzled
2. plain 'Tomato' with no tomato sauce means sliced tomato, not a red base
3. ranch, garlic, buffalo, satay, tandoori and peri peri are spread as the base when there is no other sauce
4. mussels get blue-black shells, octopus and asparagus get closed ends (found by the loose toppings thread)
Only the pizzas these rules touch depend on this file, so all other finished pictures stay valid."""
from more import *
import more, layout, hashlib as _h
SAUCES = {'pour:ranch': 'white', 'pour:garlic': 'white', 'pour:aioli': 'white', 'pour:buffalo': 'buffalo', 'pour:satay': 'satay', 'pour:tandoori': 'tandoori', 'pour:peri': 'peri'}
TINT = dict(buffalo=('#A83C14', '#D4581E', '#F0883C'), satay=('#7C4A22', '#AE7436', '#D8A864'), tandoori=('#8E2E18', '#BC4626', '#DE7444'), peri=('#94300F', '#C44A1C', '#E67A34'))
taxonomy._flat['sliced-tomato-topping'] = 'top:tomato_slice'; taxonomy._flat.update({f'spread-{k}': f'base:{k}' for k in ('white', *TINT)})
def corrected(rec):
    """the same recipe with its sauces put right, or None when nothing changes"""
    raw = rec.get('ingredients') or []; g = [(n, float(a[1]) if isinstance(a, (list, tuple)) and len(a) > 1 and isinstance(a[1], (int, float)) else 0.) for n, a in zip(names_of(rec), raw)]
    if rec.get('_fixture') or rec['id'] in ART or len(g) != len(raw): return None
    k = [taxonomy.look_up(n) or '' for n, _ in g]; new = list(g); b = [i for i, x in enumerate(k) if x.startswith('base:')]
    if len({k[i] for i in b}) > 1:
        top = max(b, key=lambda i: (g[i][1], -i)); new = [g[top]] + [x for i, x in enumerate(g) if i != top]
        if k[top] == k[b[0]]: new = list(g)
    if not b:
        s = [i for i, x in enumerate(k) if x in SAUCES]
        if s: i = max(s, key=lambda i: (SAUCES[k[i]] != 'white', g[i][1])); new = [('spread ' + SAUCES[k[i]], 0.)] + [x for j, x in enumerate(g) if j != i]
        if 'top:tomato_fresh' in k: new = [('sliced tomato topping', a) if taxonomy.look_up(n) == 'top:tomato_fresh' else (n, a) for n, a in new]
    return None if new == g else dict(rec, ingredients=[n for n, _ in new])
def close_ends(m):
    if m.f.shape[1] == 4: f = m.f.copy(); k = f[:, 0] == f[:, 1]; f[k] = f[k][:, [1, 2, 3, 3]]; m.f = f
    return m
def blue_mussel(r):
    m = T.clam(r); n = 22 * 56; out = np.zeros(len(m.v), bool); out[n:2*n] = out[3*n:4*n] = True; g = .5 + .5 * noise(m.v, 30, 3); m.col[out] = ramp(g[out], [(0, '#1B1F38'), (.6, '#2F3A63'), (1, '#5A6791')]); m.gloss[out] = .75; inn = np.zeros(len(m.v), bool); inn[:n] = inn[2*n:3*n] = True; m.col[inn] = m.col[inn] * .6 + lin('#8FA0C4') * .4; m.v[:, 1] *= .72; m.v[:, 0] *= 1.25; return m
_octo, _asp = T.octopus, T.asparagus; T.octopus = lambda r: close_ends(_octo(r)); T.asparagus = lambda r: close_ends(_asp(r)); T.mussel = blue_mussel; taxonomy._flat.update({'mussels': 'top:mussel', 'mussel': 'top:mussel'})
REMADE = {'top:mussel', 'top:seafood', 'top:octopus', 'top:asparagus'}
def touched(rec): return corrected(rec) is not None or any(taxonomy.look_up(n) in REMADE for n in names_of(rec))
_compose, _sauce = layout.compose, Pizza.sauce
def compose(rec): return _compose(corrected(rec) or rec)
def sauce(s, kind='tomato', *a, **k):
    if kind not in TINT: return _sauce(s, kind, *a, **k)
    _sauce(s, 'vodka', *a, **k); n, m, mt = s.parts[-1]; L = m.col.mean(1); lo, hi = np.percentile(L, (4, 96)); m.col = ramp((L - lo) / max(hi - lo, 1e-6), [(0, TINT[kind][0]), (.5, TINT[kind][1]), (1, TINT[kind][2])]); s.parts[-1] = ('Sauce_' + kind, m, mt)
layout.compose = compose; Pizza.sauce = sauce
FSIG = _h.sha256(open(__file__, 'rb').read().replace(b'\r\n', b'\n')).hexdigest()[:16]
def extra(rec): return more.extra(names_of(rec)) + ([FSIG] if touched(rec) else [])
