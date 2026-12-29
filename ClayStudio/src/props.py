"""props.py : the kitchen objects. Each returns a list of parts (name, Mesh, material name, material options).
Every object faces -Y, stands on z=0 and is about 1 to 2 units wide."""
from look import *
import toppings as T
WOOD, WOOD2, WOOD3 = '#A86F3C', '#C98F55', '#6E4122'
def S(name, f, lo, hi, res, paint, mt='clay', gloss=None, hand=(.008, 2.2, .0025, 9), seed=0, **mk):
    """sculpt one part. paint = colour, or function(verts, normals) -> colours"""
    g = f if hand is None else handmade(f, hand[0], hand[1], hand[2], hand[3], seed_of(name) % 999 + seed); m = iso(g, lo, hi, res)
    if callable(paint): m.col = np.clip(paint(m.v, m.normals()), 0, 1)
    else: two_tone(m, paint)
    if gloss is not None: m.gloss[:] = gloss
    return (name, m, mt, mk)
def two_tone(m, c, amt=.1, s=2.3):
    """a colour that is slightly lighter on the raised parts, like handled clay"""
    n = noise(m.v, s, 11); c = lin(c); m.col = np.clip(c * (1 + amt * n[:, None]) + .012 * np.maximum(n, 0)[:, None], 0, 1); return m
def tone(c, amt=.1, s=2.3): return lambda v, n: np.clip(lin(c) * (1 + amt * noise(v, s, 11)[:, None]), 0, 1)
def woody(axis=0, s=1., base=(WOOD, WOOD2, WOOD3), seed=3):
    def f(v, n):
        k = np.array([9., 9., 9.]) * s; k[axis] = .9 * s; a = noise(v * k, 1., seed); b = noise(v * k * 2.7, 1., seed + 1); ring = np.sin((a * 2.2 + b * .4) * 5); t = .5 + .28 * ring + .3 * b; C = ramp(t, [(0, base[2]), (.42, base[0]), (1, base[1])]); return C * (1 + .08 * noise(v, 2., seed + 2))[:, None]
    return f
def sheet_part(name, P, th, col, mt='clay', gloss=0., **mk): m = sheet(P, th); m.paint(col) if not callable(col) else setattr(m, 'col', col(m.v, m.normals())); m.gloss[:] = gloss; return (name, m, mt, mk)
def place(parts, name, pos=(0, 0, 0), R=np.eye(3), sc=1., cl=None, parent=None, mscale=None):
    """put a prop in the scene under one named handle, so it can be moved as a whole"""
    c = coll(name, cl); e = bpy.data.objects.new('PIVOT_' + name, None); e.empty_display_size = .2; c.objects.link(e); e.location = pos
    from mathutils import Matrix
    e.rotation_euler = Matrix(np.asarray(R).tolist()).to_euler(); e.scale = (sc,) * 3
    if parent is not None: e.parent = parent
    for n, m, k, mk in parts:
        mk = dict(mk); g = mk.pop('glow', None); em = glow('glow_' + n, None, g) if g else mat(k, mk.pop('scale', mscale or 1.), **mk); o = obj(m, name + '_' + n, em, c); o.parent = e
    return e
def moved_parts(parts, pos=(0, 0, 0), R=np.eye(3), sc=1.): return [(n, m.xf(pos, R, sc), k, mk) for n, m, k, mk in parts]
def rbox(w, d, h, r=.06, c=(0, 0, 0)): return box((c[0], c[1], c[2] + h / 2), (w / 2, d / 2, h / 2), r)

# ------------------------------------------------------------ peel
def peel(blade=.62, length=1.05, handle=1.1):
    """worn wooden peel lying flat, blade centred on the origin, handle along +x"""
    def f(p):
        q = p.copy(); x, y, z = q[..., 0], q[..., 1], q[..., 2]; w = blade * (1 - .1 * step(.1, -length * .6, x)); a = np.stack([np.maximum(np.abs(x) - length * .5 + .22, 0), np.maximum(np.abs(y) - w + .22, 0)], -1); d2 = np.linalg.norm(a, axis=-1) - .22; edge = .05 - .022 * step(-length * .3, -length * .52, x); d = np.maximum(d2, np.abs(z - .05) - edge * .5); return d - .012
    h = curve([(length * .42, 0, .055), (length * .5 + handle * .3, .02, .06), (length * .5 + handle * .75, -.015, .06), (length * .5 + handle, 0, .06)], [.17, .068, .064, .085], 6); g = union(.12, f, h); g = cut(g, cyl((length * .5 + handle - .02, 0, -.2), (length * .5 + handle - .02, 0, .3), .03, None, .004), .012)
    def col(v, n): C = woody(0, 1.)(v, n); fl = step(.15, .55, noise(v, 5, 5)) * (n[:, 2] > .6) * .28; C = mix_(C, '#F3E3C2', fl); sc_ = step(.4, .62, noise(v * V(2.2, 7, 1), 1, 8)) * .55 * (np.abs(v[:, 0]) < length * .5); return mix_(C, '#6B3D20', sc_)
    return [S('board', g, (-length * .6, -blade - .06, -.03), (length * .5 + handle + .12, blade + .06, .18), .0125, col, 'wood')]
def mix_(C, c, t): t = np.asarray(t, float)[:, None]; return C * (1 - t) + lin(c) * t

