# Sunghoon Face Fit — Recovery V1 Polish 02

Localized geometry repair + local texture fixes on top of Recovery V1 Polish (`08212cc`).
Branch `recovery/sunghoon-face-v1-polish-02`. Recovery V1, Recovery V1 Polish, `main` (`c2caaf2`) and the source checkpoint are untouched.

## Deliverables

| File | Bytes | SHA-256 |
|---|---|---|
| `Sunghoon_Recovery_FaceFit_Polish02.blend` (5 textures packed) | 88,102,824 | `778A7B54E8A639B26347919D4487EAF5A717A256237F9E80E4E75274297D9F7B` |
| `Sunghoon_Recovery_FaceFit_Polish02.glb` (exported from that exact master, re-imported & rendered) | 80,069,524 | `FED56FE63C7D83B0359138377B9F50F7DEA4C429499C0319A87D5B7F065CB635` |
| `textures/SUNGHOON_POLISH02_SKIN_ATLAS.jpg` (4096² JPEG q91 4:4:4) | 4,619,764 | `436A5E7B3FCF16AB1F136F46E834ADD7899F84223B0AED88DCDE6B9476E13292` |

Baselines re-verified untouched: Polish blend `F1948300…411B4`, Polish GLB `C82A093D…ED484`, V1 blend `F61627A1…BAC93B`, source `FB819EA2…E20F`.
(Inside the blend the replaced base-colour image keeps the datablock name `SUNGHOON_RECOVERY_SKIN_ATLAS`; the GLB embeds it as `SUNGHOON_POLISH02_SKIN_ATLAS`.)

## Exact objects / mesh regions behind each remaining defect (from Blender inspection)

All defects live on the single mesh object **`FACE_FLOW_TRELLIS2_SWAPPED_HEAD`** (582,388 v / 699,822 tris; material `MAT_FACE_SOURCE_HEADCROWN_RETEXTURED`, UV layer `UVMap`). `SUNGHOON_REMAKE_BODY_NO_OLD_HEAD` and `GEO_Neck_Clean` were not involved.

| Defect | Object / shell (island ids from the 18,792-island decomposition) | Real cause |
|---|---|---|
| **White triangular wedges beside the neck** | `FACE_FLOW_TRELLIS2_SWAPPED_HEAD`, islands **6520, 6985** (model −x side) and **10271, 10918, 13009, 13524, 13726, 13545** (model +x side); 2,430 polygons, 1,608 verts, z 1.377–1.429 m, y −0.053…−0.010 m. Ray probes: polys 266118/281490/289143/272496 (left) and 497168/506160/489202/501066 (right) | They are the **cream inner-collar lining** (visible inside the purple collar in the approved closeup `refs/closeup.jpg`), not neck skin: legitimate garment shells generated as crude flat horn-shaped panels, flat near-white albedo with no shading, exposed 2.5–2.9 cm above the collar rim, asymmetric heights (left top z 1.4146 / right top z 1.4288) |
| Cheek-to-temple / hairline staircase | `FACE_FLOW_TRELLIS2_SWAPPED_HEAD`, inside the big face shells **11682** (1857 polys, left forehead/temple/cheek, Wfrac 0.79), **11697** (694, left forehead top), **4180** (818, forehead top right) | pure **texture boundary** between plate-painted skin and original warm forehead/hair-root texels; geometry there is smooth (probe polys 519703/526598/507158/32398/42019 are hair-relief islands 485/684/14866/15569, untouched hair) |
| Dark curls / sideburn relief around ear front | 936 small relief islands (29,164 polys) in band | already dark-hair textured in Polish; paper-thin overlapping relief shells |
| Pale slivers at ear-root | cheek shells **14875** (1257), **15245** (862) rim + ear-shell rims | thin crinkled rim of the original Flow cheek shell; and lit skin visible between curls |
| Under-jaw / neck transition | big jaw shells + 42 black inner shells (re-skinned in Polish) | texture / soft feather already in Polish |

