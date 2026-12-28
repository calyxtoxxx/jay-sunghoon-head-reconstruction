# Jay &amp; Sunghoon — Reference-Driven 3D Head Reconstruction

## Latest — Recovery V1 **Polish 02**: collar-lining geometry repair + localized hairline/lining patches (2026-12-28, branch `recovery/sunghoon-face-v1-polish-02`, not merged to `main`)

- **Delivery:** [`sunghoon/final_fit/recovery_v1_polish_02/`](sunghoon/final_fit/recovery_v1_polish_02/) — [README.md](sunghoon/final_fit/recovery_v1_polish_02/README.md), [GEOMETRY_CORRECTION_REPORT.md](sunghoon/final_fit/recovery_v1_polish_02/GEOMETRY_CORRECTION_REPORT.md), [MATERIAL_TEXTURE_REPORT.md](sunghoon/final_fit/recovery_v1_polish_02/MATERIAL_TEXTURE_REPORT.md), [EXECUTION_LOG.md](sunghoon/final_fit/recovery_v1_polish_02/EXECUTION_LOG.md).
- **Master:** `Sunghoon_Recovery_FaceFit_Polish02.blend` — 88,102,824 bytes, SHA-256 `778A7B54E8A639B26347919D4487EAF5A717A256237F9E80E4E75274297D9F7B`. **GLB:** `Sunghoon_Recovery_FaceFit_Polish02.glb` — 80,069,524 bytes, SHA-256 `FED56FE63C7D83B0359138377B9F50F7DEA4C429499C0319A87D5B7F065CB635`. **Atlas:** `textures/SUNGHOON_POLISH02_SKIN_ATLAS.jpg` — SHA-256 `436A5E7B3FCF16AB1F136F46E834ADD7899F84223B0AED88DCDE6B9476E13292`.
- **Identified & fixed:** the white jaw/collar wedges are the cream inner-collar lining shells (islands 6520/6985/10271/10918/13009/13524/13726/13545 on `FACE_FLOW_TRELLIS2_SWAPPED_HEAD`), reshaped in Blender (188 verts moved, tops compressed to one symmetric z = 1.4115 m, max −17.3 mm, radial tuck ≤1.8 mm; topology unchanged) and re-textured as cream pleated lining; hairline staircase inside face shells 11682/11697/4180 softened with a localized 4.5 mm ramp to original warm texels. Curl-relief and ear-root smoothing were tested and reverted (opened cracks).
- **QC:** [neck before/after](sunghoon/final_fit/recovery_v1_polish_02/comparisons/neck_polish_vs_polish02_sheet.jpg), [master sheet](sunghoon/final_fit/recovery_v1_polish_02/qc/master_sheet.jpg), [close-ups](sunghoon/final_fit/recovery_v1_polish_02/qc/closeups_sheet.jpg), [GLB re-import](sunghoon/final_fit/recovery_v1_polish_02/qc/glb_sheet.jpg).


## Latest — Recovery V1 **Polish**: geometry-aware sideburn / ear / hairline / neck refinements (2026-12-28, branch `recovery/sunghoon-face-v1-polish`, not yet merged to `main`)

Recovery V1 (`c2caaf2`) is kept untouched as the baseline. The polish pass refines the remaining integration defects around the temples, ear front, sideburns, jaw and neck.

