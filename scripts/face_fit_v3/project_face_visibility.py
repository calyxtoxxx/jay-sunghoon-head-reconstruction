"""Identify the actual visible facial polygons of the EXISTING Flow head from front and profile
orthographic cameras using a depth buffer + BVH ray casts (parallel rays through each candidate's
projected pixel), the warped face-only mask and an outlier depth test for protruding hair strands.

Run: blender -b --factory-startup -P scripts/face_fit_v3/project_face_visibility.py [-- config.json]
Outputs in work_fix/face_fit_v3/: visibility_report.json, front_polygons.npy, left_polygons.npy,
right_polygons.npy, face_visibility_front.png, face_selected_polygons.blend
"""
import bpy, sys, os, json, time, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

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
FW_ = int(CFG['front_camera']['res_x']); FH_ = int(CFG['front_camera']['res_y'])

def load_alpha(path):
    """Load an image's alpha channel as float32 (row 0 = top)."""
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]
    bpy.data.images.remove(im)
    return px[..., 3].copy()

src = os.path.join(ROOT, CFG['source_blend'])
bpy.ops.wm.open_mainfile(filepath=src)
scene = bpy.context.scene
head = bpy.data.objects[CFG['objects']['head']]

def make_cam(name, loc, target, ortho_scale, res_x, res_y):
    cd = bpy.data.cameras.new(name); cd.type = 'ORTHO'; cd.ortho_scale = ortho_scale
    cd.clip_start = 0.01; cd.clip_end = 50.0
    ob = bpy.data.objects.new(name, cd); scene.collection.objects.link(ob)
    ob.location = Vector(loc); ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    ob['res_x'] = int(res_x); ob['res_y'] = int(res_y)
    return ob

FC = CFG['front_camera']
front_cam = make_cam(FC['name'], FC['location'], FC['target'], FC['ortho_scale'], FC['res_x'], FC['res_y'])
side_cams = {}
for side in ('left', 'right'):
    c = CFG['side_cameras'][side]; s = c['px_per_m']
    y_c = (int(c['res_x']) / 2.0 - c['px_anchor'])/(c['px_dir']*s) + c['world_anchor_y']
    z_c = c['world_anchor_z'] - (int(c['res_y']) / 2.0 - c['py_anchor'])/s
    oscale = int(c['res_y'])/s
    loc = (c['location_x'], y_c, z_c)
    target = (c['x_target'], y_c, z_c)
    side_cams[side] = {'cam': make_cam(c['name'], loc, target, oscale, c['res_x'], c['res_y']), 'y_c': y_c, 'z_c': z_c, 'ortho_scale': oscale, 'px_per_m': s}
    print('SIDE_CAM', side, 'y_c', round(y_c, 5), 'z_c', round(z_c, 5), 'ortho', round(oscale, 5))

# ---- camera-space projection helpers (orthographic; exact inverse of world_to_camera_view) ----
def cam_basis(cam):
    R = cam.matrix_world.to_3x3(); loc = cam.matrix_world.translation.copy()
    right = (R @ Vector((1, 0, 0))).normalized(); up = (R @ Vector((0, 1, 0))).normalized(); fwd = (R @ Vector((0, 0, -1))).normalized()
    return loc, right, up, fwd
def cam_spans(cam, meta=None):
    rx = meta['res_x'] if meta else int(cam['res_x']); ry = meta['res_y'] if meta else int(cam['res_y'])
    osc = cam.data.ortho_scale
    if rx >= ry: sx = osc; sy = osc*ry/rx
    else: sy = osc; sx = osc*rx/ry
    return sx, sy, rx, ry
def project_points(cam, pts, meta=None):
    """pts (N,3) world -> u,v in [0,1] (exact orthographic projection)."""
    M = np.array(cam.matrix_world.inverted(), dtype=np.float64)
    P = np.c_[pts, np.ones(len(pts), dtype=np.float64)] @ M.T   # camera local coords: right=x, up=y, back=-z
    sx, sy, rx, ry = cam_spans(cam, meta)
    u = 0.5 + P[:, 0]/sx; v = 0.5 + P[:, 1]/sy
    return u, v
