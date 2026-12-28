"""Verify geometry preservation, then export the fitted master to GLB.
Usage: blender -b --factory-startup -P verify_and_export.py -- <rejected.blend> <final.blend> <out.glb> <report.json>
"""
import bpy, sys, os, json, hashlib, numpy as np, time
argv=sys.argv[sys.argv.index('--')+1:]
rej,fin,glb,report=argv[0],argv[1],argv[2],argv[3]
def digest(o):
    m=o.data
    co=np.empty(len(m.vertices)*3,dtype=np.float32); m.vertices.foreach_get('co',co)
    lv=np.empty(len(m.loops),dtype=np.int32); m.loops.foreach_get('vertex_index',lv)
    lt=np.empty(len(m.polygons),dtype=np.int32); m.polygons.foreach_get('loop_total',lt)
    h=hashlib.sha256(co.tobytes()+lv.tobytes()+lt.tobytes()).hexdigest()
    return h,len(m.vertices),len(m.polygons),len(m.loops)
res={'files':{}}
for tag,path in (('rejected',rej),('final',fin)):
    bpy.ops.wm.open_mainfile(filepath=path)
    d={'path':path,'sha256':hashlib.sha256(open(path,'rb').read()).hexdigest(),'size':os.path.getsize(path),'objects':{}}
    for o in bpy.context.scene.objects:
        e={'type':o.type}
        if o.type=='MESH':
            h,nv,npoly,nl=digest(o); e.update(verts=nv,polys=npoly,loops=nl,geometry_sha256=h,materials=[s.material.name if s.material else None for s in o.material_slots],uvs=[u.name for u in o.data.uv_layers])
        d['objects'][o.name]=e
    hd=bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']
    d['head_material']={'name':hd.data.materials[0].name,'nodes':[(n.name,n.bl_idname,getattr(n,'image',None).name if getattr(n,'image',None) else None) for n in hd.data.materials[0].node_tree.nodes]}
    for im in bpy.data.images:
        if im.name in ('SUNGHOON_FACE_FIT_ATLAS',) or im.name not in ('Render Result','Viewer Node'):
            pass
    d['packed_images']=[{'name':im.name,'size':list(im.size),'packed':bool(im.packed_file)} for im in bpy.data.images if im.name not in ('Render Result','Viewer Node')]
    res['files'][tag]=d
res['head_geometry_preserved']=res['files']['rejected']['objects']['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']['geometry_sha256']==res['files']['final']['objects']['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']['geometry_sha256']
res['body_geometry_preserved']=res['files']['rejected']['objects']['SUNGHOON_REMAKE_BODY_NO_OLD_HEAD']['geometry_sha256']==res['files']['final']['objects']['SUNGHOON_REMAKE_BODY_NO_OLD_HEAD']['geometry_sha256']
res['neck_geometry_preserved']=res['files']['rejected']['objects']['GEO_Neck_Clean']['geometry_sha256']==res['files']['final']['objects']['GEO_Neck_Clean']['geometry_sha256']
bpy.ops.wm.open_mainfile(filepath=fin)
for o in bpy.context.scene.objects:
    if o.type=='MESH':
        try: o.select_set(True)
        except Exception: pass
t0=time.time()
bpy.ops.export_scene.gltf(filepath=glb,export_format='GLB',use_selection=False,export_apply=False,export_texcoords=True,export_normals=True,export_materials='EXPORT',export_image_format='AUTO',export_cameras=False,export_lights=False,export_yup=True)
res['glb']={'path':glb,'size':os.path.getsize(glb),'sha256':hashlib.sha256(open(glb,'rb').read()).hexdigest(),'export_secs':time.time()-t0}
json.dump(res,open(report,'w'),indent=1)
print('VERIFY_EXPORT_DONE',json.dumps({'geometry_preserved':res['head_geometry_preserved'],'body_preserved':res['body_geometry_preserved'],'glb_mb':round(res['glb']['size']/1048576,2)}))
