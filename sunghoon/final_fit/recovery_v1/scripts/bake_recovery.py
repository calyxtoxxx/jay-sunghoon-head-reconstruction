"""Recovery bake: rewrite skin texels of the Flow head's UV atlas from clean reference plates.
Run: python bake_recovery.py [config.json]
Outputs: atlas 4096 png, selection npz, stats json.
"""
import numpy as np, cv2, json, os, sys, time
from scipy.spatial import cKDTree
OUT = 'F:/jhcse/recovery_work/bake'; os.makedirs(OUT, exist_ok=True)
cfg = {
    'atlas_res': 4096,
    'z_lo': 1.392, 'z_hi': 1.560, 'af_max': 112.0,
    'ear_y': [-0.020, 0.028], 'ear_z': [1.460, 1.5225], 'ear_xoff': [0.050, 0.125], 'temple_z': 1.523,
    'protrude': 0.0028, 'side_grid_th': 2.5, 'side_grid_z': 0.005, 'side_dilate_th': 2, 'side_dilate_z': 2,
    'front_start': 64.0, 'front_end': 78.0,
    'left_mode': 'mirror',      # 'mirror' | 'front'
    'adj_radius': 0.008, 'adj_min_af': 46.0,
    'island_skin_frac': 0.25,
    'cx': 0.045, 'cy': 0.0,
    'bleed_px': 0.9,
}
if len(sys.argv) > 1: cfg.update(json.load(open(sys.argv[1])))
R = cfg['atlas_res']; CX, CY = cfg['cx'], cfg['cy']
d = np.load('F:/jhcse/recovery_work/src_head.npz')
co, pv, ls, lt, pn, pc, uv = d['co'], d['pv'], d['ls'], d['lt'], d['pn'], d['pc'], d['uv_UVMap']
P = len(ls)
tri = pv[ls[:, None] + np.arange(3)].astype(np.int64)
uvt = uv[ls[:, None] + np.arange(3)].astype(np.float64)
isl = np.load('F:/jhcse/recovery_work/src_head_islands.npz')
lab, sizes, col_orig = isl['lab'], isl['sizes'], isl['col']
atlas_C = cv2.imread('F:/jhcse/jay/sunghoon/work_fix/hands_on/atlas_C.png')[:, :, ::-1].astype(np.float32) / 255.0
print('loaded', P, 'atlas_C', atlas_C.shape)
# ---------- per-poly attributes ----------
x, y, z = pc[:, 0], pc[:, 1], pc[:, 2]
theta = np.arctan2(x - CX, -(y - CY)); af = np.abs(np.degrees(theta))
lum = col_orig @ np.array([0.299, 0.587, 0.114], np.float32)
Rc, Gc, Bc = col_orig[:, 0], col_orig[:, 1], col_orig[:, 2]
origskin = (lum > 0.36) & (Rc > 0.52) & (Gc > 0.40) & (Rc >= Gc - 0.02) & ((Rc - Bc) > 0.045)
# front oval alpha
fm = json.load(open('F:/jhcse/recovery_work/plates/front_meta.json'))
fo = np.load('F:/jhcse/recovery_work/plates/front_oval_alpha.npy')
F = fm['F']
fx = np.clip(((x - fm['x0']) / (fm['x1'] - fm['x0']) * F).astype(int), 0, F - 1)
fy = np.clip(((fm['z1'] - z) / (fm['z1'] - fm['z0']) * F).astype(int), 0, F - 1)
inside = fo[fy, fx] > 0.5
seed_poly = inside | origskin
# island skin fraction
cnt = np.bincount(lab, minlength=sizes.shape[0]).astype(np.float64)
sd = np.bincount(lab, weights=seed_poly.astype(np.float64), minlength=sizes.shape[0])
isl_frac = sd / np.maximum(cnt, 1)
isl_skin = isl_frac[lab] >= cfg['island_skin_frac']
in_region = (z > cfg['z_lo']) & (z < cfg['z_hi']) & (af < cfg['af_max'])
# ---- ear box: every polygon inside the ear volume (all islands) ----
in_ear = in_region & (y > cfg['ear_y'][0]) & (y < cfg['ear_y'][1]) & (z > cfg['ear_z'][0]) & (z < cfg['ear_z'][1]) & (np.abs(x - CX) > cfg['ear_xoff'][0]) & (np.abs(x - CX) < cfg['ear_xoff'][1])
# ---- front zone (af <= adj_min_af): skin islands with seed evidence ----
W_front = in_region & isl_skin & seed_poly & (af <= cfg['adj_min_af'])
# ---- side zone (af > adj_min_af): iterative skin growth; protruding dark strands are hair and stay ----
side_zone = in_region & (af > cfg['adj_min_af']) & (~in_ear)
bright_skin = (lum > 0.45) & (Rc > 0.58) & (Gc > 0.44) & ((Rc - Bc) < 0.38) & ((Gc - Bc) < 0.25)
th_bin = cfg['side_grid_th']; z_bin = cfg['side_grid_z']
TH_LO, TH_HI = -115.0, 115.0; Z_LO_G, Z_HI_G = 1.385, 1.565
nth = int(round((TH_HI - TH_LO) / th_bin)); nz = int(round((Z_HI_G - Z_LO_G) / z_bin))
thd = np.degrees(theta)
tia = np.clip(((thd - TH_LO) / th_bin).astype(int), 0, nth - 1); zia = np.clip(((z - Z_LO_G) / z_bin).astype(int), 0, nz - 1)
from scipy import ndimage as ndi
size = (2 * cfg['side_dilate_z'] + 1, 2 * cfg['side_dilate_th'] + 1)
r_poly = np.hypot(x - CX, y - CY)
skin_set = (W_front | (seed_poly & isl_skin)) & (~in_ear) & (z > cfg['z_lo'] - 0.01) & (z < cfg['z_hi'] + 0.01)
tree = cKDTree(pc[seed_poly & isl_skin])
near_seed = tree.query(pc, k=1, distance_upper_bound=0.014)[0] < 0.014
protruding = np.zeros(P, bool)
for it in range(10):
    rgrid = np.full((nz, nth), -1.0, np.float32)
    si = np.where(skin_set)[0]
    np.maximum.at(rgrid, (zia[si], tia[si]), r_poly[si])
    rref = ndi.maximum_filter(rgrid, size=size, mode='nearest')
    valid = ndi.maximum_filter((rgrid >= 0).astype(np.uint8), size=size, mode='nearest') > 0
    r_ref_poly = np.where(valid, rref, -1.0)[zia, tia]
    protruding = side_zone & (r_ref_poly > 0) & (r_poly > r_ref_poly + cfg['protrude'])
    cand = side_zone & (~skin_set) & (~protruding) & (r_ref_poly > 0)
    add = cand & (bright_skin | ((z < cfg['temple_z']) & (isl_skin | near_seed)))
    n_new = int(add.sum())
    if n_new == 0: break
    skin_set |= add
    print('  side growth iter', it, 'added', n_new)
