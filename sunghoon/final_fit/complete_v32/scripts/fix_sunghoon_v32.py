
import bpy, math
from pathlib import Path
from mathutils import Vector
ROOT=Path(r"F:\jhcse\flow-character-rebuild")
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models/Sunghoon_Complete_V13.blend'))
sc=bpy.context.scene
def smooth(a,b,x):
    t=max(0.0,min(1.0,(x-a)/(b-a))); return t*t*(3-2*t)
def interp(table,z):
    if z<=table[0][0]: return table[0][1:]
    for i in range(len(table)-1):
        z0,z1=table[i][0],table[i+1][0]
        if z0<=z<=z1:
            t=(z-z0)/(z1-z0) if z1>z0 else 0.0
            return tuple(table[i][j+1]+(table[i+1][j+1]-table[i][j+1])*t for j in range(len(table[0])-1))
    return table[-1][1:]
skin=bpy.data.objects['Skin']; smw=skin.matrix_world; sinv=smw.inverted()
# 1) lower whole head group rigidly by DZ (face geometry untouched, no neck deformation)
DZ=0.050
HEAD=['Skin','Eyes','Eyebrow left','Eyebrow right','Eyelashes left','Eyelashes right','Teeth','Gums','Socket','Sunghoon hair front shell','Sunghoon hair back cap']
for n in HEAD:
    o=bpy.data.objects.get(n)
    if o: o.location.z-=DZ
    else: print('MISSING head object',n)
empty=bpy.data.objects.get('Tilted crown')
if empty: empty.location.z-=DZ
bpy.context.view_layer.update()
smw=skin.matrix_world; sinv=smw.inverted()
print('HEAD lowered by',DZ,'skin origin z',round(skin.location.z,4))
# 2) garment loft profile: flush to body slope below, compressed throat/collar above (z,rx,ryf,ryb,cy)
PROFILE=[
 (1.395,0.074,0.032,0.054,-0.006),
 (1.408,0.070,0.029,0.048,-0.007),
 (1.424,0.064,0.027,0.038,-0.009),
 (1.438,0.060,0.032,0.032,-0.011),
 (1.450,0.061,0.038,0.038,-0.011),
 (1.460,0.063,0.040,0.042,-0.011),
 (1.472,0.063,0.040,0.042,-0.011),
 (1.480,0.065,0.043,0.046,-0.011),
]
CX=0.001
def radii(z): return interp(PROFILE,z)
def top_z(a):
    base=1.472+0.006*math.sin(a)-0.0005*math.cos(2*a)
    d=a-3*math.pi/2
    while d>math.pi: d-=2*math.pi
    while d<-math.pi: d+=2*math.pi
    return base-0.043*math.exp(-(d/0.42)**2)  # open V at front centre
def bot_z(a):
    f=max(0.0,-math.sin(a))
    return 1.400-0.012*f  # front hem 1.388 covers lowered neck sides below band
def surf_point(a,z,extra=0.0):
    rx,ryf,ryb,cy=radii(z); s=math.sin(a); c=math.cos(a)
    if s>0:
        e=1.0-0.48*((s**0.65)*smooth(0.0,0.35,s))
        xc=(rx+extra)*(1.0 if c>=0 else -1.0)*(abs(c)**e)
        yc=(ryb+extra)*(s**e)
        return Vector((CX+xc, cy+yc, z))
    return Vector((CX+(rx+extra)*c, cy+(ryf+extra)*s, z))
def front_y(z):
    rx,ryf,ryb,cy=radii(z); return cy-ryf
# clearance check: compressed skin vs garment outer wall (below top edge)
worst=-9.0
for v in skin.data.vertices:
    p=smw@v.co
    if p.z<1.40 or p.z>1.53: continue
    rx_,ryf_,ryb_,cy_=radii(p.z)
    dx=p.x-CX; dy=p.y-cy_; r=math.hypot(dx,dy)
    if r<1e-6: continue
    a=math.atan2(dy,dx)
    if p.z>top_z(a)-0.001: continue
    sp=surf_point(a,p.z); rc=math.hypot(sp.x-CX,sp.y-cy_)
    worst=max(worst,r-rc)
