"""Render 4 fixed QC views (front, three-quarter, left profile, right profile).
Usage: blender -b --factory-startup -P render_qc.py -- <in.blend> <outdir> <tag> [clay]
"""
import bpy, sys, os, math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
inp,outdir,tag=argv[0],argv[1],argv[2]
mode=argv[3] if len(argv)>3 else 'mat'
bpy.ops.wm.open_mainfile(filepath=inp); os.makedirs(outdir,exist_ok=True); sc=bpy.context.scene
# clear existing lights/cameras
for o in list(sc.objects):
    if o.type in {'LIGHT','CAMERA'}: bpy.data.objects.remove(o,do_unlink=True)
world=bpy.data.worlds.new('W_QC'); sc.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.09,.095,.11,1); world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
def area(n,loc,e,c,s,t):
    ld=bpy.data.lights.new(n,'AREA'); ld.energy=e; ld.color=c; ld.shape='DISK'; ld.size=s; ob=bpy.data.objects.new(n,ld); sc.collection.objects.link(ob); ob.location=loc; ob.rotation_euler=(Vector(t)-ob.location).to_track_quat('-Z','Y').to_euler()
area('Key',(-1.0,-2.0,2.4),62,(1,.94,.88),1.4,(0,0,1.56)); area('Fill',(1.3,-1.6,2.0),24,(.85,.92,1),1.4,(0,0,1.56)); area('Rim',(.4,1.8,2.4),36,(.9,.93,1),1.2,(0,0,1.56)); area('Bounce',(0,-.5,1.0),8,(1,.9,.85),1.0,(0,0,1.5))
if mode=='clay':
    cm=bpy.data.materials.new('CLAY_QC'); cm.use_nodes=True
    b=cm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.55,.55,.58,1); b.inputs['Roughness'].default_value=.55
    for o in sc.objects:
        if o.type=='MESH':
            o.data.materials.clear(); o.data.materials.append(cm)
if mode=='headonly':
    for o in list(sc.objects):
        if o.type=='MESH' and o.name!='FACE_FLOW_TRELLIS2_SWAPPED_HEAD': o.hide_render=True
cd=bpy.data.cameras.new('Cam'); cd.type='ORTHO'; cam=bpy.data.objects.new('Cam',cd); sc.collection.objects.link(cam); sc.camera=cam
sc.render.engine='BLENDER_EEVEE'; sc.render.resolution_x=600; sc.render.resolution_y=720; sc.render.resolution_percentage=100
sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=94
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=0.0
t=Vector((0.045,0,1.565)); cd.ortho_scale=.40
for name,deg in (('front',0),('threequarter',35),('leftprofile',90),('rightprofile',270)):
    a=math.radians(deg); cam.location=t+Vector((math.sin(a)*4,-math.cos(a)*4,.04)); cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=os.path.join(outdir,f'{tag}_{name}.jpg'); bpy.ops.render.render(write_still=True)
print('QC_DONE',outdir,tag,mode)
