"""render_v7_1.py - calibrated clay + silhouette renders with QA framing fix (v7.1).

Extends render_v7.py:
  * native reference-crop renders unchanged: <tag>_<view>.png, <tag>_<view>_alpha.png
  * PADDED QA-frame renders: <tag>_<view>_framed.png, <tag>_<view>_framed_alpha.png
    Canvas = W x (H + pad_bottom).  The calibrated camera keeps the SAME px/m scale and
    principal point (cx, cy), so rows 0..H-1 are pixel-identical to the native reference
    crop and the extra pad_bottom rows show the geometry that lies below the original
    reference crop (neck base / shoulder shelf).  No view is resized; only bottom canvas
    padding is added, identically for every view (default 200 px at native resolution).
  * writes framing.json with the exact camera pose / canvas / reference placement.

Run:  blender -b --factory-startup -P render_v7_1.py -- --blend X.blend --out DIR --tag TAG
        [--views front,threequarter,side,back] [--res-scale 1.0] [--pad-bottom 200]
"""
import argparse, json, math, os, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
def find_root(p):
    p = Path(p).resolve()
    for q in [p] + list(p.parents):
        if (q / 'references' / 'views' / 'jay').exists(): return q
    raise RuntimeError('repo root not found')
ROOT = find_root(HERE)
CAM_JSON = ROOT / 'reconstruction' / 'v6' / 'camera_calibration' / 'cameras_jay.json'
VIEW_ORDER = ['front', 'threequarter', 'side', 'back']
CLAY_COLOR = (0.72, 0.69, 0.66)
BG_COLOR = (0.22, 0.22, 0.23)
D2R = math.pi / 180.0

def rotmat(yaw_deg, pitch_deg, roll_deg):
    th, ph, rh = yaw_deg * D2R, pitch_deg * D2R, roll_deg * D2R
    r = np.array([math.cos(th), -math.sin(th), 0.0]); up = np.array([0.0, 0.0, 1.0]); d = np.array([math.sin(th), math.cos(th), 0.0])
    rb = np.stack([r, -up, d], axis=0)
    rp = np.array([[1, 0, 0], [0, math.cos(ph), math.sin(ph)], [0, -math.sin(ph), math.cos(ph)]])
    rr = np.array([[math.cos(rh), -math.sin(rh), 0], [math.sin(rh), math.cos(rh), 0], [0, 0, 1]])
    return rr @ rp @ rb

def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(prog='render_v7_1.py')
    ap.add_argument('--blend', required=True); ap.add_argument('--out', required=True); ap.add_argument('--tag', required=True)
    ap.add_argument('--views', default=','.join(VIEW_ORDER)); ap.add_argument('--res-scale', type=float, default=1.0)
    ap.add_argument('--pad-bottom', type=int, default=200, help='extra canvas rows below the native reference crop (native px)')
    ap.add_argument('--no-native', action='store_true', help='skip native-crop renders, only framed ones')
    a = ap.parse_args(argv); a.views = [v.strip() for v in a.views.split(',') if v.strip()]
    if not a.views: ap.error('no views')
    return a

def prepare_scene(sc):
    meshes = []
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            obj.hide_render = False; meshes.append(obj)
        else:
            obj.hide_render = True
    for col in bpy.data.collections: col.hide_render = False
    def walk(lc):
        lc.exclude = False; lc.hide_viewport = False
        for c in lc.children: walk(c)
    for vl in sc.view_layers: walk(vl.layer_collection)
    return meshes

def setup_workbench(sc):
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.studio_light = 'paint.sl'; sh.color_type = 'MATERIAL'   # neutral clay via material diffuse colours (body clay / slightly darker eye clay)
    sh.show_shadows = False; sh.shadow_intensity = 0.0; sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sh.cavity_ridge_factor = 1.0; sh.cavity_valley_factor = 1.0; sh.show_specular_highlight = True
    sh.show_object_outline = False; sh.show_xray = False
    try: sh.background_type = 'VIEWPORT'; sh.background_color = BG_COLOR
    except Exception: pass
    sc.display.render_aa = '16'
    sc.display_settings.display_device = 'sRGB'; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'; sc.render.image_settings.compression = 15
    sc.render.film_transparent = False; sc.render.resolution_percentage = 100
    sc.render.use_border = False
    try: sc.render.use_compositing = False; sc.render.use_sequencer = False
    except Exception: pass

