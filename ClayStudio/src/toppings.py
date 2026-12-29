"""toppings.py : every sculpted ingredient. Each maker takes a random generator and returns one Mesh.
Sizes are in pizza units (1 = pizza radius, about 15 cm). Base sits near z=0, long axis along x."""
from core import *
_lib = {}
def variants(maker, n=4):
    """sculpt n controlled variations once, then reuse them everywhere"""
    k = (getattr(maker, '__name__', str(maker)), n)
    if k not in _lib: _lib[k] = [maker(rng_of('variant', k[0], i)) for i in range(n)]
    return _lib[k]
def _mx(C, c, t): t = np.clip(t, 0, 1)[..., None]; return C * (1 - t) + lin(c) * t
def _smooth_noise1(x, r, amp, f): return amp * noise(np.stack([x * f, np.zeros_like(x) + r.uniform(0, 99)], -1))

# ------------------------------------------------------------ leaves
def leaf(r, L=.3, W=.17, cols=('#2F7A3E', '#56A86B', '#22582F'), curl=1., tip=1.25, wav=.012, nu=34, nv=19, th=.011, serr=0., fold=.055):
    u = np.linspace(0, 1, nu)[:, None]; v = np.linspace(-1, 1, nv)[None]; w = W * .5 * np.sin(np.pi * np.clip(u, 0, 1) ** .72) ** .8 * (1 - .28 * u ** 3) ; w = np.maximum(w, .004) * (1 + serr * np.sign(np.sin(u * 70)) * .12)
    bend = r.uniform(.12, .3) * curl; side = r.uniform(-.16, .16); y = w * v; x = L * (u - .5); arch = 4 * u * (1 - u)
    z = bend * L * arch * .8 - .25 * L * curl * step(.72, 1, u) * r.uniform(.2, 1) + fold * np.abs(v) ** 1.3 * np.sin(np.pi * u) ** .6 * r.uniform(.5, 1.1) * (W / .17) - .03 * np.abs(v) ** 3 * np.sin(np.pi * u) * (W / .17)
    veins = np.abs(((u * 7.5 - np.abs(v) * 1.5) % 1) - .5) * 2; z = z + .006 * (1 - step(0, .3, 1 - veins)) * -1 * (W / .17) + wav * np.sin(u * 17 + r.uniform(0, 6)) * np.abs(v) ** 2 * np.sign(v)
    y = y + side * L * (u - .3) ** 2; mid = np.exp(-(v / .1) ** 2); z = z - .008 * mid; P = np.stack([np.broadcast_to(x, z.shape), np.broadcast_to(y, z.shape), z - z.min()], -1); t = .5 + .5 * noise(P, 9, int(r.integers(999)))
    C = ramp(.25 + .5 * t + .25 * np.abs(v), [(0, cols[2]), (.5, cols[0]), (1, cols[1])]); C = _mx(C, cols[1], .75 * mid); C = _mx(C, cols[1], .45 * step(.72, 1, veins)); C = _mx(C, cols[2], .5 * step(.9, 1, np.abs(v) + 0 * u)); m = sheet(P, th, C); m.gloss[:] = .55; return m
def basil(r): return leaf(r, r.uniform(.25, .36), r.uniform(.15, .21), curl=r.uniform(.7, 1.2))
def basil_small(r): return leaf(r, r.uniform(.14, .19), r.uniform(.08, .11), cols=('#3C8C48', '#6FBB6E', '#2A6636'), curl=1.2)
def basil_sprig(r):
    a = [leaf(r, .27, .15).xf((.12, .06, 0), rot(0, 0, 28)), leaf(r, .25, .14).xf((.1, -.08, .01), rot(0, 0, -38)), leaf(r, .17, .1, curl=1.3).xf((-.05, .02, .035), rot(0, -12, 170))]; return join(a)
def sage(r): return leaf(r, .24, .085, cols=('#6E8B66', '#9DB48E', '#4F6B4C'), curl=.8)
def spinach(r): return leaf(r, .24, .18, cols=('#2C5F31', '#4B8748', '#1D4323'), curl=.7, wav=.02)
def parsley(r):
    out = []; c = ('#3F8A3C', '#79B455', '#2A6330')
    for a, s in ((0, 1), (52, .85), (-52, .85)):
        for b in (0, 26, -26): out.append(leaf(r, .075 * s, .036 * s, cols=c, curl=.8, nu=9, nv=7, th=.008, fold=.03).xf(rot(0, 0, a + b)[:, 0] * .05 * s, rot(0, 0, a + b)))
    out.append(tube([(-.07, 0, .008), (-.02, .004, .012), (.02, 0, .01)], [.004, .005, .004], 6, 4).paint('#6FA84E')); return join(out)
def oregano(r):
    return join([leaf(r, r.uniform(.035, .055), .024, cols=('#56733A', '#82994F', '#3B5229'), nu=8, nv=6, th=.007, fold=.02).xf((r.normal(0, .028), r.normal(0, .028), .002), rot(0, 0, r.uniform(0, 360))) for _ in range(3)])
def rosemary(r):
    n = 17; bend = r.uniform(-.05, .05); stem = [(-.16, 0, .012), (-.05, bend * .5, .022), (.07, bend, .026), (.17, bend * .4, .02)]; a, _ = spline(stem, None, 8); out = [tube(stem, [.006, .007, .006, .004], 6, 5).paint('#6C5A38')]
    for i in range(n):
        t = i / (n - 1); p = a[int(t * (len(a) - 1))]; sd = 1 if i % 2 else -1; L = r.uniform(.055, .085) * (1 - .35 * t); d = V(.62, sd * .8, r.uniform(.1, .55)); d /= np.linalg.norm(d); out.append(tube([p, p + d * L * .5 + V(.004, 0, .006), p + d * L + V(.012, 0, 0)], [.0065, .009, .004], 6, 4, .6).paint(mix('#3E6B45', '#7FA06B', r.random())))
    return join(out)
def thyme(r):
    out = [tube([(-.1, 0, .01), (0, .015, .02), (.1, 0, .014)], [.004, .004, .003], 6, 4).paint('#7B6A3E')]
    for i in range(12): t = i / 11; s = 1 if i % 2 else -1; out.append(leaf(r, .032, .02, cols=('#5F7F4A', '#8CA766', '#435E38'), nu=7, nv=5, th=.006, fold=.01).xf((-.09 + .18 * t, .015 * s, .018), rot(0, 0, s * 60)))
    return join(out)
def rocket(r):
    L = r.uniform(.3, .4); nu, nv = 48, 11; u = np.linspace(0, 1, nu)[:, None]; v = np.linspace(-1, 1, nv)[None]; lob = np.abs(np.sin(u * np.pi * 3.4 + .3)) ** .6; w = .01 + step(.18, .34, u) * (.02 + .06 * lob * (.5 + .7 * u)) * (1 - step(.93, 1, u) * .75); sd = r.uniform(-.12, .12)
    y = w * v + sd * (u - .2) ** 2; z = .07 * np.sin(np.pi * u) + .018 * np.abs(v) * np.sin(u * 14 + r.uniform(0, 6)); P = np.stack([np.broadcast_to(L * (u - .5) - .012 * np.abs(v) * (u > .3), z.shape), np.broadcast_to(y, z.shape), z], -1)
    C = ramp(np.broadcast_to(.3 + .4 * np.abs(v) + .3 * u, z.shape), [(0, '#8FB56A'), (.4, '#4C8B40'), (1, '#2D6231')]); C = _mx(C, '#A8C884', np.exp(-(v / .16) ** 2) * np.ones_like(u)); return sheet(P, .009, C)
