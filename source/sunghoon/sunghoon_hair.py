"""Sunghoon v5 hair + crown: sculpted scalp-cap volume + dense layered lofted lock geometry
(all real mesh ribbons, no cards/textures).
Reference style: dark brown-black short-medium hair swept back and UP off the forehead, centre part near x~+0.005,
forehead fully exposed, volume rising from the front hairline (z~1.495) to top hair (~1.565-1.570),
big soft side volume (half-width ~0.090 at z~1.47-1.49), side locks swept back over the temples with pointed
strands in front of the ears, ears visible, back hair layered and tapered to the nape (~1.36),
gold crown resting tilted on top.
Coordinates: MPFB head metres (+Z up, faces -Y, +X = character's left).
"""
import os, sys, math, random
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'shared'))
import head_common as H
from head_common import smoothstep

C = np.array([0.0, -0.038, 1.452])
D2R = math.pi / 180.0

# hairline z (skin -> hair boundary) vs |azimuth| from the front (deg); azimuth 0 = front, 180 = back
HL_TH = [0, 18, 36, 50, 62, 72, 80, 86, 92, 100, 108, 118, 132, 148, 165, 180]
HL_Z  = [1.4955, 1.4945, 1.4885, 1.4780, 1.4640, 1.4460, 1.4230, 1.4120, 1.4480, 1.4480, 1.4200, 1.3900, 1.3720, 1.3610, 1.3555, 1.3535]

def hairline_z(theta_deg):
    return float(np.interp(abs(theta_deg), HL_TH, HL_Z))

# hair-volume thickness envelope above the skull (radial offset, metres) -> reference silhouette
_H_TOP = ([1.395, 1.415, 1.435, 1.455, 1.470, 1.485, 1.497, 1.508, 1.520, 1.533], [0.010, 0.014, 0.019, 0.024, 0.0285, 0.0310, 0.0315, 0.0308, 0.0290, 0.0278])
_H_FRT = ([1.488, 1.498, 1.508, 1.516, 1.524, 1.533], [0.002, 0.014, 0.024, 0.0280, 0.0292, 0.0278])
_H_BCK = ([1.350, 1.372, 1.392, 1.412, 1.435, 1.460, 1.488, 1.510, 1.525, 1.533], [0.002, 0.007, 0.012, 0.0155, 0.0175, 0.0182, 0.0190, 0.0222, 0.0255, 0.0278])

def cap_H(th, z):
    a = abs(th)
    wf = 1.0 - smoothstep(30.0, 68.0, a)
    wb = smoothstep(116.0, 152.0, a)
    ws = max(0.0, 1.0 - wf - wb)
    return float(wf * np.interp(z, *_H_FRT) + ws * np.interp(z, *_H_TOP) + wb * np.interp(z, *_H_BCK))

def cap_h(th, z):
    zb = hairline_z(th)
    fade = smoothstep(0.0, 0.030, z - zb) ** 0.85
    return 0.0012 + fade * (cap_H(th, z) - 0.0012)

# --------------------------------------------------------------------------- shell (skull / cap following coordinate system)
class Shell:
    """Radial shell around the head centre C. mode='skull' casts onto the skin mesh; mode='cap' casts onto the
    scalp-cap (hair volume) mesh, falling back to the skull + 1.5mm near the hairline where the cap is absent."""
    def __init__(self, co, faces, base=None, ear_excl=True):
        self.base = base
        v3 = [Vector(p) for p in co]
        if ear_excl:
            ax = np.abs(co[:, 0])
            ear = (ax > 0.0645) & (co[:, 1] > -0.082) & (co[:, 2] > 1.382) & (co[:, 2] < 1.476)
            f3 = [tuple(int(v) for v in f) for f in faces if len(f) in (3, 4) and not any(ear[v] for v in f[:3])]
        else:
            f3 = [tuple(int(v) for v in f) for f in faces if len(f) in (3, 4)]
        self.bvh = BVHTree.FromPolygons(v3, f3, all_triangles=False)
        self.cache = {}
    def ray(self, th, ph):
        k = (round(th, 2), round(ph, 2))
        r = self.cache.get(k)
        if r is not None: return r
        t = th * D2R; p = ph * D2R
        d = Vector((math.sin(t) * math.cos(p), -math.cos(t) * math.cos(p), math.sin(p)))
        loc, nrm, idx, dist = self.bvh.ray_cast(Vector(C), d, 0.35)
        if loc is not None and dist > 0.045:
            r = float(dist)
        elif self.base is not None:
            r = self.base.ray(th, ph) + 0.0015
        else:
            r = 0.078
        self.cache[k] = r
        return r
    def sp(self, th, ph, h=0.0):
        r = self.ray(th, ph) + h
        t = th * D2R; p = ph * D2R
        return C + np.array([math.sin(t) * math.cos(p), -math.cos(t) * math.cos(p), math.sin(p)]) * r
    def zsk(self, th, ph, h=0.0):
        return C[2] + math.sin(ph * D2R) * (self.ray(th, ph) + h)
    def on(self, th, ph, lift=0.003):
        """Point on this shell along (th, ph) plus radial lift."""
        return self.sp(th, ph, lift)
    def q(self, th, z, h=0.0):
        """Point at azimuth th / height z on this shell, plus radial offset h (works above the local dome top)."""
        lo, hi = -78.0, 88.5
        zlo = self.zsk(th, lo); zhi = self.zsk(th, hi)
        if z >= zhi: return self.sp(th, hi, h + (z - zhi) * 1.05)
        if z <= zlo: return self.sp(th, lo, h + (z - zlo) * 1.05)
        for _ in range(20):
            mid = 0.5 * (lo + hi)
            if self.zsk(th, mid) < z: lo = mid
            else: hi = mid
        return self.sp(th, 0.5 * (lo + hi), h)
    def onq(self, th, z, lift=0.003):
        return self.q(th, z, lift)
    def hair_phi(self, th):
        zt = hairline_z(th)
        lo, hi = -70.0, 88.5
        if self.zsk(th, lo) > zt: return lo
        for _ in range(22):
            mid = 0.5 * (lo + hi)
            if self.zsk(th, mid) < zt: lo = mid
            else: hi = mid
        return 0.5 * (lo + hi)
    def onh(self, th, lift=0.002, dz=0.0):
        return self.sp(th, self.hair_phi(th), lift + dz)
    def bk(self, beta, ph, lift=0.003):
        """Back hemisphere: beta = azimuth from the back (+ toward character's left)."""
        return self.on(180.0 - beta, ph, lift)

