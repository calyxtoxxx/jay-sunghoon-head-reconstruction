"""Shared geometry/material utilities for the v5 reference-driven head reconstruction.
Runs inside Blender 5.3. No external dependencies beyond numpy (bundled).
Coordinates: MPFB human, +Z up, character faces -Y, +X is character's left (viewer right in front view).
"""
import bpy, bmesh, math, json, os, sys
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def smoothstep(e0, e1, x):
    x = np.asarray(x, dtype=np.float64)
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)

def bump(x, c, s):
    return np.exp(-0.5 * ((np.asarray(x) - c) / s) ** 2)

def gauss2(x, z, cx, cz, sx, sz):
    return np.exp(-0.5 * (((x - cx) / sx) ** 2 + ((z - cz) / sz) ** 2))

def col3(hexstr):
    h = hexstr.lstrip('#')
    c = [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)

# ----------------------------------------------------------------------------- base loading
def bake_mpfb_base(blend_path, z_min=1.27):
    """Open a FaceFit state blend, bake Human shape keys, drop helper geometry, return numpy mesh.
    Returns dict(coords, faces, orig_ids, mp2new, source_verts, z_min).
    """
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    h = bpy.data.objects['Human']
    for m in h.modifiers:
        m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    ev = h.evaluated_get(dg)
    me = ev.to_mesh()
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3).astype(np.float64)
    g = h.vertex_groups['body']
    gi = g.index
    is_body = np.zeros(n, bool)
    for v in h.data.vertices:
        for ge in v.groups:
            if ge.group == gi and ge.weight > 0.001:
                is_body[v.index] = True
                break
    faces_all = [tuple(p.vertices) for p in me.polygons]
    # body verts above z_min (plus all face verts for features). keep all body verts; crop only below z_min
    keep = is_body & (co[:, 2] >= z_min)
    keep_ids = np.where(keep)[0]
    old2new = -np.ones(n, np.int64)
    old2new[keep_ids] = np.arange(len(keep_ids))
    faces = []
    for f in faces_all:
        if all(keep[v] for v in f):
            faces.append(tuple(int(old2new[v]) for v in f))
    coords = co[keep_ids]
    orig_ids = keep_ids.copy()
    corr = json.load(open(os.path.join(ROOT, 'tools', 'facefit-mpfb', 'data', 'mp_to_mpfb.json')))['pairs']
    mp2old = {p['mp']: p['vertex'] for p in corr}
    mp2new = {k: int(old2new[v]) for k, v in mp2old.items() if old2new[v] >= 0}
    ev.to_mesh_clear()
    return dict(coords=coords, faces=faces, orig_ids=orig_ids, mp2new=mp2new, weight=body_weights(h, keep_ids) if False else None)

def make_mesh_object(name, verts, faces, collection=None, smooth=True, mat=None, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces])
    me.update()
    if smooth and len(me.polygons):
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    return ob

def get_collection(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c

def clear_scene_keep_materials():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)

