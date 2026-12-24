"""V7 scene preparation (AUTOMATED SETUP ONLY - no sculpting here).

Builds work/jay_v7_work.blend from the v6 landmark-fitted MPFB base head volume:
  * copies the landmark-fitted stage0 base head mesh (4,412 verts / 4,384 quads) and
    applies ONE Catmull-Clark level-2 subdivision to a uniform quad sculpting surface
    (70,144 quads),
  * creates 4 calibrated orthographic cameras from v6 cameras_jay.json,
  * loads the four ORIGINAL Jay references as image empties aligned to those cameras
    and as camera background images (for viewport overlay while sculpting),
  * stores scene resolution = front reference (825x780).

No vertex displacement, no reference generation.  All sculpting is done afterwards
through real GUI input (see gui_ctl_v7.py / sculpt_session.py).
"""
import bpy, json, math, sys
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
JAY = HERE.parent                       # reconstruction/v7/jay
ROOT = JAY.parents[2]                   # public-repo
SRC = ROOT / 'reconstruction/v6/jay/stages/jay_v6_stage0_base.blend'
CAMJSON = ROOT / 'reconstruction/v6/camera_calibration/cameras_jay.json'
WORK = JAY / 'work'; WORK.mkdir(exist_ok=True)
D2R = math.pi / 180.0

def rotmat(yaw, pitch, roll):
    th, ph, rh = yaw * D2R, pitch * D2R, roll * D2R
    r = np.array([math.cos(th), -math.sin(th), 0.0]); up = np.array([0.0, 0.0, 1.0]); d = np.array([math.sin(th), math.cos(th), 0.0])
    Rb = np.stack([r, -up, d], axis=0)
    Rp = np.array([[1, 0, 0], [0, math.cos(ph), math.sin(ph)], [0, -math.sin(ph), math.cos(ph)]])
    Rr = np.array([[math.cos(rh), -math.sin(rh), 0], [math.sin(rh), math.cos(rh), 0], [0, 0, 1]])
    return Rr @ Rp @ Rb

def cam_pose(sel, W, H, cams):
    R = rotmat(sel['yaw'], sel['pitch'], sel['roll']); r, down, fwd = R[0], R[1], R[2]
    s = sel['scale']; cx, cy = sel['cx'], sel['cy']
    T = np.array(sel.get('target', cams['target']), float)
    Tp = T - ((cx - W / 2.0) / s) * r - ((cy - H / 2.0) / s) * down
    loc = Tp - fwd * 3.0
    M = np.stack([r, -down, -fwd], axis=1)
    return loc, M, W / s

cams = json.load(open(CAMJSON))

# ---- base mesh -------------------------------------------------------------
bpy.ops.wm.open_mainfile(filepath=str(SRC))
mesh_obj = [o for o in bpy.data.objects if o.type == 'MESH'][0]
me = mesh_obj.data
# freeze transforms
mw = mesh_obj.matrix_world.copy()
for v in me.vertices: v.co = mw @ v.co
mesh_obj.matrix_world = Matrix.Identity(4)
# strip modifiers/parents
mesh_obj.modifiers.clear(); mesh_obj.parent = None
for o in list(bpy.data.objects):
    if o is not mesh_obj: bpy.data.objects.remove(o, do_unlink=True)
# make the guide volume exactly mirror-symmetric in X (landmark fit left small L/R differences
# that would silently break Sculpt Mode X symmetry). Symmetrize keeps the +X half and mirrors it.
bpy.context.view_layer.objects.active = mesh_obj; mesh_obj.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.symmetrize(direction='POSITIVE_X'); bpy.ops.object.mode_set(mode='OBJECT')
# uniform sculpting density: one Catmull-Clark level-2 subdivision of the 4,384-quad base
# (voxel remesh was tested first and rejected: the stage0 base produced coincident surfaces)
bpy.context.view_layer.objects.active = mesh_obj; mesh_obj.select_set(True)
sub = mesh_obj.modifiers.new('V7_Densify', 'SUBSURF'); sub.subdivision_type = 'CATMULL_CLARK'; sub.levels = 2; sub.render_levels = 2
bpy.ops.object.modifier_apply(modifier=sub.name)
for p in mesh_obj.data.polygons: p.use_smooth = True
mesh_obj.name = 'JAY_Blockout'; mesh_obj.data.name = 'JAY_Blockout_subd2'
print('BASE_MESH', len(mesh_obj.data.vertices), 'verts', len(mesh_obj.data.polygons), 'polys', 'quads', sum(1 for p in mesh_obj.data.polygons if len(p.vertices)==4))

