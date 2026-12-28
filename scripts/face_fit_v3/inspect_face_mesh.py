"""Inspect the untouched source checkpoint and measure the existing Flow head landmarks.

Run: blender -b --factory-startup -P scripts/face_fit_v3/inspect_face_mesh.py [-- config.json]
Outputs: work_fix/face_fit_v3/head_mesh_report.json
"""
import bpy, sys, os, json, hashlib, time
import numpy as np

def find_root():
    env = os.environ.get('FACE_FIT_ROOT')
    if env and os.path.isdir(env): return env
    here = os.path.dirname(os.path.abspath(__file__))
    cand = os.path.abspath(os.path.join(here, '..', '..'))
    if os.path.exists(os.path.join(cand, 'Sunghoon_HANDS_ON_FINAL.blend')): return cand
    cand = os.path.abspath(os.path.join(here, '..', '..', '..'))
    if os.path.exists(os.path.join(cand, 'Sunghoon_HANDS_ON_FINAL.blend')): return cand
    raise RuntimeError('cannot locate project root; set FACE_FIT_ROOT')

ROOT = find_root()
argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
CFG_PATH = argv[0] if argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.json')
CFG = json.load(open(CFG_PATH, encoding='utf-8'))
WORK = os.path.join(ROOT, CFG['work_dir']); os.makedirs(WORK, exist_ok=True)

def sha256(a): return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def mesh_arrays(o):
    m = o.data
    co = np.empty(len(m.vertices)*3, dtype=np.float32); m.vertices.foreach_get('co', co); co = co.reshape(-1,3)
    lv = np.empty(len(m.loops), dtype=np.int32); m.loops.foreach_get('vertex_index', lv)
    lt = np.empty(len(m.polygons), dtype=np.int32); m.polygons.foreach_get('loop_total', lt)
    return co, lv, lt
def topo_hash(o):
    co, lv, lt = mesh_arrays(o)
    return sha256(lv), sha256(lt), len(co), len(o.data.polygons), len(lv)

src = os.path.join(ROOT, CFG['source_blend'])
bpy.ops.wm.open_mainfile(filepath=src)
report = {'source': src, 'source_sha256': hashlib.sha256(open(src,'rb').read()).hexdigest(), 'source_bytes': os.path.getsize(src), 'objects': {}, 'materials': {}, 'images': []}
for o in bpy.context.scene.objects:
    d = {'type': o.type}
    if o.type == 'MESH':
        co, lv, lt = mesh_arrays(o)
        lv_h, lt_h, nv, npoly, nl = topo_hash(o)
        d.update(verts=nv, polys=npoly, loops=nl, vertex_sha256=sha256(co), loop_vertex_sha256=lv_h, loop_total_sha256=lt_h,
                 materials=[s.material.name if s.material else None for s in o.material_slots],
                 uv_layers=[u.name for u in o.data.uv_layers], bounds_min=[float(v) for v in co.min(0)], bounds_max=[float(v) for v in co.max(0)])
    report['objects'][o.name] = d
for m in bpy.data.materials:
    if m.use_nodes:
        report['materials'][m.name] = {'nodes': [(n.name, n.bl_idname, getattr(n, 'image', None).name if getattr(n, 'image', None) else None) for n in m.node_tree.nodes],
                                       'links': [(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name) for l in m.node_tree.links]}
for im in bpy.data.images:
    if im.name in ('Render Result', 'Viewer Node'): continue
    report['images'].append({'name': im.name, 'size': list(im.size), 'packed': bool(im.packed_file), 'filepath': im.filepath})

head = bpy.data.objects[CFG['objects']['head']]
co, lv, lt = mesh_arrays(head)
co = co.astype(np.float64)
# --- measured landmarks on the actual mesh (same measurements as the documented 2026-12-28 fit) ---
m_nose = (co[:,0] > 0.015) & (co[:,0] < 0.075) & (co[:,2] > 1.44) & (co[:,2] < 1.52) & (co[:,1] < 0.0)
i = np.where(m_nose)[0][np.argmin(co[m_nose,1])]
m_mouth = (co[:,0] > 0.025) & (co[:,0] < 0.065) & (co[:,2] > 1.42) & (co[:,2] < 1.46) & (co[:,1] < -0.09)
j = np.where(m_mouth)[0][np.argmin(co[m_mouth,1])]
m_chin = (co[:,0] > 0.03) & (co[:,0] < 0.056) & (co[:,2] < 1.43) & (co[:,1] < -0.05)
chin_z = float(co[m_chin,2].min()) if m_chin.any() else None
# eyelid arc extents at eye height (used for the eye centre / corner anchors)
eye_band = (co[:,2] > 1.500) & (co[:,2] < 1.515) & (co[:,1] < -0.088) & (co[:,1] > -0.105)
le = eye_band & (co[:,0] > -0.02) & (co[:,0] < 0.035)
ri = eye_band & (co[:,0] > 0.055) & (co[:,0] < 0.108)
meas = {
    'nose_tip': {'x': float(co[i,0]), 'y': float(co[i,1]), 'z': float(co[i,2])},
    'mouth_bump': {'x': float(co[j,0]), 'y': float(co[j,1]), 'z': float(co[j,2])},
    'chin_lower_silhouette_z': chin_z,
    'left_eye_arc_extent_x': [float(co[le,0].min()), float(co[le,0].max())] if le.any() else None,
    'right_eye_arc_extent_x': [float(co[ri,0].min()), float(co[ri,0].max())] if ri.any() else None,
    'head_bounds': {'min': [float(v) for v in co.min(0)], 'max': [float(v) for v in co.max(0)]},
    'config_head_landmarks': CFG['head_landmarks'],
}
report['measured_landmarks'] = meas
report['head_object'] = CFG['objects']['head']
json.dump(report, open(os.path.join(WORK, 'head_mesh_report.json'), 'w'), indent=1)
print('INSPECT_DONE', json.dumps({'objects': list(report['objects']), 'nose_tip': meas['nose_tip'], 'mouth_bump': meas['mouth_bump'], 'chin_z': chin_z, 'head_verts': report['objects'][CFG['objects']['head']]['verts']}))
