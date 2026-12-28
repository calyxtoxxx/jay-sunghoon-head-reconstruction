"""Tight ear-silhouette raycast -> ear islands (source polygon indexing). Run:
blender -b --factory-startup -P probe_ear_tight.py -- <blend> <out.npz>"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
blend, outp = argv[0], argv[1]
bpy.ops.wm.open_mainfile(filepath=blend)
ob = bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']
dg = bpy.context.evaluated_depsgraph_get(); bvh = BVHTree.FromObject(ob, dg)
N = 420; S = 0.10; tz = 1.493
hits = {}
for az in (90.0, 270.0, 80.0, 100.0, 260.0, 280.0):
    a = math.radians(az); cd = Vector((math.sin(a), -math.cos(a), 0.0)); right = Vector((math.cos(a), math.sin(a), 0.0)); up = Vector((0, 0, 1))
    tgt = Vector((0.045, 0.0, tz)); origin = tgt + cd * 3.0
    for j in range(N):
        v = (0.5 - (j + 0.5) / N) * S
        for i in range(N):
            u = ((i + 0.5) / N - 0.5) * S
            p = origin + right * u + up * v
            loc, nor, idx, dist = bvh.ray_cast(p, -cd)
            if idx is None: continue
            if abs(loc.y - 0.002) <= 0.022 and 1.466 <= loc.z <= 1.520 and abs(loc.x - 0.045) >= 0.058:
                hits.setdefault(idx, 0); hits[idx] += 1
idx = np.array(sorted(hits.keys()), dtype=np.int64)
np.savez(outp, poly=idx, nhits=np.array([hits[i] for i in idx]))
print('tight ear hit polys', len(idx))
