# v7.3 operation log

## A. Scripted anatomical construction (headless Blender; `scripts/build_orbital_v73.py`)
Automated, deterministic geometry construction on a copy of v7.1 (`work/jay_v7_3_work.blend`), not GUI strokes:
1. Pre-sampled front-most original face depth around each orbit (used for ring depth).
2. Cut elliptical orbital windows in `JAY_Blockout` (per eye 9,012 faces removed; 24.0 × 16.6 mm ellipse around (±0.0330, Z 1.4346)).
3. Extracted the front boundary loop (158 verts), relaxed it 3×, sorted by angle.
4. Built per eye a clean radial quad grid 72 columns × 15 rows (1,008 quads): aperture margin on the eyeball shell (R_lid = R_eye + 1.1 mm), canthal floor 7 mm, upper crease + fold ridge, lower sulcus/fullness, rows blending to the orbital ring (22.0 × 14.8 mm) on the original face plane.
5. Bridged ring (72) to hole boundary (158) by angular merge → 230 collar triangles per eye; welded (no duplicate seam verts).
6. Added eyeball UV spheres (R 0.0125 at (±0.0330, −0.1175, 1.4344)), separate objects in `JAY_v73_Orbit`.
Iterations: v1 flange patch (rejected: goggle ring) → v2 radial welded patch (rejected: saw-tooth canthus) → v3 clean grid + collar; three depth-sampling bugs fixed after ray-cast diagnostics (bowl contamination, canthal depth, percentile error). Output: `logs/orbital_parameters.json`.
Checkpoint: `checkpoints/v73_s1_orbital.blend`.

## B. GUI sculpting (real viewport input via `gui_ctl_v7.py` / `v7lib.py`; raw logs `logs/s*.json`)
- **S2 brow shelf + orbit** — `sculpt_s2_brow.py` / `s2_brow_orbit.json` — FRONT 9 + THREE-QUARTER 3 = 12 strokes, 12 changed (Draw ADD 8, Smooth 4). Draw: brow ridge ×2, brow arch crest, upper orbital hood, infraorbital support, glabella, TQ brow arch ×2; Smooth brow top/lower edge, infraorbital, TQ brow blend. → `v73_s2_brow_orbit.blend`.
- **S3 cranium + forehead** — `sculpt_s3_cranium.py` / `s3_cranium_forehead.json` — SIDE 4, FRONT 8, TQ 6 = 18 strokes, 17 changed (Grab 10, Smooth 7, Draw 1). Side: crown top down, top-back down, front-top dome (miss — cursor off surface), crown smooth. Front: upper-face width Grab @Z~1.49, temple Grabs ×2, crown top down, temporal line Draw ADD, temporal blend, temple-side smooth, forehead plane blend. TQ: upper/mid cranium rounding Grabs, temple width Grab, three blends. → `v73_s3_cranium_forehead.blend`.
- **S4 nose + cheeks + temple blend** — `sculpt_s4_nose_cheeks.py` / `s4_nose_cheeks.json` — TQ 14 + FRONT 9 = 23 strokes, 23 changed (Smooth 12, Draw 10, Inflate 1). TQ: temple-cranium ridge Smooth ×4 + Draw fill + Smooth; cheek lumps Smooth ×3; hollow Draw ADD; zygomatic border Draw ADD; alar wing ADD; zygomatic Inflate; cheek-to-nose Smooth. Front: dorsum ridge ×2, lateral nasal walls, tip, columella, alar wings, nose-side Smooth, temple blends ×2. → `v73_s4_nose_cheeks.blend`.
- **S5 jaw + chin + lips** — `sculpt_s5_jaw_lips.py` / `s5_jaw_chin_lips.json` — FRONT 9, SIDE 4, TQ 9 = 22 strokes, 22 changed (Draw 14 incl. 1 SUBTRACT, Smooth 8). Front: upper lip w/ cupid's bow, lower lip, mouth corner, chin pad, mandible border, nasolabial/buccal ADD; 3 Smooth. Side: mentolabial ADD, chin pad support ADD; mentolabial blend, jaw/cheek blend. TQ: mandible border, gonial angle, upper/lower lip, chin pad ADD; jowl SUBTRACT; jawline, lip-line, jowl Smooth. → `v73_s5_jaw_chin_lips.blend`.
- **S6 final polish** — `sculpt_s6_polish.py` / `s6_polish.json` — TQ 7, FRONT 3, SIDE 2 = 12 strokes, 12 changed (Smooth 11, Draw 1). TQ: groove Smooth ×4, Draw fill, blends ×2. Front: crown-top bumps, temple side, upper temple. Side: crown dome, forehead-crown. → `v73_s6_final.blend` = `jay_head_blockout_v7_3.blend`.

**Total GUI strokes 87, changed 86 (1 miss in S3).** Views: front 38, three-quarter 39, side 10.

## C. Headless verification / render steps
- `render_v7_3.py` (calibrated Workbench clay in MATERIAL colour mode: body clay 0.72/0.69/0.66, eye clay 0.47/0.47/0.50) for s1…s5, final (1× native + framed + alpha) and final_hi (3×).
- `make_compare_v7_1.py` (copy) per stage → `comparisons/<stage>/`.
- `render_topology_v73.py` → wireframe renders of the orbital region (3×) and full head (1×) → `renders/topology/`.
- `make_review_v73.py` → `review/` sheets.
- Independent verification (headless): `logs/verification.json` — body/eyeball counts, quad/tri counts, boundary loops, displacement vs v7.1.
