"""Sunghoon v5 head reconstruction (reference-driven).
Usage: blender -b --factory-startup -P build_sunghoon_v5.py -- [stage1|stage2|stage3|full]
Stages: stage1 = sculpted skin bust; stage2 = + eyes/brows/lashes; stage3 = + hair/crown = final sunghoon_head_v5.blend.
Coordinates: MPFB human metres, +Z up, faces -Y, +X is character's left (viewer right in a front render).
All identity is carried by geometry + simple procedural materials (no projected photos/textures).
"""
import bpy, bmesh, sys, os, math, json, time
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'shared'))
import head_common as H
from head_common import smoothstep, bump, gauss2

CHAR = 'sunghoon'
ROOT = H.ROOT
RECON = os.path.join(ROOT, 'reconstruction', CHAR)
BASE_BLEND = os.path.join(ROOT, 'reconstruction', 'facefit', CHAR, 'state_sculpt_base.blend')
PREV = os.path.join(RECON, 'previews')
os.makedirs(RECON, exist_ok=True); os.makedirs(PREV, exist_ok=True)

# --------------------------------------------------------------------------- mesh utils
def vertex_adjacency(n, faces):
    nb = [set() for _ in range(n)]
    for f in faces:
        k = len(f)
        for i in range(k):
            a, b = f[i], f[(i + 1) % k]
            nb[a].add(b); nb[b].add(a)
    return [np.fromiter(s, dtype=np.int64) for s in nb]

def laplacian_smooth(co, faces, mask, iters=2, lam=0.5):
    co = co.copy(); n = len(co)
    nb = vertex_adjacency(n, faces)
    idx = np.where(mask)[0]
    for _ in range(iters):
        new = co.copy()
        for i in idx:
            if len(nb[i]):
                new[i] = co[i] + lam * (co[nb[i]].mean(axis=0) - co[i])
        co = new
    return co

