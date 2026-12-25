import numpy as np, trimesh
def slice_stats(p, ymin, ymax, step, xspread_only=True):
    s = trimesh.load(p, process=False)
    g = list(s.geometry.values())[0]
    V = np.asarray(g.vertices)
    print('---', p.split('/')[-1], 'bbox', V.min(0).round(3).tolist(), V.max(0).round(3).tolist())
    for y in np.arange(ymin, ymax + 1e-9, step):
        m = np.abs(V[:,1]-y) < step*0.6
        if m.sum() < 10: continue
        xs = V[m,0]; zs = V[m,2]
        print('y=%.3f n=%5d xwidth=%.3f xrange=[%.3f,%.3f] zrange=[%.3f,%.3f]' % (y, m.sum(), xs.max()-xs.min(), xs.min(), xs.max(), zs.min(), zs.max()))
slice_stats(r'F:\jayhooncse\character-production\face-models\clean\jay_clay_front_00001_clean150k.glb', 0.0, 0.30, 0.01)
slice_stats(r'F:\jayhooncse\character-production\character-models\clean\jay_body_3view_00001_clean150k.glb', 1.40, 1.80, 0.02)
