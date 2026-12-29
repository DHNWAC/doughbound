"""core.py : the clay kit. Smooth-blended shapes -> one continuous skin, plus sheets, noise and mesh helpers.
Only needs numpy, which Blender 4.5 already includes."""
import bpy, numpy as np, hashlib, os, json, sys, time, zlib, struct
V = lambda *a: np.array(a, float)
HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
ROOT = os.path.dirname(STUDIO)
ART = os.path.join(ROOT, 'Doughbound', 'art')

# ---------------------------------------------------------------- colour
INK, ULTRA, TEAL, TOMATO, FIRE, BISCUIT, BASIL, AUBERGINE, UMBER = (
    '#10182C', '#243D74', '#173E43', '#E84938', '#F5B83D', '#F4E8CE', '#56A86B', '#7956A8', '#57291C')
def lin(h):
    """sRGB hex -> linear rgb"""
    if not isinstance(h, str): return np.asarray(h, float)
    h = h.lstrip('#'); c = np.array([int(h[i:i+2], 16) for i in (0, 2, 4)]) / 255.
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def mix(a, b, t):
    a, b = lin(a), lin(b); t = np.asarray(t, float)
    return a + (b - a) * t[..., None] if t.ndim else a + (b - a) * t
def ramp(t, stops):
    """stops = [(pos, colour), ...] smooth ramp, returns (n,3) linear"""
    xs = [s[0] for s in stops]; cs = np.array([lin(s[1]) for s in stops]); t = np.asarray(t, float)
    return np.stack([np.interp(t, xs, cs[:, k]) for k in range(3)], -1)

# ---------------------------------------------------------------- seeds + noise
def seed_of(*parts):
    return int.from_bytes(hashlib.sha256('|'.join(map(str, parts)).encode()).digest()[:4], 'little')
def rng_of(*parts): return np.random.default_rng(seed_of(*parts))
def _hash(ix, seed):
    n = np.zeros(ix.shape[:-1], np.uint32) + np.uint32(seed & 0x7fffffff)
    for k, m in zip(range(ix.shape[-1]), (374761393, 668265263, 2147483647)):
        n = n + ix[..., k].astype(np.uint32) * np.uint32(m)
    n = (n ^ (n >> np.uint32(13))) * np.uint32(1274126177); n = n ^ (n >> np.uint32(16))
    return (n & np.uint32(0xffff)).astype(np.float32) / 32767.5 - 1
def noise(p, s=1., seed=0):
    """smooth gradient noise, roughly -1..1, in 2 or 3 dimensions (no square artefacts)"""
    q = np.asarray(p, float) * s + (seed % 977) * 1.37; d = q.shape[-1]
    if d == 2: q = np.stack([q[..., 0] * .8 - q[..., 1] * .6, q[..., 0] * .6 + q[..., 1] * .8], -1)
    i = np.floor(q); f = (q - i).astype(np.float32); i = i.astype(np.int64); w = f * f * f * (f * (f * 6 - 15) + 10); r = 0
    for c in range(2 ** d):
        o = np.array([(c >> k) & 1 for k in range(d)]); g = 1; dot = 0
        for k in range(d): dot = dot + _hash(i + o, seed + 101 * k + 7) * (f[..., k] - o[k]); g = g * (w[..., k] if o[k] else 1 - w[..., k])
        r = r + g * dot
    return np.clip(r * (1.9 if d == 2 else 1.7), -1, 1)
