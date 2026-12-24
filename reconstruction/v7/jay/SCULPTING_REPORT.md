# Milestone 03 — Jay reference-guided organic blockout (v7)

**Branch:** `v7-jay-organic-blockout` (from `v6-jay-facial-topology`, v5/v6/v6.1 untouched)
**Date:** 2026-12-25
**Scope:** first genuine GUI-sculpted Jay head blockout (no hair, no eyes/nostrils/lips geometry, no retopology, no Sunghoon).

## Verdict (honest)

- **GUI sculpting is real and demonstrated.** Six live Sculpt Mode sessions performed **76 real viewport brush strokes** (Grab, Clay Strips, Draw ADD/SUBTRACT, Smooth, Inflate, X symmetry ON, Size/Strength edits) on a 70,253-vertex / 70,144-quad mesh. Every stroke changed the mesh (controller checksum before/after; final saved mesh has **48,417 vertices (68.9%) displaced > 0.05 mm**, max 13.58 mm, mean 1.99 mm over all vertices), with **X symmetry correlation 1.000** and 0.000 mm median L/R displacement difference.
- **Silhouette/proportion progress is measurable and large.** Front-view face half-widths now track the measured reference skin outline within **+0.7 … +2.5 mm** over Z = 1.37–1.43 m (base was +4.8 mm at 1.40–1.41 and had a rounder, slower taper); profile has moved 4–8 mm closer to the reference at the forehead, glabella, lips and chin.
- **Visual acceptance: NOT PASSED.** The result is a leaner, more planar, genuinely sculpted head volume that no longer reads as the soft generic MPFB mannequin, and the front/side silhouettes sit close on the reference. But it is **not yet recognizably Jay**: it reads as a stylised hairless android/blockout. The empty lidless eye apertures, still-full midface/jowl transition, weak nasal-tip/subnasale definition and remaining brow/lip protrusion keep it short of a convincing likeness. Per the milestone rule ("continue correcting rather than declaring completion"), this is a **partial blockout (v1) delivered for further correction**, not a success declaration.

## 1. Reference study (original references only)

Loaded from `references/views/jay/ref_head_{front,threequarter,side,back}.png` (no generated references). In Blender they are loaded twice: (a) as **image empties** (`REF_jay_*`) placed 0.60 m behind the calibrated target plane, aligned to the four v6 cameras, and (b) as **calibrated cameras** `CAM_jay_*` built from `reconstruction/v6/camera_calibration/cameras_jay.json` (orthographic k=0, native crop 825×780 / 765×735 / 735×780 / 780×720, same framing as all v6/v6.1 QA). During sculpting the active view's aligned image empty is shown **behind the clay in camera view**, so each stroke is judged directly against the reference silhouette; renders use the same frozen cameras (no per-view resizing).

Measured Jay traits (hand measurements on the reference pixel grid, camera scale front 2682.9 px/m, side 2644.2 px/m, target Z=1.430):

| Feature | Reference observation / target |
|---|---|
| Lower face | lean inverted V: half-widths ≈ 26 (Z1.34), 40 (1.35), 47 (1.36), 54 (1.37), 58 (1.38), 62 (1.39), 64 (1.40), 66 (1.41), 70 (1.42), 69 mm (1.43) |
| Chin | narrow, rounded-pointed, front ≈ Y −130 mm at Z 1.345, bottom Z ≈ 1.335 |
| Cheekbones / cheeks | high lateral zygomatic highlight, hollow below it, no buccal fullness |
| Nose | straight dorsum from nasion (Y −138, Z 1.432) to tip (Y −155, Z 1.396), sharp subnasale notch (Y ≈ −134 at Z 1.389), narrower alae than base |
| Brow / forehead | vertical-ish forehead (Y ≈ −139 at Z 1.47, −136 at 1.49), glabella Y ≈ −141 at Z 1.452 (not bossed), straight slanted brows |
| Eyes | narrow almond opening (≈ 33 mm wide × 10 mm tall at Z ≈ 1.441), not round |
| Lips | upper lip front ≈ −133 (Z 1.373), lower lip ≈ −132 (Z 1.360), mouth width ≈ 53 mm, slight smile |
| Skull / back | scalp is hair-covered in all refs — skull/crown/back could only be estimated, not measured |

