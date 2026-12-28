"""Bake the accepted visibility-aware face fit into one packed image + proper UV layout for the affected
polygons, replace the three projection material slots with one baked material and save the final master.
Run: blender -b --factory-startup -P scripts/face_fit_v3/bake_face_fit.py [-- config.json]
Input:  work_fix/face_fit_v3/Sunghoon_FACE_FIT_V3_WORK.blend
Output: work_fix/face_fit_v3/Sunghoon_FACE_FIT_V3_FINAL.blend (+ root copy)
"""
import bpy, bmesh, sys, os, json, time, numpy as np
from mathutils import Vector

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
CFG = json.load(open(argv[0] if argv else os.path.join(HERE, 'config.json'), encoding='utf-8'))
WORK = os.path.join(ROOT, CFG['work_dir'])
UVN = CFG['uv_layers']; MN = CFG['material_names']
work_blend = os.path.join(WORK, 'Sunghoon_FACE_FIT_V3_WORK.blend')
bpy.ops.wm.open_mainfile(filepath=work_blend)
scene = bpy.context.scene
head = bpy.data.objects[CFG['objects']['head']]; me = head.data
reg = me.attributes['fit_region']; rr = np.empty(len(me.polygons), np.int32); reg.data.foreach_get('value', rr)
sel_polys = np.where(rr > 0)[0].astype(np.int32)
print('BAKE_POLYS', len(sel_polys))

# ---------------- temp object with only the affected polygons, all UV layers copied ----------------
starts = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', starts)
totals = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', totals)
lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv)
co = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
used_verts = np.unique(lv[np.concatenate([np.arange(starts[i], starts[i]+totals[i]) for i in sel_polys])])
vmap = -np.ones(len(me.vertices), np.int64); vmap[used_verts] = np.arange(len(used_verts))
new_faces = [[int(vmap[lv[starts[i]+k]]) for k in range(totals[i])] for i in sel_polys]
tmp_me = bpy.data.meshes.new('_BAKE_TMP_MESH'); tmp_me.from_pydata([tuple(v) for v in co[used_verts]], [], new_faces); tmp_me.update()
tmp = bpy.data.objects.new('_BAKE_TMP', tmp_me); scene.collection.objects.link(tmp)
for mat in [s.material for s in head.material_slots]:
    tmp_me.materials.append(mat)
tmp_me.polygons.foreach_set('material_index', mi[sel_polys].astype(np.int32)); tmp_me.update()
# copy all head UV layers to the temp mesh
for src_layer in me.uv_layers:
    dst = tmp_me.uv_layers.new(name=src_layer.name)
    src_uv = np.empty(len(me.loops)*2, np.float32); src_layer.data.foreach_get('uv', src_uv); src_uv = src_uv.reshape(-1, 2)
    new_uv = np.concatenate([src_uv[starts[i]:starts[i]+totals[i]] for i in sel_polys]).astype(np.float32)
    dst.data.foreach_set('uv', new_uv.ravel())
tmp_me.update()

# ---------------- proper UV layout for the affected region: the calibrated camera layouts tiled into one atlas ----------------
# (front camera layout in the left half; left/right profile layouts in the upper right quadrants)
bake_uv_name = 'FaceBakeUV'
if tmp_me.uv_layers.get(bake_uv_name): tmp_me.uv_layers.remove(tmp_me.uv_layers[bake_uv_name])
bake_layer = tmp_me.uv_layers.new(name=bake_uv_name)
tmp_totals = totals[sel_polys].astype(np.int64); tmp_starts = np.concatenate([[0], np.cumsum(tmp_totals)[:-1]]).astype(np.int64)
def _layer_uv(mesh, name):
    n = np.empty(len(mesh.loops)*2, np.float32); mesh.uv_layers[name].data.foreach_get('uv', n); return n.reshape(-1, 2)
uv_view = {k: _layer_uv(tmp_me, UVN[k]) for k in ('front', 'left', 'right')}
fb = np.zeros((len(tmp_me.loops), 2), np.float32)
for p in range(len(sel_polys)):
    regv = int(rr[int(sel_polys[p])]); key = {1: 'front', 2: 'left', 3: 'right'}[regv]
    s = int(tmp_starts[p]); n = int(tmp_totals[p]); uv = uv_view[key][s:s+n]
    if key == 'front':
        fb[s:s+n, 0] = uv[:, 0]*0.5; fb[s:s+n, 1] = uv[:, 1]
    elif key == 'left':
        fb[s:s+n, 0] = 0.5 + uv[:, 0]*0.25; fb[s:s+n, 1] = 0.5 + uv[:, 1]*0.5
    else:
        fb[s:s+n, 0] = 0.75 + uv[:, 0]*0.25; fb[s:s+n, 1] = 0.5 + uv[:, 1]*0.5
