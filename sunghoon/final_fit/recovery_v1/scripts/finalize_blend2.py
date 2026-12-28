"""Finalize master using a prepared JPEG atlas: blender -b --factory-startup -P finalize_blend2.py -- <src.blend> <atlas.jpg> <out.blend>"""
import bpy, sys, os
argv = sys.argv[sys.argv.index('--') + 1:]
src, jpg, out = argv[0], argv[1], argv[2]
bpy.ops.wm.open_mainfile(filepath=src)
mat = bpy.data.materials['MAT_FACE_SOURCE_HEADCROWN_RETEXTURED']
bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
old = None
for l in mat.node_tree.links:
    if l.to_node == bsdf and l.to_socket.name == 'Base Color' and l.from_node.type == 'TEX_IMAGE':
        old = l.from_node; oldimg = l.from_node.image
# detach and remove old atlas image first so the new one can take the canonical name
old.image = None
bpy.data.images.remove(oldimg)
for im in list(bpy.data.images):
    if im.name.startswith('SUNGHOON_RECOVERY_SKIN_ATLAS'):
        bpy.data.images.remove(im)
new = bpy.data.images.load(jpg)
new.name = 'SUNGHOON_RECOVERY_SKIN_ATLAS'
new.colorspace_settings.name = 'sRGB'
new.pack()
old.image = new
for _ in range(3):
    try: bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception as e: print('purge', e); break
for im in bpy.data.images:
    if im.users and im.packed_file is None and im.source == 'FILE': im.pack()
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('FINAL_BLEND_SAVED', out, os.path.getsize(out), 'images', [(i.name, i.users, bool(i.packed_file), tuple(i.size)) for i in bpy.data.images])