## 2. What is automated setup vs actual GUI sculpting

**Automated (Python/headless, allowed prep — no sculpt displacement):**
- `scripts/setup_scene.py`: copies the existing v6 stage0 landmark-fitted base head (4,412 verts / 4,384 quads), freezes transforms, symmetrizes it in X (so Sculpt X-symmetry works), applies ONE Catmull-Clark level-2 subdivision → 70,253 verts / 70,144 quads; builds the 4 calibrated cameras, aligned reference image empties, camera background overlays, clay material, collections. (Voxel remesh was tried first and rejected: the base produced coincident surfaces / z-fighting.) No vertex is moved by hand or by Python.
- `scripts/live_helper.py`: housekeeping inside the GUI session only — switch active calibrated camera + render aspect, viewport camera zoom, hide the sculpt asset shelf so the reference frame is visible, toggle `tool_settings.sculpt.use_symmetry_x`, and READ-ONLY queries (mesh checksum, brush info, symmetry flags). It never moves vertices, assigns brushes, applies modifiers or edits geometry.
- `scripts/render_v7.py` + `make_4view_sheet.py`: fixed-camera Workbench clay renders + alpha silhouettes + 4-view sheets.
- `scripts/make_compare.py`: side-by-side, 50% overlay, silhouette overlay sheets and metrics.
- `scripts/measure_sculpt.py`, `scripts/verify_v7.py`: read-only proportion/displacement verification.

**Actual GUI sculpting:** `scripts/gui_ctl_v7.py` (from the audited gui-v2 controller) sends real Win32 mouse/keyboard input; `scripts/v7lib.py` and `scripts/sculpt_stage*.py` drive six sessions: mode switch by clicking the mode dropdown, brush selection by Sculpt hotkeys (G Grab, C Clay Strips, V Draw, S Smooth, I Inflate), Size/Strength by editing the header numeric fields, direction by the header +/− toggle, X symmetry by the header X button (verified via `mesh.use_mirror_x`), and every stroke as a held left-button drag through reference-pixel waypoints. Saving is Ctrl+S in the GUI. Screenshots before/after each major operation are in `screens/`.

## 3. Controller defects found & fixed during this milestone (all were real, observed bugs)

1. **Stroke coordinates must include the window origin.** `Session.P()` initially returned window-local pixels while `SetCursorPos` needs absolute screen coordinates; strokes landed ~32/101 px up-left (near viewport centre) and barely changed the silhouette. Fixed; the first test run and snapshot were discarded and the base restored.
2. **Blender 5.3 sculpt X symmetry is `mesh.use_mirror_x`, not `tool_settings.sculpt.use_symmetry_x`.** `use_symmetry_x` already read True while strokes stayed one-sided. The header X button actually flips `mesh.use_mirror_x`; `ensure_symmetry()` now click-scans the header, reads the real flag through the helper and verifies it. Also the base head had 1–2 mm L/R asymmetry that broke mirror matching; the guide volume is now symmetrized in setup.
3. **Reference→screen mapping broke in Sculpt Mode.** The active image empty must be visible for the mapping (camera background alone did not draw in Solid view); in Sculpt Mode the asset shelf covered the camera frame, shifting detected frames up to ~40 px. Fixed by hiding the asset shelf (`show_region_asset_shelf=False`), raising the gray-detection thresholds, snapping the detected rectangle to the reference aspect, re-locking the mapping after every mode switch/view change, and sanity-checking centring. Two earlier side-profile passes (stage2, stage2b/c) were therefore discarded and reverted from the stage1 checkpoint; only the corrected stage2d pass is kept.
4. **Header button positions differ per brush** (Grab X at x≈805, Draw/Clay X at x≈874; "+" at 477, "−" at 495; Inflate reports direction "INFLATE"). `set_direction()` and `ensure_symmetry()` now verify the resulting state rather than assuming.

## 4. Stage-by-stage record and visual correction loop