def fbm(p, s=1., o=3, seed=0): return sum(noise(p, s * 2.03 ** k, seed + 31 * k) * .5 ** k for k in range(o)) / 1.5
def step(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

# ---------------------------------------------------------------- smooth shapes (distance fields)
def rot(rx=0, ry=0, rz=0):
    rx, ry, rz = np.radians([rx, ry, rz]); c, s = np.cos, np.sin
    X = np.array([[1, 0, 0], [0, c(rx), -s(rx)], [0, s(rx), c(rx)]]); Y = np.array([[c(ry), 0, s(ry)], [0, 1, 0], [-s(ry), 0, c(ry)]])
    Z = np.array([[c(rz), -s(rz), 0], [s(rz), c(rz), 0], [0, 0, 1]]); return Z @ Y @ X
def ell(c, r, R=None):
    c, r = V(*c), V(*r)
    def f(p):
        q = p - c
        if R is not None: q = q @ R
        k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / r ** 2, axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
    return f
def ball(c, r): c = V(*c); return lambda p: np.linalg.norm(p - c, axis=-1) - r
def box(c, h, r=.02, R=None):
    c, h = V(*c), V(*h)
    def f(p):
        q = p - c
        if R is not None: q = q @ R
        q = np.abs(q) - h + r; return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
    return f
def cyl(a, b, ra, rb=None, r=.02):
    """capped cone from a to b with rolled edges"""
    a, b = V(*a), V(*b); rb = ra if rb is None else rb; L = np.linalg.norm(b - a); d = (b - a) / L
    def f(p):
        q = p - a; h = q @ d; rad = np.linalg.norm(q - h[..., None] * d, axis=-1); R = ra + (rb - ra) * np.clip(h / L, 0, 1)
        x = np.stack([rad - R + r, np.abs(h - L / 2) - L / 2 + r], -1)
        return np.linalg.norm(np.maximum(x, 0), axis=-1) + np.minimum(x.max(-1), 0) - r
    return f
def torus(c, R, r, Rm=None):
    c = V(*c)
    def f(p):
        q = p - c
        if Rm is not None: q = q @ Rm
        return np.hypot(np.hypot(q[..., 0], q[..., 1]) - R, q[..., 2]) - r
    return f
def spline(pts, rs=None, n=8):
    pts = np.array(pts, float); m = len(pts); rs = np.ones(m) if rs is None else np.array(rs, float)
    P = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]]); out, rr = [], []
    for i in range(m - 1):
        p0, p1, p2, p3 = P[i:i+4]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)); s = t * t * (3 - 2 * t); rr.append(rs[i] * (1 - s) + rs[i+1] * s)
    out.append(pts[-1]); rr.append(rs[-1]); return np.array(out), np.array(rr)
def curve(pts, rs, n=6, flat=None):
    """tapered limb along a smooth curve. flat=(axis,scale) squashes it across one axis"""
    a, r = spline(pts, rs, n); lo, hi = a.min(0) - r.max(), a.max(0) + r.max()
    def f(p):
        q = p.reshape(-1, 3); best = np.full(len(q), 1e9)
        for k in range(len(a) - 1):
            ab = a[k+1] - a[k]; x = q - a[k]; t = np.clip(x @ ab / (ab @ ab + 1e-12), 0, 1)
            y = x - t[:, None] * ab; best = np.minimum(best, np.sqrt((y * y).sum(1)) - (r[k] + (r[k+1] - r[k]) * t))
        return best.reshape(p.shape[:-1])
    return f
def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def union(k, *fs):
    def f(p):
        d = fs[0](p)
        for g in fs[1:]: d = smin(d, g(p), k)
        return d
    return f
def cut(a, b, k=.02): return lambda p: -smin(-a(p), b(p), k)
def both(a, b, k=.02): return lambda p: -smin(-a(p), -b(p), k)
def moved(f, pos=(0, 0, 0), R=np.eye(3), s=1.): pos = V(*pos); return lambda p: f((p - pos) @ R / s) * s
def rough(f, amp, s, seed=0, o=2): return lambda p: f(p) - amp * fbm(p, s, o, seed)
def handmade(f, a=.012, s=1.6, b=.004, s2=7., seed=0):
    """uneven at two sizes: broad thumb dents and small facets"""
    return lambda p: f(p) - a * noise(p, s, seed) - b * noise(p, s2, seed + 5)
