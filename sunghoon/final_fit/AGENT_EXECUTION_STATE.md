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

## Corrected assignment — reference fit on the EXISTING Flow head (2026-12-28, v2 latest)

**Status: corrected fit executed, verified and saved.** The first corrected-assignment delivery (v11, commit `da20403`, master SHA-256 `AEC01B61…A4D006`) was **REJECTED** after visual inspection (pale rectangular cheek patches, ghosted/overlapping facial features, stretched details, profile bands, poor three-quarter integration). That delivery is preserved for audit at `archive_rejected/face_fit_v11_failed/Sunghoon_FACE_FITTED_FINAL_rejected_da20403.blend` and is not used as evidence.

### Root causes found in the rejected `fit_face_projection.py`
- Front coordinates were clamped to a rectangle and sampled with `EXTEND`, so background/border pixels were stretched across the cheeks.
- The "cleaned" front portrait used by the fit (`portrait_clean_forehead.png`) itself contained the pale rectangular cheek infill; `portrait_square_skin.png` had similar nearest-skin patches.
- Front/side/back references were mixed by **surface normal** across 18,792 disconnected shells, so neighbouring shards sampled different references — producing the ghosted second eyes/mouth and jelly bands.
- Side-reference mouth/eye features and sideburn locks were sampled onto the cheeks in the transition arc; coverage holes fell back to rear-hair colour.

