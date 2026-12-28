"""Polish-02 localized atlas patch on top of the Polish atlas (no full re-bake):
  P1. collar lining wing islands -> cream fabric with vertical shading gradient + soft folds
  P2. hairline / forehead-top boundary of plated skin polygons -> smooth 4.5 mm ramp to original warm skin / dark hair colour
Run: python patch_atlas.py
"""
import numpy as np, cv2, json, os, time
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
W_ = 'F:/jhcse/recovery_work/'
OUT = W_ + 'polish02/atlas'; os.makedirs(OUT, exist_ok=True)
R = 4096
# ---------- data ----------
d = np.load(W_ + 'src_head.npz'); co, pv, ls, lt, pc = d['co'], d['pv'], d['ls'], d['lt'], d['pc']
uv = d['uv_UVMap']; P = len(ls); V = len(co)
tri = pv[ls[:, None] + np.arange(3)].astype(np.int64)
uvt = uv[ls[:, None] + np.arange(3)].astype(np.float64)
isl = np.load(W_ + 'src_head_islands.npz'); lab, sizes, col_orig = isl['lab'], isl['sizes'], isl['col']
x, y, z = pc[:, 0], pc[:, 1], pc[:, 2]; CX = 0.045
theta = np.arctan2(x - CX, -y); af = np.abs(np.degrees(theta))
LUM = np.array([0.299, 0.587, 0.114], np.float32)
atlas = cv2.imread(W_ + 'polish/bake/atlas_polish_rgb.png')[:, :, ::-1].astype(np.float32) / 255.0
base_atlas = atlas.copy()
atlas_C = cv2.imread(W_ + 'jhcse' if False else W_ + '../jay/sunghoon/work_fix/hands_on/atlas_C.png')[:, :, ::-1].astype(np.float32) / 255.0 if False else cv2.imread('F:/jhcse/jay/sunghoon/work_fix/hands_on/atlas_C.png')[:, :, ::-1].astype(np.float32) / 255.0
orig_up = np.clip(cv2.resize(atlas_C, (R, R), interpolation=cv2.INTER_CUBIC), 0, 1)
sel = np.load(W_ + 'polish/bake/selection_polish3.npz')
W_all = sel['W'].astype(bool); hair_poly = sel['hair_poly'].astype(bool); lowband = sel['lowband'].astype(bool); alpha_old = sel['alpha_poly'].astype(np.float32)
# hair colour plate (from polish plates)
PL = W_ + 'polish/plates/'
sm = json.load(open(PL + 'side_meta.json')); SG = 1600
hair_plate = cv2.imread(PL + 'side_hair.png')[:, :, ::-1].astype(np.float32) / 255.0
rng = np.random.default_rng(7)
noise = ndi.gaussian_filter(rng.standard_normal(hair_plate.shape[:2]).astype(np.float32), sigma=(10.0, 1.2)); noise = (noise - noise.mean()) / (noise.std() + 1e-6)
hair_plate = np.clip(hair_plate * np.clip(1.0 + 0.30 * noise, 0.6, 1.5)[..., None] * 1.08, 0, 1)
def sample_bilinear(img, fx, fy):
    h, w = img.shape[:2]; fx = np.clip(fx, 0, w - 1.001); fy = np.clip(fy, 0, h - 1.001)
    x0 = np.floor(fx).astype(np.int32); y0 = np.floor(fy).astype(np.int32)
    tx = (fx - x0)[..., None].astype(np.float32); ty = (fy - y0)[..., None].astype(np.float32)
    return (img[y0, x0] * (1 - tx) + img[y0, x0 + 1] * tx) * (1 - ty) + (img[y0 + 1, x0] * (1 - tx) + img[y0 + 1, x0 + 1] * tx) * ty
def hair_color(px_, py_, pz_):
    gx = (py_ - sm['y0']) / (sm['y1'] - sm['y0']) * SG - 0.5; gy = (sm['z1'] - pz_) / (sm['z1'] - sm['z0']) * SG - 0.5
    return sample_bilinear(hair_plate, gx, gy)
