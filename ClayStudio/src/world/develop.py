"""develop.py : mixes the three lights of kitchen.exr into a picture, the same way the app's shader does, to judge the mood.
    python world/develop.py kitchen.exr out.jpg [fire lamps window]"""
import sys, numpy as np, OpenEXR
from scipy.ndimage import gaussian_filter
from PIL import Image

def load(path):
    f = OpenEXR.File(path); ch = f.channels(); out = {}
    for k, v in ch.items():
        out[k] = np.asarray(v.pixels, np.float32)
    return out

def layer(ch, n):
    for k, v in ch.items():
        if k.split('.')[0] == n and v.ndim == 3: return v[..., :3]
    ks = [k for k in ch if k.startswith(n + '.')]
    if len(ks) == 1: return ch[ks[0]]
    return np.stack([ch[[k for k in ks if k.endswith('.' + c)][0]] for c in 'RGB'], -1)

def film(x):   # ACES-like curve with a gentler shoulder
    x = np.maximum(x, 0) * .72; return np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1)

def develop(F, L, W, kf=1., kl=1., kw=1., exposure=1.):
    c = (F * kf + L * kl + W * kw) * exposure; s = c.shape[1] / 1260
    hot = np.minimum(np.maximum(c - .75, 0), 6.)
    bloom = sum(a * np.stack([gaussian_filter(hot[..., i], r * s) for i in range(3)], -1) for a, r in ((.3, 4), (.28, 14), (.3, 46)))
    c = c + bloom; h, w = c.shape[:2]; y, x = np.mgrid[0:h, 0:w]; d = np.hypot((x / w - .47) * 1.12, (y / h - .5) * 1.1)
    c = c * (1 - .62 * np.clip((d - .28) / .5, 0, 1) ** 1.6)[..., None]
    lum = c @ np.array([.2126, .7152, .0722]); sh = np.exp(-lum * 9)[..., None]; c = c + sh * np.array([.0045, .0028, .0085])
    m = np.array([[.90, .07, .03], [.04, .92, .04], [.03, .09, .88]]); c = film(c @ m.T); g = c @ np.array([.2126, .7152, .0722]); c = g[..., None] + (c - g[..., None]) * 1.12
    return np.clip(c, 0, 1) ** (1 / 2.2)

if __name__ == '__main__':
    ch = load(sys.argv[1]); k = [float(x) for x in sys.argv[3:]] or [1, 1, 1]
    F, L, W = (layer(ch, n) for n in ('fire', 'lamps', 'window'))
    for n, a in (('fire', F), ('lamps', L), ('window', W)): print(n, 'mean %.4f' % a.mean(), 'p50 %.4f p90 %.4f p99 %.3f' % tuple(np.percentile(a.max(-1), [50, 90, 99])))
    Image.fromarray((develop(F, L, W, *k[:3], *(k[3:] or [1.])) * 255).astype(np.uint8)).save(sys.argv[2], quality=93)
