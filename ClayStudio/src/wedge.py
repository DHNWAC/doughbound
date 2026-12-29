"""wedge.py : lighting test. dough, tomato, cheese, basil and char lumps side by side"""
from look import *
def main():
    reset(); rig(1.6); camera(40, (0, 0, .2), 4.4); names = [('dough', 'dough', '#EBCB94'), ('sauce', 'tomato', '#C8321F'), ('cheese', 'cheese', '#F6EBD2'), ('leaf', 'basil', '#3F8A4E'), ('dough', 'char', '#2B1510'), ('clay', 'cream', BISCUIT), ('clay', 'ultramarine', ULTRA), ('glaze', 'cobalt', ULTRA), ('clay', 'aubergine', AUBERGINE), ('metal', 'brass', '#C8923C')]
    for i, (k, n, c) in enumerate(names):
        x = (i % 5 - 2) * .8; y = .45 - (i // 5) * .95; f = handmade(union(.12, ell((x, y, .25), (.34, .34, .26)), ell((x + .1, y - .12, .42), (.17, .15, .13))), .03, 3, .008, 11, i)
        m = iso(f, (x - .5, y - .5, -.1), (x + .5, y + .5, .75), .014).paint(c); m.gloss[:] = step(.38, .5, m.v[:, 2]) * .8; obj(m, n, mat(k))
    render(os.path.join(STUDIO, 'qa', 'wedge.png'), 960, 480, 48)
main()
