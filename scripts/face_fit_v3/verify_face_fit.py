"""Automated verification of the V3 face fit.
Run: blender -b --factory-startup -P scripts/face_fit_v3/verify_face_fit.py [-- config.json]
Output: work_fix/face_fit_v3/verification_face_fit_v3.json
"""
import bpy, sys, os, json, hashlib, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def find_root():
    env = os.environ.get('FACE_FIT_ROOT')
    if env and os.path.isdir(env): return env
    here = os.path.dirname(os.path.abspath(__file__))
    for up in ('..', os.path.join('..', '..'), os.path.join('..', '..', '..')):
        cand = os.path.abspath(os.path.join(here, up))
        if os.path.exists(os.path.join(cand, 'Sunghoon_HANDS_ON_FINAL.blend')): return cand
    raise RuntimeError('cannot locate project root; set FACE_FIT_ROOT')
ROOT = find_root(); HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
CFG = json.load(open(argv[0] if argv else os.path.join(HERE, 'config.json'), encoding='utf-8'))
WORK = os.path.join(ROOT, CFG['work_dir'])
src_blend = os.path.join(ROOT, CFG['source_blend']); fin_blend = os.path.join(ROOT, 'Sunghoon_FACE_FIT_V3_FINAL.blend'); glb = os.path.join(ROOT, 'Sunghoon_FACE_FIT_V3_FINAL.glb')

def sha(a): return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def object_digests(o):
    m = o.data
    co = np.empty(len(m.vertices)*3, np.float32); m.vertices.foreach_get('co', co)
    lv = np.empty(len(m.loops), np.int32); m.loops.foreach_get('vertex_index', lv)
    lt = np.empty(len(m.polygons), np.int32); m.polygons.foreach_get('loop_total', lt)
    mi = np.empty(len(m.polygons), np.int32); m.polygons.foreach_get('material_index', mi)
    return {'verts': len(m.vertices), 'polys': len(m.polygons), 'loops': len(m.loops),
            'vertex_sha256': sha(co), 'polygon_topology_sha256': sha(np.concatenate([lv, lt])),
            'materials': [s.material.name if s.material else None for s in o.material_slots],
            'uv_layers': [u.name for u in m.uv_layers],
            'material_index_counts': {str(int(k)): int((mi == k).sum()) for k in set(mi.tolist())}}
