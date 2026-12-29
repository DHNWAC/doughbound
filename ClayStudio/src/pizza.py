"""pizza.py : dough, sauce, cheese and the rules for laying food on a pizza. 1 unit = pizza radius."""
from look import *
import toppings as T, taxonomy

QUICK = os.environ.get('CLAY_QUICK') == '1'   # half detail, for previews only
N, LIM = (480 if QUICK else 960), 1.2; CELL = 2 * LIM / (N - 1)
_ax = np.linspace(-LIM, LIM, N); GX, GY = np.meshgrid(_ax, _ax, indexing='xy'); GP = np.stack([GX, GY], -1); GR = np.hypot(GX, GY); GA = np.arctan2(GY, GX)
def samp(A, x, y):
    """read a height map at x,y"""
    u = np.clip((np.asarray(x) + LIM) / CELL, 0, N - 1.001); v = np.clip((np.asarray(y) + LIM) / CELL, 0, N - 1.001); i, j = u.astype(int), v.astype(int); a, b = u - i, v - j
    return (A[j, i] * (1 - a) + A[j, i+1] * a) * (1 - b) + (A[j+1, i] * (1 - a) + A[j+1, i+1] * a) * b
def blur(A, r, times=2):
    r = max(1, int(round(r / CELL)))
    for _ in range(times):
        for ax in (0, 1):
            c = np.cumsum(np.pad(A, [(r + 1, r) if k == ax else (0, 0) for k in (0, 1)], mode='edge'), ax); n = A.shape[ax]; hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), ax); lo = np.take(c, np.arange(n), ax); A = (hi - lo) / (2 * r + 1)
    return A
def dilate(A, k=1):
    for _ in range(k):
        B = A.copy()
        for ax in (0, 1):
            for d in (1, -1): B = np.maximum(B, np.roll(A, d, ax))
        A = B
    return A

# ---------------------------------------------------------------- crust: seven recurring shapes
FORMS = dict(   # rim width, rim height, wobble of outline, lobes, number of bubbles, oval stretch
    classic=dict(w=.16, h=.17, wob=.022, lobe=.012, k=5, bub=4, oval=.015),
    canotto=dict(w=.2, h=.215, wob=.028, lobe=.022, k=6, bub=6, oval=.02),
    lopsided=dict(w=.16, h=.18, wob=.045, lobe=.012, k=3, bub=4, oval=.035),
    bubbled=dict(w=.165, h=.18, wob=.028, lobe=.02, k=8, bub=9, oval=.01),
    squared=dict(w=.16, h=.165, wob=.02, lobe=.03, k=4, bub=3, oval=.0),
    rustic=dict(w=.14, h=.15, wob=.04, lobe=.026, k=7, bub=5, oval=.045),
    thin=dict(w=.09, h=.085, wob=.016, lobe=.008, k=5, bub=2, oval=.01),
    pan=dict(w=.1, h=.2, wob=.006, lobe=0, k=4, bub=2, oval=0, rect=1))
