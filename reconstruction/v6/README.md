# V6 — Multi-view constrained geometry reconstruction (work in progress on branch v6-multiview-reconstruction)

This directory is isolated from v5 (no v5 files were modified). It replaces the v5 front-dominated FaceFit + hand-coded sculpt with a calibrated, multi-view FFD optimizer (SciPy) evaluated at fixed cameras.

## Status at a glance

- **Implemented and run for both characters:** camera calibration (front / three-quarter / side / back), weighted landmark + silhouette signed-distance + edge + smoothness optimization on a 6x5x7 cubic B-spline FFD cage, frozen cameras, fixed-camera raw QA, per-iteration logs, landmark reports, stage Blender files.
- **Measurable improvement against the v5 skin baseline** is documented in [reports/JAY_V6_REPORT.md](reports/JAY_V6_REPORT.md) and [reports/SUNGHOON_V6_REPORT.md](reports/SUNGHOON_V6_REPORT.md) (front + three-quarter landmark error, edge F1, three-quarter/side silhouette terms; detailed regressions also listed).
- **Not passed:** human visual review/likeness gate, integrated eyelid/lip topology, and dedicated v6 hair optimization. The final v6 blend's hair is a clearly labelled WIP baseline imported read-only from v5's hair generators and rebuilt on the v6 skin, not a finished v6 hairstyle. See [reports/REMAINING_DISCREPANCIES.md](reports/REMAINING_DISCREPANCIES.md).

## Directory map

| Path | Contents |
|---|---|
| <code>reports/TECHNICAL_ASSESSMENT.md</code> | Pre-implementation audit of v5 fitting: only the front crop actually drove v5 geometry; TQ/side/back were QA-only; landmark JSONs were not used by v5 geometry. |
| <code>camera_calibration/</code> | <code>calibrate_cameras.py</code>, <code>cameras_jay.json</code>, <code>cameras_sunghoon.json</code>, <code>diagnostics/</code>, <code>CALIBRATION_REPORT.md</code>. |
| <code>optimization/</code> | <code>v6_common.py</code> (base/anchors/cameras), <code>prepare_reference_fields.py</code>, <code>optimize_head.py</code> (FFD multi-view optimizer), <code>export_base.py</code>, <code>export_stage_blend.py</code>, <code>assemble_v6.py</code>; <code>work/</code> inputs, fields, stage meshes and previews. |
| <code>jay/</code>, <code>sunghoon/</code> | <code>head_v6.blend</code> candidate, <code>stages/</code> stage blobs, <code>optimization_log.json</code>, <code>landmark_report.json</code>, <code>head_v6_meta.json</code>, <code>qa/</code> fixed-camera sheets/metrics. |
| <code>qa/</code> | <code>render_calibrated.py</code> (fixed calibrated cameras, no per-view alignment), <code>compare_fixed.py</code> (raw metrics), <code>runs/</code> archived comparisons. |
| <code>reports/</code> | Technical assessment, per-character v6 reports, remaining discrepancies, pipeline audit JSON. |

## Reproduce (from repository root; image Python needs numpy/scipy/opencv)

    # 1) Export baked bases (Blender) and prepare reference fields (needs local FaceFit BiSeNet parser)
    blender -b --factory-startup -P reconstruction/v6/optimization/export_base.py -- jay
    python reconstruction/v6/optimization/prepare_reference_fields.py --char both

    # 2) Calibrate cameras and freeze them
    python reconstruction/v6/camera_calibration/calibrate_cameras.py --char both

    # 3) Multi-view FFD optimization (landmark+smooth -> full silhouette/edge -> re-anchored refine)
    python reconstruction/v6/optimization/optimize_head.py --char jay --phaseA-nfev 40 --phaseB-nfev 60 --phaseC-nfev 45
    python reconstruction/v6/optimization/optimize_head.py --char sunghoon --phaseA-nfev 40 --phaseB-nfev 60 --phaseC-nfev 45

    # 4) Assemble final candidate blend (v6 skin + v6 features + WIP hair baseline)
    blender -b --factory-startup -P reconstruction/v6/optimization/assemble_v6.py -- --char jay
    blender -b --factory-startup -P reconstruction/v6/optimization/assemble_v6.py -- --char sunghoon

    # 5) Fixed-camera QA (no alignment/scale during scoring)
    blender -b --factory-startup -P reconstruction/v6/qa/render_calibrated.py -- --blend reconstruction/v6/jay/jay_head_v6.blend --char jay --out reconstruction/v6/qa/runs/jay/final/renders --tag jay_v6_final --views front,threequarter,side,back --mode clay
    python reconstruction/v6/qa/compare_fixed.py --char jay --tag jay_v6_final --renders reconstruction/v6/qa/runs/jay/final/renders --out reconstruction/v6/qa/runs/jay/final --optimizer-report reconstruction/v6/jay/landmark_report.json --optimizer-log reconstruction/v6/jay/optimization_log.json

The data files in this directory are already generated; steps above are for reproduction.
