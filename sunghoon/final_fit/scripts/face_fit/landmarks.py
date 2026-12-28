import bpy, numpy as np, sys, json, os
argv=sys.argv[sys.argv.index('--')+1:]; inp=argv[0]; outdir=argv[1]; os.makedirs(outdir,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=inp)
o=bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']; m=o.data
co=np.empty(len(m.vertices)*3,dtype=np.float32); m.vertices.foreach_get('co',co); co=co.reshape(-1,3).astype(np.float64)
# front orthographic depth buffer: x in [-0.04,0.14], z in [1.37,1.63], 900x1300
X0,X1,Z0,Z1=-0.04,0.14,1.37,1.63
W,H=900,1300
u=(co[:,0]-X0)/(X1-X0); v=(co[:,2]-Z0)/(Z1-Z0)
sel=(u>=0)&(u<1)&(v>=0)&(v<1)&(co[:,1]<0.05)
px=np.clip((u[sel]*W).astype(int),0,W-1); pz=np.clip((v[sel]*H).astype(int),0,H-1); yy=co[sel,1]
depth=np.full((H,W),np.inf)
# z-buffer: min y (front)
np.minimum.at(depth,(pz,px),yy)
valid=np.isfinite(depth)
vis=np.zeros((H,W),dtype=np.uint8)
np.save(os.path.join(outdir,'depth.npy'),depth)
res={'grid':{'X0':X0,'X1':X1,'Z0':Z0,'Z1':Z1,'W':W,'H':H}}
def region_depth(xlo,xhi,zlo,zhi):
    a=int((xlo-X0)/(X1-X0)*W); b=int((xhi-X0)/(X1-X0)*W); c=int((zlo-Z0)/(Z1-Z0)*H); dd=int((zhi-Z0)/(Z1-Z0)*H)
    sub=depth[c:dd,a:b]
    return sub
def to_xz(row,col): return (X0+(col+0.5)/W*(X1-X0), Z0+(row+0.5)/H*(Z1-Z0))
# nose tip: minimum y in center band x .02..07 z 1.44..1.52
sub=region_depth(.015,.075,1.44,1.52)
r,c=np.unravel_index(np.nanargmin(np.where(np.isfinite(sub),sub,np.nan)),sub.shape)
c0=int((.015-X0)/(X1-X0)*W); r0=int((1.44-Z0)/(Z1-Z0)*H)
res['nose_tip']={'x':to_xz(r0+r,c0+c)[0],'z':to_xz(r0+r,c0+c)[1],'y':float(sub[r,c])}
# eyes: deepest y in left/right boxes z 1.48..1.53
for side,(xlo,xhi) in {'eye_left':(0.0,0.035),'eye_right':(0.055,0.10)}.items():
    sub=region_depth(xlo,xhi,1.47,1.54); rr,cc=np.unravel_index(np.nanargmax(np.where(np.isfinite(sub),sub,-np.nan)),sub.shape)
    c0=int((xlo-X0)/(X1-X0)*W); r0=int((1.47-Z0)/(Z1-Z0)*H)
    x,z=to_xz(r0+rr,c0+cc); res[side]={'x':x,'z':z,'y':float(sub[rr,cc])}
# mouth: closest y at center band x .025..065 z 1.425..1.455
sub=region_depth(.025,.065,1.42,1.46); rr,cc=np.unravel_index(np.nanargmin(np.where(np.isfinite(sub),sub,np.nan)),sub.shape)
c0=int((.025-X0)/(X1-X0)*W); r0=int((1.42-Z0)/(Z1-Z0)*H); x,z=to_xz(r0+rr,c0+cc); res['mouth_bump']={'x':x,'z':z,'y':float(sub[rr,cc])}
# chin bottom: lowest z where central column x .035..055 has finite depth
sub=region_depth(.035,.055,1.37,1.43)
rows=np.where(np.isfinite(sub).any(axis=1))[0]
res['chin_bottom_z']=float(Z0+(rows.min()+0.5)/H*(Z1-Z0)) if len(rows) else None
# face silhouette widths at several z (where valid depth in x .-04..0.14)
for zz in (1.40,1.42,1.44,1.46,1.48,1.50,1.52,1.54,1.56,1.58,1.60,1.62):
    sub=region_depth(-0.04,0.14,zz-0.002,zz+0.002); cols=np.where(np.isfinite(sub).any(axis=0))[0]
    res['silhouette_'+f'{zz:.2f}']=[float(X0+cols.min()/W*(X1-X0)),float(X0+cols.max()/W*(X1-X0))] if len(cols) else None
# depth profile along z at nose x and at eye x
json.dump(res,open(os.path.join(outdir,'landmarks.json'),'w'),indent=1)
print(json.dumps(res,indent=1))
