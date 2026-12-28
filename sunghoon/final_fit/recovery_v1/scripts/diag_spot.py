import numpy as np
d = np.load('F:/jhcse/recovery_work/src_head.npz'); pc, pn = d['pc'], d['pn']
sel = np.load('F:/jhcse/recovery_work/bake/selection.npz'); W = sel['W']; af = sel['af']; theta = sel['theta']
x, y, z = pc[:, 0], pc[:, 1], pc[:, 2]
m = (np.abs(y + 0.032) < 0.008) & (np.abs(z - 1.462) < 0.010) & (x < 0.045-0.045)
print('polys near right cheek spot:', m.sum(), 'W frac', W[m].mean())
# normals of the non-W ones
nm = m & (~W)
print('non-W normals mean', pn[nm].mean(0), 'x range', x[nm].min(), x[nm].max(), 'theta range', theta[nm].min(), theta[nm].max())
# their r
r = np.hypot(x - 0.045, y)
print('r non-W: min %.4f med %.4f max %.4f' % (r[nm].min(), np.median(r[nm]), r[nm].max()))
mw = m & W
print('r W: min %.4f med %.4f max %.4f' % (r[mw].min(), np.median(r[mw]), r[mw].max()))
