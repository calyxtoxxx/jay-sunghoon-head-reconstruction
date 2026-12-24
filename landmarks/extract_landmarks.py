#!/usr/bin/env python
"""Build landmark datasets + overlays for the Jay and Sunghoon head references.

Inputs
  references/views/<char>/ref_head_{front,threequarter,side,back}.png   (3x head crops)
  landmarks/manual_annotations.json                                    (editable manual coordinates)
  tools/facefit-mpfb/testdata/face_landmarker.task                     (MediaPipe Face Landmarker)

Outputs
  landmarks/<char>.json
  landmarks/overlays/<char>_<view>_grid.png        (base coordinate grid for annotating)
  landmarks/overlays/<char>_<view>_annotated.png   (all points + labels for key landmarks)

Front view central face points are auto-detected with the 478-point MediaPipe Face
Landmarker; everything else is manually annotated from zoomed, gridded crops and
then verified on overlays.  Manual values always override auto values.

Usage
  python extract_landmarks.py                # both characters, JSON + overlays
  python extract_landmarks.py --char jay     # one character
  python extract_landmarks.py --no-overlays  # JSON only
  python extract_landmarks.py --check        # print metrics only
"""
import argparse
import contextlib
import json
import math
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REF = os.path.join(ROOT, "references", "views")
ANNOT_PATH = os.path.join(HERE, "manual_annotations.json")
OVERLAY_DIR = os.path.join(HERE, "overlays")
FACE_LANDMARKER_MODEL = os.path.join(ROOT, "tools", "facefit-mpfb", "testdata", "face_landmarker.task")
MP_CACHE = os.path.join(ROOT, "reconstruction", "facefit")

# --------------------------------------------------------------------------------------
# Character / view configuration
# --------------------------------------------------------------------------------------
CHARACTERS = {
    "jay": {
        "display_name": "Jay",
        "source": {
            "turnaround_image": r"F:\jayhooncse\character-production\flow-output\model-references\selected\jay_model_turnaround.jpg",
            "turnaround_size_px": [2720, 1530],
            "turnaround_layout": "4 views left->right: front, 3/4, side (facing right), back",
            "head_crops": "references/views/jay/ref_head_{front,threequarter,side,back}.png (3x upscales of the turnaround)",
        },
        "views": {
            "front": {
                "image": "references/views/jay/ref_head_front.png",
                "facing": "front",
                "orientation": "viewer-left = subject RIGHT (R); viewer-right = subject LEFT (L)",
                "bbox_meaning": "observed head silhouette incl. hair volume, from topmost hair (skull_top) to chin bottom (chin_menton), and leftmost to rightmost hair extremes (skull_left/skull_right); excludes earrings, neck, clothing and guitar",
            },
            "threequarter": {
                "image": "references/views/jay/ref_head_threequarter.png",
                "facing": "threequarter",
                "orientation": "subject yawed toward viewer-right (~+25-30 deg); viewer-left = subject RIGHT (R); subject's left ear hidden",
                "bbox_meaning": "observed head silhouette incl. hair, top hair to chin bottom, leftmost to rightmost hair extremes; excludes guitar and clothing",
            },
            "side": {
                "image": "references/views/jay/ref_head_side.png",
                "facing": "side-right",
                "orientation": "profile faces RIGHT (+x = anterior); visible side = subject RIGHT side; ear shown is right ear",
                "bbox_meaning": "observed profile silhouette incl. hair: hair top to chin bottom (menton), back hair extreme (skull_back) to nose tip (nose_tip); excludes neck/clothing and stray flyaway wisps",
            },
            "back": {
                "image": "references/views/jay/ref_head_back.png",
                "facing": "back",
                "orientation": "viewer-left = subject LEFT (L); viewer-right = subject RIGHT (R) (mirror of front)",
                "bbox_meaning": "observed back-of-head silhouette incl. hair: top hair to central nape hairline, leftmost to rightmost hair extremes; excludes neck, collar and earrings",
            },
        },
    },
    "sunghoon": {
        "display_name": "Sunghoon",
        "source": {
            "turnaround_image": r"F:\jayhooncse\character-production\flow-output\model-references\selected\sunghoon_model_turnaround.jpg",
            "turnaround_size_px": [2720, 1530],
            "turnaround_layout": "4 views left->right: front, 3/4, side (facing left), back",
            "head_crops": "references/views/sunghoon/ref_head_{front,threequarter,side,back}.png (3x upscales of the turnaround)",
        },
        "views": {
            "front": {
                "image": "references/views/sunghoon/ref_head_front.png",
                "facing": "front",
                "orientation": "viewer-left = subject RIGHT (R); viewer-right = subject LEFT (L)",
                "bbox_meaning": "observed head silhouette incl. hair, from topmost visible hair (skull_top, in front of crown) to chin bottom (chin_menton), leftmost to rightmost hair extremes; EXCLUDES the crown and clothing",
            },
            "threequarter": {
                "image": "references/views/sunghoon/ref_head_threequarter.png",
                "facing": "threequarter",
                "orientation": "subject yawed toward viewer-left (~-25-30 deg); viewer-left = subject RIGHT (R); visible ear on viewer-right is subject's LEFT ear",
                "bbox_meaning": "observed head silhouette incl. hair, top visible hair (skull_top; crown excluded) to chin bottom, leftmost to rightmost hair/cheek extremes; excludes crown and clothing",
            },
            "side": {
                "image": "references/views/sunghoon/ref_head_side.png",
                "facing": "side-left",
                "orientation": "profile faces LEFT (-x = anterior); visible side = subject LEFT side; ear shown is left ear",
                "bbox_meaning": "observed profile silhouette incl. hair: top visible hair (skull_top; crown covers vertex) to chin bottom (menton), back hair extreme (skull_back) to nose tip (nose_tip); excludes crown, neck and clothing",
            },
            "back": {
                "image": "references/views/sunghoon/ref_head_back.png",
                "facing": "back",
                "orientation": "viewer-left = subject LEFT (L); viewer-right = subject RIGHT (R) (mirror of front)",
                "bbox_meaning": "observed back-of-head silhouette incl. hair: topmost visible hair below crown band (skull_top; crown covers vertex) to central nape hairline, leftmost to rightmost hair extremes; excludes crown, neck and clothing",
            },
        },
    },
}

