# Head-bust to body integration — validation report

Branch: `pixal3d-face-refinement` • base commit: `95a6afe`

## 1. Input diagnosis (raw and welded)

| Asset | Raw verts/faces | Raw components | Welded verts/faces (1e-5 m) | Welded components | Boundary edges | Non-manifold edges | Degenerate faces |
|---|---:|---:|---:|---:|---:|---:|---:|
| `jay_head_dark_refined.glb` | 246,935 / 399,970 | 1,342 (UV-seam splits) | 199,935 / 399,970 | 1 | 0 | 0 | 0 |
| `jay_body_3view_00001_clean.glb` | 429,788 / 699,868 | 2,512 (UV-seam splits) | 349,872 / 699,868 | 1 | 2 (3-vert pinhole at y=0.946) | 9 | 0 |

Both assets are closed single solids after welding UV-seam duplicate vertices; the large raw component/boundary counts are glTF UV/material vertex splits, not holes.

- Coordinate system: glTF Y-up, +Z forward, metres; both objects import with identity rotation/scale in Blender (Z-up).
- Head bust bbox: x ±0.1589, y 0..0.30, z ±0.0862 (0.3178 × 0.30 × 0.1725 m).
  Neck cylinder: y 0.095–0.122; width 0.126 m at y=0.10, 0.085 m at y=0.11; depth centre z ≈ -0.029.
  Head (chin y≈0.122 → top 0.30): height 0.178 m, width 0.150 m.
- Body bbox: x ±0.385, y 0..1.80, z ±0.192. Collar/old-chin split at z ≈ 1.505; neck centre x ≈ 0.009, depth centre z ≈ 0.008; slab 1.495–1.506 spans x [-0.076, 0.094], z [-0.057, 0.075].

## 2. Integration method (fix_merge_bridge.js)

1. Import body; apply transforms; weld UV-seam duplicates (Merge by Distance 1e-5 m, UVs kept per loop).
2. Cut old body head with a filled-free bisect at **z = 1.505 m** (collar top / old chin bottom); keep below.
3. Import refined head bust; weld; place by direct vertex transform:
   **scale 1.40** (head height 0.178 → 0.249 m = 13.8% of 1.80 m, ≈7.2 heads tall), **top = 1.79 m**, x offset +0.009 m, Blender Y offset −0.0486 m (neck depth centres matched); derived local y=0 → world z=1.37 m.
4. Bisect bust at local **y = 0.094** (world z = 1.5016 m, neck just above its own T-shirt collar); keep above.
5. Join; select only the two boundary loops by position (head neck ring 225 edges + body collar opening 358 edges; guitar-strap cut loop and pinhole excluded), **Bridge Edge Loops** → 1,860 new faces forming a continuous neck-to-collar skin transition.
6. Fill remaining minor holes (strap cut loop 107 edges, pinhole 3 edges) with Fill Holes; weld 1e-5; recalculate normals outside.
7. Assign the bridged/filled faces a plain skin material `BridgeSkin` (base colour 0.60/0.47/0.38, roughness 0.62) because their inherited UVs are stretched.
8. Save editable .blend and export GLB.

## 3. Resulting geometry validation (welded 1e-5)

| Metric | Value |
|---|---:|
| Connected components | **1** |
| Boundary edges | **2** (the single 3-vertex pinhole at y=0.946 inherited from the original body; no boundary at the neck/collar) |
| Non-manifold edges | 485 (bridge/fill fan edges; no non-manifold edges existed in inputs except 9 in the body) |
| Degenerate faces | 0 |
| Faces / vertices (welded) | 851,645 / 425,493 |
| Total exported faces (incl. material splits) | 851,645 |
| Bbox | x ±0.385, z 0..1.79, y ±0.192 (1.79 m tall) |

Raw exported counts include UV/material splits: 1,109,943 verts / 247,591 components (3 materials: body, head, BridgeSkin).

A Boolean-union attempt was tested first and rejected: it produced 6 components, 8,532 boundary edges and 8 non-manifold edges because the body has layered shirt/strap self-intersections. The bridge method above is the delivered result.

## 4. Renders (previews/)

- `validate_color_views.png` — full character front, three-quarter, side
- `validate_neck_closeups.png` — neck close-up front, side, three-quarter
- `validate_clay.png` — clay render front, three-quarter, neck
- `validate_wireframe_neck.png` — wireframe around the neck connection

## 5. Exact modifications vs commit 95a6afe

- Added `pipeline/diagnose_assets.py`, `pipeline/fix_merge_bridge.js`, `pipeline/render_validation.js`, `pipeline/render_validation_clay_wire.js`, `pipeline/fix_merge_boolean.js` (rejected approach, kept for audit).
- Replaced `models/jay_full_refined_head.glb` with the bridged single-component result; added `models/jay_full_refined_head.blend`.
- Added `previews/validate_*.png`, `previews/geometry_diagnosis_inputs.json`, `previews/geometry_diagnosis_bridge.json`, `reports/merge_validation_report.md`.
- Original assets preserved: `models/jay_head_dark_refined.glb`, `models/jay_body_3view_00001_clean150k.glb` (and the full 700k body on the build machine).
- Removed obsolete hardcoded `baku_merge_head.js` cut-and-join usage from the delivered flow (kept in pipeline for history).

## 6. Known limitations / honest caveats

- A thin colour/UV seam line remains at the neck base (z≈1.505) where the bridged skin meets the body neckline; no gap or open boundary there.
- 485 non-manifold edges remain in the bridge/fill faces; they render correctly but a production cleanup pass (dissolve/multi-face fix) is still advisable.
- The 3-vertex pinhole at y=0.946 is inherited from the original body mesh.
- Face texture remains the planar front bake: ear/far-cheek and profile are approximate.
