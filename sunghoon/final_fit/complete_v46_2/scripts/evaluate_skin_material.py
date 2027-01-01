#!/usr/bin/env python3
"""Deterministically apply the evidence-selected V46.2 face skin material.

Run with Blender 5.3:
    blender -b --python evaluate_skin_material.py

The source V46.1 blend is opened read-only. The output is written only beside
this script (the V46.2 face work directory). Mesh geometry, UVs, images,
cameras, lights, world, render settings and colour management are untouched.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import bpy

WORK_DIR = Path(__file__).resolve().parent
DEFAULT_SOURCE = Path(
    "F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/"
    "complete_v46_1/Sunghoon_Complete_V46_1.blend"
)
DEFAULT_OUTPUT = WORK_DIR / "Sunghoon_Complete_V46_2_skin.blend"
DEFAULT_RECEIPT = WORK_DIR / "evaluate_skin_material_receipt.json"

# Winner C: V46.1 subsurface/specular with the normal map returned to neutral.
CHOSEN = {
    "id": "C",
    "subsurface_weight": 0.22,
    "subsurface_radius": [1.0, 0.24, 0.12],
    "subsurface_scale": 0.012,
    "specular_ior_level": 0.28,
    "normal_strength": 1.0,
}

# Exact V46.1 baseline that the script expects to find before editing.
EXPECTED_SOURCE = {
    "subsurface_weight": 0.22,
    "subsurface_radius": [1.0, 0.24, 0.12],
    "subsurface_scale": 0.012,
    "specular_ior_level": 0.28,
    "normal_strength": 1.15,
}

UNCHANGED_INPUTS = (
    "Base Color",
    "Metallic",
    "Roughness",
    "IOR",
    "Alpha",
    "Normal",
    "Subsurface IOR",
    "Subsurface Anisotropy",
    "Specular Tint",
    "Coat Weight",
    "Sheen Weight",
    "Emission Strength",
)


def _close(a, b, tol=1e-6):
    if isinstance(a, (list, tuple)) or isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_close(x, y, tol) for x, y in zip(a, b))
    return abs(float(a) - float(b)) <= tol


def _skin_nodes():
    mat = bpy.data.materials.get("Skin")
    if mat is None or not mat.use_nodes or mat.node_tree is None:
        raise RuntimeError("Required material 'Skin' with a node tree was not found")
    nodes = mat.node_tree.nodes
    principled = next((n for n in nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    normal_map = next((n for n in nodes if n.bl_idname == "ShaderNodeNormalMap"), None)
    if principled is None or normal_map is None:
        raise RuntimeError("Skin graph must contain Principled BSDF and Normal Map nodes")
    return mat, principled, normal_map


def _read_settings(principled, normal_map):
    return {
        "subsurface_weight": float(principled.inputs["Subsurface Weight"].default_value),
        "subsurface_radius": [float(v) for v in principled.inputs["Subsurface Radius"].default_value],
        "subsurface_scale": float(principled.inputs["Subsurface Scale"].default_value),
        "specular_ior_level": float(principled.inputs["Specular IOR Level"].default_value),
        "normal_strength": float(normal_map.inputs["Strength"].default_value),
    }


def _unchanged_inputs(principled):
    values = {}
    for sock in principled.inputs:
        if sock.name not in UNCHANGED_INPUTS or sock.is_linked:
            continue
        raw = sock.default_value
        values[sock.name] = [float(x) for x in raw] if hasattr(raw, "__len__") else float(raw)
    return values


def _graph_state(mat):
    nt = mat.node_tree
    links = sorted(
        [l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name]
        for l in nt.links
    )
    textures = {}
    for node in nt.nodes:
        if node.bl_idname == "ShaderNodeTexImage" and node.image is not None:
            textures[node.name] = {
                "image": node.image.name,
                "colorspace": node.image.colorspace_settings.name,
                "packed": bool(node.image.packed_file),
                "size": [int(node.image.size[0]), int(node.image.size[1])],
            }
    return links, textures


def _fingerprint(scene):
    bpy.context.view_layer.update()
    result = {}
    for ob in scene.objects:
        if ob.type != "MESH":
            continue
        digest = hashlib.sha256()
        mw = ob.matrix_world
        for vert in ob.data.vertices:
            p = mw @ vert.co
            digest.update(f"{p.x:.6f},{p.y:.6f},{p.z:.6f};".encode("ascii"))
        result[ob.name] = {
            "verts": len(ob.data.vertices),
            "polys": len(ob.data.polygons),
            "sha256": digest.hexdigest(),
        }
    return result


def apply_chosen(source: Path, output: Path, receipt_path: Path) -> dict:
    source = source.resolve()
    output = output.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Source blend not found: {source}")
    if output == source:
        raise ValueError("Refusing to overwrite the source blend")
    if output.parent != WORK_DIR.resolve():
        raise ValueError(f"Output must stay inside the V46.2 work directory: {WORK_DIR}")

    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    mat, principled, normal_map = _skin_nodes()

    found = _read_settings(principled, normal_map)
    for key, expected in EXPECTED_SOURCE.items():
        if not _close(found[key], expected):
            raise RuntimeError(f"Unexpected V46.1 source setting {key}: {found[key]} != {expected}")

    before_geometry = _fingerprint(scene)
    links_before, textures_before = _graph_state(mat)
    unchanged_before = _unchanged_inputs(principled)

    principled.inputs["Subsurface Weight"].default_value = CHOSEN["subsurface_weight"]
    principled.inputs["Subsurface Radius"].default_value = CHOSEN["subsurface_radius"]
    principled.inputs["Subsurface Scale"].default_value = CHOSEN["subsurface_scale"]
    principled.inputs["Specular IOR Level"].default_value = CHOSEN["specular_ior_level"]
    normal_map.inputs["Strength"].default_value = CHOSEN["normal_strength"]

    applied = _read_settings(principled, normal_map)
    for key in CHOSEN:
        if key != "id" and not _close(applied[key], CHOSEN[key]):
            raise RuntimeError(f"Readback mismatch for {key}: {applied[key]} != {CHOSEN[key]}")

    links_after, textures_after = _graph_state(mat)
    after_geometry = _fingerprint(scene)
    unchanged_after = _unchanged_inputs(principled)
    mismatches = sorted(
        name for name in set(before_geometry) | set(after_geometry)
        if before_geometry.get(name) != after_geometry.get(name)
    )
    if mismatches:
        raise RuntimeError(f"Geometry fingerprint changed for: {mismatches}")
    if links_before != links_after or textures_before != textures_after:
        raise RuntimeError("Material graph wiring or texture bindings changed")
    if unchanged_before != unchanged_after:
        raise RuntimeError("An input outside the chosen configuration changed")

    bpy.ops.wm.save_as_mainfile(filepath=str(output))

    receipt = {
        "chosen": CHOSEN,
        "source": str(source),
        "output": str(output),
        "source_baseline_verified": True,
        "applied_readback": applied,
        "unchanged_inputs": unchanged_after,
        "material_graph_wiring_unchanged": True,
        "texture_bindings_unchanged": True,
        "geometry_frozen": True,
        "geometry_mismatches": mismatches,
        "mesh_count": len(after_geometry),
        "vertex_count": sum(v["verts"] for v in after_geometry.values()),
        "polygon_count": sum(v["polys"] for v in after_geometry.values()),
        "unchanged_scene_controls": {
            "engine": scene.render.engine,
            "resolution": [scene.render.resolution_x, scene.render.resolution_y],
            "view_transform": scene.view_settings.view_transform,
            "look": scene.view_settings.look,
            "exposure": scene.view_settings.exposure,
            "world": scene.world.name if scene.world else None,
        },
    }
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--receipt", type=Path, default=DEFAULT_RECEIPT)
    args, _ = parser.parse_known_args()
    receipt = apply_chosen(args.source, args.output, args.receipt)
    print(json.dumps({"chosen": receipt["chosen"], "output": receipt["output"], "geometry_frozen": receipt["geometry_frozen"]}, indent=2))


if __name__ == "__main__":
    main()
