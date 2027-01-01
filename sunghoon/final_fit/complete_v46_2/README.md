# Sunghoon Complete V46.2 — integrated material / UV milestone

V46.2 combines all four material and texture repairs in one master while keeping geometry frozen at the V46 baseline. The original `UVMap` and `SleeveUV` coordinate arrays are unchanged on every mesh.

## Deliverables

| Path | Size | Purpose |
|---|---:|---|
| `Sunghoon_Complete_V46_2.blend` | 41,685,915 bytes | Final master, 83 objects, all textures packed |
| `Sunghoon_Complete_V46_2.glb` | 38,583,264 bytes | Y-up GLB, 68 character meshes, 18 materials, 14 embedded images |
| `textures/` | — | Five repaired / final textures used by the master |
| `masks/` | — | Sleeve defect classes and coat region / gold-embroidery masks |
| `audit/` | — | Geometry, assignment, build, GLB, render and source-stage evidence |
| `scripts/` | — | Deterministic build, validation, render, comparison and orchestration scripts |
| `renders/` | — | 20 V46.2 views, supplied-baseline pairs, isolated current-V46.1 pairs, differences, UV reviews, GLB re-imports |
| `work/` | — | Read-only stage inputs and evidence; not duplicated into the deliverable folders |

Master SHA-256: `0dc94c1b08376ce7a0abde395cd4fa3e8e2a37925ef0ab8869b7b87a462d04af`  
GLB SHA-256: `dfeba68073ba39519b838add42817789b10fb38371625b0ce6281e02132ea72c`

## What changed in the integrated master

1. **Puff sleeves** — `Body_TRELLIS2_Costume` gains `SleeveUV_V46_2` and slot 2 `MAT_Sunghoon_PuffSleeve_V46_2`, assigned to exactly **23,487** puff faces (11,956 left + 11,531 right). The material uses the repaired `Sunghoon_Sleeve_BaseColor_V46_2.png` and `Sunghoon_Sleeve_ORM_V46_2.png` on the dedicated UV layer. All **5,029** hand faces keep their original material index; no full-object override is used.
2. **Coat** — body slot 0 `MAT_Sunghoon_TRELLIS2_PBR` now uses `Sunghoon_BaseColor_CoatRepaired_V46_2.png` with the original `UVMap`. `MAT_Sunghoon_PuffSleeve_V46_2` remains an independent material and keeps its own sleeve textures.
3. **Collar** — `Collar_stand_V32_neckfix` gains `CollarUV_V46_2`; slot 0 becomes `MAT_Sunghoon_Collar_V46_2` (648 faces, repaired base colour + ORM). The cream lining slot (504 faces) is unchanged.
4. **Face** — `Skin` applies verdict C: Subsurface Weight 0.22, Radius (1.0, 0.24, 0.12), Scale 0.012, Specular IOR Level 0.28, Normal Map Strength 1.0. No skin image or graph link changed.

Detailed face-level changes are in `audit/material_assignments.json`.

## Reproduce

Requirements: Blender 5.3.1, Baku `ba` on PATH, Node.js 24+, PowerShell.

```powershell
cd F:\jhcse\jay-sunghoon-head-reconstruction\sunghoon\final_fit\complete_v46_2
.\run_v46_2.ps1
```

The root wrapper calls `scripts\run_v46_2.ps1`. The pipeline runs:

1. `blender -b --factory-startup --python scripts\build_v46_2.py` — starts from read-only `complete_v46_1/Sunghoon_Complete_V46_1.blend`, applies sleeves → coat → collar → face, saves the packed master and exports the GLB. Stage-Two sleeve chart coordinates are read through a fresh-process `.npz` cache extracted read-only from `work/sleeve_uv/Sunghoon_Sleeve_V46_2_work.blend`; the work blend is never written.
2. `blender -b --factory-startup --python scripts\audit_v46_2.py` — V45/V46/V46.1/V46.2 geometry and transform fingerprints.
3. `blender -b --factory-startup --python scripts\verify_v46_2.py` — saved master, original UVs, assignments, packed textures, GLB structure.
4. `ba --session v462-build script scripts\render_v46_2.js` — 20 V46.2 views using the exact cameras/settings in `renders/cameras.json` (copied from `work/baseline_v46_1/cameras.json`).
5. Same render script in `source` mode — current V46.1 isolated-reference renders.
6. Same render script in `glb` mode — removes master meshes, imports the GLB and renders six appearance checks under the master cameras/lights/world.
7. `node scripts\compare_renders.mjs` — pixel metrics and 4× absolute difference images.
8. `ba --session v462-build script scripts\compose_v46_2.js` — pair sheets, category sheets, UV reviews and final review sheets.
9. `blender -b --factory-startup --python scripts\verify_v46_2.py -- --glb` — separate fresh-process GLB re-import validation.

`scripts\render_v46_2.js` selects master/source/GLB through `work\final_build\render_mode.json` to avoid PowerShell JSON-quoting differences across hosts.

## Stage scripts retained

The spec-named stage scripts are copied unchanged into `scripts/`: `isolate_sleeve_regions.py`, `rebuild_sleeve_uvs.py`, `reconstruct_sleeves.mjs`, `isolate_coat_regions.py`, `reconstruct_coat.mjs`, `isolate_collar.py`, `evaluate_skin_material.py`, plus `audit_v46_2.py`. Added integrated scripts: `build_v46_2.py`, `verify_v46_2.py`, `render_v46_2.js`, `compare_renders.mjs`, `compose_v46_2.js`, `pnglib.mjs`, `run_v46_2.ps1`.

The stage scripts contain their original standalone work-directory paths. The integrated `build_v46_2.py` is the supported reproducible path; it does not overwrite any stage work blend.

## Review entry points

- `renders/final_material_review.png` — supplied baseline (left) / V46.2 (right).
- `renders/final_material_isolated_review.png` — current V46.1 re-render (left) / V46.2 (right).
- `renders/comparison_{full_body,sleeves,coat,collar,face}.png`
- `renders/isolated_comparison_{full_body,sleeves,coat,collar,face}.png`
- `renders/uv/{sleeve,coat,collar}_uv_review.png`
- `renders/glb_reimport_review.png`
- `renders/v46_2_contact_sheet.png`

Full findings, baseline caveats and residual limitations are in `AUDIT.md`.