import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=r'F:\jhcse\recovery_work\blends\recovery_v1i.blend')
ob = bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']
dg = bpy.context.evaluated_depsgraph_get()
bvh = BVHTree.FromObject(ob, dg)
S = 0.24; R = 1200
def cast(px, py, view='right'):
    if view == 'right':
        y = -((px + 0.5) - R / 2) * S / R; z = 1.47 + (R / 2 - (py + 0.5)) * S / R
        o = Vector((-2.0, y, z)); d = Vector((1, 0, 0))
    else:
        y = ((px + 0.5) - R / 2) * S / R; z = 1.47 + (R / 2 - (py + 0.5)) * S / R
        o = Vector((2.0, y, z)); d = Vector((-1, 0, 0))
    loc, nor, idx, dist = bvh.ray_cast(o, d)
    return idx, loc
for view, pts in [('right', [(760, 640), (800, 470), (840, 640), (880, 640), (540, 480), (620, 520)]), ('left', [(270, 520), (430, 560), (520, 640)])]:
    for (px, py) in pts:
        idx, loc = cast(px, py, view)
        if idx is not None:
            print(view, px, py, 'poly', idx, 'hit', [round(v, 4) for v in loc], 'normal', [round(v, 2) for v in ob.data.polygons[idx].normal])
        else:
            print(view, px, py, 'no hit')
