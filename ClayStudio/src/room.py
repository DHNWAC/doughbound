"""room.py : the night pizzeria, a cutaway room seen from above at an angle. This is the app's main screen.
The left wall is x=0, the right wall is y=0, the back corner is the origin and the floor runs to (W, -D)."""
from props import *
W, D, HT = 9.8, 9.8, 5.3; ELEV, AZ = 31., 45.
MARKS = {}     # named points and corners for the app (clock, frames, chalkboard, radio)
STATIONS = ('quick_bake', 'pizza_maker', 'dough_lab', 'ledger', 'pizza_nights', 'collection')
OUT = {}      # station -> list of Blender objects, for masks and hotspots
def bb(c, h, r=.03, n=5, wob=.0, seed=0):
    """one rounded block (brick, plank, stone) as a light mesh"""
    h = np.asarray(h, float); r = min(r, h.min() * .95); g = np.concatenate([[-1, -.97], np.linspace(-.9, .9, max(n - 4, 2)), [.97, 1]]); m = len(g); vs = []; fs = []; o = 0
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1): U, Q = np.meshgrid(g, g, indexing='ij'); p = np.zeros((m, m, 3)); p[..., a] = s; p[..., b] = U; p[..., d] = Q; f = grid_faces(m, m, off=o); vs.append(p.reshape(-1, 3)); fs.append(f if s > 0 else f[:, ::-1]); o += m * m
    p = np.concatenate(vs) * h; k = np.clip(p, -(h - r), h - r); q = k + r * unit(p - k); q = q + np.asarray(c, float)
    if wob: q = q + wob * np.stack([noise(q, 2.3, seed + i) for i in range(3)], 1)
    return Mesh(q, np.concatenate(fs))
def many(items): return join(items)
def put(m, name, kind, cl, station=None, gloss=None, scale=1., **mk):
    if gloss is not None: m.gloss[:] = gloss
    o = obj(m, name, mat(kind, scale, **{'print': 0, **mk}), cl)
    if station: OUT.setdefault(station, []).append(o)
    return o
def prop(parts, name, pos, rz, sc, cl, station=None, R=None):
    ps = [(n, m, k, mk if mk.get('glow') else {'print': .12, **mk}) for n, m, k, mk in parts]; before = set(bpy.data.objects); e = place(ps, name, pos, rot(0, 0, rz) if R is None else R, sc, cl, None, max(.6, sc))
    if station: OUT.setdefault(station, []).extend(o for o in bpy.data.objects if o not in before and o.type == 'MESH')
    return e
# ------------------------------------------------------------ walls and floor
BR = ['#7E3A34', '#96503E', '#6A3038', '#A2604A', '#54283A', '#84443A']
def brick_wall(axis, cl):
    """hand-laid bricks. axis 'x' = right wall (runs along x at y=0), 'y' = left wall"""
    r = rng_of('bricks', axis); L = W if axis == 'x' else D; bh, bl = .245, .66; ms = []; rows = int(HT / bh)
    for j in range(rows):
        z = (j + .5) * HT / rows; x = -(j % 2) * bl / 2
        while x < L:
            l = bl * r.uniform(.93, 1.07); a, b = max(x, .0), min(x + l, L)
            if b - a > .1:
                out = r.normal(.045, .014) + (r.random() < .05) * .035; c = ((a + b) / 2, -out + .02, z) if axis == 'x' else (out - .02, -(a + b) / 2, z); hx = ((b - a) / 2 - .017, .07, HT / rows / 2 - .016) if axis == 'x' else (.07, (b - a) / 2 - .017, HT / rows / 2 - .016); m = bb(c, hx, .028, 6, .013, int(r.integers(999))); col = lin(BR[int(r.integers(6))]) * r.uniform(.72, 1.18); n = noise(m.v, 6, int(r.integers(99))); m.col = np.clip(col * (1 + .22 * n)[:, None], 0, 1); m.paint('#D8B89A', step(.45, .75, noise(m.v, 3.1, 7)) * .3); m.paint('#2B1A20', step(.35, .8, noise(m.v, .9, 9)) * .45); ms.append(m)
            x += l
    put(join(ms), 'Bricks_' + axis, 'clay', cl, scale=1.1, rough=.86, wet=.6, fine=1.2)
    u, z = np.meshgrid(np.linspace(0, L, 200), np.linspace(0, HT, 110), indexing='ij'); d = .008 * fbm(np.stack([u, z], -1), 4, 3, 3) ; P = np.stack([u, -d - .012, z], -1) if axis == 'x' else np.stack([d + .012, -u, z], -1); f = grid_faces(200, 110); put(Mesh(P.reshape(-1, 3), f if axis == 'x' else f[:, ::1], lin('#6B5650') * (.7 + .25 * noise(P.reshape(-1, 3), 2.2, 2))[:, None]), 'Mortar_' + axis, 'clay', cl, rough=.95, fine=1.6)
def shell_(cl):
    t = .3; cap = lambda v, n: ramp(.5 + .4 * noise(v, 1.3, 3) + .2 * noise(v, 6, 4), [(0, '#5B3B32'), (1, '#9A6A4E')])
    for nme, c, h in (('Wall_right', (W / 2 - t / 2, t / 2, HT / 2 - .16), ((W + t) / 2, t / 2, HT / 2 + .16)), ('Wall_left', (-t / 2, -D / 2, HT / 2 - .16), (t / 2, D / 2, HT / 2 + .16))): m = bb(c, h, .045, 40, .012, 3); m.col = cap(m.v, None); put(m, nme, 'clay', cl, rough=.8)
    m = bb((W / 2, -D / 2, -.2), (W / 2, D / 2, .16), .05, 30, .01, 5); m.col = ramp(.5 + .5 * noise(m.v, 1.5, 2), [(0, '#2B1C24'), (1, '#4A3034')]); put(m, 'Floor_base', 'clay', cl)
    r = rng_of('planks'); ms = []; n = 17; w = W / n
    for i in range(n):
        y = 0.; 
        while y < D:
            l = min(r.uniform(2.6, 4.8), D - y); l = D - y if D - y - l < .8 else l; m = bb((w * (i + .5), -(y + l / 2), -.02 + r.normal(0, .004)), (w / 2 - .011, l / 2 - .01, .05), .016, 12, .003, i); s = int(r.integers(99)); g = noise(m.v * V(5.5, .55, 5), 1., s) + .45 * noise(m.v * V(17, 1.4, 5), 1., s + 1); m.col = np.clip(ramp(.5 + .42 * g, [(0, '#3D251C'), (.5, '#6B4330'), (1, '#93623F')]) * r.uniform(.72, 1.18), 0, 1); ms.append(m); y += l
    # finer planks so the grain shows
    put(join(ms), 'Floorboards', 'wood', cl, gloss=.45, rough=.6, wet=.34, fine=.7)