# ------------------------------------------------------------ oven
def flame(r, h, w):
    """one tongue of clay fire"""
    k = r.uniform(-.25, .25); t = np.linspace(0, 1, 6); m = tube(np.stack([k * h * np.sin(t * 3.), 0 * t, h * t], 1), [w * .7, w, w * .85, w * .55, w * .28, .004], 12, 6, .55, (0, 1, 0)); u = (m.v[:, 2] / h).clip(0, 1); m.col = ramp(u, [(0, '#FFF0B0'), (.28, '#FFC94A'), (.62, '#F58A28'), (1, '#D8401E')]); return m
def oven(lit=True):
    """arched gas pizza oven: tomato enamel shell, blackened stone lip, warm rim of fire"""
    out = []; W = 1.12
    dome = lambda p: smin(ell((0, .12, .62), (W, .86, .95))(p), box((0, .12, .5), (W * .985, .8, .32), .2)(p), .25); shell_ = both(dome, plane((0, 0, .3), (0, 0, -1)), .05); front = both(shell_, plane((0, -.6, 0), (0, -1, 0)), .07)
    def arch(w, h, z0=.36): return lambda p: np.where(p[..., 2] > z0 + h - w * .62, np.sqrt((p[..., 0] / w) ** 2 + ((p[..., 2] - z0 - h + w * .62) / (w * .62)) ** 2) * w * .75 - w * .75, np.maximum(np.abs(p[..., 0]) - w, -(p[..., 2] - z0)))
    tunnel = lambda g, y0, y1: (lambda p: np.maximum(g(p), np.maximum(y0 - p[..., 1], p[..., 1] - y1))); mouth = tunnel(arch(.7, .56), -2, .55)
    def red(v, n): return np.clip(lin('#C8301F') * (1 + .12 * noise(v, 2, 3) + .1 * step(.7, 1.4, v[:, 2]))[:, None], 0, 1)
    out.append(S('Enamel_shell', cut(front, mouth, .05), (-1.25, -.75, .25), (1.25, 1.1, 1.7), .024, red, 'glaze', .2, (.014, 1.7, .003, 7)))
    lip = both(cut(tunnel(arch(.86, .7, .33), -.74, -.5), tunnel(arch(.69, .55), -2, 2), .03), plane((0, 0, .33), (0, 0, -1)), .03); seams = lambda p: np.abs(np.sin(np.arctan2(p[..., 2] - .42, p[..., 0]) * 6.5)); lp = lambda p: lip(p) + .018 * step(.18, 0, seams(p))
    out.append(S('Stone_lip', lp, (-1., -.85, .27), (1., -.42, 1.16), .015, lambda v, n: ramp(.5 + .5 * fbm(v, 5, 3, 4) - .55 * step(.86, .7, np.hypot(v[:, 0], (v[:, 2] - .42) * 1.2)), [(0, '#1A1518'), (.4, '#3A3234'), (1, '#77695F')]), 'clay', None, (.012, 5, .004, 16)))
    out.append(S('Hearth_floor', box((0, -.12, .33), (.92, .78, .05), .03), (-1, -1, .25), (1, .75, .42), .02, lambda v, n: ramp(.5 + .5 * noise(v, 6, 2), [(0, '#6E5848'), (1, '#A98D70')])))
    out.append(S('Black_inside', cut(tunnel(arch(.78, .64, .33), -.45, .66), tunnel(arch(.7, .57, .35), -3, .56), .02), (-.9, -.5, .3), (.9, .72, 1.1), .025, '#2A1C1A'))
    out.append(S('Plinth', union(.03, box((0, .1, .2), (1.16, .88, .1), .05), box((0, .1, .08), (1.02, .78, .07), .04)), (-1.25, -.85, -.02), (1.25, 1.05, .34), .024, '#2B2A33', 'metal', .1, metal=.25))
    out.append(S('Copper_band', cut(both(grow_(front, .02), box((0, 0, .335), (1.4, 1.4, .032), .012), .01), tunnel(arch(.88, .7, .2), -2, -.3), .02), (-1.28, -.8, .27), (1.28, 1.15, .4), .014, '#B8693A', 'metal', .5))
    fl = union(.03, cyl((.3, .3, 1.42), (.32, .32, 1.86), .15, .135, .02), cyl((.32, .32, 1.8), (.32, .32, 1.87), .2, .2, .025)); out.append(S('Flue', fl, (.05, .05, 1.35), (.6, .6, 1.95), .016, '#3A3840', 'metal', .1, metal=.3)); out.append(S('Flue_cap', union(.02, ell((.33, .32, 2.0), (.25, .25, .07)), cyl((.33, .32, 1.84), (.33, .32, 2.0), .06)), (.02, .02, 1.82), (.64, .64, 2.12), .014, '#B8693A', 'metal', .5))
    for x in (-.86, .86): out.append(S(f'Knob_{x:+.0f}', union(.01, cyl((x, -.78, .2), (x, -.9, .2), .075, .065, .02), box((x, -.92, .2), (.016, .02, .055), .01)), (x - .12, -1., .08), (x + .12, -.7, .32), .01, '#D9A441', 'metal', .5))
    r = rng_of('oven fire'); fl = []
    for i in range(15): a = np.pi * (.08 + .84 * i / 14); fl.append(flame(r, r.uniform(.2, .36) * (1 - .1 * abs(np.cos(a))), r.uniform(.045, .07)).xf((.56 * np.cos(a), .02 + .4 * np.sin(a), .37)))
    if lit: out.append(('Fire', join(fl), 'clay', dict(glow=2.6)))
    e = tube([(-.56, .02, .385), (-.4, .32, .385), (0, .43, .385), (.4, .32, .385), (.56, .02, .385)], [.03] * 5, 10, 8); e.col = np.broadcast_to(lin('#FF8A2A'), e.v.shape).copy(); out.append(('Ember_rim', e, 'clay', dict(glow=2.0))); return out
