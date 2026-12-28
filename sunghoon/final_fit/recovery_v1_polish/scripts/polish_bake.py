"""Polish bake v2 (geometry-aware): V1 skin bake + ear-island domain + one-sided feathered skin/hair & jaw borders.
Curl micro-shells are DELETED from the mesh in the blend stage and are excluded here (no texels written).
Run: python polish_bake.py
"""
import numpy as np, cv2, json, os, sys, time
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
OUT = 'F:/jhcse/recovery_work/polish/bake'; os.makedirs(OUT, exist_ok=True)
PL = 'F:/jhcse/recovery_work/polish/plates/'
cfg = dict(json.load(open('F:/jhcse/recovery_work/bake/bake_stats.json'))['cfg'])
cfg.update({'ear_hits_min': 40, 'ear_y_max': 0.030, 'ear_z_min': 1.452, 'ear_z_max': 1.524, 'ear_y_min': -0.045,
            'hairband_max_size': 600, 'hairband_af': [46.0, 94.0], 'hairband_z': [1.466, 1.542], 'hairband_y': [-0.070, 0.012],
            'growth_min_island': 600, 'feather_hair': 0.0035, 'feather_lo': 0.007, 'z_lo_band': 1.405, 'feather_hair_zmin': 1.465})
if len(sys.argv) > 1: cfg.update(json.load(open(sys.argv[1])))
R = cfg['atlas_res']; CX, CY = cfg['cx'], cfg['cy']
d = np.load('F:/jhcse/recovery_work/src_head.npz')
co, pv, ls, lt, pn, pc, uv = d['co'], d['pv'], d['ls'], d['lt'], d['pn'], d['pc'], d['uv_UVMap']
P = len(ls); V = len(co)
tri = pv[ls[:, None] + np.arange(3)].astype(np.int64)
uvt = uv[ls[:, None] + np.arange(3)].astype(np.float64)
isl = np.load('F:/jhcse/recovery_work/src_head_islands.npz'); lab, sizes, col_orig = isl['lab'], isl['sizes'], isl['col']
atlas_C = cv2.imread('F:/jhcse/jay/sunghoon/work_fix/hands_on/atlas_C.png')[:, :, ::-1].astype(np.float32) / 255.0
x, y, z = pc[:, 0], pc[:, 1], pc[:, 2]
theta = np.arctan2(x - CX, -(y - CY)); af = np.abs(np.degrees(theta))
LUM = np.array([0.299, 0.587, 0.114], np.float32)
lum = col_orig @ LUM
Rc, Gc, Bc = col_orig[:, 0], col_orig[:, 1], col_orig[:, 2]
origskin = (lum > 0.36) & (Rc > 0.52) & (Gc > 0.40) & (Rc >= Gc - 0.02) & ((Rc - Bc) > 0.045)
# curls (deleted in the blend) from selection_polish.npz produced in the first polish pass
curl_old = np.load(OUT + '/selection_polish.npz')['curl'].astype(bool)  # earlier small-pale-island flag (diagnostic only)
curl = np.zeros(len(pc), bool)
fm = json.load(open(PL + 'front_meta.json')); fo = np.load(PL + 'front_oval_alpha.npy'); F = fm['F']
fx = np.clip(((x - fm['x0']) / (fm['x1'] - fm['x0']) * F).astype(int), 0, F - 1)
fy = np.clip(((fm['z1'] - z) / (fm['z1'] - fm['z0']) * F).astype(int), 0, F - 1)
inside = fo[fy, fx] > 0.5
seed_poly = (inside | origskin) & (~curl)
cnt = np.bincount(lab, minlength=sizes.shape[0]).astype(np.float64)
sd = np.bincount(lab, weights=seed_poly.astype(np.float64), minlength=sizes.shape[0])
isl_skin = (sd / np.maximum(cnt, 1))[lab] >= cfg['island_skin_frac']
in_region_raw = (z > cfg['z_lo']) & (z < cfg['z_hi']) & (af < cfg['af_max'])
in_region = in_region_raw
W_front = in_region & isl_skin & seed_poly & (af <= cfg['adj_min_af'])
# ---- ear islands from tight silhouette raycast ----
eh = np.load('F:/jhcse/recovery_work/polish/ear_hits_tight.npz'); hpoly, hnh = eh['poly'], eh['nhits']
from collections import defaultdict
isl_hits = defaultdict(int)
for p_, n_ in zip(hpoly, hnh): isl_hits[lab[p_]] += int(n_)
ear_isl = np.zeros(len(sizes), bool)
for k, hn in isl_hits.items():
    m = lab == k
    if curl[m].mean() > 0.05: continue
    if hn < cfg['ear_hits_min']: continue
    if y[m].max() > cfg['ear_y_max'] or y[m].min() < cfg['ear_y_min']: continue
    if z[m].min() < cfg['ear_z_min'] or z[m].max() > cfg['ear_z_max']: continue
    ear_isl[k] = True
