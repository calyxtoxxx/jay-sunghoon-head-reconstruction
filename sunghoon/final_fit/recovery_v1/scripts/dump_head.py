"""Dump head mesh geometry/UV/atlas-colors to npz for analysis.
Run: blender -b --factory-startup -P dump_head.py -- <blend> <objname> <out.npz> [atlas_png]
"""
import bpy, sys, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
blend, objname, out = argv[0], argv[1], argv[2]
bpy.ops.wm.open_mainfile(filepath=blend)
ob = bpy.data.objects[objname]; me = ob.data
n_v = len(me.vertices); n_p = len(me.polygons); n_l = len(me.loops)
M = np.array(ob.matrix_world)
co = np.empty(n_v * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
co_w = co @ M[:3, :3].T + M[:3, 3]
pv = np.empty(n_l, np.int32); me.loops.foreach_get('vertex_index', pv)
ls = np.empty(n_p, np.int32); me.polygons.foreach_get('loop_start', ls)
lt = np.empty(n_p, np.int32); me.polygons.foreach_get('loop_total', lt)
pn = np.empty(n_p * 3, np.float32); me.polygons.foreach_get('normal', pn); pn = pn.reshape(-1, 3)
pc = np.empty(n_p * 3, np.float32); me.polygons.foreach_get('center', pc); pc = pc.reshape(-1, 3)
uvs = {}
for uvl in me.uv_layers:
    a = np.empty(n_l * 2, np.float32); uvl.data.foreach_get('uv', a); uvs[uvl.name] = a.reshape(-1, 2)
np.savez_compressed(out, co=co_w, pv=pv, ls=ls, lt=lt, pn=pn, pc=pc, **{'uv_' + k: v for k, v in uvs.items()})
print('DUMPED', out, n_v, n_p, n_l, list(uvs.keys()))
print('BBOX', co_w.min(0), co_w.max(0))
