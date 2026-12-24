# v7.1 GUI operation log

All modeling edits listed here are **real viewport mouse/keyboard input** sent by `scripts/gui_ctl_v7.py` / `scripts/v7lib.py` to a live Blender 5.3.1 GUI. Raw logs: `logs/p*.json`, one entry per click, brush edit, stroke (with mesh checksum before/after) and screenshot. Headless Python was used only for scene/copy preparation, reference-alignment fix, rendering and read-only measurement.

## Setup (automated, no sculpting)
1. `align_refs_v71.py` — copy `jay_head_blockout_v1.blend` → `work/jay_v7_1_work.blend`; correct reference-empty display scale (portrait side reference); remove unused camera backgrounds.
2. `render_v7_1.py` + `make_compare_v7_1.py` on v1 → stage `s0_v1_final` (before state, framed QA canvas).
3. `profile_metrics.py`, `silhouette_profile.py` → baseline diagnostics; 4× grid crop of the side reference with the v1 contour (temp) → led to the profile reinterpretation in `SCULPTING_REPORT_v7_1.md` §1a.

## GUI sculpt sessions (chronological; side → three-quarter → front)

| # | Script / log | View | Strokes (changed) | Brushes | Saved checkpoint |
|---|---|---|---|---|---|
| 1 | `sculpt_p1a_profile.py` / `p1a_side_profile.json` | side | 9 (9) | Grab 7, Smooth 2 | `v71_p1a_profile_nasal_lip.blend` |
| 2 | `sculpt_p1b_profile.py` / `p1b_side_silhouette.json` | side | 9 (6) | Grab 8, Smooth 1 | `v71_p1b_profile_silhouette.blend` |
| 3 | `sculpt_p1c_profile.py` / `p1c_side_brow_nose.json` | side | 11 (10) | Grab 8, Smooth 3 | `v71_p1c_profile.blend` |
| 4 | `sculpt_p1d_profile.py` / `p1d_side_nasalbase_fill.json` | side | 4 (1) | Grab 1, Draw 2, Smooth 1 | `v71_p1d_profile.blend` |
| 5 | `sculpt_p1e_profile.py` / `p1e_side_nasalbase_forward.json` | side | 5 (5) | Grab 4, Smooth 1 | `v71_p1e_profile.blend` |
| 6 | `sculpt_p1f_profile.py` / `p1f_side_brow.json` | side | 5 (5) | Grab 3, Smooth 2 | `v71_p1f_profile.blend` |
| 7 | `sculpt_p2a_tq.py` / `p2a_tq_repair.json` | **threequarter** | 10 (10) | Smooth 7, Draw 2, Inflate 1 | `v71_p2a_tq_repair.blend` |
| 8 | `sculpt_p2b_tq.py` / `p2b_tq_shape.json` | **threequarter** | 15 (15) | Grab 4, Draw 8, Inflate 1, Smooth 2 | `v71_p2b_tq_shape.blend` |
| 9 | `sculpt_p3_cranium.py` / `p3_cranium_forehead.json` | **threequarter → side → front** | 14 (13) | Smooth 8, Grab 4, Draw 1, Inflate 1 | `v71_p3_cranium_forehead.blend` |
| 10 | `sculpt_p4_polish.py` / `p4_polish.json` | **threequarter → front** | 10 (10) | Smooth 8, Draw 2 | `v71_s5_final.blend` |

**Totals: 92 strokes (84 mesh-changed, 8 misses), 10 sessions.** By active sculpting view: side 43, three-quarter 38, front 8 (plus 3 in the TQ→side→front session). Every session: Ctrl+S save, copy to `checkpoints/`, then headless `render_v7_1.py` → `make_compare_v7_1.py` for the stage.

### Notes on individual strokes
- **Misses (8):** P1b "nose tip underside / columella fill" (started too close to the silhouette), "alar base forward", "lower lip forward"; P1c "alar base forward"; P1d Grab + 2 Draw fills (cursor placed at reference-target coordinates that lay outside the sculpt silhouette — no surface under cursor); P3 "side crown top down" (cursor above the crown). Each is recorded with `mesh_changed=False`; none is counted as a correction. P1e re-did the nasal-base / lip forward corrections with strokes started 10 px **inside the current clay silhouette**, and the TQ crown Grab (P3) replaced the missed side crown stroke.
- **P1a regression & repair:** P1a's upper-lip pull-back moved the lip behind the reference silhouette; it was corrected forward in P1b/P1c/P1e. The side-view strokes on the mouth produced puckered ridges in front/3-quarter views (visible in `screens/p1f_*.png`, `comparisons/p1f/`); **P2a (threequarter) Smooth/Draw repaired this**, verified by the `comparisons/p2a` renders.
- **Screenshots:** `screens/p1a_…`, `p1b_…`, `p1c_…`, `p1e_…`, `p1f_…`, `p2a_…`, `p2b_…`, `p3_…`, `p4_…` (before/after viewport captures with the aligned reference behind the clay and the brush header visible).
- **Final copy:** `checkpoints/v71_s5_final.blend` → `jay_head_blockout_v7_1.blend` (hash-identical to `work/jay_v7_1_work.blend`).

## Headless render/measure runs (no sculpting)
- `render_v7_1.py` + `make_compare_v7_1.py` per stage: `s0_v1_final`, `p1a`, `p1b`, `p1c`, `p1d`, `p1e`, `p1f`, `p2a`, `p2b`, `p3`, `final`.
- `make_before_after_v71.py` → `comparisons/before_after/` (v1 final vs v7.1 final, framed; reference | before | after per view, 4-view sheet, silhouette pair).
- `profile_metrics.py` (`logs/metrics_*.json`), `silhouette_profile.py` (`logs/silhouette_*.txt`), `verify_v71.py` (`logs/verification_summary.json`, `logs/verification_vs_v1.json`).

## Framing metrics (final)
front bottom margin 96 px, threequarter 64 px, side 132 px, back 29 px; mask never touches the canvas edge (`comparisons/final/framing_metrics.json`).
