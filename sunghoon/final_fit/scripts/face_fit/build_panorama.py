"""Build a single bounded cylindrical face atlas from the clean approved front + profile references.
The atlas is indexed by azimuth around the head's vertical axis (u) and height (v), and is built
for the actual outer radius of the existing head, so the painted features follow the surface.
Usage: python build_panorama.py config.json verts.npz out_dir
"""
import sys, os, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

cfg=json.load(open(sys.argv[1],encoding='utf-8')); verts=np.load(sys.argv[2])['co'].astype(np.float32); outdir=sys.argv[3]
os.makedirs(outdir,exist_ok=True)
cx,cy=cfg['cx'],cfg['cy']; z0,z1=cfg['z0'],cfg['z1']; W,H=cfg['W'],cfg['H']
def pchip(z,anchors,kind='z_to_row'):
    # generic piecewise-linear interpolation: anchors are [[z,val],...] sorted by z ascending
    a=np.array(anchors,dtype=np.float64)
    return np.interp(z,a[:,0],a[:,1])
def ss(e0,e1,v):
    t=np.clip((v-e0)/(e1-e0),0,1); return t*t*(3-2*t)
def load_rgba(p):
    im=Image.open(p).convert('RGBA'); a=np.asarray(im).astype(np.float32)/255.0
    return a  # H,W,4 straight alpha
front=load_rgba(cfg['front_image']); sideL=load_rgba(cfg['sideL_image']); sideR=load_rgba(cfg['sideR_image'])
_hb=sideL[190:290,320:385,:3].reshape(-1,3); _hb=_hb[sideL[190:290,320:385,3].reshape(-1)>0.9]
HAIR_COL=np.median(_hb,axis=0).astype(np.float32)
lumw0=np.array([0.2126,0.7152,0.0722],np.float32)
def normfill(img,mask_hard,sigma=18.0,src_min_lum=None):
    """Smooth skin extension: gaussian normalised convolution from skin-like pixels not in mask_hard."""
    rgb=img[...,:3]; w=(~mask_hard).astype(np.float32)
    if src_min_lum is not None:
        w=w*((rgb@lumw0)>src_min_lum)
    den=ndi.gaussian_filter(w,sigma)
    out=np.stack([ndi.gaussian_filter(rgb[...,c]*w,sigma)/np.maximum(den,1e-4) for c in range(3)],axis=-1)
    return out.astype(np.float32)
# --- clean the approved front reference: the sideburn locks that hang over the lower outer
# cheeks are replaced by a smooth continuation of the neighbouring skin (no hair painted on the
# geometry's cheeks); the fringe, crown and all inner facial features are untouched.
_hh,_ww=front.shape[:2]; _yy,_xx=np.mgrid[0:_hh,0:_ww].astype(np.float32)
_lum=front[...,:3]@lumw0
_sideband=((_xx<395)|(_xx>645))&(_yy>648)&(_yy<948)
_hairmask=_sideband&(_lum<0.60)&(front[...,3]>0.5)
_fill=normfill(front,_hairmask,sigma=16.0,src_min_lum=0.50)
_soft=ndi.gaussian_filter(_hairmask.astype(np.float32),2.0)[...,None]
front=front.copy(); front[...,:3]=front[...,:3]*(1-_soft)+_fill*_soft
def bil(a,x,y):
    # x col, y row, pixel centers at (i+0.5)
    h,w=a.shape[:2]
    x=x-0.5; y=y-0.5
    x0=np.floor(x).astype(np.int32); y0=np.floor(y).astype(np.int32)
    fx=(x-x0).astype(np.float32); fy=(y-y0).astype(np.float32)
    x1=x0+1; y1=y0+1
    valid=(x0>=0)&(y0>=0)&(x1<w)&(y1<h)
    x0c=np.clip(x0,0,w-1); x1c=np.clip(x1,0,w-1); y0c=np.clip(y0,0,h-1); y1c=np.clip(y1,0,h-1)
    out=np.zeros(x.shape+(a.shape[2],),dtype=np.float32)
    if a.ndim==2: fx=fx[...,None] if False else fx; fy=fy
    for c in range(a.shape[2]):
        ch=a[...,c]
        v=(ch[y0c,x0c]*(1-fx)+ch[y0c,x1c]*fx)*(1-fy)+(ch[y1c,x0c]*(1-fx)+ch[y1c,x1c]*fx)*fy
        out[...,c]=v
    out[~valid]=0.0
    return out,valid
