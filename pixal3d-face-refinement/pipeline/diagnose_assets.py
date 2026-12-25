"""Diagnose GLB assets: bounds, raw + welded topology, boundary loops, degenerate faces."""
import sys, json, numpy as np, trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

def weld(V, F, tol=1e-5):
    q = np.round(V / tol).astype(np.int64)
    _, idx, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    Vw = V[idx]; Fw = inv[F]
    ok = (Fw[:,0] != Fw[:,1]) & (Fw[:,1] != Fw[:,2]) & (Fw[:,0] != Fw[:,2])
    return Vw, Fw[ok]

def topo(V, F):
    n = len(V); e = np.vstack([F[:, [0,1]], F[:, [1,2]], F[:, [2,0]]])
    adj = coo_matrix((np.ones(len(e), np.int8), (e[:,0], e[:,1])), shape=(n, n))
    nc, lab = connected_components(adj, directed=False); sizes = np.bincount(lab)
    es = np.sort(e, axis=1); key = es[:,0].astype(np.int64)*n + es[:,1].astype(np.int64)
    uniq, first, cnt = np.unique(key, return_index=True, return_counts=True); uedges = es[first]
    a = V[F[:,1]] - V[F[:,0]]; b = V[F[:,2]] - V[F[:,0]]
    areas = 0.5*np.linalg.norm(np.cross(a,b), axis=1)
    res = {'verts': int(n), 'faces': int(len(F)), 'components': int(nc), 'comp_sizes_top': sorted(sizes.tolist(), reverse=True)[:5],
           'boundary_edges': int((cnt==1).sum()), 'nonmanifold_edges': int((cnt>2).sum()), 'degenerate_faces': int((areas<1e-12).sum())}
    be = uedges[cnt==1]; loops=[]
    if len(be):
        parent={}
        def find(x):
            parent.setdefault(x,x)
            while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
            return x
        for a_,b_ in be:
            ra,rb=find(int(a_)),find(int(b_))
            if ra!=rb: parent[ra]=rb
        groups={}
        for a_,b_ in be: groups.setdefault(find(int(a_)),[]).append((int(a_),int(b_)))
        for r,eds in groups.items():
            vs=np.array(sorted({v for ed in eds for v in ed})); P=V[vs]
            loops.append({'n':int(len(vs)),'centroid':P.mean(0).round(4).tolist(),'min':P.min(0).round(4).tolist(),'max':P.max(0).round(4).tolist(),'size':(P.max(0)-P.min(0)).round(4).tolist()})
        loops.sort(key=lambda x:-x['n'])
    res['boundary_loop_count']=len(loops); res['loops_top']=loops[:12]
    return res

def analyse(path):
    sc = trimesh.load(path, process=False); geoms=list(sc.geometry.values())
    Vs=[]; Fs=[]; off=0
    for g in geoms:
        v=np.asarray(g.vertices,np.float64); f=np.asarray(g.faces,np.int64)
        Vs.append(v); Fs.append(f+off); off+=len(v)
    V=np.vstack(Vs); F=np.vstack(Fs)
    out={'path':path,'geometries':len(geoms),'raw':{'bbox_min':V.min(0).round(4).tolist(),'bbox_max':V.max(0).round(4).tolist(),'size':(V.max(0)-V.min(0)).round(4).tolist()}}
    out['raw'].update(topo(V,F))
    Vw,Fw=weld(V,F)
    out['welded_1e-5']=topo(Vw,Fw)
    out['welded_1e-5']['bbox_min']=Vw.min(0).round(4).tolist(); out['welded_1e-5']['bbox_max']=Vw.max(0).round(4).tolist()
    return out

if __name__=='__main__':
    outdir=sys.argv[1]; paths=sys.argv[2:]
    allr=[analyse(p) for p in paths]
    json.dump(allr, open(outdir,'w'), indent=1)
    for o in allr:
        print('===', o['path'].split('\\')[-1])
        for k in ('raw','welded_1e-5'):
            t=o[k]; print(' ',k,'verts',t['verts'],'faces',t['faces'],'comps',t['components'],'top',t['comp_sizes_top'],'boundary',t['boundary_edges'],'nonmanifold',t['nonmanifold_edges'],'degenerate',t['degenerate_faces'],'loops',t['boundary_loop_count'])
        for L in o['welded_1e-5']['loops_top'][:6]: print('   wloop n=%d c=%s size=%s'%(L['n'],L['centroid'],L['size']))
