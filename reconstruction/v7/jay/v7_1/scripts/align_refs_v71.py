"""align_refs_v71.py - prepare the v7.1 working copy from the approved v1 blend (AUTOMATED SETUP ONLY).

1. Copies jay_head_blockout_v1.blend -> v7_1/work/jay_v7_1_work.blend (v1 file untouched).
2. Fixes the viewport reference EMPTY SCALE bug found in v6/v7:
   Blender sizes an image empty by its LARGER image dimension, so the portrait side reference
   (735x780) was displayed 735/780 = 0.942x too small relative to the calibrated camera frame,
   and the side-view reference overlay / pixel mapping was 5.8% off.  Empty display size is now
   set so that the displayed image WIDTH always equals the calibrated orthographic frame width.
3. Removes the camera background copies (not used), keeps aligned image empties, calibrated
   cameras and the sculpt untouched.  No vertex is moved here."""
import bpy, json, sys
from pathlib import Path
from mathutils import Matrix, Vector
import numpy as np
def find_root(p):
    p = Path(p).resolve()
    for q in [p] + list(p.parents):
        if (q / 'references' / 'views' / 'jay').exists(): return q
    raise RuntimeError('repo root not found')
HERE = Path(__file__).resolve().parent; JAY = HERE.parent; ROOT = find_root(HERE)
SRC = ROOT / 'reconstruction/v7/jay/jay_head_blockout_v1.blend'
WORK = JAY / 'work' / 'jay_v7_1_work.blend'
bpy.ops.wm.open_mainfile(filepath=str(SRC))
cams = json.load(open(ROOT / 'reconstruction/v6/camera_calibration/cameras_jay.json'))
for view in ('front', 'threequarter', 'side', 'back'):
    cv = cams['views'][view]; W, H = cv['width'], cv['height']; ortho_w = W / cv['selected']['scale']
    e = bpy.data.objects['REF_jay_' + view]
    img = e.data
    aspect = img.size[0] / img.size[1]
    # empty display size = larger displayed dimension; we need displayed WIDTH == ortho_w
    e.empty_display_size = ortho_w if aspect >= 1.0 else ortho_w / aspect
    e['ref_px'] = [W, H]; e['calibrated_ortho_width_m'] = ortho_w
    e['display_note'] = 'display_size set so displayed image width == calibrated ortho width (portrait fix v7.1)'
    cam = bpy.data.objects['CAM_jay_' + view]
    cam.data.show_background_images = False
    print('ALIGN', view, 'W,H', W, H, 'ortho_w', round(ortho_w, 5), 'img aspect', round(aspect, 4), 'display_size', round(e.empty_display_size, 5))
sc = bpy.context.scene
sc['v71_work'] = 'v7.1 refinement working copy of jay_head_blockout_v1.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(WORK))
print('SAVED', WORK)
