"""Build polish blend: open source, delete curl shell polygons, attach packed atlas. Run:
blender -b --factory-startup -P make_polish_blend.py -- <src.blend> <curl_mask.npy> <atlas_file> <out.blend> [img_name]
"""
import bpy, bmesh, sys, os, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
src, maskf, atlas_file, out = argv[0], argv[1], argv[2], argv[3]
imgname = argv[4] if len(argv) > 4 else 'SUNGHOON_RECOVERY_SKIN_ATLAS'
curl = np.load(maskf).astype(bool)
bpy.ops.wm.open_mainfile(filepath=src)
ob = bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']; me = ob.data
n_poly0, n_v0, n_e0 = len(me.polygons), len(me.vertices), len(me.edges)
bm = bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table()
faces = [bm.faces[i] for i in np.where(curl)[0]]
bmesh.ops.delete(bm, geom=faces, context='FACES')
bm.to_mesh(me); bm.free(); me.update()
print('POLISH_GEOMETRY: removed curl polys %d ; polys %d -> %d ; verts %d -> %d ; edges %d -> %d' % (int(curl.sum()), n_poly0, len(me.polygons), n_v0, len(me.vertices), n_e0, len(me.edges)))
# swap atlas image
mat = bpy.data.materials['MAT_FACE_SOURCE_HEADCROWN_RETEXTURED']; nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
for l in nt.links:
    if l.to_node == bsdf and l.to_socket.name == 'Base Color' and l.from_node.type == 'TEX_IMAGE':
        tex = l.from_node
        oldimg = tex.image
        tex.image = None
        if oldimg.users == 0: bpy.data.images.remove(oldimg)
for im in list(bpy.data.images):
    if im.name.startswith('SUNGHOON_RECOVERY_SKIN_ATLAS'): bpy.data.images.remove(im)
new = bpy.data.images.load(atlas_file); new.name = imgname; new.colorspace_settings.name = 'sRGB'; new.pack(); tex.image = new
for im in bpy.data.images:
    if im.users and im.packed_file is None and im.source == 'FILE':
        try: im.pack()
        except Exception as e: print('pack fail', im.name, e)
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('POLISH_BLEND_SAVED', out, os.path.getsize(out), 'images', [(i.name, i.users, bool(i.packed_file), tuple(i.size)) for i in bpy.data.images])
