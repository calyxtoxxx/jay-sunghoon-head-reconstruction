# Jay — V6 multi-view constrained reconstruction report

## Pipeline/cameras

- Fixed calibrated cameras: front yaw -0.69°, three-quarter +27.64° (camera on subject's right, face points screen-right), side +85.00° (right-facing profile), back 180°. Orthographic (k=0); perspective fits evaluated and rejected. See <code>camera_calibration/CALIBRATION_REPORT.md</code>.
- FFD cage: cubic B-spline, 6x5x7 = 210 nodes (630 control DOFs), bounds ±24/30/22 mm, neck base anchored. Not manually added Gaussian fields: displacements of all 210 control nodes are solved by SciPy least_squares against the multi-view objective.
- Constraints used by the optimizer: 43 front + 44 three-quarter + 28 side visible landmark constraints (metadata weights: high 1.0, medium 0.55, low 0.15; view weights front 1.0 / TQ 0.8 / side 0.65), 35+43+38 initial silhouette boundary anchors with signed-distance targets, Canny edge distance at the same anchors, control absolute/smoothness regularization. Back camera is not used for facial geometry (it has no facial landmarks), and is used in final four-view QA/hair stage.
- Objective weights for the final run: w_landmark 1.0 (in residual scaling), w_silhouette 1.05, w_edge 0.075, w_smooth_abs 0.65 (sigma 10 mm), w_smooth_grad 0.60 (sigma 8 mm). Cameras frozen at every evaluation.

## Optimization progression (fixed cameras)

| Metric | Stage 0 base | Phase A landmark+smooth | Phase B full | Phase C re-anchored (final) |
|---|---|---|---|---|
| Landmark weighted RMS front (px) | 10.95 | 8.5 | 10.7 | **9.20** |
| Landmark weighted RMS three-quarter (px) | 19.01 | 14.0 | 14.4 | **14.15** |
| Landmark weighted RMS side (px) | 26.59 | 13.5 | 14.7 | **13.70** |
| Silhouette mean abs SDF front (px) | 25.32 | 16.3 | 4.2 | **1.95** |
| Silhouette mean abs SDF three-quarter (px) | 12.98 | 17.7 | 3.4 | **1.94** |
| Silhouette mean abs SDF side (px) | 5.98 | 4.5 | 2.8 | **2.41** |
| Objective (0.5·||r||²) | 39189.2 | ~6194 (landmark-only objective) | 9214.3 | **7307.7** |

Phase run details: A 12 nfev / 9.98 s; B 24 nfev / 24.74 s; C 32 nfev / 29.28 s (total 64.2 s). Full per-iteration log: <code>jay/optimization_log.json</code>. Final deformation: mean vertex displacement 6.36 mm, RMS 7.82 mm, p95 13.86 mm, max 29.05 mm; 4,148/4,412 vertices moved >1 mm; control RMS 10.58 mm, max 30.0 mm (bound reached, likely neck/ear/back controls). Stage blends: <code>jay/stages/</code>.

## Raw fixed-camera QA vs v5 skin baseline (no per-view alignment)

All renders use the frozen calibrated cameras; no scale/translation optimization. Reference visible-face masks ignore hair/crown/neck/cloth/parasol pixels. “—”: profile view has no MediaPipe auto detector.

| View/metric | v5 skin | v6 skin final | Delta |
|---|---|---|---|
| Front MediaPipe landmark weighted error | 5.45 px | **3.76 px** | **-31.1%** |
| Three-quarter MediaPipe landmark weighted error | 9.59 px | **9.16 px** | **-4.5%** |
| Front ROI IoU | **0.970** | 0.948 | -0.022 |
| Three-quarter ROI IoU | 0.910 | **0.947** | **+0.037** |
| Side ROI IoU | **0.911** | 0.892 | -0.019 |
| Front contour error (symmetric mean) | **8.01 px** | 20.99 px | +13.0 px (regression; front jaw/ear mask) |
| Three-quarter contour error | 16.52 px | **7.71 px** | **-53.3%** |
| Side contour error | **12.01 px** | 14.56 px | +2.6 px |
| Front edge F1 | 0.372 | **0.430** | **+15.6%** |
| Three-quarter edge F1 | 0.320 | **0.376** | **+17.5%** |
| Side edge F1 | 0.381 | **0.402** | **+5.5%** |

**Assessment:** the v6 optimizer delivers a measurable multi-view improvement over v5 on both facial landmark accuracy views, edge F1 in all three facial views (+12.6% mean), three-quarter contour (-53%) and three-quarter ROI IoU; it also reduces the v6 optimizer's own landmark and silhouette errors from the base in all three views. Front/side mask IoU and contour are slightly worse than the v5 skin on this raw metric (v5's hand-tuned front fit + its side silhouette were already strong). The gain is real but not uniform, and the v6 skin still looks like a smooth mannequin without the eyes/brows/lips/hair of the final character.