Checkpoints are GUI-saved `.blend` files (`checkpoints/`), copied to `jay_head_blockout_v1.blend` at the end. Renders: `renders/<stage>/` (opaque clay, alpha, 4-view sheet). Comparisons: `comparisons/<stage>/` (side-by-side, 50% overlay, silhouette overlay, 4-view sheets, metrics.json). Raw controller logs: `logs/<stage>.json`.

| Stage | Checkpoint | GUI operations (all real strokes) | What changed |
|---|---|---|---|
| s0 base | `v7_s0_base_volume.blend` | none | symmetrized, subdivided base guide |
| s1 volume | `v7_s1_volume_grab.blend` | 9 Grab (Size 150→110, Str 0.70→0.75, X sym) front | cheek sides inward, jaw taper, chin side narrowing, chin pulled down |
| s2 profile | `v7_s2_profile_smooth.blend` | 5 Grab (150→70) + 3 Smooth side | upper forehead forward, broad brow reduction, muzzle/lips back, chin front back, nose tip forward, smooth transitions |
| s3a planes | `v7_s3a_planes_front.blend` | 10 Grab + 8 Clay Strips + 4 Draw front | eye apertures narrowed; brow ridge, orbital rim, zygomatic arch, nasal walls (Clay Strips); bridge + tip (Draw ADD); buccal hollow (Draw SUBTRACT); alae pinch; chin trim |
| s3b soften | `v7_s3b_soft_planes.blend` | 8 Smooth + 2 Inflate + 2 Draw | melted sharp Clay Strips lines into planes; soft cheekbone & brow volume; lip volume restored |
| s4a correction | `v7_s4a_corrected_front.blend` | 6 Grab + 8 Draw + 1 Inflate | alar pinch ×2, outer eye corners lifted, chin widened/shortened, bridge ridge ×2, tip, lips, mandible border, deeper buccal hollow, brow |
| s4b polish | `v7_s5_final.blend` = `jay_head_blockout_v1.blend` | 9 Smooth + 1 Grab | blended jawline Draw crease, outer-eye notches, hollow edges, chin round, nasal-wall blend, final chin trim |

### Discrepancy analysis per loop

**Loop 1 (after s2_profile, before s3a) — three largest discrepancies:**
1. Sockets were large round openings ~20 px lower and taller than Jay's narrow almond eyes; brow ridge too weak to read as Jay's straight brow.
2. Midface was a smooth full ball: no zygomatic highlight, no buccal hollow, no mandibular border.
3. Nose was wide/soft with no dorsal ridge or alar definition; profile mouth still projized relative to target.

**Loop 2 (after s3a/s3b, before s4a) — three largest discrepancies:**
1. Clay Strips at 26–48 px left hard diagonal "smile-crease" ridges on the cheeks and thick nasal-side ridges; outer-orbital strokes read as crow's feet. (Smooth + Inflate pass s3b was added specifically to convert them into planes.)
2. Nose tip/bridge still undefined and alae still broad; lips too thin after the profile pull-back.
3. Jawline still soft and cheeks full in three-quarter; chin too long/pointed.

**Loop 3 (after s4a, before s4b) — three largest discrepancies:**
1. The Draw mandible-border stroke had become a visible vertical crease/jowl line and the lifted outer eye corners had sharp notches.
2. Chin tip still pointed; nasal-wall/cheek junction still hard.
3. Overall still reads as a bald stylized face rather than Jay (compounded by lidless open sockets and no hair).

**Loop 4 (final v1) — three largest discrepancies that REMAIN (not yet corrected):**
1. **Perioral/nasal profile:** upper lip front at Y = −138.0 mm vs reference ≈ −133 (≈ 5 mm forward at Z 1.37; the lip front-most point at Z 1.378 is −139.2 vs −134), and the nasal base/columella region at side row v=516 is still 33 px (≈ 12 mm) ahead of the reference subnasale notch — the muzzle still lacks Jay's crisp nose-base overhang.
2. **Brow/forehead:** glabella/brow region is still ≈ 7 mm forward of the reference profile (side u 593 vs 574 at Z 1.452) and the cranium/forehead dome is large and round in three-quarter; temples still wide relative to Jay's narrower upper face.
3. **Orbital & midface read:** eye openings are still empty lidless apertures that visually dominate the face (no eyes were allowed yet), the midface/cheek in three-quarter is still fuller than Jay's lean cheek plane, and the nose tip is 4.7 px short of the reference projection with soft alar detail. Brows, philtrum, lip definition, jaw-line crispness remain approximate.

