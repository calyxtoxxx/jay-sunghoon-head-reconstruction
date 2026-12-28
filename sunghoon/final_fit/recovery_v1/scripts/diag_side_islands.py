import numpy as np
d = np.load('F:/jhcse/recovery_work/src_head.npz'); pc, pn = d['pc'], d['pn']; co = d['co']
sel = np.load('F:/jhcse/recovery_work/bake/selection.npz')
isl = np.load('F:/jhcse/recovery_work/src_head_islands.npz')
lab, sizes, col, skin = isl['lab'], isl['sizes'], isl['col'], isl['skin']
W, af, theta = sel['W'], sel['af'], sel['theta']
z = pc[:, 2]; x = pc[:, 0]; y = pc[:, 1]
region = (z > 1.392) & (z < 1.560) & (af < 100) & (af > 46)
zone = region & (~W)
print('side-zone polys not overwritten:', zone.sum())
zlab = lab[zone]
u, cnt = np.unique(zlab, return_counts=True)
order = np.argsort(-cnt)
print('distinct islands:', len(u))
print('   isl   n_zone  n_total  meanlum  col              ctr(x,y,z)                bbox_y(z)        span_z  span_y')
for j in order[:40]:
    k = u[j]; m = lab == k
    c = col[m].mean(0); l = (col[m] @ np.array([.299, .587, .114])).mean()
    ce = pc[m].mean(0); zmin, zmax = z[m].min(), z[m].max(); ymin, ymax = y[m].min(), y[m].max(); xmin, xmax = x[m].min(), x[m].max()
    print('%6d %6d %6d  %.2f  (%.2f,%.2f,%.2f)  (%.3f,%.3f,%.3f)  y[%.3f,%.3f] z[%.3f,%.3f] x[%.3f,%.3f]' % (k, cnt[j], sizes[k], l, c[0], c[1], c[2], ce[0], ce[1], ce[2], ymin, ymax, zmin, zmax, xmin, xmax))
