"""Mask overlay diagnostic: render visible polygons colored by a boolean mask (mask=magenta) over clay-like gray. Run:
blender -b --factory-startup -P diag_mask_map.py -- <blend> <mask.npy> <outdir> <prefix>
"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
blend, maskf, outdir, prefix = argv[0], argv[1], argv[2], argv[3]
os.makedirs(outdir, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=blend)
ob = bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']
dg = bpy.context.evaluated_depsgraph_get(); bvh = BVHTree.FromObject(ob, dg)
mask = np.load(maskf)
N = 640
def render_view(name, az, tz=1.50, ty=0.0, S=0.22):
    a = math.radians(az); cd = Vector((math.sin(a), -math.cos(a), 0.0)); right = Vector((math.cos(a), math.sin(a), 0.0)); up = Vector((0, 0, 1))
    tgt = Vector((0.045, ty, tz)); origin = tgt + cd * 3.0
    img = np.ones((N, N, 3), np.float32) * 0.16
    for j in range(N):
        v = (0.5 - (j + 0.5) / N) * S
        for i in range(N):
            u = ((i + 0.5) / N - 0.5) * S
            p = origin + right * u + up * v
            loc, nor, idx, dist = bvh.ray_cast(p, -cd)
            if idx is None: continue
            if mask[idx]: img[j, i] = (0.95, 0.1, 0.85)
            else:
                shade = 0.55 + 0.45 * max(0.0, nor.dot(-cd)) ; img[j, i] = (shade * 0.75, shade * 0.75, shade * 0.8)
    im = bpy.data.images.new('dm_' + name, N, N, alpha=False)
    rgba = np.ones((N, N, 4), np.float32); rgba[..., :3] = img[::-1]
    im.pixels.foreach_set(rgba.ravel()); im.filepath_raw = os.path.join(outdir, f'{prefix}_{name}.png'); im.file_format = 'PNG'; im.save()
    print('diag', name)
for nm, az in (('left', 90), ('right', 270), ('l34', 50), ('r34', 310), ('l60', 60), ('r60', 300)):
    render_view(nm, az)
print('DIAG_DONE')
