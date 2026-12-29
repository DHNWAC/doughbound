"""ginomesh.py : Gino as separate light-weight parts for the app to draw and pose live (js/gino3d.js).
Same sculpting as gino.py, no arms (the app bends those itself), with soft shading baked into the points.

    python world/ginomesh.py -- OUT.js
"""
import os, sys, json, base64
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from props import *
import gino as G
from mathutils import Vector
from mathutils.bvhtree import BVHTree

IV, ESP, MOU, WHITE, GREEN, RED, BRASS = G.IV, G.ESP, G.MOU, G.WHITE, G.GREEN, G.RED, G.BRASS


def build():
    P = G.POSE(turn=0, lean=(0, 0), hat=(-7, 4), look=(0, 0), brow=.03, browtilt=.06)
    F = G.Figure(P)
    parts, info = {}, {}

    # ---- the dough body
    eyes = [(-.215, 1.545), (.215, 1.545)]
    sock = [F.hit(x, z) for x, z in eyes]
    dent = lambda p: union(.0, *[ell(q + n * .02, (.085, .06, .105)) for q, n in sock])(p)
    skin = cut(F.rest, dent, .05)
    m = iso(handmade(skin, .016, 1.5, .0035, 6.5, 7), (-1.75, -1.65, .02), (1.75, 1.05, 2.5), .025)
    r = m.v.copy()
    m.col = ramp(.5 + .45 * noise(m.v, 1.7, 3) + .12 * noise(m.v, 6, 5), [(0, '#E9C892'), (.5, IV), (1, '#FBEED2')])
    blush = np.zeros(len(m.v))
    for sx in (-1, 1):
        k = np.exp(-(((r[:, 0] - sx * .435) / .125) ** 2 + ((r[:, 2] - 1.425) / .085) ** 2)) * (r[:, 1] < -.1)
        m.paint('#EC8463', .62 * k); blush = np.maximum(blush, k)
    m.paint('#D9A868', .45 * step(.4, .13, r[:, 2])); m.paint('#D9A868', .16 * step(.5, .75, noise(m.v, 5, 21)))
    m.gloss = blush
    parts['body'] = (m, 7000)

    # ---- face
    for i, (p, n) in enumerate(sock):
        side = 'R' if i == 0 else 'L'
        e = p + n * .012
        ek = iso(ell(e, (.073, .05, .098)), e - .16, e + .16, .009); ek.paint(ESP)
        g = e + V(-.026, -.05, .036)
        gl = iso(ell(g, (.02, .013, .024)), g - .05, g + .05, .0045); gl.paint('#FFFFFF')
        parts['eye' + side] = (ek, 260); parts['glint' + side] = (gl, 60)
        info['eye' + side] = [round(float(x), 4) for x in e]
        for happy, key in ((True, 'arc'), (False, 'shut')):
            a = [p + V(dx, -.012, (.045 - .062 * (dx / .1) ** 2) if happy else (-.035 + .05 * (dx / .1) ** 2)) for dx in (-.105, -.05, 0, .05, .105)]
            a = [V(q[0], F.hit(q[0], q[2])[0][1] - .008, q[2]) for q in a]
            t = tube(a, [.01, .023, .027, .023, .01], 10, 8); t.paint(ESP); parts[key + side] = (t, 220)
        sx = -1 if i == 0 else 1
        bz = 1.735 + .03; bp = []
        for t in np.linspace(-1, 1, 5):
            x = sx * .225 + t * .125; z = bz + .038 * (1 - t * t); q, nn = F.hit(x, z); bp.append(q + nn * .028)
        b = tube(bp, [.016, .037, .043, .036, .015], 12, 8, .7, (0, 1, 0)); b.paint(MOU); parts['brow' + side] = (b, 280)
        info['brow' + side] = [round(float(x), 4) for x in bp[2]]
    np_, nn = F.hit(0, 1.45); nz = np_ + nn * .075
    m = iso(handmade(ell(nz, (.148, .13, .125)), .006, 5, .001, 20, 3), nz - .22, nz + .22, .0115)
    m.col = ramp(.5 + .5 * noise(m.v, 4, 2), [(0, '#F0B48C'), (1, '#F6CDA4')]); m.paint('#E88A66', .5 * step(.02, -.1, m.v[:, 2] - m.v[:, 2].mean())); parts['nose'] = (m, 500)
    info['nose'] = [round(float(x), 4) for x in nz]
    for sx, side in ((-1, 'R'), (1, 'L')):
        pts = []
        for x, z, off in ((.015, 1.332, .1), (.15, 1.297, .115), (.3, 1.29, .1), (.43, 1.335, .085), (.5, 1.42, .075), (.462, 1.475, .075)):
            q, n2 = F.hit(sx * x, z); pts.append(q + n2 * off)
        cu = curve(pts, [.06, .098, .088, .058, .034, .014], 7)
        gro = lambda p: .008 * np.sin(p[..., 2] * 52 + 11 * np.abs(p[..., 0]) + 1.5 * noise(p, 4, 2))
        mm = lambda p, cu=cu: (cu(p) + gro(p)) * .85
        lo, hi = (0, -1.15, 1.1) if sx > 0 else (-.66, -1.15, 1.1), (.66, -.2, 1.56) if sx > 0 else (0, -.2, 1.56)
        m = iso(mm, V(*lo) - (.03 if sx > 0 else 0), V(*hi) + (.03 if sx < 0 else 0), .0125)
        m.col = ramp(.5 + .5 * np.sin(m.v[:, 2] * 52 + 11 * np.abs(m.v[:, 0])), [(0, '#2A130D'), (1, '#54301F')])
        parts['stache' + side] = (m, 900)
        info['stache' + side] = [round(float(x), 4) for x in pts[0]]
    q, n2 = F.hit(0, 1.15); side, _ = F.hit(.16, 1.15); info['bend'] = round(float((side[1] - q[1]) / .0256), 3)
    info['mouth'] = [round(float(x), 4) for x in q]

    # ---- hat, built about the point it sits on
    ang = lambda p: np.arctan2(p[..., 1], p[..., 0])
    cuff = cut(cyl((0, 0, -.09), (0, 0, .22), .545, .57, .05), cyl((0, 0, -.5), (0, 0, .1), .47, .5, .02), .02)
    cf = lambda p: cuff(p) + .006 * np.cos(ang(p) * 30) * step(-.02, .06, p[..., 2])
    zz = np.array([.1, .2, .34, .55, .78, .95, 1.06]); rr = np.array([.49, .5, .585, .675, .67, .54, .3]); zf = np.linspace(.1, 1.06, 200)
    kr = np.exp(-.5 * (np.arange(-40, 41) / 16) ** 2); rf = np.convolve(np.pad(np.interp(zf, zz, rr), 40, mode='edge'), kr / kr.sum(), 'valid'); ph = .5

    def crown(p):
        q = p.copy(); t = np.clip((q[..., 2] - .2) / .8, 0, 1.3); q[..., 0] = q[..., 0] + .17 * t ** 1.6; q[..., 1] = q[..., 1] + .03 * t; a = ang(q)
        lob = np.abs(np.cos(3 * a + ph + .35 * np.sin(a + 1) + .5 * t * np.sin(a * 2))) ** .6; rad = np.hypot(q[..., 0], q[..., 1]); k = step(.16, .5, q[..., 2])
        R = np.interp(q[..., 2], zf, rf) * (1 - .24 * k * (1 - lob) + .05 * k * np.sin(a * 2 + 1)); top = 1.0 + .11 * lob * step(.1, .5, rad) - .13 * np.exp(-(rad / .16) ** 2) + .07 * np.cos(a - 2.4) * step(.1, .5, rad)
        side = rad - R; up = q[..., 2] - top
        return (smin(-smin(-side, -up, .28), 9, 0) + .004 * np.cos(ang(p) * 30) * step(.5, .2, p[..., 2])) * .72
    crown2 = both(crown, plane((0, 0, .12), (0, 0, -1)), .03); hf = union(.02, cf, crown2)
    m = iso(handmade(hf, .014, 2.2, .003, 8, 4), (-1.1, -.95, -.18), (.95, .95, 1.4), .022)
    m.col = ramp(.55 + .4 * noise(m.v, 2, 6), [(0, '#EADFC9'), (.5, WHITE), (1, '#FFFDF7')]); m.paint('#E3D3B4', .4 * step(.24, .2, m.v[:, 2]) * step(.12, .2, m.v[:, 2]))
    parts['hat'] = (m, 3600)
    info['hat'] = [0, 0, 1.93]

    # ---- scarf
    zc = .985
    band = lambda p: both(grow_(F.rest, .06), lambda q: np.abs(q[..., 2] - zc - .035 * np.sin(np.arctan2(q[..., 1], q[..., 0]) * 2 + 1)) - .085, .045)(p) + .012 * np.sin(p[..., 2] * 58 + 3 * np.sin(np.arctan2(p[..., 1], p[..., 0]) * 3))
    kp, kn = F.hit(.4, .955); kp = kp + kn * .11; knot = lambda p: ell(kp, (.1, .085, .105), rot(0, 20, 20))(p) + .008 * np.sin(p[..., 0] * 60)
    m1 = iso(handmade(union(.02, band, knot), .006, 4, .002, 12, 8), (-1.1, -1.15, .8), (1.1, 1.05, 1.2), .018)
    tl = []
    for (dx, L, w0) in ((-.02, .33, .1), (.16, .27, .09)):
        u = np.linspace(0, 1, 18)[:, None]; v = np.linspace(-1, 1, 9)[None]; x = kp[0] + dx * u * 1.6 + w0 * (.35 + .9 * u) * v + .02 * np.sin(u * 5); z = kp[2] - .04 - L * u - .03 * np.abs(v) * u
        yy = np.array([F.hit(float(a), float(max(b, .3)))[0][1] for a, b in zip(np.broadcast_to(x, (18, 9)).ravel(), np.broadcast_to(z, (18, 9)).ravel())]).reshape(18, 9) - .085 - .025 * np.sin(v * 4 + u * 3)
        tl.append(sheet(np.stack(np.broadcast_arrays(x, yy, z), -1), .032))
    m = join([m1] + tl); two_tone(m, RED, .16, 3); parts['scarf'] = (m, 1700)

    # ---- apron, straps, brass
    def mask(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; w = np.interp(z, [.2, .3, .62, .72, .82, 1.02], [.7, .78, .8, .66, .44, .37])
        return np.maximum(np.maximum(np.abs(x) - w, np.maximum(z - .985 - .03 * np.cos(x * 6), .235 + .02 * np.sin(x * 7) - z)), y + .02)

    def apron(p):
        d = F.rest(p); mk = mask(p); seam = .013 * np.exp(-((mk + .05) / .011) ** 2) * (np.sin((p[..., 0] + p[..., 2]) * 75) > -.5)
        return -smin(-(np.maximum(d - .047 + seam, -(d + .03))), -mk, .035)
    pk = lambda p: np.maximum(np.abs(p[..., 0]) - .25 + .02 * step(.62, .4, p[..., 2]), np.maximum(p[..., 2] - .655, .4 - p[..., 2]))
    pocket = lambda p: -smin(-(np.maximum(F.rest(p) - .078 + .012 * np.exp(-((pk(p) + .035) / .01) ** 2), -(F.rest(p) - .02))), -pk(p), .03)
    m = iso(handmade(union(.006, apron, pocket), .008, 2.6, .002, 9, 12), (-1.05, -1.1, .14), (1.05, .1, 1.08), .0165)
    sm = np.exp(-((mask(m.v) + .05) / .013) ** 2); m.col = ramp(.5 + .5 * noise(m.v, 2.2, 7), [(0, '#173C2E'), (1, '#2B6049')]); m.paint('#7FA48A', sm * .35)
    m.paint('#E9E6D6', step(.1, .9, noise(m.v, 3.1, 3) * .75 + .4 * noise(m.v, 26, 8)) * .3)
    apr = m; st = []; bs = []
    for sx in (-1, 1):
        pts = []
        for x, z in ((.31, .93), (.4, 1.02), (.5, 1.09)):
            q, n2 = F.hit(sx * x, z); pts.append(q + n2 * .075)
        st.append(tube(pts, [.045, .045, .04], 10, 7, .45, (0, 1, .3))); q, n2 = F.hit(sx * .3, .915); bc = q + n2 * .075
        bs.append(iso(union(.01, cyl(bc - n2 * .01, bc + n2 * .03, .05, .044, .012), torus(bc + n2 * .03, .032, .012, frame_(n2))), bc - .09, bc + .09, .0075))
        q, n2 = F.hit(sx * .2, .62); bs.append(iso(cyl(q + n2 * .07, q + n2 * .1, .024, .02, .008), q - .14, q + .14, .0075))
        a = []
        for t in np.linspace(0, 1, 7):
            ang_ = -1.5708 + sx * (.78 + 1.1 * t); d = V(np.cos(ang_), np.sin(ang_), 0); lo_, hi_ = .2, 1.6
            for _ in range(22):
                md = (lo_ + hi_) / 2; lo_, hi_ = (md, hi_) if float(F.rest((V(0, 0, .675 - .03 * t) + d * md)[None])[0]) < 0 else (lo_, md)
            a.append(V(0, 0, .675 - .03 * t) + d * (lo_ + .02))
        st.append(tube(a, [.04] * 7, 10, 7, 1.))
    s = join(st); two_tone(s, '#1E4A38', .1); b = join(bs); b.paint(BRASS)
    parts['apron'] = (apr, 2200); parts['straps'] = (s, 700); parts['brass'] = (b, 240)

    # ---- shoes, each about its own middle on the floor
    for side, sx in (('L', 1), ('R', -1)):
        R = rot(0, 0, sx * 14); cc = V(sx * .4, -.42, 0)
        up = union(.06, ell(cc + V(0, -.12, .13), (.235, .3, .15), R), ell(cc + V(0, .12, .16), (.2, .2, .17), R)); up = both(up, plane((0, 0, .055), (0, 0, -1)), .02)
        sole = both(grow_(up, .028), lambda p: np.abs(p[..., 2] - .045) - .04, .015)
        m = iso(handmade(union(.0, up, sole), .006, 4, .002, 12, 3), cc + V(-.36, -.55, -.03), cc + V(.36, .45, .38), .0165)
        two_tone(m, '#6A3022', .14, 3); m.paint('#E9D3A8', step(.088, .078, m.v[:, 2])); m.v = m.v - cc
        parts['shoe' + side] = (m, 650); info['shoe' + side] = [float(cc[0]), float(cc[1]), 0]

    # ---- mitts: wrist at the origin, pointing along +x, up is +z
    for side, sg in (('L', 1), ('R', -1)):
        fr = np.eye(3); w = V(0, 0, 0)
        mitt = union(.07, ell(w + V(.06, 0, 0), (.19, .155, .125)), ell(w + V(.0, -sg * .05, .165), (.115, .058, .06), rot(0, -52, 0)), ell((-.04, 0, 0), (.13, .12, .115)))
        creases = union(0, *[ell(w + V(.215, y, .015), (.07, .009, .12)) for y in (-.05, .035)])
        m = iso(handmade(cut(mitt, creases, .025), .01, 2.5, .003, 8, 7), (-.3, -.3, -.2), (.35, .3, .3), .012)
        m.col = ramp(.5 + .45 * noise(m.v, 1.7, 3) + .12 * noise(m.v, 6, 5), [(0, '#E9C892'), (.5, IV), (1, '#FBEED2')])
        parts['mitt' + side] = (m, 600)

    # ---- the wooden peel (blade at the origin, handle along +x) and a round serving board
    _, pm, _, _ = peel(.7, 1.3, 1.2)[0]; parts['peel'] = (pm, 900)
    bm = union(.02, cyl((0, 0, -.035), (0, 0, .03), .5, .53, .022))
    m = iso(handmade(bm, .004, 6, .001, 20, 5), (-.6, -.6, -.08), (.6, .6, .08), .014); m.col = np.clip(woody(0, 1.2)(m.v, m.normals()), 0, 1); parts['board'] = (m, 500)
    return parts, info


def decimate(name, m, target):
    """through Blender's own collapse, keeping colours and the extra channel"""
    o = obj(m, name, bpy.data.materials.new(name))
    tris = int(sum(len(p.vertices) - 2 for p in o.data.polygons))
    if tris > target:
        d = o.modifiers.new('d', 'DECIMATE'); d.ratio = target / tris; d.use_collapse_triangulate = True
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    n = len(me.vertices); v = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    col = np.empty(n * 4, np.float32); me.color_attributes['Col'].data.foreach_get('color', col); col = col.reshape(-1, 4)
    nr = np.array([x.normal for x in me.vertices], np.float32)
    me.calc_loop_triangles(); tri = np.array([t.vertices for t in me.loop_triangles], np.int32)
    bpy.data.objects.remove(o)
    return v, nr, col, tri


def occlusion(meshes, body):
    """how open the sky is above each point, against everything that stays still on him"""
    alone = 'hat' not in body      # folk and cat parts only shade themselves
    vs, fs, off = [], [], 0
    for k in body:
        v, _, _, t = meshes[k]
        if k == 'hat': v = v @ rot(4, -7, 0).T + V(0, 0, 1.93)
        vs.extend(v.tolist()); fs.extend((t + off).tolist()); off += len(v)
    tree = BVHTree.FromPolygons(vs, fs)
    own = {k: BVHTree.FromPolygons(meshes[k][0].tolist(), meshes[k][3].tolist()) for k in body} if alone else {}
    rng = np.random.default_rng(3); d = rng.normal(size=(64, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    out = {}
    for k, (v, nr, col, t) in meshes.items():
        ao = np.ones(len(v))
        if k in body:
            P = v @ rot(4, -7, 0).T + V(0, 0, 1.93) if k == 'hat' else v
            N = nr @ rot(4, -7, 0).T if k == 'hat' else nr
            tr = own.get(k, tree)
            for i in range(len(v)):
                n = Vector(N[i].tolist()); o = Vector(P[i].tolist()) + n * .012; hit = 0.; used = 0.
                for q in d:
                    q = Vector(q.tolist()); c = q.dot(n)
                    if c < .15: continue
                    used += c; r = tr.ray_cast(o, q, .55)
                    if r[0] is not None: hit += c * (1 - r[3] / .55)
                    elif q.z < -.2 and o.z + q.z * .55 < 0: hit += c * .6
                ao[i] = 1 - .85 * hit / max(used, 1e-6)
        out[k] = np.clip(ao, 0, 1)
    return out


def write(out, name, parts, info, shade):
    meshes = {k: decimate(k, m, t) for k, (m, t) in parts.items()}
    ao = occlusion(meshes, shade)
    blob = bytearray(); table = {}
    srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - .055)
    for k, (v, nr, col, tri) in meshes.items():
        assert len(v) < 65536, k
        lo = v.min(0); size = np.maximum(v.max(0) - lo, 1e-5)
        table[k] = dict(at=len(blob), nv=len(v), ni=int(tri.size), lo=[round(float(x), 5) for x in lo], size=[round(float(x), 5) for x in size])
        rgb = np.round(np.clip(srgb(col[:, :3]), 0, 1) * 255)
        blob += np.round((v - lo) / size * 65535).astype('<u2').tobytes() + np.round(np.clip(nr, -1, 1) * 127).astype('i1').tobytes()
        blob += np.concatenate([rgb, np.round(ao[k] * 255)[:, None], np.round(np.clip(col[:, 3], 0, 1) * 255)[:, None]], 1).astype('u1').tobytes() + tri.astype('<u2').tobytes()
        log(k, len(v), 'points', len(tri), 'triangles')
    data = dict(parts=table, info=info, bytes=base64.b64encode(bytes(blob)).decode())
    with open(out, 'w') as f: f.write('/* Built by ClayStudio/src/world/. Do not edit. */\nconst ' + name + ' = ' + json.dumps(data, separators=(',', ':')) + ';\n')
    log('wrote', out, os.path.getsize(out) // 1024, 'KB')


def main(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    parts, info = build()
    write(out, 'GINOMESH', parts, info, ['body', 'nose', 'stacheL', 'stacheR', 'hat', 'scarf', 'apron', 'straps'])


if __name__ == '__main__':
    main(sys.argv[sys.argv.index('--') + 1])