def kale(r):
    """fried kale: a crisp torn leaf, pale rib, tightly ruffled edges"""
    nu, nv = 60, 33; u = np.linspace(0, 1, nu)[:, None]; v = np.linspace(-1, 1, nv)[None]; L = r.uniform(.26, .34); p = r.uniform(0, 6.28, 4); lob = 1 + .3 * np.sin(u * 15 + p[0] + 1.5 * np.sign(v)) * np.abs(v); w = .1 * np.sin(np.pi * np.clip(u, .03, 1) ** .8) ** .6 * lob * r.uniform(.85, 1.15); ruf = np.abs(v) ** 1.8; z = .03 + .06 * u * (1 - u) + ruf * (.026 * np.sin(u * 34 + p[1] + v * 2) + .016 * np.sin(u * 61 + p[2])) + .02 * np.abs(v); y = w * v + .06 * r.uniform(-1, 1) * u ** 2; x = L * (u - .5) + ruf * .014 * np.cos(u * 34 + p[1]); P = np.stack(np.broadcast_arrays(x, y, z), -1); P[..., 2] -= P[..., 2].min() - .004
    C = ramp(np.clip(np.broadcast_to(.35 + 9 * (z - .05) + .3 * np.sin(u * 34 + p[1] + v * 2) * ruf, z.shape), 0, 1), [(0, '#1C3B24'), (.45, '#2F6137'), (1, '#6B9A4E')]); C = _mx(C, '#B8C98A', np.broadcast_to(np.exp(-(v / .09) ** 2) * step(1, .6, u), z.shape)); C = _mx(C, '#6E4E26', step(.86, 1, np.abs(v)) * step(.1, .5, noise(P, 14, 3)) * .8); m = sheet(P, .009, C); m.gloss[:] = .5; return m

# ------------------------------------------------------------ meats
def pepperoni(r, cup=1., rad=None, cols=('#A8301F', '#C4482A', '#7E1E17')):
    nr, na = 22, 64; a = np.linspace(0, 2 * np.pi, na, endpoint=False)[None]; q = np.linspace(.015, 1, nr)[:, None]; R = (rad or r.uniform(.115, .14)) * (1 + .04 * np.cos(2 * a + r.uniform(0, 6)) + .025 * np.cos(3 * a + r.uniform(0, 6))); lean = r.uniform(.0, .3) * np.cos(a + r.uniform(0, 6)); z = cup * (.052 * step(.45, 1, q) * (1 + lean) + .012 * step(.8, 1, q) * np.sin(4 * a + r.uniform(0, 6))) + .008 * noise(np.stack(np.broadcast_arrays(q * np.cos(a), q * np.sin(a)), -1), 4, int(r.integers(999))); sh = 1 - .11 * cup * step(.6, 1, q); P = np.stack([q * R * np.cos(a) * sh, q * R * np.sin(a) * sh, z + .012], -1)
    pl = P[..., :2]; C = ramp(.5 + .5 * noise(pl, 16, int(r.integers(999))), [(0, cols[2]), (.5, cols[0]), (1, cols[1])]); f1 = step(.36, .55, noise(pl, 42, int(r.integers(999)))) * (q < .93); C = _mx(C, '#E3A27C', f1 * .85); C = _mx(C, '#5C1912', step(.8, 1, q) * .75 * np.ones_like(a)); C = _mx(C, '#33100D', step(.95, 1., q) * step(-.1, .6, np.sin(3 * a + r.uniform(0, 6)))); m = disc(P, .02, C); m.gloss[:] = .75; return m
def salami(r): return pepperoni(r, .35, r.uniform(.15, .175), ('#9C2A20', '#BC4030', '#741A18'))
def mortadella(r):
    """a thin slice dropped from a height: soft S-folds, a gathered middle and a loose ruffled rim"""
    n = 96; g = np.linspace(-1, 1, n); X, Y = np.meshgrid(g, g, indexing='ij'); k = np.sqrt(np.maximum(1 - Y ** 2 / 2, 0)), np.sqrt(np.maximum(1 - X ** 2 / 2, 0)); x, y = X * k[0], Y * k[1]; pl = np.stack([x, y], -1); q = np.hypot(x, y); p = r.uniform(0, 6.28, 5); sd = int(r.integers(999))
    f = r.uniform(5.2, 6.8); w = f * x + 1.5 * np.sin(1.7 * y + p[0]) + p[1]; amp = .062 * (.45 + .55 * q); fold = np.sin(w); z = .05 + amp * fold + .02 * np.sin(4.2 * y + p[2] + x) + .016 * q ** 3 * np.sin(9 * np.arctan2(y, x) + p[3]); R = .3 * (1 + .06 * np.cos(2 * np.arctan2(y, x) + p[4])); x2 = R * (.64 * x + .085 * np.cos(w)) ; y2 = R * y * (.94 + .05 * np.sin(3 * x + p[2])); P = np.stack([x2, y2, z - z.min() + .006], -1)
    C = ramp(np.clip(.5 + .34 * fold + .2 * noise(pl, 2.6, sd), 0, 1), [(0, '#D27C78'), (.5, '#EBA39A'), (1, '#F7C9BC')]); fat = np.zeros(z.shape)
    for _ in range(17): c = r.uniform(-.85, .85, 2); fat = np.maximum(fat, step(1.1, .8, np.hypot(x - c[0], y - c[1]) / r.uniform(.045, .1)))
    C = _mx(C, '#FDEDE0', fat * .95)
    for _ in range(4): c = r.uniform(-.7, .7, 2); C = _mx(C, '#8EA651', step(1.1, .8, np.hypot(x - c[0], y - c[1]) / .045))
    C = _mx(C, '#C2645F', step(.95, 1., q) * .8); m = sheet(P, .012, C); m.gloss[:] = .55; return m
def prosciutto(r, cols=('#C4483E', '#DC7565', '#9E2F30')):
    """a long slice dropped in translucent pleats"""
    nu, nv = 120, 20; u = np.linspace(0, 1, nu)[:, None]; v = np.linspace(-1, 1, nv)[None]; k = r.integers(4, 6); p = r.uniform(0, 6.28, 4); W = .085 * (1 + .25 * np.sin(u * 5 + p[0])); L = r.uniform(.36, .46); fold = np.sin(u * 2 * np.pi * k + p[1] + .5 * v); x = L * (u - .5) + .05 * np.cos(u * 2 * np.pi * k + p[1]); y = W * v * (1 + .2 * fold) + .06 * np.sin(u * 4 + p[2]); z = .045 + .042 * fold * (.75 + .25 * v) + .012 * np.sin(u * 40 + 3 * v); P = np.stack(np.broadcast_arrays(x, y, z), -1); P[..., 2] -= P[..., 2].min() - .006
    s = np.broadcast_to(v + .25 * np.sin(u * 11 + p[3]), z.shape); C = ramp(.5 + .5 * noise(P, 13, int(r.integers(999))), [(0, cols[2]), (.5, cols[0]), (1, cols[1])]); C = _mx(C, '#F3CDB6', step(.62, .85, s)); C = _mx(C, '#EDB49C', np.exp(-((s + .1) / .09) ** 2) * .8); m = sheet(P, .01, C); m.gloss[:] = .6; return m
def ham(r): return prosciutto(r, ('#D98079', '#EBA59A', '#C26460'))
def bacon(r): return prosciutto(r, ('#A8402C', '#C9643F', '#7E2A20'))
def lump(r, size=.07, cols=('#7E4A2E', '#A2653C', '#54301F'), n=5, rough_=.012, res=.0085, freq=22, flatz=.75, char=.4):
    fs = [ell((*r.normal(0, size * .42, 2), size * .5), (size * r.uniform(.4, .75), size * r.uniform(.4, .75), size * r.uniform(.4, .65) * flatz)) for _ in range(n)]; sd = int(r.integers(9999)); f = rough(union(size * .32, *fs), rough_, freq, sd, 3); e = size * 1.9; m = iso(f, (-e, -e, -.3 * size), (e, e, size * 1.5), res); n3 = .5 + .5 * fbm(m.v, 20, 2, sd + 1); m.col = ramp(n3, [(0, cols[2]), (.5, cols[0]), (1, cols[1])]); m.paint('#2C1610', char * step(.62, .8, n3) * step(size * .5, size, m.v[:, 2])); m.gloss = .3 + .4 * n3; return m
def sausage(r): return lump(r, r.uniform(.07, .095))
def nduja(r): return lump(r, r.uniform(.05, .075), ('#B8341C', '#D95A2A', '#8A1F14'), char=.12)
def chicken(r):
    """torn grilled chicken with char lines"""
    m = lump(r, r.uniform(.08, .105), ('#D49A55', '#EBC488', '#A5662F'), rough_=.006, freq=12, char=0); g = np.abs(((m.v[:, 0] * .8 + m.v[:, 1] * .6) / .05) % 1 - .5); m.paint('#5E2E16', step(.16, .05, g) * step(.035, .06, m.v[:, 2]) * .9); return m