# MediaPipe Face Landmarker (478 pts incl. iris) indices used for front-view auto landmarks.
AUTO_FRONT = {
    "glabella": 9,
    "eye_center_R": 468, "eye_center_L": 473,
    "eye_inner_R": 133, "eye_outer_R": 33, "eye_upper_lid_R": 159, "eye_lower_lid_R": 145,
    "eye_inner_L": 362, "eye_outer_L": 263, "eye_upper_lid_L": 386, "eye_lower_lid_L": 374,
    "nose_nasion": 168, "nose_bridge_mid": 6, "nose_tip": 4,
    "nose_alar_R": 98, "nose_alar_L": 327, "nostril_bottom_R": 97, "nostril_bottom_L": 326,
    "nose_subnasale": 2,
    "mouth_corner_R": 61, "mouth_corner_L": 291,
    "cupid_bow_R": 37, "lip_upper_top_center": 0, "cupid_bow_L": 267,
    "lip_seam_center": 13, "lip_lower_bottom_center": 17,
    "chin_menton": 152,
}
AUTO_DESC = {
    "glabella": "between the brows on midline",
    "eye_center_R": "right iris centre (refine_landmarks iris)", "eye_center_L": "left iris centre (refine_landmarks iris)",
    "eye_inner_R": "right medial canthus", "eye_outer_R": "right lateral canthus",
    "eye_upper_lid_R": "right upper eyelid margin above iris", "eye_lower_lid_R": "right lower eyelid margin below iris",
    "eye_inner_L": "left medial canthus", "eye_outer_L": "left lateral canthus",
    "eye_upper_lid_L": "left upper eyelid margin above iris", "eye_lower_lid_L": "left lower eyelid margin below iris",
    "nose_nasion": "nasal root / soft-tissue nasion", "nose_bridge_mid": "mid dorsum", "nose_tip": "pronasale (MP #4)",
    "nose_alar_R": "right alar outer point", "nose_alar_L": "left alar outer point",
    "nostril_bottom_R": "right nostril lower margin", "nostril_bottom_L": "left nostril lower margin",
    "nose_subnasale": "columella base / subnasale",
    "mouth_corner_R": "right oral commissure", "mouth_corner_L": "left oral commissure",
    "cupid_bow_R": "right Cupid's bow peak", "lip_upper_top_center": "upper vermilion top at midline (dip between peaks)",
    "cupid_bow_L": "left Cupid's bow peak", "lip_seam_center": "oral fissure at midline",
    "lip_lower_bottom_center": "lowest point of lower vermilion at midline", "chin_menton": "lowest point of chin (soft-tissue menton)",
}

# Short label sets drawn on the full-view annotated overlays (all points are still plotted as dots).
KEY_LABELS = {
    "front": ["skull_top", "skull_top_est", "skull_left", "skull_right", "hairline_center", "hairline_R", "hairline_L",
              "glabella", "brow_peak_upper_R", "brow_tail_R", "brow_peak_upper_L", "brow_tail_L",
              "eye_outer_R", "eye_center_R", "eye_lower_lid_R", "eye_inner_R", "eye_inner_L", "eye_center_L", "eye_outer_L",
              "nose_nasion", "nose_bridge_mid", "nose_tip", "nose_alar_R", "nose_alar_L", "nose_subnasale",
              "mouth_corner_R", "lip_upper_top_center", "lip_seam_center", "lip_lower_bottom_center", "mouth_corner_L",
              "chin_pogonion", "chin_menton", "jaw_gonion_R", "jaw_gonion_L", "ear_top_R", "ear_lobe_R", "ear_top_L", "ear_lobe_L"],
    "threequarter": ["skull_top", "skull_top_est", "skull_left", "skull_right", "hairline_center", "hairline_R", "hairline_L",
                     "glabella", "brow_peak_upper_R", "brow_outer_upper_R", "brow_peak_upper_L", "brow_tail_L",
                     "eye_outer_R", "eye_center_R", "eye_inner_R", "eye_inner_L", "eye_center_L", "eye_outer_L",
                     "nose_nasion", "nose_bridge_mid", "nose_tip", "nose_alar_R", "nose_alar_L", "nose_subnasale",
                     "mouth_corner_R", "lip_upper_top_center", "lip_seam_center", "lip_lower_bottom_center", "mouth_corner_L",
                     "chin_pogonion", "chin_menton", "jaw_gonion_R", "jaw_gonion_L", "ear_top_R", "ear_lobe_R", "ear_top_L", "ear_lobe_L"],
    "side": ["skull_top", "skull_top_est", "skull_front", "skull_back", "skull_back_est", "nape_hairline", "glabella",
             "brow_peak_upper", "brow_peak_lower", "brow_tail",
             "eye_outer", "eye_center", "eye_inner", "eye_upper_lid", "eye_lower_lid",
             "nose_nasion", "nose_bridge_mid", "nose_tip", "nose_subnasale", "nostril_posterior", "nostril_anterior",
             "mouth_corner", "lip_upper_top_center", "lip_seam_center", "lip_lower_bottom_center",
             "chin_pogonion", "chin_menton", "jaw_gonion", "ear_top", "ear_outer", "ear_tragus", "ear_lobe"],
    "back": ["skull_top", "skull_top_est", "skull_left", "skull_right", "crown_center", "occiput_center",
             "nape_hairline_center", "nape_hairline_left", "nape_hairline_right", "ear_top_L", "ear_lobe_L", "ear_top_R", "ear_lobe_R"],
}

GROUP_PREFIXES = [
    ("skull", ("skull", "crown", "occiput", "nape", "hairline")),
    ("brow", ("brow",)),
    ("eye", ("eye", "glabella")),
    ("nose", ("nose", "nostril")),
    ("mouth", ("mouth", "lip", "cupid")),
    ("chin", ("chin", "jaw")),
    ("ear", ("ear",)),
]
GROUP_COLORS_BGR = {
    "skull": (0, 225, 255),   # yellow
    "brow": (60, 90, 255),    # orange-red
    "eye": (255, 255, 0),     # cyan
    "nose": (60, 255, 60),    # green
    "mouth": (255, 60, 255),  # magenta
    "chin": (40, 40, 255),    # red
    "ear": (255, 150, 40),    # azure
}


def group_of(name):
    for g, prefixes in GROUP_PREFIXES:
        if name.startswith(prefixes):
            return g
    return "skull"


