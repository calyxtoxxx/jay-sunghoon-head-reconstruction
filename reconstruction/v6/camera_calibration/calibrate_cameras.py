#!/usr/bin/env python
"""Calibrate per-character front/threequarter/side/back cameras against landmark-constrained base anchors.
Usage: python calibrate_cameras.py [--char jay|sunghoon|both]
"""
import os, sys, json, math, argparse
from pathlib import Path
import numpy as np
import cv2
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
V6 = HERE.parent
sys.path.insert(0, str(V6 / 'optimization'))
import v6_common as C

TARGET = np.array([0.0, 0.0, 1.430])
OUT = HERE
DIAG = OUT / 'diagnostics'

VIEW_PRIORS = {
    'front': dict(yaw_sigma=2.5, k_sigma=0.14, min_pts=6),
    'threequarter': dict(yaw_sigma=3.5, k_sigma=0.14, min_pts=6),
    'side': dict(yaw_sigma=3.5, k_sigma=0.14, min_pts=6),
    'back': dict(yaw_sigma=1.5, k_sigma=0.10, min_pts=3),
}

def initial_camera(P3, P2, w, yaw0, width, height):
    R = C.rotmat(yaw0, 0.0, 0.0)
    Xc = (P3 - TARGET) @ R.T
    X = Xc[:, 0]; Y = Xc[:, 1]
    ww = w / w.sum()
    mx = np.sum(ww * X); my = np.sum(ww * Y); mu = np.sum(ww * P2[:, 0]); mv = np.sum(ww * P2[:, 1])
    var = np.sum(ww * ((X - mx) ** 2 + (Y - my) ** 2))
    s = (np.sum(ww * ((X - mx) * (P2[:, 0] - mu) + (Y - my) * (P2[:, 1] - mv)))) / (var + 1e-12)
    s = float(np.clip(s, 800.0, 12000.0))
    cx = float(mu - s * mx); cy = float(mv - s * my)
    return s, cx, cy

