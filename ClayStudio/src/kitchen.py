"""kitchen.py : the little night kitchen. A real stage set with a locked camera.
SPOTS are the six app hotspots, as fractions of the picture from its top-left corner."""
from props import *
import props as PR
SPOTS = dict(recipe_book=(.18, .30), oven=(.50, .34), tickets=(.81, .30), scales=(.18, .72), pizza=(.51, .75), adding_machine=(.82, .73))
ELEV, DIST, WIDE = 21., 36., 16.; LEDGE, WALL, RISER = 1.15, 4.3, 1.75      # ledge height, wall and riser depth
e_ = np.radians(ELEV); FWD = V(0, np.cos(e_), -np.sin(e_)); UP = V(0, np.sin(e_), np.cos(e_)); TARGET = V(0, 1.4, 1.75); EYE = TARGET - FWD * DIST; HIGH = WIDE * 9 / 16
def ray(u, v): d = FWD * DIST + V(1, 0, 0) * (u - .5) * WIDE + UP * (.5 - v) * HIGH; return d / np.linalg.norm(d)
def on_z(u, v, z): d = ray(u, v); return EYE + d * (z - EYE[2]) / d[2]
def on_y(u, v, y): d = ray(u, v); return EYE + d * (y - EYE[1]) / d[1]
def project(p): q = V(*p) - EYE; f = q @ FWD; return (.5 + q[0] / f * DIST / WIDE, .5 - (q @ UP) / f * DIST / HIGH)
def tiles(cl):
    r = rng_of('tiles'); ms = []; s = .78; g = np.linspace(-1, 1, 9); X, Y = np.meshgrid(g, g, indexing='ij')
    def tile(cx, cz, y, w=s):
        h = w * .5 * r.uniform(.925, .955); a = r.uniform(-1.3, 1.3); sq = 1 - .02 * (X ** 2 * Y ** 2) * 2; th = .085; edge = np.maximum(np.abs(X), np.abs(Y)); d = -th * (1 - step(.8, 1., edge) * .85) - .012 * noise(np.stack([X, Y], -1) + r.uniform(0, 99), 1.2) ; P = np.stack([cx + h * X * sq, y + d + (X * r.normal(0, .008) + Y * r.normal(0, .008)), cz + h * Y * sq], -1); c = np.radians(a); x2 = cx + (P[..., 0] - cx) * np.cos(c) - (P[..., 2] - cz) * np.sin(c); z2 = cz + (P[..., 0] - cx) * np.sin(c) + (P[..., 2] - cz) * np.cos(c); P[..., 0], P[..., 2] = x2, z2; t = r.random(); base = mix('#1D3266', '#33579C', t) if r.random() > .1 else mix('#22506A', '#2F6C80', t); C = np.broadcast_to(base, X.shape + (3,)) * (1 + .16 * noise(np.stack([X, Y], -1) + cx * 3, 1.4)[..., None]); C = C * (1 - .3 * step(.82, 1, edge)[..., None])
        if r.random() < .13: k = r.choice([-1, 1], 2); chip = step(.42, .25, np.hypot(X - k[0], Y - k[1])); C = C * (1 - chip[..., None]) + lin('#C9A988') * chip[..., None]; P[..., 1] += chip * .05
        m = Mesh(P.reshape(-1, 3), grid_faces(9, 9), C.reshape(-1, 3), r.uniform(0, .6)); ms.append(m)
    for i in range(-13, 14):
        for j in range(-1, 9): tile(i * s + (.0 if j % 2 else 0), LEDGE + .42 + j * s, WALL)
    for i in range(-13, 14):
        for j in range(2): tile(i * .62 + .2, .3 + j * .58, RISER, .6)
    obj(join(ms), 'Tiles', mat('glaze', 1.6, rough=.34, coat=.3), cl)
    for n, y, z0, z1 in (('Grout_wall', WALL + .0, LEDGE - .2, 9.), ('Grout_riser', RISER + .0, -.1, LEDGE)):
        X, Z = np.meshgrid(np.linspace(-11, 11, 90), np.linspace(z0, z1, 30), indexing='ij'); P = np.stack([X, y + .02 * noise(np.stack([X, Z], -1), 2.) , Z], -1); obj(Mesh(P.reshape(-1, 3), grid_faces(90, 30), '#000000' and lin('#8C8580') * .55), n, mat('clay', 1.4), cl)