# --------------------------------------------------------------------------------------
# MediaPipe detection (front view) with cache fallback
# --------------------------------------------------------------------------------------
def run_face_landmarker(image_path):
    """Return 478 [x,y,z] pixel landmarks or None. Suppresses C++ logging to stderr."""
    if not os.path.isfile(FACE_LANDMARKER_MODEL):
        return None, "model file missing"
    saved_fd = None
    try:
        import mediapipe as mp
        from mediapipe.tasks.python import vision, BaseOptions
        try:
            saved_fd = os.dup(2)
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, 2)
            os.close(devnull)
        except Exception:
            saved_fd = None
        opts = vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=FACE_LANDMARKER_MODEL, delegate=BaseOptions.Delegate.CPU),
            num_faces=1)
        with vision.FaceLandmarker.create_from_options(opts) as det:
            img = mp.Image.create_from_file(image_path)
            res = det.detect(img)
        if not res.face_landmarks:
            return None, "no face detected"
        pts = [[p.x * img.width, p.y * img.height, p.z * img.width] for p in res.face_landmarks[0]]
        return pts, None
    except Exception as e:  # pragma: no cover - environment dependent
        return None, repr(e)
    finally:
        if saved_fd is not None:
            try:
                os.dup2(saved_fd, 2)
                os.close(saved_fd)
            except Exception:
                pass


def auto_front_points(char, image_path, w, h):
    """MediaPipe 478 landmarks for the front crop (live detection, else cached JSON fallback)."""
    pts, err = run_face_landmarker(image_path)
    source = "MediaPipe Face Landmarker (face_landmarker.task), 478 landmarks incl. iris"
    if pts is None:
        cache = os.path.join(MP_CACHE, char, "ref_landmarks.json")
        if os.path.isfile(cache):
            d = json.load(open(cache, "r", encoding="utf-8"))
            if int(d.get("width", 0)) == w and int(d.get("height", 0)) == h and len(d.get("landmarks_px", [])) >= 478:
                pts = d["landmarks_px"]
                source = "MediaPipe Face Landmarker cached output (%s); live run failed: %s" % (
                    os.path.relpath(cache, ROOT), err)
        if pts is None:
            raise RuntimeError("MediaPipe detection failed for %s: %s" % (image_path, err))
    if len(pts) < 478:
        raise RuntimeError("MediaPipe returned %d landmarks (need 478)" % len(pts))
    return pts, source


# --------------------------------------------------------------------------------------
# Dataset assembly
# --------------------------------------------------------------------------------------
def build_view(char, view, cfg, annot, mp_cache):
    vcfg = cfg["views"][view]
    img_path = os.path.join(ROOT, vcfg["image"])
    img = cv2.imread(img_path, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(img_path)
    h, w = img.shape[:2]
    a = (annot.get("views") or annot).get(view, {})
    manual = a.get("manual", {})
    overrides = a.get("overrides", {}) if view == "front" else {}
    meta_in = a.get("meta", {})

    points, meta = {}, {}
    auto_source = None
    if view == "front":
        if "mp" not in mp_cache:
            mp_cache["mp"] = auto_front_points(char, img_path, w, h)
        mp_pts, auto_source = mp_cache["mp"]
        for name, idx in AUTO_FRONT.items():
            x, y = mp_pts[idx][0], mp_pts[idx][1]
            note = "MP #%d %s" % (idx, AUTO_DESC.get(name, ""))
            if name in overrides:
                ov = overrides[name]
                points[name] = [round(float(ov["xy"][0]), 1), round(float(ov["xy"][1]), 1)]
                meta[name] = {"method": "manual-corrected-auto", "confidence": ov.get("confidence", "high"),
                              "status": ov.get("status", "visible"),
                              "note": "auto MP #%d was (%.1f, %.1f); corrected: %s" % (idx, x, y, ov.get("note", ""))}
            else:
                points[name] = [round(float(x), 1), round(float(y), 1)]
                conf, status, extra = ("high", "visible", "")
                if name in meta_in:
                    conf, status, extra = meta_in[name][0], meta_in[name][1], meta_in[name][2]
                meta[name] = {"method": "auto-facemesh", "confidence": conf, "status": status,
                              "note": (note + (". " + extra if extra else "")).strip()}
    for name, xy in manual.items():
        points[name] = [round(float(xy[0]), 1), round(float(xy[1]), 1)]
        if name in meta_in:
            conf, status, extra = meta_in[name][0], meta_in[name][1], meta_in[name][2]
        else:
            conf, status, extra = "high", "visible", ""
        meta[name] = {"method": "manual", "confidence": conf, "status": status, "note": extra}
    # keep meta in same order as points
    meta = {k: meta[k] for k in points}

    # bbox from observed silhouette landmarks
    P = points
    if view in ("front", "threequarter"):
        bbox = [P["skull_left"][0], P["skull_top"][1], P["skull_right"][0], P["chin_menton"][1]]
    elif view == "side":
        # facing right (Jay): anterior = +x; facing left (Sunghoon): anterior = -x -> sort x
        bbox = [min(P["skull_back"][0], P["nose_tip"][0]), P["skull_top"][1], max(P["skull_back"][0], P["nose_tip"][0]), P["chin_menton"][1]]
    else:
        bbox = [P["skull_left"][0], P["skull_top"][1], P["skull_right"][0], P["nape_hairline_center"][1]]
    bbox = [round(float(v), 1) for v in bbox]

    occluded = [k for k, m in meta.items() if m["status"] != "visible"]
    view_out = {
        "image": vcfg["image"],
        "width": w,
        "height": h,
        "facing": vcfg["facing"],
        "orientation": vcfg["orientation"],
        "bbox": bbox,
        "bbox_meaning": vcfg["bbox_meaning"],
        "point_count": len(points),
        "points": points,
        "point_meta": meta,
        "occluded_or_approximate_points": occluded,
        "consistency_notes": a.get("consistency_notes", []),
    }
    if view == "front":
        view_out["auto_source"] = auto_source
    return view_out, img


# --------------------------------------------------------------------------------------
# Geometry / metrics
# --------------------------------------------------------------------------------------
def dist(a, b):
    return float(math.hypot(a[0] - b[0], a[1] - b[1]))


def angle_at(vertex, a, b):
    v1 = np.array(a, float) - np.array(vertex, float)
    v2 = np.array(b, float) - np.array(vertex, float)
    n1, n2 = np.linalg.norm(v1), np.linalg.norm(v2)
    if n1 == 0 or n2 == 0:
        return None
    c = float(np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0))
    return math.degrees(math.acos(c))


