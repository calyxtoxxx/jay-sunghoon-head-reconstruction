"""Custom close-up QC renders. Run:
blender -b --factory-startup -P qc_custom.py -- <blend> <outdir> <tag> <views.json>
views.json: [{"name":"temple_L","az":30,"el":5,"ortho":0.14,"tx":0.06,"ty":0.0,"tz":1.52}, ...]  az: 0=front, +=character left(+X)
"""
import bpy, sys, os, math, json
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
inp, outdir, tag, vj = argv[0], argv[1], argv[2], argv[3]
views = json.load(open(vj))
CLAY = os.environ.get('QC_CLAY', '0') == '1'
os.makedirs(outdir, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=inp)
sc = bpy.context.scene
if CLAY:
    cm = bpy.data.materials.new('CLAY_TMP'); cm.use_nodes = True
    b = next(n for n in cm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.62, .6, .58, 1); b.inputs['Roughness'].default_value = .55
    for o in sc.objects:
        if o.type == 'MESH' and o.name == 'FACE_FLOW_TRELLIS2_SWAPPED_HEAD':
            for i in range(len(o.data.materials)): o.data.materials[i] = cm
        if o.name in ('SUNGHOON_REMAKE_BODY_NO_OLD_HEAD',): o.hide_render = True
for o in list(sc.objects):
    if o.type in {'LIGHT', 'CAMERA'} and o.name.startswith('QC_'): bpy.data.objects.remove(o, do_unlink=True)
world = bpy.data.worlds.get('W_QC_REC') or bpy.data.worlds.new('W_QC_REC'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.09, .095, .11, 1); world.node_tree.nodes['Background'].inputs['Strength'].default_value = .5
def area(n, loc, e, c, s, t):
    ld = bpy.data.lights.new(n, 'AREA'); ld.shape = 'DISK'; ld.energy = e; ld.color = c; ld.size = s
    ob = bpy.data.objects.new(n, ld); sc.collection.objects.link(ob); ob.location = Vector(loc)
    ob.rotation_euler = (Vector(t) - ob.location).to_track_quat('-Z', 'Y').to_euler()
area('QC_Key', (-1.0, -2.0, 2.4), 62, (1, .94, .88), 1.4, (0, 0, 1.56)); area('QC_Fill', (1.3, -1.6, 2.0), 24, (.85, .92, 1), 1.4, (0, 0, 1.56))
area('QC_Rim', (.4, 1.8, 2.4), 36, (.9, .93, 1), 1.2, (0, 0, 1.56)); area('QC_Bounce', (0, -.5, 1.0), 8, (1, .9, .85), 1.0, (0, 0, 1.5))
cd = bpy.data.cameras.new('QC_CAM'); cam = bpy.data.objects.new('QC_CAM', cd); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.clip_start = 0.01; cam.data.clip_end = 50.0; sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 800; sc.render.resolution_y = 800; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0.0
for v in views:
    t = Vector((v.get('tx', 0.045), v.get('ty', 0.0), v.get('tz', 1.515)))
    a = math.radians(v['az']); e = math.radians(v.get('el', 0.0)); R = 4.0
    off = Vector((math.sin(a) * math.cos(e) * R, -math.cos(a) * math.cos(e) * R, math.sin(e) * R))
    cam.location = t + off; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = v['ortho']
    sc.render.filepath = os.path.join(outdir, f'{tag}_{v["name"]}.jpg'); bpy.ops.render.render(write_still=True)
print('CUSTOM_DONE', outdir, tag, len(views))