# ----------------------------------------------------------------------------- materials
def _principled(name, color, rough=0.5, spec=0.35, sss=0.0, coat=0.0, metallic=0.0, sheen=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (500, 0)
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.location = (160, 0)
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    b.inputs['Base Color'].default_value = col3(color) if isinstance(color, str) else color
    b.inputs['Roughness'].default_value = rough
    for key in ('Specular IOR Level', 'Specular'):
        if key in b.inputs:
            b.inputs[key].default_value = spec
            break
    if 'Subsurface Weight' in b.inputs: b.inputs['Subsurface Weight'].default_value = sss
    if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = coat
    if 'Metallic' in b.inputs: b.inputs['Metallic'].default_value = metallic
    if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = sheen
    m.diffuse_color = (col3(color) if isinstance(color, str) else color)
    return m

def _math(nt, op, a=None, b=None, loc=(0, 0)):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.location = loc
    if a is not None: n.inputs[0].default_value = a
    if b is not None: n.inputs[1].default_value = b
    return n

def _mixrgb(nt, blend, fac, c1=None, c2=None, loc=(0, 0)):
    n = nt.nodes.new('ShaderNodeMixRGB'); n.blend_type = blend; n.location = loc
    n.inputs['Fac'].default_value = fac
    if c1 is not None: n.inputs['Color1'].default_value = c1
    if c2 is not None: n.inputs['Color2'].default_value = c2
    return n

def skin_material(name, base='#d7a98d', rough=0.48, sss=0.12, variation=0.10, bump_strength=0.035, lip=None, blush=None, eye_socket=None, spots=None):
    """Skin shader: soft procedural tone variation + optional smooth material masks for lips, cheek blush, orbital shadow.
    lip = dict(color, line, line_z, cz, rx, rz, corner_lift=0.0); masks operate on object coordinates (x,z).
    These are material color finishes only; facial structure is carried by geometry (clay checks ignore materials)."""
    m = _principled(name, base, rough=rough, spec=0.36, sss=sss, coat=0.0, sheen=0.02)
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-1100, 100)
    cur = None
    if variation > 0:
        noise = nt.nodes.new('ShaderNodeTexNoise'); noise.location = (-880, 200)
        noise.inputs['Scale'].default_value = 22.0; noise.inputs['Detail'].default_value = 4.0; noise.inputs['Roughness'].default_value = 0.55
        ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-660, 200)
        c0 = col3(base); ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.7
        dark = tuple(max(0.0, v * (1.0 - variation * 2.2)) for v in c0[:3]) + (1.0,)
        lite = tuple(min(1.0, v * (1.0 + variation * 1.4)) for v in c0[:3]) + (1.0,)
        ramp.color_ramp.elements[0].color = dark; ramp.color_ramp.elements[1].color = lite
        nt.links.new(tc.outputs['Object'], noise.inputs['Vector']); nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
        cur = ramp.outputs['Color']
        if bump_strength > 0:
            n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.location = (-880, -160); n2.inputs['Scale'].default_value = 240.0; n2.inputs['Detail'].default_value = 2.0
            bp = nt.nodes.new('ShaderNodeBump'); bp.location = (-430, -140); bp.inputs['Strength'].default_value = bump_strength; bp.inputs['Distance'].default_value = 0.001
            nt.links.new(tc.outputs['Object'], n2.inputs['Vector']); nt.links.new(n2.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if cur is not None:
        nt.links.new(cur, b.inputs['Base Color'])
    if blush:
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-880, -380); nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
        done = False
        for sgn in (-1.0, 1.0):
            cx = blush.get('cx', 0.046) * sgn; cz = blush.get('cz', 1.405)
            dx = _math(nt, 'SUBTRACT', None, cx, (-700, -360)); nt.links.new(sep.outputs['X'], dx.inputs[0])
            dz = _math(nt, 'SUBTRACT', None, cz, (-700, -480)); nt.links.new(sep.outputs['Z'], dz.inputs[0])
            dx2 = _math(nt, 'DIVIDE', None, blush.get('rx', 0.020), (-540, -360)); nt.links.new(dx.outputs[0], dx2.inputs[0])
            dz2 = _math(nt, 'DIVIDE', None, blush.get('rz', 0.014), (-540, -480)); nt.links.new(dz.outputs[0], dz2.inputs[0])
            x2 = _math(nt, 'MULTIPLY', None, None, (-380, -360)); nt.links.new(dx2.outputs[0], x2.inputs[0]); nt.links.new(dx2.outputs[0], x2.inputs[1])
            z2 = _math(nt, 'MULTIPLY', None, None, (-380, -480)); nt.links.new(dz2.outputs[0], z2.inputs[0]); nt.links.new(dz2.outputs[0], z2.inputs[1])
            sm = _math(nt, 'ADD', None, None, (-220, -420)); nt.links.new(x2.outputs[0], sm.inputs[0]); nt.links.new(z2.outputs[0], sm.inputs[1])
            mx = _math(nt, 'MULTIPLY', None, -1.0, (-60, -420)); nt.links.new(sm.outputs[0], mx.inputs[0])
            ex = _math(nt, 'EXPONENT', None, None, (100, -420)); nt.links.new(mx.outputs[0], ex.inputs[0])
            fac = _math(nt, 'MULTIPLY', None, blush.get('strength', 0.18), (260, -420)); nt.links.new(ex.outputs[0], fac.inputs[0])
            colA = cur if not done else mix.outputs['Color']
            mix = _mixrgb(nt, 'MIX', 0.0, None, col3(blush.get('color', '#c97b70')), (420, -520 + 80 * (0 if not done else 1)))
            if done: nt.links.new(mix_prev.outputs['Color'], mix.inputs['Color1'])
            elif cur is not None: nt.links.new(cur, mix.inputs['Color1'])
            nt.links.new(fac.outputs[0], mix.inputs['Fac'])
            mix_prev = mix; done = True
        cur = mix_prev.outputs['Color']; nt.links.new(cur, b.inputs['Base Color'])
    if lip:
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-880, -760); nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
        # elliptical mask with lip shape (z center, rx, rz)
        zc = lip.get('cz', 1.369)
        # slight upward curve at corners: subtract corner_lift*(x/rx)^2 from z
        dx = _math(nt, 'DIVIDE', None, lip.get('rx', 0.0245), (-700, -720)); nt.links.new(sep.outputs['X'], dx.inputs[0])
        dx2 = _math(nt, 'MULTIPLY', None, None, (-560, -720)); nt.links.new(dx.outputs[0], dx2.inputs[0]); nt.links.new(dx.outputs[0], dx2.inputs[1])
        cl = _math(nt, 'MULTIPLY', None, lip.get('corner_lift', 0.0), (-420, -720)); nt.links.new(dx2.outputs[0], cl.inputs[0])
        zsub = _math(nt, 'SUBTRACT', None, None, (-560, -840)); nt.links.new(sep.outputs['Z'], zsub.inputs[0]); nt.links.new(cl.outputs[0], zsub.inputs[1])
        dz = _math(nt, 'SUBTRACT', None, zc, (-420, -840)); nt.links.new(zsub.outputs[0], dz.inputs[0])
        dz2 = _math(nt, 'DIVIDE', None, lip.get('rz', 0.0092), (-280, -840)); nt.links.new(dz.outputs[0], dz2.inputs[0])
        z2 = _math(nt, 'MULTIPLY', None, None, (-140, -840)); nt.links.new(dz2.outputs[0], z2.inputs[0]); nt.links.new(dz2.outputs[0], z2.inputs[1])
        sm = _math(nt, 'ADD', None, None, (0, -740)); nt.links.new(dx2.outputs[0], sm.inputs[0]); nt.links.new(z2.outputs[0], sm.inputs[1])
        # smooth falloff: fac = clamp((1.0 - sm) * 3.2)
        mx = _math(nt, 'SUBTRACT', 1.0, None, (150, -740)); nt.links.new(sm.outputs[0], mx.inputs[1])
        facm = _math(nt, 'MULTIPLY', None, 3.0, (300, -740)); nt.links.new(mx.outputs[0], facm.inputs[0])
        facc = _math(nt, 'MINIMUM', None, 1.0, (450, -740)); nt.links.new(facm.outputs[0], facc.inputs[0])
        facp = _math(nt, 'MAXIMUM', None, 0.0, (600, -740)); nt.links.new(facc.outputs[0], facp.inputs[0])
        mixl = _mixrgb(nt, 'MIX', 0.0, None, col3(lip.get('color', '#b26a62')), (760, -660))
        nt.links.new(cur if cur is not None else ramp.outputs['Color'], mixl.inputs['Color1']); nt.links.new(facp.outputs[0], mixl.inputs['Fac'])
        cur = mixl.outputs['Color']
        # mouth line: thin dark band at z=line_z, fading toward corners
        if lip.get('line'):
            lz = lip.get('line_z', 1.3695)
            sepc = _math(nt, 'SEPARATE_XYZ', None, None, (0, -980)) if False else None
            # distance in z
            zl = _math(nt, 'SUBTRACT', None, lz, (0, -980)); nt.links.new(sep.outputs['Z'], zl.inputs[0])
            zl2 = _math(nt, 'DIVIDE', None, lip.get('line_thickness', 0.00085), (150, -980)); nt.links.new(zl.outputs[0], zl2.inputs[0])
            zl3 = _math(nt, 'MULTIPLY', None, None, (300, -980)); nt.links.new(zl2.outputs[0], zl3.inputs[0]); nt.links.new(zl2.outputs[0], zl3.inputs[1])
            neg = _math(nt, 'MULTIPLY', None, -1.0, (450, -980)); nt.links.new(zl3.outputs[0], neg.inputs[0])
            exl = _math(nt, 'EXPONENT', None, None, (600, -980)); nt.links.new(neg.outputs[0], exl.inputs[0])
            # x fade: 1 - smoothstep-ish; simply multiply by clamp((1-dx2)*2.5)
            xf = _math(nt, 'SUBTRACT', 1.0, None, (450, -1120)); nt.links.new(dx2.outputs[0], xf.inputs[1])
            xf2 = _math(nt, 'MULTIPLY', None, 2.6, (600, -1120)); nt.links.new(xf.outputs[0], xf2.inputs[0])
            xfc = _math(nt, 'MINIMUM', None, 1.0, (750, -1120)); nt.links.new(xf2.outputs[0], xfc.inputs[0])
            xfm = _math(nt, 'MAXIMUM', None, 0.0, (900, -1120)); nt.links.new(xfc.outputs[0], xfm.inputs[0])
            lf = _math(nt, 'MULTIPLY', None, None, (1050, -1040)); nt.links.new(exl.outputs[0], lf.inputs[0]); nt.links.new(xfm.outputs[0], lf.inputs[1])
            lfs = _math(nt, 'MULTIPLY', None, 0.85, (1200, -1040)); nt.links.new(lf.outputs[0], lfs.inputs[0])
            mixd = _mixrgb(nt, 'MIX', 0.0, None, col3(lip.get('line', '#5d2f2b')), (1360, -860))
            nt.links.new(cur, mixd.inputs['Color1']); nt.links.new(lfs.outputs[0], mixd.inputs['Fac'])
            cur = mixd.outputs['Color']
        nt.links.new(cur, b.inputs['Base Color'])
    if spots:
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-900, -1400); nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
        for si, sp in enumerate(spots):
            centers = [-sp.get('cx', 0.0), sp.get('cx', 0.0)] if sp.get('mirror', True) else [sp.get('cx', 0.0)]
            cx = sp.get('cx', 0.0); cz = sp.get('cz', 1.38); rx = sp.get('rx', 0.004); rz = sp.get('rz', 0.003)
            for ci, cval in enumerate(centers):
                base_y = -1400 - (si * 2 + ci) * 260
                dx = _math(nt, 'SUBTRACT', None, cval, (-700, base_y)); nt.links.new(sep.outputs['X'], dx.inputs[0])
                dx2 = _math(nt, 'DIVIDE', None, rx, (-560, base_y)); nt.links.new(dx.outputs[0], dx2.inputs[0])
                dx3 = _math(nt, 'MULTIPLY', None, None, (-420, base_y)); nt.links.new(dx2.outputs[0], dx3.inputs[0]); nt.links.new(dx2.outputs[0], dx3.inputs[1])
                dz = _math(nt, 'SUBTRACT', None, cz, (-700, base_y - 100)); nt.links.new(sep.outputs['Z'], dz.inputs[0])
                dz2 = _math(nt, 'DIVIDE', None, rz, (-560, base_y - 100)); nt.links.new(dz.outputs[0], dz2.inputs[0])
                dz3 = _math(nt, 'MULTIPLY', None, None, (-420, base_y - 100)); nt.links.new(dz2.outputs[0], dz3.inputs[0]); nt.links.new(dz2.outputs[0], dz3.inputs[1])
                sm = _math(nt, 'ADD', None, None, (-280, base_y - 40)); nt.links.new(dx3.outputs[0], sm.inputs[0]); nt.links.new(dz3.outputs[0], sm.inputs[1])
                neg = _math(nt, 'MULTIPLY', None, -1.0, (-140, base_y - 40)); nt.links.new(sm.outputs[0], neg.inputs[0])
                ex = _math(nt, 'EXPONENT', None, None, (0, base_y - 40)); nt.links.new(neg.outputs[0], ex.inputs[0])
                fac = _math(nt, 'MULTIPLY', None, sp.get('strength', 0.8), (140, base_y - 40)); nt.links.new(ex.outputs[0], fac.inputs[0])
                mixs = _mixrgb(nt, 'MIX', 0.0, None, col3(sp.get('color', '#3d241c')), (340, base_y + 20))
                if cur is not None: nt.links.new(cur, mixs.inputs['Color1'])
                nt.links.new(fac.outputs[0], mixs.inputs['Fac'])
                cur = mixs.outputs['Color']
                nt.links.new(cur, b.inputs['Base Color'])
    # material viewport color (for workbench material mode)
    m.diffuse_color = col3(base)
    return m

