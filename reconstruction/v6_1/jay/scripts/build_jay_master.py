"""Build Jay v6.1 clean voxel face base (new topology; MPFB guide used only as volume).
Guide cleanup (remove doubles / recalc normals / fill hole / triangulate) is required: raw unbaked guide has a non-manifold eye boundary that corrupted voxel remeshing.
Run: blender -b --factory-startup -P reconstruction/v6_1/jay/scripts/build_jay_master.py
"""
import bpy, bmesh, os, sys, json, math, time
from pathlib import Path
from mathutils import Vector
import numpy as np
HERE = Path(__file__).resolve().parent; V61J = HERE.parent; V61 = V61J.parent; ROOT = V61.parents[1]
V6 = ROOT / 'reconstruction' / 'v6'; WORK = V61J / 'work'; WORK.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / 'reconstruction' / 'shared'))
import head_common as H

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def deform_guide(co):
    out = co.copy(); x, y, z = out[:, 0].copy(), out[:, 1].copy(), out[:, 2].copy(); ax = np.abs(x); sx = np.sign(x)
    front = smoothstep(-0.045, -0.105, y)
    w = np.exp(-((z - 1.365) / 0.026) ** 2) * smoothstep(0.02, 0.055, ax) * (1 - smoothstep(0.085, 0.12, ax)); x += sx * 0.0005 * w
    cheek = np.exp(-((ax - 0.054) / 0.016) ** 2 - ((z - 1.409) / 0.012) ** 2); x += sx * 0.0026 * cheek * smoothstep(-0.03, -0.09, y)
    hollow = np.exp(-((ax - 0.046) / 0.014) ** 2 - ((z - 1.382) / 0.013) ** 2); x -= sx * 0.0030 * hollow * smoothstep(-0.03, -0.09, y)
    jowl = np.exp(-((ax - 0.036) / 0.020) ** 2 - ((z - 1.358) / 0.018) ** 2); x -= sx * 0.0012 * jowl * smoothstep(-0.03, -0.09, y)
    gon = np.exp(-((ax - 0.054) / 0.012) ** 2 - ((z - 1.354) / 0.011) ** 2); x += sx * 0.0016 * gon
    y -= 0.0025 * np.exp(-((x / 0.020) ** 2 + ((z - 1.342) / 0.011) ** 2)) * front
    y += 0.0011 * np.exp(-((x / 0.0035) ** 2 + ((z - 1.341) / 0.008) ** 2)) * front
    y -= 0.0012 * np.exp(-((ax - 0.032) / 0.022) ** 2 - ((z - 1.452) / 0.007) ** 2) * smoothstep(-0.08, -0.12, y)
    y += 0.0012 * np.exp(-((x / 0.0045) ** 2 + ((z - 1.379) / 0.0055) ** 2)) * front
    # flatten the guide's old lip/crease mound so the new lip loop patch owns the mouth volume without double-stacking
    y += 0.0016 * np.exp(-((x / 0.026) ** 2 + ((z - 1.3665) / 0.0105) ** 2)) * front
    out[:, 0], out[:, 1], out[:, 2] = x, y, z
    return out

