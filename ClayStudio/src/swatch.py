"""swatch.py : every sculpted topping on one sheet, for inspection only"""
from look import *
import more, toppings as T, sys, inspect
def main():
    names = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    skip = ('leaf', 'ribbon', 'lump', 'blob', 'variants', 'tube', 'sheet'); al = [n for n, f in inspect.getmembers(T, inspect.isfunction) if f.__module__ == 'toppings' and list(inspect.signature(f).parameters)[:1] == ['r'] and n not in skip and n[0] != '_' and n != 'variants']
    names = names or al; reset(); rig(1.4); cols = 10; rows = -(-len(names) // cols); w, h = .5, .46; bad = []
    for i, n in enumerate(names):
        try: t = time.time(); m = getattr(T, n)(rng_of('sw', n)); obj(m.xf(((i % cols - (cols - 1) / 2) * w, ((rows - 1) / 2 - i // cols) * h, 0)), n, mat('veg'))
        except Exception as e: bad.append((n, repr(e)))
    log(' '.join(names)); log('BAD', bad); camera(62, (0, 0, 0), cols * w); render(os.path.join(STUDIO, 'qa', 'swatch.png'), 1500, int(1500 * rows * h / (cols * w)), 24)
main()
