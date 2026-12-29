"""look.py : clay materials, the one lighting rig, cameras and safe PNG export. CHANGE LIGHTING HERE."""
from core import *
import tempfile

# ------------------------------------------------------------ LIGHTING (edit these numbers)
LIGHT = dict(
    key=dict(power=1.0, colour='#FFE6C4'),     # big soft, upper left, warm
    fill=dict(power=.62, colour='#9DBBF2'),    # wide, right, cool
    rim=dict(power=1.15, colour='#FFC07A'),     # behind, restrained warm edge
    ambient=dict(power=.27, colour='#8498CC'),
    exposure=.02, look='AgX - Medium High Contrast', transform='AgX')

# ------------------------------------------------------------ MATERIALS
# rough, gloss_rough (roughness where gloss=1), specular, fine grain, broad dents, fingerprints, subsurface, coat
MATS = dict(
    clay=dict(rough=.74, wet=.42, spec=.32, fine=.35, dent=.5, print=.5),
    dough=dict(rough=.78, wet=.5, spec=.28, fine=.45, dent=.4, print=.35, sss=.06, sssr=(1., .55, .3)),
    sauce=dict(rough=.5, wet=.2, spec=.42, fine=.5, dent=.5, print=0, sss=.05, sssr=(1., .25, .1)),
    cheese=dict(rough=.5, wet=.26, spec=.4, fine=.12, dent=.45, print=.12, sss=.1, sssr=(1., .72, .42)),
    leaf=dict(rough=.62, wet=.36, spec=.36, fine=.3, dent=.3, print=.1, sss=.04, sssr=(.4, 1., .2)),
    meat=dict(rough=.56, wet=.28, spec=.4, fine=.35, dent=.4, print=.15, sss=.09, sssr=(1., .35, .25)),
    veg=dict(rough=.6, wet=.3, spec=.38, fine=.35, dent=.4, print=.2, sss=.05, sssr=(1., .5, .2)),
    nut=dict(rough=.8, wet=.6, spec=.25, fine=.6, dent=.4, print=0),
    glaze=dict(rough=.3, wet=.14, spec=.5, fine=.06, dent=.5, print=.12, coat=.35),
    metal=dict(rough=.42, wet=.25, spec=.5, fine=.2, dent=.7, print=.3, metal=.85),
    eye=dict(rough=.2, wet=.1, spec=.5, fine=0, dent=0, print=0, coat=.6),
    cloth=dict(rough=.86, wet=.7, spec=.2, fine=.8, dent=.4, print=.12),
    wood=dict(rough=.72, wet=.45, spec=.3, fine=.4, dent=.4, print=.25),
)
def mat(kind='clay', scale=1., **over):
    """shared clay shader. scale = size of the surface marks compared with a pizza"""
    k = {**dict(sss=0, sssr=(1, .5, .3), coat=0, metal=0), **MATS[kind], **over}; name = f'{kind}_{scale:g}' + ''.join(f'_{a}{b}' for a, b in sorted(over.items()))
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new; N.clear()
    def nd(t, **p):
        n = N.new(t)
        for a, b in p.items():
            if a.startswith('_'): n.inputs[a[1:].replace('_', ' ')].default_value = b
            else: setattr(n, a, b)
        return n
    def math(op, a, b=None, c=None):
        n = nd('ShaderNodeMath', operation=op)
        for i, x in enumerate((a, b, c)):
            if x is None: continue
            if hasattr(x, 'links'): L(x, n.inputs[i])
            else: n.inputs[i].default_value = x
        return n.outputs[0]
    out = nd('ShaderNodeOutputMaterial'); bs = nd('ShaderNodeBsdfPrincipled'); L(bs.outputs[0], out.inputs[0])
    at = nd('ShaderNodeVertexColor', layer_name='Col'); tc = nd('ShaderNodeTexCoord').outputs['Object']; S = 1 / scale
    fine = nd('ShaderNodeTexNoise', _Scale=95 * S, _Detail=3., _Roughness=.6); L(tc, fine.inputs['Vector'])
    dent = nd('ShaderNodeTexNoise', _Scale=9 * S, _Detail=2., _Roughness=.45); L(tc, dent.inputs['Vector'])
    # colour drifts very slightly, like hand-mixed clay
    hs = nd('ShaderNodeHueSaturation'); L(at.outputs['Color'], hs.inputs['Color']); L(math('MULTIPLY_ADD', dent.outputs['Fac'], .16, .92), hs.inputs['Value']); L(hs.outputs[0], bs.inputs['Base Color'])
    r = math('MULTIPLY_ADD', at.outputs['Alpha'], k['wet'] - k['rough'], k['rough']); r = math('ADD', r, math('MULTIPLY_ADD', fine.outputs['Fac'], .14, -.07)); L(r, bs.inputs['Roughness'])
    bs.inputs['Specular IOR Level'].default_value = k['spec']; bs.inputs['Metallic'].default_value = k['metal']
    if k['sss']: bs.inputs['Subsurface Weight'].default_value = 1. if False else k['sss'] * 4; bs.inputs['Subsurface Radius'].default_value = k['sssr']; bs.inputs['Subsurface Scale'].default_value = .035 * scale
    if k['coat']: bs.inputs['Coat Weight'].default_value = k['coat']; bs.inputs['Coat Roughness'].default_value = .12
    h = math('MULTIPLY', fine.outputs['Fac'], .0035 * k['fine'] * scale); h = math('MULTIPLY_ADD', dent.outputs['Fac'], .035 * k['dent'] * scale, h)
    if k['print']:   # directional fingerprint swirls, only in a few patches
        vo = nd('ShaderNodeTexVoronoi', _Scale=3.1 * S, feature='F1'); L(tc, vo.inputs['Vector'])
        wob = nd('ShaderNodeTexNoise', _Scale=3.2 * S, _Detail=1.5); L(tc, wob.inputs['Vector'])
        ridge = math('SINE', math('MULTIPLY_ADD', wob.outputs['Fac'], 70., math('MULTIPLY', vo.outputs['Distance'], 62.)))
        sp = nd('ShaderNodeSeparateColor'); L(vo.outputs['Color'], sp.inputs[0]); pat = math('GREATER_THAN', sp.outputs[0], .66)
        fall = nd('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); L(vo.outputs['Distance'], fall.inputs[0]); fall.inputs[1].default_value = .42; fall.inputs[2].default_value = .18
        h = math('MULTIPLY_ADD', math('MULTIPLY', math('MULTIPLY', ridge, pat), fall.outputs[0]), .0013 * k['print'] * scale, h)
    bp = nd('ShaderNodeBump', _Strength=1., _Distance=1.); L(h, bp.inputs['Height']); L(bp.outputs[0], bs.inputs['Normal']); return m
def glow(name, colour, power):
    if name in bpy.data.materials: return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; N.clear(); L = m.node_tree.links.new
    e = N.new('ShaderNodeEmission'); o = N.new('ShaderNodeOutputMaterial'); a = N.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; L(a.outputs[0], e.inputs[0]); e.inputs[1].default_value = power; L(e.outputs[0], o.inputs[0]); return m

# ------------------------------------------------------------ SCENE
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles
    s.view_settings.view_transform = LIGHT['transform']; s.view_settings.look = LIGHT['look']; s.view_settings.exposure = LIGHT['exposure']; s.display_settings.display_device = 'sRGB'
    c.device = 'CPU'; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    if os.environ.get('CLAY_DEVICE', 'CPU').upper() in ('CUDA', 'OPTIX'):   # only for this run, never saved to your settings
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = os.environ['CLAY_DEVICE'].upper(); pr.get_devices()
        for d in pr.devices: d.use = d.type == pr.compute_device_type
        c.device = 'GPU'
    c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.transmission_bounces = 2; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4.; c.sample_clamp_direct = 12.
    s.render.threads_mode = 'FIXED'; s.render.threads = max(1, min(os.cpu_count() or 4, 6) if os.environ.get('CLAY_THREADS') is None else int(os.environ['CLAY_THREADS']))
    s.render.film_transparent = True; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.render.image_settings.color_depth = '8'; s.render.image_settings.compression = 15
    w = bpy.data.worlds.new('World'); s.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (*lin(LIGHT['ambient']['colour']), 1); b.inputs[1].default_value = LIGHT['ambient']['power']
    return s
def aim(o, target):
    from mathutils import Vector
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
def area(name, pos, target, size, power, colour, cl=None, size_y=None):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.color = lin(colour); l.size = size
    if size_y: l.shape = 'RECTANGLE'; l.size_y = size_y
    o = bpy.data.objects.new(name, l); o.location = pos; (cl or bpy.context.scene.collection).objects.link(o); aim(o, target); return o
def rig(size=1., target=(0, 0, 0)):
    """the shared cutout lighting. size = roughly half the width of the subject"""
    c = coll('Lighting'); t = V(*target); s = size; p = s * s
    area('Key_soft_upper_left', t + V(-3.6, -2.6, 5.2) * s, t, 3.4 * s, 620 * p * LIGHT['key']['power'], LIGHT['key']['colour'], c)
    area('Fill_cool_right', t + V(5, -3.4, 2.6) * s, t, 5 * s, 170 * p * LIGHT['fill']['power'], LIGHT['fill']['colour'], c)
    area('Rim_warm_back', t + V(2.6, 4.6, 3.0) * s, t, 2.2 * s, 260 * p * LIGHT['rim']['power'], LIGHT['rim']['colour'], c)
def camera(elev, target=(0, 0, 0), scale=2.3, az=0., lens=None, dist=20, name='Camera'):
    """elev = degrees above the table, az = degrees walked round to the right. lens given = perspective"""
    cd = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(o); e, a = np.radians([elev, az]); t = V(*target)
    o.location = t + dist * V(np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)); aim(o, t); cd.clip_end = 200
    if lens: cd.lens = lens
    else: cd.type = 'ORTHO'; cd.ortho_scale = scale
    bpy.context.scene.camera = o; return o
