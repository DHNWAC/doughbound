"""make.py : the one command for everything. Run it with Blender 4.5 in the background:
blender --background --factory-startup --python-exit-code 1 --python src/make.py -- WHAT [names] [--force] [--limit N] [--draft]
WHAT: check | pizzas | menu | gino | poses | props | ingredients | kitchen | sheets | validate
Only missing or changed pictures are rendered, so it can be stopped and started again at any time."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from look import *
import re, gc, traceback, qa
from layout import compose, render_pizza
import more, fixes
MAN = os.path.join(STUDIO, 'manifest.json'); SPP = int(os.environ.get('CLAY_SAMPLES', 72)); FORCE = DRAFT = False; LIMIT = 10 ** 6
def manifest(): return json.load(open(MAN, encoding='utf-8')) if os.path.exists(MAN) else {}
def save_manifest(m): tmp = MAN + '.part'; open(tmp, 'w', encoding='utf-8').write(json.dumps(m, indent=1, sort_keys=True)); os.replace(tmp, MAN)
def src_sig(*files):
    h = hashlib.sha256()
    for f in ('core', 'look') + files: h.update(open(os.path.join(HERE, f + '.py'), 'rb').read().replace(b'\r\n', b'\n'))
    return h.hexdigest()[:16]
def out_path(rel): return os.path.join(STUDIO, 'drafts', rel) if DRAFT else os.path.join(ART, *rel.split('/'))
def check_png(path, w, h, alpha=True, margin=None):
    """real header, exact size, useful alpha, nothing cut off, subject centred, no magenta error colour"""
    try: a = read_png(path)
    except Exception as e: return [f'unreadable {e!r}'], {}
    bad = []; A = a[..., 3]
    if a.shape[:2] != (h, w): bad.append(f'size {a.shape[1]}x{a.shape[0]} expected {w}x{h}')
    mg = ((a[..., 0] > 240) & (a[..., 1] < 20) & (a[..., 2] > 240) & (A > 200)).mean()
    if mg > .001: bad.append('magenta')
    info = dict(sha=hashlib.sha256(open(path, 'rb').read()).hexdigest()[:16])
    if alpha:
        ys, xs = np.where(A > 12)
        if len(ys) < .03 * w * h or (A == 0).mean() < .05: bad.append('alpha looks wrong'); return bad, info
        m = (xs.min() / w, ys.min() / h, 1 - (xs.max() + 1) / w, 1 - (ys.max() + 1) / h); info.update(margins=[round(float(x), 3) for x in m], centre=[round(float((xs.min() + xs.max()) / 2 / w), 3), round(float((ys.min() + ys.max()) / 2 / h), 3)])
        if min(m) < .01: bad.append(f'touches the edge {m}')
        rgb = a[..., :3][A > 200]
        if len(rgb) and rgb.std() < 6: bad.append('flat colour')
    elif (A < 255).any(): bad.append('should be opaque')
    return bad, info
def run(jobs, sig):
    """jobs = [(key, rel path, w, h, alpha, signature extra, function(path, samples))]. checkpoints after each picture"""
    global LIMIT; todo = []; man = manifest()
    for j in jobs:
        s = hashlib.sha256((sig + json.dumps(j[5], sort_keys=True)).encode()).hexdigest()[:16]; p = out_path(j[1]); old = man.get(j[1], {})
        if not DRAFT and not FORCE and old.get('sig') == s and old.get('ok') and os.path.exists(p): continue
        todo.append((j, s, p))
    log(f'{len(jobs)} wanted, {len(todo)} to render'); failed = []
    for (key, rel, w, h, alpha, _, fn), s, p in todo[:LIMIT]:
        for attempt in (1, 2):
            t = time.time(); stage = os.path.join(STUDIO, 'staging', 'out', rel.replace('/', '__'))
            try:
                fn(stage, SPP if not DRAFT else 24); bad, info = check_png(stage, w, h, alpha)
                if bad: raise RuntimeError('; '.join(bad))
                os.makedirs(os.path.dirname(p), exist_ok=True); os.replace(stage, p) if os.path.splitdrive(stage)[0] == os.path.splitdrive(p)[0] else write_png(p, read_png(stage)); log('OK', rel, f'{time.time()-t:.0f}s')
                if not DRAFT: man = manifest(); man[rel] = dict(sig=s, ok=True, seconds=round(time.time() - t, 1), blender=bpy.app.version_string, when=time.strftime('%Y-%m-%d %H:%M'), **info); save_manifest(man)
                break
            except Exception as e:
                log('FAILED', rel, 'attempt', attempt, repr(e)); traceback.print_exc()
                if attempt == 2: failed.append(rel)
        reset(); gc.collect()
    if len(todo) > LIMIT: log(len(todo) - LIMIT, 'still to do, run the same command again')
    if failed: log('still failing:', failed)
    return failed
def load_recipes(only_menu=False):
    fx = json.load(open(os.path.join(STUDIO, 'fixture_recipes.json'), encoding='utf-8')); recs = {}
    for r in fx: r['_fixture'] = True; recs[r['id']] = r
    p = os.path.join(STUDIO, 'recipes.json'); live = None   # the studio's own corrected copy wins; the app's file is only read
    if not os.path.exists(p): p = os.path.join(ROOT, 'Doughbound', 'recipes.json')
    if os.path.exists(p):
        try: live = json.load(open(p, encoding='utf-8-sig'))
        except Exception as e: log('recipes.json is not readable yet:', repr(e))
    if isinstance(live, dict): live = next((v for k, v in live.items() if isinstance(v, list) and v and isinstance(v[0], dict)), None)
    rej = []; seen = set()
    for r in live or []:
        i = r.get('id') if isinstance(r, dict) else None
        if not isinstance(i, str) or not re.fullmatch(r'[a-z0-9_-]+', i): rej.append(f'unsafe id {i!r}'); continue
        if i in seen: rej.append(f'duplicate {i}'); continue
        seen.add(i)
        if not r.get('ingredients'): rej.append(f'no ingredients {i}'); continue
        recs[i] = dict(r)
    log(f'recipes: {len(live or [])} live, {len(recs)} total, rejected {rej}'); return recs, rej
def pizzas(names, menu=False):
    recs, rej = load_recipes(); un = {}; jobs = []; sig = src_sig('pizza', 'layout', 'toppings', 'taxonomy')
    from layout import names_of
    import taxonomy; MEAT = {'top:' + x for x in 'pepperoni salami chorizo mortadella prosciutto capicola ham bacon sausage nduja chicken beef pork meatball anchovy clam mussel octopus calamari salmon seafood'.split()}
    fixt = [r['id'] for r in json.load(open(os.path.join(STUDIO, 'fixture_recipes.json'), encoding='utf-8'))]; rank = lambda i: (lambda ks: 0 if 'top:prawn' in ks else 1 if 'top:eggplant' in ks else 2 if 'top:capsicum' in ks and not ks & MEAT else 3 if not ks & MEAT else 4)({taxonomy.look_up(n) for n in names_of(recs[i])})
    ids = names or (fixt + sorted([i for i in recs if i not in fixt], key=rank) if menu else fixt)   # 'pizzas' = the twelve, 'menu' = every recipe
    for i in ids:
        if i not in recs: log('no recipe with id', i); rej.append('missing ' + i); continue
        def fn(path, spp, rec=recs[i]):
            P, u = render_pizza(rec, path, 768, spp, None if DRAFT or rec['id'] not in fixt else os.path.join(STUDIO, 'blend', 'pizzas', rec['id'] + '.blend'))
        jobs.append((i, f'pizzas/{i}.png', 768, 768, True, [i, recs[i].get('name'), recs[i].get('style'), names_of(recs[i])] + fixes.extra(recs[i]), fn))
    for i in recs:
        for n in names_of(recs[i]):
            if taxonomy.look_up(n) is None: un.setdefault(n, []).append(i)
    f = run(jobs, sig); json.dump(dict(unmapped_ingredients=un, rejected=rej, failed=f), open(os.path.join(STUDIO, 'needs_review.json'), 'w', encoding='utf-8'), indent=1); return f
def main():
    global FORCE, DRAFT, LIMIT; a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['check']
    if '--force' in a: FORCE = True; a.remove('--force')
    if '--draft' in a: DRAFT = True; a.remove('--draft')
    if '--limit' in a: k = a.index('--limit'); LIMIT = int(a[k+1]); del a[k:k+2]
    if '--list' in a: k = a.index('--list'); ids_ = open(a[k+1], encoding='utf-8').read().split(); del a[k:k+2]; a += ids_
    what, names = a[0], a[1:]; log('make', what, len(names), 'names', *names[:6], '...' if len(names) > 6 else '', '|', 'Blender', bpy.app.version_string); f = []
    if what == 'check': log('numpy', np.__version__, 'studio', STUDIO, 'art', ART)
    elif what in ('pizzas', 'menu'): f = pizzas(names, what == 'menu')
    else: import extras; f = extras.go(what, names, run, src_sig)
    log('finished', what); return 1 if f else 0
if __name__ == '__main__':
    code = main(); sys.stdout.flush()
    if code: raise SystemExit(code)
