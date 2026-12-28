"""Piecewise-affine (Delaunay triangulated) warp of the approved closeup reference into the front
camera's pixel space, using MediaPipe landmarks on the closeup and measured existing-head landmarks.
Also builds the cleaned, masked left/right side-face RGBA textures in the side cameras' pixel space.
Run: uv run --with pillow --with numpy --with scipy python scripts/face_fit_v3/fit_reference_landmarks.py
"""
import os, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import Delaunay

def find_root():
    env = os.environ.get('FACE_FIT_ROOT')
    if env and os.path.isdir(env): return env
    here = os.path.dirname(os.path.abspath(__file__))
    for up in ('..', os.path.join('..','..')):
        cand = os.path.abspath(os.path.join(here, up))
        if os.path.exists(os.path.join(cand, 'Sunghoon_HANDS_ON_FINAL.blend')): return cand
    raise RuntimeError('cannot locate project root; set FACE_FIT_ROOT')

ROOT = find_root(); HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, 'config.json'), encoding='utf-8'))
WORK = os.path.join(ROOT, CFG['work_dir']); os.makedirs(WORK, exist_ok=True)
FC = CFG['front_camera']; FW, FH = int(FC['res_x']), int(FC['res_y'])
OVAL = CFG['face_oval_indices']

def load_rgba(p): return np.asarray(Image.open(p).convert('RGBA')).astype(np.float32)/255.0
def bilinear(a, x, y):
    h, w = a.shape[:2]; C = a.shape[2] if a.ndim == 3 else 1
    x = x - 0.5; y = y - 0.5
    x0 = np.floor(x).astype(np.int32); y0 = np.floor(y).astype(np.int32)
    fx = (x - x0).astype(np.float32); fy = (y - y0).astype(np.float32)
    valid = (x0 >= 0) & (y0 >= 0) & (x0 + 1 < w) & (y0 + 1 < h)
    x0c = np.clip(x0, 0, w - 1); x1c = np.clip(x0 + 1, 0, w - 1); y0c = np.clip(y0, 0, h - 1); y1c = np.clip(y0 + 1, 0, h - 1)
    if a.ndim == 2:
        out = (a[y0c, x0c]*(1-fx) + a[y0c, x1c]*fx)*(1-fy) + (a[y1c, x0c]*(1-fx) + a[y1c, x1c]*fx)*fy
    else:
        out = np.zeros(x.shape + (C,), np.float32)
        for c in range(C):
            ch = a[..., c]
            out[..., c] = (ch[y0c, x0c]*(1-fx) + ch[y0c, x1c]*fx)*(1-fy) + (ch[y1c, x0c]*(1-fx) + ch[y1c, x1c]*fx)*fy
    if a.ndim == 2: out[~valid] = 0.0
    else: out[~valid] = 0.0
    return out
def warp_piecewise(src, src_pts, dst_pts, out_w, out_h):
    tri = Delaunay(dst_pts)
    ys, xs = np.mgrid[0:out_h, 0:out_w]
    pix = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], 1).astype(np.float64)
    simp = tri.find_simplex(pix); inside = simp >= 0
    C = src.shape[2] if src.ndim == 3 else 1
    out = np.zeros((out_h*out_w, C), np.float32)
    s = tri.simplices[simp[inside]]
    T = tri.transform[simp[inside]]
    b = np.einsum('mij,mj->mi', T[:, :2, :], pix[inside] - T[:, 2, :])
    b0 = b[:, 0]; b1 = b[:, 1]; b2 = 1.0 - b0 - b1
    sx = b0*src_pts[s[:, 0], 0] + b1*src_pts[s[:, 1], 0] + b2*src_pts[s[:, 2], 0]
    sy = b0*src_pts[s[:, 0], 1] + b1*src_pts[s[:, 1], 1] + b2*src_pts[s[:, 2], 1]
    out[inside] = bilinear(src, sx, sy)
    return out.reshape(out_h, out_w, C), inside.reshape(out_h, out_w)