W_side = side_zone & skin_set
# pale/cool raised skin shards on the cheek (Flow surface wrinkles) are skin, not hair: overwrite close-standing pale protrusions
W_shard = side_zone & protruding & bright_skin & ((Gc - Bc) < 0.085) & (r_ref_poly > 0) & ((r_poly - r_ref_poly) < 0.015)
W = W_front | W_side | W_shard | in_ear
print('W breakdown: front', int(W_front.sum()), 'side', int(W_side.sum()), 'shard', int(W_shard.sum()), 'ear', int(in_ear.sum()), 'protruding-kept', int((protruding & ~in_ear & side_zone & ~W_shard).sum()))
dist = np.zeros(P, np.float32)
print('W breakdown: front', int(W_front.sum()), 'side', int(W_side.sum()), 'ear', int(in_ear.sum()), 'protruding-kept', int(protruding.sum()))
print('W polys', int(W.sum()), 'of total', P)
print('W z', z[W].min(), z[W].max(), 'af', af[W].min(), af[W].max())
# ---------- reference plates ----------
front = cv2.imread('F:/jhcse/recovery_work/plates/front_rgb.png')[:, :, ::-1].astype(np.float32) / 255.0
sm = json.load(open('F:/jhcse/recovery_work/plates/side_meta.json'))
side = cv2.imread('F:/jhcse/recovery_work/plates/side_rgb.png')[:, :, ::-1].astype(np.float32) / 255.0
side_flip = cv2.imread('F:/jhcse/recovery_work/plates/side_rgb_left.png')[:, :, ::-1].astype(np.float32) / 255.0
FH, FW = front.shape[:2]; SG = side.shape[0]

