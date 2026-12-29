"""try_pizza.py : quick previews.  -- id id id"""
from layout import *
import more
R = {r['id']: r for r in json.load(open(os.path.join(STUDIO, 'fixture_recipes.json')))}
LV = os.path.join(ROOT, 'Doughbound', 'recipes.json')
if os.path.exists(LV) and os.environ.get('LIVE'): R.update({r['id']: r for r in json.load(open(LV))})
a = sys.argv[sys.argv.index('--') + 1:]; size = int(a[0])
for i in a[1:]:
    t = time.time(); P, u = render_pizza(R[i], os.path.join(STUDIO, 'qa', 'preview', i + '.png'), size, 20 if os.environ.get('CLAY_QUICK') else 40); log(i, P.formname, len(P.parts), 'parts', sum(len(m.f) for _, m, _ in P.parts), 'faces', f'{time.time()-t:.0f}s', 'unknown', u)