def render(path, w, h=None, samples=64, frame=None):
    """render to a staging file, then place it atomically.
    frame = dict(margin=.07, bottom=None): re-centre the camera so the subject fills the picture"""
    s = bpy.context.scene; h = h or w; s.render.resolution_percentage = 100; s.cycles.samples = samples; stage = os.path.join(STUDIO, 'staging'); os.makedirs(stage, exist_ok=True)
    tmp = os.path.join(stage, hashlib.md5(path.encode()).hexdigest() + '.png')
    if frame is not None: fit_frame(frame, w, h)
    s.render.resolution_x, s.render.resolution_y = w, h; s.cycles.samples = samples; s.render.filepath = tmp; t = time.time(); bpy.ops.render.render(write_still=True); a = read_png(tmp); os.remove(tmp)
    if s.render.film_transparent: a[a[..., 3] == 0] = 0
    else: a = a[..., :3]
    write_png(path, a); log(f'rendered {os.path.relpath(path, ROOT)} {w}x{h} {samples}spp in {time.time()-t:.1f}s'); return a
def fit_frame(fr, w, h):
    """work out the outline of everything visible from the camera and centre it"""
    s = bpy.context.scene; cam = s.camera; bpy.context.view_layer.update(); inv = np.array(cam.matrix_world.inverted()); lo, hi = V(1e9, 1e9), V(-1e9, -1e9)
    for o in s.objects:
        if o.type != 'MESH' or o.hide_render: continue
        n = len(o.data.vertices); co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', co); M = inv @ np.array(o.matrix_world); q = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; lo = np.minimum(lo, q[:, :2].min(0)); hi = np.maximum(hi, q[:, :2].max(0))
    m = fr.get('margin', .07); size = hi - lo; asp = w / h; sc = max(size[0] / (1 - 2 * m), size[1] * asp / (1 - 2 * fr.get('margin_v', m))); cam.data.ortho_scale = sc if asp >= 1 else sc / asp
    mid = (lo + hi) / 2; R = np.array(cam.matrix_world)[:3, :3]; shift = R[:, 0] * mid[0] + R[:, 1] * mid[1]
    if fr.get('soles') is not None: view_h = sc / asp; shift = R[:, 0] * mid[0] + R[:, 1] * (lo[1] + view_h * (fr['soles'] - .5))
    cam.location = np.array(cam.location) + shift; bpy.context.view_layer.update()
def save_blend(path):
    os.makedirs(os.path.dirname(path), exist_ok=True); bpy.ops.file.pack_all(); bpy.context.preferences.filepaths.save_version = 0; tmp = path[:-6] + '.part.blend'; bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=True, copy=True); os.replace(tmp, path); log('saved', os.path.relpath(path, ROOT))