print('SKIN clearance worst excess mm (neg=clear)',round(worst*1000,2))
# 3) body stub poke-fix z>1.425
bd=bpy.data.objects['Body_TRELLIS2_Costume']; bmw=bd.matrix_world; binv=bmw.inverted(); me=bd.data
nfix=0
for v in me.vertices:
    p=bmw@v.co
    if p.z<=1.405: continue
    rx_c,ryf_c,ryb_c,cy_c=radii(p.z)
    dx=p.x-CX; dy=p.y-cy_c; r=math.hypot(dx,dy)
    if r>0.14 or r<1e-6: continue
    w=smooth(0.14,0.11,r)
    if w<=0.001: continue
    ca,sa=dx/r,dy/r; ry_c=ryb_c if sa>0 else ryf_c
    r_ell=1.0/math.sqrt((ca/rx_c)**2+(sa/ry_c)**2)
    r_lim=r_ell-0.0065
    if r>r_lim:
        nr=r_lim*w+r*(1-w); v.co=binv@Vector((CX+ca*nr,cy_c+sa*nr,p.z)); nfix+=1
me.update(); print('BODY stub poke-fix verts',nfix)
# 4) garment loft + UVs + solidify (inner = cream lining)
SEG=72; LEVELS=[0.0,0.14,0.30,0.46,0.62,0.78,0.90,1.0]
verts=[]; uvs=[]; faces=[]
for t in LEVELS:
    for i in range(SEG):
        a=2*math.pi*i/SEG; z=bot_z(a)+(top_z(a)-bot_z(a))*t
        p=surf_point(a,z); verts.append((p.x,p.y,p.z)); uvs.append((0.30224609375+(lambda phi: (phi if phi<=1 else 2.0-phi))((a/(2*math.pi)*2.0)%2.0)*(0.32568359375-0.30224609375), 0.333984375+t*(0.357421875-0.333984375)))
for li in range(len(LEVELS)-1):
    b0=li*SEG; b1=(li+1)*SEG
    for i in range(SEG):
        j=(i+1)%SEG; faces.append((b0+i,b0+j,b1+j,b1+i))
cme=bpy.data.meshes.new('CollarPanelMesh'); cme.from_pydata(verts,[],faces); cme.update()
uvl=cme.uv_layers.new(name='UVMap')
for loop in cme.loops: uvl.data[loop.index].uv=uvs[loop.vertex_index]
panel=bpy.data.objects.new('Collar_stand_V32_neckfix',cme); sc.collection.objects.link(panel)
for poly in cme.polygons: poly.use_smooth=True
def set_inp(mat,name,val):
    bs=mat.node_tree.nodes['Principled BSDF']
    if name in bs.inputs: bs.inputs[name].default_value=val
cmat=bpy.data.materials.get('MAT_Sunghoon_TRELLIS2_PBR')
print('panel material = body material:',cmat.name if cmat else None)
lmat=bpy.data.materials.new('Collar cream lining V32'); lmat.use_nodes=True
set_inp(lmat,'Base Color',(0.80,0.72,0.57,1.0)); set_inp(lmat,'Roughness',0.85)
cme.materials.append(cmat); cme.materials.append(lmat)
mod=panel.modifiers.new('thickness','SOLIDIFY'); mod.thickness=0.0035; mod.offset=-1.0
try: mod.material_offset=1
except Exception as e: print('material_offset err',e)
try: mod.use_rim=True
except Exception: pass
bpy.context.view_layer.objects.active=panel; panel.select_set(True)
bpy.ops.object.modifier_apply(modifier=mod.name); panel.select_set(False)
# (no added brooch/placket: original painted brooch + gold tip on body serve below collar hem)
print('top front/side/back',round(top_z(3*math.pi/2),3),round(top_z(0),3),round(top_z(math.pi/2),3))
# neck completion tube: fills slab-thin back of neck, edges buried in collar/skin
TPROF=[
 (1.425,0.0493,0.0178,0.0178,-0.011),
 (1.445,0.0508,0.0268,0.0258,-0.011),
 (1.462,0.0533,0.0338,0.0328,-0.011),
 (1.478,0.0560,0.0410,0.0390,-0.013),
]
def tradii(z): return interp(TPROF,z)
def tube_top(a): return 1.471+0.015*math.sin(a)-0.0005*math.cos(2*a)
tverts=[]; tfaces=[]
TSEG=72; TLEV=[0.0,0.35,0.65,0.85,1.0]
for tt in TLEV:
    for i in range(TSEG):
        aa=2*math.pi*i/TSEG; zz=1.425+(tube_top(aa)-1.425)*tt
        trx,tryf,tryb,tcy=tradii(zz); ss=math.sin(aa); ryy=tryb if ss>0 else tryf
        tsc=1.0-0.10*smooth(0.80,1.0,tt)
        tverts.append((CX+trx*tsc*math.cos(aa), tcy+(ryy*tsc)*ss, zz))
