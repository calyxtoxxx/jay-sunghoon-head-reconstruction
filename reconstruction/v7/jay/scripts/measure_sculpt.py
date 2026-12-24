"""measure_sculpt.py - objective proportion check of a saved sculpt blend vs reference targets.
Usage: blender -b --factory-startup -P measure_sculpt.py -- <blend> [--label name]
Prints front half-widths (cheek/jaw/temple), centre-line profile (front/back Y), bounds and leaves.
Read-only.  Reference targets were measured by hand on references/views/jay/*.png using the
calibrated camera scale (front 2682.9 px/m, side 2644.2 px/m)."""
import bpy, sys, numpy as np, json
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
blend = argv[0]; label = argv[argv.index('--label') + 1] if '--label' in argv else blend.split('/')[-1]
bpy.ops.wm.open_mainfile(filepath=blend)
o = bpy.data.objects.get('JAY_Blockout') or [x for x in bpy.data.objects if x.type == 'MESH'][0]
co = np.array([list(o.matrix_world @ v.co) for v in o.data.vertices])
# reference eye is measured at Z=1.441 and chin bottom Z=1.336 in this coordinate frame
ZS = [1.34, 1.35, 1.36, 1.37, 1.38, 1.39, 1.40, 1.41, 1.42, 1.43, 1.44, 1.45, 1.46, 1.47, 1.48, 1.49, 1.50, 1.51, 1.52]
REF_HW = {1.34: 26, 1.35: 40, 1.36: 47, 1.37: 54, 1.38: 58, 1.39: 62, 1.40: 64, 1.41: 66, 1.42: 70, 1.43: 69, 1.44: 68}
REF_FRONT = {1.36: -132, 1.37: -133, 1.38: -134, 1.39: -140, 1.40: -150, 1.43: -138, 1.45: -141, 1.47: -139, 1.49: -136}
print('MEASURE', label, 'verts', len(co), 'bounds', np.round(co.min(0) * 1000, 1).tolist(), np.round(co.max(0) * 1000, 1).tolist())
print('Z_mm | face_halfwidth | ref_hw | diff | centre_front_Y | ref_front_Y | diff | centre_back_Y')
rows = []
for z in ZS:
    m = np.abs(co[:, 2] - z) < 0.002
    face = m & (np.abs(co[:, 0]) < 0.083) & (co[:, 1] < -0.060)   # front cheek plane only (excludes ear root / side plane)
    c = m & (np.abs(co[:, 0]) < 0.008)
    hw = float(np.abs(co[face, 0]).max() * 1000) if face.any() else float('nan')
    fy = float(co[c, 1].min() * 1000) if c.any() else float('nan')
    by = float(co[c, 1].max() * 1000) if c.any() else float('nan')
    rhw = REF_HW.get(z); rfr = REF_FRONT.get(z)
    print('%.2f | %6.1f | %s | %s | %7.1f | %s | %s | %6.1f' % (z, hw, ('%5.1f' % rhw) if rhw else '  -  ', ('%+5.1f' % (hw - rhw)) if rhw else '  -  ',
          fy, ('%6.1f' % rfr) if rfr else '  -   ', ('%+5.1f' % (fy - rfr)) if rfr else '  -  ', by))
# eye-line face width (front) at Z=1.44 exactly, chin lowest z on centreline, widest cheek point
m = np.abs(co[:, 2] - 1.44) < 0.0015; face = m & (np.abs(co[:, 0]) < 0.083) & (co[:, 1] < -0.060)
print('EYELINE_Z1.44 face_halfwidth_mm', round(float(np.abs(co[face, 0]).max() * 1000), 1))
cl = co[np.abs(co[:, 0]) < 0.01]
print('CENTRELINE z_min_mm', round(float(cl[:, 2].min() * 1000), 1), 'z_max_mm', round(float(cl[:, 2].max() * 1000), 1))
# widest point of the lower face (Z 1.33..1.45)
mm = (co[:, 2] > 1.33) & (co[:, 2] < 1.45) & (np.abs(co[:, 0]) < 0.083) & (co[:, 1] < -0.060)
i = np.argmax(np.abs(co[mm, 0]))
print('LOWERFACE_widest_mm', round(float(abs(co[mm, 0][i]) * 2000), 1), 'at Z', round(float(co[mm, 2][i]), 4))
