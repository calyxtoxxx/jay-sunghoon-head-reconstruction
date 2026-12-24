"""Render fixed calibrated-camera views (no per-view alignment) for v6 QA.
Usage: blender -b --factory-startup -P render_calibrated.py -- --blend X.blend --char jay --out DIR --tag jay_v6 --views front,threequarter,side,back [--mode clay|material] [--samples 24]
Resolution and framing equal the reference crop; camera parameters come frozen from cameras_<char>.json.
"""
import bpy, sys, os, json, math, argparse
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
V6 = ROOT / 'reconstruction' / 'v6'
D2R = math.pi / 180.0
def rotmat(yaw_deg, pitch_deg, roll_deg):
    th, ph, rh = yaw_deg * D2R, pitch_deg * D2R, roll_deg * D2R
    r = np.array([math.cos(th), -math.sin(th), 0.0]); up = np.array([0.0, 0.0, 1.0]); d = np.array([math.sin(th), math.cos(th), 0.0])
    Rb = np.stack([r, -up, d], axis=0)
    Rp = np.array([[1, 0, 0], [0, math.cos(ph), math.sin(ph)], [0, -math.sin(ph), math.cos(ph)]])
    Rr = np.array([[math.cos(rh), -math.sin(rh), 0], [math.sin(rh), math.cos(rh), 0], [0, 0, 1]])
    return Rr @ Rp @ Rb

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument('--blend', required=True); ap.add_argument('--char', required=True); ap.add_argument('--out', required=True); ap.add_argument('--tag', required=True)
ap.add_argument('--views', default='front,threequarter,side,back'); ap.add_argument('--mode', default='clay'); ap.add_argument('--samples', type=int, default=24); ap.add_argument('--res-scale', type=float, default=1.0); ap.add_argument('--include-prefix', default=''); ap.add_argument('--exclude-regex', default=''); ap.add_argument('--mono', action='store_true', help='ignore material display colours for a single-colour clay pass')
a = ap.parse_args(argv)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.blend))
sc = bpy.context.scene
cams = json.load(open(V6 / 'camera_calibration' / f'cameras_{a.char}.json'))
os.makedirs(a.out, exist_ok=True)
for o in list(bpy.data.objects):
    if o.type in ('CAMERA', 'LIGHT'): o.hide_render = True
if a.include_prefix:
    for o in bpy.data.objects:
        if o.type == 'MESH': o.hide_render = not any(o.name.startswith(p.strip()) for p in a.include_prefix.split(','))
if a.exclude_regex:
    import re as _re
    rx = _re.compile(a.exclude_regex)
    for o in bpy.data.objects:
        if o.type == 'MESH' and rx.search(o.name): o.hide_render = True
# mode setup
if a.mode == 'clay':
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading; sh.light = 'STUDIO'; sh.studio_light = 'paint.sl'
    sh.color_type = 'SINGLE' if a.mono else 'MATERIAL'; sh.single_color = (0.72, 0.69, 0.66)
    sh.show_shadows = False; sh.shadow_intensity = 0.0; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0
    sh.show_specular_highlight = True; sh.show_object_outline = False
    try: sh.background_type = 'VIEWPORT'; sh.background_color = (0.22, 0.22, 0.23)
    except Exception: pass
    sc.display.render_aa = '16'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
else:
    sc.render.engine = 'BLENDER_EEVEE'
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 0.0
    try: sc.eevee.taa_render_samples = a.samples; sc.eevee.use_raytracing = False
    except Exception: pass
    w = bpy.data.worlds.new('V6_StudioWorld'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.36, 0.36, 0.37, 1.0); bg.inputs['Strength'].default_value = 0.36
    def add_area(name, loc, energy, size, color=(1, 1, 1), target=(0, -0.02, 1.44)):
        ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.shape = 'DISK'; ld.size = size; ld.color = color
        lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    add_area('V6_Key', (-0.72, -1.05, 1.85), 42, 0.7, (1.0, 0.95, 0.90)); add_area('V6_Fill', (0.85, -0.9, 1.55), 10, 1.0, (0.88, 0.93, 1.0))
    add_area('V6_Rim', (0.25, 0.9, 1.85), 30, 0.6, (0.96, 0.97, 1.0)); add_area('V6_Top', (0.0, -0.1, 2.25), 8, 0.8)
sc.render.image_settings.file_format = 'PNG'; sc.render.film_transparent = False
sc.render.resolution_percentage = 100
camd = bpy.data.cameras.new('V6_CalibratedCam'); cam = bpy.data.objects.new('V6_CalibratedCam', camd); sc.collection.objects.link(cam); sc.camera = cam
camd.type = 'ORTHO'; camd.sensor_fit = 'HORIZONTAL'; camd.clip_start = 0.05; camd.clip_end = 50.0
for view in [v.strip() for v in a.views.split(',') if v.strip()]:
    cv = cams['views'][view]; sel = cv['selected']
    assert abs(sel.get('k', 0.0)) < 1e-8, 'render_calibrated currently expects selected orthographic cameras (k=0)'
    W = int(round(cv['width'] * a.res_scale)); H = int(round(cv['height'] * a.res_scale))
    sc.render.resolution_x = W; sc.render.resolution_y = H
    s = sel['scale'] * a.res_scale; cx = sel['cx'] * a.res_scale; cy = sel['cy'] * a.res_scale
    R = rotmat(sel['yaw'], sel['pitch'], sel['roll'])
    r = R[0]; down = R[1]; fwd = R[2]
    T = np.array(sel.get('target', cams['target']), float)
    Tp = T - ((cx - W / 2.0) / s) * r - ((cy - H / 2.0) / s) * down
    cam.location = Vector(Tp - fwd * 3.0)
    M = np.stack([r, -down, -fwd], axis=1)
    cam.rotation_euler = Matrix(M.tolist()).to_euler()
    camd.ortho_scale = W / s
    sc.render.filepath = os.path.join(a.out, f'{a.tag}_{view}.png')
    bpy.ops.render.render(write_still=True)
    print('RENDERED', sc.render.filepath, 'WxH', W, H, 'ortho', camd.ortho_scale, flush=True)