# ======================= FRONT =======================
lm = json.load(open(os.path.join(WORK, 'face_landmarks_front.json')))
L = np.array(lm['landmarks'], np.float64)
mask_src = np.asarray(Image.open(os.path.join(WORK, 'face_mask.png')).convert('L')).astype(np.float32)/255.0
ref_rgb = np.asarray(Image.open(os.path.join(ROOT, CFG['references']['front'])).convert('RGB')).astype(np.float32)/255.0
src_rgba = np.dstack([ref_rgb, mask_src]).astype(np.float32)

def dst_to_px(xz):
    x, z = float(xz[0]), float(xz[1])
    return np.array([(x - FC['x0'])/(FC['x1'] - FC['x0'])*FW, (FC['z1'] - z)/(FC['z1'] - FC['z0'])*FH], np.float64)

from scipy.interpolate import RBFInterpolator
# ---- measured landmark anchors (feature points + ring anchors) ----
anchor_src, anchor_dst, anchor_names, anchor_mps = [], [], [], []
used = set()
for p in CFG['landmark_pairs']:
    i = int(p['mp'])
    if i in used: continue
    used.add(i); anchor_names.append(p['name']); anchor_mps.append(i)
    anchor_src.append(L[i, :2]); anchor_dst.append(dst_to_px(p['dst']))
for k, v in CFG['oval_anchor_dst'].items():
    i = int(k)
    if i in used: continue
    used.add(i); anchor_names.append('oval_anchor_%d' % i); anchor_mps.append(i)
    anchor_src.append(L[i, :2]); anchor_dst.append(dst_to_px(v))
S = np.array(anchor_src); D = np.array(anchor_dst)
# smooth guide (thin-plate spline through the measured anchors) distributes the remaining ring and
# interior landmark points; the image warp itself is Delaunay piecewise-affine on all of them.
_mu = S.mean(0); _sd = S.std(0); _sd[_sd == 0] = 1.0
_rbf = RBFInterpolator((S - _mu)/_sd, D, kernel='thin_plate_spline', smoothing=1e-6)
def tps_dst(pts):
    pts = np.atleast_2d(np.asarray(pts, np.float64))
    return _rbf((pts - _mu)/_sd)
_A = np.c_[S, np.ones(len(S))]; _af, *_ = np.linalg.lstsq(_A, D, rcond=None)
resid = D - _A @ _af
names, mps, src_pts, dst_pts = [], [], [], []
for n, m, s, d in zip(anchor_names, anchor_mps, S, D):
    names.append(n); mps.append(m); src_pts.append(s); dst_pts.append(d)
for m in OVAL:
    m = int(m)
    if m in used: continue
    used.add(m); names.append('oval_%d' % m); mps.append(m)
    src_pts.append(L[m, :2]); dst_pts.append(tps_dst(L[m, :2])[0])
for m in CFG.get('fill_landmarks', []):
    m = int(m)
    if m in used: continue
    used.add(m); names.append('fill_%d' % m); mps.append(m)
    src_pts.append(L[m, :2]); dst_pts.append(tps_dst(L[m, :2])[0])
src_pts = np.array(src_pts); dst_pts = np.array(dst_pts)
# drop exact duplicates / near duplicates in destination (Delaunay robustness)
keep = []
for i in range(len(dst_pts)):
    if all(np.linalg.norm(dst_pts[i] - dst_pts[j]) > 0.5 for j in keep): keep.append(i)
src_pts = src_pts[keep]; dst_pts = dst_pts[keep]; names = [names[i] for i in keep]; mps = [mps[i] for i in keep]

warped, inside = warp_piecewise(src_rgba, src_pts, dst_pts, FW, FH)
warped_rgb = warped[..., :3]; alpha = warped[..., 3]
alpha = alpha * inside.astype(np.float32)
alpha = ndi.gaussian_filter(alpha, sigma=3.0)
alpha = np.clip(alpha, 0, 1)
# ---- small face-region margin for the wider existing head ----
# The MediaPipe oval traces the reference face; the existing Flow head is a few millimetres wider at the
# temples/cheeks. Extend the feathered oval by a small smooth skin-gradient margin (more laterally than
# vertically) so no gray band is left between the front oval and the profile arc. Colours outside the
# oval come only from a smoothed field of approved-reference skin pixels (no solid fill, no streaks).
def _normfill(img, mask_hard, sigma, src_min_lum=0.55):
    _lw = np.array([0.2126, 0.7152, 0.0722], np.float32)
    w = ((~mask_hard) & ((img @ _lw) > src_min_lum)).astype(np.float64)
    den = ndi.gaussian_filter(w, sigma)
    return np.stack([ndi.gaussian_filter(img[..., c].astype(np.float64)*w, sigma)/np.maximum(den, 1e-8) for c in range(3)], -1).astype(np.float32)
