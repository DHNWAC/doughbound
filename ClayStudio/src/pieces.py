"""pieces.py : loose toppings, bare crusts, shredded cheese and drizzles, so the app can build any pizza from pictures.
  python pieces.py -- size                          print how big each crust is and the picture scale that fits all of them
  python pieces.py -- pieces KEY KEY ... | all      four versions of each topping and cheese puddle
  python pieces.py -- crusts FORM:BASE ... | all    bare baked crusts
  python pieces.py -- shreds FORM:TONE ... | all    melted grated cheese, one layer per crust shape
  python pieces.py -- pours NAME ... | all          drizzles, one layer for round pizzas and one for pan
  python pieces.py -- json                          pieces.json from the pictures that exist
Every picture uses the same scale (PPU pixels per pizza unit, 1 unit = pizza radius) and the same camera, so they paste 1:1.
Finished pictures are skipped; add --force to redo them. SHARD=i/n does every n-th job, to run several side by side."""
from layout import *
import more
from layout import ORDER
SIZE, PPU, ELEV, LAYER_Z = 768, 326., 67, .075; SE, CE = np.sin(np.radians(ELEV)), np.cos(np.radians(ELEV))
OUT = os.environ.get('PIECES_OUT', os.path.join(ROOT, 'Doughbound', 'art', 'pieces')); FORCE = '--force' in sys.argv
PIECE_SPP, FULL_SPP = 64, int(os.environ.get('CLAY_SAMPLES', 40))
FORMLIST = ['classic', 'thin', 'pan', 'canotto', 'bubbled', 'rustic', 'squared', 'lopsided']; BASES = ['tomato', 'oil', 'white', 'pesto', 'vodka', 'bbq', 'pumpkin']; TONES = ['mozz', 'ched', 'scam']; PUDDLES = ['fior', 'mozz', 'scam']
FIRST = 'basil pepperoni salami mushroom_slice mushroom_cap olive onion_red capsicum prosciutto ham sausage parmesan tomato_half rocket cheese-fior eggplant potato prawn pineapple chilli garlic_slice bacon chicken onion_white spinach'.split()
TURN = (20, 115, 250, 335)   # differ from each other even for a piece that looks the same from both ends
def todo(p): return FORCE or not os.path.exists(p)
def scene(elev_target=(0, 0, .05)):
    reset(); rig(1.05); return camera(ELEV, elev_target, SIZE / PPU)
def shoot(path, w, h, spp): bpy.context.scene.camera.data.ortho_scale = max(w, h) / PPU; return render(path, w, h, spp)
def drop(objs):
    for o in objs: m = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(m)

# ------------------------------------------------------------ single pieces
def table():
    """what a piece lies on: never in the picture, but it hides what sinks in and gives the warm light a pizza gives"""
    m = Mesh([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)]).paint('#D29A5A'); o = obj(m, 'table', mat('sauce')); o.is_holdout = True; return o
def baked_scale(key, i): lo, hi = RULES[key][4]; return 1.1 * (lo + (hi - lo) * (.2, .8, .5, 1.)[i])   # layout.scatter enlarges by the same 1.1
def close_ends(m):
    """clay strings from core.tube lose their end caps when Blender tidies the mesh; write those corners as plain triangles"""
    if m.f.shape[1] == 4: f = m.f.copy(); k = f[:, 0] == f[:, 1]; f[k] = f[k][:, [1, 2, 3, 3]]; m.f = f
    return m
def blue_mussel(r):
    """the clam shape, longer, with blue-black shells and an orange mussel"""
    m = T.clam(r); n = 22 * 56; out = np.zeros(len(m.v), bool); out[n:2*n] = out[3*n:4*n] = True; g = .5 + .5 * noise(m.v, 30, 3); m.col[out] = ramp(g[out], [(0, '#1B1F38'), (.6, '#2F3A63'), (1, '#5A6791')]); m.gloss[out] = .75; inn = np.zeros(len(m.v), bool); inn[:n] = inn[2*n:3*n] = True; m.col[inn] = m.col[inn] * .6 + lin('#8FA0C4') * .4; m.v[:, 1] *= .72; m.v[:, 0] *= 1.25; return m
OWN = dict(mussel=blue_mussel)
def piece_mesh(key, i):
    n, size, kind, mode, sc, ex = RULES[key]; m = OWN.get(key, getattr(T, key))(rng_of('variant', key, i)); m = m if key in ('macaroni', 'green_onion') else close_ends(m); r = rng_of('piece', key, i); tilt = r.uniform(-9, 9) if mode == 'rigid' and key not in ('burrata', 'clam', 'tomato_half') else 0
    v = m.v * baked_scale(key, i) @ rot(tilt, 0, 0).T; m.v = v @ rot(0, 0, TURN[i] + r.uniform(-9, 9)).T
    if mode == 'drape': m.v[:, 2] += .004
    else: z = m.v[:, 2]; low = z[z < np.percentile(z, 45)]; m.v[:, 2] += np.percentile(-low, 82) - .004
    m.v[:, 2] += max(0, -.012 - m.v[:, 2].min()); m.v[:, :2] -= (m.v[:, :2].min(0) + m.v[:, :2].max(0)) / 2   # never deeply sunk, always centred
    return m, kind
class Bench(Pizza):
    """a flat, endless pizza to melt one puddle of cheese on"""
    def crust(s): s.H = np.zeros(GR.shape); s.Rg = np.full(GR.shape, 1.15); s.Wg = np.full(GR.shape, .05)