class Pizza:
    def __init__(s, pid, form, char=1.):
        s.id = pid; s.r = rng_of(pid, 'pizza'); s.seed = seed_of(pid) % 100000; s.form = FORMS[form]; s.formname = form; s.parts = []; s.char = char; s.taken = []; s.crust()
    # outline and rim as smooth loops
    def _loop(s, a, scale, seed): return noise(np.stack([np.cos(a), np.sin(a)], -1) * scale + 7, 1., s.seed + seed)
    def crust(s):
        F = s.form; r = s.r; na, nt = (750, 180) if QUICK else (1500, 230); a = np.linspace(0, 2 * np.pi, na, endpoint=False); ph = r.uniform(0, 6.28, 4)
        def outline(a):
            R = 1 + F['wob'] * 1.4 * s._loop(a, 1.1, 1) + F['wob'] * .5 * s._loop(a, 3.4, 2) + F['lobe'] * np.cos(F['k'] * a + ph[0] + .7 * np.sin(a + ph[2])) + F['oval'] * np.cos(2 * a + ph[1])
            if F.get('rect'): c, q = np.abs(np.cos(a)), np.abs(np.sin(a)); R = R * ((c / 1.02) ** 9 + (q / .8) ** 9) ** (-1 / 9) 
            return R
        s.W = lambda a: F['w'] * (1 + .3 * s._loop(a, 1.5, 3) + .14 * s._loop(a, 5, 4)); hh = lambda a: F['h'] * (1 + .3 * s._loop(a, 1.3, 5) + .16 * s._loop(a, 4.5, 6)); s.R = outline; s.Rin = lambda a: outline(a) - s.W(a)
        s.base = .05 if not F.get('rect') else .12; R = outline(a)[:, None]; W = s.W(a)[:, None]; H = hh(a)[:, None]
        # cross-section: flat centre, soft climb to the ridge, rolled outer edge, browned underside
        half = W * .47; Rc = R - half; nc = 130; t = np.linspace(0, 1, nc)[None] ** .85; rr = t * Rc; up = np.clip((rr - (R - W * 1.12)) / (Rc - (R - W * 1.12)), 0, 1); z = s.base + (H - s.base) * np.sin(np.pi / 2 * up) ** 1.55
        ph2 = np.linspace(np.pi / 2, -np.pi / 2, nt - nc - 12 + 1)[1:][None]; zb = H * .47; cr = np.cos(ph2) ** .92; r2 = Rc + half * cr; z2 = np.where(ph2 > 0, zb + (H - zb) * np.sin(np.abs(ph2)), zb - zb * np.sin(np.abs(ph2)) ** .8); t3 = np.linspace(1, 0, 12)[None]; r3 = Rc * t3; z3 = np.zeros_like(r3)
        rr = np.concatenate([rr, r2, r3], 1); zz = np.concatenate([z, z2, z3], 1); A = np.broadcast_to(a[:, None], rr.shape); P = np.stack([rr * np.cos(A), rr * np.sin(A), zz], -1)
        nr = np.gradient(rr, axis=1); nz = np.gradient(zz, axis=1); ln = np.hypot(nr, nz) + 1e-9; Nn = np.stack([-nz / ln * np.cos(A), -nz / ln * np.sin(A), nr / ln], -1)   # outward normal
        rim = step(R - W * 1.15, R - W * .8, rr) * (np.arange(rr.shape[1])[None] < nt - 12); d = rim * (.02 * noise(P, 3.2, s.seed) + .012 * noise(P, 8, s.seed + 1) + .0045 * fbm(P, 22, 2, s.seed + 2)); d += (1 - rim) * .004 * noise(P, 9, s.seed + 3) * (zz > .01)
        # puffed bubbles on and beside the ridge
        s.bub = []; blist = np.zeros(rr.shape)
        for i in range(F['bub']):
            ba = r.uniform(0, 6.283); br = r.uniform(.045, .1) * (F['h'] / .18) ** .5; q = r.choice([.4, .55, .85], p=[.5, .3, .2]); c = V(np.cos(ba), np.sin(ba)) * (float(s.R(V(ba))[0]) - float(s.W(V(ba))[0]) * q); D = np.hypot(P[..., 0] - c[0], P[..., 1] - c[1]) / br; D = D * (1 + .35 * noise(P, 7, s.seed + 200 + i)) + .1 * noise(P, 22, s.seed + 230 + i); hot = r.choice([.25, .6, 1.], p=[.4, .35, .25]); g = np.where(D < 1, (1 - np.minimum(D, 1) ** 2) ** 1.4, 0) * (zz > s.base * .7); d += g * br * .55; blist = np.maximum(blist, g * hot); s.bub.append((c, br))
        P = P + Nn * d[..., None]; P[..., 2] = np.maximum(P[..., 2], 0 if True else 0)
        # paint: cream -> gold -> brown along the ridges, leopard blisters gathered in groups
        side = step(R - W * 1.0, R - W * .55, rr); top = np.clip(Nn[..., 2], -1, 1); n1 = noise(P, 2.1, s.seed + 9); n2 = noise(P, 7, s.seed + 10); ht = np.clip((P[..., 2] - s.base) / (F['h'] * 1.15), 0, 1.4)
        toast = side * (.3 + .3 * ht + .22 * n1 + .14 * n2 + .9 * np.clip(d - .008, 0, .05) / .05 * .5) + .32 * step(.25, -.35, top) * side + .42 * step(.25, .95, blist); toast *= .8 + .35 * s.char
        C = ramp(toast, [(0, '#EED7A6'), (.22, '#EBCB90'), (.45, '#DDA458'), (.68, '#BD7434'), (.9, '#84451F'), (1.1, '#4A2314')]); C = mix_arr(C, lin('#8A5226'), step(.02, 0, zz) * (top < -.5))
        nsp = int((165 if not F.get('rect') else 40) * s.char * (F['w'] / .16) ** .5); hub = r.uniform(0, 6.283, 11); char = np.zeros(rr.shape); ring = np.zeros(rr.shape); u = np.arange(rr.shape[1]); arc = np.cumsum(np.concatenate([[0], np.hypot(np.diff(rr[0]), np.diff(zz[0]))])); lo = np.searchsorted(rr[0, :nc], (R - W * .95)[0, 0]); hi = nt - 24
        for i in range(nsp):
            sa = (r.choice(hub) + r.normal(0, .2)) if r.random() < .72 else r.uniform(0, 6.283); size = np.clip(r.lognormal(-3.95, .52), .008, .06); ia = int(sa / 6.28318 * na) % na; j = int(np.clip(r.normal((lo + hi) * .5, (hi - lo) * .24), lo, hi)); w = int(size * 2.4 * na / 6.283) + 3; ii = np.arange(ia - w, ia + w + 1) % na; c = P[ia, j]; q = P[ii] - c; st = r.uniform(.6, 1.5); tang = V(-np.sin(sa), np.cos(sa), 0); al = q @ tang; dist = np.sqrt(np.maximum((q ** 2).sum(-1) - al ** 2, 0) * st + al ** 2 / st) / size; dist += .32 * noise(P[ii], 1.6 / size * .5, i); dark = r.uniform(.45, 1.); char[ii] = np.maximum(char[ii], step(1.08, .55, dist) * dark); ring[ii] = np.maximum(ring[ii], step(1.9, .9, dist) * .6)
        C = mix_arr(C, lin('#A8632C'), ring * .65); C = mix_arr(C, ramp(char, [(0, '#8A4A22'), (.6, '#5A2C18'), (.85, '#2E1711'), (1, '#1C100E')]), np.minimum(char * 1.5, 1)); P = P + Nn * (char * .0045)[..., None]
        fl = step(.45, .8, noise(P, 4, s.seed + 20)) * step(.1, .5, noise(P, 60, s.seed + 21)) * side * .38 * (char < .1); C = mix_arr(C, lin('#FBF2DE'), fl)
        m = Mesh(P.reshape(-1, 3), grid_faces(na, rr.shape[1], True), C.reshape(-1, 3), (char * .5).ravel() + .12); s.parts.append(('Crust', m, 'dough'))
        # height map of the upper surface
        aa = GA % (2 * np.pi) / (2 * np.pi) * na; i0 = aa.astype(int) % na; fa = aa - np.floor(aa); i1 = (i0 + 1) % na; Rcg = Rc[:, 0][i0] * (1 - fa) + Rc[:, 0][i1] * fa; tj = np.clip(GR / Rcg, 0, 1) ** (1 / .85) * (nc - 1); j0 = np.minimum(tj.astype(int), nc - 2); fj = tj - j0; Z = P[..., 2]
        s.H = (Z[i0, j0] * (1 - fj) + Z[i0, j0+1] * fj) * (1 - fa) + (Z[i1, j0] * (1 - fj) + Z[i1, j0+1] * fj) * fa; Rg = np.interp(GA % (2 * np.pi), np.append(a, 2 * np.pi), np.append(R[:, 0], R[0, 0])); s.H = np.where(GR < Rg - .01, s.H, -1.); s.Rg = Rg; s.Wg = np.interp(GA % (2 * np.pi), np.append(a, 2 * np.pi), np.append(W[:, 0], W[0, 0])); s.Hdough = s.H.copy()
    # ------------------------------------------------------------ poured layers
    def layer(s, name, d, thick, col, kind, gloss=0, roll=.03, bump=None, sag=None):
        """d = signed distance to the outline (positive inside). thickness rises quickly then stays, so edges look rolled"""
        T_ = thick * (1 - np.exp(-np.maximum(d, 0) / roll)) ** .6 if np.isscalar(thick) else thick * (1 - np.exp(-np.maximum(d, 0) / roll)) ** .6
        if bump is not None: T_ = T_ * (1 + bump)
        mask = (d > -CELL * 1.5) & (s.H > -.5); base = s.H if sag is None else blur(s.H, sag); Z = np.where(d > 0, np.maximum(base + T_, s.H + T_ * .35), s.H - .012); idx = np.full(d.shape, -1); idx[mask] = np.arange(mask.sum()); q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4); q = q[(q >= 0).all(1)]; q = q[::1]
        # nudge the outside row of points onto the true outline so edges are not jagged
        g0, g1 = np.gradient(d, CELL); gl = np.maximum(g0 ** 2 + g1 ** 2, .05); out = mask & (d <= 0); X, Y = GX.copy(), GY.copy(); X[out] -= (d * g1 / gl)[out].clip(-CELL * 2, CELL * 2); Y[out] -= (d * g0 / gl)[out].clip(-CELL * 2, CELL * 2)
        v = np.stack([X[mask], Y[mask], Z[mask]], 1); gl_ = np.broadcast_to(gloss, d.shape)[mask]; s.parts.append((name, Mesh(v, q, np.broadcast_to(col, d.shape + (3,))[mask], gl_), kind)); s.H = np.where(d > 0, np.maximum(s.H, Z), s.H); return T_
    def inner(s, gap): return s.Rg - s.Wg - gap - GR
    def sauce(s, kind='tomato', spread=.0, thick=.022):
        S = {'tomato': ('#B3271A', '#D43C22', '#8C1C14', '#E2612C'), 'vodka': ('#D9743F', '#E58C54', '#C4552C', '#EBA66B'), 'white': ('#F1E2BE', '#FFFAEC', '#D9B273', '#E3C078'), 'oil': ('#DDB565', '#EBCF8E', '#BE8232', '#D29A3A'), 'pesto': ('#5E7F35', '#7A9A45', '#43642A', '#93A747'), 'pumpkin': ('#D98A32', '#E8A045', '#BE6D22', '#EBB35A'), 'bbq': ('#6E2A1A', '#8A3A22', '#4E1C14', '#9A4A2A')}[kind]
        n = noise(GP, 3.3, s.seed + 40) * .035 + noise(GP, 11, s.seed + 41) * .014 + noise(GP, 30, s.seed + 42) * .006; d = s.inner(.012 - spread) + n; turn = s.r.uniform(0, 6); sp = np.sin(GA + turn + GR * 34 + 3.2 * noise(GP, 2.4, s.seed + 43)); f1 = fbm(GP, 7, 2, s.seed + 44); f2 = noise(GP, 38, s.seed + 45)
        thin = step(.0, .09, d); C = ramp(.5 + .5 * (f1 * .9 + .22 * sp + .3 * f2), [(0, S[2]), (.45, S[0]), (1, S[1])]); C = mix_arr(C, lin(S[3]), (1 - thin) * .75); pulp = step(.42, .62, noise(GP, 26, s.seed + 46)) * thin
        if kind in ('white', 'oil'):   # baked golden patches and small blisters
            gold = step(.12, .6, noise(GP, 4.5, s.seed + 48) + .45 * noise(GP, 15, s.seed + 49)); C = mix_arr(C, lin('#D59A48'), gold * .55); bs = step(.5, .68, noise(GP, 12, s.seed + 50) + .25 * noise(GP, 34, s.seed + 51)); C = mix_arr(C, lin('#8E5324'), bs * .8)
        if kind in ('tomato', 'vodka'): C = mix_arr(C, lin('#DE4A2C' if kind == 'tomato' else '#C9421F'), pulp * .6)
        pool = step(.15, .5, noise(GP, 5, s.seed + 47) - .3 * sp); b = .22 * sp + .5 * f1 + .55 * pulp + .25 * f2; s.layer('Sauce_' + kind, d, thick * (1. if kind in ('tomato', 'vodka') else .6), C, 'sauce', gloss=.25 + .6 * pool, roll=.035, bump=b * .75)
    def cheese(s, blobs, thick=.03, tone='fior', brown=.5, smooth=.05, name='Cheese', lift=.0):
        """blobs = [(x, y, radius)...] that melt into unequal puddles"""
        d = np.full(GR.shape, 9.); wob = noise(GP, 6.5, s.seed + 60) * .022 + noise(GP, 17, s.seed + 61) * .01
        for (x, y, rad) in blobs:
            q = np.hypot(GX - x, GY - y); a = np.arctan2(GY - y, GX - x); sd = int(abs(x * 977 + y * 311) * 100) % 9999; e = 1 + .2 * np.cos(2 * a + sd) + .1 * np.cos(3 * a + sd * 2.3) + .03 * np.cos(5 * a + sd * 1.7); d = smin(d, q - rad * e, smooth)
        d = np.minimum(-d + wob, s.inner(-.02) + wob); TN = {'fior': ('#FBEFD2', '#FFFAEA', '#F0D09A'), 'mozz': ('#EFD9A4', '#F6E8C2', '#E2B56C'), 'ricotta': ('#FAF4E6', '#FFFBF0', '#F0E3C8'), 'gorg': ('#EFE5C4', '#F7EFD6', '#DCCB9A'), 'scam': ('#E9BF72', '#F1D28E', '#CE9445')}[tone]
        lump = fbm(GP, 8, 2, s.seed + 62); lump2 = noise(GP, 24, s.seed + 63); inside = step(0, .05, d); C = ramp(.5 + .6 * lump, [(0, TN[2]), (.4, TN[0]), (1, TN[1])]); C = mix_arr(C, lin(TN[2]), (1 - inside) * .6)
        bl = np.zeros(d.shape); r = s.r
        for (x, y, rad) in blobs:
            for _ in range(int(r.integers(1, 4) * (rad / .12) * brown * 2.4)):
                t, u = r.uniform(0, 6.28), r.uniform(0, .75) * rad; c = (x + u * np.cos(t), y + u * np.sin(t)); sz = r.uniform(.012, .04); q = np.hypot(GX - c[0], GY - c[1]) / sz + .5 * noise(GP, 32, s.seed + 64); bl = np.maximum(bl, step(1.25, .3, q) * r.uniform(.4, 1))
        C = mix_arr(C, ramp(bl, [(0, '#E7B768'), (.55, '#C98436'), (.85, '#8E4C22'), (1, '#6A3218')]), np.minimum(bl * 1.25, 1)); s.layer(name, d, thick, C, 'cheese', gloss=.35 + .45 * step(-.2, .5, lump) - .3 * bl, roll=.028, bump=.3 * lump + .12 * lump2 + .55 * bl, sag=.012); s.cheese_d = np.maximum(getattr(s, 'cheese_d', d), d); return d
    def shreds(s, cover=.75, tone='mozz', thick=.024, brown=1.):
        """even, melted grated cheese with sauce showing through"""
        n = fbm(GP, 5.5, 3, s.seed + 70) * .5 + .3 * noise(GP, 19, s.seed + 71); d = np.minimum((n + (cover - .5) * .8) * .11, s.inner(-.012) + .02 * noise(GP, 14, s.seed + 72)); TN = {'mozz': ('#F0CC7E', '#F9E6B2', '#DE9F48'), 'scam': ('#E9BF72', '#F1D28E', '#CE9445'), 'ched': ('#EFB24A', '#F7CE7C', '#D98A2C')}[tone]; lump = fbm(GP, 11, 3, s.seed + 73); C = ramp(.5 + .7 * lump, [(0, TN[2]), (.45, TN[0]), (1, TN[1])]); C = mix_arr(C, lin('#D98A45'), (1 - step(0, .04, d)) * .5); bl = step(.2, .55, noise(GP, 8, s.seed + 74) * .65 + .5 * noise(GP, 25, s.seed + 75)) * .95 * brown
        C = mix_arr(C, ramp(bl, [(0, '#E3AC5C'), (.7, '#BC7430'), (1, '#8A4A22')]), bl); s.layer('Cheese_shredded', d, thick, C, 'cheese', gloss=.55 - .3 * bl, roll=.02, bump=.45 * lump + .3 * bl, sag=.01)
    def oil(s, n=6, col='#D2A21E', name='Olive_oil', w=.011, zig=0, kind='oil'):
        """restrained thin arcs and a few droplets"""
        r = s.r; d = np.full(GR.shape, 9.); zang = r.uniform(0, 3.14)
        for i in range(n):
            a0 = r.uniform(0, 6.28); rad = r.uniform(.12, .66); sweep = r.uniform(.35, .95) * r.choice([-1, 1]); t = np.linspace(0, 1, 13); a = a0 + sweep * t; R_ = rad + r.uniform(-.12, .12) * t + .03 * np.sin(t * 5 + i); wd = w * (.35 + 1.0 * np.sin(np.pi * t) ** .7)
            if zig: ph_ = zang; u_ = (i + .5) / n * 2 - 1 + r.normal(0, .03); hl = np.sqrt(max(1 - u_ * u_, .05)) * .76; tt = np.linspace(-1, 1, 13) * (1 if i % 2 else -1); lx = tt * hl; ly = u_ * .74 + .045 * np.sin(tt * 4 + i); X_, Y_ = lx * np.cos(ph_) - ly * np.sin(ph_), lx * np.sin(ph_) + ly * np.cos(ph_); R_, a = np.hypot(X_, Y_), np.arctan2(Y_, X_); wd = w * (.75 + .3 * np.sin(t * 9 + i))
            for k in range(12):
                A = V(R_[k] * np.cos(a[k]), R_[k] * np.sin(a[k])); B = V(R_[k+1] * np.cos(a[k+1]), R_[k+1] * np.sin(a[k+1])); ab = B - A; q = GP - A; h = np.clip(q @ ab / (ab @ ab), 0, 1); d = smin(d, np.hypot(q[..., 0] - h * ab[0], q[..., 1] - h * ab[1]) - wd[k] - (wd[k+1] - wd[k]) * h, .006)
            for _ in range(int(r.integers(1, 4))): c = V(R_[-1] * np.cos(a[-1]), R_[-1] * np.sin(a[-1])) + r.normal(0, .06, 2); d = np.minimum(d, np.hypot(GX - c[0], GY - c[1]) - r.uniform(.006, .016))
        d = np.minimum(-d + w * .4 * noise(GP, 15, s.seed + 80), s.inner(.0)); hold = s.H; s.H = np.where(hold > -.5, blur(dilate(np.maximum(hold, 0), 2 if QUICK else 4), .014), hold); s.layer(name, d, .007 if kind == 'oil' else .013, lin(col), kind, gloss=1. if kind == 'oil' else .45, roll=.006); s.H = np.maximum(hold, np.where(d > 0, s.H, hold))
    # ------------------------------------------------------------ placing toppings
    def place(s, m, x, y, rz=0., sc=1., mode='drape', tilt=0., lift=0., kind='veg', name='Topping', soft=.03, sink=.004):
        """rest one piece on whatever is already there. drape = bends with the surface, rigid = sits on it"""
        v = m.v * sc; c, q = np.cos(rz), np.sin(rz)
        if tilt: v = v @ rot(tilt, 0, 0).T
        v = np.stack([v[:, 0] * c - v[:, 1] * q + x, v[:, 0] * q + v[:, 1] * c + y, v[:, 2]], 1)
        if mode == 'drape': r0 = max(1, int(soft / CELL)); Hs = s._soft(soft); v[:, 2] += samp(Hs, v[:, 0], v[:, 1]) + lift - v[:, 2].min() * 0 + .004
        else:
            pick = v[:, 2] < np.percentile(v[:, 2], 45); hx, hy = v[pick, 0], v[pick, 1]; gap = samp(s.H, hx, hy) - v[pick, 2]; v[:, 2] += np.percentile(gap, 82) + lift - sink
        o = Mesh(v, m.f, m.col, m.gloss); s.parts.append((name, o, kind)); ix = np.clip(np.round((v[:, 0] + LIM) / CELL).astype(int), 0, N - 1); iy = np.clip(np.round((v[:, 1] + LIM) / CELL).astype(int), 0, N - 1); x0, x1, y0, y1 = max(ix.min() - 3, 0), ix.max() + 4, max(iy.min() - 3, 0), iy.max() + 4; Z = np.full((y1 - y0, x1 - x0), -1.); np.maximum.at(Z, (iy - y0, ix - x0), v[:, 2]); Z = dilate(Z, 2); s.H[y0:y1, x0:x1] = np.maximum(s.H[y0:y1, x0:x1], Z); s._cache = None; return o
    _cache = None
    def _soft(s, soft):
        if s._cache is None or s._cache[0] != soft: s._cache = (soft, blur(np.maximum(s.H, 0), soft, 2))
        return s._cache[1]
    def spots(s, n, size, rmax=.98, space=1., rmin=0., near=None, tries=60, avoid=1., key='t'):
        """uneven but well-spaced places. bigger 'size' keeps pieces apart. near = list of points to gather around"""
        r = s.r; out = []
        for i in range(n):
            best, bs = None, -1e9
            for _ in range(tries):
                if near is not None and len(near) and r.random() < .85: c = near[int(r.integers(len(near)))]; x, y = V(c[0], c[1]) + r.normal(0, size * 2.4, 2)
                else: a = r.uniform(0, 6.283); q = np.sqrt(r.uniform(rmin ** 2, rmax ** 2)); lim = float(s.Rin(V(a))[0]) - size * .72; x, y = q * lim * np.cos(a), q * lim * np.sin(a)
                a = np.arctan2(y, x); lim = float(s.Rin(V(a))[0]) - size * .6
                if np.hypot(x, y) > lim: continue
                d = min([np.hypot(x - t[0], y - t[1]) - (size + t[2]) * space for t in out] + [.35]); e = min([np.hypot(x - t[0], y - t[1]) - (size + t[2]) * avoid for t in s.taken if t[3] != key] + [.35]) if avoid else 0
                score = min(d, 0) * 6 + min(e, 0) * 4 + .15 * d + r.normal(0, .025)
                if score > bs: best, bs = (x, y), score
            if best is not None: out.append((*best, size, key))
        s.taken += out; return [(o[0], o[1]) for o in out]
    def scatter(s, maker, n, size, kind, name, mode='rigid', sc=(1, 1), variants=4, rmax=.98, near=None, avoid=1., space=1., tilt=(0, 0), lift=0., soft=.03, face=None, rmin=0., sink=.004):
        """maker(rng) -> Mesh. a few variants are sculpted once and reused"""
        r = s.r; lib = T.variants(maker, variants); pts = s.spots(n, size, rmax, space, rmin, near, avoid=avoid, key=name)
        for (x, y) in pts:
            rz = r.uniform(0, 6.283) if face is None else face(x, y); s.place(lib[int(r.integers(len(lib)))], x, y, rz, r.uniform(*sc) * 1.1, mode, r.uniform(*tilt), lift, kind, name, soft, sink)
        return pts
    def build(s, parent=None):
        c = coll('Pizza_' + s.id, parent); subs = {}; out = []
        for i, (n, m, k) in enumerate(s.parts):
            fam = n.split('_')[0]; g = subs.get(fam) or subs.setdefault(fam, coll(f'{s.id}_{fam}', c)); mt = OIL() if k == 'oil' else mat(k); out.append(obj(m, f'{s.id}_{n}_{i:03d}', mt, g))
        return out
    def merged(s):
        """one mesh per material, for miniatures"""
        g = {}
        for n, m, k in s.parts: g.setdefault(k, []).append(m)
        return {k: join(v) for k, v in g.items()}
def mix_arr(C, c, t): t = np.clip(t, 0, 1)[..., None]; return C * (1 - t) + c * t
def OIL():
    if 'olive_oil' in bpy.data.materials: return bpy.data.materials['olive_oil']
    m = mat('sauce', 1., wet=.08, rough=.14, spec=.6, fine=0, dent=.2).copy(); m.name = 'olive_oil'; b = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Alpha'].default_value = .62; b.inputs['Subsurface Weight'].default_value = 0; return m
