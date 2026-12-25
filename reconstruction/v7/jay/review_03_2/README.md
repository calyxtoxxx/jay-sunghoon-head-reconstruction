# v7.1 visual acceptance review package (Milestone 03.2)

Built from the **actual v7.1 final mesh** (`reconstruction/v7/jay/v7_1/jay_head_blockout_v7_1.blend`, treated read-only; no v7.1 files or checkpoints were modified).
No beauty filters, no artificial face detailing, no material/lighting tricks: Blender Workbench single-colour neutral clay (studio "paint.sl", cavity on), frozen calibrated orthographic cameras copied from the v6 calibration (`reconstruction/v6/camera_calibration/cameras_jay.json`), native reference-crop framing for the four standard views and 3× renders at the identical camera/scale for close-ups and the high-resolution three-quarter.

## Images

### 1. Neutral clay - four calibrated views (native crop, 1×)
- `01_clay_front.png` (825×780), `01_clay_threequarter.png` (765×735), `01_clay_side.png` (735×780), `01_clay_back.png` (780×720)
- `01_clay_4view.png` (3372×890 sheet)

### 2. Original reference beside each render (identical crop grid, no per-view alignment)
- `02_ref_vs_clay_front.png`, `02_ref_vs_clay_threequarter.png`, `02_ref_vs_clay_side.png`, `02_ref_vs_clay_back.png`
- `02_ref_vs_clay_4view.png` (3372×1704: reference row over v7.1 row)

### 3. Close-ups from calibrated 3× renders (unretouched crops)
- `03_closeups_front.png`, `03_closeups_threequarter.png` (5 panels each: eyes/brows/orbital ridge, nose, mouth/lips, cheeks/zygomatic, jaw/chin)
- Individual crops: `03_front_eyes.png`, `03_front_nose.png`, `03_front_mouth.png`, `03_front_cheeks.png`, `03_front_jaw.png`, `03_threequarter_eyes.png`, `03_threequarter_nose.png`, `03_threequarter_mouth.png`, `03_threequarter_cheeks.png`, `03_threequarter_jaw.png`

### 4. Side-profile overlay (calibrated 3×, forehead / brow / nose / lips / chin labeled)
- `04_side_profile_overlay.png` (reference crop | v7.1 clay profile | overlay; cyan = v7.1 silhouette over the reference, magenta/cyan contour)
- `04_side_profile_overlay_only.png` (overlay panel only, labeled)

### 5. High-resolution neutral three-quarter render (surface quality)
- `05_threequarter_neutral_hi_res.png` (2295×2205, 3× calibrated camera, neutral clay, no filters)

## Build
- `make_review_03_2.py` (PIL/numpy) builds all sheets from `_src/` (3× calibrated renders produced by `v7_1/scripts/render_v7_1.py --res-scale 3.0` on the final blend) and the native final renders in `v7_1/renders/final/`.
- `_src/` holds the raw 3× native + framed renders and alpha passes (local working sources, not all committed).

## Short assessment (see chat / README summary)
- **Proportions vs reference:** silhouette-level proportions now track the reference in front (face half-widths within ≈0.7–2.5 mm over Z 1.37–1.43 m) and in profile (skin-band silhouette mean error ≈1.4 mm, nose tip on the reference tip coordinate). As a likeness the head still does not read as Jay.
- **Profile:** structurally coherent and the closest part to the reference; remaining: slightly convex/long nasal bridge, soft/slightly receded nasal base & underside, brow/glabella ~3–6 mm forward of the visible brow edge, thinner upper lip, deep/angular mentolabial crease, heavy lower chin contour; cranium too tall/round behind the hair-covered reference.
- **Three-quarter read:** does not identify Jay. It reads as a hairless mannequin: empty lidless eye sockets, diffuse zygomatic highlight, soft/lumpy near-cheek hollow (slightly gaunt), faint temple-forehead ridge, heavy chin/jowl transition, oversized ears.
- **Skull / cheeks / jaw / chin volume:** human-plausible but blockout level: cranium too spherical and wide at the upper face; cheekbone/hollow structure present but transitions soft; mandibular border not crisp with residual jowl fullness; chin pad present but heavy in three-quarter; ear proportion too large.
- **Fix before detailing (ranked):** (1) orbital blockout — eyelid/orbital-rim structure and socket depth so eyes are not open holes, plus a defined brow shelf; (2) cranium/forehead proportions — lower/narrow the dome, forehead plane and temporal line, smaller ears; (3) nose — sharper straight dorsum, defined alar wings and subnasale/columella base; (4) midface/cheek planes — smooth lumpy transitions, crisper zygomatic highlight, soften the hollow; (5) jaw/chin — crisp mandibular border/gonial angle, reduce jowl, balance mentolabial depth and chin pad; (6) fuller, better-defined lips; (7) surface cleanup of the residual temple/forehead ridge.

No hair, eyes/lashes or decorative details were added. Sunghoon was not started. Visual acceptance remains pending.