def beef(r): return lump(r, r.uniform(.055, .075), ('#6B3A26', '#8A5236', '#472418'))
def chorizo(r): return pepperoni(r, .5, r.uniform(.085, .1), ('#A93A1C', '#CC5A2A', '#7C2414'))
def anchovy(r):
    b = r.uniform(-.06, .06); m = tube([(-.17, 0, .02), (-.08, b, .024), (.04, -b, .026), (.17, b * .4, .016)], [.008, .021, .023, .006], 12, 9, .6); t = m.v[:, 1]; m.col = ramp(.5 + .5 * noise(m.v * V(6, 70, 20), 1., 4), [(0, '#6E3F2C'), (.6, '#9C6545'), (1, '#C79A78')]); m.gloss[:] = .9; return m

# ------------------------------------------------------------ seafood
def prawn(r, sc=1.):
    """curved, tapered, segmented coral back, cream inner ridge, little tail fan"""
    R = .1; n = 8; a0, a1 = np.radians(205), np.radians(-50); fs = []; T_ = np.linspace(0, 1, n)
    for i, t in enumerate(T_):
        a = a0 + (a1 - a0) * t; q = R * (1 + .1 * t); w = .058 * (1 - .5 * t ** 1.25); c = V(q * np.cos(a), q * np.sin(a), .05 * (1 - .3 * t)); tan = np.degrees(a) - 90; fs.append(ell(c, (w * .98, w * .74, w * .96), rot(0, 0, tan)))
    body = union(.02, *fs, curve([(R * (1 + .1 * t) * np.cos(a0 + (a1 - a0) * t), R * (1 + .1 * t) * np.sin(a0 + (a1 - a0) * t), .046 * (1 - .25 * t)) for t in T_], [.05 * (1 - .52 * t ** 1.25) for t in T_], 4)); a = a1; tp = V(R * 1.12 * np.cos(a), R * 1.12 * np.sin(a), .03); fan = [ell(tp + rot(0, 0, np.degrees(a) - 90 + d)[:, 0] * .046, (.044, .017, .009), rot(0, 8, np.degrees(a) - 90 + d)) for d in (-30, 0, 30)]; f = union(.012, body, *fan); sd = int(r.integers(999)); f = handmade(f, .003, 14, .0012, 45, sd); m = iso(f, (-.21, -.2, -.02), (.21, .21, .13), .0065)
    rad = np.hypot(m.v[:, 0], m.v[:, 1]); ang = np.arctan2(m.v[:, 1], m.v[:, 0]); tt = ((a0 - np.unwrap(np.where(ang < np.radians(-90), ang + 2 * np.pi, ang))) / (a0 - a1)).clip(0, 1); q = R * (1 + .1 * tt); inner = step(q + .012, q - .03, rad); seg = np.abs(((tt * (n - 1)) % 1) - .5) * 2; m.col = ramp(.5 + .4 * noise(m.v, 20, sd) + .3 * (1 - inner), [(0, '#F0A07C'), (.5, '#EE7F58'), (1, '#DC5A3A')]); m.paint('#F8DEC4', inner * .92); m.paint('#C9402A', step(.35, 0., seg) * (1 - inner) * .75); tail = step(R * 1.13, R * 1.28, m.v[:, 0] * np.cos(a1 - .6) + m.v[:, 1] * np.sin(a1 - .6)) * step(.95, 1, tt); m.paint('#CF3F28', tail); m.gloss[:] = .75; return m.xf(sc=1.18 * sc)
def clam(r):
    """open shell, ribbed, with a plump clam inside"""
    def shell_(op, sgn):
        nr, na = 22, 56; q = np.linspace(.03, 1, nr)[:, None]; a = np.linspace(-1.35, 1.35, na)[None]; R = .115 * (1 - .13 * np.abs(a) ** 2.2 * .5); x = q * R * np.cos(a) * 1.05; y = q * R * np.sin(a) * 1.15; h = .052 * np.sqrt(np.maximum(1 - q ** 2.4, 0)); rib = .0032 * np.sin(q * 34); P = np.stack(np.broadcast_arrays(x, y, -h + rib), -1); s = np.broadcast_to(.5 + .5 * np.sin(q * 17 + .4 * np.sin(a * 5)), h.shape if h.shape == (nr, na) else (nr, na)); C = ramp(s, [(0, '#B79A78'), (.5, '#DBC5A0'), (1, '#EFE3CB')]); m = sheet(P, .0135, C); n = nr * na; m.col[:n] = np.broadcast_to(lin('#F6EDDD'), (n, 3)); inn = np.broadcast_to(step(.75, 1, q), (nr, na)).ravel(); m.col[:n] = m.col[:n] * (1 - inn[:, None] * .5) + lin('#9A7FA8') * inn[:, None] * .5; m.gloss[:n] = .8; return m
    lower = shell_(0, 1).xf((-.05, 0, .064)); upper = shell_(0, 1).xf(sc=.97); upper.v[:, 2] *= -1; upper.f = upper.f[:, ::-1]; upper = upper.xf((-.055, 0, .075), rot(0, -r.uniform(52, 68), 0)); sd = int(r.integers(99)); f = handmade(union(.02, ell((.0, 0, .055), (.052, .066, .025)), ell((.03, .025, .062), (.03, .032, .02)), ell((-.005, -.035, .066), (.026, .024, .017))), .004, 22, .001, 60, sd); meat = iso(f, (-.09, -.1, .01), (.1, .1, .11), .006); meat.col = ramp(.5 + .6 * noise(meat.v, 22, sd), [(0, '#D98E4E'), (.5, '#EDBC80'), (1, '#F8DFB6')]); meat.gloss[:] = .9; return join([lower, upper, meat])

# ------------------------------------------------------------ vegetables and fruit
def _slab(R, th, dish=0., n=(16, 60)):
    nr, na = n; a = np.linspace(0, 2 * np.pi, na, endpoint=False)[None]; q = np.linspace(.02, 1, nr)[:, None]; return a, q
def potato(r):
    a, q = _slab(0, 0, n=(16, 54)); R = r.uniform(.15, .185) * (1 + .09 * np.cos(2 * a + r.uniform(0, 6)) + .035 * np.cos(3 * a + r.uniform(0, 6))); curl = r.uniform(.01, .034); x, y = q * R * np.cos(a), q * R * np.sin(a) * .9; pl = np.stack(np.broadcast_arrays(x, y), -1); sd = int(r.integers(999)); z = .012 + curl * q ** 3 * (1 + .8 * np.cos(2 * a + r.uniform(0, 6))) + .004 * noise(pl, 20, sd); P = np.stack([pl[..., 0], pl[..., 1], z], -1); t = noise(pl, 11, sd + 1); C = ramp(.5 + .5 * t, [(0, '#E0A63C'), (.5, '#EFC65C'), (1, '#F6DC8C')]); rim = step(.68, 1, q + .16 * t); C = _mx(C, '#B4691F', rim * .9); C = _mx(C, '#6A3A1A', step(.93, 1.05, q + .12 * noise(pl, 24, sd + 2))); C = _mx(C, '#BE7A30', .8 * step(.42, .7, noise(pl, 19, sd + 3))); m = disc(P, .017, C); m.gloss[:] = .55; return m
