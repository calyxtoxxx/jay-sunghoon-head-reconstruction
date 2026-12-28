
import bpy, sys
bpy.ops.wm.open_mainfile(filepath=r'F:\jhcse\jay\sunghoon\Sunghoon_HANDS_ON_FINAL.blend')
for m in bpy.data.materials:
    if not m.node_tree: continue
    print('MAT', m.name, 'diffuse', [round(c,3) for c in m.diffuse_color[:3]])
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            outs = [(l.to_node.type, l.to_socket.name) for l in m.node_tree.links if l.from_node == n]
            print('  TEX', n.name, n.image.name, n.image.colorspace_settings.name, '->', outs)
        elif n.type in ('BSDF_PRINCIPLED',):
            for inp in ('Base Color','Roughness','Metallic'):
                s = n.inputs[inp]
                print('  BSDF', inp, 'linked', s.is_linked, 'default', [round(c,3) for c in s.default_value] if inp=='Base Color' else s.default_value if not s.is_linked else '')
