# Sunghoon existing-head face fit — correction report (2026-12-28)

## Scope
Fit the approved facial reference onto the **existing** `FACE_FLOW_TRELLIS2_SWAPPED_HEAD` inside `Sunghoon_FACE_FITTED_FINAL.blend`. No new head, hair, crown, body, character or beauty pipeline was built. Geometry of the head, body and neck is unchanged.

## Rejected predecessor (commit da20403)
`work_fix/hands_on/fit_face_projection.py` mixed three object-space projections by surface normal across the head's 18,792 disconnected shells. Root causes of the rejected look:

1. Front pixel coordinates were clamped to a rectangle and sampled with `EXTEND`; border/background pixels were stretched across the cheeks and jaw.
2. The "cleaned" front portrait (`portrait_clean_forehead.png`) already contained pale rectangular cheek infill; `portrait_square_skin.png` had similar nearest-skin patches.
3. Normal-based reference weights let adjacent shards sample different references → ghosted second eyes/mouth and horizontal bands.
4. Side-plate mouth/eye features and sideburn locks were sampled onto the cheek in the transition arc.
5. Coverage holes fell back to rear-hair colour on the lower face.

The rejected master is preserved at `archive_rejected/face_fit_v11_failed/Sunghoon_FACE_FITTED_FINAL_rejected_da20403.blend`. The old node graph is removed from the new master.

## Corrected mapping
Implemented in `build_panorama.py` + `apply_panorama_fit.py` (config `config.json`):

- **UVs:** cylindrical unwrap of the existing head, `u = (atan2(x-cx, -(y-cy)) + π)/2π`, `v = (z - 1.365)/0.34`. Seam-crossing polygons are wrapped; texture repeat is enabled. `cx = 0.043`, `cy = 0.0`.
- **Atlas:** 4096×2048 `SUNGHOON_FACE_FIT_ATLAS`. The radius at each (azimuth, height) is taken from the outermost head vertex in that direction, so the front and side samples are taken for the surface that is actually visible there. Colour is a function of (azimuth, height) only, so every overlapping or hidden shell in the 582k-vertex fragmented mesh resolves to the same colour — no patchwork/ghost face.
- **Front reference:** `sunghoon_portrait_square_1024.png` (untouched approved closeup projection, alpha matte used strictly). Not the corrupted/inpainted variants.
- **Side references:** `sideL_head.png` / `sideR_head.png`, only for the cheek/temple/ear arc.
- **Calibration (front):** vertical piecewise-linear anchors measured on the mesh: crown top 1.697 → row 27, crown base 1.595 → 300, fringe 1.562 → 378, hairline 1.548 → 465, eyes 1.5075 → 637.5, nostrils 1.471 → 773, mouth 1.444 → 855, chin 1.400 → 956, below-chin 1.375 → 1002. Lateral anchors per height map the reference's feature centres to the mesh's face centre (eyes 0.0435, nose 0.0405, mouth 0.041, chin 0.042); scale 0.0003707 m/px from the 232 px interpupillary reference spacing vs 0.086 m measured on the mesh.
- **Calibration (side):** eye 1.5075 → row 327, nose 1.471 → 388, mouth 1.444 → 425, chin 1.400 → 474; crown base 1.600 → 155, crown top 1.697 → 45; depth-axis anchors nose tip col 87 (y −0.1213), eye 150 (−0.098), ear front 240 (+0.020), ear back 300 (+0.055), back 395 (+0.1213); right image is the mirror at col 489−col.
- **Reference selection by azimuth only:** front weight 1 for |θ| ≤ 50°, smooth to 0 at 66°; side weight 1 from 66° to 108°, fading to rear at 132°. Never by surface normal.
- **Side-plate cleanup:** the side plates are only used behind the frontal arc, so their frontal eye/nose/mouth box (cols 55–195, rows 290–450; mirrored for the right) is replaced by normalised-convolution skin fill using skin-like sources only.
- **Front reference cleanup:** the sideburn hair locks that hang over the lower outer cheeks (rows 648–948, cols <395 or >645, dark pixels) are replaced by normalised-convolution skin fill using skin-like sources only (Gaussian σ = 16 px). Fringe, crown and inner features are untouched.
- **Fallbacks:** for heights below ~1.49 the gap fill is skin; the true rear is hair on the head, gold at crown height, skin at the nape; nape behind the ears is kept hair-coloured below the side→back fade.
- **Material:** `MAT_FACE_FIT_CYLINDRICAL` = Principled BSDF, base colour from the packed atlas, roughness 0.62; no object-space projection nodes.