def grow_(f, k): return lambda p: f(p) - k
def tomato_flat(sc=1., seed=1):
    """raised clay tomato medallion facing -Y"""
    f = union(.02, *[ell((.115 * np.cos(a), 0, .1 * np.sin(a)), (.15, .06, .15)) for a in np.linspace(0, 6.283, 6)[:-1]]); m = iso(handmade(f, .004, 8, .001, 30, seed), (-.32, -.1, -.32), (.32, .1, .32), .011).paint('#D53A26'); m.gloss[:] = .75; out = [m]
    for i in range(5): a = np.pi / 2 + 6.283 * i / 5 + .15; out.append(tube([(0, -.06, .1), (.06 * np.cos(a), -.085, .1 + .05 * np.sin(a)), (.135 * np.cos(a), -.07, .1 + .1 * np.sin(a))], [.018, .024, .004], 8, 5, .6, (0, 1, 0)).paint('#4E8F4A'))
    out.append(tube([(0, -.06, .1), (.01, -.1, .17), (.04, -.09, .22)], [.018, .016, .014], 8, 5).paint('#3E7440')); return [('tomato', join(out).xf(sc=sc), 'glaze', {})]

# ------------------------------------------------------------ recipe book, standing
def book():
    out = []; w, h, d = .52, .7, .14
    out.append(S('Pages', cut(box((.02, 0, h), (w - .035, d - .025, h - .045), .02), lambda p: np.abs(np.sin(p[..., 1] * 62)) * .02 + .028 - np.maximum(np.maximum(p[..., 0] - w + .045, p[..., 2] - 2 * h + .075), -9), .004), (-.55, -.18, 0), (.6, .18, 1.42), .011, lambda v, n: ramp(.5 + .5 * np.sin(v[:, 1] * 125 + 2 * noise(v, 3)), [(0, '#CDB98F'), (1, '#F6EBD2')])))
    cov = lambda y: box((0, y, h), (w, .026, h), .022); spine = both(cyl((-w + .02, 0, .0), (-w + .02, 0, 2 * h), d + .02, None, .02), plane((-w + .06, 0, 0), (1, 0, 0)), .02); ribs = [torus((-w + .02, 0, z), d + .02, .02) for z in (.22, .42, .98, 1.18)]; ribs = both(union(0, *ribs), plane((-w + .05, 0, 0), (1, 0, 0)), .01)
    out.append(S('Cover', union(.03, cov(-d), cov(d), spine, ribs), (-.75, -.24, -.03), (.6, .24, 1.45), .0125, '#24479A', 'glaze', 0., (.01, 2.6, .003, 11), rough=.46, coat=.12))
    fr = cut(box((.03, -d - .03, h), (w - .09, .014, h - .1), .012), box((.03, -d - .03, h), (w - .125, .06, h - .135), .01), .006); out.append(S('Tooled_frame', fr, (-.5, -.22, 0), (.6, -.12, 1.4), .0095, '#D9A441', 'metal', .3, (.003, 5, .001, 20)))
    out += [(n, m.xf((.03, -d - .045, h + .02), sc=1.02), k, mk) for n, m, k, mk in tomato_flat()]
    bm = spline([(.3, .02, 1.36), (.3, -.02, 1.45), (.31, -.17, 1.46), (.32, -.205, 1.3), (.31, -.2, 1.12)], None, 7)[0]; P = np.stack([bm + V(dx, 0, 0) for dx in (-.05, -.02, .02, .05)], 1); out.append(sheet_part('Bookmark', P, .018, '#E84938', 'cloth')); return out
def open_book():
    """unlettered book lying open, seen from above. pages face up, spine along y"""
    out = []; nu, nv = 40, 24; v = np.linspace(-.55, .55, nv)[None]
    for s in (-1, 1):
        u = np.linspace(0, 1, nu)[:, None]; x = s * (.01 + .72 * u); z = .05 + .13 * np.sin(np.pi * np.minimum(u * 1.25, 1) ** .55) * (1 - .55 * u); P = np.stack(np.broadcast_arrays(x, v, z), -1)
        P = P if s > 0 else P[::-1]; m = sheet(P, .05, lin('#F4E8CE')); X = np.abs(m.v[:, 0]); Y = m.v[:, 1]; pic = (np.abs(X - .37) < .22) * (np.abs(Y - .1) < .26) * step(.2, .19, np.hypot(X - .37, Y - .12)); ln = (np.abs(X - .37) < .24) * (Y < -.18) * (Y > -.44) * (np.abs(((Y + .5) / .085) % 1 - .5) < .13); rr = np.hypot(X - .37, Y - .12); s > 0 and [m.paint(c, step(q, q - .012, rr)) for c, q in (('#C98A45', .2), ('#D9502F', .155))]; s > 0 and [m.paint('#FBF3E2', step(.045, .03, np.hypot(X - .37 - .085 * np.cos(k), Y - .12 - .085 * np.sin(k)))) for k in (.5, 2.4, 4.4)]; m.paint('#B59C74', ln * .55); m.paint('#C9B48A', step(.68, .73, X) * .6); m.gloss[:] = 0; out.append((f'Page_{"R" if s>0 else "L"}', m, 'cloth', {}))
    out.append(S('Cover', union(.02, box((-.39, 0, .02), (.39, .61, .022), .02), box((.39, 0, .02), (.39, .61, .022), .02)), (-.85, -.68, -.03), (.85, .68, .08), .013, '#24479A', 'glaze', 0, rough=.46, coat=.12)); return out

