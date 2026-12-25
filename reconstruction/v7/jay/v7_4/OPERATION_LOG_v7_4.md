# v7.4 operation log

## A. Automated geometry work (headless Blender on a copy of v7.3; no GUI strokes)
1. `scripts/prep_v74.py` — filled 4 hidden old-socket loops (90/40 verts per eye) with n-gons; ear pin/shrink warp (x-projection 60 % beyond |x|=66.5 mm, height 90 %, +4 mm back); removed old placeholder eyeballs. → `logs/verification_prep.json`.
2. `scripts/build_eyes_v74.py` — per eye separate meshes: Sclera (sphere R 12.5 mm, limbal opening 5.6 mm), Cornea (spherical cap R 8.2 mm, apex 1.1 mm proud), Iris (cap R_curv 20 mm, radius 5.7 mm), Pupil (cap radius 2.0 mm); centres (±0.0330, −0.1175, 1.4344); gaze 6° nasal, 1.5° down; materials V74_Sclera / V74_Cornea (alpha) / V74_Iris / V74_Pupil. → `logs/eye_parameters.json`.
3. `scripts/build_hair_v74.py` — collection `JAY_v74_Hair`: `HAIR_Cap` (scalp-following ellipsoid shell from forehead/temple/sideburn/nape hairline to crown) + swept lock ribbons: Crown 01–05 per side, PartFill, Top 01–02 per side, Bang 01–04 per side + Bang 05, ForeheadFill, TempleFill, Side (sideburn, SL1, SL2) per side, Back R0–R3 per side + N1–N2 per side, BackFill (BFC, BF2, BF3 per side). Iteration h1 (40 parts) → h2 (55 parts, added fills) → silhouette fit (x×0.94, crown z×0.72 above 1.52, back y×0.58 beyond 0.025).

## B. Real GUI sculpting sessions (`gui_ctl_v7.py` + `v7lib.py`, raw logs in `logs/`)
- **S1 — eyelids + brow** (`sculpt_s1_eyelids.py`, `s1_eyelids_brow.json`): 19 strokes, 19 changed (front 13, threequarter 6; Draw 9 incl. SUBTRACT, Smooth 10; all X-symmetric). Front: upper-lid rim SUBTRACT ×2, brow shelf SUBTRACT ×2, glabella SUBTRACT, tear-trough ADD, fold ridge ADD; Smooth rim/brow/lower-lid/inner canthus/outer canthus/glabella. TQ: brow SUBTRACT, lid rim SUBTRACT; Smooth brow/lid-fold/lower-lid/inner canthus. → `checkpoints/v74_s1_eyelids.blend`.
- **S2 — proportions + controlled asymmetry** (`sculpt_s2_proportions.py`, `s2_proportions_asym.json`): 40 strokes, 38 changed (front 21, side 7, TQ 12; Grab 8, Draw 18, Smooth 12, Inflate 2; 35 symmetric + 5 asymmetric). 1 miss: side "crown top down" (started off-surface; the TQ/front crown Grabs took effect).
  - Front (symmetric): crown lower Grab, upper-face width Grab, temple Grab, jaw side widen Grab, chin side widen Grab, brow shelf SUBTRACT, alar flare SUBTRACT, tip ADD, cheek hollow ADD, upper/lower lip ADD; Smooth brow/jaw/chin/alar/cheek.
  - Side (symmetric): dorsal convexity SUBTRACT, bulbous tip top SUBTRACT, tip point ADD, chin pad ADD; Smooth mentolabial/nasal bridge. (crown top Grab missed).
  - TQ (symmetric): cranium mid-side Grab, temple Grab, cheek hollow ADD, upper/lower lip ADD, mandible border ADD, jowl SUBTRACT, zygomatic Inflate; Smooth cheek plane, temple-cranium, jawline, lip line.
  - Asymmetry (X symmetry OFF, front): +X outer brow arch ADD, −X upper lid lower ADD, +X mouth corner lift ADD, +X cheekbone Inflate, brow-tail Smooth.
  - → `checkpoints/v74_s2_proportions.blend`, `v74_s3_final.blend` (= `jay_head_blockout_v7_4.blend` after hair v3 build).

## C. Renders / QA / verification
- `render_v7_4.py` (calibrated Workbench, MATERIAL colour mode): p0, s1, h1, h2, final 1×; final_hi 3× (front/TQ/side); hair2x 2× framed; `make_compare_v7_1.py` final; `render_topology_v74.py` orbit 3× wires (body region + sclera/iris/pupil), hair 2× wires (cap + 54 locks), full-body wire; `make_review_v74.py` sheets.
- Verification (`logs/verification.json`): object inventory, body boundary loops [216,72,72], 0 non-manifold; occlusion test 55 poses/eye → 0 pokes; GUI totals 59 strokes / 57 changed.
- Framing: final silhouette margins ok on the framed QA canvas for all 4 views.
