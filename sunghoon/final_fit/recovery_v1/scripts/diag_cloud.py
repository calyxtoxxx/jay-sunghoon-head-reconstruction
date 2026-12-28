import numpy as np, cv2
d = np.load('F:/jhcse/recovery_work/src_head.npz'); isl = np.load('F:/jhcse/recovery_work/src_head_islands.npz')
pc, pn, col, skin, lab = d['pc'], d['pn'], isl['col'], isl['skin'], isl['lab']
def canvas(pts, cols, ax0, ax1, lim0, lim1, size=(700, 900), flip1=True):
    W, H = size
    im = np.full((H, W, 3), 30, np.uint8)
    p0 = ((pts[:, ax0] - lim0[0]) / (lim0[1] - lim0[0]) * (W - 1)).astype(int)
    p1 = ((pts[:, ax1] - lim1[0]) / (lim1[1] - lim1[0]) * (H - 1)).astype(int)
    if flip1: p1 = H - 1 - p1
    m = (p0 >= 0) & (p0 < W) & (p1 >= 0) & (p1 < H)
    rgb = np.clip(cols[m] * 255, 0, 255).astype(np.uint8)
    im[p1[m], p0[m]] = rgb
    return im
xlim = (-0.07, 0.16); zlim = (1.37, 1.71); ylim = (-0.13, 0.13)
# front: x horizontal, z vertical, sort by y so nearest (min y) drawn last
o = np.argsort(-pc[:, 1])
im = canvas(pc[o], col[o] * 0.4 + 0.6 * (skin[o, None] * np.array([0, 0.0, 0.0])), 0, 2, xlim, zlim)
# highlight skin classification with green tint
c2 = col.copy(); c2[skin] = c2[skin] * 0.5 + np.array([0, 0.5, 0])
cv2.imwrite('F:/jhcse/recovery_work/diag_front_skincls.png', im[:, :, ::-1])
im2 = canvas(pc[o], c2[o], 0, 2, xlim, zlim)
cv2.imwrite('F:/jhcse/recovery_work/diag_front_skincls2.png', im2[:, :, ::-1])
# side from +X: y horizontal (flip so face to left?), z vertical; nearest x max drawn last
o = np.argsort(pc[:, 0])
im = canvas(pc[o], col[o], 1, 2, ylim, zlim)
cv2.imwrite('F:/jhcse/recovery_work/diag_side_fromX.png', im[:, :, ::-1])
# top: x horizontal, y vertical
o = np.argsort(-pc[:, 2])
im = canvas(pc[o], col[o], 0, 1, xlim, ylim, size=(700, 700))
cv2.imwrite('F:/jhcse/recovery_work/diag_top.png', im[:, :, ::-1])
print('done')