for li in range(len(TLEV)-1):
    b0=li*TSEG; b1=(li+1)*TSEG
    for i in range(TSEG):
        j=(i+1)%TSEG; tfaces.append((b0+i,b0+j,b1+j,b1+i))
tme=bpy.data.meshes.new('NeckTubeMesh'); tme.from_pydata(tverts,[],tfaces); tme.update()
tube=bpy.data.objects.new('Neck_completion_tube_V32',tme); sc.collection.objects.link(tube)
for poly in tme.polygons: poly.use_smooth=True
smat=bpy.data.materials.new('Neck skin completion'); smat.use_nodes=True
set_inp(smat,'Base Color',(0.275,0.181,0.145,1.0)); set_inp(smat,'Roughness',0.6); set_inp(smat,'Specular IOR Level',0.35)
tme.materials.append(smat)
bpy.ops.file.pack_all()
out=ROOT/'renders'/'snaphead'/'Sunghoon_Complete_V32'; out.mkdir(parents=True,exist_ok=True)
def shot(name,loc,target,scale,rx,ry):
    cam=bpy.data.objects.get(name)
    if cam is None:
        cd=bpy.data.cameras.new(name); cam=bpy.data.objects.new(name,cd); sc.collection.objects.link(cam)
    cam.location=loc; cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO'; cam.data.ortho_scale=scale; sc.camera=cam
    sc.render.resolution_x=rx; sc.render.resolution_y=ry; sc.render.filepath=str(out/f'{name}.png'); bpy.ops.render.render(write_still=True)
sc.cycles.samples=64
shot('front',(0,-6,0.99),(0,0,0.96),2.05,900,1400)
shot('threequarter',(3.2,-5.2,1.2),(0,0,0.96),2.05,900,1400)
shot('side',(6,0,1.0),(0,0,0.96),2.05,900,1400)
shot('back',(0,6,0.99),(0,0,0.96),2.05,900,1400)
shot('face_front',(0,-4,1.580),(0,0,1.580),0.50,1000,1000)
shot('face_threequarter',(2.2,-3.4,1.620),(0,0,1.580),0.50,1000,1000)
shot('face_side',(4,0,1.590),(0,0,1.580),0.50,1000,1000)
shot('face_other',(-2.2,-3.4,1.620),(0,0,1.580),0.50,1000,1000)
shot('neck_front',(0,-3,1.450),(0,-0.01,1.450),0.34,900,900)
shot('neck_side',(3,0,1.450),(0,0,1.450),0.34,900,900)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'models/Sunghoon_Complete_V32.blend'))
bpy.ops.object.select_all(action='DESELECT')
for o in sc.objects:
    if o.type in ('MESH','CURVE') and o.name!='Studio floor': o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(ROOT/'models/Sunghoon_Complete_V32.glb'),export_format='GLB',export_apply=True,use_selection=True,export_cameras=False,export_lights=False)
print('DONE V32')
