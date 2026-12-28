# Sunghoon Face Fit Recovery — V1 delivery

Recovery delivery for the Sunghoon face-fitting assignment. It replaces the failed V3 camera-projection
attempt (`e8f3a60`) with a texture-level recovery performed on the **untouched source checkpoint**.
No character was rebuilt: geometry, UVs, materials, rig-less objects, hair, crown, body, neck and outfit
are byte-for-byte the source; only the face/skin region of the existing Flow head's albedo atlas was re-baked
from the approved references.

## Source checkpoint (untouched)

| Item | Value |
|---|---|
| File | `F:/jhcse/jay/sunghoon/Sunghoon_HANDS_ON_FINAL.blend` (outside the repo, never overwritten) |
| SHA-256 | `FB819EA287BF86ED8C5A30AF4BBC15CCC474B10777ABBEF59E29D7CA09AAE20F` (verified, matches assignment) |
| Objects | `FACE_FLOW_TRELLIS2_SWAPPED_HEAD` (582,388 v / 699,822 tris), `SUNGHOON_REMAKE_BODY_NO_OLD_HEAD` (357,547 v / 607,057 tris), `GEO_Neck_Clean` (240 v) |
| References | `../refs/closeup.jpg` (approved frontal closeup, 1752x2336), `../refs/side.jpg` (approved right profile, 1530x2720), `../refs/threequarter.jpg`, `../refs/front.jpg`, `../refs/back.jpg` |

## Deliverables

| File | Bytes | SHA-256 |
|---|---|---|
| `Sunghoon_Recovery_FaceFit_V1.blend` — final editable master, all textures packed | 88,131,982 | `F61627A1E0C9744119F9742BC13F584AD1C0A9AD7778E7001EF62C688BBAC93B` |
| `Sunghoon_Recovery_FaceFit_V1.glb` — exported from that exact master, re-imported and inspected | 80,098,800 | `7E8E155D6C9961186E7310388D5B267E11C718040AAC9B7D286CA0499EBD889B` |
| `textures/SUNGHOON_RECOVERY_SKIN_ATLAS.jpg` — packed albedo also shipped separately (4096², JPEG q91 4:4:4) | 4,649,038 | `1F9A2DF0DFC7F3D6F0B0BD21E2752A09F7E6DFAFD10302FFA546BA1EE05CA807` |

### QC / comparisons / reports / scripts

- `qc/master/FINAL_{front,left34,right34,leftprofile,rightprofile,rear34,rear}.jpg` + `qc/master_sheet.jpg` — 7 neutral views rendered from the saved master in a fresh Blender process.
- `qc/zoom/ZOOM_*.jpg` + `qc/zoom_sheet.jpg` — head close-ups of the saved master.
- `qc/glb/GLB_*.jpg` + `qc/glb_sheet.jpg` — the same 7 views after importing the exported GLB into an empty fresh scene.
- `comparisons/before_after_sheet.jpg`, `comparisons/before_after_zoom_sheet.jpg` — identical rig, source checkpoint vs recovery.
- `comparisons/v3_failed_reference_sheet.jpg`, `comparisons/v14_cylindrical_superseded_sheet.jpg` — earlier rejected/superseded attempts kept only for audit.
- `reports/verify_blend.json`, `reports/source_baseline_verify.json`, `reports/verify_glb.json`, `reports/bake_stats.json`, `reports/delivery_manifest.json`.
- `textures/plates_preview/` — the cleaned front/side reference plates that were baked.
- `scripts/` — the full reproducible pipeline (`tps_front.py`, `build_plates.py`, `bake_recovery.py`, `make_blend.py`, `finalize_blend2.py`, `qc_views.py`, `qc_zoom.py`, `render_flat.py`, `make_sheet.py`, `make_compare.py`, `export_glb.py`, `verify_blend.py`, `verify_glb.py`, `detect_lm.py`, `gen_report.py`).

## What was wrong with the source (audit)

The Flow head is a 18,792-shell triangle soup whose single 2048² atlas (`atlas_C`) is an irregular island
mosaic. Flat-albedo renders of the source show:

- the front face is already a good, well-aligned projection of the approved closeup, but with pale
  rectangular in-painting blocks on both cheeks and the right forehead (leftovers of a pre-cleaned input image),
- the side face / ear regions carry a second set of dark "ghost" features (a projected eyebrow/mouth blob), grey
  pale blocks and blotchy ear texels,
- the ear cavity and neighbouring shells are painted black in the atlas, producing ragged black chunks in profile,
- dark sideburn locks from the reference are painted onto the cheeks,
- in profile the front-projected half meets the side-textured half in a hard vertical seam.

V3 failed because it re-warped the closeup onto hand-measured head landmarks (deforming the face into a
droopy expression), then selected only 17,238 of 699,822 polygons for projected materials, creating visible
material islands, gaps and borders. That approach was not repeated.

## What recovery V1 does

1. **Prepared references (Stage B).** MediaPipe landmarks are detected on the approved closeup and on a flat
   orthographic render of the source (478 semantic pairs). A thin-plate spline maps the closeup into the
   source's *own* front orthographic space, so the reference features land exactly where the Flow head already
   carries them (RMS landmark residual 0.0 px by construction; visual checker overlay confirms eyes/brows/nose/
   mouth alignment). The face oval is kept, and the sideburn locks / hair pixels on the cheek rim are replaced
   by smooth skin continuation (normalised-convolution fill), cool lavender shadow streaks on the right cheek
   are chroma-harmonised toward warm skin, and the area outside the oval is filled with smooth skin.
   A second plate is built from the approved right profile `side.jpg`, calibrated on the model's ear
   (1330 px/m, ear centre y=+0.005 m, z=1.492 m -> pixel (732,452)): ear kept intact, bare cheek/neck skin kept,
   sideburn/fringe hair replaced by skin fill (dark hair fill in the sideburn strip), tone-matched separately to
   the shadowed right and lit left side of the front plate. The left side uses the same approved profile plate
   mirrored (no separate left-profile photograph exists among the approved references).
2. **Skin-domain selection and bake (Stage C).**
   - front zone (|azimuth| <= 46°): polygons of skin shells that lie inside the closeup face oval or carry
     skin-like original texels;
   - side zone (46° < |azimuth| < 112°): iterative radial growth of the skin surface from the front seeds;
     original texels are overwritten with the plate colour unless the polygon is a protruding strand
     (radius > local skin radius + 2.8 mm) — those stay original dark hair;
   - ear volume (y -0.020..0.028 m, z 1.460..1.5225 m): every shell is overwritten so the ear becomes one
     coherent ear (original black-painted cavity shells included);
   - blending: front plate for |azimuth| <= 64°, smoothstep to the size-specific side plate over 64-78°.
   All colours are sampled per texel through the polygon's original UV triangle (barycentric 3D position ->
   orthographic plate coordinates) into a new 4096 x 4096 atlas that starts as the 2x upscaled original atlas,
   so all non-skin texels (hair, crown, collar, back, nape) remain the original approved textures.
   Bleed margin 0.9 texel prevents island-edge sampling artefacts. **75,835 of 699,822 polygons** are re-baked
   (11.2% of the atlas texels). The original `UVMap`, material `MAT_FACE_SOURCE_HEADCROWN_RETEXTURED` and its
   roughness/metallic graph are unchanged; only its base-colour image is replaced by the packed 4096²
   `SUNGHOON_RECOVERY_SKIN_ATLAS`. The atlas is finally stored as high-quality JPEG so the master stays under
   GitHub's 100 MB file limit.
3. **Checkpoints (Stage E).** Fourteen working iterations (v1a-v1l, plus flat-albedo diagnostics each round)
   drove: plate diagonal -> full occlusion/ghost removal -> ear coherence -> temple band protection -> side
   plate crease/cool-shadow removal -> side-specific tone matching -> chroma harmonisation -> sideburn hair strip.
   Working checkpoints remain outside the repo in `F:/jhcse/recovery_work/blends/`.

