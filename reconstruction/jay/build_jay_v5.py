"""Jay v5 head reconstruction.
Reference-driven sculpt + geometry features (eyes, brows, lashes, hair in later stages).
Usage: blender -b --factory-startup -P build_jay_v5.py -- [stage1|stage2|full]
"""
import bpy, bmesh, sys, os, math, json
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'shared'))
import head_common as H
from head_common import smoothstep, bump, gauss2
import jay_hair

CHAR = 'jay'
ROOT = H.ROOT
RECON = os.path.join(ROOT, 'reconstruction', CHAR)
BASE_BLEND = os.path.join(ROOT, 'reconstruction', 'facefit', CHAR, 'state_sculpt_base.blend')
os.makedirs(RECON, exist_ok=True)

# --------------------------------------------------------------------------- sculpt
def deform_jay(co, mp):
    out = co.copy()
    x, y, z = out[:, 0].copy(), out[:, 1].copy(), out[:, 2].copy()
    ax = np.abs(x); sx = np.sign(x)
    front = smoothstep(-0.045, -0.105, y)
    # A. occipital depth reduction (make room for hair, reference skull is less bulbous)
    fA = smoothstep(1.365, 1.405, z) * (1.0 - smoothstep(0.070, 0.090, ax)) * smoothstep(-0.005, 0.015, y)
    y -= 0.020 * fA * smoothstep(0.0, 0.045, y)
    # B. widen lower jaw / chin sides to reference silhouette (FaceFit refine over-tapered the jaw)
    wz = bump(z, 1.346, 0.0125) * smoothstep(1.321, 1.334, z)
    wx = smoothstep(0.002, 0.020, ax)
    delta = 0.0030 + 0.0026 * smoothstep(1.360, 1.341, z)
    x += sx * delta * wz * wx
    # B3. lower chin is broader and flatter across the bottom (reference Jay has a firm, squared-off chin tip, not a point)
    chinw = np.exp(-((z - 1.3370) / 0.0068) ** 2) * smoothstep(0.001, 0.012, ax) * (1.0 - smoothstep(0.036, 0.055, ax))
    x += sx * 0.0042 * chinw
    z -= 0.0010 * chinw
    # B2. gonion angularity
    g = gauss2(ax, z, 0.056, 1.361, 0.014, 0.010) * smoothstep(0.03, -0.02, y)
    x += sx * 0.0008 * g
    z -= 0.0012 * g
    # C. chin projection + slight downward length
    chin = gauss2(x, z, 0.0, 1.343, 0.026, 0.014) * front
    y -= 0.0080 * chin
    z -= 0.0018 * gauss2(x, z, 0.0, 1.335, 0.022, 0.010) * front
    # C2. mentolabial fold (between lower lip and chin) slightly back
    y += 0.0018 * gauss2(x, z, 0.0, 1.3525, 0.018, 0.0045) * front
    # D. brow ridge definition
    brow = gauss2(ax, z, 0.034, 1.4525, 0.021, 0.0075) * smoothstep(-0.08, -0.12, y)
    y -= 0.0036 * brow
    y -= 0.0020 * gauss2(x, z, 0.0, 1.447, 0.009, 0.010) * front
    y -= 0.0018 * gauss2(ax, z, 0.052, 1.447, 0.011, 0.009) * front
    # E. nose: stronger bridge, slightly projected tip, slimmer alae
    y -= 0.0048 * bump(z, 1.418, 0.012) * bump(x, 0.0, 0.0100) * front
    y -= 0.0042 * gauss2(x, z, 0.0, 1.3915, 0.010, 0.0062) * front
    z -= 0.0008 * gauss2(x, z, 0.0, 1.392, 0.010, 0.008) * front
    x -= sx * 0.0032 * gauss2(ax, z, 0.0150, 1.3855, 0.0060, 0.0075) * front
    x += sx * 0.0007 * gauss2(ax, z, 0.0045, 1.3865, 0.0035, 0.007) * front  # sharpen columella/base of nose
    y += 0.0012 * gauss2(ax, z, 0.0235, 1.3865, 0.0045, 0.008) * front
    # E2. nostril indentations + alar wing definition + pinch the tip slightly (reference has a sharper, slimmer tip)
    nind = gauss2(ax, z, 0.0072, 1.3850, 0.0040, 0.0032) * front
    y += 0.0036 * nind
    z += 0.0014 * nind
    y -= 0.0010 * gauss2(ax, z, 0.0145, 1.3868, 0.0035, 0.0055) * front
    tipw = gauss2(x, z, 0.0, 1.3920, 0.0105, 0.0068) * front
    x *= (1.0 - 0.09 * tipw)
    # F. lips
    y -= 0.0018 * gauss2(x, z, 0.0, 1.3742, 0.021, 0.0042) * front
    y -= 0.0024 * gauss2(x, z, 0.0, 1.3632, 0.018, 0.0050) * front
    y += 0.0013 * gauss2(x, z, 0.0, 1.3798, 0.006, 0.006) * front
    mc = gauss2(ax, z, 0.0265, 1.3722, 0.007, 0.006) * front
    z += 0.0018 * mc * np.where(x > 0, 1.15, 0.65)
    y += 0.0008 * mc
    # G. cheekbone support and infraorbital fill
    cheek = gauss2(ax, z, 0.052, 1.405, 0.017, 0.013) * smoothstep(-0.04, -0.10, y)
    x += sx * 0.0030 * cheek
    y -= 0.0020 * gauss2(ax, z, 0.044, 1.408, 0.015, 0.011) * front
    y += 0.0009 * gauss2(ax, z, 0.030, 1.414, 0.014, 0.005) * front
    # G2. slim under-cheek hollow (reference has a leaner midface than the generic MPFB head)
    x -= sx * 0.0050 * gauss2(ax, z, 0.049, 1.384, 0.014, 0.014) * smoothstep(-0.03, -0.09, y)
    # H. temples slightly narrower above ears
    x -= sx * 0.0018 * gauss2(ax, z, 0.073, 1.475, 0.010, 0.020)
    # I. ears: reduce protrusion and size
    ear_w = smoothstep(0.064, 0.072, ax) * smoothstep(1.372, 1.388, z) * (1.0 - smoothstep(1.468, 1.486, z)) * (1.0 - smoothstep(0.015, 0.045, y))
    x_new = (0.0725 + (ax - 0.0725) * 0.68) - 0.0020
    x = np.where(ear_w > 0, sx * (ax * (1.0 - ear_w) + x_new * ear_w), x)
    z_new = 1.427 + (z - 1.427) * 0.88
    z = z * (1.0 - ear_w) + z_new * ear_w
    # J. neck slightly slimmer
    neck = (1.0 - smoothstep(1.335, 1.36, z)) * smoothstep(1.285, 1.31, z)
    x *= (1.0 - 0.075 * neck)
    # K. upper forehead slightly back
    y += 0.0015 * gauss2(x, z, 0.0, 1.485, 0.045, 0.018) * front
    # L. eye apertures: enlarge vertically, lift outer canthi, slightly widen (Jay's almond, upturned eyes)
    cx = sx * 0.0308
    dxe = ax - 0.0308
    lidw = np.exp(-((ax - 0.0308) / 0.0245) ** 2 - ((z - 1.4330) / 0.0160) ** 2) * front
    z += (-0.20 * (z - 1.4330) + 0.17 * dxe * sx) * lidw
    x += 0.050 * (ax - 0.0308) * sx * lidw
    out[:, 0], out[:, 1], out[:, 2] = x, y, z
    return out

