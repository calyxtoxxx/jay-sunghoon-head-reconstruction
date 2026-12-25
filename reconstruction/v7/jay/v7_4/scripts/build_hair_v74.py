"""build_hair_v74.py - Jay hair blockout: real mesh geometry (editable separate objects),
centre-parted, voluminous layered swept hairstyle following the original references.
Components (all in collection 'JAY_v74_Hair', material V74_Hair = darker neutral clay):
  * HAIR_Cap            : scalp-following ellipsoid shell from the hairline (forehead / temples / sideburns / nape) to the crown
  * HAIR_Crown_*        : 5 big swept volume locks per side from the centre part up/out/back over the crown & sides
  * HAIR_Top_*          : crown-top accent locks
  * HAIR_Bang_*         : curtain-bang / forehead-framing locks (3 per side + inner wisps)
  * HAIR_Side_*         : temple / over-ear side layers and sideburns
  * HAIR_Back_*         : rear hair mass and nape locks
Each lock is a swept elliptical ribbon along a smooth 3D guide curve, tapered to a point at the tip, rooted on/inside the cap."""
import bpy, math, json, numpy as np
from pathlib import Path
from mathutils import Vector
HERE = Path(__file__).resolve().parent; V74 = HERE.parent
def find_root(p):
    p = Path(p).resolve()
    for q in [p] + list(p.parents):
        if (q / 'references' / 'views' / 'jay').exists(): return q
ROOT = find_root(HERE); WORK = V74 / 'work/jay_v7_4_work.blend'
bpy.ops.wm.open_mainfile(filepath=str(WORK)); sc = bpy.context.scene
for _o in list(bpy.data.objects):
    if _o.name.startswith('HAIR_'): bpy.data.objects.remove(_o, do_unlink=True)
for _c in list(bpy.data.collections):
    if _c.name == 'JAY_v74_Hair': bpy.data.collections.remove(_c)