# ------------------------------------------------------------ dough
def dough_ball(s=.3, seed=0, flatz=.72):
    f = union(.1 * s / .3, ell((0, 0, s * flatz * .92), (s, s * .96, s * flatz)), ell((s * .2, s * .1, s * flatz * .6), (s * .95, s * .9, s * flatz * .55))); f = both(f, plane((0, 0, 0), (0, 0, -1)), .06 * s / .3); f = cut(f, union(.0, ell((-s * .35, -s * .45, s * flatz * 1.75), (s * .2, s * .16, s * .15))), .08 * s / .3); m = iso(handmade(f, .014 * s / .3, 3 * .3 / s, .003 * s / .3, 12 * .3 / s, seed), (-s * 1.35, -s * 1.35, -.05), (s * 1.35, s * 1.35, s * 2.), s * .04); m.col = ramp(.5 + .4 * noise(m.v, 3, seed) + .3 * (m.v[:, 2] / s - .6), [(0, '#DDBF8C'), (.45, '#EED9AE'), (1, '#F8EACB')]); fl = step(.1, .5, noise(m.v, 9 * .3 / s, seed + 3)) * step(s * .6, s * 1.3, m.v[:, 2]); m.paint('#FFFAEE', fl * .6); return ('Dough', m, 'dough', dict(scale=1.))
def loaf(L=.5, seed=2):
    """soft loaf of proofing dough with finger dents"""
    f = union(.1, ell((-.1, 0, .19), (L * .72, .29, .2)), ell((.16, .01, .175), (L * .62, .27, .185)), ell((0, 0, .1), (L * 1., .33, .11))); f = cut(f, union(0, *[ell((x, -.06 + .05 * (i % 2), .4), (.055, .06, .075)) for i, x in enumerate((-.24, -.06, .13, .3))]), .05); f = both(f, plane((0, 0, 0), (0, 0, -1)), .04); m = iso(handmade(f, .012, 3, .003, 12, seed), (-.75, -.45, -.03), (.75, .45, .5), .014); m.col = ramp(.5 + .4 * noise(m.v, 3, seed) + .9 * (m.v[:, 2] - .2), [(0, '#DDBF8C'), (.45, '#EED9AE'), (1, '#F8EACB')]); m.paint('#FFFAEE', step(.1, .5, noise(m.v, 8, 5)) * step(.18, .36, m.v[:, 2]) * .65); return ('Loaf', m, 'dough', {})
def dough():
    """prop: three proofed balls in a wooden tray with a floured cloth"""
    out = [S('Tray', cut(box((0, 0, .13), (.98, .62, .13), .05), box((0, 0, .24), (.89, .53, .18), .05), .03), (-1.08, -.72, -.03), (1.08, .72, .32), .02, woody(0, .8), 'wood')]
    g = np.linspace(-1, 1, 70); X, Y = np.meshgrid(g, g, indexing='ij'); z = .1 + .03 * noise(np.stack([X, Y], -1), 3, 4) + .2 * step(.72, .95, np.abs(Y)) * step(-.95, -.6, X) - .16 * step(.95, 1.25, np.abs(Y) * 1.16); P = np.stack([X * .84 + .02 * np.sin(Y * 5), Y * .8, z + .035 * np.sin(X * 13 + 2 * np.sin(Y * 3)) * step(.55, .85, np.abs(Y))], -1); out.append(sheet_part('Cloth', P, .022, checks(6.), 'cloth'))
    for i, (x, y, s) in enumerate(((-.47, .02, .36), (.12, .08, .39), (.58, -.1, .27))): n, m, k, mk = dough_ball(s, i); out.append((f'Dough_{i}', m.xf((x, y, .12)), k, mk))
    return out
def checks(k=5., a='#F4E8CE', b='#C9422F', w=.5):
    def f(v, n): s1 = step(-.12, .12, np.sin(v[:, 0] * k * np.pi)); s2 = step(-.12, .12, np.sin(v[:, 1] * k * np.pi)); return mix_(np.broadcast_to(lin(a), v.shape), b, (s1 + s2) * .5 * .85)
    return f