_dist = ndi.distance_transform_edt(alpha < 0.55, sampling=(4.0, 1.0)).astype(np.float32)
_MARGIN, _FEATHER = float(CFG['warp'].get('face_margin_px', 36.0)), float(CFG['warp'].get('face_margin_feather_px', 12.0))
_t = np.clip((_MARGIN - _dist)/max(_FEATHER, 1e-3), 0, 1); _m_ext = (_t*_t*(3-2*_t)).astype(np.float32)
_rgb_ext = _normfill(warped_rgb, alpha < 0.5, 28.0, 0.55)
# clean the RGB of the feathered rim (where the source shows background/hair edge) with the smooth
# skin-gradient field; the fully opaque face (alpha >= 0.98) keeps the approved reference untouched.
_wcore_t = np.clip((alpha - 0.80)/0.18, 0, 1); _wcore = (_wcore_t*_wcore_t*(3-2*_wcore_t))[..., None]
warped_rgb = warped_rgb*_wcore + _rgb_ext*(1-_wcore)
alpha = np.maximum(alpha, _m_ext)
out_rgba = np.dstack([np.clip(warped_rgb, 0, 1), alpha])
Image.fromarray((out_rgba*255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(WORK, 'face_reference_warped.png'))
# opaque RGB reference + separate grayscale mask (avoids any alpha premultiplication darkening at the rim)
Image.fromarray((np.clip(warped_rgb, 0, 1)*255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(WORK, 'face_reference_warped_rgb.png'))
Image.fromarray((alpha*255 + 0.5).astype(np.uint8), 'L').save(os.path.join(WORK, 'face_mask_warped.png'))
# preview on neutral gray
bg = np.full((FH, FW, 3), 0.20, np.float32)
prev = warped_rgb*alpha[..., None] + bg*(1-alpha[..., None])
Image.fromarray((np.clip(prev, 0, 1)*255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(WORK, 'face_reference_warped_preview.jpg'), quality=94)

# landmark comparison: source crop with pairs/oval / destination camera image with same
src_im = Image.open(os.path.join(ROOT, CFG['references']['front'])).convert('RGB')
ov = L[OVAL, :2]; pad = 90
x0 = max(0, int(ov[:,0].min())-pad); x1 = min(src_im.width, int(ov[:,0].max())+pad)
y0 = max(0, int(ov[:,1].min())-pad); y1 = min(src_im.height, int(ov[:,1].max())+pad)
left_panel = src_im.crop((x0, y0, x1, y1)); dscale = 640.0/max(left_panel.size)
left_panel = left_panel.resize((int(left_panel.width*dscale), int(left_panel.height*dscale)), Image.LANCZOS)
lp_draw = ImageDraw.Draw(left_panel)
def to_lp(pt): return ((pt[0]-x0)*dscale, (pt[1]-y0)*dscale)
lp_draw.line([to_lp(p) for p in ov] + [to_lp(ov[0])], fill=(0,255,0), width=3)
for p in src_pts:
    q = to_lp(p); lp_draw.ellipse([q[0]-4, q[1]-4, q[0]+4, q[1]+4], fill=(255,40,40))
dst_im = Image.fromarray((np.clip(prev, 0, 1)*255 + 0.5).astype(np.uint8), 'RGB')
right_panel = dst_im.resize((640, 640), Image.LANCZOS); rscale = 640.0/FW
rp_draw = ImageDraw.Draw(right_panel)
mp_to_dst = {int(m): d for m, d in zip(mps, dst_pts)}
od = np.array([mp_to_dst[int(m)] for m in OVAL if int(m) in mp_to_dst])
rp_draw.line([tuple(p*rscale) for p in od] + [tuple(od[0]*rscale)], fill=(0,255,0), width=3)
for p in dst_pts:
    q = p*rscale; rp_draw.ellipse([q[0]-4, q[1]-4, q[0]+4, q[1]+4], fill=(255,40,40))
canvas = Image.new('RGB', (left_panel.width + 640 + 20, max(left_panel.height, 640)), (20,20,24))
canvas.paste(left_panel, (0,0)); canvas.paste(right_panel, (left_panel.width+20, 0))
canvas.save(os.path.join(WORK, 'face_landmark_comparison.png'))
json.dump({'pairs': [{'name': n, 'mp': m, 'src_px': [float(v) for v in s], 'dst_px': [float(v) for v in d]} for n, m, s, d in zip(names, mps, src_pts, dst_pts)],
           'base_affine_rms_px': float(np.sqrt((resid**2).sum(1).mean())), 'image_size': [FW, FH],
           'camera': FC, 'front_x0x1_z0z1': [FC['x0'], FC['x1'], FC['z0'], FC['z1']]}, open(os.path.join(WORK, 'face_warp_report.json'), 'w'), indent=1)
print('WARP_DONE pairs', len(src_pts), 'alpha_bbox', [int(np.where(alpha.max(0)>0.05)[0].min()), int(np.where(alpha.max(0)>0.05)[0].max()), int(np.where(alpha.max(1)>0.05)[0].min()), int(np.where(alpha.max(1)>0.05)[0].max())])

# ======================= SIDE FACE TEXTURES =======================
SC = CFG['side_cameras']
def side_px(side, y, z):
    c = SC[side]; s = c['px_per_m']
    px = c['px_anchor'] + c['px_dir']*s*(y - c['world_anchor_y'])
    py = c['py_anchor'] + s*(c['world_anchor_z'] - z)
    return np.array([px, py])

# Side-reference landmarks measured on the approved side head crop (sideL_head.png pixel coords) and
# matched to the same measured existing-head (world y, z) positions as the front anchors / ear region.
SIDE_ANCHORS_L = [
    ('nose_tip', 94.2, 377.2, -0.1213, 1.4715),
    ('nasion', 115.1, 327.4, -0.099, 1.522),
    ('eye_centre', 138.0, 331.5, -0.096, 1.5075),
    ('subnasale', 115.1, 394.7, -0.112, 1.461),
    ('mouth', 135.0, 425.0, -0.108, 1.444),
    ('chin', 142.3, 478.0, -0.090, 1.395),
    ('forehead_top', 108.0, 276.1, -0.085, 1.548),
    ('temple', 170.0, 300.0, -0.045, 1.535),
    ('cheekbone', 195.2, 349.6, -0.020, 1.495),
    ('cheek_mid', 215.0, 395.0, 0.005, 1.470),
    ('cheek_low', 205.0, 432.0, -0.005, 1.435),
    ('jaw_front', 162.0, 455.0, -0.075, 1.412),
    ('jaw_near_ear', 232.0, 440.0, 0.030, 1.435),
    ('ear_front', 250.0, 350.0, 0.002, 1.505),
    ('ear_centre', 272.0, 345.0, 0.022, 1.505),
    ('ear_back', 300.0, 350.0, 0.042, 1.505),
    ('ear_bottom', 272.0, 392.0, 0.022, 1.465),
    ('nape', 335.0, 400.0, 0.062, 1.475),
    ('back_temple', 330.0, 310.0, 0.060, 1.540),
    ('hairline_mid', 200.0, 300.0, -0.030, 1.548),
    ('hairline_back', 260.0, 300.0, 0.020, 1.548),
    ('back_top', 300.0, 280.0, 0.045, 1.555),
    ('back_nape', 320.0, 450.0, 0.050, 1.420),
]
poly_yz = np.array(CFG['side_face_region_yz'], np.float64)
front_alpha_final = alpha.copy(); front_lum_final = (warped_rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)).copy()
mirror_col = float(CFG['side_mirror_col'])
for side in ('left', 'right'):
    c = SC[side]; sw, sh = int(c['res_x']), int(c['res_y'])
    img = load_rgba(os.path.join(ROOT, CFG['references'][side]))
    # piecewise-affine warp of the approved side reference from its own pixels into this side camera's
    # pixel space (the same Delaunay warp as the front, anchored by side landmarks and ear/nape points).
    src_pts = np.array([[(px if side == 'left' else mirror_col - px), py] for _, px, py, _, _ in SIDE_ANCHORS_L], np.float64)
    dst_pts = np.array([side_px(side, y, z) for _, _, _, y, z in SIDE_ANCHORS_L], np.float64)
    warped_side, inside_side = warp_piecewise(img, src_pts, dst_pts, sw, sh)
    rgb = warped_side[..., :3].copy(); a = warped_side[..., 3]*inside_side.astype(np.float32)
    # rasterise the world (y,z) cheek/temple/ear/jaw region in this side camera's pixel space
    pm = Image.new('L', (sw, sh), 0); pp = [tuple(side_px(side, y, z)) for y, z in poly_yz]; ImageDraw.Draw(pm).polygon(pp, fill=255)
    m_hard = np.asarray(pm) > 127
    m_soft = ndi.gaussian_filter(m_hard.astype(np.float32), sigma=float(CFG['side_mask_feather_sigma'])); m_soft = np.clip(m_soft, 0, 1)
    lumw = np.array([0.2126, 0.7152, 0.0722], np.float32); lum = rgb @ lumw
    # The side plate supplies smooth cheek/temple/ear skin; its dark hair/sideburn pixels are replaced by a
    # local skin-gradient fill (skin-like sources only) so no hair is painted onto smooth cheek surfaces.
    hair_hard = m_hard & (a > 0.5) & (lum < 0.36)
    fill = _normfill(rgb, hair_hard, 18.0, 0.42)
    hairsoft = ndi.gaussian_filter(hair_hard.astype(np.float32), sigma=2.0)
    wrep = np.clip(hairsoft*1.5, 0, 1)*m_hard
    rgb = rgb*(1-wrep[..., None]) + fill*wrep[..., None]
    lum = rgb @ lumw
    # tone-match the side skin toward the approved front face tone so the hand-off at the front-side
    # boundary is soft (measured on bright skin pixels only)
    skin_side = (m_hard & (a > 0.5) & (lum > 0.55))
    side_med = np.median(rgb[skin_side], axis=0) if skin_side.any() else np.array([0.70, 0.54, 0.46], np.float32)
    skin_front = (front_alpha_final > 0.9) & (front_lum_final > 0.55)
    front_med = np.median(warped_rgb[skin_front], axis=0) if skin_front.any() else side_med
    gain = np.clip(front_med/np.maximum(side_med, 1e-3), 0.7, 1.5)
    rgb = np.clip(rgb * (gain**0.85)[None, None, :], 0, 1)
    side_alpha = np.clip(m_soft*a, 0, 1)
    rgba = np.dstack([np.clip(rgb, 0, 1), side_alpha])
    json.dump({'side': side, 'side_skin_median': side_med.tolist(), 'front_skin_median': front_med.tolist(), 'tone_gain': gain.tolist(),
               'anchors': [{'name': n, 'src_px': [px if side == 'left' else mirror_col - px, py], 'dst_px': [float(side_px(side, y, z)[0]), float(side_px(side, y, z)[1])]} for n, px, py, y, z in SIDE_ANCHORS_L]},
              open(os.path.join(WORK, f'side_tone_{side}.json'), 'w'), indent=1)
    Image.fromarray((rgba*255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(WORK, f'side_reference_{side}.png'))
    Image.fromarray((np.clip(rgb, 0, 1)*255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(WORK, f'side_reference_{side}_rgb.png'))
    Image.fromarray((side_alpha*255 + 0.5).astype(np.uint8), 'L').save(os.path.join(WORK, f'side_reference_{side}_mask.png'))
    bg = np.full((sh, sw, 3), 0.20, np.float32); pv = np.clip(rgb, 0, 1)*side_alpha[..., None] + bg*(1.0-side_alpha[..., None])
    Image.fromarray((pv*255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(WORK, f'side_reference_{side}_preview.jpg'), quality=94)
    print('SIDE_FACE_DONE', side, 'mask_px', int(m_hard.sum()), 'tone_gain', [round(float(v), 3) for v in gain])
print('FIT_REFERENCE_DONE')

