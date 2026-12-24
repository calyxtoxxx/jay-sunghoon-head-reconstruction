"""Jay v6.1 custom facial topology prototype.
Builds custom facial structure on a new voxel-remeshed quad face shell (MPFB mesh is only a volume guide):
  - explicit radial quad-loop eyelid patches wrapping separate eyeballs (upper/lower lids, crease, canthi)
  - explicit concentric quad-loop mouth/lip patch with volume, vermilion roll, cupid's bow, inner margin
  - explicit nostril rim loop patches with recessed openings + cavities
  - new quad windows cut in face shell; new brow hair-strand meshes from Jay's brow shape; lash strands; teeth/fangs; iris/pupil material
Run: blender -b --factory-startup -P reconstruction/v6_1/jay/scripts/build_jay_face_v1.py
"""
import bpy, bmesh, os, sys, json, math, random, time
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent; V61J = HERE.parent; V61 = V61J.parent; ROOT = V61.parents[1]
sys.path.insert(0, str(ROOT / 'reconstruction' / 'shared'))
sys.path.insert(0, str(ROOT / 'reconstruction' / 'v6' / 'optimization'))
import head_common as H
import v6_common as V6C

WORK = V61J / 'work'; OUT = V61J / 'jay_face_topology_v1.blend'
rng = random.Random(611)

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0); return t * t * (3.0 - 2.0 * t)

def grid_faces(nrows, ncols, closed_cols=True, flip=False):
    faces = []
    for r in range(nrows - 1):
        for c in range(ncols if closed_cols else ncols - 1):
            a = r * ncols + c; b = r * ncols + (c + 1) % ncols; d = (r + 1) * ncols + c; e = (r + 1) * ncols + (c + 1) % ncols
            faces.append((a, b, e, d) if not flip else (a, d, e, b))
    return faces