# ------------------------------------------------------------ scales
def scales(load=True):
    """sage dual-platform scales"""
    sage = '#8FA98B'; out = [S('Body', union(.12, box((0, 0, .17), (.86, .33, .13), .09), box((0, 0, .3), (.3, .27, .2), .1), box((0, .0, .42), (.17, .2, .16), .09)), (-1., -.45, -.02), (1., .45, .66), .02, sage, 'glaze', 0., rough=.52, coat=.1)]
    for x in (-.55, .55): out.append(S(f'Post_{x:+.1f}', cyl((x, 0, .26), (x, 0, .45), .07, .055, .015), (x - .1, -.1, .22), (x + .1, .1, .5), .012, '#D9A441', 'metal', .3)); out.append(S(f'Pan_{x:+.1f}', cut(ell((x, 0, .56), (.45, .42, .1)), union(0, ell((x, 0, .64), (.41, .38, .12))), .02), (x - .5, -.47, .42), (x + .5, .47, .64), .0125, '#C98A52', 'metal', .3))
    out.append(S('Dial', cut(cyl((0, -.16, .43), (0, -.31, .43), .19, .185, .03), cyl((0, -.29, .43), (0, -.5, .43), .155, None, .01), .01), (-.25, -.36, .2), (.25, -.1, .66), .0115, '#D9A441', 'metal', .3)); out.append(S('Dial_face', cyl((0, -.2, .43), (0, -.292, .43), .15, None, .008), (-.2, -.33, .24), (.2, -.17, .62), .012, '#F4E8CE')); t = [tube([(0, -.3, .4), (.02, -.303, .47), (.045, -.3, .54)], [.016, .012, .004], 8, 5).paint('#C9321F')]
    for a in np.linspace(-1.9, 1.9, 9): t.append(iso(ell((.118 * np.sin(a), -.293, .43 + .118 * np.cos(a)), (.011, .007, .011)), (.118 * np.sin(a) - .02, -.31, .43 + .118 * np.cos(a) - .02), (.118 * np.sin(a) + .02, -.275, .43 + .118 * np.cos(a) + .02), .005).paint('#2A2438'))
    out.append(('Needle', join(t), 'clay', {})); [out.append(S(f'Foot_{x}{y}', ell((x, y, .03), (.09, .08, .05)), (x - .12, y - .12, -.03), (x + .12, y + .12, .1), .014, '#4E6450')) for x in (-.68, .68) for y in (-.2, .2)]
    if load:
        bowl = lambda p: cut(both(ell((-.55, 0, .82), (.35, .35, .27)), plane((0, 0, .86), (0, 0, 1)), .02), ell((-.55, 0, .87), (.3, .3, .25)), .015)(p); out.append(S('Bowl', union(.02, bowl, cyl((-.55, 0, .545), (-.55, 0, .6), .15, None, .02)), (-.95, -.4, .5), (-.15, .4, .92), .0125, lambda v, n: mix_(np.broadcast_to(lin('#F1E3C6'), v.shape), '#2F5AA8', step(.02, .008, np.abs(v[:, 2] - .8)) * (n[:, 2] < .5)), 'glaze')); n, m, k, mk = dough_ball(.27, 5); out.append(('Bowl_dough', m.xf((-.55, 0, .7)), k, mk)); n, m, k, mk = loaf(); out.append(('Loaf', m.xf((.55, 0, .565), rot(0, 0, 14), .8), k, mk))
    return out

# ------------------------------------------------------------ adding machine, receipt, ledger
def adding_machine():
    but = '#D9983F'; prof = lambda p: both(box((0, 0, .3), (.52, .56, .3), .1), plane((0, -.12, .42), (0, -.5, 1)), .06)(p); out = [S('Case', union(.05, prof, box((0, .3, .5), (.5, .2, .14), .08)), (-.65, -.68, -.03), (.65, .66, .75), .018, but, 'glaze', 0., rough=.5, coat=.12)]; nrm = unit(V(0, -.5, 1)); ks = []
    for j in range(4):
        for i in range(4):
            x = -.33 + .22 * i; y = -.42 + .165 * j; z = .42 + (y + .12) * .5 + .005; c = V(x, y, z); f = box((0, 0, .035), (.078, .058, .05), .03); m = iso(handmade(f, .004, 9, .001, 30, i * 7 + j), (-.11, -.1, -.03), (.11, .1, .11), .0098); m = m.xf(c, frame_(nrm)); m.paint('#2A4480' if i < 3 else '#E84938' if j == 0 else '#F4E8CE'); ks.append(m)
    m = join(ks); m.gloss[:] = .5; out.append(('Keys', m, 'clay', {})); out.append(S('Roll', cyl((-.3, .32, .73), (.3, .32, .73), .115, None, .02), (-.36, .16, .58), (.36, .48, .88), .013, '#F4E8CE')); out.append(S('Roll_arms', union(0, box((-.36, .32, .68), (.03, .07, .12), .02), box((.36, .32, .68), (.03, .07, .12), .02)), (-.42, .2, .52), (.42, .44, .84), .012, '#B8693A', 'metal', .3))
    out.append(S('Crank', union(.02, cyl((.5, .05, .34), (.62, .05, .34), .05), curve([(.61, .05, .34), (.63, .0, .48), (.63, -.06, .62)], [.03, .026, .03], 5), ball((.63, -.07, .66), .062)), (.45, -.16, .25), (.72, .13, .75), .012, '#2A2438', 'glaze')); return out
def frame_(z):
    z = unit(z); x = unit(np.cross(V(0, 1, 0), z)); return np.stack([x, np.cross(z, x), z], 1)
def receipt(pts, w=.25, seed=0):
    """a strip of blank paper following a path, with little pressed dashes"""
    a = spline(pts, None, 12)[0]; P = np.stack([a + V(dx, 0, 0) for dx in np.linspace(-w, w, 7)], 1); m = sheet(P, .013, lin('#F8EFDA')); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]); s = np.concatenate([np.repeat(L, 7)] * 2); X = m.v[:, 0] - a[0, 0]; m.paint('#A89A7E', (np.abs((s / .085) % 1 - .5) < .16) * (((X > -w * .75) & (X < -w * .1)) | ((X > w * .35) & (X < w * .75))) * .55); return ('Receipt', m, 'cloth', {})
