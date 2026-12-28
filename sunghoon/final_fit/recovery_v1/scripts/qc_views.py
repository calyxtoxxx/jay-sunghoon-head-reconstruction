"""Neutral multi-angle QC render for recovery. Run:
blender -b --factory-startup -P qc_views.py -- <blend> <outdir> <tag> [ortho_target_z]
"""
import bpy, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
inp, outdir, tag = argv[0], argv[1], argv[2]
tz = float(argv[3]) if len(argv) > 3 else 1.565
os.makedirs(outdir, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=inp)
sc = bpy.context.scene
for o in list(sc.objects):
    if o.type in {'LIGHT', 'CAMERA'} and o.name.startswith('QC_'):
        bpy.data.objects.remove(o, do_unlink=True)
world = bpy.data.worlds.get('W_QC_REC') or bpy.data.worlds.new('W_QC_REC'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.09, .095, .11, 1); world.node_tree.nodes['Background'].inputs['Strength'].default_value = .5
def area(n, loc, e, c, s, t):
    ld = bpy.data.lights.new(n, 'AREA'); ld.shape = 'DISK'; ld.energy = e; ld.color = c; ld.size = s
    ob = bpy.data.objects.new(n, ld); sc.collection.objects.link(ob); ob.location = Vector(loc)
    ob.rotation_euler = (Vector(t) - ob.location).to_track_quat('-Z', 'Y').to_euler()
area('QC_Key', (-1.0, -2.0, 2.4), 62, (1, .94, .88), 1.4, (0, 0, 1.56)); area('QC_Fill', (1.3, -1.6, 2.0), 24, (.85, .92, 1), 1.4, (0, 0, 1.56))
area('QC_Rim', (.4, 1.8, 2.4), 36, (.9, .93, 1), 1.2, (0, 0, 1.56)); area('QC_Bounce', (0, -.5, 1.0), 8, (1, .9, .85), 1.0, (0, 0, 1.5))
cd = bpy.data.cameras.new('QC_CAM'); cam = bpy.data.objects.new('QC_CAM', cd); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = .40; cam.data.clip_start = 0.01; cam.data.clip_end = 50.0
sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 560; sc.render.resolution_y = 720; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0.0
t = Vector((0.045, 0, tz))
VIEWS = (('front', 0), ('left34', 40), ('right34', 320), ('leftprofile', 90), ('rightprofile', 270), ('rear34', 145), ('rear', 180))
for name, deg in VIEWS:
    a = math.radians(deg); cam.location = t + Vector((math.sin(a) * 4, -math.cos(a) * 4, .04))
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(outdir, f'{tag}_{name}.jpg'); bpy.ops.render.render(write_still=True)
print('QC_DONE', outdir, tag)