def plane(pt, n): n = unit(n); pt = V(*pt); return lambda p: (p - pt) @ n

def _up(c, n, K):
    """trilinear upsample coarse block to n samples, axis by axis"""
    for ax in range(3):
        x = np.arange(n[ax]) / K; i = np.minimum(x.astype(int), c.shape[ax] - 2); f = (x - i).astype(np.float32)
        sh = [1, 1, 1]; sh[ax] = -1; f = f.reshape(sh); c = np.take(c, i, ax) * (1 - f) + np.take(c, i + 1, ax) * f
    return c
def iso(f, lo, hi, res, polish=1):
    """field -> quads by surface nets. a coarse look first, then only the cells near the surface"""
    lo, hi = V(*lo), V(*hi); n = np.ceil((hi - lo) / res).astype(int) + 1; K = 4; nc = (n - 1) // K + 2
    ax = [lo[i] + np.arange(n[i]) * res for i in range(3)]
    cg = np.stack(np.meshgrid(*[lo[i] + np.arange(nc[i]) * res * K for i in range(3)], indexing='ij'), -1)
    vol = _up(f(cg.reshape(-1, 3)).reshape(nc).astype(np.float32), n, K); near = np.argwhere(np.abs(vol) < res * K * 2.2)
    for s in range(0, len(near), 400000):
        ix = near[s:s+400000]; vol[ix[:, 0], ix[:, 1], ix[:, 2]] = f(lo + ix * res)
    for a in range(3):
        sl = [slice(None)] * 3
        for e in (0, -1): sl[a] = e; vol[tuple(sl)] = np.maximum(vol[tuple(sl)], res * .5)
    neg = vol < 0; c = np.zeros(tuple(n - 1), np.int8)
    for o in np.ndindex(2, 2, 2): c += neg[tuple(slice(o[k], n[k] - 1 + o[k]) for k in range(3))]
    cells = np.argwhere((c > 0) & (c < 8)); idx = np.full(tuple(n - 1), -1, np.int32); idx[tuple(cells.T)] = np.arange(len(cells))
    acc = np.zeros((len(cells), 3)); cnt = np.zeros(len(cells))
    for a in range(3):
        o1, o2 = [k for k in range(3) if k != a]
        for u in (0, 1):
            for w in (0, 1):
                p = cells.copy(); p[:, o1] += u; p[:, o2] += w; q = p.copy(); q[:, a] += 1
                va = vol[tuple(p.T)]; vb = vol[tuple(q.T)]; m = (va < 0) != (vb < 0); t = np.zeros(len(p)); t[m] = va[m] / (va[m] - vb[m])
                pt = (p - cells).astype(float); pt[:, a] += t; acc[m] += pt[m]; cnt[m] += 1
    v = lo + (cells + acc / cnt[:, None]) * res; faces = []
    for a in range(3):
        o1, o2 = (a + 1) % 3, (a + 2) % 3; s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[a] = slice(0, -1); s1[a] = slice(1, None)
        A, B = neg[tuple(s0)], neg[tuple(s1)]
        for flipd in (0, 1):
            e = np.argwhere(A & ~B if not flipd else B & ~A); e = e[(e[:, o1] > 0) & (e[:, o2] > 0)]
            q = []
            for d1, d2 in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                g = e.copy(); g[:, o1] += d1; g[:, o2] += d2; g = np.minimum(g, n - 2); q.append(idx[tuple(g.T)])
            q = np.stack(q, 1); q = q[(q >= 0).all(1)]; faces.append(q[:, ::-1] if flipd else q)
    faces = np.concatenate(faces)
    for _ in range(polish):
        e = res * .5; g = np.stack([f(v + e * k) - f(v - e * k) for k in np.eye(3)], -1) / (2 * e); d = f(v)
        v = v - np.clip(d / np.maximum((g * g).sum(1), .25), -res * .6, res * .6)[:, None] * g
    return Mesh(v, faces)

