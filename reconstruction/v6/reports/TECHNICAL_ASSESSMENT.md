# v5 Fitting Pipeline — Technical Assessment for v6 Multi-View Reconstruction

**Repository:** `F:\jayhooncse\character-production\blender-model\public-repo`  
**Branch / commit:** `v6-multiview-reconstruction` @ `7b54aa3`  
**Date:** 2026-12-25  
**Scope:** read-only audit of the checked-in v5 pipeline before v6 implementation. Only files under `reconstruction/v6/reports/` were written. No v5 file was modified.  
**Companion data:** [`pipeline_audit.json`](pipeline_audit.json) (machine-readable counts, hashes, schemas, view usage, correspondence sets).

**Citation conventions**

- `reconstruction/...` paths are relative to the public repo root.
- **WT** = `F:\jayhooncse\character-production\blender-model` (the external working tree that still contains ignored FaceFit outputs).
- **FF** = `F:\jayhooncse\character-production\_scrapped-2026-12-24\blender-model\pixal3d_work\facefit-mpfb\facefit` (inspected FaceFit code; byte-identical copies exist in `WT\tools\facefit-mpfb\facefit`, and the public repo's `tools/facefit-mpfb` contains only the mapping JSON and MediaPipe model).
- Line numbers refer to the files as checked in (or the working-tree FaceFit files where noted).

---

## Executive summary

### Which views actually influence v5 geometry

**Only `ref_head_front.png` is read by any v5 geometry-producing code.** The three-quarter, side, and back reference images are read only by QA (`reconstruction/qa/compare.py:1213,1224`). They never enter the FaceFit base fit, the v5 numpy deformation, the eye/brow/lash construction, or the hair construction as image data. Any influence they had on shape is indirect and non-reproducible: a human read measurements/overlays and typed metre-space constants into the build scripts (comments explicitly cite front/side/three-quarter measurements; see §2).

| Reference view | Base FaceFit (`state_sculpt_base`) | v5 numpy skin deformation | v5 features (eyes/brows/lashes) | v5 hair/crown | QA only? | Pixel read by geometry code |
|---|---|---|---|---|---|---|
| **front** | **Yes** — MediaPipe 478 on `ref_head_front.png`, fitted through 57 mapped vertices + BiSeNet lower-face contour | No direct read; manual constants guided by front and side | No direct read; hard-coded key tables | No direct read; hard-coded locks | Also used in QA | **Yes** (`run_facefit_v5.py:13-14`) |
| **three-quarter** | No | No direct read; `deform_sunghoon` docstring says targets measured from front/side/three-quarter, encoded as constants (`build_sunghoon_v5.py:48`) | No | No direct read | **Yes** | No |
| **side** | No | No direct read; comments cite side profile/silhouette as guidance (e.g. `build_sunghoon_v5.py:48`, `jay_hair.py:132`) | No | No direct read | **Yes** | No |
| **back** | No | No direct read | No | No direct read (back locks are generated from constants; QA feedback only) | **Yes** | No |

### Key findings

1. **`state_sculpt_base.blend` is the FaceFit-run geometry plus an unrecorded post-step.** No checked-in script writes the filename `state_sculpt_base.blend`. Its `Human` evaluated coordinates and shape-key values are bit-identical (max delta **0.0 mm**) to the external `WT/reconstruction/facefit/<char>/state_fitted.blend` produced by `run_facefit_v5.py`; `state_sculpt_base.blend` adds the `Human.high-poly` eye mesh (552 verts) and removes the `Human` material. The timestamp is 21:24:20 versus the FaceFit run at 21:19–21:20. The prepare/rename step is not reproducible from checked-in code. §1.1.
2. **v5 base fitting is front-only orthographic FaceFit.** It uses 12 macro candidates, 47 default + 14 depth parameters, 57 mapped MediaPipe/MPFB vertex pairs, and a 2-pass lower-face RBF refine (`full_head=False`). Final shape: **311 keys**, **81 nonzero (Jay) / 77 (Sunghoon)**: 19 macro `$md` keys, 61 / 57 parameter-target keys, and `facefit_refine`. Fit RMS: **3.596 px (1.51% IOD) Jay**, **4.410 px (2.12% IOD) Sunghoon**, with a **18.43 px Sunghoon outlier**. §1.
3. **`landmarks/jay.json`, `landmarks/sunghoon.json`, and `landmarks/manual_annotations.json` play no role in geometry creation.** No file under `reconstruction/jay/`, `reconstruction/sunghoon/`, or `reconstruction/shared/` opens them. They feed QA/reporting and served as human reference measurements. The geometry scripts do not even read them for calibration. §1.7.
4. **After FaceFit, v5 skin is largely hand-authored.** `deform_jay` moves **4,021 / 4,412** base vertices by >0.5 mm (max **20.0 mm**, mean **2.66 mm**); `deform_sunghoon` moves **2,780 / 4,412** (max **27.26 mm**, mean **1.40 mm**). Those fields are fixed metre-space Gaussian targets with no runtime image/JSON input. §4.
5. **Features and hair are fully hand-built generic geometry.** Eyeballs are UV spheres at hard-coded centres; brows/lashes are ribbon strips from hard-coded key tables; hair is **167 objects (Jay)** and **137 hair + 59 crown objects (Sunghoon)**, generated from hard-coded lock tables with fixed RNG seeds. Hair accounts for **77.4%** of Jay's final vertices and **64.1%** of Sunghoon's (including crown); materials are entirely procedural. §4.
6. **The reference landmark dataset is substantial but unevenly trustworthy.** 181 points/character: front 63 (26 auto + 1 corrected + 36 manual), three-quarter 59 manual, side 42 manual, back 17 manual. Confidence totals: **Jay 84 high / 52 medium / 45 low**; **Sunghoon 77 / 68 / 36**. Sunghoon's back view has **0 high-confidence** points and only 3 visible. Front and three-quarter share 59 exact names; only 12 exact names are shared across front/three-quarter/side, and 10 of those are skin/midline points (the other two are `skull_top`, `skull_top_est`). §6.
7. **The minimal v6 camera is shared-scale weak perspective with per-view yaw + per-view 2D translation, not pinhole and not independent per-view scale.** Existing landmarks live in four independent top-left pixel grids with different framing and image sizes; nominal 3x crops come from one turnaround sheet, but observed head heights differ 2–4%, so fit **one shared scale per character**, per-view `(tx, ty)`, per-view yaw `alpha_v`, and fix pitch/roll to 0. Use camera azimuth convention: front 0°, Jay TQ ≈ **-28°** (camera on subject right), Sunghoon TQ ≈ **+23°** (camera on subject left), Jay side -90°, Sunghoon side +90°, back 180°. §7.
8. **QA's independent per-view scale is a measurement artifact, not a calibration.** QA fits each view separately with best scale+translation only: Jay scales **0.984 / 1.184 / 1.074 / 1.041** (front/TQ/side/back); Sunghoon **1.127 / 1.145 / 1.229 / 1.135**. QA also renders TQ at **35°** while the reference landmarks imply ≈**28°** (Jay) and ≈**23°** (Sunghoon). §5.2–5.3.
9. **v6 must add a real silhouette term and cross-view coupling.** FaceFit's only silhouette-like term is the parsed lower-face contour (skin/brows/eyes/nose/mouth labels) in the 2D front plane; no head/hair silhouette, no side silhouette, no depth displacement in refine (`delta[:,1]=0`), and no camera/shape coupling across views. §5.4–5.5.

---

## 1. Exact v5 base fitting

### 1.1 What produced `state_sculpt_base.blend`

**Checked-in run script:** `reconstruction/shared/run_facefit_v5.py` (30 lines). It loops over `['jay','sunghoon']`, constructs `FaceFitSession(port=9876, workdir=WT/reconstruction/facefit/<char>)`, and calls the FaceFit Blender bridge commands in this order (`run_facefit_v5.py:11-29`):

1. `S.bl.call('create_human')` (`:12`) — MPFB default human via `FF/../blender_addon/facefit_bridge/core.py:76-92` (the bridge `create_human` default is `gender=0.5, age=0.5, asian=None`; macros are then set by `fit_macros`).
2. `S.load_reference_image(.../ref_head_front.png)` (`:13`) — **front image only**.
3. `S.detect_landmarks()` (`:14`) — MediaPipe Face Landmarker 478 on that crop; saves `ref_landmarks.json` (478 points) and prints count/IOD.
4. `S.fit_macros(candidates=..., depth_weight=0.25)` (`:15-16`) — 12 macro candidates, each followed by `auto_fit`; best chosen by 2D error; reapply best and refit.
5. `S.set_parameters({'ear-flap-decr-incr': 0.55})` (`:18`).
6. `S.vertex_refine(passes=2, full_head=False)` (`:19`).
7. `S.bl.call('reframe')`, render `clay_front.png`, render `overlay.png` (`:21-23`), `save_state('fitted')` (`:24`) → `state_fitted.json` + `state_fitted.blend`, export OBJ/GLB (`:25-26`), write `fit_error.json` (`:27-28`).

**Important provenance discrepancy:** `run_facefit_v5.py` saves **`state_fitted.blend`**, not `state_sculpt_base.blend`. The checked-in build scripts open `state_sculpt_base.blend` (`build_jay_v5.py:18`, `build_sunghoon_v5.py:19`). No checked-in file writes `state_sculpt_base.blend`.

Artifacts and hashes (SHA-256):

| Artifact | Jay | Sunghoon | Notes |
|---|---|---|---|
| `reconstruction/facefit/<char>/state_sculpt_base.blend` (repo) | `2b2ac31b…672f0a8` (7,050,344 B) | `407c823d…7b7f42e2` (7,050,585 B) | 311 shape keys; `Human` + `Human.high-poly` eyes; `Human` has **no material** |
| `WT/reconstruction/facefit/<char>/state_fitted.blend` | `d3706bf1…41e7ffd` (7,039,562 B) | `f3d927b9…be59cb` (13,738,425 B) | 311 keys; **bit-identical Human geometry/keys** to `state_sculpt_base`; no eyes; `Human` has material `Material` |
| `WT/tools/facefit-mpfb/out/<char>/state_fitted.blend` | `d9f2156f…e75808` (7,136,785 B) | `1a09ae6f…76a8790` (14,078,459 B) | **Different, older fit**: 310 keys, 79/78 nonzero, refine max 37.75/36.48 mm, textured (`facefit_face`, `facefit_eyes`), 3 lights, eyes object; evaluated Human differs from `state_sculpt_base` by max **21.91 / 20.37 mm** (mean 11.09 / 11.20 mm). **Not the v5 base.** |

Evidence for `state_sculpt_base` provenance:

- `Human` evaluated coordinates match `WT/.../state_fitted.blend` exactly (`eval_max_mm = 0.0`, `rf_delta_max_mm = 0.0`, identical 311 shape keys and values, same `basis_sha`). 
- Differences vs `WT/.../state_fitted.blend`: `state_sculpt_base` includes `Human.high-poly` (552 verts, 530 polys, material `Human.high-poly`, loaded image `...\mpfb\data\eyes\materials\brown_eye.png`) and `Human` has empty material slots. The FaceFit run itself never calls `add_eyes`; `save_state('fitted')` only saves the current blend (`FF/session.py:73-80`).
- File timestamps in the working tree: `ref_landmarks.json` 21:18:51, `state_fitted.*` 21:19:55 (Jay) / 21:20:59 (Sunghoon), `state_sculpt_base.blend` both 21:24:20, `ref_parsing_face.png` 21:30:59.
- Therefore: **base geometry = FaceFit run output**; **the filename/eye/material change = an unrecorded post-step** (consistent with `add_eyes` + clearing Human material, but that script is not present).

Reproducibility gap: `run_facefit_v5.py:2-7` also hard-codes absolute working-tree paths and expects a live FaceFit bridge on port 9876. The public repo's `tools/facefit-mpfb/` has only `data/mp_to_mpfb.json` and `testdata/face_landmarker.task`; it lacks the FaceFit Python package, Blender addon, BiSeNet model, and MPFB install. The pipeline is therefore not self-contained in the public repo.

### 1.2 Reference image and landmarks used by FaceFit

- **Image:** `references/views/<char>/ref_head_front.png` only (`run_facefit_v5.py:7,13`). No other view is opened in the base run.
- **Detector:** MediaPipe Face Landmarker 478 on the front crop (`FF/landmarks.py:8-20`), saving raw `[x_px, y_px, z_px]` relative to that crop (origin top-left). `ref_landmarks.json` in the working tree: Jay 825×780, 478 pts; Sunghoon 870×750, 478 pts.
- **Fit landmark association:** a static table `tools/facefit-mpfb/data/mp_to_mpfb.json` with **57 pairs** of `{mp: MediaPipe index, vertex: MPFB vertex index}`. `landmark_sets.ALL` has 58 IDs, but **MP #58 is missing** from the table; `FaceFitSession` loads the 57 pairs (`FF/session.py:17-21`). The mapping is used to select reference points and MPFB vertices; weights come from `landmark_sets.weight_of` (`FF/landmark_sets.py:1-12`):
  - jaw **1.0**, brows **0.7**, eyes **1.5**, nose **1.0**, mouth **1.0**, default 1.0.
- **Depth mask:** MediaPipe z is used only when `depth_weight>0`; `depth_mask()` sets weight **0 for JAW and EYES** and **1 otherwise** (`FF/session.py:99-102`).
- **No `landmarks/jay.json` or `landmarks/sunghoon.json` participation:** those files are different (181 hand/auto points with names, statuses, metrics), and neither FaceFit nor the build scripts read them for geometry. FaceFit uses only the live MediaPipe 478 output of the front crop.

### 1.3 MPFB macros and shape keys

- **Macro candidates** (`run_facefit_v5.py:15`):
  `gender=1.0, age=0.39, muscle=0.6`, with `asian ∈ {0.85, 1.0}`, `proportions ∈ {0.6, 0.82, 1.0}`, `weight ∈ {0.36, 0.46}` → **12 candidates**.
- For each candidate, `fit_macros` maps `asian=a` to `asian=a, caucasian=(1-a)/2, african=(1-a)/2` (`FF/session.py:222-223`), applies macros through `core.set_macros` (which calls `reapply_macro_details`), calls `reset_parameters` (zero all 117 signed parameters), then `auto_fit(depth_weight=0.25)`. It keeps the candidate with minimum `error_after.rms_iod_pct`, reapplies it, and reruns `auto_fit` (`FF/session.py:216-232`). The winning candidate is not written to `state_fitted.json`; its effect is in the `$md` shape keys (19 nonzero macro target keys in each base).
- **Solver** (`FF/session.py:114-134`, `FF/fit.py:16-37,78-169`):
  - `params = DEFAULT_FIT_PARAMS (47) + DEPTH_FIT_PARAMS (14)` = **61 signed parameters** since `depth_weight=0.25 > 0`.
  - `core.linear_model` builds `rest` from all current non-fit shape keys at their current values (includes the macro keys) plus per-target deltas for the signed parameters (`core.py:171-194`).
  - Alternating loop up to 15 iterations: project model vertices orthographically to `(x, -z)` in metres; Umeyama 2D similarity maps ref→model plane; solve bounded (`[0,1]` per pos/neg column) ridge-regularised `lsq_linear` (`reg=0.005`, residuals normalised by model-plane IOD); optional depth residual with free depth scale `k` clipped to `[0.3,3]` and weight 0.25; stop when `max|Δw|<1e-4` (`FF/fit.py:130-169`). `set_parameters` writes each signed value to the relevant MPFB target shape key(s) (`core.py:146-161`).
  - **Bilateral symmetry:** `parameter_registry` pairs left/right targets into one signed parameter; `set_parameters` drives both left and right target keys with the same magnitude (`core.py:56-61,153-160`). The parameter fit cannot produce left/right asymmetry.
- **Resulting key inventory** in `state_sculpt_base.blend` (verified in Blender 5.3.1):

| Character | Total keys | Nonzero keys | Macro `$md` keys (nonzero) | Param-target keys (nonzero) | Logical nonzero signed params | Refine key | Refine max / mean | Refine verts >0.5 mm |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| Jay | 311 | 81 | 19 | 61 | 48 | `facefit_refine`=1 | **33.75 mm / 0.834 mm** | 4,802 / 19,158 |
| Sunghoon | 311 | 77 | 19 | 57 | 44 | `facefit_refine`=1 | **31.15 mm / 0.955 mm** | 4,893 / 19,158 |

The extra parameter-target keys over logical params are bilateral targets stored as separate left/right keys (13 pairs in each base).

### 1.4 Vertex refine: what it actually did

`vertex_refine(passes=2, full_head=False)` (`FF/session.py:234-253`, `run_facefit_v5.py:19`):

- Removes existing `facefit_refine*` keys; labels the front image with BiSeNet face parsing (19 classes). `session.labels()` calls `parsing.parse(ref_img, ref_landmarks_478, scale=2.2, shift_up=0.12)`; the parser crops a square around all 478 landmark extents ×2.2, shifts the crop up by 0.12× side, resizes to 512², then restores labels to the crop grid (`FF/parsing.py:14-32`; `FF/session.py:209-214`).
- `full_head=False` is passed explicitly, so the refine uses the **else** branch of `compute_refine` (`FF/refine.py:102-127`), not the ears/radial full-head branch (`:50-101`):
  - controls = 57 mapped landmark vertices (target = similarity-mapped ref positions) plus parsed lower-face contour points: per 6-px row band from MP #61's y (mouth corner) to the chin, outermost front-facing vertex moved horizontally to the parsed face-boundary x (`FACE_LABELS = [1,2,3,4,5,10,11,12,13]`: skin, brows, eyes, nose, mouth and lips; `FF/refine.py:15,102-127`).
  - TPS RBF in 3D over vertices with `co.z > top-0.56 m`; zero anchor samples on neck, back of head, and skull top (`FF/refine.py:128-161`); fade toward neck; mirror-map symmetry (`tol=2 mm`) enforces symmetric x and z (`:162-167`).
  - **No depth displacement:** `delta[:,0] = Ds[:,0]`, `delta[:,2] = -Ds[:,1]`, leaving `delta[:,1] = 0` (`FF/refine.py:167`). Cranium Y stretch exists only in the `full_head` branch (`:168-179`), which was disabled.
- Two passes are accumulated into `refine_delta.npy` and installed as shape key `facefit_refine = Basis + delta` with value 1.0 (`FF/session.py:244-251`; `core.py:518-529`). Because the base mesh is symmetrised, v5's front fit erases real left/right asymmetry noted in `landmarks/README.md:206`.

### 1.5 `state_sculpt_base` loading in v5

`head_common.bake_mpfb_base(BASE_BLEND, z_min=1.265)` (`head_common.py:29-68`):

1. `bpy.ops.wm.open_mainfile(filepath=blend_path)`; takes object `Human`.
2. Disables modifiers in viewport (`:35-36`), evaluates the mesh (`:37-43`), reads shape-key-evaluated positions.
3. Keeps vertices in the `body` vertex group with weight >0.001 and `z >= 1.265` (`:44-57`); keeps faces whose vertices all survive (`:58-62`). Result: **4,412 vertices / 4,384 faces** for both characters.
4. Loads `tools/facefit-mpfb/data/mp_to_mpfb.json` and builds `mp2new` (`:64-66`). **`mp2new` is never used** in either deformation (`build_jay_v5.py:215-217` passes it but `deform_jay` never references `mp`; `build_sunghoon_v5.py:338-340` does not pass it). Only its length (57) matters as evidence that the mapping is 57 pairs.
5. The eye mesh, eye material, camera, modifiers, shape keys and auxiliary objects in the blend are dropped when v5 builds a new mesh from `co2` (`build_jay_v5.py:238`, `build_sunghoon_v5.py:361`; `make_mesh_object` at `head_common.py:70-80`).

### 1.6 Fit errors, camera, and scale

From `WT/reconstruction/facefit/<char>/fit_error.json` (and matching reports):

| Character | RMS px | Mean px | Max px | RMS % IOD | `T_model_to_ref` scale (ref px / 768-render px) | Implied ref px/m | Implied mm/ref px | 2D rotation |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Jay | 3.596 | 3.274 | 7.621 | 1.507% | 1.153525 | 2,768.46 | 0.3612 | 0.312° |
| Sunghoon | 4.410 | 3.504 | **18.430** | 2.115% | 1.067379 | 2,561.71 | 0.3904 | 0.263° |

- `fit_error` is computed after the final refine by similarity-aligning the 768-px FaceFit projection to the reference pixels (`FF/session.py:88-94`, `FF/fit.py:66-75`). It measures **2D front landmark alignment after a similarity transform**, not 3D likeness.
- `T_model_to_ref` converts FaceFit render pixels to reference pixels; the implied px/m above is derived by multiplying by the fixed camera scale 768/0.32 = 2,400 render px/m. It is **not** a hard-coded build-script constant.
- The FaceFit camera is fixed: `ORTHO`, `ortho_scale=0.32 m`, `res=768×768`, located at `(human.x, -3.0, facefit_top - 0.13)`, Euler `(π/2, 0, 0)`, with `facefit_top` frozen at first use (`core.py:215-233`). For v5 bases `facefit_top = 1.542268` (Jay) / `1.544022` (Sunghoon), camera z = 1.412268 / 1.414022. There is no yaw/pitch/roll/focal-length fit.

### 1.7 Role of `landmarks/jay.json`, `landmarks/sunghoon.json`, and `manual_annotations.json`

**None in geometry creation.** These files are the 181-point reference measurement datasets (and their editable source); they are not consumed by FaceFit or by any v5 build script.

- The only geometry-adjacent JSON read in the entire `reconstruction/{jay,sunghoon,shared}` codebase is `head_common.py:64` reading `tools/facefit-mpfb/data/mp_to_mpfb.json`. No build/hair script opens `landmarks/*.json`.
- The FaceFit base uses a separate, live MediaPipe-478 run on `ref_head_front.png` and the static 57-pair mapping; it does not read the 181-point JSONs (`run_facefit_v5.py:13-19`; `FF/session.py:17-21,33-46`).
- QA reads `landmarks/<char>.json` only when passed as `--landmarks` (default in `reconstruction/qa/run_iteration.py:216-217`; parsed in `reconstruction/qa/compare.py:1201`) to score front-view auto landmarks. It never writes to the blend (`render_views.py:8`).
- Reports (`DISCREPANCIES_*.md`, `SUNGHOON_WORKER_NOTES.md`, `FINAL_REPORT.md`) quote measurements from these JSONs, and some build comments say targets were measured from reference views. That is human documentation/guidance; the build code contains only constants. The landmark derived metrics (`derived_metrics`, ratios) are therefore not programmatically coupled to v5 geometry.

---

## 2. Per-view usage in the v5 codebase

### 2.1 Usage matrix (detailed)

| View | Base fit (`run_facefit_v5.py` + FaceFit) | v5 numpy deformation | Feature construction | Hair/crown construction | QA (`reconstruction/qa/compare.py`) |
|---|---|---|---|---|---|
| **front** | **Reads pixels.** `run_facefit_v5.py:13` loads only `ref_head_front.png`; line 14 runs MediaPipe; refine labels use the same image (`FF/session.py:209-214,244-248`). | No pixel read. `deform_jay` / `deform_sunghoon` are fixed functions of coordinates (`build_jay_v5.py:22-102`; `build_sunghoon_v5.py:46-148`). Manual constants were tuned against front (and comments cite side/3q). | No pixel read. Hard-coded eyeball centres/radii, brow key tables, lash tables (`build_jay_v5.py:189-205`; `build_sunghoon_v5.py:249-299`). | No pixel read. Hard-coded control points/envelopes (`jay_hair.py:71-239`; `sunghoon_hair.py:169-380`; crown `:387-503`). | **Reads pixels** (`compare.py:1213,1224`). |
| **threequarter** | Not read. | Not read; `build_sunghoon_v5.py:48` comment says targets measured from "ref_front/side/threequarter", but all targets are constants in `:54-148`. | Not read. | Not read; no comment or code input from the three-quarter image. | **Reads pixels.** |
| **side** | Not read. | Not read; constants in `build_jay_v5.py:28-29` (occipital), `build_sunghoon_v5.py:62-66` (occiput), plus comments "reference ...". `SUNGHOON_WORKER_NOTES.md:21` says "plus the side profile silhouette". | Not read. | Not read; `jay_hair.py:132` says fringe "shapes taken from front and side reference silhouettes"; `jay_hair.py:1` "fitted to turnaround silhouettes"; still constant tables. | **Reads pixels.** |
| **back** | Not read. | Not read; no back-view code reference. | Not read. | Not read; back locks are generated from constants (`jay_hair.py:193-223`; `sunghoon_hair.py:251-288`) and QA iteration feedback. | **Reads pixels.** |

### 2.2 Code evidence that no other view is loaded during geometry

A repository-wide search over `reconstruction/{jay,sunghoon,shared}` for image/landmark loading found only:

- `reconstruction/shared/run_facefit_v5.py:7,13-14` — the sole reference-image load in geometry scripts, and it is `ref_head_front.png`.
- No `cv2.imread`, `PIL.Image.open`, `Image`, or reference path in `build_jay_v5.py`, `build_sunghoon_v5.py`, `jay_hair.py`, `sunghoon_hair.py`, `head_common.py` (the only JSON read is `head_common.py:64` `tools/facefit-mpfb/data/mp_to_mpfb.json`).
- `build_jay_v5.py:214` / `build_sunghoon_v5.py:337` simply call `H.bake_mpfb_base(BASE_BLEND, z_min=1.265)`; there is no image variable in the build functions.
- `jay_hair.build_hair(co, faces, col, hair_mat)` (`jay_hair.py:71`) and `sunghoon_hair.build_hair(co, faces, col_hair, hair_mat, col_crown)` (`sunghoon_hair.py:169`) take only mesh arrays/materials; they import only Blender/math/random/numpy (no image I/O).
- QA loads every view for comparison only: `reconstruction/qa/compare.py:1213` `ref_path = refs_root / char / f"ref_head_{view}.png"`; `:1224` `cv2.imread(str(ref_path), ...)`; `render_views.py:8` states "The script never saves the input blend"; QA aligns and scores after geometry is final (`compare.py:33-47`).

### 2.3 Indirect (non-programmatic) influence

The only links from three-quarter/side/back pixels to geometry are human-mediated:

- Comments/docstrings claim measurements from those views: `build_sunghoon_v5.py:48` ("Targets (measured from ref_front/side/threequarter): back skull y_max ~0.025 (was 0.051)..."), `SUNGHOON_WORKER_NOTES.md:21` (ad-hoc measurements from image and side profile), `jay_hair.py:132` ("shapes taken from front and side reference silhouettes"), `sunghoon_hair.py:30` ("hair-volume thickness envelope ... -> reference silhouette").
- The actual numbers are constants in metres. Changing the side/back image would not change any v5 geometry; only changing the code would. This makes the influence **unverifiable and non-reproducible** from inputs.

---

## 3. How v5 consumes reference pixel coordinates

### 3.1 Coordinate spaces

| Space | Definition | Used by |
|---|---|---|
| Reference crop pixels | Each `ref_head_*.png` own grid: origin top-left, +x right, +y down. Images are 3x upscales of the 2720×1530 turnaround panels (`landmarks/README.md:3-5,40-42`). | MediaPipe detection, BiSeNet parsing, QA, landmarks JSON |
| FaceFit render pixels | 768×768 square orthographic render; `u = (x - cx)/s*W + W/2`, `v = (cz - z)/s*W + W/2`; 2,400 render px/m at `ortho_scale=0.32` (`core.py:215-233,253-266,378-410`). | `project_vertices`, `model2d()`, `T_model_to_ref`, `fit_error` |
| FaceFit model plane | MPFB metrics, 2D `(x, -z)` in metres; depth toward camera is `-y` (`fit.py:61-63,90-93`). | `LinearFaceModel`, `solve`, `refine` |
| v5 build/world space | MPFB metres, +Z up, character faces **-Y**, +X character's left (viewer right in front view). | `build_*`, `*_hair`, `head_common` |

### 3.2 Crop / parser scales and projection assumptions

- **Reference crops:** 3x upscale of the turnaround. Per-character sizes (actual image metadata matches JSON): Jay front 825×780, TQ 765×735, side 735×780, back 780×720; Sunghoon front 870×750, TQ 765×690, side 690×765, back 840×720. All RGB. `landmarks/README.md:40-42` says 1 px is nominally comparable across views, but each view has its own crop origin/framing.
- **MediaPipe:** runs on the reference file as-is; outputs normalized coords scaled by image width/height; `z` is scaled by width (`FF/landmarks.py:18-20`). No crop, no rectification.
- **BiSeNet parsing** in FaceFit refine: square crop around all 478 MP landmarks with `scale=2.2`, centre shifted up by `0.12 * side`; resize crop to 512×512; labels resized back and placed in a zero full-image label map (`FF/parsing.py:14-32`; call at `FF/session.py:213`).
- **FaceFit fitting projection:** fixed **orthographic front view**; `fit.project(V)=[Vx, -Vz]`; no yaw/pitch/roll/focal-length; per iteration Umeyama 2D similarity (translation + 2D rotation + isotropic scale) from reference pixels to model plane, then bounded linear least squares (`FF/fit.py:40-63,130-169`). Depth term uses MediaPipe pseudo-z with free scale `k` clipped 0.3–3.0 and weight 0.25; jaw/eye depth masked out.
- **FaceFit refine projection:** inverse of `T_model_to_ref` maps parsed boundary pixels into the model plane; displacement is x/z only; TPS symmetric field (`FF/refine.py:40-48,102-167`). It is **not** a perspective camera fit; rotation/scale/translation are re-estimated only as 2D similarity for every iteration, not per view.
- **Camera constants:** `ortho_scale=0.32 m`, `res=768`, `center_offset=0.13 m`, camera distance `-3.0` on Y, `rotation_euler=(π/2,0,0)` (`core.py:215-233`). `FaceFitCam` is saved in the blend but never used for multi-view fitting.
- **QA:** pads each image to a centred square, resizes to `work_size` (768) **without stretching**, and aligns clay→ref with scale+translation only, no rotation (`compare.py:33-47,393-404`).

### 3.3 Hard-coded pixel-to-metre / manual target inventory

There is **no explicit `px_per_mm` or `mm_per_px` constant in the v5 build scripts**. The only pixel↔metre relationship is implicit in FaceFit's fixed orthographic camera plus per-run Umeyama scale; derived values are ≈**0.361 mm/ref-px (Jay)** and ≈**0.390 mm/ref-px (Sunghoon)** from `fit_error.json` (`T` scale × 2,400 px/m). All post-FaceFit geometry is authored directly in metres.

| Stage | Hard-coded values / manual targets | Evidence |
|---|---|---|
| FaceFit run | 12 macro candidates (`gender=1.0, age=0.39, muscle=0.6`, `asian 0.85/1.0`, `proportions 0.6/0.82/1.0`, `weight 0.36/0.46`); `depth_weight=0.25`; `passes=2`; `full_head=False`; `ear-flap=0.55`; 61 signed params; `reg=0.005`, `iters=15`; weights jaw 1.0/brow 0.7/eye 1.5/nose 1.0/mouth 1.0; camera 0.32 m / 768 / offset 0.13 m | `run_facefit_v5.py:15-19`; `FF/session.py:99-102,216-253`; `FF/fit.py:16-37,130-169`; `core.py:215-233` |
| Base load | `z_min=1.265`; keeps `body` group; 4,412 verts / 4,384 faces; eye object/material ignored | `head_common.py:29-68`; `build_jay_v5.py:214,238`; `build_sunghoon_v5.py:337,361` |
| Jay skin deform | Occipital `y -= 0.020`; jaw side `x += sx*(0.0030..0.0056)`; chin `y -= 0.0080`; nose bridge `y -= 0.0048`; tip `y -= 0.0042`; lips `y -= 0.0018/0.0024`; ears rescaled around `|x|=0.0725`; eye aperture centred `|x|=0.0308, z=1.4330`; all fields Gaussian/smoothstep in object coords | `build_jay_v5.py:22-102` |
| Sunghoon skin deform | Occiput: compress 78% of `y-0.016` for `z 1.36..1.53`; jaw `x *= 1.08` around `z=1.3525`; mouth `x *= 1-0.175` around `z=1.3688`; nose tip `y -= 0.0046`; alar `x -= sx*0.0024`; ear `x_new=0.066+(ax-0.066)*0.84-0.0006`, `z_new...`; Laplacian heal bands | `build_sunghoon_v5.py:46-148` |
| Jay features | Eyeballs `(±0.0306, -0.1222, 1.4326)`, `r=0.0138`; 6 brow key tuples per side; 7 lash key tuples per side; catchlight offset `radius*0.28`, `-radius*0.97`, `+radius*0.30` | `build_jay_v5.py:105-205` |
| Sunghoon features | `EYE_CX=0.0295, EYE_CY=-0.1212, EYE_CZ=1.4308, EYE_R=0.0142`; aperture `EYE_A=0.0127, EYE_B=0.00490`; brow 7 key tuples; lash analytic ellipse; orbital lid collapse blend y `-0.1262..-0.1182`, offset `+0.0013` | `build_sunghoon_v5.py:203-299` |
| Jay hair | Scalp boundary `1.507 - 0.155*smoothstep(-0.085,0.045,y) - 0.022*smoothstep(0.045,0.080,ax)`; 6 roof rows × 2 layers; fringe 12 main locks with explicit xyz; side 2×2×6; back 3×9 + 2×8 nape; flies 9; RNG seed `20261224` | `jay_hair.py:21-37,71-239` |
| Sunghoon hair/crown | Head shell centre `C=(0,-0.038,1.452)`; hairline z table `HL_TH/HL_Z` (front 1.4955 → nape 1.3535); cap thickness envelopes `_H_TOP/_H_FRT/_H_BCK` (max ~31.5 mm); lock angular sweeps; crown centre `(0.006,0,1.558)`, `RX=0.0665`, `RY=0.0640`, `BH=0.024`, roll 4°, pitch -2°, RNG seed `20261225` | `sunghoon_hair.py:20-45,124-380,387-503` |

---

## 4. Generic MPFB vs reference-shaped geometry

### 4.1 Component inventory

| Component | Origin / method | Reference data used | Final scale (Jay / Sunghoon) | Assessment |
|---|---|---|---|---|
| **Skin mesh topology** | MPFB 2.0.18 Human quad mesh, cropped to `body & z>=1.265` | none (topology) | base 4,412 v / 4,384 f both; final Jay 4,420 v / 4,382 f (bisect), Sunghoon 17,555 v / 17,499 f (applied SUBSURF 1) | **100% MPFB topology**; no new skin vertices are sculpted |
| **Base FaceFit shape** | 12 macro brute-force + 61-param front fit (57 mapped landmarks + BiSeNet lower-face contour, 2-pass refine) | front pixels only | 311 keys; 81/77 nonzero; refine max 33.75 / 31.15 mm; fit RMS 3.596 / 4.410 px (1.51 / 2.12% IOD) | **Reference-shaped in front projection only**, inside MPFB's parametric subspace; side/back/depth not observed. v5 reports call it "not a likeness by itself" (`DISCREPANCIES_JAY.md:23`) |
| **v5 numpy skin fields** | hand-authored Gaussian/smoothstep displacement functions | manual constants, comments cite views; no runtime pixels | moves **4,021/4,412 (91.1%)** Jay / **2,780/4,412 (63.0%)** Sunghoon by >0.5 mm; max **20.00 / 27.26 mm**, mean **2.66 / 1.40 mm**; >2 mm: 2,434 / 882 | **Manually reference-inspired, not data-driven**; codifies identity corrections (occiput, jaw, nose, lips, ears, eyes) |
| **Eyes** | 2 UV-sphere eyeballs + 2 catchlight spheres; procedural iris/sclera material; rotation 90° about X to point local +Z forward | none in construction | 4 objects, 2,440 v each character | **Generic** hard-coded spheres; FaceFit did not fit eyeball geometry or iris centres; no eyelid/eyeball joint fit |
| **Brows** | 2 lofted ribbon meshes from hard-coded `(x_abs, z, half_width)` key tuples; ray-cast onto skin BVH; SUBSURF 1 | manual constants | 2 objects, 616 v Jay / 672 v Sunghoon | **Generic ribbon**; no per-hair strands, no direct landmark-table read |
| **Lashes** | Jay: 2 ribbon strips from hard-coded keys; Sunghoon: 4 ribbons (upper + partial lower) on analytic ellipse `eye_rims` | manual constants | Jay 2 objects 360 v; Sunghoon 4 objects 820 v | **Generic ribbons**; not fitted to parsed eye edges |
| **Hair** | Hard-coded cap + lofted ribbon locks via Catmull-Rom/ribbon_mesh; fixed RNG; all real mesh | manual constants/QA feedback; no image read | Jay **167 objects / 26,766 v**; Sunghoon **137 objects / 28,765 v** | **Fully hand-coded generic** style; "fitted to reference" only by human tuning. Hair is **77.4% of Jay verts**; Sunghoon hair alone 48.1% |
| **Crown** | Hard-coded elliptical band + 8 arches + pearls/gems in `sunghoon_hair.py` | manual constants | **59 objects / 9,536 v** | **Hand-coded accessory**; hair+crown = **196/207 (94.7%)** Sunghoon mesh objects, **64.1%** verts |
| **Materials** | Principled nodes: skin base color + noise + elliptical procedural lip/blush/spot masks; brow/lash noise; eye radial color ramp; hair noise; crown gold/gem/pearl | hard-coded colours/shapes; no image textures | all materials procedural | **Generic procedural materials**; final mesh rebuilt via `from_pydata`, no UVs; clay QA ignores materials |

### 4.2 Quantitative summary

- **Final object/vertex budget** (from working-tree final blends `WT/reconstruction/jay/jay_head_v5.blend`, `WT/reconstruction/sunghoon/sunghoon_head_v5.blend`, read-only):

| Character | Skin | Eyes | Brows | Lashes | Hair | Crown | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Jay objects | 1 | 4 | 2 | 2 | 167 | 0 | **176** |
| Jay verts | 4,420 | 2,440 | 616 | 360 | 26,766 | 0 | **34,602** |
| Sunghoon objects | 1 | 4 | 2 | 4 | 137 | 59 | **207** |
| Sunghoon verts | 17,555 | 2,440 | 672 | 820 | 28,765 | 9,536 | **59,788** |

- **Skin share:** Jay skin = 12.8% of vertices; Sunghoon skin = 29.4%. Hair+crown = 77.4% / 64.1% of vertices and 94.9% / 94.7% of mesh objects.
- **What is "reference-shaped":** the front-projected FaceFit base + the hand-authored skin fields. The actual data-driven part is only the front 57-point 2D fit plus lower-face contour; everything after it is manual. The side/back and hair silhouettes are not measured by any checked-in fitting code. This is consistent with the v5 reports' own conclusion that neither head reaches a faithful likeness (`DISCREPANCIES_JAY.md:46-54`; `DISCREPANCIES_SUNGHOON.md:43-51`).
- **Topology/rig loss:** `make_mesh_object` uses `me.from_pydata(...)` and adds only smooth flags/material (`head_common.py:70-80`); no UV layer, vertex groups, rig, or shape keys are transferred. Final heads have no armature or morph targets.

---

## 5. Weaknesses v6 multi-view constrained optimization must fix

1. **Front dominance / no side or three-quarter constraint in the fit.** Only `ref_head_front.png` enters FaceFit (`run_facefit_v5.py:13-19`). The three-quarter view has 59 exact names shared with front (12 midline + 47 others), and side has profile depth, but neither contributes to shape. v5's only profile correction is hand-coded fields (occipital 20–27 mm, nose, chin) and manual hair constants. **v6 must jointly constrain front, TQ, and side.**

2. **Independent per-view scale hides inconsistency.** Landmark JSONs live in different crop grids (`width/height` vary; origins top-left). QA independently solves scale+translation per view; the resulting best scales are **Jay 0.984 (front), 1.184 (TQ), 1.074 (side), 1.041 (back)**, **Sunghoon 1.127, 1.145, 1.229, 1.135**. Observed head heights also vary: Jay 629.6 / 616 / 611 px; Sunghoon 541.3 / 560 / 540 px (front/TQ/side). Letting every view choose its own scale can absorb camera/proportion errors and inflate QA. **v6 must share one scale per character across views** and fit only per-view translation (plus yaw), with a regularized residual scale only if diagnostics force it.

3. **No calibrated camera, orientation, or perspective coupling.** FaceFit is a fixed front orthographic camera (`ortho_scale=0.32`, `res=768`); there is no yaw/pitch/roll or focal length. QA renders TQ at **35°**, while the landmark-derived apparent reference TQ yaw is **≈28° Jay** and **≈23° Sunghoon** (`landmarks/README.md:160,168`), and QA uses orthographic projections even though source turnaround unknown. **v6 must fit per-view yaw (and translation) in a common weak-perspective camera; do not assume QA's 35° is calibrated.**

4. **No silhouette term during fitting.** FaceFit's 2D term is 57 landmark points plus parsed lower-face boundary rows in the front plane (`FF/refine.py:102-127`); the full head outline, hair, ears, and side profile are absent. `silhouette_iou` exists only as a post-hoc QA metric (`FF/refine.py:192-213`; `qa/compare.py`). Hair mass can dominate QA silhouette. **v6 must add explicit 2D silhouette/contour terms for at least front/TQ lower-face and side profile, with hair masked out of skin fitting.**

5. **No cross-view smoothness or shared-shape/camera coupling; depth is pseudo.** Each view never shares a camera; FaceFit alternates a 2D similarity and linear solve using MediaPipe pseudo-z with free clamped scale and weight 0.25; refine has **zero depth displacement** (`FF/refine.py:167`) and symmetrizes left/right. Hand fields are per-character, not linked to measurements. **v6 needs a single 3D shape parameterization with a smoothness/Laplacian/TPS prior jointly optimized with shared camera parameters and landmark/silhouette residuals, without forcing symmetry where views support real asymmetry.**

6. **Eyes/lids are not integrated with the face.** Eyeballs are separate UV spheres at hard-coded centres/radii; catchlights are extra spheres; no iris landmarks enter FaceFit (mapping contains only 12 eye contour points, no 468/473 iris points). Skin eye sockets are only reshaped by MPFB keys and Gaussian lid fields; Sunghoon adds a post-subdivision `orbital_lids` pocket collapse (`build_sunghoon_v5.py:252-266`), Jay has no equivalent. **v6 must jointly fit eyelid aperture/lid rim and eyeball position/radius to front+TQ eye landmarks and eye-region silhouette/edges; add proper lid thickness/fold geometry.**

7. **Hair is completely separate and hard-coded.** 167 / 137 hair objects and 59 crown objects are generated from constants/RNG, not from head/hair landmark constraints; no coupling to skull, hairline, or multi-view silhouette. **v6 must fit a separate hair volume/shell (or guided lock system) against all-view hair silhouettes and hairline landmarks, explicitly excluding hair points from bone/skin constraints.**

8. **Manual constants are not reproducible or transferable.** `deform_jay`, `deform_sunghoon`, all feature tables and hair tables are hard-coded metre values with comments like "measured from ref_front/side/threequarter"; no code derives them from landmarks or pixels. v5 reports admit the sculpt remains "close to the smooth generic MPFB head" (`SUNGHOON_WORKER_NOTES.md:46`). **v6 must make every shape residual a function of input data and camera parameters so it can be re-run/verified.**

9. **Base solver artifacts and reference quality constraints.** MPFB target parameters are bilateral and `facefit_refine` is symmetrized; the linear solve can fold lip corners (healed manually in `build_sunghoon_v5.py:54-56,145-147`), and Sunghoon's fit has an **18.43 px** outlier. Reference points are partly hair, crown, occluded, or projected: Sunghoon's back has **0 high-confidence** and only 3 visible points; his vertex is hidden by a crown in all views; nape hairline is hidden by a collar (`landmarks/README.md:198-205`). **v6 must weight by `status`/`confidence` and view-specific occlusion, and must not treat hair/crown/estimate points as skin/bone measurements.**

10. **QA is post-hoc and not a fitting objective.** QA aligns each view with independent scale+translation and computes silhouette IoU/edge F1; only front has auto landmarks (`qa/compare.py`; `landmarks/README.md:53-54`; v5 reports). **v6 should optimize against calibrated multi-view reprojection + silhouette residuals and use QA only for evaluation, with shared camera parameters.**

---

## 6. Available inputs for v6

### 6.1 Images (`references/views/<char>/ref_head_<view>.png`; metadata verified)

| Char | View | Actual size / JSON width×height | Bytes | RGB | Facing / orientation from JSON |
|---|---|---|---:|---|---|
| Jay | front | **825×780** | 666,237 | RGB | front; viewer-left = subject R; viewer-right = subject L |
| Jay | threequarter | **765×735** | 680,119 | RGB | yawed toward viewer-right (~+25–30°); left ear hidden; visible near ear R |
| Jay | side | **735×780** | 610,502 | RGB | **side-right**: profile faces RIGHT (+x = anterior); visible side = subject RIGHT; right ear |
| Jay | back | **780×720** | 555,401 | RGB | viewer-left = subject L; viewer-right = subject R (mirror of front) |
| Sunghoon | front | **870×750** | 658,146 | RGB | front; viewer-left = subject R; viewer-right = subject L |
| Sunghoon | threequarter | **765×690** | 583,837 | RGB | yawed toward viewer-left (~-25–30°); right ear hidden; visible near ear L |
| Sunghoon | side | **690×765** | 603,551 | RGB | **side-left**: profile faces LEFT (-x = anterior); visible side = subject LEFT; left ear |
| Sunghoon | back | **840×720** | 632,498 | RGB | viewer-left = subject L; viewer-right = subject R; crown covers vertex; collar hides nape |

All four crops are 3x upscales of the same 2720×1530 turnaround strip (`landmarks/*.json.source`; `landmarks/README.md:40-42`). Apparent TQ yaw estimates from IOD ratios: **Jay ≈ 28°**, **Sunghoon ≈ 23°** (`landmarks/README.md:160,168`). Head-height ratios: Jay TQ/front 0.98, side/front 0.97; Sunghoon 1.03 / 1.00 (crown/soft-hair caveats; `landmarks/README.md:99,159`). Do not assume identical scale to sub-percent; use shared scale with a prior.

### 6.2 Landmark JSON schema (schema v1.0)

Generated by `landmarks/extract_landmarks.py:261-333`; see `landmarks/extract_landmarks.py:44-116` for view configs. Exact structure:

```
{
  "character": "jay" | "sunghoon",
  "display_name": "Jay" | "Sunghoon",
  "schema_version": "1.0",
  "units": "pixels in each view's own ref_head_*.png pixel grid (3x upscales of the 2720x1530 turnaround); origin top-left, +x right, +y down",
  "source": {
    "turnaround_image": "...",
    "turnaround_size_px": [2720, 1530],
    "turnaround_layout": "4 views left->right: front, 3/4, side (facing right|left), back",
    "head_crops": "references/views/<char>/ref_head_{front,threequarter,side,back}.png (3x upscales of the turnaround)"
  },
  "views": {
    "front" | "threequarter" | "side" | "back": {
      "image": "references/views/<char>/ref_head_<view>.png",
      "width": int, "height": int,
      "facing": "front" | "threequarter" | "side-right" | "side-left" | "back",
      "orientation": string,
      "bbox": [x0, y0, x1, y1],
      "bbox_meaning": string,
      "point_count": int,
      "points": { "<name>": [x_px, y_px], ... },
      "point_meta": {
        "<name>": {
          "method": "auto-facemesh" | "manual-corrected-auto" | "manual",
          "confidence": "high" | "medium" | "low",
          "status": "visible" | "observed-hair" | "occluded-approx" | "projected-approx",
          "note": string
        }, ...
      },
      "occluded_or_approximate_points": ["<name>", ...],
      "consistency_notes": [string, ...],
      "auto_source": "MediaPipe Face Landmarker ..."   // front view only
    }
  },
  "derived_metrics": { "front": {...}, "side": {...}, "threequarter": {...}, "back": {...}, "normalized": {...}, "cross_view_consistency": {...} },
  "method_summary": { ... }
}
```

**`point_meta` semantics** (`landmarks/README.md:49-54`):
- `method`: `auto-facemesh` (26 front points), `manual-corrected-auto` (1 front point: `nose_tip`), `manual` (all other points; 36 front, all TQ/side/back).
- `confidence`: high/medium/low annotation reliability.
- `status`: `visible`; `observed-hair` (outer hair silhouette, not bone); `occluded-approx` (hidden under hair/crown/earrings/collar); `projected-approx` (estimated 3D/bony point projected into this view).
- `occluded_or_approximate_points` lists all names with status != `visible`.
- `bbox` is observed head silhouette including hair (excludes crown/earrings/neck/clothing/props; exact definitions per view in `bbox_meaning`).
- Coordinates are **2D only**; no per-point z/depth in these JSONs. (FaceFit's MediaPipe 478 z exists only in `WT/.../ref_landmarks.json`, not in these files.)

**`manual_annotations.json` schema** (source of truth for manual coordinates + two overrides):

```
{
  "schema_version": "1.0",
  "characters": {
    "<char>": {
      "front": {
        "manual": { "<36 manual names>": [x, y] },
        "overrides": { "nose_tip": { "xy": [x, y], "note": "..." } },
        "meta": { "<subset of manual names>": [confidence, status, note] },
        "consistency_notes": [...]
      },
      "threequarter": { "manual": { 59 }, "meta": { 26 }, "consistency_notes": [...] },
      "side": { "manual": { 42 }, "meta": { 42 }, "consistency_notes": [...] },
      "back": { "manual": { 17 }, "meta": { 17 }, "consistency_notes": [...] }
    }
  }
}
```
Note: `manual_annotations.json.meta` is sparse for front/TQ brows (final JSON `point_meta` is complete; missing meta default to high/visible in extraction, `extract_landmarks.py:295-301`). Use final `jay.json`/`sunghoon.json` for v6, not manual_annotations directly.

### 6.3 Per-view landmark counts and quality

| Char | View | Total | visible | observed-hair | projected-approx | occluded-approx | high / med / low | method counts |
|---|---|---:|---:|---:|---:|---:|---|---|
| Jay | front | 63 | 46 | 3 | 4 | 10 | 40 / 10 / 13 | 26 auto, 1 corrected, 36 manual |
| Jay | threequarter | 59 | 48 | 3 | 5 | 3 | 37 / 11 / 11 | 59 manual |
| Jay | side | 42 | 30 | 2 | 4 | 6 | 6 / 22 / 14 | 42 manual |
| Jay | back | 17 | 6 | 4 | 4 | 3 | 1 / 9 / 7 | 17 manual |
| **Jay total** | | **181** | **130** | **12** | **17** | **22** | **84 / 52 / 45** | |
| Sunghoon | front | 63 | 52 | 3 | 4 | 4 | 35 / 20 / 8 | 26 auto, 1 corrected, 36 manual |
| Sunghoon | threequarter | 59 | 49 | 3 | 5 | 2 | 36 / 13 / 10 | 59 manual |
| Sunghoon | side | 42 | 33 | 2 | 4 | 3 | 6 / 29 / 7 | 42 manual |
| Sunghoon | back | 17 | 3 | 3 | 3 | 8 | 0 / 6 / 11 | 17 manual |
| **Sunghoon total** | | **181** | **137** | **11** | **16** | **17** | **77 / 68 / 36** | |

Visible high/medium counts (usable core candidates): **Jay front 46, TQ 45, side 26, back 6; Sunghoon front 52, TQ 46, side 33, back 3.** The back view is especially weak for Sunghoon (0 high; 8 occluded, 3 projected, 3 hair, 3 visible).

### 6.4 Exact point names per view

**Front — 63 (both characters; Jay and Sunghoon name sets identical):**

```
glabella, eye_center_R, eye_center_L, eye_inner_R, eye_outer_R, eye_upper_lid_R, eye_lower_lid_R,
eye_inner_L, eye_outer_L, eye_upper_lid_L, eye_lower_lid_L, nose_nasion, nose_bridge_mid, nose_tip,
nose_alar_R, nose_alar_L, nostril_bottom_R, nostril_bottom_L, nose_subnasale,
mouth_corner_R, mouth_corner_L, cupid_bow_R, lip_upper_top_center, cupid_bow_L, lip_seam_center,
lip_lower_bottom_center, chin_menton, skull_top, skull_top_est, skull_left, skull_left_est,
skull_right, skull_right_est, hairline_center, hairline_R, hairline_L, hairline_temple_R,
hairline_temple_L, brow_inner_upper_R, brow_inner_lower_R, brow_peak_upper_R, brow_peak_lower_R,
brow_outer_upper_R, brow_outer_lower_R, brow_tail_R, brow_inner_upper_L, brow_inner_lower_L,
brow_peak_upper_L, brow_peak_lower_L, brow_outer_upper_L, brow_outer_lower_L, brow_tail_L,
chin_pogonion, jaw_gonion_R, jaw_gonion_L, ear_top_R, ear_outer_R, ear_tragus_R, ear_lobe_R,
ear_top_L, ear_outer_L, ear_tragus_L, ear_lobe_L
```

**Three-quarter — 59 each.** All 59 are a subset of the front names. They are the 63 minus the four far-side ear points:
- **Jay** omits L ear (`ear_top_L`, `ear_outer_L`, `ear_tragus_L`, `ear_lobe_L`); includes R ear.
- **Sunghoon** omits R ear (`ear_top_R`, `ear_outer_R`, `ear_tragus_R`, `ear_lobe_R`); includes L ear.
The remaining 59 names are exactly the front list above without the omitted ear quadruple. (TQ has **no** unique names beyond these; 47 exact names are front∩TQ-only + 12 midline.)

**Side — 42 (both characters; unsuffixed near-side names, no R/L):**

```
skull_top, skull_top_est, skull_front, skull_back, skull_back_est, hairline_center_est, hairline_temple,
glabella, brow_inner_upper, brow_inner_lower, brow_peak_upper, brow_peak_lower, brow_outer_upper,
brow_outer_lower, brow_tail, eye_center, eye_outer, eye_inner, eye_upper_lid, eye_lower_lid,
nose_nasion, nose_bridge_mid, nose_tip, nostril_anterior, nostril_posterior, nostril_top, nostril_bottom,
nose_alar_base, nose_subnasale, mouth_corner, lip_upper_top_center, cupid_bow_center, lip_seam_center,
lip_lower_bottom_center, chin_pogonion, chin_menton, jaw_gonion, ear_top, ear_outer, ear_tragus,
ear_lobe, nape_hairline
```

**Back — 17 (both characters; names identical; R/L anatomical mirror of front):**

```
skull_top, skull_top_est, skull_left, skull_right, skull_left_est, skull_right_est, crown_center,
occiput_center, nape_hairline_center, nape_hairline_left, nape_hairline_right, ear_top_L, ear_outer_L,
ear_lobe_L, ear_top_R, ear_outer_R, ear_lobe_R
```

### 6.5 Correspondence structure across views

Exact-name intersections (same for both characters; TQ near-ear differs as noted):

| Pair | Exact shared count | Shared names / structure |
|---|---:|---|
| **front ∩ threequarter** | **59** | All TQ names. 12 midline (10 skin + `skull_top`/`skull_top_est`) + 47 others: 38 bilateral face/ear (10 eye contour, 14 brow, 4 nose alar/nostril, 4 mouth corners+cupid, 2 jaw gonion, 4 near-side ear) + 9 remaining hair/skull (4 skull side/extremes + 5 hairline); note near ear is R for Jay, L for Sunghoon |
| **front ∩ threequarter ∩ side** | **12** | `glabella`, `nose_nasion`, `nose_bridge_mid`, `nose_tip`, `nose_subnasale`, `lip_upper_top_center`, `lip_seam_center`, `lip_lower_bottom_center`, `chin_pogonion`, `chin_menton`, `skull_top`, `skull_top_est` — **10 skin/midline + 2 hair/estimate** |
| **front ∩ side** (beyond 3-way) | 0 | front has bilateral names; side has near-side unsuffixed names |
| **front ∩ back** | **12** | 6 ear names (`ear_top/outer/lobe` × L/R) + 4 skull side names (`skull_left/right` + `_est`) + `skull_top/est`; **not same projected points** (opposite view of ears/silhouette) |
| **threequarter ∩ side** | **12** | same 12 as 3-way; side unsuffixed near-side names correspond semantically, not by string |
| **threequarter ∩ back** | 9 | near ear 4 + `skull_left/right(+est)` + `skull_top/est` |
| **side ∩ back** | 2 | `skull_top`, `skull_top_est` only |
| **front-only names** | 4 per char | the hidden far ear in TQ: Jay `ear_*_L`; Sunghoon `ear_*_R` |
| **side-only names** | **30** | `skull_front`, `skull_back`, `skull_back_est`, `hairline_center_est`, `hairline_temple`, `brow_inner_upper/lower`, `brow_peak_upper/lower`, `brow_outer_upper/lower`, `brow_tail`, `eye_center/inner/outer/upper_lid/lower_lid`, `mouth_corner`, `cupid_bow_center`, `nostril_anterior/posterior/top/bottom`, `nose_alar_base`, `jaw_gonion`, `nape_hairline`, `ear_top/outer/tragus/lobe` (all unsuffixed) |
| **back-only names** | **5** | `crown_center`, `occiput_center`, `nape_hairline_center`, `nape_hairline_left`, `nape_hairline_right` |
| **threequarter-only names** | 0 | every TQ name exists in front (for the same character) |

**Semantic near-side pairing (side ↔ front/TQ):** side has no R/L suffix; it shows subject's RIGHT side for Jay (`side-right`) and LEFT side for Sunghoon (`side-left`). Therefore side unsuffixed points can be paired semantically with `_R` (Jay) or `_L` (Sunghoon) for same-anatomical features, subject to confidence:
- reasonably safe: `eye_center`, `eye_inner`, `eye_outer`, `eye_upper_lid`, `eye_lower_lid`; all 7 `brow_*`; `mouth_corner`; `ear_top/outer/tragus/lobe`; `jaw_gonion` (low confidence, soft silhouette; side flags it projected-approx).
- **not exact pairs:** side `nostril_anterior/posterior/top/bottom` and `nose_alar_base` do not share definitions with front `nostril_bottom_*`/`nose_alar_*`; side `cupid_bow_center` is a projected centre, not the front `cupid_bow_R/L`; side `hairline_temple` is a different hair-boundary definition from front `hairline_temple_R/L`; side `skull_front` is forehead contour, not front `hairline_center`.
- **Unpaired/ambiguous:** all `*_est` points; all `observed-hair` points; side `cupid_bow_center`; front/TQ `chin_pogonion` and TQ `glabella` are `projected-approx`; front/TQ `jaw_gonion` far side may be on silhouette; back ear names are not the same visible ear surface as front ear names; `skull_left/right` are per-view silhouette extremes, not one 3D point across front/TQ/back.

### 6.6 Trust classification for v6

| Class | Points | Verdict |
|---|---|---|
| **Trusted 2D core** | Front central face auto points (26 + corrected nose_tip), TQ near-side facial/manual points, side midline/profile landmarks where visible; metadata `visible` and high/medium | Use as reprojection constraints, with metadata weights |
| **Useful with lower weight** | TQ far-side points at/near silhouette; side medium/low soft edges; side ear (reliable for ear size, but not face skin); side `jaw_gonion` projected-approx | Use with downweighted/hinge loss, not hard equality |
| **Profile/silhouette only** | Side `skull_front`, `skull_back`, `skull_top`, `nape_hairline`, `hairline_temple`, `nose_*` profile; any `observed-hair`; front/TQ silhouette extremes | Constrain contours/volume, not named skin correspondences |
| **Do not use for facial skin** | All back-view points; all `*_est`; `skull_*`/`hairline_*`; crown; Sunghoon back/nape; `cupid_bow_center`; front/back ear cross-view name matches | Hair/crown/occluded estimates; back is at most a hair/occiput envelope prior |

---

## 7. Recommended minimal camera model and multi-view constraint mapping for v6

### 7.1 Camera model: shared-scale weak perspective with per-view yaw

Given the data available (4 uncalibrated orthographic-looking turnaround crops, no focal length/lens metadata, no 3D correspondences), the identifiable minimal model is:

> **For character c and view v:**
> `u_v = cx_v + s * (cos(alpha_v) * X + sin(alpha_v) * Y)`
> `v_v = cy_v - s * Z`
>
> - `(X,Y,Z)` are model coordinates in metres in the v5 convention (+Z up, face toward -Y, +X character left).
> - `s` is **one shared scale per character** in reference px per metre.
> - `(cx_v, cy_v)` is **per-view 2D translation** in that view's own top-left pixel grid.
> - `alpha_v` is **camera azimuth** measured from front toward the character's left (+X): front 0°, left profile +90°, right profile -90°, back 180°. The camera position direction from the head is `(sin alpha_v, -cos alpha_v, 0)`; camera right vector is `(cos alpha_v, sin alpha_v, 0)`.
> - If yaw is instead applied to the model in front of a fixed camera, the equivalent model yaw is `psi_v = -alpha_v` about +Z (so Jay TQ `psi ≈ +28°` nose toward viewer-right; Sunghoon TQ `psi ≈ -23°` nose toward viewer-left).
> - Fix pitch = 0 and roll = 0 in the minimal model. Do **not** introduce a pinhole/focal length in phase 1.

**Why weak perspective, not pinhole:** the turnaround has no camera intrinsics, distortion, or per-view camera position; with only four views of a roughly orthographic character sheet, focal length and perspective depth are unidentifiable and would absorb shape errors. Weak perspective preserves the measured 2D pixel coordinates and ties depth to the shared 3D shape through rotation + shared scale. If after fitting there is systematic residual scale variation, add a single shared scale refinement or a tightly regularized per-view residual (e.g. σ ≈ 2%)—not free per-view scales.

### 7.2 Per-character view yaw signs and initial values

| Character | View | Camera azimuth `alpha_v` | Equivalent model yaw `psi_v=-alpha_v` | How anchored / initialized |
|---|---|---:|---:|---|
| Jay | front | 0° | 0° | front image |
| Jay | threequarter | **≈ -28°** (range -25…-30°) | +28° (nose toward viewer-right) | IOD ratio 147.1/166.7=0.88 → acos≈28.1° (`landmarks/README.md:160`); optimize free within ±10–15° |
| Jay | side | **-90°** | +90° | side-right image; right ear; QA `side_orientation=right` (`render_views.py:23-25,432`) |
| Jay | back | 180° | 180° | back image (180° rotation) |
| Sunghoon | front | 0° | 0° | front image |
| Sunghoon | threequarter | **≈ +23°** (range +25…+30° orientation text; IOD gives 22.7°) | -23° (nose toward viewer-left) | IOD ratio 138.0/149.6=0.92 → acos≈22.7° (`landmarks/README.md:160`); optimize free within ±10–15° |
| Sunghoon | side | **+90°** | -90° | side-left image; left ear; QA `side_orientation=left` |
| Sunghoon | back | 180° | 180° | back image (180° rotation) |

Notes:
- The landmark JSON TQ orientation strings say "~+25-30°" (Jay) and "~-25-30°" (Sunghoon) in facing angle terms; use the IOD-derived magnitudes as numeric starting points and optimize each character's TQ yaw in a modest bound. Do not copy QA's 35° render angle as calibration.
- All four views are treated as **separate camera translations** because each crop has a different frame/origin (`width×height` and `bbox` differ). The shared scale is justified by the 3x upscale from one turnaround sheet; the 2–4% head-height differences are dominated by hair/crown/soft landmarks, not a reason to free scale per view.
- Gauge/scale initialization: start `s` at the FaceFit implied `ref_px_per_m`: **≈2768.5 Jay, ≈2561.7 Sunghoon**. If v6 fits shape in a normalized frame, set scale gauge instead from a robust cross-view anchor (e.g. front/TQ/side `nose_nasion`↔`chin_menton` or front IOD) and keep `s` shared; never use per-view independent scale as a fitting parameter.

### 7.3 Shared correspondence tiers (recommended exact lists)

**Tier 1 — exact midline, front + TQ + side (10 skin points; exclude `skull_top`/`skull_top_est` from skin):**

```
glabella, nose_nasion, nose_bridge_mid, nose_tip, nose_subnasale,
lip_upper_top_center, lip_seam_center, lip_lower_bottom_center,
chin_pogonion, chin_menton
```

Use these as primary multi-view reprojection constraints. Caveats: front/TQ `chin_pogonion` and TQ `glabella` are `projected-approx` (low/medium); side `chin_pogonion` is the preferred projection; still useful with downweights. `nose_tip` is the manually corrected front point, and side `nose_tip` is visible/profile.

**Tier 2 — exact bilateral face/ear names, front + TQ (38 points; with Tier 1's 10 midline = 48 exact face/ear points = 44 face + 4 near-side ear):**

- Eyes (10): `eye_center_R/L`, `eye_inner_R/L`, `eye_outer_R/L`, `eye_upper_lid_R/L`, `eye_lower_lid_R/L`
- Brows (14): `brow_inner_upper_R/L`, `brow_inner_lower_R/L`, `brow_peak_upper_R/L`, `brow_peak_lower_R/L`, `brow_outer_upper_R/L`, `brow_outer_lower_R/L`, `brow_tail_R/L`
- Nose alar/nostril (4): `nose_alar_R/L`, `nostril_bottom_R/L`
- Mouth corners + cupids (4): `mouth_corner_R/L`, `cupid_bow_R/L`
- Jaw gonion (2): `jaw_gonion_R/L` (far one may be silhouette/occluded; low weight)
- Near-side ear (4): Jay `ear_top_R`, `ear_outer_R`, `ear_tragus_R`, `ear_lobe_R`; Sunghoon `ear_top_L`, `ear_outer_L`, `ear_tragus_L`, `ear_lobe_L`
- Together with Tier 1's 10 midline points, these 48 are the exact-name-shared face/ear set. The remaining 11 front∩TQ shared names are head/hair: `skull_top`, `skull_top_est`, `skull_left`, `skull_left_est`, `skull_right`, `skull_right_est`, `hairline_center`, `hairline_R`, `hairline_L`, `hairline_temple_R`, `hairline_temple_L`; use them for hair/skull envelope only, not facial skin.
- Far-side TQ points (e.g. far brow outer, far jaw gonion) are foreshortened/occluded near silhouette; weight by metadata and use a robust loss. TQ near/far eye widths are strongly asymmetric due to yaw (Jay near/far 84.3/62.6 px; Sunghoon 79.1/55.1 px; `landmarks/README.md:161`), which is exactly what a yaw camera should explain.

**Tier 3 — side near-side semantic mapping (side ↔ front/TQ):**

- Jay side unsuffixed → subject **R**; Sunghoon side unsuffixed → subject **L** (because side-right / side-left).
- Safe same-anatomy candidates (with metadata weight): eye `center`, `inner`, `outer`, `upper_lid`, `lower_lid`; brow 7 points; `mouth_corner`; ear `top/outer/tragus/lobe` (side ear is the reliable ear measurement, `landmarks/README.md:203`). `jaw_gonion` can be included with low weight (side flags it projected-approx).
- Do **not** force equalities for side `nostril_*`/`nose_alar_base` vs front/TQ `nostril_bottom_*`/`nose_alar_*`, `cupid_bow_center`, `hairline_temple`, `skull_front`. Use those as profile/silhouette constraints or derive separate profile contour residuals.
- Side midline points overlap Tier 1; that is the main 3-view shared list.

**Tier 4 — silhouette/profile-only views:**

- **Side:** use the image's profile contour (face/forehead/nose/lips/chin/neck above the collar/chin line) and the side landmarks as a 1D/2D profile distance term in the y–z plane for skin; use `skull_back`, `skull_top`, `nape_hairline` only for hair/occiput volume, not bone. Note side occlusions: fringe crosses forehead contour (Jay), crown hides vertex and collar hides nape (Sunghoon), `skull_*_est` are guesses (`landmarks/README.md:87-90,198-205`).
- **Front / TQ:** use silhouette/contour only for skin ROI (exclude hair/crown/guitar/clothing). Front/TQ hair silhouette can inform a separate hair term, not skin.
- **Back:** **no facial skin landmark constraints.** Only a weak hair/occiput envelope prior (hair mass, ear posterior silhouette) using the back hair silhouette. For Sunghoon, 0 high-confidence points and 8 occluded points make back-view bone/face fitting indefensible; crown/collar dominate.

### 7.4 Concrete v6 constraint mapping

| View(s) | Data to use | Constraint term | Weighting / role |
|---|---|---|---|
| **front** | Tier 1 (10 midline) + Tier 2 (38 bilateral; 48 exact face/ear points with Tier 1) + face silhouette/contour (skin only) | 2D reprojection residual `||π_v(X_i; s, alpha=0, t_v) - p_vi||²`; silhouette distance for lower/outer face | Full primary weight; metadata `visible` high/medium highest; `projected-approx` downweight; exclude hair/skull from skin. Front anchors scale s and x/z symmetry. |
| **threequarter** | Tier 1 + Tier 2 exact names; face skin silhouette; near-side ear; TQ hair silhouette separately | Same reprojection residual with `alpha_TQ` free (init ≈ -28° Jay / +23° Sunghoon); silhouette term | Primary cross-view coupling. Optimize `alpha_TQ` per character. Near side strongest; far-side near-silhouette lower weight; no free scale. |
| **side** | Tier 1 exact midline + Tier 3 semantic near-side points (eye/brow/mouth/ear/jaw low) + profile silhouette (skin) | Reprojection with `alpha_side = ±90°` fixed; profile silhouette Chamfer term in y–z plane | Primary depth/profile constraint and ear fit. Weight `visible` high/medium; downweight side low/medium soft edges; no hair/skull points as skin. |
| **back** | Back hair/head silhouette + occiput/ear posterior/hairline (all hair/occluded) | Weak hair-envelope/silhouette term only; optionally weak occiput center prior | **Do not use for facial skin/bone.** Very low weight; ignore for head shape unless hair is fitted separately. |
| **all views** | Camera params `(s, alpha_TQ, tx_v, ty_v)`; shared 3D shape parameterization with smoothness prior (e.g. MPFB subspace + Laplacian/TPS residual); asymmetry allowed only if supported | Joint objective: landmark reprojection + silhouette (skin) + smoothness + optional base prior; robust Huber loss by `status`/`confidence` | Single shared shape/camera optimization; no independent per-view shape, no per-view scale; eyes/lids/hair handled as separate but coupled terms |

**Weighting rule from metadata (suggested):**
- `visible` + high → 1.0; `visible` + medium → 0.7; `visible` + low → 0.4;
- `projected-approx` → 0.15 (midline side chin/nasion may be higher if consistent); `observed-hair` → 0 for skin, 0.3 for hair envelope;
- `occluded-approx` → 0.05 or 0 for geometry; never hard.
- Additionally downweight far-side TQ points if their 3D normal faces away/camera grazing; far TQ ear/tragus not present (TQ lacks far ear entirely, so do not synthesize it).
- Never treat `*_est` or hair silhouette as bone. For hair, fit separately to hairline/silhouette with all-view hair masks (but do not use hair landmarks as skin constraints).

**Recommended implementation order (minimal v6):**
1. Build a common 3D shape parameterization from the existing baked FaceFit base (keep 4,412-vertex topology or a controlled low-dimensional MPFB target basis) and fit shared camera `s, alpha_TQ, tx_v, ty_v` against Tier 1/Tier 2/Tier 3 exact/semantic points with metadata weights. Start with front+TQ (exact 59) and side Tier 1+Tier 3; add side profile silhouette next.
2. Add skin silhouette terms (front/TQ lower face and side profile) using masks that exclude hair/crown/props; check the TQ yaw and shared scale residuals (they should now be small rather than absorbed by per-view scale).
3. Add eye/lid coupled fit (eyeball center/radius from eye contour/iris-like region + lid rim landmarks; Sunghoon-style orbital socket correction generalized), then hair as a separate envelope/lock fit to hair silhouettes/hairline; keep skull skin and hair landmarks separate.
4. Evaluate with QA only after fitting, using a **shared-camera** comparison (not per-view best scale+translation); report both the old QA numbers and calibrated residuals for continuity.

### 7.5 What can be trusted vs silhouette-only — quick rule

- **Trust for calibrated multi-view reprojection:** front 26 auto+corrected central face points and manual front face; TQ manual near-side facial + midline (with yaw fit); side visible midline/near-side profile (with confidence weights).
- **Use only as silhouettes/profiles:** side hair/forehead contour and back/head outline; front/TQ hair silhouette; TQ far-side silhouette; side `skull_front/back`, hairline/nape; any `observed-hair`.
- **Do not use as 3D correspondences:** back view for face; front↔back ear name matches; front/TQ/back `skull_left/right` silhouette points as one 3D point; all `*_est`; Sunghoon back points except a weak hair envelope; crown-related hidden points; side `cupid_bow_center`; any occluded point as hard equality.

---

## Appendix A — Evidence index (key files / functions)

| Concern | File / location |
|---|---|
| v5 FaceFit run | `reconstruction/shared/run_facefit_v5.py:1-29` |
| FaceFit session API / fit loop / refine | `FF/session.py:26-42,73-80,104-112,114-134,216-253` |
| Linear solver / orthographic project / Umeyama | `FF/fit.py:16-37,40-63,78-169` |
| RBF refine / silhouette definitions | `FF/refine.py:15-16,40-182,192-213` |
| BiSeNet parser crop | `FF/parsing.py:9-32` |
| FaceFit Blender core (macros, params, camera, projection, shape-key delta) | `FF/../blender_addon/facefit_bridge/core.py:39-63,76-92,146-233,253-266,480-529` |
| MPFB↔MediaPipe map (57 pairs) | `tools/facefit-mpfb/data/mp_to_mpfb.json` |
| Base bake/crop/mesh/material helpers | `reconstruction/shared/head_common.py:29-80,102-387` |
| Jay build/deform/features | `reconstruction/jay/build_jay_v5.py:18,22-102,189-205,213-254` |
| Sunghoon build/deform/features | `reconstruction/sunghoon/build_sunghoon_v5.py:19,46-148,203-299,335-392` |
| Jay hair | `reconstruction/jay/jay_hair.py:21-37,71-239` |
| Sunghoon hair/crown | `reconstruction/sunghoon/sunghoon_hair.py:20-45,48-148,169-380,387-503` |
| QA renders/cameras | `reconstruction/qa/render_views.py:13-27,62,425-445,576-580` |
| QA silhouette alignment / reference loading | `reconstruction/qa/compare.py:33-47,393-404,1189-1226,1392-1396` |
| Landmark schema / extraction | `landmarks/extract_landmarks.py:44-116,261-333` |
| Landmark conventions / accuracy | `landmarks/README.md:25-54,56-90,94-205` |
| FaceFit error values | `WT/reconstruction/facefit/{jay,sunghoon}/fit_error.json`; mirror in `reports/FINAL_REPORT.md:107-113` |
| v5 status/limitations reports | `reports/DISCREPANCIES_JAY.md:21-54`, `reports/DISCREPANCIES_SUNGHOON.md:23-51`, `reports/SUNGHOON_WORKER_NOTES.md:19-47` |