# ---- radius map r(theta,z) from actual head vertices (outermost surface) ----
th=np.arctan2(verts[:,0]-cx,-(verts[:,1]-cy)); rr=np.hypot(verts[:,0]-cx,verts[:,1]-cy); zz=verts[:,2]
Rn_t,Rn_z=1440,720
it=((th+np.pi)/(2*np.pi)*Rn_t).astype(np.int32)%Rn_t; iz=np.clip(((zz-z0)/(z1-z0)*Rn_z).astype(np.int32),0,Rn_z-1)
rgrid=np.full((Rn_z,Rn_t),-1.0,dtype=np.float32)
sel=(zz>=z0-0.01)&(zz<=z1+0.01)
np.maximum.at(rgrid,(iz[sel],it[sel]),rr[sel])
# fill missing with nearest valid
valid=rgrid>0
if not valid.all():
    ind=ndi.distance_transform_edt(~valid,return_distances=False,return_indices=True)
    rgrid=rgrid[tuple(ind)]
rgrid=ndi.gaussian_filter(rgrid,sigma=(1.2,1.2),mode=('nearest','wrap'))
# local envelope of the radius: protruding strands (cheek/temple hair wisps) stand clear of it
renv=ndi.gaussian_filter(ndi.grey_erosion(rgrid,size=(1,41),mode=('nearest','wrap')),sigma=(1.2,8.0),mode=('nearest','wrap'))
# resample to full panorama
jj=np.arange(W,dtype=np.float32)+0.5; ii=np.arange(H,dtype=np.float32)+0.5
theta_fine=-np.pi+jj/W*2*np.pi          # (W,)
z_fine=z1-ii/H*(z1-z0)                   # (H,)
# coarse indices for bilinear
tco=(theta_fine+np.pi)/(2*np.pi)*Rn_t-0.5; zco=(z_fine-z0)/(z1-z0)*Rn_z-0.5
t0=np.floor(tco).astype(np.int32); ft=(tco-t0).astype(np.float32)
z0i=np.floor(zco).astype(np.int32); fz=(zco-z0i).astype(np.float32)
t0m=t0%Rn_t; t1m=(t0+1)%Rn_t
z0c=np.clip(z0i,0,Rn_z-1); z1c=np.clip(z0i+1,0,Rn_z-1)
rrow=(rgrid[z0c][:,t0m]*(1-ft)+rgrid[z0c][:,t1m]*ft)*(1-fz[:,None])+(rgrid[z1c][:,t0m]*(1-ft)+rgrid[z1c][:,t1m]*ft)*fz[:,None]
# resample the envelope the same way
erow=(renv[z0c][:,t0m]*(1-ft)+renv[z0c][:,t1m]*ft)*(1-fz[:,None])+(renv[z1c][:,t0m]*(1-ft)+renv[z1c][:,t1m]*ft)*fz[:,None]
rrow=np.clip(rrow,0.05,0.19)
# for heights outside the actual geometry z-range, clamp to nearest row
rrow[z_fine>zz.max()]=rrow[np.argmin(np.abs(z_fine-zz.max()))]
rrow[z_fine<zz.min()]=rrow[np.argmin(np.abs(z_fine-zz.min()))]
TH=np.broadcast_to(theta_fine[None,:],(H,W)); Z=np.broadcast_to(z_fine[:,None],(H,W)).astype(np.float32)
X=(cx+rrow*np.sin(TH)).astype(np.float32); Y=(cy-rrow*np.cos(TH)).astype(np.float32)
# ---- front sampling ----
rows_f=pchip(Z,cfg['front_z_to_row']); refc=pchip(Z,cfg['front_z_to_refcx']); xg=pchip(Z,cfg['front_z_to_xg'])
px=refc+(X-xg)/cfg['front_sx']
cf,valf=bil(front,px,rows_f); af=cf[...,3]; cf_raw=cf; cf=cf[...,:3]*af[...,None]
lumw=np.array([0.2126,0.7152,0.0722],np.float32)
# --- the side plates are only ever used for the cheek/temple/ear arc (|theta|>fade_front_start).
# Their frontal eye/nose/mouth features would otherwise be projected onto the far cheek as ghost
# features, so clear that frontal feature box from the side plates and fill it with cheek skin.
def softrect(h,w,x0,x1,y0,y1,f=14.0):
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
    return ss(x0-f,x0,xx)*(1-ss(x1,x1+f,xx))*ss(y0-f,y0,yy)*(1-ss(y1,y1+f,yy))