# ---------------------------------------------------------------- mesh container
class Mesh:
    """verts, quads (or tris), per-vertex colour (linear rgb) and gloss 0..1"""
    def __init__(s, v, f, col=None, gloss=0.):
        s.v = np.asarray(v, float); s.f = np.asarray(f, np.int32); s.col = np.ones((len(s.v), 3)) * .8 if col is None else np.broadcast_to(np.asarray(col, float), (len(s.v), 3)).copy()
        s.gloss = np.broadcast_to(np.asarray(gloss, float), (len(s.v),)).copy()
    def copy(s): return Mesh(s.v.copy(), s.f, s.col.copy(), s.gloss.copy())
    def paint(s, c, t=None):
        c = lin(c)
        if t is None: s.col = np.broadcast_to(c, s.v.shape).copy()
        else: t = np.clip(t, 0, 1)[:, None]; s.col = s.col * (1 - t) + c * t
        return s
    def xf(s, pos=(0, 0, 0), R=np.eye(3), sc=1.): m = s.copy(); m.v = (m.v * sc) @ np.asarray(R).T + V(*pos); return m
    def normals(s):
        a, b, c = s.v[s.f[:, 0]], s.v[s.f[:, 1]], s.v[s.f[:, 2]]; n = np.cross(b - a, c - a); out = np.zeros_like(s.v)
        for k in range(s.f.shape[1]):
            for d in range(3): out[:, d] += np.bincount(s.f[:, k], n[:, d], len(s.v))
        return unit(out)
def join(ms):
    ms = [m for m in ms if m is not None and len(m.v)]; o = 0; fs = []
    for m in ms:
        f = m.f if m.f.shape[1] == 4 else np.concatenate([m.f, m.f[:, 2:3]], 1); fs.append(f + o); o += len(m.v)
    return Mesh(np.concatenate([m.v for m in ms]), np.concatenate(fs), np.concatenate([m.col for m in ms]), np.concatenate([m.gloss for m in ms]))
def grid_faces(nu, nv, wrap_u=False, off=0):
    i = np.arange(nu if wrap_u else nu - 1); j = np.arange(nv - 1); I, J = np.meshgrid(i, j, indexing='ij'); I2 = (I + 1) % nu
    return np.stack([I * nv + J, I2 * nv + J, I2 * nv + J + 1, I * nv + J + 1], -1).reshape(-1, 4) + off
def sheet(P, th=.01, col=None, edge=2):
    """a hand-rolled sheet: grid of points (nu,nv,3) given thickness (number or (nu,nv)) with rounded edges"""
    P = np.asarray(P, float); nu, nv = P.shape[:2]
    du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); N = unit(np.cross(du, dv)); th = np.broadcast_to(np.asarray(th, float), (nu, nv)).copy()
    for k in range(edge):
        s = np.sqrt(1 - (1 - (k + .15) / edge) ** 2)
        th[k, :] = np.minimum(th[k, :], th[edge, :] * s); th[-1-k, :] = np.minimum(th[-1-k, :], th[-1-edge, :] * s)
        th[:, k] = np.minimum(th[:, k], th[:, edge] * s); th[:, -1-k] = np.minimum(th[:, -1-k], th[:, -1-edge] * s)
    A = (P + N * th[..., None] / 2).reshape(-1, 3); B = (P - N * th[..., None] / 2).reshape(-1, 3); n = nu * nv
    f = [grid_faces(nu, nv), grid_faces(nu, nv, off=n)[:, ::-1]]; g = np.arange(n).reshape(nu, nv)
    ring = np.concatenate([g[0, :-1], g[:-1, -1], g[-1, :0:-1], g[:0:-1, 0]]); r2 = np.roll(ring, -1); f.append(np.stack([ring, r2, r2 + n, ring + n], 1)[:, ::1])
    m = Mesh(np.concatenate([A, B]), np.concatenate(f))
    if col is not None: c = np.broadcast_to(np.asarray(col, float), (nu, nv, 3)).reshape(-1, 3); m.col = np.concatenate([c, c])
    return m