- **Delivery folder:** [`sunghoon/final_fit/recovery_v1_polish/`](sunghoon/final_fit/recovery_v1_polish/) — [README.md](sunghoon/final_fit/recovery_v1_polish/README.md), [EXECUTION_LOG.md](sunghoon/final_fit/recovery_v1_polish/EXECUTION_LOG.md).
- **Polish master:** [`Sunghoon_Recovery_FaceFit_Polish.blend`](sunghoon/final_fit/recovery_v1_polish/Sunghoon_Recovery_FaceFit_Polish.blend) — 88,111,375 bytes, SHA-256 `F19483008D15E2869E76485EB2E1A015DDF79A9B9C4C0D605C865EB7D3D411B4`; geometry/UVs/materials byte-identical to source and V1; only the head albedo atlas changed.
- **Polish GLB:** [`Sunghoon_Recovery_FaceFit_Polish.glb`](sunghoon/final_fit/recovery_v1_polish/Sunghoon_Recovery_FaceFit_Polish.glb) — 80,078,172 bytes, SHA-256 `C82A093DC2665A36F835DC8D0FB6EA061FF0A84E3D9D88B60345BE3D98AED484`; fresh-scene re-import verified.
- **Polish atlas:** [`textures/SUNGHOON_POLISH_SKIN_ATLAS.jpg`](sunghoon/final_fit/recovery_v1_polish/textures/SUNGHOON_POLISH_SKIN_ATLAS.jpg) — 4096² JPEG q91 4:4:4, SHA-256 `97F08144BECDFE50DE38F3A644AAF561215DFA0C16E9FC7B1B8FFCA8B2174B5A`.
- **What changed:** the pale crinkle "fan curl" shells in front of both ears are now dark sideburn curls (hair plate); the ear uses only true ear shells (silhouette raycast) with a tightened, sharpened profile plate; pure-black under-jaw shells, garbage-texel skin-island polygons and the maroon/black flecks on the neck are re-skinned; hairline, ear boundary and under-chin boundary are one-sided feathered. Geometry untouched — a trial deletion of the curl shells was reverted after it exposed holes in the ear-front relief.
- **QC:** [master sheet](sunghoon/final_fit/recovery_v1_polish/qc/master_sheet.jpg), [close-ups sheet](sunghoon/final_fit/recovery_v1_polish/qc/closeups_sheet.jpg), [re-imported GLB sheet](sunghoon/final_fit/recovery_v1_polish/qc/glb_sheet.jpg), [V1 vs Polish](sunghoon/final_fit/recovery_v1_polish/comparisons/v1_vs_polish_sheet.jpg), [close-up V1 vs Polish](sunghoon/final_fit/recovery_v1_polish/comparisons/closeups_v1_vs_polish_sheet.jpg).
- **Status:** committed and pushed on `recovery/sunghoon-face-v1-polish`; `main` remains at `c2caaf2` until the polish delivery is reviewed.


## Latest — Face fit Recovery V1: reference-faithful skin re-bake on the preserved Flow head (2026-12-28, branch `recovery/sunghoon-face-v1`)

The V3 camera-projection fit (`e8f3a60`) is superseded. V3 is kept in the repository for audit only. Recovery V1 re-bakes the skin region of the untouched source checkpoint's head atlas from the approved references and leaves every other surface (hair, crown, garment, neck, back/nape) and all geometry untouched.

- **Delivery folder:** [`sunghoon/final_fit/recovery_v1/`](sunghoon/final_fit/recovery_v1/) — see its [README.md](sunghoon/final_fit/recovery_v1/README.md) and [RECOVERY_REPORT.md](sunghoon/final_fit/recovery_v1/RECOVERY_REPORT.md).
- **Final editable master:** [`Sunghoon_Recovery_FaceFit_V1.blend`](sunghoon/final_fit/recovery_v1/Sunghoon_Recovery_FaceFit_V1.blend) — 88,131,982 bytes, SHA-256 `F61627A1E0C9744119F9742BC13F584AD1C0A9AD7778E7001EF62C688BBAC93B`; all 5 textures packed (new `SUNGHOON_RECOVERY_SKIN_ATLAS` 4096²).
- **Final GLB (exported from that master, re-imported and inspected):** [`Sunghoon_Recovery_FaceFit_V1.glb`](sunghoon/final_fit/recovery_v1/Sunghoon_Recovery_FaceFit_V1.glb) — 80,098,800 bytes, SHA-256 `7E8E155D6C9961186E7310388D5B267E11C718040AAC9B7D286CA0499EBD889B`.
- **Source checkpoint (untouched):** `F:/jhcse/jay/sunghoon/Sunghoon_HANDS_ON_FINAL.blend`, SHA-256 `FB819EA287BF86ED8C5A30AF4BBC15CCC474B10777ABBEF59E29D7CA09AAE20F`. Geometry, UVs, material names and every non-skin texel are identical to it.
- **QC:** [master sheet](sunghoon/final_fit/recovery_v1/qc/master_sheet.jpg), [zoom sheet](sunghoon/final_fit/recovery_v1/qc/zoom_sheet.jpg), [re-imported GLB sheet](sunghoon/final_fit/recovery_v1/qc/glb_sheet.jpg), [before/after](sunghoon/final_fit/recovery_v1/comparisons/before_after_sheet.jpg), [before/after zoom](sunghoon/final_fit/recovery_v1/comparisons/before_after_zoom_sheet.jpg).
- **Method in one line:** MediaPipe landmarks register the approved closeup (`refs/closeup.jpg`) to the source's own front orthographic space by TPS; a cleaned 2400² front plate and an ear-calibrated `refs/side.jpg` plate are baked per texel through the original UV triangles of 75,835 skin polygons (front, cheek/ear side zone with protruding hair strands kept, ear volume) into the 4096² atlas; non-skin texels, UVs and the material graph are unchanged.
- **Honest limits:** albedo-only recovery (no sculpt/topology/rig change); the ear and profile are softer than the closeup because the approved side photo is small; a few crinkled temple/ear-front source micro-shells read as pale skin flaps in tight profile close-ups; the left profile uses the approved right-profile plate mirrored.