def clay_material(name='Clay_Preview', color=(0.62, 0.58, 0.54)):
    m = _principled(name, color, rough=0.62, spec=0.25, sss=0.0)
    return m

def lip_material(name, base):
    return _principled(name, base, rough=0.43, spec=0.4, sss=0.08)

def hair_material(name, base='#0b0a0b', highlight='#2a2325', rough=0.42):
    m = _principled(name, base, rough=rough, spec=0.14, coat=0.02, sheen=0.06)
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-800, 0)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.location = (-620, 0); mp.inputs['Scale'].default_value = (1.0, 1.0, 0.35)
    n = nt.nodes.new('ShaderNodeTexNoise'); n.location = (-420, 0); n.inputs['Scale'].default_value = 90.0; n.inputs['Detail'].default_value = 3.0
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-220, 0)
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[0].color = col3(base); ramp.color_ramp.elements[1].color = col3(highlight)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
    nt.links.new(n.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m

def brow_material(name, base='#100c0b'):
    m = _principled(name, base, rough=0.72, spec=0.10)
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 180.0; n.inputs['Detail'].default_value = 3.0
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = col3('#080606'); ramp.color_ramp.elements[1].color = col3('#2a1d19')
    nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m

def eye_material(name, iris_outer='#2a160f', iris_mid='#6a4028', iris_inner='#9a6a45', iris_angle_deg=27.0, pupil_deg=9.0, sclera='#e8e2da', blood='#d7a79a'):
    """Procedural eyeball material. Eye mesh local +Z is the optical axis (pointing out of the cornea)."""
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (900, 0)
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.location = (620, 0)
    b.inputs['Roughness'].default_value = 0.06
    for key in ('Specular IOR Level', 'Specular'):
        if key in b.inputs: b.inputs[key].default_value = 0.65; break
    if 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = 0.35
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-1100, 0)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-920, 0)
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    # angle from +Z: theta = atan2(sqrt(x^2+y^2), z)
    xy = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(sep.outputs['X'], xy.inputs['X']); nt.links.new(sep.outputs['Y'], xy.inputs['Y']); xy.location = (-740, -140)
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(xy.outputs['Vector'], ln.inputs[0]); ln.location = (-560, -140)
    at = nt.nodes.new('ShaderNodeMath'); at.operation = 'ARCTAN2'; nt.links.new(ln.outputs['Value'], at.inputs[0]); nt.links.new(sep.outputs['Z'], at.inputs[1]); at.location = (-380, -40)
    deg = nt.nodes.new('ShaderNodeMath'); deg.operation = 'MULTIPLY'; deg.inputs[1].default_value = 180.0 / math.pi; nt.links.new(at.outputs['Value'], deg.inputs[0]); deg.location = (-200, -40)
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (20, 120)
    cr = ramp.color_ramp
    cr.interpolation = 'EASE'
    # theta 0 at pupil center. Build stops from pupil to limbus and sclera.
    stops = [(0.0, '#020202'), (pupil_deg * 0.92, '#050404'), (pupil_deg * 1.12, iris_inner), ((pupil_deg + iris_angle_deg) * 0.5, iris_mid),
             (iris_angle_deg * 0.96, iris_outer), (iris_angle_deg * 1.06, '#120b09'), (iris_angle_deg * 1.22, sclera), (75.0, sclera), (180.0, blood)]
    cr.elements[0].position = 0.0 / 180.0; cr.elements[0].color = col3(stops[0][1])
    cr.elements[1].position = 180.0 / 180.0; cr.elements[1].color = col3(stops[-1][1])
    for pos_deg, hexc in stops[1:-1]:
        e = cr.elements.new(pos_deg / 180.0); e.color = col3(hexc)
    # map angle 0..180 linearly -> color ramp
    nrm = nt.nodes.new('ShaderNodeMapRange'); nrm.location = (-20, -180); nrm.inputs['From Min'].default_value = 0.0; nrm.inputs['From Max'].default_value = 180.0
    nt.links.new(deg.outputs['Value'], nrm.inputs['Value']); nt.links.new(nrm.outputs['Result'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    m.diffuse_color = (0.55, 0.45, 0.38, 1.0)
    # only the front hemisphere is iris; behind it is sclera, ramp handles.
    return m

# ----------------------------------------------------------------------------- surface helpers
class FrontSurface:
    def __init__(self, verts, faces):
        self.verts = [Vector(v) for v in verts]
        self.faces = [tuple(f) for f in faces]
        self.bvh = BVHTree.FromPolygons(self.verts, self.faces)
    def y_at(self, x, z, fallback=-0.12):
        loc, nrm, idx, dist = self.bvh.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)), 2.0)
        if loc is None:
            return fallback
        return float(loc.y)