def stone_face(w, h, seed, hole=None):
    """irregular fitted stones on a flat panel (u right, v up, n out)"""
    nu, nv = int(w / .03), int(h / .03); u, v = np.meshgrid(np.linspace(0, w, nu), np.linspace(0, h, nv), indexing='ij'); r = rng_of('stone', seed); k = int(w * h * 3.4); pts = r.uniform(0, 1, (k, 2)) * V(w, h)
    for _ in range(6):   # spread the seeds so stones are similar in size
        g = r.uniform(0, 1, (4000, 2)) * V(w, h); i = np.argmin(((g[:, None] - pts[None]) ** 2).sum(-1), 1); pts = np.array([g[i == j].mean(0) if (i == j).any() else pts[j] for j in range(k)])
    q = np.stack([u, v], -1); q = q + .035 * np.stack([noise(q, 4, 1), noise(q, 4, 2)], -1); dd = np.sqrt(((q[..., None, :] - pts) ** 2).sum(-1)); o = np.argsort(dd, -1)[..., :2]; d1, d2 = np.take_along_axis(dd, o, -1).transpose(2, 0, 1); e = d2 - d1; hgt = .085 * step(.0, .13, e) * (1 + .12 * noise(q, 6, 4)) + .012 * fbm(q, 9, 2, 5); tone_ = r.uniform(0, 1, k)[o[..., 0]]; C = ramp(tone_ + .2 * noise(q, 5, 6), [(0, '#5E4A50'), (.35, '#8A6F66'), (.7, '#A78C78'), (1, '#6C5B66')]); C = C * (.35 + .65 * step(.02, .1, e))[..., None]; return u, v, hgt, C
def stone_panel(name, origin, eu, en, w, h, seed, cl, hole=None, station=None):
    u, v, d, C = stone_face(w, h, seed); P = V(*origin) + u[..., None] * V(*eu) + v[..., None] * V(0, 0, 1) + d[..., None] * V(*en); f = grid_faces(*u.shape)
    if hole: uu, vv = u.ravel()[f].mean(1), v.ravel()[f].mean(1); f = f[~hole(uu, vv)]
    if np.cross(V(*eu), V(0, 0, 1)) @ V(*en) < 0: f = f[:, ::-1]
    put(Mesh(P.reshape(-1, 3), f, C.reshape(-1, 3)), name, 'clay', cl, station, rough=.84, fine=1.)
# ------------------------------------------------------------ oven block
CX0, CX1, CY, CH = 1.25, 8.35, -3.35, 1.95; OX, OY, OR = 3.25, -1.72, 1.5
def oven_block(cl):
    s = 'quick_bake'; nx, nw = OX - .62, 1.24; hole = lambda u, v: (np.abs(u + CX0 - OX) < .62) & (v < 1.02 + .28 * np.sqrt(np.maximum(1 - ((u + CX0 - OX) / .62) ** 2, 0)))
    stone_panel('Stone_front', (CX0, CY, 0), (1, 0, 0), (0, -1, 0), CX1 - CX0, CH - .12, 1, cl, hole); stone_panel('Stone_side', (CX1, CY, 0), (0, 1, 0), (1, 0, 0), -CY, CH - .12, 2, cl); stone_panel('Stone_side_left', (CX0, CY, 0), (0, 1, 0), (-1, 0, 0), -CY, CH - .12, 4, cl)
    ins = [bb((OX, CY + 1.05, .62), (.75, .04, .75), .02), bb((OX - .66, CY + .5, .62), (.05, .55, .75), .02), bb((OX + .66, CY + .5, .62), (.05, .55, .75), .02), bb((OX, CY + .5, 1.36), (.75, .55, .06), .02)]; m = join(ins).paint('#33222A'); put(m, 'Wood_store', 'clay', cl)
    r = rng_of('logs'); lg = []
    for i, (x, z) in enumerate(((-.38, .17), (0, .16), (.38, .18), (-.2, .47), (.2, .48), (.0, .78))): rr = r.uniform(.155, .185); f = handmade(cyl((OX + x, CY - .06 - r.uniform(0, .14), z), (OX + x, CY + .95, z), rr, None, .025), .012, 5, .006, 16, i); m = iso(f, (OX + x - .25, CY - .3, z - .25), (OX + x + .25, CY + 1.0, z + .25), .021); end = step(-.92, -.98, m.normals()[:, 1]); rad = np.hypot(m.v[:, 0] - OX - x, m.v[:, 2] - z); m.col = ramp(.5 + .5 * noise(m.v * V(5, 1, 5), 2., i), [(0, '#3F2A22'), (1, '#7A5640')]); m.col = m.col * (1 - end[:, None]) + ramp(.5 + .5 * np.sin(rad * 95), [(0, '#B98552'), (1, '#DDB27A')]) * end[:, None]; lg.append(m)
    put(join(lg), 'Firewood', 'wood', cl, s)
    top = bb(((CX0 + CX1) / 2, CY / 2 - .02, CH - .06), ((CX1 - CX0) / 2 + .1, -CY / 2 + .09, .085), .05, 60, .012, 8); n = fbm(top.v, 1.7, 3, 4); top.col = ramp(.5 + .5 * n, [(0, '#7E5F50'), (.5, '#A98468'), (1, '#CDA984')]); top.paint('#3A2826', step(1.5, .7, np.hypot(top.v[:, 0] - OX, (top.v[:, 1] - OY + 1.1) * 1.3)) * .55); put(top, 'Worktop', 'clay', cl, None, .3, rough=.66)
    # dome with a deep mouth facing the front
    z0 = CH + .02; o = V(OX, OY, z0); dome = union(.12, ell(o + V(0, .05, .1), (OR, OR * .98, 1.62)), cyl(o + V(0, 0, -.02), o + V(0, 0, .22), OR + .04, None, .05)); arch = lambda w, h: (lambda p: np.where(p[..., 2] - z0 > h - w, np.hypot(p[..., 0] - OX, p[..., 2] - z0 - h + w) - w, np.maximum(np.abs(p[..., 0] - OX) - w, -(p[..., 2] - z0) - .3)))
    neck = both(arch(1.02, 1.27), lambda p: np.maximum(p[..., 1] - OY, OY - 1.42 - p[..., 1]), .02); body = union(.14, dome, neck); body = both(body, plane((0, 0, z0), (0, 0, -1)), .02); cav = lambda p: np.maximum(np.minimum(np.maximum(arch(.79, 1.02)(p), p[..., 1] - OY), ell(o + V(0, .05, .1), (1.28, 1.25, 1.2))(p)), z0 + .03 - p[..., 2]); dm = iso(handmade(cut(body, cav, .03), .022, 1.6, .006, 6, 3), (OX - 1.75, OY - 1.6, z0 - .05), (OX + 1.75, OY + 1.7, z0 + 1.9), .034)
    v = dm.v; dm.col = ramp(.5 + .45 * fbm(v, 1.5, 3, 5), [(0, '#6E3428'), (.45, '#9A5238'), (1, '#C07C56')]); q = v - o; inside = step(.045, .03, cav(v)); dm.paint('#8A5A48', inside); soot = np.exp(-((q[:, 0] / .75) ** 2 + ((q[:, 2] - 1.25) / .35) ** 2)) * (q[:, 1] < -.9); dm.paint('#2A1A1C', soot * .6); put(dm, 'Oven_dome', 'clay', cl, s, scale=1.4, rough=.7, wet=.5)
    vs = []; r = rng_of('arch')
    for i in range(13):
        a = np.pi * (i + .5) / 13; rr = .97; c = o + V(rr * np.cos(a), -1.5, .24 + rr * np.sin(a)); m = bb((0, 0, 0), (.175, .16, .098), .03, 7, .012, i); m.v = m.v @ rot(0, -np.degrees(a), 0).T + c; col = lin(BR[i % 6]) * r.uniform(.8, 1.15) ; m.col = np.clip(col * (1 + .25 * noise(m.v, 5, i))[:, None], 0, 1); m.paint('#231619', step(.25, -.12, np.hypot(m.v[:, 0] - OX, m.v[:, 2] - z0 - .24) - .8) * .75); vs.append(m)
    for sx in (-1, 1): m = bb(o + V(sx * .97, -1.5, .12), (.18, .165, .12), .03, 7, .01, 3); m.paint(BR[1]); vs.append(m)
    put(join(vs), 'Arch_bricks', 'clay', cl, s, rough=.85)
    fl = bb(o + V(0, -.6, .02), (.76, 1.1, .035), .02, 14, .004); fl.col = ramp(.5 + .5 * noise(fl.v, 3, 2), [(0, '#9A6E50'), (1, '#D2A57A')]); put(fl, 'Oven_floor', 'clay', cl, s)
    # chimney
    ch = [];
    for k in range(4):
        for (dx, dy, hx, hy) in ((0, -.36, .47, .11), (0, .36, .47, .11), (-.36, 0, .11, .26), (.36, 0, .11, .26)): m = bb(o + V(dx, .3 + dy, 1.5 + .2 * k), (hx, hy, .092), .025, 7, .01, k); m.col = np.clip(lin(BR[(k * 3 + int(dx * 9)) % 6]) * (.95 + .2 * noise(m.v, 5, k))[:, None], 0, 1); ch.append(m)
    cp = cut(box(o + V(0, .3, 2.36), (.62, .62, .07), .04), box(o + V(0, .3, 2.4), (.33, .33, .3), .03), .02); m = iso(handmade(cp, .008, 3), o + V(-.75, -.45, 2.2), o + V(.75, 1.05, 2.5), .025); m.col = ramp(.5 + .5 * noise(m.v, 3, 4), [(0, '#7E6458'), (1, '#B59A84')]); put(join(ch + [m]), 'Chimney', 'clay', cl, s, rough=.84)
    # fire
    rf = rng_of('room fire'); fl = []   # the fire sits on the side the camera can see through the mouth
    for k in range(26): t = rf.random(); a = np.pi * (.45 + .62 * t); q = rf.uniform(.72, .98); fl.append(flame(rf, rf.uniform(.42, .84), rf.uniform(.075, .125)).xf(o + V(1.02 * q * np.cos(a), -.05 + 1.0 * q * np.sin(a), .05), rot(0, 0, 45)))
    for k in range(9): fl.append(flame(rf, rf.uniform(.3, .56), rf.uniform(.06, .095)).xf(o + V(-.56 + rf.uniform(-.06, .06), -.95 + .1 * k, .05), rot(0, 0, 45)))
    lgs = [iso(handmade(curve([(a[0], a[1], .1), (b_[0], b_[1], .12)], [.075, .07], 3), .008, 6), V(-1.1, -1.1, -.02), V(.7, 1., .3), .022) for a, b_ in (((-.62, -.95), (-.5, -.1)), ((-.8, -.3), (-.2, .55)), ((-.4, .2), (.3, .75)))]; m = join(lgs).xf(o); m.col = ramp(.5 + .6 * noise(m.v, 7, 3), [(0, '#1E1418'), (.6, '#4A2018'), (1, '#E8641E')]); put(m, 'Burning_logs', 'wood', cl, s)
    e = obj(join(fl), 'Fire', glow('glow_fire', None, 5.), cl); OUT.setdefault(s, []).append(e)
    from gino import put_pizza
    b = set(bpy.data.objects); pr = bpy.data.objects.new('PIVOT_oven_pizza', None); cl.objects.link(pr); put_pizza('Oven_pizza', o + V(.12, -.86, .065), rot(0, 0, 40), .6, cl, pr, 'margherita'); OUT[s] += [x for x in bpy.data.objects if x not in b and x.type == 'MESH']
