"""try_build.py : builds pizzas exactly the way the app would, from pieces.json alone. python try_build.py OUT.png FORM name,name,... [finished id] ..."""
import json, sys, numpy as np, os
from PIL import Image, ImageFilter
D = os.environ.get('PIECES', '/home/user/work/pack/Doughbound/art/pieces/'); J = json.load(open(D + 'pieces.json')); U, SQ, C = J['px_per_unit'], J['y_squash'], J['centre']; im = lambda n: Image.open(D + n).convert('RGBA')
def build(form, names, seed=1):
    r = np.random.default_rng(seed); E = [J['ingredients'][n] for n in names]; cr = J['crusts'][form]; inside = np.array(cr['inside']); base = next((e['base'] for e in E if e['type'] == 'base'), 'oil'); I = im(cr['files'][base]); taken = []
    lim = lambda x, y: np.interp(np.degrees(np.arctan2(y, x)) % 360 / 5, range(73), np.append(inside, inside[0]))
    def shadow(p, x, y, dark):
        a = p.getchannel('A'); q = Image.new('L', (p.width + 24, p.height + 24)); q.paste(a, (12, 12)); q = q.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * dark)); l = Image.new('RGBA', q.size, (52, 18, 8, 0)); l.putalpha(q); L = Image.new('RGBA', I.size); L.paste(l, (x - 12 + 3, y - 12 + 4)); L.putalpha(Image.fromarray(np.minimum(np.array(L.getchannel('A')), np.array(I.getchannel('A'))))); I.alpha_composite(L)
    def put(f, x, y, dark=.45): p = im(f['file']); X, Y = round(C['x'] + x * U - f['x']), round(C['y'] - y * U * SQ - f['y']); shadow(p, X, Y, dark); I.alpha_composite(p, (max(X, 0), max(Y, 0)))
    def lay(files, n, s, reach, fac, small, key, dark=.45):
        mine = []
        for i in range(n):
            best, bs = None, -9e9
            for _ in range(60):
                a, q = r.uniform(0, 6.283), np.sqrt(r.uniform()) * reach; m = lim(np.cos(a), np.sin(a)) - .6 * s; x, y = q * m * np.cos(a), q * m * np.sin(a); d = min([np.hypot(x - t[0], y - t[1]) - 2 * s * fac for t in mine] + [.35]); e = min([np.hypot(x - t[0], y - t[1]) - (s + t[2]) * (.55 if small else .85) for t in taken] + [.35]); sc = min(d, 0) * 6 + min(e, 0) * 4 + .15 * d + r.normal(0, .025)
                if sc > bs: best, bs = (x, y, s), sc
            mine.append(best)
        for x, y, _ in mine: put(files[r.integers(len(files))], x, y, dark)
        return mine
    ps = sorted({k for e in E if e['type'] == 'piece' for k in e['pieces']}, key=lambda k: J['pieces'][k]['layer']); big = [k for k in ps if not J['pieces'][k]['small']]
    for t in [e['tone'] for e in E if e['type'] == 'cheese'][:1]:
        if t == 'ched' or t != 'fior' and (form in ('thin', 'pan') or {'pepperoni', 'salami', 'chorizo', 'ham', 'bacon', 'chicken', 'beef'} & set(ps)): I.alpha_composite(im(J['shreds'][form][t]))
        else: p = J['puddles'][t]; lay(p['files'], p['count'] if big else p['count_alone'], p['spacing'], p['reach'], 1.1, False, 'c', .3)
    oil = False; cw = J['crowd'].get(str(len(big)), J['crowd']['6+'])
    for k in ps:
        p = J['pieces'][k]
        if p['small'] and not oil and base != 'oil' and 'olive_oil' in J['drizzles']: I.alpha_composite(im(J['drizzles']['olive_oil']['pan' if form == 'pan' else 'round'])); oil = True
        n = max(3, round(p['count'] * (1.2 if len(ps) <= 2 else 1))) if p['small'] else max(1, round(p['count'] * cw)); taken += lay(p['files'], 5 if k == 'basil' and big else n, p['spacing'], p['reach'], p['spacing_factor'], p['small'], k)
    for e in E:
        k = e.get('drizzle') if e['type'] == 'drizzle' else e.get('second_sauce_drizzle') if e['type'] == 'base' and e['base'] != base else None
        if k and k in J['drizzles'] and not (k == 'olive_oil' and oil): I.alpha_composite(im(J['drizzles'][k]['pan' if form == 'pan' else 'round']))
    return I
if __name__ == '__main__':
    a = sys.argv[2:]; cells = []
    for s in a:
        if s.startswith('='): cells.append(Image.open(f'/mnt/project-files/doughbound/art/pizzas/{s[1:]}.png').convert('RGBA'))
        else: f, n = s.split(':'); cells.append(build(f, n.split(',')))
    k = 600; S = Image.new('RGBA', (k * len(cells), k), '#1a1038')
    for i, c in enumerate(cells): S.alpha_composite(c.resize((k, k), Image.LANCZOS), (i * k, 0))
    S.convert('RGB').save(sys.argv[1])
