"""Export the final recovery master to GLB (from the exact .blend). Run:
blender -b --factory-startup -P export_glb.py -- <final.blend> <out.glb>
"""
import bpy, sys, os, hashlib, json
argv = sys.argv[sys.argv.index('--') + 1:]
src, out = argv[0], argv[1]
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
# only character meshes are exported (the file contains just head, neck, body)
objs = [o for o in sc.objects if o.type == 'MESH']
print('EXPORT_OBJECTS', [(o.name, len(o.data.vertices), len(o.data.polygons)) for o in objs])
for o in sc.objects:
    o.hide_set(False); o.hide_render = False
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=False, export_apply=False,
                          export_texcoords=True, export_normals=True, export_materials='EXPORT',
                          export_image_format='AUTO', export_yup=True, export_cameras=False, export_lights=False)
print('GLB_EXPORTED', out, os.path.getsize(out))
