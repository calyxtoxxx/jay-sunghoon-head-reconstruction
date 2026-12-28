"""Fresh-process GLB re-import verification + 2-view render of the imported GLB.
Usage: blender -b --factory-startup -P verify_glb.py -- <glb> <outdir> <report.json>
"""
import bpy, sys, os, json, math, hashlib
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]; glb,outdir,report=argv[0],argv[1],argv[2]; os.makedirs(outdir,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc=bpy.context.scene
res={'glb':glb,'size':os.path.getsize(glb),'sha256':hashlib.sha256(open(glb,'rb').read()).hexdigest(),'objects':{}}
for o in sc.objects:
    e={'type':o.type}
    if o.type=='MESH':
        m=o.data; e.update(verts=len(m.vertices),polys=len(m.polygons),materials=[s.material.name if s.material else None for s in o.material_slots],uvs=[u.name for u in m.uv_layers])
        bb=[o.matrix_world@Vector(c) for c in o.bound_box]; e['world_min']=[round(min(v[i] for v in bb),5) for i in range(3)]; e['world_max']=[round(max(v[i] for v in bb),5) for i in range(3)]
    res['objects'][o.name]=e
res['materials']=[{'name':m.name,'images':[n.image.name for n in m.node_tree.nodes if getattr(n,'image',None)] if m.use_nodes else []} for m in bpy.data.materials]
res['images']=[{'name':im.name,'size':list(im.size)} for im in bpy.data.images if im.name not in ('Render Result','Viewer Node')]
res['armatures']=len([o for o in sc.objects if o.type=='ARMATURE'])
# render the re-imported GLB with the same QC camera/lights
for o in list(sc.objects):
    if o.type in {'LIGHT','CAMERA'}: bpy.data.objects.remove(o,do_unlink=True)
world=bpy.data.worlds.new('W_QC'); sc.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.09,.095,.11,1); world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
def area(n,loc,e,c,s,t):
    ld=bpy.data.lights.new(n,'AREA'); ld.energy=e; ld.color=c; ld.shape='DISK'; ld.size=s; ob=bpy.data.objects.new(n,ld); sc.collection.objects.link(ob); ob.location=loc; ob.rotation_euler=(Vector(t)-ob.location).to_track_quat('-Z','Y').to_euler()
area('Key',(-1.0,-2.0,2.4),62,(1,.94,.88),1.4,(0,0,1.56)); area('Fill',(1.3,-1.6,2.0),24,(.85,.92,1),1.4,(0,0,1.56)); area('Rim',(.4,1.8,2.4),36,(.9,.93,1),1.2,(0,0,1.56)); area('Bounce',(0,-.5,1.0),8,(1,.9,.85),1.0,(0,0,1.5))
cd=bpy.data.cameras.new('Cam'); cd.type='ORTHO'; cam=bpy.data.objects.new('Cam',cd); sc.collection.objects.link(cam); sc.camera=cam
sc.render.engine='BLENDER_EEVEE'; sc.render.resolution_x=600; sc.render.resolution_y=720; sc.render.resolution_percentage=100; sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=94
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=0.0
t=Vector((0.045,0,1.565)); cd.ortho_scale=.40
for name,deg in (('front',0),('threequarter',35),('leftprofile',90),('rightprofile',270)):
    a=math.radians(deg); cam.location=t+Vector((math.sin(a)*4,-math.cos(a)*4,.04)); cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=os.path.join(outdir,f'GLB_{name}.jpg'); bpy.ops.render.render(write_still=True)
json.dump(res,open(report,'w'),indent=1)
print('GLB_VERIFY_DONE',json.dumps({k:(v['verts'] if isinstance(v,dict) and 'verts' in v else v) for k,v in list(res['objects'].items())[:5]}))
