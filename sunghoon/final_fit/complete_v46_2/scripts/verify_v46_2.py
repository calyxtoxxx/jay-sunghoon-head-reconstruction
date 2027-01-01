#!/usr/bin/env python3
"""V46.2 automated validation (section 11).

Master mode compares V46.2 with V46.1/V46 fingerprints, original UVs, exact
material assignments, textures and export structure.  --glb runs in a separate
fresh Blender process, imports the GLB, and checks geometry/materials/textures.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

import bpy
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
WORK = ROOT / "work"
AUDIT = ROOT / "audit"
SOURCE = ROOT.parent / "complete_v46_1" / "Sunghoon_Complete_V46_1.blend"
MASTER = ROOT / "Sunghoon_Complete_V46_2.blend"
GLB = ROOT / "Sunghoon_Complete_V46_2.glb"
BODY = "Body_TRELLIS2_Costume"
COLLAR = "Collar_stand_V32_neckfix"
PUFF = "MAT_Sunghoon_PuffSleeve_V46_2"
COLLAR_MAT = "MAT_Sunghoon_Collar_V46_2"
sys.path.insert(0, str(SCRIPT_DIR))
import audit_v46_2 as fingerprint


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def uv_state():
    out = {}
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        layers = {}
        for layer in ob.data.uv_layers:
            a = np.empty(len(layer.data) * 2, dtype=np.float32)
            layer.data.foreach_get("uv", a)
            layers[layer.name] = hashlib.sha256(a.tobytes()).hexdigest()
        out[ob.name] = layers
    return out


def mat_indices(ob):
    return np.array([p.material_index for p in ob.data.polygons], dtype=np.int32)


def material_counts(ob):
    return dict(Counter(ob.data.materials[p.material_index].name for p in ob.data.polygons))


def image_nodes(mat):
    if not mat or not mat.node_tree:
        return []
    return [{"node": n.name, "image": n.image.name if n.image else None,
             "packed": bool(n.image.packed_file) if n.image else False,
             "size": [int(n.image.size[0]), int(n.image.size[1])] if n.image else None}
            for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage"]


def evaluated_record(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    coords = np.empty(len(me.vertices) * 3, dtype=np.float64)
    me.vertices.foreach_get("co", coords)
    coords = coords.reshape(-1, 3)
    world = coords @ np.array(mw, dtype=np.float64)[:3, :3].T + np.array(mw, dtype=np.float64)[:3, 3]
    me.calc_loop_triangles()
    rec = {
        "vertex_count": len(me.vertices), "polygon_count": len(me.polygons),
        "triangle_count": len(me.loop_triangles),
        "world_bounds_min": world.min(axis=0).tolist() if len(world) else [0, 0, 0],
        "world_bounds_max": world.max(axis=0).tolist() if len(world) else [0, 0, 0],
        "material_counts": dict(Counter(me.materials[t.material_index].name for t in me.loop_triangles)),
    }
    if ob.name in (BODY, COLLAR, "Skin"):
        points = []
        for tri in me.loop_triangles:
            for vi in tri.vertices:
                points.append(tuple(int(round(float(x) * 100000)) for x in world[vi]))
        points.sort()
        h = hashlib.sha256()
        for point in points:
            h.update(struct.pack("<qqq", *point))
        rec["triangle_corner_signature_sha256"] = h.hexdigest()
    ev.to_mesh_clear()
    return rec


def glb_json():
    with GLB.open("rb") as f:
        magic, version, total = struct.unpack("<III", f.read(12))
        length, kind = struct.unpack("<II", f.read(8))
        if magic != 0x46546C67 or version != 2 or kind != 0x4E4F534A:
            raise RuntimeError("Invalid GLB header")
        doc = json.loads(f.read(length))
    if total != GLB.stat().st_size:
        raise RuntimeError("GLB length mismatch")
    return doc


def verify_master():
    source = fingerprint.fingerprint_file("V46_1", SOURCE)
    source_uv = uv_state()
    source_body_indices = mat_indices(bpy.data.objects[BODY])
    source_collar_indices = mat_indices(bpy.data.objects[COLLAR])
    master = fingerprint.fingerprint_file("V46_2", MASTER)
    comparison = fingerprint.compare_versions({"c": master, "r": source}, "c", "r")
    master_uv = uv_state()
    uv_rows = []
    for name, layers in source_uv.items():
        for layer, digest in layers.items():
            uv_rows.append({"object": name, "layer": layer,
                            "unchanged": master_uv.get(name, {}).get(layer) == digest})
    body = bpy.data.objects[BODY]
    collar = bpy.data.objects[COLLAR]
    regions = json.loads((WORK / "sleeve" / "sleeve_regions_v46_2.json").read_text(encoding="utf-8"))
    puff = sorted(regions["sets"]["SLEEVE_LEFT_PUFF_V462"]["polygon_indices"] +
                  regions["sets"]["SLEEVE_RIGHT_PUFF_V462"]["polygon_indices"])
    hands = regions["sets"]["SLEEVE_EXCLUSION_HANDS_V462"]["polygon_indices"]
    body_indices = mat_indices(body)
    puff_slot = next(i for i, m in enumerate(body.data.materials) if m and m.name == PUFF)
    non_puff = [i for i in range(len(body_indices)) if i not in set(puff)]
    assignment = {
        "new_sleeve_material_faces": int(np.count_nonzero(body_indices == puff_slot)),
        "new_sleeve_only_on_puff": all(body_indices[i] == puff_slot for i in puff) and
                                   all(body_indices[i] != puff_slot for i in non_puff),
        "puff_face_count": len(puff),
        "hand_faces": len(hands),
        "hand_material_index_unchanged": bool(np.array_equal(body_indices[hands], source_body_indices[hands])),
        "all_non_puff_material_indices_unchanged": bool(np.array_equal(body_indices[non_puff], source_body_indices[non_puff])),
        "collar_material_indices_unchanged": bool(np.array_equal(mat_indices(collar), source_collar_indices)),
        "body_material_counts": material_counts(body), "collar_material_counts": material_counts(collar),
        "no_full_object_override": len(set(body_indices.tolist())) == 3,
    }
    body_mat = body.data.materials[0]
    puff_mat = bpy.data.materials.get(PUFF)
    collar_mat = bpy.data.materials.get(COLLAR_MAT)
    skin = bpy.data.materials.get("Skin")
    bsdf = next(n for n in skin.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    normal = next(n for n in skin.node_tree.nodes if n.bl_idname == "ShaderNodeNormalMap")
    materials = {
        "body_base": body_mat.node_tree.nodes["Image Texture"].image.name,
        "body_uv": body_mat.node_tree.nodes["UV Map"].uv_map,
        "puff_base": puff_mat.node_tree.nodes["Image Texture"].image.name,
        "puff_orm": puff_mat.node_tree.nodes["Image Texture.001"].image.name,
        "puff_uv": puff_mat.node_tree.nodes["UV Map"].uv_map,
        "collar_base": collar_mat.node_tree.nodes["Image Texture"].image.name,
        "collar_orm": collar_mat.node_tree.nodes["Image Texture.001"].image.name,
        "collar_uv": collar_mat.node_tree.nodes["UV Map"].uv_map,
        "body_images": image_nodes(body_mat), "puff_images": image_nodes(puff_mat),
        "collar_images": image_nodes(collar_mat), "skin_images": image_nodes(skin),
        "face": {
            "subsurface_weight": float(bsdf.inputs["Subsurface Weight"].default_value),
            "subsurface_radius": list(bsdf.inputs["Subsurface Radius"].default_value),
            "subsurface_scale": float(bsdf.inputs["Subsurface Scale"].default_value),
            "specular_ior_level": float(bsdf.inputs["Specular IOR Level"].default_value),
            "normal_strength": float(normal.inputs["Strength"].default_value),
        },
        "body_uv_flags": [{"name": u.name, "active": u.active, "active_render": u.active_render}
                          for u in body.data.uv_layers],
        "collar_uv_flags": [{"name": u.name, "active": u.active, "active_render": u.active_render}
                            for u in collar.data.uv_layers],
    }
    material_checks = {
        "coat_atlas_on_body": materials["body_base"] == "Sunghoon_BaseColor_CoatRepaired_V46_2",
        "coat_uses_original_UVMap": materials["body_uv"] == "UVMap",
        "sleeve_atlas_independent": materials["puff_base"] == "Sunghoon_Sleeve_BaseColor_V46_2",
        "sleeve_orm": materials["puff_orm"] == "Sunghoon_Sleeve_ORM_V46_2",
        "sleeve_uv": materials["puff_uv"] == "SleeveUV_V46_2",
        "collar_base": materials["collar_base"] == "Sunghoon_Collar_BaseColor_V46_2",
        "collar_orm": materials["collar_orm"] == "Sunghoon_Collar_ORM_V46_2",
        "collar_uv": materials["collar_uv"] == "CollarUV_V46_2",
        "all_repaired_images_packed": all(x["packed"] for key in ("body_images", "puff_images", "collar_images") for x in materials[key]),
        "face_verdict_C": math.isclose(materials["face"]["normal_strength"], 1.0, abs_tol=1e-6) and
                          math.isclose(materials["face"]["subsurface_weight"], 0.22, abs_tol=1e-6) and
                          math.isclose(materials["face"]["subsurface_scale"], 0.012, abs_tol=1e-6) and
                          math.isclose(materials["face"]["specular_ior_level"], 0.28, abs_tol=1e-6),
        "body_render_uv": any(x["name"] == "SleeveUV_V46_2" and x["active_render"] for x in materials["body_uv_flags"]),
        "collar_render_uv": any(x["name"] == "CollarUV_V46_2" and x["active_render"] for x in materials["collar_uv_flags"]),
    }
    doc = glb_json()
    export = {"path": GLB.name, "bytes": GLB.stat().st_size,
              "sha256": fingerprint.file_sha256(GLB), "generator": doc.get("asset", {}).get("generator"),
              "nodes": len(doc.get("nodes", [])), "meshes": len(doc.get("meshes", [])),
              "materials": len(doc.get("materials", [])), "images": len(doc.get("images", [])),
              "animations": len(doc.get("animations", [])),
              "image_names": [im.get("name") for im in doc.get("images", [])],
              "all_68_meshes_present": len(doc.get("meshes", [])) == 68}
    manifest = {"master": str(MASTER), "objects": {}}
    bpy.context.view_layer.update()
    for ob in bpy.context.scene.objects:
        if ob.type == "MESH" and ob.name != "Studio floor":
            manifest["objects"][ob.name] = evaluated_record(ob)
    write_json(AUDIT / "master_manifest.json", manifest)
    checks = {
        "geometry_and_transforms_match_V46_1": comparison["all_objects_match"],
        "all_83_objects_match": comparison["object_count_compared"] == 83 and comparison["all_objects_match"],
        "original_uvs_intact": all(x["unchanged"] for x in uv_rows),
        "material_assignments": all(v for k, v in assignment.items() if isinstance(v, bool)),
        "materials_and_textures": all(material_checks.values()),
        "glb_structure": export["all_68_meshes_present"],
    }
    report = {"schema": "sunghoon.v46_2.verification/1", "mode": "master",
              "overall_pass": all(checks.values()), "checks": checks,
              "geometry_comparison": comparison, "original_uv_checks": uv_rows,
              "material_assignment_checks": assignment, "material_checks": material_checks,
              "materials": materials, "export": export,
              "source_unmodified": source["source_file_unchanged"] and master["source_file_unchanged"]}
    write_json(AUDIT / "verification.json", report)
    print(json.dumps({"mode": "master", "overall_pass": report["overall_pass"], "checks": checks}, indent=2))
    if not report["overall_pass"]:
        raise RuntimeError("Master verification failed; see audit/verification.json")


def verify_glb():
    manifest = json.loads((AUDIT / "master_manifest.json").read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(GLB))
    bpy.context.view_layer.update()
    imported = {ob.name: ob for ob in bpy.context.scene.objects if ob.type == "MESH"}
    rows = []
    for name, expected in manifest["objects"].items():
        ob = imported.get(name)
        if ob is None:
            rows.append({"object": name, "match": False, "reason": "missing"})
            continue
        got = evaluated_record(ob)
        deltas = [abs(a - b) for key in ("world_bounds_min", "world_bounds_max")
                  for a, b in zip(expected[key], got[key])]
        signature_match = True
        if "triangle_corner_signature_sha256" in expected:
            signature_match = expected["triangle_corner_signature_sha256"] == got.get("triangle_corner_signature_sha256")
        match = (expected["triangle_count"] == got["triangle_count"] and max(deltas, default=0) <= 2e-5 and signature_match)
        rows.append({"object": name, "match": match, "triangle_count_master": expected["triangle_count"],
                     "triangle_count_glb": got["triangle_count"], "bounds_max_abs_delta": max(deltas, default=0),
                     "triangle_corner_signature_match": signature_match,
                     "vertex_count_master": expected["vertex_count"], "vertex_count_glb": got["vertex_count"],
                     "material_counts_master": expected["material_counts"], "material_counts_glb": got["material_counts"],
                     "material_counts_match": expected["material_counts"] == got["material_counts"]})
    body = imported.get(BODY)
    collar = imported.get(COLLAR)
    material_checks = {
        "body_puff_faces_23487": material_counts(body).get(PUFF) == 23487 if body else False,
        "body_original_sleeve_faces_16696": material_counts(body).get("MAT_Sunghoon_Sleeve_PBR") == 16696 if body else False,
        "collar_purple_triangles_1296": material_counts(collar).get(COLLAR_MAT) == 1296 if collar else False,
        "collar_cream_triangles_1008": material_counts(collar).get("Collar cream lining V32") == 1008 if collar else False,
    }
    required = {
        PUFF: ["Sunghoon_Sleeve_BaseColor_V46_2", "Sunghoon_Sleeve_ORM_V46_2"],
        "MAT_Sunghoon_TRELLIS2_PBR": ["Sunghoon_BaseColor_CoatRepaired_V46_2"],
        COLLAR_MAT: ["Sunghoon_Collar_BaseColor_V46_2", "Sunghoon_Collar_ORM_V46_2"],
        "Skin": ["sunghoon_skin_v3", "normal", "occlusion-roughness"],
    }
    textures = {}
    for mat_name, needles in required.items():
        mat = bpy.data.materials.get(mat_name)
        nodes = image_nodes(mat)
        names = [x["image"] or "" for x in nodes]
        textures[mat_name] = {"images": nodes, "required": needles,
                              "pass": all(any(needle in name for name in names) for needle in needles)}
    render_dir = ROOT / "renders" / "glb_reimport"
    render_views = ["full_body_front", "sleeve_left_front", "sleeve_right_front",
                    "coat_front_embroidery", "collar_front", "face_front"]
    render_paths = {v: str(render_dir / (v + ".png")) for v in render_views}
    checks = {"fresh_process_glb_import": True, "all_68_mesh_objects": len(imported) == 68,
              "geometry_matches_master": all(r["match"] for r in rows),
              "material_assignments_match": all(r.get("material_counts_match", False) for r in rows),
              "key_region_counts": all(material_checks.values()),
              "required_textures_assigned": all(x["pass"] for x in textures.values()),
              "reimport_appearance_renders_present": all(Path(p).is_file() for p in render_paths.values())}
    report = {"schema": "sunghoon.v46_2.glb_verification/1", "mode": "fresh_process_glb_reimport",
              "glb": str(GLB), "overall_pass": all(checks.values()), "checks": checks,
              "imported_mesh_count": len(imported), "geometry": rows,
              "material_checks": material_checks, "textures": textures,
              "appearance_render_paths": render_paths,
              "appearance_note": "Re-import renders use the master cameras/lights/world with all master meshes removed and the GLB imported; visual QC is recorded in AUDIT.md.",
              "geometry_tolerance": "bounds <=2e-5 m; exact sorted triangle-corner signatures at 1e-5 m for body, collar and Skin"}
    write_json(AUDIT / "glb_verification.json", report)
    print(json.dumps({"mode": "glb", "overall_pass": report["overall_pass"], "checks": checks}, indent=2))
    if not report["overall_pass"]:
        raise RuntimeError("GLB verification failed; see audit/glb_verification.json")


def main():
    # Blender leaves script arguments in sys.argv; test the token directly so
    # launcher-specific argument parsing cannot swallow it.
    if "--glb" in sys.argv:
        verify_glb()
    else:
        verify_master()


if __name__ == "__main__":
    main()