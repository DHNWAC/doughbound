"""Pixel-art Gino for the logo. Needs pillow.

    python tools/logo.py preview                                       gino-logo.png
    python tools/logo.py svg                                           the paths for ginoFace() in js/ui.js
    python tools/logo.py icons Doughbound/doughbound.ico Doughbound/apple-touch-icon.png
"""
import sys
from PIL import Image

C = {
    'K': '#2a1730', 'W': '#fffaf2', 'S': '#d5cbe0', 'D': '#f8e4bf', 'E': '#e3bf8d', 'B': '#6a3720',
    'P': '#ef9a86', 'R': '#e8432f', 'r': '#a92a22', 'G': '#2f6b45', 'Y': '#ffc24d',
}
ROWS = [
    '......KKKK..KKKK......',
    '....KKWWWWKKWWWWKK....',
    '...KWWWWWWWWWWWWWWK...',
    '...KWWWWWWWWWWWWWSK...',
    '...KWWWWWWWWWWWWSSK...',
    '....KSWWWWWWWWWSSK....',
    '....KWWWWWWWWWWWSK....',
    '....KSSSSSSSSSSSSK....',
    '...KDDDDDDDDDDDDDDK...',
    '..KDDBBBDDDDDDBBBDDK..',
    '..KDDDKKDDDDDDKKDDDK..',
    '.KDDDDKKDDPPDDKKDDDDK.',
    '.KDDPPDDDPPPPDDDPPDDK.',
    '.KDBDDDBBBPPBBBDDDBDK.',
    '.KDBBBBBBBBBBBBBBBBDK.',
    '.KDDBBBBBEDDEBBBBBDDK.',
    '..KEDDDDDDDDDDDDDDEK..',
    '..KRRRRRRRRRRRRRRRRK..',
    '...KrRRRRRRRRRRRRrK...',
    '....KGGrrRRRRrrGGK....',
    '....KGGGGrRRrGGGGK....',
    '.....KKKKKKKKKKKK.....',
]
assert all(len(r) == 22 for r in ROWS) and len(ROWS) == 22


def picture(scale, pad=0, back=None):
    n = 22 + pad * 2
    im = Image.new('RGBA', (n, n), back or (0, 0, 0, 0))
    for y, row in enumerate(ROWS):
        for x, ch in enumerate(row):
            if ch != '.':
                im.putpixel((x + pad, y + pad), tuple(int(C[ch][i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    return im.resize((n * scale, n * scale), Image.NEAREST)


def paths():
    out = {}
    for y, row in enumerate(ROWS):
        x = 0
        while x < 22:
            ch = row[x]
            run = 1
            while x + run < 22 and row[x + run] == ch:
                run += 1
            if ch != '.':
                out.setdefault(ch, []).append(f'M{x} {y}h{run}v1h-{run}z')
            x += run
    return ''.join(f'<path fill="{C[k]}" d="{"".join(v)}"/>' for k, v in out.items())


if sys.argv[1] == 'preview':
    sheet = Image.new('RGBA', (560, 260), (29, 16, 41, 255))
    sheet.alpha_composite(picture(10), (10, 20))
    for i, s in enumerate((34, 44, 22, 16)):
        sheet.alpha_composite(picture(1).resize((s, s), Image.NEAREST), (260 + i * 70, 100))
    sheet.save('gino-logo.png')
elif sys.argv[1] == 'svg':
    print(paths())
elif sys.argv[1] == 'icons':
    sizes = [16, 24, 32, 48, 64, 128, 256]
    big = picture(12, pad=0)
    frames = [picture(1).resize((s, s), Image.LANCZOS if s < 22 else Image.NEAREST) for s in sizes]
    frames[-1].save(sys.argv[2], format='ICO', sizes=[(s, s) for s in sizes], append_images=frames[:-1])
    picture(8, pad=1, back=(29, 16, 41, 255)).convert('RGB').resize((180, 180), Image.NEAREST).save(sys.argv[3])
