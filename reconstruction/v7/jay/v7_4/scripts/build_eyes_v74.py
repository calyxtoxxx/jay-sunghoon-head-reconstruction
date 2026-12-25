"""build_eyes_v74.py - constructed eye assemblies (real geometry, separate editable meshes per component).
Per eye (L=+X, R=-X), built in local coords (gaze axis -Y) then rotated into the orbit:
  * Sclera     : sphere R=12.5 mm with an anterior limbal opening (radius 5.6 mm)                 -> 'V74_Sclera'
  * Cornea     : separate spherical-cap dome R=8.2 mm, apex 1.1 mm proud of the sclera sphere   -> 'V74_Cornea' (clear pale clay, alpha)
  * Iris       : spherical-cap disc R_curv=20 mm, radius 5.7 mm, apex 1.65 mm behind the cornea -> 'V74_Iris'
  * Pupil      : small spherical cap radius 2.0 mm, 0.07 mm in front of the iris                -> 'V74_Pupil'
Placement: centres (+/-0.0330, -0.1175, 1.4344); gaze converged 6 deg nasally and pitched 1.5 deg down; no iris texture / no lashes.
Materials only distinguish the components (allowed); all geometry is real mesh."""
import bpy, bmesh, math, json, numpy as np
from pathlib import Path
from mathutils import Vector, Matrix, Euler
HERE = Path(__file__).resolve().parent; V74 = HERE.parent
def find_root(p):
    p = Path(p).resolve()
    for q in [p] + list(p.parents):
        if (q / 'references' / 'views' / 'jay').exists(): return q
ROOT = find_root(HERE); WORK = V74 / 'work/jay_v7_4_work.blend'
bpy.ops.wm.open_mainfile(filepath=str(WORK))
sc = bpy.context.scene
col = bpy.data.collections.get('JAY_v74_Eyes') or bpy.data.collections.new('JAY_v74_Eyes')
if col.name not in [c.name for c in sc.collection.children]: sc.collection.children.link(col)
def mat(name, rgba, rough=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = rgba; m.use_nodes = True
    try:
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = rgba; b.inputs['Roughness'].default_value = rough
    except Exception: pass
    return m
M_SCLERA = mat('V74_Sclera', (0.86, 0.85, 0.82, 1.0), 0.35)
M_CORNEA = mat('V74_Cornea', (0.80, 0.85, 0.90, 0.22), 0.05)
M_IRIS = mat('V74_Iris', (0.20, 0.125, 0.08, 1.0), 0.55)
M_PUPIL = mat('V74_Pupil', (0.012, 0.012, 0.015, 1.0), 0.4)
R = 0.0125
def grid_mesh(name, verts, quads, tris, material, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], quads + tris); me.update()
    for p in me.polygons: p.use_smooth = smooth
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me); col.objects.link(ob); return ob
def make_sclera(name):
    nphi = 72; open_rho = 0.0056; th_open = math.asin(open_rho / R); nlat = 30
    thetas = [th_open + (math.pi - th_open) * (k / nlat) ** 1.0 for k in range(nlat + 1)]
    verts = [(0.0, -R, 0.0)]   # front pole is NOT included (open); start from ring 0
    verts = []
    for th in thetas:
        for ip in range(nphi):
            ph = 2 * math.pi * ip / nphi
            verts.append((R * math.sin(th) * math.cos(ph), -R * math.cos(th), R * math.sin(th) * math.sin(ph)))
    # last ring th=pi degenerates to pole: collapse to single back pole vertex
    quads = []; tris = []
    def vid(k, ip): return k * nphi + (ip % nphi)
    for k in range(nlat - 1):
        for ip in range(nphi):
            quads.append((vid(k, ip), vid(k + 1, ip), vid(k + 1, ip + 1), vid(k, ip + 1)))
    # back cap: ring nlat-1 -> pole
    pole = len(verts); verts.append((0.0, R, 0.0)); kb = nlat - 1
    for ip in range(nphi):
        tris.append((vid(kb, ip), pole, vid(kb, ip + 1)))
    return grid_mesh(name, verts, quads, tris, M_SCLERA)
