"""Build clean front + side skin plates for recovery face texture (v2)."""
import numpy as np, cv2, json, os, sys
sys.path.insert(0, 'F:/jhcse/recovery_work/scripts')
from tps_front import TPS, load_lm
from scipy import ndimage as ndi
OUT = 'F:/jhcse/recovery_work/polish/plates'; os.makedirs(OUT, exist_ok=True)
LUM = np.array([0.299, 0.587, 0.114], np.float32)

def normfill_ms(rgb, valid_src, sigmas=(6, 16, 40, 96)):
    w0 = valid_src.astype(np.float32); src = rgb * w0[..., None]
    norms = []; dens = []
    for s in sigmas:
        den = ndi.gaussian_filter(w0, s)
        norm = np.stack([ndi.gaussian_filter(src[..., c], s) / np.maximum(den, 1e-6) for c in range(3)], -1)
        norms.append(norm); dens.append(den)
    # start from the widest scale, progressively blend in finer scales where data is dense enough
    out = norms[-1].copy()
    if dens[-1].max() <= 1e-6:
        out[:] = rgb[valid_src].mean(0) if valid_src.any() else np.array([0.8, 0.65, 0.55], np.float32)
    for i in range(len(sigmas) - 2, -1, -1):
        a = np.clip((dens[i] - 0.015) / 0.085, 0, 1); a = a * a * (3 - 2 * a)
        out = out * (1 - a[..., None]) + norms[i] * a[..., None]
    return out.astype(np.float32)

