"""Makes the things you can hand over, from the Doughbound folder. Python 3.10+, nothing to install.

    python tools/build.py             builds/Doughbound-Windows.zip and builds/Doughbound-One-File.html
    python tools/build.py --preview   also test-output/preview, a web preview in a handful of files
    python tools/build.py --project   also builds/Doughbound-Project.zip, everything needed to carry on working
"""
import base64, json, re, shutil, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP, OUT = ROOT / 'Doughbound', ROOT / 'builds'
TYPES = {'.woff2': 'font/woff2', '.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.ico': 'image/x-icon'}
SHIP = {'.js', '.css', '.html', '.txt', '.cmd', '.woff2', '.png', '.webp', '.ico', '.ogg'}


def data(path):
    return f'data:{TYPES[path.suffix]};base64,' + base64.b64encode(path.read_bytes()).decode()


def art_inside(text):
    """Swaps every picture path in js/art.js for the picture itself."""
    return re.sub(r'"((?:art/|gino)[^"]*\.(?:webp|png))"', lambda m: json.dumps(data(APP / m[1])), text)


def one_file(extra=''):
    html = (APP / 'index.html').read_text('utf8')
    css = re.sub(r'url\(\.\./([^)]+)\)', lambda m: f'url({data(APP / m[1])})', (APP / 'css' / 'style.css').read_text('utf8'))
    html = html.replace('<link rel="stylesheet" href="css/style.css">', '<style>' + css + '</style>')
    html = re.sub(r'<link rel="icon" href="([^"]+)">', lambda m: f'<link rel="icon" href="{data(APP / m[1])}">', html)

    def script(m):
        text = (APP / m[1]).read_text('utf8')
        if m[1] == 'js/art.js':
            text = art_inside(text)
            if not extra:
                text = re.sub(r'"pizzas":\[.*?\]', '"pizzas":[]', text)
            kit = APP / 'js' / 'pieces.js'
            if kit.exists():
                text += '\n' + kit.read_text('utf8') + '\nwindow.PIECES_READY = true;'
        return '<script>\n' + re.sub(r'(?i)</script', lambda _: r'<\/script', text) + '\n</script>'

    html = re.sub(r'<script src="([^"]+)"></script>', script, html)
    credits = '\n\n'.join(p.read_text('utf8') for p in [*sorted((APP / 'fonts').glob('*.txt')), APP / 'sound' / 'SOUND-CREDITS.txt'])
    assert '<script src=' not in html and 'url(../' not in html
    return html.replace('</body>', extra + '<template id="credits">' + credits.replace('&', '&amp;').replace('<', '&lt;') + '</template>\n</body>')


def windows():
    target = OUT / 'Doughbound-Windows.zip'
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(APP.rglob('*')):
            if f.is_file() and f.suffix.lower() in SHIP and not f.name.lower().startswith('doughbound backup'):
                squeezed = f.suffix in ('.webp', '.png', '.ogg', '.woff2')
                z.write(f, f.relative_to(ROOT).as_posix(), zipfile.ZIP_STORED if squeezed else zipfile.ZIP_DEFLATED)
    return target


def preview():
    d = ROOT / 'test-output' / 'preview'
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    pies = sorted((APP / 'art' / 'pizzas').glob('*.webp'))
    tags, size = '<script>window.NO_GATE=true</script>', 120
    for j in range(0, 600, size):
        part = {p.stem: data(p) for p in pies[j:j + size]}
        name = f'pizzas-{j // size + 1}.js'
        (d / name).write_text('window.PACKED=Object.assign(window.PACKED||{},' + json.dumps(part, separators=(',', ':')) + ');')
        tags += f'<script src="{name}"></script>'
    html = one_file('<!-- packs -->')
    html = html.replace('<!-- packs -->', '').replace('<header id="bar">', tags + '<header id="bar">')
    html = html.replace('<title>Doughbound</title>', '<title>Doughbound preview</title>\n<meta name="claude:search" content="A cosy pizza-making app set in a 3D isometric pizzeria. Pick a menu of pizza cards, get a shopping list, dough weights and a timetable, time each bake and keep scores and costs. Pixel lettering, brick and oven light.">')
    (d / 'index.html').write_text(html, 'utf8')
    (d / 'music').mkdir()
    for f in (APP / 'sound' / 'music').glob('*.ogg'):
        shutil.copy(f, d / 'music')
    return d


def project():
    target, skip = OUT / 'Doughbound-Project.zip', {'node_modules', 'test-output', '.git', '__pycache__', 'reference', 'builds'}
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(ROOT.rglob('*')):
            if f.is_file() and not skip.intersection(f.relative_to(ROOT).parts) and not f.name.lower().startswith('doughbound backup'):
                z.write(f, 'Doughbound-Project/' + f.relative_to(ROOT).as_posix())
    return target


OUT.mkdir(exist_ok=True)
z = windows()
one = OUT / 'Doughbound-One-File.html'
one.write_text(one_file(), 'utf8')
print(f'{z.name} {z.stat().st_size / 1e6:.1f} MB, {one.name} {one.stat().st_size / 1e6:.1f} MB')
if '--preview' in sys.argv:
    d = preview()
    print('preview:', ', '.join(f'{f.relative_to(d)} {f.stat().st_size / 1e6:.1f} MB' for f in sorted(d.rglob('*')) if f.is_file()))
if '--project' in sys.argv:
    p = project()
    print(f'{p.name} {p.stat().st_size / 1e6:.1f} MB')