def eggplant(r):
    a, q = _slab(0, 0, n=(20, 64)); R = r.uniform(.17, .205); el = r.uniform(.72, .85); wob = 1 + .03 * np.cos(3 * a + r.uniform(0, 6)); x, y = q * R * np.cos(a) * wob, q * R * el * np.sin(a) * wob; pl = np.stack(np.broadcast_arrays(x, y), -1); sd = int(r.integers(999)); b = r.uniform(.5, 1.4); z = .016 + .03 * b * (x / R) ** 2 + .012 * np.sin(q * 3) * np.cos(2 * a) * q + .003 * noise(pl, 26, sd); P = np.stack([pl[..., 0], pl[..., 1], np.broadcast_to(z, pl.shape[:2])], -1); C = ramp(.5 + .5 * noise(pl, 11, sd + 1), [(0, '#9A6426'), (.5, '#C4924A'), (1, '#DDB877')])
    for k in range(16): sa = 6.283 * k / 16 + r.normal(0, .1); sr = R * r.uniform(.38, .66); C = _mx(C, '#6A3E1C', step(1.2, .6, np.hypot((x - sr * np.cos(sa)) / 1., (y - sr * el * np.sin(sa))) / .0105))
    g = np.abs(((x * np.cos(.6) + y * np.sin(.6)) / .075) % 1 - .5); C = _mx(C, '#4E2814', step(.15, .03, g) * .85 * (q < .9)); C = _mx(C, '#4A2558', step(.885, .925, q) * np.ones_like(a)); C = _mx(C, '#2B1536', step(.96, 1, q) * np.ones_like(a)); m = disc(P, .026, C); m.gloss[:] = .5 + .4 * np.tile(np.broadcast_to(step(.88, .93, q), pl.shape[:2]).ravel(), 2); return m
def zucchini(r):
    a, q = _slab(0, 0, n=(14, 44)); R = r.uniform(.09, .105); pl = np.stack(np.broadcast_arrays(q * R * np.cos(a), q * R * np.sin(a)), -1); z = .012 + .012 * q ** 2 * np.cos(2 * a); P = np.stack([pl[..., 0], pl[..., 1], z], -1); C = ramp(np.broadcast_to(q, z.shape), [(0, '#DDE3A0'), (.6, '#EAEBBE'), (.88, '#C9D98C'), (.93, '#3F6E38'), (1, '#2D5530')]); return disc(P, .02, C)
def ribbon(r, cols, L=.36, W=.03, th=.016, twist=1., char=.5):
    """curved strip that rolls and lifts"""
    p = r.uniform(0, 6.28, 4); nu, nv = 54, 9; u = np.linspace(0, 1, nu)[:, None]; v = np.linspace(-1, 1, nv)[None]; ang = r.uniform(.8, 2.2) * r.choice([-1, 1]); th0 = ang * (u - .5); cx = L * np.sin(th0) / ang; cy = L * (1 - np.cos(th0)) / ang; tw = twist * .7 * np.sin(u * 5 + p[0]); w = W * (1 + .22 * np.sin(u * 9 + p[1])) * (.45 + .55 * np.sin(np.pi * np.clip(u, .02, .98)) ** .4); nx, ny = -np.sin(th0), np.cos(th0); x = cx + nx * w * v * np.cos(tw); y = cy + ny * w * v * np.cos(tw); z = .02 + w * v * np.sin(tw) + .014 * np.sin(u * 8 + p[2]) - .006 * v ** 2; P = np.stack(np.broadcast_arrays(x, y, z), -1); P[..., 2] -= P[..., 2].min() - .006
    sd = int(r.integers(999)); t = noise(P, 14, sd); C = ramp(.5 + .5 * t, [(0, cols[2]), (.5, cols[0]), (1, cols[1])]); C = _mx(C, '#2A1512', char * step(.25, .6, noise(P, 17, sd + 1) + .35 * step(.7, 1, np.abs(v) + 0 * u))); m = sheet(P, th, C); m.gloss[:] = .75; return m
def capsicum(r): return ribbon(r, ('#CF3324', '#E9593A', '#9A1F1B'), .36, .034)
def capsicum_yellow(r): return ribbon(r, ('#E8A32B', '#F7C654', '#C07A1C'), .34, .032)
def capsicum_green(r): return ribbon(r, ('#4F8B3A', '#78AE55', '#34632C'), .32, .028, char=.3)
def onion_red(r):
    """arc of raw red onion, pale inside with a violet skin"""
    R = r.uniform(.1, .16); span = r.uniform(2.3, 4.2); n = 40; a = np.linspace(-span / 2, span / 2, n)[:, None]; v = np.linspace(-1, 1, 7)[None]; h = .03 * (1 - .6 * np.abs(2 * (a / span)) ** 4); lean = .35 + .2 * np.sin(a * 2 + r.uniform(0, 6)); q = R * (1 + .07 * np.sin(a * 2 + r.uniform(0, 6))) + h * v * np.sin(lean); x = q * np.cos(a) - R * .5; y = q * np.sin(a) * .82; z = .022 + h * v * np.cos(lean) + .007 * np.sin(a * 3 + r.uniform(0, 6)); P = np.stack(np.broadcast_arrays(x, y, z), -1); C = ramp(np.broadcast_to(.5 + .5 * v, (n, 7)), [(0, '#EDC4DC'), (.35, '#C25A9C'), (.75, '#862F72'), (1, '#5C2056')]); m = sheet(P, .013, C); m.col[n*7:] = m.col[n*7:] * .55 + lin('#F3DDEB') * .45; m.gloss[:] = .6; return m
def onion_caramel(r): return ribbon(r, ('#A9642A', '#CC8C42', '#74401C'), .26, .014, .012, 1.3, .15)
def onion_white(r): m = onion_red(r); m.col = mix('#F3E7CB', '#D9C48E', step(.3, .9, m.v[:, 2] / .05)); return m
def garlic_slice(r):
    a, q = _slab(0, 0, n=(9, 30)); w = .052 * r.uniform(.85, 1.15); x = q * w * np.cos(a) * 1.15; y = q * w * .72 * np.sin(a) * (1 - .35 * np.cos(a)); sd = int(r.integers(999)); pl = np.stack(np.broadcast_arrays(x, y), -1); z = .009 + .014 * (x / w) ** 2 * r.uniform(.3, 1.4); P = np.stack([pl[..., 0], pl[..., 1], np.broadcast_to(z, pl.shape[:2])], -1); C = ramp(np.broadcast_to(q, pl.shape[:2]), [(0, '#F4DFA6'), (.55, '#F1D48E'), (.85, '#DDA24C'), (1, '#A8622A')]); C = _mx(C, '#B87432', step(.3, .7, noise(pl, 30, sd)) * .6); m = disc(P, .013, C); m.gloss[:] = .5; return m
def garlic_clove(r):
    """confit clove: plump, golden, soft"""
    f = handmade(union(.03, ell((0, 0, .036), (.062, .036, .035)), ell((.045, .004, .032), (.03, .02, .02))), .004, 20, .0015, 50, int(r.integers(999))); m = iso(f, (-.09, -.06, -.02), (.1, .06, .09), .0062); t = noise(m.v, 18, 3); m.col = ramp(.5 + .5 * t + .2 * (m.v[:, 0] / .07), [(0, '#F3DDA0'), (.5, '#E9BE68'), (1, '#B9762E')]); m.gloss[:] = .85; return m
def chilli(r, cols=('#C8231B', '#E8432E')):
    """fresh chilli ring with pale core and seeds"""
    R = r.uniform(.034, .044); a = np.linspace(0, 2 * np.pi, 40, endpoint=False)[None]; b = np.linspace(0, 2 * np.pi, 12, endpoint=False)[:, None]; w = R * .28; e = r.uniform(.8, 1.); q = R + w * np.cos(b); x = q * np.cos(a) * (1 + .06 * np.cos(3 * a)); y = q * np.sin(a) * e; z = .018 + .017 * np.sign(np.sin(b)) * np.abs(np.sin(b)) ** .6 + .006 * np.cos(a + 1); v = np.stack(np.broadcast_arrays(x, y, z), -1); I, J = np.meshgrid(np.arange(12), np.arange(40), indexing='ij'); f = np.stack([I * 40 + J, I * 40 + (J + 1) % 40, (I + 1) % 12 * 40 + (J + 1) % 40, (I + 1) % 12 * 40 + J], -1).reshape(-1, 4); m = Mesh(v.reshape(-1, 3), f); t = np.broadcast_to(.5 - .5 * np.cos(b), (12, 40)).ravel(); m.col = ramp(t, [(0, cols[0]), (.4, cols[1]), (.75, '#F0A078'), (1, '#F6D2A8')]); out = [m]
    for k in range(3): t = r.uniform(0, 6.28); out.append(iso(ell((R * .5 * np.cos(t), R * .45 * np.sin(t), .012), (.0085, .006, .005)), (-.05, -.05, -.004), (.05, .05, .03), .0035).paint('#F2D9A2'))
    m = join(out); m.gloss[:] = .8; return m