# --------------------------------------------------------------------------- sculpt
def deform_sunghoon(co, faces):
    """Reference-driven sculpt corrections over the FaceFit/MPFB base.
    Targets (measured from ref_front/side/threequarter): back skull y_max ~0.025 (was 0.051);
    jaw/chin sides wider at z~1.35-1.37 (+4..5mm per side, soft); softer/fuller cheeks; fuller mouth
    with narrower corners (was +5mm too wide); rounder, more projected nose tip with slimmer alae;
    bigger rounder eye apertures; ears -18% protrusion, lowered ~4mm; modest chin projection."""
    n = len(co)
    ax0 = np.abs(co[:, 0]); z0 = co[:, 2]; y0 = co[:, 1]
    # 0. heal the folded lip-corner crease left by the FaceFit refine before reshaping the mouth
    mc = (ax0 > 0.016) & (ax0 < 0.042) & (z0 > 1.356) & (z0 < 1.384) & (y0 < -0.116)
    co = laplacian_smooth(co, faces, mc, iters=4, lam=0.55)
    out = co.copy()
    x, y, z = out[:, 0].copy(), out[:, 1].copy(), out[:, 2].copy()
    ax = np.abs(x); sx = np.sign(x)
    front = smoothstep(-0.040, -0.100, y)

    # A. occipital depth reduction: compress everything behind the ear plane (y>0.016) toward the neck plane.
    #    y_back(crown, 0.051) -> ~0.024; smooth in x (no side step); hair adds the volume back.
    mb = smoothstep(1.360, 1.418, z) * (1.0 - smoothstep(1.492, 1.530, z))
    y_bulge = np.maximum(y - 0.0160, 0.0)
    y -= 0.78 * mb * y_bulge

    # B. soft jaw/chin widening (ref lower-cheek ~1.33 IOD; base tapers too fast under the cheek)
    jawz = bump(z, 1.3525, 0.0165) * smoothstep(1.328, 1.341, z)
    x *= 1.0 + 0.080 * jawz

    # C. chin: modest projection, slightly rounder/wider chin pad
    chin = gauss2(x, z, 0.0, 1.3405, 0.024, 0.0115) * front
    y -= 0.0028 * chin
    z -= 0.0007 * gauss2(x, z, 0.0, 1.3335, 0.020, 0.008) * front
    # C2. mentolabial sulcus (between lower lip and chin)
    y += 0.0018 * gauss2(x, z, 0.0, 1.3512, 0.016, 0.0042) * front

    # D. brow ridge: soften the generic MPFB shelf; brows are separate mesh
    y += 0.0014 * gauss2(ax, z, 0.030, 1.4558, 0.022, 0.0060) * front
    y -= 0.0008 * gauss2(ax, z, 0.034, 1.4615, 0.020, 0.0055) * front      # gentle forehead boss above brow
    # glabella slightly forward (youthful, smooth)
    y -= 0.0009 * gauss2(x, z, 0.0, 1.446, 0.010, 0.009) * front

    # E. nose: straighter medium bridge, rounder more projected tip, slimmer alae, visible nostril wings
    y -= 0.0012 * bump(z, 1.4175, 0.0105) * bump(x, 0.0, 0.0105) * front          # bridge fill
    y -= 0.0046 * gauss2(x, z, 0.0, 1.3985, 0.0128, 0.0088) * front               # tip projection (rounder)
    z -= 0.0009 * gauss2(x, z, 0.0, 1.397, 0.011, 0.009) * front                  # tip drops slightly
    x -= sx * 0.0024 * gauss2(ax, z, 0.0172, 1.3895, 0.0058, 0.0080) * front      # alar wings in ~10%
    y -= 0.0009 * gauss2(ax, z, 0.0142, 1.3885, 0.0036, 0.0060) * front           # wing front definition
    nind = gauss2(ax, z, 0.0068, 1.3862, 0.0038, 0.0030) * front                   # nostril indentation
    y += 0.0022 * nind
    z += 0.0007 * nind
    y -= 0.0007 * gauss2(x, z, 0.0, 1.3895, 0.0032, 0.0050) * front               # columella
    # alar crease (thin groove where the wing meets the cheek)
    y += 0.0006 * gauss2(ax, z, 0.0205, 1.3905, 0.0028, 0.0085) * front
    # slightly sharper bridge sides (narrow dorsum)
    x -= sx * 0.0009 * gauss2(ax, z, 0.0125, 1.412, 0.0055, 0.012) * front

    # F. cheeks: soft, full cheek apples + lower-cheek fullness (wider/softer than Jay)
    cheek = gauss2(ax, z, 0.052, 1.400, 0.016, 0.016) * smoothstep(-0.055, -0.100, y)
    x += sx * 0.0032 * cheek
    y -= 0.0012 * gauss2(ax, z, 0.041, 1.4025, 0.014, 0.013) * front
    x += sx * 0.0022 * gauss2(ax, z, 0.050, 1.381, 0.013, 0.013) * smoothstep(-0.045, -0.095, y)
    # infraorbital (under-eye) very soft fill so the socket rim is not hollow
    y -= 0.0005 * gauss2(ax, z, 0.030, 1.4215, 0.012, 0.0042) * front

    # G. mouth: narrower corners (FaceFit left it 5mm too wide per side), fuller lips
    wz_lip = np.exp(-(np.maximum(np.abs(z - 1.3688) - 0.0045, 0.0) / 0.0074) ** 2)
    wx_roll = 1.0 - smoothstep(0.0255, 0.0345, ax)
    x *= 1.0 - 0.175 * wz_lip * wx_roll * front
    # lower lip: fuller, rounder, slightly forward
    y -= 0.0021 * gauss2(x, z, 0.0, 1.3622, 0.0140, 0.0047) * front
    y -= 0.0008 * gauss2(x, z, 0.0, 1.3602, 0.0070, 0.0040) * front
    z -= 0.0008 * gauss2(x, z, 0.0, 1.3568, 0.0110, 0.0030) * front
    # upper lip: slightly forward, cupid's bow
    y -= 0.0011 * gauss2(x, z, 0.0, 1.3748, 0.0145, 0.0036) * front
    y -= 0.0006 * gauss2(ax, z, 0.0052, 1.3764, 0.0030, 0.0022) * front
    y += 0.0007 * gauss2(x, z, 0.0, 1.3768, 0.0022, 0.0022) * front
    # philtrum
    y += 0.0010 * gauss2(x, z, 0.0, 1.3830, 0.0032, 0.0048) * front
    y -= 0.0004 * gauss2(ax, z, 0.0058, 1.3835, 0.0026, 0.0048) * front

    # H. eye apertures: larger, rounder, outer corners slightly upturned, inner corners extended slightly
    dx = ax - 0.0298; dz = z - 1.4318
    w = np.exp(-0.5 * (dx / 0.0120) ** 2 - 0.5 * (dz / 0.0060) ** 2) * smoothstep(-0.075, -0.100, y)
    x += sx * dx * 0.165 * w
    z += (-0.0005 + dz * -0.12 + 0.0005 * np.sign(dx)) * w
    # inner canthus extension (eye opening reaches closer to the bridge in the reference)
    y -= 0.0006 * np.exp(-0.5 * ((ax - 0.0200) / 0.0022) ** 2 - 0.5 * ((z - 1.4300) / 0.0022) ** 2) * front
    x -= sx * 0.0016 * np.exp(-0.5 * ((ax - 0.0188) / 0.0022) ** 2 - 0.5 * ((z - 1.4298) / 0.0024) ** 2) * front

    # I. ears: -18% protrusion, slightly shorter, top lowered; keep attachment fixed at ax0=0.066
    ear_w = smoothstep(0.0640, 0.0715, ax) * smoothstep(1.378, 1.393, z) * (1.0 - smoothstep(1.460, 1.476, z)) * smoothstep(-0.086, -0.072, y)
    x_new = 0.0660 + (ax - 0.0660) * 0.84 - 0.0006
    z_new = 1.427 + (z - 1.427) * 0.86 - 0.0040
    x = sx * (ax * (1.0 - ear_w) + np.maximum(x_new, ax * 0.985) * ear_w)
    z = z * (1.0 - ear_w) + z_new * ear_w

    # J. neck: slightly slimmer under the jaw
    neck = (1.0 - smoothstep(1.330, 1.352, z)) * smoothstep(1.275, 1.300, z)
    x *= 1.0 - 0.035 * neck

    out[:, 0], out[:, 1], out[:, 2] = x, y, z
    # 0b. final light heal pass around the (moved) mouth corners
    mc2 = (np.abs(x) > 0.013) & (np.abs(x) < 0.033) & (z > 1.360) & (z < 1.378) & (y < -0.118)
    out = laplacian_smooth(out, faces, mc2, iters=1, lam=0.35)
    return out

