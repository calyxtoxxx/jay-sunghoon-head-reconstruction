# Sunghoon Blender reconstruction — final execution state

## Original assignment
Blend the Sunghoon model in Blender hands-on to fix shapes and appearance, continuing autonomously until a clean, coherent replacement head and verified final deliverables exist.

## Final status
**COMPLETE** — clean replacement head built, assembled, saved, exported, re-imported, rendered from all key angles, and wired into the live showcase. The older `Sunghoon_HANDS_ON_FINAL.blend` checkpoint was preserved untouched.

## What was wrong
- `FACE_FLOW_TRELLIS2_SWAPPED_HEAD` was an 18,794-shell triangle-soup mesh with torn ear/cheek areas and an unavoidable black profile stripe.
- The earlier neck/collar was stacked geometry.
- The source crown was part of the fragmented head.

## Final construction
1. **Clean replacement head**: cropped the local MPFB anatomical base (`jay/mpfb/Jay_AnatomicalBase.blend`) to head + neck, closed the empty eye sockets with continuous caps, calibrated planar projection UVs to `portrait_square_skin.png`, removed painted forehead locks with an inpainted texture sample, and applied one subdivision level. Result: one connected head mesh, 4,249 vertices; head bounds fit the original target (`x -0.043..0.133`, `y -0.142..0.044`, `z 1.391..1.679`); hair and neck hide the open back/bottom.
2. **Materials**: front hemisphere uses `MAT_FACE_PROJECTED_CLEAN` with packed cleaned portrait; rear head/neck uses `MAT_SKIN_CLEAN`; avoids facial features wrapping onto the nape.
3. **Hair**: `GEO_Hair_Base` scalp underlayer plus `GEO_Hair_Strands`. Strand tubes use nasal meridian sweeps for side/front, Bezier rear/nape curtains, and layered fringe locks. Total hair system ~77,032 vertices; no grid helmet or patches.
4. **Crown rebuilt**: `COL_SUNGHOON_CROWN_CLEAN` contains the band, ridges, 8 gold prongs, 8 pearls, 8 sapphire gems and gold gem settings. Gold metallic material, ivory pearls, blue sapphires. Crown seated on the hair at z≈1.688, top ≈1.793.
5. **Preserved**: `SUNGHOON_REMAKE_BODY_NO_OLD_HEAD` (outfit, hands, boots, scepter, hair.. all original PBR textures) untouched; original master file not overwritten.

## Deliverables
- Master: `F:\jhcse\jay\sunghoon\Sunghoon_FINAL.blend` — SHA-256 `A6F1B4D0B6DA5A8BBC6FD81CF4E5A4B179812ED30E7AE4C5423D6C6E9BCF2F70`, 66,233,804 bytes.
- Portable GLB: `F:\jhcse\jay\sunghoon\showcase\sunghoon_final_clean.glb` — SHA-256 `795529238FBB46A52656C68A5844EC3C917F7CCFFAEED28F362B91A94FB0D4E3`, 51,723,776 bytes.
- Preserved old checkpoint: `Sunghoon_HANDS_ON_FINAL.blend` — SHA-256 `FB819EA287BF86ED8C5A30AF4BBC15CCC474B10777ABBEF59E29D7CA09AAE20F`.
- QC sheet: `renders/sunghoon_final_clean_sheet.jpg` (12 panels: bust 0/35/90/180/270/315/20 + body 0/35/90/180/315).
- Individual renders: `renders/final_clean_qc/`.
- Live browser captures: `showcase/final_capture_front.png`, `_threeq.png`, `_side.png`, `_back.png`.

## Verification
- Head connectivity: `inspect_islands.py` → **1 connected component**, 4,249 verts for `GEO_Head_Clean`.
- GLB fresh-process Blender re-import: **PASS** — 32 meshes, 472,384 vertices, 7 materials.
- Showcase headless Edge run (`scripts/capture_final_clean.mjs`): title `Sunghoon — Final Clean Reconstruction`, status `Ready — Final clean reconstruction`, `ready: true`, canvas 1280×900, **zero console/page errors**; all Front/Three-quarter/Side/Back buttons exercised and captured.
- Visual QC inspected: front, 3/4, side profiles (90/270), rear bust, rear 3/4 (315), full-body front/3/4/side/back. No black vertical gaps, no torn shells, no stacked neck, no pale cheek blocks.