def _vertex_normals(co, faces):
    vn = np.zeros_like(co)
    for f in faces:
        if len(f) < 3: continue
        v0, v1, v2 = co[f[0]], co[f[1]], co[f[2]]
        n = np.cross(v1 - v0, v2 - v0)
        for i in f: vn[i] += n
    ln = np.linalg.norm(vn, axis=1, keepdims=True)
    return vn / (ln + 1e-12)

# --------------------------------------------------------------------------- scalp cap (hair volume under-layer)
def make_scalp_cap(co, faces, col, mat, sh, name='SUNGHOON_Hair_ScalpCap'):
    vn = _vertex_normals(co, faces)
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    th = np.degrees(np.arctan2(x, -(y - C[1])))
    zb = np.array([hairline_z(t) for t in th])
    fade = smoothstep(0.0, 0.004, z - zb)
    hcap = np.array([cap_h(t, zz) for t, zz in zip(th, z)])
    nco = co + vn * hcap[:, None]
    keepv = fade > 0.5
    keepf = [tuple(f) for f in faces if len(f) == 4 and all(keepv[v] for v in f[:3])]
    used = sorted({v for f in keepf for v in f}); o2n = {o: n for n, o in enumerate(used)}
    # boundary verts -> project onto the smooth hairline curve (clean hairline edge instead of a quad staircase)
    nb = {v: set() for v in used}
    for f in keepf:
        for i in range(4):
            a, b = f[i], f[(i + 1) % 4]
            if a in nb and b in nb: nb[a].add(b); nb[b].add(a)
    for v in used:
        if len(nb[v]) < 4:
            nco[v] = sh.q(th[v], zb[v] + 0.0006, 0.0016)
    nf = [tuple(o2n[v] for v in f) for f in keepf]
    ob = H.make_mesh_object(name, nco[used], nf, col, smooth=True, mat=mat)
    print('  cap verts', len(used), 'faces', len(nf), 'z max %.4f  xmax %.4f  ymax %.4f' % (nco[used][:, 2].max(), np.abs(nco[used][:, 0]).max(), nco[used][:, 1].max()))
    return ob

# --------------------------------------------------------------------------- lock builder
def _profile(n, root=0.85, tip=0.03):
    u = np.linspace(0, 1, n)
    return np.interp(u, [0.0, 0.05, 0.18, 0.55, 0.72, 0.86, 0.95, 1.0], [root, 0.96, 1.0, 1.0, 0.97, 0.80, 0.46, tip])

