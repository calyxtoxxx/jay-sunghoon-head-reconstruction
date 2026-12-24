"""Jay v5 hair: snug scalp under-layer + dense layered lock geometry fitted to the turnaround silhouettes.
All geometry, no cards, no alpha textures. Coordinates in MPFB head metres (+Z up, faces -Y).
"""
import os, sys, math, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'shared'))
import head_common as H
from head_common import smoothstep

def _vertex_normals(co, faces):
    vn = np.zeros_like(co)
    for f in faces:
        if len(f) < 3: continue
        v0, v1, v2 = co[f[0]], co[f[1]], co[f[2]]
        n = np.cross(v1 - v0, v2 - v0)
        for i in f: vn[i] += n
    ln = np.linalg.norm(vn, axis=1, keepdims=True); vn = vn / (ln + 1e-12)
    return vn

def scalp_boundary(x, y):
    ax = np.abs(x)
    return 1.507 - 0.155 * smoothstep(-0.085, 0.045, y) - 0.022 * smoothstep(0.045, 0.080, ax)

def make_scalp_cap(co, faces, col, mat, offset=0.0080, name='JAY_Hair_ScalpCap'):
    vn = _vertex_normals(co, faces)
    zb = scalp_boundary(co[:, 0], co[:, 1])
    keep_v = co[:, 2] > (zb - 0.003)
    keep_f = [f for f in faces if all(keep_v[i] for i in f)]
    used = sorted({i for f in keep_f for i in f}); old2new = {o: n for n, o in enumerate(used)}
    nco = co[used].copy(); z = nco[:, 2]
    off = offset * (0.70 + 0.30 * smoothstep(1.46, 1.53, z)) + 0.0025 * smoothstep(1.50, 1.535, z)
    nco = nco + vn[used] * off[:, None]
    nf = [tuple(old2new[i] for i in f) for f in keep_f]
    ob = H.make_mesh_object(name, nco, nf, col, smooth=True, mat=mat)
    H.add_subsurf(ob, 1)
    return ob

def _upvec(up, P):
    n = len(P)
    if not isinstance(up, str):
        return np.tile(np.array(up, float), (n, 1))
    if up == 'radial':
        c = np.array([0.0, -0.008, 1.458]); return P - c
    if up == 'front':
        return np.stack([P[:, 0] * 0.45, -np.ones(n), (P[:, 2] - 1.46) * 0.5], axis=1)
    if up == 'back':
        return np.stack([P[:, 0] * 0.5, np.ones(n), (P[:, 2] - 1.46) * 0.3], axis=1)
    if up == 'side':
        sgn = 1.0 if P[-1, 0] >= 0 else -1.0
        return np.stack([np.full(n, sgn), np.zeros(n), np.full(n, 0.25)], axis=1)
    return np.tile(np.array((0, 0, 1), float), (n, 1))

def _wscale(n, width, thickness, profile=None):
    """Optional explicit width/thickness profile arrays. If scalar, leave scalar (auto taper in ribbon_mesh)."""
    return width, thickness

def _lock(col, mat, name, points, width, thickness, up=(0, -1, 0.2), samples=26, cross=7, ridge=0.42, taper=True, roll=None, wprofile=None, tprofile=None):
    P = H.catmull_rom(points, samples)
    upv = _upvec(up, P)
    tang = np.gradient(P, axis=0)
    side = np.cross(tang, upv)
    W = width; T = thickness
    if wprofile is not None:
        W = np.asarray(width, float) * np.interp(np.linspace(0, 1, samples), np.linspace(0, 1, len(wprofile)), wprofile)
        T = np.asarray(thickness, float) * np.interp(np.linspace(0, 1, samples), np.linspace(0, 1, len(tprofile)), tprofile)
        taper = False
    verts, faces = H.ribbon_mesh(P, W, T, normals=side, cross=cross, ridge=ridge, taper=taper, roll=roll)
    return H.make_mesh_object(name, verts, faces, col, smooth=True, mat=mat)

