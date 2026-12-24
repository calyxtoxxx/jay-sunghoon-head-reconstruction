# reconstruction/v7/jay/v7_1 — Jay organic blockout v7.1 (refinement of v1)

Branch `v7-jay-organic-blockout`. Milestone 03.1 deliverable. Continues `jay_head_blockout_v1.blend` (untouched) through real Blender GUI sculpting; no hair, eyes/lashes, decorative details, procedural geometry, Gaussian displacement or Sunghoon work; no external credits used; previous checkpoints preserved.

**Status: improvement verified; visual acceptance remains PENDING.** The profile now tracks the reference silhouette closely, three-quarter / upper-face forms are improved through actual three-quarter sculpting, the QA framing is fixed — but the head is still a hairless, lidless blockout and not yet a convincing Jay likeness. See `SCULPTING_REPORT_v7_1.md`.

## Read first
1. `SCULPTING_REPORT_v7_1.md` — verdict, profile reinterpretation, TQ sculpting, cranium/forehead, correction loop, before/after numbers, remaining discrepancies.
2. `FRAMING_QA_REPORT.md` — why silhouettes touched the bottom edge, the padded-canvas fix, the portrait reference-empty scale bug.
3. `OPERATION_LOG_v7_1.md` — every GUI session/stroke, misses, regression & repair.

## Key files
| Path | Contents |
|---|---|
| `jay_head_blockout_v7_1.blend` | final editable project (same as `checkpoints/v71_s5_final.blend`; density unchanged 70,253 verts / 70,144 quads) |
| `checkpoints/` | p1a, p1b, p1c, p1d, p1e, p1f (profile), p2a, p2b (three-quarter), p3 (cranium/forehead), s5 final |
| `renders/<stage>/` | native + framed calibrated clay/alpha renders, framing json (`s0_v1_final`, `p1a`…`p4`→`p3`, `final`) |
| `comparisons/<stage>/` | framed side-by-side, 50% overlay, silhouette overlay, 4-view sheets, `framing_metrics.json` |
| `comparisons/before_after/` | v1 BEFORE vs v7.1 AFTER sheets (per view, 4-view, silhouette pair) |
| `screens/` | live GUI screenshots per session (reference overlay behind clay, brush headers) |
| `logs/` | raw controller logs, metric JSONs, silhouette tables, verification summaries |
| `scripts/` | alignment fix, render/compare/before-after builders, metrics, verification, and the ten GUI session drivers |

## Fast look
- `comparisons/before_after/before_after_4view.png` (v1 → v7.1, framed) and `before_after_silhouette_pair.png`
- `comparisons/final/final_compare_4view_framed.png`, `final_silhouette_4view_framed.png`, `side_silhouette_framed.png`
- `renders/final/jay_v71_final_{front,threequarter,side,back}.png`

## Boundaries
- Automated (no sculpt edits): `align_refs_v71.py` (working-copy preparation + reference-empty scale fix), `render_v7_1.py`, `make_compare_v7_1.py`, `make_before_after_v71.py`, `profile_metrics.py`, `silhouette_profile.py`, `verify_v71.py`.
- Real GUI sculpting: `sculpt_p1a_profile.py` … `sculpt_p4_polish.py` via `gui_ctl_v7.py` + `v7lib.py` + `live_helper.py` (helper only switches cameras/zoom/asset shelf/symmetry flag and answers read-only queries).
