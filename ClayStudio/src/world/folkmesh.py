"""folkmesh.py : the neighbours and the cat as light-weight parts for the app (js/puppets.js adds their eyes, mouths, arms and life).
    python world/folkmesh.py -- OUT.js"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import folk as F, ginomesh as GM
from ginomesh import *

got, face_ = [], {}


def main(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    F.obj = lambda m, name, *a, **k: got.append((name, m)); F.mat = lambda *a, **k: None
    real = F.face; R3 = lambda p: [round(float(x), 4) for x in p]

    def face(f, z, gap=.22, mood='idle', brow=None, mz=None, size=1.):
        e = {s: F.hit(f, sx * gap, z) for s, sx in (('R', -1), ('L', 1))}; mz = mz if mz is not None else z - .24; q, n = F.hit(f, 0, mz); side, _ = F.hit(f, .16, mz)
        face_.update(eyes=[R3(e['R'][0] + e['R'][1] * .025), R3(e['L'][0] + e['L'][1] * .025)], brows=[R3(F.hit(f, sx * gap, z + .19)[0] + V(0, -.03, 0)) for sx in (-1, 1)], size=size, brow=brow, mouth=R3(q), bend=round(float((side[1] - q[1]) / .0256), 3))
    F.face = face
    F.mitts = lambda col, x=.86, z=.62, up=False, y=-.5: face_.update(skin=col, reach=x)
    parts, info = {}, {}
    for name, fn in F.FOLK.items():
        got.clear(); face_.clear(); fn('idle')
        shades = [m for n, m in got if n.startswith('shade') or (n == 'bridge' and name == 'chilli')]; rest = [m for n, m in got if not (n.startswith('shade') or (n == 'bridge' and name == 'chilli'))]
        m = join(rest); m.gloss[:] = 0; parts[name] = (m, 5200)
        if shades: s = join(shades); s.gloss[:] = 0; parts[name + '_shades'] = (s, 500)
        info[name] = dict(face_); log(name, face_)
    # the cat, in three pieces
    coat = lambda v: np.clip(ramp(.5 + .4 * noise(v, 2.5, 4), [(0, '#8C8C9C'), (1, '#B4B2C0')]) * (1 - .34 * step(.3, .6, np.sin(v[:, 0] * 13 + 2 * noise(v, 2, 1))) * step(.25, .45, v[:, 2]))[:, None], 0, 1)
    f = union(.16, ell((.08, .02, .22), (.54, .38, .24)), ell((.3, .06, .25), (.3, .32, .25))); m = iso(handmade(f, .008, 2.4, .002, 10, 3), (-.75, -.55, -.03), (.8, .55, .7), .016); m.col = coat(m.v); parts['cat_body'] = (m, 1500)
    tail = curve([(.46, .16, .12), (.62, -.16, .1), (.3, -.4, .09), (-.12, -.42, .09)], [.13, .11, .09, .07], 10); m = iso(tail, (-.35, -.62, -.03), (.85, .35, .35), .014); m.col = coat(m.v); parts['cat_tail'] = (m, 600)
    head = union(.07, ell((0, 0, 0), (.27, .24, .23)), ell((0, -.15, -.07), (.14, .1, .09))); m = iso(handmade(head, .006, 2.4, .002, 10, 5), (-.4,) * 3, (.4,) * 3, .012); two_tone(m, '#A8A6B6', .1); hs = [m]
    for sx in (-1, 1): e = iso(curve([(sx * .15, 0, .14), (sx * .21, -.01, .34)], [.11, .012], 6), (-.45, -.25, 0), (.45, .25, .5), .01); two_tone(e, '#8C8C9C', .1); hs.append(e)
    p, n = F.hit(head, 0, -.045); hs.append(iso(ell(p + n * .012, (.035, .025, .027)), p - .08, p + .08, .005).paint('#E8807A')); m = join(hs); m.gloss[:] = 0; parts['cat_head'] = (m, 1300)
    info['cat'] = dict(eyes=[R3(F.hit(head, sx * .1, .03)[0]) for sx in (-1, 1)], mouth=R3(F.hit(head, 0, -.09)[0]), head=[-.36, -.2, .3])
    write(out, 'FOLKMESH', parts, info, list(F.FOLK) + ['cat_body', 'cat_tail', 'cat_head'])


main(sys.argv[sys.argv.index('--') + 1])