def window(cl):
    """dusk through a small wooden window, behind the ticket rail"""
    c0 = on_y(.81, .275, WALL); cx, cz = c0[0], c0[2]; w, h = 2.05, 1.62; cl = coll('Window', cl); y = WALL
    fr = cut(box((cx, y - .05, cz), (w + .17, .16, h + .17), .06), box((cx, y - .2, cz), (w - .02, .5, h - .02), .05), .03); bars = union(0, box((cx, y - .03, cz), (.055, .07, h), .025), box((cx, y - .03, cz + .35), (w, .07, .05), .025)); sill = box((cx, y - .25, cz - h - .2), (w + .36, .34, .085), .05); n, m, k, mk = S('Frame', union(.02, fr, bars, sill), (cx - w - .5, y - .7, cz - h - .4), (cx + w + .5, y + .16, cz + h + .3), .032, woody(0, .5, ('#7A4A2C', '#9A6238', '#4E2C1A')), 'wood'); obj(m, 'Window_frame', mat('wood', 1.6), cl)
    X, Z = np.meshgrid(np.linspace(-w, w, 70), np.linspace(-h, h, 50), indexing='ij'); t = (Z / h * .5 + .5); C = ramp(t + .05 * noise(np.stack([X, Z * 3], -1), 1.1), [(0, '#C9785E'), (.2, '#8E5E86'), (.45, '#4A4E93'), (1, '#1C2A5E')]); P = np.stack([cx + X, y - .012 + 0 * X, cz + Z], -1); obj(Mesh(P.reshape(-1, 3), grid_faces(70, 50), C.reshape(-1, 3)), 'Dusk_sky', glow('glow_sky', None, .62), cl)
    r = rng_of('roofs'); ms = []; lit = []
    for i, (x, ww, hh) in enumerate(((-1.75, .42, .72), (-1.0, .5, 1.02), (-.2, .44, .66), (.62, .52, .92), (1.45, .5, .7))): f = union(.02, box((cx + x, y - .05, cz - h + hh * .5), (ww, .03, hh * .5), .02), both(both(box((cx + x, y - .05, cz - h + hh + .15), (ww + .08, .035, .3), .01), plane((cx + x, 0, cz - h + hh + .32), (.6, 0, 1)), .01), plane((cx + x, 0, cz - h + hh + .32), (-.6, 0, 1)), .01)); m = iso(handmade(f, .01, 3, .003, 9, i), (cx + x - ww - .15, y - .14, cz - h - .05), (cx + x + ww + .15, y + .02, cz - h + hh + .5), .028); m.paint(['#26335F', '#2F2F5C', '#22345A', '#353062', '#283A63'][i]); ms.append(m); lit.append(iso(box((cx + x + .12, y - .09, cz - h + hh * .72), (.07, .02, .09), .015), (cx + x, y - .13, cz - h + hh * .72 - .13), (cx + x + .24, y - .05, cz - h + hh * .72 + .13), .014).paint('#F5B83D'))
    obj(join(ms), 'Rooftops', mat('clay', 1.2), cl); obj(join(lit[::2] + lit[1:2]), 'Lit_windows', glow('glow_lit', None, 1.2), cl)
def set_dressing(cl):
    wood = lambda v, n: ramp(.5 + .3 * np.sin((noise(v * V(.32, 2.6, 2.6), 1., 3) * 2.2 + .5 * noise(v * V(.7, 7, 7), 1., 4)) * 4) + .25 * noise(v * V(.5, 9, 9), 1., 5), [(0, '#5E3520'), (.45, '#96603A'), (1, '#BC8450')])
    planks = lambda p: box((0, -1.6, -.3), (11, 3.5, .3), .16)(p) + .035 * np.exp(-((((p[..., 1] + 5.1) / 1.18) % 1 - .5) / .025) ** 2) * (p[..., 2] > -.2)
    n, m, k, mk = S('Counter', planks, (-9.6, -5.3, -.7), (9.6, 2., .12), .062, wood, 'wood', None, (.02, 1.1, .006, 4)); m.paint('#F2E2C0', step(.25, .7, noise(m.v, 1.6, 8)) * .22 * (m.v[:, 0] < -1)); obj(m, n, mat('wood', 1.8), cl)
    n, m, k, mk = S('Ledge_stone', box((0, 3.1, LEDGE - .12), (11, 1.5, .13), .07), (-9.6, 1.4, LEDGE - .35), (9.6, 4.45, LEDGE + .1), .055, lambda v, n: ramp(.5 + .5 * fbm(v, 1.6, 3, 4), [(0, '#8E7A68'), (.5, '#BFA889'), (1, '#DCC8A4')]), 'clay', None, (.018, 1.2, .005, 5)); obj(m, n, mat('clay', 1.8), cl)
    cp = tube([(x, RISER - .16 + .012 * np.sin(x * 2), LEDGE - .2) for x in np.linspace(-9.5, 9.5, 24)], [.055] * 24, 12, 6); cp.paint('#B8693A'); cp.gloss[:] = .5; obj(cp, 'Copper_edge', mat('metal', 1.4), cl)
    n, m, k, mk = S('Counter_edge', box((0, -5.16, -.95), (11, .16, .5), .08), (-9.6, -5.4, -1.6), (9.6, -4.9, -.4), .06, '#173E43', 'clay'); obj(m, n, mat('clay', 1.8), cl)
