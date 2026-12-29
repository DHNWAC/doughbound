"""Turns the finished art masters into small files for the app, and writes Doughbound/js/art.js, the list of what exists.

    python tools/art.py <folder with the masters>

The masters folder is the art thread's hand-over folder: room/, pizzas/, poses/, ingredients/, pieces/.
Anything missing is simply left out of the list, and the app falls back to its own drawing."""
import base64, io, json, sys
from pathlib import Path
from PIL import Image, ImageChops, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'art-masters'
OUT = ROOT / 'Doughbound' / 'art'
W, H = 2400, 1800


def save(img, path, quality=88):
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, 'WEBP', quality=quality, method=4)
    return path.relative_to(ROOT / 'Doughbound').as_posix()


def newer(src, out):
    return not out.exists() or src.stat().st_mtime > out.stat().st_mtime


def room():
    d = SRC / 'room'
    if not (d / 'room.json').exists():
        return None
    data = json.loads((d / 'room.json').read_text())
    main = d / 'room.png' if (d / 'room.png').exists() else d / 'room-draft.png'
    img = Image.open(main).convert('RGBA')
    size = (min(img.width, 2000), min(img.height, 1500))
    out = {'src': save(img.resize(size, Image.LANCZOS) if img.size != size else img, OUT / 'room' / 'room.webp')}
    for key, name in (('day', 'room-day'), ('glow', 'room-glow'), ('radio', 'radio-glow')):
        if (d / f'{name}.png').exists():
            x = Image.open(d / f'{name}.png').convert('RGBA')
            fit = size if key == 'day' else (1200, 900)
            out[key] = save(x.resize(fit, Image.LANCZOS) if x.size != fit else x, OUT / 'room' / f'{name}.webp')
    # one brightened, outlined cut-out for each thing you can click
    big = img.resize((W, H), Image.LANCZOS) if img.size != (W, H) else img
    noon = Image.open(d / 'room-day.png').convert('RGBA').resize((W, H), Image.LANCZOS) if (d / 'room-day.png').exists() else None
    out['lit'] = {}
    for key, s in data['stations'].items():
        f = d / f'mask-{key}.png'
        if not f.exists():
            f = d / f"mask-{key.replace('_', '-')}.png"
        if not f.exists():
            continue
        m = Image.open(f)
        m = (m.getchannel('A') if m.mode == 'RGBA' and m.getextrema()[3][0] < 255 else m.convert('L')).resize((W, H), Image.LANCZOS)
        box = m.getbbox()
        if not box:
            continue
        box = (max(0, box[0] - 14), max(0, box[1] - 14), min(W, box[2] + 14), min(H, box[3] + 14))
        m, art = m.crop(box), big.crop(box)
        edge = m.point(lambda v: 255 if v > 96 else 0).filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(1))
        src = {}
        for time, pic in (('src', art), ('day', noon and noon.crop(box))):
            if pic:
                cut = Image.new('RGBA', art.size, (255, 206, 104, 0))
                cut.putalpha(edge)
                cut.paste(ImageEnhance.Brightness(pic.convert('RGB')).enhance(1.22), (0, 0), ImageChops.darker(m, pic.getchannel('A')))
                src[time] = save(cut, OUT / 'room' / f"lit-{key}{'-day' if time == 'day' else ''}.webp", 84)
        out['lit'][key] = {**src, 'x': box[0], 'y': box[1], 'w': box[2] - box[0], 'h': box[3] - box[1]}
    out['spots'] = {k: {'centre': s['centre'], 'label': s['label'], 'outline': [[round(x, 4), round(y, 4)] for x, y in s['outline']]} for k, s in data['stations'].items()}
    out.update(clock=data['clock'], chalkboard=data['chalkboard'], frames=data['frames'])
    for key, name in (('radioBox', 'radio'), ('bellBox', 'bell')):
        if name in data.get('extras', {}):
            out[key] = data['extras'][name]['box']
    return out


def shrink(folder, size, quality=86, crop=False, trim=0.0):
    done = {}
    d = SRC / folder
    if not d.exists():
        return done
    files = {f.stem: f for f in sorted(d.glob('*.webp'))}
    files.update({f.stem: f for f in sorted(d.glob('*.png'))})
    for name, f in files.items():
        out = OUT / folder / f'{name}.webp'
        if newer(f, out):
            img = Image.open(f).convert('RGBA')
            if crop and img.getchannel('A').getbbox():
                img = img.crop(img.getchannel('A').getbbox())
            if trim:
                img = img.crop((round(img.width * trim), round(img.height * trim), round(img.width * (1 - trim)), round(img.height * (1 - trim))))
            img.thumbnail((size, size), Image.LANCZOS)
            save(img, out, quality)
        done[name] = out.relative_to(ROOT / 'Doughbound').as_posix()
    return done


