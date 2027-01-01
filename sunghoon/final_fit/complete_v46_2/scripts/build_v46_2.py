#!/usr/bin/env python3
"""Build Sunghoon Complete V46.2 from the frozen V46.1 master.

All four repairs are applied to one scene, in order: sleeves, coat, collar,
face.  Geometry and original UV coordinates are read-only.  Run with Blender
5.3: blender -b --factory-startup --python scripts/build_v46_2.py
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

import bpy
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
WORK = ROOT / "work"
SOURCE = ROOT.parent / "complete_v46_1" / "Sunghoon_Complete_V46_1.blend"
MASTER = ROOT / "Sunghoon_Complete_V46_2.blend"
GLB = ROOT / "Sunghoon_Complete_V46_2.glb"
TEXTURES = ROOT / "textures"
AUDIT = ROOT / "audit"
MASKS = ROOT / "masks"
RENDERS = ROOT / "renders"
BODY = "Body_TRELLIS2_Costume"
COLLAR = "Collar_stand_V32_neckfix"
PUFF_MAT = "MAT_Sunghoon_PuffSleeve_V46_2"
COLLAR_MAT = "MAT_Sunghoon_Collar_V46_2"
SLEEVE_UV = "SleeveUV_V46_2"
COLLAR_UV = "CollarUV_V46_2"
UV_CACHE = WORK / "final_build" / "SleeveUV_V46_2_coordinates.npz"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def copy(src: Path, dst: Path) -> dict:
    if not src.is_file():
        raise FileNotFoundError(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    return {"source": rel(src), "path": rel(dst), "bytes": dst.stat().st_size, "sha256": sha256(dst)}


def uv_array(layer) -> np.ndarray:
    a = np.empty(len(layer.data) * 2, dtype=np.float32)
    layer.data.foreach_get("uv", a)
    return a


def mesh_geometry(me) -> dict:
    v = np.empty(len(me.vertices) * 3, dtype=np.float32)
    lv = np.empty(len(me.loops), dtype=np.int32)
    starts = np.empty(len(me.polygons), dtype=np.int32)
    totals = np.empty(len(me.polygons), dtype=np.int32)
    me.vertices.foreach_get("co", v)
    me.loops.foreach_get("vertex_index", lv)
    me.polygons.foreach_get("loop_start", starts)
    me.polygons.foreach_get("loop_total", totals)
    return {
        "vertices": len(me.vertices), "edges": len(me.edges),
        "polygons": len(me.polygons), "loops": len(me.loops),
        "vertex_coordinates_sha256": hashlib.sha256(v.tobytes()).hexdigest(),
        "polygon_vertex_indices_sha256": hashlib.sha256(lv.tobytes()).hexdigest(),
        "polygon_topology_sha256": hashlib.sha256(starts.tobytes() + totals.tobytes()).hexdigest(),
    }


def scene_snapshot() -> dict:
    bpy.context.view_layer.update()
    out = {}
    for ob in sorted(bpy.data.objects, key=lambda o: o.name):
        rec = {
            "type": ob.type,
            "matrix_world": [float(x) for row in ob.matrix_world for x in row],
            "uv_layers": {},
        }
        if ob.type == "MESH":
            rec["geometry"] = mesh_geometry(ob.data)
            rec["material_slots"] = [m.name if m else None for m in ob.data.materials]
            rec["material_indices_sha256"] = hashlib.sha256(
                np.array([p.material_index for p in ob.data.polygons], dtype=np.int32).tobytes()
            ).hexdigest()
            for layer in ob.data.uv_layers:
                rec["uv_layers"][layer.name] = hashlib.sha256(uv_array(layer).tobytes()).hexdigest()
        out[ob.name] = rec
    return out


def geometry_compare(before: dict, after: dict) -> dict:
    rows = []
    for name in sorted(set(before) | set(after)):
        a, b = before.get(name), after.get(name)
        changed = []
        if a is None or b is None:
            changed = ["object_presence"]
        else:
            if a["type"] != b["type"]:
                changed.append("object_type")
            if a["matrix_world"] != b["matrix_world"]:
                changed.append("world_transform")
            if a.get("geometry") != b.get("geometry"):
                changed.append("mesh_geometry")
        rows.append({"object": name, "match": not changed, "changed_fields": changed})
    return {
        "object_count_before": len(before), "object_count_after": len(after),
        "all_objects_match": all(r["match"] for r in rows),
        "mismatched_objects": [r["object"] for r in rows if not r["match"]],
        "table": rows,
    }


def original_uv_compare(before: dict, after: dict) -> dict:
    rows = []
    for name, a in before.items():
        if name not in after:
            rows.append({"object": name, "match": False, "reason": "missing object"})
            continue
        for layer, digest in a["uv_layers"].items():
            rows.append({"object": name, "uv_layer": layer,
                         "match": after[name]["uv_layers"].get(layer) == digest})
    return {"all_original_uv_layers_unchanged": all(r["match"] for r in rows), "checks": rows}


def material_state() -> dict:
    state = {}
    for ob in sorted(bpy.data.objects, key=lambda o: o.name):
        if ob.type != "MESH":
            continue
        slots = [m.name if m else None for m in ob.data.materials]
        by_slot = {}
        for i in range(len(slots)):
            by_slot[str(i)] = [p.index for p in ob.data.polygons if p.material_index == i]
        state[ob.name] = {"slots": slots, "polygon_indices_by_slot": by_slot,
                         "face_slot": [p.material_index for p in ob.data.polygons]}
    return state


def material_report(before: dict, after: dict) -> dict:
    objects = {}
    all_counts = Counter()
    for name in sorted(set(before) | set(after)):
        a, b = before.get(name), after.get(name)
        if not a or not b:
            continue
        changed = []
        for p in bpy.data.objects[name].data.polygons:
            # Original polygon order is frozen; compare the original index at the same face.
            old_slot = a["face_slot"][p.index]
            old_name = a["slots"][old_slot] if old_slot < len(a["slots"]) else None
            new_name = b["slots"][p.material_index] if p.material_index < len(b["slots"]) else None
            if old_slot != p.material_index or old_name != new_name:
                changed.append({"polygon": p.index, "original_slot": old_slot,
                                "original_material": old_name, "new_slot": p.material_index,
                                "new_material": new_name})
        counts = {}
        for i, slot in enumerate(b["slots"]):
            ids = b["polygon_indices_by_slot"][str(i)]
            counts[slot or "<empty>"] = counts.get(slot or "<empty>", 0) + len(ids)
            all_counts[slot or "<empty>"] += len(ids)
        if changed or name in (BODY, COLLAR):
            objects[name] = {
                "original_slots": a["slots"], "new_slots": b["slots"],
                "polygon_counts_per_material": counts,
                "changed_polygon_count": len(changed),
                "changed_polygons": changed,
            }
    regions = {
        PUFF_MAT: {"object": BODY, "region": "left and right puff sleeves only",
                   "expected_faces": 23487},
        "MAT_Sunghoon_Sleeve_PBR": {"object": BODY,
            "region": "unchanged non-puff sleeve-material faces, including cuffs, lower arms and assigned hand faces"},
        "MAT_Sunghoon_TRELLIS2_PBR": {"object": BODY,
            "region": "body/coat and other original slot-0 faces; repaired coat atlas, original UVMap"},
        COLLAR_MAT: {"object": COLLAR, "region": "purple collar outer and rims", "expected_faces": 648},
        "Collar cream lining V32": {"object": COLLAR, "region": "cream inner lining, unchanged", "expected_faces": 504},
    }
    return {"schema": "sunghoon.v46_2.material_assignments/1", "objects": objects,
            "polygon_counts_per_material_global": dict(sorted(all_counts.items())),
            "region_per_repaired_material": regions}


def load_packed(path: Path, name: str, colorspace: str):
    im = bpy.data.images.load(str(path), check_existing=False)
    im.name = name
    im.colorspace_settings.name = colorspace
    im.pack()
    im.filepath = "//textures/" + path.name
    return im


def extract_sleeve_uv_cache() -> None:
    """Fresh-process extraction; never saves or modifies the Stage Two blend."""
    stage = WORK / "sleeve_uv" / "Sunghoon_Sleeve_V46_2_work.blend"
    before_hash = sha256(stage)
    bpy.ops.wm.open_mainfile(filepath=str(stage), load_ui=False, use_scripts=False)
    me = bpy.data.objects[BODY].data
    uv = uv_array(me.uv_layers[SLEEVE_UV])
    UV_CACHE.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(UV_CACHE, uv=uv, geometry_json=json.dumps(mesh_geometry(me)),
                        stage_sha256=before_hash)
    if sha256(stage) != before_hash:
        raise RuntimeError("Stage Two work blend changed during UV extraction")
    print(f"Wrote read-only UV cache: {UV_CACHE}")

def apply_sleeves(regions: dict) -> dict:
    ob = bpy.data.objects[BODY]
    me = ob.data
    left = regions["sets"]["SLEEVE_LEFT_PUFF_V462"]["polygon_indices"]
    right = regions["sets"]["SLEEVE_RIGHT_PUFF_V462"]["polygon_indices"]
    hands = regions["sets"]["SLEEVE_EXCLUSION_HANDS_V462"]["polygon_indices"]
    puff = sorted(left + right)
    if len(puff) != 23487 or len(set(puff)) != 23487 or len(hands) != 5029:
        raise RuntimeError("Unexpected sleeve region counts")
    puff_set, hand_set = set(puff), set(hands)
    original_indices = np.array([p.material_index for p in me.polygons], dtype=np.int32)
    original_seams = np.array([e.use_seam for e in me.edges], dtype=bool)
    new_uv = me.uv_layers.new(name=SLEEVE_UV)
    me.uv_layers.active_index = len(me.uv_layers) - 1
    init = np.full(len(me.loops) * 2, -10.0, dtype=np.float32)
    new_uv.data.foreach_set("uv", init)

    loop_face = np.empty(len(me.loops), dtype=np.int32)
    for p in me.polygons:
        loop_face[p.loop_start:p.loop_start + p.loop_total] = p.index
    edge_loops = {}
    for fi in puff:
        p = me.polygons[fi]
        for li in p.loop_indices:
            edge_loops.setdefault(me.loops[li].edge_index, []).append(li)
    left_set = set(left)
    group = np.full(len(me.polygons), -1, dtype=np.int32)
    for fi in puff:
        p = me.polygons[fi]
        side = 0 if fi in left_set else 1
        key = "SLEEVE_LEFT_PUFF_V462" if side == 0 else "SLEEVE_RIGHT_PUFF_V462"
        cy = float(regions["sets"][key]["centroid"][1])
        group[fi] = side * 10 + (1 if p.center.y >= cy else 0)
    for e in me.edges:
        e.use_seam = False
    boundary = partition = 0
    for ei, lis in edge_loops.items():
        g0 = group[loop_face[lis[0]]]
        if len(lis) == 1:
            me.edges[ei].use_seam = True
            boundary += 1
        elif group[loop_face[lis[1]]] != g0:
            me.edges[ei].use_seam = True
            partition += 1

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    for p in me.polygons:
        p.select = p.index in puff_set
    sync = bpy.context.scene.tool_settings.use_uv_select_sync
    bpy.context.scene.tool_settings.use_uv_select_sync = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    for p in me.polygons:
        p.select = p.index in puff_set
    bpy.ops.uv.unwrap(method="MINIMUM_STRETCH", margin=0.02, correct_aspect=True, use_subsurf_data=False)
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin=0.02, scale=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.scene.tool_settings.use_uv_select_sync = sync
    for i, e in enumerate(me.edges):
        e.use_seam = bool(original_seams[i])
    final_uv = uv_array(new_uv).reshape(-1, 2)
    non_puff_changed = 0
    for p in me.polygons:
        if p.index not in puff_set:
            non_puff_changed += int(np.any(final_uv[p.loop_start:p.loop_start + p.loop_total] != -10.0))
    # UV selection sync can include two boundary faces outside the face selection.
    # They do not use this layer; restore their deterministic parked coordinates.
    if non_puff_changed:
        for p in me.polygons:
            if p.index not in puff_set:
                for li in p.loop_indices:
                    new_uv.data[li].uv = (-10.0, -10.0)
    non_puff_after = sum(1 for p in me.polygons if p.index not in puff_set and
                         any(tuple(new_uv.data[li].uv) != (-10.0, -10.0) for li in p.loop_indices))
    if non_puff_after:
        raise RuntimeError(f"Non-puff sleeve UV sentinel restore failed on {non_puff_after} faces")

    # Exact loop-wise coordinates extracted in a fresh read-only Blender process.
    stage_blend = WORK / "sleeve_uv" / "Sunghoon_Sleeve_V46_2_work.blend"
    stage_hash = sha256(stage_blend)
    cache_path = WORK / "final_build" / "SleeveUV_V46_2_coordinates.npz"
    with np.load(cache_path, allow_pickle=False) as cache:
        cached = cache["uv"]
        cache_geometry = json.loads(str(cache["geometry_json"].item()))
        cache_source_hash = str(cache["stage_sha256"].item())
    if cache_source_hash != stage_hash or cache_geometry != mesh_geometry(me):
        raise RuntimeError("Stage Two UV cache does not match the frozen source geometry")
    new_uv.data.foreach_set("uv", cached)
    non_puff_after = sum(1 for p in me.polygons if p.index not in puff_set and
                         any(tuple(new_uv.data[li].uv) != (-10.0, -10.0) for li in p.loop_indices))
    if non_puff_after:
        raise RuntimeError("Cached Stage Two UVs have non-puff coordinates")

    base_path = TEXTURES / "Sunghoon_Sleeve_BaseColor_V46_2.png"
    orm_path = TEXTURES / "Sunghoon_Sleeve_ORM_V46_2.png"
    base = load_packed(base_path, "Sunghoon_Sleeve_BaseColor_V46_2", "sRGB")
    orm = load_packed(orm_path, "Sunghoon_Sleeve_ORM_V46_2", "Non-Color")
    source_mat = me.materials[1]
    mat = source_mat.copy()
    mat.name = PUFF_MAT
    nt = mat.node_tree
    nt.nodes["UV Map"].uv_map = SLEEVE_UV
    nt.nodes["Image Texture"].image = base
    nt.nodes["Image Texture"].label = "SLEEVE BASE COLOR V46.2 REPAIRED"
    nt.nodes["Image Texture.001"].image = orm
    nt.nodes["Image Texture.001"].label = "SLEEVE ORM V46.2"
    slot = len(me.materials)
    me.materials.append(mat)
    for fi in puff:
        me.polygons[fi].material_index = slot
    new_uv.active_render = True
    me.uv_layers.active_index = len(me.uv_layers) - 1

    assigned = np.array([p.material_index for p in me.polygons], dtype=np.int32)
    non_puff = [i for i in range(len(me.polygons)) if i not in puff_set]
    checks = {
        "puff_faces": len(puff), "new_material_slot": slot,
        "new_material_face_count": int(np.count_nonzero(assigned == slot)),
        "new_material_outside_puff": int(sum(assigned[i] == slot for i in non_puff)),
        "puff_without_new_material": int(sum(assigned[i] != slot for i in puff)),
        "non_puff_material_index_mismatches": int(sum(assigned[i] != original_indices[i] for i in non_puff)),
        "hand_faces": len(hands),
        "hand_material_index_mismatches": int(sum(assigned[i] != original_indices[i] for i in hands)),
        "non_puff_uv_faces_reset_to_sentinel": non_puff_changed,
        "non_puff_uv_faces_changed": non_puff_after,
        "seams_restored": bool(np.array_equal(original_seams, np.array([e.use_seam for e in me.edges]))),
        "boundary_seam_edges": boundary, "partition_seam_edges": partition,
        "base_image": base.name, "orm_image": orm.name,
        "uv_cache": rel(stage_blend), "uv_cache_sha256": stage_hash,
        "uv_cache_geometry_match": True, "uv_transfer": "exact loop-wise Stage Two coordinates",
    }
    checks["pass"] = (checks["new_material_face_count"] == 23487 and
        checks["new_material_outside_puff"] == 0 and checks["puff_without_new_material"] == 0 and
        checks["non_puff_material_index_mismatches"] == 0 and checks["hand_material_index_mismatches"] == 0 and
        checks["seams_restored"])
    if not checks["pass"]:
        raise RuntimeError("Sleeve verification failed: " + json.dumps(checks))
    return checks


def apply_coat() -> dict:
    me = bpy.data.objects[BODY].data
    mat = me.materials[0]
    if mat.name != "MAT_Sunghoon_TRELLIS2_PBR":
        raise RuntimeError("Unexpected body material slot 0")
    path = TEXTURES / "Sunghoon_BaseColor_CoatRepaired_V46_2.png"
    im = load_packed(path, "Sunghoon_BaseColor_CoatRepaired_V46_2", "sRGB")
    mat.node_tree.nodes["Image Texture"].image = im
    sleeve = bpy.data.materials[PUFF_MAT]
    sleeve_base = sleeve.node_tree.nodes["Image Texture"].image.name
    if sleeve_base != "Sunghoon_Sleeve_BaseColor_V46_2":
        raise RuntimeError("Coat wiring bypassed the dedicated sleeve texture")
    return {"body_material": mat.name, "base_color_image": im.name,
            "uv_map": mat.node_tree.nodes["UV Map"].uv_map,
            "orm_image": mat.node_tree.nodes["Image Texture.001"].image.name,
            "sleeve_material_still_independent": True, "sleeve_base_image": sleeve_base,
            "packed": bool(im.packed_file)}


def set_quad(p, layer, rect, i, level, levels):
    if p.loop_total != 4:
        raise RuntimeError(f"Collar face {p.index} is not a quad")
    u0 = rect[0] + (rect[2] - rect[0]) * i / 72
    u1 = rect[0] + (rect[2] - rect[0]) * (i + 1) / 72
    v0 = rect[1] + (rect[3] - rect[1]) * level / levels
    v1 = rect[1] + (rect[3] - rect[1]) * (level + 1) / levels
    for li, uv in zip(p.loop_indices, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
        layer.data[li].uv = uv


def apply_collar() -> dict:
    ob = bpy.data.objects[COLLAR]
    me = ob.data
    if len(me.polygons) != 1152:
        raise RuntimeError("Unexpected collar polygon count")
    original = me.uv_layers["UVMap"]
    added = me.uv_layers.new(name=COLLAR_UV)
    me.uv_layers.active_index = len(me.uv_layers) - 1
    islands = {
        "purple_outer": (0.01, 0.02, 0.66, 0.98),
        "cream_inner": (0.68, 0.02, 0.99, 0.58),
        "purple_rim_bottom": (0.68, 0.62, 0.99, 0.76),
        "purple_rim_top": (0.68, 0.80, 0.99, 0.94),
    }
    for p in me.polygons:
        f = p.index
        if f < 504:
            set_quad(p, added, islands["purple_outer"], f % 72, f // 72, 7)
        elif f < 1008:
            local = f - 504
            set_quad(p, added, islands["cream_inner"], local % 72, local // 72, 7)
        else:
            local = f - 1008
            set_quad(p, added, islands["purple_rim_bottom" if local < 72 else "purple_rim_top"], local % 72, 0, 1)
    me.update()
    base = load_packed(TEXTURES / "Sunghoon_Collar_BaseColor_V46_2.png",
                       "Sunghoon_Collar_BaseColor_V46_2", "sRGB")
    orm = load_packed(TEXTURES / "Sunghoon_Collar_ORM_V46_2.png",
                      "Sunghoon_Collar_ORM_V46_2", "Non-Color")
    purple = bpy.data.materials["MAT_Sunghoon_TRELLIS2_PBR"]
    cream = bpy.data.materials["Collar cream lining V32"]
    mat = purple.copy()
    mat.name = COLLAR_MAT
    mat.node_tree.nodes["UV Map"].uv_map = COLLAR_UV
    mat.node_tree.nodes["Image Texture"].image = base
    mat.node_tree.nodes["Image Texture.001"].image = orm
    me.materials[0] = mat
    me.materials[1] = cream
    original.active_render = False
    added.active_render = True
    me.uv_layers.active_index = len(me.uv_layers) - 1
    counts = Counter(me.materials[p.material_index].name for p in me.polygons)
    if counts != Counter({COLLAR_MAT: 648, "Collar cream lining V32": 504}):
        raise RuntimeError(f"Collar assignment mismatch: {counts}")
    return {"uv_map": COLLAR_UV, "material": COLLAR_MAT,
            "face_counts": dict(counts), "cream_lining_preserved": True,
            "base_image": base.name, "orm_image": orm.name,
            "base_packed": bool(base.packed_file), "orm_packed": bool(orm.packed_file)}


def apply_face() -> dict:
    mat = bpy.data.materials["Skin"]
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    normal = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeNormalMap")
    bsdf.inputs["Subsurface Weight"].default_value = 0.22
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.24, 0.12)
    bsdf.inputs["Subsurface Scale"].default_value = 0.012
    bsdf.inputs["Specular IOR Level"].default_value = 0.28
    normal.inputs["Strength"].default_value = 1.0
    values = {
        "subsurface_weight": float(bsdf.inputs["Subsurface Weight"].default_value),
        "subsurface_radius": [float(x) for x in bsdf.inputs["Subsurface Radius"].default_value],
        "subsurface_scale": float(bsdf.inputs["Subsurface Scale"].default_value),
        "specular_ior_level": float(bsdf.inputs["Specular IOR Level"].default_value),
        "normal_strength": float(normal.inputs["Strength"].default_value),
    }
    expected = {"subsurface_weight": 0.22, "subsurface_radius": [1.0, 0.24, 0.12],
                "subsurface_scale": 0.012, "specular_ior_level": 0.28, "normal_strength": 1.0}
    for k, v in expected.items():
        if not np.allclose(values[k], v, atol=1e-6):
            raise RuntimeError(f"Face setting {k} failed readback")
    return {"verdict": "C", "material": "Skin", "values": values,
            "texture_bindings_changed": False, "geometry_changed": False}


def save_sleeve_uv_layout(regions: dict) -> dict:
    me = bpy.data.objects[BODY].data
    layer = me.uv_layers[SLEEVE_UV]
    uv = uv_array(layer).reshape(-1, 2)
    size = 1024
    pixels = np.zeros((size, size, 4), dtype=np.float32)
    pixels[..., :3] = (0.012, 0.016, 0.024)
    pixels[..., 3] = 1.0
    left = set(regions["sets"]["SLEEVE_LEFT_PUFF_V462"]["polygon_indices"])
    right = set(regions["sets"]["SLEEVE_RIGHT_PUFF_V462"]["polygon_indices"])
    for fi in sorted(left | right):
        p = me.polygons[fi]
        pts = uv[p.loop_start:p.loop_start + p.loop_total] * (size - 1)
        color = np.array((0.32, 0.68, 0.95) if fi in left else (0.95, 0.48, 0.68), dtype=np.float32)
        if p.center.y >= 0:
            color *= 0.72
        x0, y0 = np.maximum(np.floor(pts.min(axis=0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(pts.max(axis=0)).astype(int), size - 1)
        if x1 < x0 or y1 < y0:
            continue
        a, b, c = pts
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-10:
            continue
        xx, yy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((b[1] - c[1]) * (xx - c[0]) + (c[0] - b[0]) * (yy - c[1])) / den
        w1 = ((c[1] - a[1]) * (xx - c[0]) + (a[0] - c[0]) * (yy - c[1])) / den
        mask = (w0 >= -1e-6) & (w1 >= -1e-6) & (1 - w0 - w1 >= -1e-6)
        if np.any(mask):
            pixels[y0:y1 + 1, x0:x1 + 1, :3][mask] = color
    im = bpy.data.images.new("SleeveUV_V46_2_Layout", width=size, height=size, alpha=True)
    im.pixels.foreach_set(pixels.ravel())
    path = RENDERS / "uv" / "SleeveUV_V46_2_layout.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    im.filepath_raw = str(path)
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
    return {"path": rel(path), "size": [size, size], "left_color": "blue", "right_color": "pink",
            "darker_charts": "rear charts", "source": "final master SleeveUV_V46_2 coordinates"}


def copy_evidence() -> dict:
    copied = []
    # Stage audit JSONs are evidence, not substitutes for the integrated checks.
    audit_files = {
        WORK / "sleeve" / "sleeve_regions_v46_2.json": AUDIT / "sleeve_regions_v46_2.json",
        WORK / "sleeve_uv" / "Sunghoon_Sleeve_UV_Report_V46_2.json": AUDIT / "sleeve_uv_stage_report.json",
        WORK / "sleeve_recon" / "texture_repair_report.json": AUDIT / "sleeve_texture_repair_report.json",
        WORK / "coat" / "coat_regions_metadata.json": AUDIT / "coat_regions_metadata.json",
        WORK / "coat_recon" / "coat_repair_report.json": AUDIT / "coat_texture_repair_report.json",
        WORK / "collar" / "collar_isolation_report.json": AUDIT / "collar_isolation_report.json",
        WORK / "face" / "skin_material_decision.json": AUDIT / "skin_material_decision.json",
        WORK / "face" / "evaluate_skin_material_receipt.json": AUDIT / "skin_material_receipt.json",
    }
    for src, dst in audit_files.items():
        if src.is_file():
            shutil.copyfile(src, dst)
            copied.append(rel(dst))
    for src in (WORK / "coat").glob("mask_*.png"):
        shutil.copyfile(src, MASKS / src.name)
        copied.append(rel(MASKS / src.name))
    sleeve_masks = {
        "mask_a_damaged_streaks.png": "sleeve_defect_mask.png",
        "mask_b_valid_fabric_shadows.png": "sleeve_valid_fabric_shadows.png",
        "mask_c_natural_folds.png": "sleeve_natural_folds.png",
        "mask_d_original_pink.png": "sleeve_original_pink.png",
        "mask_e_protected_details.png": "sleeve_protected_details.png",
    }
    for src_name, dst_name in sleeve_masks.items():
        src = WORK / "sleeve_recon" / "analysis" / src_name
        shutil.copyfile(src, MASKS / dst_name)
        copied.append(rel(MASKS / dst_name))
    evidence = {
        WORK / "coat" / "coat_regions_atlas_overlay.png": RENDERS / "uv" / "coat_regions_atlas_overlay.png",
        WORK / "coat" / "overlay_gold_embroidery_V462.png": RENDERS / "uv" / "coat_embroidery_protection.png",
        WORK / "coat_recon" / "analysis" / "damage_map_all_regions.png": RENDERS / "uv" / "coat_damage_map.png",
        WORK / "coat_recon" / "analysis" / "repaired_pixels_by_region.png": RENDERS / "uv" / "coat_repaired_pixels.png",
        WORK / "collar" / "CollarUV_V46_2_inspection.png": RENDERS / "uv" / "CollarUV_V46_2_inspection.png",
        WORK / "face" / "comparison_skin_material.png": RENDERS / "face" / "comparison_skin_material_ABC.png",
    }
    for src, dst in evidence.items():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        copied.append(rel(dst))
    shutil.copyfile(WORK / "baseline_v46_1" / "cameras.json", RENDERS / "cameras.json")
    copied.append("renders/cameras.json")
    return {"files": copied}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, default=SOURCE)
    ap.add_argument("--skip-export", action="store_true")
    ap.add_argument("--extract-uv", action="store_true")
    args, _ = ap.parse_known_args()
    if args.extract_uv:
        extract_sleeve_uv_cache()
        return
    # Extract the UV cache in this process, then explicitly reopen V46.1 below.
    extract_sleeve_uv_cache()
    source = args.source.resolve()
    if source == MASTER.resolve() or "complete_v46_2" in source.parts:
        raise ValueError("Source must be the read-only V46.1 master")
    for d in (TEXTURES, AUDIT, MASKS, RENDERS):
        d.mkdir(parents=True, exist_ok=True)
    source_hash = sha256(source)
    texture_inputs = {
        WORK / "sleeve_recon" / "repaired_sleeve_textures" / "Sunghoon_Sleeve_BaseColor_V46_2.png": TEXTURES / "Sunghoon_Sleeve_BaseColor_V46_2.png",
        WORK / "sleeve_recon" / "repaired_sleeve_textures" / "Sunghoon_Sleeve_ORM_V46_2.png": TEXTURES / "Sunghoon_Sleeve_ORM_V46_2.png",
        WORK / "coat_recon" / "repaired_coat_textures" / "Sunghoon_BaseColor_CoatRepaired_V46_2.png": TEXTURES / "Sunghoon_BaseColor_CoatRepaired_V46_2.png",
        WORK / "collar" / "Sunghoon_Collar_BaseColor_V46_2.png": TEXTURES / "Sunghoon_Collar_BaseColor_V46_2.png",
        WORK / "collar" / "Sunghoon_Collar_ORM_V46_2.png": TEXTURES / "Sunghoon_Collar_ORM_V46_2.png",
    }
    textures = [copy(src, dst) for src, dst in texture_inputs.items()]
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
    if len(bpy.data.objects) != 83:
        raise RuntimeError("Expected 83 source objects")
    before = scene_snapshot()
    before_materials = material_state()
    regions = json.loads((WORK / "sleeve" / "sleeve_regions_v46_2.json").read_text(encoding="utf-8"))
    stages = {}
    stages["1_sleeves"] = apply_sleeves(regions)
    stages["2_coat"] = apply_coat()
    stages["3_collar"] = apply_collar()
    stages["4_face"] = apply_face()
    after = scene_snapshot()
    geometry = geometry_compare(before, after)
    original_uvs = original_uv_compare(before, after)
    if not geometry["all_objects_match"] or not original_uvs["all_original_uv_layers_unchanged"]:
        raise RuntimeError("Geometry/original UV freeze failed")
    assignments = material_report(before_materials, material_state())
    write_json(AUDIT / "material_assignments.json", assignments)
    # Explicitly persist one render UV per repaired mesh.
    for layer in bpy.data.objects[BODY].data.uv_layers:
        layer.active_render = layer.name == SLEEVE_UV
    for layer in bpy.data.objects[COLLAR].data.uv_layers:
        layer.active_render = layer.name == COLLAR_UV
    uv_layout = save_sleeve_uv_layout(regions)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER), compress=True)
    export = {"skipped": bool(args.skip_export)}
    if not args.skip_export:
        bpy.ops.object.select_all(action="DESELECT")
        for ob in bpy.context.scene.objects:
            if ob.type == "MESH" and ob.name != "Studio floor":
                ob.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", export_apply=True,
                                  use_selection=True, export_cameras=False, export_lights=False,
                                  export_animations=False, export_texcoords=True, export_normals=True,
                                  export_yup=True)
        export.update({"path": rel(GLB), "bytes": GLB.stat().st_size, "sha256": sha256(GLB),
                       "mesh_scope": "all meshes except Studio floor", "apply_modifiers": True,
                       "animations": False, "y_up": True})
    if sha256(source) != source_hash:
        raise RuntimeError("V46.1 source hash changed")
    evidence = copy_evidence()
    report = {
        "schema": "sunghoon.v46_2.build/1", "source": rel(source),
        "source_sha256_before_after": source_hash, "source_unmodified": True,
        "master": {"path": rel(MASTER), "bytes": MASTER.stat().st_size, "sha256": sha256(MASTER),
                   "textures_packed": True},
        "glb": export, "object_count": len(bpy.data.objects),
        "repair_order": ["sleeves", "coat", "collar", "face"], "stages": stages,
        "geometry_freeze": geometry, "original_uv_freeze": original_uvs,
        "material_assignment_report": "audit/material_assignments.json",
        "sleeve_uv_layout": uv_layout, "textures": textures, "evidence": evidence,
        "source_work_blends_copied": False, "git_operations": False,
    }
    write_json(AUDIT / "build_report.json", report)
    print(json.dumps({"master": str(MASTER), "glb": str(GLB) if GLB.exists() else None,
                      "geometry_pass": geometry["all_objects_match"],
                      "original_uv_pass": original_uvs["all_original_uv_layers_unchanged"],
                      "sleeve_pass": stages["1_sleeves"]["pass"]}, indent=2))


if __name__ == "__main__":
    main()