"""Replace the head atlas image in a blend (image datablock name kept) and save. Run:
blender -b --factory-startup -P set_atlas.py -- <in.blend> <atlas.jpg> <out.blend> [imgname]
"""
import bpy, sys, os
argv = sys.argv[sys.argv.index('--') + 1:]
inp, jpg, out = argv[0], argv[1], argv[2]
imgname = argv[3] if len(argv) > 3 else 'SUNGHOON_RECOVERY_SKIN_ATLAS'
bpy.ops.wm.open_mainfile(filepath=inp)
mat = bpy.data.materials['MAT_FACE_SOURCE_HEADCROWN_RETEXTURED']; nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
tex = next(l.from_node for l in nt.links if l.to_node == bsdf and l.to_socket.name == 'Base Color' and l.from_node.type == 'TEX_IMAGE')
old = tex.image; tex.image = None
if old and old.users == 0: bpy.data.images.remove(old)
for im in list(bpy.data.images):
    if im.name.startswith('SUNGHOON_') and im != tex.image:
        pass
new = bpy.data.images.load(jpg); new.name = imgname; new.colorspace_settings.name = 'sRGB'; new.pack(); tex.image = new
for _ in range(2):
    try: bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception: break
for im in bpy.data.images:
    if im.users and im.packed_file is None and im.source == 'FILE': im.pack()
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('ATLAS_SET_SAVED', out, os.path.getsize(out), [(i.name, i.users, tuple(i.size)) for i in bpy.data.images])
