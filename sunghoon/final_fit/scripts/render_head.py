import bpy, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
atlas, outdir, tag = argv[0], argv[1], argv[2]
hide_neck = len(argv) > 3 and argv[3] == 'hide_neck'
if atlas == 'KEEP':
    bpy.ops.wm.open_mainfile(filepath=os.environ.get('HANDS_ON_BLEND', r"F:\jhcse\jay\sunghoon\Sunghoon_HANDS_ON_FINAL.blend"))
else:
    bpy.ops.wm.open_mainfile(filepath=r"F:\jhcse\jay\sunghoon\work_fix\v2\hands_on.blend")
os.makedirs(outdir, exist_ok=True)
sc = bpy.context.scene
head = bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']
neck = bpy.data.objects.get('GEO_Old_Neck_Collar')
body = bpy.data.objects['SUNGHOON_REMAKE_BODY_NO_OLD_HEAD']
# swap base-color atlas in the head material
mat = head.data.materials[0]
for n in mat.node_tree.nodes:
    if atlas != 'KEEP' and n.type == 'TEX_IMAGE' and n.image and n.image.size[0] == 2048:
        old = n.image
        im = bpy.data.images.load(atlas, check_existing=False)
        im.name = tag + '_atlas'
        if len(argv) > 4 and argv[4] == 'second':
            # leave first 2048 image (normal/occlusion), swap the base-colour slot by link name below
            pass
        n.image = im
        try:
            im.pack()
        except Exception as e:
            print('pack skipped', e)
print('HEAD NODES', [(n.name, n.type, n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in mat.node_tree.nodes], flush=True)
print('LINKS', [(l.from_node.name+'.'+l.from_socket.name, l.to_node.name+'.'+l.to_socket.name) for l in mat.node_tree.links], flush=True)
if hide_neck and neck:
    neck.hide_render = True
# neutral studio
world = bpy.data.worlds.new('W_QC'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.075, 0.08, 0.095, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.65
for o in list(sc.objects):
    if o.type in {'LIGHT', 'CAMERA'}:
        bpy.data.objects.remove(o, do_unlink=True)
def area(name, loc, energy, color, size):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.color = color; ld.shape = 'DISK'; ld.size = size
    ob = bpy.data.objects.new(name, ld); sc.collection.objects.link(ob); ob.location = loc
    d = Vector((0.045, 0.0, 1.52)) - ob.location; ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return ob
area('Light_Key', (-0.9, -1.4, 2.25), 125, (1.0, 0.92, 0.84), 1.0)
area('Light_Fill', (1.1, -1.1, 1.75), 65, (0.82, 0.9, 1.0), 1.2)
area('Light_Rim', (0.45, 1.3, 2.15), 100, (0.86, 0.9, 1.0), 0.8)
camd = bpy.data.cameras.new('QC_Cam'); camd.type = 'ORTHO'; camd.ortho_scale = 0.55
cam = bpy.data.objects.new('QC_Cam', camd); sc.collection.objects.link(cam); sc.camera = cam
target = Vector((0.045, 0.0, 1.505))
sc.render.engine = 'BLENDER_EEVEE'
try:
    sc.eevee.taa_render_samples = 16
except Exception:
    pass
sc.render.resolution_x = 540; sc.render.resolution_y = 660; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
views = [0, 20, 35, 50, 65, 90, 180, 270, 315]
for deg in views:
    a = math.radians(deg)
    cam.location = target + Vector((math.sin(a) * 3.0, -math.cos(a) * 3.0, 0.10))
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(outdir, f'{tag}_{deg:03d}.jpg')
    bpy.ops.render.render(write_still=True)
# QC renders only; do not overwrite the packed master from this preview scene.
print('DONE', tag, flush=True)