# --------------------------------------------------------------------------- feature geometry helpers
def make_eye(name, center, radius, mat, col, segments=48, rings=24, catchlight=True):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius, location=center)
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    # local +Z -> world -Y (optical axis out the front of face)
    ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    ob.data.materials.append(mat)
    for p in ob.data.polygons: p.use_smooth = True
    for c in list(ob.users_collection): c.objects.unlink(ob)
    col.objects.link(ob)
    if catchlight:
        cl = bpy.data.materials.get('Eye_Catchlight_v5') or H._principled('Eye_Catchlight_v5', '#ffffff', rough=0.1, spec=0.5)
        bs = next((n for n in cl.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bs is not None:
            bs.inputs['Emission Color'].default_value = (1.0, 0.96, 0.9, 1.0)
            bs.inputs['Emission Strength'].default_value = 2.5
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=radius * 0.085, location=(center[0] + radius * 0.28, center[1] - radius * 0.97, center[2] + radius * 0.30))
        c2 = bpy.context.view_layer.objects.active; c2.name = name + '_Catchlight'; c2.data.materials.append(cl)
        for x in list(c2.users_collection): x.objects.unlink(c2)
        col.objects.link(c2)
        for p in c2.data.polygons: p.use_smooth = True
    return ob

def make_brow(name, keys, side, surf, mat, col, samples=44, across=7, lift=0.00065, z_shift=0.0):
    k = np.asarray(keys, float)  # (x_abs, z_center, half_width) inner -> outer
    u = np.linspace(0, 1, len(k)); uu = np.linspace(0, 1, samples)
    ax = np.interp(uu, u, k[:, 0]); zc = np.interp(uu, u, k[:, 1]); hw = np.interp(uu, u, k[:, 2])
    # smooth interpolation by resampling keys with catmull-rom-ish cubic via numpy polyfit per profile? piecewise + smoothing
    for arr in (ax, zc, hw):
        arr[1:-1] = 0.25 * arr[:-2] + 0.5 * arr[1:-1] + 0.25 * arr[2:]
    xs = side * ax
    fs = np.linspace(-1, 1, across)
    verts = []
    # widen ends softly to zero
    for i in range(samples):
        for f in fs:
            # top edge is flatter, bottom edge bows downward slightly: use gaussian arch
            z = zc[i] + z_shift + f * hw[i] * (1.0 if f > 0 else 1.05)
            # eyebrow centerline arches slightly in z: add a soft ridge on the top
            xw = xs[i]
            ys = surf.y_at(xw, z, fallback=-0.13)
            lift_local = lift + 0.0011 * (1.0 - f * f) * min(1.0, hw[i] / 0.003) + 0.0003 * max(f, 0.0)
            verts.append((xw, ys - lift_local, z))
    faces = []
    for i in range(samples - 1):
        for j in range(across - 1):
            a = i * across + j; b = a + 1; c = a + across; d = c + 1
            faces.append((a, c, d, b) if side < 0 else (a, b, d, c))
    ob = H.make_mesh_object(name, verts, faces, col, smooth=True, mat=mat)
    H.add_subsurf(ob, 1)
    return ob

def make_lash(name, keys, side, surf, mat, col, samples=36, across=5, lift=0.00055, width_scale=1.0):
    """keys: (x_abs, z, width) inner -> outer; strip lies in x-z plane on the lid edge, facing forward."""
    k = np.asarray(keys, float); u = np.linspace(0, 1, len(k)); uu = np.linspace(0, 1, samples)
    ax = np.interp(uu, u, k[:, 0]); zz = np.interp(uu, u, k[:, 1]); ww = np.interp(uu, u, k[:, 2]) * width_scale
    for arr in (ax, zz, ww):
        arr[1:-1] = 0.25 * arr[:-2] + 0.5 * arr[1:-1] + 0.25 * arr[2:]
    xs = side * ax
    # 2D normals within x-z plane
    tx = np.gradient(xs); tz = np.gradient(zz); ln = np.sqrt(tx * tx + tz * tz) + 1e-12
    nx = -tz / ln; nz = tx / ln
    fs = np.linspace(-1, 1, across)
    verts = []
    for i in range(samples):
        ymid = surf.y_at(xs[i], zz[i], fallback=-0.132)
        for f in fs:
            x = xs[i] + nx[i] * f * ww[i]
            z = zz[i] + nz[i] * f * ww[i]
            ys = surf.y_at(x, z, fallback=ymid)
            if abs(ys - ymid) > 0.006:
                ys = ymid
            # protrude a little forward, deepest at center; outer sample wraps toward the eyeball
            prot = lift + 0.0010 * (1.0 - f * f) + 0.0004
            verts.append((x, ys - prot, z))
    faces = []
    for i in range(samples - 1):
        for j in range(across - 1):
            a = i * across + j; b = a + 1; c = a + across; d = c + 1
            faces.append((a, c, d, b) if side < 0 else (a, b, d, c))
    ob = H.make_mesh_object(name, verts, faces, col, smooth=True, mat=mat)
    H.add_subsurf(ob, 1)
    return ob

def add_features(co, faces, col_skin, col_eyes, col_brows, col_lash, mats):
    surf = H.FrontSurface(co, faces)
    # ---- eyes
    for s, nm in ((-1, 'R'), (1, 'L')):
        cx = s * 0.0306
        make_eye(f'JAY_Eye_{nm}', (cx, -0.1222, 1.4326), 0.0138, mats['eye'], col_eyes)
    # ---- eyebrows (x_abs, z_center, half_width) inner -> outer
    brow_L = [(0.0105, 1.4479, 0.0016), (0.0185, 1.4515, 0.0030), (0.0315, 1.4547, 0.0034), (0.0450, 1.4545, 0.0028), (0.0560, 1.4513, 0.0018), (0.0640, 1.4475, 0.0005)]
    brow_R = [(0.0105, 1.4484, 0.0016), (0.0185, 1.4522, 0.0030), (0.0315, 1.4555, 0.0034), (0.0450, 1.4553, 0.0028), (0.0560, 1.4520, 0.0018), (0.0640, 1.4481, 0.0005)]
    make_brow('JAY_Brow_R', brow_L, -1, surf, mats['brow'], col_brows)   # viewer left, x<0
    make_brow('JAY_Brow_L', brow_R, +1, surf, mats['brow'], col_brows)   # viewer right, x>0
    # ---- upper lash lines
    lash_L = [(0.0168, 1.4278, 0.00040), (0.0220, 1.4342, 0.00095), (0.0295, 1.4377, 0.00120), (0.0370, 1.4370, 0.00115), (0.0435, 1.4338, 0.00090), (0.0478, 1.4320, 0.00050), (0.0522, 1.4342, 0.00016)]
    lash_R = [(0.0168, 1.4278, 0.00040), (0.0220, 1.4342, 0.00095), (0.0295, 1.4377, 0.00120), (0.0370, 1.4370, 0.00115), (0.0435, 1.4338, 0.00090), (0.0478, 1.4320, 0.00050), (0.0522, 1.4344, 0.00016)]
    make_lash('JAY_Lash_R', lash_L, -1, surf, mats['lash'], col_lash)
    make_lash('JAY_Lash_L', lash_R, +1, surf, mats['lash'], col_lash)
    return surf

def clean_bust_cut(ob, zcut=1.27):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, zcut), plane_no=(0, 0, 1), clear_inner=True, clear_outer=False, dist=1e-6)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()

