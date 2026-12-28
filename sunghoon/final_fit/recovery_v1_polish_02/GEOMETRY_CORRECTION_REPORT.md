# Geometry correction report — Polish 02

## Modified object
- **`FACE_FLOW_TRELLIS2_SWAPPED_HEAD`** (only object with vertex edits).

## Region / components modified
- Collar inner-lining shells (islands **6520, 6985** on the model −x side; **10271, 10918, 13009, 13524, 13726, 13545** on +x side).
- 2,430 polygons / 1,608 vertices in those shells; bounding box before: x −0.0014…0.0930, y −0.0339…−0.0104, z 1.3770…1.4288 m.

## What was changed
1. Exposed tops above z = 1.400 m compressed per wing so both wings end at z = 1.4115 m
   (left wing top 1.4160 → 1.4115, right wing top 1.4288 → 1.4115; compression factors 0.717 and 0.399).
2. Top vertices (z > 1.400 m) tucked radially toward the neck axis (0.045, 0) by up to 1.8 mm (proportional to height).

Measured (`reports/geometry_diff.json`):
- vertices moved: **188** of 582,388 (0.032 %), max displacement **17.43 mm** (downward z), mean over moved verts 4.95 mm
- moved z range: 1.4000…1.4288 m → 1.4000…1.4115 m
- vertex count 582,388 (unchanged), polygon count 699,822 (unchanged), loop topology SHA-256 identical to source
- head bbox unchanged (min z 1.37699997, max z 1.69699991)
- `SUNGHOON_REMAKE_BODY_NO_OLD_HEAD` and `GEO_Neck_Clean`: byte-identical coordinate hashes to source, untouched
- No modifiers added; no smoothing, no deletion, no remesh.

## Why
Ray probes at the neck-view white wedges hit polygons 266118/281490/289143/272496 and 497168/506160/489202/501066 — all in the inner-collar lining islands above, which rose 2.5–2.9 cm above the collar rim with mismatched heights, producing two flat white "horns". Shortening/symmetrising them turns them into an inner lining rim that sits inside the purple collar.

## How verified
- Fresh-process reopen + `verify_blend.py` + `geom_diff.py`.
- Neck close-ups (`qc/neck/NECK_*.jpg`) and before/after sheet (`comparisons/neck_polish_vs_polish02_sheet.jpg`), plus 7-view master QC and GLB re-import renders.

## Geometry repair experiments tested and rejected (not in final master)
1. **Curl relief smoothing** (`edit_curls.py`, 29,164 hairband polygons, 25,218 verts, 2× Laplacian factor 0.5): displaced mean 0.28 mm / max 2.36 mm; opened pale cracks between the paper-thin overlapping shells in `qc/c1` → visually worse, reverted.
2. **Ear-root cheek rim smoothing** (`edit_rim.py` on islands 14875/2439, 570 verts; `edit_rim2.py` incl. 15245, 989 verts, 3 iters): variant 1 negligible change + thin seam; variant 2 collapsed the thin crinkle shell 15245 into grey crack lines across the cheek → reverted.
3. (Prior pass) deleting curl shells exposes holes because they bridge a real gap.
