#!/usr/bin/env python
"""Fixed-camera raw QA comparison for v6 (no alignment/scale optimisation).
Usage: python compare_fixed.py --char jay --tag jay_v6_skin --renders DIR --out DIR [--optimizer-report path] [--optimizer-log path]
Expects renders named <tag>_<view>.png for views front, threequarter, side, back at the reference crop resolution.
"""
import os, sys, json, argparse, re, math
from pathlib import Path
import numpy as np
import cv2
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
V6 = HERE.parent
ROOT = V6.parents[1]
sys.path.insert(0, str(V6 / 'optimization'))
import v6_common as C
FIELDS = V6 / 'optimization' / 'work' / 'fields'
MP_MAP = {'glabella': 9, 'eye_center_R': 468, 'eye_center_L': 473, 'eye_inner_R': 133, 'eye_outer_R': 33, 'eye_upper_lid_R': 159, 'eye_lower_lid_R': 145,
          'eye_inner_L': 362, 'eye_outer_L': 263, 'eye_upper_lid_L': 386, 'eye_lower_lid_L': 374, 'nose_nasion': 168, 'nose_bridge_mid': 6, 'nose_tip': 1,
          'nose_alar_R': 98, 'nose_alar_L': 327, 'nostril_bottom_R': 97, 'nostril_bottom_L': 326, 'nose_subnasale': 2, 'mouth_corner_R': 61,
          'mouth_corner_L': 291, 'cupid_bow_R': 37, 'cupid_bow_L': 267, 'lip_upper_top_center': 0, 'lip_seam_center': 13, 'lip_lower_bottom_center': 17,
          'chin_menton': 152}
CONF_W = {'high': 1.0, 'medium': 0.55, 'low': 0.15}

def render_mask(img, bg_bgr):
    diff = np.abs(img.astype(np.float32) - bg_bgr.astype(np.float32)).max(axis=2)
    m = (diff > 16).astype(np.uint8)
    m = ndi.binary_fill_holes(m > 0).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n > 1:
        # keep largest + any within 2% area
        imax = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA])); out = np.zeros_like(m)
        for i in range(1, n):
            if i == imax or stats[i, cv2.CC_STAT_AREA] > 0.02 * stats[imax, cv2.CC_STAT_AREA]: out[lab == i] = 1
        m = out
    return m

def edge_f1(ref_edges, ren_edges, valid, tol=2.0):
    # distance to nearest edge
    if ref_edges.sum() == 0 or ren_edges.sum() == 0: return None
    d_ref = ndi.distance_transform_edt(ref_edges == 0); d_ren = ndi.distance_transform_edt(ren_edges == 0)
    rp = ref_edges.astype(bool) & valid; np_ = ren_edges.astype(bool) & valid
    if rp.sum() == 0 or np_.sum() == 0: return None
    recall = float((d_ren[rp] <= tol).mean()); precision = float((d_ref[np_] <= tol).mean())
    f1 = 2 * precision * recall / (precision + recall + 1e-12)
    return dict(precision=precision, recall=recall, f1=f1, ref_valid_px=int(rp.sum()), render_px=int(np_.sum()))

def mediapipe_landmark_error(char, view, ren_img):
    try:
        FF = Path(r'F:\jayhooncse\character-production\_scrapped-2026-12-24\blender-model\pixal3d_work\facefit-mpfb')
        if str(FF) not in sys.path: sys.path.insert(0, str(FF))
        from facefit.landmarks import detect
        tmp = None
        import tempfile
        fd, tmp = tempfile.mkstemp(suffix='.png'); os.close(fd)
        cv2.imwrite(tmp, ren_img)
        r = detect(tmp); os.remove(tmp) if os.path.exists(tmp) else None
        if r is None: return dict(status='not-detected')
        P = np.array(r['landmarks_px'])[:, :2]
        lm = C.load_landmarks(char); vd = lm['views'][view]; pts = vd['points']; meta = vd.get('point_meta', {})
        errs = []; ws = []; rows = []
        for name, mi in MP_MAP.items():
            if name not in pts: continue
            m = meta.get(name, {})
            if m.get('status', 'visible') != 'visible': continue
            t = np.array(pts[name][:2], float); e = float(np.linalg.norm(P[mi] - t)); w = CONF_W.get(m.get('confidence', 'medium'), 0.3)
            errs.append(e); ws.append(w); rows.append(dict(name=name, error_px=round(e, 2), weight=w, target=[round(float(t[0]), 1), round(float(t[1]), 1)], detected=[round(float(P[mi][0]), 1), round(float(P[mi][1]), 1)]))
        errs = np.array(errs); ws = np.array(ws)
        return dict(status='ok', n=len(errs), mean_px=float(errs.mean()), weighted_mean_px=float(np.average(errs, weights=ws)), rms_px=float(np.sqrt((errs ** 2).mean())), max_px=float(errs.max()), rows=rows)
    except Exception as e:
        return dict(status='error', error=str(e))