## Honest limitations
- Stylized reconstruction, not a photoreal likeness or retopologized film asset.
- Eyes are softly rendered / partially open because the anatomical socket caps are small and the portrait projection supplies the eye detail.
- Exact profile shows a horizontally stretched eye band from front planar projection; the profile is coherent but not as detailed as the approved side reference.
- Crown is a clean stylized rebuild, not an exact duplicate of the old ornament.
- Hair and crown remain separate editable mesh objects, not a single fused manifold; body retains its source topology.

## Reproduce
```
blender -b --factory-startup -P work_fix/hands_on/build_clean_head.py -- work_fix/hands_on/clean_head_v17.blend
blender -b --factory-startup -P work_fix/hands_on/assemble_clean_sunghoon.py -- work_fix/hands_on/clean_head_v17.blend work_fix/hands_on/sunghoon_final.blend work_fix/hands_on/sunghoon_final.glb
blender -b --factory-startup -P work_fix/hands_on/render_assembled.py -- work_fix/hands_on/sunghoon_final.blend work_fix/hands_on/render_final_qc FINAL
node scripts/capture_final_clean.mjs
```

## Corrected assignment — reference fit on the EXISTING Flow head (latest, 2026-12-28)

The user corrected the priority after the clean replacement-head delivery: keep the existing `FACE_FLOW_TRELLIS2_SWAPPED_HEAD` and fit the approved facial reference onto it through projection / UV / material alignment. This was executed in `fit_face_projection.py`, which opens the preserved `Sunghoon_HANDS_ON_FINAL.blend` checkpoint and does not replace the head.

### What was actually modified
- Mesh `FACE_FLOW_TRELLIS2_SWAPPED_HEAD`: geometry unchanged, 582,388 vertices; material `MAT_FACE_SOURCE_HEADCROWN_RETEXTURED` node tree rebuilt with object-space projection.
- New packed reference images: `portrait_clean_forehead.png` (1024²), `sideL_head.png` (490×480), `sideR_head.png` (490×480).
- Existing packed atlas `atlas_C` retained as rear hair/crown source; existing roughness/metal texture chain retained.
- Body `SUNGHOON_REMAKE_BODY_NO_OLD_HEAD` and clean neck `GEO_Neck_Clean` preserved unchanged.

### Calibration achieved
- Front projection: `px = 531 + 975.2067*(x-0.045)/0.287`, `py = 536.5 - 975.2067*(z-1.537)/0.268`, converted to normalized UV. Calibrated to eyes/brows/nose/mouth/chin in front and three-quarter checks.
- Front pixels clamped below the forehead (x pixel 350..690, row 560..960) to clean portrait skin so no portrait-background stripes appear on cheeks/neck; above z≈1.555–1.578 the full reference remains so fringe/crown keep their real appearance.
- Side profiles use the calibrated right/left approved plates via depth axis, blended only on truly side-facing normals (|Nx| 0.58–0.93); profile detail fades below jaw z≈1.485–1.525 into uniform skin weight.
- Version iterations v1–v11 inspected; v1 had wrong vertical scale (pale/oversized face), v2–v3 had side-plate white cheek blocks, v4–v10 corrected scale and blend weights, v11 removed rectangular jaw glitches.

### Final fitted checkpoint
- `F:\jhcse\jay\sunghoon\Sunghoon_FACE_FITTED_FINAL.blend` — SHA-256 `AEC01B61D5A1B9FCA664735BA83D7081ECEB7B76FBBE8F15A3AD674AE8A4D006`, 96,965,990 bytes.
- Verified reopen: 3 objects, head 582,388 verts, material present, all three reference images packed.
- Intermediate viewport/QC checks: `work_fix/hands_on/fit_qc_v11/FIT11_000.jpg` (front), `_035.jpg` (three-quarter), `_090.jpg` and `_270.jpg` (profiles).

### Remaining limitations
- The reference fit is intentionally a material/projection fit, not a new sculpt. Facial anatomy remains the existing Flow base; eyes/brows/nose/mouth now align substantially with the approved portrait in front/three-quarter views.
- Exact profile retains some softened horizontal skin banding where the front plane transitions to the side plate; no rectangular glitch, black gap, or floating patch remains in the checked views.
- The procedural material projection is Blender-native; a future portable GLB from this fitted master would require baking the projected material first. No new GLB was claimed for this checkpoint.
