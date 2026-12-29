"""share.py : small WebP copies of finished pictures, for sending between computers. -- OUTDIR SIZE [folder]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from core import *
def main():
    a = sys.argv[sys.argv.index('--') + 1:]; out = os.path.join(STUDIO, a[0]); size = int(a[1]); src = os.path.join(ART, a[2] if len(a) > 2 else 'pizzas'); os.makedirs(out, exist_ok=True); s = bpy.context.scene; s.render.image_settings.file_format = 'WEBP'; s.render.image_settings.color_mode = 'RGBA'; s.render.image_settings.quality = 86; s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; n = 0
    for f in sorted(os.listdir(src)):
        if not f.endswith('.png'): continue
        p, q = os.path.join(src, f), os.path.join(out, f[:-4] + '.webp')
        if os.path.exists(q) and os.path.getmtime(q) >= os.path.getmtime(p): continue
        im = bpy.data.images.load(p); im.alpha_mode = 'STRAIGHT'; k = size / max(im.size); im.scale(max(1, round(im.size[0] * k)), max(1, round(im.size[1] * k))); im.save_render(q + '.part.webp', scene=s); bpy.data.images.remove(im); os.replace(q + '.part.webp', q); n += 1
    log('shared', n, 'pictures into', out)
main()
