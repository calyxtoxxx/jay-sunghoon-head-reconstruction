# V7 Jay organic blockout — GUI operation log

All modeling edits listed here were produced by **real viewport mouse/keyboard input** sent by `scripts/gui_ctl_v7.py` to the live Blender 5.3.1 GUI (`work/jay_v7_work.blend`). Raw controller logs (every click, drag, brush edit, stroke checksum and screenshot) are in `logs/stage*.json`. Headless Python was used only for scene preparation, saving/copying checkpoints, rendering and read-only measurement.

## Environment

- Windows console session 1920×1080, RTX 5060 Ti, Blender 5.3.1, window 1280×900 at (40,40) → screenshot crop 1296×939.
- GUI session launched by `v7lib.launch`: `blender --factory-startup --window-geometry 40 40 1280 900 --python live_helper.py work/jay_v7_work.blend`.
- Reference overlay = aligned image empty shown behind the clay in the active calibrated camera view (viewport zoom 25, camera frame detected from the reference's neutral gray background; see report §3).
- Mode switch: click mode dropdown at window-local (90,70) → Sculpt Mode at (140,128); verified through helper `mode == SCULPT`.
- Brush hotkeys in Sculpt Mode: G = Grab, C = Clay Strips, V = Draw, S = Smooth, I = Inflate/Deflate. X symmetry: header X button (click-scan; flips `mesh.use_mirror_x`; verified True for every stroke). Size/Strength: double-click header numeric fields (x≈205 / x≈332, y=95), Ctrl+A, type, Enter. Draw/Inflate direction: header '+' (x=477) / '−' (x=495). Every stroke is checked with a read-only mesh checksum before/after through the helper.

## Sessions (chronological)

1. **Stage 1 — volume & silhouette (front view)** — `logs/stage1_volume.json`, 9 strokes, all `mesh_changed=True`.
   - Grab, Size 150 / Strength 0.70, X symmetry ON: cheek side upper/mid/lower inward, jaw mid/lower inward, chin side narrowing, upper cheek/temple width. Grab Size 110 / Strength 0.75: chin tip pulled down twice.
   - Saved with Ctrl+S → `checkpoints/v7_s1_volume_grab.blend`; screenshots `s1_00_front_before_grab.png`, `s1_01_front_after_grab.png`, `s1_02_side_after_front_grab.png`.
   - Discarded pre-fix run: the first attempt (before the absolute-origin fix) and its snapshot were reverted; `setup_scene.py` was re-run to rebuild the base.
2. **Discarded side experiments.** `stage2` (first side Grab pass, 7 strokes), `stage2b` and `stage2c` (14 strokes each) were run before the sculpt-mode reference-frame mapping was corrected; their strokes landed 30–40 px inside the surface. The work blend was restored from `v7_s1_volume_grab.blend`, the snapshots/screens/logs removed. Not part of the deliverable.
3. **Stage 2d — profile correction (side view, reset from s1)** — `logs/stage2d_profile.json`, 8 strokes, all changed.
   - Grab: Size 70/0.70 nose tip forward; Size 150/0.55 broad muzzle-lips pull-back; Size 100/0.55 chin front back; Size 150/0.50 broad brow/glabella reduction; Size 140/0.55 upper forehead forward.
   - Smooth (S): Size 115/0.45 along forehead–brow, nasal base–lip, lip–chin transitions.
   - Ctrl+S → `v7_s2_profile_smooth.blend`; screenshots `s2d_00_side_before.png`, `s2d_01_side_after_grabs.png`, `s2d_02_side_after_smooth.png`.
   - Renders/comparison: `renders/s2_profile`, `comparisons/s2_profile` (loop-1 comparison material).
4. **Stage 3a — facial planes (front view)** — `logs/stage3a_planes_front.json`, 22 strokes, all changed.
   - Grab Size 58/0.62 ×6: upper/lower orbital rims moved down/up at centre/inner/outer to narrow the oversized sockets. Size 42/0.66 alae inward; Size 34/0.60 alar base inward; Size 80/0.55 chin tip shorter; Size 70/0.50 chin side widen.
   - Clay Strips ADD: Size 46/0.50 brow ridge ×2; Size 34/0.38 upper lid arc and lower orbital rim; Size 48/0.46 zygomatic arch + cheekbone body; Size 26/0.36 lateral nasal wall ×2.
   - Draw: ADD Size 24/0.30 bridge, Size 28/0.34 tip; SUBTRACT (header '−') Size 62/0.30 buccal hollow ×2.
   - Ctrl+S → `v7_s3a_planes_front.blend`; screenshots `s3a_00…s3a_04`.
5. **Stage 3b — soften ridges / soft volumes (front view)** — `logs/stage3b_soften.json`, 12 strokes, all changed.
   - Smooth Size 105/0.62 ×8 over nasal-wall ridge, crow-feet/outer orbital lines, zygomatic strip line and three cheek-fold lines.
   - Inflate ADD Size 74/0.30 cheekbone body; Size 52/0.26 brow ridge.
   - Draw ADD Size 32/0.34 upper lip; Size 30/0.34 lower lip.
   - Ctrl+S → `v7_s3b_soft_planes.blend`; screenshots `s3b_00…s3b_03`. (First attempt aborted on a direction-verification bug for Inflate "INFLATE" vs "ADD"; fixed in `v7lib.set_direction`, re-run succeeded.)
6. **Stage 4a — correction loop 1 (front view)** — `logs/stage4a_correct.json`, 15 strokes, all changed.
   - Grab: Size 38/0.78 alar pinch ×2; Size 46/0.62 outer eye corner lift + outer lower lid tighten; Size 72/0.58 chin side widen; Size 92→? (72/0.58, then tip) chin tip shorten.
   - Draw ADD: Size 30/0.42 bridge ridge ×2; Size 26/0.42 tip; Size 32/0.42 upper lip; Size 30→32/0.42 lower lip; Size 44/0.34 mandible border.
   - Draw SUBTRACT Size 66/0.42 buccal hollow ×2; Inflate ADD Size 48/0.30 brow ridge.
   - Ctrl+S → `v7_s4a_corrected_front.blend`; screenshots `s4a_00…s4a_02`.
7. **Stage 4b — polish / final (front view)** — `logs/stage4b_polish.json`, 10 strokes, all changed.
   - Smooth Size 88/0.60: jawline Draw crease ×2, outer eye corner notch, outer lower corner, hollow edges ×2, chin bottom round, brow top; Smooth Size 70/0.50 nasal wall–cheek blend; Grab Size 92/0.50 chin trim.
   - Ctrl+S → `v7_s5_final.blend`; copied to `jay_head_blockout_v1.blend`. Screenshots `s4b_00_front_before.png`, `s4b_01_front_after_smooth.png`, `s4b_02_front_final.png`.

**Total: 76 strokes in 6 kept sessions, 76 `mesh_changed=True`.**

## Headless steps interleaved (no sculpting)

- `setup_scene.py` runs (base creation, once for final base, once to reset and once to rebuild for the s0 checkpoint).
- `render_v7.py` + `make_compare.py` for every stage (`s0_base`, `s1_volume`, `s2_profile`, `s3a_planes`, `s3b_soft`, `s4a_corrected`, `final`).
- `measure_sculpt.py` / `side_table.py` (temp) / `verify_v7.py` → `logs/verification_summary.json`.

## Stage render/compare outputs

Each stage folder in `renders/<stage>/` holds `jay_v7_<stage>_{front,threequarter,side,back}.png`, matching `*_alpha.png` and `jay_v7_<stage>_4view.png`. Each `comparisons/<stage>/` holds `{view}_side_by_side.png`, `{view}_overlay50.png`, `{view}_silhouette_overlay.png`, `<stage>_compare_4view.png`, `<stage>_silhouette_4view.png` and `metrics.json`.