def main():
    t0 = time.time()
    base = np.load(V6 / 'optimization' / 'work' / 'jay_base.npz', allow_pickle=True)
    st = np.load(V6 / 'optimization' / 'work' / 'jay_final_ffd.npz', allow_pickle=True)
    co0 = st['verts'].astype(np.float64); faces0 = [tuple(int(i) for i in f) for f in base['faces']]
    co = deform_guide(co0)
    H.clear_scene_keep_materials(); col = H.get_collection('JAY_v61_Master')
    mat = H._principled('Guide_Mat', '#cf9d84', 0.5, 0.35)
    guide = H.make_mesh_object('GUIDE_volume_v6_ffd_plus_custom', co, faces0, col, smooth=True, mat=mat)
    # clean copy for voxel union: weld, consistent outward normals, fill the neck-bottom hole, triangulate
    gclean = guide.copy(); gclean.data = guide.data.copy(); gclean.name = 'JAY_Guide_Clean'; col.objects.link(gclean)
    bm = bmesh.new(); bm.from_mesh(gclean.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    be = [e for e in bm.edges if e.is_boundary]
    if be: bmesh.ops.holes_fill(bm, edges=be, sides=0)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(gclean.data); bm.free(); gclean.data.update()
    # voxel remesh on clean guide
    bpy.ops.object.select_all(action='DESELECT'); gclean.select_set(True); bpy.context.view_layer.objects.active = gclean
    gclean.data.remesh_voxel_size = 0.0012; gclean.data.remesh_voxel_adaptivity = 0.0; bpy.ops.object.voxel_remesh()
    # keep largest component, remove tiny internal voxel islands
    bm = bmesh.new(); bm.from_mesh(gclean.data); bm.verts.ensure_lookup_table()
    seen = set(); comps = []
    for v in bm.verts:
        if v.index in seen: continue
        stack = [v]; seen.add(v.index); comp = []
        while stack:
            cur = stack.pop(); comp.append(cur)
            for e in cur.link_edges:
                w = e.other_vert(cur)
                if w.index not in seen: seen.add(w.index); stack.append(w)
        comps.append(comp)
    comps.sort(key=len, reverse=True); keep = set(v.index for v in comps[0])
    dead = [v for v in bm.verts if v.index not in keep]
    if dead: bmesh.ops.delete(bm, geom=dead, context='VERTS')
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
    bm.normal_update()
    cen = sum((v.co for v in bm.verts), Vector((0, 0, 0))) / len(bm.verts)
    bad = [f for f in bm.faces if (f.calc_center_median() - cen).dot(f.normal) < 0]
    if bad: bmesh.ops.reverse_faces(bm, faces=bad)
    # clean neck/bust cut below z=1.305 and fill the cut
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0.0, 0.0, 1.268), plane_no=(0.0, 0.0, 1.0), clear_inner=True, clear_outer=False, dist=1e-6)
    bm.normal_update(); bm.to_mesh(gclean.data); bm.free(); gclean.data.update()
    # relax voxel stepping while keeping facial volume
    bpy.context.view_layer.objects.active = gclean
    sm = gclean.modifiers.new('SmoothVoxel', 'SMOOTH'); sm.factor = 0.5; sm.iterations = 12; bpy.ops.object.modifier_apply(modifier=sm.name)
    for pp in gclean.data.polygons: pp.use_smooth = True
    # final uncut skin base = cleaned voxel shell; guide + voxel master hidden
    gclean.name = 'JAY_Face_Skin_Uncut'; gclean.data.name = 'JAY_Face_Skin_Uncut'
    guide.hide_render = True; guide.hide_set(True); guide.name = 'GUIDE_volume_v6_ffd_plus_custom'
    # keep an extra independent dense master copy for reference
    dense = gclean.copy(); dense.data = gclean.data.copy(); dense.name = 'JAY_Master_DenseVoxel'; col.objects.link(dense); dense.hide_render = True; dense.hide_set(True)
    meta = dict(guide_verts=len(co), dense_verts=len(gclean.data.vertices), dense_faces=len(gclean.data.polygons), components_before=len(comps), voxel_size_m=0.00125,
                topology='new voxel-remeshed quad shell (MPFB only initial volume guide); eye/mouth/nostril windows cut later + explicit loop patches',
                elapsed_s=round(time.time() - t0, 1))
    json.dump(meta, open(WORK / 'master_meta.json', 'w'), indent=1); out = WORK / 'jay_face_master.blend'; bpy.ops.wm.save_as_mainfile(filepath=str(out))
    print('SAVED_MASTER', out, meta, flush=True)

if __name__ == '__main__':
    main()