def fit_view(char, view, anchors, allow_occluded=False, back_mode=False):
    cons = C.collect_view_constraints(char, view, anchors, allow_occluded=allow_occluded, include_hair=False)
    if back_mode:
        cons = [c for c in cons if c['name'].startswith('ear_')]
    names = [c['name'] for c in cons]
    P3 = anchors.rest_positions(names)
    P2 = np.array([c['point2d'] for c in cons])
    w = np.array([c['weight'] for c in cons])
    cfg = C.CHAR_CFG[char]; prior = VIEW_PRIORS[view]
    if view == 'front': yaw0 = 0.0
    elif view == 'threequarter': yaw0 = cfg['tq_yaw']
    elif view == 'side': yaw0 = cfg['side_yaw']
    else: yaw0 = 180.0
    img = cv2.imread(str(C.ref_image_path(char, view)))
    H, W = img.shape[:2]
    s0, cx0, cy0 = initial_camera(P3, P2, w, yaw0, W, H)
    # fallback for tiny/back sets: robust initial center/scale
    x0 = np.array([yaw0, 0.0, 0.0, math.log(s0), 0.0, cx0, cy0], float)
    sw = np.sqrt(w)

    def make_residual(fix_k_zero=False):
        def residual(vec):
            yaw, pitch, roll, logs, k, cx, cy = vec
            if fix_k_zero: k = 0.0
            cam = dict(yaw=yaw, pitch=pitch, roll=roll, scale=math.exp(logs), k=k, cx=cx, cy=cy, target=TARGET.tolist())
            proj = C.project_points(P3, cam)
            r_data = ((proj - P2) * sw[:, None]).ravel()
            # regularisation / camera prior terms (pixel-equivalent weights)
            rp = [
                (yaw - yaw0) / prior['yaw_sigma'] * 4.0,
                (pitch - 0.0) / 5.0 * 3.0,
                (roll - 0.0) / 5.0 * 3.0,
                (k - 0.0) / prior['k_sigma'] * 3.0,
                (cx - W / 2.0) / 250.0,
                (cy - H / 2.0) / 250.0,
            ]
            return np.concatenate([r_data, np.array(rp, float)])
        return residual

    lo = np.array([yaw0 - 6.0, -6.0, -6.0, math.log(900.0), -0.30, W * 0.25, H * 0.25])
    hi = np.array([yaw0 + 6.0, 6.0, 6.0, math.log(11000.0), 0.30, W * 0.75, H * 0.75])
    if view == 'front': lo[0] = -3.5; hi[0] = 3.5
    if view == 'side': lo[0] = yaw0 - 5.0; hi[0] = yaw0 + 5.0
    if view == 'back':
        lo[0] = 179.99; hi[0] = 180.01; lo[1] = -0.01; hi[1] = 0.01; lo[2] = -5.0; hi[2] = 5.0
    x0 = np.minimum(np.maximum(x0, lo + 1e-6), hi - 1e-6)
    # orthographic fit
    res_o = least_squares(make_residual(True), x0, bounds=(lo, hi), loss='soft_l1', f_scale=12.0, max_nfev=600)
    # perspective fit
    res_p = least_squares(make_residual(False), x0, bounds=(lo, hi), loss='soft_l1', f_scale=12.0, max_nfev=800)

    def eval_fit(res, fix_k_zero):
        vec = res.x.copy()
        if fix_k_zero: vec[4] = 0.0
        cam = C.cam_vec_to_dict(vec, yaw0, target=TARGET)
        proj = C.project_points(P3, cam)
        e = proj - P2
        d = np.linalg.norm(e, axis=1)
        wmse = float(np.sum(w * np.sum(e * e, axis=1)) / np.sum(w))
        rms = float(np.sqrt(wmse)); rms_px = float(np.sqrt(np.mean(d * d)))
        cam['n_points'] = int(len(P2)); cam['rms_weighted_px'] = rms; cam['rms_px'] = rms_px
        cam['mean_px'] = float(d.mean()); cam['max_px'] = float(d.max()); cam['cost'] = float(res.cost)
        cam['constraints'] = [dict(name=c['name'], raw_name=c['raw_name'], target_px=[float(c['point2d'][0]), float(c['point2d'][1])],
                                   projected_px=[float(proj[i, 0]), float(proj[i, 1])], error_px=float(d[i]), weight=float(w[i]),
                                   confidence=c['confidence'], status=c['status']) for i, c in enumerate(cons)]
        return cam
    cam_o = eval_fit(res_o, True); cam_p = eval_fit(res_p, False)
    # select perspective only if it improves weighted RMS by >2% and k is not absurdly large
    use_p = (cam_p['rms_weighted_px'] < 0.975 * cam_o['rms_weighted_px']) and abs(cam_p['k']) < 0.22
    selected = cam_p if use_p else cam_o
    selected['selected_model'] = 'perspective' if use_p else 'orthographic'
    # put non-pixel model keys at front; keep both fits
    out = dict(view=view, image=str(C.ref_image_path(char, view).relative_to(C.ROOT)).replace('\\', '/'), width=int(W), height=int(H),
               yaw_prior=yaw0, orientation_note='', selected=selected, orthographic=cam_o, perspective=cam_p)
    if view == 'side': out['orientation_note'] = 'faces right (camera at subject right side)' if cfg['side_yaw'] > 0 else 'faces left (camera at subject left side)'
    if view == 'threequarter': out['orientation_note'] = 'near side = ' + cfg['near']
    if view == 'front': out['orientation_note'] = 'camera front; +u = subject left (+X)'
    if view == 'back': out['orientation_note'] = 'camera behind; +u = subject right (-X); calibrated from ear landmarks' if back_mode else 'camera behind'
    # diagnostics overlay
    proj = C.project_points(P3, selected)
    DIAG.mkdir(parents=True, exist_ok=True)
    vis = img.copy()
    # draw targets green, projections red, lines gray
    for i, c in enumerate(cons):
        tx, ty = P2[i]; px, py = proj[i]
        cv2.line(vis, (int(round(tx)), int(round(ty))), (int(round(px)), int(round(py))), (160, 160, 160), 1, cv2.LINE_AA)
        cv2.circle(vis, (int(round(tx)), int(round(ty))), 4, (0, 220, 0), -1, cv2.LINE_AA)
        cv2.circle(vis, (int(round(px)), int(round(py))), 4, (0, 0, 255), 1, cv2.LINE_AA)
    hdr = f"{char} {view}: {selected['selected_model']} yaw={selected['yaw']:.1f} pitch={selected['pitch']:.1f} roll={selected['roll']:.1f} s={selected['scale']:.0f}px/m k={selected['k']:.3f}  RMS={selected['rms_px']:.1f}px (n={len(cons)})"
    cv2.putText(vis, hdr, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(vis, hdr, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(str(DIAG / f'{char}_{view}_calibration.png'), vis)
    return out, P3, P2, w, cons

def calibrate_char(char, iod_px=None):
    base = C.load_base(char); anchors = C.AnchorLibrary(char, base)
    views = {}
    for view in C.VIEWS:
        back_mode = (view == 'back')
        o, P3, P2, w, cons = fit_view(char, view, anchors, allow_occluded=back_mode, back_mode=back_mode)
        views[view] = o
        sel = o['selected']
        print(f"{char:8s} {view:12s} {sel['selected_model']:12s} yaw={sel['yaw']:7.2f} pitch={sel['pitch']:5.2f} roll={sel['roll']:5.2f} scale={sel['scale']:7.1f} k={sel['k']:+.4f} n={sel['n_points']:2d} rms_px={sel['rms_px']:.2f} wRMS={sel['rms_weighted_px']:.2f} max={sel['max_px']:.1f}  (ortho rms={o['orthographic']['rms_px']:.2f})")
    out = dict(character=char, schema='v6-camera-calibration-v1', coordinate_system='MPFB head metres, +X subject-left, +Y back, +Z up; camera model u=cx+s*Xc_x/(1+k*Xc_z), v=cy+s*Xc_y/(1+k*Xc_z)',
               target=TARGET.tolist(), views=views, notes='Orthographic camera is the selected model unless perspective reduced weighted RMS by >2%; all selected cameras are frozen for geometry optimization and acceptance.')
    # normalize residuals by front IOD
    try:
        lm = C.load_landmarks(char); iod = float(lm['derived_metrics']['front']['interocular_px'])
    except Exception: iod = None
    out['front_interocular_px'] = iod
    for v, d in views.items():
        sel = d['selected']; sel['rms_iod_pct'] = (sel['rms_px'] / iod * 100.0) if iod else None
    return out, anchors

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--char', default='both'); args = ap.parse_args()
    chars = ['jay', 'sunghoon'] if args.char == 'both' else [args.char]
    OUT.mkdir(parents=True, exist_ok=True); DIAG.mkdir(parents=True, exist_ok=True)
    for char in chars:
        out, anchors = calibrate_char(char)
        with open(OUT / f'cameras_{char}.json', 'w') as f: json.dump(out, f, indent=1)
        print('WROTE', OUT / f'cameras_{char}.json')
        # sanity: print anchor guide distances if available
        if hasattr(anchors, 'guide_dists'):
            worst = sorted(anchors.guide_dists.items(), key=lambda kv: -kv[1])[:8]
            print('  largest guide->surface distances (m):', [(k, round(v, 4)) for k, v in worst])

if __name__ == '__main__':
    main()