## Earlier attempt (superseded) — Face fit V3: visibility-aware camera projection on the existing Flow head (2026-12-28)

The cylindrical-atlas fit (commit `8cac72e`) has been superseded by a localized, visibility-aware camera-projected fit. Source checkpoint: `Sunghoon_HANDS_ON_FINAL.blend` (SHA-256 `FB819EA287BF86ED8C5A30AF4BBC15CCC474B10777ABBEF59E29D7CA09AAE20F`, untouched).

- **[Sunghoon_FACE_FIT_V3_FINAL.blend](Sunghoon_FACE_FIT_V3_FINAL.blend)** — 98,015,586 bytes, SHA-256 `078279B1638B9B9F678F7AC3F43B8A98CA6FF25FADE301B30B13C645C43EF9FE`. Existing head/body/neck geometry is byte-identical to the source (vertex + topology SHA-256); only the head gains face-projection UV layers and materials plus a baked face material. Original `UVMap` data and original `MAT_FACE_SOURCE_HEADCROWN_RETEXTURED` remain on every non-selected polygon. Final slots: original + `MAT_FACE_FIT_V3_BAKED` (17,238 affected polygons of 699,822). Packed baked atlas: 2048².
- **[Sunghoon_FACE_FIT_V3_FINAL.glb](Sunghoon_FACE_FIT_V3_FINAL.glb)** — 43,129,544 bytes, SHA-256 `3BE78C5F64352B3004B2FF43FAAB291FA9A067E80E2E5B5C1AC9BCEE76EABC43`, Draco-compressed, exported from the final master and re-imported in a fresh Blender process (head 699,822 tris, body 607,057 tris, neck 476 tris; both head materials and embedded textures present). Re-import renders match the master.
- **QC:** [face_fit_v3_sheet.jpg](sunghoon/final_fit/face_fit_v3/face_fit_v3_sheet.jpg) — Front / Three-quarter / Left profile / Right profile of the final master (`renders/final_qc/`) plus re-imported GLB views (`renders/glb_qc/`).
- **Method + report:** [scripts/face_fit_v3/](scripts/face_fit_v3/) and [FACE_FIT_V3_REPORT.md](sunghoon/final_fit/face_fit_v3/FACE_FIT_V3_REPORT.md), [verification_face_fit_v3.json](sunghoon/final_fit/face_fit_v3/verification_face_fit_v3.json), [visibility_report.json](sunghoon/final_fit/face_fit_v3/visibility_report.json).
- **What V3 does:** MediaPipe face-oval mask on the approved closeup → Delaunay piecewise-affine landmark warp into the front camera → parallel-ray BVH/depth visibility selection per polygon (13,491 front, 2,004 left, 1,743 right; 0 hidden selections) → localized material slots with camera-projected UVs via `world_to_camera_view` → Cycles bake into one atlas and one baked face material. Non-face polygons keep the original material. Tone gain is measured against the preserved original skin. Side plates are piecewise-affine warped and tone-matched; dark source-hair polygons are excluded via the preserved atlas luminance.
- **Honest limits:** texture/UV fit only; a soft boundary/tonal transition remains around the face oval at temples/forehead/jaw; dark fragments at the temple/sideburn/ear and in profiles are the preserved original hair/crown geometry; profiles are coherent but softer than the front. No new head, hair, crown, body, character or beauty pipeline was produced.