def puddle_mesh(tone, i):
    P = Bench(f'melt-{tone}-{i}', 'classic'); q = (.115, .165, .14, .185)[i]; a = np.radians(TURN[i]); bl = [(0., 0., q)]
    if i != 2: k = (.62, .7, 0, .45)[i]; bl.append((q * 1.05 * np.cos(a), q * 1.05 * np.sin(a), q * k))
    if i == 3: bl.append((q * 1.0 * np.cos(a + 2.2), q * 1.0 * np.sin(a + 2.2), q * .4))
    P.cheese(bl, .034, tone, brown=.45 if tone == 'fior' else .8); m = P.parts[-1][1]; c = np.average(m.v[:, :2], axis=0); m.v[:, :2] -= c; return m, 'cheese'
def pieces(keys):
    jobs = [(k, i) for k in keys for i in range(4) if todo(os.path.join(OUT, f'{k}-{i+1}.png'))]; jobs = shard(jobs); log(len(jobs), 'pieces to render'); scene((0, 0, 0)); table()
    for k, i in jobs:
        m, kind = puddle_mesh(k[7:], i) if k.startswith('cheese-') else piece_mesh(k, i); o = obj(m, 'piece', mat(kind)); v = m.v[m.v[:, 2] > -.002]
        w = 2 * int(np.ceil(np.abs(v[:, 0]).max() * PPU) + 3); h = 2 * int(np.ceil(np.abs(v[:, 1] * SE + v[:, 2] * CE).max() * PPU) + 3); shoot(os.path.join(OUT, f'{k}-{i+1}.png'), w, h, PIECE_SPP); drop([o])

def tidy():
    """trim every piece so that its visible middle is the middle of its picture, 3 px of air all round"""
    for k in [f'cheese-{t}' for t in PUDDLES] + list(ORDER):
        for i in range(4):
            p = os.path.join(OUT, f'{k}-{i+1}.png')
            if not os.path.exists(p): continue
            a = read_png(p); ys, xs = np.where(a[..., 3] > 8); w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1; W, H = w + w % 2 + 6, h + h % 2 + 6
            if a.shape[:2] == (H, W) and xs.min() == ys.min() == 3: continue
            o = np.zeros((H, W, 4), np.uint8); o[3:3+h, 3:3+w] = a[ys.min():ys.max()+1, xs.min():xs.max()+1]; write_png(p, o)

# ------------------------------------------------------------ crusts and whole-pizza layers
def crust_of(form): return Pizza('crust-' + form, form)
def shard(jobs): a = os.environ.get('SHARD'); return jobs if not a else jobs[int(a.split('/')[0])::int(a.split('/')[1])]
def snap(P): return P.H.copy(), P.r.bit_generator.state, len(P.parts)
def back(P, s): P.H = s[0].copy(); P.r.bit_generator.state = s[1]; del P.parts[s[2]:]; P._cache = None
def full(jobs, name, paint, hold):
    """jobs = [(form, what)] grouped by form. paint(P, what) adds the layers, hold = the pizza under them is cut out of the picture"""
    jobs = [j for j in jobs if todo(os.path.join(OUT, name(*j)))]; forms = shard([f for f in FORMLIST if any(j[0] == f for j in jobs)]); log(sum(j[0] in forms for j in jobs), 'layers to render')
    for f in forms:
        P = crust_of(f); s = snap(P)
        for _, what in [j for j in jobs if j[0] == f]:
            scene(); back(P, s); P.sauce('tomato') if hold else None; k = len(P.parts); paint(P, what); objs = P.build()
            if hold:
                for o in objs[:k]: o.is_holdout = True
            shoot(os.path.join(OUT, name(f, what)), SIZE, SIZE, FULL_SPP)
def pour(P, k):
    if k == 'olive_oil': P.oil(6)
    else: c, n, w, z = POUR[k]; P.oil(n, c, k.capitalize(), w, z, 'oil' if k in ('honey', 'maple') else 'sauce')
crust_name = lambda f, b: f'crust-{f}-{b}.png'; shred_name = lambda f, t: f'shred-{f}-{t}.png'; pour_name = lambda f, k: f'drizzle-{k}.png' if f == 'classic' else f'drizzle-{k}-{f}.png'
def sizes():
    for f in FORMLIST:
        P = crust_of(f); v = P.parts[0][1].v; y = v[:, 1] * SE + (v[:, 2] - .05) * CE; ex = max(np.abs(v[:, 0]).max(), np.abs(y).max()); log(f, 'x', v[:, 0].min().round(3), v[:, 0].max().round(3), 'y', y.min().round(3), y.max().round(3), 'largest scale with a 5% edge', round(SIZE * .45 / ex, 1))
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); a = [x for x in sys.argv[sys.argv.index('--') + 1:] if x != '--force']; what, a = a[0], a[1:]; every = a in (['all'], []); pair = lambda L: [tuple(x.split(':')) for x in L]
    if what == 'size': sizes()
    elif what == 'pieces': rest = [f'cheese-{t}' for t in PUDDLES] + list(ORDER); pieces(FIRST if a == ['first'] else list(dict.fromkeys(FIRST + rest)) if every else a)
    elif what == 'crusts': full([(f, b) for f in FORMLIST for b in BASES] if every else pair(a), crust_name, lambda P, b: P.sauce(b), False)
    elif what == 'shreds': full([(f, t) for f in FORMLIST for t in TONES] if every else pair(a), shred_name, lambda P, t: P.shreds(.6 if t == 'scam' else .78, t), True)
    elif what == 'pours': full([(f, k) for f in ('classic', 'pan') for k in ['olive_oil', *POUR]] if every else pair(a), pour_name, pour, True)
    elif what == 'json': tidy(); import pieces_json
    log('finished', what)
