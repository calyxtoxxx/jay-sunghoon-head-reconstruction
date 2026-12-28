# Recovery V1 — technical report (Sunghoon existing-head face fit)

## 1. Audit

- Repository cloned from `calyxtoxxx/jay-sunghoon-head-reconstruction`, branch `main`, commit `e8f3a60` (= V3, failed).
- Source checkpoint located outside the repo at `F:/jhcse/jay/sunghoon/Sunghoon_HANDS_ON_FINAL.blend`;
  SHA-256 verified `FB819EA287BF86ED8C5A30AF4BBC15CCC474B10777ABBEF59E29D7CA09AAE20F` (matches assignment, never modified).
- Approved references: `sunghoon/final_fit/refs/closeup.jpg` (1752x2336, hash DB3251...137C) as primary face
  reference; `side.jpg` (1530x2720, right profile) as the only approved profile; `threequarter.jpg`, `front.jpg`,
  `back.jpg` reviewed. Earlier generated previews / masks / warped textures in the working copy were treated as
  intermediates, not references.
- Blender 5.3.1, Python 3.12 venv (numpy 2.5, opencv 5.1, Pillow 13, scipy 1.18, mediapipe 1.5).
- Source objects: `FACE_FLOW_TRELLIS2_SWAPPED_HEAD` (582,388 v / 699,822 tris, 18,792 UV islands, atlas_C 2048²),
  `GEO_Neck_Clean` (skin), `SUNGHOON_REMAKE_BODY_NO_OLD_HEAD` (PBR outfit/hands). No camera/light/rig in the file.

### Geometry vs texture findings

- Clay renders of the source show clean geometry: eye sockets, nose, lips, a complete ear, fringe/hair strands,
  crown. The silhouette in profile is sound. Geometry is not the problem.
- Flat-albedo (emission) renders from front / right / left revealed the real defects, all in the single UV-atlas texture:
  - front: face already a good closeup projection, but pale rectangular in-paint blocks on both cheeks and right
    forehead; white inner-collar wedges are legitimate clothing shells;
  - 3/4 and profiles: projected ghost eyebrow/mouth blob on the cheeks, grey pale blocks, blotchy ear texels,
    black-painted ear-cavity shells (ragged black chunks), dark sideburn locks painted on cheeks, hard vertical
    seam between the front-projected and side-textured halves.
- V3 diagnosis: its TPS landmark warp pulled the eyes/brows/nose/mouth into a droopy, deformed expression and its
  per-polygon visibility selection (17,238 of 699,822 polygons) created material islands, gaps and borders.
  Root cause was the reference warping + polygon selection, not texture resolution or camera count.

## 2. Method (implemented scripts in `scripts/`)

| Step | Script | Result |
|---|---|---|
| Flat references | `render_flat.py` | orthographic albedo renders (front/right/left) of the source and of checkpoints |
| Landmark registration | `detect_lm.py`, `tps_front.py` | MediaPipe 478 landmarks on closeup and on the flat front render -> TPS mapping closeup -> the source's own front pixel space (1200², 0.2 mm/px) |
| Front plate | `build_plates.py` | 2400² ortho plate: strong-face closeup (TPS-warped) inside the MediaPipe face oval, cheek-rim sideburn locks replaced by smooth skin continuation, cool/lavender shadow streaks chroma-harmonised to warm skin, outside filled with smooth skin |
| Side plate | `build_plates.py` | 1600² plate from approved `side.jpg` calibrated on the model ear (1330 px/m); ear + bare cheek/neck kept, hair replaced by skin fill, sideburn strip filled with hair colour; separate tone gains for the shadowed right side (x1.04-1.07) and lit left side (x1.30-1.43, ear kept at right-side gain) |
| Selection + bake | `bake_recovery.py` | per-texel barycentric sampling through each original UV triangle into a 4096² atlas initialised from the original atlas (2x upscale); 75,835 polygons re-baked (front 21,996, side 31,280, ear 22,559) |
| Blend | `make_blend.py`, `finalize_blend2.py` | original blend + new packed base-colour image `SUNGHOON_RECOVERY_SKIN_ATLAS` (JPEG q91 4:4:4, 4096²), orphans purged, compressed save |
| QC | `qc_views.py`, `qc_zoom.py`, `render_flat.py`, `make_sheet.py`, `make_compare.py` | same neutral camera/light rig for source, checkpoints, final master, GLB |
| Verification | `verify_blend.py`, `verify_glb.py`, `export_glb.py`, `gen_report.py` | fresh-process reopen, fresh-scene GLB re-import, hash manifest |

