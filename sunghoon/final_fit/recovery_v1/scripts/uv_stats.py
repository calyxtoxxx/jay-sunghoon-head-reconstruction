import numpy as np
d = np.load('F:/jhcse/recovery_work/src_head.npz')
pv, ls, lt, uv, co = d['pv'], d['ls'], d['lt'], d['uv_UVMap'], d['co']
tri = pv[ls[:, None] + np.arange(3)]  # (P,3) vertex ids
u = uv[ls[:, None] + np.arange(3)]   # (P,3,2)
a = 0.5 * np.abs((u[:, 1, 0] - u[:, 0, 0]) * (u[:, 2, 1] - u[:, 0, 1]) - (u[:, 2, 0] - u[:, 0, 0]) * (u[:, 1, 1] - u[:, 0, 1]))
for R in (2048, 4096):
    area_t = a * R * R
    print('R', R, 'uv tri area texels: median %.2f mean %.2f p10 %.2f p90 %.2f min %.3f frac<1: %.3f' % (np.median(area_t), area_t.mean(), np.percentile(area_t, 10), np.percentile(area_t, 90), area_t.min(), (area_t < 1).mean()))
# total uv coverage
print('total uv area frac', a.sum())
# 3D area of face polys (example): total 3D area
p3 = co[tri]
c = np.cross(p3[:, 1] - p3[:, 0], p3[:, 2] - p3[:, 0]); A3 = 0.5 * np.linalg.norm(c, axis=1)
print('total 3D area m2', A3.sum(), 'texel density at 4096: %.1f px/m' % np.sqrt((a.sum() * 4096 * 4096) / A3.sum()))
