# Sunghoon Face Fit — Recovery V1 Polish delivery

Focused refinement pass on [Recovery V1](../recovery_v1/) (branch `recovery/sunghoon-face-v1-polish`, based on `c2caaf2`).
Recovery V1 and the source checkpoint are **untouched**; this folder is additive. **`main` is not modified** — the branch is ready for review/merge.

## Source checkpoints (verified, untouched)

| Item | SHA-256 |
|---|---|
| `F:/jhcse/jay/sunghoon/Sunghoon_HANDS_ON_FINAL.blend` (original source) | `FB819EA287BF86ED8C5A30AF4BBC15CCC474B10777ABBEF59E29D7CA09AAE20F` |
| `../recovery_v1/Sunghoon_Recovery_FaceFit_V1.blend` (V1 master) | `F61627A1E0C9744119F9742BC13F584AD1C0A9AD7778E7001EF62C688BBAC93B` |
| `../recovery_v1/Sunghoon_Recovery_FaceFit_V1.glb` (V1 GLB) | `7E8E155D6C9961186E7310388D5B267E11C718040AAC9B7D286CA0499EBD889B` |
| `../recovery_v1/textures/SUNGHOON_RECOVERY_SKIN_ATLAS.jpg` | `1F9A2DF0DFC7F3D6F0B0BD21E2752A09F7E6DFAFD10302FFA546BA1EE05CA807` |

## Polish deliverables

| File | Bytes | SHA-256 |
|---|---|---|
| `Sunghoon_Recovery_FaceFit_Polish.blend` — final editable master, all 5 textures packed | 88,111,375 | `F19483008D15E2869E76485EB2E1A015DDF79A9B9C4C0D605C865EB7D3D411B4` |
| `Sunghoon_Recovery_FaceFit_Polish.glb` — exported from that exact master, re-imported and inspected | 80,078,172 | `C82A093DC2665A36F835DC8D0FB6EA061FF0A84E3D9D88B60345BE3D98AED484` |
| `textures/SUNGHOON_POLISH_SKIN_ATLAS.jpg` — packed head albedo also shipped separately (4096², JPEG q91 4:4:4) | 4,628,413 | `97F08144BECDFE50DE38F3A644AAF561215DFA0C16E9FC7B1B8FFCA8B2174B5A` |

Inside the .blend the replaced head base-colour image keeps the V1 datablock name `SUNGHOON_RECOVERY_SKIN_ATLAS`
(content = the new Polish atlas); the exported GLB embeds the same image under the file name `SUNGHOON_POLISH_SKIN_ATLAS`.

### QC / comparisons / reports / scripts

- `qc/master/FINAL_{front,left34,right34,leftprofile,rightprofile,rear34,rear}.jpg` + `qc/master_sheet.jpg` — final master, 7 neutral views (fresh process).
- `qc/zoom/ZOOM_*.jpg` + `qc/zoom_sheet.jpg` — head close-ups of the final master.
- `qc/closeups/CUST_{front,temple_L,temple_R,ear_L_34,ear_L_side,ear_L_back,ear_R_34,ear_R_side,ear_R_back,jaw_L,jaw_R,neck}.jpg`, `qc/closeups/FLK_{fleck_L,fleck_R}.jpg` + `qc/closeups_sheet.jpg` — close-up correction views (temples, ears front/side/back, jaw/neck).
- `qc/glb/GLB_*.jpg` + `qc/glb_sheet.jpg` — same 7 views after importing the exported GLB into an empty fresh scene.
- `comparisons/v1_vs_polish_sheet.jpg`, `comparisons/v1_vs_polish_zoom_sheet.jpg`, `comparisons/closeups_v1_vs_polish_sheet.jpg` — identical camera/light rig, Recovery V1 vs Polish.
- `reports/delivery_manifest.json`, `verify_blend.json`, `verify_glb.json`, `polish_bake_stats.json`, `selection_polish3.npz`.
- `scripts/` — polish pipeline (`polish_plates.py`, `polish_bake.py`, `make_polish_blend.py`, `finalize_blend2.py`, `qc_custom.py`, `qc_*_.py`, `make_closeup_compare.py`, `verify_*.py`, `probe_ear_tight.py`, `diag_mask_map.py`, view lists).
- `EXECUTION_LOG.md` — concise log of inspection, attempted approaches, kept/reverted steps and remaining defects.

## What was changed relative to Recovery V1

**Geometry: unchanged.** All three objects are byte-identical to the source checkpoint and to Recovery V1
(vertex-coordinate SHA-256, loop-topology SHA-256, material lists and UV layers match — `reports/delivery_manifest.json`).
An experimental deletion of the pale curl micro-shells was tried and **reverted**: ray probes showed those shells bridge a real
gap in the ear-front relief, and removing them exposed holes / grey interior. The final master keeps every vertex and polygon.