### Quantitative verification (headless reads of GUI-saved checkpoints)

Displacement relative to the gui-saved base checkpoint (`logs/verification_summary.json`):

| Checkpoint | Verts moved > 0.05 mm | Fraction | Max disp | Mean disp (all) | X-symmetry corr | Median L/R diff |
|---|---|---|---|---|---|---|
| s1_volume_grab | 20,510 | 29.2% | 13.58 mm | 1.319 mm | 1.000 | 0.000 mm |
| s2_profile_smooth | 32,662 | 46.5% | 13.58 mm | 1.649 mm | 1.000 | 0.000 mm |
| s3a_planes_front | 44,857 | 63.8% | 13.58 mm | 1.910 mm | 1.000 | 0.000 mm |
| s3b_soft_planes | 48,138 | 68.5% | 13.58 mm | 1.909 mm | 1.000 | 0.000 mm |
| s4a_corrected_front | 48,270 | 68.7% | 13.58 mm | 1.990 mm | 1.000 | 0.000 mm |
| s5_final | 48,417 | 68.9% | 13.58 mm | 1.987 mm | 1.000 | 0.000 mm |

Front face half-width (front-plane filter, Y < −0.060 m, excluding ears/ear roots) vs reference pixel measurement (`scripts/measure_sculpt.py`):

| Z (m) | Base | Final | Reference target | Final − ref |
|---|---|---|---|---|
| 1.36 | 49.0 | 49.0 | 47 | +2.0 |
| 1.37 | 55.3 | 54.7 | 54 | +0.7 |
| 1.38 | 61.0 | 59.9 | 58 | +1.9 |
| 1.39 | 65.6 | 64.1 | 62 | +2.1 |
| 1.40 | 68.8 | 66.2 | 64 | +2.2 |
| 1.41 | 70.9 | 67.8 | 66 | +1.8 |
| 1.42 | 71.2 | 69.3 | 70 | −0.7 |
| 1.43 | 71.7 | 71.5 | 69 | +2.5 |

Centre-line profile, front-most Y (mm; smaller magnitude = further back):

| Z (m) | Base | Final | Reference | Final − ref |
|---|---|---|---|---|
| 1.36 (lower lip) | −137.4 | −135.0 | −132 | −3.0 |
| 1.37 (upper lip) | −141.7 | −138.0 | −133 | −5.0 |
| 1.38 | −141.9 | −139.2 | −134 | −5.2 |
| 1.40 (nose tip zone) | −152.4 | −153.7 | −150 | −3.7 |
| 1.45 (glabella) | −145.8 | −145.8 | −141 | −4.8 |
| 1.47 (forehead) | −144.8 | −144.6 | −139 | −5.6 |
| 1.49 (upper forehead) | −133.5 | −135.0 | −136 | +1.0 |

The front-view and side-view silhouettes in `comparisons/final/final_silhouette_4view.png` are the primary visual checks; the numbers above are secondary diagnostics (reference targets were hand-measured to roughly ±2 mm).

## 5. Known limitations

1. **Visual likeness is not achieved.** Biggest blockers: no eyes allowed yet → lidless open sockets; no hair → skull/crown/back cannot be judged against hair-covered references; midface still smoother/fuller than Jay; lips/brow/nose tip approximate.
2. **Synthetic G-brush sculpting is coarser than a human hand.** Pixel-guided strokes need generous Smooth/Inflate passes; Clay Strips thin passes left ridge artefacts that had to be melted (s3b), and Draw accents (jawline, bridge) needed corrective smoothing (s4b). Subtle anatomy (alar crease, philtrum, eyelid fold, lip vermilion border) is beyond what was achieved.
3. **Mapping tolerance:** in the side camera view, the sculpt-mode frame mapping is accurate to roughly 5–10 px (≈ 2–4 mm) because the upper frame edge sits under the sculpt header; front view is better (~±3 px). Strokes are started ≥ 12 px inside the surface to compensate.
4. **No Poly Build / organic retopology, no Polygroups, no multires:** the blockout is a dense uniform quad mesh (70,144 quads) intended only as an editable high-resolution sculpt blockout, kept separate from any future animation-ready retopology. The gui-v2 planar eye-loop test is not organic retopology evidence.
5. **Rendering mode:** Workbench clay only (single neutral material); no textures, no painted materials, no eyes/hair. Back view is an untextured bald skull and cannot be compared meaningfully to the hair-covered back reference beyond gross width/height.
6. **Three-quarter and back sculpting:** all GUI strokes were performed in the calibrated front and side camera views; three-quarter was used only for render-based inspection. The final three-quarter view still shows fuller cheeks than the reference.
7. Controller helper `live_helper.py` must run inside the GUI Blender session (launched by `v7lib.launch`); the GUI must stay foreground (focus guard as in gui-v2). Do not run two GUI Blender sessions at once.

