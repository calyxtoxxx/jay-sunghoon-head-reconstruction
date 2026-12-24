# V6 remaining discrepancies and gate status

**Status: engineering pipeline demonstrated and measured; artistic/likeness gate NOT passed. No human approval claimed.**

## Which reference views are actually consumed

| View | Camera calibration | V6 facial FFD optimizer | Hair stage | Fixed-camera QA |
|---|---|---|---|---|
| front | yes (43 Jay / 47 Sunghoon visible constraints) | yes (landmarks, boundary SDF, edge) | hair baseline present; v6 hair fit pending | yes |
| three-quarter | yes (44 / 44) | yes (landmarks, boundary SDF, edge) | pending | yes |
| side | yes (28 / 32) | yes (landmarks, boundary SDF, edge) | pending | yes |
| back | nominal: 6 ear constraints, yaw fixed 180/0 pitch | **no** (no facial landmarks; reserved for skull/hair) | pending | yes |

This fixes the v5 problem documented in <code>TECHNICAL_ASSESSMENT.md</code>: v5 geometry was driven only by the front crop, while TQ/side/back were QA-only. In v6 the optimizer consumes front + three-quarter + side in one shared mesh; back is calibrated and included in fixed-camera QA and is the intended main constraint for the hair/skull stage.

## Gate status

- **Gate A — head silhouette:** partially improved. Optimizer silhouette SDF falls strongly in all facial views; raw fixed-camera skin-mask contour/IoU improves strongly in three-quarter and (Sunghoon) side, but front jaw/ear and Jay side mask terms regress slightly. Not fully passed.
- **Gate B — facial landmarks/proportions:** measurably improved, not fully passed. Skin-stage MediaPipe raw error: Jay 5.45→3.76 px front, 9.59→9.16 px TQ; Sunghoon 4.53→3.66 px front, 9.68→8.92 px TQ. Multi-view optimizer weighted landmark RMS: Jay 10.95/19.01/26.59→9.20/14.15/13.70 px; Sunghoon 14.50/16.65/41.25→9.95/13.09/30.93 px. Side Sunghoon remains too high; low-confidence guide points still have large residuals.
- **Gate C — convincing eyes/lids/nose/lips/jaw:** not passed. Nose/lip/jaw/cheek are FFD-sculpted on the MPFB topology; eyeballs are separate spheres with catchlights, brows/lashes are separate ribbons. No true integrated eyelid wrap/tarsal fold, caruncle, nostril cavity or UV surface detail. 3/4 clay render shows circular eyeball bulge.
- **Gate D — recognisable untextured multi-angle head:** not passed / human review mandatory. The optimized skin is more multi-view consistent but still a smooth, generic, mannequin-like face; v6 final blends are candidates only.
- **Gate E — hair geometry matches silhouette and layering:** not passed. Final blends carry a clearly labelled WIP hair baseline built by importing the v5 hair generators read-only and rebuilding on the v6 skin. No dedicated v6 silhouette-fit hair volume/directional lock/fine-strand optimization was completed. Jay hair remains leaf-like; Sunghoon hair remains a structured helmet/chevron; hairline/crown contact on the modified v6 forehead was not re-fitted.

## Known regressions / risks to fix next

1. **Raw fixed-camera front/side skin-mask regression for Jay:** front ROI IoU 0.970→0.948 and contour 8.01→20.99 px; side IoU 0.911→0.892. Cause likely boundary-anchor refresh not covering ear/jaw/hairline-adjacent contour segments and FFD moving ears. Add ear exclusion/weighting and denser boundary sampling, or add a final front/side silhouette-only polish with camera frozen.
2. **Sunghoon profile landmark error 30.9 px** after optimizing from 41.3 px. His base profile mismatches heavily; the FFD bounds/regularization prevent reaching the reference nose/chin profile. Options: increase profile control density/bounds for midline, enforce softer base calibration, or add a profile landmark depth prior.
3. **Manual anchor guides:** ear, brow and nostril anchors are nearest-surface approximations on the MPFB base; some residuals are large (e.g. Jay TQ low-confidence jaw_gonion ~74 px, weighted 0.12; ear points ~20–34 px). Refine anchors from verified visible surface points instead of generic guides.
4. **Camera calibration confidence:** front/TQ/side orientation is constrained tightly to reference conventions; back uses only six ear points and is low-confidence. Perspective was solved but rejected in all views; reference images may still have mild unknown perspective not captured.
5. **Hair/skull:** back-of-head/occiput volume is unconstrained by facial masks because hair pixels are ignored; side profile retains a bulky skull. The intended v6 hair silhouette fit must use front/TQ/side/back masks (reference hair regions), optimize the external hair envelope first, then generate differentiated major locks, secondary layers, fine strands and irregular flyaways.
6. **Features/integration:** replace floating-looking separate eyes/lids with socket geometry conforming around eyeballs; add nostril cavities and lip tarso-vermilion borders; add skin micro-detail/UV; only then rig/shape keys/export and integrate with character bodies. Runtime integration is still deferred.

## Comparison caveat

Geometry QA metrics are model-to-2D-reference proxies. Silhouette IoU/contour are affected by hair/neck/crown masks and hair-baseline occlusion in final blends; MediaPipe auto landmarks are a proxy and unavailable on profile views. The v6 claims rest on the combination of optimizer logs (all-view landmark and SDF terms), fixed-camera raw metrics and the provided side-by-side comparison sheets, not on any single score.