def pieces():
    """The loose toppings go into one script as data, because a page opened from disk may not copy pixels out of image files."""
    d = SRC / 'pieces'
    if not (d / 'pieces.json').exists():
        return False
    data, files = json.loads((d / 'pieces.json').read_text()), {}
    for f in sorted(d.glob('*.png')):
        buf = io.BytesIO()
        Image.open(f).convert('RGBA').save(buf, 'WEBP', quality=84, method=4)
        files[f.stem] = 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()
    (ROOT / 'Doughbound' / 'js' / 'pieces.js').write_text('// Built by tools/art.py from the clay topping pieces.\nconst PIECES = ' + json.dumps({'kit': data, 'files': files}, separators=(',', ':')) + ';\n')
    return True


def borrowed_icons(have):
    """Until an ingredient has a picture of its own, a little heap of its clay pieces stands in."""
    d, out = SRC / 'pieces', {}
    if not (d / 'pieces.json').exists():
        return out
    kit = json.loads((d / 'pieces.json').read_text())
    for name, spec in kit['ingredients'].items():
        if name in have:
            continue
        if spec['type'] == 'piece':
            files = [f['file'] for k in spec['pieces'][:2] if k in kit['pieces'] for f in kit['pieces'][k]['files']][:3]
        elif spec['type'] == 'cheese' and kit['puddles'].get(spec['tone']):
            files = [kit['puddles'][spec['tone']]['files'][0]['file']]
        else:
            continue
        imgs = [Image.open(d / f).convert('RGBA') for f in files]
        imgs = [i.crop(i.getchannel('A').getbbox()) for i in imgs if i.getchannel('A').getbbox()]
        if not imgs:
            continue
        side = 104 if len(imgs) > 1 else 168
        sheet = Image.new('RGBA', (192, 192))
        for i, (x, y) in zip(imgs, [(66, 72), (128, 88), (84, 132)] if len(imgs) > 1 else [(96, 96)]):
            k = side / max(i.size)
            i = i.resize((max(1, round(i.width * k)), max(1, round(i.height * k))), Image.LANCZOS)
            sheet.alpha_composite(i, (max(0, round(x - i.width / 2)), max(0, round(y - i.height / 2))))
        out[name] = save(sheet, OUT / 'ingredients' / f"heap-{''.join(c if c.isalnum() else '-' for c in name.lower())}.webp", 84)
    return out


def main():
    ids = {p['id'] for p in json.loads((ROOT / 'Doughbound' / 'recipes.json').read_text())}
    pizzas = sorted(k for k in shrink('pizzas', 640, 80, trim=0.06) if k in ids)
    icons = shrink('ingredients', 192, 84)
    names = json.loads((SRC / 'ingredients' / 'icons.json').read_text()) if (SRC / 'ingredients' / 'icons.json').exists() else {}
    names = names.get('icons', names)
    toppings = {k: icons[Path(v).stem] for k, v in names.items() if isinstance(v, str) and Path(v).stem in icons}
    for old in (OUT / 'ingredients').glob('heap-*.webp'):
        old.unlink()
    toppings.update(borrowed_icons(toppings))
    poses = shrink('poses', 720, 88, crop=True)
    if (SRC / 'gino.png').exists():
        img = Image.open(SRC / 'gino.png').convert('RGBA')
        img = img.crop(img.getchannel('A').getbbox())
        img.thumbnail((720, 720), Image.LANCZOS)
        poses['gino'] = save(img, OUT / 'poses' / 'gino.webp')
    art = {'pizzas': pizzas, 'poses': poses, 'pieces': pieces(), 'toppings': toppings, 'room': room()}
    (ROOT / 'Doughbound' / 'js' / 'art.js').write_text('// Built by tools/art.py. Lists the pictures that exist, so nothing is guessed at.\nconst ART = ' + json.dumps(art, separators=(',', ':')) + ';\n')
    print(f"{len(pizzas)} pizzas, {len(poses)} poses, {len(toppings)} ingredient icons, pieces: {art['pieces']}, room: {art['room'] and art['room']['src']}")


main()