def build(parent=None):
    top = coll('Kitchen', parent); at = {}; tiles(coll('Tiles', top)); window(top); set_dressing(coll('Surfaces', top))
    def stand(name, parts, spot, z, feat, sc, rz=0, fixed=None):
        """stand a prop on height z so its main feature lands exactly on the app hotspot"""
        f = rot(0, 0, rz) @ (V(*feat) * sc); p = on_z(*spot, z + f[2]) if fixed is None else V(on_y(*spot, fixed + f[1])[0], fixed + f[1], z + f[2]); place(parts, name, p - f, rot(0, 0, rz), sc, top, None, max(sc, 1.) * .9); at[name] = p; return p - f
    # -- six stations
    b = on_y(*SPOTS['recipe_book'], WALL - .55); bs = 1.42; shelf_z = b[2] - .71 * bs; place(book(), 'recipe_book', (b[0] - .03 * bs, WALL - .55, shelf_z), rot(0, 0, 9), bs, top, None, 1.2); at['recipe_book'] = b
    sh = union(.03, box((b[0], WALL - .52, shelf_z - .1), (1.62, .5, .1), .06), *[box((b[0] + sx * 1.15, WALL - .42, shelf_z - .33), (.09, .34, .2), .05) for sx in (-1, 1)]); n, m, k, mk = S('Shelf', sh, (b[0] - 1.8, WALL - 1.15, shelf_z - .65), (b[0] + 1.8, WALL + .1, shelf_z + .08), .034, woody(0, .5), 'wood'); obj(m, 'Shelf', mat('wood', 1.6), coll('Shelf', top))
    ov = 1.92; p = on_y(SPOTS['oven'][0], .5, 3.0); oz = LEDGE; feat = V(0, -.6, .86) * ov; base_y = 3.05; place(oven(), 'oven', (p[0], base_y, oz), np.eye(3), ov, top, None, 1.7); at['oven'] = V(p[0], base_y + feat[1], oz + feat[2])
    t = on_y(SPOTS['tickets'][0], SPOTS['tickets'][1], WALL - .5); ts = 1.75; place(ticket_rail(), 'tickets', (t[0] - .02 * ts, WALL - .42, t[2] + .29 * ts), np.eye(3), ts, top, None, 1.4); at['tickets'] = t
    stand('scales', scales(), SPOTS['scales'], 0, (0, 0, .52), 1.5, 4)
    stand('adding_machine', adding_machine() + [receipt([(0, .4, .84), (0, .47, 1.02), (0, .38, 1.22), (0, .16, 1.24), (0, .04, 1.1), (0, .1, .98)], .24)], (SPOTS['adding_machine'][0] - .012, SPOTS['adding_machine'][1]), 0, (0, -.1, .5), 1.5, -7); lg = on_z(.922, .775, .1); place(closed_ledger(.5, .37), 'closed_ledger', (lg[0], lg[1], 0), rot(0, 0, -20), 1.35, top, None, 1.2)
    pz = 1.5; Rt = rot(25, 0, 0); p = on_z(*SPOTS['pizza'], .82); at['pizza'] = p; ph = peel(1.06, 2.1, 1.15); hz = rot(0, 0, 205); place(ph, 'pizza_peel', p - Rt @ V(0, 0, .13 * 1.08), Rt @ hz, 1.08, top, None, 1.5)
    from gino import put_pizza
    ce = bpy.data.objects.new('PIVOT_pizza', None); top.objects.link(ce); put_pizza('hero_pizza', p + Rt @ V(0, 0, -.045), Rt, 1.16, top, ce); wd = S('Peel_rest', union(.04, box((0, 0, .32), (1.0, .2, .32), .08)), (-1.15, -.35, -.03), (1.15, .35, .75), .03, woody(0, .7), 'wood'); place([wd], 'Peel_rest', p + V(0, .86, -p[2] + .0), np.eye(3), 1.05, top)
    # -- quiet dressing, kept clear of the six stations and the space beneath them
    def dress(parts, name, u, z, y, sc, rz=0): x = on_y(u, .5, y)[0]; place(parts, name, (x, y, z), rot(0, 0, rz), sc, top, None, 1.2)
    dress(garlic_braid(), 'garlic_braid', .052, 5.35, WALL - .3, 1.3); dress(flour_sack(), 'flour_sack', .058, LEDGE, 3.1, 1.2, 14); dress(basil(), 'basil_pot', .305, LEDGE, 2.75, 1.0); dress(oil_bottle(), 'oil_bottle', .668, LEDGE, 3.2, 1.3); dress(tomato_tin(), 'tomato_tin', .725, LEDGE, 2.85, 1.05, -8); dress(tomatoes(), 'tomatoes', .94, LEDGE, 2.8, .72, 10); q = on_z(.345, .66, 0); place(linen(.85, .55), 'linen', (q[0], q[1] - .1, .0), rot(0, 0, -16), 1.1, top)
    return top, at
