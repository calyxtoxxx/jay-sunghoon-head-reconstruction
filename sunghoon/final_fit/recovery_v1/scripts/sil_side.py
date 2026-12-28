import cv2, numpy as np
# --- model profile from clay right render ---
clay = cv2.imread('F:/jhcse/recovery_work/qc_source_clay/SRC_rightprofile.jpg')
g = clay.astype(np.float32).mean(2)
H, W = g.shape
S = 0.22; cx_img, cz_img, cz = W / 2, H / 2, 1.515
prof = {}
for j in range(H):
    row = g[j]
    idx = np.where(row > 95)[0]
    if len(idx) == 0: continue
    i = idx.max()
    y = -((i + 0.5) - cx_img) * S / W
    z = cz + (cz_img - (j + 0.5)) * S / H
    prof[round(z, 4)] = (y, i, j)
zs = np.array(sorted(prof.keys())); ys = np.array([prof[z][0] for z in zs])
# print profile between z 1.38..1.52
for z in np.arange(1.38, 1.525, 0.005):
    k = np.argmin(np.abs(zs - z)); print('model z=%.3f y=%.4f' % (zs[k], ys[k]))
print('--- side ref ---')
side = cv2.imread('F:/jhcse/jay/sunghoon/refs/side.jpg')
b, gg, r = side[..., 0].astype(np.float32), side[..., 1].astype(np.float32), side[..., 2].astype(np.float32)
skin = (r > 150) & (r - b > 20) & (gg > 90) & (r >= gg)
res = {}
for j in range(150, 720):
    idx = np.where(skin[j, 600:975])[0]
    if len(idx) == 0: continue
    res[j] = 600 + idx.max()
js = np.array(sorted(res.keys())); xs = np.array([res[j] for j in js])
for j in range(280, 640, 8):
    if j in res: print('side j=%d x=%d' % (j, res[j]))
np.savez('F:/jhcse/recovery_work/sil_side.npz', mz=zs, my=ys, sj=js, sx=xs)
