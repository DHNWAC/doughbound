"""trattoria.py : the kitchen on a rainy evening in Italy, lit by its wood fire.
Same size, camera and layout as world.py, everything else redone: cotto floor, peeling ochre plaster over brick, a
brick oven, walnut and copper, and a wet lane outside. One render gives the light of the fire, of the lamps and of the
evening outside as three separate pictures (plus depth and what-is-what), so the app can mix them live.

    python world/trattoria.py -- WIDTH SAMPLES        -> world/kitchen.exr and world/kitchen.json
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import world as W
from world import *
from room import plant as rubber_plant

TAN = SE / CE
IDS = ('quick_bake', 'pizza_maker', 'dough_lab', 'ledger', 'pizza_nights', 'collection', 'radio', 'bell', 'chalkboard')
_lg = ['lamps']


def lg(o, name): o.lightgroup = name; return o
def lamp(n, p, w, c, r=.12, group='lamps'): return lg(point(n, p, w, c, r), group)
def soft(n, p, t, size, w, c, group='lamps', sy=None): return lg(area(n, p, t, size, w, c, None, sy), group)
def shine(m, name, power, group='lamps'): return lg(emit(m, name, power), group)


def spot(n, p, t, w, c, deg, r=.25, blend=.8, group='lamps'):
    l = bpy.data.lights.new(n, 'SPOT'); l.energy = w; l.color = lin(c); l.shadow_soft_size = r; l.spot_size = np.radians(deg); l.spot_blend = blend
    o = bpy.data.objects.new(n, l); o.location = p; bpy.context.scene.collection.objects.link(o); aim(o, t); return lg(o, group)


def iron(m, name, col='#1C1A1E', **k): m.paint(col); return add(m, name, 'metal', .35, **k)


# ------------------------------------------------------------------ floor: handmade cotto with little glazed insets
def floor():
    r = rng_of('cotto'); t = .8; c = np.cos(np.pi / 4); ms, ins, ins2 = [], [], []
    pal = ['#84482E', '#985A3A', '#70402A', '#A4694A', '#8A4E34', '#643A28']
    for i in range(-22, 23):
        for j in range(-22, 23):
            x, y = (i * c - j * c) * t, (i * c + j * c) * t - 5.
            if not (-9.8 < x < 9.8 and -12. < y < .6): continue
            m = bb((0, 0, 0), (t / 2 - .013, t / 2 - .013, .05), .022, 8, .0, i * 40 + j)
            m.v[:, 2] += .006 * noise(m.v + V(i, j, 0), 2.6, 4)
            m.v = m.v @ rot(r.normal(0, .35), r.normal(0, .35), 45).T + V(x, y, -.05 + r.normal(0, .004))
            C = lin(pal[int(r.integers(6))]) * r.uniform(.8, 1.15); n = fbm(m.v, 1.6, 3, i * 7 + j)
            m.col = np.clip(C * (1 + .3 * n + .1 * noise(m.v, 14, 3))[:, None], 0, 1); ms.append(m)
            q = bb((0, 0, 0), (.105, .105, .05), .02, 6, .0, 1); q.v = q.v + V(x, y - t * c, -.041)
            k = (i + 2 * j) % 3; q.paint(['#D9C49A', '#1E3A5E', '#C9B083'][k]); q.col = q.col * r.uniform(.75, 1.05); ins.append(q)
    add(join(ms), 'Cotto', 'clay', .5, rough=.52, wet=.3, fine=.9, spec=.45)
    add(join(ins), 'Insets', 'glaze', .5, rough=.34)
    g = bb((0, -5.5, -.15), (10., 6.6, .07), .03, 24); g.paint('#3A2A22'); add(g, 'Grout')


# ------------------------------------------------------------------ back wall
def peel_mask(q):
    """> 0 where the plaster has come away from the brick"""
    x, z = q[..., 0], q[..., 1]
    n = fbm(q * V(1., 1.25), .62, 3, 21)
    a = np.exp(-(((x + 8.6) / 1.5) ** 2 + ((z - 2.8) / 1.1) ** 2)) * .75 + np.exp(-(((x + 4.6) / .8) ** 2 + ((z - 5.7) / .6) ** 2)) * .7
    a = a + np.exp(-(((x - 3.55) / .5) ** 2 + ((z - 3.1) / .9) ** 2)) * .62 + np.exp(-(((x - 8.7) / .9) ** 2 + ((z - 4.9) / 1.) ** 2)) * .8
    a = a + np.exp(-(((x - 5.9) / 1.6) ** 2 + ((z - 6.2) / .35) ** 2)) * .4
    return a + .55 * n - .42 + .05 * noise(q, 9, 4)


def wall():
    r = rng_of('green tiles'); bh, bl = .238, .62; ms = []
    for j in range(8):
        z = (j + .5) * bh; x = -9.8 - (j % 2) * bl / 2
        while x < 9.8:
            m = bb((0, 0, 0), (bl / 2 - .013, .07, bh / 2 - .012), .03, 8, .005, int(r.integers(999)))
            m.v = m.v @ rot(r.normal(0, 1.1), 0, r.normal(0, .8)).T + V(x + bl / 2, -.05 + r.normal(0, .007), z)
            base = ['#123B31', '#1B4A3C', '#0F332C', '#26594A', '#163F3A'][int(r.integers(5))]
            m.col = np.clip(lin(base) * r.uniform(.75, 1.25) * (1 + .22 * noise(m.v, 4, j))[:, None], 0, 1); ms.append(m); x += bl
    add(join(ms), 'Wall_tiles', 'glaze', .6, rough=.24, coat=.35)
    add(bb((0, .06, 1.), (9.9, .06, .95), .02, 24).paint('#4A4238'), 'Wall_tile_grout')
    cap = bb((0, -.09, 1.98), (9.9, .1, .075), .04, 70, .006); woodcol(cap, ('#5A3220', '#7A4A2C', '#38190F')); add(cap, 'Wall_rail', 'wood', .5)
    # bricks where the plaster is gone, and round the window
    r = rng_of('old bricks'); bh, bl = .2, .56; ms = []
    for j in range(27):
        z = 2.02 + (j + .5) * bh; x = -9.8 - (j % 2) * bl / 2
        while x < 9.8:
            cx = x + bl / 2; x += bl
            pts = np.array([(cx + a * .3, z + b * .12) for a in (-1, 0, 1) for b in (-1, 0, 1)])
            if peel_mask(pts).max() < -.03 or in_window(cx, z, -.15): continue
            m = bb((cx, .035 + r.normal(0, .009), z), (bl / 2 - .016, .06, bh / 2 - .015), .026, 7, .012, int(r.integers(999)))
            m.col = np.clip(lin(['#8E4630', '#A25A3C', '#74342A', '#B06A48', '#5E2C28'][int(r.integers(5))]) * r.uniform(.75, 1.15) * (1 + .25 * noise(m.v, 6, j))[:, None], 0, 1)
            m.paint('#C9A884', step(.4, .8, noise(m.v, 3.1, 7)) * .35); ms.append(m)
    add(join(ms), 'Old_bricks', 'clay', rough=.9, fine=1.3)
    X, Z = np.meshgrid(np.linspace(-9.9, 9.9, 300), np.linspace(1.9, 7.5, 90), indexing='ij'); f = grid_faces(300, 90)
    cx, cz = X.ravel()[f].mean(1), Z.ravel()[f].mean(1); f = f[~in_window(cx, cz, .05)]
    add(Mesh(np.stack([X, .07 + .006 * noise(np.stack([X, Z], -1), 7, 2), Z], -1).reshape(-1, 3), f, lin('#7A6654') * np.ones((X.size, 3))), 'Mortar', 'clay', rough=.95)
    # hand-trowelled plaster, ochre going to rose, darker up high and by the oven
    nu, nv = 1300, 380; X, Z = np.meshgrid(np.linspace(-9.9, 9.9, nu), np.linspace(1.9, 7.5, nv), indexing='ij'); q = np.stack([X, Z], -1)
    pm = peel_mask(q); d = .03 * fbm(q, 1.3, 3, 3) + .012 * fbm(q * V(1, 2.2), 4.5, 2, 5) + .004 * noise(q, 22, 6)
    lip = step(-.1, -.005, pm); P = np.stack([X, -.055 - d + .1 * lip ** 3, Z], -1)
    f = grid_faces(nu, nv); fm = pm.ravel()[f].mean(1); cx, cz = X.ravel()[f].mean(1), Z.ravel()[f].mean(1); f = f[(fm < 0) & ~in_window(cx, cz, .3)]
    C = ramp(.5 + .42 * fbm(q, .55, 3, 8) + .16 * fbm(q, 3.2, 3, 2) + .06 * noise(q, 12, 9), [(0, '#8A4E2C'), (.32, '#B8763F'), (.62, '#D29A5C'), (1, '#E6BE86')])
    stain = step(.15, .8, fbm(q * V(2.4, .5), 1.1, 3, 14)) * step(3., 6.5, Z) * .4; C = C * (1 - stain[..., None]) + lin('#6A4030') * stain[..., None]
    C = C * (1 - .5 * lip[..., None] ** 2) + lin('#EAD9BC') * (.5 * lip[..., None] ** 2)
    add(Mesh(P.reshape(-1, 3), f, C.reshape(-1, 3)), 'Plaster', 'clay', rough=.93, fine=1.6)


def window():
    r = rng_of('arch bricks'); ms = []
    n = 25
    for i in range(n):          # brick arch
        t = np.pi * (i + .5) / n; a, b = WH + .17, WRISE + .17
        p = V(WC + a * np.cos(t), -.1, WSPRING + b * np.sin(t)); tilt = np.degrees(np.arctan2(np.sin(t) / b, np.cos(t) / a))
        m = bb((0, 0, 0), (.2, .13, .1), .03, 7, .012, i); m.v = m.v @ rot(0, -tilt, 0).T + p; ms.append((m, i))
    for sx, x in ((-1, WX0 - .17), (1, WX1 + .17)):
        for j in range(10):
            z = 2.13 + j * .213; l = .2 if j % 2 else .14; m = bb((x + sx * (l - .17), -.1, z), (l, .13, .093), .03, 7, .012, j + 40); ms.append((m, j + 3 * sx + 50))
    out = []
    for m, i in ms:
        m.col = np.clip(lin(['#9A4E34', '#B0633F', '#803C2C', '#C07850'][i % 4]) * r.uniform(.8, 1.15) * (1 + .22 * noise(m.v, 6, i))[:, None], 0, 1); m.paint('#D8BC94', step(.45, .8, noise(m.v, 4, 7)) * .3); out.append(m)
    add(join(out), 'Window_bricks', 'clay', rough=.88, fine=1.2)

    def outline(g):
        a = WH + g; arc = [(WC + a * np.cos(t), WSPRING + (WRISE + g) * np.sin(t)) for t in np.linspace(np.pi, 0, 40)]
        return [(WC - a, z) for z in np.linspace(WZ0, WSPRING - .1, 8)] + arc + [(WC + a, z) for z in np.linspace(WSPRING - .1, WZ0, 8)]
    m = tube([(x, -.02, z) for x, z in outline(-.035)], [.075] * 56, 10, 2, 1.5, (0, 1, 0)); m.col = np.clip(woody(2, 1.4, ('#4A2A1A', '#6A4028', '#2C150D'))(m.v, None), 0, 1); add(m, 'Window_frame', 'wood', .5)
    top = bb((WC, -.2, WZ0 - .07), (WH + .5, .46, .085), .04, 80, .006, 4); n_ = fbm(top.v, 2.2, 3, 9)
    top.col = ramp(.5 + .5 * n_, [(0, '#B9AEA2'), (.5, '#D8CDBC'), (1, '#EEE4D0')]); top.paint('#6E6A70', step(.07, .0, np.abs(noise(top.v, 1.4, 12))) * .55); add(top, 'Sill', 'clay', .7, rough=.4, wet=.16)
    for x in (WX0 - .1, WC, WX1 + .1):
        f = union(.02, box((x, -.36, WZ0 - .2), (.05, .24, .04), .02), curve([(x, -.55, WZ0 - .2), (x, -.3, WZ0 - .42), (x, -.12, WZ0 - .55)], [.035] * 3, 6), box((x, -.13, WZ0 - .4), (.05, .03, .22), .02))
        solid(f, (x - .12, -.66, WZ0 - .68), (x + .12, -.05, WZ0 - .12), .016, '#1C1A1E', f'Bracket_{x:.1f}', 'metal', .3, .003)
    # the striped awning, outside in the rain
    nu, nv = 260, 30; U, T_ = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing='ij'); x = WC + U * (WH + .02)
    top_ = WSPRING + WRISE * np.sqrt(np.clip(1 - (U * .985) ** 2, 0, 1)) + .06; k = (U + 1) / 2 * 13; scal = np.abs(np.sin(np.pi * k)) ** .6
    bottom = np.minimum(top_ - .16, WSPRING + .46 - .16 * scal); z = top_ + (bottom - top_) * T_; y = .16 + .16 * np.sin(np.pi * T_) - .02 * np.sin(np.pi * k) ** 2 * T_
    m = sheet(np.stack([x, y, z], -1), .03); s = ((m.v[:, 0] - WC + WH) / (2 * WH) * 13).astype(int) % 2
    m.col = np.where(s[:, None] == 0, lin('#8E2018'), lin('#D9C8A4')) * (1 + .1 * noise(m.v, 6, 3))[:, None]; add(m, 'Awning', 'cloth', .5, rough=.6)


# ------------------------------------------------------------------ the brick oven
def oven():
    R = rot(0, 0, OA)
    def local(m): m.v = m.v @ R.T + OC; return m
    def bricks(p, bh=.2, bl=.5):   # how proud of the joints each point is, and a number for each brick
        a = np.where(np.abs(p[..., 0]) > 1.72, p[..., 1], p[..., 0]); row = np.floor(p[..., 2] / bh); g = a / bl + .5 * (row % 2); c = np.floor(g)
        e = np.minimum(np.minimum(g - c, 1 - g + c) * bl, np.minimum(p[..., 2] / bh - row, 1 - p[..., 2] / bh + row) * bh); return e, np.abs(np.sin(row * 12.9898 + c * 78.233) * 43758.5453) % 1
    f0 = cut(box((0, 0, OZ / 2 - .08), (1.82, 1.72, OZ / 2 - .08), .05), union(.0, box((0, -1.6, .3), (.84, .85, .3), .05), both(cyl((0, -2.6, .42), (0, -.75, .42), .84, None, .03), plane((0, 0, .8), (0, 0, 1)), .02)), .03)
    f = lambda p: f0(p) - .028 * step(.0, .035, bricks(p)[0]) - .008 * noise(p, 5, 3)
    m = iso(f, (-2., -1.9, -.03), (2., 1.9, OZ + .05), .03); e, h = bricks(m.v)
    C = ramp(h, [(0, '#5A2A22'), (.3, '#7E3E2C'), (.65, '#9A5538'), (1, '#A8683F')]) * (1 + .25 * noise(m.v, 5, 6))[:, None]; j = step(.028, .008, e)[:, None]; C = C * (1 - j) + lin('#5E5046') * j
    ins = (np.abs(m.v[:, 0]) < .86) & (m.v[:, 1] > -1.66) & (m.v[:, 2] < .86); C[ins] = C[ins] * .35
    m.col = np.clip(C, 0, 1); add(local(m), 'Oven_plinth', 'clay', 0, rough=.88, fine=1.2)
    top = iso(handmade(box((0, -.06, OZ - .02), (1.97, 1.9, .085), .04), .01, 2.4, .004, 9, 2), (-2.1, -2.1, OZ - .16), (2.1, 1.95, OZ + .12), .03)
    top.col = ramp(.5 + .5 * fbm(top.v, 2, 3, 6), [(0, '#6E625A'), (.5, '#94867A'), (1, '#B4A696')]); add(local(top), 'Oven_shelf', 'clay', .4, rough=.6)
    r = rng_of('oven logs'); logs = []
    for i in range(17):
        row = 0 if i < 7 else 1 if i < 13 else 2; k = i - (0, 7, 13)[row]; n = (7, 6, 4)[row]
        x = (k - (n - 1) / 2) * .235 + r.normal(0, .015); z = .13 + row * .205; rr = r.uniform(.095, .118)
        m = iso(handmade(cyl((x, -1.62 - r.uniform(0, .16), z), (x, -.9, z), rr, None, .02), .014, 5, .008, 16, i), (x - .2, -1.9, z - .2), (x + .2, -.8, z + .2), .02); end = step(-.92, -.98, m.normals()[:, 1]); rad = np.hypot(m.v[:, 0] - x, m.v[:, 2] - z)
        m.col = ramp(.5 + .5 * noise(m.v * V(6, 1, 6), 2., i), [(0, '#3E2418'), (1, '#7A5236')]); m.col = m.col * (1 - end[:, None]) + ramp(.5 + .5 * np.sin(rad * 110), [(0, '#B07A44'), (1, '#D9A668')]) * end[:, None]; logs.append(m)
    add(local(join(logs)), 'Firewood', 'wood')
    # the dome: old plaster, thin near the mouth so the brick shows
    z0 = OZ + .06; o = V(0, .08, z0)
    dome = union(.12, ell(o + V(0, .02, .02), (1.68, 1.62, 1.86)), cyl(o + V(0, 0, -.02), o + V(0, 0, .24), 1.74, None, .06))
    def arch(w, h): return lambda p: np.where(p[..., 2] - z0 > h - w, np.hypot(p[..., 0], p[..., 2] - z0 - h + w) - w, np.maximum(np.abs(p[..., 0]) - w, -(p[..., 2] - z0) - .3))
    neck = both(arch(1.1, 1.42), lambda p: np.maximum(p[..., 1], -1.7 - p[..., 1]), .02); body = both(union(.14, dome, neck), plane((0, 0, z0), (0, 0, -1)), .02)
    cav = lambda p: np.maximum(np.minimum(np.maximum(arch(.86, 1.16)(p), p[..., 1] - .1), ell(o + V(0, 0, .1), (1.34, 1.32, 1.25))(p)), z0 + .03 - p[..., 2])
    def shown(p):   # where brick shows through
        q = p - o; return 1.05 * np.exp(-((p[..., 1] + 1.55) / .33) ** 2) + .9 * np.exp(-((q[..., 0] - 1.25) / .5) ** 2 - ((q[..., 2] - .3) / .4) ** 2) + .75 * np.exp(-((q[..., 0] + .5) / .6) ** 2 - ((q[..., 2] - 1.5) / .3) ** 2) + .55 * fbm(p, 1.2, 3, 5) - .5
    def rows(p):
        q = p - o; tall = .19; th = np.arctan2(q[..., 2], np.hypot(q[..., 0], q[..., 1])) * 1.7; row = np.floor(th / tall); rad = np.hypot(q[..., 0], q[..., 1]); cols = np.maximum(np.round(2 * np.pi * np.maximum(rad, .2) / .42), 6); g = np.arctan2(q[..., 1], q[..., 0]) / (2 * np.pi) * cols + .5 * (row % 2); c = np.floor(g)
        e = np.minimum(np.minimum(g - c, 1 - g + c) * .42, np.minimum(th / tall - row, 1 - th / tall + row) * tall); return e, np.abs(np.sin(row * 12.9898 + c * 78.233) * 43758.5453) % 1
    def skin(p):
        s = step(-.06, .04, shown(p)); e, _ = rows(p); return body(p) - .035 * (1 - s) - .022 * s * step(0, .035, e) - .02 * noise(p, 1.7, 2) - .007 * noise(p, 6, 9)
    dm = iso(cut(skin, cav, .04), (-2., -1.9, z0 - .05), (2., 1.95, z0 + 2.05), .025); v = dm.v
    s = step(-.05, .02, shown(v))[:, None]; e, h = rows(v); B = ramp(h, [(0, '#6A3024'), (.4, '#944A32'), (1, '#B4693F')]) * (1 + .2 * noise(v, 5, 2))[:, None]; j = step(.028, .008, e)[:, None]; B = B * (1 - j) + lin('#8A7662') * j
    P_ = ramp(.5 + .4 * fbm(v, 1.1, 3, 7) + .1 * noise(v, 9, 1), [(0, '#A47C58'), (.5, '#CDA880'), (1, '#E6CCA4')]); C = P_ * (1 - s) + B * s
    soot = np.exp(-((v[:, 0]) / .75) ** 2) * step(1.35, 1.6, v[:, 2] - z0 + .35) * step(-.2, -1.4, v[:, 1]) * .8; C = C * (1 - soot[:, None]) + lin('#1E1512') * soot[:, None]
    inside = step(.05, .03, cav(v))[:, None]; C = C * (1 - inside) + lin('#3A2018') * (.7 + .5 * noise(v, 4, 3))[:, None] * inside
    dm.col = np.clip(C, 0, 1); add(local(dm), 'Oven_dome', 'clay', 0, rough=.88, fine=1.4)
    br = []
    for i in range(17):
        a = np.pi * (i + .5) / 17; rr = 1.05; m = bb((0, 0, 0), (.2, .19, .088), .028, 7, .014, i); m.v = m.v @ rot(0, -np.degrees(a), 0).T + o + V(rr * np.cos(a), -1.8, .28 + rr * np.sin(a))
        m.col = np.clip(lin(['#8E4630', '#A85C3C', '#76362A', '#BA7448'][i % 4]) * (1 + .25 * noise(m.v, 5, i))[:, None], 0, 1); m.paint('#1A1210', step(.2, -.35, np.hypot(m.v[:, 0] - o[0], m.v[:, 2] - o[2] - .28) - 1.0) * .6); br.append(m)
    for sx in (-1, 1): m = bb(o + V(sx * 1.05, -1.8, .13), (.2, .195, .13), .03, 7, .012, 3); m.paint('#8E4A32'); br.append(m)
    add(local(join(br)), 'Arch_bricks', 'clay', rough=.86, fine=1.2)
    fl = bb(o + V(0, -.75, .01), (.84, 1.2, .035), .02, 16, .005); fl.col = ramp(.5 + .5 * noise(fl.v, 3, 2), [(0, '#4A3228'), (1, '#8A6248')]); add(local(fl), 'Oven_floor')
    rf = rng_of('world fire')
    char = []
    for i, (x, y, a, l) in enumerate(((.42, -.62, 20, .42), (.1, -.42, -14, .46), (.5, -.95, 64, .36), (-.38, -.35, 30, .36))):
        m = iso(handmade(cyl((-l, 0, 0), (l, 0, 0), .1, .085, .03), .02, 6, .01, 18, i), (-l - .1, -.16, -.16), (l + .1, .16, .16), .018); m.col = ramp(.5 + .5 * noise(m.v, 7, i), [(0, '#120C0A'), (.75, '#2C1C16'), (1, '#6A3A22')]); char.append(m.xf(o + V(x, y, .13 + .1 * (i == 1)), rot(0, 8, a)))
    add(local(join(char)), 'Burning_logs', 'wood')
    emb = join([bb(o + V(rf.uniform(-.55, .72), -1.0 + .85 * rf.random(), .055), (.045, .045, .03), .025, 5, .012, i).paint(['#FF5A14', '#A82C0C', '#FF9A30', '#5A160A'][i % 4]) for i in range(70)])
    shine(local(emb), 'embers', 2.2, 'fire')
    top_ = o + V(0, .15, 1.8); pipe = union(.02, cyl(top_ + V(0, 0, -.1), top_ + V(0, 0, 3.8), .29, .29, .02), cyl(top_ + V(0, 0, -.1), top_ + V(0, 0, .24), .5, .36, .05), *[cyl(top_ + V(0, 0, z), top_ + V(0, 0, z + .1), .33, .33, .03) for z in (1.0, 2.2)])
    m = iso(handmade(pipe, .01, 3, .003, 9, 1), top_ + V(-.6, -.6, -.2), top_ + V(.6, .6, 3.9), .03); m.col = ramp(.5 + .45 * fbm(m.v, 1.6, 3, 4), [(0, '#5A2C1C'), (.5, '#A85C34'), (.85, '#C98250'), (1, '#4E7A68')]); add(local(m), 'Chimney', 'metal', .5)
    MARKS['mouth'] = [float(x) for x in OC + R @ (o + V(0, -1.78, .5))]; MARKS['ovenfloor'] = [float(x) for x in OC + R @ (o + V(0, -1.3, .1))]
    MARKS['hearth'] = [float(x) for x in OC + R @ (o + V(.3, -.6, .1))]


# ------------------------------------------------------------------ things that hang and stand
def pan(R_=.36, depth=.12, handle=.75, col=('#7A3A20', '#C47444', '#E09A62')):
    f = cut(cyl((0, 0, 0), (0, -depth, 0), R_ * .9, R_, .03), cyl((0, -.03, 0), (0, -depth - .2, 0), R_ * .84, R_ * .95, .02), .01); h = union(.02, curve([(0, -depth * .6, R_ * .94), (0, -depth * .5, R_ + handle * .5), (0, -.02, R_ + handle)], [.035, .026, .03], 6), torus((0, -.02, R_ + handle + .05), .05, .014, rot(90, 0, 0)))
    return [S('Pan', f, (-R_ - .1, -depth - .1, -R_ - .1), (R_ + .1, .06, R_ + .1), .014, lambda v, n: ramp(.5 + .45 * fbm(v, 3, 3, 4), [(0, col[0]), (.5, col[1]), (1, col[2])]), 'metal', .7), S('Pan_handle', h, (-.12, -depth - .05, R_ * .7), (.12, .1, R_ + handle + .15), .012, '#1C1A1E', 'metal', .3)]


def salami(L=.95, r=.15):
    f = lambda p: ell((0, 0, -L / 2), (r, r, L / 2 + .06))(p) + .012 * np.cos(p[..., 2] * 34) * (np.hypot(p[..., 0], p[..., 1]) > .02)
    tie = tube([(0, 0, .06), (0, 0, .4)], [.012, .012], 6, 3).paint('#C9A878')
    return [S('Salami', f, (-r - .08, -r - .08, -L - .1), (r + .08, r + .08, .1), .014, lambda v, n: mix_(ramp(.5 + .5 * noise(v, 5, 3), [(0, '#4E1C18'), (1, '#8A3A2A')]), '#D9C4B0', step(.1, .7, noise(v, 9, 5)) * .5), 'clay', .3), ('Tie', tie, 'cloth', {})]


def chillies(n=34, L=1.3):
    r = rng_of('chillies'); ms = [tube([(0, 0, .3), (.01, 0, -L)], [.02, .015], 6, 5).paint('#A88C5A')]
    for i in range(n):
        z = -.05 - L * i / n; a = r.uniform(0, 6.28); d = V(np.cos(a), -abs(np.sin(a)) * .8, 0); l = r.uniform(.24, .34); m = tube([d * .03 + V(0, 0, z), d * .13 + V(0, 0, z - l * .4), d * .12 + V(0, 0, z - l)], [.03, .042, .008], 8, 6)
        m.paint(['#A81E14', '#C93220', '#7E1410'][i % 3]); m.gloss[:] = .7; ms.append(m)
    return [('Chillies', join(ms), 'glaze', {})]


def herbs(seed=1, col=('#3E5A34', '#6A8450', '#2A3E26')):
    r = rng_of('herbs', seed); ms = []; st = []
    for i in range(9):
        a = r.uniform(0, 6.28); sp = r.uniform(.05, .24); tip = V(sp * np.cos(a), -abs(sp * np.sin(a)), -r.uniform(.6, .85)); st.append(tube([(0, 0, .1), tip * .4, tip], [.012, .01, .005], 6, 4).paint('#6E6A40'))
        for k in range(7):
            c = tip * (.35 + .65 * k / 6); R = rot(r.uniform(60, 120), r.uniform(-40, 40), r.uniform(0, 360)); ms.append(T.leaf(r, .17, .085, cols=col, curl=1.).xf(c, R))
    st.append(tube([(0, 0, .1), (0, 0, .35)], [.02, .012], 6, 3).paint('#C9A878')); return [('Herb_leaves', join(ms), 'leaf', {}), ('Herb_stems', join(st), 'wood', {})]


def dressing():
    # a beam across the top, with everything that likes to dry in the warm
    bm = bb((0, -.4, 5.98), (9.9, .26, .2), .05, 120, .02, 3); bm.v[:, 2] += .02 * noise(bm.v * V(1, 3, 3), 1.6, 2); woodcol(bm, ('#4A2A18', '#6E4428', '#26120A'), 0, .8); add(bm, 'Beam', 'wood', .3, fine=1.2)
    for i, (x, parts, z, rz, sc) in enumerate(((-9.0, pan(.42), 4.35, 0, 1.), (-8.05, garlic_braid(), 5.62, 0, .95), (-7.32, pan(.3, .1, .6), 4.62, 0, 1.), (-4.98, chillies(), 5.5, 0, 1.), (-4.52, herbs(2), 5.5, 0, 1.05),
                                               (3.5, salami(), 5.35, 0, 1.), (3.82, salami(.75, .13), 5.35, 0, 1.), (8.55, herbs(5, ('#5A5A34', '#8A8450', '#3E3E26')), 5.5, 0, 1.2), (9.1, pan(.36), 4.45, 0, 1.))):
        put(parts, f'Hang_{i}', (x, -.72 if parts[0][0] != 'Pan' else -.66, z), rz, sc)
    # the shelf
    m = bb((5.75, -.34, 2.42), (2.2, .34, .055), .025, 50, .006); woodcol(m, ('#5A3420', '#7E5030', '#331A0E')); add(m, 'Shelf', 'wood', .4)
    for x in (3.8, 7.7):
        f = union(.02, box((x, -.06, 2.18), (.04, .05, .22), .015), curve([(x, -.08, 2.0), (x, -.3, 2.17), (x, -.52, 2.35)], [.03] * 3, 6)); solid(f, (x - .1, -.62, 1.9), (x + .1, .02, 2.42), .016, '#1C1A1E', f'Shelf_arm_{x}', 'metal', .2, .002)
    z = 2.475
    with group('radio'): put(radio(), 'Radio', (4.25, -.36, z), 0, .95)
    for i, (x, f, sc) in enumerate(((5.12, lambda: demijohn('#1E4034'), .72), (5.62, lambda: wine_bottle('#23101C', '#7A1E24'), .64), (5.95, lambda: wine_bottle('#1E3A28', '#B8862E'), .7), (6.27, lambda: wine_bottle('#23101C', '#5A2030'), .62))): put(f(), f'Shelf_bottle_{i}', (x, -.34, z), 30 * i, sc)
    put(tomato_tin(), 'Tin_a', (6.72, -.34, z), 20, .68); put(tomato_tin(), 'Tin_b', (7.06, -.38, z), -15, .68); put(basil(), 'Basil_shelf', (7.55, -.36, z), 0, .56)
    # sacks, tomatoes, and what the rain brought in
    put(flour_sack(), 'Sack_a', (4.3, -.72, 0), 8, 1.35); put(flour_sack(), 'Sack_b', (5.35, -.6, 0), -20, 1.15)
    bx, by = 6.9, -.95; ps = [bb((bx + sx * .72, by, .45), (.05, .6, .42), .02, 8) for sx in (-1, 1)] + [bb((bx, by + sy * .58, zz), (.72, .045, .12), .02, 12, .006) for sy in (-1, 1) for zz in (.2, .52, .8)] + [bb((bx, by, .08), (.7, .56, .04), .02, 6)]
    m = join(ps); woodcol(m, ('#7A5030', '#A0703F', '#4A2C18')); add(m, 'Crate', 'wood'); r = rng_of('crate')
    for i in range(16):
        o, st = whole_tomato(float(r.uniform(.2, .25)), i); add(join(o + [st]).xf((bx + r.uniform(-.5, .5), by + r.uniform(-.36, .36), .72 + r.uniform(0, .16)), rot(0, 0, r.uniform(0, 360))), f'Crate_tomato_{i}', 'glaze', rough=.36)
    um = curve([(0, 0, .12), (0, 0, .5), (0, 0, 1.25), (0, 0, 1.6)], [.02, .115, .075, .02], 8); a_ = lambda p: np.arctan2(p[..., 1], p[..., 0])
    ub = lambda p: um(p) + .018 * np.cos(a_(p) * 8 + p[..., 2] * 3); parts = [S('Umbrella', ub, (-.25, -.25, 0), (.25, .25, 1.7), .015, '#7E1C1E', 'cloth', .6), ('Umbrella_stick', join([tube([(0, 0, 0), (0, 0, .2)], [.012, .016], 7, 3), tube([(0, 0, 1.55), (0, 0, 1.85), (.03, 0, 1.97), (.12, 0, 2.0), (.18, 0, 1.92)], [.022] * 5, 9, 6)]).paint('#4A2A18'), 'wood', {})]
    put(parts, 'Umbrella', (8.35, -.62, 0), 0, 1.05, rot(-9, 7, 30)); pud = bb((8.4, -.95, .004), (.42, .26, .006), .005, 20); pud.v[:, 0] += .06 * np.sin(pud.v[:, 1] * 14); pud.paint('#20242E'); add(pud, 'Puddle', 'glaze', 1., rough=.06, wet=.04, coat=1.)
    W.frames(); W.clock(-3.45, 4.55); W.chalkboard(-4.22, -2.68, 2.44, 3.64)
    with group('bell'): put(bell(), 'Bell', (-1.85, -.3, WZ0 + .015), 0, 1.2)
    with group('ledger'): put(adding_machine(), 'Till', (2.75, -.2, WZ0 + .015), -14, .66)
    MARKS['handover'] = (WC - .2, -.3, WZ0 + .02)
    # an enamel lamp by the window, and warm bulbs strung under the beam
    for i, (x, y, z) in enumerate(((3.62, -2.4, 6.35),)):
        sh = cut(both(ell((x, y, z), (.5, .5, .42)), plane((x, y, z), (0, 0, -1)), .03), ell((x, y, z - .03), (.46, .46, .39)), .012); m = iso(union(.02, sh, cyl((x, y, z + .36), (x, y, z + .52), .1, .08, .02)), (x - .65, y - .65, z - .1), (x + .65, y + .65, z + .65), .02); m.paint('#123B31'); m.paint('#EADFC4', step(.0, -.01, np.linalg.norm((m.v - V(x, y, z - .03)) / V(.475, .475, .405), axis=1) - 1) * (m.v[:, 2] < z + .37)); add(m, f'Lamp_{i}', 'glaze', .6)
        add(tube([(x, y, z + .5), (x, y, z + 2.4)], [.02] * 2, 8, 4).paint('#1C1A1E'), f'Lamp_cord_{i}'); shine(iso(ell((x, y, z - .04), (.15, .15, .15)), (x - .2, y - .2, z - .24), (x + .2, y + .2, z + .16), .02).paint('#FFC878'), f'bulb_{i}', 12.); lamp(f'Pendant_{i}', (x, y, z - .3), 170, '#FFC078', .14)
    pts = []
    for k in range(10):
        a, b = -9.5 + 1.9 * k, -9.5 + 1.9 * (k + 1)
        for t in np.linspace(0, 1, 8)[:-1]: pts.append((a + (b - a) * t, -.74, 5.84 - 1.0 * t * (1 - t)))
    add(tube(pts, [.011] * len(pts), 6, 2).paint('#1A1412'), 'Festoon_wire')
    for i, p in enumerate(pts[1::3]): shine(iso(ell(V(*p) + V(0, 0, -.1), (.055, .055, .075)), V(*p) + V(-.1, -.1, -.2), V(*p) + V(.1, .1, .02), .016).paint('#FFB45A'), f'fest_{i}', 9.); (lamp(f'fl_{i}', V(*p) + V(0, -.14, -.14), 2.6, '#FFA850', .06) if i % 2 == 0 else None)


def restyle_frames():
    """the frames go from toy colours to old wood and gilt"""
    for i in range(6):
        o = bpy.data.objects[f'Frame_{i}']; me = o.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); v = co.reshape(-1, 3)
        pal = [('#8A6428', '#C49A48', '#4E3414'), ('#4A2818', '#6E4428', '#26120A'), ('#6A2A20', '#8E4030', '#3A140E'), ('#1E3A34', '#2E5A4C', '#10221E'), ('#8A6428', '#C49A48', '#4E3414'), ('#4A2818', '#6E4428', '#26120A')][i]
        c = np.clip(woody(0, 1.2, pal)(v, None), 0, 1); me.color_attributes['Col'].data.foreach_set('color', np.concatenate([c, np.full((n, 1), .5)], 1).astype(np.float32).ravel())
    for name, pal in (('Board_frame', ('#4A2818', '#6E4428', '#26120A')), ('Clock_case', ('#6A3A1E', '#94602F', '#3A1C0E'))):
        me = bpy.data.objects[name].data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); c = np.clip(woody(0, 1.2, pal)(co.reshape(-1, 3), None), 0, 1); me.color_attributes['Col'].data.foreach_set('color', np.concatenate([c, np.full((n, 1), .5)], 1).astype(np.float32).ravel())


# ------------------------------------------------------------------ the bench
def bench():
    cx, cy = (BX0 + BX1) / 2, (BY0 + BY1) / 2; hx, hy = (BX1 - BX0) / 2, (BY1 - BY0) / 2; WAL = ('#4E2C1A', '#74482A', '#28130A')
    body = bb((cx, cy, (BH - .14) / 2), (hx - .1, hy - .1, (BH - .14) / 2), .04, 60, .006, 3); woodcol(body, WAL); add(body, 'Bench_body', 'wood', .4)
    n = 6; w = (BX1 - BX0 - .3) / n; pn = []
    for i in range(n):
        x = BX0 + .15 + w * (i + .5)
        if i in (2, 3): continue
        k = bb((x, BY0 + .09, .39), (w / 2 - .07, .035, .27), .02, 14, .004, i); woodcol(k, ('#5E3820', '#855432', '#331A0E'), 0, 1. + .1 * i); pn.append(k); q = bb((x, BY0 + .05, .39), (w / 2 - .2, .03, .15), .02, 10, .003, i); woodcol(q, ('#5E3820', '#855432', '#331A0E')); pn.append(q)
        h = tube([(x - .13, BY0 - .0, .6), (x + .13, BY0 - .0, .6)], [.026, .026], 10, 6).paint('#B88434'); add(h, f'Handle_{i}', 'metal', .6)
    add(join(pn), 'Bench_panels', 'wood', .45)
    xa, xb = BX0 + .15 + 2 * w, BX0 + .15 + 4 * w; add(bb(((xa + xb) / 2, BY0 + .1, .38), ((xb - xa) / 2 - .05, .03, .29), .02, 14).paint('#120A08'), 'Bench_nook'); r = rng_of('boxes')
    for j, bx in enumerate((xa + .66, xb - .66)):
        for i in range(3 - j):
            z = .1 + i * .18; m = bb((0, 0, 0), (.52, .14, .085), .02, 10, .003, i); m.v = m.v @ rot(0, 0, float(r.uniform(-4, 4))).T + V(bx + r.uniform(-.05, .05), BY0 + .06, z + .02); two_tone(m, '#A87C4C', .1); m.paint('#7E1C18', (np.abs(m.v[:, 2] - z - .02) < .022) * 1.); add(m, f'Box_{j}_{i}', 'cloth')
    top = bb((cx, cy, BH - .07), (hx + .12, hy + .1, .075), .035, 130, .005, 6); n_ = fbm(top.v, 1.5, 3, 9)
    top.col = ramp(.5 + .5 * n_, [(0, '#B4A898'), (.5, '#D6CABA'), (1, '#EADFCC')]); top.paint('#6A625E', step(.055, .0, np.abs(noise(top.v * V(1, 1.8, 1), 1.0, 12))) * .5)
    fl = step(.05, .7, fbm(top.v, 2.6, 3, 4)) * np.exp(-((top.v[:, 0] - .1) / 1.2) ** 2) * (top.v[:, 2] > BH - .02); top.paint('#FBF3E4', fl * .75); add(top, 'Bench_top', 'clay', .6, rough=.42, wet=.18)
    z = BH + .01
    with group('dough_lab'):
        sp = scales()
        put(sp, 'Scales', (-3.05, -5.18, z), 10, .72)
        tray = bb((-1.85, -5.2, z + .025), (.6, .46, .028), .02, 16); woodcol(tray, ('#8A5C34', '#B07E4C', '#5E3A1E')); add(tray, 'Dough_tray', 'wood')
        for i, (x, y, q) in enumerate(((-2.12, -5.05, .22), (-1.62, -5.1, .21), (-1.9, -5.42, .22))): put([dough_ball(q, i + 3)], f'Ball_{i}', (x, y, z + .05))
        put(flour_sack(), 'Bench_flour', (-3.72, -5.0, z), 25, .58)
    with group('pizza_maker'):
        put(tomato_tin(), 'Bench_tin', (1.55, -4.95, z), 25, .6); put(oil_bottle(), 'Bench_oil', (1.2, -4.9, z), 0, .72); r = rng_of('wbowls')
        for i, (x, y, c, k, n2, sc) in enumerate(((2.02, -5.33, '#B8782E', 'tomato_half', 6, .85), (2.72, -5.08, '#8E2E22', 'basil_small', 9, .78), (2.95, -5.5, '#1E5A50', 'olive', 12, 1.), (3.5, -5.18, '#54345E', 'mushroom_cap', 6, .8))):
            R_ = .34; bowl = cut(both(ell((0, 0, .34), (R_, R_, .34)), plane((0, 0, .29), (0, 0, 1)), .02), ell((0, 0, .37), (R_ - .05, R_ - .05, .31)), .015); m = iso(handmade(bowl, .006, 4), (-.42, -.42, -.03), (.42, .42, .37), .016); two_tone(m, c); m.gloss[:] = .5; add(m.xf((x, y, z)), f'WBowl_{i}', 'glaze'); fill = []
            for j in range(n2): a, q = r.uniform(0, 6.28), .2 * np.sqrt(r.random()); fill.append(getattr(T, k)(r).xf((x + q * np.cos(a), y + q * np.sin(a), z + .19 + .07 * r.random() + .05 * (1 - q / .2)), rot(r.uniform(-25, 25), r.uniform(-25, 25), r.uniform(0, 360)), sc * 1.2))
            add(join(fill), f'WFill_{i}', 'veg')
        moz = join([iso(handmade(ell((0, 0, 0), (.17, .17, .14)), .006, 6, .002, 14, i), (-.22, -.22, -.2), (.22, .22, .2), .012).paint('#F0E8D6').xf((3.72 + dx, -5.55 + dy, z + .13)) for i, (dx, dy) in enumerate(((0, 0), (-.3, .1)))]); add(moz, 'Mozzarella', 'cheese', .7)
    MARKS['bench'] = dict(pizza=(.05, -5.2, BH + .012), top=BH, front=BY0, back=BY1, x0=BX0, x1=BX1)


def front():
    W.table()
    for i in (0, 1):
        me = bpy.data.objects[f'Chair_{i}'].data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); c = np.clip(woody(2, 1.2, ('#54301C', '#7A4C2C', '#2E160C'))(co.reshape(-1, 3), None), 0, 1); me.color_attributes['Col'].data.foreach_set('color', np.concatenate([c, np.full((n, 1), .6)], 1).astype(np.float32).ravel())
    for o in bpy.data.objects:
        if o.type == 'MESH' and 'Flame' in o.name: lg(o, 'lamps')
    put(rubber_plant(), 'Olive_pot', (-7.35, -7.6, 0), 0, 1.3); put(rubber_plant(), 'Corner_pot', (8.45, -3.6, 0), 40, 1.15)
    cush = union(.1, ell((0, 0, .1), (.72, .55, .13))); m = iso(handmade(cush, .012, 3), (-.85, -.68, -.03), (.85, .68, .3), .022); m.col = np.where(((m.v[:, 0] + .5 * m.v[:, 1]) * 4.2 % 1 < .5)[:, None], lin('#7E2A22'), lin('#C9A878')); add(m.xf((-6.35, -5.35, 0)), 'Cushion', 'cloth', 0); MARKS['cat'] = (-6.35, -5.35, .2)
    # a worn wool kilim
    rug = bb((.2, -7.9, .014), (2.5, .95, .018), .014, 150, .006, 9); u, k = rug.v[:, 0] - .2, (rug.v[:, 1] + 7.9) / .95; dia = np.abs((u / .62) % 1 - .5) * 2 + np.abs(k) / .62; tri = np.abs((u / .25) % 1 - .5) * 2
    band = np.select([np.abs(k) > .9, (np.abs(k) > .74) & (tri > (np.abs(k) - .74) / .16), np.abs(k) > .74, np.abs(k) > .68, dia < .34, dia < .62, dia < .84], [0, 1, 2, 3, 3, 4, 2], 5); rug.col = np.stack([lin(c) for c in ('#3A1412', '#C99A54', '#6E1E1A', '#D6BE94', '#1E3A4A', '#8A2A20')])[band] * (1 + .22 * noise(rug.v * V(1, 7, 1), 5, 2) + .15 * fbm(rug.v, 1.4, 2, 6))[:, None]
    add(rug, 'Rug', 'cloth', 0., fine=2.2)
    fr = [tube([(.2 + sx * 2.48, -8.8 + i * .078, .016), (.2 + sx * 2.7, -8.8 + i * .078 + .02 * np.sin(i * 2.3), .012)], [.016, .011], 6, 3).paint('#C9B08A') for sx in (-1, 1) for i in range(24)]; add(join(fr), 'Fringe', 'cloth')


# ------------------------------------------------------------------ outside: a lane in the rain
def street():
    before = set(bpy.data.objects); r = rng_of('lane')
    X, Z = np.meshgrid(np.linspace(-6, 6.5, 60), np.linspace(-1, 10, 60), indexing='ij'); f = grid_faces(60, 60)
    C = ramp((Z - 1.8) / 4.2, [(0, '#8C86A0'), (.3, '#6A7CA8'), (.65, '#40588E'), (1, '#24386A')]) * (1 + .22 * fbm(np.stack([X, Z], -1) * V(.6, 1.6), .8, 3, 5))[..., None]
    shine(Mesh(np.stack([X, 7.4 + 0 * X, Z], -1).reshape(-1, 3), f, C.reshape(-1, 3)), 'sky', .8, 'window')
    far = lambda m, n, c: (m.paint(c), shine(m, n, .55, 'window'))
    far(join([bb((1.02, 6.6, 3.2), (.15, .2, 1.1), .02, 8), bb((1.02, 6.6, 4.3), (.19, .24, .035), .02, 6), *[bb((1.02 + a * .12, 6.6, 4.47), (.035, .1, .16), .01, 5) for a in (-1, 0, 1)], bb((1.02, 6.6, 4.64), (.19, .24, .035), .02, 6), cyl_m((1.02, 6.6, 4.66), (1.02, 6.6, 5.02), .17, .01)]), 'campanile', '#2C3A62')
    far(join([cyl_m((x, 6.5, 2.4), (x, 6.5, h), .01 + w, .01, True) for x, h, w in ((.62, 3.75, .1), (.76, 3.5, .09), (1.42, 3.85, .11), (1.62, 3.55, .09))]), 'cypress', '#1C2A48')
    def wash(m, col, amt=.12): two_tone(m, col, amt); m.col = m.col * (.78 + .22 * step(2.4, 4.2, m.v[:, 2]))[:, None] * (1 - .35 * step(.2, .8, fbm(m.v * V(2, 1, .5), 1.3, 2, 3)))[:, None]; return m
    def opening(x, y, z, w, h, lit, shut='#24483C', arch_=False):
        add(bb((x, y - .02, z), (w + .05, .04, h + .05), .02, 6).paint('#8A7A64'), f'Wf_{x:.2f}_{z:.2f}')
        g = bb((x, y - .07, z), (w, .02, h), .01, 8)
        if lit: g.col = ramp((g.v[:, 2] - z + h) / (2 * h) + .15 * noise(g.v, 6, 3), [(0, '#FF9A3C'), (1, '#FFD084')]); shine(g, f'win_{x:.2f}_{z:.2f}', 2.6, 'window'); add(join([bb((x, y - .1, z), (.012, .012, h), .008, 4), bb((x, y - .1, z + h * .2), (w, .012, .012), .008, 4)]).paint('#3A2A20'), f'Mull_{x:.2f}_{z:.2f}')
        else: add(g.paint('#1A2438'), f'Wg_{x:.2f}_{z:.2f}', 'glaze', .9, rough=.15)
        for sx in (-1, 1):
            m = bb((x + sx * (w * 1.55 + .03), y - .05, z), (w * .52, .025, h + .03), .015, 8); m.paint(shut); m.col = m.col * (.8 + .35 * (np.sin(m.v[:, 2] * 95) > 0))[:, None]; add(m, f'Shut_{x:.2f}_{z:.2f}_{sx}', 'wood')
    # houses at the end of the lane, then two close ones that frame the view
    for i, (x, w, top, col) in enumerate(((-1.2, .6, 4.7, '#C07A4C'), (-.12, .5, 4.1, '#D09C5C'), (2.35, .62, 4.5, '#B06A56'))):
        add(wash(bb((x, 5.4, (top + 1.8) / 2), (w, .2, (top - 1.8) / 2), .03, 26, .01, i), col), f'House_{i}', rough=.9)
        rf = bb((x, 5.3, top + .07), (w + .1, .32, .09), .06, 24, .01, i + 9); rf.paint('#5A2A22'); rf.col = rf.col * (.75 + .4 * (np.sin(rf.v[:, 0] * 48) > 0))[:, None]; add(rf, f'Roof_{i}')
        for kz in range(2):
            for kx in (-.25, .25): opening(x + kx, 5.18, 3.35 + kz * .62, .085, .15, r.random() < .55, ['#24483C', '#4A3224', '#2A3E58'][i])
    add(wash(bb((-2.75, 3.9, 4.2), (1.0, .2, 2.6), .03, 40, .012, 4), '#D08C48'), 'Near_left', rough=.9); add(wash(bb((3.45, 3.9, 4.2), (1.0, .2, 2.6), .03, 40, .012, 5), '#B8604A'), 'Near_right', rough=.9)
    opening(-2.02, 3.68, 4.3, .13, .27, True); opening(2.78, 3.68, 4.35, .13, .27, False, '#3A2A20')
    dr = bb((2.86, 3.66, 2.95), (.26, .03, .5), .02, 10); dr.col = ramp((dr.v[:, 2] - 2.4) / 1., [(0, '#FF8A30'), (1, '#FFC878')]); shine(dr, 'doorway', 2.2, 'window'); add(iso(both(torus((2.86, 3.62, 3.42), .31, .055, rot(90, 0, 0)), plane((0, 0, 3.4), (0, 0, -1)), .01), (2.4, 3.5, 3.3), (3.3, 3.75, 3.85), .02).paint('#8A7A64'), 'Door_arch')
    for x, z in ((-2.02, 3.93), (2.78, 3.98)):
        add(bb((x, 3.56, z), (.24, .09, .055), .02, 8).paint('#7A3E28'), f'Flowerbox_{x}'); add(join([iso(ball((x + dx, 3.5, z + .1 + dz), .055), V(x + dx, 3.5, z + .1 + dz) - .09, V(x + dx, 3.5, z + .1 + dz) + .09, .02).paint(c) for dx, dz, c in ((-.17, 0, '#A82A2E'), (-.08, .04, '#2E5A34'), (.02, .01, '#C2383C'), (.11, .05, '#2E5A34'), (.19, 0, '#A82A2E'))]), f'Geranium_{x}', 'leaf')
    # wall lantern
    lx, lz = -1.5, 4.05
    iron(join([tube([(-1.78, 3.6, lz + .1), (-1.62, 3.45, lz + .36), (lx, 3.4, lz + .3)], [.02] * 3, 8, 6), cyl_m((lx, 3.4, lz + .14), (lx, 3.4, lz + .3), .14, .02), cyl_m((lx, 3.4, lz - .2), (lx, 3.4, lz - .14), .07, .09)] + [tube([(lx + .11 * sx, 3.4 + .06 * sy, lz + .14), (lx + .07 * sx, 3.4 + .05 * sy, lz - .15)], [.01, .01], 6, 3) for sx in (-1, 1) for sy in (-1, 1)]), 'Lantern_iron')
    shine(iso(ell((lx, 3.4, lz), (.075, .075, .12)), (lx - .12, 3.25, lz - .18), (lx + .12, 3.55, lz + .18), .014).paint('#FFC060'), 'lantern', 16., 'window'); MARKS['lantern'] = (lx, lz)
    # little lights across the lane
    q = np.linspace(0, 1, 17); wr = [(-1.8 + 4.5 * t, 4.3, 4.72 - .9 * t * (1 - t) * 1.4 + .1 * t) for t in q]; add(tube(wr, [.008] * 17, 5, 2).paint('#101420'), 'Lane_wire')
    for i, p in enumerate(wr[1:-1]): shine(iso(ball((p[0], 4.3, p[2] - .05), .034), V(p[0], 4.3, p[2] - .05) - .06, V(p[0], 4.3, p[2] - .05) + .06, .014).paint('#FFB45A'), f'lane_{i}', 10., 'window')
    # wet cobbles, with the lights lying in them
    cob = []
    for j in range(11):
        z = 1.72 + j * .088 * (1 - .02 * j); s = .15 - .007 * j; x = -3.6 - (j % 2) * s
        while x < 4.2: m = bb((x, 4.9 + .0 * j, z), (s * .47, .035, .04), .028, 5, .004, int(r.integers(99))); m.paint(['#4A5478', '#5C6890', '#3E4868'][int(r.integers(3))]); cob.append(m); x += s
    add(join(cob), 'Cobbles', 'glaze', .8, rough=.16, coat=.8)
    streak = []
    for x, w, a, c in ((-1.5, .1, 1.1, '#FFB050'), (-2.02, .12, .5, '#FF9A3C'), (2.86, .24, .9, '#FF8A30'), (.2, .08, .4, '#FFA850'), (1.0, .07, .3, '#FFA850'), (-.9, .08, .35, '#FF9A3C')):
        for k in range(16):
            z = 1.74 + k * .056; ww = w * (.4 + .8 * r.random()) * (1 - .3 * k / 16); m = bb((x + r.normal(0, .03), 4.84, z), (ww, .004, .013), .004, 4); m.paint(c); m.col = m.col * a * r.uniform(.25, 1.); streak.append(m)
    shine(join(streak), 'reflections', 1.6, 'window')
    bpy.context.view_layer.update()
    for o in bpy.data.objects:      # lean back: what was drawn at height z is seen at that height on the wall
        if o in before or o.type != 'MESH': continue
        n = len(o.data.vertices); co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', co); c = co.reshape(-1, 3); c[:, 2] -= (c[:, 1] + o.location.y) * TAN; o.data.vertices.foreach_set('co', c.ravel()); o.data.update()
    zz = lambda y, z: z - y * TAN
    lamp('Lantern', (lx, 3.1, zz(3.1, lz)), 130, '#FFB058', .1, 'window'); lamp('Lane_far', (.4, 4.6, zz(4.6, 3.9)), 60, '#FFB468', .3, 'window'); soft('Door_spill', (2.86, 3.2, zz(3.2, 3.0)), (2.4, 1., zz(1, 1.8)), .6, 70, '#FFA048', 'window')
    soft('Sky_down', (.3, 3., 7.4), (.3, 4.6, 0), 4., 520, '#7C98D8', 'window')


def cyl_m(a, b, ra, rb, egg=False):
    a, b = V(*a), V(*b); L = np.linalg.norm(b - a)
    if egg: return tube([a, a + (b - a) * .2, a + (b - a) * .55, b], [ra * .5, ra, ra * .7, .01], 10, 6)
    return tube([a, a + (b - a) * .02, a + (b - a) * .98, b], [ra, ra, rb + .001, rb], 14, 3)


# ------------------------------------------------------------------ the light
def light():
    s = bpy.context.scene; bg = s.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (*lin('#5A68B8'), 1); bg.inputs[1].default_value = .13; s.world.lightgroup = 'window'
    o, m = V(*MARKS['ovenfloor']), V(*MARKS['mouth']); d = ODIR
    lamp('Fire_deep', V(*MARKS['hearth']) + V(0, 0, .55), 110, '#FF9348', .28, 'fire')
    lamp('Fire_front', o - d * .25 + V(0, 0, .45), 70, '#FF9A50', .22, 'fire')
    soft('Fire_throw', m + d * .1 + V(0, 0, .05), m + d * 5 + V(1.2, 0, -1.6), 1.15, 520, '#FF9445', 'fire', .7)
    soft('Fire_wall', m + d * 1.6 + V(.6, 0, .2), (-3.4, 0, 2.4), 1.2, 120, '#FF9A50', 'fire'); lamp('Fire_halo', m + d * .7 + V(0, 0, -.1), 60, '#FF9248', .35, 'fire')
    spot('Bench_pool', (-.1, -5.6, 7.6), (0, -5.0, .8), 900, '#FFBE78', 50, .3, .9)
    lamp('Candle', (6.13, -7.12, 2.02), 42, '#FFA048', .05); spot('Table_pool', (6.2, -7.8, 7.), (6.1, -7.3, 1.2), 300, '#FFB870', 36, .3, 1.)
    soft('Gallery', (6., -2.2, 6.4), (5.9, 0, 4.2), 2.6, 150, '#FFBC74', 'lamps', .5); soft('Sill_warm', (.3, -1.6, 5.4), (.3, -.1, 2.), 1.6, 40, '#FFBE78'); soft('Wall_left', (-4.6, -2.4, 6.2), (-4.4, 0, 3.4), 2.4, 110, '#FFB468', 'lamps', .5); soft('Tile_sheen', (2.6, -4.6, 3.2), (2.6, 0, 1.), 5., 70, '#FFB878', 'lamps', .5); soft('Front_fill', (-1., -12.5, 7.), (0, -6., .6), 6., 230, '#C99A9A', 'lamps')
    lamp('Radio_glow', (4.5, -.85, 2.95), 1.6, '#FFA040', .05)
    soft('Dusk', (.3, 1.1, 4.4), (.3, -4., .2), 3.4, 520, '#6C92E8', 'window', 1.8)


def stools():
    """he is not tall: one to stand on behind the bench, one at the window"""
    for i, (x, y, h) in enumerate(((.05, -3.88, .34), (-1.55, -1.62, .42))):
        top = lambda p: cyl((x, y, h - .075), (x, y, h), .6, .62, .025)(p)
        m = iso(handmade(top, .008, 2.4, .002, 9, i), V(x - .7, y - .7, h - .14), V(x + .7, y + .7, h + .06), .02); woodcol(m, ('#8A5A34', '#B07C48', '#5A371E')); add(m, f'Stool_{i}', 'wood', .5)
        legs = [tube([(x + .42 * np.cos(a), y + .42 * np.sin(a), h - .07), (x + .52 * np.cos(a), y + .52 * np.sin(a), .02)], [.065, .05], 8, 4) for a in (.6, 2.2, 3.7, 5.3)]; lg = join(legs); woodcol(lg, ('#6E4426', '#8C5C36', '#472A16')); add(lg, f'Stool_legs_{i}', 'wood')


def scene():
    GROUPS.clear(); MARKS.clear(); s = reset(); t = time.time(); vl = s.view_layers[0]
    for n in ('fire', 'lamps', 'window'): vl.lightgroups.add(name=n)
    floor(); wall(); window()
    with group('quick_bake'): oven()
    dressing(); restyle_frames()
    with group('bench'): bench()
    stools(); front(); street(); light(); camera_world()
    named = lambda pre: [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(pre)]
    GROUPS['chalkboard'] = named('Board_') + named('Chalk'); GROUPS['clock'] = named('Clock_'); GROUPS['collection'] = named('Frame_') + named('Inset_')
    log('kitchen built', f'{time.time()-t:.0f}s', sum(len(m.polygons) for m in bpy.data.meshes), 'faces'); return s


def shoot(w, spp, out):
    s = bpy.context.scene; vl = s.view_layers[0]; h = int(round(w * FH / FW)); s.render.film_transparent = False
    for k, obs in GROUPS.items():
        if k in IDS:
            for o in obs: o.pass_index = IDS.index(k) + 1
    vl.use_pass_z = True; vl.use_pass_object_index = True; vl.cycles.denoising_store_passes = True; s.cycles.use_denoising = False
    s.cycles.max_bounces = 7; s.cycles.diffuse_bounces = 4; s.cycles.glossy_bounces = 3; s.cycles.sample_clamp_indirect = 3.; s.cycles.adaptive_threshold = .012; s.cycles.samples = spp; s.cycles.use_light_tree = True
    s.render.resolution_x, s.render.resolution_y = w, h; s.use_nodes = True; nt = s.node_tree; nt.nodes.clear(); rl = nt.nodes.new('CompositorNodeRLayers'); of = nt.nodes.new('CompositorNodeOutputFile')
    of.base_path = os.path.join(out, 'kitchen_'); of.format.file_format = 'OPEN_EXR_MULTILAYER'; of.format.color_depth = '32'; of.format.exr_codec = 'ZIP'; of.layer_slots.clear()
    for n in ('fire', 'lamps', 'window'):
        d = nt.nodes.new('CompositorNodeDenoise'); d.prefilter = 'ACCURATE'; nt.links.new(rl.outputs['Combined_' + n], d.inputs[0]); nt.links.new(rl.outputs['Denoising Normal'], d.inputs['Normal']); nt.links.new(rl.outputs['Denoising Albedo'], d.inputs['Albedo']); of.layer_slots.new(n); nt.links.new(d.outputs[0], of.inputs[n])
    for n, src in (('depth', 'Depth'), ('index', 'IndexOB')): of.layer_slots.new(n); nt.links.new(rl.outputs[src], of.inputs[n])
    t = time.time(); bpy.ops.render.render(); log('photographed in', f'{time.time()-t:.0f}s')
    f = [x for x in os.listdir(out) if x.startswith('kitchen_') and x.endswith('.exr')][0]; os.replace(os.path.join(out, f), os.path.join(out, 'kitchen.exr'))


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; out = a[2] if len(a) > 2 else W.OUTDIR; os.makedirs(out, exist_ok=True); scene()
    d = info(); d['points'].update(hearth=MARKS['hearth'], lantern=MARKS['lantern']); d['ids'] = IDS; json.dump(d, open(os.path.join(out, 'kitchen.json'), 'w'), indent=1); shoot(int(a[0]), int(a[1]), out)