W_ear = in_region & ear_isl[lab]
print('ear islands:', int(ear_isl.sum()), 'polys', int(W_ear.sum()))
# ---- polish: temple / ear-front crinkle relief (fan curls + sideburn root shells) -> dark hair colour ----
# all SMALL shells inside the band (not ear islands); dark original ones already are hair, pale/grey ones are recoloured
order_ = np.argsort(lab, kind='stable'); ls_ = lab[order_]
st_ = np.searchsorted(ls_, np.arange(len(sizes))); en_ = np.searchsorted(ls_, np.arange(len(sizes)), side='right')
hairband_isl = np.zeros(len(sizes), bool)
for k in np.where((sizes >= 6) & (sizes <= cfg['hairband_max_size']))[0]:
    if ear_isl[k]: continue
    idx = order_[st_[k]:en_[k]]
    a_ = af[idx]; zz_ = z[idx]; yy_ = y[idx]
    if a_.min() < cfg['hairband_af'][0] or a_.max() > cfg['hairband_af'][1]: continue
    if zz_.min() < cfg['hairband_z'][0] or zz_.max() > cfg['hairband_z'][1]: continue
    if yy_.min() < cfg['hairband_y'][0] or yy_.max() > cfg['hairband_y'][1]: continue
    hairband_isl[k] = True
hairband = hairband_isl[lab] & in_region_raw
print('hairband islands:', int(hairband_isl.sum()), 'polys', int(hairband.sum()), 'of which dark-original (stay original)', int((hairband & (lum < 0.30)).sum()))
# ---- polish: pure-black under-jaw / upper-neck inner shells (untextured original black) -> skin ----
# per-polygon: pure-black untextured shells in the under-ear / jaw-side crease (excluding ear islands & hair bands)
lowband = in_region_raw & (z >= 1.392) & (z < 1.470) & (af > 55.0) & (af < 112.0) & (lum < 0.055) & (y > -0.036) & (y < 0.040) & (~ear_isl[lab]) & (~hairband) & (~W_ear)
lowband_isl = np.zeros(len(sizes), bool); lowband_isl[np.unique(lab[lowband])] = True
print('lowband black polys:', int(lowband.sum()), 'islands', int(lowband_isl.sum()))
# ---- side-zone growth restricted to big smooth skin shells ----
side_zone = in_region & (af > cfg['adj_min_af']) & (~W_ear)
bright_skin = (lum > 0.45) & (Rc > 0.58) & (Gc > 0.44) & ((Rc - Bc) < 0.38) & ((Gc - Bc) < 0.25)
th_bin = cfg['side_grid_th']; z_bin = cfg['side_grid_z']
TH_LO, TH_HI = -115.0, 115.0; Z_LO_G, Z_HI_G = 1.385, 1.565
nth = int(round((TH_HI - TH_LO) / th_bin)); nz = int(round((Z_HI_G - Z_LO_G) / z_bin))
thd = np.degrees(theta)
tia = np.clip(((thd - TH_LO) / th_bin).astype(int), 0, nth - 1); zia = np.clip(((z - Z_LO_G) / z_bin).astype(int), 0, nz - 1)
size_k = (2 * cfg['side_dilate_z'] + 1, 2 * cfg['side_dilate_th'] + 1)
r_poly = np.hypot(x - CX, y)
big_isl = sizes[lab] >= cfg['growth_min_island']
skin_set = (W_front | (seed_poly & isl_skin)) & (~W_ear) & (~hairband) & (z > cfg['z_lo'] - 0.01) & (z < cfg['z_hi'] + 0.01)
tree_seed = cKDTree(pc[seed_poly & isl_skin & big_isl])
near_seed = tree_seed.query(pc, k=1, distance_upper_bound=0.014)[0] < 0.014
protruding = np.zeros(P, bool)
for it in range(10):
    rgrid = np.full((nz, nth), -1.0, np.float32)
    si = np.where(skin_set)[0]
    np.maximum.at(rgrid, (zia[si], tia[si]), r_poly[si])
    rref = ndi.maximum_filter(rgrid, size=size_k, mode='nearest')
    valid = ndi.maximum_filter((rgrid >= 0).astype(np.uint8), size=size_k, mode='nearest') > 0
    r_ref_poly = np.where(valid, rref, -1.0)[zia, tia]
    protruding = side_zone & (r_ref_poly > 0) & (r_poly > r_ref_poly + cfg['protrude'])
    cand = side_zone & (~skin_set) & (~protruding) & (~hairband) & (r_ref_poly > 0) & big_isl
    add = cand & (bright_skin | ((z < cfg['temple_z']) & isl_skin & near_seed))
    n_new = int(add.sum())
    if n_new == 0: break
    skin_set |= add
    print('  growth iter', it, 'added', n_new)
