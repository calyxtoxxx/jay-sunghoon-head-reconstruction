"""Apply the localized, visibility-aware face fit to the existing Flow head.
- keeps the original material slot and material datablock for every non-selected polygon
- duplicates the original UVs to UVMap_SourceOriginal, keeps UVMap active, adds one projection UV layer per camera
- appends three new material slots (front / left / right) that mix the warped reference over the original
  atlas skin with the reference mask alpha (feathered), using camera-projected UVs for the face image
- assigns local material slots + UVs ONLY to the visibility-selected polygons
Run: blender -b --factory-startup -P scripts/face_fit_v3/apply_face_fit.py [-- config.json]
Outputs: Sunghoon_FACE_FIT_V3_WORK.blend (project root + work dir)
"""
import bpy, sys, os, json, shutil
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

def find_root():
    env = os.environ.get('FACE_FIT_ROOT')
    if env and os.path.isdir(env): return env
    here = os.path.dirname(os.path.abspath(__file__))
    for up in ('..', os.path.join('..', '..')):
        cand = os.path.abspath(os.path.join(here, up))
        if os.path.exists(os.path.join(cand, 'Sunghoon_HANDS_ON_FINAL.blend')): return cand
    raise RuntimeError('cannot locate project root; set FACE_FIT_ROOT')

ROOT = find_root(); HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
CFG_PATH = argv[0] if argv else os.path.join(HERE, 'config.json')
CFG = json.load(open(CFG_PATH, encoding='utf-8'))
WORK = os.path.join(ROOT, CFG['work_dir']); os.makedirs(WORK, exist_ok=True)

src = os.path.join(ROOT, CFG['source_blend'])
bpy.ops.wm.open_mainfile(filepath=src)
scene = bpy.context.scene
head = bpy.data.objects[CFG['objects']['head']]; me = head.data
UVN = CFG['uv_layers']; MN = CFG['material_names']

def make_cam(name, loc, target, ortho_scale, res_x, res_y):
    cam = bpy.data.objects.get(name)
    if cam is None:
        cd = bpy.data.cameras.new(name); cd.type = 'ORTHO'; cd.ortho_scale = ortho_scale; cd.clip_start = 0.01; cd.clip_end = 50.0
        cam = bpy.data.objects.new(name, cd); scene.collection.objects.link(cam)
    cam.location = Vector(loc); cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam['res_x'] = int(res_x); cam['res_y'] = int(res_y)
    return cam
FC = CFG['front_camera']
cams = {'front': make_cam(FC['name'], FC['location'], FC['target'], FC['ortho_scale'], FC['res_x'], FC['res_y'])}
for side in ('left', 'right'):
    c = CFG['side_cameras'][side]; s = c['px_per_m']
    y_c = (int(c['res_x'])/2.0 - c['px_anchor'])/(c['px_dir']*s) + c['world_anchor_y']
    z_c = c['world_anchor_z'] - (int(c['res_y'])/2.0 - c['py_anchor'])/s
    cams[side] = make_cam(c['name'], (c['location_x'], y_c, z_c), (c['x_target'], y_c, z_c), int(c['res_y'])/s, c['res_x'], c['res_y'])
bpy.context.view_layer.update()   # camera matrix_world must be evaluated before world_to_camera_view

# ---- selection ----
sel = {k: np.load(os.path.join(WORK, f'{k}_polygons.npy')).astype(np.int32) for k in ('front', 'left', 'right')}
sel_sets = {k: set(int(i) for i in v) for k, v in sel.items()}
assert not (sel_sets['front'] & sel_sets['left']) and not (sel_sets['front'] & sel_sets['right']) and not (sel_sets['left'] & sel_sets['right']), 'selection sets must be disjoint'
print('COUNTS', {k: len(v) for k, v in sel.items()})

# ---- UV layers: preserve original under a new name; keep original active for the original material ----
orig_uv = me.uv_layers[UVN['original']]
if me.uv_layers.get(UVN['original_preserved']) is None:
    dup = me.uv_layers.new(name=UVN['original_preserved'], do_init=False)
    # copy original UV data into the preserved layer
    n = len(me.loops)*2
    buf = np.empty(n, dtype=np.float32); orig_uv.data.foreach_get('uv', buf); dup.data.foreach_set('uv', buf)
for key in ('front', 'left', 'right'):
    nm = UVN[key]
    if me.uv_layers.get(nm) is None: me.uv_layers.new(name=nm)
me.uv_layers.active = orig_uv
orig_uv.active_render = True
print('UV_LAYERS', [u.name for u in me.uv_layers])

