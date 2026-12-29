"""qa.py : contact sheets and file checks. Uses only numpy."""
from core import *
def over(a, bg):
    a = a.astype(np.float32); al = a[..., 3:] / 255; return (a[..., :3] * al + lin_bytes(bg) * (1 - al))
def lin_bytes(h): h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], np.float32)
def shrink(a, w, h):
    """area-average resize, alpha aware"""
    a = a.astype(np.float32); al = a[..., 3:] / 255; p = np.concatenate([a[..., :3] * al, al], 2)
    for ax, n in ((0, h), (1, w)):
        m = p.shape[ax]; e = np.linspace(0, m, n + 1); c = np.concatenate([np.zeros_like(np.take(p, [0], ax)), np.cumsum(p, ax)], ax); i = np.minimum(e.astype(int), m); f = (e - i).astype(np.float32); sh = [1, 1, 1]; sh[ax] = -1; v = np.take(c, i, ax) + (np.take(c, np.minimum(i + 1, m), ax) - np.take(c, i, ax)) * f.reshape(sh); p = np.diff(v, axis=ax) / (m / n)
    al = p[..., 3:]; return np.concatenate([np.where(al > 1e-4, p[..., :3] / np.maximum(al, 1e-4), 0), al * 255], 2).round().clip(0, 255).astype(np.uint8)
def sheet_of(paths, out, cell=320, cols=4, bgs=('#10182C', '#F4E8CE'), pad=10):
    paths = [p for p in paths if os.path.exists(p)]; rows = -(-len(paths) // cols); S = np.zeros((rows * (cell + pad) + pad, cols * (cell + pad) + pad, 3), np.uint8) + 90
    for i, p in enumerate(paths):
        a = read_png(p); r, c = divmod(i, cols); bg = bgs[(r + c) % len(bgs)]; k = cell / max(a.shape[:2]); w, h = max(1, round(a.shape[1] * k)), max(1, round(a.shape[0] * k)); y, x = pad + r * (cell + pad), pad + c * (cell + pad); S[y:y+cell, x:x+cell] = lin_bytes(bg); y += (cell - h) // 2; x += (cell - w) // 2; S[y:y+h, x:x+w] = over(shrink(a, w, h), bg)
    write_png(out, S); return out
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]; sheet_of(a[3:], a[0], int(a[1]), int(a[2]))
