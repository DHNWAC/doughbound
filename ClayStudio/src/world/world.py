"""world.py : the living pizzeria, the app's home screen. A wide, bright room seen from the front and a little above:
serving window in the back wall, tiled oven in the back left corner, a long marble bench in the middle.

The camera is orthographic and looks straight back (+y), so anything at (x, y, z) lands at
    u = x,   v = y * sin(30) + z * cos(30)
and Gino can be drawn anywhere on the floor from the same pictures.

    python world/world.py -- WIDTH SAMPLES [day] [night] [masks] [street]
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from room import bb, wine_bottle, demijohn, glass, candle, radio, bell, plant
from props import *

ELEV = 30.
SE, CE = np.sin(np.radians(ELEV)), np.cos(np.radians(ELEV))
FW, FH, VMID = 18., 10., .42          # the picture: 18 units wide, 10 high (the app keeps the middle 16 x 9.4 in view)
OUTDIR = os.path.join(STUDIO, 'world')

def proj(p):
    """world point -> fraction of the picture from its top left"""
    p = np.asarray(p, float)
    return np.stack([.5 + p[..., 0] / FW, .5 - (p[..., 1] * SE + p[..., 2] * CE - VMID) / FH], -1)

GROUPS = {}    # name -> objects (stations to click and layers Gino can walk behind)
MARKS = {}
_now = []      # the groups that new objects join


class group:
    def __init__(s, *names): s.names = names
    def __enter__(s): _now.extend(s.names); s.before = set(bpy.data.objects)
    def __exit__(s, *a):
        new = [o for o in bpy.data.objects if o not in s.before and o.type == 'MESH']
        for n in s.names: GROUPS.setdefault(n, []).extend(new); _now.remove(n)


def add(m, name, kind='clay', gloss=None, scale=1., **mk):
    if gloss is not None: m.gloss[:] = gloss
    return obj(m, name, mat(kind, scale, **{'print': 0, **mk}), None)


def emit(m, name, power):
    return obj(m, name, glow('glow_' + name, None, power), None)


def put(parts, name, pos, rz=0, sc=1., R=None):
    ps = [(n, m, k, mk if mk.get('glow') else {'print': .12, **mk}) for n, m, k, mk in parts]
    place(ps, name, pos, rot(0, 0, rz) if R is None else R, sc, None, None, max(.6, sc))


def solid(f, lo, hi, res, col, name, kind='clay', gloss=None, hand=.006, vary=.09, **mk):
    m = iso(handmade(f, hand, 2.4, .002, 9, seed_of(name) % 97) if hand else f, lo, hi, res)
    two_tone(m, col, vary)
    return add(m, name, kind, gloss, **mk)


def woodcol(m, base=('#B5723C', '#D99A5C', '#80482A'), axis=0, s=1.):
    m.col = np.clip(woody(axis, s, base)(m.v, None), 0, 1); return m


# ------------------------------------------------------------------ floor and back wall
def floor():
    r = rng_of('floor'); t = 1.06; c, s_ = np.cos(np.pi / 4), np.sin(np.pi / 4); light, dark = [], []
    for i in range(-16, 17):
        for j in range(-16, 17):
            x, y = (i * c - j * s_) * t, (i * s_ + j * c) * t - 5.
            if not (-9.6 < x < 9.6 and -11.6 < y < .5): continue
            m = bb((0, 0, 0), (t / 2 - .018, t / 2 - .018, .055), .03, 7, .0, i * 40 + j)
            m.v = m.v @ rot(0, 0, 45).T + V(x, y, -.055 + r.normal(0, .004))
            (light if (i + j) % 2 else dark).append((m, r.uniform(.94, 1.05), r.integers(999)))
    for tiles, col, name in ((light, '#F3DFB8', 'Tiles_cream'), (dark, '#D9694F', 'Tiles_coral')):
        ms = []
        for m, k, sd in tiles: m.col = np.clip(lin(col) * k * (1 + .12 * noise(m.v, 2.4, int(sd)) + .05 * noise(m.v, 11, int(sd) + 1))[:, None], 0, 1); ms.append(m)
        add(join(ms), name, 'clay', .25, rough=.62, wet=.4, fine=.8)
    g = bb((0, -5.5, -.16), (9.8, 6.3, .07), .03, 24); g.paint('#B59A80'); add(g, 'Grout')

WX0, WX1, WZ0, WSPRING, WRISE = -2.3, 2.9, 2.0, 4.15, .95   # the serving window
WC, WH = (WX0 + WX1) / 2, (WX1 - WX0) / 2

def in_window(x, z, grow=0.):
    a = WH + grow
    top = WSPRING + (WRISE + grow) * np.sqrt(np.clip(1 - ((x - WC) / a) ** 2, 0, 1))
    return (np.abs(x - WC) < a) & (z > WZ0 - grow) & (z < top)


def wall():
    # glazed sea-green bricks up to the sill
    r = rng_of('subway'); bh, bl = .238, .62; ms = []
    for j in range(8):
        z = (j + .5) * bh; x = -9.6 - (j % 2) * bl / 2
        while x < 9.6:
            m = bb((x + bl / 2, -.05 + r.normal(0, .006), z), (bl / 2 - .014, .07, bh / 2 - .012), .034, 7, .004, int(r.integers(999)))
            base = ['#2F9C93', '#37A89B', '#2A8F8E', '#43AFA0'][int(r.integers(4))]
            m.col = np.clip(lin(base) * r.uniform(.9, 1.1) * (1 + .1 * noise(m.v, 5, j))[:, None], 0, 1); ms.append(m); x += bl
    add(join(ms), 'Wall_tiles', 'glaze', .5, rough=.3, coat=.2)
    g = bb((0, .06, 1.), (9.8, .06, .95), .02, 24).paint('#E8DCC4'); add(g, 'Wall_tile_grout')
    cap = bb((0, -.09, 1.98), (9.8, .1, .075), .05, 60, .006).paint('#F6E7C6'); add(cap, 'Wall_rail', 'glaze', .4)
    # warm plaster above, with the window left open
    nu, nv = 900, 260; X, Z = np.meshgrid(np.linspace(-9.7, 9.7, nu), np.linspace(1.9, 7.4, nv), indexing='ij')
    q = np.stack([X, Z], -1); d = .028 * fbm(q, 1.6, 3, 3) + .006 * noise(q, 14, 5)
    P = np.stack([X, -d, Z], -1); f = grid_faces(nu, nv); cx, cz = X.ravel()[f].mean(1), Z.ravel()[f].mean(1); f = f[~in_window(cx, cz, .07)]
    C = ramp(.5 + .4 * fbm(q, .7, 3, 8) + .12 * noise(q, 5, 2), [(0, '#EBCF9C'), (.5, '#F6E2B6'), (1, '#FBEFD0')])
    add(Mesh(P.reshape(-1, 3), f, C.reshape(-1, 3)), 'Plaster', 'clay', rough=.92, fine=1.4)


def window():
    # a fat painted frame round the opening
    def outline(grow):
        a = WH + grow
        xs = np.linspace(np.pi, 0, 40)
        arc = [(WC + a * np.cos(t), WSPRING + (WRISE + grow) * np.sin(t)) for t in xs]
        return [(WC - a, WZ0)] + [(WC - a, z) for z in np.linspace(WZ0 + .25, WSPRING - .2, 7)] + arc + [(WC + a, z) for z in np.linspace(WSPRING - .2, WZ0 + .25, 7)] + [(WC + a, WZ0)]
    pts = [(x, -.1, z) for x, z in outline(.1)]
    m = tube(pts, [.15] * len(pts), 14, 3, 1., (0, 1, 0)).paint('#D9432F'); add(m, 'Window_frame', 'glaze', .5, rough=.34)
    pts = [(x, -.16, z) for x, z in outline(.3)]
    m = tube(pts, [.055] * len(pts), 10, 3, 1., (0, 1, 0)).paint('#F6E7C6'); add(m, 'Window_trim', 'clay', .3)
    r = rng_of('keystone')
    for i in range(9):   # little yellow and blue tiles over the arch
        t = np.pi * (i + 1) / 10; a = WH + .6
        c = (WC + a * np.cos(t), -.06, WSPRING + (WRISE + .6) * np.sin(t))
        m = bb((0, 0, 0), (.13, .05, .13), .05, 7, .006, i); m.v = m.v @ rot(0, 45, 0).T + V(*c); m.paint(['#F2B632', '#2B62B8'][i % 2]); add(m, f'Arch_tile_{i}', 'glaze', .5)
    # the marble counter the pizzas cross
    top = bb((WC, -.2, WZ0 - .07), (WH + .55, .46, .085), .05, 70, .004, 4)
    n = fbm(top.v, 2.2, 3, 9); top.col = ramp(.5 + .5 * n, [(0, '#D7D0CC'), (.5, '#F4EFE8'), (1, '#FFFBF4')]); top.paint('#9AA0AE', step(.06, .0, np.abs(noise(top.v, 1.4, 12))) * .5); add(top, 'Sill', 'clay', .6, rough=.4, wet=.2)
    for x in (WX0 - .1, WC, WX1 + .1):   # brass brackets
        f = union(.02, box((x, -.36, WZ0 - .2), (.05, .24, .04), .02), curve([(x, -.55, WZ0 - .2), (x, -.3, WZ0 - .42), (x, -.12, WZ0 - .55)], [.035] * 3, 6), box((x, -.13, WZ0 - .4), (.05, .03, .22), .02))
        solid(f, (x - .12, -.66, WZ0 - .68), (x + .12, -.05, WZ0 - .12), .016, '#D9A441', f'Bracket_{x:.1f}', 'metal', .4, .002)
    # striped valance hanging inside the top of the arch
    nu, nv = 260, 30; U, T_ = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0, 1, nv), indexing='ij')
    x = WC + U * (WH - .02); top_ = WSPRING + WRISE * np.sqrt(np.clip(1 - (U * .985) ** 2, 0, 1)) + .06
    stripes = 13; k = (U + 1) / 2 * stripes; scal = np.abs(np.sin(np.pi * k)) ** .6
    bottom = np.minimum(top_ - .2, WSPRING + .36 - .2 * scal)
    z = top_ + (bottom - top_) * T_; y = -.07 - .2 * np.sin(np.pi * T_) - .03 * np.sin(np.pi * k) ** 2 * T_
    m = sheet(np.stack([x, y, z], -1), .03)
    s = ((m.v[:, 0] - WC + WH) / (2 * WH) * stripes).astype(int) % 2
    m.col = np.where(s[:, None] == 0, lin('#D63B30'), lin('#FBF1DC')) * (1 + .07 * noise(m.v, 6, 3))[:, None]
    add(m, 'Awning', 'cloth', 0.)


# ------------------------------------------------------------------ the oven, back left
OC = V(-6.0, -1.55, 0); OZ = 1.08; OA = 24.      # centre, floor of the oven, how far the mouth turns towards the middle
ODIR = V(np.sin(np.radians(OA)), -np.cos(np.radians(OA)), 0)

def oven():
    R = rot(0, 0, OA)
    def local(m): m.v = m.v @ R.T + OC; return m
    # tiled plinth with a log store
    f = cut(box((0, 0, OZ / 2 - .08), (1.82, 1.72, OZ / 2 - .08), .09), box((0, -1.6, .4), (.82, .75, .38), .1), .05)
    m = iso(f, (-2., -1.9, -.03), (2., 1.9, OZ + .05), .04)
    def tiles(v):
        k = .34; a = v[:, 0] + v[:, 1] * (np.abs(v[:, 0]) > 1.7); g = np.stack([a / k, v[:, 2] / k], 1); cell = np.floor(g); fr = g - cell
        edge = np.minimum(fr, 1 - fr).min(1); ch = (cell[:, 0] + cell[:, 1]).astype(int) % 2
        diam = np.abs(fr - .5).sum(1)
        C = np.where(ch[:, None] == 0, lin('#F7F0DF'), lin('#2F68C0'))
        C = np.where(((ch == 0) & (diam < .23))[:, None], lin('#2F68C0'), C); C = np.where(((ch == 1) & (diam < .23))[:, None], lin('#F2B632'), C)
        return np.where((edge < .05)[:, None], lin('#B9AB98'), C)
    m.col = tiles(m.v); add(local(m), 'Oven_plinth', 'glaze', .35, rough=.38)
    top = iso(handmade(box((0, -.04, OZ - .02), (1.95, 1.86, .09), .06), .006, 3, .002, 9, 2), (-2.1, -2., OZ - .16), (2.1, 1.95, OZ + .12), .035)
    top.col = ramp(.5 + .5 * fbm(top.v, 2, 3, 6), [(0, '#B9A99C'), (.5, '#DCCFBE'), (1, '#F0E6D4')]); add(local(top), 'Oven_shelf', 'clay', .25)
    r = rng_of('oven logs'); logs = []
    for i, (x, z) in enumerate(((-.5, .2), (-.12, .19), (.27, .2), (.62, .18), (-.3, .52), (.1, .54), (.46, .5))):
        z *= .72; rr = r.uniform(.11, .135); fl = handmade(cyl((x, -1.55 - r.uniform(0, .12), z), (x, -.9, z), rr, None, .025), .012, 5, .006, 16, i)
        m = iso(fl, (x - .25, -1.8, z - .25), (x + .25, -.8, z + .25), .022); end = step(-.92, -.98, m.normals()[:, 1]); rad = np.hypot(m.v[:, 0] - x, m.v[:, 2] - z)
        m.col = ramp(.5 + .5 * noise(m.v * V(5, 1, 5), 2., i), [(0, '#6A3F28'), (1, '#A8724A')]); m.col = m.col * (1 - end[:, None]) + ramp(.5 + .5 * np.sin(rad * 95), [(0, '#D9A86A'), (1, '#F4D09A')]) * end[:, None]; logs.append(m)
    add(local(join(logs)), 'Firewood', 'wood')
    # the dome: red mosaic
    z0 = OZ + .06; o = V(0, .08, z0)
    dome = union(.12, ell(o + V(0, .02, .06), (1.66, 1.6, 1.9)), cyl(o + V(0, 0, -.02), o + V(0, 0, .24), 1.72, None, .06))
    def arch(w, h): return lambda p: np.where(p[..., 2] - z0 > h - w, np.hypot(p[..., 0], p[..., 2] - z0 - h + w) - w, np.maximum(np.abs(p[..., 0]) - w, -(p[..., 2] - z0) - .3))
    neck = both(arch(1.04, 1.34), lambda p: np.maximum(p[..., 1], -1.72 - p[..., 1]), .02)
    body = both(union(.12, dome, neck), plane((0, 0, z0), (0, 0, -1)), .02)
    cav = lambda p: np.maximum(np.minimum(np.maximum(arch(.8, 1.08)(p), p[..., 1] - .1), ell(o + V(0, 0, .1), (1.3, 1.28, 1.25))(p)), z0 + .03 - p[..., 2])
    dm = iso(cut(body, cav, .03), (-1.9, -1.8, z0 - .05), (1.9, 1.85, z0 + 2.05), .028)
    v = dm.v; q = v - o; tall = .17
    row = np.floor(q[:, 2] / tall); rad = np.hypot(q[:, 0], q[:, 1]); ang = np.arctan2(q[:, 1], q[:, 0])
    cols = np.maximum(np.round(2 * np.pi * np.maximum(rad, .2) / .19), 6); ga = ang / (2 * np.pi) * cols + .5 * (row % 2); col_ = np.floor(ga)
    edge = np.minimum(np.minimum(ga - col_, 1 - ga + col_) * .19, np.minimum(q[:, 2] / tall - row, 1 - q[:, 2] / tall + row) * tall)
    h = np.abs(np.sin(row * 12.9898 + col_ * 78.233) * 43758.5453) % 1
    C = ramp(h, [(0, '#B3231F'), (.35, '#D23527'), (.7, '#E24A2E'), (1, '#C02C2A')])
    band = (row == 3) | (row == 4)
    zig = ((col_ + row) % 4 == 0)
    C = np.where(band[:, None], np.where(zig[:, None], lin('#F2B632'), lin('#F7EFDC')), C)
    C = np.where((edge < .013)[:, None], lin('#E9D8BC'), C)
    inside = step(.05, .03, cav(v))[:, None]; C = C * (1 - inside) + lin('#241412') * inside
    dm.col = C; add(local(dm), 'Oven_dome', 'glaze', .5, rough=.34, coat=.15)
    br = []
    for i in range(13):
        a = np.pi * (i + .5) / 13; rr = .99; c = o + V(rr * np.cos(a), -1.8, .28 + rr * np.sin(a))
        m = bb((0, 0, 0), (.19, .17, .1), .035, 7, .012, i); m.v = m.v @ rot(0, -np.degrees(a), 0).T + c
        m.col = np.clip(lin(['#C9603C', '#D9774A', '#B84E34', '#E08A58'][i % 4]) * (1 + .15 * noise(m.v, 5, i))[:, None], 0, 1); br.append(m)
    for sx in (-1, 1): m = bb(o + V(sx * .99, -1.8, .13), (.19, .175, .13), .035, 7, .01, 3); m.paint('#C9603C'); br.append(m)
    add(local(join(br)), 'Arch_bricks', 'clay', rough=.8)
    fl = bb(o + V(0, -.75, .01), (.78, 1.15, .035), .02, 14, .004); fl.col = ramp(.5 + .5 * noise(fl.v, 3, 2), [(0, '#5A3426'), (1, '#8A5638')]); add(local(fl), 'Oven_floor')
    rf = rng_of('world fire'); flames = []   # the camera looks in and to the right, and only sees the front half of the floor
    for k in range(9):
        flames.append(flame(rf, rf.uniform(.34, .72), rf.uniform(.085, .125)).xf(o + V(.62 + rf.uniform(-.08, .08), -1.35 + .16 * k, .04), rot(0, 0, -OA)))
    for k in range(13):
        x = -.5 + .085 * k + rf.uniform(-.05, .05); flames.append(flame(rf, rf.uniform(.26, .66) * (.55 + .45 * k / 12), rf.uniform(.07, .11)).xf(o + V(x, -.42 + .28 * (x / .65) ** 2 + rf.uniform(-.08, .08), .04), rot(0, 0, -OA)))
    fm = join(flames); emit(local(fm), 'fire', 1.6)
    emb = join([ball((float(o[0] + .5 + rf.uniform(-.2, .25)), float(o[1] - 1.3 + 1.0 * rf.random()), float(o[2] + .05)), .04) and bb(o + V(.5 + rf.uniform(-.25, .25), -1.35 + 1.1 * rf.random(), .06), (.05, .05, .035), .03, 5, .012, i).paint(['#FF6A1E', '#8A2A14', '#FFB040', '#3A1A12'][i % 4]) for i in range(34)])
    emit(local(emb), 'embers', 1.3)
    # brass chimney up out of the picture
    top_ = o + V(0, .15, 1.85)
    pipe = union(.02, cyl(top_ + V(0, 0, -.1), top_ + V(0, 0, 3.6), .3, .3, .02), cyl(top_ + V(0, 0, -.06), top_ + V(0, 0, .2), .48, .4, .05), *[cyl(top_ + V(0, 0, z), top_ + V(0, 0, z + .12), .35, .35, .03) for z in (1.1, 2.4)])
    m = iso(pipe, top_ + V(-.55, -.55, -.2), top_ + V(.55, .55, 3.7), .032); two_tone(m, '#D9A441', .12); add(local(m), 'Chimney', 'metal', .45)
    MARKS['mouth'] = [float(x) for x in OC + rot(0, 0, OA) @ (o + V(0, -1.78, .45))]
    MARKS['ovenfloor'] = [float(x) for x in OC + rot(0, 0, OA) @ (o + V(0, -1.3, .1))]


# ------------------------------------------------------------------ on and around the back wall
def clock(cx, cz, cr=.56):
    f = cut(cyl((cx, -.02, cz), (cx, -.2, cz), cr + .13, cr + .11, .045), cyl((cx, -.16, cz), (cx, -.5, cz), cr, None, .01), .01)
    solid(f, (cx - cr - .25, -.3, cz - cr - .25), (cx + cr + .25, .02, cz + cr + .25), .02, '#2B62B8', 'Clock_case', 'glaze', .5, .004)
    q = np.linspace(0, 1, 12)[:, None]; a = np.linspace(0, 6.283, 72, endpoint=False)[None]
    P = np.stack(np.broadcast_arrays(cx + (cr + .01) * q * np.cos(a), -.17, cz + (cr + .01) * q * np.sin(a)), -1)
    add(disc(P, .012, lin('#FBF1DC')), 'Clock_face')
    hd = []
    for i in range(12):
        k = 6.28318 * i / 12; big = i % 3 == 0; t = bb((0, 0, 0), (.024 if big else .014, .012, .062 if big else .04), .008)
        t.v = t.v @ rot(0, np.degrees(k), 0).T + V(cx + (cr - .11) * np.sin(k), -.19, cz + (cr - .11) * np.cos(k)); hd.append(t)
    add(join(hd).paint('#2A1C24'), 'Clock_marks')
    MARKS['clock'] = dict(centre=(cx, -.2, cz), twelve=(cx, -.2, cz + cr), three=(cx + cr, -.2, cz))


def chalkboard(x0, x1, z0, z1):
    xc, zc, hx, hz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
    f = union(.01, cut(box((xc, -.1, zc), (hx + .11, .08, hz + .11), .035), box((xc, -.22, zc), (hx, .1, hz), .012), .012), box((xc, -.2, z0 - .1), (hx * .8, .11, .032), .02))
    m = iso(handmade(f, .004, 3), (x0 - .3, -.42, z0 - .3), (x1 + .3, .03, z1 + .3), .022); woodcol(m); add(m, 'Board_frame', 'wood', .35)
    X, Z = np.meshgrid(np.linspace(x0 - .03, x1 + .03, 80), np.linspace(z0 - .03, z1 + .03, 56), indexing='ij'); q = np.stack([X, Z], -1)
    m = Mesh(np.stack([X, -.14 + 0 * X, Z], -1).reshape(-1, 3), grid_faces(80, 56), lin('#1F4A40') * np.ones((4480, 3)))
    m.paint('#7FA69A', step(.1, .9, fbm(q @ np.array([[.8, .6], [-.25, .33]]), 2.2, 3, 5)).ravel() * .18); add(m, 'Board_slate', rough=.95, dent=.1)
    MARKS['chalkboard'] = [(x0, -.15, z1), (x1, -.15, z1), (x1, -.15, z0), (x0, -.15, z0)]
    add(join([bb((xc + d, -.24, z0 - .045), (.07, .02, .018), .012) for d in (-.3, -.08)]).paint('#FFF6E0'), 'Chalk')


def frames():
    MARKS['frames'] = []
    for i, (x, z, w, h) in enumerate(((4.55, 4.9, .5, .5), (5.95, 5.03, .58, .58), (7.35, 4.86, .48, .48), (4.6, 3.73, .44, .44), (5.92, 3.79, .48, .48), (7.3, 3.7, .46, .46))):
        f = cut(box((x, -.1, z), (w + .11, .075, h + .11), .045), box((x, -.2, z), (w, .1, h), .012), .015)
        m = iso(handmade(f, .005, 3, .001, 12, i), (x - w - .2, -.24, z - h - .2), (x + w + .2, .03, z + h + .2), .022)
        col = ['#F2B632', '#2B62B8', '#D9432F', '#2F9C93', '#B5723C', '#7A4C9C'][i]
        if col == '#B5723C': woodcol(m)
        else: two_tone(m, col, .1)
        add(m, f'Frame_{i}', 'glaze', .4)
        y = -.11; P = np.array([[[x - w * 1.03, y, z - h * 1.03], [x - w * 1.03, y, z + h * 1.03]], [[x + w * 1.03, y, z - h * 1.03], [x + w * 1.03, y, z + h * 1.03]]])
        add(Mesh(P.reshape(-1, 3), grid_faces(2, 2), lin('#2A2030')), f'Inset_{i}', rough=.95, dent=0)
        MARKS['frames'].append([(x - w, y, z + h), (x + w, y, z + h), (x + w, y, z - h), (x - w, y, z - h)])


def shelf(x0, x1, z, name):
    m = bb(((x0 + x1) / 2, -.34, z), ((x1 - x0) / 2, .34, .055), .03, 40, .004); woodcol(m); add(m, name, 'wood', .35)
    for x in (x0 + .25, x1 - .25):
        f = union(.02, box((x, -.06, z - .24), (.04, .05, .22), .015), curve([(x, -.08, z - .42), (x, -.3, z - .25), (x, -.52, z - .07)], [.03] * 3, 6))
        solid(f, (x - .1, -.62, z - .52), (x + .1, .02, z), .016, '#2B2A33', f'{name}_arm_{x:.1f}', 'metal', .2, .002)


def dressing():
    shelf(3.55, 7.95, 2.42, 'Shelf_right'); z = 2.475
    with group('radio'): put(radio(), 'Radio', (4.25, -.36, z), 0, .95)
    for i, (x, f, sc) in enumerate(((5.2, lambda: demijohn(), .72), (5.75, lambda: wine_bottle('#3A1E30', '#C23A40'), .62), (6.12, lambda: wine_bottle('#2B6A44', '#F2B632'), .68))): put(f(), f'Shelf_bottle_{i}', (x, -.34, z), 30 * i, sc)
    put(tomato_tin(), 'Tin_a', (6.65, -.34, z), 20, .72); put(tomato_tin(), 'Tin_b', (7.02, -.36, z), -15, .72); put(basil(), 'Basil_shelf', (7.55, -.36, z), 0, .56)
    # tins, sacks and a crate below
    put(flour_sack(), 'Sack_a', (4.3, -.72, 0), 8, 1.35); put(flour_sack(), 'Sack_b', (5.35, -.6, 0), -20, 1.15)
    bx, by = 6.9, -.95; ps = [bb((bx + sx * .72, by, .45), (.05, .6, .42), .025, 8) for sx in (-1, 1)] + [bb((bx, by + sy * .58, zz), (.72, .045, .12), .025, 10) for sy in (-1, 1) for zz in (.2, .52, .8)] + [bb((bx, by, .08), (.7, .56, .04), .02, 6)]
    m = join(ps); woodcol(m); add(m, 'Crate', 'wood')
    r = rng_of('crate')
    for i in range(16):
        o, st = whole_tomato(float(r.uniform(.2, .25)), i)
        add(join(o + [st]).xf((bx + r.uniform(-.5, .5), by + r.uniform(-.36, .36), .72 + r.uniform(0, .16)), rot(0, 0, r.uniform(0, 360))), f'Crate_tomato_{i}', 'glaze', rough=.42)
    # left of the window
    frames(); clock(-3.45, 4.55); chalkboard(-4.22, -2.68, 2.44, 3.64)
    put(garlic_braid(), 'Garlic', (-7.95, -.3, 5.6), 0, 1.0)
    put(basil(2), 'Far_basil', (8.55, -.5, 2.06), 0, .7)
    # counter: bell on the left, till on the right
    with group('bell'): put(bell(), 'Bell', (-1.85, -.3, WZ0 + .015), 0, 1.2)
    with group('ledger'): put(adding_machine(), 'Till', (2.75, -.2, WZ0 + .015), -14, .66)
    MARKS['handover'] = (WC - .2, -.3, WZ0 + .02)
    # pendant lamps
    for i, (x, y, z, col) in enumerate(((-2.75, -2.6, 7.12, '#F2B632'), (3.3, -2.6, 7.12, '#2F9C93'))):
        sh = cut(both(ell((x, y, z), (.52, .52, .46)), plane((x, y, z), (0, 0, -1)), .03), ell((x, y, z - .03), (.47, .47, .42)), .012)
        solid(union(.02, sh, cyl((x, y, z + .4), (x, y, z + .56), .1, .08, .02)), (x - .65, y - .65, z - .1), (x + .65, y + .65, z + .65), .022, col, f'Lamp_{i}', 'glaze', .5, .004)
        add(tube([(x, y, z + .5), (x, y, z + 1.3), (x, y, z + 2.4)], [.02] * 3, 8, 4).paint('#2B2A33'), f'Lamp_cord_{i}')
        emit(iso(ell((x, y, z - .02), (.17, .17, .17)), (x - .2, y - .2, z - .22), (x + .2, y + .2, z + .18), .02).paint('#FFE2A8'), f'bulb_{i}', 7.)
    # a string of little bulbs along the top of the wall
    pts = []
    for k in range(9):
        a, b = -8.4 + 1.9 * k, -8.4 + 1.9 * (k + 1)
        for t in np.linspace(0, 1, 8)[:-1]: pts.append((a + (b - a) * t, -.22, 6.14 - .9 * t * (1 - t)))
    add(tube(pts, [.012] * len(pts), 6, 2).paint('#3A2C30'), 'Festoon_wire')
    for i, p in enumerate(pts[1::3]):
        col = ['#FFD27A', '#FFB0A0', '#FFE7B0', '#BFE3FF'][i % 4]
        emit(iso(ell(V(*p) + V(0, 0, -.11), (.065, .065, .09)), V(*p) + V(-.1, -.1, -.23), V(*p) + V(.1, .1, .03), .018).paint(col), f'fest_{i}', 2.2)


# ------------------------------------------------------------------ the bench in the middle
BX0, BX1, BY0, BY1, BH = -3.95, 4.15, -5.8, -4.7, .8   # y0 front, y1 back, height of the top

def bench():
    cx, cy = (BX0 + BX1) / 2, (BY0 + BY1) / 2; hx, hy = (BX1 - BX0) / 2, (BY1 - BY0) / 2
    body = bb((cx, cy, (BH - .14) / 2), (hx - .1, hy - .1, (BH - .14) / 2), .06, 50, .008, 3)
    two_tone(body, '#2B57A8', .12); add(body, 'Bench_body', 'clay', .25)
    pn = []; n = 6; w = (BX1 - BX0 - .3) / n
    for i in range(n):
        x = BX0 + .15 + w * (i + .5)
        if i in (2, 3): continue
        k = bb((x, BY0 + .09, .39), (w / 2 - .08, .04, .26), .035, 14, .004, i); two_tone(k, '#3C6CC0', .1); pn.append(k)
        h = tube([(x - .2, BY0 + .02, .56), (x + .2, BY0 + .02, .56)], [.034, .034], 10, 6).paint('#E0AC48'); h.gloss[:] = .6; add(h, f'Handle_{i}', 'metal')
    add(join(pn), 'Bench_panels', 'clay', .3)
    # an open middle with stacked pizza boxes
    xa, xb = BX0 + .15 + 2 * w, BX0 + .15 + 4 * w
    hole = bb(((xa + xb) / 2, BY0 + .1, .38), ((xb - xa) / 2 - .06, .03, .28), .02, 14).paint('#14264E'); add(hole, 'Bench_nook')
    r = rng_of('boxes')
    for j, bx in enumerate((xa + .66, xb - .66)):
        for i in range(3 - j):
            z = .1 + i * .18
            m = bb((0, 0, 0), (.52, .14, .085), .025, 10, .002, i); m.v = m.v @ rot(0, 0, float(r.uniform(-4, 4))).T + V(bx + r.uniform(-.05, .05), BY0 + .06, z + .02)
            two_tone(m, '#E8C58E', .1); m.paint('#D63B30', (np.abs(m.v[:, 2] - z - .02) < .025) * 1.); add(m, f'Box_{j}_{i}', 'cloth')
    top = bb((cx, cy, BH - .07), (hx + .12, hy + .1, .075), .05, 110, .004, 6)
    n_ = fbm(top.v, 1.8, 3, 9); top.col = ramp(.5 + .5 * n_, [(0, '#D5CEC8'), (.5, '#F1ECE4'), (1, '#FFFAF2')])
    top.paint('#9AA0AE', step(.05, .0, np.abs(noise(top.v, 1.1, 12))) * .45)
    fl = step(.15, .7, noise(top.v, 3, 4)) * np.exp(-((top.v[:, 0] - .1) / 1.1) ** 2) * (top.v[:, 2] > BH - .02); top.paint('#FFFFFF', fl * .7)
    add(top, 'Bench_top', 'clay', .55, rough=.42, wet=.2)
    z = BH + .01
    with group('dough_lab'):
        put(scales(), 'Scales', (-3.05, -5.18, z), 10, .72)
        tray = bb((-1.85, -5.2, z + .025), (.6, .46, .028), .02, 16); woodcol(tray, ('#C98F55', '#E3B677', '#9A6434')); add(tray, 'Dough_tray', 'wood')
        for i, (x, y, q) in enumerate(((-2.12, -5.05, .22), (-1.62, -5.1, .21), (-1.9, -5.42, .22))): put([dough_ball(q, i + 3)], f'Ball_{i}', (x, y, z + .05))
        put(flour_sack(), 'Bench_flour', (-3.72, -5.0, z), 25, .58)
    with group('pizza_maker'):
        put(tomato_tin(), 'Bench_tin', (1.55, -4.95, z), 25, .6); put(oil_bottle(), 'Bench_oil', (1.2, -4.9, z), 0, .72)
        r = rng_of('wbowls')
        for i, (x, y, c, k, n2, sc) in enumerate(((2.02, -5.33, '#F2B632', 'tomato_half', 6, .85), (2.72, -5.08, '#D9432F', 'basil_small', 9, .78), (2.95, -5.5, '#2F9C93', 'olive', 12, 1.), (3.5, -5.18, '#7A4C9C', 'mushroom_cap', 6, .8), (2.2, -4.82, '#3E6EA8', 'olive', 6, .001))):
            if sc < .01: continue
            R_ = .34; bowl = cut(both(ell((0, 0, .34), (R_, R_, .34)), plane((0, 0, .29), (0, 0, 1)), .02), ell((0, 0, .37), (R_ - .05, R_ - .05, .31)), .015)
            m = iso(handmade(bowl, .006, 4), (-.42, -.42, -.03), (.42, .42, .37), .016); two_tone(m, c); add(m.xf((x, y, z)), f'WBowl_{i}', 'glaze')
            fill = []
            for j in range(n2):
                a, q = r.uniform(0, 6.28), .2 * np.sqrt(r.random())
                fill.append(getattr(T, k)(r).xf((x + q * np.cos(a), y + q * np.sin(a), z + .19 + .07 * r.random() + .05 * (1 - q / .2)), rot(r.uniform(-25, 25), r.uniform(-25, 25), r.uniform(0, 360)), sc * 1.2))
            add(join(fill), f'WFill_{i}', 'veg')
        moz = join([iso(handmade(ell((0, 0, 0), (.17, .17, .14)), .006, 6, .002, 14, i), (-.22, -.22, -.2), (.22, .22, .2), .012).paint('#FBF6EA').xf((3.72 + dx, -5.55 + dy, z + .13)) for i, (dx, dy) in enumerate(((0, 0), (-.3, .1)))])
        add(moz, 'Mozzarella', 'cheese', .7)
    MARKS['bench'] = dict(pizza=(.05, -5.2, BH + .012), top=BH, front=BY0, back=BY1, x0=BX0, x1=BX1)


# ------------------------------------------------------------------ front of the room
def chair(cx, cy, rz, i):
    seat = union(.02, torus((0, 0, .9), .38, .045), cyl((0, 0, .87), (0, 0, .91), .37, None, .015)); A = [iso(seat, (-.48, -.48, .8), (.48, .48, 1.0), .018)]
    leg = lambda a, b, c: tube([a, b, c], [.05, .045, .038], 9, 6)
    L = [leg((sx * .25, -.25, .88), (sx * .29, -.3, .45), (sx * .33, -.35, 0)) for sx in (-1, 1)] + [leg((sx * .24, .26, .88), (sx * .28, .32, .45), (sx * .31, .41, 0)) for sx in (-1, 1)]
    back = tube([(-.34, .28, .88), (-.37, .34, 1.3), (-.28, .4, 1.75), (0, .43, 1.9), (.28, .4, 1.75), (.37, .34, 1.3), (.34, .28, .88)], [.045] * 7, 9, 8)
    back2 = tube([(-.18, .3, .9), (-.19, .36, 1.3), (0, .4, 1.56), (.19, .36, 1.3), (.18, .3, .9)], [.038] * 5, 9, 8)
    m = join(A + L + [back, back2]); two_tone(m, '#F2B632', .1); add(m.xf((cx, cy, 0), rot(0, 0, rz)), f'Chair_{i}', 'glaze', .35, rough=.4)


def table():
    with group('pizza_nights', 'table'):
        c = V(6.05, -7.35, 0); h = 1.22
        leg = union(.05, cyl(c, c + V(0, 0, h), .1, .085, .02), cyl(c, c + V(0, 0, .08), .52, .46, .03))
        solid(leg, c + V(-.6, -.6, -.03), c + V(.6, .6, h + .05), .025, '#2B2A33', 'Table_leg', 'metal', .3, .003)
        nr, na = 40, 120; R_ = 1.08; q = np.linspace(0, 1.34, nr)[:, None]; a = np.linspace(0, 2 * np.pi, na, endpoint=False)[None]
        over = np.maximum(q - 1, 0); rr = R_ * np.minimum(q, 1) + .09 * (1 - np.exp(-over * 14)) + .05 * np.sin(a * 9) * step(0, .2, over)
        zz = c[2] + h + .06 - R_ * 1.5 * over * np.ones_like(a)
        P = np.stack(np.broadcast_arrays(c[0] + rr * np.cos(a), c[1] + rr * np.sin(a), zz), -1)
        m = disc(P, .022)
        k = 4.4; u, v_ = m.v[:, 0] - c[0], m.v[:, 1] - c[1]
        half = (np.floor(u * k + .5) % 2) * .5 + (np.floor(v_ * k + .5) % 2) * .5
        m.col = mix('#FBF1DC', '#D63B30', half * .96); add(m, 'Cloth', 'cloth', 0., scale=.8)
        z = h + .075
        put(wine_bottle('#23603F'), 'Wine', c + V(-.45, .42, z), 0, .72)
        for i, (x, y) in enumerate(((-.6, -.35), (.55, .5))): put(glass(), f'Glass_{i}', c + V(x, y, z), 0, .72)
        put(candle(), 'Candle', c + V(.08, .28, z), 0, .8)
        m = iso(cyl((0, 0, 0), (0, 0, .045), .5, .54, .02), (-.6, -.6, -.03), (.6, .6, .08), .02).paint('#FBF1DC'); add(m.xf(c + V(.14, -.3, z)), 'Plate', 'glaze')
        from gino import put_pizza
        cl = bpy.context.scene.collection; pr = bpy.data.objects.new('PIVOT_tp', None); cl.objects.link(pr)
        put_pizza('Table_pizza', c + V(.14, -.3, z + .045), rot(0, 0, 100), .47, cl, pr, 'margherita')
        chair(c[0] - 1.5, c[1] + .1, 80, 0); chair(c[0] + 1.45, c[1] + .25, -75, 1)


def front_left():
    with group('front'):
        put(plant(), 'Olive_pot', (-7.35, -7.6, 0), 0, 1.3)
        put(plant(), 'Corner_pot', (8.45, -3.6, 0), 40, 1.15)
        # a striped cushion for the cat, next to the oven
        cush = union(.1, ell((0, 0, .1), (.72, .55, .13)))
        m = iso(handmade(cush, .012, 3), (-.85, -.68, -.03), (.85, .68, .3), .022)
        m.col = np.where(((m.v[:, 0] + .5 * m.v[:, 1]) * 4.2 % 1 < .5)[:, None], lin('#2F9C93'), lin('#FBF1DC')); add(m.xf((-6.35, -5.35, 0)), 'Cushion', 'cloth', 0)
        MARKS['cat'] = (-6.35, -5.35, .2)
    rug = bb((.2, -7.9, .012), (2.1, .85, .016), .014, 60, .004, 9)
    k = (rug.v[:, 1] + 7.9) / .85
    band = np.select([np.abs(k) > .82, np.abs(k) > .68, np.abs(k) > .5, np.abs(k) > .42], [0, 1, 2, 1], 3)
    rug.col = np.stack([lin(c) for c in ('#2B57A8', '#FBF1DC', '#F2B632', '#2F9C93')])[band]
    for sx in (-1, 1):
        for i in range(17):
            y = -8.68 + i * .097; add(tube([(.2 + sx * 2.09, y, .014), (.2 + sx * 2.3, y + .015 * np.sin(i * 2), .012)], [.02, .016], 7, 3).paint('#FBF1DC'), f'Fringe_{sx}_{i}', 'cloth')
    add(rug, 'Rug', 'cloth', 0.)


# ------------------------------------------------------------------ light
def sun(energy, col, frm, angle=.05):
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy = energy; l.color = lin(col); l.angle = angle
    o = bpy.data.objects.new('Sun', l); o.location = frm; bpy.context.scene.collection.objects.link(o); aim(o, (0, 0, 0)); return o


def point(n, p, w, c, r=.2):
    l = bpy.data.lights.new(n, 'POINT'); l.energy = w; l.color = lin(c); l.shadow_soft_size = r
    o = bpy.data.objects.new(n, l); o.location = p; bpy.context.scene.collection.objects.link(o); return o


SUN_FROM = (-7, -11, 11)

def daylight(mood='day'):
    """the lights that reach everywhere. Gino and the customers are lit with exactly these too"""
    s = bpy.context.scene; bg = s.world.node_tree.nodes['Background']
    if mood == 'day':
        bg.inputs[0].default_value = (*lin('#C4D4FF'), 1); bg.inputs[1].default_value = .62
        sun(2.6, '#FFE3B8', SUN_FROM, .3); sun(.55, '#BFD4FF', (9, -8, 6), .5)
    else:
        bg.inputs[0].default_value = (*lin('#6A5FD0'), 1); bg.inputs[1].default_value = .3
        sun(.75, '#FFB880', SUN_FROM, .4); sun(.45, '#7C7CFF', (9, -8, 6), .5)
    s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.view_settings.exposure = -.06 if mood == 'day' else 0.


def lights(mood):
    daylight(mood)
    k = .5 if mood == 'day' else 1.
    o = V(*MARKS['ovenfloor']); m = V(*MARKS['mouth'])
    point('Fire_inside', o + V(0, 0, .75) - ODIR * .45, 38 * k, '#FF7A20', .25)
    point('Fire_mouth', m + ODIR * .45 + V(0, 0, .1), 30 * k, '#FF9238', .25)
    for x in (-2.75, 3.3):
        point(f'Pendant_{x:+.0f}', (x, -2.6, 6.85), (60 if mood == 'day' else 260), '#FFCB80', .2)
    if mood == 'night':
        area('Bench_pool', (-.2, -7.2, 5.6), (0, -5.1, 1.1), 2.2, 210, '#FFCE95')
        area('Table_pool', (6.3, -8.2, 4.6), (6.05, -7.35, 1.3), .9, 90, '#FFC07A')
        area('Gallery_pool', (5.9, -2.8, 6.2), (5.9, 0, 3.6), 1.6, 90, '#FFC890')
        area('Counter_pool', (.3, -2.2, 5.0), (.3, -.2, 2.), 1.4, 60, '#FFCE95')
        area('Outside', (.3, 1.6, 4.6), (.3, -1., 2.), 2.4, 110, '#8FA8FF')
    else:
        area('Window_day', (.3, 1.8, 5.2), (.3, -2., 1.), 3.2, 260, '#DCEBFF')


def camera_world():
    t = V(0, 0, VMID / CE); cam = camera(ELEV, tuple(t), FW, 0, None, 40, 'World_camera'); return cam


def scene(mood='day'):
    GROUPS.clear(); MARKS.clear(); s = reset(); t = time.time()
    floor(); wall(); window()
    with group('quick_bake'): oven()
    dressing()
    with group('bench'): bench()
    table(); front_left()
    named = lambda pre: [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(pre)]
    GROUPS['chalkboard'] = named('Board_') + named('Chalk'); GROUPS['clock'] = named('Clock_'); GROUPS['collection'] = named('Frame_') + named('Inset_')
    lights(mood); camera_world(); log('world built', f'{time.time()-t:.0f}s', sum(len(m.polygons) for m in bpy.data.meshes), 'faces'); return s


def hull(P):
    P = P[np.lexsort((P[:, 1], P[:, 0]))]
    def half(Q):
        h = []
        for p in Q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
            h.append(p)
        return h[:-1]
    return np.array(half(P) + half(P[::-1]))


def info():
    bpy.context.view_layer.update(); R4 = lambda a: np.round(np.asarray(a, float), 4).tolist(); st = {}
    for k, obs in GROUPS.items():
        pts = []
        for o in obs:
            n = len(o.data.vertices); co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', co); M = np.array(o.matrix_world)
            pts.append(proj(co.reshape(-1, 3)[::3] @ M[:3, :3].T + M[:3, 3]))
        if not pts: continue
        P = np.concatenate(pts); h = hull(P); lo, hi = P.min(0), P.max(0)
        while len(h) > 26: a = np.abs(np.cross(np.roll(h, -1, 0) - h, np.roll(h, 1, 0) - h)); h = np.delete(h, a.argmin(), 0)
        st[k] = dict(box=R4([*lo, *hi]), centre=R4((lo + hi) / 2), outline=R4(h), label=R4([(lo[0] + hi[0]) / 2, min(hi[1] + .012, .95)]))
    pj = lambda p: R4(proj(p))
    out = dict(stations={k: v for k, v in st.items()}, frames=[pj(f) for f in MARKS['frames']], chalkboard=pj(MARKS['chalkboard']),
               clock={k: pj(v) for k, v in MARKS['clock'].items()})
    out['points'] = {k: MARKS[k] for k in ('mouth', 'ovenfloor', 'handover', 'cat')}
    out['bench'] = MARKS['bench']
    out['window'] = dict(x0=WX0, x1=WX1, z0=WZ0, spring=WSPRING, rise=WRISE)
    out['view'] = dict(width=FW, height=FH, vmid=VMID, sin=SE, cos=CE)
    return out


def set_mask(names):
    on = {o.name for k in names for o in GROUPS[k]}; w = glow('flat_white', None, 1.)
    if not w.get('flat'):
        nt = w.node_tree; e = [n for n in nt.nodes if n.type == 'EMISSION'][0]; [nt.links.remove(l) for l in list(e.inputs[0].links)]; e.inputs[0].default_value = (1, 1, 1, 1); w['flat'] = 1
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            if 'mat0' not in o: o['mat0'] = o.data.materials[0].name
            o.is_holdout = o.name not in on; o.data.materials[0] = w if o.name in on else bpy.data.materials[o['mat0']]


# ------------------------------------------------------------------ what is outside the window
def street(path, w, spp, mood):
    """a small clay street seen through the serving window. Rendered with the same camera as the room"""
    s = reset(); day = mood == 'day'; r = rng_of('street')
    def gm(v, n): return ramp((v[:, 2] - 1.6) / 4., [(0, '#FBE3C0' if day else '#7A4A8C'), (.45, '#BFE3F6' if day else '#34366E'), (1, '#6FBAEA' if day else '#141A40')])
    sky = bb((.3, 5.6, 4.), (6., .05, 4.2), .02, 60); sky.col = gm(sky.v, None); obj(sky, 'Sky', glow('glow_sky', None, 1.), None)
    for i, (x, hh, col, roof) in enumerate(((-2.6, 2.3, '#F2B08A', '#B8452F'), (-1.05, 2.9, '#F6DC9A', '#2F7C86'), (.55, 2.1, '#A8D4B8', '#B8452F'), (1.95, 3.0, '#E99AA0', '#5A4A86'), (3.55, 2.4, '#F6E7C6', '#2B62B8'))):
        base = 2.65; hh *= .82; m = bb((x, 4.4, base + hh / 2), (.68, .2, hh / 2), .07, 20, .012, i); two_tone(m, col, .08); add(m, f'House_{i}')
        rf = bb((x, 4.3, base + hh + .1), (.82, .26, .12), .09, 14, .012, i + 9); two_tone(rf, roof, .1); add(rf, f'Roof_{i}')
        for kx in (-.3, .3):
            for kz in range(max(1, int(hh / .72))):
                zz = base + .42 + kz * .68
                fr = bb((x + kx, 4.17, zz), (.17, .04, .23), .03, 8); fr.paint('#FBF1DC'); add(fr, f'Wf_{i}_{kx}_{kz}')
                gl = bb((x + kx, 4.12, zz), (.11, .02, .17), .015, 6)
                lit = not day and r.random() < .65
                if lit: gl.paint('#FFCF78'); emit(gl, f'win_{i}_{kx}_{kz}', 2.4)
                else: gl.paint('#5C86B8'); add(gl, f'Wg_{i}_{kx}_{kz}', 'glaze', .8)
    if day:
        for i, (x, z, sc) in enumerate(((-1.7, 5.25, 1.), (2.5, 4.95, .7))):
            cl = union(.16, ell((x, 5., z), (.55 * sc, .12, .19 * sc)), ell((x - .28 * sc, 5., z + .1 * sc), (.28 * sc, .14, .2 * sc)), ell((x + .18 * sc, 5., z + .15 * sc), (.33 * sc, .14, .25 * sc)))
            solid(cl, (x - 1, 4.7, z - .4), (x + 1, 5.3, z + .6), .03, '#FFFFFF', f'Cloud_{i}', 'clay', None, .006, .03)
    else:
        emit(iso(cut(ell((2.3, 5.2, 4.95), (.3, .1, .3)), ell((2.18, 5.1, 5.05), (.27, .3, .27)), .02), (1.9, 4.9, 4.5), (2.8, 5.5, 5.4), .02).paint('#FFF0C0'), 'moon', 1.4)
        for i in range(26): emit(iso(ball((float(r.uniform(-2.6, 3.4)), 5.4, float(r.uniform(4.1, 5.6))), .022), (-3, 5.3, 4), (4, 5.5, 5.7), .02) if False else bb((float(r.uniform(-2.6, 3.4)), 5.4, float(r.uniform(4.1, 5.6))), (.018, .02, .018), .012, 4).paint('#FFF6DA'), f'star_{i}', 1.6)
    # a lamp post and a little tree
    lx = -2.05
    solid(union(.02, cyl((lx, 3.2, 2.5), (lx, 3.2, 3.9), .055, .045, .01), cyl((lx, 3.2, 3.85), (lx, 3.2, 3.98), .15, .1, .03)), (lx - .25, 2.95, 2.45), (lx + .25, 3.45, 4.05), .018, '#2B2A33', 'Post', 'metal', .3)
    emit(iso(ell((lx, 3.2, 4.14), (.16, .16, .19)), (lx - .2, 3., 3.9), (lx + .2, 3.4, 4.36), .018).paint('#FFD890'), 'postlamp', 1.2 if day else 6.)
    tx = 2.75
    solid(cyl((tx, 3.3, 2.5), (tx, 3.3, 3.3), .09, .06, .02), (tx - .2, 3.1, 2.45), (tx + .2, 3.5, 3.35), .02, '#7A4C32', 'Trunk')
    crown = union(.2, ell((tx, 3.3, 3.45), (.52, .4, .5)), ell((tx - .33, 3.3, 3.15), (.32, .3, .3)), ell((tx + .34, 3.3, 3.2), (.34, .3, .32)))
    solid(crown, (tx - .9, 2.8, 2.7), (tx + .9, 3.8, 4.1), .028, '#57A862' if day else '#2F6A5A', 'Crown', 'leaf', None, .035, .2)
    rl = bb((.3, 3.0, 2.62), (4.5, .1, .09), .05, 30); two_tone(rl, '#EDE4D6', .08); add(rl, 'Kerb')
    pv = bb((.3, 3.1, 2.0), (4.5, .05, .56), .03, 30); two_tone(pv, '#B7A9B8' if day else '#6B5C86', .1); add(pv, 'Pavement')
    rd = bb((.3, 3.0, 1.1), (4.5, .05, .4), .03, 30); two_tone(rd, '#7C7890' if day else '#3E3860', .1); add(rd, 'Road')
    bpy.context.view_layer.update()
    for o in bpy.context.scene.objects:   # lean back: what was drawn at height z is seen at that height on the wall
        if o.type == 'MESH':
            n = len(o.data.vertices); co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', co); c = co.reshape(-1, 3); c[:, 2] -= (c[:, 1] + o.location.y) * SE / CE; o.data.vertices.foreach_set('co', c.ravel()); o.data.update()
    daylight(mood)
    if not day: point('Post_glow', (lx, 2.9, 4.1), 40, '#FFC870', .15)
    camera_world(); render(path, w, int(w * FH / FW), spp)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; w, spp, what = int(a[0]), int(a[1]), a[2:] or ['day']; h = int(round(w * FH / FW))
    os.makedirs(OUTDIR, exist_ok=True)
    for mood in ('day', 'night'):
        if mood in what:
            scene(mood); json.dump(info(), open(os.path.join(OUTDIR, 'world.json'), 'w'), indent=1)
            render(os.path.join(OUTDIR, f'room-{mood}.png'), w, h, spp)
    if 'masks' in what:
        s = scene('day'); json.dump(info(), open(os.path.join(OUTDIR, 'world.json'), 'w'), indent=1)
        s.cycles.use_denoising = False
        for k in list(GROUPS):
            if GROUPS[k]: set_mask([k]); render(os.path.join(OUTDIR, f'mask-{k}.png'), w, h, 8)
    if 'street' in what:
        for mood in ('day', 'night'): street(os.path.join(OUTDIR, f'street-{mood}.png'), w, max(spp // 2, 12), mood)
