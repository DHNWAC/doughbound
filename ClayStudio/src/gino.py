"""gino.py : Gino the dough-ball cook. One continuous body, with hat, face, scarf, apron and props hung on named pivots.
A pose is a small dictionary; the whole figure is re-sculpted for it, so bends and hands stay seamless."""
from props import *
import props as PR
IV, ESP, MOU, WHITE, GREEN, RED, BRASS = '#F4DDB0', '#22120E', '#3B1D14', '#F7F1E4', '#1E4A38', '#D23A28', '#D9A441'
# lean = (sideways, forward) of the top; hands = palm centres; elbows; look = pupils/gaze; lids 0 open 1 closed
BASE = dict(lean=(0, 0), squash=1., turn=-22, armL=[(.7, -.12, 1.02), (1.02, -.3, .8), (1.0, -.78, .98)], armR=[(-.7, -.12, 1.02), (-1.08, -.3, .9), (-1.3, -.62, 1.16)], palmL=(0, 0, 0), palmR=(0, 0, 0), look=(-.02, 0), lids=0., brow=0., browtilt=0., hat=(-7, 4), hatslip=0., feet=1., cam=(9, 0), glasses=False, sit=False, happy=False)
def POSE(**k): return {**BASE, **k}
POSES = dict(
    gino=POSE(armL=[(.72, -.1, 1.02), (1.1, -.26, .74), (.98, -.8, .84)], armR=[(-.72, -.1, 1.02), (-1.14, -.24, .92), (-1.24, -.5, 1.42)], palmR=(35, 0, 0), brow=.03, browtilt=.08),
    proud=POSE(turn=-10, armL=[(.7, -.12, 1.02), (1.08, -.6, .72), (.64, -1.32, .8)], armR=[(-.7, -.12, 1.02), (-1.08, -.6, .72), (-.64, -1.32, .8)], lean=(0, -.12), brow=.07, browtilt=.06, hat=(-9, 6), lids=1., happy=True, cam=(17, 0)),
    knead=POSE(turn=-30, lean=(-.02, .42), squash=.95, armL=[(.68, -.3, 1.0), (.86, -.78, .86), (.34, -1.2, .56)], armR=[(-.68, -.3, 1.0), (-.92, -.78, .86), (-.3, -1.24, .56)], look=(0, -.03), brow=.04, browtilt=.09, hat=(-10, -10), cam=(14, 0)),
    sleep=POSE(turn=-14, lean=(.24, -.02), squash=.88, sit=True, armL=[(.8, -.2, .82), (1.16, -.7, .76), (.5, -1.2, .92)], armR=[(-.78, -.2, .8), (-1.12, -.7, .64), (-.42, -1.2, .72)], lids=1., brow=-.03, browtilt=.12, hat=(25, -7), hatslip=.15, cam=(12, 0)),
    ledger=POSE(turn=-26, lean=(0, .16), armL=[(.7, -.12, 1.02), (1.04, -.55, .82), (.62, -1.1, .98)], armR=[(-.7, -.12, 1.02), (-1.1, -.5, .8), (-.95, -1.0, 1.14)], look=(.01, -.035), brow=.05, browtilt=.03, glasses=True, cam=(13, 0)),
    peel=POSE(turn=-20, armL=[(.72, -.1, 1.02), (1.12, -.2, .8), (1.12, -.62, 1.02)], armR=[(-.72, -.1, 1.02), (-1.04, -.34, .7), (-.62, -.88, .62)], lean=(-.05, 0), hat=(-8, 3), look=(-.03, .01)),
    read=POSE(turn=-24, lean=(0, .12), armL=[(.7, -.12, 1.0), (1.08, -.62, .62), (.52, -1.36, .5)], armR=[(-.7, -.12, 1.0), (-1.08, -.62, .62), (-.52, -1.36, .5)], look=(0, -.05), brow=.07, browtilt=.1, cam=(16, 0)),
    scale=POSE(turn=-24, lean=(-.1, .08), armL=[(.7, -.12, 1.02), (1.02, -.38, 1.0), (.95, -.88, 1.18)], armR=[(-.7, -.12, 1.02), (-1.06, -.42, .98), (-.86, -.98, 1.3)], look=(-.025, -.01), brow=.06, browtilt=.04, hat=(-9, 2), cam=(10, 0)))