### Corrected method (v2, only UVs + material changed)
- One cylindrical `UVMap` on the existing head: `u = azimuth about the vertical head axis`, `v = height`. One 4096×2048 `SUNGHOON_FACE_FIT_ATLAS` built for the actual outer radius of the head (radius map from the head's own vertices), so the approved image follows the 3D surface. Colour depends only on (azimuth, height) → all overlapping/hidden shells agree; no second face possible.
- Front reference = untouched `sunghoon_portrait_square_1024.png` (approved closeup, real alpha matte); side plates = `sideL_head.png` / `sideR_head.png`. Calibration by landmark anchors measured on the actual mesh (crown top 1.697, hairline 1.548, eyes 1.5075, nose tip 1.471, mouth 1.444, chin 1.400; face centre x 0.043), piecewise-linear in height and lateral centre.
- Reference selection by azimuth only: front 0–50° (fade to 66°), side plates 50–108°, rear fade 108–132°. No `EXTEND`, no clamping.
- Frontal eye/nose/mouth features cleared from the side plates (normalised-convolution skin fill, skin-like sources only); the sideburn locks the front reference paints over the outer lower cheeks replaced by a local skin-gradient fill (sources restricted to skin-like pixels). A radius-based hair-strand rescue was tested (v15) and rejected (black patches on stray shells); disabled.
- Gap fill = skin (never rear hair) inside the face arc; rear = hair on the head, gold on the crown, skin on the nape; nape behind the ears kept hair-coloured.
- New material `MAT_FACE_FIT_CYLINDRICAL`: single packed image texture on the baked UVs (Principled, roughness 0.62). The old object-space graph `MAT_FACE_SOURCE_HEADCROWN_RETEXTURED` is removed from the saved master. Bake requirement satisfied — atlas is the baked texture, no procedural projection at render time.
- Version sequence: v1 (first cylindrical atlas) exposed inverted side-fade and hole-fill bugs; v2–v7 fixed weights/gap fill; v8–v14 fixed jaw hole colour, nape hair, side-plate feature removal and skin inpainting; v15 strand rescue rejected; final = v14 recipe.

### Final fitted deliverables
- Master: `F:\jhcse\jay\sunghoon\Sunghoon_FACE_FITTED_FINAL.blend` — SHA-256 `67CC4F6AFD1D12940DE801759156D5CB20031A368E38F0DDE8ACC3D996980B3E`, 93,976,702 bytes.
- GLB exported from that master: `F:\jhcse\jay\sunghoon\Sunghoon_FACE_FITTED_FINAL.glb` — SHA-256 `5EBDF2FEE03A5D4447701600038D2DC836CB1E61150E8BC1ACBF92D68FCEB381`, 76,457,936 bytes.
- QC renders (master): `renders/final_fit_qc/FINAL_front.jpg`, `FINAL_threequarter.jpg`, `FINAL_leftprofile.jpg`, `FINAL_rightprofile.jpg`; re-imported GLB renders: `work_fix/fix1/qc_glb/`.
- Reports: `work_fix/fix1/FACE_FIT_REPORT.md`, `verification_report.json`, `glb_reimport_report.json`.

### Verification
- Geometry preservation: SHA-256 over vertex coordinates + loop topology of the head is identical to the rejected master (`dd52ef7d…32498b`); body and neck digests identical too. Only head UVs/material changed.
- Master reopen: 3 objects; head 582,388 verts / 699,822 polys; material `MAT_FACE_FIT_CYLINDRICAL` with one image node (`SUNGHOON_FACE_FIT_ATLAS`, 4096×2048, packed); UV layer present.
- GLB fresh-process re-import: 3 meshes — head 699,822 tris (583,359 split verts), body 607,057 tris, neck 476 tris; same materials; embedded `face_panorama` 4096×2048 plus body images; head world bbox identical to master; re-import renders match master renders.

### Remaining limitations (honest)
- Texture/UV fit only, not a new sculpt, as required. The projected eyes follow the existing head's narrow eye opening, so they read narrower than the reference; the profile silhouette features come from the front projection and are softer than the side plate; the reference plates have slightly different proportions from the Flow head, so local stretch remains between anchors; a faint low-contrast tone variation (~10–15 %) remains on the right cheek where the reference sideburn was removed; the rear hair/crown uses hair/gold fallbacks and is not a full turntable material.
- No beauty-render campaign, new head, new hair, new crown, new body or replacement character was produced for this correction.

## Recovery V1 delivered (2026-12-28, branch recovery/sunghoon-face-v1, merged to main)

V3 (e8f3a60) is superseded. Recovery V1 re-bakes only the skin region of the untouched source checkpoint's head atlas from the approved references; geometry, UVs, material graph and all non-skin texels are identical to Sunghoon_HANDS_ON_FINAL.blend (SHA-256 FB819EA2...09AAE20F verified).
Delivery: sunghoon/final_fit/recovery_v1/ (Sunghoon_Recovery_FaceFit_V1.blend, SHA-256 F61627A1E0C9744119F9742BC13F584AD1C0A9AD7778E7001EF62C688BBAC93B; Sunghoon_Recovery_FaceFit_V1.glb, SHA-256 7E8E155D6C9961186E7310388D5B267E11C718040AAC9B7D286CA0499EBD889B; packed atlas SUNGHOON_RECOVERY_SKIN_ATLAS 4096 JPEG). Verification: fresh-process master reopen and fresh-scene GLB re-import passed; QC sheets in recovery_v1/qc and recovery_v1/comparisons. See recovery_v1/README.md and RECOVERY_REPORT.md.

## Recovery V1 Polish delivered (2026-12-28, branch recovery/sunghoon-face-v1-polish, main NOT modified)

Recovery V1 (c2caaf2) remains the baseline and is untouched. Polish refines the head albedo atlas only (geometry/UVs/materials/hashes identical to source and V1): pale ear-front fan curls recoloured as dark sideburn curls, ear limited to true ear islands with tightened/sharpened side plate, pure-black under-jaw shells and garbage-texel skin-island polygons re-skinned, hairline/ear/under-chin boundaries one-sided feathered. An experimental deletion of the curl shells was reverted (it exposed holes).
Delivery: sunghoon/final_fit/recovery_v1_polish/ (Sunghoon_Recovery_FaceFit_Polish.blend SHA-256 F19483008D15E2869E76485EB2E1A015DDF79A9B9C4C0D605C865EB7D3D411B4; GLB C82A093DC2665A36F835DC8D0FB6EA061FF0A84E3D9D88B60345BE3D98AED484; atlas SUNGHOON_POLISH_SKIN_ATLAS.jpg 97F08144BECDFE50DE38F3A644AAF561215DFA0C16E9FC7B1B8FFCA8B2174B5A). See recovery_v1_polish/README.md and EXECUTION_LOG.md. Main stays at c2caaf2 pending review.

## Recovery V1 Polish 02 delivered (2026-12-28, branch recovery/sunghoon-face-v1-polish-02, main NOT modified)

Geometry + localized texture pass on Polish. Identified white jaw/collar wedges as collar inner-lining shells (islands 6520/6985/10271/10918/13009/13524/13726/13545 on FACE_FLOW_TRELLIS2_SWAPPED_HEAD); reshaped 188 verts (tops compressed to symmetric z 1.4115 m, max -17.3 mm) and repainted as cream pleated lining; forehead/hairline staircase inside face shells 11682/11697/4180 softened with a localized 4.5 mm ramp. Curl-relief and ear-root rim smoothing were tested and reverted. Body/neck untouched; topology identical to source.
Delivery: sunghoon/final_fit/recovery_v1_polish_02/ (blend SHA-256 778A7B54E8A639B26347919D4487EAF5A717A256237F9E80E4E75274297D9F7B; GLB FED56FE63C7D83B0359138377B9F50F7DEA4C429499C0319A87D5B7F065CB635; atlas 436A5E7B3FCF16AB1F136F46E834ADD7899F84223B0AED88DCDE6B9476E13292). Main stays at c2caaf2.
