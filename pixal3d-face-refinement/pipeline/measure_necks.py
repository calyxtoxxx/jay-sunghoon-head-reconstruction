import numpy as np, trimesh
def areas(path, y0, y1, step):
    m = trimesh.load(path, process=False, force='mesh')
    print('---', path.split('/')[-1])
    for y in np.arange(y0, y1 + 1e-9, step):
        try:
            sec = m.section(plane_origin=[0, float(y), 0], plane_normal=[0, 1, 0])
            if sec is None: continue
            v = np.asarray(sec.vertices)
            if len(v) < 6: continue
            print('y=%.3f n=%d x=[%.3f,%.3f] w=%.3f z=[%.3f,%.3f] d=%.3f' % (y, len(v), v[:,0].min(), v[:,0].max(), np.ptp(v[:,0]), v[:,2].min(), v[:,2].max(), np.ptp(v[:,2])))
        except Exception as e:
            print('y=%.3f ERR %s' % (y, str(e)[:40]))
areas(r'F:\jayhooncse\character-production\face-models\clean\jay_clay_front_00001_clean150k.glb', 0.072, 0.128, 0.004)
areas(r'F:\jayhooncse\character-production\character-models\clean\jay_body_3view_00001_clean150k.glb', 1.47, 1.68, 0.006)