def maker(cl):
    s = 'pizza_maker'; z = CH + .03; from gino import put_pizza
    prop(peel(.72, 1.45, .95), 'Maker_peel', (6.35, -1.98, z), -118, 1.12, cl, s); b = set(bpy.data.objects); pr = bpy.data.objects.new('PIVOT_maker', None); cl.objects.link(pr); put_pizza('Maker_pizza', (6.33, -1.95, z + .085), rot(0, 0, 60), .74, cl, pr, 'eggplant'); OUT[s] += [x for x in bpy.data.objects if x not in b and x.type == 'MESH']
    r = rng_of('bowls')
    for i, (x, y, c, k, n, sc) in enumerate(((7.62, -2.55, '#3E6EA8', 'basil_small', 7, .75), (7.72, -1.6, '#E3D3B4', 'mushroom_cap', 5, .85), (7.55, -.68, '#5E8F7A', 'olive', 11, 1.), (5.2, -.62, '#C4532F', 'tomato_half', 6, .95))):
        R = .36; bowl = cut(both(ell((0, 0, .36), (R, R, .36)), plane((0, 0, .32), (0, 0, 1)), .02), ell((0, 0, .39), (R - .05, R - .05, .33)), .015); m = iso(handmade(bowl, .006, 4), (-.45, -.45, -.03), (.45, .45, .4), .016); two_tone(m, c); put(m.xf((x, y, z)), f'Bowl_{i}', 'glaze', cl, s); fill = []
        for j in range(n): a, q = r.uniform(0, 6.28), .2 * np.sqrt(r.random()); fill.append(getattr(T, k)(r).xf((x + q * np.cos(a), y + q * np.sin(a), z + .2 + .07 * r.random() + .05 * (1 - q / .2)), rot(r.uniform(-25, 25), r.uniform(-25, 25), r.uniform(0, 360)), sc * 1.25))
        put(join(fill), f'Filling_{i}', 'veg', cl, s)
    prop(oil_bottle(), 'Oil', (6.35, -.5, z), 0, .82, cl, s); prop(tomato_tin(), 'Tin', (5.85, -.52, z), 30, .72, cl, s)
def dough_station(cl):
    s = 'dough_lab'; x0, x1, y0, y1, h = 3.0, 4.35, -7.95, -4.35, 1.8; c = V((x0 + x1) / 2, (y0 + y1) / 2, 0)
    m = bb(c + V(0, 0, h / 2 - .06), ((x1 - x0) / 2 - .06, (y1 - y0) / 2 - .06, h / 2 - .06), .05, 40, .012, 3); m.col = ramp(.5 + .4 * noise(m.v, 1.6, 2) + .15 * noise(m.v, 7, 3), [(0, '#1F4A4E'), (1, '#3C7470')]); put(m, 'Counter_body', 'clay', cl, rough=.72)
    pn = [];
    for i in range(4):
        w = (y1 - y0 - .3) / 4; yy = y0 + .15 + w * (i + .5); k = bb((x1 - .05, yy, .92), (.045, w / 2 - .07, .62), .03, 12, .006, i); k.paint('#2D6260'); pn.append(k)
    k = bb((c[0], y0 + .05, .92), ((x1 - x0) / 2 - .16, .045, .62), .03, 12, .006, 7).paint('#2D6260'); put(join(pn + [k]), 'Counter_panels', 'clay', cl, rough=.72)
    ms = []; 
    for i in range(4): w = (x1 - x0 + .24) / 4; k = bb((x0 - .12 + w * (i + .5), c[1], h), (w / 2 - .006, (y1 - y0) / 2 + .13, .075), .03, 40, .004, i); g = noise(k.v * V(6, .6, 5), 1., i) + .45 * noise(k.v * V(18, 1.5, 5), 1., i + 5); k.col = np.clip(ramp(.5 + .45 * g, [(0, '#6E4227'), (.5, '#A56C3F'), (1, '#CE9A60')]) * (.92 + .1 * (i % 2)), 0, 1); k.paint('#F6EAD0', step(.1, .55, noise(k.v, 1.7, 21)) * (k.v[:, 2] > h + .05) * (k.v[:, 1] > -7) * .5); ms.append(k)
    put(join(ms), 'Counter_top', 'wood', cl, None, .4, rough=.6); z = h + .075
    prop(scales(), 'Scales', (c[0] - .02, -5.62, z), 62, .92, cl, s); prop(flour_sack(), 'Flour', (3.4, -4.62, z), 40, .86, cl, s)
    for i, (x, y, q) in enumerate(((3.92, -6.72, .26), (3.36, -6.85, .23), (3.75, -7.27, .24))): prop([dough_ball(q, i + 3)], f'Dough_{i}', (x, y, z), 0, 1., cl, s)
    rp = curve([(3.25, -7.55, z + .07), (4.15, -7.55, z + .07)], [.075, .075], 4); rp = union(.02, rp, cyl((3.05, -7.55, z + .07), (4.35, -7.55, z + .07), .032, None, .01)); m = iso(rp, (2.95, -7.7, z - .02), (4.45, -7.4, z + .18), .016); m.col = woody(0, 1.4)(m.v, None); put(m, 'Rolling_pin', 'wood', cl, s)