def make_lock(col, mat, name, ctrl, w, t, samples=26, cross=7, ridge=0.42, root=0.62, tip=0.03, wprof=None, tprof=None, center=None):
    P = H.catmull_rom(np.asarray(ctrl, float), samples)
    cen = C if center is None else np.asarray(center, float)
    rad = P - cen; rad /= (np.linalg.norm(rad, axis=1, keepdims=True) + 1e-12)
    tang = np.gradient(P, axis=0); tang /= (np.linalg.norm(tang, axis=1, keepdims=True) + 1e-12)
    side = np.cross(rad, tang); side /= (np.linalg.norm(side, axis=1, keepdims=True) + 1e-12)
    prof = _profile(samples, root, tip) if wprof is None else np.interp(np.linspace(0, 1, samples), np.linspace(0, 1, len(wprof)), wprof)
    tpv = (0.55 + 0.45 * prof) if tprof is None else np.interp(np.linspace(0, 1, samples), np.linspace(0, 1, len(tprof)), tprof)
    W = np.maximum(np.asarray(w, float) * prof, 0.00025)
    T = np.asarray(t, float) * tpv
    verts, faces = H.ribbon_mesh(P, W, T, normals=side, cross=cross, ridge=ridge, taper=False)
    return H.make_mesh_object(name, verts, faces, col, smooth=True, mat=mat)

