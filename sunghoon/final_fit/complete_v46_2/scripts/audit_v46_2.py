"""Read-only geometry fingerprint audit for Sunghoon V45/V46/V46.1.

Run with Blender 5.3:
  blender --background --factory-startup --disable-autoexec --python audit_v46_2.py

No .blend file is saved or modified. The only output is geometry_fingerprints.json
beside this script.
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
from datetime import datetime, timezone
from pathlib import Path

import bpy


VERSION_PATHS = {
    "V45": Path(r"F:\jhcse\jay-sunghoon-head-reconstruction\sunghoon\final_fit\complete_v45\Sunghoon_Complete_V45.blend"),
    "V46": Path(r"F:\jhcse\jay-sunghoon-head-reconstruction\sunghoon\final_fit\complete_v46\Sunghoon_Complete_V46.blend"),
    "V46_1": Path(r"F:\jhcse\jay-sunghoon-head-reconstruction\sunghoon\final_fit\complete_v46_1\Sunghoon_Complete_V46_1.blend"),
    "V46_2": Path(__file__).resolve().parents[1] / "Sunghoon_Complete_V46_2.blend",
}
OUTPUT_PATH = Path(__file__).resolve().parents[1] / "audit" / "geometry_fingerprints.json"
POSITION_SCALE = 1_000_000  # Quantize coordinates to 1e-6 scene units.
MATRIX_SCALE = 1_000_000_000  # Quantize matrix values to 1e-9 for comparison.
HASH_NAME = "sha256"


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def quantized(value: float, scale: int) -> int:
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"Non-finite transform/vertex value: {value!r}")
    return int(round(value * scale))


def new_digest(label: str):
    digest = hashlib.sha256()
    digest.update(label.encode("ascii"))
    digest.update(b"\0")
    return digest


def vertex_fingerprint(mesh) -> str:
    """Hash quantized, vertex-ordered local coordinates as little-endian int64 XYZ."""
    digest = new_digest("sunghoon.vertex_coordinates.v1")
    digest.update(struct.pack("<Q", len(mesh.vertices)))
    for vertex in mesh.vertices:
        co = vertex.co
        digest.update(struct.pack(
            "<qqq",
            quantized(co.x, POSITION_SCALE),
            quantized(co.y, POSITION_SCALE),
            quantized(co.z, POSITION_SCALE),
        ))
    return digest.hexdigest()


def topology_fingerprint(mesh) -> str:
    """Hash mesh counts and ordered polygon (loop_start, loop_total) topology records."""
    digest = new_digest("sunghoon.polygon_topology.v1")
    digest.update(struct.pack(
        "<QQQ", len(mesh.polygons), len(mesh.edges), len(mesh.loops)
    ))
    for polygon in mesh.polygons:
        digest.update(struct.pack("<II", polygon.loop_start, polygon.loop_total))
    return digest.hexdigest()


def polygon_indices_fingerprint(mesh) -> str:
    """Hash ordered polygon sizes and their exact vertex indices."""
    digest = new_digest("sunghoon.polygon_vertex_indices.v1")
    digest.update(struct.pack("<QQ", len(mesh.polygons), len(mesh.loops)))
    for polygon in mesh.polygons:
        digest.update(struct.pack("<I", polygon.loop_total))
        for index in polygon.vertices:
            digest.update(struct.pack("<I", int(index)))
    return digest.hexdigest()


def matrix_rows(matrix):
    return [[float(matrix[row][column]) for column in range(4)] for row in range(4)]


def matrix_fingerprint(matrix) -> str:
    digest = new_digest("sunghoon.world_matrix.v1")
    for row in range(4):
        for column in range(4):
            digest.update(struct.pack("<q", quantized(matrix[row][column], MATRIX_SCALE)))
    return digest.hexdigest()


def object_fingerprint(obj):
    transform = {
        "matrix": matrix_rows(obj.matrix_world),
        "matrix_sha256": matrix_fingerprint(obj.matrix_world),
        "location": [float(value) for value in obj.location],
        "rotation_mode": obj.rotation_mode,
        "rotation_euler": [float(value) for value in obj.rotation_euler],
        "rotation_quaternion": [float(value) for value in obj.rotation_quaternion],
        "rotation_axis_angle": [float(value) for value in obj.rotation_axis_angle],
        "scale": [float(value) for value in obj.scale],
    }
    record = {
        "type": obj.type,
        "world_transform": transform,
        "mesh": None,
    }
    if obj.type == "MESH" and obj.data is not None:
        mesh = obj.data
        record["mesh"] = {
            "data_name": mesh.name,
            "vertex_count": len(mesh.vertices),
            "edge_count": len(mesh.edges),
            "polygon_count": len(mesh.polygons),
            "loop_count": len(mesh.loops),
            "vertex_coordinates_sha256": vertex_fingerprint(mesh),
            "polygon_topology_sha256": topology_fingerprint(mesh),
            "polygon_vertex_indices_sha256": polygon_indices_fingerprint(mesh),
        }
    return record


def fingerprint_file(label: str, path: Path):
    if not path.is_file():
        raise FileNotFoundError(path)
    before_hash = file_sha256(path)
    before_stat = path.stat()
    print(f"[audit] Opening {label}: {path}", flush=True)
    bpy.ops.wm.open_mainfile(
        filepath=str(path),
        load_ui=False,
        use_scripts=False,
    )
    bpy.context.view_layer.update()
    objects = {
        obj.name: object_fingerprint(obj)
        for obj in sorted(bpy.data.objects, key=lambda item: item.name)
    }
    after_hash = file_sha256(path)
    after_stat = path.stat()
    if before_hash != after_hash or before_stat.st_size != after_stat.st_size:
        raise RuntimeError(f"Source file changed during read-only audit: {path}")
    return {
        "path": str(path),
        "file_size_bytes": before_stat.st_size,
        "file_mtime_utc": datetime.fromtimestamp(
            before_stat.st_mtime, timezone.utc
        ).isoformat(),
        "blend_sha256_before": before_hash,
        "blend_sha256_after": after_hash,
        "source_file_unchanged": True,
        "blender_version": bpy.app.version_string,
        "object_count": len(objects),
        "objects": objects,
    }


def component_equal(left, right, key):
    return left["world_transform"][key] == right["world_transform"][key]


def compare_versions(versions, candidate_label, reference_label):
    candidate = versions[candidate_label]["objects"]
    reference = versions[reference_label]["objects"]
    rows = []
    for name in sorted(set(candidate) | set(reference)):
        current = candidate.get(name)
        baseline = reference.get(name)
        if current is None or baseline is None:
            rows.append({
                "object": name,
                "status": "MISSING_IN_CANDIDATE" if current is None else "MISSING_IN_REFERENCE",
                "changed_fields": ["object_presence"],
                "mesh_geometry_match": False,
                "world_transform_match": False,
                "overall_match": False,
            })
            continue

        changed = []
        if current["type"] != baseline["type"]:
            changed.append("object_type")

        mesh_fields = [
            "vertex_coordinates_sha256",
            "polygon_topology_sha256",
            "polygon_vertex_indices_sha256",
        ]
        current_mesh = current["mesh"]
        baseline_mesh = baseline["mesh"]
        if (current_mesh is None) != (baseline_mesh is None):
            changed.append("mesh_presence")
        elif current_mesh is not None:
            for field in mesh_fields:
                if current_mesh[field] != baseline_mesh[field]:
                    changed.append(field)
            for field in ["vertex_count", "edge_count", "polygon_count", "loop_count"]:
                if current_mesh[field] != baseline_mesh[field] and field not in changed:
                    changed.append(field)

        transform_fields = {
            "world_matrix": "matrix_sha256",
            "location": "location",
            "rotation_mode": "rotation_mode",
            "rotation_euler": "rotation_euler",
            "rotation_quaternion": "rotation_quaternion",
            "rotation_axis_angle": "rotation_axis_angle",
            "scale": "scale",
        }
        for label, field in transform_fields.items():
            if not component_equal(current, baseline, field):
                changed.append(label)

        mesh_changed = any(
            field in changed
            for field in ["object_type", "mesh_presence", *mesh_fields,
                          "vertex_count", "edge_count", "polygon_count", "loop_count"]
        )
        transform_changed = any(field in changed for field in transform_fields)
        rows.append({
            "object": name,
            "status": "MATCH" if not changed else "MISMATCH",
            "changed_fields": changed,
            "mesh_geometry_match": not mesh_changed,
            "world_transform_match": not transform_changed,
            "overall_match": not changed,
        })

    matched = [row["object"] for row in rows if row["overall_match"]]
    mismatched = [
        row["object"] for row in rows
        if row["status"] == "MISMATCH"
    ]
    missing = [
        row["object"] for row in rows
        if row["status"].startswith("MISSING")
    ]
    mesh_geometry_mismatched = [
        row["object"] for row in rows if not row["mesh_geometry_match"]
    ]
    transform_mismatched = [
        row["object"] for row in rows if not row["world_transform_match"]
    ]
    return {
        "candidate": candidate_label,
        "reference": reference_label,
        "object_count_compared": len(rows),
        "matched_count": len(matched),
        "mismatched_count": len(mismatched),
        "missing_count": len(missing),
        "all_objects_match": not mismatched and not missing,
        "all_mesh_geometry_matches": not mesh_geometry_mismatched,
        "all_world_transforms_match": not transform_mismatched,
        "matched_objects": matched,
        "mismatched_objects": mismatched,
        "missing_objects": missing,
        "mesh_geometry_mismatched_objects": mesh_geometry_mismatched,
        "world_transform_mismatched_objects": transform_mismatched,
        "table": rows,
    }


def main():
    versions = {
        label: fingerprint_file(label, path)
        for label, path in VERSION_PATHS.items()
    }
    comparisons = {
        "V46_1_vs_V46": compare_versions(versions, "V46_1", "V46"),
        "V46_1_vs_V45": compare_versions(versions, "V46_1", "V45"),
        "V46_vs_V45": compare_versions(versions, "V46", "V45"),
        "V46_2_vs_V46": compare_versions(versions, "V46_2", "V46"),
        "V46_2_vs_V46_1": compare_versions(versions, "V46_2", "V46_1"),
        "V46_2_vs_V45": compare_versions(versions, "V46_2", "V45"),
    }
    against_v46 = comparisons["V46_2_vs_V46"]
    against_v45 = comparisons["V46_2_vs_V45"]
    verdict = {
        "geometry_freeze_status": (
            "PASS" if against_v46["all_objects_match"] else "FAIL"
        ),
        "v46_2_matches_v46_geometry_and_transforms": against_v46["all_objects_match"],
        "v46_2_matches_v46_mesh_geometry_only": against_v46["all_mesh_geometry_matches"],
        "v46_2_matches_v46_1_geometry_and_transforms": comparisons["V46_2_vs_V46_1"]["all_objects_match"],
        "v46_2_matches_v45_geometry_and_transforms": against_v45["all_objects_match"],
        "v46_2_matches_v45_mesh_geometry_only": against_v45["all_mesh_geometry_matches"],
        "statement": (
            "V46.2 matches every V46 object fingerprint and world transform; "
            "the V46-to-V46.2 geometry freeze is intact."
            if against_v46["all_objects_match"]
            else "V46.2 has object fingerprint or world-transform differences from V46; "
                 "see V46_2_vs_V46.table."
        ),
        "v45_difference_statement": (
            "V46.2 also matches every V45 object fingerprint and world transform."
            if against_v45["all_objects_match"]
            else "V46.2 differs from V45 for the objects listed in "
                 "V46_2_vs_V45.mismatched_objects and missing_objects."
        ),
    }
    report = {
        "audit": "Sunghoon V46.2 geometry freeze fingerprint audit",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "read_only": True,
        "blend_files_saved_or_modified": False,
        "hash_algorithm": HASH_NAME,
        "fingerprint_definitions": {
            "vertex_coordinates_sha256": (
                "SHA-256 of vertex count and vertex-ordered local XYZ coordinates, "
                "each quantized with round(value * 1e6) and packed as little-endian int64."
            ),
            "polygon_topology_sha256": (
                "SHA-256 of polygon/edge/loop counts followed by ordered polygon "
                "(loop_start, loop_total) records as little-endian uint32."
            ),
            "polygon_vertex_indices_sha256": (
                "SHA-256 of polygon/loop counts followed by each ordered polygon's "
                "loop_total and exact vertex indices as little-endian uint32."
            ),
            "world_transform.matrix_sha256": (
                "SHA-256 of row-major world-matrix values quantized with "
                "round(value * 1e9) and packed as little-endian int64."
            ),
        },
        "scope": (
            "All Blender objects; base mesh data (not evaluated modifier output) and "
            "object world/local transform properties. Materials are not compared."
        ),
        "versions": versions,
        "comparisons": comparisons,
        "summary_verdict": verdict,
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"[audit] Wrote {OUTPUT_PATH}", flush=True)
    for key, comparison in comparisons.items():
        print(
            f"[audit] {key}: {comparison['matched_count']} matched, "
            f"{comparison['mismatched_count']} mismatched, "
            f"{comparison['missing_count']} missing",
            flush=True,
        )
        for row in comparison["table"]:
            if not row["overall_match"]:
                print(
                    f"[audit]   {row['object']}: {row['status']} "
                    f"({', '.join(row['changed_fields'])})",
                    flush=True,
                )
    print(f"[audit] Verdict: {verdict['geometry_freeze_status']}", flush=True)


if __name__ == "__main__":
    main()