def desk(cl):
    s = 'ledger'; x1, y0, y1, h = 1.62, -9.3, -6.55, 1.62; cy = (y0 + y1) / 2; wd = lambda v, n: ramp(.5 + .4 * (noise(v * V(5, .7, 5), 1., 3) + .4 * noise(v * V(16, 1.8, 16), 1., 4)), [(0, '#3E2118'), (.5, '#6E3D27'), (1, '#945B38')]); ps = [bb((.86, cy, h), (.82, (y1 - y0) / 2, .07), .03, 40, .005, 1)] + [bb((x, y, h / 2 - .04), (.085, .085, h / 2 - .04), .03, 8, .006, 2) for x in (.24, 1.5) for y in (y0 + .14, y1 - .14)] + [bb((1.46, cy, h - .24), (.05, (y1 - y0) / 2 - .12, .17), .025, 20, .004, 4), bb((.86, y0 + .12, h - .24), (.62, .05, .17), .025, 14, .004, 4)]; m = join(ps); m.col = wd(m.v, None); put(m, 'Desk', 'wood', cl, s, .35); kn = join([iso(ball((1.545, y, h - .24), .045), (1.45, y - .08, h - .33), (1.64, y + .08, h - .15), .012) for y in (cy - .6, cy + .6)]).paint('#D9A441'); put(kn, 'Desk_knobs', 'metal', cl, s, .5); z = h + .07
    am = adding_machine() + [receipt([(0, .4, .84), (0, .47, 1.02), (0, .38, 1.22), (0, .16, 1.24), (0, .04, 1.1), (0, .1, .98)], .24)]; prop(am, 'Adding_machine', (.8, -7.55, z), 62, .92, cl, s); prop(closed_ledger(.5, .37), 'Ledger', (.92, -8.72, z), 74, .98, cl, s)
    ln = [union(.02, cyl((.42, -6.92, z), (.42, -6.92, z + .06), .2, .17, .02), curve([(.42, -6.92, z + .05), (.4, -6.95, z + .5), (.5, -7.05, z + .82), (.7, -7.14, z + .84)], [.03] * 4, 6))]; m = iso(ln[0], (.1, -7.4, z - .02), (1., -6.6, z + 1.), .018); m.paint('#C98F3A'); put(m, 'Lamp_stem', 'metal', cl, s, .5); sh = cut(cyl((.74, -7.16, z + .7), (.74, -7.16, z + .96), .27, .12, .03), cyl((.74, -7.16, z + .55), (.74, -7.16, z + .9), .25, .1, .02), .012); m = iso(sh, (.4, -7.5, z + .6), (1.08, -6.82, z + 1.05), .015); m.paint('#2F6B57'); put(m, 'Lamp_shade', 'glaze', cl, s); obj(iso(ball((.74, -7.16, z + .74), .085), (.6, -7.3, z + .6), (.88, -7.0, z + .88), .014).paint('#FFD890'), 'Lamp_bulb', glow('glow_bulb', None, 9.), cl)
def chair(cl, pos, rz, i):
    """bentwood cafe chair"""
    A = []; seat = union(.02, torus((0, 0, .98), .4, .045), cyl((0, 0, .95), (0, 0, .99), .39, None, .015)); A.append(iso(seat, (-.5, -.5, .88), (.5, .5, 1.08), .018)); leg = lambda a, b, c: tube([a, b, c], [.05, .045, .038], 9, 6); L = [leg((sx * .27, -.27, .96), (sx * .31, -.32, .5), (sx * .36, -.38, 0)) for sx in (-1, 1)] + [leg((sx * .26, .28, .96), (sx * .3, .35, .5), (sx * .34, .45, 0)) for sx in (-1, 1)]; ring = tube([(.31 * np.cos(a), .31 * np.sin(a), .55) for a in np.linspace(0, 6.283, 13)], [.024] * 13, 8, 4)
    back = lambda w, h, y0: tube([(-w, .3, .96), (-w * 1.08, .36 + y0, 1.35), (-w * .82, .43 + y0, 1.35 + h * .75), (0, .47 + y0, 1.35 + h), (w * .82, .43 + y0, 1.35 + h * .75), (w * 1.08, .36 + y0, 1.35), (w, .3, .96)], [.045] * 7, 9, 8); m = join(A + L + [ring, back(.37, .62, .0), back(.2, .36, .0)]); m.col = ramp(.5 + .5 * noise(m.v, 5, i), [(0, '#4A2320'), (1, '#8A4632')]); q = np.hypot(m.v[:, 0], m.v[:, 1]); m.paint('#D9B273', (q < .35) * (np.abs(m.v[:, 2] - .985) < .03) * (.75 + .25 * np.sign(np.sin(m.v[:, 0] * 70) * np.sin(m.v[:, 1] * 70)))); put(m.xf(pos, rot(0, 0, rz)), f'Chair_{i}', 'wood', cl, 'pizza_nights', .5, rough=.55, wet=.32)