def lights():
    c = coll('Lighting'); T_ = V(0, .5, 1.5); area('Key_warm_lamp', (-5.5, -7, 11), T_, 5.5, 1650, '#FFDDAE', c); area('Pool_over_counter', (.5, -1.8, 9.), (0, -1.2, 0), 2.6, 420, '#FFCF8A', c); area('Fill_cool', (9.5, -8, 6), T_, 8, 620, '#8FAEEB', c); area('Dusk_from_window', (on_y(.81, .3, WALL)[0], WALL - 1.1, 5.2), (3.6, -2.5, .5), 2.6, 90, '#7E8FE0', c)
    for n, p, w, r in (('Oven_glow', (0, 2.55, LEDGE + 1.25), 62, .35), ('Oven_spill', (0, .95, LEDGE + .75), 26, .5)): l = bpy.data.lights.new(n, 'POINT'); l.energy = w; l.color = lin('#FF9A3C'); l.shadow_soft_size = r; o = bpy.data.objects.new(n, l); o.location = p; c.objects.link(o)
def scene(w=2400, h=1350):
    s = reset(); s.render.film_transparent = False; s.world.node_tree.nodes['Background'].inputs[1].default_value = .3; top, at = build(); lights()
    cd = bpy.data.cameras.new('Locked_camera'); o = bpy.data.objects.new('Locked_camera', cd); s.collection.objects.link(o); o.location = EYE; aim(o, TARGET); cd.sensor_width = 36; cd.lens = 36 * DIST / WIDE; cd.clip_end = 200; s.camera = o
    q = {k: [round(float(x), 4) for x in project(v)] for k, v in at.items()}; json.dump(dict(target=SPOTS, measured=q), open(os.path.join(STUDIO, 'qa', 'kitchen_hotspots.json'), 'w'), indent=1); log('hotspots', q); return at
def crosshair(src, dst):
    a = read_png(src)[..., :3].copy(); h, w = a.shape[:2]
    for u, v in SPOTS.values():
        x, y = int(u * w), int(v * h); L = int(.022 * w); t = max(1, w // 800); a[y-t:y+t+1, x-L:x+L] = (0, 255, 120); a[y-L:y+L, x-t:x+t+1] = (0, 255, 120); r = .035; b = [int((v - r) * h), int((v + r) * h), int((u - r) * w), int((u + r) * w)]; a[b[0]:b[0]+t, b[2]:b[3]] = a[b[1]:b[1]+t, b[2]:b[3]] = (255, 230, 0); a[b[0]:b[1], b[2]:b[2]+t] = a[b[0]:b[1], b[3]:b[3]+t] = (255, 230, 0)
    write_png(dst, a)
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; w = int(a[0]); t = time.time(); scene(); log('kitchen built', f'{time.time()-t:.0f}s'); p = os.path.join(STUDIO, 'qa', 'preview', 'kitchen.png'); render(p, w, w * 9 // 16, int(a[1])); crosshair(p, os.path.join(STUDIO, 'qa', 'kitchen_crosshair.png'))