W_side = side_zone & skin_set
W = W_front | W_side | W_ear
# ---- one-sided feathering of W polygons toward adjacent original (dark hair / lower neck) ----
# hair-coloured shells: every hairband polygon is rendered with the hair plate (hard alpha)
hair_poly = hairband
W = (W_front | W_side | W_ear) & (~hair_poly) & (~lowband)
hair_unlike = (~W) & (~hair_poly) & (lum < 0.40)
lo_unlike = (~W) & (~hair_poly) & (z < cfg['z_lo_band']) & (z > 1.36) & (af < cfg['af_max'])
tree_h = cKDTree(pc[hair_unlike & (np.abs(af) < 130) & (z > cfg['feather_hair_zmin'])])
tree_l = cKDTree(pc[lo_unlike])
d_h = tree_h.query(pc, k=1, distance_upper_bound=0.3)[0]; d_l = tree_l.query(pc, k=1, distance_upper_bound=0.3)[0]
fh, fl = cfg['feather_hair'], cfg['feather_lo']
a_h_poly = np.clip(d_h / fh, 0, 1); a_l_poly = np.clip(d_l / fl, 0, 1)
alpha_poly = np.where(W, np.minimum(a_h_poly, a_l_poly), 0.0)
alpha_poly[lowband] = 1.0
alpha_poly[hair_poly] = 1.0
W = (W_front | W_side | W_ear | hair_poly | lowband) & in_region_raw
# ---- polish: predominantly-skin islands (>=80% skin W) get their remaining garbage-texel polygons (black / maroon / stray) overwritten as skin ----
w_skin = (W_front | W_side | W_ear)
isl_wfrac = np.bincount(lab, weights=((w_skin | lowband) & (~hair_poly)).astype(np.float64), minlength=len(sizes)) / np.maximum(cnt, 1)
fill_isl = (isl_wfrac >= 0.80) & (cnt >= 30) & (~ear_isl) & (~hairband_isl)
Wfill = in_region_raw & fill_isl[lab] & (~hair_poly) & (~lowband) & (~W)
print('Wfill garbage-texel polygons in skin islands:', int(Wfill.sum()))
alpha_poly[Wfill] = 1.0
W = W | Wfill
wi = np.where(W)[0]
print('W breakdown: front', int(W_front.sum()), 'side', int((W_side & ~hair_poly).sum()), 'ear', int(W_ear.sum()), 'hair', int(hair_poly.sum()), 'lowband', int(lowband.sum()), 'total', int(W.sum()), 'feathered(<0.999)', int((alpha_poly[wi] < 0.999).sum()))
valpha_s = np.zeros(V, np.float64); valpha_w = np.zeros(V, np.float64)
p3 = co[tri].astype(np.float64)
area = 0.5 * np.linalg.norm(np.cross(p3[:, 1] - p3[:, 0], p3[:, 2] - p3[:, 0]), axis=1)
for c_ in range(3):
    np.add.at(valpha_s, tri[wi, c_], alpha_poly[wi] * area[wi]); np.add.at(valpha_w, tri[wi, c_], area[wi])
valpha = np.where(valpha_w > 0, valpha_s / np.maximum(valpha_w, 1e-12), 0.0).astype(np.float32)
# per-polygon flag: is the nearest boundary dark hair (True) or lower-neck original (False)?
use_hair_target_poly = (a_h_poly < a_l_poly)
use_hair_s = np.zeros(V, np.float64); use_hair_w = np.zeros(V, np.float64)
for c_ in range(3):
    np.add.at(use_hair_s, tri[wi, c_], use_hair_target_poly[wi].astype(np.float64) * area[wi]); np.add.at(use_hair_w, tri[wi, c_], area[wi])