def table(cl):
    s = 'pizza_nights'; c = V(7.05, -6.75, 0); h = 1.55; m = join([bb(c + V(0, 0, h), (.98, .98, .06), .03, 14, .004)] + [bb(c + V(sx * .8, sy * .8, h / 2), (.08, .08, h / 2), .025, 8, .004) for sx in (-1, 1) for sy in (-1, 1)] + [bb(c + V(0, sy * .8, h - .17), (.78, .04, .1), .02) for sy in (-1, 1)] + [bb(c + V(sx * .8, 0, h - .17), (.04, .78, .1), .02) for sx in (-1, 1)]); m.col = ramp(.5 + .4 * noise(m.v * V(1, 5, 5), 1.2, 3), [(0, '#4A2A1E'), (1, '#8A5636')]); put(m, 'Table', 'wood', cl, s, .3)
    n = 96; g = np.linspace(-1.2, 1.2, n); X, Y = np.meshgrid(g, g, indexing='ij'); lim = 1.02; ox, oy = np.maximum(np.abs(X) - lim, 0), np.maximum(np.abs(Y) - lim, 0); ov = np.hypot(ox, oy); zz = h + .078 + .006 * noise(np.stack([X, Y], -1), 3, 2) - 1.75 * ov ** 1.02 * step(0, .05, ov); fx = np.sign(X) * (lim + .1 * (1 - np.exp(-ox * 12)) + .035 * np.sin(Y * 11) * step(0, .15, ox)); fy = np.sign(Y) * (lim + .1 * (1 - np.exp(-oy * 12)) + .035 * np.sin(X * 11) * step(0, .15, oy)); P = np.stack([np.where(ox > 0, fx, X) + c[0], np.where(oy > 0, fy, Y) + c[1], zz], -1); k = 4.6; ck = ((np.floor(X * k + .5) + np.floor(Y * k + .5)) % 2); half = (np.floor(X * k + .5) % 2) * .5 + (np.floor(Y * k + .5) % 2) * .5; C = mix('#F2E4CC', '#C2332A', half * .96); m = sheet(P, .02, C); put(m, 'Checked_cloth', 'cloth', cl, s, 0., scale=.8); z = h + .09
    prop(wine_bottle('#23402F'), 'Wine', c + V(-.42, .38, z), 0, .82, cl, s)
    for i, (x, y) in enumerate(((-.62, -.42), (.5, .52))): prop(glass(), f'Glass_{i}', c + V(x, y, z), 0, .8, cl, s)
    prop(candle(), 'Candle', c + V(.05, .02, z), 0, .85, cl, s); b = set(bpy.data.objects); from gino import put_pizza
    pl = bb((0, 0, 0), (.1,) * 3); pr = bpy.data.objects.new('PIVOT_table', None); cl.objects.link(pr); m = iso(cyl((0, 0, 0), (0, 0, .045), .5, .54, .02), (-.6, -.6, -.03), (.6, .6, .08), .02).paint('#EADCC0'); put(m.xf(c + V(.3, -.42, z)), 'Plate', 'glaze', cl, s); put_pizza('Table_pizza', c + V(.3, -.42, z + .045), rot(0, 0, 100), .47, cl, pr, 'pepperoni'); OUT[s] += [x for x in bpy.data.objects if x not in b and x.type == 'MESH' and x not in OUT[s]]
    chair(cl, c + V(-1.62, -.12, 0), 82, 0); chair(cl, c + V(.15, 1.66, 0), -4, 1)
def wine_bottle(col='#2A1C2E', wax='#A8283A'):
    zz, rr = zip(*[(0, .2), (.05, .22), (.72, .22), (.9, .15), (1.0, .08), (1.32, .072)]); f = lambda p: np.maximum((np.hypot(p[..., 0], p[..., 1]) - np.interp(p[..., 2], zz, rr)) * .8, np.maximum(-p[..., 2], p[..., 2] - 1.32) + .01) - .008; return [S('Glass', f, (-.3, -.3, -.03), (.3, .3, 1.4), .016, col, 'glaze', .6, (.003, 4, .001, 9)), S('Wax', cyl((0, 0, 1.16), (0, 0, 1.4), .092, .088, .025), (-.13, -.13, 1.1), (.13, .13, 1.44), .012, wax, 'glaze'), S('Label', both(grow_(f, .012), lambda p: np.abs(p[..., 2] - .42) - .17, .006), (-.26, -.26, .2), (.26, .26, .64), .014, '#E8D6B0', 'clay')]
def demijohn(col='#2C5A48'): f = union(.1, ell((0, 0, .36), (.36, .36, .36)), cyl((0, 0, .6), (0, 0, .98), .1, .08, .02)); f = both(f, plane((0, 0, .02), (0, 0, -1)), .03); return [S('Glass', f, (-.45, -.45, -.03), (.45, .45, 1.05), .02, col, 'glaze', .6, (.004, 4, .001, 9)), S('Cork', cyl((0, 0, .95), (0, 0, 1.12), .07, .085, .02), (-.12, -.12, .9), (.12, .12, 1.17), .012, '#B98A54'), S('Wicker', both(grow_(f, .022), lambda p: p[..., 2] - .3 - .012 * np.sin(np.arctan2(p[..., 1], p[..., 0]) * 26) * np.sign(np.sin(p[..., 2] * 60)), .01), (-.45, -.45, -.04), (.45, .45, .4), .016, '#A87C46')]
def glass(): f = cut(cyl((0, 0, 0), (0, 0, .42), .15, .19, .02), cyl((0, 0, .06), (0, 0, .6), .12, .17, .02), .01); return [S('Tumbler', f, (-.25, -.25, -.02), (.25, .25, .46), .0115, '#5E86B8', 'glaze', .7, None), S('Drink', cyl((0, 0, .06), (0, 0, .25), .118, .142, .01), (-.2, -.2, .03), (.2, .2, .3), .013, '#7A1E34', 'glaze', .8, None)]
def candle(): return [S('Holder', union(.02, cyl((0, 0, 0), (0, 0, .05), .2, .19, .02), cyl((0, 0, .03), (0, 0, .16), .085, .08, .02)), (-.25, -.25, -.02), (.25, .25, .2), .0115, '#C98F3A', 'metal', .5), S('Wax', cyl((0, 0, .1), (0, 0, .5), .06, .055, .02), (-.1, -.1, .08), (.1, .1, .54), .01, '#F4E8CE', 'cheese'), ('Flame', flame(rng_of('candle'), .19, .035).xf((0, 0, .5)), 'clay', dict(glow=9.))]
def gallery(cl):
    """six frames with blank dark insets: the app shows the cook's own pizzas in them"""
    s = 'collection'; fr = [(5.5, 3.72, .6, .7), (6.86, 4.0, .58, .44), (6.86, 2.78, .58, .58), (8.12, 3.8, .5, .62), (8.12, 2.42, .5, .54), (9.2, 3.2, .42, .56)]; MARKS['frames'] = []
    for i, (x, z, w, h) in enumerate(fr):
        f = cut(box((x, -.17, z), (w + .1, .075, h + .1), .035), box((x, -.27, z), (w, .1, h), .012), .015); m = iso(handmade(f, .005, 3, .001, 12, i), (x - w - .2, -.3, z - h - .2), (x + w + .2, -.05, z + h + .2), .021); m.col = woody(0, 1.2, (['#8A5630', '#4E2A20', '#B07F3E'][i % 3], ['#B0774A', '#6E3E2C', '#D2A45A'][i % 3], ['#5A3420', '#331A16', '#80561F'][i % 3]))(m.v, None); put(m, f'Frame_{i}', 'wood', cl, s, .4); y = -.178; P = np.array([[[x - w * 1.03, y, z - h * 1.03], [x - w * 1.03, y, z + h * 1.03]], [[x + w * 1.03, y, z - h * 1.03], [x + w * 1.03, y, z + h * 1.03]]]); put(Mesh(P.reshape(-1, 3), grid_faces(2, 2), lin('#2A2030')), f'Inset_{i}', 'clay', cl, s, rough=.95, dent=0); MARKS['frames'].append([(x - w, y, z + h), (x + w, y, z + h), (x + w, y, z - h), (x - w, y, z - h)])