class Figure:
    def __init__(s, P):
        s.P = P; q = P['squash']; s.sc = V(1 + (1 - q) * .55, 1 + (1 - q) * .55, q); lx, ly = P['lean']; s.b = V(lx, -ly, 0)
        s.warp = lambda v: (np.asarray(v, float) * s.sc) + s.b * (np.clip(np.asarray(v, float)[..., 2:3], 0, 3) / 1.7) ** 1.7
        def unwarp(p): z = p[..., 2:3] / s.sc[2]; return (p - s.b * (np.clip(z, 0, 3) / 1.7) ** 1.7) / s.sc
        s.un = unwarp; tilt = np.degrees(np.arctan2(1.7 * np.array([P['lean'][1], P['lean'][0]]) / 1.7, 1.)); s.Rh = rot(tilt[0], tilt[1], 0)   # how far the head tips
        torso = union(.62, ell((0, .02, .72), (.98, .86, .66)), ell((0, -.03, 1.5), (.66, .61, .6)), ell((0, .04, .42), (.93, .83, .33))); torso = both(torso, plane((0, 0, .13), (0, 0, -1)), .16); s.rest = torso; s.body = lambda p: torso(unwarp(p))
    def hit(s, x, z, f=None, side=-1):
        """front surface point and outward normal, in rest space"""
        f = f or s.rest; y = 2. * side; p = V(x, y, z)
        for _ in range(90):
            d = float(f(p[None])[0]);
            if d < 5e-4: break
            p = p - V(0, side, 0) * d * .8
        n = unit(V(*[float(f((p + e)[None])[0] - f((p - e)[None])[0]) for e in np.eye(3) * .004])); return p, n
    def arm(s, pts):
        a = [V(*p) for p in pts]; sh = s.warp(a[0]); e = a[1]; w = a[2]; d = unit(w - e); wrist = w - d * .12; return curve([sh - unit(e - sh) * .16, sh, e, wrist, w - d * .02], [.17, .185, .15, .115, .13], 6), d, w