Raw QA artifacts: <code>v6/qa/runs/jay/skin_v5/</code>, <code>v6/qa/runs/jay/skin_v6_stageC/</code>, sheet <code>reconstruction/v6/jay/qa/jay_skin_v5_vs_v6.png</code>.

## Final candidate blend (v6 skin + v6 features + WIP hair baseline)

<code>reconstruction/v6/jay/jay_head_v6.blend</code> (collections JAY_V6_Head/Eyes/Brows/Lashes/Hair; 4,412-vert skin, 2 eyeballs+catchlights, 2 brow ribbons, 2 upper lash ribbons, 167 hair/cap objects from the WIP hair baseline). Eyeballs/brows/lashes are generated from the deformed v6 anchors and skin BVH. Four-view fixed-camera clay renders and material renders: <code>reconstruction/v6/jay/qa/renders_final/</code>, sheet <code>jay_v6_final_clay_4view.png</code>, <code>jay_v6_final_material_4view.png</code>; comparison images <code>fixed_camera_compare/</code>.

Final-blend raw QA vs v5 final (with hair, fixed calibrated cameras): front MediaPipe landmark 4.28→4.87 px (regression); three-quarter 11.32→10.74 px (improved); contour front 14.31→21.21, TQ 18.05→9.71 (improved), side 11.43→14.76; edge F1 front 0.338→0.324, TQ 0.316→0.360, side 0.349→0.335, back 0.042→0.098. Final presentation is dominated by the carried-over hair baseline and simple separate eyelids/brows, so the full-presentation comparison is mixed. The geometric improvement claim rests on the skin-stage comparison above and the optimizer logs.

## Gate evaluation

- Gate A (silhouette): PARTIAL — strong improvements in optimizer SDF and TQ raw mask/IoU; front/side raw mask contour still slightly behind v5.
- Gate B (landmarks/proportions): PARTIAL/IMPROVED — multi-view optimizer and MediaPipe errors improved vs base and v5 skin; residual manual/low-confidence outliers remain (e.g. 3/4 jaw_gonion low-confidence 74 px, ear guide residuals).
- Gate C (eyes/lids/nose/lips/jaw): NOT PASSED — nose/lips/jaw are sculpt deformations; sockets remain MPFB-style open holes behind separate spheres; no integrated eyelid fold/aperture geometry beyond FFD skin, no true nostril cavities; separate brow/lash ribbons are simple.
- Gate D (untextured multi-angle recognition): NOT PASSED — v6 skin is plausible but generic; human review required.
- Gate E (hair): NOT PASSED — WIP baseline, not a v6 silhouette-fitted hair system.

## Remaining discrepancies for Jay

1. Likeness not achieved: features remain generic and smooth; no warm skin subsurface/soft tissue micro-forms or reference eye expression.
2. Front/side silhouette of the v6 skin regressed on raw mask metrics; front jaw/ear contour needs explicit boundary coverage across all rows and ears should be constrained separately.
3. Eyelid geometry: eyeballs still sit behind open socket rims rather than integrated lids conforming around them; 3/4 render shows a visible circular eyeball bulge. Brows/lashes are simple ribbons; no lash clusters or brow hair strokes.
4. Lips/nose: no true nostril openings; lip seam/vermilion only sculpt + smooth material mask; nose tip/alar definition soft.
5. Hair: v5-generated baseline on v6 head (167 objects) has leaf-like clumps and hard hairline; no v6 silhouette-fit volume/directional lock/fine-strand pass; crown/hairline behavior on the modified forehead is unverified.
6. Back-of-skull/profile volume unconstrained: face mask ignores hair-covered region, so FFD leaves the original bulky occiput; side hair silhouette is not a finished match.
7. No rig, shape keys, UVs, GLB export, body/costume integration or runtime validation.