## Verification (fresh processes)

- Master reopen (Blender 5.3.1): head 582,388 v / 699,822 tris, body 357,547 v / 607,057 tris, neck 240 v / 194 polys (476 tris);
  all 5 images packed (`SUNGHOON_RECOVERY_SKIN_ATLAS` 4096² sRGB 4,649,038 bytes; `Image_0`, `Image_1`, `Image_1.001`, `Image_2`).
- Geometry/material/UV preservation: vertex-coordinate SHA-256, loop-topology SHA-256, material names and UV layer
  names of all three objects are **identical to the source checkpoint** (`reports/source_baseline_verify.json` vs `verify_blend.json`).
- GLB export from the exact master -> fresh empty-scene re-import: head 699,822 tris, body 607,057 tris, neck 476 tris; same 3 materials;
  `SUNGHOON_RECOVERY_SKIN_ATLAS` 4096² embedded; re-import renders (`qc/glb_sheet.jpg`) match the master renders.
- Visual QC inspected: straight front, left/right three-quarter, left/right profile, rear three-quarter and rear.

## Honest remaining limitations

- The fit is an albedo re-bake on the preserved Flow geometry; no sculpt, no topology change, no rig was added.
- The right/left cheek-to-ear transition is now continuous skin, but the plate resolution around the ear is
  softer than the closeup (the approved side reference head is small), and a few crinkled temple/ear-front
  micro-shells of the original Flow mesh read as pale skin flaps in tight profile close-ups
  (`qc/zoom_sheet.jpg`) — they are geometry of the source head, not material borders.
- Left profile uses the approved profile plate mirrored; the character's real left side may differ slightly.
- The head silhouette in profile is the original Flow silhouette, which is slightly fuller than `side.jpg`.
- Dark tassel/braid strips and painted hairline remain original geometry/atlas from the source (intended preservation).
- Stylised film character, not a photoreal likeness.

## Reproduce (from a clean work directory, Blender 5.3 + Python 3.12 with numpy/opencv/Pillow/scipy/mediapipe)

```
set WORK=F:/jhcse/recovery_work   (any writable work dir; scripts use this prefix)
1. blender -b --factory-startup -P scripts/render_flat.py -- <source.blend> %WORK%/flat_src SRC 1200
2. python scripts/detect_lm.py %WORK%/flat_src/SRC_front.png %WORK%/lm_srcfront.json refs/closeup.jpg %WORK%/lm_closeup.json
3. python scripts/tps_front.py 1200 %WORK%/front_tps            (registration sanity)
4. python scripts/build_plates.py                               (front + side plates, tone/chroma harmonisation)
5. python scripts/bake_recovery.py                              (selection + atlas rasterisation -> atlas_recovery_rgb.png)
6. python - <save atlas as JPEG q91 4:4:4> ; blender -b --factory-startup -P scripts/make_blend.py -- <source.blend> <atlas.png> <work.blend>
7. blender -b --factory-startup -P scripts/finalize_blend2.py -- <work.blend> <atlas.jpg> Sunghoon_Recovery_FaceFit_V1.blend
8. blender -b --factory-startup -P scripts/qc_views.py -- Sunghoon_Recovery_FaceFit_V1.blend qc/master FINAL
   blender -b --factory-startup -P scripts/qc_zoom.py  -- Sunghoon_Recovery_FaceFit_V1.blend qc/zoom ZOOM 0.20 0.045 0.0 1.515
9. blender -b --factory-startup -P scripts/verify_blend.py -- Sunghoon_Recovery_FaceFit_V1.blend reports/verify_blend.json
10. blender -b --factory-startup -P scripts/export_glb.py -- Sunghoon_Recovery_FaceFit_V1.blend Sunghoon_Recovery_FaceFit_V1.glb
11. blender -b --factory-startup -P scripts/verify_glb.py -- Sunghoon_Recovery_FaceFit_V1.glb reports/verify_glb.json qc/glb
```
(Git branch: `recovery/sunghoon-face-v1`, merged to `main` after hash verification.)