featL=softrect(sideL.shape[0],sideL.shape[1],55,195,290,450)
fillL=normfill(sideL,featL>0.02,sigma=16.0,src_min_lum=0.42)
sideL=sideL.copy(); sideL[...,:3]=sideL[...,:3]*(1-featL[...,None])+fillL*featL[...,None]
featR=softrect(sideR.shape[0],sideR.shape[1],cfg['side_mirror_col']-195,cfg['side_mirror_col']-55,290,450)
fillR=normfill(sideR,featR>0.02,sigma=16.0,src_min_lum=0.42)
sideR=sideR.copy(); sideR[...,:3]=sideR[...,:3]*(1-featR[...,None])+fillR*featR[...,None]
# ---- side sampling: left for theta>0, right for theta<0 ----
rows_s=pchip(Z,cfg['side_z_to_row']); colL=pchip(Y,cfg['side_y_to_col_sideL']) if 'side_y_to_col_sideL' in cfg else pchip(Y,cfg['side_y_to_colL'])
colR=cfg['side_mirror_col']-colL
cL,valL=bil(sideL,colL,rows_s); aL=cL[...,3]; cL_raw=cL; cL=cL[...,:3]*aL[...,None]
cR,valR=bil(sideR,colR,rows_s); aR=cR[...,3]; cR_raw=cR; cR=cR[...,:3]*aR[...,None]
theta_pos=TH>0
cs=np.where(theta_pos[...,None],cL,cR); asid=np.where(theta_pos,aL,aR)
cs_raw=np.where(theta_pos[...,None],cL_raw[...,:3],cR_raw[...,:3])
# --- resting hair wisps on the existing head: any surface standing >6 mm outside the cheek
# envelope in the temple/cheek arc is the model's own hair strand, so give it hair colour again.
_A=np.abs(np.degrees(theta_fine))[None,:]
_hpm=((rrow-erow>0.006)&(_A>40.0)&(_A<96.0)&(Z>1.43)&(Z<1.56)).astype(np.float32)
_hpm=ndi.gaussian_filter(_hpm,sigma=(1.5,1.5))
if cfg.get('strand_rescue',False):
    cf=cf*(1-_hpm[...,None])+HAIR_COL[None,None,:]*af[...,None]*_hpm[...,None]
    cs=cs*(1-_hpm[...,None])+HAIR_COL[None,None,:]*asid[...,None]*_hpm[...,None]
# --- cheek/jaw de-hair (optional): replace reference sideburn hair on the lower cheek with skin
jaw_col=front[820:860,560:600,:3].reshape(-1,3); jaw_col=jaw_col[front[820:860,560:600,3].reshape(-1)>0.9]; jaw_skin=np.median(jaw_col,axis=0)
_fc=front[690:730,555:595,:3].reshape(-1,3); _fc=_fc[front[690:730,555:595,3].reshape(-1)>0.9]; cheek_skin=np.median(_fc,axis=0)
ssk_box=sideL[350:430,170:260,:3]; ssk=ssk_box.reshape(-1,3); ssk_lum=ssk@lumw; ssk=ssk[ssk_lum>0.5]; side_skin=np.median(ssk,axis=0)
gate_z=1.0-ss(1.505,1.528,Z)
lat=ss(0.035,0.052,np.abs(X-cx))
lumf=cf_raw[...,:3]@lumw; deF=(1.0-ss(0.28,0.50,lumf))*gate_z*lat*af
lums=cs_raw@lumw; deS=(1.0-ss(0.28,0.50,lums))*gate_z*asid
if cfg.get('dehair_front',False):
    cf=cf*(1-deF[...,None])+cheek_skin[None,None,:]*af[...,None]*deF[...,None]
if cfg.get('dehair_side',False):
    cs=cs*(1-deS[...,None])+side_skin[None,None,:]*asid[...,None]*deS[...,None]
# ---- angular weights ----
a=np.abs(np.degrees(TH)).astype(np.float32)
def ss(e0,e1,v):
    t=np.clip((v-e0)/(e1-e0),0,1); return t*t*(3-2*t)
