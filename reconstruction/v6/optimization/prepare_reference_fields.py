#!/usr/bin/env python
"""Prepare reference silhouette/edge fields for v6 multi-view optimization and fixed-camera QA.
Uses the local FaceFit BiSeNet parser when available (source workspace); otherwise requires precomputed fields.
Writes reconstruction/v6/optimization/work/fields/{char}_{view}.npz plus previews in work/fields/previews/.
"""
import os, sys, json, argparse
from pathlib import Path
import numpy as np
import cv2
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
V6 = HERE.parent
ROOT = V6.parents[1]
sys.path.insert(0, str(HERE))
import v6_common as C
FF_ROOT = Path(r'F:\jayhooncse\character-production\_scrapped-2026-12-24\blender-model\pixal3d_work\facefit-mpfb')
WORK = HERE / 'work' / 'fields'; WORK.mkdir(parents=True, exist_ok=True)
PREV = WORK / 'previews'; PREV.mkdir(exist_ok=True)

FACE_LABELS = [1, 10, 7, 8, 4, 5, 2, 3, 11, 12, 13]   # skin, nose, ears, eyes, brows, mouth, lips
IGNORE_LABELS = [17, 18, 16, 14, 9]                   # hair, hat/crown, cloth, neck, earring

def clean_face_mask(labels):
    m = np.isin(labels, FACE_LABELS).astype(np.uint8)
    # close small gaps from hair strands/brows and fill interior holes
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)
    m = ndi.binary_fill_holes(m > 0).astype(np.uint8)
    # keep largest component + nearby components > 1.5% of largest (e.g. ears)
    n, lab, stats, cent = cv2.connectedComponentsWithStats(m, 8)
    if n > 1:
        areas = stats[1:, cv2.CC_STAT_AREA]; imax = int(np.argmax(areas)) + 1
        keep = np.zeros_like(m)
        for i in range(1, n):
            if i == imax or stats[i, cv2.CC_STAT_AREA] > 0.015 * stats[imax, cv2.CC_STAT_AREA]:
                keep[lab == i] = 1
        m = keep
    # smooth boundary slightly
    msoft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.1)
    return (msoft > 0.5).astype(np.uint8), msoft

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--char', default='both'); ap.add_argument('--no-parse', action='store_true'); args = ap.parse_args()
    chars = ['jay', 'sunghoon'] if args.char == 'both' else [args.char]
    if not args.no_parse:
        sys.path.insert(0, str(FF_ROOT))
        from facefit import parsing
    for char in chars:
        lm = C.load_landmarks(char)
        for view in C.VIEWS:
            out = WORK / f'{char}_{view}.npz'
            img = cv2.imread(str(C.ref_image_path(char, view)))
            H, W = img.shape[:2]
            pts = lm['views'][view]['points']
            central = [v[:2] for k, v in pts.items() if not (k.startswith('skull') or k.startswith('hairline') or k.startswith('nape'))]
            if args.no_parse and out.exists():
                continue
            labels = parsing.parse(img, np.array(central, float), size=512, scale=2.0, shift_up=0.12)
            face_mask, face_soft = clean_face_mask(labels)
            ignore = np.isin(labels, IGNORE_LABELS)
            # signed distance: negative inside face mask, positive outside
            sdf = (ndi.distance_transform_edt(face_mask == 0) - ndi.distance_transform_edt(face_mask == 1)).astype(np.float32)
            sdf = cv2.GaussianBlur(sdf, (0, 0), 1.0)
            # Canny edge distance field
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 45, 110)
            edt = ndi.distance_transform_edt(edges == 0).astype(np.float32)
            np.savez_compressed(out, labels=labels.astype(np.uint8), face_mask=face_mask.astype(np.uint8), face_soft=face_soft.astype(np.float32),
                                sdf=sdf, ignore=ignore.astype(np.uint8), edge_edt=edt, edges=edges.astype(np.uint8), width=W, height=H)
            # preview: image + face boundary + ignored tint
            vis = img.copy()
            cont, _ = cv2.findContours(face_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(vis, cont, -1, (0, 0, 255), 2)
            vis[ignore] = (0.7 * vis[ignore] + 0.3 * np.array([255, 120, 0])).astype(np.uint8)
            cv2.imwrite(str(PREV / f'{char}_{view}_field.png'), vis)
            print(f'{char} {view}: labels={len(np.unique(labels))} face_px={int(face_mask.sum())} ignore_px={int(ignore.sum())} WxH={W}x{H}')
if __name__ == '__main__':
    main()

