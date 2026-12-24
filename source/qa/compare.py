#!/usr/bin/env python3
"""Compare clay turnarounds against reference head crops (OpenCV pipeline).

Run with the image Python (cv2, numpy, scipy, PIL), for example:

    python reconstruction/qa/compare.py --char jay \
        --renders reconstruction/qa/runs/jay/iter_01/renders \
        --out reconstruction/qa/runs/jay/iter_01/compare

For every view (front, threequarter, side, back) this writes:
  {view}_side_by_side.png   reference | raw clay frame
  {view}_overlay50.png      reference + silhouette-aligned clay, 50/50 blend
  {view}_edges.png          Canny edges: red=reference only, cyan=clay only,
                            white=matched within --edge-tol pixels
  {view}_silhouette.png     aligned silhouette masks: grey=both, red=reference
                            only, cyan=clay only
  {view}_landmarks.png      only when landmarks/{char}.json has both point sets

and a metrics JSON + a summary contact_sheet.png.

Quick start for a manual run:
    py = reconstruction/qa/compare.py

Alignment method (documented here and in metrics.json):
  * Both images are segmented into binary silhouettes.  The reference mask
    uses a robust quadratic Lab background model fitted to the border (so a
    smooth grey studio gradient is removed), a Lab residual threshold, hole
    filling and a connected-component filter that keeps components at least
    20% of the largest component (detached corner props such as a guitar neck
    are dropped; connected props remain).  The clay mask uses the known flat
    background colour (the 4% image border median), a colour-distance
    threshold, hole filling and the largest component.
  * Each image is padded to a square (centred, border-colour fill) and resized
    to --work-size (default 768) WITHOUT stretching, so pixel aspect is never
    distorted.
  * The clay silhouette is aligned onto the reference with scale + translation
    ONLY (no rotation, no shear, no mirror).  This is a contour/silhouette
    matching search:
       1. moment/area initial scale s0 = sqrt(area_ref / area_clay);
       2. coarse multi-start grid over scales [0.65..1.55]*s0 and small x/y
          offsets around centroid alignment, plus bbox-ratio scale candidates,
          scored by soft IoU on 256 px masks;
       3. the best coarse starts are refined at full work resolution with
          Nelder-Mead maximising soft silhouette IoU of the warped mask;
       4. the reported IoU uses the binarised (threshold 0.5) aligned mask.
    The same 2x3 transform is applied to the clay RGB image for overlays, to
    the clay Canny edges, and to clay landmarks when present.
  * Canny edge metrics use the aligned clay image and reference image in the
    same canvas, a dilated silhouette ROI, Gaussian blur sigma 1.2, Canny
    thresholds 45/120 and a symmetric tolerance (default 2 px).  Precision =
    fraction of clay edge pixels within tolerance of a reference edge;
    recall = fraction of reference edge pixels within tolerance of a clay
    edge; F1 = their harmonic mean.

Landmark JSON:
  landmarks/{char}.json is optional.  Expected (flexible) schema:
    {
      "views": {
        "front": {
          "reference": [[x,y], ...] or {"name": [x,y], ...},
          "clay":      [[x,y], ...] or {"name": [x,y], ...}
          # optional: reference_width/height, clay_width/height,
          # interocular_px, coordinate_space
        }
      }
    }
  Top-level "reference"/"clay" pairs are treated as the front view.  Arrays
  are matched by index; named dicts are matched by key.  A 478-point
  MediaPipe-style array uses the distance between iris centres 468 and 473 as
  interocular distance; 68-point arrays use eye-contour means; named sets use
  left_eye/right_eye-like keys; otherwise interocular_px must be supplied.
  Coordinates are assumed to be pixels of the ORIGINAL reference/clay images
  (mapped through the same pad/resize as the images), unless
  "coordinate_space" is "common"/"canvas" or "normalized".  Clay landmarks are
  mapped with the silhouette alignment transform for that view.  Per-view
  errors are Euclidean pixel errors divided by the reference interocular
  distance; mean/RMS/max/p95 are reported in IOD units and pixels.

Honesty note: these are geometric similarity metrics on 2D images.  They are
NOT artistic approval, identity certification, or a substitute for a human
review.  A high IoU/F1 can still look wrong; a low IoU can be caused by hair,
clothing, a crown, guitar or a different crop.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
from pathlib import Path

import cv2
import numpy as np

try:
    from scipy.optimize import minimize
    HAVE_SCIPY = True
except Exception:  # pragma: no cover
    HAVE_SCIPY = False

DEFAULT_VIEWS = "front,threequarter,side,back"
WORK_DEFAULT = 768
EDGE_LOW = 45
EDGE_HIGH = 120
EDGE_TOL = 2.0
EDGE_BLUR_SIGMA = 1.2
DISCLAIMER = ("Geometric / visual-similarity QA metrics only. Not artistic approval, "
              "identity certification, or a substitute for human review.")

# Colours are BGR (for cv2.imwrite).
COL_BG = (26, 26, 28)
COL_HEADER = (20, 20, 22)
COL_TEXT = (238, 238, 238)
COL_TEXT_DIM = (178, 182, 188)
COL_SEP = (65, 65, 68)
COL_REF_ONLY = (55, 70, 235)     # red/orange
COL_CLAY_ONLY = (235, 195, 40)   # cyan/teal
COL_BOTH = (238, 238, 238)       # white
COL_SIL_BOTH = (135, 135, 135)
COL_LM_REF = (80, 235, 80)       # green
COL_LM_CLAY = (235, 80, 235)     # magenta


# ---------------------------------------------------------------------------
# Basic helpers
# ---------------------------------------------------------------------------
def parse_args(argv):
    root = Path(__file__).resolve().parents[2]
    p = argparse.ArgumentParser(description="Compare clay head renders with reference head crops.")
    p.add_argument("--char", required=True, help="Character name (jay / sunghoon).")
    p.add_argument("--renders", required=True, help="Directory containing {char}_{view}_clay.png.")
    p.add_argument("--out", default=None, help="Output directory [default: <renders>/compare].")
    p.add_argument("--refs", default=str(root / "references" / "views"),
                   help="Reference views root containing {char}/ref_head_{view}.png.")
    p.add_argument("--landmarks", default=None,
                   help="Landmark JSON [default: <repo>/landmarks/{char}.json].")
    p.add_argument("--views", default=DEFAULT_VIEWS, help=f"Comma-separated views [default: {DEFAULT_VIEWS}].")
    p.add_argument("--work-size", type=int, default=WORK_DEFAULT,
                   help=f"Common square canvas size in pixels [default: {WORK_DEFAULT}].")
    p.add_argument("--edge-tol", type=float, default=EDGE_TOL, help=f"Canny matching tolerance px [default: {EDGE_TOL}].")
    p.add_argument("--edge-low", type=int, default=EDGE_LOW, help=f"Canny low threshold [default: {EDGE_LOW}].")
    p.add_argument("--edge-high", type=int, default=EDGE_HIGH, help=f"Canny high threshold [default: {EDGE_HIGH}].")
    p.add_argument("--json", default=None, help="Metrics JSON path [default: <out>/metrics.json].")
    p.add_argument("--contact-sheet", default=None, help="Contact sheet path [default: <out>/contact_sheet.png].")
    p.add_argument("--no-contact-sheet", action="store_true", help="Skip the multi-view contact sheet.")
    p.add_argument("--quiet", action="store_true")
    return p.parse_args(argv)


def log(msg, quiet=False):
    if not quiet:
        print(msg, flush=True)


def to_jsonable(obj):
    if isinstance(obj, dict):
        return {str(k): to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_jsonable(v) for v in obj]
    if isinstance(obj, (np.floating, np.integer)):
        return obj.item()
    if isinstance(obj, np.ndarray):
        return to_jsonable(obj.tolist())
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    return obj


def finite_mean(values):
    vals = [float(v) for v in values if v is not None and math.isfinite(float(v))]
    return float(np.mean(vals)) if vals else None


def border_median_bgr(img, frac=0.04):
    H, W = img.shape[:2]
    b = max(4, int(round(frac * min(H, W))))
    pix = np.concatenate([
        img[:b].reshape(-1, 3), img[-b:].reshape(-1, 3),
        img[:, :b].reshape(-1, 3), img[:, -b:].reshape(-1, 3),
    ], axis=0)
    return np.median(pix, axis=0)


def fill_holes_binary(mask_u8):
    """Fill interior holes of a 0/255 binary mask."""
    padded = cv2.copyMakeBorder(mask_u8, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)
    ff = padded.copy()
    cv2.floodFill(ff, None, (0, 0), 255)
    holes = cv2.bitwise_not(ff)[1:-1, 1:-1]
    return cv2.bitwise_or(mask_u8, holes)


# ---------------------------------------------------------------------------
# Silhouette segmentation
# ---------------------------------------------------------------------------
def segment_reference(img, threshold=15.0, min_comp_frac=0.20):
    """Segment the subject from a smooth grey photographic/AI reference crop."""
    H, W = img.shape[:2]
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    x = (xx / max(W - 1, 1)) * 2.0 - 1.0
    y = (yy / max(H - 1, 1)) * 2.0 - 1.0
    F = np.stack([np.ones_like(x), x, y, x * x, y * y, x * y], axis=-1).reshape(-1, 6)
    flat = lab.reshape(-1, 3)
    b = max(4, int(round(0.04 * min(H, W))))
    bm = np.zeros((H, W), dtype=bool)
    bm[:b, :] = True; bm[-b:, :] = True; bm[:, :b] = True; bm[:, -b:] = True
    bmr = bm.ravel()
    B = F[bmr]
    zb = flat[bmr]
    med = np.median(zb, axis=0)
    d0 = np.linalg.norm(zb - med, axis=1)
    inl = d0 < max(18.0, float(np.percentile(d0, 60)))
    if int(inl.sum()) < 12:
        inl = d0 <= float(np.percentile(d0, 50)) + 1e-6
    coefs = [np.linalg.lstsq(B[inl], zb[inl, c], rcond=None)[0] for c in range(3)]
    eye6 = np.eye(6, dtype=np.float64) * 1e-2
    # Iteratively robustify the background surface: border pixels far from the
    # surface (clothes/guitar touching the frame) get zero weight; interior
    # pixels very close to it help interpolate the smooth studio gradient.
    for _ in range(6):
        res_all = np.stack([F @ coefs[c] - flat[:, c] for c in range(3)], axis=1)
        rb = np.linalg.norm(res_all[bmr], axis=1)
        ri = np.linalg.norm(res_all, axis=1)
        Wt = np.zeros(H * W, dtype=np.float32)
        Wt[bmr] = (rb < 14.0).astype(np.float32)
        Wt += np.where(ri < 9.0, 0.25, 0.0).astype(np.float32) * (~bmr)
        if float(Wt.sum()) < 50.0:
            Wt[bmr] = 1.0
        for c in range(3):
            A = F * Wt[:, None]
            coefs[c] = np.linalg.lstsq(A.T @ F + eye6, A.T @ flat[:, c], rcond=None)[0]
    bg_lab = np.stack([(F @ coefs[c]).reshape(H, W) for c in range(3)], axis=2)
    res = np.linalg.norm(lab - bg_lab, axis=2)

    br = res[bm]
    inlier_border = br < 12.0
    if int(inlier_border.sum()) > 10:
        br_in = br[inlier_border]
        mad = 1.4826 * float(np.median(np.abs(br_in - np.median(br_in))))
        th = max(float(threshold), float(np.median(br_in)) + 6.0 * max(mad, 0.25))
    else:
        mad = None
        th = float(threshold)

    raw = (res > th).astype(np.uint8) * 255
    raw = cv2.morphologyEx(raw, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    raw = cv2.morphologyEx(raw, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    filled = fill_holes_binary(raw)

    n, labels, stats, cent = cv2.connectedComponentsWithStats((filled > 0).astype(np.uint8), connectivity=8)
    comps = []
    for i in range(1, n):
        area = int(stats[i, cv2.CC_STAT_AREA])
        comps.append((area, i, float(cent[i, 0]), float(cent[i, 1])))
    comps.sort(reverse=True)
    kept = []
    dropped = []
    if comps:
        largest = comps[0][0]
        keep_min = max(min_comp_frac * largest, 0.0015 * H * W, 20.0)
        for area, i, cx, cy in comps:
            (kept if area >= keep_min else dropped).append({"area_px": area, "area_frac": area / float(H * W),
                                                             "centroid": [round(cx, 1), round(cy, 1)]})
        mask = np.zeros((H, W), dtype=np.uint8)
        for area, i, cx, cy in comps:
            if area >= keep_min:
                mask[labels == i] = 255
    else:
        mask = np.zeros((H, W), dtype=np.uint8)
        kept, dropped = [], []
    info = {
        "method": "robust quadratic Lab background model + residual threshold + holes + component filter",
        "threshold_lab": round(th, 3),
        "border_residual_mad": None if mad is None else round(mad, 3),
        "area_frac": round(float((mask > 0).mean()), 5),
        "components_kept": kept,
        "components_dropped": dropped,
    }
    return mask, info


def segment_clay(img, threshold=14.0):
    """Segment the flat-grey-background clay render."""
    H, W = img.shape[:2]
    b = max(4, int(round(0.04 * min(H, W))))
    pix = np.concatenate([
        img[:b].reshape(-1, 3), img[-b:].reshape(-1, 3),
        img[:, :b].reshape(-1, 3), img[:, -b:].reshape(-1, 3),
    ], axis=0)
    bg = np.median(pix, axis=0)
    dist = np.linalg.norm(img.astype(np.float32) - bg.astype(np.float32), axis=2)
    th = float(threshold)
    raw = (dist > th).astype(np.uint8) * 255
    # If the threshold is too strict (very tiny foreground) relax once.
    if float((raw > 0).mean()) < 0.005:
        th = 8.0
        raw = (dist > th).astype(np.uint8) * 255
    raw = cv2.morphologyEx(raw, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    raw = cv2.morphologyEx(raw, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    filled = fill_holes_binary(raw)
    n, labels, stats, cent = cv2.connectedComponentsWithStats((filled > 0).astype(np.uint8), connectivity=8)
    comps = sorted([(int(stats[i, cv2.CC_STAT_AREA]), i) for i in range(1, n)], reverse=True)
    mask = np.zeros((H, W), dtype=np.uint8)
    if comps:
        largest = comps[0][0]
        for area, i in comps:
            if area >= max(0.2 * largest, 20):
                mask[labels == i] = 255
    info = {
        "method": "flat background colour-distance threshold + holes + largest component(s)",
        "background_bgr_median": [round(float(x), 2) for x in bg],
        "threshold_rgb": round(th, 3),
        "area_frac": round(float((mask > 0).mean()), 5),
        "n_components": len(comps),
    }
    return mask, info


# ---------------------------------------------------------------------------
# Canonical square canvas
# ---------------------------------------------------------------------------
def canonical_square(img, mask, work, fill_bgr=None):
    """Pad image/mask to a centred square (border colour) and resize to work^2."""
    H, W = img.shape[:2]
    S = max(H, W)
    pl = (S - W) // 2
    pr = S - W - pl
    pt = (S - H) // 2
    pb = S - H - pt
    if fill_bgr is None:
        fill_bgr = border_median_bgr(img)
    fill = tuple(int(round(float(c))) for c in fill_bgr)
    sq = cv2.copyMakeBorder(img, pt, pb, pl, pr, cv2.BORDER_CONSTANT, value=fill)
    sqm = cv2.copyMakeBorder(mask, pt, pb, pl, pr, cv2.BORDER_CONSTANT, value=0)
    interp_img = cv2.INTER_AREA if S > work else cv2.INTER_LINEAR
    out = cv2.resize(sq, (work, work), interpolation=interp_img)
    outm = cv2.resize(sqm, (work, work), interpolation=cv2.INTER_AREA if S > work else cv2.INTER_LINEAR)
    outm = np.where(outm >= 128, 255, 0).astype(np.uint8)
    meta = {
        "orig_w": int(W), "orig_h": int(H), "square_size": int(S),
        "pad_left": int(pl), "pad_top": int(pt), "pad_right": int(pr), "pad_bottom": int(pb),
        "scale_orig_to_common": float(work / float(S)),
        "fill_bgr": [float(x) for x in fill],
    }
    return out, outm, meta


def orig_points_to_common(pts, meta):
    """Map Nx2 pixel coordinates from the original image to the common canvas."""
    pts = np.asarray(pts, dtype=np.float64)
    if not len(pts):
        return pts.reshape(0, 2)
    sc = meta["scale_orig_to_common"]
    return (pts + np.array([meta["pad_left"], meta["pad_top"]], dtype=np.float64)) * sc


# ---------------------------------------------------------------------------
# Silhouette alignment: scale + translation by contour/IoU matching
# ---------------------------------------------------------------------------
def mask_centroid_norm(mask):
    H, W = mask.shape[:2]
    m = cv2.moments(mask, binaryImage=True)
    if m["m00"] <= 1e-9:
        return None
    return m["m10"] / m["m00"] / W, m["m01"] / m["m00"] / H, m["m00"] / float(W * H)


def warp_matrix_from_norm(params, n):
    s, tx, ty = [float(v) for v in params]
    return np.array([[s, 0.0, tx * n], [0.0, s, ty * n]], dtype=np.float32)


def soft_iou_at(clay_f, ref_f, params, n):
    s, tx, ty = params
    if not (0.15 <= s <= 6.0) or abs(tx) > 3.0 or abs(ty) > 3.0:
        return 0.0
    M = warp_matrix_from_norm(params, n)
    w = cv2.warpAffine(clay_f, M, (n, n), flags=cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_CONSTANT, borderValue=0.0)
    inter = float((ref_f * w).sum())
    union = float(ref_f.sum() + w.sum() - inter)
    return inter / union if union > 1e-9 else 0.0


def align_silhouette(ref_mask_u8, clay_mask_u8, work):
    """Find scale+translation mapping clay canvas coords -> reference canvas coords."""
    ref_f = (ref_mask_u8 > 127).astype(np.float32)
    clay_f = (clay_mask_u8 > 127).astype(np.float32)
    cr = mask_centroid_norm(ref_mask_u8)
    cc = mask_centroid_norm(clay_mask_u8)
    A_r = int((ref_mask_u8 > 127).sum())
    A_c = int((clay_mask_u8 > 127).sum())
    base = {
        "method": "contour/silhouette matching: moment init + multi-start scale/translation grid + Nelder-Mead soft-IoU refinement",
        "transform": "p_ref = s * p_clay + t  (scale + translation only; no rotation/shear/mirror)",
        "canvas_size": int(work),
        "optimizer": "scipy.optimize.minimize Nelder-Mead" if HAVE_SCIPY else "coordinate descent fallback (scipy unavailable)",
    }
    if cr is None or cc is None or A_r == 0 or A_c == 0:
        base.update({"success": False, "reason": "empty silhouette", "scale": None, "tx_px": None, "ty_px": None})
        return None, base

    crx, cry, ar_frac = cr
    ccx, ccy, ac_frac = cc
    s_area = math.sqrt(ar_frac / ac_frac)

    # bbox-ratio candidates add robustness when a prop/neck changes area a lot.
    xr, yr, wr, hr = cv2.boundingRect((ref_mask_u8 > 127).astype(np.uint8))
    xc, yc, wc, hc = cv2.boundingRect((clay_mask_u8 > 127).astype(np.uint8))
    s_w = wr / max(wc, 1)
    s_h = hr / max(hc, 1)
    s_bbox = math.sqrt(max(s_w * s_h, 1e-6))

    # Coarse search on 256 px masks (parameters live in normalised canvas units).
    n_coarse = min(256, work)
    ref_c = cv2.resize(ref_f, (n_coarse, n_coarse), interpolation=cv2.INTER_AREA)
    clay_c = cv2.resize(clay_f, (n_coarse, n_coarse), interpolation=cv2.INTER_AREA)
    scale_candidates = list(np.geomspace(max(0.25, s_area * 0.62), min(4.0, s_area * 1.62), 21))
    scale_candidates += [s_w, s_h, s_bbox, s_area]
    scale_candidates = sorted({round(float(s), 6) for s in scale_candidates if 0.15 < s < 6.0})
    offsets = [0.0, -0.035, 0.035]
    coarse = []
    for s in scale_candidates:
        for dx in offsets:
            for dy in offsets:
                tx = crx - s * ccx + dx
                ty = cry - s * ccy + dy
                score = soft_iou_at(clay_c, ref_c, (s, tx, ty), n_coarse)
                coarse.append((score, (s, tx, ty)))
    coarse.sort(key=lambda t: t[0], reverse=True)
    # Keep several distinct starts for refinement.
    starts = []
    for score, p in coarse:
        if all(abs(p[0] - q[0]) > 0.025 * max(1.0, p[0]) or abs(p[1] - q[1]) > 0.02 or abs(p[2] - q[2]) > 0.02
               for _, q in starts):
            starts.append((score, p))
        if len(starts) >= 5:
            break

    def refine(start, n_eval):
        if not HAVE_SCIPY:
            # Simple coordinate pattern search fallback.
            best_p = list(start)
            best_v = soft_iou_at(clay_f, ref_f, best_p, n_eval)
            step = [0.04 * best_p[0], 0.02, 0.02]
            for _ in range(60):
                improved = False
                for k in range(3):
                    for sign in (-1.0, 1.0):
                        q = list(best_p)
                        q[k] += sign * step[k]
                        v = soft_iou_at(clay_f, ref_f, q, n_eval)
                        if v > best_v + 1e-7:
                            best_p, best_v = q, v
                            improved = True
                if not improved:
                    step = [x * 0.5 for x in step]
                    if max(step) < 1e-4:
                        break
            return best_p, -best_v, 0
        f = lambda p: 1.0 - soft_iou_at(clay_f, ref_f, p, n_eval)
        x0 = np.array(start, dtype=np.float64)
        simplex = np.array([x0,
                            x0 + [max(0.015, abs(x0[0]) * 0.03), 0.0, 0.0],
                            x0 + [0.0, 0.006, 0.0],
                            x0 + [0.0, 0.0, 0.006]], dtype=np.float64)
        res = minimize(f, x0, method="Nelder-Mead",
                       options={"initial_simplex": simplex, "maxiter": 420, "xatol": 1e-4, "fatol": 1e-6})
        return list(map(float, res.x)), float(res.fun), int(getattr(res, "nfev", 0))

    n_eval = work
    refined = []
    for _, p in starts[:4]:
        p2, neg, nfev = refine(p, n_eval)
        score2 = 1.0 - neg
        refined.append((score2, p2, nfev))
    refined.sort(key=lambda t: t[0], reverse=True)
    best_soft, best_p, best_nfev = refined[0]

    # Final binary-mask IoU (threshold 0.5 at full resolution).
    s, tx, ty = best_p
    M = warp_matrix_from_norm(best_p, work)
    warped = cv2.warpAffine(clay_mask_u8, M, (work, work), flags=cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    warped_bin = warped >= 128
    ref_bin = ref_mask_u8 >= 128
    inter = int(np.logical_and(ref_bin, warped_bin).sum())
    union = int(np.logical_or(ref_bin, warped_bin).sum())
    iou = inter / float(union) if union else 0.0
    dice = 2.0 * inter / float(int(ref_bin.sum()) + int(warped_bin.sum())) if union else 0.0

    def iou_for_params(p):
        wp = cv2.warpAffine((clay_mask_u8 >= 128).astype(np.uint8), warp_matrix_from_norm(p, work), (work, work),
                            flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0) > 0
        ii = int(np.logical_and(ref_bin, wp).sum())
        uu = int(np.logical_or(ref_bin, wp).sum())
        return ii / float(uu) if uu else 0.0

    iou_unaligned = iou_for_params((1.0, 0.0, 0.0))
    iou_area_centroid = iou_for_params((s_area, crx - s_area * ccx, cry - s_area * ccy))

    base.update({
        "success": True,
        "scale": round(float(s), 6),
        "tx_px": round(float(tx * work), 3),
        "ty_px": round(float(ty * work), 3),
        "tx_norm": round(float(tx), 6),
        "ty_norm": round(float(ty), 6),
        "matrix_clay_to_ref_px": [[round(float(s), 6), 0.0, round(float(tx * work), 3)],
                                   [0.0, round(float(s), 6), round(float(ty * work), 3)]],
        "soft_iou_final": round(float(best_soft), 6),
        "iou_final_binary": round(float(iou), 6),
        "initial_scale_from_area": round(float(s_area), 6),
        "bbox_scale_candidates": {"width": round(float(s_w), 6), "height": round(float(s_h), 6),
                                  "geomean": round(float(s_bbox), 6)},
        "coarse_candidates_tested": len(coarse),
        "refined_starts": len(refined),
        "refine_nfev_best": int(best_nfev),
        "iou_unaligned": round(float(iou_unaligned), 6),
        "iou_area_centroid_init": round(float(iou_area_centroid), 6),
    })
    align = {
        "params_norm": [float(s), float(tx), float(ty)],
        "M": M,
        "warped_mask_bin": warped_bin,
        "matrix": base["matrix_clay_to_ref_px"],
        "scale": float(s), "tx_px": float(tx * work), "ty_px": float(ty * work),
        "iou": float(iou), "dice": float(dice),
        "intersection_px": inter, "union_px": union,
        "ref_area_px": int(ref_bin.sum()), "clay_area_px_aligned": int(warped_bin.sum()),
        "ref_area_frac": float(ref_bin.mean()), "clay_area_frac_aligned": float(warped_bin.mean()),
    }
    return align, base


# ---------------------------------------------------------------------------
# Canny edges
# ---------------------------------------------------------------------------
def compute_edges(ref_bgr, clay_bgr_aligned, ref_mask, clay_mask_aligned, tol, low, high):
    gray_r = cv2.cvtColor(ref_bgr, cv2.COLOR_BGR2GRAY)
    gray_c = cv2.cvtColor(clay_bgr_aligned, cv2.COLOR_BGR2GRAY)
    blur_r = cv2.GaussianBlur(gray_r, (0, 0), EDGE_BLUR_SIGMA)
    blur_c = cv2.GaussianBlur(gray_c, (0, 0), EDGE_BLUR_SIGMA)
    e_r = cv2.Canny(blur_r, int(low), int(high), L2gradient=True)
    e_c = cv2.Canny(blur_c, int(low), int(high), L2gradient=True)
    # Restrict to a dilated subject ROI so padding seams / background gradient
    # noise cannot dominate the edge score.
    union = ((ref_mask > 0) | (clay_mask_aligned > 0)).astype(np.uint8) * 255
    k = max(5, int(round(2 * 6 + 1)))
    roi = cv2.dilate(union, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    e_r = cv2.bitwise_and(e_r, roi)
    e_c = cv2.bitwise_and(e_c, roi)
    n_r = int((e_r > 0).sum())
    n_c = int((e_c > 0).sum())
    dt_r = cv2.distanceTransform(255 - e_r, cv2.DIST_L2, 3)
    dt_c = cv2.distanceTransform(255 - e_c, cv2.DIST_L2, 3)
    ref_hit = (e_r > 0) & (dt_c <= float(tol))
    clay_hit = (e_c > 0) & (dt_r <= float(tol))
    n_rh = int(ref_hit.sum())
    n_ch = int(clay_hit.sum())
    precision = n_ch / float(n_c) if n_c else 0.0
    recall = n_rh / float(n_r) if n_r else 0.0
    f1 = 2.0 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    d_rc = float(dt_c[e_r > 0].mean()) if n_r else None
    d_cr = float(dt_r[e_c > 0].mean()) if n_c else None
    chamfer = (d_rc + d_cr) * 0.5 if (d_rc is not None and d_cr is not None) else None
    p95_rc = float(np.percentile(dt_c[e_r > 0], 95)) if n_r else None
    p95_cr = float(np.percentile(dt_r[e_c > 0], 95)) if n_c else None
    metrics = {
        "low_threshold": int(low), "high_threshold": int(high),
        "gaussian_blur_sigma": EDGE_BLUR_SIGMA, "tolerance_px": float(tol),
        "roi_dilate_kernel_px": int(k),
        "ref_edge_px": n_r, "clay_edge_px": n_c,
        "ref_edges_matched": n_rh, "clay_edges_matched": n_ch,
        "precision": round(float(precision), 6),
        "recall": round(float(recall), 6),
        "f1": round(float(f1), 6),
        "chamfer_mean_px": None if chamfer is None else round(float(chamfer), 4),
        "chamfer_ref_to_clay_px": None if d_rc is None else round(float(d_rc), 4),
        "chamfer_clay_to_ref_px": None if d_cr is None else round(float(d_cr), 4),
        "chamfer_ref_to_clay_p95_px": None if p95_rc is None else round(float(p95_rc), 4),
        "chamfer_clay_to_ref_p95_px": None if p95_cr is None else round(float(p95_cr), 4),
    }
    vis = np.full((ref_bgr.shape[0], ref_bgr.shape[1], 3), COL_BG, dtype=np.uint8)
    overlap = ((e_r > 0) & ref_hit) | ((e_c > 0) & clay_hit)
    ref_only = (e_r > 0) & (~ref_hit)
    clay_only = (e_c > 0) & (~clay_hit)
    vis[overlap] = COL_BOTH
    vis[ref_only] = COL_REF_ONLY
    vis[clay_only] = COL_CLAY_ONLY
    return metrics, vis


# ---------------------------------------------------------------------------
# Landmarks
# ---------------------------------------------------------------------------
def pick_first(d, keys):
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return None


def extract_xy(v):
    if isinstance(v, dict):
        for xk, yk in (("x", "y"), ("X", "Y"), ("px", "py")):
            if xk in v and yk in v:
                try:
                    return [float(v[xk]), float(v[yk])]
                except Exception:
                    return None
        return None
    try:
        a = np.asarray(v, dtype=np.float64).ravel()
    except Exception:
        return None
    if len(a) >= 2:
        return [float(a[0]), float(a[1])]
    return None


def normalize_points(raw):
    """Return (points Nx2 float64, names list|None) or (None, None)."""
    if raw is None:
        return None, None
    if isinstance(raw, dict):
        # Wrapper containers first.
        for key in ("landmarks_px", "landmarks", "points", "pts", "xy", "keypoints", "landmarks_2d"):
            if key in raw and isinstance(raw[key], (list, dict)):
                inner = raw[key]
                if key in ("landmarks", "points") and isinstance(inner, dict) and any(k in inner for k in ("reference", "clay", "render")):
                    continue
                pts, names = normalize_points(inner)
                if pts is not None:
                    return pts, names
        names, pts = [], []
        for k, v in raw.items():
            p = extract_xy(v)
            if p is None:
                return None, None
            names.append(str(k)); pts.append(p)
        if pts:
            return np.asarray(pts, dtype=np.float64), names
        return None, None
    if isinstance(raw, (list, tuple)):
        if not raw:
            return None, None
        pts, names = [], []
        named = False
        for idx, item in enumerate(raw):
            if isinstance(item, dict):
                p = extract_xy(item)
                if p is None:
                    return None, None
                named = True
                names.append(str(item.get("name", item.get("id", idx))))
                pts.append(p)
            else:
                p = extract_xy(item)
                if p is None:
                    return None, None
                names.append(str(idx))
                pts.append(p)
        return np.asarray(pts, dtype=np.float64), (names if named else None)
    return None, None


def get_view_entry(data, view):
    """Pull the per-view landmark block from a few reasonable JSON layouts."""
    if isinstance(data, dict):
        if isinstance(data.get("views"), dict) and view in data["views"]:
            return data["views"][view], data
        if view in data and isinstance(data[view], dict):
            return data[view], data
        # top-level reference/clay pair applies to front
        if view == "front":
            has_ref = pick_first(data, ("reference", "ref", "reference_landmarks", "ref_landmarks",
                                        "ref_points", "reference_points", "landmarks_px")) is not None
            has_clay = pick_first(data, ("clay", "render", "clay_landmarks", "render_landmarks", "model", "fitted",
                                         "fitted_landmarks_px", "fitted_landmarks", "render_landmarks_px",
                                         "clay_landmarks_px", "model_landmarks_px", "reconstruction_landmarks_px")) is not None
            if has_ref and has_clay:
                return data, data
    return None, data if isinstance(data, dict) else {}


def compute_iod(pts, names=None, declared_norm=None, declared_px=None, view_block=None):
    """Interocular distance in common-canvas pixels. Returns (iod, source)."""
    if declared_px is not None:
        return float(declared_px), "declared_interocular_px"
    if declared_norm is not None:
        return float(declared_norm), "declared_interocular_common_px"
    N = len(pts)
    if names:
        lower = {str(n).lower(): i for i, n in enumerate(names)}
        pairs = [
            ("left_eye", "right_eye"), ("left_eye_center", "right_eye_center"),
            ("eye_left", "eye_right"), ("eye_right", "eye_left"),
            ("eyel", "eyer"), ("eye_l", "eye_r"), ("l_eye", "r_eye"),
            ("lefteye", "righteye"), ("left_iris", "right_iris"),
            ("iris_left", "iris_right"), ("left_pupil", "right_pupil"),
            ("eye_center_r", "eye_center_l"), ("eye_center_left", "eye_center_right"),
            ("eye_centre_r", "eye_centre_l"),
        ]
        for a, b in pairs:
            if a in lower and b in lower:
                return float(np.linalg.norm(pts[lower[a]] - pts[lower[b]])), f"named:{a}-{b}"
    if N >= 473:
        # MediaPipe FaceMesh with iris refinement: 468 = left iris centre,
        # 473 = right iris centre (image left/right naming is irrelevant).
        return float(np.linalg.norm(pts[468] - pts[473])), "mediapipe_iris_centers_(468,473)"
    if N >= 386:
        # MediaPipe without iris: use outer/other eye corner midpoint distance.
        le = (pts[33] + pts[133]) * 0.5
        re = (pts[362] + pts[263]) * 0.5
        return float(np.linalg.norm(le - re)), "mediapipe_eye_center_midpoints_(33,133,362,263)"
    if N >= 68:
        le = pts[36:42].mean(axis=0)
        re = pts[42:48].mean(axis=0)
        return float(np.linalg.norm(le - re)), "dlib68_eye_contour_means_(36-41,42-47)"
    return None, "unavailable"


_MP_FACE_CACHE = {}


def detect_mediapipe_face(image_path, root):
    """Run MediaPipe Face Landmarker (478 pts incl. iris) on a clay image.

    Used as an automatic fallback when landmarks/<char>.json contains only the
    reference annotations (as the repository's reference landmark dataset does)
    and the view is the frontal clay render.  Returns (Nx2 pixel array, error).
    """
    key = str(Path(image_path).resolve())
    if key in _MP_FACE_CACHE:
        return _MP_FACE_CACHE[key]
    model = Path(root) / "tools" / "facefit-mpfb" / "testdata" / "face_landmarker.task"
    if not model.exists():
        res = (None, f"MediaPipe model missing: {model}")
        _MP_FACE_CACHE[key] = res
        return res
    saved_fd = None
    try:
        import mediapipe as mp
        from mediapipe.tasks.python import vision, BaseOptions
        # Silence LiteRT/TFLite native INFO logging during model setup/detect.
        try:
            saved_fd = os.dup(2)
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, 2)
            os.close(devnull)
        except Exception:
            saved_fd = None
        opts = vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(model), delegate=BaseOptions.Delegate.CPU),
            num_faces=1)
        with vision.FaceLandmarker.create_from_options(opts) as det:
            img = mp.Image.create_from_file(str(image_path))
            res = det.detect(img)
        if not res.face_landmarks:
            out = (None, "MediaPipe Face Landmarker detected no face on the clay image")
        else:
            h, w = img.height, img.width
            pts = [[p.x * w, p.y * h] for p in res.face_landmarks[0]]
            out = (np.asarray(pts, dtype=np.float64), None)
    except Exception as exc:
        out = (None, f"MediaPipe Face Landmarker fallback failed: {type(exc).__name__}: {exc}")
    finally:
        if saved_fd is not None:
            try:
                os.dup2(saved_fd, 2)
                os.close(saved_fd)
            except Exception:
                pass
    _MP_FACE_CACHE[key] = out
    return out


def auto_mediapipe_on_clay(entry, top_data, ref_pts, ref_names, clay_path, root):
    """Map reference named points to MediaPipe FaceMesh indices and detect them on clay.

    Only reference points whose point_meta says method='auto-facemesh' and whose
    note contains 'MP #<index>' are used; manual hair/brow/ear/silhouette points
    are deliberately excluded.  Returns (selected arrays, info, error).
    """
    if not clay_path:
        return None, None, "clay render path unavailable for automatic landmark detection"
    if not ref_names:
        return None, None, "reference landmarks are an unnamed array; cannot map them to MediaPipe indices"
    meta = entry.get("point_meta") if isinstance(entry, dict) else None
    if not isinstance(meta, dict) and isinstance(top_data, dict):
        meta = top_data.get("point_meta")
    if not isinstance(meta, dict):
        return None, None, "reference landmark file has no point_meta mapping to MediaPipe indices"
    name_to_idx = {}
    for name in ref_names:
        m = meta.get(name)
        if not isinstance(m, dict):
            continue
        method = str(m.get("method", "")).lower()
        note = str(m.get("note", ""))
        if "auto-facemesh" in method:
            mm = re.search(r"MP\s*#\s*(\d+)", note)
            if mm:
                name_to_idx[name] = int(mm.group(1))
    if not name_to_idx:
        return None, None, "reference point_meta has no auto-facemesh points with 'MP #index' notes"
    mp_pts, err = detect_mediapipe_face(clay_path, root)
    if mp_pts is None:
        return None, None, err
    name_to_ref = {str(n): i for i, n in enumerate(ref_names)}
    names, ref_sel, clay_sel, indices = [], [], [], []
    for name in ref_names:
        n = str(name)
        idx = name_to_idx.get(n)
        if idx is not None and idx < len(mp_pts) and n in name_to_ref:
            names.append(n); ref_sel.append(ref_pts[name_to_ref[n]]); clay_sel.append(mp_pts[idx]); indices.append(int(idx))
    if not names:
        return None, None, "MediaPipe output too short for the mapped reference indices"
    info = {
        "source": "reference landmarks from JSON + MediaPipe Face Landmarker auto-detected on the raw clay render",
        "model": "tools/facefit-mpfb/testdata/face_landmarker.task",
        "clay_detected_points": int(len(mp_pts)),
        "reference_points_in_file": int(len(ref_pts)),
        "mapped_points": len(names),
        "mediapipe_indices": {n: int(i) for n, i in zip(names, indices)},
        "selection_rule": "point_meta.method contains 'auto-facemesh' and note contains 'MP #index'; manual/occluded/projected points excluded",
    }
    return (np.asarray(ref_sel, dtype=np.float64), np.asarray(clay_sel, dtype=np.float64), names), info, None


def compare_landmarks_for_view(entry, top_data, view, ref_meta, clay_meta, align, clay_path=None, ref_path=None, root=None):
    """Return (metrics dict, overlay info or None)."""
    if entry is None:
        return {"status": "no_landmarks_for_view"}, None
    if not isinstance(entry, dict):
        return {"status": "unsupported_view_entry", "reason": "view landmark entry is not an object"}, None
    ref_raw = pick_first(entry, ("reference", "ref", "reference_landmarks", "ref_landmarks", "ref_points",
                                 "reference_points", "points", "named_points", "landmark_points", "landmarks_px"))
    clay_raw = pick_first(entry, ("clay", "render", "clay_landmarks", "render_landmarks", "render_points", "clay_points",
                                  "model", "model_landmarks", "fitted", "fitted_landmarks",
                                  "fitted_landmarks_px", "render_landmarks_px", "clay_landmarks_px",
                                  "model_landmarks_px", "reconstruction_landmarks_px"))
    # Also allow a view block that is itself one side of a top-level pair.
    if ref_raw is None and clay_raw is None:
        if entry is top_data:
            ref_raw = pick_first(top_data, ("reference", "ref", "reference_landmarks", "ref_landmarks", "landmarks_px",
                                            "points", "named_points"))
            clay_raw = pick_first(top_data, ("clay", "render", "clay_landmarks", "render_landmarks", "render_points",
                                             "fitted_landmarks_px", "clay_landmarks_px", "render_landmarks_px"))
    if ref_raw is None and "landmarks_px" in entry:
        ref_raw = entry["landmarks_px"]
    ref_pts, ref_names = normalize_points(ref_raw)
    clay_pts, clay_names = normalize_points(clay_raw)
    if ref_pts is None and clay_pts is None:
        return {"status": "no_landmarks_for_view"}, None
    if ref_pts is None:
        return {"status": "unavailable_in_file", "reason": "clay/render landmarks missing (only one point set found)"}, None

    ref_total_in_file = int(len(ref_pts))
    clay_total_in_file = None if clay_pts is None else int(len(clay_pts))
    auto_info = None
    auto_points_actual_clay_dims = False
    if clay_pts is None:
        if view == "front" and ref_names:
            auto, auto_info, auto_reason = auto_mediapipe_on_clay(entry, top_data, ref_pts, ref_names, clay_path, root)
            if auto is None:
                return {
                    "status": "reference_landmarks_only",
                    "reason": auto_reason or "no clay/render point set and automatic fallback failed",
                    "n_points_ref_in_file": ref_total_in_file,
                    "n_clay_points_in_file": 0,
                    "auto_fallback_attempted": True,
                }, None
            ref_pts, clay_pts, names_auto = auto
            ref_names = list(names_auto)
            clay_names = list(names_auto)
            clay_total_in_file = int(auto_info["clay_detected_points"])
            auto_points_actual_clay_dims = True
        else:
            reason = ("clay/render landmarks missing in JSON; automatic MediaPipe fallback is implemented for the front view only"
                      if view != "front" else
                      "clay/render landmarks missing and reference points are not a named point_meta set")
            return {
                "status": "reference_landmarks_only",
                "reason": reason,
                "n_points_ref_in_file": ref_total_in_file,
                "n_clay_points_in_file": 0,
                "auto_fallback_attempted": False,
            }, None

    space = str(pick_first(entry, ("coordinate_space", "space", "coords_space")) or
                pick_first(top_data, ("coordinate_space", "space", "coords_space")) or "original_pixels").strip().lower()
    normalized = bool(pick_first(entry, ("normalized", "coords_normalized")) or
                      pick_first(top_data, ("normalized", "coords_normalized")) or False)

    # Optional image dimensions declared by the landmark file.
    def dims_from(keys, default):
        v = pick_first(entry, keys)
        if v is None:
            v = pick_first(top_data, keys)
        return v if v is not None else default

    ref_w = dims_from(("reference_width", "ref_width", "image_width", "width"), ref_meta["orig_w"])
    ref_h = dims_from(("reference_height", "ref_height", "image_height", "height"), ref_meta["orig_h"])
    clay_w = dims_from(("clay_width", "render_width", "clay_image_width"), clay_meta["orig_w"])
    clay_h = dims_from(("clay_height", "render_height", "clay_image_height"), clay_meta["orig_h"])

    def map_ref(p):
        p = np.asarray(p, dtype=np.float64)
        if space in ("common", "canvas", "aligned_common"):
            return p
        if space in ("normalized", "unit") or normalized:
            p = p * np.array([ref_meta["orig_w"], ref_meta["orig_h"]], dtype=np.float64)
        # If declared dimensions differ from the actual reference, rescale into
        # the actual reference pixel space before the pad/resize mapping.
        if ref_w and ref_h and (int(ref_w), int(ref_h)) != (ref_meta["orig_w"], ref_meta["orig_h"]):
            p = p * np.array([ref_meta["orig_w"] / float(ref_w), ref_meta["orig_h"] / float(ref_h)], dtype=np.float64)
        return orig_points_to_common(p, ref_meta)

    def map_clay(p):
        p = np.asarray(p, dtype=np.float64)
        if auto_points_actual_clay_dims:
            return orig_points_to_common(p, clay_meta)
        if space in ("common", "canvas", "aligned_common"):
            return p
        if space in ("normalized", "unit") or normalized:
            p = p * np.array([clay_meta["orig_w"], clay_meta["orig_h"]], dtype=np.float64)
        if clay_w and clay_h and (int(clay_w), int(clay_h)) != (clay_meta["orig_w"], clay_meta["orig_h"]):
            p = p * np.array([clay_meta["orig_w"] / float(clay_w), clay_meta["orig_h"] / float(clay_h)], dtype=np.float64)
        return orig_points_to_common(p, clay_meta)

    # Match points.
    if ref_names and clay_names:
        cmap = {str(n): i for i, n in enumerate(clay_names)}
        ri, ci, matched_names = [], [], []
        for i, n in enumerate(ref_names):
            if str(n) in cmap:
                ri.append(i); ci.append(cmap[str(n)]); matched_names.append(str(n))
        if not ri:
            return {"status": "no_corresponding_landmark_names",
                    "reason": "reference and clay landmark sets share no names",
                    "n_ref_points": int(len(ref_pts)), "n_clay_points": int(len(clay_pts))}, None
        ref_pts = ref_pts[ri]; clay_pts = clay_pts[ci]; names = matched_names
    else:
        n = min(len(ref_pts), len(clay_pts))
        ref_pts = ref_pts[:n]; clay_pts = clay_pts[:n]
        names = None
    n_matched = len(ref_pts)
    ref_c = map_ref(ref_pts)
    clay_c = map_clay(clay_pts)
    if align is not None:
        s = align["scale"]; tx = align["tx_px"]; ty = align["ty_px"]
        clay_aligned = clay_c * s + np.array([tx, ty], dtype=np.float64)
        alignment_applied = True
    else:
        clay_aligned = clay_c.copy()
        alignment_applied = False
    if space in ("common", "canvas", "aligned_common") and not auto_info:
        clay_aligned = clay_c.copy()  # already aligned by declaration

    diff = clay_aligned - ref_c
    dist = np.linalg.norm(diff, axis=1)
    declared_px_raw = pick_first(entry, ("interocular_px", "iod_px", "interocular_distance_px"))
    declared_common = pick_first(entry, ("interocular_common_px", "iod_common_px"))
    if declared_common is None:
        declared_common = pick_first(top_data, ("interocular_common_px", "iod_common_px"))
    if declared_px_raw is None:
        declared_px_raw = pick_first(top_data, ("interocular_px", "iod_px", "interocular_distance_px"))

    if space in ("common", "canvas", "aligned_common") and not auto_info:
        iod, iod_source = compute_iod(ref_c, names, declared_common, declared_px_raw)
    else:
        # Declared interocular_px is in original reference pixels -> map length by scale.
        decl_px_common = None
        if declared_px_raw is not None:
            decl_px_common = float(declared_px_raw) * ref_meta["scale_orig_to_common"]
        iod, iod_source = compute_iod(ref_c, names, declared_common, decl_px_common)

    err = {
        "status": "ok",
        "landmark_source": ("reference JSON + auto MediaPipe Face Landmarker on raw clay render"
                            if auto_info else "reference and clay point sets in JSON"),
        "n_points_ref_in_file": ref_total_in_file,
        "n_points_clay_in_file": clay_total_in_file,
        "n_points_matched": int(n_matched),
        "coordinate_space": space,
        "clay_alignment_applied": bool(alignment_applied and (space not in ("common", "canvas", "aligned_common") or auto_info)),
        "interocular_px_common": None if iod is None or iod <= 1e-9 else round(float(iod), 4),
        "interocular_source": iod_source,
        "mean_error_px": round(float(dist.mean()), 4),
        "rms_error_px": round(float(np.sqrt((dist ** 2).mean())), 4),
        "median_error_px": round(float(np.median(dist)), 4),
        "max_error_px": round(float(dist.max()), 4),
        "p95_error_px": round(float(np.percentile(dist, 95)), 4),
        "mean_error_norm_iod": None,
        "rms_error_norm_iod": None,
        "median_error_norm_iod": None,
        "max_error_norm_iod": None,
        "p95_error_norm_iod": None,
    }
    if auto_info:
        err["auto_fallback"] = auto_info
    if iod is not None and iod > 1e-9:
        err["mean_error_norm_iod"] = round(float(dist.mean() / iod), 6)
        err["rms_error_norm_iod"] = round(float(np.sqrt((dist ** 2).mean()) / iod), 6)
        err["median_error_norm_iod"] = round(float(np.median(dist) / iod), 6)
        err["max_error_norm_iod"] = round(float(dist.max() / iod), 6)
        err["p95_error_norm_iod"] = round(float(np.percentile(dist, 95) / iod), 6)
    else:
        err["normalization_note"] = "Interocular distance unavailable; normalized errors are null (pixel errors still reported)."
    if n_matched <= 80:
        err["per_point_error_px"] = [round(float(v), 4) for v in dist]
        err["per_point_error_norm_iod"] = ([round(float(v / iod), 6) for v in dist] if iod and iod > 1e-9 else None)
        if names:
            err["point_names"] = names
    elif names:
        err["point_names"] = names  # names for all matched points; no per-point list for big arrays
    overlay = {
        "ref_pts_common": ref_c,
        "clay_pts_aligned_common": clay_aligned,
        "dist_px": dist,
        "iod_px_common": iod,
        "n_points": n_matched,
        "mean_norm_iod": err["mean_error_norm_iod"],
    }
    return err, overlay


# ---------------------------------------------------------------------------
# Presentation helpers
# ---------------------------------------------------------------------------
def put_text_fit(img, text, org, max_width, color=COL_TEXT, font_scale=0.62, thickness=1, font=cv2.FONT_HERSHEY_SIMPLEX):
    scale = float(font_scale)
    while scale > 0.25:
        (tw, th), base = cv2.getTextSize(text, font, scale, thickness)
        if tw <= max_width:
            break
        scale *= 0.92
    cv2.putText(img, text, org, font, scale, color, thickness, cv2.LINE_AA)
    return scale


def make_panel(img, title, header_h=46, sub=None, header_bg=COL_HEADER):
    H, W = img.shape[:2]
    panel = np.full((H + header_h, W, 3), header_bg, dtype=np.uint8)
    panel[header_h:, :, :] = img
    if sub:
        put_text_fit(panel, title, (14, int(header_h * 0.48)), W - 28, color=COL_TEXT, font_scale=0.58)
        put_text_fit(panel, sub, (14, int(header_h * 0.86)), W - 28, color=COL_TEXT_DIM, font_scale=0.42)
    else:
        put_text_fit(panel, title, (14, int(header_h * 0.68)), W - 28, color=COL_TEXT, font_scale=0.6)
    cv2.line(panel, (0, header_h - 1), (W - 1, header_h - 1), COL_SEP, 1)
    return panel


def side_by_side(ref_img, clay_img, title):
    H, W = ref_img.shape[:2]
    sep = np.full((H, 3, 3), COL_SEP, dtype=np.uint8)
    body = np.hstack([ref_img, sep, clay_img])
    return make_panel(body, title)


def silhouette_vis(ref_mask, clay_mask_aligned):
    H, W = ref_mask.shape[:2]
    r = ref_mask >= 128
    c = clay_mask_aligned
    vis = np.full((H, W, 3), COL_BG, dtype=np.uint8)
    vis[r & c] = COL_SIL_BOTH
    vis[r & (~c)] = COL_REF_ONLY
    vis[(~r) & c] = COL_CLAY_ONLY
    # Thin contour accents for clarity.
    cnt_r, _ = cv2.findContours((r.astype(np.uint8) * 255), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cnt_c, _ = cv2.findContours((c.astype(np.uint8) * 255), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(vis, cnt_r, -1, (40, 40, 190), 1, cv2.LINE_AA)
    cv2.drawContours(vis, cnt_c, -1, (190, 150, 30), 1, cv2.LINE_AA)
    return vis


def landmark_vis(ref_img, clay_aligned_img, overlay):
    blend = cv2.addWeighted(ref_img, 0.55, clay_aligned_img, 0.45, 0)
    vis = (blend.astype(np.float32) * 0.62).astype(np.uint8)
    layer = vis.copy()
    rp = overlay["ref_pts_common"]; cp = overlay["clay_pts_aligned_common"]
    for a, b in zip(rp, cp):
        cv2.line(layer, (int(round(a[0])), int(round(a[1]))), (int(round(b[0])), int(round(b[1]))), COL_LM_CLAY, 1, cv2.LINE_AA)
    vis = cv2.addWeighted(layer, 0.65, vis, 0.35, 0)
    rad = 2 if overlay["n_points"] > 80 else 4
    for p in rp:
        cv2.circle(vis, (int(round(p[0])), int(round(p[1]))), rad, COL_LM_REF, -1, cv2.LINE_AA)
    for p in cp:
        cv2.drawMarker(vis, (int(round(p[0])), int(round(p[1]))), COL_LM_CLAY, cv2.MARKER_CROSS, rad * 3, 1, cv2.LINE_AA)
    return vis


def make_contact_sheet(char, view_records, out_path, summary, landmarks_present):
    """Build a 5-column summary contact sheet from already computed visuals."""
    tile = 384
    label_h = 30
    top_h = 74
    n = len(view_records)
    if n == 0:
        return
    cols = 5
    W = cols * tile
    H = top_h + n * (tile + label_h)
    sheet = np.full((H, W, 3), COL_BG, dtype=np.uint8)
    sheet[:top_h] = COL_HEADER
    put_text_fit(sheet, f"{char} - clay QA contact sheet  (reference | raw clay | 50% aligned overlay | Canny edges | silhouette IoU)",
                 (16, 29), W - 32, color=COL_TEXT, font_scale=0.72)
    lm_txt = ("landmarks: " + (f"mean {summary['mean_landmark_error_norm_iod']:.4f} IOD" if summary.get("mean_landmark_error_norm_iod") is not None else "present, no valid view")
              if landmarks_present else "landmarks: file not present (skipped)")
    sub = (f"mean silhouette IoU={fmt(summary.get('mean_silhouette_iou'), 3)}  |  "
           f"mean Canny F1={fmt(summary.get('mean_edge_f1'), 3)}  |  {lm_txt}  |  geometric QA only, not artistic approval")
    put_text_fit(sheet, sub, (16, 57), W - 32, color=COL_TEXT_DIM, font_scale=0.5)
    names = ["Reference", "Clay (raw frame)", "50% overlay (aligned clay)", "Canny edges", "Silhouette (aligned)"]
    interp = cv2.INTER_AREA
    for row, rec in enumerate(view_records):
        v = rec["view"]
        y0 = top_h + row * (tile + label_h)
        m = rec["metrics"]
        metrics_labels = [
            "",
            "",
            f"scale={fmt(m['alignment'].get('scale'), 3)}  tx={fmt(m['alignment'].get('tx_px'), 1)}px  ty={fmt(m['alignment'].get('ty_px'), 1)}px",
            f"F1={fmt(m['edges'].get('f1'), 3)}  P={fmt(m['edges'].get('precision'), 3)}  R={fmt(m['edges'].get('recall'), 3)}",
            f"IoU={fmt(m['silhouette'].get('iou'), 3)}  Dice={fmt(m['silhouette'].get('dice'), 3)}",
        ]
        for col, im in enumerate(rec["tiles"]):
            x0 = col * tile
            sheet[y0:y0 + tile, x0:x0 + tile] = cv2.resize(im, (tile, tile), interpolation=interp)
            cv2.rectangle(sheet, (x0, y0 + tile), (x0 + tile - 1, y0 + tile + label_h - 1), COL_HEADER, -1)
            txt = f"{v} | {names[col]}"
            if metrics_labels[col]:
                txt += f"  [{metrics_labels[col]}]"
            put_text_fit(sheet, txt, (x0 + 7, y0 + tile + 20), tile - 14, color=COL_TEXT, font_scale=0.5)
            cv2.line(sheet, (x0, y0), (x0, y0 + tile + label_h), COL_SEP, 1)
        cv2.line(sheet, (0, y0 + tile + label_h - 1), (W - 1, y0 + tile + label_h - 1), COL_SEP, 1)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), sheet)


def fmt(v, nd=3):
    if v is None:
        return "n/a"
    try:
        return f"{float(v):.{nd}f}"
    except Exception:
        return str(v)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main(argv):
    args = parse_args(argv)
    t_start = time.time()
    root = Path(__file__).resolve().parents[2]
    char = args.char.strip()
    renders_dir = Path(args.renders).expanduser().resolve()
    out_dir = Path(args.out).expanduser().resolve() if args.out else renders_dir / "compare"
    out_dir.mkdir(parents=True, exist_ok=True)
    refs_root = Path(args.refs).expanduser().resolve()
    work = int(args.work_size)
    if work < 128:
        raise SystemExit("--work-size must be >= 128")
    views = [v.strip() for v in args.views.split(",") if v.strip()]
    json_path = Path(args.json).expanduser().resolve() if args.json else out_dir / "metrics.json"
    contact_path = Path(args.contact_sheet).expanduser().resolve() if args.contact_sheet else out_dir / "contact_sheet.png"
    landmarks_path = Path(args.landmarks).expanduser().resolve() if args.landmarks else (root / "landmarks" / f"{char}.json")

    # Optional render metadata for orientation sanity warnings and provenance.
    render_meta_path = renders_dir / "render_meta.json"
    render_meta = None
    warnings = []
    if render_meta_path.exists():
        try:
            render_meta = json.loads(render_meta_path.read_text(encoding="utf-8"))
        except Exception as exc:
            warnings.append(f"could not parse render_meta.json: {exc}")
    expected_side = {"jay": "right", "sunghoon": "left"}.get(char.lower())
    if render_meta and expected_side:
        got = render_meta.get("side_orientation")
        if got and got != expected_side:
            warnings.append(f"side orientation mismatch: render_meta has {got!r}, reference ref_head_side.png for {char} expects {expected_side!r}; the side IoU/edges will compare opposite profiles")

    # Landmark file (optional, fail soft).
    landmarks_present = landmarks_path.exists()
    landmarks_raw = None
    landmarks_error = None
    if landmarks_present:
        try:
            landmarks_raw = json.loads(landmarks_path.read_text(encoding="utf-8"))
        except Exception as exc:
            landmarks_error = f"failed to parse landmarks JSON: {exc}"
            warnings.append(landmarks_error)
    else:
        warnings.append(f"landmarks file not found: {landmarks_path} (landmark errors skipped; silhouette/edge metrics still computed)")

    # Renders metadata for frame provenance.
    view_records = []
    view_metrics = {}
    missing_views = []
    for view in views:
        ref_path = refs_root / char / f"ref_head_{view}.png"
        clay_path = renders_dir / f"{char}_{view}_clay.png"
        if not ref_path.exists() or not clay_path.exists():
            reason = []
            if not ref_path.exists():
                reason.append(f"missing reference {ref_path}")
            if not clay_path.exists():
                reason.append(f"missing clay render {clay_path}")
            missing_views.append({"view": view, "reason": "; ".join(reason)})
            warnings.append(f"view {view} skipped: " + "; ".join(reason))
            continue
        ref_img = cv2.imread(str(ref_path), cv2.IMREAD_COLOR)
        clay_img = cv2.imread(str(clay_path), cv2.IMREAD_COLOR)
        if ref_img is None or clay_img is None:
            missing_views.append({"view": view, "reason": "image failed to load"})
            warnings.append(f"view {view} skipped: image failed to load")
            continue

        # ---- segment at original resolution ----
        ref_mask, ref_seg_info = segment_reference(ref_img)
        clay_mask, clay_seg_info = segment_clay(clay_img)

        # ---- canonical square canvas (no stretching) ----
        ref_common, ref_mask_common, ref_meta = canonical_square(ref_img, ref_mask, work)
        clay_common, clay_mask_common, clay_meta = canonical_square(clay_img, clay_mask, work)

        # ---- silhouette alignment ----
        align, align_meta = align_silhouette(ref_mask_common, clay_mask_common, work)

        # ---- aligned visuals ----
        ref_border = ref_meta["fill_bgr"]
        border_val = tuple(int(round(x)) for x in ref_border)
        if align is not None:
            M = align["M"]
            clay_aligned = cv2.warpAffine(clay_common, M, (work, work), flags=cv2.INTER_LINEAR,
                                          borderMode=cv2.BORDER_CONSTANT, borderValue=border_val)
            clay_mask_aligned = cv2.warpAffine(clay_mask_common, M, (work, work), flags=cv2.INTER_LINEAR,
                                               borderMode=cv2.BORDER_CONSTANT, borderValue=0) >= 128
            sil_metrics = {
                "iou": round(float(align["iou"]), 6),
                "dice": round(float(align["dice"]), 6),
                "intersection_px": int(align["intersection_px"]),
                "union_px": int(align["union_px"]),
                "ref_area_px": int(align["ref_area_px"]),
                "clay_area_px_aligned": int(align["clay_area_px_aligned"]),
                "ref_area_frac": round(float(align["ref_area_frac"]), 6),
                "clay_area_frac_aligned": round(float(align["clay_area_frac_aligned"]), 6),
                "area_ratio_clay_over_ref": round(float(align["clay_area_px_aligned"] / max(align["ref_area_px"], 1)), 6),
            }
        else:
            clay_aligned = clay_common.copy()
            clay_mask_aligned = clay_mask_common >= 128
            inter = int(np.logical_and(ref_mask_common >= 128, clay_mask_aligned).sum())
            union = int(np.logical_or(ref_mask_common >= 128, clay_mask_aligned).sum())
            sil_metrics = {
                "iou": round(inter / float(union), 6) if union else 0.0,
                "dice": round(2.0 * inter / float(int((ref_mask_common >= 128).sum()) + int(clay_mask_aligned.sum())), 6) if union else 0.0,
                "intersection_px": inter, "union_px": union,
                "ref_area_px": int((ref_mask_common >= 128).sum()),
                "clay_area_px_aligned": int(clay_mask_aligned.sum()),
                "ref_area_frac": round(float((ref_mask_common >= 128).mean()), 6),
                "clay_area_frac_aligned": round(float(clay_mask_aligned.mean()), 6),
                "area_ratio_clay_over_ref": None,
                "note": "alignment failed; reported unaligned overlap on the common canvas",
            }

        # ---- Canny edges on the aligned canvas ----
        edge_metrics, edge_vis = compute_edges(ref_common, clay_aligned, ref_mask_common,
                                               clay_mask_aligned, args.edge_tol, args.edge_low, args.edge_high)

        # ---- landmarks (optional) ----
        lm_metrics = {"status": "landmarks_file_unreadable" if landmarks_present else "landmarks_file_missing"}
        if landmarks_present and landmarks_raw is None:
            lm_metrics["reason"] = landmarks_error or "landmarks JSON could not be parsed"
        lm_overlay = None
        if landmarks_present and landmarks_raw is not None:
            entry, top_data = get_view_entry(landmarks_raw, view)
            lm_metrics, lm_overlay = compare_landmarks_for_view(
                entry, top_data, view, ref_meta, clay_meta, align,
                clay_path=str(clay_path), ref_path=str(ref_path), root=root)

        # ---- per-view visual sheets ----
        title_sbs = f"{char} / {view}  |  LEFT reference: {ref_path.name} ({ref_meta['orig_w']}x{ref_meta['orig_h']})   RIGHT clay: {clay_path.name} ({clay_meta['orig_w']}x{clay_meta['orig_h']}, raw frame)"
        sbs = side_by_side(ref_common, clay_common, title_sbs)
        cv2.imwrite(str(out_dir / f"{view}_side_by_side.png"), sbs)

        # Replace the warped clay's background with the reference background so
        # the 50% blend does not dim the reference background where there is no
        # clay geometry; the subject pixels remain a true 50/50 blend.
        clay_on_ref_bg = clay_aligned.copy()
        if align is not None:
            outside = ~clay_mask_aligned
            clay_on_ref_bg[outside] = ref_common[outside]
        overlay_img = cv2.addWeighted(ref_common, 0.5, clay_on_ref_bg, 0.5, 0.0)
        title_ov = (f"{char} / {view}  |  50% overlay: reference + aligned clay   "
                    f"[scale={fmt(align_meta.get('scale'), 4)}, tx={fmt(align_meta.get('tx_px'), 1)}px, ty={fmt(align_meta.get('ty_px'), 1)}px]")
        cv2.imwrite(str(out_dir / f"{view}_overlay50.png"), make_panel(overlay_img, title_ov))

        title_ed = (f"{char} / {view}  |  Canny edges (blur sigma {EDGE_BLUR_SIGMA}, thresholds {args.edge_low}/{args.edge_high}, tol {args.edge_tol:g}px)   "
                    f"F1={fmt(edge_metrics['f1'], 3)} P={fmt(edge_metrics['precision'], 3)} R={fmt(edge_metrics['recall'], 3)}   "
                    f"[red=ref only, cyan=clay only, white=matched]")
        cv2.imwrite(str(out_dir / f"{view}_edges.png"), make_panel(edge_vis, title_ed))

        sil_vis = silhouette_vis(ref_mask_common, clay_mask_aligned)
        title_sil = (f"{char} / {view}  |  silhouette IoU={fmt(sil_metrics['iou'], 4)} Dice={fmt(sil_metrics['dice'], 4)}   "
                     f"[grey=both, red=reference only, cyan=clay only]")
        cv2.imwrite(str(out_dir / f"{view}_silhouette.png"), make_panel(sil_vis, title_sil))

        if lm_overlay is not None:
            lm_img = landmark_vis(ref_common, clay_on_ref_bg, lm_overlay)
            title_lm = (f"{char} / {view}  |  landmarks: n={lm_overlay['n_points']}   "
                        f"mean={fmt(lm_metrics.get('mean_error_px'), 2)}px ({fmt(lm_metrics.get('mean_error_norm_iod'), 4)} IOD)   "
                        f"RMS={fmt(lm_metrics.get('rms_error_norm_iod'), 4)} IOD   IOD={fmt(lm_metrics.get('interocular_px_common'), 1)}px   "
                        f"[green=ref, magenta=cross aligned clay]")
            cv2.imwrite(str(out_dir / f"{view}_landmarks.png"), make_panel(lm_img, title_lm))

        # ---- record ----
        m = {
            "reference": str(ref_path),
            "clay": str(clay_path),
            "segmentation": {"reference": ref_seg_info, "clay": clay_seg_info},
            "canvas": {"reference": ref_meta, "clay": clay_meta},
            "alignment": align_meta,
            "silhouette": sil_metrics,
            "edges": edge_metrics,
            "landmarks": lm_metrics,
            "artifacts": {
                "side_by_side": f"{view}_side_by_side.png",
                "overlay50": f"{view}_overlay50.png",
                "edges": f"{view}_edges.png",
                "silhouette": f"{view}_silhouette.png",
                **({"landmarks": f"{view}_landmarks.png"} if lm_overlay is not None else {}),
            },
        }
        view_metrics[view] = m
        view_records.append({
            "view": view, "metrics": m,
            "tiles": [ref_common, clay_common, overlay_img, edge_vis, sil_vis],
        })
        log(f"[compare] {char}/{view}: IoU={fmt(sil_metrics['iou'], 3)}  "
            f"edge F1={fmt(edge_metrics['f1'], 3)} (P={fmt(edge_metrics['precision'], 3)} R={fmt(edge_metrics['recall'], 3)})  "
            f"landmarks={lm_metrics.get('status')}"
            + (f" mean={fmt(lm_metrics.get('mean_error_norm_iod'), 4)} IOD" if lm_metrics.get("status") == "ok" else ""),
            quiet=args.quiet)

    if not view_metrics:
        raise SystemExit("compare.py: no views could be compared. Missing reference images and/or clay renders under "
                         f"{refs_root / char} and {renders_dir}. Missing: {missing_views}")

    # ---- summary ----
    ok_lm = {v: m["landmarks"] for v, m in view_metrics.items() if m["landmarks"].get("status") == "ok"}
    summary = {
        "views_evaluated": list(view_metrics.keys()),
        "views_missing": missing_views,
        "mean_silhouette_iou": finite_mean([m["silhouette"]["iou"] for m in view_metrics.values()]),
        "mean_silhouette_dice": finite_mean([m["silhouette"]["dice"] for m in view_metrics.values()]),
        "mean_alignment_scale": finite_mean([m["alignment"].get("scale") for m in view_metrics.values()]),
        "mean_edge_f1": finite_mean([m["edges"]["f1"] for m in view_metrics.values()]),
        "mean_edge_precision": finite_mean([m["edges"]["precision"] for m in view_metrics.values()]),
        "mean_edge_recall": finite_mean([m["edges"]["recall"] for m in view_metrics.values()]),
        "mean_edge_chamfer_px": finite_mean([m["edges"].get("chamfer_mean_px") for m in view_metrics.values()]),
        "landmark_views_evaluated": list(ok_lm.keys()),
        "mean_landmark_error_norm_iod": finite_mean([v.get("mean_error_norm_iod") for v in ok_lm.values()]),
        "mean_landmark_rms_norm_iod": finite_mean([v.get("rms_error_norm_iod") for v in ok_lm.values()]),
        "mean_landmark_error_px": finite_mean([v.get("mean_error_px") for v in ok_lm.values()]),
    }
    # Round summary floats.
    for k, v in list(summary.items()):
        if isinstance(v, float):
            summary[k] = round(v, 6)

    metrics = {
        "tool": "reconstruction/qa/compare.py",
        "created_unix": time.time(),
        "character": char,
        "renders_dir": str(renders_dir),
        "out_dir": str(out_dir),
        "references_root": str(refs_root),
        "work_size": work,
        "alignment_method": {
            "summary": "scale + translation only; contour/silhouette matching (moment init -> multi-start grid -> Nelder-Mead soft-IoU refinement)",
            "reported_iou": "binary silhouette IoU after warping the clay mask with the best scale+translation transform",
            "warp": "p_ref_common = scale * p_clay_common + [tx_px, ty_px]; no rotation, shear or mirror",
            "edge_metric": "Canny on aligned clay and reference in the common canvas; symmetric 2px tolerance; precision=clay edges near ref, recall=ref edges near clay",
        },
        "landmarks_file": {"path": str(landmarks_path), "present": bool(landmarks_present),
                            "parsed": bool(landmarks_raw is not None), "error": landmarks_error,
                            "note": None if landmarks_present else "file not present; landmark errors skipped gracefully"},
        "render_meta_present": bool(render_meta is not None),
        "render_meta_side_orientation": (render_meta or {}).get("side_orientation"),
        "render_meta_frame": (render_meta or {}).get("frame"),
        "warnings": warnings,
        "disclaimer": DISCLAIMER,
        "views": view_metrics,
        "summary": summary,
        "artifacts": {
            "metrics_json": str(json_path),
            "contact_sheet": None if args.no_contact_sheet else str(contact_path),
            "per_view_dir": str(out_dir),
        },
        "elapsed_seconds": round(time.time() - t_start, 2),
    }

    if not args.no_contact_sheet:
        make_contact_sheet(char, view_records, contact_path, summary, landmarks_present)
        metrics["artifacts"]["contact_sheet"] = str(contact_path)

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(to_jsonable(metrics), indent=2), encoding="utf-8")
    log(f"[compare] DONE {char}: views={list(view_metrics)} meanIoU={fmt(summary['mean_silhouette_iou'], 4)} "
        f"meanEdgeF1={fmt(summary['mean_edge_f1'], 4)} meanLandmarkIOD={fmt(summary['mean_landmark_error_norm_iod'], 4)} "
        f"-> {json_path}", quiet=args.quiet)
    if warnings:
        for w in warnings:
            log(f"[compare] note: {w}", quiet=args.quiet)


if __name__ == "__main__":
    argv = sys.argv[1:]
    try:
        main(argv)
    except SystemExit:
        raise
    except Exception as exc:
        import traceback
        traceback.print_exc()
        print(f"[compare] ERROR: {exc}", file=sys.stderr, flush=True)
        sys.exit(1)