# the existing head carries nape hair behind the ears down to the collar, while the side plates
# show neck skin there; keep the nape hair-coloured so no skin band is painted through the hair.
nape=ss(110.0,120.0,a)*(1.0-ss(1.465,1.495,Z))
cs=cs*(1-nape[...,None])+HAIR_COL[None,None,:]*(asid*nape)[...,None]
wF=1.0-ss(cfg['fade_front_start_deg'],cfg['fade_front_end_deg'],a)
wS=ss(cfg['fade_front_start_deg'],cfg['fade_front_end_deg'],a)*(1.0-ss(cfg['fade_back_start_deg'],cfg['fade_back_end_deg'],a))
wB=ss(cfg['fade_back_start_deg'],cfg['fade_back_end_deg'],a)
wf=wF*af; ws=wS*asid
# the side plates own the temples/cheeks/ears; below the jaw they only show collar/neck, so fade them out
sz0,sz1=cfg.get('side_zfade',[1.420,1.452]); ws=ws*ss(sz0,sz1,Z)
wS=wS*ss(sz0,sz1,Z)
# fallback color: skin on rear nape, dark hair on rear head, gold on rear crown
hair=sideL[190:290,320:385,:3].reshape(-1,3); hair=hair[sideL[190:290,320:385,3].reshape(-1)>0.9]; hair_col=np.median(hair,axis=0)
sk=front[690:730,555:595,:3].reshape(-1,3); sk=sk[front[690:730,555:595,3].reshape(-1)>0.9]; skin_col=np.median(sk,axis=0)
gd=front[150:250,470:560,:3].reshape(-1,3); gd=gd[front[150:250,470:560,3].reshape(-1)>0.9]; gold_col=np.median(gd,axis=0)
lo,hi=float(cfg.get('back_skin_hi_z',1.47)),float(cfg.get('back_hair_lo_z',1.50))
t=ss(lo,hi,Z)[...,None]; c1=skin_col[None,None,:]*(1-t)+hair_col[None,None,:]*t
g0,g1=float(cfg.get('back_hair_end_z',1.60)),float(cfg.get('back_gold_start_z',1.625))
tg=ss(g0,g1,Z)[...,None]; back_col=c1*(1-tg)+gold_col[None,None,:]*tg
# gap fill (where a reference has no coverage inside the face-side arc) is skin below the temple
# hairline, hair above it and gold at crown height -- never rear hair on the cheeks/jaw.
h1=ss(1.49,1.52,Z)[...,None]; h2=ss(1.60,1.625,Z)[...,None]
hole_col=((skin_col[None,None,:]*(1-h1)+hair_col[None,None,:]*h1)*(1-h2)+gold_col[None,None,:]*h2)
rem=np.maximum(0.0,1.0-wf-ws-wB)
den=np.maximum(wf+ws+wB+rem,1e-6)
out=(wf[...,None]*cf+ws[...,None]*cs+wB[...,None]*back_col+rem[...,None]*hole_col)/den[...,None]
wb=wB+rem
out=np.clip(out,0,1)
if os.environ.get('PAN_DEBUG'):
    for th_,z_ in [(-57,1.446),(-62,1.446),(-50,1.446),(-57,1.48),(-70,1.446),(-57,1.43)]:
        c=int((th_+180)/360*W); r=int((1-(z_-z0)/(z1-z0))*H)
        print('DBG',th_,z_,'r',round(float(rrow[r,c]),4),'X',round(float(X[r,c]),4),'Y',round(float(Y[r,c]),4),'colL',round(float(colL[r,c]),1),'row',round(float(rows_s[r,c]),1),'aL',round(float(aL[r,c]),2),'aR',round(float(aR[r,c]),2),'wF',round(float(wF[r,c]),2),'wS',round(float(wS[r,c]),2),'wB',round(float(wB[r,c]),2),'wf',round(float(wf[r,c]),2),'ws',round(float(ws[r,c]),2),'wb',round(float(wb[r,c]),2),'back',np.round(back_col[r,c],2),'out',np.round(out[r,c],2))
Image.fromarray((out*255+0.5).astype(np.uint8),'RGB').save(os.path.join(outdir,'face_panorama.png'))
# also save a cropped front-facing strip for inspection (theta -90..90 => columns W/4..3W/4)
Image.fromarray((out[:,W//4:3*W//4]*255+0.5).astype(np.uint8),'RGB').save(os.path.join(outdir,'face_panorama_front_half.png'))
meta={'hair_col':hair_col.tolist(),'skin_col':skin_col.tolist(),'gold_col':gold_col.tolist(),'jaw_skin':jaw_skin.tolist(),'side_skin':side_skin.tolist(),'r_min':float(rrow.min()),'r_max':float(rrow.max())}
json.dump(meta,open(os.path.join(outdir,'panorama_meta.json'),'w'),indent=1)
print('PANORAMA_BUILT',outdir,'hair',hair_col,'skin',skin_col,'gold',gold_col,'jaw',jaw_skin,'sideskin',side_skin,'r',rrow.min(),rrow.max())
