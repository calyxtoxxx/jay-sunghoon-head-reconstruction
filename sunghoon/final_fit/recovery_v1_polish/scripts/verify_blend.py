"""Fresh-process verification of a saved .blend. Run:
blender -b --factory-startup -P verify_blend.py -- <blend> <out.json>
"""
import bpy, sys, json, hashlib, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
blend, outjson = argv[0], argv[1]
bpy.ops.wm.open_mainfile(filepath=blend)
rep = {'file': blend, 'blender': bpy.app.version_string, 'objects': {}, 'images': {}, 'materials': {}}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    me = o.data
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co)
    pv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', pv)
    rep['objects'][o.name] = {
        'verts': len(me.vertices), 'polys': len(me.polygons), 'tris': int(sum(len(p.vertices) - 2 for p in me.polygons)) if len(me.polygons) < 1 else int(np.unique(np.empty(0)) .size + sum(1 for _ in []) + (len(me.polygons) if all(len(p.vertices) == 3 for p in []) else 0)) if False else None,
        'materials': [m.name if m else None for m in me.materials],
        'uv_layers': [u.name for u in me.uv_layers],
        'coord_sha256': hashlib.sha256(co.tobytes()).hexdigest(),
        'topology_sha256': hashlib.sha256(pv.tobytes()).hexdigest(),
        'bbox_min': [float(v) for v in co.reshape(-1, 3).min(0)], 'bbox_max': [float(v) for v in co.reshape(-1, 3).max(0)],
        'modifiers': [m.type for m in o.modifiers],
    }
    # triangle count via loop_total
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
    rep['objects'][o.name]['tris'] = int((lt - 2).sum()); rep['objects'][o.name]['loop_total_unique'] = [int(x) for x in np.unique(lt)]
for im in bpy.data.images:
    rep['images'][im.name] = {'size': list(im.size), 'packed': bool(im.packed_file), 'packed_bytes': int(im.packed_file.size) if im.packed_file else 0, 'source': im.source, 'colorspace': im.colorspace_settings.name, 'users': im.users}
for m in bpy.data.materials:
    if m.users == 0: continue
    d = {'users': m.users}
    if m.node_tree:
        d['base_tex'] = None
        for l in m.node_tree.links:
            if l.to_node.type == 'BSDF_PRINCIPLED' and l.to_socket.name == 'Base Color' and l.from_node.type == 'TEX_IMAGE' and l.from_node.image:
                d['base_tex'] = l.from_node.image.name
        d['node_types'] = sorted(set(n.type for n in m.node_tree.nodes))
    rep['materials'][m.name] = d
rep['scene'] = {'frame': bpy.context.scene.frame_current, 'engine': bpy.context.scene.render.engine, 'camera': bpy.context.scene.camera.name if bpy.context.scene.camera else None}
json.dump(rep, open(outjson, 'w'), indent=1)
print('VERIFY_BLEND_DONE', outjson)
