"""Render the four required inspection views of a fitted blend (front, three-quarter, left/right profile).
Run: blender -b --factory-startup -P scripts/face_fit_v3/render_face_fit_qc.py -- <blend> <outdir> [tag]
"""
import bpy, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
inp, outdir = argv[0], argv[1]; tag = argv[2] if len(argv) > 2 else 'QC'
os.makedirs(outdir, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=inp)
sc = bpy.context.scene
for o in list(sc.objects):
    if o.type in {'LIGHT', 'CAMERA'} and o.name.startswith('QC_'):
        bpy.data.objects.remove(o, do_unlink=True)
world = bpy.data.worlds.get('W_FACE_FIT_QC') or bpy.data.worlds.new('W_FACE_FIT_QC'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.09, .095, .11, 1); world.node_tree.nodes['Background'].inputs['Strength'].default_value = .5
def area(n, loc, e, c, s, t):
    ob = bpy.data.objects.get(n)
    if ob is None:
        ld = bpy.data.lights.new(n, 'AREA'); ld.shape = 'DISK'; ob = bpy.data.objects.new(n, ld); sc.collection.objects.link(ob)
    ld = ob.data; ld.energy = e; ld.color = c; ld.size = s; ob.location = Vector(loc); ob.rotation_euler = (Vector(t)-ob.location).to_track_quat('-Z', 'Y').to_euler()
area('QC_Key', (-1.0, -2.0, 2.4), 62, (1, .94, .88), 1.4, (0, 0, 1.56)); area('QC_Fill', (1.3, -1.6, 2.0), 24, (.85, .92, 1), 1.4, (0, 0, 1.56))
area('QC_Rim', (.4, 1.8, 2.4), 36, (.9, .93, 1), 1.2, (0, 0, 1.56)); area('QC_Bounce', (0, -.5, 1.0), 8, (1, .9, .85), 1.0, (0, 0, 1.5))
cam = bpy.data.objects.get('QC_CAM')
if cam is None:
    cd = bpy.data.cameras.new('QC_CAM'); cam = bpy.data.objects.new('QC_CAM', cd); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = .40; cam.data.clip_start = 0.01; cam.data.clip_end = 50.0
sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 600; sc.render.resolution_y = 720; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 94
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0.0
t = Vector((0.045, 0, 1.565))
for name, deg in (('front', 0), ('threequarter', 35), ('leftprofile', 90), ('rightprofile', 270)):
    a = math.radians(deg); cam.location = t + Vector((math.sin(a)*4, -math.cos(a)*4, .04)); cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(outdir, f'{tag}_{name}.jpg'); bpy.ops.render.render(write_still=True)
print('FACE_FIT_QC_DONE', outdir, tag)