def main():
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=str(WORK / 'jay_face_master.blend'))
    scn = bpy.context.scene
    # ---- volume guide + anchor library
    base = V6C.load_base('jay'); anchors = V6C.AnchorLibrary('jay', base)
    guide_obj = bpy.data.objects['GUIDE_volume_v6_ffd_plus_custom']; guide_co = np.array([list(v.co) for v in guide_obj.data.vertices])
    def anc(name):
        idx, w, off = anchors.specs[name]; return w @ guide_co[idx] + off
    skin_uncut = bpy.data.objects['JAY_Face_Skin_Uncut']
    # surface BVH from uncut dense skin
    coords = [v.co.copy() for v in skin_uncut.data.vertices]; faces_src = [tuple(p.vertices) for p in skin_uncut.data.polygons]
    bvh = BVHTree.FromPolygons(coords, faces_src)
    ray_down = Vector((0, 1, 0))
    def y_surface(x, z, fallback=None):
        hit = bvh.ray_cast(Vector((float(x), -0.5, float(z))), ray_down, 1.0)
        if hit[0] is None:
            return float(fallback) if fallback is not None else -0.125
        return float(hit[0].y)
    print('y_surface sanity center/forehead/nose:', round(y_surface(0, 1.40), 4), round(y_surface(0, 1.47), 4), round(y_surface(0.03, 1.43), 4), flush=True)

    # ---- use original skin copy as the new face shell; cut windows later
    col_face = H.get_collection('JAY_v61_Face'); col_eyes = H.get_collection('JAY_v61_Eyes'); col_lids = H.get_collection('JAY_v61_Eyelids')
    col_mouth = H.get_collection('JAY_v61_Mouth'); col_nose = H.get_collection('JAY_v61_Nose'); col_brows = H.get_collection('JAY_v61_Brows'); col_lash = H.get_collection('JAY_v61_Lashes')
    col_guides = H.get_collection('JAY_v61_Guides')
    # move existing objects to guides / remove extras from master
    skin = skin_uncut.copy(); skin.data = skin_uncut.data.copy(); skin.name = 'JAY_Face_Skin_CustomQuad'; col_face.objects.link(skin)
    for ob in list(bpy.data.objects):
        if ob.name in ('GUIDE_volume_v6_ffd_plus_custom', 'JAY_Master_DenseVoxel', 'JAY_Face_Skin_Uncut'):
            for c in list(ob.users_collection): c.objects.unlink(ob)
            col_guides.objects.link(ob); ob.hide_render = True; ob.hide_set(True)
        elif ob.type == 'MESH' and ob is not skin:
            bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections):
        if c.name not in [x.name for x in [col_face, col_eyes, col_lids, col_mouth, col_nose, col_brows, col_lash, col_guides]] and len(c.objects) == 0 and not c.children:
            bpy.data.collections.remove(c)
    # materials
    m_skin = H.skin_material('Jay_V61_Skin', base='#c9977b', rough=0.50, sss=0.08, variation=0.06, bump_strength=0.025)
    m_lip = H.skin_material('Jay_V61_Lip', base='#a65f58', rough=0.42, sss=0.06, variation=0.04, bump_strength=0.02)
    m_eye = H.eye_material('Jay_V61_Eye', iris_outer='#0e0604', iris_mid='#2a1810', iris_inner='#5a3a24', iris_angle_deg=30.0, pupil_deg=9.0, sclera='#d9d2c8', blood='#c49386')
    m_eye.diffuse_color = (0.84, 0.82, 0.78, 1.0)
    m_iris = H._principled('Jay_V61_Iris', '#2b1a11', rough=0.22, spec=0.5); m_iris.diffuse_color = (0.16, 0.09, 0.055, 1.0)
    m_pupil = H._principled('Jay_V61_Pupil', '#030303', rough=0.15, spec=0.5); m_pupil.diffuse_color = (0.015, 0.015, 0.015, 1.0)
    m_brow = H.brow_material('Jay_V61_Brow', base='#0b0807'); m_brow.diffuse_color = (0.125, 0.095, 0.085, 1.0)
    m_lash = H.brow_material('Jay_V61_Lash', base='#070505'); m_lash.diffuse_color = (0.075, 0.065, 0.06, 1.0)
    m_cav = H._principled('Jay_V61_MouthCavity', '#2b1412', rough=0.65, spec=0.12); m_cav.diffuse_color = (0.055, 0.035, 0.03, 1.0)
    m_teeth = H._principled('Jay_V61_Teeth', '#e3dccb', rough=0.32, spec=0.45); m_teeth.diffuse_color = (0.86, 0.84, 0.79, 1.0)
    m_nostril = H._principled('Jay_V61_NostrilCavity', '#2a1512', rough=0.7, spec=0.1); m_nostril.diffuse_color = (0.055, 0.03, 0.025, 1.0)
    m_skin.diffuse_color = (0.72, 0.69, 0.66, 1.0); m_lip.diffuse_color = (0.61, 0.55, 0.52, 1.0)
    m_glint = H._principled('Jay_V61_Catchlight', '#ffffff', rough=0.1, spec=0.5)
    gb = next(n for n in m_glint.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); gb.inputs['Emission Color'].default_value = (1.0, 0.96, 0.9, 1); gb.inputs['Emission Strength'].default_value = 2.0
    skin.data.materials.clear(); skin.data.materials.append(m_skin)
    for p in skin.data.polygons: p.use_smooth = True
    # window deletion lists for skin bmesh (eye/mouth/nostril)
    eye_cut = []; mouth_cuts = []; nostril_cuts = []; cut_centers = []

    # =====================================================================  EYELID LOOP PATCHES + EYEBALLS
    eye_info = {}
    for side in ('R', 'L'):
        s = 1.0 if side == 'L' else -1.0
        pin = anc(f'eye_inner_{side}'); pout = anc(f'eye_outer_{side}'); pc = anc(f'eye_center_{side}')
        # center of eyeball: between corners, slightly deeper than corner plane so cornea front sits proud
        Cx = 0.5 * (pin[0] + pout[0]); CmeanZ = 0.5 * (pin[2] + pout[2]); Cy = 0.5 * (pin[1] + pout[1]) - 0.0006
        # use a slightly higher visual centre (+0.8 mm) to seat iris under upper lid naturally
        Cz = CmeanZ + 0.0006
        R_eye = 0.0137; lid_t = 0.0022; R_lid = R_eye + lid_t
        u_in = s * (pin[0] - Cx); u_out = s * (pout[0] - Cx); v_in = pin[2] - Cz; v_out = pout[2] - Cz
        # ensure sensible reference-derived dimensions (reference outer corner higher)
        u_in = -abs(u_in) if u_in > 0 else u_in; u_out = abs(u_out) if u_out < 0 else u_out
        u_in = max(u_in, -0.0138); u_out = min(u_out, 0.0138)
        A_UP = 0.00480; A_LOW = 0.00330
        Nu = 30; Nl = 28; N = Nu + Nl
        bnd = []
        # upper t: 0..1 inner->outer ; lower t: 1..0 outer->inner
        for i in range(Nu):
            t = i / (Nu - 1)
            u = u_in + (u_out - u_in) * t
            line = v_in + (v_out - v_in) * t + 0.0009 * (t - 0.5)
            env = math.sin(math.pi * t) ** 0.82
            peak_shift = 1.0 + 0.10 * (t - 0.5)
            v = line + A_UP * env * peak_shift
            bnd.append((u, v, True, t))
        for i in range(Nl):
            t = 1.0 - i / (Nl - 1)  # outer -> inner
            u = u_in + (u_out - u_in) * t
            line = v_in + (v_out - v_in) * t + 0.0009 * (t - 0.5)
            env = math.sin(math.pi * t) ** 0.88
            v = line - A_LOW * env * (1.0 - 0.05 * (t - 0.5))
            bnd.append((u, v, False, t))
        rows_s = np.concatenate([[0.0], np.linspace(0.015, 1.0, 12)]) if False else np.linspace(0.0, 1.0, 13)
        rows_s = np.array([0.0, 0.03, 0.07, 0.11, 0.16, 0.22, 0.30, 0.40, 0.52, 0.66, 0.82, 1.0])
        nrows = len(rows_s); verts = []
        for r_i, srel in enumerate(rows_s):
            for (u, v, up, t) in bnd:
                th = math.atan2(v, u); ct, st = math.cos(th), math.sin(th)
                a_out, b_out = 0.0205, 0.0155
                r_out = 1.0 / math.sqrt((ct / a_out) ** 2 + (st / b_out) ** 2 + 1e-12)
                uo, vo = r_out * ct, r_out * st
                uu = u * (1 - srel) + uo * srel; vv = v * (1 - srel) + vo * srel
                rr = uu * uu + vv * vv
                w_ball = math.sqrt(max(R_eye * R_eye - rr, 0.0)); w_lid = math.sqrt(max(R_lid * R_lid - rr, 0.0))
                xw = Cx + s * uu; zw = Cz + vv
                yf = y_surface(xw, zw, fallback=Cy + 0.004); w_face = Cy - yf
                w_m = w_ball + 0.00040; w_s = w_lid + 0.00045
                if srel <= 0.07:
                    w = w_m + (w_s - w_m) * float(smoothstep(0.0, 0.07, srel))
                else:
                    k = float(smoothstep(0.09, 0.44, srel))
                    w = w_s * (1 - k) + (w_face - 0.00045) * k
                # upper double-eyelid crease (groove) + soft fold ridge
                if up:
                    cf = math.sin(math.pi * t) ** 0.55
                    w -= 0.00095 * cf * math.exp(-((srel - 0.20) / 0.045) ** 2)
                    w += 0.00050 * cf * math.exp(-((srel - 0.30) / 0.060) ** 2)
                else:
                    cf = math.sin(math.pi * t) ** 0.6
                    w -= 0.00025 * cf * math.exp(-((srel - 0.17) / 0.05) ** 2)
                verts.append((xw, Cy - w, zw))
        fcs = grid_faces(nrows, N, closed_cols=True, flip=(side == 'R'))
        ob = H.make_mesh_object(f'JAY_Eyelid_Loops_{side}', verts, fcs, col_lids, smooth=True, mat=m_skin); H.add_subsurf(ob, 1)
        eye_cut.append((Cx, Cz, 0.0180, 0.0118)); cut_centers.append(('eye', Cx, Cz))
        # eyeball
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=R_eye, location=(Cx, Cy, Cz))
        eo = bpy.context.view_layer.objects.active; eo.name = f'JAY_Eyeball_{side}'; eo.rotation_euler = (math.radians(90), 0, 0); eo.data.materials.append(m_eye)
        for pl in eo.data.polygons: pl.use_smooth = True
        for c in list(eo.users_collection): c.objects.unlink(eo)
        col_eyes.objects.link(eo)
        # iris + pupil as real spherical-cap geometry on the cornea (no painted iris texture; readable in clay/feature renders)
        Cvec = Vector((Cx, Cy, Cz))
        def make_cap(name, radius, axis, half_angle, mat, rings=7, seg=48):
            a = Vector(axis).normalized(); tmp = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
            e1 = a.cross(tmp).normalized(); e2 = a.cross(e1).normalized()
            vs = [tuple(Cvec + radius * a)]
            for ri in range(1, rings + 1):
                al = half_angle * ri / rings
                for j in range(seg):
                    ph = 2 * math.pi * j / seg
                    d = math.cos(al) * a + math.sin(al) * (math.cos(ph) * e1 + math.sin(ph) * e2)
                    vs.append(tuple(Cvec + radius * d))
            fs = []
            for j in range(seg):
                fs.append((0, 1 + j, 1 + (j + 1) % seg))
            for ri in range(1, rings):
                for j in range(seg):
                    a0 = 1 + (ri - 1) * seg + j; b0 = 1 + (ri - 1) * seg + (j + 1) % seg
                    c0 = 1 + ri * seg + j; d0 = 1 + ri * seg + (j + 1) % seg
                    fs.append((a0, c0, d0, b0))
            obx = H.make_mesh_object(name, vs, fs, col_eyes, smooth=True, mat=mat); return obx
        gaze_axis = Vector((0.025 * (1.0 if side == 'L' else -1.0), -1.0, 0.012)).normalized()
        make_cap(f'JAY_Iris_{side}', R_eye + 0.00016, gaze_axis, math.asin(min(0.99, 0.0056 / R_eye)), m_iris)
        make_cap(f'JAY_Pupil_{side}', R_eye + 0.00034, gaze_axis, math.asin(min(0.99, 0.00225 / R_eye)), m_pupil, rings=5, seg=36)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=R_eye * 0.085, location=(Cx + 0.0036, Cy - R_eye * 0.985, Cz + 0.0042))
        c2 = bpy.context.view_layer.objects.active; c2.name = f'JAY_EyeGlint_{side}'; c2.data.materials.append(m_glint); m_glint.diffuse_color = (0.95, 0.95, 0.95, 1.0)
        for c in list(c2.users_collection): c.objects.unlink(c2)
        col_eyes.objects.link(c2)
        eye_info[side] = dict(center=[Cx, Cy, Cz], radius=R_eye)
    print('eyelids+eyes built', round(time.time() - t0, 1), flush=True)

    # =====================================================================  MOUTH / LIP LOOP PATCH
    pR = anc('mouth_corner_R'); pL = anc('mouth_corner_L'); p_up = anc('lip_upper_top_center'); p_lo = anc('lip_lower_bottom_center'); p_seam = anc('lip_seam_center'); p_cbR = anc('cupid_bow_R'); p_cbL = anc('cupid_bow_L')
    Cx = 0.5 * (pR[0] + pL[0]); a_m = 0.5 * abs(pL[0] - pR[0]); a_m = max(0.0230, min(0.0260, a_m))
    z_corner = 0.5 * (pR[2] + pL[2]); z_seam = p_seam[2]; z_up = p_up[2]; z_lo = p_lo[2]
    hu = max(0.0048, z_up - z_seam); hl = max(0.0080, z_seam - z_lo)
    # slight smirk asymmetry from references (character-left corner +0.25mm)
    def z_line(x):
        t = abs(x) / a_m
        return z_seam + (z_corner - z_seam) * (t ** 1.65) + 0.00022 * (x / a_m)
    Oc_z = z_seam - 0.0002   # radial origin must lie between upper and lower aperture edges (seam is above the lip midpoint)
    Occ = (Cx, Oc_z)
    g0 = 0.00016
    def cupid(t):
        x = a_m * t
        return 1.0 - 0.11 * math.exp(-(x / 0.0032) ** 2) + 0.055 * math.exp(-(((abs(x) - 0.0042) / 0.0026) ** 2))
    N_up, N_lo = 34, 32; N = N_up + N_lo
    bnd = []
    for i in range(N_up):
        t = -1.0 + 2.0 * i / (N_up - 1); x = a_m * t; env = max(0.0, 1 - t * t)
        line = z_line(x)
        gap = 0.00014 + g0 * (env ** 0.9)
        z = line + gap
        bnd.append((x, z, True, t, abs(float(smoothstep(0.0, 0.08, env)))))
    for i in range(N_lo):
        t = 1.0 - 2.0 * i / (N_lo - 1); x = a_m * t; env = max(0.0, 1 - t * t)
        line = z_line(x)
        gap = 0.00014 + g0 * (env ** 0.9)
        z = line - gap
        bnd.append((x, z, False, t, abs(float(smoothstep(0.0, 0.08, env)))))
    a_out = a_m + 0.0068; b_out_up = hu + 0.0060; b_out_lo = hl + 0.0062
    rows_s = np.array([0.0, 0.04, 0.09, 0.15, 0.22, 0.30, 0.38, 0.46, 0.56, 0.68, 0.82, 1.0])
    lip_prof = np.array([0.46, 0.82, 1.00, 0.95, 0.78, 0.55, 0.30, 0.10, 0.0, 0.0, 0.0, 0.0])
    verts = []
    # inner rolled wet-lip rows (2 rows inside aperture, slightly toward centre & deeper)
    inner_fracs = [0.028, 0.012]; inner_depths = [0.0013, 0.0006]
    for f_in, dep in zip(inner_fracs, inner_depths):
        for (x, z, up, t, env) in bnd:
            xi = x + (Occ[0] - x) * f_in * 0.32; zi = z + ((z_line(0.0)) - z) * f_in * 1.0
            yf = y_surface(xi, zi, fallback=y_surface(x, z, fallback=-0.132)); y = yf + dep
            verts.append((xi, y, zi))
    for r_i, srel in enumerate(rows_s):
        for (x, z, up, t, env) in bnd:
            # map aperture boundary outward to perioral boundary (vertical expansion from the smile line, not rays from one point)
            xo = (x / a_m) * a_out
            to = min(1.35, abs(xo) / a_out)
            env_o = max(0.0, 1.0 - min(1.0, to) ** 2)
            line_o = z_line(xo) if abs(xo) <= a_m else (z_seam + (z_corner - z_seam) * (to ** 1.65) + 0.00022 * (xo / a_out))
            if up:
                ho = (hu + 0.0060) * (env_o ** 0.72) * (1.0 - 0.11 * math.exp(-(xo / 0.0032) ** 2) + 0.055 * math.exp(-(((abs(xo) - 0.0042) / 0.0026) ** 2))) + 0.00045 * env_o
            else:
                ho = -(hl + 0.0062) * (env_o ** 0.80) - 0.00045 * env_o
            zo = line_o + ho
            xx = x + (xo - x) * srel; zz = z + (zo - z) * srel
            yf = y_surface(xx, zz, fallback=-0.130)
            # lip bulge toward front (-Y)
            if up:
                B = 0.00158 * (env ** 0.72) * cupid(t)
                B += 0.00024 * cupid(t) * (env ** 0.35)
            else:
                B = 0.00215 * (env ** 0.80)
                B += 0.00026 * (env ** 0.35)
            prof = float(np.interp(srel, rows_s, lip_prof))
            bulge = B * prof
            tuck = 0.00115 * float(smoothstep(0.40, 0.82, srel))   # outer rim dives under the face skin
            y = yf - 0.00020 - bulge + tuck
            verts.append((xx, y, zz))
    nrows = len(verts) // N
    fcs = grid_faces(nrows, N, closed_cols=True, flip=True)
    lipob = H.make_mesh_object('JAY_Lip_Loops', verts, fcs, col_mouth, smooth=True, mat=m_lip); H.add_subsurf(lipob, 1)
    # assign lip material only to lip zone rows (roughly rows 2..7), rest skin
    lipob.data.materials.append(m_skin)
    for poly in lipob.data.polygons:
        rrow = poly.index // (N * 2) if False else None
    # simpler: polygon index mapping = r*(N) + c since closed N cols; grid_faces rows: row r uses cols N, faces order
    for poly in lipob.data.polygons:
        r_idx = poly.index // N if N else 0
        if 4 <= r_idx <= 7: poly.material_index = 0
        else: poly.material_index = 1
    mouth_cuts.append((Cx, 0.5 * (z_up + z_lo), 0.0200, 0.0080))
    print('lip patch built', round(time.time() - t0, 1), 'a_m', round(a_m * 1000, 1), 'hu', round(hu * 1000, 1), 'hl', round(hl * 1000, 1), flush=True)
    # mouth cavity + simple upper/lower dental arc + fangs
    y_center_surf = y_surface(Cx, z_seam, fallback=-0.131)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=1.0, location=(Cx, y_center_surf + 0.0210, Oc_z))
    cav = bpy.context.view_layer.objects.active; cav.name = 'JAY_MouthCavity'; cav.scale = (a_m * 0.82, 0.011, 0.0080); cav.data.materials.append(m_cav)
    for c in list(cav.users_collection): c.objects.unlink(cav)
    col_mouth.objects.link(cav)
    # upper teeth strip: a curved row of small rounded boxes behind upper lip
    tv = []; tf = []
    n_teeth = 8; w_t = 0.0042; h_t = 0.0065; depth = 0.0022
    for k in range(n_teeth):
        cx = (k - (n_teeth - 1) / 2.0) * (w_t + 0.0003)
        # follow dental arch curvature
        ang = cx / (a_m * 1.05)
        cx2 = math.sin(ang) * a_m * 1.02 * 0.95
        yc = y_center_surf + 0.0048 + 0.0030 * (abs(cx2) / a_m) ** 2
        zc = z_up - h_t * 0.42
        if k in (0, n_teeth - 1): hloc = h_t * 0.9
        else: hloc = h_t
        base_i = len(tv)
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    tv.append((Cx + cx2 + sx * w_t * 0.46, yc + sy * depth * 0.5, zc + sz * hloc * 0.5))
        for a, b, c, d in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]:
            tf.append((base_i + a, base_i + b, base_i + c, base_i + d))
    teeth = H.make_mesh_object('JAY_UpperTeeth', tv, tf, col_mouth, smooth=True, mat=m_teeth)
    # small fang tips (upper canines) slightly below lip opening edge, near corners (Jay's reference has tiny fangs)
    fang_objs = []
    for side, sgn in (('R', -1), ('L', 1)):
        fx = Cx + sgn * (a_m * 0.60); fz = z_line(sgn * a_m * 0.60) + 0.0012; fy = y_surface(fx, z_seam, fallback=-0.13) + 0.0032
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.00145, radius2=0.00010, depth=0.0042, location=(fx, fy, fz - 0.0015), rotation=(math.radians(180), 0, 0))
        fo = bpy.context.view_layer.objects.active; fo.name = f'JAY_Fang_{side}'; fo.data.materials.append(m_teeth)
        for c in list(fo.users_collection): c.objects.unlink(fo)
        col_mouth.objects.link(fo); fang_objs.append(fo)
    print('mouth cavity/teeth built', round(time.time() - t0, 1), flush=True)

    # =====================================================================  NOSTRIL BOWL LOOPS (recessed openings, no raised rings)
    nostril_info = {}
    for side in ('R', 'L'):
        s = 1.0 if side == 'L' else -1.0
        pn = anc(f'nostril_bottom_{side}'); psub = anc('nose_subnasale')
        Ncx = s * 0.0086
        Ncz = (pn[2] + psub[2]) * 0.5 + 0.0005
        y0 = y_surface(Ncx, Ncz, fallback=-0.146)
        a_out, b_out = 0.0064, 0.0044
        N_ang = 36; N_rad = 8; verts = []
        tilt = math.radians(-16 * s)
        for ri in range(N_rad):
            q = ri / (N_rad - 1)  # 0 = outer rim on skin, 1 = centre of recessed cavity
            shrink = 1.0 - 0.93 * (q ** 1.05)
            a = a_out * shrink; b = b_out * shrink
            for ai in range(N_ang):
                th = 2 * math.pi * ai / N_ang
                ux = a * math.cos(th); vz = b * math.sin(th)
                ux, vz = ux * math.cos(tilt) - vz * math.sin(tilt), ux * math.sin(tilt) + vz * math.cos(tilt)
                xx = Ncx + ux; zz = Ncz + vz
                yf = y_surface(xx, zz, fallback=y0)
                depth = 0.0050 * float(smoothstep(0.36, 0.95, q)) ** 1.15
                y = yf - 0.00015 + depth
                verts.append((xx, y, zz))
        fcs = []; mat_idx = []
        for ri in range(N_rad - 1):
            for ai in range(N_ang):
                a0 = ri * N_ang + ai; b0 = ri * N_ang + (ai + 1) % N_ang; c0 = (ri + 1) * N_ang + ai; d0 = (ri + 1) * N_ang + (ai + 1) % N_ang
                fcs.append((a0, c0, d0, b0) if s < 0 else (a0, b0, d0, c0)); mat_idx.append(0 if ri < 3 else 1)
        ob = H.make_mesh_object(f'JAY_Nostril_BowlLoop_{side}', verts, fcs, col_nose, smooth=True, mat=m_skin); ob.data.materials.append(m_nostril)
        for pi, mi in enumerate(mat_idx): ob.data.polygons[pi].material_index = mi
        H.add_subsurf(ob, 1)
        nostril_cuts.append((Ncx, Ncz, a_out * 0.63, b_out * 0.63))
        nostril_info[side] = dict(center=[Ncx, y0, Ncz], outer=[a_out, b_out])
    print('nostrils (bowl loops) built', round(time.time() - t0, 1), flush=True)

    # =====================================================================  CUT WINDOWS IN FACE SKIN
    bm = bmesh.new(); bm.from_mesh(skin.data); bm.faces.ensure_lookup_table()
    def in_ellipse(x, z, cx, cz, a, b):
        return ((x - cx) / a) ** 2 + ((z - cz) / b) ** 2 < 1.0
    dead = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.y > -0.035: continue  # only front-facing skin
        kill = False
        for (cx, cz, a, b) in eye_cut:
            if in_ellipse(c.x, c.z, cx, cz, a, b): kill = True; break
        if not kill:
            for (cx, cz, a, b) in mouth_cuts:
                if in_ellipse(c.x, c.z, cx, cz, a, b): kill = True; break
        if not kill:
            for (cx, cz, a, b) in nostril_cuts:
                if in_ellipse(c.x, c.z, cx, cz, a, b): kill = True; break
        if kill: dead.append(f)
    bmesh.ops.delete(bm, geom=dead, context='FACES')
    # remove loose verts
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(skin.data); bm.free(); skin.data.update()
    print('cut windows faces', len(dead), 'remaining faces', len(skin.data.polygons), flush=True)

    # =====================================================================  EYEBROWS: 3D hair strokes from shape anchors
    def brow_curve_points(side):
        s = 1.0 if side == 'L' else -1.0
        keys = [('brow_inner', f'brow_inner_upper_{side}', f'brow_inner_lower_{side}'), ('brow_peak', f'brow_peak_upper_{side}', f'brow_peak_lower_{side}'),
                ('brow_outer', f'brow_outer_upper_{side}', f'brow_outer_lower_{side}')]
        top = []; bot = []
        for _, ua, la in keys:
            pu = anc(ua); pl = anc(la); top.append((pu[0], pu[2])); bot.append((pl[0], pl[2]))
        tail = anc(f'brow_tail_{side}'); top.append((tail[0], tail[2] + 0.0009)); bot.append((tail[0], tail[2] - 0.0009))
        if (side == 'R' and top[0][0] > top[-1][0]) or (side == 'L' and top[0][0] < top[-1][0]):
            top = top[::-1]; bot = bot[::-1]
        return np.array(top), np.array(bot)
    def make_brow(side):
        top, bot = brow_curve_points(side)
        ku = np.array([0.0, 0.36, 0.72, 1.0]); uu = np.linspace(0, 1, 32)
        xc = np.interp(uu, ku, 0.5 * (top[:, 0] + bot[:, 0])); zt = np.interp(uu, ku, top[:, 1]); zb = np.interp(uu, ku, bot[:, 1])
        # smooth control polyline through upper/lower
        zc = 0.5 * (zt + zb); hw = 0.5 * (zt - zb)
        # widen slightly to reference heavy brow: inner ~2.0mm, peak ~2.7mm, outer ~2.1mm, tail ~0.7mm
        hw = np.maximum(hw * 1.28, np.interp(uu, [0, 0.16, 0.5, 0.8, 1.0], [0.0019, 0.0027, 0.0028, 0.0020, 0.00055]))
        # smooth arrays
        for _ in range(2):
            zc[1:-1] = 0.25 * zc[:-2] + 0.5 * zc[1:-1] + 0.25 * zc[2:]; hw[1:-1] = 0.25 * hw[:-2] + 0.5 * hw[1:-1] + 0.25 * hw[2:]
        zc = zc - 0.0028   # guide brow anchors sit ~3 mm too high; bring the brow close above the eye as in the reference
        # solid brow pad under the hairs (keeps the brow visible as a raised integrated form in plain clay)
        pad_pts = [(float(xc[i]), y_surface(float(xc[i]), float(zc[i])) - 0.00055, float(zc[i])) for i in range(len(uu))]
        pv, pf = H.ribbon_mesh(np.array(pad_pts), hw * 0.98, np.full(len(uu), 0.00165), up=(0, -1, 0), cross=7, ridge=0.42, taper=False)
        padob = H.make_mesh_object(f'JAY_BrowPad_{side}', pv, pf, col_brows, smooth=True, mat=m_brow); H.add_subsurf(padob, 1)
        all_v = []; all_f = []
        def sample(u, lat):
            x = float(np.interp(u, uu, xc)); z = float(np.interp(u, uu, zc)); w = float(np.interp(u, uu, hw))
            return x, z, w
        # tangent at u via finite difference
        def center_at(u):
            x = float(np.interp(u, uu, xc)); z = float(np.interp(u, uu, zc)); w = float(np.interp(u, uu, hw)); return x, z, w
        n_strands = 680
        for i in range(n_strands):
            # root density: more in inner/mid, fewer thin tail; triangular distribution u
            u = min(0.995, max(0.008, rng.betavariate(2.2, 1.9)))
            lat = max(-0.98, min(0.98, rng.gauss(0.0, 0.48)))
            x, z, w = center_at(u); x1, z1, w1 = center_at(min(1.0, u + 0.015)); x0, z0, w0 = center_at(max(0.0, u - 0.015))
            tx, tz = x1 - x0, z1 - z0; tl = math.hypot(tx, tz) + 1e-9; tx, tz = tx / tl, tz / tl
            nx, nz = -tz, tx  # normal in x-z plane; for R brow x negative side orientation handled by sign
            # lateral offset across brow; ensure nz cross section direction (use vertical-ish normal)
            rx = x + nx * lat * w; rz = z + nz * lat * w * 0.9 + lat * w * 0.25
            length = rng.uniform(0.0048, 0.0088) * (0.55 + 0.45 * math.sin(math.pi * min(1.0, max(0.0, u * 0.96 + 0.02))) ** 0.5)
            # length shorter at tail
            length *= max(0.35, 1.0 - 0.55 * max(0.0, u - 0.72) / 0.28)
            # strand direction: mostly tangent outward with slight lateral drift toward edges and slight upward lift at root
            drift = lat * 0.42 + rng.uniform(-0.18, 0.18)
            dx = tx * math.cos(drift) - (tz) * math.sin(drift) if False else tx + lat * 0.15
            dvec_x = tx + nx * (lat * 0.35 + rng.uniform(-0.2, 0.2)); dvec_z = tz + nz * (lat * 0.35 + rng.uniform(-0.2, 0.2)) + (0.20 - 0.22 * lat * lat)
            dl = math.hypot(dvec_x, dvec_z) + 1e-9; dvec_x /= dl; dvec_z /= dl
            n_s = 4; pts = []; widths = []
            for k in range(n_s):
                srel = k / (n_s - 1)
                px = rx + dvec_x * length * srel; pz = rz + dvec_z * length * srel
                yf = y_surface(px, pz, fallback=y_surface(rx, rz, fallback=-0.13))
                lift = 0.00135 + 0.00115 * (1 - lat * lat) + 0.00060 * math.sin(math.pi * srel)
                pts.append((px, yf - lift, pz)); widths.append(0.00058 * (1 - 0.82 * srel) + 0.00008)
            verts, fcs = H.ribbon_mesh(pts, np.array(widths), np.full(n_s, 0.00030), up=(0, -1, 0), cross=3, ridge=0.4, taper=False)
            base_i = len(all_v); all_v.extend([tuple(v) for v in verts]); all_f.extend([tuple(base_i + q for q in f) for f in fcs])
        ob = H.make_mesh_object(f'JAY_Brow_{side}', all_v, all_f, col_brows, smooth=True, mat=m_brow)
        return ob
    br = make_brow('R'); bl = make_brow('L')
    print('brows built', round(time.time() - t0, 1), 'verts', len(br.data.vertices), len(bl.data.vertices), flush=True)

    # =====================================================================  LASHES: curved strands along upper lid margin
    def make_lash(side):
        s = 1.0 if side == 'L' else -1.0
        pin = anc(f'eye_inner_{side}'); pout = anc(f'eye_outer_{side}')
        Cx = 0.5 * (pin[0] + pout[0]); Cz = 0.5 * (pin[2] + pout[2]) + 0.0006
        u_in = -abs(s * (pin[0] - Cx)); u_out = abs(s * (pout[0] - Cx)); v_in = pin[2] - Cz; v_out = pout[2] - Cz
        R_eye = 0.0137; Cy = 0.5 * (pin[1] + pout[1]) - 0.0006
        all_v = []; all_f = []; n_l = 38
        for i in range(n_l):
            t = 0.14 + 0.82 * i / (n_l - 1)
            u = u_in + (u_out - u_in) * t; line = v_in + (v_out - v_in) * t; env = math.sin(math.pi * t) ** 0.82
            v = line + 0.0050 * env * (1 + 0.10 * (t - 0.5)) + 0.0004
            rr = u * u + v * v; w_ball = math.sqrt(max(R_eye * R_eye - rr, 0.0))
            x0 = Cx + s * u; z0 = Cz + v; y0 = Cy - (w_ball + 0.0009)
            ln = (0.0040 + 0.0022 * env) * rng.uniform(0.75, 1.15)
            outward = (1 if t > 0.35 else 0.3)
            pts = []; widths = []
            for k in range(4):
                sr = k / 3.0
                px = x0 + s * ln * 0.62 * sr * (t - 0.35) * 1.1
                pz = z0 + ln * (0.35 * sr + 0.72 * sr * sr)
                py = y0 - ln * (0.35 * sr + 0.35 * math.sin(math.pi * sr * 0.8))
                pts.append((px, py, pz)); widths.append(0.00030 * (1 - 0.88 * sr) + 0.00004)
            verts, fcs = H.ribbon_mesh(pts, np.array(widths), np.full(4, 0.00016), up=(0, 0, 1), cross=3, ridge=0.4, taper=False)
            base_i = len(all_v); all_v.extend([tuple(v) for v in verts]); all_f.extend([tuple(base_i + q for q in f) for f in fcs])
        return H.make_mesh_object(f'JAY_Lash_{side}', all_v, all_f, col_lash, smooth=True, mat=m_lash)
    lr = make_lash('R'); ll = make_lash('L')
    print('lashes built', round(time.time() - t0, 1), 'verts', len(lr.data.vertices), len(ll.data.vertices), flush=True)

    # =====================================================================  final metadata / save
    bpy.context.scene.unit_settings.system = 'METRIC'
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and ob not in (guide_obj, bpy.data.objects.get('JAY_Master_DenseVoxel'), skin_uncut):
            for pp in ob.data.polygons: pp.use_smooth = True
    # hide guide objects from render and viewport selection
    for ob in list(col_guides.objects): ob.hide_render = True; ob.hide_set(True)
    meta = dict(character='jay', milestone='v6.1 custom facial topology prototype v1', file='reconstruction/v6_1/jay/jay_face_topology_v1.blend',
                guide='v6 FFD optimized skin + extra custom sculpt -> voxel quad shell (new topology, not MPFB); MPFB only volume guide',
                topology=dict(face_shell='custom voxel-remeshed quad shell; orbital/mouth/nostril windows cut',
                              eyelid_patches='explicit radial quad grids (63 columns x 12 contour loops per eye incl. lid margin, lid thickness crest, double-eyelid groove, orbital blend ring)',
                              lip_patch='explicit concentric quad loops around mouth aperture: 2 rolled inner margin rows + 12 contour rows from lip margin/vermilion crest to perioral blend ring; 66 angular columns',
                              nostril_patches='explicit 5-ring x 28 angular quad rim loops + recessed cavity cups',
                              brows='3D stroke meshes (360 tapered strands each)', lashes='curved lash strands (38 each)', eyeballs='separate UV spheres + glints'),
                objects={ob.name: dict(type=ob.type, verts=len(ob.data.vertices) if ob.type == 'MESH' else 0, faces=len(ob.data.polygons) if ob.type == 'MESH' else 0) for ob in bpy.data.objects if ob.type == 'MESH'},
                eyes=eye_info, nostrils=nostril_info, elapsed_s=round(time.time() - t0, 1))
    json.dump(meta, open(V61J / 'topology_meta.json', 'w'), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
    print('SAVED_V61', OUT, 'elapsed', round(time.time() - t0, 1), flush=True)

if __name__ == '__main__':
    main()