def closed_ledger(w=.62, d=.46, h=.13):
    ox = '#6E2F2A'; out = [S('Ledger_pages', box((.02, 0, h * .5 + .01), (w - .04, d - .035, h * .42), .01), (-w, -d, 0), (w, d, h + .03), .014, lambda v, n: ramp(.5 + .5 * np.sin(v[:, 2] * 210), [(0, '#CDB98F'), (1, '#F4E8CE')])), S('Ledger_cover', union(.03, box((0, 0, .018), (w, d, .02), .016), box((0, 0, h + .012), (w, d, .022), .018), box((-w + .015, 0, h * .5 + .01), (.035, d, h * .55), .03)), (-w - .08, -d - .05, -.02), (w + .05, d + .05, h + .08), .0125, ox, 'clay', .35, rough=.6)]
    out.append(S('Ledger_corners', union(0, *[both(box((sx * w, sy * d, h + .016), (.13, .13, .032), .012), plane((sx * (w - .1), sy * (d - .02), 0), (-sx, -sy, 0)), .008) for sx in (-1, 1) for sy in (-1, 1)]), (-w - .04, -d - .04, h - .03), (w + .04, d + .04, h + .07), .0115, '#D9A441', 'metal', .3)); out.append(S('Ledger_strap', box((w * .5, 0, h * .5 + .02), (.045, d + .02, h * .5 + .045), .02), (w * .5 - .08, -d - .06, -.03), (w * .5 + .08, d + .06, h + .1), .0125, '#3A1C1A', 'clay', .4)); return out
def ledger():
    out = moved_parts(adding_machine(), (-.32, .06, 0)); out.append(receipt([(-.32, .4, .84), (-.32, .47, 1.02), (-.32, .38, 1.24), (-.32, .16, 1.24), (-.32, .06, 1.08), (-.32, .14, .98)], .24)); out += moved_parts(closed_ledger(.5, .37), (.78, -.18, 0), rot(0, 0, -16)); return out

# ------------------------------------------------------------ basil pot, tomatoes, smaller dressing
def basil(seed=1):
    r = rng_of('basil pot', seed); pot = lambda p: cut(union(.015, cyl((0, 0, 0), (0, 0, .56), .29, .4, .03), cyl((0, 0, .47), (0, 0, .62), .44, .45, .035)), cyl((0, 0, .5), (0, 0, .8), .37, None, .02), .015)(p); out = [S('Pot', pot, (-.52, -.52, -.03), (.52, .52, .68), .017, lambda v, n: ramp(.5 + .5 * noise(v, 3, 2), [(0, '#A8502E'), (1, '#CF7445')]), 'clay', 0), S('Soil', ell((0, 0, .54), (.38, .38, .06)), (-.42, -.42, .45), (.42, .42, .63), .022, '#3A241A', 'nut', None, (.02, 9, .008, 25))]; ls = []; st = []
    for i in range(13):
        a = r.uniform(0, 6.28); lean = r.uniform(.02, .34) if i else .02; h = r.uniform(.45, .85) * (1.1 - lean); top = V(lean * 1.15 * np.cos(a), lean * 1.15 * np.sin(a), .55 + h); st.append(tube([(.13 * np.cos(a), .13 * np.sin(a), .5), (*(top[:2] * .55), .55 + h * .55), top], [.022, .019, .013], 8, 6).paint('#6B9A4E'))
        for lv, (f, n) in enumerate(((1., 4), (.62, 3), (.3, 2))):
            for k in range(n): b = a + 6.283 * k / n + lv * .8 + r.uniform(-.3, .3); s = r.uniform(.85, 1.25) * (1.0 if lv else .82); c = V(.13 * np.cos(a), .13 * np.sin(a), .5) * (1 - f) + top * f; up = -(34 if lv == 0 else 8) + r.uniform(-12, 12); R = rot(0, 0, np.degrees(b)) @ rot(0, up, 0); ls.append(T.leaf(r, .33 * s, .21 * s, curl=1., nu=20, nv=11, th=.014).xf(c + R @ V(.16 * s, 0, 0), R))
    out += [('Stems', join(st), 'leaf', {}), ('Leaves', join(ls), 'leaf', {})]; return out
def whole_tomato(s=.3, seed=0):
    k = 5 + seed % 2; f = lambda p: (np.linalg.norm(p / V(s, s, s * .82) - V(0, 0, 1), axis=-1) - 1 - .05 * np.cos(k * np.arctan2(p[..., 1], p[..., 0]) + seed) * np.clip(p[..., 2] / s - .5, 0, 1) + .16 * np.exp(-((p[..., 0] ** 2 + p[..., 1] ** 2) / (s * s * .07))) * (p[..., 2] > s)) * s * .8; m = iso(handmade(f, .008 * s / .3, 3, .002, 11, seed), (-s * 1.2, -s * 1.2, -.02), (s * 1.2, s * 1.2, s * 1.85), s * .045); m.col = ramp(.5 + .4 * noise(m.v, 2.4, seed) + .3 * (m.v[:, 2] / s / 1.6 - .5), [(0, '#B3241A'), (.6, '#D93A24'), (1, '#EE6A3A')]); m.gloss[:] = .7; out = [m]; z = s * 1.5
    for i in range(6): a = 6.283 * i / 6 + seed; out.append(tube([(0, 0, z), (s * .3 * np.cos(a), s * .3 * np.sin(a), z + s * .13), (s * .66 * np.cos(a), s * .66 * np.sin(a), z + s * r_(i, seed))], [s * .07, s * .09, s * .012], 8, 6, .5).paint('#4E8F4A'))
    return out, tube([(0, 0, z), (s * .05, 0, z + s * .3), (s * .16, .02, z + s * .52)], [s * .08, s * .06, s * .06], 8, 6).paint('#3E7440')