bake_layer.data.foreach_set('uv', fb.ravel()); tmp_me.uv_layers.active = bake_layer; bake_layer.active_render = True; tmp_me.update()
# copy FaceBakeUV back to the head
if me.uv_layers.get(bake_uv_name): me.uv_layers.remove(me.uv_layers[bake_uv_name])
h_bake = me.uv_layers.new(name=bake_uv_name)
all_loops = np.concatenate([np.arange(starts[i], starts[i]+totals[i]) for i in sel_polys])
for local_loop, head_loop in enumerate(all_loops):
    h_bake.data[int(head_loop)].uv = (float(fb[local_loop, 0]), float(fb[local_loop, 1]))
print('BAKE_UV_RANGE', float(fb[:, 0].min()), float(fb[:, 0].max()), float(fb[:, 1].min()), float(fb[:, 1].max()))

# ---------------- Cycles bake of the combined face materials into one image ----------------
RES = 2048
bake_img = bpy.data.images.new('SUNGHOON_FACE_FIT_V3_BAKED', RES, RES, alpha=False, float_buffer=False)
bake_img.colorspace_settings.name = 'sRGB'
used_mats = [m for m in {head.material_slots[int(j)].material for j in mi[sel_polys]} if m is not None]
bake_nodes = []
for m in used_mats:
    nt = m.node_tree
    n = nt.nodes.new('ShaderNodeTexImage'); n.name = 'BAKE_TARGET'; n.label = 'BAKE_TARGET'; n.image = bake_img
    for nn in nt.nodes: nn.select = False
    n.select = True; nt.nodes.active = n; bake_nodes.append((nt, n))
    # For the BAKE only, use the tone-matched approved reference at full opacity inside the visibility-
    # selected face polygons (no original-atlas bleed at the mask edge -> no dark seam texels). The
    # preserved original material remains the fallback material on every non-selected polygon.
    _mix = nt.nodes.get('FACE_REFERENCE_OVER_ORIGINAL_SKIN')
    if _mix is not None:
        for l in list(_mix.inputs[0].links): nt.links.remove(l)
        _mix.inputs[0].default_value = 1.0
scene.render.engine = 'CYCLES'; scene.cycles.samples = 1
try: scene.cycles.use_denoising = False
except Exception: pass
scene.render.bake.margin = 8; scene.render.bake.use_clear = True
bpy.context.view_layer.objects.active = tmp
for o in bpy.context.view_layer.objects: o.select_set(o == tmp)
t0 = time.time()
res = bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, margin=8, use_clear=True, use_selected_to_active=False)
print('BAKE_OP', res, round(time.time()-t0, 1), 's')
# ---- dilate valid baked texels into the unused (pure black) atlas padding so bilinear filtering at the
# face-region boundary never bleeds black into the render ----
pix = np.array(bake_img.pixels[:], dtype=np.float32).reshape(RES, RES, 4)
_valid = pix[..., :3].max(-1) > 0.003
for _ in range(24):
    _acc = np.zeros_like(pix[..., :3]); _cnt = np.zeros((RES, RES), np.float32)
    for _dy in (-1, 0, 1):
        for _dx in (-1, 0, 1):
            if _dy == 0 and _dx == 0: continue
            _vs = np.roll(_valid, (_dy, _dx), (0, 1)); _ps = np.roll(pix[..., :3], (_dy, _dx), (0, 1))
            if _dy == 1: _vs[0, :] = False
            if _dy == -1: _vs[-1, :] = False
            if _dx == 1: _vs[:, 0] = False
            if _dx == -1: _vs[:, -1] = False
            _acc += _ps*_vs[..., None]; _cnt += _vs
    _new = (~_valid) & (_cnt > 0)
    if not _new.any(): break
    pix[_new, :3] = (_acc[_new]/_cnt[_new][:, None])
    pix[_new, 3] = 1.0
    _valid |= _new
bake_img.pixels.foreach_set(pix.ravel())
print('BAKE_DILATED', int(_valid.sum()), 'valid texels')
# save + pack
bake_path = os.path.join(WORK, 'SUNGHOON_FACE_FIT_V3_BAKED.png')
bake_img.filepath_raw = bake_path; bake_img.file_format = 'PNG'; bake_img.save()
bake_img.pack()
# stats of baked pixels
print('BAKED_PIXEL_STATS', 'mean', [round(float(pix[..., c].mean()), 4) for c in range(3)], 'frac_nonblack', round(float((pix[..., :3].max(-1) > 0.01).mean()), 3))
# remove bake target nodes
for nt, n in bake_nodes:
    try: nt.nodes.remove(n)
    except Exception: pass
