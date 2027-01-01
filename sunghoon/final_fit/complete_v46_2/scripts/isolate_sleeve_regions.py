#!/usr/bin/env python3
"""isolate_sleeve_regions.py

Stage One of Sunghoon V46.2: rebuild the two puff-sleeve face sets from the
actual V46.1 costume geometry and export the five V46.2 sleeve/exclusion sets.

Run (Blender 5.3, read-only; never saves a .blend):
    blender --background --factory-startup --python isolate_sleeve_regions.py
    blender --background --factory-startup --python isolate_sleeve_regions.py -- --out path.json

Method (no coordinate boxes):
  1. Sample the ORIGINAL UVMap against the graded base-colour atlas at each
     polygon centroid. Pale pink / light puff pixels seed the selection.
  2. Build face adjacency from the real mesh edges. Keep the two largest
     connected seed components (the left and right puff shells); this drops
     isolated pink highlights on the hands and mantle.
  3. Flood the non-seed surface from a torso face. Non-seed faces NOT reached
     are topological holes enclosed by puff fabric (crimson folds / shadows);
     fill them. This produces one solid surface patch per puff.
  4. Apply a 3-ring mesh-edge closing (dilate/erode over face adjacency) to
     absorb narrow bays at the puff boundary, then verify two components.
  5. Exclusions are connected face components bounded by natural wrist /
     forearm seams found from the texture (gold-purple cuff bands):
       hands      = distal side of the cuff->hand seam
       wrist cuff = band between cuff->hand and sleeve->cuff seams
       lower arm  = connected sleeve between sleeve->cuff seam and puff bottom
     The right lower arm is completed by 6 non-puff rings (same arm tube),
     stopping at the puff boundary. Puff-bottom cuff trim is the 5-ring
     non-puff skirt directly adjacent to the puff bottom. All five exported
     sets are pairwise disjoint.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import deque
from pathlib import Path

import bpy
import numpy as np

MESH_NAME = "Body_TRELLIS2_Costume"
ATLAS_NAME = "Sunghoon_BaseColor_Graded_V46_1.png"

# Seam cuts measured from the V46.1 texture bands (scene units / metres).
# Character-left arm is raised along -Y; character-right arm hangs along -Z.
CUT_L_CUFF_HAND = -0.205      # y: raised hand | wrist cuff
CUT_L_SLEEVE_CUFF = -0.088    # y: lower sleeve | wrist cuff
CUT_L_LOWER_TOP = 0.000       # y: puff/armpit | lower sleeve
CUT_R_CUFF_HAND = 0.795       # z: wrist cuff | hanging hand
CUT_R_SLEEVE_CUFF = 0.936     # z: lower sleeve | wrist cuff
CUT_R_LOWER_BASE = 1.152      # z: last clean tube ring before arm merges with torso
CUT_R_LOWER_TUBE = 1.0        # z: allowed region for 6-ring tube completion
CUT_TRIM_BOTTOM = 1.205       # z: under-puff cuff trim ceiling
TRIM_MIN_ABS_X = 0.16         # keeps inner torso edge out of puff-bottom trim
TRIM_DILATE_RINGS = 5         # includes 1-ring boundary + 4 further rings
CLOSING_RINGS = 3
R_TUBE_COMPLETION_RINGS = 6

# Colour seed thresholds (atlas pixels are sampled as stored, sRGB 0..1).
PALE_LUMA_MIN = 0.58
PALE_SAT_MAX = 0.42
PINK_LUMA_MIN = 0.30
PINK_BLUE_OVER_GREEN = 0.008
PINK_GREEN_OVER_RED = 0.42


def default_paths() -> tuple[Path, Path]:
    here = Path(__file__).resolve().parent
    source = here.parents[2] / "complete_v46_1" / "Sunghoon_Complete_V46_1.blend"
    return source, here / "sleeve_regions_v46_2.json"


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__)
    dsrc, dout = default_paths()
    ap.add_argument("--source", type=Path, default=dsrc)
    ap.add_argument("--out", type=Path, default=dout)
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return ap.parse_args(argv)


def mesh_arrays(me):
    n = len(me.polygons)
    nv = len(me.vertices)
    nl = len(me.loops)
    centers = np.empty(n * 3, np.float32); me.polygons.foreach_get("center", centers)
    normals = np.empty(n * 3, np.float32); me.polygons.foreach_get("normal", normals)
    areas = np.empty(n, np.float32); me.polygons.foreach_get("area", areas)
    mat = np.empty(n, np.int32); me.polygons.foreach_get("material_index", mat)
    starts = np.empty(n, np.int32); me.polygons.foreach_get("loop_start", starts)
    totals = np.empty(n, np.int32); me.polygons.foreach_get("loop_total", totals)
    verts = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", verts)
    lvert = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", lvert)
    luv = np.empty(nl * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", luv)
    return {
        "centers": centers.reshape(n, 3).astype(np.float64),
        "normals": normals.reshape(n, 3).astype(np.float64),
        "areas": areas.astype(np.float64),
        "material": mat,
        "starts": starts,
        "totals": totals,
        "verts": verts.reshape(nv, 3).astype(np.float64),
        "loop_vert": lvert,
        "loop_uv": luv.reshape(nl, 2).astype(np.float64),
        "polygon_count": n, "vertex_count": nv, "loop_count": nl,
    }


def build_topology(a):
    n = a["polygon_count"]
    starts, totals, lv = a["starts"], a["totals"], a["loop_vert"]
    edge_faces: dict[tuple[int, int], list[int]] = {}
    adj: list[list[int]] = [[] for _ in range(n)]
    for f in range(n):
        vs = lv[starts[f]:starts[f] + totals[f]]
        k = len(vs)
        for j in range(k):
            u = int(vs[j]); v = int(vs[(j + 1) % k])
            key = (u, v) if u < v else (v, u)
            inc = edge_faces.get(key)
            if inc is None:
                edge_faces[key] = [f]
            else:
                if len(inc) == 1:
                    g = inc[0]
                    adj[f].append(g); adj[g].append(f)
                inc.append(f)
    # deterministic neighbour order
    for row in adj:
        row.sort()
    return adj, edge_faces


def sample_atlas(a):
    im = bpy.data.images[ATLAS_NAME]
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    n = a["polygon_count"]
    uv = np.zeros((n, 2), np.float64)
    for k in range(int(a["totals"].max())):
        mask = k < a["totals"]
        uv[mask] += a["loop_uv"][a["starts"][mask] + k]
    uv /= a["totals"][:, None]
    x = np.clip((uv[:, 0] * w).astype(np.int32), 0, w - 1)
    y = np.clip((uv[:, 1] * h).astype(np.int32), 0, h - 1)
    return px[y, x, :3].astype(np.float64)


def dilate(mask, adj, rings=1, allowed=None):
    cur = mask.copy()
    for _ in range(rings):
        nxt = cur.copy()
        for f in np.flatnonzero(cur):
            for g in adj[int(f)]:
                if allowed is None or allowed[g]:
                    nxt[g] = True
        cur = nxt
    return cur


def erode(mask, adj, rings=1):
    cur = mask.copy()
    for _ in range(rings):
        nxt = cur.copy()
        for f in np.flatnonzero(cur):
            for g in adj[int(f)]:
                if not cur[g]:
                    nxt[f] = False
                    break
        cur = nxt
    return cur


def components(mask, adj, min_size=1):
    n = len(mask)
    seen = np.zeros(n, bool)
    out = []
    for i in np.flatnonzero(mask):
        if seen[i]:
            continue
        stack = [int(i)]; seen[i] = True; faces = []
        while stack:
            f = stack.pop(); faces.append(f)
            for g in adj[f]:
                if mask[g] and not seen[g]:
                    seen[g] = True; stack.append(g)
        if len(faces) >= min_size:
            out.append(np.array(sorted(faces), dtype=np.int32))
    out.sort(key=lambda arr: (-len(arr), int(arr[0])))
    return out


def fill_enclosed_holes(mask, adj):
    """Return mask plus all non-mask faces unreachable from an outside face."""
    n = len(mask)
    outside = ~mask
    starts = np.flatnonzero(outside)
    if len(starts) == 0:
        return mask.copy()
    # Start from a face with the largest distance from puff faces (torso).
    seed = int(starts[0])
    seen = np.zeros(n, bool); seen[seed] = True
    stack = [seed]
    while stack:
        f = stack.pop()
        for g in adj[f]:
            if outside[g] and not seen[g]:
                seen[g] = True; stack.append(g)
    return mask | (outside & ~seen)


def component_from_seed(cond, seed_xyz, centers, adj, max_seed_dist=0.08):
    dist = np.linalg.norm(centers - np.asarray(seed_xyz, np.float64), axis=1)
    dist[~cond] = 1e9
    seed = int(np.argmin(dist))
    if not cond[seed] or dist[seed] > max_seed_dist:
        raise RuntimeError(f"seed {seed_xyz} not on conditioned surface (dist={dist[seed]:.4f})")
    seen = np.zeros(len(cond), bool); seen[seed] = True
    stack = [seed]; faces = []
    while stack:
        f = stack.pop(); faces.append(f)
        for g in adj[f]:
            if cond[g] and not seen[g]:
                seen[g] = True; stack.append(g)
    return np.array(sorted(faces), dtype=np.int32)


def boundary_info(face_ids, edge_faces, centers):
    fset = set(int(i) for i in face_ids)
    bedges = []
    for key in sorted(edge_faces):
        inc = edge_faces[key]
        inside = sum(1 for f in inc if f in fset)
        if inside == 1:
            bedges.append(key)
    bad_edges = 0
    for key in sorted(edge_faces):
        inc = edge_faces[key]
        inside = sum(1 for f in inc if f in fset)
        if 0 < inside < len(inc) and inside != 1:
            bad_edges += 1
    vadj: dict[int, list[tuple[int, int]]] = {}
    for e in bedges:
        vadj.setdefault(e[0], []).append(e)
        vadj.setdefault(e[1], []).append(e)
    used = set(); loops = []
    for start in bedges:
        if start in used:
            continue
        used.add(start)
        v0 = start[0]; cur = start[1]; vertices = [v0, cur]
        loop_edges = [start]; closed = False
        while True:
            if cur == v0:
                closed = True
                vertices.pop()
                break
            opts = [e for e in vadj[cur] if e not in used]
            if not opts:
                break
            e = opts[0]; used.add(e); loop_edges.append(e)
            nxt = e[1] if e[0] == cur else e[0]
            vertices.append(nxt); cur = nxt
            if len(loop_edges) > len(bedges) + 1:
                break
        perimeter = float(sum(np.linalg.norm(centers[e[0]] - centers[e[1]]) for e in loop_edges))
        loops.append({
            "edge_count": len(loop_edges),
            "vertex_count": len(set(vertices)),
            "closed": closed,
            "perimeter": round(perimeter, 6),
            "vertices": sorted(int(v) for v in set(vertices)),
        })
    loops.sort(key=lambda l: (-l["edge_count"], l["vertices"][0] if l["vertices"] else -1))
    for i, loop in enumerate(loops):
        loop["index"] = i
    nonmanifold_vertices = sum(1 for v, es in vadj.items() if len(es) != 2)
    return {
        "edge_count": len(bedges),
        "edges": [[int(e[0]), int(e[1])] for e in bedges],
        "vertex_count": len(vadj),
        "loop_count": len(loops),
        "loops": loops,
        "closed_loops": sum(1 for l in loops if l["closed"]),
        "nonmanifold_boundary_vertices": nonmanifold_vertices,
        "nonmanifold_mesh_edges": bad_edges,
    }


def describe_set(mask, adj, a, edge_faces, role, extra=None):
    ids = np.flatnonzero(mask).astype(np.int32)
    c = a["centers"][ids]
    comps = components(mask, adj)
    info = {
        "role": role,
        "face_count": int(len(ids)),
        "vertex_count": int(len(np.unique(a["loop_vert"][np.concatenate([
            np.arange(int(a["starts"][f]), int(a["starts"][f]) + int(a["totals"][f])) for f in ids
        ])]))) if len(ids) else 0,
        "area": round(float(a["areas"][ids].sum()), 6),
        "bounds_min": [round(float(x), 6) for x in c.min(0)],
        "bounds_max": [round(float(x), 6) for x in c.max(0)],
        "centroid": [round(float(x), 6) for x in c.mean(0)],
        "connected_components": [
            {"face_count": int(len(comp)),
             "centroid": [round(float(x), 6) for x in a["centers"][comp].mean(0)]}
            for comp in comps
        ],
        "source_material_slots": {str(int(k)): int(v) for k, v in zip(*np.unique(a["material"][ids], return_counts=True))},
        "boundary": boundary_info(ids, edge_faces, a["verts"]),
        "polygon_indices": [int(i) for i in ids],
    }
    if extra:
        info.update(extra)
    return info


def main():
    args = parse_args()
    src = args.source.resolve(); out = args.out.resolve()
    if not src.is_file():
        raise FileNotFoundError(src)
    bpy.ops.wm.open_mainfile(filepath=str(src))
    ob = bpy.data.objects[MESH_NAME]; me = ob.data
    a = mesh_arrays(me)
    adj, edge_faces = build_topology(a)
    n = a["polygon_count"]
    C, M = a["centers"], a["material"]
    if len(components(np.ones(n, bool), adj)) != 1:
        raise RuntimeError("costume mesh is not a single connected component")

    # ---- 1. texture seeds
    rgb = sample_atlas(a)
    R, G, B = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    mx = rgb.max(1); mn = rgb.min(1)
    luma = rgb @ np.array([0.2126, 0.7152, 0.0722])
    sat = np.where(mx > 1e-8, (mx - mn) / np.maximum(mx, 1e-8), 0.0)
    pale = (M == 1) & (luma > PALE_LUMA_MIN) & (sat < PALE_SAT_MAX)
    pink = (M == 1) & (~pale) & (luma > PINK_LUMA_MIN) & (B > G + PINK_BLUE_OVER_GREEN) & (G > R * PINK_GREEN_OVER_RED)
    seed = pale | pink
    seed_comps = components(seed, adj)
    if len(seed_comps) < 2:
        raise RuntimeError("expected two puff seed components")
    # keep only the two large connected puff shells
    main = np.zeros(n, bool)
    for comp in seed_comps[:2]:
        main[comp] = True
    if min(len(seed_comps[0]), len(seed_comps[1])) < 5000:
        raise RuntimeError("two large puff components not found")

    # ---- 2. fill topological holes + 3-ring closing
    base = fill_enclosed_holes(main, adj)
    puff = (erode(dilate(base, adj, CLOSING_RINGS), adj, CLOSING_RINGS) | base)
    puff = fill_enclosed_holes(puff, adj)
    pcomps = components(puff, adj)
    if len(pcomps) < 2 or min(len(pcomps[0]), len(pcomps[1])) < 5000:
        raise RuntimeError(f"two large puff components not found: {[len(c) for c in pcomps[:5]]}")
    # Closing can leave a single isolated boundary face; keep only the two real shells.
    dropped = [int(len(c)) for c in pcomps[2:]]
    puff = np.zeros(n, bool)
    for comp in pcomps[:2]:
        puff[comp] = True
    puff_left = puff & (C[:, 0] < 0.0)
    puff_right = puff & (C[:, 0] > 0.0)

    # ---- 3. exclusions (all disjoint from puff by construction)
    # hands
    hand_l = component_from_seed(C[:, 1] < CUT_L_CUFF_HAND, (-0.30, -0.25, 1.23), C, adj)
    hand_r = component_from_seed(C[:, 2] < CUT_R_CUFF_HAND, (0.27, 0.00, 0.72), C, adj)
    # wrist cuffs
    cuff_l = component_from_seed(
        (C[:, 1] >= CUT_L_CUFF_HAND) & (C[:, 1] <= CUT_L_SLEEVE_CUFF),
        (-0.29, -0.15, 1.22), C, adj)
    cuff_r = component_from_seed(
        (C[:, 2] >= CUT_R_CUFF_HAND) & (C[:, 2] <= CUT_R_SLEEVE_CUFF),
        (0.28, 0.02, 0.85), C, adj)
    # lower arms
    lower_l = component_from_seed(
        (C[:, 1] >= CUT_L_SLEEVE_CUFF) & (C[:, 1] <= CUT_L_LOWER_TOP) & (~puff),
        (-0.27, -0.05, 1.18), C, adj)
    lower_r = component_from_seed(
        (C[:, 2] >= CUT_R_SLEEVE_CUFF) & (C[:, 2] <= CUT_R_LOWER_BASE) & (~puff),
        (0.27, 0.03, 1.00), C, adj)
    lr_mask = np.zeros(n, bool); lr_mask[lower_r] = True
    allowed_r_tube = (~puff) & (C[:, 2] > CUT_R_LOWER_TUBE)
    lr_mask = dilate(lr_mask, adj, R_TUBE_COMPLETION_RINGS, allowed=allowed_r_tube)
    lower_r = np.flatnonzero(lr_mask).astype(np.int32)
    # puff-bottom cuff trim: non-puff skirt around the puff bottom
    ring = np.zeros(n, bool)
    for f in np.flatnonzero(puff):
        for g in adj[int(f)]:
            if not puff[g]:
                ring[g] = True
    trim = ring & (C[:, 2] < CUT_TRIM_BOTTOM) & (np.abs(C[:, 0]) > TRIM_MIN_ABS_X) & (~lr_mask)
    allowed_trim = (~puff) & (~lr_mask) & (C[:, 2] < CUT_TRIM_BOTTOM) & (np.abs(C[:, 0]) > TRIM_MIN_ABS_X)
    trim = dilate(trim, adj, TRIM_DILATE_RINGS - 1, allowed=allowed_trim)
    # Keep only substantial connected trim bands (drop 1-65 face inner-edge fragments).
    trim_comps = components(trim, adj)
    trim_pruned = [int(len(c)) for c in trim_comps if len(c) < 100]
    trim_clean = np.zeros(n, bool)
    for comp in trim_comps:
        if len(comp) >= 100:
            trim_clean[comp] = True
    trim = trim_clean
    trim_l = trim & (C[:, 0] < 0.0)
    trim_r = trim & (C[:, 0] > 0.0)

    # ---- 4. combined masks
    hands = np.zeros(n, bool); hands[hand_l] = True; hands[hand_r] = True
    cuffs = np.zeros(n, bool)
    for arr in (cuff_l, cuff_r): cuffs[arr] = True
    cuffs |= trim
    lower_arms = np.zeros(n, bool); lower_arms[lower_l] = True; lower_arms[lower_r] = True

    masks = {
        "SLEEVE_LEFT_PUFF_V462": puff_left,
        "SLEEVE_RIGHT_PUFF_V462": puff_right,
        "SLEEVE_EXCLUSION_HANDS_V462": hands,
        "SLEEVE_EXCLUSION_CUFFS_V462": cuffs,
        "SLEEVE_EXCLUSION_LOWER_ARM_V462": lower_arms,
    }
    # ---- 5. invariants
    names = list(masks)
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            ov = int(np.count_nonzero(masks[x] & masks[y]))
            if ov:
                raise RuntimeError(f"sets overlap: {x} & {y} = {ov}")
    for nm, m in masks.items():
        if not m.any():
            raise RuntimeError(f"empty set {nm}")
    if len(components(puff_left, adj)) != 1 or len(components(puff_right, adj)) != 1:
        raise RuntimeError("each puff must be exactly one connected component")
    if hands[M == 1].sum() == 0:
        raise RuntimeError("hands mask empty on sleeve-material hand faces")

    extra = {
        "SLEEVE_LEFT_PUFF_V462": {
            "side": "left_x_negative (V46.1 audit convention; raised staff arm)",
            "selection_method": "texture-seeded connected puff shell, enclosed-hole fill, 3-ring closing",
        },
        "SLEEVE_RIGHT_PUFF_V462": {
            "side": "right_x_positive (V46.1 audit convention; hanging arm)",
            "selection_method": "texture-seeded connected puff shell, enclosed-hole fill, 3-ring closing",
        },
        "SLEEVE_EXCLUSION_HANDS_V462": {
            "subregions": {
                "raised_left_hand": {"face_count": int(len(hand_l)),
                    "bounds_min": [round(float(x), 6) for x in C[hand_l].min(0)],
                    "bounds_max": [round(float(x), 6) for x in C[hand_l].max(0)]},
                "hanging_right_hand": {"face_count": int(len(hand_r)),
                    "bounds_min": [round(float(x), 6) for x in C[hand_r].min(0)],
                    "bounds_max": [round(float(x), 6) for x in C[hand_r].max(0)]},
            },
            "boundary_rule": "connected distal components of wrist seams: left y < -0.205; right z < 0.795",
        },
        "SLEEVE_EXCLUSION_CUFFS_V462": {
            "subregions": {
                "wrist_cuff_left": {"face_count": int(len(cuff_l))},
                "wrist_cuff_right": {"face_count": int(len(cuff_r))},
                "puff_bottom_trim_left": {"face_count": int(np.count_nonzero(trim_l))},
                "puff_bottom_trim_right": {"face_count": int(np.count_nonzero(trim_r))},
            },
            "boundary_rule": "connected wrist bands between sleeve->cuff and cuff->hand seams, plus 5-ring non-puff cuff trim below puff bottom",
        },
        "SLEEVE_EXCLUSION_LOWER_ARM_V462": {
            "subregions": {
                "raised_left_lower_arm": {"face_count": int(len(lower_l)),
                    "bounds_min": [round(float(x), 6) for x in C[lower_l].min(0)],
                    "bounds_max": [round(float(x), 6) for x in C[lower_l].max(0)]},
                "hanging_right_lower_arm": {"face_count": int(len(lower_r)),
                    "bounds_min": [round(float(x), 6) for x in C[lower_r].min(0)],
                    "bounds_max": [round(float(x), 6) for x in C[lower_r].max(0)]},
            },
            "boundary_rule": "connected lower red sleeve between sleeve->cuff seam and puff bottom; right tube completed by 6 non-puff rings",
        },
    }

    sets_json = {}
    for nm, m in masks.items():
        sets_json[nm] = describe_set(m, adj, a, edge_faces, role=("puff_selection" if "PUFF" in nm else "exclusion"), extra=extra[nm])

    # explicit overlap audit for downstream consumers
    overlap_matrix = {}
    for i, x in enumerate(names):
        for y in names[i + 1:]:
            overlap_matrix[f"{x} & {y}"] = int(np.count_nonzero(masks[x] & masks[y]))
    validation = {
        "pairwise_overlap_counts": overlap_matrix,
        "all_sets_pairwise_disjoint": all(v == 0 for v in overlap_matrix.values()),
        "puff_total_faces": int(puff.sum()),
        "puff_connected_components": 2,
        "puff_faces_in_exclusion_hands": int(np.count_nonzero(puff & hands)),
        "puff_faces_in_exclusion_cuffs": int(np.count_nonzero(puff & cuffs)),
        "puff_faces_in_exclusion_lower_arms": int(np.count_nonzero(puff & lower_arms)),
        "puff_faces_with_abs_x_below_0_14": int(np.count_nonzero(puff & (np.abs(C[:, 0]) < 0.14))),
        "hand_faces_with_source_sleeve_material": int(np.count_nonzero(hands & (M == 1))),
        "all_boundary_loops_closed": all(s["boundary"]["closed_loops"] == s["boundary"]["loop_count"] for s in sets_json.values()),
    }

    # geometry fingerprint (does not include UV/material, i.e. frozen geometry check)
    vh = hashlib.sha256(np.ascontiguousarray(a["verts"], dtype=np.float32).tobytes()).hexdigest()
    topo = hashlib.sha256(np.ascontiguousarray(a["loop_vert"], dtype=np.int32).tobytes()).hexdigest()
    report = {
        "schema": "sunghoon_v462_sleeve_face_sets_v1",
        "stage": "V46.2 Stage One - sleeve region rebuild from actual geometry",
        "source_blend": str(src).replace("\\", "/"),
        "source_mesh": MESH_NAME,
        "source_mesh_counts": {"vertices": a["vertex_count"], "polygons": a["polygon_count"], "loops": a["loop_count"]},
        "source_geometry_sha256": {"vertices_float32": vh, "loop_vertex_indices_int32": topo},
        "source_file_sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
        "source_unmodified": True,
        "coordinate_convention": {"units": "metres", "x_negative": "character-left / raised staff arm (matches V46.1 audit)", "x_positive": "character-right / hanging arm", "y_negative": "front", "z": "up"},
        "method": {
            "no_coordinate_boxes": True,
            "face_adjacency": "built from real mesh polygon edges (vertex-pair edge map)",
            "seed_pale": {"material_slot": 1, "luma_min": PALE_LUMA_MIN, "saturation_max": PALE_SAT_MAX},
            "seed_pink": {"material_slot": 1, "luma_min": PINK_LUMA_MIN, "blue_over_green_min": PINK_BLUE_OVER_GREEN, "green_over_red_min": PINK_GREEN_OVER_RED},
            "seed_components_total": len(seed_comps),
            "seed_components_kept": 2,
            "seed_faces_kept": int(main.sum()),
            "enclosed_holes_filled": int(base.sum() - main.sum()),
            "closing_rings": CLOSING_RINGS,
            "puff_components": 2,
            "isolated_closing_fragments_dropped": dropped,
            "wrist_seam_cuts": {"left_cuff_hand_y": CUT_L_CUFF_HAND, "left_sleeve_cuff_y": CUT_L_SLEEVE_CUFF, "left_lower_top_y": CUT_L_LOWER_TOP,
                                "right_cuff_hand_z": CUT_R_CUFF_HAND, "right_sleeve_cuff_z": CUT_R_SLEEVE_CUFF, "right_lower_base_z": CUT_R_LOWER_BASE, "right_lower_tube_allowed_z_gt": CUT_R_LOWER_TUBE},
            "right_tube_completion_rings": R_TUBE_COMPLETION_RINGS,
            "puff_bottom_trim": {"z_ceiling": CUT_TRIM_BOTTOM, "min_abs_x": TRIM_MIN_ABS_X, "dilation_rings": TRIM_DILATE_RINGS, "min_component_faces": 100, "pruned_fragment_sizes": trim_pruned},
            "disjoint_sets": True,
            "geometry_is_frozen": "script opens the .blend read-only and never calls save; only UVMap is read; no mesh edits",
        },
        "counts": {nm: int(m.sum()) for nm, m in masks.items()},
        "validation": validation,
        "sets": sets_json,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("V46.2 sleeve sets written:", out)
    for nm in masks:
        s = sets_json[nm]
        print(f"  {nm}: {s['face_count']} faces, components={len(s['connected_components'])}, boundary_edges={s['boundary']['edge_count']}, loops={s['boundary']['loop_count']} (closed={s['boundary']['closed_loops']})")
    print("  puff-only source-material-1 overlap check:", int((hands & (M == 1)).sum()), "hand faces; sets disjoint")


if __name__ == "__main__":
    main()