## Previous delivery — corrected reference fit on the EXISTING Flow head (2026-12-28)

The rejected projection fit (commit `da20403`) has been replaced. The corrected delivery is under **[`sunghoon/final_fit/`](sunghoon/final_fit/)**:

- **[Sunghoon_FACE_FITTED_FINAL.blend](sunghoon/final_fit/Sunghoon_FACE_FITTED_FINAL.blend)** — packed editable master with **one coherent cylindrical face atlas** (`u`=azimuth around the existing head's vertical axis, `v`=height) baked onto a new `UVMap` and material `MAT_FACE_FIT_CYLINDRICAL`. Built from the untouched approved front reference and cleaned profile plates; no `EXTEND`, no clamped pixels, no normal-based mixing, and no reuse of the old v11 node graph. Geometry of `FACE_FLOW_TRELLIS2_SWAPPED_HEAD` (582,388 verts), the body (357,547 verts) and `GEO_Neck_Clean` is byte-identical to the rejected master (verified by vertex/topology SHA-256); only the head UVs and material changed.
- **[Sunghoon_FACE_FITTED_FINAL.glb](sunghoon/final_fit/Sunghoon_FACE_FITTED_FINAL.glb)** — exported from that fitted master and re-imported in a fresh Blender process: head 699,822 tris, body 607,057 tris, neck 476 tris, same materials, embedded 4096×2048 face atlas; re-import renders match the master. The separate `showcase/sunghoon_final_clean.glb` remains the earlier alternative clean-head asset and is not evidence for this assignment.
- **[QC contact sheet](sunghoon/final_fit/renders/final_fit_sheet.jpg)** — Front / Three-quarter / Left profile / Right profile of the corrected master (`renders/final_fit_qc/`), plus renders of the re-imported GLB (`renders/final_fit_glb_qc/`). The old rejected renders remain under `renders/fit_qc_v11/` for audit only.
- **[Fit report](sunghoon/final_fit/FACE_FIT_REPORT.md)** and **[execution state](sunghoon/final_fit/AGENT_EXECUTION_STATE.md)** — root-cause analysis of the rejected fit, the corrected mapping, verification numbers and honest remaining limitations.
- **Scripts**: `sunghoon/final_fit/scripts/face_fit/` (`build_panorama.py`, `apply_panorama_fit.py`, `config.json`, `render_qc.py`, verification scripts). The rejected `fit_face_projection.py` is archived at `scripts/archive_rejected/fit_face_projection_v11_FAILED.py`.

Honest limits: this is a texture/UV fit only; the projected eyes follow the existing narrow eye opening, profile silhouette features are derived from the front projection, a faint low-contrast tone variation remains on the right cheek where the reference sideburn was removed, and the rear hair/crown uses hair/gold fallbacks. The earlier clean replacement-head master is preserved as a separate alternative asset.

---

# Original v5 reconstruction notes

**Status: FIRST-PASS CANDIDATES — LIKENESS GATE NOT PASSED — NOT RUNTIME-INTEGRATED.**

This repository contains an independent, reference-driven 3D reconstruction of two characters, **Jay** and **Sunghoon**, produced in **Blender 5.3** from the previously approved character turnarounds. The work replaces an earlier procedural/mannequin head approach with measured sculpts, separate facial geometry (eyeballs, brows, lashes), all-mesh hairstyles, and an automated clay comparison pipeline.

The honest assessment: this is a reproducible, materially improved **first pass**. Both heads still read as stylized characters rather than approved, faithful likenesses. No existing runtime asset was overwritten or integrated.

![Jay clay turnaround](jay/comparison/jay_clay_4view.png)

![Sunghoon clay turnaround](sunghoon/comparison/sunghoon_clay_4view.png)

## Final QA snapshot

| Character | Silhouette IoU (4-view mean) | Canny edge F1 (mean) | Front landmark QA (auto, IOD-normalized) |
|---|---|---|---|
| Jay | 0.827 | 0.104 | 0.170 IOD mean / 0.180 RMS |
| Sunghoon | 0.820 | 0.173 | 0.184 IOD mean / 0.186 RMS |

> QA metrics are relative trend indicators, not artistic approval. Silhouette IoU is inflated by best-fit scale/translation alignment; edge F1 is naturally low for smooth clay against textured references. The landmark figure re-detects MediaPipe points on the untextured clay render after silhouette alignment and is not directly comparable to the construction fit.

Full results and caveats: **[reports/FINAL_REPORT.md](reports/FINAL_REPORT.md)**  
Per-character remaining gaps: **[reports/DISCREPANCIES_JAY.md](reports/DISCREPANCIES_JAY.md)**, **[reports/DISCREPANCIES_SUNGHOON.md](reports/DISCREPANCIES_SUNGHOON.md)**  
Landmark methodology and tables: **[landmarks/README.md](landmarks/README.md)**

## What is in this repository

| Path | Contents |
|---|---|
| <code>jay/</code> | Final Jay head: <code>jay_head_v5.blend</code>, four-view clay renders, material previews, QA overlays/contact sheet, metrics JSON |
| <code>sunghoon/</code> | Final Sunghoon head: <code>sunghoon_head_v5.blend</code>, clay renders, material previews, QA comparison, metrics JSON (optional crown in separate collection) |
| <code>landmarks/</code> | Reference landmark datasets for both characters (181 points each across front / three-quarter / side / back), editable annotations, extraction script, 16 annotated overlays |
| <code>reports/</code> | Final report, Phase 0 environment / prior-model audit, source-integrity hashes, per-character discrepancy lists, Sunghoon worker notes |
| <code>source/</code> | Build scripts, hair modules, shared geometry/material library, QA pipeline, preview tools |
| <code>reconstruction/</code> | Reproducible working layout: baked FaceFit/MPFB bases, shared library, build + hair scripts, QA scripts |
| <code>references/views/</code> | Head crops extracted from the authoritative turnarounds (3× upscale) used for landmarks and QA |
| <code>tools/facefit-mpfb/</code> | MPFB landmark-vertex mapping and MediaPipe face-landmarker model needed by the build / QA helpers |

### Head projects

- **Jay:** <code>jay/jay_head_v5.blend</code> — 4,412-vertex / 4,384-face sculpted bust; separate procedural eyeballs + catchlights, mesh brows, upper lash ribbons, and 167 hair/cap/wisp mesh objects.
- **Sunghoon:** <code>sunghoon/sunghoon_head_v5.blend</code> — independently sculpted head (17,555 skin verts after one applied subdivision), separate eyes/brows/lashes, 136 lofted hair-lock ribbons + scalp volume (137 hair objects), and a separate optional 59-object crown collection. 207 mesh objects total.

Both are editable, independently built from their own measurements and parameter sets; Sunghoon is not a rescaled copy of Jay.

### Method (short)

1. **Reference measurement:** the approved turnarounds were split into four views and cropped 3× around the head. A 181-point landmark dataset per character records skull/hair silhouette, hairline, eyes/iris/lids/canthi, brows, nose bridge/tip/nostrils, mouth/lips, chin, jaw corners, ears and neck across available views. Front central-face points started from MediaPipe FaceMesh and were manually verified/corrected; profile, hair, silhouette and accessory points are manual.
2. **Base + sculpt:** the local FaceFit tool fitted an MPFB 2.0.18 base to the front landmark geometry. The fitted shape keys were baked, the body reduced to a head/bust, and reference-specific numpy sculpt fields applied: occipital depth compression, forehead/brow ridge, cheek and jaw/chin reshaping, nose bridge/tip/nostril/alar forms, lip volume, eyelid aperture and canthal tilt, ear reduction, neck proportions.
3. **Facial geometry:** separate UV-sphere eyeballs with procedural iris/pupil/limbal shader and catchlights, mesh eyebrow ribbons fitted to the sculpt BVH, and mesh lash line ribbons. Smooth procedural material masks are used only for lip/blush/nostril accents; clay renders ignore them.
4. **Hair:** all-mesh geometry — a scalp volume under-layer plus many tapered lofted lock/wisp ribbons shaped to front/side/back silhouettes. No cards or alpha textures.
5. **Automated comparison:** <code>reconstruction/qa/</code> renders head-only clay turnarounds in Blender, aligns each view to the reference and produces side-by-side, 50% overlay, Canny edge, silhouette IoU and landmark-error reports.

## Constraints honored

- No Hunyuan3D, no fused image-to-3D shells, no projected portrait textures or painted features hiding defective geometry.
- Real geometry for facial features; the material shader only tints lips/cheeks/nostrils.
- Both characters reconstructed independently from measured proportions.
- Previous working models and runtime assets were preserved untouched; all new outputs are versioned separately.
- Only local tools and resources were used; no API image-generation credits.

## Reproduce

**Prerequisites:** Blender 5.3.x with the MPFB 2.0.18 extension enabled; for QA, a Python environment with numpy, OpenCV, Pillow, SciPy and MediaPipe (the original workspace used a local venv and passed explicit interpreter paths).

From the repository root, the build scripts can be run directly because the baked input bases and tool mapping are included:

    # Rebuild Jay (stage3 = skin + features + hair) and write jay_head_v5.blend
    blender -b --factory-startup -P reconstruction/jay/build_jay_v5.py -- stage3

    # Rebuild Sunghoon (full = stage1 + stage2 + stage3 + final blend)
    blender -b --factory-startup -P reconstruction/sunghoon/build_sunghoon_v5.py -- full

    # Clay turnaround + comparison (choose your own Python with OpenCV/MediaPipe)
    python reconstruction/qa/run_iteration.py --char jay --blend jay/jay_head_v5.blend --views front,threequarter,side,back --compare-views front,threequarter,side,back --resolution 900 --samples 24 --image-python /path/to/python

    # Material (Eevee) previews
    blender -b --factory-startup -P reconstruction/shared/quick_studio.py -- --blend jay/jay_head_v5.blend --out previews --tag jay_final_beauty --zcenter 1.455 --scale 0.40 --views front,threequarter,side,back --res 900 --samples 32

The QA scripts default to Windows paths from the original workspace; override <code>--blender</code> and <code>--image-python</code> (or the environment variables documented in <code>reconstruction/qa/README.md</code>). The optional pass-2 previews in <code>source/shared/</code> show the FaceFit fitting step used to create the baked bases.

## Known gaps (not ready to approve)

1. **Likeness gate not met.** Both heads read as stylized young men with the correct styling cues, not as faithful portraits. Human visual inspection is still required.
2. **Hair** is the largest visual gap: smooth lofted locks read as sculpted bundles/leaves (Jay) or a structured helmet/bob with chevron part (Sunghoon); natural strand breakup, loose quiff flow and irregular flyaways are missing.
3. **Eyes/brows/lids:** no true double-eyelid fold, caruncle or tear line; lashes are simple ribbons; irises are procedural ramps without fibre detail; brows lack individual hair strokes.
4. **Nose/lips/skin:** nose tip/alar crease and lip vermilion/cupid's bow remain soft; skin is smooth procedural shading without UVs/texture/pore detail.
5. **Sunghoon's crown** is a simplified geometric stand-in without the reference's filigree and fleur-de-lis ornamentation.
6. **Production readiness:** no armature, shape keys, UV unwrap, GLB export, body/costume integration or runtime validation. Hair/crown are many separate editable objects rather than a game-optimized asset. This integration work was intentionally deferred until the head passes likeness review.

## Credits / provenance

- Source references: approved Flow character turnarounds; extracted head crops and comparison overlays are included for project review.
- FaceFit / MPFB 2.0.18: local open-source face-fitting and MakeHuman base tooling. MediaPipe Face Landmarker: landmark detection model (Apache-2.0).
- Blender 5.3.1, EEVEE, Cycles (OptiX used locally).
- Built and verified with local tools only.