def make_cornea(name):
    Rc = 0.0082; apex = -0.01360; yc = apex + Rc; nphi = 64; rmax = 0.00625; nr = 10
    verts = [(0.0, apex, 0.0)]; rings = []
    for k in range(1, nr + 1):
        rho = rmax * (k / nr) ** 0.9; y = yc - math.sqrt(max(Rc * Rc - rho * rho, 0.0))
        for ip in range(nphi):
            ph = 2 * math.pi * ip / nphi; verts.append((rho * math.cos(ph), y, rho * math.sin(ph)))
    quads = []; tris = []
    for ip in range(nphi):
        tris.append((0, 1 + (ip + 1) % nphi, 1 + ip))
    for k in range(nr - 1):
        for ip in range(nphi):
            a = 1 + k * nphi + ip; b = 1 + k * nphi + (ip + 1) % nphi; c = 1 + (k + 1) * nphi + (ip + 1) % nphi; d = 1 + (k + 1) * nphi + ip
            quads.append((a, b, c, d))
    return grid_mesh(name, verts, quads, tris, M_CORNEA)
def make_iris(name):
    Ri = 0.020; apex = -0.01195; yc = apex + Ri; nphi = 64; rmax = 0.0057; nr = 10
    verts = [(0.0, apex, 0.0)]
    for k in range(1, nr + 1):
        rho = rmax * (k / nr); y = yc - math.sqrt(max(Ri * Ri - rho * rho, 0.0))
        for ip in range(nphi):
            ph = 2 * math.pi * ip / nphi; verts.append((rho * math.cos(ph), y, rho * math.sin(ph)))
    quads = []; tris = []
    for ip in range(nphi): tris.append((0, 1 + (ip + 1) % nphi, 1 + ip))
    for k in range(nr - 1):
        for ip in range(nphi):
            a = 1 + k * nphi + ip; b = 1 + k * nphi + (ip + 1) % nphi; c = 1 + (k + 1) * nphi + (ip + 1) % nphi; d = 1 + (k + 1) * nphi + ip
            quads.append((a, b, c, d))
    return grid_mesh(name, verts, quads, tris, M_IRIS)
def make_pupil(name):
    Rp = 0.030; apex = -0.01203; yc = apex + Rp; nphi = 48; rmax = 0.0020; nr = 6
    verts = [(0.0, apex, 0.0)]
    for k in range(1, nr + 1):
        rho = rmax * (k / nr); y = yc - math.sqrt(max(Rp * Rp - rho * rho, 0.0))
        for ip in range(nphi):
            ph = 2 * math.pi * ip / nphi; verts.append((rho * math.cos(ph), y, rho * math.sin(ph)))
    quads = []; tris = []
    for ip in range(nphi): tris.append((0, 1 + (ip + 1) % nphi, 1 + ip))
    for k in range(nr - 1):
        for ip in range(nphi):
            a = 1 + k * nphi + ip; b = 1 + k * nphi + (ip + 1) % nphi; c = 1 + (k + 1) * nphi + (ip + 1) % nphi; d = 1 + (k + 1) * nphi + ip
            quads.append((a, b, c, d))
    return grid_mesh(name, verts, quads, tris, M_PUPIL)
C = {'L': (0.0330, -0.1175, 1.4344), 'R': (-0.0330, -0.1175, 1.4344)}
info = {}
for side, sgn in (('L', 1.0), ('R', -1.0)):
    rx = math.radians(1.5); rz = math.radians(-6.0 if side == 'L' else 6.0)
    rot = Euler((rx, 0.0, rz), 'XYZ').to_matrix()
    c = Vector(C[side])
    for comp, maker in (('Sclera', make_sclera), ('Cornea', make_cornea), ('Iris', make_iris), ('Pupil', make_pupil)):
        nm = 'JAY_v74_%s_%s' % (comp, side); ob = maker(nm)
        # rotate local verts around origin and translate to the eye centre (mesh stays in world coords, object at origin)
        for v in ob.data.vertices: v.co = rot @ v.co + c
        ob.data.update()
        ob['eye_component'] = comp; ob['anatomy'] = 'v7.4 constructed eye: %s (%s eye), gaze yaw %+.1f deg nasal, pitch +1.5 deg down' % (comp, side, 6.0)
        if comp == 'Cornea': ob.hide_render = False   # transparent clay alpha; see report
    info[side] = {'centre': list(C[side]), 'gaze_yaw_deg_nasal': 6.0, 'gaze_pitch_deg_down': 1.5}
# hide old-style single-material placeholder? none
json.dump({'eyes': info, 'geometry': {'sclera_R': R, 'limbal_opening_radius': 0.0056, 'cornea_R': 0.0082, 'cornea_apex_y': -0.01360, 'iris_Rcurv': 0.020, 'iris_radius': 0.0057, 'iris_apex_y': -0.01195, 'pupil_radius': 0.0020, 'pupil_apex_y': -0.01203}}, open(V74 / 'logs/eye_parameters.json', 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=str(WORK)); print('SAVED_EYES', WORK)