# --------------------------------------------------------------------------- build
def build(stage='stage2'):
    data = H.bake_mpfb_base(BASE_BLEND, z_min=1.265)
    co = data['coords']; mp = data['mp2new']
    print('BASE verts', len(co), 'faces', len(data['faces']), 'z', co[:,2].min(), co[:,2].max())
    co2 = deform_jay(co, mp)
    disp = np.linalg.norm(co2 - co, axis=1)
    print('DEFORM max mm', round(float(disp.max()*1000),2), 'mean mm', round(float(disp.mean()*1000),2), 'moved>0.5mm', int((disp>0.0005).sum()))
    H.clear_scene_keep_materials()
    bpy.context.scene.unit_settings.system = 'METRIC'
    col_head = H.get_collection('JAY_v5_Head')
    col_eyes = H.get_collection('JAY_v5_Eyes')
    col_brows = H.get_collection('JAY_v5_Brows')
    col_lash = H.get_collection('JAY_v5_Lashes')
    col_hair = H.get_collection('JAY_v5_Hair')
    mats = dict(
        skin=H.skin_material('Jay_Skin_v5', base='#c99b80', rough=0.5, sss=0.10,
            lip=dict(color='#9b5a53', line='#4f2926', line_z=1.3688, cz=1.3688, rx=0.0262, rz=0.0088, corner_lift=0.0022, line_thickness=0.00068),
            blush=dict(color='#cf8a7a', cx=0.046, cz=1.405, rx=0.020, rz=0.014, strength=0.14),
            spots=[dict(cx=0.0068, cz=1.3855, rx=0.0034, rz=0.0020, color='#2e1812', strength=0.96),
                   dict(cx=0.0, cz=1.3815, rx=0.012, rz=0.0016, color='#7a5040', strength=0.42, mirror=False)]),
        eye=H.eye_material('Jay_Eye_v5', iris_outer='#0e0604', iris_mid='#23130c', iris_inner='#49301f', iris_angle_deg=31.0, pupil_deg=8.8, sclera='#d6cfc5', blood='#c08e82'),
        brow=H.brow_material('Jay_Brow_v5', base='#0c0908'),
        lash=H.brow_material('Jay_Lash_v5', base='#070505'),
        hair=H.hair_material('Jay_Hair_v5', base='#080708', highlight='#151113', rough=0.52),
    )
    skin = H.make_mesh_object('JAY_Head_Sculpt', co2, data['faces'], col_head, smooth=True, mat=mats['skin'])
    clean_bust_cut(skin, zcut=1.275)
    # remove any faces that reference filtered verts? bisect handled.
    surf = None
    if stage in ('stage2', 'stage3', 'full'):
        surf = add_features(co2, data['faces'], col_head, col_eyes, col_brows, col_lash, mats)
    if stage in ('stage3', 'full'):
        hair_objs = jay_hair.build_hair(co2, data['faces'], col_hair, mats['hair'])
        print('HAIR objects', len(hair_objs))
    meta = dict(character='jay', stage=stage, base_blend=BASE_BLEND, verts=len(co), faces=len(data['faces']),
                deform_max_mm=float(disp.max()*1000), deform_mean_mm=float(disp.mean()*1000), moved_gt_05mm=int((disp>0.0005).sum()),
                text='Reference-driven sculpt over FaceFit/MPFB base; eyes/brows/lashes are separate mesh geometry. No projected textures.')
    out_blend = os.path.join(RECON, f'jay_{stage}.blend')
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    json.dump(meta, open(os.path.join(RECON, f'jay_{stage}_meta.json'), 'w'), indent=1)
    print('SAVED', out_blend)
    return out_blend

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    build(argv[0] if argv else 'stage2')

