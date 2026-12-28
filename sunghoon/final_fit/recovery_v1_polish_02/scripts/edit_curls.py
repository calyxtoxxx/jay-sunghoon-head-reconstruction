"""Polish-02 geometry edit C: smooth the crinkled sideburn-curl relief shells (hairband islands) into cleaner curl locks.
Run: blender -b --factory-startup -P edit_curls.py -- <in.blend> <out.blend> [fac] [iters] [shrink_radial_m]
"""
import bpy, bmesh, sys, math, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
inp, out = argv[0], argv[1]
fac = float(argv[2]) if len(argv) > 2 else 0.5
iters = int(argv[3]) if len(argv) > 3 else 2
pull = float(argv[4]) if len(argv) > 4 else 0.0
sel = np.load('F:/jhcse/recovery_work/polish/bake/selection_polish3.npz')
hb = sel['hair_poly'].astype(bool)
bpy.ops.wm.open_mainfile(filepath=inp)
me = bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD'].data
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
vd = {}
for i in np.where(hb)[0]:
    for v in bm.faces[i].verts: vd[v.index] = v
vs = list(vd.values())
print('CURL edit: polys', int(hb.sum()), 'verts', len(vs))
vs0 = {i: v.co.copy() for i, v in vd.items()}
for it in range(iters):
    bmesh.ops.smooth_vert(bm, verts=vs, factor=fac, use_axis_x=True, use_axis_y=True, use_axis_z=True)
# optional radial tuck toward the head axis (reduces protrusion of loose curls)
if abs(pull) > 1e-9:
    for v in vs:
        dx = v.co.x - 0.045; dy = v.co.y; r = math.hypot(dx, dy)
        if r > 1e-6:
            v.co.x -= dx / r * pull; v.co.y -= dy / r * pull
d = [ (v.co - vs0[i]).length for i, v in vd.items() ]
print('CURL displacement mm: mean %.2f max %.2f' % (1000 * float(np.mean(d)), 1000 * float(np.max(d))))
bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('CURLS_EDIT_SAVED', out)