def gino(pose='gino', cl=None, parent=None):
    P = POSES[pose] if isinstance(pose, str) else pose; F = Figure(P); c = coll('Gino', cl); piv = {}
    def pivot(n, at, par=None):
        e = bpy.data.objects.new('PIVOT_' + n, None); e.empty_display_size = .15; c.objects.link(e); e.location = V(*at) - (V(*par['at']) if par else 0); e['at'] = [float(x) for x in at]
        if par: e.parent = par
        piv[n] = e; return e
    root = pivot('Root', (0, 0, 0)); body = pivot('Body', (0, 0, .13), root); head = pivot('Head', F.warp(V(0, 0, 1.15)), body)
    pivot('Hat', F.warp(V(0, 0, 1.95)), head); [pivot(n, F.warp(V(*P[k][0])), body) for n, k in (('ArmL', 'armL'), ('ArmR', 'armR'))]; pivot('Scarf', F.warp(V(0, -.5, 1.08)), body); pivot('Apron', F.warp(V(0, -.8, .7)), body); [pivot(n, (x, -.4, .1), root) for n, x in (('FootL', .38), ('FootR', -.38))]
    SCM = 1.25
    def put(name, m, mt, par, **mk): e = piv[par]; o = obj(m, 'Gino_' + name, mat(mt, SCM, **mk), c, e, V(*e['at'])); o.location = (0, 0, 0); return o
    # ---- body, arms and mitts: one skin
    parts = [F.body]; eyes = [(-.215, 1.545), (.215, 1.545)]
    for k, sg in (('armL', 1), ('armR', -1)):
        f, d, w = F.arm(P[k]); up = unit(np.cross(np.cross(d, V(0, 0, 1)), d) + 1e-6); sd = np.cross(d, up); fr = np.stack([d, sd, up], 1); pr = rot(*P['palm' + k[-1]]); fr = fr @ pr; mitt = union(.07, ell(w + d * .06, (.19, .155, .125), fr), ell(w + fr @ V(.0, -sg * .05, .165), (.115, .058, .06), fr @ rot(0, -52, 0))); creases = lambda p, w=w, fr=fr: union(0, *[ell(w + fr @ V(.215, y, .015), (.07, .009, .12), fr) for y in (-.05, .035)])(p); parts.append(cut(union(.08, f, mitt), creases, .025))
    skin = union(.13, *parts); sock = []
    for x, z in eyes: p, n = F.hit(x, z); sock.append((p, n))
    lidc = P['lids']; dent = lambda p: union(.0, *[ell(q + n * .02, (.085, .06, .105 * (1 - .75 * (lidc > .9)))) for q, n in sock])(F.un(p)); skin2 = cut(skin, dent, .05) if lidc < .9 else skin
    ear = None; m = iso(handmade(skin2, .016, 1.5, .0035, 6.5, 7), (-1.75, -1.65, .02), (1.75, 1.05, 2.5), .025); r = F.un(m.v); m.col = ramp(.5 + .45 * noise(m.v, 1.7, 3) + .12 * noise(m.v, 6, 5), [(0, '#E9C892'), (.5, IV), (1, '#FBEED2')]); 
    for sx in (-1, 1): m.paint('#EC8463', .62 * np.exp(-(((r[:, 0] - sx * .435) / .125) ** 2 + ((r[:, 2] - 1.425) / .085) ** 2)) * (r[:, 1] < -.1))
    m.paint('#D9A868', .45 * step(.4, .13, r[:, 2])); m.paint('#D9A868', .16 * step(.5, .75, noise(m.v, 5, 21)))
    fleck = step(1.15, .55, np.hypot((r[:, 0] - .3) / .09, (r[:, 2] - 1.8) / .055) + .5 * noise(m.v, 12, 6)) * (r[:, 1] < -.1); m.paint('#FFFDF6', fleck * .95); put('Body', m, 'dough', 'Body', sss=.05)
    # ---- face
    wp = lambda f, *a: (lambda p: f(F.un(p)))
    look = P['look']; ek = []; gl = []; lid = []; br = []
    for i, (p, n) in enumerate(sock):
        sx = -1 if i == 0 else 1; e = p + n * .012 + V(look[0] * .5, 0, look[1] * .5)
        if lidc < .9:
            ek.append(iso(ell(e, (.073, .05, .098)), e - .16, e + .16, .009)); g = e + V(-.026, -.05, .036) + V(look[0], 0, look[1]) * .3; gl.append(iso(ell(g, (.02, .013, .024)), g - .05, g + .05, .0045))
            if lidc > .02: h = .2 * (1 - lidc); lid.append(iso(both(ell(e + V(0, .004, .004), (.093, .068, .118)), plane(e + V(0, 0, .1 - .19 * lidc), (0, -.15, -1)), .012), e - .2, e + .2, .0095))
        else: a = [p + V(dx, -.012, (.045 - .062 * (dx / .1) ** 2) if P['happy'] else (-.035 + .05 * (dx / .1) ** 2)) for dx in (-.105, -.05, 0, .05, .105)]; a = [V(q[0], F.hit(q[0], q[2])[0][1] - .008, q[2]) for q in a]; ek.append(tube(a, [.01, .023, .027, .023, .01], 10, 8))
        bz = 1.735 + P['brow']; bp = []
        for t in np.linspace(-1, 1, 5): x = sx * .225 + t * .125; z = bz + .038 * (1 - t * t) + P['browtilt'] * .3 * sx * t * -1; q, nn = F.hit(x, z); bp.append(q + nn * .028)
        b = tube(bp, [.016, .037, .043, .036, .015], 12, 8, .7, (0, 1, 0)); br.append(b)
    def warped(ms): m = join(ms); m.v = F.warp(m.v); return m
    m = warped(ek); m.paint(ESP); m.gloss[:] = .7; put('Eyes', m, 'eye', 'Head')
    if gl: m = warped(gl); m.paint('#FFFFFF'); m.gloss[:] = 1; put('Eye_glints', m, 'eye', 'Head')
    if lid: m = warped(lid); m.paint('#EAD0A0'); put('Eyelids', m, 'dough', 'Head')
    m = warped(br); m.paint(MOU); put('Brows', m, 'clay', 'Head')
    np_, nn = F.hit(0, 1.43); nz = np_ + nn * .075; m = iso(handmade(ell(nz, (.148, .13, .125)), .006, 5, .001, 20, 3), nz - .22, nz + .22, .0115); m.v = F.warp(m.v); m.col = ramp(.5 + .5 * noise(m.v, 4, 2), [(0, '#F0B48C'), (1, '#F6CDA4')]); m.paint('#E88A66', .5 * step(.02, -.1, m.v[:, 2] - m.v[:, 2].mean())); m.gloss[:] = .25; put('Nose', m, 'dough', 'Head')
    mu = []
    for sx in (-1, 1):
        pts = []; 
        for x, z, off in ((.015, 1.302, .1), (.15, 1.262, .115), (.3, 1.252, .1), (.43, 1.3, .085), (.5, 1.385, .075), (.462, 1.44, .075)): q, n2 = F.hit(sx * x, z); pts.append(q + n2 * off)
        mu.append(curve(pts, [.06, .098, .088, .058, .034, .014], 7))
    gro = lambda p: .008 * np.sin(p[..., 2] * 52 + 11 * np.abs(p[..., 0]) + 1.5 * noise(p, 4, 2)); mm = lambda p: (np.minimum(mu[0](p), mu[1](p)) + gro(p)) * .85; m = iso(mm, (-.66, -1.15, 1.1), (.66, -.2, 1.56), .0125); m.v = F.warp(m.v); m.col = ramp(.5 + .5 * np.sin(m.v[:, 2] * 52 + 11 * np.abs(m.v[:, 0])), [(0, '#2A130D'), (1, '#54301F')]); m.gloss[:] = .35; put('Moustache', m, 'clay', 'Head', rough=.6)
    # ---- hat: cuff, pleats, uneven pillowy crown
    hx, hy = P['hat']; slip = P['hatslip']; at = F.warp(V(slip * 1.5, 0, 1.93 - slip * .55)); Rh = F.Rh @ rot(hy, hx, 0)
    ang = lambda p: np.arctan2(p[..., 1], p[..., 0]); cuff = cut(cyl((0, 0, -.09), (0, 0, .22), .545, .57, .05), cyl((0, 0, -.5), (0, 0, .1), .47, .5, .02), .02); cf = lambda p: cuff(p) + .006 * np.cos(ang(p) * 30) * step(-.02, .06, p[..., 2])
    zz = np.array([.1, .2, .34, .55, .78, .95, 1.06]); rr = np.array([.49, .5, .585, .675, .67, .54, .3]); zf = np.linspace(.1, 1.06, 200); kr = np.exp(-.5 * (np.arange(-40, 41) / 16) ** 2); rf = np.convolve(np.pad(np.interp(zf, zz, rr), 40, mode='edge'), kr / kr.sum(), 'valid'); ph = .5
    def crown(p):
        q = p.copy(); t = np.clip((q[..., 2] - .2) / .8, 0, 1.3); q[..., 0] = q[..., 0] + .17 * t ** 1.6; q[..., 1] = q[..., 1] + .03 * t; a = ang(q); lob = np.abs(np.cos(3 * a + ph + .35 * np.sin(a + 1) + .5 * t * np.sin(a * 2))) ** .6; rad = np.hypot(q[..., 0], q[..., 1]); k = step(.16, .5, q[..., 2]); R = np.interp(q[..., 2], zf, rf) * (1 - .24 * k * (1 - lob) + .05 * k * np.sin(a * 2 + 1)); top = 1.0 + .11 * lob * step(.1, .5, rad) - .13 * np.exp(-(rad / .16) ** 2) + .07 * np.cos(a - 2.4) * step(.1, .5, rad); side = rad - R; up = q[..., 2] - top; return (smin(-smin(-side, -up, .28), 9, 0) + .004 * np.cos(ang(p) * 30) * step(.5, .2, p[..., 2])) * .72
    crown2 = both(crown, plane((0, 0, .12), (0, 0, -1)), .03); hf = union(.02, cf, crown2); m = iso(handmade(hf, .014, 2.2, .003, 8, 4), (-1.1, -.95, -.18), (.95, .95, 1.4), .02); a = np.arctan2(m.v[:, 1], m.v[:, 0]); m.col = ramp(.55 + .4 * noise(m.v, 2, 6), [(0, '#EADFC9'), (.5, WHITE), (1, '#FFFDF7')]); m.paint('#E3D3B4', .4 * step(.24, .2, m.v[:, 2]) * step(.12, .2, m.v[:, 2])); m.v = m.v @ Rh.T + at; put('Toque', m, 'cloth', 'Hat', fine=.35, sss=.03)
    # ---- red scarf: rolled band round the neck, knot and two tails on one side
    zc = 1.075; band = lambda p: both(grow_(F.rest, .06), lambda q: np.abs(q[..., 2] - zc - .035 * np.sin(np.arctan2(q[..., 1], q[..., 0]) * 2 + 1)) - .085, .045)(p) + .012 * np.sin(p[..., 2] * 58 + 3 * np.sin(np.arctan2(p[..., 1], p[..., 0]) * 3)); fl_p, fl_n = F.hit(-.02, .98); kp, kn = F.hit(.4, 1.045); kp = kp + kn * .11; knot = lambda p: ell(kp, (.1, .085, .105), rot(0, 20, 20))(p) + .008 * np.sin(p[..., 0] * 60)
    m1 = iso(handmade(union(.02, band, knot), .006, 4, .002, 12, 8), (-1.05, -1.1, .9), (1.05, 1.0, 1.28), .018); tl = []
    for (dx, L, w0) in ((-.02, .33, .1), (.16, .27, .09)):
        u = np.linspace(0, 1, 18)[:, None]; v = np.linspace(-1, 1, 9)[None]; x = kp[0] + dx * u * 1.6 + w0 * (.35 + .9 * u) * v + .02 * np.sin(u * 5); z = kp[2] - .04 - L * u - .03 * np.abs(v) * u; yy = np.array([F.hit(float(a), float(max(b, .3)))[0][1] for a, b in zip(np.broadcast_to(x, (18, 9)).ravel(), np.broadcast_to(z, (18, 9)).ravel())]).reshape(18, 9) - .085 - .025 * np.sin(v * 4 + u * 3); tl.append(sheet(np.stack(np.broadcast_arrays(x, yy, z), -1), .032))
    m = join([m1] + tl); m.v = F.warp(m.v); two_tone(m, RED, .16, 3); m.gloss[:] = 0; put('Scarf', m, 'cloth', 'Scarf')
    # ---- apron: an offset skin cut to shape, with pocket, straps, brass and a pressed seam
    def mask(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; w = np.interp(z, [.2, .3, .62, .72, .82, 1.02], [.7, .78, .8, .66, .44, .37]); return np.maximum(np.maximum(np.abs(x) - w, np.maximum(z - .985 - .03 * np.cos(x * 6), .235 + .02 * np.sin(x * 7) - z)), y + .02)
    def apron(p): d = F.rest(p); mk = mask(p); seam = .013 * np.exp(-((mk + .05) / .011) ** 2) * (np.sin((p[..., 0] + p[..., 2]) * 75) > -.5); return -smin(-(np.maximum(d - .047 + seam, -(d + .03))), -mk, .035)
    pk = lambda p: np.maximum(np.abs(p[..., 0]) - .25 + .02 * step(.62, .4, p[..., 2]), np.maximum(p[..., 2] - .655, .4 - p[..., 2])) ; pocket = lambda p: -smin(-(np.maximum(F.rest(p) - .078 + .012 * np.exp(-((pk(p) + .035) / .01) ** 2), -(F.rest(p) - .02))), -pk(p), .03)
    m = iso(handmade(union(.006, apron, pocket), .008, 2.6, .002, 9, 12), (-1.05, -1.1, .14), (1.05, .1, 1.08), .0165); sm = np.exp(-((mask(m.v) + .05) / .013) ** 2); m.col = ramp(.5 + .5 * noise(m.v, 2.2, 7), [(0, '#173C2E'), (1, '#2B6049')]); m.paint('#7FA48A', sm * .35); m.paint('#E9E6D6', step(.1, .9, noise(m.v, 3.1, 3) * .75 + .4 * noise(m.v, 26, 8)) * .3); m.v = F.warp(m.v); put('Apron', m, 'cloth', 'Apron')
    st = []; bs = []
    for sx in (-1, 1):
        pts = []
        for x, z in ((.31, .93), (.4, 1.02), (.5, 1.09)): q, n2 = F.hit(sx * x, z); pts.append(q + n2 * .075)
        st.append(tube(pts, [.045, .045, .04], 10, 7, .45, (0, 1, .3))); q, n2 = F.hit(sx * .3, .915); bc = q + n2 * .075; bs.append(iso(union(.01, cyl(bc - n2 * .01, bc + n2 * .03, .05, .044, .012), torus(bc + n2 * .03, .032, .012, frame_(n2))), bc - .09, bc + .09, .0075)); q, n2 = F.hit(sx * .2, .62); bs.append(iso(cyl(q + n2 * .07, q + n2 * .1, .024, .02, .008), q - .14, q + .14, .0075))
        a = [];
        for t in np.linspace(0, 1, 6): ang_ = -1.57 + sx * (.83 + 1.0 * t); d = V(np.cos(ang_), np.sin(ang_), 0); o = V(0, 0, .67); rr_ = 1.4
        # waist tie wraps round the sides
        for t in np.linspace(0, 1, 7):
            ang_ = -1.5708 + sx * (.78 + 1.1 * t); d = V(np.cos(ang_), np.sin(ang_), 0); lo_, hi_ = .2, 1.6
            for _ in range(22): md = (lo_ + hi_) / 2; lo_, hi_ = (md, hi_) if float(F.rest((V(0, 0, .675 - .03 * t) + d * md)[None])[0]) < 0 else (lo_, md)
            a.append(V(0, 0, .675 - .03 * t) + d * (lo_ + .02))
        st.append(tube(a, [.04] * 7, 10, 7, 1.))
    m = join(st); m.v = F.warp(m.v); two_tone(m, '#1E4A38', .1); put('Straps', m, 'cloth', 'Apron'); m = join(bs); m.v = F.warp(m.v); m.paint(BRASS); m.gloss[:] = .5; put('Brass', m, 'metal', 'Apron')
    # ---- shoes
    for n, sx in (('L', 1), ('R', -1)):
        R = rot(0, 0, sx * 14); cc = V(sx * .4, -.42, 0); up = union(.06, ell(cc + V(0, -.12, .13), (.235, .3, .15), R), ell(cc + V(0, .12, .16), (.2, .2, .17), R)); up = both(up, plane((0, 0, .055), (0, 0, -1)), .02); sole = both(grow_(up, .028), lambda p: np.abs(p[..., 2] - .045) - .04, .015); m = iso(handmade(union(.0, up, sole), .006, 4, .002, 12, 3), cc + V(-.36, -.55, -.03), cc + V(.36, .45, .38), .0165); two_tone(m, '#6A3022', .14, 3); m.paint('#E9D3A8', step(.088, .078, m.v[:, 2])); m.paint('#A9713E', step(-.35, -.75, m.normals()[:, 2])) if P['sit'] else None; m.gloss[:] = .55; m.v = (m.v - cc) @ rot(-68, 0, sx * 16).T + V(sx * .56, -1.3, .37) if P['sit'] else m.v; put('Shoe' + n, m, 'clay', 'Foot' + n)
    if P['glasses']:
        g = []; 
        for p, n in sock: cc = p + V(0, -.11, -.02); Rm = frame_(V(0, -1, .12)); g.append(torus(cc, .148, .017, Rm))
        a, b = sock[0][0] + V(.13, -.14, .02), sock[1][0] + V(-.13, -.14, .02); g.append(curve([a, (a + b) / 2 + V(0, -.02, .045), b], [.015] * 3, 5))
        for (p, n), sx in zip(sock, (-1, 1)): q, _ = F.hit(sx * .56, 1.55); g.append(curve([p + V(sx * .145, -.11, .0), F.hit(sx * .47, 1.575)[0] + V(sx * .02, -.02, 0), F.hit(sx * .57, 1.56)[0] + V(-sx * .02, .1, 0)], [.014] * 3, 5))
        m = iso(union(.01, *g), (-.72, -1.1, 1.3), (.72, -.05, 1.76), .0115); m.v = F.warp(m.v); m.paint(BRASS); m.gloss[:] = .6; put('Glasses', m, 'metal', 'Head')
    piv['Root'].rotation_euler = (0, 0, np.radians(P['turn'])); return c, piv, F
def rolling_pin(L=.62, r=.15):
    f = union(.012, cyl((-L, 0, 0), (L, 0, 0), r, None, .035), *[curve([(sx * (L - .02), 0, 0), (sx * (L + .07), 0, 0), (sx * (L + .2), 0, 0), (sx * (L + .31), 0, 0)], [.045, .05, .078, .058], 5) for sx in (-1, 1)])
    return [S('Pin', f, (-L - .42, -r - .05, -r - .05), (L + .42, r + .05, r + .05), .0125, woody(0, 1., ('#C08A50', '#E0B074', '#8A5630')), 'wood')]
def held_book():
    """an open book held up to read: covers and tomato medallion to the front, cream pages showing over the top"""
    out = []; h = .98; w = .7; a = 17; hinge = V(0, 0, 0)
    side = lambda s: rot(0, 0, s * a)
    cov = union(.03, *[box(side(s) @ V(s * w / 2, 0, h / 2), (w / 2 + .01, .028, h / 2), .024, side(s)) for s in (-1, 1)], cyl((0, .0, .01), (0, .0, h - .01), .062, None, .02))
    cov = union(.012, cov, *[torus((0, 0, z), .055, .017) for z in (.17, .32, h - .32, h - .17)])
    out.append(S('Cover', cov, (-.85, -.16, -.05), (.85, .34, h + .06), .012, '#2A52B0', 'glaze', 0., (.008, 2.6, .003, 11), rough=.46, coat=.12))
    fr = union(0, *[cut(box(side(s) @ V(s * w * .53, -.032, h / 2), (w * .375, .012, h * .405), .01, side(s)), box(side(s) @ V(s * w * .53, -.032, h / 2), (w * .335, .06, h * .375), .01, side(s)), .006) for s in (-1, 1)])
    out.append(S('Tooled_frame', fr, (-.8, -.12, 0), (.8, .3, h), .0095, '#D9A441', 'metal', .3, (.003, 5, .001, 20)))
    pg = union(0, *[box(side(s) @ V(s * (w / 2 - .01), .085, h / 2 + .012), (w / 2 - .035, .06, h / 2 - .02), .03, side(s)) for s in (-1, 1)])
    def edge(v, n): t = np.abs(v[:, 0]) * np.sin(np.radians(a)); return ramp(.5 + .5 * np.sin((v[:, 1] - t) * 190), [(0, '#D8C59C'), (1, '#F9EFD8')])
    out.append(S('Pages', pg, (-.85, -.05, -.02), (.85, .5, h + .04), .011, edge, 'cloth', 0.))
    for s in (1,):
        Rm = side(s); out += [(n, m.xf(Rm @ V(s * w * .53, -.045, h / 2), Rm, .86), k, mk) for n, m, k, mk in tomato_flat()]
    bm = [(-.12, .1, h - .03), (-.12, .06, h + .07), (-.125, -.07, h + .05), (-.13, -.085, h - .12), (-.12, -.085, h - .3)]; a_ = spline(bm, None, 7)[0]; out.append(sheet_part('Bookmark', np.stack([a_ + V(dx, 0, 0) for dx in (-.045, -.02, .02, .045)], 1), .018, '#E84938', 'cloth')); return out
_mini = {}
def mini_pizza(pid='margherita'):
    """a small copy of the real pizza generator's work, as parts"""
    from layout import compose
    if pid not in _mini:
        R = {r['id']: r for r in json.load(open(os.path.join(STUDIO, 'fixture_recipes.json')))}; R[pid]['_fixture'] = True; _mini[pid] = compose(R[pid])[0].merged()
    return _mini[pid]
def put_pizza(name, pos, R, sc, cl, parent, pid='margherita'):
    e = bpy.data.objects.new('PIVOT_' + name, None); cl.objects.link(e)
    from mathutils import Matrix
    e.location = pos; e.rotation_euler = Matrix(np.asarray(R).tolist()).to_euler(); e.scale = (sc,) * 3; e.parent = parent
    from pizza import OIL
    for k, m in mini_pizza(pid).items(): o = obj(m, name + '_' + k, OIL() if k == 'oil' else mat(k), cl); o.parent = e
    return e
def scene(pose, cl=None):
    """Gino with the props of a pose"""
    c, piv, F = gino(pose, cl); P = POSES[pose]; root = piv['Root']; hL, hR = V(*P['armL'][2]), V(*P['armR'][2])
    if pose == 'gino':
        R = rot(0, 0, 0) @ rot(46, 0, 0) @ rot(0, 0, -108); s = .68; hold = hL + V(.0, -.02, .02); o = hold - R @ V(1.02, 0, .06) * s * 1.0; place(peel(.66, 1.3, .85), 'Peel', o, R, s, c, root, 1.6); put_pizza('Mini_margherita', o + R @ V(-.02, 0, .075) * s, R, .44, c, root)
    if pose == 'proud':
        R = rot(42, 0, 0); o = (hL + hR) / 2 + V(0, -.17, .06); m = S('Plate', union(.02, cyl((0, 0, 0), (0, 0, .05), 1.02, 1.1, .03), cyl((0, 0, -.05), (0, 0, .02), .6, None, .02)), (-1.2, -1.2, -.09), (1.2, 1.2, .1), .025, woody(0, .8), 'wood'); place([m], 'Board', o, R, .65, c, root, 1.6); put_pizza('Proud_pizza', o + R @ V(0, 0, .035), R, .6, c, root, 'margherita')
    if pose == 'peel':
        s = 1.; R = rot(0, 0, 0) @ rot(0, 90, 0) @ rot(0, 0, 0); f = peel(.5, .95, 1.45); o = V(hL[0] + .02, hL[1] - .035, 2.24); Rm = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float).T; Rm = np.stack([V(0, 0, -1), V(1, 0, 0), V(0, -1, 0)], 1); place(f, 'Peel', o, rot(0, -4, 0) @ Rm, s, c, root, 1.2)
    if pose == 'knead':
        tb = S('Board', box((0, 0, .06), (.95, .5, .06), .04), (-1.05, -.6, -.03), (1.05, .6, .15), .02, lambda v, n: mix_(woody(0, 1.)(v, n), '#FBF3E2', step(-.05, .4, noise(v, 3, 9)) * (n[:, 2] > .5) * .65), 'wood'); blk = S('Block', union(.03, box((0, 0, .17), (.86, .42, .17), .06)), (-1, -.55, -.03), (1, .55, .4), .025, '#6E4122', 'wood'); y = -1.42; place([blk], 'Bench', (0, y, 0), np.eye(3), 1, c, root); place([tb], 'Knead_board', (0, y, .33), np.eye(3), 1, c, root)
        f = union(.05, ell((0, 0, .16), (.56, .33, .17)), ell((0, .1, .27), (.45, .2, .13), rot(18, 0, 0)), ell((-.2, -.14, .14), (.3, .2, .13))); f = cut(f, union(0, ell((.33, .22, .36), (.17, .16, .12)), ell((-.31, .18, .36), (.17, .16, .12)), curve([(-.42, -.12, .27), (0, -.1, .33), (.4, -.12, .25)], [.018, .03, .015], 6)), .05); n, m, k, mk = S('Folded_dough', handmade(f, .01, 4, .002, 12, 3), (-.7, -.5, -.02), (.7, .45, .5), .016, lambda v, n: ramp(.5 + .5 * noise(v, 3, 5), [(0, '#E2C692'), (.5, '#F0DCB2'), (1, '#FAEFD4')]), 'dough'); place([(n, m, k, mk)], 'Knead_dough', (0, y + .1, .43), np.eye(3), .95, c, root)
    if pose == 'sleep':
        place(flour_sack(), 'Flour_sack', (1.16, .3, .1), rot(0, 6, -10), 1.25, c, root); place(rolling_pin(), 'Rolling_pin', (.03, -1.13, .8), rot(0, -13, 0), 1., c, root)
    if pose == 'ledger':
        blk = S('Desk', union(.03, box((0, 0, .44), (1.08, .4, .05), .035), box((0, .02, .2), (.98, .33, .22), .05)), (-1.2, -.5, -.03), (1.2, .5, .55), .026, woody(0, .8), 'wood'); y = -1.5; place([blk], 'Desk', (0, y + .02, 0), np.eye(3), 1, c, root); am = adding_machine(); place(am, 'Adding_machine', (.42, y, .49), rot(0, 0, 0), .62, c, root); r0 = hR + V(.02, -.13, .0); place([receipt([(-.0, 0, .34), (0, -.03, .2), (0, 0, 0), (0, -.06, -.25), (0, -.2, -.4), (0, -.34, -.36)], .13)], 'Receipt_in_hand', r0 + V(.02, -.02, -.02), rot(0, 6, 0), 1., c, root); place(closed_ledger(.36, .25, .1), 'Ledger', (-.55, y - .05, .49), rot(0, 0, 12), 1., c, root)
    if pose == 'read':
        place(held_book(), 'Recipe_book', (hL + hR) / 2 + V(0, -.12, -.1), rot(-12, 0, 0), .9, c, root)
    if pose == 'scale':
        blk = S('Bench', union(.03, box((0, 0, .5), (1.05, .42, .05), .035), box((0, .02, .24), (.95, .35, .25), .05)), (-1.2, -.55, -.03), (1.2, .55, .62), .026, woody(0, .8), 'wood'); y = -1.52; place([blk], 'Bench', (0, y + .02, 0), np.eye(3), 1, c, root); sp = scales(False); [(m.paint('#EBB765'), mk.update(metal=.45)) for n, m, k, mk in sp if n.startswith('Pan')]; place(sp, 'Scales', (.0, y, .55), np.eye(3), .74, c, root); o = V(.41, y, .985); n, m, k, mk = dough_ball(.25, 5); place([(n, m, k, mk)], 'Weighed_dough', o, np.eye(3), .9, c, root)
        dish = S('Dish', cut(both(ell((0, 0, .15), (.25, .25, .18)), plane((0, 0, .14), (0, 0, 1)), .015), ell((0, 0, .17), (.205, .205, .15)), .012), (-.3, -.3, -.06), (.3, .3, .18), .0115, '#5B86B8', 'glaze'); ye = S('Yeast', rough(ell((0, 0, .09), (.19, .19, .05)), .02, 34, 4), (-.23, -.23, 0), (.23, .23, .18), .0095, '#C79A5A', 'nut', None, None); place([dish, ye], 'Yeast_dish', hR + V(.02, -.05, .13), rot(4, -5, 0), 1., c, root)
    return c, piv
def shoot(pose, size, spp, path):
    """build, light and photograph one pose. The figure gets a touch more light than the pizzas, so he glows on a dark page"""
    t = time.time(); reset(); sc = bpy.context.scene; sc.view_settings.exposure = .3; scene(pose); rig(1.9, (0, 0, 1.5)); e, az = POSES[pose]['cam']; camera(e, (0, 0, 1.4), 4, az); log(pose, 'built', f'{time.time()-t:.0f}s'); render(path, size, None, spp, frame=dict(margin=.08, soles=.905, margin_v=.09))
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    for p in a[1:]:
        if a[0] == 'final': shoot(p, 1024 if p == 'gino' else 768, 96, os.path.join(ART, 'gino.png' if p == 'gino' else 'poses/' + p + '.png'))
        else: shoot(p, int(a[0]), 24, os.path.join(STUDIO, 'qa', 'preview', 'g_' + p + '.png'))
