import bpy, numpy as np, json, sys, time
argv=sys.argv[sys.argv.index('--')+1:]; inp=argv[0]; out=argv[1]
bpy.ops.wm.open_mainfile(filepath=inp)
o=bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']; m=o.data
co=np.empty(len(m.vertices)*3,dtype=np.float32); m.vertices.foreach_get('co',co); co=co.reshape(-1,3).astype(np.float64)
res={}
res['bounds']=[co.min(0).tolist(),co.max(0).tolist()]
# connected components via union-find over edges
ed=np.empty(len(m.edges)*2,dtype=np.int32); m.edges.foreach_get('vertices',ed); ed=ed.reshape(-1,2)
t0=time.time()
parent=np.arange(len(co),dtype=np.int32)
def find(a):
    while parent[a]!=a:
        parent[a]=parent[parent[a]]; a=parent[a]
    return a
for a,b in ed:
    ra=find(a); rb=find(b)
    if ra!=rb: parent[rb]=ra
roots=np.array([find(i) for i in range(len(co))],dtype=np.int32)
uniq,inv=np.unique(roots,return_inverse=True)
# polygon areas
polys=[p.vertices[:] for p in m.polygons]
ar=np.zeros(len(polys));
for i,p in enumerate(polys):
    v=co[list(p)]; ar[i]=0.5*np.linalg.norm(np.cross(v[1]-v[0],v[2]-v[0]))
face_comp=inv[np.array([p[0] for p in polys],dtype=np.int32)]
pa=np.zeros(len(uniq)); np.add.at(pa,face_comp,ar)
# per comp bbox
cmin=np.full((len(uniq),3),1e9); cmax=np.full((len(uniq),3),-1e9)
for k in range(3):
    lo=np.full(len(uniq),1e9); hi=np.full(len(uniq),-1e9)
    np.minimum.at(lo,inv,co[:,k]); np.maximum.at(hi,inv,co[:,k])
    cmin[:,k]=lo; cmax[:,k]=hi
order=np.argsort(-pa)
res['components']={'count':int(len(uniq)),'total_area':float(ar.sum()),'secs':time.time()-t0,
  'area_cover':{str(k):float(pa[order[:k]].sum()/ar.sum()) for k in (1,2,5,10,20,50,100,200,500,1000)},
  'top':[{'area':float(pa[i]),'verts':int((inv==i).sum()),'bbox':[float(cmin[i,0]),float(cmax[i,0]),float(cmin[i,1]),float(cmax[i,1]),float(cmin[i,2]),float(cmax[i,2])]} for i in order[:20]]}
# components whose bbox intersects face box
fb=(-0.02,0.11,-0.13,-0.06,1.45,1.63)
inter=(cmax[:,0]>fb[0])&(cmin[:,0]<fb[1])&(cmax[:,1]>fb[2])&(cmin[:,1]<fb[3])&(cmax[:,2]>fb[4])&(cmin[:,2]<fb[5])
res['face_components']={'count':int(inter.sum()),'area':float(pa[inter].sum()),'verts':int(np.isin(inv,np.where(inter)[0]).sum())}
# whole head region comps
hb=(cmin[:,2]>1.35)
res['head_components']={'count':int(hb.sum()),'area':float(pa[hb].sum())}
inv_sel=hb[inv]
# cross-section extents by z
sec={}
for z in np.arange(1.39,1.68,0.01):
    msk=(np.abs(co[:,2]-z)<0.004)&(co[:,1]<0.04)
    if msk.sum()>10:
        sec[f'{z:.2f}']={'n':int(msk.sum()),'xmin':float(co[msk,0].min()),'xmax':float(co[msk,0].max()),'ymin':float(co[msk,1].min()),'ymax':float(co[msk,1].max())}
res['sections']=sec
# center strip front depth profile
prof=[]
for z in np.arange(1.40,1.67,0.005):
    msk=(np.abs(co[:,2]-z)<0.0025)&(np.abs(co[:,0]-0.045)<0.006)&(co[:,1]<0.02)
    if msk.sum()>0: prof.append([round(float(z),3),round(float(co[msk,1].min()),4)])
res['center_profile_x045']=prof
# nose: min y in face box
msk=(co[:,0]>0.0)&(co[:,0]<0.09)&(co[:,2]>1.44)&(co[:,2]<1.62)&(co[:,1]<0.0)
idx=np.where(msk)[0]; j=idx[np.argmin(co[idx,1])]
res['frontmost_face']=[float(x) for x in co[j]]
# eye-level depth by x at z=1.55
eye=[]
for x in np.arange(-0.02,0.11,0.005):
    msk=(np.abs(co[:,2]-1.555)<0.006)&(np.abs(co[:,0]-x)<0.0025)&(co[:,1]<0.02)
    eye.append([round(float(x),3), round(float(co[msk,1].min()),4) if msk.sum() else None])
res['eye_level_profile_z1555']=eye
# mouth-level at z=1.49
mouth=[]
for x in np.arange(0.0,0.09,0.005):
    msk=(np.abs(co[:,2]-1.49)<0.004)&(np.abs(co[:,0]-x)<0.0025)&(co[:,1]<0.02)
    mouth.append([round(float(x),3), round(float(co[msk,1].min()),4) if msk.sum() else None])
res['mouth_level_profile_z149']=mouth
# silhouette x extents at z=1.55 broader
res['head_center_guess']=[float((co[inv_sel,0].min()+co[inv_sel,0].max())/2),float((co[inv_sel,1].min()+co[inv_sel,1].max())/2)]
json.dump(res,open(out,'w'),indent=1)
print('MEASURE_DONE')
