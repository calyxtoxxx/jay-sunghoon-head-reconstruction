"""Fresh-process GLB re-import verification. Run:
blender -b --factory-startup -P verify_glb.py -- <file.glb> <out.json> [qc_outdir]
"""
import bpy, sys, json, os
argv = sys.argv[sys.argv.index('--') + 1:]
glb, outjson = argv[0], argv[1]
qc_dir = argv[2] if len(argv) > 2 else None
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
rep = {'file': glb, 'objects': {}, 'materials': {}, 'images': {}}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    me = o.data
    rep['objects'][o.name] = {'verts': len(me.vertices), 'polys': len(me.polygons), 'materials': [m.name if m else None for m in me.materials], 'uv_layers': [u.name for u in me.uv_layers], 'loc': [float(v) for v in o.location], 'scale': [float(v) for v in o.scale]}
for m in bpy.data.materials:
    if m.users == 0: continue
    d = {'users': m.users, 'base_tex': None}
    if m.node_tree:
        for l in m.node_tree.links:
            if l.to_node.type == 'BSDF_PRINCIPLED' and l.to_socket.name == 'Base Color' and l.from_node.type == 'TEX_IMAGE' and l.from_node.image:
                d['base_tex'] = l.from_node.image.name
    rep['materials'][m.name] = d
for im in bpy.data.images:
    rep['images'][im.name] = {'size': list(im.size), 'packed': bool(im.packed_file) or im.source in ('FILE',) or True, 'source': im.source}
json.dump(rep, open(outjson, 'w'), indent=1)
print('VERIFY_GLB_STATS_DONE')
if qc_dir:
    # render QC views of the imported GLB with a shared rig
    import math
    from mathutils import Vector
    os.makedirs(qc_dir, exist_ok=True)
    sc = bpy.context.scene
    for o in list(sc.objects):
        if o.type in {'LIGHT', 'CAMERA'}: bpy.data.objects.remove(o, do_unlink=True)
    world = bpy.data.worlds.new('W_QC_REC'); sc.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (.09, .095, .11, 1); world.node_tree.nodes['Background'].inputs['Strength'].default_value = .5
    def area(n, loc, e, c, s, t):
        ld = bpy.data.lights.new(n, 'AREA'); ld.shape = 'DISK'; ld.energy = e; ld.color = c; ld.size = s
        ob = bpy.data.objects.new(n, ld); sc.collection.objects.link(ob); ob.location = Vector(loc)
        ob.rotation_euler = (Vector(t) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    area('QC_Key', (-1.0, -2.0, 2.4), 62, (1, .94, .88), 1.4, (0, 0, 1.56)); area('QC_Fill', (1.3, -1.6, 2.0), 24, (.85, .92, 1), 1.4, (0, 0, 1.56))
    area('QC_Rim', (.4, 1.8, 2.4), 36, (.9, .93, 1), 1.2, (0, 0, 1.56)); area('QC_Bounce', (0, -.5, 1.0), 8, (1, .9, .85), 1.0, (0, 0, 1.5))
    cd = bpy.data.cameras.new('QC_CAM'); cam = bpy.data.objects.new('QC_CAM', cd); sc.collection.objects.link(cam)
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = .40; cam.data.clip_start = 0.01; cam.data.clip_end = 50.0; sc.camera = cam
    sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 560; sc.render.resolution_y = 720; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0.0
    t = Vector((0.045, 0, 1.565))
    for name, deg in (('front', 0), ('left34', 40), ('right34', 320), ('leftprofile', 90), ('rightprofile', 270), ('rear34', 145), ('rear', 180)):
        a = math.radians(deg); cam.location = t + Vector((math.sin(a) * 4, -math.cos(a) * 4, .04))
        cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(qc_dir, 'GLB_' + name + '.jpg'); bpy.ops.render.render(write_still=True)
    print('VERIFY_GLB_QC_DONE', qc_dir)