def r_(i, s): return -.02 + .12 * ((i * 7 + s * 3) % 5) / 5
def tomatoes():
    """three tomatoes on the vine and one cut half"""
    out = []; vs = []
    for i, (x, y, s) in enumerate(((-.42, .12, .4), (.36, .2, .43), (-.02, -.3, .35))):
        o, st = whole_tomato(s, i + 1); m = join(o).xf((x, y, 0), rot(-6 + 5 * i, 4 - 6 * i, 40 * i)); m.gloss[:] = .7; out.append((f'Tomato_{i}', m, 'glaze', dict(rough=.42, coat=.15)))
    out.append(('Vine', join([tube([(-.42, .1, .62), (-.2, .12, .86), (.08, .1, .9), (.36, .18, .68)], [.035, .032, .032, .035], 9, 8), tube([(.05, .1, .9), (.04, -.1, .78), (-.02, -.28, .54)], [.03, .026, .028], 9, 7), tube([(-.02, .1, .89), (.06, .16, 1.05), (.2, .16, 1.14)], [.034, .032, .038], 9, 6)]).paint('#4A7F45'), 'leaf', {}))
    h = T.tomato_half(rng_of('half')); out.append(('Half', h.xf((.62, -.44, .02), rot(26, 8, 0), 3.7), 'glaze', dict(rough=.45, coat=.1))); lf = T.leaf(rng_of('tl'), .4, .24, curl=.8).xf((-.72, -.36, .02), rot(0, 0, 205)); out.append(('Leaf', lf, 'leaf', {})); return out
def tomato_tin():
    """crushed tomato tin with a picture, no words"""
    f = union(0, lambda p: cyl((0, 0, 0), (0, 0, .82), .33, None, .03)(p) - .008 * np.sin(p[..., 2] * 48) * step(.0, .03, p[..., 2]) * (1 - step(.13, .17, p[..., 2]) * step(.7, .66, p[..., 2])), torus((0, 0, .8), .325, .024), torus((0, 0, .02), .325, .024)); out = [S('Tin', f, (-.4, -.4, -.04), (.4, .4, .88), .0145, lambda v, n: mix_(mix_(np.broadcast_to(lin('#B9A98E'), v.shape), '#24479A', step(.14, .155, v[:, 2]) * step(.695, .68, v[:, 2])), '#F4E8CE', step(.205, .195, np.hypot(v[:, 0], v[:, 2] - .42)) * (v[:, 1] < 0)), 'glaze', .1, rough=.45)]
    out += [(n, m.xf((0, -.325, .41), sc=.58), k, mk) for n, m, k, mk in tomato_flat()]; return out
def oil_bottle():
    prof = [(0, .2), (.05, .215), (.5, .215), (.66, .15), (.78, .07), (1.0, .062), (1.02, .078), (1.07, .078)]; zz, rr = zip(*prof); f = lambda p: np.maximum((np.hypot(p[..., 0], p[..., 1]) - np.interp(p[..., 2], zz, rr)) * .8, np.maximum(-p[..., 2], p[..., 2] - 1.07) + .01) - .008
    return [S('Glass', f, (-.28, -.28, -.03), (.28, .28, 1.12), .0125, lambda v, n: ramp(.5 + .5 * noise(v, 3, 3) + .4 * (v[:, 2] - .5), [(0, '#5E6A1E'), (.6, '#93962E'), (1, '#5A7A3A')]), 'glaze', .4), S('Cork', cyl((0, 0, 1.03), (0, 0, 1.2), .052, .062, .015), (-.1, -.1, .98), (.1, .1, 1.24), .01, '#B98A54'), S('Label', both(grow_(f, .016), union(0, ell((0, -.2, .32), (.13, .1, .15))), .006), (-.2, -.28, .12), (.2, -.05, .52), .0095, '#F4E8CE')]
def flour_sack():
    f = union(.06, box((0, 0, .38), (.34, .25, .36), .16), ell((0, 0, .18), (.4, .31, .2))); top = lambda p: (np.maximum(np.abs(p[..., 0]) - .3 - .02 * np.sin(p[..., 2] * 30), np.abs(p[..., 1] - .02 * np.sin(p[..., 0] * 22)) - .035 - .2 * np.clip(.86 - p[..., 2], 0, 1)) * .7); f2 = union(.08, f, lambda p: np.maximum(top(p), np.maximum(.6 - p[..., 2], p[..., 2] - .98))); out = [S('Sack', f2, (-.5, -.42, -.03), (.5, .42, 1.05), .017, lambda v, n: mix_(ramp(.5 + .5 * noise(v, 4, 2), [(0, '#D9C6A0'), (1, '#EFE0C0')]), '#24479A', step(.02, .01, np.abs(np.abs(v[:, 2] - .4) - .2)) * .8), 'cloth', 0, (.018, 4, .004, 14)), S('Twine', union(.01, torus((0, 0, 0), .2, .018)), (-.24, -.24, -.03), (.24, .24, .03), .01, '#A8743F')]; m = out[1][1]; m.v = m.v * V(1.62, .62, 1) + V(0, 0, .8); w = []
    for k in range(4): a = 1.57 * k + .4; w.append(tube([(0, -.255, .4), (.0 + .07 * np.cos(a), -.27, .4 + .07 * np.sin(a)), (.12 * np.cos(a), -.255, .4 + .12 * np.sin(a))], [.012, .026, .005], 8, 5, .6, (0, 1, 0)).paint('#C9983F'))
    out.append(('Wheat', join(w), 'clay', {})); return out
