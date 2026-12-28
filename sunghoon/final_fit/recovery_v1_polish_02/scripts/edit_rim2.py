"""Polish-02 geometry edit B: smooth crinkled ear-root rim of the cheek shells (islands 14875 / 2439).
Run: blender -b --factory-startup -P edit_rim.py -- <in.blend> <out.blend> [fac] [iters] [zmin] [ymax]
"""
import bpy, bmesh, sys, math, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
inp, out = argv[0], argv[1]
fac = float(argv[2]) if len(argv) > 2 else 0.5
iters = int(argv[3]) if len(argv) > 3 else 2
zmin = float(argv[4]) if len(argv) > 4 else 1.468
ymax = float(argv[5]) if len(argv) > 5 else 0.008
label = np.load('F:/jhcse/recovery_work/src_head_islands.npz')['lab']
pc = np.load('F:/jhcse/recovery_work/src_head.npz')['pc']
TARGET = [14875, 2439, 15245]
bpy.ops.wm.open_mainfile(filepath=inp)
me = bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD'].data
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
pm = np.isin(label, TARGET)
# select faces in target islands whose center satisfies region criteria (use original coords)
sel_v = {}
for i in np.where(pm)[0]:
    c = pc[i]
    if c[2] > zmin and c[1] < ymax:
        f = bm.faces[i]
        for v in f.verts: sel_v[v.index] = v
print('RIM edit selected verts', len(sel_v), 'of islands', TARGET, 'zmin', zmin, 'ymax', ymax)
vs = list(sel_v.values())
zs0 = [v.co.z for v in vs]
for it in range(iters):
    bmesh.ops.smooth_vert(bm, verts=vs, factor=fac, use_axis_x=True, use_axis_y=True, use_axis_z=True)
zs1 = [v.co.z for v in vs]
disp = [math.sqrt((v.co.x - pc0[0]) ** 2) for v, pc0 in []]
bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('RIM_EDIT_SAVED', out, 'z-before [%.4f,%.4f] z-after [%.4f,%.4f]' % (min(zs0), max(zs0), min(zs1), max(zs1)))
