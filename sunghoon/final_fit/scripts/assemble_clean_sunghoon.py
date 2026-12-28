"""Assemble the clean contiguous replacement head + rebuilt crown onto the preserved Sunghoon body.
Writes a versioned experiment; never overwrites Sunghoon_HANDS_ON_FINAL.blend.
Run: blender -b --factory-startup -P assemble_clean_sunghoon.py -- <head.blend> <out.blend> <out.glb>
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix
argv=sys.argv[sys.argv.index('--')+1:]
HEAD_BLEND, OUT_BLEND, OUT_GLB = argv[0],argv[1],argv[2]
bpy.ops.wm.open_mainfile(filepath=r'F:\jhcse\jay\sunghoon\Sunghoon_HANDS_ON_FINAL.blend')
sc=bpy.context.scene
body=bpy.data.objects['SUNGHOON_REMAKE_BODY_NO_OLD_HEAD']
# preserve existing good work; remove only the defective head / temporary neck from the active scene
for n in ['FACE_FLOW_TRELLIS2_SWAPPED_HEAD','GEO_Neck_Clean']:
    o=bpy.data.objects.get(n)
    if o: bpy.data.objects.remove(o,do_unlink=True)
# append clean head pieces
want=['GEO_Head_Clean','GEO_Hair_Base','GEO_Hair_Strands']
with bpy.data.libraries.load(HEAD_BLEND, link=False) as (df,dt):
    dt.objects=[n for n in want if n in df.objects]
new_objs=[o for o in dt.objects if o]
for o in new_objs:
    sc.collection.objects.link(o)
print('appended',[o.name for o in new_objs],flush=True)
col=bpy.data.collections.new('COL_SUNGHOON_CLEAN_CHARACTER'); sc.collection.children.link(col)
for o in new_objs:
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
# ---------------- clean rebuilt crown ----------------
gold=bpy.data.materials.new('MAT_CROWN_GOLD'); gold.use_nodes=True; gb=gold.node_tree.nodes.get('Principled BSDF'); gb.inputs['Base Color'].default_value=(.72,.43,.11,1); gb.inputs['Metallic'].default_value=.92; gb.inputs['Roughness'].default_value=.27
pearl=bpy.data.materials.new('MAT_CROWN_PEARL'); pearl.use_nodes=True; pb=pearl.node_tree.nodes.get('Principled BSDF'); pb.inputs['Base Color'].default_value=(.88,.82,.68,1); pb.inputs['Roughness'].default_value=.22; pb.inputs['Specular IOR Level'].default_value=.5
sapph=bpy.data.materials.new('MAT_CROWN_SAPPHIRE'); sapph.use_nodes=True; sb=sapph.node_tree.nodes.get('Principled BSDF'); sb.inputs['Base Color'].default_value=(.015,.065,.55,1); sb.inputs['Metallic'].default_value=.28; sb.inputs['Roughness'].default_value=.12; sb.inputs['Specular IOR Level'].default_value=.6
CX=.045; CY=.006
# band ring
def band_mesh(name,rx,ry,h,zc,thick,seg=72):
    bm=bmesh.new(); rxo=rx+thick; ryo=ry+thick; rings=[]
    for z,r1,r2 in [(zc-h/2,rx,ry),(zc-h/2,rxo,ryo),(zc+h/2,rxo,ryo),(zc+h/2,rx,ry)]:
        rings.append([bm.verts.new((CX+r1*math.sin(2*math.pi*i/seg),CY-r2*math.cos(2*math.pi*i/seg),z)) for i in range(seg)])
    for k in range(4):
        a=rings[k]; b=rings[(k+1)%4]
        for i in range(seg): bm.faces.new((a[i],a[(i+1)%seg],b[(i+1)%seg],b[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new(name+'_mesh'); bm.to_mesh(me); bm.free(); return me
me=band_mesh('GEO_Crown_Band',.114,.109,.041,1.688,.011)
band=bpy.data.objects.new('GEO_Crown_Band',me); sc.collection.objects.link(band); me.materials.append(gold)
for p in me.polygons: p.use_smooth=True
bev=band.modifiers.new('Bevel','BEVEL'); bev.width=.0025; bev.segments=2; bev.limit_method='ANGLE'; bev.angle_limit=math.radians(35)
# prongs + pearls + sapphires
bm=bmesh.new(); prongs=8; tips=[]
for k in range(prongs):
    a=2*math.pi*k/prongs; radial=Vector((math.sin(a),-math.cos(a),0)); tang=Vector((math.cos(a),math.sin(a),0))
    base=Vector((CX,CY,1.704))+radial*.113
    halfw=.018 if k%2==0 else .015; topz=1.784 if k%2==0 else 1.768; topw=.0055
    # diamond spike extruded by thickness, with a small drop below the top pearl
    profile=[(-halfw,0),(halfw,0),(topw,topz-1.704),(-topw,topz-1.704)]
    halfT=.007
    front=[bm.verts.new(base+radial*halfT+tang*u+Vector((0,0,z))) for u,z in profile]
    back=[bm.verts.new(base-radial*halfT+tang*u+Vector((0,0,z))) for u,z in profile]
    bm.faces.new(front); bm.faces.new(list(reversed(back)))
    for i in range(4): bm.faces.new((front[i],back[i],back[(i+1)%4],front[(i+1)%4]))
    tips.append((base+Vector((0,0,topz-1.704))).copy())
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
pme=bpy.data.meshes.new('GEO_Crown_Prongs_mesh'); bm.to_mesh(pme); bm.free()
pr=bpy.data.objects.new('GEO_Crown_Prongs',pme); sc.collection.objects.link(pr); pme.materials.append(gold)
bev=pr.modifiers.new('Bevel','BEVEL'); bev.width=.003; bev.segments=2; bev.limit_method='ANGLE'; bev.angle_limit=math.radians(28)
# small base collars + pearls + gems
bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=.009,location=tips[0])
first_pearl=bpy.context.active_object
pearl_me=first_pearl.data; pearl_me.materials.append(pearl); bpy.data.objects.remove(first_pearl,do_unlink=True)
bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,radius=1.0,location=(0,0,0))
gem0=bpy.context.active_object; gem_base=gem0.data; gem_base.materials.append(sapph); bpy.data.objects.remove(gem0,do_unlink=True)
for k,pt in enumerate(tips):
    ob=bpy.data.objects.new('GEO_Crown_Pearl_%02d'%k,pearl_me.copy()); sc.collection.objects.link(ob); ob.location=pt; ob.scale=(1,1,1.08)
    for p in ob.data.polygons: p.use_smooth=True
    a=2*math.pi*k/prongs; radial=Vector((math.sin(a),-math.cos(a),0))
    gem=bpy.data.objects.new('GEO_Crown_Gem_%02d'%k,gem_base.copy()); sc.collection.objects.link(gem)
    gem.location=Vector((CX,CY,1.692))+radial*.119; gem.scale=(.0075,.0038,.011); gem.rotation_euler=(0,0,a)
    for p in gem.data.polygons: p.use_smooth=True
    # slim gold setting ring around gem (a short torus)
    bpy.ops.mesh.primitive_torus_add(major_radius=.0105,minor_radius=.0022,major_segments=24,minor_segments=8,location=(gem.location.x,gem.location.y,gem.location.z),rotation=(math.pi/2,0,a))
    tor=bpy.context.active_object; tor.name='GEO_Crown_GemSetting_%02d'%k; tor.scale=(.95,1.0,1.35); tor.data.materials.append(gold)
# tiny moulding ridge along band top/bottom
for zz in (1.671,1.706):
    me2=band_mesh('GEO_Crown_Ridge_'+str(zz),.115,.110,.005,zz,.008,72)
    ob=bpy.data.objects.new('GEO_Crown_Ridge_'+str(zz),me2); sc.collection.objects.link(ob); me2.materials.append(gold)
    for p in me2.polygons: p.use_smooth=True
# put crown pieces in own collection
ccol=bpy.data.collections.new('COL_SUNGHOON_CROWN_CLEAN'); sc.collection.children.link(ccol)
for o in list(sc.objects):
    if o.name.startswith('GEO_Crown_'): ccol.objects.link(o)
# keep body visible; capture render helpers in a separate QC collection not saved? Save scene clean.
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
bpy.ops.export_scene.gltf(filepath=OUT_GLB,export_format='GLB',export_yup=True,export_texcoords=True,export_normals=True,export_materials='EXPORT',export_cameras=False,export_lights=False,use_selection=False,export_apply=True)
print('ASSEMBLED',OUT_BLEND,OUT_GLB,'objects',len(sc.objects),flush=True)