def apply_camera(cam, camd, sel, cams, W, Hcanvas, s, cx, cy):
    R = rotmat(sel['yaw'], sel['pitch'], sel['roll']); r, down, fwd = R[0], R[1], R[2]
    T = np.array(sel.get('target', cams['target']), dtype=float)
    Tp = T - ((cx - W / 2.0) / s) * r - ((cy - Hcanvas / 2.0) / s) * down
    cam.location = Vector(Tp - fwd * 3.0)
    M = np.stack([r, -down, -fwd], axis=1)
    cam.rotation_euler = Matrix(M.tolist()).to_euler()
    camd.ortho_scale = W / s

def main():
    a = parse_args(); out = Path(a.out).expanduser().resolve(); out.mkdir(parents=True, exist_ok=True)
    cams = json.loads(CAM_JSON.read_text(encoding='utf-8'))
    views = [v for v in VIEW_ORDER if v in a.views]
    bpy.ops.wm.open_mainfile(filepath=str(Path(a.blend).expanduser().resolve()))
    sc = bpy.context.scene; meshes = prepare_scene(sc); setup_workbench(sc)
    if 'JAY_Blockout' not in bpy.data.objects: print('ERROR no JAY_Blockout'); sys.exit(2)
    camd = bpy.data.cameras.new('V71_CalibratedCam'); cam = bpy.data.objects.new('V71_CalibratedCam', camd)
    sc.collection.objects.link(cam); sc.camera = cam
    camd.type = 'ORTHO'; camd.sensor_fit = 'HORIZONTAL'; camd.clip_start = 0.05; camd.clip_end = 50.0
    scale = a.res_scale; framing = {'blend': str(Path(a.blend).resolve()), 'tag': a.tag, 'pad_bottom_native_px': int(a.pad_bottom), 'views': {}}
    for view in views:
        cv = cams['views'][view]; sel = cv['selected']; assert abs(sel.get('k', 0.0)) < 1e-8
        W = int(round(cv['width'] * scale)); H = int(round(cv['height'] * scale)); PB = int(round(a.pad_bottom * scale)); HP = H + PB
        s = sel['scale'] * scale; cx = sel['cx'] * scale; cy = sel['cy'] * scale
        framing['views'][view] = {'W': cv['width'], 'H': cv['height'], 'ortho_scale_m': cv['width'] / sel['scale'], 'px_per_m': sel['scale'],
                                  'scale': scale, 'canvas_w': W, 'canvas_h_framed': HP, 'pad_bottom_px': PB,
                                  'reference_crop_rect_in_canvas': [0, 0, W, H], 'principal_point_native': [sel['cx'], sel['cy']]}
        if not a.no_native:
            sc.render.resolution_x = W; sc.render.resolution_y = H
            apply_camera(cam, camd, sel, cams, W, H, s, cx, cy)
            sc.render.film_transparent = False; sc.render.image_settings.color_mode = 'RGB'
            p = out / ('%s_%s.png' % (a.tag, view)); sc.render.filepath = str(p); bpy.ops.render.render(write_still=True)
            sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
            p = out / ('%s_%s_alpha.png' % (a.tag, view)); sc.render.filepath = str(p); bpy.ops.render.render(write_still=True)
            print('RENDERED_NATIVE', view, W, H, flush=True)
        # framed (padded) canvas: same scale, principal point in top-left pixel coordinates => top H rows identical to native
        sc.render.resolution_x = W; sc.render.resolution_y = HP
        apply_camera(cam, camd, sel, cams, W, HP, s, cx, cy)
        sc.render.film_transparent = False; sc.render.image_settings.color_mode = 'RGB'
        p = out / ('%s_%s_framed.png' % (a.tag, view)); sc.render.filepath = str(p); bpy.ops.render.render(write_still=True)
        sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
        p = out / ('%s_%s_framed_alpha.png' % (a.tag, view)); sc.render.filepath = str(p); bpy.ops.render.render(write_still=True)
        print('RENDERED_FRAMED', view, W, HP, 'pad_bottom', PB, flush=True)
    (out / ('framing_%s.json' % a.tag)).write_text(json.dumps(framing, indent=1), encoding='utf-8')
    print('DONE render_v7_1', a.tag, flush=True)
if __name__ == '__main__':
    main()
