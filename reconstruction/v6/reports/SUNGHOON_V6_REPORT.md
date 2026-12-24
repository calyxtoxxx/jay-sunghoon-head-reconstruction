# Sunghoon — V6 multi-view constrained reconstruction report

## Pipeline/cameras

Applied only after the Jay multi-view system produced a demonstrated improvement over v5 on the v5 skin baseline (see JAY_V6_REPORT.md). Sunghoon uses its own calibrated cameras, its own constraints, its own base, and its own FFD solution; nothing was copied or scaled from Jay.

- Fixed cameras: front yaw -0.54°, three-quarter -24.69° (camera on subject's left, face points screen-left), side -85.07° (left-facing profile), back 179.99°. Orthographic k=0; perspective fits evaluated and rejected.
- Objects and cage identical in architecture to Jay but solved independently: 6x5x7 cubic B-spline FFD (210 controls / 630 DOF), bounds ±24/30/22 mm.
- Constraints: 47 front + 44 three-quarter + 32 side visible landmark constraints; initial silhouette boundary anchors 48/47/52 after re-anchoring; same signed-distance, edge, and smoothness terms. Back camera not used for facial geometry; used in final QA/hair stage.
- Weights: w_silhouette 1.05, w_edge 0.075, w_smooth_abs 0.65 (sigma 10 mm), w_smooth_grad 0.60 (sigma 8 mm), landmark residual weights as in v6_common.

## Optimization progression (fixed cameras)

| Metric | Stage 0 base | Phase A landmark+smooth | Phase B full | Phase C re-anchored (final) |
|---|---|---|---|---|
| Landmark weighted RMS front (px) | 14.50 | 9.3 | 10.0 | **9.95** |
| Landmark weighted RMS three-quarter (px) | 16.65 | 13.1 | 13.3 | **13.09** |
| Landmark weighted RMS side (px) | 41.25 | 29.6 | 30.4 | **30.93** |
| Silhouette mean abs SDF front (px) | 3.52 | 6.2 | 3.0 | **3.45** |
| Silhouette mean abs SDF three-quarter (px) | 6.63 | 6.2 | 2.9 | **4.09** |
| Silhouette mean abs SDF side (px) | 7.52 | 10.4 | 4.4 | **3.49** |
| Objective (0.5·||r||²) | 23515.1 | 11080.0 (landmark-only) | 13706.2 | **14112.5** (new boundary set) |

Phase run details: A 12 nfev / 11.09 s; B 35 nfev / 32.97 s; C 34 nfev / 33.56 s (total 77.9 s). Full per-iteration log: <code>sunghoon/optimization_log.json</code>. Final deformation: mean vertex displacement 6.90 mm, RMS 8.72 mm, p95 18.90 mm, max 29.15 mm; 4,193/4,412 vertices moved >1 mm; control RMS 12.12 mm, max 30.0 mm (bound). Side residuals remain the largest (30.9 px weighted RMS) because the baked base profile is strongly mismatched to the reference (Sunghoon profile base calibration RMS 39.6 px) and the FFD bounds/regularisation limit how far the profile can move; this is reported, not hidden by adjusting camera yaw further.

## Raw fixed-camera QA vs v5 skin baseline (no alignment)

| View/metric | v5 skin | v6 skin final | Delta |
|---|---|---|---|
| Front MediaPipe landmark weighted error | 4.53 px | **3.66 px** | **-19.2%** |
| Three-quarter MediaPipe landmark weighted error | 9.68 px | **8.92 px** | **-7.9%** |
| Front ROI IoU | **0.945** | 0.938 | -0.007 |
| Three-quarter ROI IoU | 0.941 | **0.968** | **+0.027** |
| Side ROI IoU | 0.901 | **0.928** | **+0.027** |
| Front contour error | **7.12 px** | 11.93 px | +4.8 px (regression) |
| Three-quarter contour error | 12.09 px | **5.74 px** | **-52.5%** |
| Side contour error | 15.53 px | **10.67 px** | **-31.3%** |
| Front edge F1 | 0.447 | **0.470** | **+5.1%** |
| Three-quarter edge F1 | 0.339 | **0.367** | **+8.3%** |
| Side edge F1 | 0.308 | **0.349** | **+13.3%** |

**Assessment:** Sunghoon shows a clearer, broader improvement than Jay: landmark error improves in front and three-quarter, all three edge F1 scores improve (mean .365→.395, +8.3%), mean ROI IoU over the three facial views rises .929→.945, mean contour error falls 11.58→9.45 px (-18.4%), with three-quarter and side silhouette IoU/contour improving strongly; only front IoU/contour are slightly worse. Optimizer-internal landmark and silhouette SDF errors improve from base in all three views.

Artifacts: <code>v6/qa/runs/sunghoon/skin_v5/</code>, <code>.../skin_v6_stageC/</code>, sheet <code>reconstruction/v6/sunghoon/qa/sunghoon_skin_v5_vs_v6.png</code>.

## Final candidate blend

<code>reconstruction/v6/sunghoon/sunghoon_head_v6.blend</code> — v6 optimized skin, 2 eyeballs + catchlights, 2 brow ribbons, 2 upper lash ribbons, and a separate optional crown collection (59 objects); hair is a WIP baseline imported read-only from the v5 hair generator and rebuilt on the v6 skin (137 objects). Four-view fixed-camera clay and material renders: <code>reconstruction/v6/sunghoon/qa/renders_final/</code>; sheets <code>sunghoon_v6_final_clay_4view.png</code> and <code>sunghoon_v6_final_material_4view.png</code>.

Final-blend raw QA vs v5 final: front MediaPipe landmark 4.61→4.48 px (improved), three-quarter 9.67→9.68 (flat); contour front 7.53→10.09 (worse), TQ 15.28→11.30 (better), side 15.54→10.30 (better); edge F1 front .370→.401, TQ .343→.303 (worse), side .336→.362, back .310→.180 (worse). Final presentation is limited by the old hair baseline and simple separate features; the geometric improvement claim rests on the skin-stage fixed-camera results.

## Gate evaluation

- Gate A (silhouette): PARTIAL/IMPROVED — clear improvements in TQ/side; front mask slightly worse; optimizer SDF near 2-4 px on anchors.
- Gate B (landmarks/proportions): PARTIAL/IMPROVED — front/TQ errors reduced; side still large (30.9 px weighted RMS vs base 41.3); low-confidence 3/4 jaw/ear guide residuals remain.
- Gate C (features): NOT PASSED — same limitation as Jay; sockets/eyelids/brows are not integrated; crown arches simplified.
- Gate D (untextured recognition): NOT PASSED — no human approval; face remains a generic smooth mannequin with soft fuller cheeks; eyes read slightly staring.
- Gate E (hair): NOT PASSED — WIP v5-derived baseline, not a v6 silhouette-fitted quiff/hair build.

## Remaining discrepancies for Sunghoon

1. Likeness not achieved; little individual facial character beyond broader/longer face + fuller lips; reference's soft cheek apple, jaw transition and specific eye shape only approximated.
2. Side profile remains worst view (FFD cannot fully move nose tip/chin/nasolabial profile within bounds; base nose/occiput mismatches persist).
3. Eyelids/eyeballs: circles visible in 3/4 clay; no integrated eyelid fold around spheres; lashes/brows simple.
4. Hair: still the v5-style helmet/chevron silhouette on the v6 head, not a new asymmetric swept-up quiff; hair fit stage absent.
5. Crown: simplified petal arches/pearls, not reference filigree; sits in separate optional collection.
6. No rig, shape keys, UVs, GLB export or runtime integration.