def catmull_rom(points, n=24):
    """Sample a Catmull-Rom spline through control points (k,3)."""
    p = np.asarray(points, dtype=np.float64)
    if len(p) < 2: return p
    pe = np.vstack([p[0] + (p[0] - p[1]), p, p[-1] + (p[-1] - p[-2])])
    segs = len(p) - 1
    ts = np.linspace(0, segs, n)
    out = []
    for t in ts:
        i = min(int(math.floor(t)), segs - 1); u = t - i
        p0, p1, p2, p3 = pe[i], pe[i + 1], pe[i + 2], pe[i + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return np.array(out)

def ribbon_mesh(points, widths, thickness, normals=None, up=(0, 0, 1), cross=5, taper=True, twist=0.0, ridge=0.35, roll=None):
    """Create a lofted hair-lock/ribbon mesh along centerline points (n,3).
    widths: half-width along the local side vector per sample (array n or scalar).
    thickness: half-thickness along local up/normal per sample (array n or scalar).
    Returns (verts, faces). Cross-section is a flattened lens with a slight central ridge so specular highlights follow the lock.
    """
    P = np.asarray(points, float); n = len(P)
    W = np.full(n, float(widths)) if np.isscalar(widths) else np.asarray(widths, float)
    T = np.full(n, float(thickness)) if np.isscalar(thickness) else np.asarray(thickness, float)
    if taper:
        # caller supplies actual widths; taper handled if scalar -> taper the last 25%
        if np.isscalar(widths):
            W = W * np.interp(np.linspace(0, 1, n), [0, 0.12, 0.52, 0.80, 0.93, 1.0], [0.42, 0.92, 1.0, 0.78, 0.40, 0.025])
            T = T * np.interp(np.linspace(0, 1, n), [0, 0.12, 0.52, 0.80, 0.93, 1.0], [0.48, 1.0, 0.95, 0.70, 0.36, 0.02])
    tang = np.gradient(P, axis=0); tang /= (np.linalg.norm(tang, axis=1, keepdims=True) + 1e-12)
    if normals is None:
        side = np.cross(tang, np.array(up, float))
    else:
        side = np.asarray(normals, float)
    # orthogonalize side against tangent
    side = side - tang * np.sum(side * tang, axis=1, keepdims=True)
    ln = np.linalg.norm(side, axis=1, keepdims=True); side = side / (ln + 1e-9)
    upv = np.cross(side, tang); upv /= (np.linalg.norm(upv, axis=1, keepdims=True) + 1e-12)
    if roll is not None:
        # roll array radians around tangent
        for i in range(n):
            c, s = math.cos(roll[i]), math.sin(roll[i])
            side[i], upv[i] = side[i] * c + upv[i] * s, -side[i] * s + upv[i] * c
    # cross positions from -1..1
    cs = np.linspace(-1, 1, cross)
    verts = []
    for i in range(n):
        for k, c in enumerate(cs):
            # lens profile: height = thickness * sqrt(1-c^2), slightly peaked at center (ridge)
            h = math.sqrt(max(0.0, 1.0 - c * c))
            h = (1.0 - ridge) * h + ridge * math.exp(-(c / 0.45) ** 2)
            # sharpen edge
            w = W[i] * (1.0 if abs(c) < 0.999 else 0.9)
            verts.append(P[i] + side[i] * (c * w) + upv[i] * (h * T[i]))
    faces = []
    for i in range(n - 1):
        for k in range(cross - 1):
            a = i * cross + k; b = a + 1; c2 = a + cross; d = c2 + 1
            faces.append((a, c2, d, b))
    return np.array(verts), faces

def join_objects(objs, name, collection=None):
    objs = [o for o in objs if o is not None]
    if not objs: return None
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    return ob

def add_subsurf(ob, levels=1):
    m = ob.modifiers.new('Subdivision', 'SUBSURF'); m.levels = levels; m.render_levels = levels
    return m