col = bpy.data.collections.get('JAY_v74_Hair') or bpy.data.collections.new('JAY_v74_Hair')
if col.name not in [c.name for c in sc.collection.children]: sc.collection.children.link(col)
m = bpy.data.materials.get('V74_Hair') or bpy.data.materials.new('V74_Hair')
m.diffuse_color = (0.205, 0.178, 0.160, 1.0); m.use_nodes = True
try:
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (0.205, 0.178, 0.160, 1.0); b.inputs['Roughness'].default_value = 0.62
except Exception: pass
def add_obj(name, verts, faces, group):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me); col.objects.link(ob); ob['hair_group'] = group; return ob
def smoothstep(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
# ---------------- scalp cap ----------------
CX, CY, CZ = 0.0, -0.022, 1.462
RX, RYF, RYB, RZ = 0.0905, 0.101, 0.083, 0.095
def cap_point(phi, theta, lift=0.0):
    sx = math.sin(theta) * math.sin(phi); cy = -math.sin(theta) * math.cos(phi); cz = math.cos(theta)
    ry = RYF if cy < 0 else RYB
    return np.array([(RX + lift) * sx, CY + (ry + lift) * cy, CZ + (RZ + lift) * cz])
def hairline_theta(phi):
    # control points (degrees) phi 0 front .. 180 back (symmetric in |phi|)
    P = [(0, 62), (30, 66), (55, 80), (78, 98), (95, 108), (115, 128), (140, 146), (160, 154), (180, 157)]
    a = abs(math.degrees(phi)); a = min(a, 180.0 - 0.0) if a <= 180 else a
    if a > 180: a = 360 - a
    for i in range(len(P) - 1):
        if P[i][0] <= a <= P[i + 1][0]:
            t = (a - P[i][0]) / (P[i + 1][0] - P[i][0]); t = t * t * (3 - 2 * t)
            return math.radians(P[i][1] + (P[i + 1][1] - P[i][1]) * t)
    return math.radians(P[-1][1])
def build_cap():
    nphi = 96; nv = 26; verts = []; faces = []
    for ip in range(nphi):
        phi = 2 * math.pi * ip / nphi
        if phi > math.pi: phi -= 2 * math.pi          # -pi..pi ; front at 0
        th_h = hairline_theta(phi)
        for iv in range(nv):
            f = iv / (nv - 1.0)
            th = th_h * (1.0 - f) + 0.035 * f
            lift = 0.0035 * (1.0 - f) + 0.002 * f
            verts.append(cap_point(phi, th, lift))
    for ip in range(nphi):
        ip2 = (ip + 1) % nphi
        for iv in range(nv - 1):
            a = ip * nv + iv; b = ip2 * nv + iv; c = ip2 * nv + iv + 1; d = ip * nv + iv + 1
            faces.append((a, b, c, d))
    # top cap (fan to apex)
    apex = len(verts); verts.append(cap_point(0.0, 0.0, 0.002))
    for ip in range(nphi):
        ip2 = (ip + 1) % nphi; faces.append((ip * nv + nv - 1, ip2 * nv + nv - 1, apex))
    return add_obj('HAIR_Cap', verts, faces, 'cap')
# ---------------- lock builder ----------------
def catmull(pts, n):
    P = [np.array(p, float) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    segs = len(P) - 3
    for k in range(n):
        u = k / (n - 1.0) * segs; i = min(int(u), segs - 1); t = u - i
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return out
def build_lock(name, pts, w_mm, t_mm, group, n=26, nsec=10, tip_ext=0.010, root_ext=0.006):
    C = catmull(pts, n); W = np.interp(np.linspace(0, len(w_mm) - 1, n), np.arange(len(w_mm)), w_mm) / 1000.0; T = np.interp(np.linspace(0, len(t_mm) - 1, n), np.arange(len(t_mm)), t_mm) / 1000.0
    centre = np.array([CX, CY, CZ]); verts = []; faces = []
    # root pole (slightly behind the first sample, embedded)
    dir0 = C[1] - C[0]; dir0 = dir0 / (np.linalg.norm(dir0) + 1e-12)
    rootp = C[0] - dir0 * root_ext; tipv = C[-1] + (C[-1] - C[-2]) / (np.linalg.norm(C[-1] - C[-2]) + 1e-12) * tip_ext
    verts.append(rootp)
    for i in range(n):
        tg = C[min(i + 1, n - 1)] - C[max(i - 1, 0)]; tg = tg / (np.linalg.norm(tg) + 1e-12)
        rv = C[i] - centre; rv = rv - tg * np.dot(rv, tg)
        if np.linalg.norm(rv) < 1e-6: rv = np.array([0, 0, 1.0])
        Nn = rv / np.linalg.norm(rv)
        B = np.cross(tg, Nn); B = B / (np.linalg.norm(B) + 1e-12); Nn = np.cross(B, tg)
        for k in range(nsec):
            psi = 2 * math.pi * k / nsec
            verts.append(C[i] + B * math.cos(psi) * (W[i] / 2.0) + Nn * math.sin(psi) * (T[i] / 2.0))
    verts.append(tipv); tip_idx = len(verts) - 1
    for k in range(nsec):
        k2 = (k + 1) % nsec
        faces.append((0, 1 + k2, 1 + k))
    for i in range(n - 1):
        for k in range(nsec):
            k2 = (k + 1) % nsec
            a = 1 + i * nsec + k; b = 1 + i * nsec + k2; c = 1 + (i + 1) * nsec + k2; d = 1 + (i + 1) * nsec + k
            faces.append((a, b, c, d))
    last = 1 + (n - 1) * nsec
    for k in range(nsec):
        faces.append((last + k, last + (k + 1) % nsec, tip_idx))
    # orientation check: first ring face normal should point roughly away from lock centre
    v = [np.array(x) for x in verts]; f0 = faces[nsec]; p0 = (v[f0[0]] + v[f0[1]] + v[f0[2]]) / 3.0
    nrm = np.cross(v[f0[1]] - v[f0[0]], v[f0[2]] - v[f0[0]]); cc = np.mean([C[min(n // 2, n - 1)], C[0]], axis=0)
    if np.dot(nrm, p0 - np.array(C[min(n // 2, n - 1)])) < 0:
        faces = [tuple(reversed(f)) for f in faces]
    return add_obj(name, verts, faces, group)

objects = [build_cap()]
def add_group(group, side, index, pts, w, t, **kw):
    nm = 'HAIR_%s_%s%02d' % (group, side, index); objects.append(build_lock(nm, pts, w, t, group, **kw))
# ---------------- crown / swept volume masses (per side) ----------------
CROWN = {
 0: ([(-0.095, 1.512), (-0.070, 1.548), (-0.030, 1.562), (0.010, 1.553), (0.040, 1.530), (0.055, 1.505)], [16, 30, 34, 30, 22, 7], [7, 11, 12, 10, 8, 4]),
 1: ([(-0.075, 1.535), (-0.065, 1.560), (-0.035, 1.556), (0.005, 1.525), (0.035, 1.480), (0.055, 1.440)], [24, 42, 48, 44, 34, 8], [10, 16, 18, 16, 12, 5]),
 2: ([(-0.085, 1.525), (-0.085, 1.548), (-0.060, 1.542), (-0.015, 1.505), (0.020, 1.462), (0.045, 1.418)], [22, 40, 46, 42, 32, 8], [9, 15, 16, 14, 11, 5]),
 3: ([(-0.095, 1.518), (-0.100, 1.530), (-0.085, 1.505), (-0.050, 1.470), (-0.025, 1.440), (-0.030, 1.412)], [20, 36, 40, 36, 26, 7], [8, 13, 14, 12, 9, 4]),
 4: ([(-0.055, 1.540), (-0.035, 1.556), (0.000, 1.548), (0.030, 1.512), (0.050, 1.468), (0.062, 1.425)], [22, 38, 44, 40, 30, 8], [9, 15, 16, 14, 10, 5]),
 5: ([(-0.060, 1.545), (-0.040, 1.566), (-0.010, 1.566), (0.025, 1.548), (0.055, 1.515), (0.072, 1.478)], [20, 36, 40, 36, 26, 8], [9, 14, 15, 13, 10, 5]),
}
for s, sd in ((1.0, 'L'), (-1.0, 'R')):
    for idx, (yz, w, t) in CROWN.items():
        pts = [(s * x, y, z) for (y, z), x in zip(yz, ([0.004, 0.030, 0.062, 0.088, 0.098, 0.094] if idx == 1 else [0.004, 0.026, 0.060, 0.090, 0.100, 0.092] if idx == 2 else [0.006, 0.034, 0.068, 0.092, 0.097, 0.090] if idx == 3 else [0.006, 0.028, 0.060, 0.086, 0.092, 0.082] if idx == 4 else [0.004, 0.024, 0.050, 0.070, 0.072, 0.060] if idx == 5 else [0.002, 0.014, 0.022, 0.024, 0.018, 0.010]))]
        add_group('Crown', sd, idx, pts, w, t)
# ---------------- front framing bangs ----------------
BANGS = {
 1: ([(-0.108, 1.512), (-0.132, 1.505), (-0.146, 1.488), (-0.150, 1.470), (-0.148, 1.458)], [14, 26, 26, 20, 5], [6, 9, 9, 7, 3]),
 2: ([(-0.112, 1.508), (-0.134, 1.498), (-0.136, 1.480), (-0.126, 1.462), (-0.108, 1.447), (-0.094, 1.436)], [16, 30, 32, 28, 20, 6], [7, 11, 11, 9, 7, 3]),
 3: ([(-0.105, 1.505), (-0.122, 1.486), (-0.112, 1.462), (-0.085, 1.440), (-0.060, 1.420), (-0.050, 1.400)], [16, 30, 32, 28, 20, 6], [7, 11, 12, 10, 8, 3]),
 4: ([(-0.110, 1.500), (-0.132, 1.492), (-0.143, 1.476), (-0.146, 1.464)], [10, 18, 16, 4], [5, 7, 6, 3]),
}
for s, sd in ((1.0, 'L'), (-1.0, 'R')):
    for idx, (yz, w, t) in BANGS.items():
        xs = {1: [0.005, 0.018, 0.030, 0.038, 0.042], 2: [0.006, 0.028, 0.052, 0.070, 0.082, 0.088], 3: [0.010, 0.040, 0.070, 0.088, 0.094, 0.092], 4: [0.003, 0.008, 0.012, 0.014]}[idx]
        pts = [(s * x, y, z) for x, (y, z) in zip(xs, yz)]
        add_group('Bang', sd, idx, pts, w, t)
# ---------------- sideburns + temple / over-ear side layers ----------------
SIDE = {
 'SB': ([(0.082, -0.066, 1.452), (0.086, -0.062, 1.432), (0.085, -0.058, 1.412), (0.082, -0.056, 1.396)], [14, 18, 12, 4], [9, 10, 7, 3]),
 'SL1': ([(0.060, -0.070, 1.492), (0.084, -0.050, 1.470), (0.094, -0.020, 1.442), (0.096, 0.008, 1.415), (0.090, 0.022, 1.392)], [18, 30, 30, 22, 6], [8, 12, 12, 9, 3]),
 'SL2': ([(0.058, -0.035, 1.500), (0.086, -0.008, 1.474), (0.096, 0.022, 1.440), (0.092, 0.045, 1.405), (0.082, 0.055, 1.378)], [18, 30, 30, 22, 6], [8, 12, 11, 8, 3]),
}
for s, sd in ((1.0, 'L'), (-1.0, 'R')):
    for nm, (pts, w, t) in SIDE.items():
        add_group('Side', sd, 0 if nm == 'SB' else (1 if nm == 'SL1' else 2), [(s * x, y, z) for x, y, z in pts], w, t)
# ---------------- rear mass + nape ----------------
BACK = {
 'R0': ([(0.000, -0.030, 1.535), (0.000, 0.020, 1.540), (0.000, 0.055, 1.512), (0.000, 0.070, 1.468), (0.000, 0.068, 1.420), (0.004, 0.060, 1.372)], [26, 44, 48, 42, 32, 8], [10, 16, 16, 13, 10, 4]),
 'R1': ([(0.004, -0.030, 1.532), (0.018, 0.020, 1.538), (0.030, 0.056, 1.510), (0.034, 0.070, 1.465), (0.032, 0.066, 1.415), (0.028, 0.056, 1.368)], [24, 40, 44, 38, 28, 8], [9, 15, 15, 12, 9, 4]),
 'R2': ([(0.010, -0.028, 1.526), (0.040, 0.016, 1.528), (0.060, 0.048, 1.498), (0.066, 0.060, 1.455), (0.060, 0.056, 1.408), (0.050, 0.046, 1.370)], [22, 38, 42, 36, 26, 8], [9, 14, 14, 11, 9, 4]),
 'R3': ([(0.020, -0.020, 1.515), (0.055, 0.020, 1.515), (0.078, 0.042, 1.482), (0.080, 0.050, 1.440), (0.070, 0.045, 1.400), (0.058, 0.036, 1.374)], [20, 34, 38, 32, 24, 7], [8, 13, 13, 10, 8, 4]),
 'N1': ([(0.012, 0.045, 1.412), (0.016, 0.060, 1.392), (0.018, 0.062, 1.368), (0.020, 0.055, 1.348)], [16, 22, 14, 4], [8, 9, 6, 3]),
}
for nm, (pts, w, t) in BACK.items():
    if abs(pts[0][0]) < 1e-9:
        add_group('Back', 'C', 0, pts, w, t)
    else:
        for s, sd in ((1.0, 'L'), (-1.0, 'R')):
            add_group('Back', sd, int(nm[1:]), [(s * x, y, z) for x, y, z in pts], w, t)
# ---------------- crown-top accent locks (layered, messy top) ----------------
TOP = {
 1: ([(0.004, -0.070, 1.548), (0.020, -0.060, 1.572), (0.040, -0.040, 1.576), (0.056, -0.020, 1.566), (0.064, -0.005, 1.552)], [14, 24, 26, 18, 5], [7, 10, 10, 8, 3]),
 2: ([(0.004, -0.045, 1.552), (0.016, -0.020, 1.574), (0.030, 0.008, 1.572), (0.040, 0.032, 1.556), (0.044, 0.050, 1.534)], [14, 24, 26, 18, 5], [7, 10, 10, 8, 3]),
}
for s, sd in ((1.0, 'L'), (-1.0, 'R')):
    for idx, (pts, w, t) in TOP.items():
        add_group('Top', sd, idx, [(s * x, y, z) for x, y, z in pts], w, t)
# ---------------- v2 fill / under-layer locks (close gaps, richer layering) ----------------
FILL = {
 'TF': ([(0.008, -0.095, 1.515), (0.040, -0.108, 1.505), (0.072, -0.095, 1.478), (0.088, -0.065, 1.448), (0.090, -0.040, 1.420)], [26, 44, 46, 40, 10], [10, 14, 14, 11, 4]),
 'FF': ([(0.004, -0.100, 1.510), (0.024, -0.126, 1.500), (0.046, -0.133, 1.482), (0.060, -0.128, 1.466), (0.068, -0.120, 1.452)], [30, 46, 44, 34, 10], [9, 12, 11, 8, 3]),
 'CP': ([(0.002, -0.070, 1.545), (0.012, -0.040, 1.558), (0.014, 0.000, 1.553), (0.010, 0.030, 1.535), (0.006, 0.050, 1.515)], [20, 34, 36, 30, 8], [8, 11, 10, 8, 4]),
 'B5': ([(0.006, -0.106, 1.503), (0.022, -0.132, 1.494), (0.040, -0.148, 1.482), (0.050, -0.152, 1.466), (0.056, -0.150, 1.454)], [12, 22, 22, 16, 4], [5, 7, 7, 5, 3]),
 'N2': ([(0.026, 0.040, 1.405), (0.034, 0.052, 1.385), (0.036, 0.052, 1.362), (0.034, 0.044, 1.344)], [22, 28, 18, 5], [8, 8, 6, 3]),
}
for sgn, sd in ((1.0, 'L'), (-1.0, 'R')):
    for nm, (pts, w, t) in FILL.items():
        grp = {'TF': 'TempleFill', 'FF': 'ForeheadFill', 'CP': 'PartFill', 'B5': 'Bang', 'N2': 'Nape'}[nm]
        add_group(grp, sd, 0 if nm in ('TF', 'FF', 'CP') else (5 if nm == 'B5' else 2), [(sgn * x, y, z) for x, y, z in pts], w, t)
# back fill locks (wide under-layers)
BF = {
 'BFC': [(0.000, -0.010, 1.535), (0.000, 0.040, 1.530), (0.000, 0.066, 1.490), (0.000, 0.070, 1.440), (0.000, 0.058, 1.390), (0.002, 0.050, 1.360)],
 'BF2': [(0.006, -0.020, 1.530), (0.030, 0.030, 1.526), (0.048, 0.056, 1.495), (0.052, 0.066, 1.450), (0.046, 0.058, 1.400), (0.040, 0.048, 1.362)],
 'BF3': [(0.012, -0.020, 1.520), (0.050, 0.022, 1.514), (0.072, 0.044, 1.480), (0.076, 0.050, 1.436), (0.066, 0.044, 1.392), (0.056, 0.034, 1.360)],
}
BFW = {'BFC': ([40, 56, 58, 48, 30, 8], [10, 14, 14, 11, 8, 3]), 'BF2': ([34, 52, 54, 44, 28, 8], [9, 13, 13, 10, 7, 3]), 'BF3': ([30, 46, 48, 40, 26, 7], [9, 12, 12, 9, 7, 3])}
for nm, pts in BF.items():
    w, t = BFW[nm]
    if nm == 'BFC': add_group('BackFill', 'C', 0, pts, w, t)
    else:
        for sgn, sd in ((1.0, 'L'), (-1.0, 'R')):
            add_group('BackFill', sd, int(nm[-1]), [(sgn * x, y, z) for x, y, z in pts], w, t)
# ---------------- v3 silhouette fit to the calibrated reference envelope ----------------
# compress lateral width (x*0.94), crown height above z=1.52 (0.72x) and rear extent behind y=0.025 (0.58x)
# so the hair silhouette stays inside the reference-calibrated crop and matches the reference volume.
for ob in objects:
    for v in ob.data.vertices:
        x, y, z = v.co
        x *= 0.94
        if y > 0.025: y = 0.025 + (y - 0.025) * 0.58
        if z > 1.520: z = 1.520 + (z - 1.520) * 0.72
        v.co = (x, y, z)
    ob.data.update()
# stats
nv = sum(len(o.data.vertices) for o in objects); nf = sum(len(o.data.polygons) for o in objects)
print('HAIR_BUILT objects', len(objects), 'verts', nv, 'faces', nf)
bpy.ops.wm.save_as_mainfile(filepath=str(WORK)); print('SAVED_HAIR', WORK)
