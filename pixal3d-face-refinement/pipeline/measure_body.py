import numpy as np, trimesh
s = trimesh.load(r'F:\jayhooncse\character-production\character-models\clean\jay_body_3view_00001_clean.glb', process=False)
g = list(s.geometry.values())[0]; V = np.asarray(g.vertices)
for y in np.arange(1.44, 1.80, 0.015):
    m = (np.abs(V[:,1]-y) < 0.010) & (V[:,0] > -0.13) & (V[:,0] < 0.16)
    if m.sum() < 10: continue
    xs = V[m,0]; zs = V[m,2]
    print('y=%.3f n=%5d xW=%.3f x=[%.3f,%.3f] z=[%.3f,%.3f]' % (y, m.sum(), xs.max()-xs.min(), xs.min(), xs.max(), zs.min(), zs.max()))
# head width at z-local excluding guitar: check histogram x center
