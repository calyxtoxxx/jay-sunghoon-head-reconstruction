import numpy as np, cv2, json
d = np.load('F:/jhcse/recovery_work/src_head.npz'); isl = np.load('F:/jhcse/recovery_work/src_head_islands.npz')
pc, pn, col, lab, sizes = d['pc'], d['pn'], isl['col'], isl['lab'], isl['sizes']
cx, cy = 0.045, 0.0
th = np.degrees(np.arctan2(pc[:, 0] - cx, -(pc[:, 1] - cy)))
r = np.hypot(pc[:, 0] - cx, pc[:, 1] - cy); z = pc[:, 2]
# front flat render albedo for exactness: sample flat render instead of atlas centroid? use atlas col for now
TH0, TH1, Z0, Z1 = -180, 180, 1.37, 1.70
W, H = 1440, 660
ti = np.clip(((th - TH0) / (TH1 - TH0) * W).astype(int), 0, W - 1)
zi = np.clip(((Z1 - z) / (Z1 - Z0) * H).astype(int), 0, H - 1)
flatidx = zi * W + ti
maxr = np.full(W * H, -1.0, np.float32)
np.maximum.at(maxr, flatidx, r)
pick = np.where(r >= maxr[flatidx] - 1e-7, np.arange(len(r)), -1)
sel = pick >= 0
# choose one per cell (last)
img = np.zeros((H, W, 3), np.float32); rimg = np.zeros((H, W), np.float32)
img[zi[sel], ti[sel]] = col[sel]; rimg[zi[sel], ti[sel]] = r[sel]
# fill gaps by dilation from neighbors (nearest)
from scipy import ndimage as ndi
mask = rimg == 0
ind = ndi.distance_transform_edt(mask, return_distances=False, return_indices=True)
imgf = img[ind[0], ind[1]]; rfill = rimg[ind[0], ind[1]]
cv2.imwrite('F:/jhcse/recovery_work/diag_pan_col.png', (imgf[:, :, ::-1] * 255).astype(np.uint8))
# radius visualization: color map clipped 0.04..0.13
rn = np.clip((rfill - 0.04) / 0.09, 0, 1)
rc = cv2.applyColorMap((rn * 255).astype(np.uint8), cv2.COLORMAP_TURBO)
cv2.imwrite('F:/jhcse/recovery_work/diag_pan_r.png', rc)
print('theta columns: W=1440 -> 4px/deg; z rows: H=660 -> 0.0005 m/px')
