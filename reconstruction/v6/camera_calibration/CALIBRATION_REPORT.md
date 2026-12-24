# V6 Camera calibration report

## Model

Each view is a separate calibrated camera with fixed target <code>T=(0,0,1.430)</code> m in MPFB head coordinates (+X subject-left, +Y back, +Z up). Projection:

    u = cx + s * Xc_x / (1 + k * Xc_z),   v = cy + s * Xc_y / (1 + k * Xc_z)
    Xc = Rroll * Rpitch * Rbase(yaw) * (P - T)

where yaw is the camera azimuth measured from the front (positive = camera moved to the subject's right; Jay's three-quarter and side face screen-right, Sunghoon's face screen-left). Both orthographic (k=0) and weak-perspective (k free, regularised) fits were solved with SciPy least-squares against the landmark-constrained 3D anchors on the baked MPFB base. **Selection rule:** keep perspective only if weighted RMS improves by >2.5% and |k|<0.22 (interior). No view met that; selected cameras are all orthographic/weak-perspective with k=0. Perspective fits were still solved, logged in <code>cameras_*.json</code> and rejected as overfitting a generic base shape. Orientation is regularised to the reference view conventions with tight bounds (front ±3.5°, TQ ±6°, side ±5°, back yaw fixed 180°). This deliberately avoids distorting camera orientation to compensate for generic base geometry.

## Calibrated parameters (selected; frozen for all optimization/QA)

| Char | View | yaw° | pitch° | roll° | scale px/m | n | RMS px | RMS % IOD |
|---|---|---|---|---|---|---|---|---|
| Jay | front | -0.69 | 1.85 | -0.47 | 2682.9 | 43 | 11.91 | 7.1% |
| Jay | threequarter | 27.64 | 4.71 | -2.17 | 2646.3 | 44 | 22.35 | 13.4% |
| Jay | side | 85.00 | -2.52 | 0.93 | 2644.2 | 28 | 22.60 | 13.6% |
| Jay | back | 180.00 | 0.00 | -0.84 | 2593.5 | 6 | 52.53 | 31.5% |
| Sunghoon | front | -0.54 | -0.98 | -0.05 | 2481.8 | 47 | 17.48 | 11.7% |
| Sunghoon | threequarter | -24.69 | -0.71 | -0.22 | 2386.5 | 44 | 21.37 | 14.3% |
| Sunghoon | side | -85.07 | 3.20 | -2.09 | 2146.8 | 32 | 39.64 | 26.5% |
| Sunghoon | back | 179.99 | 0.01 | -0.34 | 2428.9 | 6 | 40.25 | 26.9% |

**Important:** these calibration residuals compare reference landmarks with **base-mesh** anchors, not the finished v6 head. They show that the generic baked base is not a exact 3D reconstruction in any view (especially Sunghoon profile and both backs), and they are exactly why a geometry optimizer is needed. The calibration adjustments are frozen and not re-tuned during geometry evaluation.

## Per-view inputs and limitations

- **front:** 43 visible landmark constraints (26 auto FaceMesh + manual brows/jaw/chins/ears). Small yaw/pitch adjustment; well constrained.
- **threequarter:** 44 visible constraints from manual annotations. Yaw settled to +27.6° (Jay) and -24.7° (Sunghoon), confirming different camera directions; near side = subject right for Jay, subject left for Sunghoon.
- **side:** 28 (Jay) / 32 (Sunghoon) visible profile landmark constraints. Yaw regularised near ±90°, settling at 85°; the raw base anchors are too profile-mismatched for Sunghoon (39.6 px RMS), so camera yaw was not allowed to warp further to hide that.
- **back:** only 17 hair/skull/ear points exist; only ear landmarks were used (6 visible/mediated points). Yaw/pitch are fixed to 180°/0° and only scale, principal point and small roll were fitted. Back calibration is therefore a nominal camera, flagged low-confidence; the back reference is used for final four-view QA and intended hair/skull work, not facial geometry.

Files: <code>cameras_jay.json</code>, <code>cameras_sunghoon.json</code> (selected, orthographic, perspective alternatives, constraints, per-point residuals) and <code>diagnostics/*_calibration.png</code> (reference with green targets, red projections, grey residual lines).