# --------------------------------------------------------------------------- feature geometry helpers
def make_eye(name, center, radius, mat, col, segments=48, rings=24, catchlight=True, catch_dx=-0.30):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius, location=center)
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.rotation_euler = (math.radians(90.0), 0.0, 0.0)   # local +Z -> world -Y (optical axis forward)
    ob.data.materials.append(mat)
    for p in ob.data.polygons: p.use_smooth = True
    for c in list(ob.users_collection): c.objects.unlink(ob)
    col.objects.link(ob)
    if catchlight:
        cl = bpy.data.materials.get('Eye_Catchlight_v5') or H._principled('Eye_Catchlight_v5', '#ffffff', rough=0.1, spec=0.5)
        bs = next((n for n in cl.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bs is not None:
            bs.inputs['Emission Color'].default_value = (1.0, 0.96, 0.9, 1.0)
            bs.inputs['Emission Strength'].default_value = 2.2
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=radius * 0.080, location=(center[0] + radius * catch_dx, center[1] - radius * 0.968, center[2] + radius * 0.27))
        c2 = bpy.context.view_layer.objects.active; c2.name = name + '_Catchlight'; c2.data.materials.append(cl)
        for cc in list(c2.users_collection): cc.objects.unlink(c2)
        col.objects.link(c2)
        for p in c2.data.polygons: p.use_smooth = True
    return ob

def make_brow(name, keys, side, surf, mat, col, samples=48, across=7, lift=0.00032, z_shift=0.0):
    k = np.asarray(keys, float)  # (x_abs, z_center, half_width) inner -> outer
    u = np.linspace(0, 1, len(k)); uu = np.linspace(0, 1, samples)
    ax = np.interp(uu, u, k[:, 0]); zc = np.interp(uu, u, k[:, 1]); hw = np.interp(uu, u, k[:, 2])
    for _ in range(2):
        for arr in (ax, zc, hw):
            arr[1:-1] = 0.25 * arr[:-2] + 0.5 * arr[1:-1] + 0.25 * arr[2:]
    hw[-1] = 0.00035; hw[0] = max(hw[0], 0.0008)
    xs = side * ax
    fs = np.linspace(-1, 1, across)
    verts = []
    for i in range(samples):
        for f in fs:
            # top edge slightly straighter; bottom edge follows; soft arch across section
            z = zc[i] + z_shift + f * hw[i] * (0.94 if f > 0 else 1.06)
            xw = xs[i]
            ys = surf.y_at(xw, z, fallback=-0.13)
            # hair-brow volume: thickest in the middle band, feathering at top/bottom edges
            prof = (1.0 - 0.90 * f * f) ** 0.8
            lift_local = lift + 0.00058 * prof * min(1.0, hw[i] / 0.0030)
            verts.append((xw, ys - lift_local, z))
    faces = []
    for i in range(samples - 1):
        for j in range(across - 1):
            a = i * across + j; b = a + 1; c = a + across; d = c + 1
            faces.append((a, c, d, b) if side < 0 else (a, b, d, c))
    ob = H.make_mesh_object(name, verts, faces, col, smooth=True, mat=mat)
    H.add_subsurf(ob, 1)
    return ob

def aperture_rims(surf, side, xs, zlo=1.4215, zhi=1.4425, deep=-0.1235, step=0.0002):
    """Find lower and upper rim z of the eye aperture (closed socket interior reads deep in a front ray cast)."""
    lo = []; hi = []
    for x in xs:
        xx = side * abs(x)
        zs = np.arange(zlo, zhi, step)
        ys = np.array([surf.y_at(xx, z, -0.2) for z in zs])
        deepm = ys > deep
        if not deepm.any():
            lo.append(np.nan); hi.append(np.nan); continue
        idx = np.where(deepm)[0]
        # largest contiguous run
        runs = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
        run = max(runs, key=len)
        lo.append(zs[run[0]]); hi.append(zs[run[-1]])
    return np.array(lo), np.array(hi)

def make_lash(name, keys, side, surf, mat, col, samples=40, across=5, lift=0.00040, width_scale=1.0):
    k = np.asarray(keys, float); u = np.linspace(0, 1, len(k)); uu = np.linspace(0, 1, samples)
    ax = np.interp(uu, u, k[:, 0]); zz = np.interp(uu, u, k[:, 1]); ww = np.interp(uu, u, k[:, 2]) * width_scale
    for arr in (ax, zz, ww):
        arr[1:-1] = 0.25 * arr[:-2] + 0.5 * arr[1:-1] + 0.25 * arr[2:]
    xs = side * ax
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
            if abs(ys - ymid) > 0.005:
                ys = ymid
            prot = lift + 0.00085 * (1.0 - f * f) + 0.00035
            verts.append((x, ys - prot, z))
    faces = []
    for i in range(samples - 1):
        for j in range(across - 1):
            a = i * across + j; b = a + 1; c = a + across; d = c + 1
            faces.append((a, c, d, b) if side < 0 else (a, b, d, c))
    ob = H.make_mesh_object(name, verts, faces, col, smooth=True, mat=mat)
    H.add_subsurf(ob, 1)
    return ob

EYE_CX = 0.0295; EYE_CY = -0.1212; EYE_CZ = 1.4308; EYE_R = 0.0142
EYE_A = 0.0127; EYE_B = 0.00490     # aperture half-width / half-height (ellipse) -> 25.4 x 9.8 mm opening

def orbital_lids(co):
    """Post-subdivision eye sculpt: collapse the deep FaceFit socket pocket behind the lid rim to a thin shell
    just behind the eyeball front (smooth blend in y, so the lid rim and its curvature are untouched and no
    socket tube / dark hole is visible around the ball)."""
    out = co.copy(); x, y, z = out[:, 0], out[:, 1].copy(), out[:, 2]
    r, cy, cz, cx0 = EYE_R, EYE_CY, EYE_CZ, EYE_CX
    for s in (-1.0, 1.0):
        dx = x - s * cx0; dz = z - cz; rho2 = dx * dx + dz * dz; rho = np.sqrt(rho2)
        front = (y < -0.095) & (rho < r * 0.992)
        ys = cy - np.sqrt(np.maximum(r * r - rho2, 1e-10))
        t = smoothstep(-0.1262, -0.1182, y)        # 0 on lids / rim, 1 deep inside the pocket
        yt = ys + 0.0013                            # hidden just behind the ball front surface
        y = np.where(front, y * (1.0 - t) + yt * t, y)
    out[:, 1] = y
    return out

def eye_rims(side, xs):
    """Analytic upper/lower aperture rim z along x for an eye side (+1 = character's left)."""
    xa = np.abs(np.asarray(xs, float))
    t = np.clip(1.0 - ((xa - EYE_CX) / EYE_A) ** 2, 0.0, 1.0)
    h = EYE_B * np.sqrt(t)
    return EYE_CZ - h, EYE_CZ + h

def add_features(surf, surf_pre, col_eyes, col_brows, col_lash, mats):
    # ---- eyes (two procedural eyeballs + catchlights)
    for s, nm in ((-1, 'R'), (1, 'L')):
        make_eye(f'SUNGHOON_Eye_{nm}', (s * EYE_CX, EYE_CY, EYE_CZ), EYE_R, mats['eye'], col_eyes)
    # ---- eyebrows: thick, straight, low, inner ends lower, mild peak near outer third
    brow_R = [(0.0100, 1.4456, 0.0019), (0.0150, 1.4470, 0.0032), (0.0230, 1.4484, 0.0039), (0.0320, 1.4491, 0.0040), (0.0400, 1.4491, 0.0036), (0.0465, 1.4482, 0.0026), (0.0508, 1.4467, 0.0006)]
    brow_L = [(0.0100, 1.4455, 0.0018), (0.0150, 1.4469, 0.0028), (0.0230, 1.4481, 0.0034), (0.0320, 1.4487, 0.0035), (0.0400, 1.4489, 0.0033), (0.0465, 1.4481, 0.0024), (0.0508, 1.4467, 0.0006)]
    make_brow('SUNGHOON_Brow_R', brow_R, -1, surf, mats['brow'], col_brows)
    make_brow('SUNGHOON_Brow_L', brow_L, +1, surf, mats['brow'], col_brows)
    # ---- lash lines fitted to the actual eye aperture rims of the subdivided skin
    xs = np.linspace(EYE_CX - EYE_A * 0.90, EYE_CX + EYE_A * 0.93, 30)
    for s, nm in ((-1, 'R'), (1, 'L')):
        lo_i, hi_i = eye_rims(s, xs)
        # upper lash line: hugs the upper lid rim, thin inner -> fuller centre/outer -> small tapered wing
        wprof = np.interp(xs, [xs[0], xs[5], xs[14], xs[22], xs[-1]], [0.00018, 0.00062, 0.00102, 0.00098, 0.00026])
        keys_u = np.stack([xs, hi_i + 0.00018, wprof], axis=1)
        make_lash(f'SUNGHOON_LashUpper_{nm}', keys_u, s, surf, mats['lash'], col_lash, samples=48, across=5, lift=0.00030)
        # lower lash line: subtle, outer ~70% of the lower rim
        xs2 = np.linspace(EYE_CX - EYE_A * 0.05, EYE_CX + EYE_A * 0.93, 24)
        lo2i, hi2i = eye_rims(s, xs2)
        wprof2 = np.interp(xs2, [xs2[0], xs2[7], xs2[-1]], [0.00010, 0.00040, 0.00016])
        keys_l = np.stack([xs2, lo2i - 0.00012, wprof2], axis=1)
        make_lash(f'SUNGHOON_LashLower_{nm}', keys_l, s, surf, mats['lash'], col_lash, samples=34, across=5, lift=0.00022)
        print('APERTURE', nm, 'x %.4f..%.4f  z %.4f..%.4f  height %.2f mm width %.2f mm' % (xs[0], xs[-1], lo_i.min(), hi_i.max(), 1000 * (hi_i - lo_i).max(), 1000 * (xs[-1] - xs[0])))
    return surf

# --------------------------------------------------------------------------- mesh finishing
def apply_subsurf_apply(ob, levels=1):
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    m = ob.modifiers.new('Subdivision', 'SUBSURF'); m.levels = levels; m.render_levels = levels
    bpy.ops.object.modifier_apply(modifier=m.name)

def finish_bust(ob, zcut=1.2755):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, zcut), plane_no=(0, 0, -1), clear_inner=False, clear_outer=True, dist=1e-6)
    bm.edges.ensure_lookup_table()
    be = [e for e in bm.edges if e.is_boundary and all(v.co.z < zcut + 0.002 for v in e.verts)]
    if be:
        try: bmesh.ops.holes_fill(bm, edges=be, sides=0)
        except Exception as ex: print('holes_fill failed', ex)
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    for p in ob.data.polygons: p.use_smooth = True