def sample_bilinear(img, fx, fy):
    h, w = img.shape[:2]
    fx = np.clip(fx, 0, w - 1.001); fy = np.clip(fy, 0, h - 1.001)
    x0 = np.floor(fx).astype(np.int32); y0 = np.floor(fy).astype(np.int32)
    tx = (fx - x0)[..., None].astype(np.float32); ty = (fy - y0)[..., None].astype(np.float32)
    a = img[y0, x0]; b = img[y0, x0 + 1]; c = img[y0 + 1, x0]; e = img[y0 + 1, x0 + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + e * tx) * ty

def ss(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def face_color(px, py, pz):
    th = np.arctan2(px - CX, -(py - CY)); afd = np.abs(np.degrees(th))
    # front plate
    ffx = (px - fm['x0']) / (fm['x1'] - fm['x0']) * FW - 0.5
    ffy = (fm['z1'] - pz) / (fm['z1'] - fm['z0']) * FH - 0.5
    cf = sample_bilinear(front, ffx, ffy)
    # side plate: right side (theta<0) uses side; left side uses flipped according to cfg
    gx = (py - sm['y0']) / (sm['y1'] - sm['y0']) * SG - 0.5
    gy = (sm['z1'] - pz) / (sm['z1'] - sm['z0']) * SG - 0.5
    wS = ss(cfg['front_start'], cfg['front_end'], afd)
    if cfg['left_mode'] == 'front':
        wS = np.where(th > 0, 0.0, wS)
        cs = sample_bilinear(side, gx, gy)
    else:
        idx_neg = th < 0
        cs = np.zeros_like(cf)
        if idx_neg.any(): cs[idx_neg] = sample_bilinear(side, gx[idx_neg], gy[idx_neg])
        if (~idx_neg).any(): cs[~idx_neg] = sample_bilinear(side_flip, gx[~idx_neg], gy[~idx_neg])
    wS = wS.astype(np.float32)[:, None]
    return cf * (1 - wS) + cs * wS

# ---------- atlas rasterization ----------
t0 = time.time()
atlas = cv2.resize(atlas_C, (R, R), interpolation=cv2.INTER_CUBIC)
atlas = np.clip(atlas, 0, 1)
wi = np.where(W)[0]
bleed = cfg['bleed_px']
tuv = uvt[wi].copy()
tuv[:, :, 0] *= R; tuv[:, :, 1] = (1 - tuv[:, :, 1]) * R  # texel coords (x=col, y=row)
tri_co = co[tri[wi]].astype(np.float32)
written = np.zeros((R, R), bool)
for k in range(len(wi)):
    a = tuv[k, 0]; b = tuv[k, 1]; c = tuv[k, 2]
    minx = int(np.floor(min(a[0], b[0], c[0]) - bleed - 1)); maxx = int(np.ceil(max(a[0], b[0], c[0]) + bleed + 1))
    miny = int(np.floor(min(a[1], b[1], c[1]) - bleed - 1)); maxy = int(np.ceil(max(a[1], b[1], c[1]) + bleed + 1))
    minx = max(minx, 0); miny = max(miny, 0); maxx = min(maxx, R - 1); maxy = min(maxy, R - 1)
    if maxx < minx or maxy < miny: continue
    xs = np.arange(minx, maxx + 1) + 0.5; ys = np.arange(miny, maxy + 1) + 0.5
    gx, gy = np.meshgrid(xs, ys)
    v0 = b - a; v1 = c - a; v2 = np.stack([gx - a[0], gy - a[1]], -1)
    den = v0[0] * v1[1] - v1[0] * v0[1]
    if abs(den) < 1e-9:
        # degenerate UV triangle: splat at centroid
        cen = (a + b + c) / 3.0; col_ = np.array((min(max(int(cen[0]), 0), R - 1), min(max(int(cen[1]), 0), R - 1)))
        continue
    b1 = (v2[..., 0] * v1[1] - v1[0] * v2[..., 1]) / den
    b2 = (v0[0] * v2[..., 1] - v2[..., 0] * v0[1]) / den
    b0 = 1 - b1 - b2
    # signed distances to edges in texel units
    def edge_dist(p0, p1, q0, q1):
        ex, ey = p1[0] - p0[0], p1[1] - p0[1]; L = np.hypot(ex, ey)
        if L < 1e-9: return None
        return ((q0 - p0[0]) * ey - (q1 - p0[1]) * ex) / L  # signed (sign depends orientation)
    s = np.sign(den)
    inside_mask = (b0 * s >= 0) & (b1 * s >= 0) & (b2 * s >= 0)
    if bleed > 0:
        d0 = edge_dist(c, b, gx, gy) * s; d1 = edge_dist(a, c, gx, gy) * s; d2 = edge_dist(b, a, gx, gy) * s
        # d_i positive inside if consistent; just use >= -bleed
        cover = (d0 >= -bleed) & (d1 >= -bleed) & (d2 >= -bleed)
        if not cover.any():
            cover = inside_mask
            if not cover.any():
                continue
        mask = cover
        bb1 = np.clip(b1, 0, 1); bb2 = np.clip(b2, 0, 1); bb0 = 1 - bb1 - bb2
        neg = bb0 < 0
        if neg.any():
            bb0[neg] = 0; sm_ = bb1[neg] + bb2[neg]; bb1[neg] /= np.maximum(sm_, 1e-9); bb2[neg] /= np.maximum(sm_, 1e-9)
        neg = bb1 < 0
        if neg.any():
            bb1[neg] = 0; sm_ = bb0[neg] + bb2[neg]; bb0[neg] /= np.maximum(sm_, 1e-9); bb2[neg] /= np.maximum(sm_, 1e-9)
        neg = bb2 < 0
        if neg.any():
            bb2[neg] = 0; sm_ = bb0[neg] + bb1[neg]; bb0[neg] /= np.maximum(sm_, 1e-9); bb1[neg] /= np.maximum(sm_, 1e-9)
    else:
        mask = inside_mask
        bb0, bb1, bb2 = b0, b1, b2
    if not mask.any(): continue
    px = (bb0 * tri_co[k, 0, 0] + bb1 * tri_co[k, 1, 0] + bb2 * tri_co[k, 2, 0])[mask]
    py = (bb0 * tri_co[k, 0, 1] + bb1 * tri_co[k, 1, 1] + bb2 * tri_co[k, 2, 1])[mask]
    pz = (bb0 * tri_co[k, 0, 2] + bb1 * tri_co[k, 1, 2] + bb2 * tri_co[k, 2, 2])[mask]
    cols = face_color(px.astype(np.float32), py.astype(np.float32), pz.astype(np.float32))
    iy, ix = np.where(mask)
    atlas[iy + miny, ix + minx] = cols
    written[iy + miny, ix + minx] = True
    if k % 50000 == 0: print('  tri', k, '/', len(wi), 't=%.1f' % (time.time() - t0), flush=True)
print('raster done in %.1fs, written texels %d (%.2f%%)' % (time.time() - t0, written.sum(), 100.0 * written.mean()))
out = (np.clip(atlas, 0, 1)[:, :, ::-1] * 255 + 0.5).astype(np.uint8)
cv2.imwrite(OUT + '/atlas_recovery_rgb.png', out)
np.savez_compressed(OUT + '/selection.npz', W=W, af=af, theta=theta, dist=dist, inside=inside, origskin=origskin, isl_skin=isl_skin)
json.dump({'cfg': cfg, 'W_polys': int(W.sum()), 'written_texels': int(written.sum())}, open(OUT + '/bake_stats.json', 'w'), indent=1)
print('BAKE_DONE', OUT)