def ss(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
tuv = uvt.copy(); tuv[:, :, 0] *= R; tuv[:, :, 1] = (1 - tuv[:, :, 1]) * R
tri_co = co[tri].astype(np.float32)
t0 = time.time()
def rasterize(wi, color_fn, bleed=1.0):
    n = 0
    for k in wi:
        a, b, c = tuv[k, 0], tuv[k, 1], tuv[k, 2]
        minx = max(int(np.floor(min(a[0], b[0], c[0]) - bleed - 1)), 0); maxx = min(int(np.ceil(max(a[0], b[0], c[0]) + bleed + 1)), R - 1)
        miny = max(int(np.floor(min(a[1], b[1], c[1]) - bleed - 1)), 0); maxy = min(int(np.ceil(max(a[1], b[1], c[1]) + bleed + 1)), R - 1)
        if maxx < minx or maxy < miny: continue
        xs = np.arange(minx, maxx + 1) + 0.5; ys = np.arange(miny, maxy + 1) + 0.5
        gx, gy = np.meshgrid(xs, ys)
        v0 = b - a; v1 = c - a; v2 = np.stack([gx - a[0], gy - a[1]], -1)
        den = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(den) < 1e-9: continue
        s_ = np.sign(den)
        b1 = (v2[..., 0] * v1[1] - v1[0] * v2[..., 1]) / den; b2 = (v0[0] * v2[..., 1] - v2[..., 0] * v0[1]) / den; b0 = 1 - b1 - b2
        def ed(p0, p1, q0, q1):
            ex, ey = p1[0] - p0[0], p1[1] - p0[1]; L = np.hypot(ex, ey)
            if L < 1e-9: return None
            return ((q0 - p0[0]) * ey - (q1 - p0[1]) * ex) / L
        d0 = ed(c, b, gx, gy) * s_; d1 = ed(a, c, gx, gy) * s_; d2 = ed(b, a, gx, gy) * s_
        if d0 is None or d1 is None or d2 is None: continue
        mask = (d0 >= -bleed) & (d1 >= -bleed) & (d2 >= -bleed)
        if not mask.any(): continue
        bb1 = np.clip(b1, 0, 1); bb2 = np.clip(b2, 0, 1); bb0 = 1 - bb1 - bb2
        for _ in range(2):
            neg = bb0 < 0
            if neg.any(): bb0[neg] = 0; sm_ = bb1[neg] + bb2[neg]; bb1[neg] /= np.maximum(sm_, 1e-9); bb2[neg] /= np.maximum(sm_, 1e-9)
            neg = bb1 < 0
            if neg.any(): bb1[neg] = 0; sm_ = bb0[neg] + bb2[neg]; bb0[neg] /= np.maximum(sm_, 1e-9); bb2[neg] /= np.maximum(sm_, 1e-9)
            neg = bb2 < 0
            if neg.any(): bb2[neg] = 0; sm_ = bb0[neg] + bb1[neg]; bb0[neg] /= np.maximum(sm_, 1e-9); bb1[neg] /= np.maximum(sm_, 1e-9)
        px_ = (bb0 * tri_co[k, 0, 0] + bb1 * tri_co[k, 1, 0] + bb2 * tri_co[k, 2, 0])[mask].astype(np.float32)
        py_ = (bb0 * tri_co[k, 0, 1] + bb1 * tri_co[k, 1, 1] + bb2 * tri_co[k, 2, 1])[mask].astype(np.float32)
        pz_ = (bb0 * tri_co[k, 0, 2] + bb1 * tri_co[k, 1, 2] + bb2 * tri_co[k, 2, 2])[mask].astype(np.float32)
        cols = color_fn(px_, py_, pz_, bb0[mask], bb1[mask], bb2[mask], k)
        iy, ix = np.where(mask); atlas[iy + miny, ix + minx] = cols; n += int(mask.sum())
    return n
# ================= P1: collar lining wings -> cream fabric =================
WING = [6520, 6985, 10271, 10918, 13009, 13524, 13726, 13545]
pm = np.isin(lab, WING)
def fabric_color(px_, py_, pz_, b0_, b1_, b2_, k):
    t = ss(1.383, 1.412, pz_)
    shadow = np.array([0.36, 0.315, 0.275], np.float32); lit = np.array([0.80, 0.735, 0.655], np.float32)
    col = shadow[None, :] * (1 - t[:, None]) + lit[None, :] * t[:, None]
    th = np.arctan2(py_, px_ - CX)
    fold = 0.030 * np.sin(th * 26.0 + pz_ * 31.0) + 0.018 * np.sin(th * 61.0 - pz_ * 47.0) + 0.010 * np.sin(th * 131.0 + pz_ * 95.0)
    col = col * (1.0 + fold[:, None])
    return np.clip(col, 0, 1)
n1 = rasterize(np.where(pm)[0], fabric_color, 1.0)
print('P1 wing fabric texels:', n1, 't=%.1fs' % (time.time() - t0))
# ================= P2: hairline / forehead-top boundary ramp =================
nonW = ~W_all
zone = W_all & (~hair_poly) & (~lowband) & (z > 1.490) & (af < 112.0)
tree_any = cKDTree(pc[nonW])
d_any, idx_any = tree_any.query(pc, k=1)
f_any = 0.0045
a_any = np.clip(d_any / f_any, 0, 1)
# nearest non-W poly is "dark hair" ?
lum = col_orig @ LUM
near_dark = lum[idx_any] < 0.42
alpha_new = np.where(zone, np.minimum(alpha_old, a_any), alpha_old)
use_hair = near_dark
# extend repaint slightly beyond current feathered polys so the new ramp is continuous
repaint = zone & (alpha_new < 0.9995)
print('P2 boundary polys to repaint:', int(repaint.sum()), 'of which near dark:', int((repaint & use_hair).sum()))
# per-vertex alpha & hair selector (area weighted from repainted polys)
wi = np.where(repaint)[0]
p3 = co[tri].astype(np.float64)
area = 0.5 * np.linalg.norm(np.cross(p3[:, 1] - p3[:, 0], p3[:, 2] - p3[:, 0]), axis=1)
vs_ = np.zeros(V); vw_ = np.zeros(V); hs_ = np.zeros(V); hw_ = np.zeros(V)
for c_ in range(3):
    np.add.at(vs_, tri[wi, c_], alpha_new[wi] * area[wi]); np.add.at(vw_, tri[wi, c_], area[wi])
    np.add.at(hs_, tri[wi, c_], use_hair[wi].astype(float) * area[wi]); np.add.at(hw_, tri[wi, c_], area[wi])
valpha = np.where(vw_ > 0, vs_ / np.maximum(vw_, 1e-12), 1.0).astype(np.float32)
vhair = np.where(hw_ > 0, hs_ / np.maximum(hw_, 1e-12), 0.0).astype(np.float32)
def ramp_color(px_, py_, pz_, b0_, b1_, b2_, k):
    ia, ix_ = np.where(np.ones((0, 0))) if False else (None, None)
    return None
def make_ramp(k, mask_idx):
    return None
# rasterize with access to texel coords: custom loop (same as rasterize but uses texel index for orig color)
def rasterize_ramp(wi, bleed=1.0):
    n = 0
    for k in wi:
        a, b, c = tuv[k, 0], tuv[k, 1], tuv[k, 2]
        minx = max(int(np.floor(min(a[0], b[0], c[0]) - bleed - 1)), 0); maxx = min(int(np.ceil(max(a[0], b[0], c[0]) + bleed + 1)), R - 1)
        miny = max(int(np.floor(min(a[1], b[1], c[1]) - bleed - 1)), 0); maxy = min(int(np.ceil(max(a[1], b[1], c[1]) + bleed + 1)), R - 1)
        if maxx < minx or maxy < miny: continue
        xs = np.arange(minx, maxx + 1) + 0.5; ys = np.arange(miny, maxy + 1) + 0.5
        gx, gy = np.meshgrid(xs, ys)
        v0 = b - a; v1 = c - a; v2 = np.stack([gx - a[0], gy - a[1]], -1)
        den = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(den) < 1e-9: continue
        s_ = np.sign(den)
        b1 = (v2[..., 0] * v1[1] - v1[0] * v2[..., 1]) / den; b2 = (v0[0] * v2[..., 1] - v2[..., 0] * v0[1]) / den; b0 = 1 - b1 - b2
        def ed(p0, p1, q0, q1):
            ex, ey = p1[0] - p0[0], p1[1] - p0[1]; L = np.hypot(ex, ey)
            if L < 1e-9: return None
            return ((q0 - p0[0]) * ey - (q1 - p0[1]) * ex) / L
        d0 = ed(c, b, gx, gy) * s_; d1 = ed(a, c, gx, gy) * s_; d2 = ed(b, a, gx, gy) * s_
        if d0 is None or d1 is None or d2 is None: continue
        mask = (d0 >= -bleed) & (d1 >= -bleed) & (d2 >= -bleed)
        if not mask.any(): continue
        bb1 = np.clip(b1, 0, 1); bb2 = np.clip(b2, 0, 1); bb0 = 1 - bb1 - bb2
        for _ in range(2):
            neg = bb0 < 0
            if neg.any(): bb0[neg] = 0; sm_ = bb1[neg] + bb2[neg]; bb1[neg] /= np.maximum(sm_, 1e-9); bb2[neg] /= np.maximum(sm_, 1e-9)
            neg = bb1 < 0
            if neg.any(): bb1[neg] = 0; sm_ = bb0[neg] + bb2[neg]; bb0[neg] /= np.maximum(sm_, 1e-9); bb2[neg] /= np.maximum(sm_, 1e-9)
            neg = bb2 < 0
            if neg.any(): bb2[neg] = 0; sm_ = bb0[neg] + bb1[neg]; bb0[neg] /= np.maximum(sm_, 1e-9); bb1[neg] /= np.maximum(sm_, 1e-9)
        px_ = (bb0 * tri_co[k, 0, 0] + bb1 * tri_co[k, 1, 0] + bb2 * tri_co[k, 2, 0])[mask].astype(np.float32)
        py_ = (bb0 * tri_co[k, 0, 1] + bb1 * tri_co[k, 1, 1] + bb2 * tri_co[k, 2, 1])[mask].astype(np.float32)
        pz_ = (bb0 * tri_co[k, 0, 2] + bb1 * tri_co[k, 1, 2] + bb2 * tri_co[k, 2, 2])[mask].astype(np.float32)
        tv = tri[k]
        ap = (bb0 * valpha[tv[0]] + bb1 * valpha[tv[1]] + bb2 * valpha[tv[2]])[mask].astype(np.float32)
        vh = (bb0 * vhair[tv[0]] + bb1 * vhair[tv[1]] + bb2 * vhair[tv[2]])[mask].astype(np.float32)
        iy, ix = np.where(mask); Y_ = iy + miny; X_ = ix + minx
        plate = base_atlas[Y_, X_]
        orig = orig_up[Y_, X_]
        hc = hair_color(px_, py_, pz_)
        target = orig  # warm original forehead/skin continuation only (no dark-hair mixing here)
        a3 = ap[:, None]
        atlas[Y_, X_] = target * (1 - a3) + plate * a3
        n += int(mask.sum())
    return n
n2 = rasterize_ramp(wi, 1.0)
print('P2 ramp texels:', n2, 't=%.1fs' % (time.time() - t0))
out = (np.clip(atlas, 0, 1)[:, :, ::-1] * 255 + 0.5).astype(np.uint8)
cv2.imwrite(OUT + '/atlas_polish02_rgb.png', out)
print('PATCH_DONE', OUT + '/atlas_polish02_rgb.png')