# delete temp object/mesh
bpy.data.objects.remove(tmp, do_unlink=True); bpy.data.meshes.remove(tmp_me)

# ---------------- final baked material: baked atlas + preserved original roughness chain ----------------
orig_mat = bpy.data.materials[CFG['source_material']]
baked = orig_mat.copy(); baked.name = MN['baked']; baked.use_fake_user = True
nt = baked.node_tree; bsdf = nt.nodes.get('Principled BSDF')
for l in list(bsdf.inputs['Base Color'].links): nt.links.remove(l)
atlas_tex = nt.nodes.get('Image Texture')
# pin original roughness sampling explicitly to the preserved original UVs
rough = nt.nodes.get('Image Texture.001')
if rough is not None:
    for l in list(rough.inputs['Vector'].links): nt.links.remove(l)
    uvr = nt.nodes.new('ShaderNodeUVMap'); uvr.uv_map = UVN['original']; uvr.name = 'UV_ORIGINAL_ROUGH'
    nt.links.new(uvr.outputs['UV'], rough.inputs['Vector'])
tex = nt.nodes.new('ShaderNodeTexImage'); tex.name = 'FACE_FIT_V3_BAKED_ATLAS'; tex.image = bake_img; tex.extension = 'EXTEND'; tex.interpolation = 'Linear'
uvb = nt.nodes.new('ShaderNodeUVMap'); uvb.uv_map = bake_uv_name; uvb.name = 'UV_FACE_BAKE'
nt.links.new(uvb.outputs['UV'], tex.inputs['Vector']); nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
# final head slots: original slot 0 for all non-face polygons + baked face slot 1 for the affected region
unaffected = rr == 0
head.data.materials.clear(); head.data.materials.append(orig_mat); head.data.materials.append(baked)
new_mi = np.zeros(len(me.polygons), np.int32); new_mi[~unaffected] = 1
me.polygons.foreach_set('material_index', new_mi)
me.uv_layers.active = me.uv_layers[UVN['original']]; me.uv_layers[UVN['original']].active_render = True
me.update()
# keep the projection material datablocks with fake users for provenance but not assigned
for key in ('front', 'left', 'right'):
    m = bpy.data.materials.get(MN[key])
    if m is not None: m.use_fake_user = True
# ---- slim the shipped master: the original UVMap (untouched) + FaceBakeUV are all the final asset needs.
# The fitting-only projection UV layers, reference/mask images and projection materials stay in the WORK
# blend for audit/reproduction but are removed from the final master (keeps the file under GitHub's 100 MB limit).
for nm in (UVN['front'], UVN['left'], UVN['right'], UVN['original_preserved']):
    l = me.uv_layers.get(nm)
    if l is not None: me.uv_layers.remove(l)
for im in list(bpy.data.images):
    if im.name.startswith('FACE_FIT_V3_REFERENCE') or im.name.startswith('FACE_FIT_V3_MASK'):
        bpy.data.images.remove(im)
for m in list(bpy.data.materials):
    if m.name in (MN['front'], MN['left'], MN['right']):
        bpy.data.materials.remove(m)
me.uv_layers.active = me.uv_layers[UVN['original']]; me.uv_layers[UVN['original']].active_render = True
me.update()
# save final master (compressed)
final_work = os.path.join(WORK, 'Sunghoon_FACE_FIT_V3_FINAL.blend')
bpy.ops.wm.save_as_mainfile(filepath=final_work, compress=True)
import shutil
root_final = os.path.join(ROOT, 'Sunghoon_FACE_FIT_V3_FINAL.blend'); shutil.copyfile(final_work, root_final)
# also keep work file name in sync with the final accepted content? (work is the pre-bake process file)
json.dump({'baked_polygons': int(len(sel_polys)), 'bake_resolution': RES, 'baked_image': bake_path, 'final_blend': root_final,
           'material_slots': [(i, s.material.name if s.material else None) for i, s in enumerate(head.material_slots)],
           'uv_layers': [u.name for u in me.uv_layers], 'material_index_counts': {str(int(k)): int((new_mi == k).sum()) for k in set(new_mi.tolist())}},
          open(os.path.join(WORK, 'bake_report.json'), 'w'), indent=1)
print('BAKE_DONE', root_final, 'slots', [s.material.name for s in head.material_slots])