def disc(P, th, col=None):
    """round sheet: P is (nr,na,3) rings from centre outward, wrapping in angle"""
    P = np.asarray(P, float); nr, na = P.shape[:2]; Q = np.concatenate([P, P[:, :1]], 1); dr = np.gradient(Q, axis=0); da = np.gradient(np.concatenate([P[:, -1:], P, P[:, :2]], 1), axis=1)[:, 1:-1]
    N = unit(np.cross(dr, da))[:, :na]; N[0] = unit(N[1].mean(0)); th = np.broadcast_to(np.asarray(th, float), (nr, na)).copy()
    for k in range(3): th[-1-k] = np.minimum(th[-1-k], th[-4] * np.sqrt(1 - (1 - (k + .1) / 3) ** 2))
    A = (P + N * th[..., None] / 2).reshape(-1, 3); B = (P - N * th[..., None] / 2).reshape(-1, 3); n = nr * na
    I, J = np.meshgrid(np.arange(nr - 1), np.arange(na), indexing='ij'); J2 = (J + 1) % na
    q = np.stack([I * na + J, (I + 1) * na + J, (I + 1) * na + J2, I * na + J2], -1).reshape(-1, 4)
    r = (nr - 1) * na + np.arange(na); r2 = np.roll(r, -1); f = np.concatenate([q, q[:, ::-1] + n, np.stack([r, r + n, r2 + n, r2], 1)])
    m = Mesh(np.concatenate([A, B]), f)
    if col is not None: c = np.broadcast_to(np.asarray(col, float), (nr, na, 3)).reshape(-1, 3); m.col = np.concatenate([c, c])
    return m
def tube(pts, rs, na=12, n=8, squash=1., ref=(0, 0, 1)):
    """rolled clay string with tapered ends"""
    a, r = spline(pts, rs, n); T = unit(np.gradient(a, axis=0)); up = V(*ref); X = unit(np.cross(T, up) + 1e-6); Y = np.cross(X, T)
    ph = np.linspace(0, 2 * np.pi, na, endpoint=False); P = a[:, None] + r[:, None, None] * (np.cos(ph)[None, :, None] * X[:, None] + squash * np.sin(ph)[None, :, None] * Y[:, None])
    m = len(a); v = np.concatenate([P.reshape(-1, 3), a[:1] - T[:1] * r[0] * .5, a[-1:] + T[-1:] * r[-1] * .5]); I, J = np.meshgrid(np.arange(m - 1), np.arange(na), indexing='ij'); J2 = (J + 1) % na
    f = np.stack([I * na + J, I * na + J2, (I + 1) * na + J2, (I + 1) * na + J], -1).reshape(-1, 4); j = np.arange(na); j2 = (j + 1) % na; A, B = m * na, m * na + 1; e = (m - 1) * na
    f = np.concatenate([f, np.stack([np.full(na, A), j2, j, j], 1), np.stack([np.full(na, B), e + j, e + j2, e + j2], 1)]); return Mesh(v, f[:, ::-1])