def r1(x):
    return round(float(x), 2)


def compute_metrics(char, views):
    out = {}
    f = views["front"]["points"]
    s = views["side"]["points"]
    t = views["threequarter"]["points"]
    b = views["back"]["points"]
    facing_side = views["side"]["facing"]
    sgn = 1.0 if facing_side == "side-right" else -1.0   # +x direction = anterior

    # ---------------- front ----------------
    head_h = f["chin_menton"][1] - f["skull_top"][1]
    head_w = f["skull_right"][0] - f["skull_left"][0]
    face_h = f["chin_menton"][1] - f["hairline_center"][1]          # visible trichion -> menton
    skull_w_est = f["skull_right_est"][0] - f["skull_left_est"][0]
    iod = dist(f["eye_center_R"], f["eye_center_L"])
    ew_R = dist(f["eye_outer_R"], f["eye_inner_R"])
    ew_L = dist(f["eye_outer_L"], f["eye_inner_L"])
    eh_R = dist(f["eye_upper_lid_R"], f["eye_lower_lid_R"])
    eh_L = dist(f["eye_upper_lid_L"], f["eye_lower_lid_L"])
    intercanthal = dist(f["eye_inner_R"], f["eye_inner_L"])
    outercanthal = dist(f["eye_outer_R"], f["eye_outer_L"])
    mouth_w = dist(f["mouth_corner_R"], f["mouth_corner_L"])
    nose_w = dist(f["nose_alar_R"], f["nose_alar_L"])
    nose_len_front = dist(f["nose_nasion"], f["nose_tip"])
    bridge_mid_dev = abs(0.5 * (f["nose_nasion"][0] + f["nose_tip"][0]) - f["nose_bridge_mid"][0])
    philtrum = dist(f["nose_subnasale"], f["lip_upper_top_center"])
    upper_lip = dist(f["lip_upper_top_center"], f["lip_seam_center"])
    lower_lip = dist(f["lip_seam_center"], f["lip_lower_bottom_center"])
    chin_h = dist(f["lip_lower_bottom_center"], f["chin_menton"])
    lower_face = f["chin_menton"][1] - f["nose_subnasale"][1]
    upper_third = f["glabella"][1] - f["hairline_center"][1]
    middle_third = f["nose_subnasale"][1] - f["glabella"][1]
    lower_third = f["chin_menton"][1] - f["nose_subnasale"][1]
    upper_third_n = f["nose_nasion"][1] - f["hairline_center"][1]
    middle_third_n = f["nose_subnasale"][1] - f["nose_nasion"][1]
    thirds_sum = upper_third + middle_third + lower_third
    brow_len_R = dist(f["brow_inner_lower_R"], f["brow_peak_lower_R"]) + dist(f["brow_peak_lower_R"], f["brow_outer_lower_R"]) + dist(f["brow_outer_lower_R"], f["brow_tail_R"])
    brow_len_L = dist(f["brow_inner_lower_L"], f["brow_peak_lower_L"]) + dist(f["brow_peak_lower_L"], f["brow_outer_lower_L"]) + dist(f["brow_outer_lower_L"], f["brow_tail_L"])
    brow_thick_peak_R = dist(f["brow_peak_upper_R"], f["brow_peak_lower_R"])
    brow_thick_peak_L = dist(f["brow_peak_upper_L"], f["brow_peak_lower_L"])
    brow_thick_inner_R = dist(f["brow_inner_upper_R"], f["brow_inner_lower_R"])
    brow_thick_inner_L = dist(f["brow_inner_upper_L"], f["brow_inner_lower_L"])
    brow_eye_gap_R = f["eye_upper_lid_R"][1] - f["brow_peak_lower_R"][1]
    brow_eye_gap_L = f["eye_upper_lid_L"][1] - f["brow_peak_lower_L"][1]
    ear_h_R = f["ear_lobe_R"][1] - f["ear_top_R"][1]
    ear_h_L = f["ear_lobe_L"][1] - f["ear_top_L"][1]
    mid_x = float(np.mean([f["eye_center_R"][0], f["eye_center_L"][0], f["nose_subnasale"][0], f["chin_menton"][0]]))
    front = {
        "head_bbox_px": views["front"]["bbox"],
        "head_height_px": r1(head_h),
        "head_width_px": r1(head_w),
        "head_width_over_height": r1(head_w / head_h),
        "head_height_over_width": r1(head_h / head_w),
        "skull_width_est_px": r1(skull_w_est),
        "face_height_trichion_to_menton_px": r1(face_h),
        "face_height_over_head_height": r1(face_h / head_h),
        "interocular_px": r1(iod),
        "interocular_over_head_height": r1(iod / head_h),
        "interocular_over_head_width": r1(iod / head_w),
        "head_height_over_interocular": r1(head_h / iod),
        "eye_width_R_px": r1(ew_R), "eye_width_L_px": r1(ew_L), "eye_width_mean_px": r1(0.5 * (ew_R + ew_L)),
        "eye_width_over_interocular": r1(0.5 * (ew_R + ew_L) / iod),
        "eye_height_R_px": r1(eh_R), "eye_height_L_px": r1(eh_L),
        "eye_aspect_R": r1(eh_R / ew_R), "eye_aspect_L": r1(eh_L / ew_L),
        "intercanthal_px": r1(intercanthal),
        "intercanthal_over_interocular": r1(intercanthal / iod),
        "intercanthal_over_eye_width": r1(intercanthal / (0.5 * (ew_R + ew_L))),
        "outer_canthal_px": r1(outercanthal),
        "eye_spacing_ratio_interocular_over_eye_width": r1(iod / (0.5 * (ew_R + ew_L))),
        "face_thirds": {
            "method": "vertical (y) spans; upper = trichion->glabella, middle = glabella->subnasale, lower = subnasale->menton",
            "upper_trichion_glabella_px": r1(upper_third),
            "middle_glabella_subnasale_px": r1(middle_third),
            "lower_subnasale_menton_px": r1(lower_third),
            "shares_pct": [r1(100 * upper_third / thirds_sum), r1(100 * middle_third / thirds_sum), r1(100 * lower_third / thirds_sum)],
            "upper_over_middle": r1(upper_third / middle_third),
            "middle_over_lower": r1(middle_third / lower_third),
            "variant_nasion_upper_trichion_nasion_px": r1(upper_third_n),
            "variant_nasion_middle_nasion_subnasale_px": r1(middle_third_n),
            "variant_shares_pct": [r1(100 * upper_third_n / thirds_sum), r1(100 * middle_third_n / thirds_sum), r1(100 * lower_third / thirds_sum)],
        },
        "lower_face_breakdown": {
            "subnasale_to_seam_px": r1(upper_lip + philtrum),
            "philtrum_px": r1(philtrum), "upper_lip_height_px": r1(upper_lip), "lower_lip_height_px": r1(lower_lip),
            "lower_lip_to_menton_px": r1(chin_h),
            "upper_lip_over_lower_lip": r1(upper_lip / lower_lip),
            "upper_lip_share_of_subnasale_menton_pct": r1(100 * (upper_lip + philtrum) / lower_face),
            "lower_lip_share_pct": r1(100 * lower_lip / lower_face),
            "chin_share_pct": r1(100 * chin_h / lower_face),
            "lower_face_height_subnasale_menton_px": r1(lower_face),
        },
        "mouth_width_px": r1(mouth_w),
        "nose_width_px": r1(nose_w),
        "mouth_width_over_nose_width": r1(mouth_w / nose_w),
        "mouth_width_over_interocular": r1(mouth_w / iod),
        "nose_width_over_interocular": r1(nose_w / iod),
        "mouth_width_over_head_width": r1(mouth_w / head_w),
        "nose_width_over_head_width": r1(nose_w / head_w),
        "mouth_width_over_face_height": r1(mouth_w / face_h),
        "nose_length_front_px": r1(nose_len_front),
        "nose_length_over_interocular": r1(nose_len_front / iod),
        "nose_bridge_mid_midline_dev_px": r1(bridge_mid_dev),
        "mouth_width_over_lower_face_height": r1(mouth_w / lower_face),
        "brow": {
            "length_lower_contour_R_px": r1(brow_len_R), "length_lower_contour_L_px": r1(brow_len_L),
            "thickness_peak_R_px": r1(brow_thick_peak_R), "thickness_peak_L_px": r1(brow_thick_peak_L),
            "thickness_inner_R_px": r1(brow_thick_inner_R), "thickness_inner_L_px": r1(brow_thick_inner_L),
            "brow_to_upper_lid_gap_R_px": r1(brow_eye_gap_R), "brow_to_upper_lid_gap_L_px": r1(brow_eye_gap_L),
            "brow_length_over_interocular": r1(0.5 * (brow_len_R + brow_len_L) / iod),
        },
        "ear_height_front_R_px": r1(ear_h_R), "ear_height_front_L_px": r1(ear_h_L),
        "symmetry": {
            "facial_midline_x_px": r1(mid_x),
            "eye_centers_vertical_diff_px": r1(abs(f["eye_center_L"][1] - f["eye_center_R"][1])),
            "iris_R_offset_from_midline_px": r1(mid_x - f["eye_center_R"][0]),
            "iris_L_offset_from_midline_px": r1(f["eye_center_L"][0] - mid_x),
            "mouth_corner_R_offset_px": r1(mid_x - f["mouth_corner_R"][0]),
            "mouth_corner_L_offset_px": r1(f["mouth_corner_L"][0] - mid_x),
            "mouth_corners_vertical_diff_px": r1(abs(f["mouth_corner_L"][1] - f["mouth_corner_R"][1])),
            "gonion_R_offset_px": r1(mid_x - f["jaw_gonion_R"][0]),
            "gonion_L_offset_px": r1(f["jaw_gonion_L"][0] - mid_x),
        },
    }
    out["front"] = front

    # ---------------- side ----------------
    side_head_h = s["chin_menton"][1] - s["skull_top"][1]
    depth_total = sgn * (s["nose_tip"][0] - s["skull_back"][0])
    depth_hair_front = sgn * (s["skull_front"][0] - s["skull_back"][0])
    depth_bony = sgn * (s["skull_front"][0] - s["skull_back_est"][0])
    nasal_proj = sgn * (s["nose_tip"][0] - s["nose_nasion"][0])
    nasal_len_side = dist(s["nose_nasion"], s["nose_bridge_mid"]) + dist(s["nose_bridge_mid"], s["nose_tip"])
    nose_height_side = s["nose_tip"][1] - s["nose_nasion"][1]
    upper_lip_proj = sgn * (s["lip_upper_top_center"][0] - s["nose_subnasale"][0])
    lower_lip_proj = sgn * (s["lip_lower_bottom_center"][0] - s["nose_subnasale"][0])
    pogonion_proj = sgn * (s["chin_pogonion"][0] - s["nose_subnasale"][0])
    pogonion_to_nasion = sgn * (s["chin_pogonion"][0] - s["nose_nasion"][0])
    upper_lip_prot = sgn * (s["lip_upper_top_center"][0] - s["nose_subnasale"][0])
    ear_h_side = s["ear_lobe"][1] - s["ear_top"][1]
    ear_w_side = sgn * (s["ear_tragus"][0] - s["ear_outer"][0])
    nf_angle = angle_at(s["nose_nasion"], s["glabella"], s["nose_tip"])
    nl_angle = angle_at(s["nose_subnasale"], s["nose_tip"], s["lip_upper_top_center"])
    conv_angle = angle_at(s["nose_subnasale"], s["glabella"], s["chin_pogonion"])
    side = {
        "head_bbox_px": views["side"]["bbox"],
        "head_height_side_px": r1(side_head_h),
        "head_height_side_over_front": r1(side_head_h / head_h),
        "head_depth_total_px": r1(depth_total),
        "head_depth_total_over_head_height": r1(depth_total / side_head_h),
        "head_depth_hair_back_to_forehead_px": r1(depth_hair_front),
        "head_depth_bony_est_px": r1(depth_bony),
        "cranium_depth_hair_over_head_height": r1(depth_hair_front / side_head_h),
        "profile_face_height_forehead_top_to_menton_px": r1(s["chin_menton"][1] - s["skull_front"][1]),
        "nasal_projection_px": r1(nasal_proj),
        "nasal_projection_over_head_depth": r1(nasal_proj / depth_total),
        "nasal_length_side_px": r1(nasal_len_side),
        "nose_height_nasion_to_tip_vertical_px": r1(nose_height_side),
        "nose_projection_over_nose_height": r1(nasal_proj / nose_height_side),
        "nasofrontal_angle_deg": r1(nf_angle) if nf_angle is not None else None,
        "nasolabial_angle_deg": r1(nl_angle) if nl_angle is not None else None,
        "facial_convexity_angle_glabella_subnasale_pogonion_deg": r1(conv_angle) if conv_angle is not None else None,
        "chin_pogonion_vs_lower_vermilion_bottom_px": r1(sgn * (s["chin_pogonion"][0] - s["lip_lower_bottom_center"][0])),
        "chin_pogonion_vs_upper_vermilion_top_px": r1(sgn * (s["chin_pogonion"][0] - s["lip_upper_top_center"][0])),
        "lower_vermilion_bottom_minus_upper_vermilion_top_px": r1(sgn * (s["lip_lower_bottom_center"][0] - s["lip_upper_top_center"][0])),
        "upper_lip_projection_from_subnasale_px": r1(upper_lip_proj),
        "lower_lip_projection_from_subnasale_px": r1(lower_lip_proj),
        "pogonion_projection_from_subnasale_px": r1(pogonion_proj),
        "pogonion_to_nasion_projection_px": r1(pogonion_to_nasion),
        "pogonion_projection_over_nasal_projection": r1(pogonion_proj / nasal_proj),
        "ear_height_px": r1(ear_h_side),
        "ear_width_px": r1(ear_w_side),
        "ear_height_over_width": r1(ear_h_side / ear_w_side),
        "ear_top_below_brow_peak_px": r1(s["ear_top"][1] - s["brow_peak_upper"][1]),
        "ear_top_over_eye_center_y_px": r1(s["ear_top"][1] - s["eye_center"][1]),
        "ear_lobe_over_subnasale_y_px": r1(s["ear_lobe"][1] - s["nose_subnasale"][1]),
        "ear_front_attach_behind_nasion_px": r1(sgn * (s["nose_nasion"][0] - s["ear_tragus"][0])),
        "nape_hairline_to_menton_y_px": r1(s["chin_menton"][1] - s["nape_hairline"][1]),
    }
    out["side"] = side

    # ---------------- threequarter ----------------
    tq_head_h = t["chin_menton"][1] - t["skull_top"][1]
    tq_head_w = t["skull_right"][0] - t["skull_left"][0]
    tq_iod = dist(t["eye_center_R"], t["eye_center_L"])
    yaw_est = math.degrees(math.acos(max(-1.0, min(1.0, tq_iod / iod))))
    tq = {
        "head_bbox_px": views["threequarter"]["bbox"],
        "head_height_px": r1(tq_head_h),
        "head_height_over_front_head_height": r1(tq_head_h / head_h),
        "head_width_px": r1(tq_head_w),
        "head_width_over_front_head_width": r1(tq_head_w / head_w),
        "interocular_projected_px": r1(tq_iod),
        "interocular_projected_over_front_interocular": r1(tq_iod / iod),
        "apparent_yaw_deg_from_interocular_ratio": r1(yaw_est),
        "eye_width_R_px": r1(dist(t["eye_outer_R"], t["eye_inner_R"])),
        "eye_width_L_px": r1(dist(t["eye_outer_L"], t["eye_inner_L"])),
        "eye_width_R_over_L": r1(dist(t["eye_outer_R"], t["eye_inner_R"]) / dist(t["eye_outer_L"], t["eye_inner_L"])),
        "mouth_width_projected_px": r1(dist(t["mouth_corner_R"], t["mouth_corner_L"])),
        "mouth_width_projected_over_front_mouth_width": r1(dist(t["mouth_corner_R"], t["mouth_corner_L"]) / mouth_w),
        "nose_width_projected_px": r1(dist(t["nose_alar_R"], t["nose_alar_L"])),
        "nose_width_projected_over_front_nose_width": r1(dist(t["nose_alar_R"], t["nose_alar_L"]) / nose_w),
        "face_height_trichion_to_menton_px": r1(t["chin_menton"][1] - t["hairline_center"][1]),
        "foreshortening_note": "x-distances are foreshortened by yaw; apparent yaw from projected/front interocular ratio (cos yaw = ratio).",
    }
    out["threequarter"] = tq

    # ---------------- back ----------------
    bk_head_h = b["nape_hairline_center"][1] - b["skull_top"][1]
    bk_head_w = b["skull_right"][0] - b["skull_left"][0]
    back = {
        "head_bbox_px": views["back"]["bbox"],
        "hair_top_to_central_nape_hairline_px": r1(bk_head_h),
        "hair_width_px": r1(bk_head_w),
        "hair_width_over_height": r1(bk_head_w / bk_head_h),
        "hair_width_over_front_head_width": r1(bk_head_w / head_w),
        "hair_top_to_nape_hairline_over_front_head_height": r1(bk_head_h / head_h),
        "crown_center_px_from_top": r1(b["crown_center"][1] - b["skull_top"][1]),
        "nape_hairline_center_minus_left_y_px": r1(b["nape_hairline_center"][1] - b["nape_hairline_left"][1]),
        "nape_hairline_center_minus_right_y_px": r1(b["nape_hairline_center"][1] - b["nape_hairline_right"][1]),
        "ear_outer_span_px": r1(b["ear_outer_R"][0] - b["ear_outer_L"][0]),
        "ear_top_L_minus_R_px": [r1(b["ear_top_L"][0] - b["ear_top_R"][0]), r1(b["ear_top_L"][1] - b["ear_top_R"][1])],
        "ear_lobe_L_minus_R_px": [r1(b["ear_lobe_L"][0] - b["ear_lobe_R"][0]), r1(b["ear_lobe_L"][1] - b["ear_lobe_R"][1])],
        "height_note": "hair_top_to_central_nape_hairline_y is NOT full head height: hairline/vertex may be covered by a crown (Sunghoon) or by the collar (both); compare hair_top_to_nape_hairline_over_front_head_height with that caveat.",
        "symmetry_note": "back view is the head rotated ~180 deg; left/right extremes and ear heights differ by a few px (pose/hair), not a mirror copy.",
    }
    out["back"] = back

    # ---------------- normalized (front, ratios useful for 3D reconstruction) ----------------
    lengths = {
        "interocular": iod, "eye_width_mean": 0.5 * (ew_R + ew_L), "intercanthal": intercanthal, "outer_canthal": outercanthal,
        "nose_width_alar": nose_w, "mouth_width": mouth_w, "nose_length_nasion_tip": nose_len_front,
        "philtrum": philtrum, "upper_lip_height": upper_lip, "lower_lip_height": lower_lip, "chin_lower_lip_to_menton": chin_h,
        "lower_face_subnasale_to_menton": lower_face, "face_height_trichion_to_menton": face_h,
        "upper_third_trichion_to_glabella": upper_third, "middle_third_glabella_to_subnasale": middle_third,
        "brow_length_mean": 0.5 * (brow_len_R + brow_len_L), "ear_height_mean": 0.5 * (ear_h_R + ear_h_L),
        "head_height": head_h, "head_width_hair": head_w,
    }
    side_lengths = {
        "head_depth_total": depth_total, "head_depth_hair_back_to_forehead": depth_hair_front,
        "nasal_projection": nasal_proj, "nasal_length_side": nasal_len_side,
        "upper_lip_projection": upper_lip_proj, "pogonion_projection": pogonion_proj,
        "ear_height": ear_h_side, "ear_width": ear_w_side, "head_height_side": side_head_h,
    }
    out["normalized"] = {
        "description": "front-view lengths divided by head height (hair-top to menton) and by interocular distance; side lengths by side head height and front interocular.",
        "front_by_head_height": {k: r1(v / head_h) for k, v in lengths.items()},
        "front_by_interocular": {k: r1(v / iod) for k, v in lengths.items()},
        "side_by_head_height": {k: r1(v / side_head_h) for k, v in side_lengths.items()},
        "side_by_front_interocular": {k: r1(v / iod) for k, v in side_lengths.items()},
    }
    out["cross_view_consistency"] = {
        "head_height_front_px": r1(head_h), "head_height_side_px": r1(side_head_h), "head_height_tq_px": r1(tq_head_h),
        "side_over_front_head_height": r1(side_head_h / head_h),
        "tq_over_front_head_height": r1(tq_head_h / head_h),
        "head_width_tq_over_front": r1(tq_head_w / head_w),
        "mouth_width_tq_over_front": r1(dist(t["mouth_corner_R"], t["mouth_corner_L"]) / mouth_w),
        "note": "All four ref_head_*.png crops are 3x upscales of the same turnaround, so ~1 px ~ equal across views. Hair-top/chin and silhouette extremes are soft (hair/pose), hence few-% differences between views.",
    }
    return out