def garlic_braid(n=7):
    r = rng_of('braid'); out = []; st = [tube([(.04 * np.sin(z * 9 + p), .02 * np.cos(z * 9 + p), z) for z in np.linspace(0, -1.55, 14)], [.03] * 14, 8, 5).paint(mix('#CDB586', '#A88C5A', i / 2)) for i, p in enumerate((0, 2.1, 4.2))]; out.append(('Braid', join(st), 'cloth', {})); b = []
    for i in range(n): z = -.28 - 1.2 * i / (n - 1); s = r.uniform(.15, .18); sd = 1 if i % 2 else -1; R = rot(r.uniform(-15, 15), -sd * r.uniform(35, 60), 0); f = lambda p, s=s: (np.linalg.norm(p / V(s, s, s * .85), axis=-1) - 1 - .06 * np.abs(np.cos(3.5 * np.arctan2(p[..., 1], p[..., 0]))) - .0) * s * .75; m = iso(union(.06, f, cyl((0, 0, s * .6), (0, 0, s * 1.5), .035, .022, .01)), (-.24,) * 3, (.24, .24, .3), .0115); a = np.arctan2(m.v[:, 1], m.v[:, 0]); m.col = ramp(.5 + .5 * np.cos(7 * a), [(0, '#C9A9B4'), (.4, '#EFE2CC'), (1, '#FAF3E2')]); b.append(m.xf((sd * .12, -.06, z), R))
    out.append(('Bulbs', join(b), 'clay', {})); return out
def linen(w=.9, d=.62):
    g = np.linspace(-1, 1, 80); X, Y = np.meshgrid(g, g, indexing='ij'); n = noise(np.stack([X, Y], -1), 1.8, 6); z = .03 + .04 * (n + 1) + .05 * np.exp(-((X - .2 - .3 * Y) / .13) ** 2) + .035 * np.exp(-((X + .45 + .2 * Y) / .1) ** 2); P = np.stack([X * w * (1 + .04 * np.sin(Y * 3)), Y * d * (1 + .05 * np.sin(X * 3 + 1)), z], -1); return [sheet_part('Linen', P, .022, checks(3.2, '#F4E8CE', '#3A5E9E'), 'cloth')]
def ticket_rail():
    """wooden menu rail, fanned blank tickets, red clips and a brass bell. hangs from z=0 downwards, 1.5 wide"""
    out = [S('Rail', union(.02, box((0, 0, 0), (.78, .05, .085), .03), box((0, -.045, -.045), (.78, .035, .03), .02)), (-.86, -.12, -.12), (.86, .09, .12), .0135, woody(0, 1.3), 'wood'), S('Rail_ends', union(0, *[union(.02, cyl((sx * .79, 0, 0), (sx * .84, 0, 0), .11, None, .02), ball((sx * .87, 0, 0), .045)) for sx in (-1, 1)]), (-.95, -.14, -.14), (.95, .14, .14), .012, '#D9A441', 'metal', .3)]; r = rng_of('tickets'); clips = []
    for i, (x, a, h, dy) in enumerate(((-.52, -7, .62, 0), (-.29, 3, .74, -.025), (-.03, -4, .66, .0), (.18, 7, .55, -.03))):
        u = np.linspace(0, 1, 26)[:, None]; v = np.linspace(-1, 1, 10)[None]; P = np.stack(np.broadcast_arrays(.135 * v, -.085 + dy - .10 * u ** 2.2 - .012 * np.cos(v * 2), .02 - h * u), -1); m = sheet(P, .015, lin('#F6EBD2')); m.paint('#CDBB94', (np.abs((m.v[:, 2] / .1) % 1 - .5) < .1) * (np.abs(m.v[:, 0]) < .085) * (m.v[:, 2] < -.16) * .75); out.append((f'Ticket_{i}', m.xf((x, 0, -.02), rot(0, a, 0)), 'cloth', {})); clips.append(iso(handmade(union(.01, box((x, -.115 + dy, .0), (.045, .03, .075), .02), box((x, -.15 + dy, .045), (.055, .02, .02), .012)), .002, 9, .001, 30), (x - .09, -.2, -.11), (x + .09, .0, .11), .01).paint('#D93A28'))
    m = join(clips); m.gloss[:] = .6; out.append(('Clips', m, 'glaze', {})); bell = lambda p: cut(union(.03, both(ell((.55, -.05, -.36), (.19, .19, .21)), plane((0, 0, -.42), (0, 0, -1)), .01), torus((.55, -.05, -.415), .195, .024)), ell((.55, -.05, -.44), (.15, .15, .17)), .01)(p); out.append(S('Bell', union(.02, bell, cyl((.55, -.05, -.19), (.55, -.05, -.12), .025)), (.3, -.3, -.48), (.8, .2, -.09), .0115, '#D9A441', 'metal', .7)); out.append(('Clapper', join([iso(ball((.55, -.05, -.45), .045), (.48, -.12, -.52), (.62, .02, -.38), .011)]).paint('#A8702E'), 'metal', {})); return out