def chilli_green(r): return chilli(r, ('#4B8B34', '#77B04C'))
def chilli_ferment(r):
    """wet spoon of fermented chilli"""
    m = lump(r, r.uniform(.042, .062), ('#C93A1E', '#EA6A32', '#8F1D14'), 5, .009, .0068, 30, .5, 0); m.gloss[:] = .95; return m
def chilli_flake(r): return leaf(r, r.uniform(.025, .04), .02, cols=('#B3261C', '#D94A2C', '#7E1712'), nu=7, nv=5, th=.007, fold=.02)
def mushroom_slice(r):
    """a cut slice: cap, stem and a dark curve of gills"""
    nu, nv = 40, 26; sc = r.uniform(.12, .15); f2 = lambda x, y: smin(np.maximum(np.hypot(x / 1.0, (y - .12) / .74) - 1 + .05 * np.cos(4 * x), -(y + .16 + .16 * np.cos(x * 2.2))) , np.maximum(np.abs(x + .04 * np.sin(4 * y)) - .27 - .1 * step(-.5, -1, y), np.abs(y + .45) - .56), .13); tilt = r.uniform(.06, .22); sd = int(r.integers(999))
    def f(p): d = f2(p[..., 0] / sc, p[..., 1] / sc) * sc * .8; q = np.abs(p[..., 2] - .02 - tilt * p[..., 0] ** 2 / sc * .6) - .0115; return smin(np.maximum(d, q), np.maximum(d, q), 0) + .003 - np.minimum(np.linalg.norm(np.maximum(np.stack([d + .008, q + .008], -1), 0), axis=-1) * -1 + np.maximum(np.maximum(d + .008, q + .008), 0), 0) * 0 - .0016 * noise(p, 30, sd)
    m = iso(f, (-sc * 1.2, -sc * 1.2, -.015), (sc * 1.2, sc * 1.05, .075), .0062); X, Y = m.v[:, 0] / sc, m.v[:, 1] / sc; d = f2(X, Y); m.col = ramp(.5 + .5 * noise(m.v, 18, sd), [(0, '#B98A54'), (.5, '#D9B684'), (1, '#EFD9B2')]); m.paint('#8A5630', step(-.2, -.02, d) * step(-.2, .15, Y)); m.paint('#4A2818', np.exp(-((Y + .1 + .15 * np.cos(X * 2.2)) / .085) ** 2) * step(.14, .3, np.abs(X)) * .95); m.paint('#B07842', .5 * step(.3, .7, noise(m.v, 26, sd + 1))); m.gloss[:] = .45; return m
def mushroom_cap(r, cols=('#8A5432', '#B07C4C', '#5E3420')):
    """whole small mushroom lying over, gills showing"""
    f = union(.012, cut(ell((0, 0, .06), (.088, .088, .066)), box((0, 0, -.012), (.2, .2, .062), .012), .016), cyl((0, 0, -.045), (.006, 0, .06), .027, .022, .012)); sd = int(r.integers(999)); m = iso(handmade(f, .003, 18, .001, 60, sd), (-.11, -.11, -.07), (.11, .11, .14), .0062); X = m.v; a = np.arctan2(X[:, 1], X[:, 0]); under = step(.062, .052, X[:, 2]); q = np.hypot(X[:, 0], X[:, 1]); m.col = ramp(.5 + .5 * noise(X, 16, sd), [(0, cols[2]), (.5, cols[0]), (1, cols[1])]); m.paint('#E2C9A2', under); g = under * step(.03, .036, q); m.paint('#6B4230', g * (.45 + .4 * np.sin(a * 34))); m.gloss[:] = .45; k = r.uniform(95, 150); return m.xf((0, 0, .06), rot(k, 0, r.uniform(0, 360)))
def mushroom_oyster(r):
    nu, nv = 26, 34; u = np.linspace(0, 1, nu)[:, None]; v = np.linspace(-1, 1, nv)[None]; w = .018 + .1 * step(.3, 1, u) * (1 + .1 * np.sin(v * 7 + r.uniform(0, 6))); x = .24 * (u - .5) - .05 * v ** 2 * step(.6, 1, u); y = w * v; z = .02 + .045 * u ** 2 + .016 * u ** 2 * np.sin(v * 8 + r.uniform(0, 6)); P = np.stack(np.broadcast_arrays(x, y, z), -1); C = ramp(np.broadcast_to(u + .12 * np.sin(v * 26), z.shape), [(0, '#E8D2A8'), (.5, '#B08A62'), (.85, '#7C5C46'), (1, '#54392C')]); m = sheet(P, .018, C); m.gloss[:] = .4; return m
def olive(r, cols=('#2E2230', '#4A3548')):
    R = .046; f = cut(ell((0, 0, .03), (R, R, .03)), cyl((0, 0, -.1), (0, 0, .2), R * .42, None, .004), .012); m = iso(handmade(f, .002, 24, .0005, 60, int(r.integers(99))), (-.06, -.06, -.01), (.06, .06, .07), .0052); m.col = mix(cols[0], cols[1], .5 + .5 * noise(m.v, 20, 2)); m.gloss[:] = .9; return m
def olive_green(r): return olive(r, ('#7C8A33', '#A5AE55'))
def artichoke(r):
    """a marinated wedge: petals fanned from a pale heart"""
    out = [iso(ell((-.03, 0, .032), (.06, .05, .03)), (-.11, -.08, -.01), (.05, .08, .08), .007).paint('#E6DDAE')]
    for k, (a, L, z) in enumerate(((-34, .15, .004), (34, .15, .006), (-17, .18, .016), (17, .18, .02), (0, .19, .032))):
        m = leaf(r, L, .085, cols=('#B9B56C', '#DAD69C', '#80863F'), curl=.45, nu=18, nv=9, th=.016, fold=.04, wav=.003); R = rot(0, 0, a); out.append(m.xf(R @ V(L * .42, 0, 0) + V(-.04, 0, z), R))
    m = join(out); q = np.hypot(m.v[:, 0] + .04, m.v[:, 1]); m.paint('#8A5A26', step(.125, .185, q) * .65); m.gloss[:] = .7; return m
def pumpkin(r):
    """roast pumpkin wedge, soft edges caught by the fire"""
    f = both(both(ell((0, 0, .02), (.155, .155, .1)), plane((.045, 0, 0), (-1, 0, 0)), .02), box((.1, 0, .032), (.12, .13, .03), .02), .014); sd = int(r.integers(999)); g = lambda p: f(p * V(1, r_, 1)); r_ = r.uniform(.9, 1.35); m = iso(handmade(g, .005, 13, .002, 34, sd), (0, -.18, -.01), (.18, .18, .085), .007); m.v[:, 0] -= .09; q = np.hypot(m.v[:, 0] + .09, m.v[:, 1] * r_); m.col = ramp(.5 + .5 * noise(m.v, 13, sd), [(0, '#C95A12'), (.5, '#E57C1C'), (1, '#F2A03C')]); m.paint('#4F6B45', step(.143, .15, q)); m.paint('#7A3614', .85 * step(.35, .7, noise(m.v, 18, sd + 1) + .5 * step(.045, .062, m.v[:, 2]) * step(.11, .14, q))); m.gloss[:] = .6; return m
def tomato_half(r, cols=('#D8301F', '#EE5A38')):
    """cherry tomato half, cut side up: wet seeds and pale walls"""
    R = r.uniform(.068, .08); f = both(ball((0, 0, .03), R), plane((0, 0, .055), (0, 0, 1)), .009); m = iso(handmade(f, .003, 14, .001, 50, int(r.integers(99))), (-.1, -.1, -.05), (.1, .1, .08), .0062); q = np.hypot(m.v[:, 0], m.v[:, 1]) / R; a = np.arctan2(m.v[:, 1], m.v[:, 0]); topf = step(.044, .051, m.v[:, 2]); m.paint(cols[0]); pocket = step(.22, .3, q) * step(.78, .7, q) * step(.16, .3, np.abs(np.sin(1.5 * a + .4))) * topf; m.paint('#F08A5E', topf * .75); m.paint('#B81E14', pocket); m.v[:, 2] -= pocket * .009; sd = step(.45, .7, noise(m.v[:, :2], 75, 3)); m.paint('#F2C878', pocket * sd); m.gloss = .5 + .5 * pocket; m.v[:, 2] += .035; return m