# --------------------------------------------------------------------------------------
# Overlays
# --------------------------------------------------------------------------------------
def grid_overlay(img, step=25, major=100, label_every=50, scale=1.0):
    h, w = img.shape[:2]
    out = img.copy()
    for x in range(0, w, step):
        col = (0, 255, 255) if x % major == 0 else (255, 200, 0)
        a = 0.55 if x % major == 0 else 0.22
        overlay = out.copy()
        cv2.line(overlay, (x, 0), (x, h - 1), col, 1, cv2.LINE_AA)
        out = cv2.addWeighted(overlay, a, out, 1 - a, 0)
    for y in range(0, h, step):
        col = (0, 255, 255) if y % major == 0 else (255, 200, 0)
        a = 0.55 if y % major == 0 else 0.22
        overlay = out.copy()
        cv2.line(overlay, (0, y), (w - 1, y), col, 1, cv2.LINE_AA)
        out = cv2.addWeighted(overlay, a, out, 1 - a, 0)
    if scale != 1.0:
        out = cv2.resize(out, (int(round(w * scale)), int(round(h * scale))), interpolation=cv2.INTER_CUBIC)
    for x in range(0, w, label_every):
        X = int(round(x * scale)) + 2
        for col, th in (((0, 0, 0), 3), ((255, 255, 255), 1)):
            cv2.putText(out, str(x), (X, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, col, th, cv2.LINE_AA)
    for y in range(0, h, label_every):
        Y = int(round(y * scale)) + 14
        for col, th in (((0, 0, 0), 3), ((255, 255, 255), 1)):
            cv2.putText(out, str(y), (2, Y), cv2.FONT_HERSHEY_SIMPLEX, 0.42, col, th, cv2.LINE_AA)
    return out


LABEL_FONT = 0.46


def _boxes_overlap(a, b, pad=2):
    return not (a[2] + pad < b[0] or b[2] + pad < a[0] or a[3] + pad < b[1] or b[3] + pad < a[1])


def annotated_overlay(img, view, view_data, scale=1.8):
    h, w = img.shape[:2]
    sc_w, sc_h = int(round(w * scale)), int(round(h * scale))
    pad = 48
    out = cv2.resize(img, (sc_w, sc_h), interpolation=cv2.INTER_CUBIC)
    out = cv2.copyMakeBorder(out, 0, pad, 0, 0, cv2.BORDER_CONSTANT, value=(24, 24, 24))
    pts = view_data["points"]
    meta = view_data["point_meta"]
    labels = [k for k in KEY_LABELS.get(view, []) if k in pts]
    for k in pts:
        if k.startswith("ear_") and k not in labels:
            labels.append(k)
    # secondary points: small markers
    for name, xy in pts.items():
        if name in labels:
            continue
        X, Y = int(round(xy[0] * scale)), int(round(xy[1] * scale))
        col = GROUP_COLORS_BGR[group_of(name)]
        approx = meta[name]["status"] != "visible"
        shape = cv2.MARKER_TILTED_CROSS if approx else cv2.MARKER_DIAMOND
        size = 11 if approx else 8
        cv2.drawMarker(out, (X, Y), (0, 0, 0), shape, size, 3, cv2.LINE_AA)
        cv2.drawMarker(out, (X, Y), col, shape, size, 1, cv2.LINE_AA)
    # key points
    for name in labels:
        xy = pts[name]
        X, Y = int(round(xy[0] * scale)), int(round(xy[1] * scale))
        col = GROUP_COLORS_BGR[group_of(name)]
        approx = meta[name]["status"] != "visible"
        if approx:
            cv2.circle(out, (X, Y), 6, (0, 0, 0), -1, cv2.LINE_AA)
            cv2.circle(out, (X, Y), 5, col, 2, cv2.LINE_AA)
        else:
            cv2.circle(out, (X, Y), 5, (0, 0, 0), -1, cv2.LINE_AA)
            cv2.circle(out, (X, Y), 4, col, -1, cv2.LINE_AA)
    # labels with simple collision avoidance
    boxes = []
    H, W = out.shape[:2]
    for name in labels:
        xy = pts[name]
        X, Y = int(round(xy[0] * scale)), int(round(xy[1] * scale))
        col = GROUP_COLORS_BGR[group_of(name)]
        approx = meta[name]["status"] != "visible"
        txt = name + ("~" if approx else "")
        (tw, th), _ = cv2.getTextSize(txt, cv2.FONT_HERSHEY_SIMPLEX, LABEL_FONT, 1)
        cands = [(X + 8, Y - 8 - th), (X - 8 - tw, Y - 8 - th), (X + 8, Y + 8), (X - 8 - tw, Y + 8),
                 (X + 10, Y - 8 - th - 18), (X - 10 - tw, Y - 8 - th - 18), (X + 10, Y + 8 + 18), (X - 10 - tw, Y + 8 + 18),
                 (X - tw // 2, Y - th - 12), (X - tw // 2, Y + 14), (X + 22, Y + 30), (X - 22 - tw, Y + 30),
                 (X + 34, Y - 34 - th), (X - 34 - tw, Y - 34 - th), (X + 34, Y + 46), (X - 34 - tw, Y + 46)]
        best = None
        for (lx, ly) in cands:
            if lx < 2 or ly < 2 or lx + tw > W - 2 or ly + th + 2 > H - 5:
                continue
            box = (lx - 2, ly - 1, lx + tw + 2, ly + th + 2)
            if all(not _boxes_overlap(box, b) for b in boxes):
                best = (lx, ly, box)
                break
        if best is None:
            lx, ly = cands[0]
            lx = max(2, min(W - tw - 2, lx))
            ly = max(2, min(H - 7 - th, ly))
            best = (lx, ly, (lx - 2, ly - 1, lx + tw + 2, ly + th + 2))
        lx, ly, box = best
        boxes.append(box)
        ov = out.copy()
        cv2.rectangle(ov, (box[0], box[1]), (box[2], box[3]), (15, 15, 15), -1)
        out = cv2.addWeighted(ov, 0.75, out, 0.25, 0)
        cv2.rectangle(out, (box[0], box[1]), (box[2], box[3]), col, 1, cv2.LINE_AA)
        cv2.putText(out, txt, (lx, ly + th), cv2.FONT_HERSHEY_SIMPLEX, LABEL_FONT, col, 1, cv2.LINE_AA)
    # legend strip
    legend = ("filled dot = key landmark (visible)   hollow dot with approx marker = occluded/projected landmark"
              "   small diamond / tilted cross = secondary landmark")
    cv2.putText(out, legend, (10, H - 17), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (235, 235, 235), 1, cv2.LINE_AA)
    return out


# --------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--char", choices=sorted(CHARACTERS.keys()), action="append", help="character(s) to process (default: all)")
    ap.add_argument("--no-overlays", action="store_true", help="skip overlay images")
    ap.add_argument("--check", action="store_true", help="only print key metrics, write nothing")
    args = ap.parse_args()

    chars = args.char or list(CHARACTERS.keys())
    annot_all = json.load(open(ANNOT_PATH, "r", encoding="utf-8"))
    os.makedirs(OVERLAY_DIR, exist_ok=True)

    for char in chars:
        cfg = CHARACTERS[char]
        annot = annot_all["characters"].get(char, {"views": {}})
        views_out, images = {}, {}
        mp_cache = {}
        for view in ("front", "threequarter", "side", "back"):
            v, img = build_view(char, view, cfg, annot, mp_cache)
            views_out[view] = v
            images[view] = img
        metrics = compute_metrics(char, views_out)
        dataset = {
            "character": char,
            "display_name": cfg["display_name"],
            "schema_version": "1.0",
            "units": "pixels in each view's own ref_head_*.png pixel grid (3x upscales of the 2720x1530 turnaround); origin top-left, +x right, +y down",
            "source": cfg["source"],
            "views": views_out,
            "derived_metrics": metrics,
            "method_summary": {
                "front_central_face": "MediaPipe Face Landmarker 478 (auto), visually verified on 4x zoom crops; overrides recorded in point_meta",
                "everything_else": "manual annotation by reading coordinates on 3-8x gridded crops, verified on annotated overlays",
                "side_views": "fully manual from the profile crops; no face mesh used",
                "approximation_policy": "points hidden under hair/crown/earrings or projected from 2D are in occluded_or_approximate_points and carry status != 'visible' plus a note",
            },
        }
        if not args.check:
            out_json = os.path.join(HERE, "%s.json" % char)
            with open(out_json, "w", encoding="utf-8") as fh:
                json.dump(dataset, fh, indent=2, ensure_ascii=False)
            print("wrote", out_json, "(%d views, %d points)" % (len(views_out), sum(v["point_count"] for v in views_out.values())))
            if not args.no_overlays:
                for view in ("front", "threequarter", "side", "back"):
                    g = grid_overlay(images[view])
                    gp = os.path.join(OVERLAY_DIR, "%s_%s_grid.png" % (char, view))
                    cv2.imwrite(gp, g)
                    a = annotated_overlay(images[view], view, views_out[view])
                    ap_ = os.path.join(OVERLAY_DIR, "%s_%s_annotated.png" % (char, view))
                    cv2.imwrite(ap_, a)
                    print("  overlay", os.path.relpath(gp, ROOT), os.path.relpath(ap_, ROOT))
        fm = metrics["front"]
        sm = metrics["side"]
        print("[%s] head H/W %.1f/%.1f  IOD %.1f  eyeW %.1f  mouthW %.1f  noseW %.1f  thirds %s  nasalProj %.1f  ear H/W %.1f/%.1f" % (
            char, fm["head_height_px"], fm["head_width_px"], fm["interocular_px"], fm["eye_width_mean_px"],
            fm["mouth_width_px"], fm["nose_width_px"], fm["face_thirds"]["shares_pct"], sm["nasal_projection_px"],
            sm["ear_height_px"], sm["ear_width_px"]))


if __name__ == "__main__":
    main()
