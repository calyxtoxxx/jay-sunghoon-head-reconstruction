import numpy as np
d = np.load('F:/jhcse/recovery_work/src_head.npz'); pc, pn = d['pc'], d['pn']; co = d['co']
cx, cy = 0.045, 0.0
# ear region probe: right side (x<cx), z in 1.44..1.54, y in -0.03..0.07: report max radial extent per (y,z) cell
m = (pc[:, 0] < cx - 0.045) & (pc[:, 2] > 1.42) & (pc[:, 2] < 1.55) & (pc[:, 1] > -0.05) & (pc[:, 1] < 0.08)
P = pc[m]
# grid y (rows) x z (cols)
ys = np.arange(-0.05, 0.08, 0.005); zs = np.arange(1.42, 1.55, 0.005)
r = np.hypot(P[:, 0] - cx, P[:, 1] - cy)
G = np.zeros((len(ys), len(zs)))
yi = np.clip(np.digitize(P[:, 1], ys) - 1, 0, len(ys) - 1); zi = np.clip(np.digitize(P[:, 2], zs) - 1, 0, len(zs) - 1)
np.maximum.at(G, (yi, zi), r)
print('right side max radius grid: rows=y (top=-0.05 .. bottom=0.075), cols=z (left=1.42 .. right=1.545)')
print('      z: ' + ' '.join('%.3f' % z for z in zs[::4]))
for i in range(0, len(ys), 2):
    print('y=%.3f ' % ys[i] + ' '.join('%.3f' % G[i, j] for j in range(0, len(zs), 4)))
# front-most y (min y) for the ear-zone: where is the head side surface at x = cx-0.08?
m2 = (np.abs(pc[:, 2] - 1.48) < 0.01) & (pc[:, 0] < cx - 0.07)
print('at z~1.48, x<cx-0.07: y range', pc[m2, 1].min(), pc[m2, 1].max(), 'count', m2.sum())