# ---- materials: copies of the original material so original roughness/metal maps stay intact ----
orig_mat = bpy.data.materials[CFG['source_material']]
try:
    TONE_GAIN = np.array(json.load(open(os.path.join(WORK, 'face_tone_gain.json'), encoding='utf-8'))['linear_gain'], dtype=np.float32)
except Exception:
    TONE_GAIN = np.ones(3, dtype=np.float32)
print('TONE_GAIN_APPLIED', [round(float(x), 4) for x in TONE_GAIN])
def make_face_material(name, img_path, uv_name, img_name, mask_path, mask_name):
    mat = orig_mat.copy(); mat.name = name; mat.use_fake_user = True
    nt = mat.node_tree; bsdf = nt.nodes.get('Principled BSDF'); atlas_tex = nt.nodes.get('Image Texture')
    # make the original atlas sampling explicit on the original UV map
    if atlas_tex is not None:
        for l in list(atlas_tex.inputs['Vector'].links): nt.links.remove(l)
        uvo = nt.nodes.new('ShaderNodeUVMap'); uvo.uv_map = UVN['original']; uvo.name = 'UV_ORIGINAL'; uvo.label = 'UV_ORIGINAL'
        nt.links.new(uvo.outputs['UV'], atlas_tex.inputs['Vector'])
        # the roughness/metal map must also keep its original coordinates
        rough = nt.nodes.get('Image Texture.001')
        if rough is not None:
            for l in list(rough.inputs['Vector'].links): nt.links.remove(l)
            uvr = nt.nodes.new('ShaderNodeUVMap'); uvr.uv_map = UVN['original']; uvr.name = 'UV_ORIGINAL_ROUGH'; uvr.label = 'UV_ORIGINAL_ROUGH'
            nt.links.new(uvr.outputs['UV'], rough.inputs['Vector'])
    for l in list(bsdf.inputs['Base Color'].links): nt.links.remove(l)
    img = bpy.data.images.load(img_path, check_existing=False); img.name = img_name; img.colorspace_settings.name = 'sRGB'
    face = nt.nodes.new('ShaderNodeTexImage'); face.name = 'FACE_REFERENCE'; face.label = 'FACE_REFERENCE (' + uv_name + ')'; face.image = img
    face.extension = 'CLIP'; face.interpolation = 'Linear'
    mimg = bpy.data.images.load(mask_path, check_existing=False); mimg.name = mask_name; mimg.colorspace_settings.name = 'Non-Color'
    fmask = nt.nodes.new('ShaderNodeTexImage'); fmask.name = 'FACE_REFERENCE_MASK'; fmask.label = 'FACE_REFERENCE_MASK (' + uv_name + ')'; fmask.image = mimg
    fmask.extension = 'CLIP'; fmask.interpolation = 'Linear'
    uvf = nt.nodes.new('ShaderNodeUVMap'); uvf.uv_map = uv_name; uvf.name = 'UV_FACE_PROJECTION'; uvf.label = 'UV_FACE_PROJECTION'
    nt.links.new(uvf.outputs['UV'], face.inputs['Vector']); nt.links.new(uvf.outputs['UV'], fmask.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMixRGB'); mix.blend_type = 'MIX'; mix.name = 'FACE_REFERENCE_OVER_ORIGINAL_SKIN'; mix.label = 'FACE_REFERENCE_OVER_ORIGINAL_SKIN'
    mix.inputs[0].default_value = 0.0
    if atlas_tex is not None: nt.links.new(atlas_tex.outputs['Color'], mix.inputs[1])
    tone = nt.nodes.new('ShaderNodeMixRGB'); tone.blend_type = 'MULTIPLY'; tone.name = 'FACE_REFERENCE_TONE_MATCH_ORIGINAL_SKIN'; tone.label = 'TONE_MATCH_TO_ORIGINAL_SKIN'
    tone.inputs[0].default_value = 1.0
    nt.links.new(face.outputs['Color'], tone.inputs[1]); tone.inputs[2].default_value = (float(TONE_GAIN[0]), float(TONE_GAIN[1]), float(TONE_GAIN[2]), 1.0)
    nt.links.new(tone.outputs[0], mix.inputs[2])
    nt.links.new(fmask.outputs['Color'], mix.inputs[0])   # separate feathered face mask (no alpha premultiplication)
    nt.links.new(mix.outputs[0], bsdf.inputs['Base Color'])
    return mat
img_paths = {'front': os.path.join(WORK, 'face_reference_warped_rgb.png'), 'left': os.path.join(WORK, 'side_reference_left_rgb.png'), 'right': os.path.join(WORK, 'side_reference_right_rgb.png')}
mask_paths = {'front': os.path.join(WORK, 'face_mask_warped.png'), 'left': os.path.join(WORK, 'side_reference_left_mask.png'), 'right': os.path.join(WORK, 'side_reference_right_mask.png')}
img_names = {'front': 'FACE_FIT_V3_REFERENCE_FRONT', 'left': 'FACE_FIT_V3_REFERENCE_LEFT', 'right': 'FACE_FIT_V3_REFERENCE_RIGHT'}
mask_names = {'front': 'FACE_FIT_V3_MASK_FRONT', 'left': 'FACE_FIT_V3_MASK_LEFT', 'right': 'FACE_FIT_V3_MASK_RIGHT'}
slot = {}
for key in ('front', 'left', 'right'):
    mat = make_face_material(MN[key], img_paths[key], UVN[key], img_names[key], mask_paths[key], mask_names[key])
    head.data.materials.append(mat); slot[key] = len(head.data.materials)-1
print('MATERIAL_SLOTS', [(i, s.material.name if s.material else None) for i, s in enumerate(head.material_slots)])

# ---- camera-space UVs for selected polygon loops, via world_to_camera_view ----
nv = len(me.vertices)
co = np.empty(nv*3, dtype=np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
M = np.array(head.matrix_world, dtype=np.float64)
world_co = co @ M[:3, :3].T + M[:3, 3]
poly_loops = [p.loop_indices[:] for p in me.polygons]
loop_vertex = np.empty(len(me.loops), dtype=np.int32); me.loops.foreach_get('vertex_index', loop_vertex)
for key in ('front', 'left', 'right'):
    cam = cams[key]; c = CFG['side_cameras'][key] if key != 'front' else CFG['front_camera']
    scene.render.resolution_x = int(c['res_x']); scene.render.resolution_y = int(c['res_y']); scene.render.resolution_percentage = 100
    scene.camera = cam
    bpy.context.view_layer.update()
    layer = me.uv_layers[UVN[key]]
    idxs = sel[key]
    # sanity: expected front projection of the face centre must be near the image centre
    if key == 'front':
        _t = world_to_camera_view(scene, cam, Vector((FC['target'][0], -0.09, FC['target'][2])))
        print('FRONT_W2CV_SANITY', round(_t.x, 4), round(_t.y, 4), 'expected ~0.489,0.5')
    for pidx in idxs:
        loops = poly_loops[int(pidx)]
        for li in loops:
            w = Vector(world_co[loop_vertex[li]])
            uv = world_to_camera_view(scene, cam, w)
            layer.data[li].uv = (uv.x, uv.y)
    print('UV_ASSIGNED', key, len(idxs))
# restore front camera / resolution
scene.render.resolution_x = int(FC['res_x']); scene.render.resolution_y = int(FC['res_y']); scene.camera = cams['front']
me.uv_layers.active = orig_uv; orig_uv.active_render = True

# ---- local material slot assignment only on selected polygons + inspectable face attribute ----
mi = np.zeros(len(me.polygons), dtype=np.int32); me.polygons.foreach_get('material_index', mi)
reg = np.zeros(len(me.polygons), dtype=np.int32)
for key in ('front', 'left', 'right'):
    mi[sel[key]] = slot[key]; reg[sel[key]] = {'front': 1, 'left': 2, 'right': 3}[key]
me.polygons.foreach_set('material_index', mi)
attr = me.attributes.get('fit_region') or me.attributes.new('fit_region', 'INT', 'FACE')
attr.data.foreach_set('value', reg)
me.update()
# counts
cnt = {int(k): int((mi == k).sum()) for k in sorted(set(mi.tolist()))}
print('POLYS_BY_SLOT', cnt)

# ---- pack, save work blend (work dir + root copy) ----
for im in list(bpy.data.images):
    if im.name in list(img_names.values()) + list(mask_names.values()):
        try: im.pack()
        except Exception as e: print('PACK_WARN', im.name, e)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'Sunghoon_FACE_FIT_V3_WORK.blend'))
root_copy = os.path.join(ROOT, CFG['outputs']['work_blend_root_copy'])
shutil.copyfile(os.path.join(WORK, 'Sunghoon_FACE_FIT_V3_WORK.blend'), root_copy)
print('APPLY_DONE', root_copy, 'slots', cnt, 'uvs', [u.name for u in me.uv_layers])