def dressing(cl):
    # bottle shelf and clock on the left wall
    m = join([bb((.42, -3.1, 3.55), (.4, 1.65, .06), .03, 26, .005)] + [bb((.24, y, 3.36), (.22, .06, .15), .03, 6) for y in (-4.4, -1.8)]); m.col = woody(1, .6)(m.v, None); put(m, 'Bottle_shelf', 'wood', cl)
    for i, (y, f, sc) in enumerate(((-4.4, lambda: demijohn(), .88), (-3.86, lambda: wine_bottle('#3A1E30', '#C23A40'), .7), (-3.46, lambda: wine_bottle('#2B4A34', '#D9A441'), .77), (-3.04, lambda: wine_bottle('#5A3A1E', '#2F4F92'), .68))): prop(f(), f'Shelf_bottle_{i}', (.42, y, 3.61), 30 * i, sc, cl)
    prop(radio(), 'Radio', (.44, -2.12, 3.61), 90, .92, cl, 'radio')
    cy, cz, cr = -5.72, 4.02, .62; f = union(.02, cyl((.04, cy, cz), (.2, cy, cz), cr + .14, cr + .12, .04)); f = cut(f, cyl((.17, cy, cz), (.5, cy, cz), cr, None, .01), .01); m = iso(handmade(f, .005, 3), (0, cy - .9, cz - .9), (.3, cy + .9, cz + .9), .022); m.col = woody(2, .8, ('#5A3020', '#8A5030', '#3A1C16'))(m.v, None); put(m, 'Clock_case', 'wood', cl, 'clock', .4); q = np.linspace(0, 1, 12)[:, None]; a = np.linspace(0, 6.283, 72, endpoint=False)[None]; P = np.stack(np.broadcast_arrays(.178, cy + (cr + .01) * q * np.cos(a), cz + (cr + .01) * q * np.sin(a)), -1); m = disc(P, .012, lin('#F1E2C2')); put(m, 'Clock_face', 'clay', cl, 'clock')
    hd = []
    for i in range(12): k = 6.28318 * i / 12; big = i % 3 == 0; t = bb((0, 0, 0), (.012, .024 if big else .014, .062 if big else .04), .008); t.v = t.v @ rot(np.degrees(k), 0, 0).T + V(.196, cy + (cr - .1) * -np.sin(k), cz + (cr - .1) * np.cos(k)); hd.append(t)
    put(join(hd).paint('#2A1C24'), 'Clock_marks', 'clay', cl, 'clock'); MARKS['clock'] = dict(centre=(.2, cy, cz), twelve=(.2, cy, cz + cr), three=(.2, cy + cr, cz))
    # blank chalkboard for the next pizza night
    y0, y1, z0, z1 = -9.35, -6.85, 3.02, 4.5; yc, zc, hy, hz = (y0 + y1) / 2, (z0 + z1) / 2, (y1 - y0) / 2, (z1 - z0) / 2; f = union(.01, cut(box((.13, yc, zc), (.08, hy + .1, hz + .1), .03), box((.24, yc, zc), (.1, hy, hz), .012), .012), box((.24, yc, z0 - .09), (.13, hy * .8, .03), .02)); m = iso(handmade(f, .005, 3), (0, y0 - .2, z0 - .2), (.42, y1 + .2, z1 + .2), .025); m.col = woody(1, 1., ('#7A4A2C', '#A06A40', '#4E2C1A'))(m.v, None); put(m, 'Board_frame', 'wood', cl, 'chalkboard', .3); Y, Z = np.meshgrid(np.linspace(y0 - .03, y1 + .03, 90), np.linspace(z0 - .03, z1 + .03, 60), indexing='ij'); q = np.stack([Y, Z], -1); m = Mesh(np.stack([.178 + 0 * Y, Y, Z], -1).reshape(-1, 3), grid_faces(90, 60), lin('#26313A') * np.ones((5400, 3))); m.paint('#8E979A', step(.1, .9, fbm(q @ np.array([[.8, .6], [-.25, .33]]), 2.2, 3, 5)).ravel() * .16); put(m, 'Board_slate', 'clay', cl, 'chalkboard', rough=.95, dent=.1); MARKS['chalkboard'] = [(.178, y0, z1), (.178, y1, z1), (.178, y1, z0), (.178, y0, z0)]
    put(join([bb((.27, yc + d, z0 - .04), (.02, .07, .018), .012) for d in (-.5, -.28)]).paint('#F4E8CE'), 'Chalk', 'clay', cl, 'chalkboard')
    # lantern on the right wall, counter bell
    lx, lz = 9.25, 4.55; f = union(.015, cyl((lx, -.02, lz), (lx, -.1, lz), .13, None, .02), curve([(lx, -.08, lz), (lx, -.3, lz + .1), (lx, -.42, lz)], [.028] * 3, 5), cyl((lx, -.42, lz - .06), (lx, -.42, lz + .02), .2, .07, .02), cyl((lx, -.42, lz - .5), (lx, -.42, lz - .44), .13, .15, .02), *[cyl((lx + .14 * np.cos(k), -.42 + .14 * np.sin(k), lz - .46), (lx + .15 * np.cos(k), -.42 + .15 * np.sin(k), lz - .05), .014, None, .004) for k in np.linspace(0, 6.283, 7)[:-1]]); put(iso(f, (lx - .25, -.68, lz - .56), (lx + .25, .02, lz + .2), .0155).paint('#5A4032'), 'Lantern', 'metal', cl, None, .4); obj(iso(ell((lx, -.42, lz - .26), (.085, .085, .13)), (lx - .12, -.54, lz - .42), (lx + .12, -.3, lz - .1), .016).paint('#FFC878'), 'Lantern_light', glow('glow_lantern', None, 9.), cl)
    prop(bell(), 'Counter_bell', (4.12, -4.72, 1.875), 0, 1., cl, 'bell')
    # wine crate on the floor by the right wall, plants, menu tickets, garlic
    bx, by = 8.95, -1.15; ps = [bb((bx + sx * .62, by, .5), (.045, .74, .46), .02, 8) for sx in (-1, 1)] + [bb((bx, by + sy * .72, z), (.62, .04, .13), .02, 10) for sy in (-1, 1) for z in (.2, .5, .8)] + [bb((bx, by, .08), (.6, .7, .04), .02, 6)]; m = join(ps); m.col = woody(0, 1.1)(m.v, None); put(m, 'Wine_crate', 'wood', cl)
    for i in range(6): prop(wine_bottle(['#2A3F30', '#4A2432', '#33302A'][i % 3], ['#C23A40', '#D9A441', '#C23A40', '#E8D6B0'][i % 4]), f'Crate_bottle_{i}', (bx - .32 + .32 * (i % 3), by - .32 + .64 * (i // 3), .12), 0, .84, cl)
    prop(basil(), 'Basil_pot', (1.62, -2.86, CH + .03), 0, .62, cl); prop(plant(), 'Floor_plant', (9.05, -3.55, 0), 0, 1.15, cl); prop(garlic_braid(), 'Garlic', (.22, -1.2, 4.75), 90, .9, cl)
    # festoon lights along both walls
    bl = []; wires = []
    for ax in 'xy':
        L = W if ax == 'x' else D; n = 4
        for k in range(n):
            a, b = L * k / n, L * (k + 1) / n; pt = []
            for t in np.linspace(0, 1, 9): u = a + (b - a) * t; z = HT - .12 - .62 * 4 * t * (1 - t) * .55; pt.append((u, -.2, z) if ax == 'x' else (.2, -u, z))
            wires.append(tube(pt, [.018] * 9, 6, 3))
            for t in (.17, .5, .83): i = t * 8; q = V(*pt[int(i)]) * (1 - i % 1) + V(*pt[min(int(i) + 1, 8)]) * (i % 1); wires.append(iso(cyl(q - V(0, 0, .13), q, .042, None, .01), q - V(.07, .07, .16), q + V(.07, .07, .03), .014)); bl.append(iso(ell(q - V(0, 0, .2), (.075, .075, .095)), q - V(.1, .1, .32), q + V(.1, .1, -.08), .0165).paint('#FFC766')); BULBS.append(q - V(0, 0, .2))
    put(join(wires).paint('#1E1620'), 'Festoon_wire', 'clay', cl); obj(join(bl), 'Festoon_bulbs', glow('glow_festoon', None, 6.), cl)
BULBS = []
def radio():
    """old tabletop radio: arched wooden case, cloth grille, round dial with a warm window"""
    case = both(box((0, 0, .36), (.5, .22, .36), .1), lambda p: np.where(p[..., 2] > .3, np.hypot(p[..., 0] / .52, (p[..., 2] - .3) / .45) - 1, -1) * .4, .03); f = cut(case, union(0, cyl((-.17, -.17, .37), (-.17, -.4, .37), .2, None, .01), cyl((.25, -.17, .42), (.25, -.4, .42), .145, None, .01)), .012); feet = union(0, *[box((x, 0, .01), (.06, .19, .03), .015) for x in (-.36, .36)]); out = [S('Case', union(.01, f, feet), (-.6, -.3, -.04), (.6, .3, .8), .0135, woody(0, 1.3, ('#8A4A28', '#B5703F', '#552A18')), 'wood', .6, (.004, 3, .001, 12)), S('Grille', cyl((-.17, -.12, .37), (-.17, -.185, .37), .205, None, .005), (-.4, -.22, .14), (.06, -.08, .6), .0105, lambda v, n: ramp(.5 + .5 * np.sin(v[:, 0] * 150) * np.sin(v[:, 2] * 150), [(0, '#8A6A40'), (1, '#D8BC86')]), 'cloth', 0, None), S('Bezels', union(0, torus((-.17, -.215, .37), .2, .018, rot(90, 0, 0)), torus((.25, -.215, .42), .145, .018, rot(90, 0, 0)), cyl((.16, -.2, .16), (.16, -.29, .16), .045, .04, .012), cyl((.34, -.2, .16), (.34, -.29, .16), .045, .04, .012)), (-.42, -.32, .08), (.42, -.15, .62), .0105, '#D9A441', 'metal', .5, None), ('Dial', iso(cyl((.25, -.14, .42), (.25, -.19, .42), .148, None, .005), (.08, -.22, .25), (.42, -.1, .59), .0105).paint('#FFC870'), 'clay', dict(glow=1.7)), ('Dial_needle', tube([(.25, -.198, .42), (.285, -.2, .48), (.31, -.198, .53)], [.012, .009, .004], 7, 4).paint('#A8281C'), 'clay', {})]
    for k in np.linspace(-2.1, 2.1, 9): c = V(.25 + .115 * np.sin(k), -.192, .42 + .115 * np.cos(k)); out.append((f'Tick_{k:.1f}', iso(ell(c, (.008, .006, .008)), c - .015, c + .015, .0045).paint('#4A2418'), 'clay', {}))
    return out
def bell(): return [S('Bell_base', cyl((0, 0, 0), (0, 0, .06), .2, .185, .02), (-.25, -.25, -.02), (.25, .25, .1), .0115, '#3A2420', 'wood'), S('Bell_dome', union(.01, both(ell((0, 0, .06), (.18, .18, .17)), plane((0, 0, .075), (0, 0, -1)), .01), cyl((0, 0, .2), (0, 0, .27), .025, .03, .01)), (-.22, -.22, .04), (.22, .22, .3), .0105, '#D9A441', 'metal', .7)]
def plant():
    """rubber plant in a glazed pot"""
    r = rng_of('rubber'); pot = cut(cyl((0, 0, 0), (0, 0, .62), .3, .42, .04), cyl((0, 0, .52), (0, 0, .9), .36, None, .02), .015); out = [S('Pot', pot, (-.5, -.5, -.03), (.5, .5, .7), .02, '#2F4F92', 'glaze'), S('Soil', ell((0, 0, .55), (.37, .37, .05)), (-.42, -.42, .46), (.42, .42, .64), .025, '#3A241A', 'nut')]; ls = []; st = []
    for k, (a0, lean, h) in enumerate(((.4, .25, 1.7), (2.4, .4, 1.35), (4.4, .32, 1.5))):
        top = V(lean * np.cos(a0), lean * np.sin(a0), .5 + h); st.append(tube([(0, 0, .5), (top[0] * .4, top[1] * .4, .5 + h * .55), top], [.04, .034, .018], 8, 7).paint('#6E5236'))
        for i in range(8): f = .25 + .75 * i / 7; c = V(top[0] * f * .8, top[1] * f * .8, .5 + h * f); b = a0 + i * 2.4 + r.uniform(-.3, .3); R = rot(0, 0, np.degrees(b)) @ rot(0, -30 + r.uniform(-14, 14) - 22 * (f > .9), 0); L = r.uniform(.5, .64) * (1.1 - .3 * f); ls.append(T.leaf(r, L, L * .46, cols=('#23573A', '#4E8A55', '#173E2C'), curl=1., nu=18, nv=11, th=.02).xf(c + R @ V(L * .5, 0, 0), R))
    m = join(ls); m.gloss[:] = .7; return out + [('Stems', join(st), 'wood', {}), ('Leaves', m, 'leaf', {})]
# ------------------------------------------------------------ light: warm fire, dusk everywhere else
def point(n, p, w, c, r=.2, cl=None, group=None):
    l = bpy.data.lights.new(n, 'POINT'); l.energy = w; l.color = lin(c); l.shadow_soft_size = r; o = bpy.data.objects.new(n, l); o.location = p; cl.objects.link(o)
    if group: o.lightgroup = group
    return o
def lights(mood='night', only=None):
    """night: fire is the main light, warm lamps on each station, plum and indigo everywhere else"""
    c = coll('Lighting'); T_ = V(W / 2, -D / 2, 1.); o = V(OX, OY, CH); L = []
    if only in (None, 'fire'):
        k = .55 if mood == 'day' else 1.
        point('Fire_inside', o + V(.05, -.1, .82), 120 * k, '#FF7E28', .25, c); point('Fire_mouth', o + V(0, -1.3, .7), 34 * k, '#FF8A34', .18, c); area('Fire_throw', o + V(0, -1.7, .7), o + V(.6, -4.8, -1.5), .9, 210 * k, '#FF7A2A', c); point('Fire_spill', o + V(.2, -2.5, .7), 40 * k, '#FF7A30', .5, c)
    if only: return
    if mood == 'day':
        l = bpy.data.lights.new('Sun', 'SUN'); l.energy = 4.2; l.color = lin('#FFD9A0'); l.angle = .035; so = bpy.data.objects.new('Sun', l); so.location = (12, -14, 12); c.objects.link(so); aim(so, (3.2, -2.2, 0)); area('Sky', (W / 2 + 1, -D / 2 - 1, 13), T_, 10, 1500, '#B9CDF5', c); area('Bounce', (14, -14, 6), T_, 8, 900, '#FFE3C4', c); k = .35
    else: area('Dusk_sky', (W / 2 + 1, -D / 2 - 1, 13), T_, 9, 1050, '#5A55DC', c); area('Dusk_front', (14, -14, 7), T_, 7, 900, '#7A62E0', c); area('Warm_key', (3.4, -11.5, 9.5), (4.6, -4.4, 1.4), 2.6, 170, '#FFC08C', c); k = 1.
    point('Desk_lamp', (.8, -7.2, 2.28), 34 * k, '#FFC070', .08, c); point('Candle', (7.1, -6.73, 2.35), 26 * k, '#FFA850', .06, c); point('Lantern', (9.25, -.55, 4.28), 62 * k, '#FF9E48', .1, c)
    area('Desk_pool', (2.6, -8.9, 5.6), (.7, -7.9, 1.9), .8, 130 * k, '#FFC890', c); area('Table_pool', (7.0, -7.4, 6.), (7.05, -6.7, 1.5), .9, 200 * k, '#FFC78A', c); area('Gallery_light', (7.1, -2.4, 5.7), (7.2, 0, 3.), 1.5, 90 * k, '#FFC088', c, .5); area('Dough_pool', (4.4, -6.7, 6.), (3.6, -6., 1.8), .9, 190 * k, '#FFD2A0', c); area('Maker_pool', (7.0, -3.2, 5.4), (6.5, -1.6, 2.), .9, 150 * k, '#FFCF98', c); area('Board_light', (2.6, -7.6, 5.4), (0, -7.6, 3.7), .8, 45 * k, '#FFD0A0', c)
    for i, p in enumerate(BULBS[1::3]): point(f'Festoon_{i}', p + (V(0, -.12, 0) if p[1] > -.3 else V(.12, 0, 0)), 5. * k, '#FFAE58', .08, c)
def frame_cam():
    cam = camera(ELEV, (W / 2, -D / 2, 1.2), 17, AZ, None, 40, 'Room_camera'); return cam
def scene(mood='night'):
    OUT.clear(); BULBS.clear(); MARKS.clear(); s = reset(); s.world.node_tree.nodes['Background'].inputs[0].default_value = (*lin('#4A3CB0' if mood == 'night' else '#B8C8F0'), 1); s.world.node_tree.nodes['Background'].inputs[1].default_value = .17 if mood == 'night' else .5
    r = coll('Room'); t = time.time()
    for n, f in (('Walls', lambda c: (brick_wall('x', c), brick_wall('y', c), shell_(c))), ('Quick_bake', oven_block), ('Pizza_maker', maker), ('Dough_lab', dough_station), ('Ledger', desk), ('Pizza_nights', table), ('Collection', gallery), ('Dressing', dressing)): f(coll(n, r))
    lights(mood); frame_cam(); fit_frame(dict(margin=.022), 2400, 1800); s.camera.data.shift_y = 0; log('room built', f'{time.time()-t:.0f}s', len(bpy.data.objects), 'objects', sum(len(m.polygons) for m in bpy.data.meshes), 'faces'); return s
def info():
    """where everything is, as fractions of the picture from its top-left corner"""
    sc = bpy.context.scene; cam = sc.camera; bpy.context.view_layer.update(); inv = np.array(cam.matrix_world.inverted()); S_ = cam.data.ortho_scale
    def pj(p): p = np.atleast_2d(np.asarray(p, float)); q = p @ inv[:3, :3].T + inv[:3, 3]; return np.stack([.5 + q[:, 0] / S_, .5 - q[:, 1] / (S_ * .75)], 1)
    def hull(P):
        P = P[np.lexsort((P[:, 1], P[:, 0]))]
        def half(Q):
            h = []
            for p in Q:
                while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
                h.append(p)
            return h[:-1]
        return np.array(half(P) + half(P[::-1]))
    R4 = lambda a: np.round(np.asarray(a, float), 4).tolist(); st = {}
    for k, obs in OUT.items():
        pts = []
        for o in obs:
            n = len(o.data.vertices); co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', co); M = np.array(o.matrix_world); pts.append(pj(co.reshape(-1, 3)[::3] @ M[:3, :3].T + M[:3, 3]))
        P = np.concatenate(pts); h = hull(P); lo, hi = P.min(0), P.max(0)
        while len(h) > 26: a = np.abs(np.cross(np.roll(h, -1, 0) - h, np.roll(h, 1, 0) - h)); h = np.delete(h, a.argmin(), 0)
        st[k] = dict(box=R4([*lo, *hi]), centre=R4((lo + hi) / 2), outline=R4(h), label=R4([(lo[0] + hi[0]) / 2, hi[1] + .012]))
    mk = {k: ([R4(pj(f)) for f in v] if k == 'frames' else {a: R4(pj(b)[0]) for a, b in v.items()} if isinstance(v, dict) else R4(pj(v))) for k, v in MARKS.items()}
    return dict(width=2400, height=1800, stations={k: st[k] for k in STATIONS}, extras={k: v for k, v in st.items() if k not in STATIONS}, frames_order='tl,tr,br,bl', **mk)
def set_mask(names):
    """only the named objects show, in white, still hidden by whatever stands in front of them"""
    on = {o.name for k in names for o in OUT[k]}; w = glow('flat_white', None, 1.)
    if not w.get('flat'): nt = w.node_tree; e = [n for n in nt.nodes if n.type == 'EMISSION'][0]; [nt.links.remove(l) for l in list(e.inputs[0].links)]; e.inputs[0].default_value = (1, 1, 1, 1); w['flat'] = 1
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            if 'mat0' not in o: o['mat0'] = o.data.materials[0].name
            o.is_holdout = o.name not in on; o.data.materials[0] = w if o.name in on else bpy.data.materials[o['mat0']]
def clear_mask():
    for o in bpy.context.scene.objects:
        if o.type == 'MESH' and 'mat0' in o: o.is_holdout = False; o.data.materials[0] = bpy.data.materials[o['mat0']]
def glow_only(path, w, h, spp, keep):
    """light from one source alone, as colour with brightness in the alpha, to lay over the room"""
    s = bpy.context.scene; s.world.node_tree.nodes['Background'].inputs[1].default_value = 0
    for o in list(s.objects):
        if o.type == 'LIGHT': bpy.data.objects.remove(o)
    for m in bpy.data.materials:
        if m.name.startswith('glow_') and m.name not in keep: [setattr(n.inputs[1], 'default_value', 0) for n in m.node_tree.nodes if n.type == 'EMISSION']
    if 'glow_fire' in keep: lights(only='fire')
    else: q = MARKS_RADIO(); point('Radio_light', q, 7, '#FFB860', .06, s.collection)
    a = render(path, w, h, spp).astype(np.float32); L = a[..., :3].max(-1); k = np.clip((L - 10) / 245, 0, 1); c = a[..., :3] / np.maximum(L, 1)[..., None] * 255; write_png(path, np.concatenate([c, (k * a[..., 3])[..., None]], 2).round().clip(0, 255).astype(np.uint8))
def MARKS_RADIO(): return V(.86, -1.9, 4.0)
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; w, spp, what = int(a[0]), int(a[1]), a[2:] or ['room']; h = w * 3 // 4; out = os.path.join(ART, 'room') if w == 2400 else os.path.join(STUDIO, 'qa', 'preview', 'room'); mood = 'day' if what == ['day'] else 'night'; scene(mood)
    os.makedirs(out, exist_ok=True); json.dump(info(), open(os.path.join(out, 'room.json'), 'w'), indent=1)
    if 'blend' in what: save_blend(os.path.join(STUDIO, 'blend', 'room.blend'))
    if mood == 'day' or 'room' in what: render(os.path.join(out, 'room-day.png' if mood == 'day' else 'room.png'), w, h, spp)
    if 'masks' in what:
        s = bpy.context.scene; s.cycles.use_denoising = False; vt, lk = s.view_settings.view_transform, s.view_settings.look; s.view_settings.look = 'None'; s.view_settings.view_transform = 'Standard'
        for k in list(OUT): set_mask([k]); render(os.path.join(out, 'mask-' + k + '.png'), w, h, 12)
        clear_mask(); s.cycles.use_denoising = True; s.view_settings.view_transform = vt; s.view_settings.look = lk
    if 'glow' in what: glow_only(os.path.join(out, 'room-glow.png'), w, h, spp, ('glow_fire',))
    if 'radio' in what: glow_only(os.path.join(out, 'radio-glow.png'), w, h, max(spp // 2, 16), ('glow_Dial',))