# --------------------------------------------------------------------------- hair
def build_hair(co, faces, col_hair, hair_mat, col_crown=None):
    rng = random.Random(20261225)
    skull_sh = Shell(co, faces)
    cap = make_scalp_cap(co, faces, col_hair, hair_mat, skull_sh)
    objs = [cap]
    cme = cap.data
    cco = np.array([v.co[:] for v in cme.vertices]); cfa = [tuple(pp.vertices) for pp in cme.polygons]
    sh = Shell(cco, cfa, base=skull_sh, ear_excl=False)      # all lock coordinates are relative to the CAP surface
    count = [0]
    def add(fam, pts, w, t, **kw):
        count[0] += 1
        objs.append(make_lock(col_hair, hair_mat, 'SUNGHOON_Hair_%s_%02d' % (fam, count[0]), pts, w, t, **kw))

    # ======================================================= F1: front quiff swoops from the centre part (x~+0.005)
    # left side (character's right, viewer-left): the big lifted swoop, tips flick out at the side silhouette
    for k, (zr, z1, z2, z3, z4, ztip, ltip) in enumerate([
            (1.5005, 1.5135, 1.5270, 1.5085, 1.4705, 1.4570, 0.0050),
            (1.5065, 1.5195, 1.5330, 1.5155, 1.4795, 1.4670, 0.0068),
            (1.5125, 1.5255, 1.5380, 1.5215, 1.4885, 1.4780, 0.0080),
            (1.5185, 1.5310, 1.5420, 1.5275, 1.4965, 1.4880, 0.0082),
            (1.5245, 1.5365, 1.5460, 1.5330, 1.5045, 1.4970, 0.0072),
            (1.5295, 1.5415, 1.5495, 1.5380, 1.5125, 1.5060, 0.0064)]):
        pts = [sh.onq(+4.5, zr, 0.0020),
               sh.onq(-8.0, z1, 0.0030 + 0.0003 * k),
               sh.onq(-26.0, z2, 0.0038 + 0.0002 * k),
               sh.onq(-47.0, z3, 0.0030),
               sh.onq(-66.0, z4, 0.0026),
               sh.onq(-77.0 + 0.5 * k, ztip, 0.0040),
               sh.onq(-84.0 + 0.8 * k, ztip - 0.008, ltip)]
        add('QuiffL', pts, 0.0188 - 0.0008 * k, 0.0048, samples=32, cross=7, ridge=0.40, root=0.78, tip=0.025)
    # right side (character's left): slightly lower / smoother with an upper-side flick
    for k, (zr, z1, z2, z3, z4, ztip, ltip) in enumerate([
            (1.5005, 1.5130, 1.5255, 1.5075, 1.4705, 1.4580, 0.0050),
            (1.5065, 1.5190, 1.5310, 1.5140, 1.4785, 1.4690, 0.0068),
            (1.5125, 1.5245, 1.5360, 1.5200, 1.4875, 1.4810, 0.0080),
            (1.5185, 1.5300, 1.5405, 1.5260, 1.4965, 1.4930, 0.0098),
            (1.5245, 1.5355, 1.5445, 1.5315, 1.5055, 1.5040, 0.0108),
            (1.5295, 1.5405, 1.5480, 1.5365, 1.5135, 1.5140, 0.0088)]):
        pts = [sh.onq(+2.0, zr, 0.0020),
               sh.onq(+13.0, z1, 0.0028 + 0.0003 * k),
               sh.onq(+31.0, z2, 0.0036 + 0.0002 * k),
               sh.onq(+51.0, z3, 0.0030),
               sh.onq(+68.0, z4, 0.0026),
               sh.onq(+79.0 - 0.3 * k, ztip, 0.0040),
               sh.onq(+85.0 - 0.5 * k, ztip - 0.005, ltip)]
        add('QuiffR', pts, 0.0184 - 0.0008 * k, 0.0047, samples=32, cross=7, ridge=0.40, root=0.78, tip=0.025)

    # thin overlay locks riding on the quiff waves (strand layering), pointed tips
    for s, rows in ((-1, [(1.5045, 1.5175, 1.5315, 1.4935, 1.4685, 0.0092), (1.5165, 1.5295, 1.5405, 1.5065, 1.4835, 0.0112), (1.5275, 1.5385, 1.5460, 1.5195, 1.5005, 0.0098)]),
                    (+1, [(1.5040, 1.5170, 1.5300, 1.4925, 1.4695, 0.0082), (1.5160, 1.5285, 1.5390, 1.5055, 1.4865, 0.0102), (1.5270, 1.5380, 1.5445, 1.5195, 1.5085, 0.0118)])):
        for j, (zr, z1, z2, z3, ztip, ltip) in enumerate(rows):
            pts = [sh.onq(s * 3.0, zr, 0.0030),
                   sh.onq(s * 10.0, z1, 0.0076),
                   sh.onq(s * 30.0, z2, 0.0102),
                   sh.onq(s * 52.0, z3, 0.0086),
                   sh.onq(s * 72.0, ztip + 0.015, 0.0078),
                   sh.onq(s * 80.0, ztip + 0.004, 0.0090),
                   sh.onq(s * 85.0, ztip - 0.006, ltip)]
            add('QuiffOver', pts, 0.0082, 0.0028, samples=28, cross=5, ridge=0.46, root=0.45, tip=0.02)

    # ======================================================= F2: front hairline -> up and over the top (rising volume, swept back)
    # roots sit just behind the cap hairline (the clean cap edge forms the visible hairline); each lock stays on its own
    # side of the centre part and passes the pole continuously.
    for layer in (0, 1):
        ths = [-57, -46, -35, -24, -13.5, 13.5, 24, 35, 46, 57] if layer == 0 else [-51, -40, -29, -18.5, 18.5, 29, 40, 51]
        for i, thr in enumerate(ths):
            j = rng.uniform(-1.0, 1.0) * 1.6
            thr = thr + rng.uniform(-1.8, 1.8)
            ph0 = sh.hair_phi(thr) + 5.0 + 2.0 * layer
            lift0 = 0.0020 + 0.0022 * layer
            sd = 1.0 if thr > 0 else -1.0
            pts = [sh.on(thr, ph0, lift0 * 0.8),
                   sh.on(thr * 0.94, 43.0, lift0 + 0.0010),
                   sh.on(thr * 0.80, 61.0, lift0 + 0.0016 + 0.0004 * (i % 2)),
                   sh.on(thr * 0.55, 76.0, lift0 + 0.0010),
                   sh.on(sd * max(abs(thr) * 0.30, 3.0), 85.5, lift0 + 0.0012),
                   sh.on(0.0, 90.0, lift0 + 0.0014),
                   sh.on(-sd * max(abs(thr) * 0.26, 3.0), 95.0, lift0 + 0.0012),
                   sh.on(-sd * (abs(thr) * 0.42 + j), 106.0, lift0 + 0.0016),
                   sh.on(-sd * (abs(thr) * 0.52 + j), 117.0 - 3.0 * layer, lift0 + 0.0034)]
            add('Top', pts, 0.0178 + 0.0008 * (i % 2), 0.0044, samples=36, cross=7, ridge=0.40, root=0.50, tip=0.035)

    # ======================================================= F3: back layers (outer, middle, lower/nape) from the crown whorl
    for i in range(11):
        u = i / 5.0 - 1.0
        b0 = 3.0 + u * 27.0 + rng.uniform(-2, 2)
        bt = 3.0 + u * 70.0 + rng.uniform(-3, 3)
        j = rng.uniform(-1, 1)
        pts = [sh.bk(b0 * 0.40, 84.0, 0.0030),
               sh.bk(b0 * 0.72, 64.0, 0.0034),
               sh.bk(b0, 42.0, 0.0038 + 0.0004 * j),
               sh.bk(b0 * 1.22, 20.0, 0.0036),
               sh.bk(bt * 0.80, -2.0, 0.0032),
               sh.bk(bt * 0.92, -19.0 + 2.0 * j, 0.0038),
               sh.bk(bt, -31.0 + 4.0 * j - 5.0 * abs(u), 0.0072 + 0.0015 * (i % 2))]
        add('BackOuter', pts, rng.uniform(0.0170, 0.0195), 0.0045, samples=32, cross=7, ridge=0.40, root=0.85, tip=0.03)
    for i in range(10):
        u = i / 4.5 - 1.0
        b0 = 2.0 + u * 22.0 + rng.uniform(-2, 2)
        bt = 2.0 + u * 56.0 + rng.uniform(-3, 3)
        j = rng.uniform(-1, 1)
        pts = [sh.bk(b0 * 0.5, 70.0, 0.0028),
               sh.bk(b0 * 0.8, 50.0, 0.0030),
               sh.bk(b0, 28.0, 0.0030),
               sh.bk(b0 * 1.22, 6.0, 0.0030),
               sh.bk(bt * 0.82, -16.0, 0.0028),
               sh.bk(bt * 0.92, -32.0 + 2.0 * j, 0.0032),
               sh.bk(bt, -43.0 + 4.0 * j, 0.0052)]
        add('BackMid', pts, rng.uniform(0.0150, 0.0168), 0.0042, samples=30, cross=7, ridge=0.42, root=0.85, tip=0.03)
    for i in range(9):
        u = i / 4.0 - 1.0
        b0 = 2.0 + u * 19.0 + rng.uniform(-2, 2)
        bt = 2.0 + u * 42.0 + rng.uniform(-3, 3)
        j = rng.uniform(-1, 1)
        pts = [sh.bk(b0 * 0.7, 26.0, 0.0022),
               sh.bk(b0 * 0.92, 5.0, 0.0024),
               sh.bk(b0 * 1.08, -16.0, 0.0024),
               sh.bk(bt * 0.9, -35.0, 0.0024),
               sh.bk(bt, -50.0 + 2.0 * j - 3.0 * (1 - abs(u)), 0.0038 + 0.0008 * (i % 2))]
        add('BackNape', pts, rng.uniform(0.0125, 0.0142), 0.0036, samples=26, cross=7, ridge=0.44, root=0.85, tip=0.045)

    # ======================================================= F4: side sweeps (temple / parietal -> swept back over / behind the ears)
    for s in (-1.0, 1.0):
        for layer in (0, 1):
            for k in range(5):
                u = k / 4.0                  # 0 front (above temple) .. 1 behind ear
                j = rng.uniform(-1, 1)
                lift = 0.0026 + 0.0028 * layer
                pts = [sh.on(s * (12 + 10 * u + 5 * layer), 72 - 6 * u - 5 * layer, lift + 0.0006),
                       sh.on(s * (38 + 10 * u), 56 - 6 * u, lift + 0.0010 + 0.0004 * j),
                       sh.on(s * (59 + 9 * u), 38 - 7 * u, lift + 0.0014),
                       sh.on(s * (75 + 9 * u), 23 - 7 * u, lift + 0.0008),
                       sh.on(s * (86 + 8 * u), 14 - 5 * u, lift + 0.0006),
                       sh.on(s * (93 + 7 * u), 12.5 - 8 * u + 3 * layer, lift + 0.0018 + 0.001 * j)]
                add('Side', pts, 0.0166 + 0.0008 * (k % 2), 0.0043, samples=30, cross=7, ridge=0.42, root=0.85, tip=0.03)
        # behind-ear locks diving down behind the ear to the nape side
        for k in range(3):
            u = k / 2.0
            pts = [sh.on(s * (28 + 8 * u), 66.0, 0.0030),
                   sh.on(s * (55 + 6 * u), 47.0, 0.0038),
                   sh.on(s * (80 + 4 * u), 28.0, 0.0036),
                   sh.on(s * (98 + 3 * u), 13.0, 0.0032),
                   sh.on(s * (110 + 3 * u), -5.0 + 3 * u, 0.0030),
                   sh.on(s * (119 + 3 * u), -19.0 + 6 * u, 0.0040)]
            add('SideBehind', pts, 0.0140, 0.0042, samples=30, cross=7, ridge=0.42, root=0.85, tip=0.035)

    # ======================================================= F4b: back-side quadrant layers (cover the parieto-occipital dome from the crown)
    for s in (-1.0, 1.0):
        for layer in (0, 1):
            for k in range(5):
                u = k / 4.0
                j = rng.uniform(-1, 1)
                lift = 0.0030 + 0.0026 * layer
                pts = [sh.bk(s * (36 + 30 * u + 6 * layer), 79 - 5 * u - 6 * layer, lift),
                       sh.bk(s * (44 + 33 * u), 60 - 4 * u, lift + 0.0008 + 0.0004 * j),
                       sh.bk(s * (51 + 35 * u), 40 - 3 * u, lift + 0.0012),
                       sh.bk(s * (56 + 36 * u), 21 - 2 * u, lift + 0.0008),
                       sh.bk(s * (60 + 34 * u), 2.0, lift + 0.0006),
                       sh.bk(s * (62 + 32 * u + 2 * j), -17.0 - 5.0 * layer + 2.0 * j, lift + 0.0018)]
                add('BackSide', pts, 0.0158 + 0.0008 * (k % 2), 0.0043, samples=28, cross=7, ridge=0.42, root=0.85, tip=0.03)

    # ======================================================= F4c: crown-to-back top cover (fills the area just under the crown)
    for s in (-1.0, 1.0):
        for k in range(3):
            j = rng.uniform(-1, 1)
            pts = [sh.bk(s * (16 + 13 * k), 82.0, 0.0040),
                   sh.bk(s * (22 + 14 * k), 63.0, 0.0052),
                   sh.bk(s * (28 + 14 * k), 44.0, 0.0056 + 0.0004 * j),
                   sh.bk(s * (33 + 14 * k), 25.0, 0.0050),
                   sh.bk(s * (38 + 14 * k), 6.0, 0.0050),
                   sh.bk(s * (42 + 13 * k + j), -12.0, 0.0062)]
            add('BackTop', pts, 0.0172, 0.0042, samples=26, cross=7, ridge=0.42, root=0.85, tip=0.03)

    # ======================================================= F5: temple flicks + pointed sideburn strands in front of the ears
    for s in (-1.0, 1.0):
        add('Sideburn', [sh.onq(s * 56.5, 1.494, 0.0024), sh.onq(s * 60.0, 1.470, 0.0022), sh.onq(s * 62.0, 1.448, 0.0020), sh.onq(s * 61.5, 1.430 + 0.004 * (s > 0), 0.0026)],
            0.0088, 0.0028, samples=26, cross=5, ridge=0.45, root=0.80, tip=0.035)
        add('Sideburn', [sh.onq(s * 62.0, 1.490, 0.0024), sh.onq(s * 64.5, 1.470, 0.0022), sh.onq(s * 65.5, 1.452, 0.0020), sh.onq(s * 64.0, 1.436 + 0.002 * (s > 0), 0.0026)],
            0.0068, 0.0026, samples=24, cross=5, ridge=0.45, root=0.80, tip=0.035)
        # pointed temple flicks contributing to the front silhouette
        add('TempleFlick', [sh.onq(s * 66.0, 1.504, 0.0034), sh.onq(s * 76.0, 1.492, 0.0048), sh.onq(s * 83.0, 1.480, 0.0074), sh.onq(s * 87.5, 1.468, 0.0090)],
            0.0108, 0.0038, samples=24, cross=7, ridge=0.45, root=0.72, tip=0.025)
        add('TempleFlick', [sh.onq(s * 70.0, 1.495, 0.0034), sh.onq(s * 79.0, 1.478, 0.0048), sh.onq(s * 84.0, 1.470, 0.0078), sh.onq(s * 86.5, 1.462, 0.0084)],
            0.0096, 0.0036, samples=24, cross=7, ridge=0.45, root=0.72, tip=0.025)

    # ======================================================= F6: loose forehead wisps falling from the part (as in the reference)
    wisps = [
        ('WispF', [(0.0040, -0.1245, 1.5035), (-0.0030, -0.1320, 1.4925), (-0.0095, -0.1380, 1.4790), (-0.0150, -0.1408, 1.4655), (-0.0190, -0.1410, 1.4545), (-0.0215, -0.1395, 1.4465)], 0.0030, 0.0015),
        ('WispF', [(0.0060, -0.1235, 1.5020), (-0.0005, -0.1312, 1.4930), (-0.0050, -0.1375, 1.4820), (-0.0080, -0.1402, 1.4720), (-0.0105, -0.1400, 1.4635)], 0.0020, 0.0011),
        ('WispF', [(0.0110, -0.1240, 1.5020), (0.0150, -0.1320, 1.4885), (0.0185, -0.1385, 1.4755), (0.0205, -0.1400, 1.4655), (0.0225, -0.1385, 1.4570)], 0.0020, 0.0011),
    ]
    for nm, pts, w, t in wisps:
        add(nm, pts, w, t, samples=24, cross=5, ridge=0.5, root=0.9, tip=0.04, center=(0, -0.055, 1.475))

    # ======================================================= F7: flyaway strands for silhouette break-up
    flies = [
        ('FlyTopL', [sh.onq(-34, 1.542, 0.006), sh.onq(-45, 1.548, 0.011), sh.onq(-56, 1.538, 0.015), sh.onq(-66, 1.520, 0.016)]),
        ('FlyTopR', [sh.onq(38, 1.539, 0.006), sh.onq(49, 1.542, 0.011), sh.onq(60, 1.531, 0.014), sh.onq(70, 1.514, 0.013)]),
        ('FlySideL', [sh.onq(-72, 1.505, 0.007), sh.onq(-82, 1.497, 0.011), sh.onq(-90, 1.484, 0.013), sh.onq(-96, 1.470, 0.011)]),
        ('FlySideR', [sh.onq(72, 1.512, 0.007), sh.onq(83, 1.506, 0.011), sh.onq(92, 1.495, 0.013), sh.onq(98, 1.483, 0.011)]),
        ('FlyBackL', [sh.bk(46, 14, 0.005), sh.bk(56, 0, 0.009), sh.bk(64, -14, 0.013), sh.bk(70, -26, 0.014)]),
        ('FlyBackR', [sh.bk(-48, 10, 0.005), sh.bk(-58, -4, 0.009), sh.bk(-66, -18, 0.013), sh.bk(-72, -30, 0.014)]),
        ('FlyNape', [sh.bk(10, -34, 0.004), sh.bk(14, -44, 0.007), sh.bk(18, -52, 0.010), sh.bk(20, -60, 0.012)]),
    ]
    for nm, pts in flies:
        add(nm, pts, 0.0030, 0.0014, samples=20, cross=5, ridge=0.5, root=0.75, tip=0.05)

    # ======================================================= crown (separate optional collection)
    if col_crown is not None:
        objs += build_crown(col_crown)
    print('  hair lock count', count[0], 'total hair/crown objects', len(objs))
    return objs