## Verification
`verify_and_export.py` + `verify_glb.py`:

- Head geometry digest (vertex coords + loop vertex indices + loop totals) equals the rejected master: `dd52ef7d9948c3448af24d7a6fd5efdd173e8a17189be9e85072e04bd132498b`. Body and neck digests also identical. Head: 582,388 verts / 699,822 polys.
- New master reopens with 3 objects; head material `MAT_FACE_FIT_CYLINDRICAL` with one image node `SUNGHOON_FACE_FIT_ATLAS` (4096×2048, packed); UVMap present.
- GLB exported from the new master (`Sunghoon_FACE_FITTED_FINAL.glb`, 76,457,936 bytes) and re-imported in a fresh Blender process: head 699,822 tris / 583,359 split verts, body 607,057 tris, neck 476 tris, same material names, head bbox `(-0.06442, -0.12129, 1.377) .. (0.15442, 0.12129, 1.697)`, embedded `face_panorama` 4096×2048 plus body textures. Renders of the re-imported GLB are visually identical to the master renders (`qc_glb/`).

## Files and hashes
| File | Size (bytes) | SHA-256 |
|---|---|---|
| `Sunghoon_FACE_FITTED_FINAL.blend` | 93,976,702 | `67CC4F6AFD1D12940DE801759156D5CB20031A368E38F0DDE8ACC3D996980B3E` |
| `Sunghoon_FACE_FITTED_FINAL.glb` | 76,457,936 | `5EBDF2FEE03A5D4447701600038D2DC836CB1E61150E8BC1ACBF92D68FCEB381` |

## Reproduce
```powershell
$root = 'F:\jhcse\jay\sunghoon'
blender -b --factory-startup -P "$root\work_fix\fix1\export_head_verts.py" -- "$root\archive_rejected\face_fit_v11_failed\Sunghoon_FACE_FITTED_FINAL_rejected_da20403.blend" "$root\work_fix\fix1\head_verts.npz"
uv run --with pillow --with numpy --with scipy python "$root\work_fix\fix1\build_panorama.py" "$root\work_fix\fix1\config.json" "$root\work_fix\fix1\head_verts.npz" "$root\work_fix\fix1\atlas_rebuild"
blender -b --factory-startup -P "$root\work_fix\fix1\apply_panorama_fit.py" -- "$root\archive_rejected\face_fit_v11_failed\Sunghoon_FACE_FITTED_FINAL_rejected_da20403.blend" "$root\work_fix\fix1\atlas_rebuild\face_panorama.png" "$root\Sunghoon_FACE_FITTED_FINAL.blend"
blender -b --factory-startup -P "$root\work_fix\fix1\render_qc.py" -- "$root\Sunghoon_FACE_FITTED_FINAL.blend" "$root\renders\final_fit_qc" FINAL
blender -b --factory-startup -P "$root\work_fix\fix1\verify_and_export.py" -- "$root\archive_rejected\face_fit_v11_failed\Sunghoon_FACE_FITTED_FINAL_rejected_da20403.blend" "$root\Sunghoon_FACE_FITTED_FINAL.blend" "$root\Sunghoon_FACE_FITTED_FINAL.glb" "$root\work_fix\fix1\verification_report.json"
blender -b --factory-startup -P "$root\work_fix\fix1\verify_glb.py" -- "$root\Sunghoon_FACE_FITTED_FINAL.glb" "$root\work_fix\fix1\qc_glb" "$root\work_fix\fix1\glb_reimport_report.json"
```

## Honest limitations
- Texture/UV fit only. The eyes sit in the existing head's narrow eye opening and read narrower than the open reference eyes.
- Profile silhouette features are produced by the front projection and are softer than the side plate; the side plate owns only the cheek/temple/ear arc.
- The reference plates come from a slightly different head proportion set than the Flow head; landmarks are aligned by piecewise anchors, but local stretch remains between anchors.
- A faint low-contrast tone variation (~10–15 %) remains on the right cheek where the reference sideburn was removed; the left cheek and front views are clean.
- Rear hair/crown is covered by hair/gold fallbacks; it is not a full turntable-quality material. No back view was required or claimed.