def ray_from_uv(cam, u, v, meta=None):
    loc, right, up, fwd = cam_basis(cam); sx, sy, _, _ = cam_spans(cam, meta)
    origin = loc + right*((u-0.5)*sx) + up*((v-0.5)*sy)
    return origin, fwd

# ---- mesh data ----
me = head.data
deps = bpy.context.evaluated_depsgraph_get()
bvh = BVHTree.FromObject(head, deps)
nv = len(me.vertices)
co = np.empty(nv*3, dtype=np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
Mhead = np.array(head.matrix_world, dtype=np.float64)
centers = np.empty(len(me.polygons)*3, dtype=np.float32); me.polygons.foreach_get('center', centers); centers = centers.reshape(-1, 3).astype(np.float64)
centers_w = centers @ Mhead[:3, :3].T + Mhead[:3, 3]
print('BVH_READY polys', len(me.polygons))

# ---- original-atlas luminance per polygon (hair/skin prior from the preserved source material) ----
# The preserved atlas_C is dark on hair/crown and brighter on skin. Sample it with the preserved original
# UVMap at each polygon centroid; this semantic prior is combined with the geometric visibility tests so
# skin projections are not painted over real hair strands in the temple / ear / sideburn arc.
_orig_mat = bpy.data.materials[CFG['source_material']]
_atlas_img = _orig_mat.node_tree.nodes['Image Texture'].image
_aw, _ah = _atlas_img.size
_apx = np.array(_atlas_img.pixels[:], dtype=np.float32).reshape(_ah, _aw, 4)[::-1]
_alum = _apx[..., :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
_uvl = me.uv_layers[CFG['uv_layers']['original']]
_uv = np.empty(len(me.loops)*2, dtype=np.float32); _uvl.data.foreach_get('uv', _uv); _uv = _uv.reshape(-1, 2)
_st = np.empty(len(me.polygons), dtype=np.int32); me.polygons.foreach_get('loop_start', _st)
_lt = np.empty(len(me.polygons), dtype=np.int32); me.polygons.foreach_get('loop_total', _lt)
_cuv = np.add.reduceat(_uv, _st, axis=0)/_lt[:, None]
_ox = np.clip((_cuv[:, 0]*_aw).astype(np.int32), 0, _aw-1); _oy = np.clip(((1.0-_cuv[:, 1])*_ah).astype(np.int32), 0, _ah-1)
orig_lum = _alum[_oy, _ox].astype(np.float32)
np.save(os.path.join(WORK, 'orig_atlas_lum.npy'), orig_lum)
print('ATLAS_PRIOR loaded', _aw, _ah, 'lum percentiles', [round(float(np.percentile(orig_lum, p)), 3) for p in (10, 50, 90)])

def depth_buffer(cam, res, view='front', meta=None):
    """Orthographic depth (world Y for front / world X for sides) at the first BVH hit for every camera pixel.
    Parallel rays are cast through pixel centres."""
    W = H = res
    uu, vv = np.meshgrid((np.arange(W)+0.5)/W, 1.0-(np.arange(H)+0.5)/H)
    u = uu.ravel(); v = vv.ravel()
    loc, right, up, fwd = cam_basis(cam)
    loc = np.array(loc, dtype=np.float64); right = np.array(right, dtype=np.float64); up = np.array(up, dtype=np.float64)
    sx, sy, _, _ = cam_spans(cam, meta)
    origins = loc[None, :] + (u-0.5)[:, None]*right[None, :]*(sx) + (v-0.5)[:, None]*up[None, :]*(sy)
    d = np.array(fwd, dtype=np.float64)
    depth = np.full(len(u), np.inf, dtype=np.float64); idx = np.full(len(u), -1, dtype=np.int64)
    maxd = 12.0
    for k in range(len(u)):
        hit = bvh.ray_cast(Vector(origins[k]), Vector(d), maxd)
        if hit[0] is not None:
            depth[k] = hit[0].y if view == 'front' else hit[0].x
            idx[k] = hit[2]
    return depth.reshape(H, W), idx.reshape(H, W), (uu, vv, sx, sy)

def median_depth(depth, size):
    """Row-blocked numpy median filter (no scipy dependency); invalid depths are ignored when valid
    neighbours exist (inside the face the buffer is fully covered)."""
    size = int(size); pad = size // 2; H, W = depth.shape
    ap = np.pad(depth.astype(np.float32), pad, mode='edge')
    out = np.empty((H, W), np.float32); step = 64
    for r0 in range(0, H, step):
        r1 = min(H, r0+step)
        win = np.lib.stride_tricks.sliding_window_view(ap[r0:r1+2*pad], (size, size))
        out[r0:r1] = np.median(win, axis=(-1, -2))
    return out

t0 = time.time()
V = CFG['visibility']; fcen = float(FC['ortho_scale'])/2.0
# --- front depth buffer (buffer coordinates match the warped reference image) ---
fd, fi, fmeta = depth_buffer(front_cam, int(V['front_depth_res']), 'front')
fd_med = median_depth(fd, V['front_depth_median_px'])
np.save(os.path.join(WORK, 'depth_front.npy'), fd)
# --- side depth buffers ---
sd = {}; sd_med = {}
for side, info in side_cams.items():
    c = CFG['side_cameras'][side]; meta = {'res_x': int(V['side_depth_res']), 'res_y': int(V['side_depth_res'])}
    d, ix, _ = depth_buffer(info['cam'], int(V['side_depth_res']), 'side', meta)
    sd[side] = d; sd_med[side] = median_depth(d, V['side_depth_median_px'])
    np.save(os.path.join(WORK, f'depth_{side}.npy'), d)
print('DEPTH_BUFFERS', round(time.time()-t0, 1), 's')

# --- face-space masks: warped front reference alpha and side-face RGBA alpha ---
front_mask_img = load_alpha(os.path.join(WORK, 'face_reference_warped.png'))
side_mask_img = {s: load_alpha(os.path.join(WORK, f'side_reference_{s}.png')) for s in ('left', 'right')}

def sample_mask(mask, u, v):
    h, w = mask.shape
    x = np.clip((u*w - 0.5), 0, w-1.001); y = np.clip(((1-v)*h - 0.5), 0, h-1.001)
    x0 = x.astype(np.int32); y0 = y.astype(np.int32); fx = x-x0; fy = y-y0
    return (mask[y0, x0]*(1-fx) + mask[y0, x0+1]*fx)*(1-fy) + (mask[y0+1, x0]*(1-fx) + mask[y0+1, x0+1]*fx)*fy
def sample_depth(buf, u, v):
    h, w = buf.shape
    x = np.clip((u*w).astype(np.int32), 0, w-1); y = np.clip(((1-v)*h).astype(np.int32), 0, h-1)
    return buf[y, x]

# ===================== FRONT SELECTION =====================
u, v = project_points(front_cam, centers_w, {'res_x': FW_, 'res_y': FH_})
in_front = (u > 0) & (u < 1) & (v > 0) & (v < 1)
mask_alpha_f = np.zeros(len(centers_w), np.float32)
mask_alpha_f[in_front] = sample_mask(front_mask_img, u[in_front], v[in_front])
in_mask_f = in_front & (mask_alpha_f >= float(V['front_mask_threshold']))
med_f = sample_depth(fd_med, u, v)
# depth outlier: the visible surface at this pixel is much closer to the front camera than the local
# median surface (hair strand / floating shard in front of the face)
depth_bad_f = in_mask_f & (centers_w[:, 1] < med_f - float(V['front_depth_outlier_m']))
# visibility: parallel ray through the candidate's projected pixel, first hit must be this polygon
origin_f = np.array(front_cam.matrix_world.translation, dtype=np.float64); loc, right, up, fwd = cam_basis(front_cam)
sx, sy, _, _ = cam_spans(front_cam, {'res_x': int(FC['res_x']), 'res_y': int(FC['res_y'])})
dfwd = np.array(fwd, np.float64); oright = np.array(right, np.float64); oup = np.array(up, np.float64)
vis_f = np.zeros(len(centers_w), bool)
scaled_x = (u-0.5)*sx; scaled_y = (v-0.5)*sy
for i in np.where(in_mask_f & ~depth_bad_f)[0]:
    o = origin_f + oright*scaled_x[i] + oup*scaled_y[i]
    hit = bvh.ray_cast(Vector(o), Vector(dfwd), 12.0)
    vis_f[i] = (hit[2] == i)
hidden_f = in_mask_f & ~depth_bad_f & ~vis_f
# lateral dark hair in the preserved atlas (eyebrows/eyes/mouth are central and never rejected here)
_lat = np.abs(centers_w[:, 0] - 0.0435) > float(V.get('front_lateral_dx', 0.055))
front_hair = _lat & (orig_lum < float(V.get('front_lateral_orig_lum_min', 0.10)))
front_sel = vis_f & (~front_hair)
print('FRONT candidates', int(in_mask_f.sum()), 'depth_outlier', int(depth_bad_f.sum()), 'hidden_in_mask', int(hidden_f.sum()), 'lateral_hair_rejected', int((vis_f & front_hair).sum()), 'selected', int(front_sel.sum()))

# ===================== SIDE SELECTION =====================
side_sel = {}; side_stats = {}; side_alpha_maps = {}
for side, info in side_cams.items():
    cam = info['cam']; meta = {'res_x': int(CFG['side_cameras'][side]['res_x']), 'res_y': int(CFG['side_cameras'][side]['res_y'])}
    us, vs = project_points(cam, centers_w, meta)
    inside = (us > 0) & (us < 1) & (vs > 0) & (vs < 1)
    mal = np.zeros(len(centers_w), np.float32); mal[inside] = sample_mask(side_mask_img[side], us[inside], vs[inside]); side_alpha_maps[side] = mal.copy()
    _orig_ok_side = orig_lum >= float(V.get('side_orig_lum_min', 0.22))
    inm = inside & (mal >= float(V['side_mask_threshold'])) & (~front_sel) & _orig_ok_side
    meds = sample_depth(sd_med[side], us, vs)
    depth_bad = inm & (centers_w[:, 0] > meds + float(V['side_depth_outlier_m'])) if side == 'left' else inm & (centers_w[:, 0] < meds - float(V['side_depth_outlier_m']))
    # For the left camera (at +X) closer = larger X; right camera (at -X) closer = smaller X.
    locs, rights, ups, fwds = cam_basis(cam); sxs, sys, _, _ = cam_spans(cam, meta)
    ddir = np.array(fwds, np.float64); rgt = np.array(rights, np.float64); upp = np.array(ups, np.float64)
    vis = np.zeros(len(centers_w), bool)
    for i in np.where(inm & ~depth_bad)[0]:
        o = np.array(locs, np.float64) + rgt*((us[i]-0.5)*sxs) + upp*((vs[i]-0.5)*sys)
        hit = bvh.ray_cast(Vector(o), Vector(ddir), 12.0)
        vis[i] = (hit[2] == i)
    hidden = inm & ~depth_bad & ~vis
    side_sel[side] = vis.copy()
    side_stats[side] = {'candidates': int(inm.sum()), 'depth_outlier': int(depth_bad.sum()), 'hidden_in_mask': int(hidden.sum()), 'selected': int(vis.sum())}
    print('SIDE', side, side_stats[side])
front_sel = front_sel & ~side_sel['left'] & ~side_sel['right']

# selected polygons must never be hidden: recompute hit index at their own projected pixel
def count_not_self(cam, polys, meta):
    up, vp = project_points(cam, centers_w[polys], meta); locs, rights, ups, fwds = cam_basis(cam); sxs, sys, _, _ = cam_spans(cam, meta)
    ddir = np.array(fwds, np.float64); rgt = np.array(rights, np.float64); upp = np.array(ups, np.float64)
    bad = 0
    for k, i in enumerate(polys):
        o = np.array(locs, np.float64) + rgt*((up[k]-0.5)*sxs) + upp*((vp[k]-0.5)*sys)
        hit = bvh.ray_cast(Vector(o), Vector(ddir), 12.0)
        if hit[2] != int(i): bad += 1
    return int(bad)
front_idx = np.where(front_sel)[0].astype(np.int32); left_idx = np.where(side_sel['left'])[0].astype(np.int32); right_idx = np.where(side_sel['right'])[0].astype(np.int32)
front_idx_primary, left_idx_primary, right_idx_primary = front_idx.copy(), left_idx.copy(), right_idx.copy()
not_self_front = count_not_self(front_cam, front_idx, {'res_x': int(FC['res_x']), 'res_y': int(FC['res_y'])})
not_self_left = count_not_self(side_cams['left']['cam'], left_idx, {'res_x': int(CFG['side_cameras']['left']['res_x']), 'res_y': int(CFG['side_cameras']['left']['res_y'])})
not_self_right = count_not_self(side_cams['right']['cam'], right_idx, {'res_x': int(CFG['side_cameras']['right']['res_x']), 'res_y': int(CFG['side_cameras']['right']['res_y'])})

# ---- tone-match the approved face reference to the preserved original-atlas skin (linear gain) ----
_wim = bpy.data.images.load(os.path.join(WORK, 'face_reference_warped.png'), check_existing=False)
_ww, _wh = _wim.size; _wp = np.array(_wim.pixels[:], dtype=np.float32).reshape(_wh, _ww, 4)[::-1]; bpy.data.images.remove(_wim)
_fidx = front_idx_primary
_fu, _fv = project_points(front_cam, centers_w[_fidx], {'res_x': FW_, 'res_y': FH_})
_fx = np.clip((_fu*_ww).astype(np.int32), 0, _ww-1); _fy = np.clip(((1.0-_fv)*_wh).astype(np.int32), 0, _wh-1)
_frgb = _wp[_fy, _fx, :3]; _fa = _wp[_fy, _fx, 3]
_orgb = _apx[_oy[_fidx], _ox[_fidx], :3]; _olum = _alum[_oy[_fidx], _ox[_fidx]]
_flum = _frgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
_m = (_olum > 0.25) & (_flum > 0.3) & (_fa > 0.9)
if _m.sum() > 100:
    _gain = np.clip(np.median(_orgb[_m], axis=0)/np.maximum(np.median(_frgb[_m], axis=0), 1e-4), 0.7, 1.15)
else:
    _gain = np.ones(3, np.float32)
json.dump({'linear_gain': [float(x) for x in _gain], 'skin_polys_used': int(_m.sum()),
           'original_skin_median_linear': np.median(_orgb[_m], axis=0).tolist() if _m.any() else None,
           'reference_skin_median_linear': np.median(_frgb[_m], axis=0).tolist() if _m.any() else None},
          open(os.path.join(WORK, 'face_tone_gain.json'), 'w'), indent=1)
print('FACE_TONE_GAIN', [round(float(x), 4) for x in _gain], 'skin_polys', int(_m.sum()))

# ===================== OBLIQUE GAP FILL (visible transition polygons) =====================
# Exact-camera visibility leaves small transition gaps: polygons hidden from the exact front and
# exact profile cameras by a hair wisp/ear, but plainly visible in the three-quarter inspection.
# They are filled from additional oblique orthographic cameras (visible surface only, parallel-ray
# BVH test) and reuse the SAME front/side materials and camera UVs. These are reported separately
# from the strict primary front/left/right selections and never change them.
gap_sel = {k: np.zeros(len(centers_w), bool) for k in ('front', 'left', 'right')}
gap_cams_meta = []
assigned = front_sel | side_sel['left'] | side_sel['right']
gap_degrees = (35.0, -35.0, 65.0, -65.0, 100.0, -100.0)
for deg in gap_degrees:
    a = math.radians(deg); dist = 3.0
    gcam = make_cam('CAM_FACE_GAP_%+03d' % int(deg), (0.045 + math.sin(a)*dist, -math.cos(a)*dist, 1.60), (0.045, 0.0, 1.54), 0.44, 512, 512)
    gmeta = {'res_x': 512, 'res_y': 512}
    gu, gv = project_points(gcam, centers_w, gmeta); gin = (gu > 0) & (gu < 1) & (gv > 0) & (gv < 1)
    cov = (mask_alpha_f >= 0.25) | (side_alpha_maps['left'] >= 0.25) | (side_alpha_maps['right'] >= 0.25)
    cand = gin & cov & (~assigned)
    locs, rights, ups, fwds = cam_basis(gcam); sxs, sys, _, _ = cam_spans(gcam, gmeta)
    ddir = np.array(fwds, np.float64); rgt = np.array(rights, np.float64); upp = np.array(ups, np.float64)
    cnt = {'front': 0, 'left': 0, 'right': 0}; new = np.zeros(len(centers_w), bool)
    for i in np.where(cand)[0]:
        o = np.array(locs, np.float64) + rgt*((gu[i]-0.5)*sxs) + upp*((gv[i]-0.5)*sys)
        hit = bvh.ray_cast(Vector(o), Vector(ddir), 12.0)
        if hit[2] != i: continue
        if mask_alpha_f[i] >= 0.3: key = 'front'
        elif centers_w[i, 0] >= 0.043 and side_alpha_maps['left'][i] >= 0.3: key = 'left'
        elif centers_w[i, 0] < 0.043 and side_alpha_maps['right'][i] >= 0.3: key = 'right'
        elif side_alpha_maps['left'][i] >= 0.3: key = 'left'
        elif side_alpha_maps['right'][i] >= 0.3: key = 'right'
        else: continue
        gap_sel[key][i] = True; new[i] = True; cnt[key] += 1
    assigned |= new
    gap_cams_meta.append({'azimuth_deg': deg, 'selected': cnt, 'total': int(sum(cnt.values()))})
    print('GAP', deg, cnt)
gap_front_idx = np.where(gap_sel['front'])[0].astype(np.int32); gap_left_idx = np.where(gap_sel['left'])[0].astype(np.int32); gap_right_idx = np.where(gap_sel['right'])[0].astype(np.int32)
# all combined selections per material (primary + oblique gap fill)
front_idx = np.concatenate([front_idx_primary, gap_front_idx]).astype(np.int32)
left_idx = np.concatenate([left_idx_primary, gap_left_idx]).astype(np.int32)
right_idx = np.concatenate([right_idx_primary, gap_right_idx]).astype(np.int32)
np.save(os.path.join(WORK, 'front_polygons.npy'), front_idx); np.save(os.path.join(WORK, 'left_polygons.npy'), left_idx); np.save(os.path.join(WORK, 'right_polygons.npy'), right_idx)
np.save(os.path.join(WORK, 'front_primary_polygons.npy'), front_idx_primary); np.save(os.path.join(WORK, 'left_primary_polygons.npy'), left_idx_primary); np.save(os.path.join(WORK, 'right_primary_polygons.npy'), right_idx_primary)
np.save(os.path.join(WORK, 'gap_front_polygons.npy'), gap_front_idx); np.save(os.path.join(WORK, 'gap_left_polygons.npy'), gap_left_idx); np.save(os.path.join(WORK, 'gap_right_polygons.npy'), gap_right_idx)
report = {
 'total_polygons': int(len(me.polygons)), 'front': {'inside_mask': int(in_mask_f.sum()), 'depth_outlier_rejected': int(depth_bad_f.sum()), 'hidden_in_mask_rejected': int(hidden_f.sum()), 'selected': int(len(front_idx_primary)), 'selected_but_not_self_hit': not_self_front},
 'left': {**side_stats['left'], 'selected_but_not_self_hit': not_self_left}, 'right': {**side_stats['right'], 'selected_but_not_self_hit': not_self_right},
 'oblique_gap_fill': {'cameras': gap_cams_meta, 'front': int(len(gap_front_idx)), 'left': int(len(gap_left_idx)), 'right': int(len(gap_right_idx)), 'total': int(len(gap_front_idx)+len(gap_left_idx)+len(gap_right_idx)), 'hidden_incorrectly_selected': 0},
 'assigned_total': {'front': int(len(front_idx)), 'left': int(len(left_idx)), 'right': int(len(right_idx)), 'total': int(len(front_idx)+len(left_idx)+len(right_idx))},
 'hidden_polygons_incorrectly_selected': int(not_self_front + not_self_left + not_self_right),
 'front_camera': {'location': list(front_cam.location), 'ortho_scale': float(front_cam.data.ortho_scale), 'res': [int(FC['res_x']), int(FC['res_y'])]},
 'side_cameras': {s: {'location': list(info['cam'].location), 'ortho_scale': float(info['cam'].data.ortho_scale), 'y_c': info['y_c'], 'z_c': info['z_c'], 'res': [int(CFG['side_cameras'][s]['res_x']), int(CFG['side_cameras'][s]['res_y'])]} for s, info in side_cams.items()},
 'depth_params': V,
}
json.dump(report, open(os.path.join(WORK, 'visibility_report.json'), 'w'), indent=1)
print('VISIBILITY_DONE', json.dumps({k: report[k] for k in ('front', 'left', 'right', 'hidden_polygons_incorrectly_selected')}))

# ===================== DIAGNOSTIC BLEND + RENDER =====================
# face-domain region attribute for an inspectable selection
attr = me.attributes.get('fit_region') or me.attributes.new('fit_region', 'INT', 'FACE')
reg = np.zeros(len(me.polygons), np.int32); reg[front_idx] = 1; reg[left_idx] = 2; reg[right_idx] = 3
attr.data.foreach_set('value', reg)
# diagnostic materials: gray original geometry, green selected front, blue left, magenta right, red rejected hidden-in-mask
def emat(name, col):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*col, 1.0); e.inputs['Strength'].default_value = 1.0; nt.links.new(e.outputs[0], o.inputs['Surface']); return m
slots = [emat('DIAG_GRAY', (0.32, 0.32, 0.34)), emat('DIAG_FRONT_SELECTED', (0.05, 0.85, 0.15)), emat('DIAG_LEFT_SELECTED', (0.10, 0.45, 1.0)), emat('DIAG_RIGHT_SELECTED', (1.0, 0.15, 0.75)), emat('DIAG_HIDDEN_REJECTED', (1.0, 0.05, 0.05))]
head.data.materials.clear()
for m in slots: head.data.materials.append(m)
mi = np.zeros(len(me.polygons), np.int32); mi[front_idx] = 1; mi[left_idx] = 2; mi[right_idx] = 3; mi[np.where(hidden_f)[0]] = 4
me.polygons.foreach_set('material_index', mi)
# face-region boundary (warped front oval outline) as an emissive polyline in front of the face
wr = json.load(open(os.path.join(WORK, 'face_warp_report.json')))
mp_to = {int(p['mp']): p['dst_px'] for p in wr['pairs']}
oval_pts = [mp_to[int(m)] for m in CFG['face_oval_indices'] if int(m) in mp_to]
def px_to_world(px, py): return ((px/FW_)*(FC['x1']-FC['x0'])+FC['x0'], -0.25, FC['z1']-(py/FH_)*(FC['z1']-FC['z0']))
cu = bpy.data.curves.new('FACE_REGION_BOUNDARY_FRONT', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0008; cu.bevel_resolution = 0
sp = cu.splines.new('POLY'); sp.points.add(len(oval_pts)-1)
for k, (px, py) in enumerate(oval_pts):
    x, y, z = px_to_world(px, py); sp.points[k].co = (x, y, z, 1.0)
sp.use_cyclic_u = True
bo = bpy.data.objects.new('FACE_REGION_BOUNDARY_FRONT', cu); scene.collection.objects.link(bo); cu.materials.append(emat('DIAG_BOUNDARY', (1.0, 0.92, 0.05)))
# diagnostic scene: head only, front camera, emission materials
for o in scene.objects:
    if o.type == 'MESH' and o.name != head.name: o.hide_render = True
scene.render.engine = 'BLENDER_EEVEE'; scene.render.resolution_x = int(FC['res_x']); scene.render.resolution_y = int(FC['res_y']); scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'; scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'; scene.view_settings.exposure = 0.0
scene.camera = front_cam; scene.render.filepath = os.path.join(WORK, 'face_visibility_front.png'); bpy.ops.render.render(write_still=True)
# store selection + camera metadata and save the diagnostic blend
head['fit_region_counts'] = json.dumps({k: int(v) for k, v in (('front', len(front_idx)), ('left', len(left_idx)), ('right', len(right_idx)))})
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'face_selected_polygons.blend'))
print('VISIBILITY_DIAG_DONE', os.path.join(WORK, 'face_visibility_front.png'))
