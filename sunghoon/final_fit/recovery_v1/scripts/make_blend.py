"""Apply a replacement head atlas to the source blend -> new recovery blend. Run:
blender -b --factory-startup -P make_blend.py -- <src.blend> <atlas.png> <out.blend> [image_name]
"""
import bpy, sys, os
argv = sys.argv[sys.argv.index('--') + 1:]
src, atlas_png, out = argv[0], argv[1], argv[2]
imgname = argv[3] if len(argv) > 3 else 'SUNGHOON_RECOVERY_SKIN_ATLAS'
bpy.ops.wm.open_mainfile(filepath=src)
mat = bpy.data.materials['MAT_FACE_SOURCE_HEADCROWN_RETEXTURED']
nt = mat.node_tree
bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
bc = bsdf.inputs['Base Color']
tex = None
for l in nt.links:
    if l.to_node == bsdf and l.to_socket.name == 'Base Color' and l.from_node.type == 'TEX_IMAGE': tex = l.from_node
assert tex is not None, 'base color tex node not found'
old = tex.image
new = bpy.data.images.load(atlas_png)
new.name = imgname
new.colorspace_settings.name = 'sRGB'
new.pack()
tex.image = new
# drop old atlas image datablock if now unused
if old.users == 0: bpy.data.images.remove(old)
# make sure all images still packed
for im in bpy.data.images:
    if im.source == 'FILE' and not im.packed_file:
        try: im.pack()
        except Exception as e: print('pack fail', im.name, e)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('BLEND_SAVED', out, 'new image', new.name, new.size[:], 'packed', bool(new.packed_file))
