from props import *
def main():
    a = sys.argv[sys.argv.index('--') + 1:]; reset(); rig(3.2); x = 0
    for n in a:
        t = time.time(); p = globals()[n](); lo = min(m.v[:, 0].min() for _, m, _, _ in p); hi = max(m.v[:, 0].max() for _, m, _, _ in p); place(p, n, (x - lo, 0, 0)); x += hi - lo + .25; log(n, f'{time.time()-t:.1f}s', sum(len(m.f) for _, m, _, _ in p))
    camera(16, (x / 2, 0, .8), x + .3); render(os.path.join(STUDIO, 'qa', 'props.png'), 1400, 560, 20, frame=dict(margin=.03, margin_v=.04))
main()
