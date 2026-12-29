"""kitprops.py : the eight stand-alone kitchen props.  -- SIZE names...   or   -- final names..."""
from gino import *
# name -> (parts, turn, camera height, camera turn)
def _peel():
    p = peel(.6, 1.2, 1.15); return p
import props as PR
_S = PR.S; FINE = [1.]
def S(name, f, lo, hi, res, *a, **k): return _S(name, f, lo, hi, res * FINE[0], *a, **k)
PR.S = S
def fire():
    """a lively bank of flames: a few big rolling tongues with small ones licking between"""
    out = []
    for x, y, h, w, bend in ((-.46, .2, .2, .06, .3), (-.34, .3, .36, .085, .35), (-.22, .24, .22, .06, -.3), (-.1, .36, .42, .095, .22), (.03, .28, .25, .065, -.35), (.14, .36, .37, .09, -.2), (.27, .26, .2, .055, .3), (.36, .3, .33, .08, -.32), (.47, .2, .17, .05, -.3)):
        t = np.linspace(0, 1, 7); m = tube(np.stack([x + bend * h * np.sin(t * 3.4) * (.4 + t), y + 0 * t, .37 + 1.25 * h * t], 1), [w * .8, w * 1.05, w, w * .74, w * .46, w * .22, .003], 14, 6, .6, (0, 1, 0)); u = ((m.v[:, 2] - .37) / h / 1.25).clip(0, 1); m.col = ramp(u, [(0, '#FFE27A'), (.28, '#FFB62E'), (.62, '#F4701A'), (1, '#D23A12')]); out.append(m)
    return join(out)
def warm_oven():
    ps = oven()
    for n, m, k, mk in ps:
        if n == 'Fire': mk['glow'] = .95; m2 = fire(); m.v, m.f, m.col, m.gloss = m2.v, m2.f, m2.col, m2.gloss
        if n == 'Ember_rim': mk['glow'] = 1.1; m.paint('#FF6A12')
        if n == 'Black_inside': m.paint('#1A0E0C')
    return ps
def books_and_sums():
    """the adding machine sitting on a big closed ledger"""
    ps = [q for q in closed_ledger(.82, .72, .15) if q[0] != 'Ledger_strap']; ps += moved_parts(adding_machine(), (.02, .04, .19), rot(0, 0, -9), .94)
    ps.append(tuple([receipt([(0, .0, 0), (0, .07, .17), (0, -.02, .37), (0, -.23, .36), (0, -.33, .2), (0, -.25, .1)], .23)[0], receipt([(0, 0, 0), (0, .07, .17), (0, -.02, .37), (0, -.23, .36), (0, -.33, .2), (0, -.25, .1)], .23)[1].xf((.08, .42, .98), rot(0, 0, -9)), 'cloth', {}])); return ps
def tray():
    ps = [q for q in dough() if q[0] != 'Cloth']; g = np.linspace(-1, 1, 110); X, Y = np.meshgrid(g, g, indexing='ij'); aY = np.abs(Y)
    z = .1 + .02 * noise(np.stack([X, Y], -1), 3, 4) * step(.6, .4, aY) + .2 * step(.5, .65, aY) - .19 * step(.8, 1., aY); P = np.stack([X * .8 + .02 * np.sin(Y * 5), Y * .82 + .02 * np.sin(X * 11) * step(.8, 1, aY) * np.sign(Y), z + .012 * np.sin(X * 11 + 2 * np.sin(Y * 3)) * step(.8, 1, aY)], -1)
    ps.append(sheet_part('Cloth', P, .022, checks(6.), 'cloth')); return ps
def bushy_basil():
    """a generous pot: broad, domed, glossy leaves in pairs"""
    r = rng_of('basil bush', 4); ps = [q for q in basil() if q[0] in ('Pot', 'Soil')]; ls = []; st = []; tops = [(0, 0, 1.52)] + [(.27 * np.cos(a), .27 * np.sin(a), 1.32 + .08 * np.sin(3 * a)) for a in np.linspace(.3, 6.58, 6)[:-1]] + [(.44 * np.cos(a), .44 * np.sin(a), .98 + .07 * np.sin(2 * a)) for a in np.linspace(0, 6.283, 8)[:-1]]
    for i, t in enumerate(tops):
        t = V(*t); b = V(t[0] * .4, t[1] * .4, .52); mid = V(t[0] * .75, t[1] * .75, .52 + (t[2] - .52) * .55); st.append(tube([b, mid, t], [.024, .02, .014], 8, 6).paint('#7DAE55')); a0 = r.uniform(0, 6.28)
        for f, n, sz, up in ((1., 4, .8, -20), (.99, 2, .5, -58), (.62, 3, 1.0, 14)):
            for k in range(n):
                a = a0 + 6.283 * k / n + (f < .9) * .7 + (sz < .6) * .8 + r.uniform(-.25, .25); s_ = sz * r.uniform(.88, 1.14); c = b * (1 - f) + t * f; Rm = rot(0, 0, np.degrees(a)) @ rot(r.uniform(-14, 14), up + r.uniform(-8, 8), 0); m = T.leaf(r, .4 * s_, .29 * s_, cols=('#3E9548', '#7CC765', '#2A6E38'), curl=1.15, nu=26, nv=15, th=.014, fold=-.045, wav=.006); m.gloss[:] = .75; ls.append(m.xf(c + Rm @ V(.19 * s_, 0, 0), Rm))
    return ps + [('Stems', join(st), 'leaf', {}), ('Leaves', join(ls), 'leaf', {})]
SHOTS = dict(oven=(lambda: warm_oven(), -20, 17), book=(lambda: book(), 24, 14), scale=(lambda: brighten(scales(True)), -18, 22), peel=(_peel, -52, 58), tomatoes=(lambda: tomatoes(), 0, 26), ledger=(books_and_sums, 24, 24), dough=(tray, -16, 34), basil=(bushy_basil, 0, 18))
def brighten(ps): [(m.paint('#EBB765'), mk.update(metal=.45)) for n, m, k, mk in ps if n.startswith('Pan')]; return ps
def shoot_prop(n, size, spp, path):
    f, turn, el = SHOTS[n]; reset(); bpy.context.scene.view_settings.exposure = .3; R = rot(0, 0, turn)
    FINE[0] = (.5 if n == 'peel' else .8) if size >= 600 else 1.; e = place(f(), n, (0, 0, 0), R); n == 'oven' and put_pizza('In_the_oven', (-.1, -.36, .385), np.eye(3), .36, bpy.context.scene.collection, e); rig(1.15, (0, 0, .6)); camera(el, (0, 0, .6), 3); render(path, size, None, spp, frame=dict(margin=.08))
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    for n in (a[1:] or SHOTS):
        if a[0] == 'final': shoot_prop(n, 640, 112, os.path.join(ART, 'props', n + '.png'))
        else: shoot_prop(n, int(a[0]), 24, os.path.join(STUDIO, 'qa', 'preview', 'p_' + n + '.png'))