**Texture: the head's single albedo atlas was re-baked (replacing V1's atlas) with geometry-aware corrections:**

1. **Temple / ear-front crinkle relief ("fan curls" + sideburn root shells) — now dark hair instead of pale skin.**
   936 small shells (29,164 polygons) inside the band |azimuth| 46-94°, z 1.466-1.542 m, y -0.070..0.012 m are now textured with a
   dark-hair plate (built from the approved profile hair, strand-modulated), so the former pale "torn skin" ribbons read as dark
   sideburn curls hugging the ear front. Ear shells and the dark-original relief (13,510 polygons already dark brown/black) are untouched.
2. **Ear domain limited to real ear shells.** 89 ear islands (10,656 polygons) identified by tight silhouette raycasting from six side
   directions are overwritten with the side profile ear plate; the crinkled hair relief around/behind the ear keeps its original dark texture
   (V1's rectangular ear box was painting beige fill over that relief).
3. **Side plate refined.** Ear ellipse tightened to (734,443) rx 29 / ry 39 px to drop the side photo's under-lobe cast shadow wash;
   ear region unsharp-masked (0.85, sigma 2.2) for better definition; sideburn strip hair fill saved as a separate hair plate.
   Front plate unchanged from V1 (TPS-registered approved closeup, de-locked cheeks, chroma-harmonised; same build code).
4. **Under-jaw / under-ear pure-black shells -> skin.** 2,884 untextured pure-black polygons (old atlas colour 0,0,0) in the
   jaw/neck crease (z 1.392-1.470 m, |azimuth| 55-112°) are now skin-coloured; the black inner collar lining and the black tassel/braid
   geometry outside that zone stay original.
5. **Garbage-texel polygons inside skin islands -> skin.** 507 black / maroon / stray-coloured polygons belonging to predominantly-skin
   islands (>=80% skin) are overwritten (removes the maroon flecks and black dots seen on the V1 neck/jaw close-ups).
6. **One-sided feathered boundaries.** 8,840 skin polygons near dark hair (3.5 mm band above z 1.465 m) fade toward the dark hair colour
   (not the old pale atlas), and skin polygons near the lower jaw/neck boundary (7 mm band) fade toward the original under-chin texture.
   This replaces V1's hard sawtooth skin-to-hair edge and the torn under-chin line with a soft hairline / neck transition.
   Hair polygons themselves (non-skin originals) are never repainted.

Totals: 77,213 skin polygons (front 21,996 / side 13,041 / ear 10,656 / hair plates 29,164 / black shells 2,884 / skin-island gaps 507 at time of classification)
are written into the 4096² atlas = 1,867,624 texels (11.13%). The remaining texels stay the 2x bicubic upscale of the original atlas
(as in V1 — they are **not** pixel-identical to the original 2048² atlas, and the atlas is stored as JPEG q91 4:4:4, so texels are not
bit-preserved). The other four packed images (`Image_0`, `Image_1`, `Image_1.001`, `Image_2`) and all materials/UVs are unchanged.

## Verification

- Master reopen (fresh Blender 5.3.1): head 582,388 v / 699,822 tris, body 357,547 v / 607,057 tris, neck 240 v / 194 polys (476 tris);
  5 packed images incl. the 4096² `SUNGHOON_RECOVERY_SKIN_ATLAS` (4,628,413 bytes sRGB).
- Geometry/material/UV hashes identical to the source checkpoint and to Recovery V1 (see manifest).
- GLB exported from the exact final master -> fresh empty-scene import: head 699,822 tris, body 607,057 tris, neck 476 tris,
  3 materials, 5 embedded images incl. `SUNGHOON_POLISH_SKIN_ATLAS` 4096²; re-import renders (`qc/glb_sheet.jpg`) match master renders.
- Visual QC inspected: straight front, left/right three-quarter, left/right profile, rear three-quarter, rear, plus close-ups of both
  temples, both ears (front-3/4, side, back) and jaw/neck.

## Honest remaining limitations

- Geometry is unchanged, so profile sharpness of the ear is still bounded by the small head in the approved side photo (only mild sharpening added).
- A few thin pale slivers remain on the lower tips of some sideburn curls and along the hair relief edge in extreme close-up (`qc/closeups_sheet.jpg`).
- The mirrored approved right-profile plate is still used for the left ear/cheek (no approved left-profile photograph exists).
- The white inner-collar wedges, gold/purple collar shards and black braid strips are original garment geometry; they were left untouched.
- The head silhouette in profile is still the original Flow silhouette (slightly fuller than `side.jpg`).
- Texture is not bit-preserved: atlas re-baked (11.13% texels) + JPEG-compressed, as in V1; only the albedo atlas changed.