def obj(m, name, mat, coll=None, parent=None, pivot=None):
    """Mesh -> Blender object (smooth shaded, colours on the points)"""
    piv = V(0, 0, 0) if pivot is None else V(*pivot); f = np.asarray(m.f); me = bpy.data.meshes.new(name)
    if f.shape[1] == 4:
        tri = (f[:, 3] == f[:, 2]) | (f[:, 3] == f[:, 0]); sizes = np.where(tri, 3, 4)
    else: sizes = np.full(len(f), f.shape[1])
    keep = np.arange(f.shape[1])[None] < sizes[:, None]; loops = f[keep]; starts = np.concatenate([[0], np.cumsum(sizes)[:-1]])
    me.vertices.add(len(m.v)); me.vertices.foreach_set('co', (m.v - piv).astype(np.float32).ravel()); me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', loops.astype(np.int32))
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', starts.astype(np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([np.clip(m.col, 0, 1), m.gloss[:, None]], 1).astype(np.float32).ravel())
    me.update(calc_edges=True); me.validate(clean_customdata=False)
    o = bpy.data.objects.new(name, me); me.materials.append(mat); (coll or bpy.context.scene.collection).objects.link(o); o.location = piv
    if parent is not None: o.parent = parent; o.location = piv - V(*parent.matrix_world.translation) if parent.type == 'EMPTY' else piv
    return o
def coll(name, parent=None):
    c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c); return c

# ---------------------------------------------------------------- PNG without extra libraries
def write_png(path, a):
    """a = uint8 (h,w,3|4). written to a temporary name then swapped in, so a running app never sees half a file"""
    a = np.asarray(a, np.uint8); h, w, c = a.shape; raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    os.makedirs(os.path.dirname(path), exist_ok=True); tmp = path + '.part'
    with open(tmp, 'wb') as fh: fh.write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6 if c == 4 else 2, 0, 0, 0)) + ch(b'sRGB', b'\0') + ch(b'IDAT', zlib.compress(raw, 6)) + ch(b'IEND', b''))
    os.replace(tmp, path)
def read_png(path):
    """8-bit PNG -> uint8 (h,w,4), exact stored values"""
    d = open(path, 'rb').read(); assert d[:8] == b'\x89PNG\r\n\x1a\n', path; w, h, bd, ct, _, _, il = struct.unpack('>IIBBBBB', d[16:29]); assert bd == 8 and il == 0 and ct in (2, 6); c = 4 if ct == 6 else 3
    i = 8; z = b''
    while i < len(d):
        n = struct.unpack('>I', d[i:i+4])[0]; t = d[i+4:i+8]
        if t == b'IDAT': z += d[i+8:i+8+n]
        i += 12 + n
    r = np.frombuffer(zlib.decompress(z), np.uint8).reshape(h, 1 + w * c); ft = r[:, 0]; x = r[:, 1:].astype(np.uint8).reshape(h, w, c).copy()
    for y in range(h):
        k = ft[y]; up = x[y-1] if y else np.zeros((w, c), np.uint8)
        if k == 0: continue
        if k == 2: x[y] = x[y] + up; continue
        if k == 1: x[y] = np.cumsum(x[y].astype(np.uint32), 0).astype(np.uint8); continue
        row = x[y].astype(int).tolist(); U = up.astype(int).tolist(); L = [0] * c; UL = [0] * c
        for j in range(w):
            q = row[j]; u_ = U[j]
            for e in range(c):
                if k == 3: q[e] = (q[e] + ((L[e] + u_[e]) >> 1)) & 255
                else:
                    a_, b_, c_ = L[e], u_[e], UL[e]; p = a_ + b_ - c_; pa, pb, pc = abs(p - a_), abs(p - b_), abs(p - c_); q[e] = (q[e] + (a_ if pa <= pb and pa <= pc else b_ if pb <= pc else c_)) & 255
            L = q; UL = u_
        x[y] = np.array(row, np.uint8)
    if c == 3: x = np.concatenate([x, np.full((h, w, 1), 255, np.uint8)], 2)
    return x
_t0 = time.time()
def log(*a):
    s = f'[{time.strftime("%Y-%m-%d %H:%M:%S")} +{time.time()-_t0:6.0f}s] ' + ' '.join(map(str, a)); print(s, flush=True); os.makedirs(os.path.join(STUDIO, 'logs'), exist_ok=True)
    with open(os.path.join(STUDIO, 'logs', 'progress.log'), 'a', encoding='utf-8') as fh: fh.write(s + '\n')
