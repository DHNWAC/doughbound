"""folk.py : the neighbours who come to the window. All original: little clay ingredients with faces.
Each gets three pictures: waiting, blinking, delighted.

    python world/folk.py -- SAMPLES [name ...]
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import world as W
from props import *

OUT = os.path.join(W.OUTDIR, 'folk')
PX, UNITS, ANCHOR = 384, 3.0, (.5, .86)
ESP, DARK = '#22120E', '#5A1A1A'


def hit(f, x, z):
    """the front of the body at (x, z), and the way it faces there"""
    y = -2.4
    for _ in range(120):
        d = float(f(V(x, y, z)[None])[0])
        if d < 6e-4: break
        y += d * .7
    p = V(x, y, z)
    n = unit(V(*[float(f((p + e)[None])[0] - f((p - e)[None])[0]) for e in np.eye(3) * .004]))
    return p, n


def part(name, f, lo, hi, res, col, kind='clay', gloss=None, hand=.008, vary=.1, **mk):
    m = iso(handmade(f, hand, 2.4, .002, 10, seed_of(name) % 89) if hand else f, lo, hi, res)
    if callable(col): m.col = np.clip(col(m.v), 0, 1)
    else: two_tone(m, col, vary)
    if gloss is not None: m.gloss[:] = gloss
    obj(m, name, mat(kind, 1.2, **{'print': .1, **mk}), None); return m


def raw(name, m, kind='clay', gloss=0., **mk):
    m.gloss[:] = gloss; obj(m, name, mat(kind, 1.2, **{'print': 0, **mk}), None)


def face(f, z, gap=.22, mood='idle', brow=None, mz=None, size=1.):
    for sx in (-1, 1):
        p, n = hit(f, sx * gap, z); e = p + n * .025
        if mood == 'idle':
            raw(f'eye{sx}', iso(ell(e, (.072 * size, .045, .096 * size)), e - .14, e + .14, .008).paint(ESP), 'eye', .7)
            g = e + V(-.022, -.05, .032); raw(f'glint{sx}', iso(ell(g, (.022, .012, .026)), g - .05, g + .05, .0045).paint('#FFFFFF'), 'eye', 1.)
        else:
            lift = .05 if mood == 'happy' else -.025
            pts = [hit(f, sx * gap + dx, z + lift * (1 - (dx / .1) ** 2))[0] + V(0, -.028, 0) for dx in (-.1, -.05, 0, .05, .1)]
            raw(f'lid{sx}', tube(pts, [.012, .024, .028, .024, .012], 10, 8).paint(ESP), 'clay', .4)
        if brow:
            pts = [hit(f, sx * gap + t * .11, z + .17 + .03 * (1 - t * t) + (.02 if mood == 'happy' else 0))[0] + V(0, -.03, 0) for t in np.linspace(-1, 1, 5)]
            raw(f'brow{sx}', tube(pts, [.012, .028, .032, .028, .012], 10, 8).paint(brow), 'clay')
    # cheeks and mouth
    mz = mz if mz is not None else z - .24
    if mood == 'happy':
        p, n = hit(f, 0, mz)
        m = union(.02, both(ell(p + n * .012, (.14, .06, .13)), plane(p + V(0, 0, .02), (0, 0, 1)), .012))
        raw('mouth', iso(m, p - .22, p + .22, .008).paint(DARK), 'clay', .3)
        t_ = p + n * .05 + V(0, 0, -.07); raw('tongue', iso(ell(t_, (.07, .035, .038)), t_ - .1, t_ + .1, .006).paint('#F0807A'), 'clay', .3)
    else:
        pts = [hit(f, dx, mz + .9 * dx * dx)[0] + V(0, -.022, 0) for dx in np.linspace(-.13, .13, 7)]
        raw('mouth', tube(pts, [.01, .022, .027, .028, .027, .022, .01], 10, 6).paint(DARK), 'clay', .2)


def cheeks(m, f, z, gap=.42, col='#F4908A', amt=.6):
    for sx in (-1, 1):
        m.paint(col, amt * np.exp(-(((m.v[:, 0] - sx * gap) / .12) ** 2 + ((m.v[:, 2] - z) / .085) ** 2)) * (m.v[:, 1] < 0))


def body(name, f, lo, hi, col, kind='clay', gloss=None, blush=None, res=.022, **mk):
    m = iso(handmade(f, .014, 1.9, .003, 8, seed_of(name) % 97), lo, hi, res)
    if callable(col): m.col = np.clip(col(m.v), 0, 1)
    else: two_tone(m, col, .12)
    if blush: cheeks(m, f, *blush)
    if gloss is not None: m.gloss[:] = gloss
    obj(m, name, mat(kind, 1.3, **{'print': .2, **mk}), None)


def mitts(col, x=.86, z=.62, up=False, y=-.5):
    for sx in (-1, 1):
        zz = z + (.55 if up else 0)
        arm = curve([(sx * .6, -.1, .85), (sx * (x + .1), -.3, .68 if not up else .95), (sx * x, y, zz)], [.1, .09, .085], 6)
        hand_ = union(.07, ell((sx * x, y, zz), (.15, .13, .13)), ell((sx * (x - .11), y - .04, zz + .09), (.055, .055, .075)))
        part(f'mitt{sx}', union(.05, arm, hand_), (sx * x - .7, -1., .3), (sx * x + .7, .2, 1.8), .018, col)


# ------------------------------------------------------------------ the neighbours
def tomato(mood):
    f = lambda p: (np.linalg.norm((p - V(0, 0, 1.08)) / V(.86, .74, .74), axis=-1) - 1 - .035 * np.cos(6 * np.arctan2(p[..., 1], p[..., 0]) + .6) * np.clip((p[..., 2] - 1.2) / .5, 0, 1) + .12 * np.exp(-((p[..., 0] ** 2 + p[..., 1] ** 2) / .06)) * (p[..., 2] > 1.4)) * .7
    body('tomato', f, (-1.05, -.95, .2), (1.05, .95, 1.95), lambda v: ramp(.5 + .4 * noise(v, 2, 3) + .4 * (v[:, 2] - 1.1), [(0, '#B8261C'), (.55, '#E03A28'), (1, '#F4683C')]), 'glaze', .2, (.95, .45, '#FF9A70', .55), rough=.44, coat=.12)
    for i in range(6):
        a = 6.283 * i / 6 + .3
        raw(f'sepal{i}', tube([(0, 0, 1.74), (.24 * np.cos(a), .2 * np.sin(a), 1.86), (.5 * np.cos(a), .42 * np.sin(a), 1.72)], [.07, .09, .012], 9, 7, .5).paint('#3E8A48'), 'leaf')
    raw('stalk', tube([(0, 0, 1.72), (.04, 0, 1.96), (.16, 0, 2.08)], [.07, .05, .055], 9, 7).paint('#3A7440'), 'leaf')
    face(f, 1.18, .25, mood, '#6A1A10'); mitts('#E03A28', .84, .62, mood == 'happy')


def mushroom(mood):
    stem = union(.3, cyl((0, 0, .15), (0, 0, 1.25), .56, .46, .2), ell((0, 0, .6), (.66, .56, .5)))
    cap = both(ell((0, .02, 1.42), (1.02, .86, .74)), plane((0, 0, 1.38), (0, 0, -1)), .14)
    body('stem', stem, (-.95, -.85, 0), (.95, .85, 1.55), '#F6E3C2', 'dough', None, (.78, .34))
    def cc(v):
        C = ramp(.5 + .4 * noise(v, 1.8, 5), [(0, '#B9486A'), (1, '#E0718A')])
        r = rng_of('spots')
        for i in range(16):
            a, e = r.uniform(0, 6.283), r.uniform(.15, 1.2); c = V(1.02 * np.cos(a) * np.cos(e), .86 * np.sin(a) * np.cos(e) + .02, .74 * np.sin(e) + 1.42)
            t = step(.02, -.02, np.linalg.norm(v - c, axis=1) - r.uniform(.07, .15))[:, None]; C = C * (1 - t) + lin('#FFF3DC') * t
        return C
    body('cap', cap, (-1.2, -1., 1.2), (1.2, 1., 2.25), cc, res=.02)
    face(stem, .98, .2, mood, '#8A5A40', .74, .95); mitts('#F6E3C2', .76, .58, mood == 'happy')


def olive(mood):
    f = lambda p: (np.linalg.norm((p - V(0, 0, 1.02)) / V(.68, .6, .82), axis=-1) - 1) * .62
    body('olive', f, (-.9, -.8, .1), (.9, .8, 1.95), lambda v: ramp(.5 + .4 * noise(v, 1.7, 8) + .2 * (v[:, 2] - 1.), [(0, '#4E5E20'), (.5, '#7C922C'), (1, '#A8BC48')]), 'glaze', .2, (.85, .36, '#E8906A', .5), rough=.36, coat=.25)
    beret = union(.06, ell((.1, -.02, 1.82), (.55, .5, .17), rot(0, 13, 0)), ball((.14, 0, 2.02), .07))
    part('beret', beret, (-.6, -.65, 1.55), (.8, .65, 2.2), .018, '#D63B30', 'cloth')
    face(f, 1.14, .21, mood, '#2E3A10'); mitts('#8CA438', .7, .6, mood == 'happy')


def garlic(mood):
    def f(p):
        a = np.arctan2(p[..., 1], p[..., 0]); q = p.copy(); z = q[..., 2]
        rad = np.interp(z, [.1, .3, .75, 1.15, 1.45, 1.7, 1.95, 2.12], [.3, .66, .86, .72, .46, .22, .11, .04]); rad = rad * (1 + .07 * (np.abs(np.cos(3.5 * a + 1.3)) ** .5 - .6))
        return np.maximum((np.hypot(p[..., 0], p[..., 1] / .9) - rad) * .65, np.maximum(.12 - z, z - 2.14))
    body('garlic', f, (-1.05, -1., .05), (1.05, 1., 2.2), lambda v: ramp(.5 + .5 * np.cos(7 * np.arctan2(v[:, 1], v[:, 0]) + 2.6), [(0, '#D9BFD6'), (.4, '#F4EAD8'), (1, '#FFF8EA')]), 'clay', None, (.84, .4))
    face(f, 1.02, .21, mood, '#9A8AA0')
    for sx in (-1, 1):
        p, n = hit(f, sx * .21, 1.02); raw(f'lens{sx}', iso(torus(p + V(0, -.1, 0), .15, .018, rot(90, 0, 0)), p - .25, p + .25, .008).paint('#D9A441'), 'metal', .6)
    a, b = hit(f, -.07, 1.04)[0] + V(0, -.1, 0), hit(f, .07, 1.04)[0] + V(0, -.1, 0)
    raw('bridge', tube([a, (a + b) / 2 + V(0, -.02, .035), b], [.015] * 3, 8, 6).paint('#D9A441'), 'metal', .6)
    shawl = lambda p: np.maximum(np.abs(f(p) - .05) - .035, np.abs(p[..., 2] - .52 - .12 * np.abs(p[..., 0])) - .17)
    part('shawl', shawl, (-1.1, -1.05, .2), (1.1, 1.05, 1.), .02, '#7A4C9C', 'cloth')
    part('bun', ell((0, 0, 2.14), (.14, .13, .12)), (-.2, -.2, 1.98), (.2, .2, 2.3), .012, '#E8DCC4')
    mitts('#F4EAD8', .84, .58, mood == 'happy')


def chilli(mood):
    spine = curve([(.34, 0, .02), (.06, 0, .45), (-.03, 0, 1.05), (.02, 0, 1.6), (.08, 0, 1.92)], [.24, .5, .55, .46, .24], 10)
    body('chilli', spine, (-.85, -.8, 0), (.95, .8, 2.25), lambda v: ramp(.5 + .4 * noise(v, 2, 9) + .15 * (v[:, 2] - 1), [(0, '#A81E18'), (.6, '#D8301F'), (1, '#F05A30')]), 'glaze', .2, rough=.34, coat=.25)
    for i in range(5):
        a = 6.283 * i / 5 + .5
        raw(f'cap{i}', tube([(.08, 0, 2.06), (.08 + .2 * np.cos(a), .2 * np.sin(a), 2.02), (.08 + .32 * np.cos(a), .3 * np.sin(a), 1.82)], [.09, .1, .015], 9, 7, .55).paint('#3E8A48'), 'leaf')
    raw('stalk', tube([(.08, 0, 2.05), (.1, 0, 2.28), (.26, 0, 2.38)], [.08, .055, .06], 9, 7).paint('#3A7440'), 'leaf')
    face(spine, 1.3, .2, mood, '#5A100A', 1.0, .95)
    if mood != 'happy':   # sunglasses, pushed up when the pizza arrives
        for sx in (-1, 1):
            p, n = hit(spine, sx * .2, 1.3); c = p + V(0, -.11, .005)
            part(f'shade{sx}', ell(c, (.17, .035, .12)), c - .25, c + .25, .008, '#1A1C2E', 'glaze', .9, .001)
        a, b = hit(spine, -.05, 1.34)[0] + V(0, -.13, 0), hit(spine, .05, 1.34)[0] + V(0, -.13, 0)
        raw('bridge', tube([a, b], [.02] * 2, 8, 4).paint('#F2B632'), 'metal', .6)
    else:
        for sx in (-1, 1):
            p, n = hit(spine, sx * .18, 1.66); c = p + V(0, -.07, 0)
            part(f'shade{sx}', ell(c, (.16, .035, .11)), c - .25, c + .25, .008, '#1A1C2E', 'glaze', .9, .001)
    mitts('#D8301F', .72, .6, mood == 'happy')


def lemon(mood):
    f = union(.16, ell((0, 0, 1.05), (.86, .7, .68)), ell((-.86, 0, 1.08), (.2, .2, .18)), ell((.86, 0, 1.02), (.2, .2, .18)))
    def lc(v):
        C = ramp(.5 + .4 * noise(v, 1.6, 4) + .2 * (v[:, 2] - 1), [(0, '#E8AE18'), (.55, '#FFD52E'), (1, '#FFE86A')])
        t = (step(.45, .7, noise(v, 17, 6)) * .35)[:, None]; return C * (1 - t) + lin('#D89A10') * t
    body('lemon', f, (-1.2, -.9, .2), (1.2, .9, 1.9), lc, 'clay', None, (.9, .45, '#FF9060', .55))
    stem = tube([(0, 0, 1.68), (.02, 0, 1.86)], [.055, .045], 8, 6).paint('#6A7A2A'); raw('stem', stem, 'leaf')
    lf = T.leaf(rng_of('lemon leaf'), .62, .34, cols=('#2F7A3C', '#62A84E', '#1F5A2C'), curl=.7); raw('leaf', lf.xf((.3, -.02, 1.86), rot(62, -18, 0)), 'leaf', .2)
    face(f, 1.16, .26, mood, '#9A6A10'); mitts('#FFD52E', .86, .6, mood == 'happy')


def aubergine(mood):
    spine = curve([(0, 0, .2), (0, 0, .62), (.03, 0, 1.15), (.12, 0, 1.6), (.22, 0, 1.9)], [.56, .72, .55, .42, .3], 10)
    body('aubergine', spine, (-1., -.95, 0), (1., .95, 2.3), lambda v: ramp(.5 + .4 * noise(v, 1.8, 2) + .25 * (v[:, 2] - 1), [(0, '#3A1C54'), (.55, '#62309A'), (1, '#8A52C0')]), 'glaze', .2, (.92, .38, '#C070C0', .5), rough=.34, coat=.3)
    for i in range(6):
        a = 6.283 * i / 6 + .2
        raw(f'cap{i}', tube([(.22, 0, 2.18), (.22 + .24 * np.cos(a), .24 * np.sin(a), 2.12), (.22 + .4 * np.cos(a), .36 * np.sin(a), 1.82 + .06 * np.sin(i * 3))], [.11, .12, .015], 9, 7, .55).paint('#4A8A44'), 'leaf')
    raw('stalk', tube([(.22, 0, 2.18), (.28, 0, 2.38), (.42, 0, 2.44)], [.09, .06, .065], 9, 7).paint('#3A7440'), 'leaf')
    face(spine, 1.34, .2, mood, '#20103A', 1.08)
    p, n = hit(spine, 0, .84)
    bow = union(.03, ell(p + V(-.14, -.07, 0), (.15, .07, .1), rot(0, 20, 0)), ell(p + V(.14, -.07, 0), (.15, .07, .1), rot(0, -20, 0)), ball(p + V(0, -.1, 0), .065))
    part('bow', bow, p - .4, p + .4, .012, '#F2B632', 'cloth')
    mitts('#62309A', .84, .58, mood == 'happy')


FOLK = dict(tomato=tomato, mushroom=mushroom, olive=olive, garlic=garlic, chilli=chilli, lemon=lemon, aubergine=aubergine)
MOODS = ('idle', 'blink', 'happy')

def cat_pictures(spp):
    """the kitchen cat, curled on its cushion: asleep, breathing in, and awake"""
    W.MARKS.clear()
    for mood in MOODS:
        reset(); W.daylight('day'); area('Face_fill', (-.5, -7, 3.4), (0, 0, .5), 3., 60, '#FFE9D2')
        puff = 1.06 if mood == 'blink' else 1.
        coat = lambda v: np.clip(ramp(.5 + .4 * noise(v, 2.5, 4), [(0, '#8C8C9C'), (1, '#B4B2C0')]) * (1 - .34 * step(.3, .6, np.sin(v[:, 0] * 13 + 2 * noise(v, 2, 1))) * step(.25, .45, v[:, 2]))[:, None], 0, 1)
        f = union(.16, ell((.08, .02, .22 * puff), (.54, .38, .24 * puff)), ell((.3, .06, .25), (.3, .32, .25)))
        part('cat_body', f, (-.75, -.55, -.03), (.8, .55, .7), .016, coat, 'cloth')
        tail = curve([(.46, .16, .12), (.62, -.16, .1), (.3, -.4, .09), (-.12, -.42, .09)], [.13, .11, .09, .07], 10)
        part('cat_tail', tail, (-.35, -.62, -.03), (.85, .35, .35), .014, coat, 'cloth')
        lift = .16 if mood == 'happy' else 0.
        c = V(-.36, -.2, .3 + lift)
        head = union(.07, ell(c, (.27, .24, .23)), ell(c + V(0, -.15, -.07), (.14, .1, .09)))
        part('cat_head', head, c - .4, c + .4, .012, '#A8A6B6', 'cloth')
        for sx in (-1, 1):
            e = curve([c + V(sx * .15, 0, .14), c + V(sx * .21, -.01, .34)], [.11, .012], 6)
            part(f'ear{sx}', e, c + V(-.45, -.25, 0), c + V(.45, .25, .5), .01, '#8C8C9C', 'cloth', None, .002)
            p, n = hit(head, c[0] + sx * .1, c[2] + .03)
            if mood == 'happy': raw(f'ce{sx}', iso(ell(p + n * .02, (.045, .03, .058)), p - .1, p + .1, .006).paint('#2A3A20'), 'eye', .8)
            else:
                pts = [hit(head, c[0] + sx * .1 + dx, c[2] + .02 - .03 * (1 - (dx / .065) ** 2))[0] + V(0, -.014, 0) for dx in (-.065, -.033, 0, .033, .065)]
                raw(f'ce{sx}', tube(pts, [.006, .013, .015, .013, .006], 8, 6).paint(ESP), 'clay')
        p, n = hit(head, c[0], c[2] - .045); raw('nose', iso(ell(p + n * .012, (.035, .025, .027)), p - .08, p + .08, .005).paint('#E8807A'), 'clay', .4)
        t = V(0, 0, (ANCHOR[1] - .5) * UNITS / W.CE); camera(30, tuple(t), UNITS, 0, None, 30)
        render(os.path.join(OUT, f'cat_{mood}.png'), PX, PX, spp)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; spp = int(a[0]); only = [x for x in a[1:] if x != 'cat'] or ([] if 'cat' in a else list(FOLK))
    os.makedirs(OUT, exist_ok=True)
    for name in only:
        for mood in MOODS:
            reset(); W.daylight('day'); area('Face_fill', (-.5, -7, 3.4), (0, 0, 1.2), 3., 80, '#FFE9D2')
            FOLK[name](mood)
            t = V(0, 0, (ANCHOR[1] - .5) * UNITS / W.CE); camera(14, tuple(t), UNITS, 0, None, 30)
            render(os.path.join(OUT, f'{name}_{mood}.png'), PX, PX, spp)
    json.dump(dict(px=PX, units=UNITS, anchor=ANCHOR, names=list(FOLK), moods=MOODS), open(os.path.join(W.OUTDIR, 'folk.json'), 'w'))
    if 'cat' in a or not a[1:]: cat_pictures(spp)