def tomato_slice(r):
    a, q = _slab(0, 0, n=(20, 60)); R = .15; pl = np.stack(np.broadcast_arrays(q * R * np.cos(a), q * R * np.sin(a)), -1); k = 5; pocket = step(.3, .4, q) * step(.84, .76, q) * step(.14, .3, np.abs(np.sin(k * a / 2 + .5))); z = .014 - .006 * pocket + .004 * np.cos(2 * a) * q; C = ramp(np.broadcast_to(q, z.shape), [(0, '#F2A07A'), (.5, '#E4553A'), (.9, '#D8301F'), (1, '#B5221A')]); C = _mx(C, '#B02018', pocket); C = _mx(C, '#F2C878', pocket * step(.45, .65, noise(pl, 60, 4))); return disc(np.stack([pl[..., 0], pl[..., 1], z], -1), .02, C)
def tomato_sundried(r): return lump(r, r.uniform(.05, .065), ('#96261A', '#BE4426', '#651612'), 4, .012, .007, 24, .45, .2)
def corn(r): f = ell((0, 0, .018), (.026, .02, .018)); m = iso(f, (-.04, -.04, -.005), (.04, .04, .045), .0045).paint('#F0BE3E'); m.gloss[:] = .7; return m
def broccoli(r):
    fs = [ball((*(V(np.cos(a), np.sin(a)) * .042 * k), .075 + .012 * (1 - k)), .028) for k in (0, 1) for a in np.linspace(0, 6.28, 6)[:-1 if k else 1]]; f = union(.012, *[rough(g, .006, 50, 3) for g in fs]); st = cyl((0, 0, 0), (0, 0, .06), .02, .03, .008); m = iso(union(.02, f, st), (-.09, -.09, -.01), (.09, .09, .13), .0065); m.col = ramp(.5 + .6 * noise(m.v, 45, 2), [(0, '#2F6130'), (.6, '#4C8A40'), (1, '#7CB059')]); m.paint('#A9C479', step(.055, .035, m.v[:, 2])); return m.xf((0, 0, .02), rot(48, 0, r.uniform(0, 360)))
def pineapple(r): f = both(both(cyl((0, 0, 0), (0, 0, .045), .14, None, .012), plane((.05, 0, 0), (-1, 0, 0)), .012), both(plane((0, 0, 0), (-.7, 1, 0)), plane((0, 0, 0), (-.7, -1, 0)), .01), .012); m = iso(handmade(f, .004, 16, .002, 40, 3), (0, -.12, -.01), (.16, .12, .07), .0065); m.v[:, 0] -= .09; m.col = ramp(.5 + .5 * noise(m.v * V(1, 3, 1), 14, 5), [(0, '#DFA22E'), (.5, '#F2C548'), (1, '#F9DE84')]); m.paint('#9A5A20', .6 * step(.4, .7, noise(m.v, 20, 7))); return m
def asparagus(r): m = tube([(-.19, 0, .018), (0, .015, .024), (.1, 0, .024), (.19, .004, .018)], [.015, .018, .021, .004], 12, 9); m.col = ramp((m.v[:, 0] + .19) / .38 + .12 * noise(m.v, 40, 2), [(0, '#A9BE74'), (.5, '#6F9A4A'), (.8, '#4C7A3E'), (1, '#5A5A64')]); return m
def fig(r):
    a, q = _slab(0, 0, n=(20, 50)); R = .1; x, y = q * R * np.cos(a) * (1 + .12 * np.cos(a)), q * R * np.sin(a); pl = np.stack(np.broadcast_arrays(x, y), -1); C = ramp(np.broadcast_to(q, pl.shape[:2]), [(0, '#C9465A'), (.55, '#D9687A'), (.74, '#F0D4B8'), (.88, '#F3E4C6'), (.93, '#6B3A72'), (1, '#4A2558')]); C = _mx(C, '#F2D08A', step(.35, .55, noise(pl, 70, 2)) * step(.72, .6, q)); return disc(np.stack([pl[..., 0], pl[..., 1], .02 + .006 * noise(pl, 30, 5)], -1), .034, C)

# ------------------------------------------------------------ garnishes, nuts, cheeses
def lemon_zest(r):
    n = 5; k = r.uniform(1.2, 2.); t = np.linspace(0, 1, 7); R = .035; m = tube(np.stack([.11 * (t - .5) + R * .35 * np.cos(t * 6.28 * k), R * np.sin(t * 6.28 * k) * (.6 + .4 * t), .016 + .02 * np.abs(np.sin(t * 6.28 * k * .5))], 1), [.004, .0085, .0095, .0095, .009, .008, .004], 8, 6, .55); m.paint('#F4C92E'); m.paint('#FBEFB4', step(.5, 1, noise(m.v, 40, 2)) * .5); m.gloss[:] = .4; return m
def lemon_slice(r):
    a, q = _slab(0, 0, n=(20, 72)); R = .125; pl = np.stack(np.broadcast_arrays(q * R * np.cos(a), q * R * np.sin(a)), -1); seg = np.abs(np.sin(4.5 * a)); pulp = step(.1, .22, seg * q * 1.4) * step(.12, .2, q) * step(.8, .75, q); C = ramp(np.broadcast_to(q, pl.shape[:2]), [(0, '#FBF1C4'), (.86, '#FCF3CE'), (.92, '#F6CF3C'), (1, '#EDB722')]); C = _mx(C, '#F6D748', pulp); m = disc(np.stack([pl[..., 0], pl[..., 1], .014 - .003 * pulp + .01 * (pl[..., 0] / R) ** 2], -1), .02, C); m.gloss[:] = .7; return m
def pistachio(r):
    """cracked fragment, green heart and violet skin"""
    s = r.uniform(.03, .046); R = rot(*r.uniform(0, 360, 3)); f = both(ell((0, 0, 0), (s * 1.25, s * .85, s * .75)), plane((s * r.uniform(-.1, .4), 0, 0), r.normal(0, 1, 3)), .004); m = iso(rough(f, .002, 60, int(r.integers(99))), (-.05,) * 3, (.05,) * 3, .0045); cutf = step(-.004, .003, -f(m.v) * 0 + np.abs(f(m.v)) * 0 + noise(m.v, 26, int(r.integers(99))) * .01); m.col = mix('#8FAE4A', '#B9CB6E', .5 + .5 * noise(m.v, 40, 4)); m.paint('#7B4A6E', cutf * .8); m.v = m.v @ R.T; m.v[:, 2] -= m.v[:, 2].min(); return m
def pinenut(r): f = union(.01, ell((0, 0, .013), (.026, .012, .012)), ell((.012, 0, .013), (.014, .009, .009))); m = iso(f, (-.04, -.02, -.004), (.04, .02, .03), .004); m.col = mix('#F1DDA8', '#C98C42', .5 + .8 * noise(m.v, 45, int(r.integers(99)))); return m
def walnut(r): return lump(r, .05, ('#A8743F', '#CFA06A', '#74491F'), 5, .01, .0062, 42, .7, 0)
def crumb(r): return lump(r, .02, ('#C98C42', '#E5B670', '#94591F'), 3, .004, .0045, 60, .8, 0)
def caper(r): m = iso(rough(ell((0, 0, .02), (.024, .021, .02)), .002, 60), (-.035, -.035, -.004), (.035, .035, .05), .0045); m.col = mix('#64733A', '#96A45C', .5 + .5 * noise(m.v, 40, 2)); m.gloss[:] = .7; return m
def parmesan(r):
    """curled, broken shaving"""
    nu, nv = 26, 12; u = np.linspace(-1, 1, nu)[:, None]; v = np.linspace(-1, 1, nv)[None]; L, W = r.uniform(.07, .115), r.uniform(.03, .048); p = r.uniform(0, 6.28, 3); e = 1 + .16 * noise(np.stack(np.broadcast_arrays(u * 4, np.sign(v) + p[0]), -1), 1.); k = r.uniform(.5, 1.7); th_ = u * k; x = L * np.sin(th_) / k; z = L * (1 - np.cos(th_)) / k + .008 * np.sin(v * 2 + p[1]); y = W * v * e + .02 * np.sin(u * 2 + p[2]); P = np.stack(np.broadcast_arrays(x, y, z), -1); P[..., 2] -= P[..., 2].min() - .005; C = ramp(.5 + .5 * noise(P, 32, int(r.integers(99))), [(0, '#E3C57E'), (.5, '#F0DCA4'), (1, '#F9EDC8')]); m = sheet(P, .0085, C); m.gloss[:] = .3; return m