Close-up probes (ray-cast from the Blender cameras) and highlight renders are reproducible with `scripts/probe_custom.py` and `scripts/render_islands.py` (`reports/mask_collar_wings.npy`, `reports/mask_wingA.npy`).

## Corrections performed in this pass

**1. Geometry — collar lining wings (P1)** · `scripts/edit_wings.py`
- Object `FACE_FLOW_TRELLIS2_SWAPPED_HEAD`, 8 lining islands above (2,430 faces / 1,608 verts).
- Exposed tops above z = 1.400 m compressed proportionally per wing so both wings end at **z = 1.4115 m** (left 1.4160 → 1.4115, right 1.4288 → 1.4115; max vertex displacement **−17.3 mm**, mean over moved verts 4.95 mm, **188 vertices moved**; z after ∈ [1.4000, 1.4115] m).
- Top vertices tucked radially toward the neck axis by up to 1.8 mm.
- No smoothing (see rejected experiments), no vertex/polygon count change: 582,388 v / 699,822 tris, topology SHA-256 identical to source; body & neck untouched.
- Result: wings no longer read as two tall mismatched white horns; they sit as a symmetric inner-lining rim inside the collar.

**2. Local texture patch — wing fabric (P1)** · `scripts/patch_atlas.py`
- Only the 2,430 wing polygons' texels (191,673 texels) repainted in the existing Polish atlas: cream lining gradient (shadow 0.36/0.315/0.275 → lit 0.80/0.735/0.655) + soft irregular pleat folds (`sin(θ·26+z·31)` etc.). Removes flat white & blue-collar bleed.

**3. Local texture patch — forehead/hairline feather (P2)** · `scripts/patch_atlas.py`
- 5,689 plate-painted skin polygons with z > 1.490 m near any non-plated polygon (4.5 mm ramp to original warm skin/hair-root texels; 225,261 texels). Removes the rectangular staircase at forehead top/temples visible in `comparisons/`.

No full re-bake: the Polish atlas base stays; only 416,934 texels (≈2.5 % of the 4096² atlas) were overwritten, then JPEG q91 4:4:4.

## Rejected geometry experiments (tested in Blender, reverted, not in final master)

- **Curl relief smoothing** (`scripts/edit_curls.py`, 29,164-polys hairband, 2× Laplacian): opened pale cracks between the paper-thin overlapping relief shells → worse, reverted.
- **Ear-root rim smoothing** (`scripts/edit_rim.py` / `edit_rim2.py`, islands 14875/2439 and +15245, 570–989 verts): first variant negligible + thin seam; adding 15245 collapsed the thin crinkle sheet into grey crack lines → reverted.
- Earlier project evidence also stands: deleting the 469 curl shells exposes holes (curls bridge a gap).

## Verification

- Master reopened in a fresh Blender 5.3.1 process: 3 objects, 582,388 / 357,547 / 240 verts; 5 packed images incl. 4096² atlas; material list & UV layers unchanged.
- `reports/geometry_diff.json`: only 188 head vertices moved (z 1.400–1.4288 → 1.400–1.4115 m); topology identical; body/neck coordinate hashes equal to Polish baseline.
- GLB exported from the exact final master; fresh empty-scene re-import: head 699,822 tris, body 607,057 tris, neck 476 tris, 3 materials, 5 embedded images; re-import QC renders (`qc/glb_sheet.jpg`) match master renders.
- QC: `qc/master_sheet.jpg`, `qc/zoom_sheet.jpg`, `qc/closeups_sheet.jpg`, `qc/neck_sheet.jpg`, `qc/glb_sheet.jpg`; before/after in `comparisons/`.

## Remaining limitations (honest)

- Ear softness, mirrored right-profile plate on the left ear/cheek, original garment shards (gold/purple collar, braids, white collar wedges are now cream pleated lining but still coarse Flow shells) and Flow profile silhouette remain as in Polish.
- Curl relief shells still read slightly ragged in extreme ear close-ups; geometry smoothing was tried and rejected.
- Atlas is not bit-preserved (localized patches + JPEG), as in V1/Polish.