def inspect_blend(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    d = {'path': path, 'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest(), 'bytes': os.path.getsize(path), 'reopened': True, 'objects': {}}
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            d['objects'][o.name] = object_digests(o)
    head = bpy.data.objects[CFG['objects']['head']]; me = head.data
    attr = me.attributes.get('fit_region')
    if attr is not None:
        rr = np.empty(len(me.polygons), np.int32); attr.data.foreach_get('value', rr)
        d['fit_region_counts'] = {str(int(k)): int((rr == k).sum()) for k in set(rr.tolist())}
    d['packed_images'] = [{'name': im.name, 'size': list(im.size), 'packed': bool(im.packed_file)} for im in bpy.data.images if im.name not in ('Render Result', 'Viewer Node')]
    return d

report = {'source': inspect_blend(src_blend), 'final': inspect_blend(fin_blend)}
S = report['source']['objects']; F = report['final']['objects']
report['preservation'] = {
    'head_geometry_unchanged': S[CFG['objects']['head']]['vertex_sha256'] == F[CFG['objects']['head']]['vertex_sha256'],
    'head_topology_unchanged': S[CFG['objects']['head']]['polygon_topology_sha256'] == F[CFG['objects']['head']]['polygon_topology_sha256'],
    'body_unchanged': S[CFG['objects']['body']] == F[CFG['objects']['body']],
    'neck_unchanged': S[CFG['objects']['neck']] == F[CFG['objects']['neck']],
    'head_not_deleted': CFG['objects']['head'] in F, 'head_vert_count': F[CFG['objects']['head']]['verts'],
    'replacement_head_present': any(k != CFG['objects']['head'] and 'HEAD' in k.upper() and 'BODY' not in k.upper() for k in F),
}
report['source_material_slots'] = S[CFG['objects']['head']]['materials']; report['final_material_slots'] = F[CFG['objects']['head']]['materials']
report['source_uv_layers'] = S[CFG['objects']['head']]['uv_layers']; report['final_uv_layers'] = F[CFG['objects']['head']]['uv_layers']
# projection counts from the visibility report (primary strict + oblique gap fill)
vis = json.load(open(os.path.join(WORK, 'visibility_report.json')))
report['projection_counts'] = {
    'front_primary': vis['front']['selected'], 'left_primary': vis['left']['selected'], 'right_primary': vis['right']['selected'],
    'oblique_gap_fill': vis.get('oblique_gap_fill', {}).get('total', 0),
    'assigned_total': vis.get('assigned_total', {}),
    'hidden_polygons_incorrectly_selected_primary': vis['hidden_polygons_incorrectly_selected'],
    'hidden_polygons_incorrectly_selected_gap_fill': vis.get('oblique_gap_fill', {}).get('hidden_incorrectly_selected', 0),
    'fit_region_counts_final': report['final'].get('fit_region_counts'),
}

# ---- independent hidden-selection recheck on the final mesh (primary strict selections) ----
bpy.ops.wm.open_mainfile(filepath=fin_blend)
scene = bpy.context.scene; head = bpy.data.objects[CFG['objects']['head']]; me = head.data
deps = bpy.context.evaluated_depsgraph_get(); bvh = BVHTree.FromObject(head, deps)
co = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
cen = np.empty(len(me.polygons)*3, np.float32); me.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3).astype(np.float64)
M = np.array(head.matrix_world, np.float64); cen_w = cen @ M[:3, :3].T + M[:3, 3]

def make_cam(name, loc, target, ortho_scale, rx, ry):
    cd = bpy.data.cameras.new(name); cd.type = 'ORTHO'; cd.ortho_scale = ortho_scale; cd.clip_start = 0.01; cd.clip_end = 50
    ob = bpy.data.objects.new(name, cd); scene.collection.objects.link(ob); ob.location = Vector(loc); ob.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return ob
FC = CFG['front_camera']; cam_front = make_cam('V_CAM_FRONT', FC['location'], FC['target'], FC['ortho_scale'], FC['res_x'], FC['res_y'])
side_cams = {}
for side in ('left', 'right'):
    c = CFG['side_cameras'][side]; s = c['px_per_m']
    yc = (c['res_x']/2.0 - c['px_anchor'])/(c['px_dir']*s) + c['world_anchor_y']; zc = c['world_anchor_z'] - (c['res_y']/2.0 - c['py_anchor'])/s
    side_cams[side] = make_cam('V_CAM_' + side.upper(), (c['location_x'], yc, zc), (c['x_target'], yc, zc), c['res_y']/s, c['res_x'], c['res_y'])
bpy.context.view_layer.update()
def count_not_self(cam, polys, rx, ry):
    R = cam.matrix_world.to_3x3(); loc = np.array(cam.matrix_world.translation, np.float64)
    right = np.array(R @ Vector((1, 0, 0)), np.float64); up = np.array(R @ Vector((0, 1, 0)), np.float64); fwd = np.array(R @ Vector((0, 0, -1)), np.float64)
    osc = cam.data.ortho_scale; sx = osc if rx >= ry else osc*rx/ry; sy = osc if ry >= rx else osc*ry/rx
    M = np.array(cam.matrix_world.inverted(), np.float64); P = np.c_[cen_w[polys], np.ones(len(polys))] @ M.T
    u = 0.5 + P[:, 0]/sx; v = 0.5 + P[:, 1]/sy; bad = 0
    for k, i in enumerate(polys):
        o = loc + right*((u[k]-0.5)*sx) + up*((v[k]-0.5)*sy)
        hit = bvh.ray_cast(Vector(o), Vector(fwd), 12.0)
        if hit[2] != int(i): bad += 1
    return int(bad)
recheck = {}
for key in ('front', 'left', 'right'):
    arr = np.load(os.path.join(WORK, f'{key}_primary_polygons.npy')).astype(np.int64)
    if key == 'front': recheck[key] = count_not_self(cam_front, arr, FC['res_x'], FC['res_y'])
    else:
        c = CFG['side_cameras'][key]; recheck[key] = count_not_self(side_cams[key], arr, c['res_x'], c['res_y'])
report['hidden_selection_recheck'] = {**recheck, 'total': int(sum(recheck.values()))}

# ---- GLB fresh-process re-import ----
glb_report = {'path': glb, 'exists': os.path.exists(glb)}
if os.path.exists(glb):
    glb_report['bytes'] = os.path.getsize(glb); glb_report['sha256'] = hashlib.sha256(open(glb, 'rb').read()).hexdigest()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.ops.import_scene.gltf(filepath=glb)
        objs = {o.name: {'type': o.type, 'polys': len(o.data.polygons) if o.type == 'MESH' else None, 'verts': len(o.data.vertices) if o.type == 'MESH' else None,
                         'materials': [s.material.name if s.material else None for s in o.material_slots] if o.type == 'MESH' else None} for o in bpy.context.scene.objects}
        glb_report.update({'imported': True, 'objects': objs, 'total_head_polys': sum(v['polys'] for k, v in objs.items() if 'FACE_FLOW' in k and v['type'] == 'MESH'),
                           'materials': sorted([m.name for m in bpy.data.materials]), 'images': [{'name': im.name, 'size': list(im.size)} for im in bpy.data.images if im.name not in ('Render Result', 'Viewer Node')]})
    except Exception as e:
        glb_report.update({'imported': False, 'error': str(e)})
report['glb_reimport'] = glb_report
report['requirements'] = {
    'no_body_neck_changes': report['preservation']['body_unchanged'] and report['preservation']['neck_unchanged'],
    'no_head_deleted': report['preservation']['head_not_deleted'], 'no_replacement_head': not report['preservation']['replacement_head_present'],
    'no_hidden_selected': report['hidden_selection_recheck']['total'] == 0,
    'face_material_only_on_selected_polys': report['final']['objects'][CFG['objects']['head']]['material_index_counts'].get('1', 0) == sum(v for k, v in report['final'].get('fit_region_counts', {}).items() if k != '0'),
    'master_reopened': report['final']['reopened'] and report['source']['reopened'],
    'glb_reimported': glb_report.get('imported', False),
}
json.dump(report, open(os.path.join(WORK, 'verification_face_fit_v3.json'), 'w'), indent=1)
print('VERIFY_V3_DONE', json.dumps({'preservation': report['preservation'], 'projection_counts': report['projection_counts'], 'hidden_recheck': report['hidden_selection_recheck'], 'requirements': report['requirements']}))