vhair = np.where(use_hair_w > 0, use_hair_s / np.maximum(use_hair_w, 1e-12), 0.0).astype(np.float32)
# ---- plates ----
front = cv2.imread(PL + 'front_rgb.png')[:, :, ::-1].astype(np.float32) / 255.0
sm = json.load(open(PL + 'side_meta.json'))
side = cv2.imread(PL + 'side_rgb.png')[:, :, ::-1].astype(np.float32) / 255.0
side_flip = cv2.imread(PL + 'side_rgb_left.png')[:, :, ::-1].astype(np.float32) / 255.0
hair_plate = cv2.imread(PL + 'side_hair.png')[:, :, ::-1].astype(np.float32) / 255.0
rng = np.random.default_rng(7)
noise = ndi.gaussian_filter(rng.standard_normal(hair_plate.shape[:2]).astype(np.float32), sigma=(10.0, 1.2))
noise = (noise - noise.mean()) / (noise.std() + 1e-6)
strand = np.clip(1.0 + 0.30 * noise, 0.6, 1.5).astype(np.float32)
hair_plate = np.clip(hair_plate * strand[..., None] * 1.08, 0, 1)
FH, FW = front.shape[:2]; SG = side.shape[0]
def sample_bilinear(img, fx_, fy_):
    h, w = img.shape[:2]
    fx_ = np.clip(fx_, 0, w - 1.001); fy_ = np.clip(fy_, 0, h - 1.001)
    x0 = np.floor(fx_).astype(np.int32); y0 = np.floor(fy_).astype(np.int32)
    tx = (fx_ - x0)[..., None].astype(np.float32); ty = (fy_ - y0)[..., None].astype(np.float32)
    a = img[y0, x0]; b = img[y0, x0 + 1]; c = img[y0 + 1, x0]; e = img[y0 + 1, x0 + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + e * tx) * ty
