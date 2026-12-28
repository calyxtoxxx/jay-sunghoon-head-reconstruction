"""Clay render (single grey material) for geometry inspection."""
import bpy, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
inp, outdir, tag = argv[0], argv[1], argv[2]
ortho = float(argv[3]) if len(argv) > 3 else 0.22
tx = float(argv[4]) if len(argv) > 4 else 0.045; ty = float(argv[5]) if len(argv) > 5 else 0.0; tz = float(argv[6]) if len(argv) > 6 else 1.515
os.makedirs(outdir, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=inp)
sc = bpy.context.scene
for o in list(sc.objects):
    if o.type in {'LIGHT', 'CAMERA'} and o.name.startswith('QC_'): bpy.data.objects.remove(o, do_unlink=True)
    if o.name == 'GEO_Neck_Clean': o.hide_render = True
m = bpy.data.materials.new('CLAY'); m.use_nodes = True
b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.62, .6, .58, 1); b.inputs['Roughness'].default_value = .55
for o in sc.objects:
    if o.type == 'MESH':
        for i in range(len(o.data.materials)): o.data.materials[i] = m
world = bpy.data.worlds.new('W_CLAY'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.05, .055, .065, 1); world.node_tree.nodes['Background'].inputs['Strength'].default_value = .5
def area(n, loc, e, c, s, t):
    ld = bpy.data.lights.new(n, 'AREA'); ld.shape = 'DISK'; ld.energy = e; ld.color = c; ld.size = s
    ob = bpy.data.objects.new(n, ld); sc.collection.objects.link(ob); ob.location = Vector(loc); ob.rotation_euler = (Vector(t) - ob.location).to_track_quat('-Z', 'Y').to_euler()
area('QC_Key', (-1.0, -2.0, 2.4), 62, (1, .94, .88), 1.4, (0, 0, 1.56)); area('QC_Fill', (1.3, -1.6, 2.0), 24, (.85, .92, 1), 1.4, (0, 0, 1.56))
area('QC_Rim', (.4, 1.8, 2.4), 36, (.9, .93, 1), 1.2, (0, 0, 1.56)); area('QC_Bounce', (0, -.5, 1.0), 8, (1, .9, .85), 1.0, (0, 0, 1.5))
cd = bpy.data.cameras.new('QC_CAM'); cam = bpy.data.objects.new('QC_CAM', cd); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho; cam.data.clip_start = 0.01; cam.data.clip_end = 50.0; sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 760; sc.render.resolution_y = 760; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95; sc.view_settings.view_transform = 'Standard'
t = Vector((tx, ty, tz))
for name, deg in (('front', 0), ('left34', 40), ('right34', 320), ('leftprofile', 90), ('rightprofile', 270), ('left60', 60), ('left75', 75)):
    a = math.radians(deg); cam.location = t + Vector((math.sin(a) * 4, -math.cos(a) * 4, .0)); cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(outdir, f'{tag}_{name}.jpg'); bpy.ops.render.render(write_still=True)
print('CLAY_DONE', outdir, tag)
