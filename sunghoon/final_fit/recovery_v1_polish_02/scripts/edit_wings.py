"""Polish-02 geometry edit A: collar lining wings (FLOW head object).
- Laplacian-smooth the lining shells (rounds jagged rims / removes crinkle steps)
- compress exposed tops above Z0 to one common top height
- tuck the exposed top slightly toward the neck axis
Run: blender -b --factory-startup -P edit_wings.py -- <in.blend> <out.blend> [smooth_factor] [iters]
"""
import bpy, bmesh, sys, math, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
inp, out = argv[0], argv[1]
fac = float(argv[2]) if len(argv) > 2 else 0.5
iters = int(argv[3]) if len(argv) > 3 else 2
label = np.load('F:/jhcse/recovery_work/src_head_islands.npz')['lab']
WING_LOWX = [6520, 6985]
WING_HIGHX = [10271, 10918, 13009, 13524, 13726, 13545]
WING = np.array(WING_LOWX + WING_HIGHX)
bpy.ops.wm.open_mainfile(filepath=inp)
ob = bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']; me = ob.data
assert len(me.polygons) == len(label), 'topology mismatch'
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
pm = np.isin(label, WING)
fsel = [bm.faces[i] for i in np.where(pm)[0]]
lowx_poly = np.isin(label, WING_LOWX)
lowx_v = {}; highx_v = {}; all_v = {}
for i in np.where(pm)[0]:
    for v in fsel[i if False else 0].verts: pass
for k, i in enumerate(np.where(pm)[0]):
    for v in fsel[k].verts:
        (lowx_v if lowx_poly[i] else highx_v)[v.index] = v
        all_v[v.index] = v
print('WING edit: faces', len(fsel), 'verts', len(all_v))
def stats(vd, tag):
    zs = [v.co.z for v in vd.values()]; xs = [v.co.x for v in vd.values()]; ys = [v.co.y for v in vd.values()]
    print('  %s verts %d z[%.4f,%.4f] x[%.4f,%.4f] y[%.4f,%.4f]' % (tag, len(vd), min(zs), max(zs), min(xs), max(xs), min(ys), max(ys)))
stats(lowx_v, 'lowx before'); stats(highx_v, 'highx before')
allv = list(all_v.values())
for it in range(iters):
    bmesh.ops.smooth_vert(bm, verts=allv, factor=fac, use_axis_x=True, use_axis_y=True, use_axis_z=True)
stats(lowx_v, 'lowx smoothed'); stats(highx_v, 'highx smoothed')
Z0 = 1.400; ZTOP = 1.4115
def compress(vd):
    zmax = max(v.co.z for v in vd.values())
    k = (ZTOP - Z0) / max(zmax - Z0, 1e-6)
    for v in vd.values():
        co = v.co
        if co.z > Z0:
            t = (co.z - Z0) / (zmax - Z0)
            co.z = Z0 + (co.z - Z0) * k
            dx = co.x - 0.045; dy = co.y
            r = math.hypot(dx, dy)
            if r > 1e-6:
                pull = 0.0018 * t
                co.x -= dx / r * pull; co.y -= dy / r * pull
    return round(zmax, 4), round(k, 3)
print('compress lowx', compress(lowx_v)); print('compress highx', compress(highx_v))
stats(lowx_v, 'lowx after'); stats(highx_v, 'highx after')
bm.normal_update(); bm.to_mesh(me); bm.free(); me.update()
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('WINGS_EDIT_SAVED', out)