def compare_view(char, view, tag, renders_dir, out_dir):
    field = np.load(FIELDS / f'{char}_{view}.npz'); ref = cv2.imread(str(C.ref_image_path(char, view)))
    ren = cv2.imread(str(Path(renders_dir) / f'{tag}_{view}.png'))
    if ren is None: raise FileNotFoundError(Path(renders_dir) / f'{tag}_{view}.png')
    if ren.shape[:2] != ref.shape[:2]: ren = cv2.resize(ren, (ref.shape[1], ref.shape[0]), interpolation=cv2.INTER_AREA)
    H, W = ref.shape[:2]
    face = field['face_mask'].astype(bool); ignore = field['ignore'].astype(bool); labels = field['labels']
    # valid ROI: not hair/crown/neck/cloth/earring, dilated ignore to avoid seams
    ign_d = cv2.dilate(ignore.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype(bool)
    valid_roi = ~ign_d
    # render mask via border background
    border = np.concatenate([ren[:6].reshape(-1, 3), ren[-6:].reshape(-1, 3), ren[:, :6].reshape(-1, 3), ren[:, -6:].reshape(-1, 3)], axis=0)
    bg = np.median(border, axis=0)
    rmask = render_mask(ren, bg).astype(bool)
    inter = (face & rmask & valid_roi).sum(); union = ((face | rmask) & valid_roi).sum()
    iou = float(inter / (union + 1e-9))
    # contour chamfer (raw, no alignment)
    ref_cnt = cv2.Canny((face.astype(np.uint8)) * 255, 50, 150) > 0
    ren_cnt = cv2.Canny((rmask.astype(np.uint8)) * 255, 50, 150) > 0
    valid_eroded = ~cv2.dilate(ign_d.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))).astype(bool)
    ref_valid = ref_cnt & valid_eroded
    ren_valid = ren_cnt & valid_roi & cv2.dilate(face.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (91, 91))).astype(bool)
    d_ref = ndi.distance_transform_edt(~ref_cnt); d_ren = ndi.distance_transform_edt(~ren_cnt)
    r2c = float(d_ren[ref_valid].mean()) if ref_valid.sum() else None
    c2r = float(d_ref[ren_valid].mean()) if ren_valid.sum() else None
    contour = dict(ref_to_render_px=r2c, render_to_ref_px=c2r, symmetric_mean_px=float(np.nanmean([r2c, c2r])) if (r2c is not None or c2r is not None) else None,
                   ref_boundary_px=int(ref_valid.sum()), render_boundary_px=int(ren_valid.sum()))
    # edge F1: reference Canny field vs render Canny, restricted to valid ROI & within 15px of face mask
    gray = cv2.cvtColor(ren, cv2.COLOR_BGR2GRAY); ren_edges = cv2.Canny(gray, 45, 110) > 0
    near_face = cv2.dilate(face.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))).astype(bool)
    ef1 = edge_f1(field['edges'].astype(bool), ren_edges, valid_eroded & near_face)
    lm = mediapipe_landmark_error(char, view, ren) if view in ('front', 'threequarter') else dict(status='not-applicable (profile/no auto landmarker)')
    # sheets
    od = Path(out_dir); od.mkdir(parents=True, exist_ok=True)
    sbs = np.hstack([ref, ren]); cv2.putText(sbs, f'{char} {view} | reference | {tag} (fixed calibrated camera)', (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    cv2.imwrite(str(od / f'{view}_side_by_side.png'), sbs)
    ov = cv2.addWeighted(ref, 0.5, ren, 0.5, 0); cv2.imwrite(str(od / f'{view}_overlay.png'), ov)
    # edge visual: ref edges red, render edges cyan
    ev = np.zeros_like(ref); ev[..., 2] = (field['edges'] > 0) * 255; ev[..., 0] = ren_edges * 255; ev[..., 1] = (field['edges'] > 0) * 180
    cv2.imwrite(str(od / f'{view}_edges.png'), ev)
    # silhouette visual: overlap grey inside valid ROI; red=ref only, cyan=render only
    sv = np.full((H, W, 3), 28, np.uint8); sv[valid_roi] = (60, 60, 60)
    both = face & rmask & valid_roi; sv[both] = (175, 175, 175); sv[face & ~rmask & valid_roi] = (40, 40, 225); sv[rmask & ~face & valid_roi] = (225, 200, 40)
    cv2.imwrite(str(od / f'{view}_silhouette.png'), sv)
    return dict(view=view, image=str(C.ref_image_path(char, view).relative_to(ROOT)).replace('\\', '/'), render=str((Path(renders_dir).resolve() / f'{tag}_{view}.png').relative_to(ROOT)).replace('\\', '/'),
                roi_iou=iou, contour=contour, edge=ef1, landmarks=lm, valid_roi_px=int(valid_roi.sum()))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--char', required=True); ap.add_argument('--tag', required=True); ap.add_argument('--renders', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--optimizer-report', default=''); ap.add_argument('--optimizer-log', default=''); ap.add_argument('--views', default='front,threequarter,side,back'); ap.add_argument('--label', default='')
    a = ap.parse_args()
    views = [v.strip() for v in a.views.split(',') if v.strip()]
    res = dict(schema='v6-fixed-camera-qa-v1', character=a.char, tag=a.tag, label=a.label or a.tag, views={}, notes='Raw fixed-camera metrics: NO per-view scale, translation or alignment optimization. Reference visible-face mask ignores hair/crown/neck/cloth pixels. MediaPipe auto landmarks measured on the fixed-camera clay render.')
    for v in views:
        if not (Path(a.renders) / f'{a.tag}_{v}.png').exists():
            print('skip missing', a.tag, v); continue
        r = compare_view(a.char, v, a.tag, a.renders, Path(a.out) / 'images'); res['views'][v] = r
        lm = r['landmarks']; print(f"{a.tag:22s} {v:12s} roiIoU={r['roi_iou']:.3f} contour={r['contour']['symmetric_mean_px']:.2f}px edgeF1={(r['edge'] or {}).get('f1', float('nan')):.3f} lm={lm.get('weighted_mean_px', lm.get('status'))}", flush=True)
    # summary means
    def mean(key):
        vals = []
        for v, r in res['views'].items():
            x = r.get(key) if key != 'contour' else r['contour']['symmetric_mean_px']
            if isinstance(x, dict): x = x.get('f1')
            if isinstance(x, (int, float)) and not (isinstance(x, float) and math.isnan(x)): vals.append(float(x))
        return float(np.mean(vals)) if vals else None
    res['summary'] = dict(mean_roi_iou=mean('roi_iou'), mean_contour_px=mean('contour'), mean_edge_f1=mean('edge'),
                          front_landmark_weighted_px=None, threequarter_landmark_weighted_px=None)
    for v in ('front', 'threequarter'):
        if v in res['views'] and res['views'][v]['landmarks'].get('status') == 'ok': res['summary'][f'{v}_landmark_weighted_px'] = res['views'][v]['landmarks']['weighted_mean_px']
    if a.optimizer_report and Path(a.optimizer_report).exists():
        rep = json.load(open(a.optimizer_report)); res['optimizer_landmark_summary'] = {v: {k: rep[v][k] for k in ('mean_px', 'rms_px', 'max_px', 'n')} for v in rep}
    if a.optimizer_log and Path(a.optimizer_log).exists():
        log = json.load(open(a.optimizer_log)); res['optimizer_deformation'] = log.get('final', {}).get('deformation'); res['optimizer_objective'] = log.get('final', {}).get('objective')
    Path(a.out).mkdir(parents=True, exist_ok=True)
    json.dump(res, open(Path(a.out) / 'metrics.json', 'w'), indent=1)
    print('WROTE', Path(a.out) / 'metrics.json')

if __name__ == '__main__':
    main()

