"""Render highlight-mask islands: object head polys with mask=1 get magenta emission, rest grey clay.
blender -b --factory-startup -P render_islands.py -- <blend> <mask.npy> <outdir> <tag> <views.json> [clay_only]
"""
import bpy, sys, os, math, json, numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
blend, maskf, outdir, tag, vj = argv[0], argv[1], argv[2], argv[3], argv[4]
views = json.load(open(vj)); os.makedirs(outdir, exist_ok=True)
mask = np.load(maskf).astype(bool)
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
ob = bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']; me = ob.data
for o in list(sc.objects):
    if o.type in {'LIGHT', 'CAMERA'} and o.name.startswith('QC_'): bpy.data.objects.remove(o, do_unlink=True)
# clay material
cm = bpy.data.materials.new('CLAY_DBG'); cm.use_nodes = True
b = next(n for n in cm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.55, .55, .57, 1); b.inputs['Roughness'].default_value = .6
hm = bpy.data.materials.new('HL_DBG'); hm.use_nodes = True
nt = hm.node_tree; nt.nodes.clear()
out_n = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.05, 0.75, 1); em.inputs['Strength'].default_value = 1.0
nt.links.new(em.outputs['Emission'], out_n.inputs['Surface'])
me.materials.clear(); me.materials.append(cm); me.materials.append(hm)
mi = np.zeros(len(me.polygons), np.int32); mi[mask] = 1
me.polygons.foreach_set('material_index', mi); me.update()
for o in sc.objects:
    if o.type == 'MESH' and o.name != 'FACE_FLOW_TRELLIS2_SWAPPED_HEAD': o.hide_render = True
world = bpy.data.worlds.new('W'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.09, .095, .11, 1); world.node_tree.nodes['Background'].inputs['Strength'].default_value = .6
def area(n, loc, e, c, s, t):
    ld = bpy.data.lights.new(n, 'AREA'); ld.shape = 'DISK'; ld.energy = e; ld.color = c; ld.size = s
    o_ = bpy.data.objects.new(n, ld); sc.collection.objects.link(o_); o_.location = Vector(loc); o_.rotation_euler = (Vector(t) - o_.location).to_track_quat('-Z', 'Y').to_euler()
area('QC_Key', (-1.0, -2.0, 2.4), 62, (1, .94, .88), 1.4, (0, 0, 1.56)); area('QC_Fill', (1.3, -1.6, 2.0), 24, (.85, .92, 1), 1.4, (0, 0, 1.56)); area('QC_Rim', (.4, 1.8, 2.4), 36, (.9, .93, 1), 1.2, (0, 0, 1.56))
cd = bpy.data.cameras.new('QC_CAM'); cam = bpy.data.objects.new('QC_CAM', cd); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.clip_start = 0.01; cam.data.clip_end = 50.0; sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = 760; sc.render.resolution_y = 760; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 95; sc.view_settings.view_transform = 'Standard'
for v in views:
    t = Vector((v.get('tx', 0.045), v.get('ty', 0.0), v.get('tz', 1.515)))
    a = math.radians(v['az']); e = math.radians(v.get('el', 0.0)); R = 4.0
    off = Vector((math.sin(a) * math.cos(e) * R, -math.cos(a) * math.cos(e) * R, math.sin(e) * R))
    cam.location = t + off; cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.ortho_scale = v['ortho']
    sc.render.filepath = os.path.join(outdir, f'{tag}_{v["name"]}.jpg'); bpy.ops.render.render(write_still=True)
print('ISLANDS_RENDER_DONE', tag)