# --------------------------------------------------------------------------- crown
def _ell(az_deg, rx, ry):
    a = az_deg * D2R
    return np.array([rx * math.sin(a), -ry * math.cos(a), 0.0])

def build_crown(col):
    """Simple gold crown matching the reference silhouette: elliptical band + 8 pointed arches with pearls and
    blue gems, tilted like the reference (lower toward character's left +X and slightly back), resting on the hair."""
    gold = H._principled('Sunghoon_Crown_Gold_v5', '#d7a548', rough=0.27, metallic=0.92, spec=0.5)
    gold_d = H._principled('Sunghoon_Crown_GoldDark_v5', '#9c6f2a', rough=0.34, metallic=0.9, spec=0.5)
    gem = H._principled('Sunghoon_Crown_Gem_v5', '#16368f', rough=0.10, metallic=0.0, coat=0.9, spec=0.8)
    gb = next(n for n in gem.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    gb.inputs['Emission Color'].default_value = (0.05, 0.13, 0.55, 1.0); gb.inputs['Emission Strength'].default_value = 0.25
    pearl = H._principled('Sunghoon_Crown_Pearl_v5', '#efe8da', rough=0.20, coat=0.6, spec=0.6, sheen=0.3)
    pb = next(n for n in pearl.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    pb.inputs['Emission Color'].default_value = (1.0, 0.96, 0.9, 1.0); pb.inputs['Emission Strength'].default_value = 0.07

    ctr = np.array([0.006, 0.000, 1.558])
    RX, RY, BH = 0.0665, 0.0640, 0.024
    roll = math.radians(4.0)       # about Y: +X side goes down slightly (subtle reference tilt)
    pitch = math.radians(-2.0)     # about X: back goes down
    RY_m = np.array([[math.cos(roll), 0, math.sin(roll)], [0, 1, 0], [-math.sin(roll), 0, math.cos(roll)]])
    RX_m = np.array([[1, 0, 0], [0, math.cos(pitch), -math.sin(pitch)], [0, math.sin(pitch), math.cos(pitch)]])
    RM = RX_m @ RY_m
    def W(p): return ctr + RM @ np.asarray(p, float)

    objs = []
    def mesh(name, verts, faces, mat, smooth=True):
        ob = H.make_mesh_object(name, verts, faces, col, smooth=smooth, mat=mat); objs.append(ob); return ob
    def add_sphere(name, loc, r, mat, scale=(1, 1, 1), segs=20, rings=12, rot_z=0.0):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=r, location=(float(loc[0]), float(loc[1]), float(loc[2])))
        ob = bpy.context.view_layer.objects.active; ob.name = name
        ob.scale = scale; ob.rotation_euler = (0, 0, rot_z)
        ob.data.materials.append(mat)
        for p in ob.data.polygons: p.use_smooth = True
        for c in list(ob.users_collection): c.objects.unlink(ob)
        col.objects.link(ob); objs.append(ob); return ob

    N = 72
    rows = [(-BH * 0.5, 0.0), (-BH * 0.18, 0.0016), (BH * 0.20, 0.0016), (BH * 0.5, 0.0005)]
    verts = []
    for (z, dr) in rows:
        for sgn in (1.0, -1.0):
            for i in range(N):
                az = 360.0 * i / N
                p = _ell(az, RX + dr, RY + dr); p[2] = z
                verts.append(W(p))
    def vid(row, side, i): return (row * 2 + side) * N + (i % N)
    faces = []
    for row in range(len(rows) - 1):
        for i in range(N):
            faces.append((vid(row, 0, i), vid(row, 0, i + 1), vid(row + 1, 0, i + 1), vid(row + 1, 0, i)))
            faces.append((vid(row, 1, i + 1), vid(row, 1, i), vid(row + 1, 1, i), vid(row + 1, 1, i + 1)))
    for i in range(N):
        faces.append((vid(0, 1, i), vid(0, 1, i + 1), vid(0, 0, i + 1), vid(0, 0, i)))
        faces.append((vid(len(rows) - 1, 0, i), vid(len(rows) - 1, 0, i + 1), vid(len(rows) - 1, 1, i + 1), vid(len(rows) - 1, 1, i)))
    mesh('SUNGHOON_Crown_Band', verts, faces, gold)

    def add_ring(name, z, dr, minor, mat, major_n=72, minor_n=8):
        vs = []; fs = []
        for i in range(major_n):
            az = 360.0 * i / major_n
            c0 = _ell(az, RX + dr, RY + dr); c0[2] = z
            c1 = _ell(az + 360.0 / major_n, RX + dr, RY + dr); c1[2] = z
            radial = np.array([c0[0] * (RY / RX) ** 2, c0[1] * (RX / RY) ** 2, 0.0]); radial /= (np.linalg.norm(radial) + 1e-12)
            up = np.array([0, 0, 1.0])
            for k in range(minor_n):
                a = 2 * math.pi * k / minor_n
                vs.append(W(c0 + radial * (math.cos(a) * minor) + up * (math.sin(a) * minor)))
        for i in range(major_n):
            for k in range(minor_n):
                a = i * minor_n + k; b = i * minor_n + (k + 1) % minor_n
                c = ((i + 1) % major_n) * minor_n + (k + 1) % minor_n; d = ((i + 1) % major_n) * minor_n + k
                fs.append((a, d, c, b))
        mesh(name, vs, fs, mat)
    add_ring('SUNGHOON_Crown_RingBot', -BH * 0.5, 0.0012, 0.0020, gold)
    add_ring('SUNGHOON_Crown_RingTop', BH * 0.5, 0.0012, 0.0020, gold)

    # 8 pointed arches (gothic petals) rising from the band top
    NA = 8; H_arch = 0.036
    r_avg = 0.5 * (RX + RY)
    for k in range(NA):
        az = k * 360.0 / NA + 22.5
        ns = 18
        vs = []
        for i in range(ns):
            t = i / (ns - 1.0)
            z = BH * 0.5 + H_arch * t
            # concave pointed-petal half-width (metres along circumference) -> tapering to a point
            hw_m = 0.0196 * (1.0 - t) ** 0.80 * (1.0 - 0.06 * t) + 0.0016
            hw_deg = math.degrees(hw_m / r_avg)
            dr = 0.0018 + 0.0050 * t * t + 0.0010 * math.sin(math.pi * t)
            rad_local = _ell(az, 1.0, 1.0); rad_local[2] = 0.0
            radw = RM @ rad_local; radw /= np.linalg.norm(radw)
            pair = []
            for sgn in (-1.0, 1.0):
                p = _ell(az + sgn * hw_deg, RX + dr, RY + dr); p[2] = z
                pair.append(W(p))
            vs += [pair[0] - radw * 0.0015, pair[1] - radw * 0.0015, pair[0] + radw * 0.0015, pair[1] + radw * 0.0015]
        fs = []
        for i in range(ns - 1):
            a = i * 4; b = (i + 1) * 4
            fs += [(a + 0, a + 1, b + 1, b + 0), (a + 2, b + 2, b + 3, a + 3), (a + 0, b + 0, b + 2, a + 2), (a + 1, a + 3, b + 3, b + 1)]
        fs += [(0, 2, 3, 1), ((ns - 1) * 4, (ns - 1) * 4 + 1, (ns - 1) * 4 + 3, (ns - 1) * 4 + 2)]
        mesh('SUNGHOON_Crown_Arch_%d' % k, vs, fs, gold)
        tipw = W(np.array([*(_ell(az, RX + 0.0018 + 0.0050, RY + 0.0018 + 0.0050)[:2]), BH * 0.5 + H_arch + 0.0042]))
        add_sphere('SUNGHOON_Crown_PearlTip_%d' % k, tipw, 0.0052, pearl, segs=20, rings=12)

    for k in range(NA):
        azv = (k + 0.5) * 360.0 / NA + 22.5
        pv = _ell(azv, RX + 0.0018, RY + 0.0018); pv[2] = BH * 0.5 + 0.0038
        add_sphere('SUNGHOON_Crown_PearlValley_%d' % k, W(pv), 0.0038, pearl, segs=16, rings=10)
        az = k * 360.0 / NA + 22.5
        pg = _ell(az, RX + 0.0020, RY + 0.0020); pg[2] = -BH * 0.08
        add_sphere('SUNGHOON_Crown_GemBand_%d' % k, W(pg), 0.0048, gem, scale=(0.80, 0.80, 1.02), segs=18, rings=10, rot_z=math.radians(az))
        pb = _ell(az, RX + 0.0056, RY + 0.0056); pb[2] = BH * 0.5 + 0.0085
        add_sphere('SUNGHOON_Crown_GemArch_%d' % k, W(pb), 0.0044, gem, scale=(0.85, 0.85, 1.55), segs=18, rings=12, rot_z=math.radians(az))
        for sg in (-1.0, 1.0):
            pbd = _ell(az + sg * 9.0, RX + 0.0026, RY + 0.0026); pbd[2] = BH * 0.5 - 0.0025
            add_sphere('SUNGHOON_Crown_Bead_%d_%d' % (k, int(sg)), W(pbd), 0.0024, gold_d, segs=12, rings=8)
    print('  crown objects', len(objs))
    return objs