def mesh_arrays(ob):
    me = ob.data
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
    faces = [tuple(p.vertices) for p in me.polygons]
    return co, faces

def brow_mat(name, dark='#100b09', lite='#3a2a20'):
    """Soft dark-brown hair-brow shader (threshold stays brown, not pure black, so brows read as thick natural brows)."""
    m = H._principled(name, lite, rough=0.80, spec=0.08)
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 260.0; n.inputs['Detail'].default_value = 3.0
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = H.col3(dark); ramp.color_ramp.elements[1].color = H.col3(lite)
    nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m

# --------------------------------------------------------------------------- build
def build(stage='stage3', do_hair=True):
    t0 = time.time()
    data = H.bake_mpfb_base(BASE_BLEND, z_min=1.265)
    co = data['coords']; faces = data['faces']; mp = data['mp2new']
    print('BASE verts', len(co), 'faces', len(faces), 'z %.4f..%.4f' % (co[:, 2].min(), co[:, 2].max()))
    co2 = deform_sunghoon(co, faces)
    disp = np.linalg.norm(co2 - co, axis=1)
    print('DEFORM max mm %.2f mean mm %.2f moved>0.5mm %d' % (disp.max() * 1000, disp.mean() * 1000, int((disp > 0.0005).sum())))
    H.clear_scene_keep_materials()
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)
    bpy.context.scene.unit_settings.system = 'METRIC'
    col_head = H.get_collection('SUNGHOON_v5_Head')
    col_eyes = H.get_collection('SUNGHOON_v5_Eyes')
    col_brows = H.get_collection('SUNGHOON_v5_Brows')
    col_lash = H.get_collection('SUNGHOON_v5_Lashes')
    col_hair = H.get_collection('SUNGHOON_v5_Hair')
    col_crown = H.get_collection('SUNGHOON_v5_Crown')
    mats = dict(
        skin=H.skin_material('Sunghoon_Skin_v5', base='#c9977c', rough=0.47, sss=0.10, variation=0.07,
            lip=dict(color='#a65f58', line='#63302c', line_z=1.3686, cz=1.3670, rx=0.0230, rz=0.0106, corner_lift=0.0016, line_thickness=0.00080),
            blush=dict(color='#c97e70', cx=0.047, cz=1.402, rx=0.021, rz=0.014, strength=0.14)),
        eye=H.eye_material('Sunghoon_Eye_v5', iris_outer='#0e0705', iris_mid='#2a1911', iris_inner='#4e3322', iris_angle_deg=30.2, pupil_deg=9.0, sclera='#e2d9cf', blood='#cc9c90'),
        brow=brow_mat('Sunghoon_Brow_v5', '#100b09', '#3a2a20'),
        lash=brow_mat('Sunghoon_Lash_v5', '#0b0807', '#241813'),
        hair=H.hair_material('Sunghoon_Hair_v5', base='#100b09', highlight='#2c1f19', rough=0.50),
    )
    skin = H.make_mesh_object('SUNGHOON_Head_Sculpt', co2, faces, col_head, smooth=True, mat=mats['skin'])
    apply_subsurf_apply(skin, 1)
    finish_bust(skin, zcut=1.2755)
    sco_pre, sfaces = mesh_arrays(skin)
    sco = orbital_lids(sco_pre)
    skin.data.vertices.foreach_set('co', sco.astype(np.float32).ravel()); skin.data.update()
    print('SKIN subdivided verts', len(sco), 'faces', len(sfaces), 'z %.4f..%.4f  y %.4f..%.4f' % (sco[:, 2].min(), sco[:, 2].max(), sco[:, 1].min(), sco[:, 1].max()))
    print('EYES ball r=%.4f center=(+-%.4f, %.4f, %.4f) apex_y=%.4f' % (EYE_R, EYE_CX, EYE_CY, EYE_CZ, EYE_CY - EYE_R))
    surf = None
    if stage in ('stage2', 'stage3', 'full'):
        surf = H.FrontSurface(sco, sfaces)
        surf_pre = H.FrontSurface(sco_pre, sfaces)
        add_features(surf, surf_pre, col_eyes, col_brows, col_lash, mats)
    hair_objs = []
    if stage in ('stage3', 'full') and do_hair:
        import sunghoon_hair
        hair_objs = sunghoon_hair.build_hair(sco, sfaces, col_hair, mats['hair'], col_crown)
        print('HAIR/CROWN objects', len(hair_objs))
    meta = dict(character='sunghoon', stage=stage, base_blend=BASE_BLEND, base_verts=len(co), base_faces=len(faces),
                skin_verts=len(sco), deform_max_mm=float(disp.max() * 1000), deform_mean_mm=float(disp.mean() * 1000),
                moved_gt_05mm=int((disp > 0.0005).sum()), hair_objects=len(hair_objs),
                text='Reference-driven sculpt over FaceFit/MPFB base; eyes/brows/lashes are separate mesh geometry; hair is lofted lock geometry. No projected textures.')
    out_blend = os.path.join(RECON, f'sunghoon_{stage}.blend')
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    json.dump(meta, open(os.path.join(RECON, f'sunghoon_{stage}_meta.json'), 'w'), indent=1)
    if stage in ('stage3', 'full'):
        final = os.path.join(RECON, 'sunghoon_head_v5.blend')
        bpy.ops.wm.save_as_mainfile(filepath=final)
        meta['stage'] = 'final'; json.dump(meta, open(os.path.join(RECON, 'sunghoon_head_v5_meta.json'), 'w'), indent=1)
        print('SAVED', final)
    print('SAVED', out_blend, 'time %.1fs' % (time.time() - t0))
    return out_blend

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    mode = argv[0] if argv else 'full'
    if mode == 'full':
        for st in ('stage1', 'stage2', 'stage3'):
            build(st)
    else:
        build(mode)
