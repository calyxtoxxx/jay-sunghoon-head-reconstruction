# reconstruction/v7/jay — Jay organic blockout v1 (GUI-sculpted)

Branch `v7-jay-organic-blockout`. Milestone 03 deliverable. No v5/v6/v6.1 files were modified; no Sunghoon work; no hair, eyes, brows, nostrils or final retopology were added; no external API credits were used.

**Status: PARTIAL / visual acceptance NOT passed.** Real GUI sculpting is demonstrated and silhouette proportions moved close to the references, but the head is not yet a convincing likeness of Jay. Start with `SCULPTING_REPORT.md` §Verdict and §4 for the discrepancy analysis.

## Contents

| Path | What it is |
|---|---|
| `jay_head_blockout_v1.blend` | Final editable sculpt blockout (70,253 verts / 70,144 quads, dense high-res sculpt mesh; separate from any future retopology). Contains calibrated cameras `CAM_jay_*`, aligned reference image empties `REF_jay_*`, collection `JAY_V7_Sculpt`. |
| `checkpoints/` | GUI-saved stage checkpoints s0…s5. |
| `renders/<stage>/` | Calibrated clay renders front / threequarter / side / back, alpha silhouettes, 4-view sheet. |
| `comparisons/<stage>/` | Reference side-by-side, 50% overlays, silhouette overlays over the original references, 4-view sheets, metrics. |
| `screens/` | GUI screenshots taken during the sculpt sessions (reference overlay behind clay, brush headers, before/after). |
| `logs/` | Raw controller logs per session + `verification_summary.json`. |
| `scripts/` | Setup, helper, GUI controller, session drivers, render/compare/measure/verify tools. |
| `work/jay_v7_work.blend` | Working copy of the final blend. |
| `SCULPTING_REPORT.md` | Capability report, reference study, stage record, discrepancy report, verification numbers, limitations, next steps. |
| `OPERATION_LOG.md` | Exact GUI operations per session and what was automated vs manual. |

## Fast look

- Final 4-view clay: `renders/final/jay_v7_blockout_v1_4view.png`
- Final reference comparison: `comparisons/final/final_compare_4view.png`
- Final silhouette overlays: `comparisons/final/final_silhouette_4view.png`
- Discrepancy report: `SCULPTING_REPORT.md` §4–§5

## Boundaries

- `scripts/setup_scene.py` is automated scene preparation only (copy of the v6 stage0 base head, X-symmetrize, one Catmull-Clark level-2 subdivision, cameras/references/material). No vertex displacement is done in Python.
- All sculpt edits were made in the live Blender 5.3.1 GUI by `scripts/gui_ctl_v7.py` (Win32 input) and the `sculpt_stage*.py` drivers. `live_helper.py` only switches cameras/view zoom/asset-shelf visibility/symmetry flag and answers read-only queries.
- `render_v7.py` / `make_compare.py` / `measure_sculpt.py` / `verify_v7.py` are headless read/render tools.