def pecorino(r): m = parmesan(r); m.paint('#FAF3DE', np.full(len(m.v), .55)); return m
def blob(r, size, cols, lumps=5, flatz=.55, dents=.006, res=.0085, freq=16):
    fs = [ell((*r.normal(0, size * .45, 2), size * .32), (size * r.uniform(.5, .8), size * r.uniform(.5, .8), size * r.uniform(.45, .7) * flatz)) for _ in range(lumps)]; sd = int(r.integers(999)); e = size * 2.1; m = iso(handmade(union(size * .5, *fs), dents, freq, dents * .3, freq * 3, sd), (-e, -e, -.02), (e, e, size * 1.5), res); m.col = ramp(.5 + .5 * noise(m.v, 13, sd) + .25 * (m.v[:, 2] / size - .3), [(0, cols[2]), (.45, cols[0]), (1, cols[1])]); m.gloss[:] = .4; return m
def ricotta(r):
    """spoonful with a scooped groove"""
    s = r.uniform(.085, .11); f0 = union(.05, *[ell((*r.normal(0, s * .35, 2), s * .3), (s * .8, s * .7, s * .42)) for _ in range(3)]); a = r.uniform(0, 360); sd = int(r.integers(999)); f = cut(rough(f0, .006, 30, sd, 2), ell((.01, 0, s * .78), (s * .95, s * .3, s * .26), rot(0, 8, a)), .02); m = iso(f, (-.24, -.24, -.02), (.24, .24, .15), .0085); m.col = ramp(.5 + .5 * noise(m.v, 24, sd), [(0, '#F0E4CC'), (.4, '#FAF3E4'), (1, '#FFFBF2')]); m.gloss[:] = .3; return m
def gorgonzola(r):
    m = blob(r, r.uniform(.06, .08), ('#F0E5C4', '#F8F0D8', '#DDCB98'), 5, .6, .007); v = np.abs(noise(m.v, 19, int(r.integers(999)))); t = step(.16, .03, v) * step(-.3, .2, noise(m.v, 9, 5)); m.paint('#355C74', t * .98); m.v[:, 2] -= t * .004; return m
def goat(r): return blob(r, r.uniform(.05, .07), ('#F7F1E2', '#FFFCF4', '#E6DAC0'), 5, .75, .008)
def feta(r): R = rot(0, 0, r.uniform(0, 90)); m = iso(rough(box((0, 0, .034), (.045, .036, .032), .008), .006, 32, int(r.integers(99))), (-.08, -.08, -.01), (.08, .08, .09), .0065); m.col = ramp(.5 + .5 * noise(m.v, 30, 2), [(0, '#EADFC8'), (1, '#FDF9EE')]); return m
def stracciatella(r):
    """a torn creamy pool with soft strands folded into its surface"""
    s = r.uniform(.1, .125); fs = [ell((*r.normal(0, s * .45, 2), .012), (s * r.uniform(.5, .85), s * r.uniform(.5, .85), .024)) for _ in range(5)]; st = []
    for i in range(6): a = r.uniform(0, 6.28); d = V(np.cos(a), np.sin(a)); e = V(-d[1], d[0]); c = r.normal(0, s * .3, 2); k = r.uniform(-.5, .5) * s; st.append(curve([(*(c - d * s * .6), .014), (*(c - d * s * .3 + e * k), .034), (*(c + d * s * .3 - e * k * .5), .036), (*(c + d * s * .6), .014)], [.01, .017, .017, .01], 4))
    sd = int(r.integers(999)); f = handmade(union(.022, union(.05, *fs), *st), .004, 16, .0015, 50, sd); m = iso(f, (-.27, -.27, -.012), (.27, .27, .08), .0068); m.col = ramp(.35 + .5 * noise(m.v, 15, sd) + 9 * (m.v[:, 2] - .02), [(0, '#EBD6AC'), (.35, '#FAF0D8'), (1, '#FFFDF4')]); m.gloss[:] = .75; return m
def burrata(r):
    f = union(.05, ell((0, 0, .1), (.17, .165, .105)), ell((.06, .04, .19), (.05, .045, .04))); f = cut(f, ell((-.05, -.05, .2), (.1, .06, .07), rot(0, 0, 40)), .03); m = iso(handmade(f, .01, 9, .003, 30, 3), (-.22, -.22, -.01), (.22, .22, .27), .0095); m.col = ramp(.5 + .5 * noise(m.v, 9, 4), [(0, '#EFE3CA'), (.5, '#FAF3E3'), (1, '#FFFCF3')]); m.gloss[:] = .6; return join([m, stracciatella(r).xf((-.06, -.06, .1), sc=.8)])
def egg(r):
    a, q = _slab(0, 0, n=(22, 70)); R = .19 * (1 + .1 * np.cos(2 * a + 1) + .07 * np.cos(3 * a) + .04 * np.cos(5 * a)); pl = np.stack(np.broadcast_arrays(q * R * np.cos(a), q * R * np.sin(a)), -1); z = np.broadcast_to(.012 + .012 * np.sin(np.pi * q ** 2), pl.shape[:2]); w = disc(np.stack([pl[..., 0], pl[..., 1], z], -1), .02, ramp(np.broadcast_to(q, z.shape), [(0, '#FBF6EA'), (.9, '#FDF9F0'), (1, '#D9A35C')])); y = iso(ell((.01, .01, .025), (.078, .076, .05)), (-.1, -.1, 0), (.12, .12, .1), .007).paint('#F2A01E'); y.gloss[:] = 1; w.gloss[:] = .6; return join([w, y])
def truffle(r):
    a, q = _slab(0, 0, n=(16, 44)); R = .1; pl = np.stack(np.broadcast_arrays(q * R * np.cos(a) * (1 + .08 * np.cos(3 * a)), q * R * np.sin(a)), -1); C = ramp(.5 + .5 * noise(pl, 18, 3), [(0, '#4E3A2C'), (1, '#6E5642')]); C = _mx(C, '#CDB592', step(.12, .03, np.abs(noise(pl, 22, 6)))); C = _mx(C, '#1E1512', step(.92, .97, q) * np.ones_like(a)); return disc(np.stack([pl[..., 0], pl[..., 1], .012 + .02 * (pl[..., 0] / R) ** 2], -1), .011, C)
def sesame(r): return iso(ell((0, 0, .008), (.014, .0085, .006)), (-.02, -.015, -.002), (.02, .015, .02), .003).paint('#F0DDAE')

# ------------------------------------------------------------ the longer menu
def _coin(r, R, cols, th=.02, dish=.006, wob=.03, n=(16, 48)):
    a, q = _slab(0, 0, n=n); w = 1 + wob * np.cos(2 * a + r.uniform(0, 6)) + wob * .6 * np.cos(3 * a + r.uniform(0, 6)); pl = np.stack(np.broadcast_arrays(q * R * w * np.cos(a), q * R * w * np.sin(a)), -1); z = .012 + dish * q ** 2 * (1 + np.cos(2 * a + 1)); z = np.broadcast_to(z, pl.shape[:2]); C = ramp(np.broadcast_to(q, pl.shape[:2]), cols); return a, q, pl, z, C, th
def pickle(r):
    a, q, pl, z, C, th = _coin(r, r.uniform(.08, .095), [(0, '#C9CF7A'), (.7, '#AEBB58'), (.9, '#7C9440'), (1, '#4F6B2C')], .02, .007); C = _mx(C, '#E6E6B0', step(.35, .6, noise(pl, 55, 3)) * (q < .6)); C = _mx(C, '#8FA048', step(.2, .1, np.abs(np.sin(1.5 * a))) * (q < .65) * .6); m = disc(np.stack([pl[..., 0], pl[..., 1], z + .003 * np.cos(a * 16) * (q > .9)], -1), th, C); m.gloss[:] = .8; return m