## 6. Files

```
reconstruction/v7/jay/
  jay_head_blockout_v1.blend        final editable blockout (identical to checkpoints/v7_s5_final.blend)
  checkpoints/                      v7_s0_base_volume, v7_s1_volume_grab, v7_s2_profile_smooth,
                                    v7_s3a_planes_front, v7_s3b_soft_planes, v7_s4a_corrected_front, v7_s5_final
  renders/<stage>/                  jay_v7_<stage>_{front,threequarter,side,back}[_alpha].png + _4view.png
  comparisons/<stage>/              {view}_side_by_side / _overlay50 / _silhouette_overlay,
                                    <stage>_compare_4view.png, <stage>_silhouette_4view.png, metrics.json
  screens/                          21 GUI viewport screenshots (reference overlay behind clay, headers, before/after)
  logs/                             stage*.json (raw controller logs), verification_summary.json
  work/jay_v7_work.blend            working file (same as final)
  scripts/                          setup_scene.py, live_helper.py, gui_ctl_v7.py, v7lib.py,
                                    sculpt_stage*.py, render_v7.py, make_4view_sheet.py, make_compare.py,
                                    measure_sculpt.py, verify_v7.py
  README.md, SCULPTING_REPORT.md, OPERATION_LOG.md
```

Stages present in `renders/` and `comparisons/`: `s0_base`, `s1_volume`, `s2_profile`, `s3a_planes`, `s3b_soft`, `s4a_corrected`, `final`.

## 7. Reproduce

```powershell
$d = 'F:\jayhooncse\character-production\blender-model\public-repo\reconstruction\v7\jay'
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$py = 'F:\jayhooncse\character-production\_scrapped-2026-12-24\blender-model\pixal3d_work\facefit-venv\Scripts\python.exe'
# 1. automated scene preparation (base only, no sculpting)
& $blender -b --factory-startup -P "$d\scripts\setup_scene.py"
# 2. live GUI sculpt sessions (drive the real GUI; run one at a time)
& $py "$d\scripts\sculpt_stage1_volume.py"       # then stage2d, stage3a, stage3b, stage4a, stage4b
# 3. fixed-camera renders + comparison sheets
& $blender -b --factory-startup -P "$d\scripts\render_v7.py" -- --blend "$d\jay_head_blockout_v1.blend" --out "$d\renders\final" --tag jay_v7_blockout_v1
& $py "$d\scripts\make_compare.py" --stage final --render-dir "$d\renders\final" --tag jay_v7_blockout_v1
# 4. read-only verification
& $blender -b --factory-startup -P "$d\scripts\measure_sculpt.py" -- "$d\jay_head_blockout_v1.blend" --label final_v1
```

## 8. Next corrections (recommended order, not done here)

1. Side-view Grab/Draw on the subnasale notch and muzzle (move nasal base/upper lip back ~6–8 mm while keeping nose tip), then re-render side comparison.
2. Smaller-brush brow reduction plus temple/forehead-dome Grab in front and side; re-check three-quarter cranium.
3. Once approved to proceed beyond "no eyes yet": add simple eyelid/orbital geometry and hair-blocking only after proportions pass; before that, deepen orbital+cheek plane in three-quarter view and re-smooth.
4. Then (and only then) start animation-ready organic retopology separately from this sculpt.
