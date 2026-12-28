import numpy as np, cv2
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
d = np.load('F:/jhcse/recovery_work/src_head.npz')
co, pv, ls, lt, pn, pc, uv = d['co'], d['pv'], d['ls'], d['lt'], d['pn'], d['pc'], d['uv_UVMap']
atlas = cv2.imread('F:/jhcse/jay/sunghoon/work_fix/hands_on/atlas_C.png', cv2.IMREAD_COLOR)[:, :, ::-1].astype(np.float32) / 255.0
H, W = atlas.shape[:2]
n_poly = len(ls); loop_poly = np.repeat(np.arange(n_poly), lt)
first = np.full(len(co), -1, np.int64)
first[pv[::-1]] = loop_poly[::-1]
B = first[pv]
m = B != loop_poly
g = coo_matrix((np.ones(m.sum(), np.int8), (loop_poly[m], B[m])), shape=(n_poly, n_poly))
nc, lab = connected_components(g, directed=False)
sizes = np.bincount(lab)
print('islands', nc, 'largest 20', np.sort(sizes)[-20:][::-1], 'median', np.median(sizes))
cu = np.add.reduceat(uv[:, 0], ls) / lt; cvv = np.add.reduceat(uv[:, 1], ls) / lt
px = np.clip((cu * W).astype(int), 0, W - 1); py = np.clip(((1 - cvv) * H).astype(int), 0, H - 1)
col = atlas[py, px]
lum = col @ np.array([.299, .587, .114])
skin = (col[:, 0] > 0.55) & (col[:, 0] > col[:, 2] + 0.08) & (lum > 0.35)
print('uv range', cu.min(), cu.max(), cvv.min(), cvv.max())
print('skin-colored polys', skin.sum(), skin.mean())
order = np.argsort(lab, kind='stable')
starts = np.searchsorted(lab[order], np.arange(nc)); ends = np.searchsorted(lab[order], np.arange(nc), side='right')
big = np.where(sizes >= 30)[0]
print('islands>=30 polys:', len(big), 'covering polys', sizes[big].sum(), 'islands>=300:', (sizes>=300).sum(), sizes[sizes>=300].sum())
info = []
for k in big:
    idx = order[starts[k]:ends[k]]
    pts = pc[idx]
    info.append((k, sizes[k], skin[idx].mean(), col[idx].mean(0), pts.min(0), pts.max(0), pts.mean(0)))
info.sort(key=lambda t: -t[1])
for k, s, sk, mc, mn, mx, ce in info[:45]:
    print(f'isl {k:6d} n={s:6d} skin={sk:.2f} col=({mc[0]:.2f},{mc[1]:.2f},{mc[2]:.2f}) ctr=({ce[0]:.3f},{ce[1]:.3f},{ce[2]:.3f}) size=({mx[0]-mn[0]:.3f},{mx[1]-mn[1]:.3f},{mx[2]-mn[2]:.3f}) z={mn[2]:.3f}..{mx[2]:.3f}')
small = np.where(sizes < 30)[0]
si = np.where(np.isin(lab, small))[0]
print('small-island polys', len(si), 'skin frac', skin[si].mean(), 'col mean', col[si].mean(0))
print('total skin-colored verts bbox', pc[skin].min(0), pc[skin].max(0))
np.savez('F:/jhcse/recovery_work/src_head_islands.npz', lab=lab, cu=cu, cvv=cvv, col=col, skin=skin, sizes=sizes)