def build_hair(co, faces, col, hair_mat):
    rng = random.Random(20261224)
    objs = [make_scalp_cap(co, faces, col, hair_mat)]
    def add(nm, pts, w, t, up, samples=28, cross=7, ridge=0.40, wprofile=None, tprofile=None):
        objs.append(_lock(col, hair_mat, 'JAY_Hair_' + nm, pts, w, t, up=up, samples=samples, cross=cross, ridge=ridge, wprofile=wprofile, tprofile=tprofile))

    # ============================================================ crown roof (dense, overlapping, no heart-shaped gap)
    # two layers of roof locks sweeping from a shallow side part across the top toward the sides/back
    for layer in range(2):
        for s in (-1, 1):
            row_defs = [
                # (y_root, z_root, x_tip, y_tip, z_tip, z_mid_bulge, width)
                (-0.112, 1.518, 0.099, -0.060, 1.492, 0.011, 0.0170),
                (-0.088, 1.537, 0.103, -0.030, 1.482, 0.010, 0.0175),
                (-0.060, 1.546, 0.105, 0.004, 1.476, 0.009, 0.0175),
                (-0.030, 1.550, 0.104, 0.038, 1.472, 0.008, 0.0175),
                (0.002, 1.552, 0.098, 0.064, 1.462, 0.006, 0.0170),
                (0.030, 1.546, 0.088, 0.076, 1.448, 0.004, 0.0160),
            ]
            for k, (yr, zr, xt, yt, zt, zb, w) in enumerate(row_defs):
                if layer == 1 and k in (5,): continue
                offx = 0.0035 * layer
                offz = 0.0035 * layer
                root = (s * (0.003 + 0.003 * layer), yr, zr + 0.001 * layer)
                # intermediate points hug the dome: x rises fast, z peaks around mid
                p1 = (s * (0.028 + offx), yr - 0.010, zr + zb + offz)
                p2 = (s * (0.060 + offx), yr + 0.004 * k, zr + zb * 1.05 + offz - 0.010)
                p3 = (s * (0.085 + offx), yr + 0.35 * (yt - yr), (zr + zt) * 0.5 + zb * 0.55 + offz)
                p4 = (s * (xt + offx * 0.5), yt, zt)
                add(f'Roof_{layer}_{s}_{k}', [root, p1, p2, p3, p4], w, 0.0068, 'radial', samples=26, cross=7, ridge=0.36)
    # fine surface strands riding over the crown to break up the smooth lock surfaces
    crown_rows = [(-0.108, 1.520, 0.094, -0.058, 1.494, 0.011), (-0.082, 1.537, 0.100, -0.030, 1.484, 0.010),
                  (-0.056, 1.546, 0.102, 0.004, 1.478, 0.009), (-0.028, 1.550, 0.100, 0.038, 1.474, 0.008),
                  (0.002, 1.552, 0.094, 0.064, 1.464, 0.006), (0.030, 1.546, 0.084, 0.076, 1.450, 0.004)]
    for s in (-1, 1):
        for k, (yr, zr, xt, yt, zt, zb) in enumerate(crown_rows):
            for q in range(2):
                j = lambda a: rng.uniform(-a, a)
                rx = s * (0.004 + 0.010 * q) + j(0.003)
                pts = [(rx, yr + j(0.003), zr + j(0.002)),
                       (s * (0.028 + 0.012 * q) + j(0.003), yr - 0.010 + j(0.003), zr + zb + 0.0035 + j(0.0015)),
                       (s * (0.060 + 0.010 * q), yr + 0.004 * k + 0.003 * q, zr + zb * 1.05 - 0.005 + j(0.0015)),
                       (s * (0.086 + 0.006 * q), yr + 0.35 * (yt - yr), (zr + zt) * 0.5 + zb * 0.62 + j(0.002)),
                       (s * (xt + 0.002 * q + j(0.003)), yt + j(0.003), zt + 0.004 * q + j(0.003))]
                add(f'CrownStrand_{s}_{k}_{q}', pts, rng.uniform(0.0022, 0.0034), 0.0015, 'radial', samples=24, cross=5, ridge=0.5)

    # centre-crossing top locks to eliminate any visible parting seam on the crown
    for i, (s, yr) in enumerate([(-1, -0.092), (-1, -0.048), (-1, -0.004), (1, -0.070), (1, -0.022), (1, 0.020)]):
        pts = [(s * 0.010, yr, 1.538 + 0.004 * (i % 2)),
               (-s * 0.014, yr - 0.004, 1.551 + 0.002 * (i % 2)),
               (-s * 0.045, yr + 0.006, 1.554),
               (-s * 0.078, yr + 0.020, 1.536),
               (-s * 0.102, yr + 0.040, 1.506)]
        add(f'CrownCross_{i}', pts, 0.0155, 0.0060, 'radial', samples=26, cross=7, ridge=0.38)

    # centre top locks covering the crown seam so the top silhouette reads as one rounded mass
    for i, (x0, yr0, yr1) in enumerate([(-0.006, -0.116, 0.048), (0.004, -0.108, 0.052), (-0.002, -0.070, 0.060), (0.012, -0.040, 0.062)]):
        pts = [(x0, yr0, 1.516 + 0.004 * (i % 2)), (x0 * 0.6, yr0 + 0.026, 1.545 + 0.004), (x0 * 0.3, (yr0 + yr1) * 0.5, 1.555 + 0.002 * (i % 2)), (x0 * 0.8, yr1 - 0.006, 1.548), (x0 * 1.4, yr1 + 0.010, 1.520)]
        add(f'CrownCentre_{i}', pts, 0.0220, 0.0052, 'radial', samples=26, cross=7, ridge=0.38)

    # ============================================================ front curtain fringe (hand-shaped guide locks + thin wisps)
    # roots at the front hairline / part; shapes taken from front and side reference silhouettes
    fringe_main = [
        # viewer-left (x<0)
        ('FL_wisp_in',  [(-0.006, -0.122, 1.512), (-0.016, -0.140, 1.502), (-0.028, -0.149, 1.484), (-0.037, -0.148, 1.462), (-0.041, -0.143, 1.442)], 0.0050, 0.0026, 'front'),
        ('FL_curtain_a',[(0.006, -0.123, 1.513), (-0.016, -0.141, 1.511), (-0.042, -0.150, 1.499), (-0.060, -0.150, 1.472), (-0.067, -0.145, 1.444), (-0.064, -0.136, 1.416)], 0.0105, 0.0042, 'front'),
        ('FL_curtain_b',[(0.007, -0.121, 1.515), (-0.018, -0.138, 1.517), (-0.048, -0.145, 1.507), (-0.073, -0.140, 1.485), (-0.085, -0.129, 1.455), (-0.085, -0.117, 1.425)], 0.0115, 0.0045, 'front'),
        ('FL_curtain_c',[(0.010, -0.119, 1.516), (-0.020, -0.135, 1.519), (-0.056, -0.139, 1.511), (-0.086, -0.129, 1.491), (-0.101, -0.111, 1.463), (-0.103, -0.095, 1.439)], 0.0110, 0.0043, 'front'),
        ('FL_flick',    [(0.014, -0.115, 1.517), (-0.026, -0.129, 1.521), (-0.067, -0.128, 1.507), (-0.096, -0.109, 1.481), (-0.112, -0.085, 1.457), (-0.116, -0.067, 1.445)], 0.0105, 0.0041, 'front'),
        ('FL_wisp_mid', [(0.003, -0.127, 1.511), (-0.024, -0.148, 1.504), (-0.046, -0.153, 1.484), (-0.055, -0.150, 1.463), (-0.053, -0.145, 1.445)], 0.0040, 0.0022, 'front'),
        # viewer-right (x>0)
        ('FR_wisp_in',  [(0.007, -0.122, 1.512), (0.016, -0.141, 1.501), (0.027, -0.149, 1.483), (0.035, -0.148, 1.462), (0.038, -0.143, 1.444)], 0.0048, 0.0025, 'front'),
        ('FR_curtain_a',[(0.006, -0.123, 1.513), (0.021, -0.142, 1.510), (0.045, -0.151, 1.498), (0.062, -0.150, 1.472), (0.068, -0.145, 1.444), (0.064, -0.136, 1.417)], 0.0105, 0.0042, 'front'),
        ('FR_curtain_b',[(0.007, -0.121, 1.515), (0.022, -0.138, 1.517), (0.052, -0.145, 1.506), (0.075, -0.140, 1.484), (0.085, -0.128, 1.454), (0.083, -0.116, 1.426)], 0.0115, 0.0045, 'front'),
        ('FR_curtain_c',[(0.010, -0.119, 1.516), (0.024, -0.135, 1.519), (0.060, -0.139, 1.511), (0.088, -0.129, 1.491), (0.101, -0.110, 1.463), (0.101, -0.094, 1.439)], 0.0110, 0.0043, 'front'),
        ('FR_flick',    [(0.014, -0.115, 1.517), (0.030, -0.129, 1.521), (0.070, -0.128, 1.507), (0.098, -0.109, 1.481), (0.113, -0.085, 1.458), (0.117, -0.067, 1.446)], 0.0105, 0.0041, 'front'),
        ('FR_wisp_mid', [(0.004, -0.127, 1.511), (0.026, -0.148, 1.504), (0.046, -0.153, 1.484), (0.053, -0.149, 1.466), (0.050, -0.144, 1.450)], 0.0038, 0.0021, 'front'),
    ]
    for nm, pts, w, t, up in fringe_main:
        add(nm, pts, w, t, up, samples=28, cross=7, ridge=0.44)
    # short thin overlay strands that sit on top of the curtain (kept outside the central forehead/brow window)
    for s in (-1, 1):
        for i in range(5):
            u = i / 4.0
            tx = (0.050 + 0.050 * u + rng.uniform(-0.004, 0.004))
            tz = 1.458 - 0.020 * u + rng.uniform(-0.008, 0.008)
            ty = -0.150 + 0.030 * u
            j = lambda a: rng.uniform(-a, a)
            pts = [(s * 0.010 + j(0.003), -0.124 + j(0.002), 1.513 + j(0.002)),
                   (s * 0.030 + j(0.002), -0.143 + j(0.002), 1.511 + j(0.002)),
                   (s * (0.45 * tx + 0.012), -0.153 + 0.018 * u, 1.499 + j(0.002)),
                   (s * (0.80 * tx), ty + j(0.002), (1.495 + tz) * 0.5 + j(0.002)),
                   (s * tx, ty - 0.004, tz)]
            add(f'FringeOverlay_{s}_{i}', pts, rng.uniform(0.0030, 0.0044), rng.uniform(0.0017, 0.0022), 'front', samples=26, cross=5, ridge=0.5)

    # ============================================================ side / temple / ear layers (2 layers each side)
    for layer in range(2):
        for s in (-1, 1):
            for k in range(6):
                f = k / 5.0  # 0 temple/front, 1 behind ear
                y0 = -0.062 + 0.100 * f + rng.uniform(-0.004, 0.004)
                z0 = 1.506 - 0.028 * f + rng.uniform(-0.004, 0.004) + 0.002 * layer
                xb = 0.058 + 0.006 * f + 0.003 * layer
                outx = 0.043 + 0.006 * layer + rng.uniform(-0.004, 0.004)
                drop = 0.054 + 0.034 * f + rng.uniform(0.0, 0.018) + 0.004 * layer
                tip = (s * (xb + outx + 0.008), y0 + 0.020 + 0.014 * f + rng.uniform(-0.006, 0.006), z0 - drop)
                pts = [(s * 0.045, y0, z0 + 0.010), (s * (xb + 0.014), y0 - 0.004, z0), (s * (xb + outx * 0.72), y0 + 0.006, z0 - drop * 0.38),
                       (s * (xb + outx), y0 + 0.014, z0 - drop * 0.72), tip]
                add(f'Side_{layer}_{s}_{k}', pts, rng.uniform(0.0105, 0.0135), 0.0048, (s, 0, 0.28), samples=24, cross=7, ridge=0.42)
    # sideburn strands in front of ears (short, hugging the temple)
    for s in (-1, 1):
        for k in range(3):
            y0 = -0.066 + 0.006 * k
            pts = [(s * 0.067, y0, 1.486), (s * 0.074, y0 - 0.006, 1.462), (s * 0.077, y0 - 0.008, 1.436), (s * 0.075, y0 - 0.002, 1.410 - 0.006 * k), (s * 0.071, y0 + 0.008, 1.392 - 0.004 * k)]
            add(f'Sideburn_{s}_{k}', pts, 0.0055 - 0.0008 * k, 0.0027, (s, -0.2, 0.25), samples=22, cross=5, ridge=0.45)
    # outer flicked flicks at ear level (visible in front silhouette)
    for s in (-1, 1):
        for k, (zz, yy, lift) in enumerate([(1.462, -0.034, 0.0), (1.444, -0.014, 0.006), (1.478, 0.010, -0.004)]):
            pts = [(s * 0.066, yy - 0.01, zz + 0.026), (s * 0.085, yy - 0.012, zz + 0.006), (s * 0.097, yy - 0.006, zz - 0.020),
                   (s * 0.106 + lift, yy + 0.004, zz - 0.046), (s * 0.114 + lift, yy + 0.012, zz - 0.062)]
            add(f'EarFlick_{s}_{k}', pts, 0.0095, 0.0042, (s, 0, 0.3), samples=22, cross=7, ridge=0.45)

    # ============================================================ back / occiput layers (3 overlapping layers + nape layer)
    for layer in range(3):
        n = 9
        for i in range(n):
            x0 = -0.072 + 0.144 * i / (n - 1) + rng.uniform(-0.004, 0.004)
            s = 1.0 if x0 >= 0 else -1.0
            yr = 0.020 + 0.007 * layer + rng.uniform(-0.003, 0.003)
            zr = 1.548 - 0.005 * layer - 0.012 * (abs(x0) / 0.072) + rng.uniform(-0.004, 0.004)
            ymid = 0.059 + 0.007 * layer + rng.uniform(-0.003, 0.003)
            ztip = 1.402 - 0.006 * layer + rng.uniform(-0.020, 0.018)
            xtip = x0 * (1.12 + 0.04 * layer) + rng.uniform(-0.006, 0.006)
            pts = [(x0 * 0.38, yr, zr),
                   (x0 * 0.78, yr + 0.016, zr - 0.014),
                   (x0 * 1.02, ymid, 1.500 - 0.006 * layer),
                   (x0 * 1.12 + 0.002 * layer, ymid + 0.007, 1.455 - 0.004 * layer),
                   (x0 * 1.16 + 0.004 * layer, ymid + 0.004, 1.422 - 0.005 * layer),
                   (xtip, ymid + 0.010 + 0.004 * (i % 2), ztip)]
            add(f'Back_{layer}_{i:02d}', pts, rng.uniform(0.0135, 0.0170), 0.0052, 'back', samples=26, cross=7, ridge=0.40)
    # lower nape layer (shorter, flicking out)
    for layer in range(2):
        n = 8
        for i in range(n):
            x0 = -0.058 + 0.116 * i / (n - 1) + rng.uniform(-0.004, 0.004)
            s = 1.0 if x0 >= 0 else -1.0
            ztip = 1.348 + rng.uniform(0.0, 0.018)
            pts = [(x0 * 0.88, 0.044 + 0.006 * layer, 1.466 + 0.004 * layer),
                   (x0 * 1.04, 0.053 + 0.006 * layer, 1.432 + 0.004 * layer),
                   (x0 * 1.11 + 0.002, 0.059 + 0.006 * layer, 1.398 + 0.003 * layer),
                   (x0 * 1.14 + 0.003, 0.060 + 0.006 * layer, 1.366),
                   (x0 * 1.17 + s * 0.006, 0.060 + 0.008 * layer + rng.uniform(-0.003, 0.004), ztip)]
            add(f'Nape_{layer}_{i}', pts, rng.uniform(0.0115, 0.0145), 0.0046, 'back', samples=24, cross=7, ridge=0.42)

    # ============================================================ loose flyaway strands for edge breakup
    flies = [
        ('Fly_TopL', [(-0.060, -0.060, 1.545), (-0.090, -0.056, 1.552), (-0.112, -0.036, 1.532), (-0.121, -0.022, 1.506)], 0.0026, 0.0015, 'radial'),
        ('Fly_TopR', [(0.062, -0.060, 1.545), (0.092, -0.054, 1.551), (0.113, -0.034, 1.532), (0.122, -0.020, 1.506)], 0.0026, 0.0015, 'radial'),
        ('Fly_SideL', [(-0.090, -0.010, 1.475), (-0.110, -0.012, 1.456), (-0.124, -0.006, 1.438), (-0.131, 0.002, 1.424)], 0.0024, 0.0014, 'side'),
        ('Fly_SideR', [(0.090, -0.010, 1.475), (0.110, -0.012, 1.456), (0.124, -0.006, 1.438), (0.131, 0.002, 1.424)], 0.0024, 0.0014, 'side'),
        ('Fly_BackL', [(-0.052, 0.058, 1.480), (-0.076, 0.070, 1.456), (-0.090, 0.080, 1.430), (-0.094, 0.086, 1.404)], 0.0026, 0.0015, 'back'),
        ('Fly_BackR', [(0.050, 0.058, 1.480), (0.074, 0.070, 1.456), (0.088, 0.080, 1.430), (0.092, 0.086, 1.404)], 0.0026, 0.0015, 'back'),
        ('Fly_NapeC', [(0.004, 0.060, 1.414), (-0.004, 0.072, 1.386), (-0.010, 0.080, 1.356), (-0.012, 0.086, 1.326)], 0.0030, 0.0017, 'back'),
        ('Fly_NapeL', [(-0.040, 0.058, 1.420), (-0.060, 0.070, 1.390), (-0.074, 0.078, 1.360), (-0.080, 0.086, 1.338)], 0.0028, 0.0016, 'back'),
        ('Fly_NapeR', [(0.042, 0.058, 1.420), (0.062, 0.070, 1.390), (0.076, 0.078, 1.360), (0.082, 0.086, 1.338)], 0.0028, 0.0016, 'back'),
    ]
    for nm, pts, w, t, up in flies:
        add(nm, pts, w, t, up, samples=20, cross=5, ridge=0.5)
    return objs

