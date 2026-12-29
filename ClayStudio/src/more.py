"""more.py : ingredients added after the first menu run. Kept apart so that pictures already finished stay valid.
Importing this file teaches the new words, pieces and rules to the rest of the studio."""
from layout import *
import layout, hashlib as _h
def cashew(r):
    """toasted half-moon nut, sometimes split"""
    a0 = r.uniform(1.9, 2.5); t = np.linspace(-a0 / 2, a0 / 2, 7); R = .036; p = np.stack([R * np.cos(t) - R * .7, R * np.sin(t), .017 + 0 * t], 1); m = tube(p, [.007, .0135, .016, .0155, .015, .0125, .006], 12, 12); m.v = m.v + .0016 * noise(m.v, 60, int(r.integers(99)))[:, None] * m.normals(); m.col = ramp(.5 + .5 * noise(m.v, 26, int(r.integers(99))), [(0, '#C98F4E'), (.45, '#E7C48C'), (1, '#F4DDB0')]); m.gloss[:] = .35; return m
def peanut(r):
    """half a peanut, flat side up or down"""
    f = union(.012, ell((-.013, 0, .012), (.018, .0135, .013)), ell((.015, 0, .012), (.016, .0125, .012))); f = both(f, plane((0, 0, .012), (0, 0, 1)), .004) if r.random() < .5 else f; m = iso(rough(f, .0012, 70), (-.045, -.03, -.006), (.045, .03, .034), .0034); m.col = ramp(.5 + .5 * noise(m.v, 40, int(r.integers(99))), [(0, '#C0803E'), (.5, '#DEB074'), (1, '#EFD0A0')]); m.gloss[:] = .3; return m
def dill(r):
    """soft feathery frond"""
    out = []; stem = [(-.1, 0, .008), (-.02, .006, .016), (.06, 0, .018), (.11, -.004, .012)]; a, _ = spline(stem, None, 8); out.append(tube(stem, [.0045, .004, .003, .002], 6, 5).paint('#6FA24E')); n = len(a)
    for i in np.linspace(n * .22, n - 2, 9).astype(int):
        L = .062 * (1 - .55 * i / n) * r.uniform(.85, 1.15); b = a[i]
        for s in (-1, 1):
            d = V(.72, s * .75, .1); e = b + d * L; out.append(tube([b, (b + e) / 2 + V(0, 0, .006), e], [.0028, .0026, .0012], 5, 4).paint('#4F8A3E'))
            for k in (.45, .7, .92):
                q = b + d * L * k
                for s2 in (-1, 1): g = q + V(.75, s * .6 + s2 * .55, .12) * L * .34; out.append(tube([q, (q + g) / 2 + V(0, 0, .003), g], [.0024, .0022, .001], 5, 3).paint('#66A84C' if s2 > 0 else '#3F7A36'))
    return join(out)
def celery(r):
    """thin crescents cut across the stalk"""
    R = r.uniform(.036, .048); t = np.linspace(-1.25, 1.25, 26)[:, None]; q = np.linspace(-1, 1, 9)[None]; w = .0125 * (1 - .45 * np.abs(t / 1.25) ** 3); rad = R + q * w + .0016 * np.cos(t * 26) * step(.4, 1, q); P = np.stack(np.broadcast_arrays(rad * np.cos(t) - R * .75, rad * np.sin(t), .014 + .002 * np.cos(t * 3)), -1); C = ramp(np.broadcast_to(q * .5 + .5, P.shape[:2]) + .06 * noise(P, 60, 2), [(0, '#DDE9B4'), (.6, '#BFD98A'), (1, '#86B552')]); m = sheet(P, .015, C); m.gloss[:] = .6; return m
def cauliflower(r):
    """roasted floret: creamy curds, toasted tips, short pale stalk"""
    k = r.uniform(0, 6.28); fs = [ball((*(V(np.cos(a + k), np.sin(a + k)) * .046 * j), .078 + .016 * (1 - j)), .031) for j in (0, 1) for a in np.linspace(0, 6.28, 7)[:-1 if j else 1]]; f = union(.009, *[rough(g, .007, 46, 3) for g in fs]); st = union(.01, cyl((0, 0, 0), (0, 0, .06), .021, .028, .008), *[cyl((0, 0, .02), (.03 * np.cos(a), .03 * np.sin(a), .065), .012, .014, .006) for a in (k, k + 2.1, k + 4.2)]); m = iso(union(.012, f, st), (-.1, -.1, -.01), (.1, .1, .135), .0062); n = noise(m.v, 42, 2); m.col = ramp(.5 + .5 * n, [(0, '#DCC79C'), (.5, '#F3E6C8'), (1, '#FCF5E2')]); m.paint('#A9682E', step(.1, .75, noise(m.v, 17, int(r.integers(99))) + .35 * n) * step(.07, .1, m.v[:, 2]) * .8); m.paint('#E3E6BE', step(.055, .035, m.v[:, 2])); return m.xf((0, 0, .02), rot(48, 0, r.uniform(0, 360)))
def sour_cream(r):
    """a swiped cold dollop"""
    m = T.ricotta(r); m.v = m.v + .0; m.paint('#FFFCF3', np.full(len(m.v), .75)); m.gloss[:] = .65; return m
for _f in (cashew, peanut, dill, celery, cauliflower, sour_cream): setattr(T, _f.__name__, _f)
RULES.update({'cashew': (15, .055, 'nut', 'rigid', (1., 1.3), {}), 'peanut': (26, .035, 'nut', 'rigid', (1., 1.35), {}), 'dill': (10, .08, 'leaf', 'drape', (.85, 1.2), {}), 'celery': (16, .06, 'veg', 'drape', (.9, 1.25), {}), 'cauliflower': (9, .11, 'veg', 'rigid', (.95, 1.25), {}), 'sour_cream': (6, .12, 'cheese', 'rigid', (.8, 1.0), {})})
SMALL.update({'cashew', 'peanut', 'dill', 'celery'}); POUR.update(yoghurt=('#FBF6E8', 11, .016, 1), sweetchilli=('#D9481E', 10, .0135, 1))
WORDS_NEW = {'cashews': 'top:cashew', 'cashew': 'top:cashew', 'peanuts': 'top:peanut', 'peanut': 'top:peanut', 'dill': 'top:dill', 'celery': 'top:celery', 'cauliflower': 'top:cauliflower', 'sour-cream': 'top:sour_cream', 'yoghurt': 'pour:yoghurt', 'yogurt': 'pour:yoghurt', 'sweet-chilli-sauce': 'pour:sweetchilli', 'hoisin-sauce': 'base:bbq'}
taxonomy._flat.update(WORDS_NEW); _o = ORDER if isinstance(ORDER, list) else ORDER.split(); _i = _o.index('broccoli'); _o = _o[:_i] + ['cauliflower'] + _o[_i:] + ['sour_cream', 'celery', 'cashew', 'peanut', 'dill']; layout.ORDER = _o
SIG = _h.sha256(open(__file__, 'rb').read().replace(b'\r\n', b'\n')).hexdigest()[:16]
def extra(names):
    """signature part: only pizzas that use something from this file depend on it"""
    return [SIG] if any(taxonomy.slug(n) in WORDS_NEW for n in names) else []