def ss(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def face_color(px_, py_, pz_):
    th = np.arctan2(px_ - CX, -(py_ - CY)); afd = np.abs(np.degrees(th))
    ffx = (px_ - fm['x0']) / (fm['x1'] - fm['x0']) * FW - 0.5
    ffy = (fm['z1'] - pz_) / (fm['z1'] - fm['z0']) * FH - 0.5
    cf = sample_bilinear(front, ffx, ffy)
    gx = (py_ - sm['y0']) / (sm['y1'] - sm['y0']) * SG - 0.5
    gy = (sm['z1'] - pz_) / (sm['z1'] - sm['z0']) * SG - 0.5
    wS = ss(cfg['front_start'], cfg['front_end'], afd)
    idx_neg = th < 0
    cs = np.zeros_like(cf)
    if idx_neg.any(): cs[idx_neg] = sample_bilinear(side, gx[idx_neg], gy[idx_neg])
    if (~idx_neg).any(): cs[~idx_neg] = sample_bilinear(side_flip, gx[~idx_neg], gy[~idx_neg])
    wS = wS.astype(np.float32)[:, None]
    return cf * (1 - wS) + cs * wS
def hair_color(px_, py_, pz_):
    gx = (py_ - sm['y0']) / (sm['y1'] - sm['y0']) * SG - 0.5
    gy = (sm['z1'] - pz_) / (sm['z1'] - sm['z0']) * SG - 0.5
    return sample_bilinear(hair_plate, gx, gy)
# ---- atlas rasterisation ----
t0 = time.time()
atlas = np.clip(cv2.resize(atlas_C, (R, R), interpolation=cv2.INTER_CUBIC), 0, 1)
base_atlas = atlas.copy()
bleed = cfg['bleed_px']
tuv_all = uvt.copy(); tuv_all[:, :, 0] *= R; tuv_all[:, :, 1] = (1 - tuv_all[:, :, 1]) * R
tri_co_all = co[tri].astype(np.float32)
written = np.zeros((R, R), bool)
for k in wi:
    a = tuv_all[k, 0]; b = tuv_all[k, 1]; c = tuv_all[k, 2]
    minx = max(int(np.floor(min(a[0], b[0], c[0]) - bleed - 1)), 0); maxx = min(int(np.ceil(max(a[0], b[0], c[0]) + bleed + 1)), R - 1)
    miny = max(int(np.floor(min(a[1], b[1], c[1]) - bleed - 1)), 0); maxy = min(int(np.ceil(max(a[1], b[1], c[1]) + bleed + 1)), R - 1)
    if maxx < minx or maxy < miny: continue
    xs = np.arange(minx, maxx + 1) + 0.5; ys = np.arange(miny, maxy + 1) + 0.5
    gx, gy = np.meshgrid(xs, ys)
    v0 = b - a; v1 = c - a; v2 = np.stack([gx - a[0], gy - a[1]], -1)
    den = v0[0] * v1[1] - v1[0] * v0[1]
    if abs(den) < 1e-9: continue
    s_ = np.sign(den)
    b1 = (v2[..., 0] * v1[1] - v1[0] * v2[..., 1]) / den
    b2 = (v0[0] * v2[..., 1] - v2[..., 0] * v0[1]) / den
    b0 = 1 - b1 - b2
    def edge_dist(p0, p1, q0, q1):
        ex, ey = p1[0] - p0[0], p1[1] - p0[1]; L = np.hypot(ex, ey)
        if L < 1e-9: return None
        return ((q0 - p0[0]) * ey - (q1 - p0[1]) * ex) / L
    d0 = edge_dist(c, b, gx, gy) * s_; d1 = edge_dist(a, c, gx, gy) * s_; d2 = edge_dist(b, a, gx, gy) * s_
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
    px_ = (bb0 * tri_co_all[k, 0, 0] + bb1 * tri_co_all[k, 1, 0] + bb2 * tri_co_all[k, 2, 0])[mask].astype(np.float32)
    py_ = (bb0 * tri_co_all[k, 0, 1] + bb1 * tri_co_all[k, 1, 1] + bb2 * tri_co_all[k, 2, 1])[mask].astype(np.float32)
    pz_ = (bb0 * tri_co_all[k, 0, 2] + bb1 * tri_co_all[k, 1, 2] + bb2 * tri_co_all[k, 2, 2])[mask].astype(np.float32)
    cols = hair_color(px_, py_, pz_) if hair_poly[k] else face_color(px_, py_, pz_)
    ap = (bb0 * valpha[tri[k, 0]] + bb1 * valpha[tri[k, 1]] + bb2 * valpha[tri[k, 2]])[mask].astype(np.float32)
    iy, ix = np.where(mask); Y_ = iy + miny; X_ = ix + minx
    if ap.min() < 0.999:
        oc = base_atlas[Y_, X_]; a3 = ap[:, None]
        # near dark hair: fade toward dark hair colour (not the old pale atlas texel); near lower neck: fade toward original
        vh = (bb0 * vhair[tri[k, 0]] + bb1 * vhair[tri[k, 1]] + bb2 * vhair[tri[k, 2]])[mask].astype(np.float32)[:, None]
        tgt = oc * (1 - vh) + hair_color(px_, py_, pz_) * vh
        cols = tgt * (1 - a3) + cols * a3
    atlas[Y_, X_] = cols; written[Y_, X_] = True
print('raster done in %.1fs, written texels %d (%.2f%%)' % (time.time() - t0, written.sum(), 100.0 * written.mean()))
out = (np.clip(atlas, 0, 1)[:, :, ::-1] * 255 + 0.5).astype(np.uint8)
cv2.imwrite(OUT + '/atlas_polish_rgb.png', out)
np.savez_compressed(OUT + '/selection_polish3.npz', W=W, hair_poly=hair_poly, lowband=lowband, W_front=W_front, W_side=W_side, W_ear=W_ear, ear_isl=ear_isl, hairband_isl=hairband_isl, alpha_poly=alpha_poly.astype(np.float32), af=af.astype(np.float32), theta=theta.astype(np.float32))
json.dump({'cfg': cfg, 'W_polys': int(W.sum()), 'W_front': int(W_front.sum()), 'W_side': int(W_side.sum()), 'W_ear': int(W_ear.sum()), 'hair_polys': int(hair_poly.sum()), 'lowband_polys': int(lowband.sum()), 'lowband_islands': int(lowband_isl.sum()), 'hairband_islands': int(hairband_isl.sum()), 'ear_islands': int(ear_isl.sum()), 'feathered': int((alpha_poly[wi] < 0.999).sum()), 'written_texels': int(written.sum())}, open(OUT + '/polish_bake_stats.json', 'w'), indent=1)
print('POLISH_BAKE_V3_DONE', OUT)