# ---- clean scene / collections --------------------------------------------
sc = bpy.context.scene
sc.name = 'V7_Jay_Sculpt'
sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 1.0
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
col_sculpt = bpy.data.collections.new('JAY_V7_Sculpt'); sc.collection.children.link(col_sculpt)
col_cams = bpy.data.collections.new('V7_CalibratedCams'); sc.collection.children.link(col_cams)
col_refs = bpy.data.collections.new('V7_References_ImageEmpties'); sc.collection.children.link(col_refs)
for c in list(mesh_obj.users_collection): c.objects.unlink(mesh_obj)
col_sculpt.objects.link(mesh_obj)

# clay material
mat = bpy.data.materials.get('V7_Clay') or bpy.data.materials.new('V7_Clay')
mat.use_nodes = True
bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
bsdf.inputs['Base Color'].default_value = (0.72, 0.64, 0.56, 1.0)
bsdf.inputs['Roughness'].default_value = 0.62
mat.diffuse_color = (0.72, 0.64, 0.56, 1.0)
mesh_obj.data.materials.clear(); mesh_obj.data.materials.append(mat)

# world (dark neutral so camera background framing is unambiguous)
w = bpy.data.worlds.new('V7_World'); sc.world = w; w.color = (0.05, 0.05, 0.055)

# ---- cameras, reference empties, camera backgrounds ------------------------
view_order = ['front', 'threequarter', 'side', 'back']
first = None
for view in view_order:
    cv = cams['views'][view]; sel = cv['selected']; W, H = cv['width'], cv['height']
    loc, M, ortho_w = cam_pose(sel, W, H, cams)
    cd = bpy.data.cameras.new('CAM_jay_' + view); cd.type = 'ORTHO'; cd.sensor_fit = 'HORIZONTAL'
    cd.ortho_scale = ortho_w; cd.clip_start = 0.05; cd.clip_end = 50.0; cd.display_size = 0.08
    co = bpy.data.objects.new('CAM_jay_' + view, cd); col_cams.objects.link(co)
    co.location = Vector(loc.tolist())
    R3 = Matrix(M.tolist())                      # columns: camera local X, Y, Z axes in world space
    co.rotation_euler = R3.to_euler()
    ref_path = ROOT / cv['image']
    img = bpy.data.images.load(str(ref_path), check_existing=True)
    # camera background overlay for viewport sculpting (drawn behind geometry in camera view)
    cd.show_background_images = True
    bg = cd.background_images.new(); bg.image = img; bg.alpha = 0.55
    bg.display_depth = 'BACK'; bg.frame_method = 'FIT'
    try: bg.show_background_image = True
    except Exception: pass
    # aligned reference image empty placed behind the head along the camera axis
    e = bpy.data.objects.new('REF_jay_' + view, None); col_refs.objects.link(e)
    e.empty_display_type = 'IMAGE'; e.data = img; e.empty_display_size = ortho_w
    e.empty_image_depth = 'DEFAULT'; e.empty_image_side = 'DOUBLE_SIDED'; e.color = (1, 1, 1, 1.0); e.show_in_front = False
    e.location = Vector(loc.tolist()) + (R3 @ Vector((0, 0, -3.60)))  # 3.60 m from camera along its view axis = 0.60 m BEHIND the target plane
    e.hide_set(False)
    e.rotation_euler = R3.to_euler()
    e['reference_role'] = 'image empty aligned to calibrated camera ' + view
    e['calibrated_ortho_width_m'] = ortho_w; e['ref_px'] = [W, H]
    e.hide_render = True
    e.hide_select = True
    if first is None: first = (co, W, H, view)

col_refs.hide_render = True; col_refs.hide_viewport = False
for e in col_refs.objects: e.hide_set(e.name != 'REF_jay_front')
sc.camera, W0, H0, v0 = first
sc.render.resolution_x = W0; sc.render.resolution_y = H0; sc.render.resolution_percentage = 100
# store camera metadata for tooling
txt = bpy.data.texts.new('V7_SETUP_NOTES')
txt.write('V7 Jay reference-guided organic blockout. Base: v6 stage0 landmark base head, symmetrized in X, Catmull-Clark level 2 subdivided (automated setup, no sculpt displacement).\n')
txt.write('References are the original references/views/jay/*.png loaded as camera background overlays and aligned image empties in V7_References_ImageEmpties.\n')
txt.write('Calibrated cameras copied from reconstruction/v6/camera_calibration/cameras_jay.json (orthographic, k=0).\n')
txt.write('Sculpting is performed ONLY through real GUI input (gui_ctl_v7.py); see logs/ and screens/.\n')

bpy.ops.wm.save_as_mainfile(filepath=str(WORK / 'jay_v7_work.blend'))
print('SAVED', WORK / 'jay_v7_work.blend')