def apple(r, cols=('#F3E6B4', '#FBF3D2', '#D8B870'), skin='#C2352C'):
    """thin crescent slice with skin on the outside"""
    nu, nv = 40, 14; u = np.linspace(-1.25, 1.25, nu)[:, None]; v = np.linspace(0, 1, nv)[None]; R = r.uniform(.125, .15); w = .062 * np.cos(u * 1.15) ** .7 + .004; q = R - w * (1 - v); x = q * np.cos(u) - R * .7; y = q * np.sin(u); z = .014 + .02 * r.uniform(.2, 1) * np.cos(u * 2); P = np.stack(np.broadcast_arrays(x, y, z), -1); C = ramp(.5 + .5 * noise(P, 14, 3), [(0, cols[2]), (.35, cols[0]), (1, cols[1])]); C = _mx(C, skin, np.broadcast_to(step(.8, .9, v), P.shape[:2])); C = _mx(C, '#B8772C', .5 * step(.3, .7, noise(P, 17, 6))); return sheet(P, .019, C)
def pear(r): return apple(r, ('#F0E3B0', '#FAF1CE', '#D6B466'), '#8E9E3C')
def peach(r): m = apple(r, ('#F2A83E', '#F8C566', '#D9792A'), '#C2452E'); m.v[:, 2] *= 1.5; return m
def avocado(r): return apple(r, ('#C8D07A', '#E4E3A0', '#94A84A'), '#3D5A2E')
def fennel(r): return ribbon(r, ('#EDEBC8', '#F9F7E2', '#C8D39A'), .24, .02, .012, .9, .06)
def carrot(r): return ribbon(r, ('#E8832A', '#F5A04A', '#C4621C'), .24, .014, .011, 1.6, 0)
def kimchi(r): m = kale(r); t = np.clip((m.v[:, 2] - .01) / .08, 0, 1); m.col = ramp(t + .3 * noise(m.v, 12, 2), [(0, '#B8361C'), (.5, '#DD6A34'), (1, '#F3D29A')]); m.gloss[:] = .85; return m
def black_bean(r): m = iso(cut(ell((0, 0, .02), (.034, .022, .021)), ball((0, -.03, .02), .014), .008), (-.045, -.035, -.004), (.045, .035, .05), .0048); m.col = mix('#1E1620', '#3E2E3C', .5 + .5 * noise(m.v, 30, 2)); m.gloss[:] = .8; return m
def cranberry(r): return lump(r, r.uniform(.028, .034), ('#A01E30', '#CC3A48', '#6E1220'), 3, .003, .005, 30, .9, 0)
def lime_slice(r): m = lemon_slice(r); m.v[:, :2] *= .8; k = m.col; m.col = np.clip(k * np.array([.52, .82, .55]) + np.array([.02, .05, .02]), 0, 1); return m
def octopus(r):
    """curled tentacle with pale suckers"""
    k = r.uniform(3.6, 4.8); t = np.linspace(0, 1, 11); a = t * k; q = .125 * (1 - .72 * t); p = np.stack([q * np.cos(a), q * np.sin(a), .032 * (1 - .5 * t)], 1); m = tube(p, .036 * (1 - .75 * t) + .004, 14, 6); m.col = ramp(.5 + .5 * noise(m.v, 16, 2), [(0, '#8E3A48'), (1, '#C46A6E')]); out = [m]
    for i in range(1, 30): s = i / 31; j = min(int(s * 10), 9); f = s * 10 - j; c = p[j] * (1 - f) + p[j+1] * f; w = .036 * (1 - .75 * s); d = unit(c * V(1, 1, 0)); out.append(iso(torus(c + d * w * .5 + V(0, 0, w * .8), w * .3, w * .15), c + d * w * .5 + V(0, 0, w * .8) - w, c + d * w * .5 + V(0, 0, w * .8) + w, max(w * .16, .003)).paint('#F3CFC0'))
    m = join(out); m.gloss[:] = .7; return m
def calamari(r):
    R = r.uniform(.07, .085); f = lambda p: np.maximum(np.abs(np.hypot(p[..., 0], p[..., 1] * 1.12) - R) - .017, np.abs(p[..., 2] - .03) - .024) - .006; m = iso(handmade(f, .005, 14, .001, 40, int(r.integers(99))), (-.13, -.13, -.012), (.13, .13, .075), .0062); m.col = ramp(.5 + .5 * noise(m.v, 16, 2), [(0, '#E9CFA8'), (.5, '#F6E8CF'), (1, '#FFF8EA')]); m.gloss[:] = .7; return m
def salmon(r): m = prosciutto(r, ('#EC7A4A', '#F59A6C', '#D65E34')); m.v[:, :2] *= .85; return m
def macaroni(r): return tube([(-.055, 0, .022), (-.02, .026, .024), (.02, .026, .024), (.055, 0, .022)], [.021] * 4, 12, 7).paint('#EDC25E')
def sprout(r):
    f = both(ball((0, 0, .02), .062), plane((0, 0, .03), (0, 0, 1)), .008); m = iso(f, (-.08, -.08, -.05), (.08, .08, .06), .0056); q = np.hypot(m.v[:, 0], m.v[:, 1]) / .062; m.col = ramp(.5 + .5 * np.sin(q * 16 + 2 * noise(m.v, 20, 1)), [(0, '#7FA04A'), (1, '#D8E09C')]); m.paint('#4E7A34', step(.82, .95, q)); m.paint('#8A5626', step(.35, .7, noise(m.v, 24, 5)) * .7); m.v[:, 2] += .035; return m
def banana(r): a, q, pl, z, C, th = _coin(r, .07, [(0, '#E8CE84'), (.3, '#F6E6B0'), (.9, '#F3DC98'), (1, '#D9A24A')], .026, .004); return disc(np.stack([pl[..., 0], pl[..., 1], z], -1), th, _mx(C, '#A8682C', step(.4, .75, noise(pl, 30, 2)) * .5))
def grape(r): m = tomato_half(r); m.v *= .72; m.col = mix('#6A2A55', '#A8587E', step(.02, .04, m.v[:, 2]) * .8 + .2 * noise(m.v, 30, 2)); m.gloss[:] = .8; return m
def meatball(r): m = lump(r, r.uniform(.075, .088), ('#7A4028', '#9C5A3A', '#4E2818'), 1, .008, .008, 26, 1.0, .35); return m
def pork(r): return lump(r, r.uniform(.055, .08), ('#A8623C', '#CF8F5E', '#74381F'), 6, .012, .0085, 26, .6, .3)
def green_onion(r):
    """little cut rings of spring onion"""
    out = []
    for _ in range(3): R = r.uniform(.015, .024); c = V(*r.normal(0, .035, 2), .012); f = lambda p, c=c, R=R: np.maximum(np.abs(np.hypot(p[..., 0] - c[0], p[..., 1] - c[1]) - R) - .0045, np.abs(p[..., 2] - c[2]) - .012) - .0025; m = iso(f, c - V(.04, .04, .02), c + V(.04, .04, .022), .0042); m.col = mix('#4F9440', '#B9D98C', r.random() * np.ones(len(m.v))); out.append(m)
    return join(out)
def mussel(r):
    m = clam(r); s = m.col.mean(1) ; n = m.normals(); k = (np.abs(m.col[:, 0] - m.col[:, 2]) < .28); m.v[:, 1] *= .72; m.v[:, 0] *= 1.25; m.paint('#262A44', k * (n[:, 2] < .1) * .9); return m
def capicola(r): return prosciutto(r, ('#B33A34', '#D9685A', '#8A2428'))
def almond(r): a, q, pl, z, C, th = _coin(r, .036, [(0, '#F5E3BC'), (.82, '#EED49E'), (1, '#9A5A2A')], .009, .004, .12, (8, 26)); return disc(np.stack([pl[..., 0] * 1.5, pl[..., 1], z], -1), th, C)
def cream_cheese(r): return blob(r, r.uniform(.055, .075), ('#FBF3E2', '#FFFDF6', '#EBDCBE'), 4, .6, .004)
