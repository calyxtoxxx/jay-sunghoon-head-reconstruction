"""profile_metrics.py - read-only proportion diagnostics for the v7.1 sculpt (headless Blender).

Usage: blender -b --factory-startup -P profile_metrics.py -- <blend> [--label name] [--json out.json]
Prints, using the calibrated camera projections:
  * SIDE: front-most centre-line surface u (reference px) at reference rows v, vs hand-measured
    reference profile targets (original side reference), with delta in px and mm.
  * FRONT: face half-width (front-plane filter |X|<0.083, Y<-0.060 -> excludes ears) vs hand-measured
    reference skin half-widths at Z levels.
  * THREE-QUARTER: projected silhouette extents of selected world landmarks for reference.
Targets are hand measurements on the original references with the calibrated pixel scales
(front 2682.9 px/m; side 2644.2 px/m) -> roughly +/-2 mm reading accuracy.
"""
import bpy, sys, json, math, numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent
def find_root(p):
    p = Path(p).resolve()
    for q in [p] + list(p.parents):
        if (q / 'references' / 'views' / 'jay').exists(): return q
    raise RuntimeError('root')
ROOT = find_root(HERE)
cams = json.load(open(ROOT / 'reconstruction/v6/camera_calibration/cameras_jay.json'))
D2R = math.pi / 180.0
def rotmat(yaw, pitch, roll):
    th, ph, rh = yaw * D2R, pitch * D2R, roll * D2R
    r = np.array([math.cos(th), -math.sin(th), 0.0]); up = np.array([0, 0, 1.0]); d = np.array([math.sin(th), math.cos(th), 0.0])
    Rb = np.stack([r, -up, d], axis=0); Rp = np.array([[1, 0, 0], [0, math.cos(ph), math.sin(ph)], [0, -math.sin(ph), math.cos(ph)]]); Rr = np.array([[math.cos(rh), -math.sin(rh), 0], [math.sin(rh), math.cos(rh), 0], [0, 0, 1]])
    return Rr @ Rp @ Rb
def proj(view, P):
    cv = cams['views'][view]; s = cv['selected']; R = rotmat(s['yaw'], s['pitch'], s['roll']); T = np.array(s.get('target', cams['target'])); P = np.atleast_2d(np.asarray(P, float)); Xc = (R @ (P - T).T).T
    return np.stack([s['cx'] + s['scale'] * Xc[:, 0], s['cy'] + s['scale'] * Xc[:, 1]], axis=1)
SIDE_TARGETS = [(245, 568, 'forehead_top*'), (270, 570, 'forehead_up*'), (291, 575, 'forehead_mid*'), (320, 578, 'brow_top*'), (345, 574, 'glabella'), (380, 573, 'brow_in'),
                (410, 570, 'nasion'), (430, 580, 'bridge_up'), (455, 592, 'bridge'), (475, 600, 'tip_up'), (497, 613, 'nose_tip'), (505, 600, 'tip_under'),
                (516, 560, 'subnasale'), (530, 556, 'philtrum'), (545, 555, 'upper_lip_top'), (558, 554, 'upper_lip'), (575, 557, 'mouth'), (590, 551, 'lower_lip'),
                (605, 547, 'lip_under'), (614, 541, 'mentolabial'), (628, 543, 'chin'), (640, 544, 'chin_low')]
REF_HW = {1.34: 26, 1.35: 40, 1.36: 47, 1.37: 54, 1.38: 58, 1.39: 62, 1.40: 64, 1.41: 66, 1.42: 70, 1.43: 69}
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
blend = argv[0]; label = argv[argv.index('--label') + 1] if '--label' in argv else Path(blend).stem
out_json = argv[argv.index('--json') + 1] if '--json' in argv else None
bpy.ops.wm.open_mainfile(filepath=blend)
o = bpy.data.objects['JAY_Blockout']; co = np.array([list(o.matrix_world @ v.co) for v in o.data.vertices])
res = {'label': label, 'blend': blend.replace('\\', '/'), 'side': {}, 'front': {}}
cl = co[np.abs(co[:, 0]) < 0.012]; uv = proj('side', cl)
mm_per_px_side = 1000.0 / cams['views']['side']['selected']['scale']
print('SIDE_PROFILE', label, 'vert_scale_mm_per_px=%.3f' % mm_per_px_side)
for v, t, name in SIDE_TARGETS:
    m = np.abs(uv[:, 1] - v) < 2.5
    if not m.any(): continue
    ucur = float(uv[m, 0].max()); du = t - ucur
    res['side'][name] = {'v': v, 'cur_u': round(ucur, 1), 'target_u': t, 'delta_px': round(du, 1), 'delta_mm': round(du * mm_per_px_side, 1)}
    print('  %-14s v=%3d cur_u=%6.1f target=%3d  delta=%+5.1f px (%+5.1f mm)' % (name, v, ucur, t, du, du * mm_per_px_side))
print('FRONT_WIDTH', label)
for z in sorted(REF_HW):
    m = np.abs(co[:, 2] - z) < 0.002; face = m & (np.abs(co[:, 0]) < 0.083) & (co[:, 1] < -0.060)
    hw = float(np.abs(co[face, 0]).max() * 1000) if face.any() else float('nan'); d = hw - REF_HW[z]
    res['front'][str(z)] = {'hw_mm': round(hw, 1), 'ref_mm': REF_HW[z], 'delta_mm': round(d, 1)}
    print('  Z=%.2f face_halfwidth=%5.1f mm ref=%d delta=%+5.1f mm' % (z, hw, REF_HW[z], d))
if out_json:
    json.dump(res, open(out_json, 'w'), indent=1)
