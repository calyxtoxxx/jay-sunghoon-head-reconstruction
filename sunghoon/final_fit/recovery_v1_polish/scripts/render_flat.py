"""Flat-lit orthographic renders (albedo as seen) of a blend. Run:
blender -b --factory-startup -P render_flat.py -- <blend> <outdir> <tag> [res]
Writes front.png, right.png, left.png (orthographic, standard view transform, emission)."""
import bpy, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
inp, outdir, tag = argv[0], argv[1], argv[2]
res = int(argv[3]) if len(argv) > 3 else 1200
os.makedirs(outdir, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=inp)
sc = bpy.context.scene
for o in list(sc.objects):
    if o.type in {'LIGHT', 'CAMERA'}:
        bpy.data.objects.remove(o, do_unlink=True)
if sc.world is None:
    sc.world = bpy.data.worlds.new('W')
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get('Background')
if bg: bg.inputs['Color'].default_value = (0, 0, 0, 1); bg.inputs['Strength'].default_value = 0.0
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x = res; sc.render.resolution_y = res; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.film_transparent = False
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = 0.0; sc.view_settings.gamma = 1.0
# rebuild every material as flat emission of its base-colour image
for m in bpy.data.materials:
    if not m.use_nodes or m.node_tree is None: continue
    nt = m.node_tree
    img = None
    for l in nt.links:
        if l.to_node.type == 'BSDF_PRINCIPLED' and l.to_socket.name == 'Base Color' and l.from_node.type == 'TEX_IMAGE' and l.from_node.image is not None:
            img = l.from_node.image
    col = tuple(m.diffuse_color[:3])
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    if img is not None:
        tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.interpolation = 'Linear'
        nt.links.new(tex.outputs['Color'], em.inputs['Color'])
    else:
        em.inputs['Color'].default_value = (*col, 1.0)
cd = bpy.data.cameras.new('FLATCAM'); cam = bpy.data.objects.new('FLATCAM', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.type = 'ORTHO'; cd.clip_start = 0.01; cd.clip_end = 50.0
S = 0.24  # meters across the square frame
cd.ortho_scale = S
# views: name, camera position offset dir, target, frame centre x/y/z mapping
VIEWS = [('front', Vector((0, -4, 0)), Vector((0.045, 0.0, 1.47)), Vector((0, 0, 0.045, 1.47))),
         ('right', Vector((-4, 0, 0)), Vector((0.045, 0.0, 1.47)), Vector((0, 0.0, 1.47))),
         ('left', Vector((4, 0, 0)), Vector((0.045, 0.0, 1.47)), Vector((0, 0.0, 1.47)))]
for name, off, tgt, info in VIEWS:
    cam.location = tgt + off; cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(outdir, f'{tag}_{name}.png'); bpy.ops.render.render(write_still=True)
print('FLAT_DONE', outdir, tag, 'scale_m', S, 'res', res)
