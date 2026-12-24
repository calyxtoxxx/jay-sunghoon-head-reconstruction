"""verify_v71.py - headless verification of v7.1 GUI-saved checkpoints (read-only).
Usage: blender -b --factory-startup -P verify_v7.py -- <base_blend> <out_json> <label=blend> [<label=blend> ...]
Reports per checkpoint: vertex count, moved verts, max/mean displacement, mirror symmetry correlation."""
import bpy, sys, json, numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
argv = sys.argv[sys.argv.index('--') + 1:]
base_path, out_json = argv[0], argv[1]; items = [a.split('=', 1) for a in argv[2:]]
def co(p):
    bpy.ops.wm.open_mainfile(filepath=p); o = bpy.data.objects['JAY_Blockout']
    return np.array([list(o.matrix_world @ v.co) for v in o.data.vertices])
base = co(base_path)
# mirror map on the (symmetric) base
kd = KDTree(len(base)); [kd.insert(Vector(base[i]), i) for i in range(len(base))]; kd.balance()
mirror = np.array([kd.find(Vector((-base[i, 0], base[i, 1], base[i, 2])))[1] for i in range(len(base))])
out = {'base': base_path, 'base_verts': int(len(base)), 'checkpoints': {}}
for label, path in items:
    c = co(path); d = np.linalg.norm(c - base, axis=1) * 1000.0
    m = d > 0.05
    # mirror symmetry relative to base displacement
    left = base[:, 0] < -0.005
    dl = d[left]; dr = d[mirror[left]]
    corr = float(np.corrcoef(dl, dr)[0, 1]) if left.any() else None
    asym = float(np.median(np.abs(dl - dr)))
    out['checkpoints'][label] = {'blend': path.replace('\\\\', '/'), 'verts': int(len(c)), 'bounds_min': np.round(c.min(0), 4).tolist(), 'bounds_max': np.round(c.max(0), 4).tolist(),
                                 'moved_verts_gt_0.05mm': int(m.sum()), 'frac_moved': round(float(m.mean()), 4), 'max_disp_mm': round(float(d.max()), 2), 'mean_disp_all_mm': round(float(d.mean()), 3),
                                 'x_symmetry_corr_of_displacement': round(corr, 4) if corr is not None else None, 'median_LR_displacement_diff_mm': round(asym, 3),
                                 'bounds_delta_mm': np.round((c.max(0) - base.max(0)) * 1000, 1).tolist() + np.round((c.min(0) - base.min(0)) * 1000, 1).tolist()}
    print('VERIFY', label, json.dumps(out['checkpoints'][label]))
json.dump(out, open(out_json, 'w'), indent=1); print('WROTE', out_json)
