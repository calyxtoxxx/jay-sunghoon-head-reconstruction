"""Replace the failed projection material on the existing Flow head with one coherent cylindrical
face atlas UV layout (no geometry edits).  Run:
blender -b --factory-startup -P apply_panorama_fit.py -- <in.blend> <panorama.png> <out.blend>
"""
import bpy, sys, os, numpy as np, json
argv=sys.argv[sys.argv.index('--')+1:]
inp,panorama,out=argv[0],argv[1],argv[2]
cfg=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'config.json'),encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=inp)
head=bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']; m=head.data
cx,cy,z0,z1=cfg['cx'],cfg['cy'],cfg['z0'],cfg['z1']; W,H=cfg['W'],cfg['H']
# ---- cylindrical UVs ----
nv=len(m.vertices)
co=np.empty(nv*3,dtype=np.float32); m.vertices.foreach_get('co',co); co=co.reshape(-1,3)
theta=np.arctan2(co[:,0]-cx,-(co[:,1]-cy)).astype(np.float64)
z=co[:,2].astype(np.float64)
nl=len(m.loops)
lv=np.empty(nl,dtype=np.int32); m.loops.foreach_get('vertex_index',lv)
lt=np.empty(len(m.polygons),dtype=np.int32); m.polygons.foreach_get('loop_total',lt)
ls=np.empty(len(m.polygons),dtype=np.int32); m.polygons.foreach_get('loop_start',ls)
th_l=theta[lv].copy()
# seam wrap: polygons crossing +-pi
tmin=np.minimum.reduceat(th_l,ls); tmax=np.maximum.reduceat(th_l,ls)
cross=(tmax-tmin)>np.pi
if cross.any():
    # broadcast polygon flag to loops
    flag=np.repeat(cross,lt)
    th_l[flag&(th_l<0)]+=2*np.pi
u=(th_l+np.pi)/(2*np.pi)
v=(z[lv]-z0)/(z1-z0)
uv=np.empty((nl,2),dtype=np.float32); uv[:,0]=u; uv[:,1]=v
uvl=m.uv_layers.get('UVMap') or m.uv_layers.new(name='UVMap')
m.uv_layers.active=uvl
uvl.data.foreach_set('uv',uv.ravel())
# ---- fresh material ----
mat=bpy.data.materials.get('MAT_FACE_FIT_CYLINDRICAL')
if mat is None:
    mat=bpy.data.materials.new('MAT_FACE_FIT_CYLINDRICAL')
mat.use_nodes=True; nt=mat.node_tree; nt.nodes.clear()
outn=nt.nodes.new('ShaderNodeOutputMaterial'); outn.location=(400,0)
bsdf=nt.nodes.new('ShaderNodeBsdfPrincipled'); bsdf.location=(100,0)
bsdf.inputs['Roughness'].default_value=0.62
try: bsdf.inputs['Specular IOR Level'].default_value=0.35
except Exception: pass
img=bpy.data.images.load(panorama,check_existing=False); img.name='SUNGHOON_FACE_FIT_ATLAS'; img.colorspace_settings.name='sRGB'
tex=nt.nodes.new('ShaderNodeTexImage'); tex.location=(-250,0); tex.image=img; tex.extension='REPEAT'; tex.interpolation='Linear'
nt.links.new(tex.outputs['Color'],bsdf.inputs['Base Color']); nt.links.new(bsdf.outputs['BSDF'],outn.inputs['Surface'])
# remove the failed projection material from the file so the old graph cannot be reused by mistake
old=bpy.data.materials.get('MAT_FACE_SOURCE_HEADCROWN_RETEXTURED')
m.materials.clear(); m.materials.append(mat)
if old is not None: old.use_fake_user=False
# pack and save
try: img.pack()
except Exception as e: print('pack warn',e)
bpy.ops.wm.save_as_mainfile(filepath=out)
print('FIT_SAVED',out,'loops',nl,'polys',len(m.polygons),'uv_range',float(uv[:,0].min()),float(uv[:,0].max()),float(uv[:,1].min()),float(uv[:,1].max()))
