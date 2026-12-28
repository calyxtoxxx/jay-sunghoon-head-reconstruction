import bpy, sys, os, math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
inp,outdir,tag=argv[0],argv[1],argv[2]
bpy.ops.wm.open_mainfile(filepath=inp); os.makedirs(outdir,exist_ok=True); sc=bpy.context.scene
world=bpy.data.worlds.new('W_QC'); sc.world=world; world.use_nodes=True; world.node_tree.nodes['Background'].inputs['Color'].default_value=(.065,.07,.085,1); world.node_tree.nodes['Background'].inputs['Strength'].default_value=.65
for o in list(sc.objects):
    if o.type in {'LIGHT','CAMERA'}: bpy.data.objects.remove(o,do_unlink=True)
def area(n,loc,e,c,s,t):
    ld=bpy.data.lights.new(n,'AREA'); ld.energy=e; ld.color=c; ld.shape='DISK'; ld.size=s; ob=bpy.data.objects.new(n,ld); sc.collection.objects.link(ob); ob.location=loc; ob.rotation_euler=(Vector(t)-ob.location).to_track_quat('-Z','Y').to_euler()
area('Key',(-1.2,-2.2,2.7),220,(1,.92,.84),1.6,(0,0,1.25)); area('Fill',(1.5,-1.7,2.2),95,(.82,.9,1),1.5,(0,0,1.25)); area('Rim',(.6,2.0,2.7),150,(.86,.9,1),1.3,(0,0,1.25))
cd=bpy.data.cameras.new('Cam'); cd.type='ORTHO'; cam=bpy.data.objects.new('Cam',cd); sc.collection.objects.link(cam); sc.camera=cam
sc.render.engine='BLENDER_EEVEE'; sc.render.resolution_x=620; sc.render.resolution_y=760; sc.render.resolution_percentage=100; sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=93; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
def shots(prefix,target,scale,views,elev=.0):
    t=Vector(target); cd.ortho_scale=scale
    for deg in views:
        a=math.radians(deg); cam.location=t+Vector((math.sin(a)*4,-math.cos(a)*4,elev)); cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler(); sc.render.filepath=os.path.join(outdir,f'{tag}_{prefix}_{deg:03d}.jpg'); bpy.ops.render.render(write_still=True)
shots('bust',(0.025,0,1.64),.68,[0,20,35,50,65,90,180,270,315],.10)
shots('body',(0,0,1.00),2.30,[0,35,90,180,315],.25)
print('DONE',tag)