# ================= FRONT PLATE =================
closeup = cv2.imread('F:/jhcse/jay/sunghoon/refs/closeup.jpg')[:, :, ::-1].astype(np.float32) / 255.0
Hc, Wc = closeup.shape[:2]
lmc, _, _ = load_lm('F:/jhcse/recovery_work/lm_closeup.json')
lmr, _, _ = load_lm('F:/jhcse/recovery_work/lm_srcfront.json')
oval_idx = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
poly = lmc[oval_idx].astype(np.float32)
omask = np.zeros((Hc, Wc), np.float32); cv2.fillPoly(omask, [np.round(poly).astype(np.int32)], 1.0)
omask_e = ndi.binary_erosion(omask > 0.5, iterations=2).astype(np.float32)
oval_alpha = ndi.gaussian_filter(omask_e, 2.0)
lum = closeup @ LUM
# rim-band sideburn/hair locks inside the face oval (cheek sides) are not facial skin -> replace by skin continuation
_yy, _xx = np.mgrid[0:Hc, 0:Wc]
inner = ndi.binary_erosion(omask > 0.5, iterations=45)
rim = (omask > 0.5) & (~inner)
lock_zone = rim & (((_xx > 600) & (_yy > 545)) | ((_xx < 235) & (_yy > 650)))
hairlock = lock_zone & (lum < 0.55)
hairlock = ndi.binary_dilation(hairlock, iterations=3) & (omask > 0.5)
hl_soft = np.clip(ndi.gaussian_filter(ndi.binary_dilation(hairlock, iterations=2).astype(np.float32), 2.0), 0, 1)
src_valid = (omask > 0.5) & (lum > 0.45) & (closeup[..., 0] - closeup[..., 2] > 0.05) & (~ndi.binary_dilation(hairlock, iterations=8))
fill = normfill_ms(closeup, src_valid)
clean = closeup * (1 - hl_soft[..., None]) + fill * hl_soft[..., None]
comp = clean * oval_alpha[..., None] + fill * (1 - oval_alpha[..., None])
tps = TPS(lmr, lmc, reg=1e-4)
F = 2400; FX0, FX1, FZ0, FZ1 = -0.075, 0.165, 1.35, 1.59
xs = FX0 + (np.arange(F) + 0.5) / F * (FX1 - FX0); zs = FZ1 - (np.arange(F) + 0.5) / F * (FZ1 - FZ0)
XX, ZZ = np.meshgrid(xs.astype(np.float32), zs.astype(np.float32))
rpx = (XX - 0.045) / 0.24 * 1200 + 600; rpy = 600 - (ZZ - 1.47) / 0.24 * 1200
q = tps(np.stack([rpx.ravel(), rpy.ravel()], 1))
qx = q[:, 0].reshape(F, F).astype(np.float32); qy = q[:, 1].reshape(F, F).astype(np.float32)
front_rgb = np.clip(cv2.remap(np.clip(comp, 0, 1), qx, qy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 1)
front_oval = cv2.remap(oval_alpha, qx, qy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
# --- chroma harmonisation: the approved closeup carries cool/purple-tinted shadow streaks on the
# character's right cheek (and lock-fill leftovers); neutralise cool-hued skin pixels toward warm skin continuation
ff = front_rgb
GmB = ff[..., 1] - ff[..., 2]; RmG = ff[..., 0] - ff[..., 1]
fl2 = ff @ LUM
sk2 = (fl2 > 0.35) & (ff[..., 0] > 0.45) & (RmG > 0.02) & (RmG < 0.24)
cool = np.clip((0.060 - GmB) / 0.045, 0, 1) * sk2
warm_src = sk2 & (GmB > 0.075)
warmfill = normfill_ms(ff, warm_src, sigmas=(8, 22, 60))
front_rgb = np.clip(ff * (1 - cool[..., None]) + warmfill * cool[..., None], 0, 1)
front_pre = ff.copy()
cv2.imwrite(OUT + '/front_rgb.png', (front_rgb[:, :, ::-1] * 255 + 0.5).astype(np.uint8))
np.save(OUT + '/front_oval_alpha.npy', front_oval)
np.save(OUT + '/front_oval_hard.npy', omask)
json.dump({'F': F, 'x0': FX0, 'x1': FX1, 'z0': FZ0, 'z1': FZ1, 'oval_poly_closeup': poly.tolist()}, open(OUT + '/front_meta.json', 'w'))

# ================= SIDE PLATE =================
side = cv2.imread('F:/jhcse/jay/sunghoon/refs/side.jpg')[:, :, ::-1].astype(np.float32) / 255.0
Hs, Ws = side.shape[:2]
sr, sg, sb = side[..., 0], side[..., 1], side[..., 2]
slum = side @ LUM
yy, xx = np.mgrid[0:Hs, 0:Ws]
# --- bare-skin keep region of the approved side ref (px coords) ---
# ear ellipse (keeps the real ear incl. dark concha shadows)
ECX, ECY, ERX, ERY = 734.0, 443.0, 29.0, 39.0
ear = (((xx - ECX) / ERX) ** 2 + ((yy - ECY) / ERY) ** 2) <= 1.0
# cheek/neck skin: skin-like pixels at/below the sideburn tip line (py >= 446), in the head-side zone, no gold trim
skinlike = (sr > 0.50) & (sg > 0.36) & (sb > 0.26) & ((sg - sb) < 0.30) & ((sr - sg) < 0.34) & (slum > 0.38)
gold = ((sg - sb) > 0.25) & (sr > 0.48)
zone = (xx > 690) & (xx < 905) & (yy >= 446) & (yy < 612)
cheek = zone & skinlike & (~gold)
# clean small specks & protrusions
lbl, n = ndi.label(cheek)
if n > 0:
    sz = ndi.sum(cheek, lbl, range(1, n + 1)); keep = np.zeros(n + 1, bool); keep[1:] = sz > 200; cheek = keep[lbl]
# also drop pixels above the hairline diagonal within the zone (fringe bottom rises to the right):
# line through (798,478)->(805,446)->(850,446): keep only below hair-edge polyline defined by y_line(x)
xline = np.array([690, 795, 800, 806, 815, 830, 860, 905], np.float32)
yline = np.array([446, 446, 452, 446, 444, 444, 448, 470], np.float32)
ybound = np.interp(xx.astype(np.float32), xline, yline)
cheek = cheek & (yy >= ybound) & ((xx >= 792) | (yy < 486))
keep_raw = ear | cheek | (skinlike & (~gold) & (xx > 690) & (xx < 905) & (yy >= 612) & (yy < 612))  # (below zone placeholder none)
# fill sources: clean cheek + neck skin (not ear internals, not hairline borders)
fill_src = cheek & (~ear) & (yy > 452) & (xx > 788)
sfill = normfill_ms(side, fill_src, sigmas=(5, 14, 36, 90))
keepw = ndi.gaussian_filter(keep_raw.astype(np.float32), 1.0)
keepw = np.maximum(keepw, ear.astype(np.float32))
scomp = sfill * (1 - keepw[..., None]) + side * keepw[..., None]
# --- sideburn / hair-wisp strip in front of the ear top: fill with surrounding hair colour (not skin),
# so crinkled wisp shells that map here read as dark hair instead of pale flakes
strip = ((xx >= 758) & (xx < 803) & (yy >= 410) & (yy < 490)).astype(np.float32)
strip = ndi.gaussian_filter(strip, 1.5)
hair_src = (xx > 712) & (xx < 815) & (yy > 355) & (yy < 482) & (slum < 0.30) & (~ear)
hairfill = normfill_ms(side, hair_src, sigmas=(6, 18, 50))
# save a hair-coloured plate (hairfill extended to the whole frame) for the curl islands
hair_full = normfill_ms(side, hair_src, sigmas=(4, 12, 34, 80))
scomp = scomp * (1 - strip[..., None] * 0.92) + hairfill * (strip[..., None] * 0.92)
dbg = scomp[370:620, 680:910]
cv2.imwrite(OUT + '/side_comp_preview.jpg', (np.clip(dbg[:, :, ::-1], 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
GG = 1600; Y0, Y1, Z0, Z1 = -0.12, 0.12, 1.36, 1.60
ys = Y0 + (np.arange(GG) + 0.5) / GG * (Y1 - Y0); zs2 = Z1 - (np.arange(GG) + 0.5) / GG * (Z1 - Z0)
YY, ZZ2 = np.meshgrid(ys.astype(np.float32), zs2.astype(np.float32))
S_EAR = 1330.0; EAR_PX, EAR_PY = 732.0, 452.0; EAR_Y, EAR_Z = 0.005, 1.492
px = EAR_PX + S_EAR * (EAR_Y - YY); py = EAR_PY - S_EAR * (ZZ2 - EAR_Z)
side_rgb = np.clip(cv2.remap(np.clip(scomp, 0, 1), px.astype(np.float32), py.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 1)
side_hair = np.clip(cv2.remap(np.clip(hair_full, 0, 1), px.astype(np.float32), py.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 1)
cv2.imwrite(OUT + '/side_hair.png', (side_hair[:, :, ::-1] * 255 + 0.5).astype(np.uint8))
# ---- tone match: right side -> front plate right (shadow) cheek, left(mirror) side -> front plate left (lit) cheek ----
def plate_med(xa, xb, za, zb):
    x0 = int((xa - FX0) / (FX1 - FX0) * F); x1 = int((xb - FX0) / (FX1 - FX0) * F)
    y0 = int((FZ1 - zb) / (FZ1 - FZ0) * F); y1 = int((FZ1 - za) / (FZ1 - FZ0) * F)
    return np.median(front_rgb[y0:y1, x0:x1].reshape(-1, 3), axis=0)
med_f_R = plate_med(-0.034, -0.020, 1.448, 1.495)
med_f_L = plate_med(0.088, 0.104, 1.448, 1.495)
smask = (YY > -0.06) & (YY < -0.02) & (ZZ2 > 1.452) & (ZZ2 < 1.470)
med_s = np.median(side_rgb[smask], axis=0)
gainR = np.clip(med_f_R / np.maximum(med_s, 1e-3), 0.8, 1.6)
gainL = np.clip(med_f_L / np.maximum(med_s, 1e-3), 0.8, 1.6)
print('front shadow med', med_f_R, 'front lit med', med_f_L, 'side raw med', med_s, 'gainR', gainR, 'gainL', gainL)
ear_mask_ref = ear.astype(np.float32)
ear_plate = np.clip(cv2.remap(ear_mask_ref, px.astype(np.float32), py.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0), 0, 1)
ear_plate = ndi.gaussian_filter(ear_plate, 1.5)
# gentle unsharp mask on the low-resolution ear texture (improves definition in profile)
side_blur = cv2.GaussianBlur(side_rgb, (0, 0), 2.2)
side_sharp = np.clip(side_rgb + 0.85 * (side_rgb - side_blur), 0, 1)
side_rgb = side_rgb * (1 - ear_plate[..., None] * 0.85) + side_sharp * (ear_plate[..., None] * 0.85)
side_rgb_right = np.clip(side_rgb * gainR[None, None, :], 0, 1)
# left (mirrored): lit cheek gain on skin, right-side ear level on the ear itself (avoid washing out the ear)
gmap = gainL[None, None, :] * (1 - ear_plate[..., None]) + gainR[None, None, :] * ear_plate[..., None]
side_rgb_left_base = np.clip(side_rgb * gmap, 0, 1)
side_rgb_left = side_rgb_left_base[:, ::-1, :].copy()
cv2.imwrite(OUT + '/side_rgb_left.png', (side_rgb_left[:, :, ::-1] * 255 + 0.5).astype(np.uint8))
side_valid = cv2.remap(ndi.gaussian_filter(keep_raw.astype(np.float32), 1.0), px.astype(np.float32), py.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
cv2.imwrite(OUT + '/side_rgb.png', (side_rgb[:, :, ::-1] * 255 + 0.5).astype(np.uint8))
np.save(OUT + '/side_valid.npy', side_valid)
json.dump({'G': GG, 'y0': Y0, 'y1': Y1, 'z0': Z0, 'z1': Z1, 's': S_EAR, 'ear_px': EAR_PX, 'ear_py': EAR_PY, 'ear_y': EAR_Y, 'ear_z': EAR_Z, 'gainR': gainR.tolist(), 'gainL': gainL.tolist()}, open(OUT + '/side_meta.json', 'w'))
print('PLATES_DONE')
