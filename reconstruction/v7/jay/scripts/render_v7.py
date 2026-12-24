"""render_v7.py - calibrated orthographic clay + silhouette renders for V7 Jay.

Run inside Blender (headless, never opens a GUI, never saves the input blend):

    blender -b --factory-startup -P render_v7.py -- --blend X.blend --out DIR --tag TAG \
        [--views front,threequarter,side,back] [--res-scale 1.0] \
        [--sheet-python PYTHON_EXE] [--no-sheet]

What it does
------------
* Opens X.blend read-only, keeps every MESH object visible in render and hides
  everything else (cameras, lights, image empties, collections excluded, ...).
  The blend must contain the 'JAY_Blockout' mesh object.
* Builds one temporary orthographic camera per view from the frozen calibration
  reconstruction/v6/camera_calibration/cameras_jay.json (identical camera math and
  identical Workbench single-colour clay / studio settings as render_v61.py).
  No per-view alignment: render pixel (u, v) maps straight onto reference pixel.
* Renders at the native reference-crop resolution (front 825x780, threequarter
  765x735, side 735x780, back 780x720, multiplied by --res-scale):
    <out>/<tag>_<view>.png         opaque clay pass, RGB
    <out>/<tag>_<view>_alpha.png   film-transparent pass, RGBA; A = mesh silhouette
* Composes <out>/<tag>_4view.png through make_4view_sheet.py using an external
  Python with PIL + numpy (Blender's bundled Python has no PIL). The interpreter
  is taken from --sheet-python, then $V7_PIL_PYTHON / $V7_VENV_PYTHON, then the
  known facefit venv, then python / python3 / py on PATH.
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]                                  # public-repo
CAM_JSON = ROOT / 'reconstruction' / 'v6' / 'camera_calibration' / 'cameras_jay.json'
SHEET_HELPER = HERE / 'make_4view_sheet.py'
VIEW_ORDER = ['front', 'threequarter', 'side', 'back']
REQUIRED_MESH = 'JAY_Blockout'
DEFAULT_PIL_PYTHON = ('F:/jayhooncse/character-production/_scrapped-2026-12-24/blender-model/'
                      'pixal3d_work/facefit-venv/Scripts/python.exe')

# Clay look, identical to render_v61.py (--mode clay --mono).
CLAY_COLOR = (0.72, 0.69, 0.66)
BG_COLOR = (0.22, 0.22, 0.23)
D2R = math.pi / 180.0


def rotmat(yaw_deg, pitch_deg, roll_deg):
    """Camera basis rows (right, down, forward) in world space (v6 calibration convention)."""
    th, ph, rh = yaw_deg * D2R, pitch_deg * D2R, roll_deg * D2R
    r = np.array([math.cos(th), -math.sin(th), 0.0])
    up = np.array([0.0, 0.0, 1.0])
    d = np.array([math.sin(th), math.cos(th), 0.0])
    rb = np.stack([r, -up, d], axis=0)
    rp = np.array([[1, 0, 0], [0, math.cos(ph), math.sin(ph)], [0, -math.sin(ph), math.cos(ph)]])
    rr = np.array([[math.cos(rh), -math.sin(rh), 0], [math.sin(rh), math.cos(rh), 0], [0, 0, 1]])
    return rr @ rp @ rb


def parse_args():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(prog='render_v7.py', description=__doc__)
    ap.add_argument('--blend', required=True, help='input .blend containing JAY_Blockout')
    ap.add_argument('--out', required=True, help='output directory for renders')
    ap.add_argument('--tag', required=True, help='file name prefix, e.g. jay_v7_s0_base')
    ap.add_argument('--views', default=','.join(VIEW_ORDER),
                    help='comma separated subset of ' + ','.join(VIEW_ORDER))
    ap.add_argument('--res-scale', type=float, default=1.0,
                    help='resolution multiplier (1.0 = native reference crop size)')
    ap.add_argument('--sheet-python', default='', help='Python interpreter with PIL + numpy for the 4-view sheet')
    ap.add_argument('--no-sheet', action='store_true', help='skip <tag>_4view.png')
    args = ap.parse_args(argv)
    args.views = [v.strip() for v in args.views.split(',') if v.strip()]
    if not args.views:
        ap.error('no views given')
    if not args.tag or any(c in args.tag for c in '/\\:'):
        ap.error('--tag must be a plain file-name prefix')
    if args.res_scale <= 0:
        ap.error('--res-scale must be > 0')
    return args


def prepare_scene(sc):
    """Show every mesh object in render, hide everything else; return mesh objects."""
    meshes = []
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            obj.hide_render = False
            meshes.append(obj)
        else:
            obj.hide_render = True
    # Make sure no collection / view-layer exclude keeps a mesh out of the render.
    for col in bpy.data.collections:
        col.hide_render = False

    def _walk(layer_col):
        layer_col.exclude = False
        layer_col.hide_viewport = False
        for child in layer_col.children:
            _walk(child)

    for view_layer in sc.view_layers:
        _walk(view_layer.layer_collection)
    return meshes


def setup_workbench(sc):
    """Workbench clay pass + deterministic render / colour settings (from render_v61.py)."""
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.studio_light = 'paint.sl'
    sh.color_type = 'SINGLE'
    sh.single_color = CLAY_COLOR
    sh.show_shadows = False
    sh.shadow_intensity = 0.0
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.cavity_ridge_factor = 1.0
    sh.cavity_valley_factor = 1.0
    sh.show_specular_highlight = True
    sh.show_object_outline = False
    sh.show_xray = False
    try:
        sh.background_type = 'VIEWPORT'
        sh.background_color = BG_COLOR
    except Exception as exc:                                     # noqa: BLE001 - engine version guard
        print('WARN: could not set Workbench viewport background:', exc, flush=True)
    sc.display.render_aa = '16'

    sc.display_settings.display_device = 'sRGB'
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    try:
        sc.view_settings.use_curve_mapping = False
    except Exception:                                            # noqa: BLE001
        pass

    r = sc.render
    r.use_compositing = False
    r.use_sequencer = False
    if bpy.app.version < (5, 0, 0):                               # legacy compositor switch (removed in 5.x/6.0)
        try:
            sc.use_nodes = False
        except Exception:                                        # noqa: BLE001
            pass
    r.use_border = False
    r.use_crop_to_border = False
    r.resolution_percentage = 100
    try:
        r.use_stamp = False
    except Exception:                                            # noqa: BLE001
        pass
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_depth = '8'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.compression = 15


def find_pil_python(explicit):
    """First interpreter that can 'import PIL, numpy' (needed by make_4view_sheet.py)."""
    candidates = []
    if explicit:
        candidates.append(explicit)
    for var in ('V7_PIL_PYTHON', 'V7_VENV_PYTHON'):
        val = os.environ.get(var)
        if val:
            candidates.append(val)
    candidates.append(DEFAULT_PIL_PYTHON)
    if os.path.basename(os.path.normcase(sys.executable)).startswith('python'):
        candidates.append(sys.executable)
    for name in ('python', 'python3', 'py'):
        found = shutil.which(name)
        if found:
            candidates.append(found)

    tried = set()
    for exe in candidates:
        key = os.path.normcase(exe)
        if key in tried:
            continue
        tried.add(key)
        if (os.path.sep in exe or ':' in exe) and not os.path.exists(exe):
            continue
        try:
            probe = subprocess.run([exe, '-c', 'import PIL, numpy'], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, timeout=120)
        except Exception:                                        # noqa: BLE001 - broken candidate, keep looking
            continue
        if probe.returncode == 0:
            return exe
    return None


def build_sheet(out_dir, tag, views, explicit_python):
    """Run make_4view_sheet.py with a PIL-capable Python; returns True on success."""
    py = find_pil_python(explicit_python)
    if py is None:
        print('ERROR: no Python with PIL + numpy found for the 4-view sheet; pass --sheet-python '
              'or set V7_PIL_PYTHON', flush=True)
        return False
    cmd = [py, str(SHEET_HELPER), '--render-dir', str(out_dir), '--tag', tag,
           '--views', ','.join(views), '--out', str(out_dir / (tag + '_4view.png'))]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.stdout.strip():
        print(res.stdout.strip(), flush=True)
    if res.returncode != 0:
        print('ERROR: 4-view sheet helper failed (exit %d):' % res.returncode, flush=True)
        print(res.stderr.strip(), flush=True)
        return False
    return True


def main():
    args = parse_args()
    blend_path = Path(args.blend).expanduser().resolve()
    if not blend_path.is_file():
        print('ERROR: blend not found:', blend_path, flush=True)
        sys.exit(2)
    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    cams = json.loads(CAM_JSON.read_text(encoding='utf-8'))

    unknown = [v for v in args.views if v not in cams['views']]
    if unknown:
        print('ERROR: unknown views %s (known: %s)' % (unknown, sorted(cams['views'])), flush=True)
        sys.exit(2)
    # Render order follows the canonical view order; the sheet uses the same order.
    views = [v for v in VIEW_ORDER if v in args.views] + [v for v in args.views if v not in VIEW_ORDER]

    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    sc = bpy.context.scene
    if sc is None:
        sc = bpy.data.scenes[0]

    meshes = prepare_scene(sc)
    names = sorted(o.name for o in meshes)
    if REQUIRED_MESH not in bpy.data.objects or bpy.data.objects[REQUIRED_MESH].type != 'MESH':
        print('ERROR: blend has no mesh object named %r (meshes: %s)' % (REQUIRED_MESH, names), flush=True)
        sys.exit(2)
    print('RENDER_V7 blend=%s meshes=%s' % (blend_path, names), flush=True)

    setup_workbench(sc)

    # Temporary calibrated orthographic camera (the blend's own cameras are hidden).
    camd = bpy.data.cameras.new('V7_CalibratedCam')
    cam = bpy.data.objects.new('V7_CalibratedCam', camd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    camd.type = 'ORTHO'
    camd.sensor_fit = 'HORIZONTAL'
    camd.clip_start = 0.05
    camd.clip_end = 50.0

    scale = args.res_scale
    for view in views:
        cv = cams['views'][view]
        sel = cv['selected']
        if abs(sel.get('k', 0.0)) > 1e-8:
            print('ERROR: view %r is calibrated with distortion k=%r; only orthographic k=0 is supported'
                  % (view, sel.get('k')), flush=True)
            sys.exit(2)
        W = int(round(cv['width'] * scale))
        H = int(round(cv['height'] * scale))
        sc.render.resolution_x = W
        sc.render.resolution_y = H
        s = sel['scale'] * scale
        cx = sel['cx'] * scale
        cy = sel['cy'] * scale
        R = rotmat(sel['yaw'], sel['pitch'], sel['roll'])
        r, down, fwd = R[0], R[1], R[2]
        T = np.array(sel.get('target', cams['target']), dtype=float)
        # principal-point offset folded into the camera position; ortho width = W / s pixels
        Tp = T - ((cx - W / 2.0) / s) * r - ((cy - H / 2.0) / s) * down
        cam.location = Vector(Tp - fwd * 3.0)
        M = np.stack([r, -down, -fwd], axis=1)
        cam.rotation_euler = Matrix(M.tolist()).to_euler()
        camd.ortho_scale = W / s

        # 1) opaque clay pass
        sc.render.film_transparent = False
        sc.render.image_settings.color_mode = 'RGB'
        clay_path = out_dir / ('%s_%s.png' % (args.tag, view))
        sc.render.filepath = str(clay_path)
        bpy.ops.render.render(write_still=True)
        print('RENDERED', clay_path, 'WxH', W, H, 'ortho', round(camd.ortho_scale, 6), flush=True)

        # 2) transparent-film pass: alpha channel = mesh silhouette
        sc.render.film_transparent = True
        sc.render.image_settings.color_mode = 'RGBA'
        alpha_path = out_dir / ('%s_%s_alpha.png' % (args.tag, view))
        sc.render.filepath = str(alpha_path)
        bpy.ops.render.render(write_still=True)
        print('RENDERED_ALPHA', alpha_path, 'WxH', W, H, flush=True)

    sc.render.film_transparent = False
    sc.render.image_settings.color_mode = 'RGB'

    if args.no_sheet:
        print('SHEET skipped (--no-sheet)', flush=True)
        return
    if not build_sheet(out_dir, args.tag, views, args.sheet_python):
        sys.exit(1)
    print('DONE render_v7 tag=%s views=%s out=%s' % (args.tag, ','.join(views), out_dir), flush=True)


if __name__ == '__main__':
    main()
