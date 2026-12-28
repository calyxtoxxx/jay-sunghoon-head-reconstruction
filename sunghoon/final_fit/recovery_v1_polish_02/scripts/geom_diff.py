"""Compare vertex coords of two blend masters for the head object. Run:
blender -b --factory-startup -P geom_diff.py -- <base.blend> <edited.blend> <out.json>"""
import bpy, sys, json, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
def get(p):
    bpy.ops.wm.open_mainfile(filepath=p)
    me = bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD'].data
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    pv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', pv)
    return co, pv
a, ta = get(argv[0]); b, tb = get(argv[1])
d = np.linalg.norm(b - a, axis=1)
moved = d > 1e-7
rep = {'base': argv[0], 'edited': argv[1], 'verts_base': int(len(a)), 'verts_edited': int(len(b)), 'topology_identical': bool(np.array_equal(ta, tb)),
       'moved_verts': int(moved.sum()), 'max_disp_mm': float(d.max() * 1000), 'mean_disp_moved_mm': float(d[moved].mean() * 1000),
       'bbox_before': {'min': a.min(0).tolist(), 'max': a.max(0).tolist()}, 'bbox_after': {'min': b.min(0).tolist(), 'max': b.max(0).tolist()}}
mb = a[moved]; ma = b[moved]
if moved.any():
    rep['moved_bbox_before'] = {'min': mb.min(0).tolist(), 'max': mb.max(0).tolist()}
    rep['moved_bbox_after'] = {'min': ma.min(0).tolist(), 'max': ma.max(0).tolist()}
    rep['moved_z_before_mm'] = [float(mb[:, 2].min() * 1000), float(mb[:, 2].max() * 1000)]
    rep['moved_z_after_mm'] = [float(ma[:, 2].min() * 1000), float(ma[:, 2].max() * 1000)]
    rep['max_up_down_shift_mm'] = float((ma[:, 2] - mb[:, 2]).min() * 1000)
    rep['max_radial_tuck_mm'] = float(max(np.hypot(ma[i, 0] - 0.045, ma[i, 1]) - np.hypot(mb[i, 0] - 0.045, mb[i, 1]) for i in range(len(ma))) * 1000)
json.dump(rep, open(argv[2], 'w'), indent=1)
print('GEOM_DIFF', json.dumps(rep))