Selection rules (azimuth around vertical axis at x=0.045 m, y=0):
- front (|az| <= 46°): skin-shell polygons inside the closeup face oval or with skin-like original albedo;
- side (46° < |az| < 112°): iterative radial growth of the skin surface; a polygon is overwritten unless it is a
  protruding strand (radius > local skin radius + 2.8 mm), which stays original hair; dark on-skin ghost texels
  below the temple band are overwritten;
- ear box (y -0.020..0.028, z 1.460..1.5225, |x-cx| 0.050..0.125): all shells overwritten;
- region z 1.392..1.560 m; outside it (hairline above, crown, nape, neck, garment, back) every texel is original.

## 3. Iteration log (working checkpoints, outside repo)

| Tag | Change | Visible effect |
|---|---|---|
| v1a | first bake on original atlas; W = inside oval / skin-like on skin islands | front cheeks cleaned; ear chunks, ghost blobs, side patches remained |
| v1b | side zone: overwrite all polys of skin-flagged islands | ear/side worse: jagged shell islands, flat fill on hair |
| v1c | ear box overwrite all shells | ear coherent; side patches/ghost brows remained |
| v1d | naive protrusion test over whole side zone | flat skin painted on tight-lying hair (rejected) |
| v1e | bright-skin + dark-ghost rule below temple; front plate rim de-lock; smooth multiscale fill | cheeks clean; faint temple ghosts, cool band near ear |
| v1f | protrusion 2.8 mm, temple band raised to 1.523 m, full-gain side plate | coherent profile; blue-lavender patches on right cheek |
| v1g | side plate crease pixels removed | slight improvement |
| v1h | iterative skin growth; side-specific tone gain (right shadow vs left lit) | warmed right cheek; lavender streaks remained |
| v1i | ear excluded from radius seeds | wisps near ear stay dark |
| v1j | chroma harmonisation of cool streaks in front plate | **lavender streaks gone** |
| v1k | sideburn strip filled with hair colour; ear-weighted left gain | dark strip added, med_s skewed by strip (gain too high) |
| v1l | strip widened, med box moved below strip | **final**: natural left/right ears, balanced tones; shipped as V1 |

## 4. Verification summary (fresh Blender processes)

- Source vs final master (`reports/source_baseline_verify.json`, `reports/verify_blend.json`): for all three objects
  vertex coordinate SHA-256, loop topology SHA-256, material list and UV layer list are identical.
- Final master: 88,131,982 bytes, SHA-256 `F61627A1...BAC93B`; 5 packed images, `SUNGHOON_RECOVERY_SKIN_ATLAS` 4096²
  sRGB packed (4,649,038 bytes). Material `MAT_FACE_SOURCE_HEADCROWN_RETEXTURED` base colour -> new atlas; roughness/
  metallic mask chain untouched. Body/neck materials untouched.
- GLB: 80,098,800 bytes, SHA-256 `7E8E155D...BD889B`, exported from that master; fresh empty-scene import gives
  head 699,822 tris, body 607,057 tris, neck 476 tris, 3 materials, 5 embedded images (all 4096²/2048² as in master);
  re-import QC renders (`qc/glb/`) are visually identical to the master renders (`qc/master/`).
- Visual QC sheets: `qc/master_sheet.jpg` (7 views), `qc/zoom_sheet.jpg`, `comparisons/before_after_sheet.jpg`.

## 5. Remaining limitations (honest)

- Albedo/texture recovery on the preserved Flow geometry — no sculpt, no new topology, no rig.
- Ear/profile plate resolution is limited by the small head in the approved side photo; the ear reads soft in close-up.
- A few crinkled temple / ear-front micro-shells of the original Flow mesh appear as pale skin flaps in tight profile
  close-ups; they are source geometry, not pasted material borders.
- Left profile uses the approved right-profile plate mirrored (no approved left-profile photograph exists).
- Flow profile silhouette is slightly fuller than `side.jpg`.
- Tassel/braid strips and painted hairline stay original; stylised character, not a photoreal likeness.
