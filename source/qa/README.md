# Head reconstruction QA pipeline

Repeatable local **Blender 5.3 + OpenCV** comparison for the new FaceFit/MPFB head
iterations of **jay** and **sunghoon**.

```
reconstruction/qa/
  render_views.py      Blender script: head-only clay turnarounds (1024² PNG)
  compare.py           image-Python/OpenCV evaluator + contact sheet + metrics
  run_iteration.py     one command: render + evaluate into runs/<char>/iter_<NN>/
  qa_config.json       default views, samples, per-character camera side/angle
  runs/<char>/iter_<NN>/   real iteration archive (created by run_iteration.py)
  _test/               end-to-end test outputs (example blend, synthetic cases)
```

**These are geometric similarity metrics, not artistic approval.** A head-like
blob can score a high silhouette IoU while looking nothing like the person, and
hair, a crown, clothing, a guitar or a different crop can move the scores a lot.
Always look at the contact sheet and overlays; treat the numbers as trend
indicators between iterations.

---

## 1. Environment and assumptions

| Thing | Value used here |
|---|---|
| Blender | `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (5.3.1, Cycles) |
| Image Python | `F:\jayhooncse\character-production\_scrapped-2026-12-24\blender-model\pixal3d_work\facefit-venv\Scripts\python.exe` (cv2, numpy, PIL, scipy, mediapipe 1.5 Tasks API) |
| Project root | `F:\jayhooncse\character-production\blender-model` |
| References | `references/views/{jay,sunghoon}/ref_head_{front,threequarter,side,back}.png` |
| Default head blends | `reconstruction/facefit/{jay,sunghoon}/state_fitted.blend` |
| Landmarks | `landmarks/{jay,sunghoon}.json` (reference annotations; automatic MediaPipe fallback for the clay front) |

* The project head convention is: character faces **-Y**, **+Z** is up, **+X** is
  the character's left.
* **"right" camera side** = camera at -X, looking at +X → we see the character's
  right profile and the nose points to **image right**.
  **"left" camera side** = camera at +X → left profile, nose points **image left**.
* The extracted reference side/three-quarter crops are mirrored between the two
  characters, so the defaults are:
  * **jay**: right side / right-front three-quarter (35°). Matches
    `jay/ref_head_side.png` (nose points right).
  * **sunghoon**: left side / left-front three-quarter (35°). Matches
    `sunghoon/ref_head_side.png` (nose points left).
  * Unknown character names default to right; pass `--side-orientation left|right`
    or edit `qa_config.json`.
* Cycles tries **OptiX → CUDA → CPU** for rendering (set `--device cpu` to force
  CPU). On this workstation 6 colour views at 1024²/32 spp take ~16–18 s on the
  RTX 5060 Ti; the evaluator adds ~8–10 s.
* Nothing outside `reconstruction/qa/` is written. `render_views.py` never
  saves the input `.blend`.
* `run_iteration.py` itself uses only the standard library; it calls Blender and
  the image Python. Override paths with `--blender`, `--image-python`, or env
  `QA_BLENDER` / `QA_IMAGE_PYTHON`.

---

## 2. Exact commands (PowerShell, from the project root)

### 2.1 One-command iteration (recommended)

```powershell
Set-Location F:\jayhooncse\character-production\blender-model

& "F:\jayhooncse\character-production\_scrapped-2026-12-24\blender-model\pixal3d_work\facefit-venv\Scripts\python.exe" `
  reconstruction\qa\run_iteration.py --char jay

& "F:\jayhooncse\character-production\_scrapped-2026-12-24\blender-model\pixal3d_work\facefit-venv\Scripts\python.exe" `
  reconstruction\qa\run_iteration.py --char sunghoon
```

This reads `reconstruction/facefit/<char>/state_fitted.blend`, finds the next
free iteration number, and creates:

```
reconstruction/qa/runs/<char>/iter_<NN>/
  renders/
    <char>_front_clay.png
    <char>_threequarter_clay.png
    <char>_side_clay.png              (canonical side matching the reference)
    <char>_side_left_clay.png
    <char>_side_right_clay.png
    <char>_back_clay.png
    <char>_*_wire.png                 (only with --wireframe)
    render_meta.json                  framing, inclusion/exclusion, clip, lights
  compare/
    front_side_by_side.png            reference | raw clay frame
    front_overlay50.png               reference + aligned clay, 50/50
    front_edges.png                   Canny: red=ref only, cyan=clay only, white=match
    front_silhouette.png              grey=both, red=ref only, cyan=clay only
    front_landmarks.png               (landmarks file present: explicit pairs or auto MediaPipe fallback)
    ... same for threequarter, side, back
  logs/render.log, logs/compare.log
  metrics.json                        full per-view metrics + summary
  contact_sheet.png                   5-column summary sheet (4 rows)
  iteration.json                      commands, blend provenance, frame, summary
```

Useful variants:

```powershell
# Explicit blend and iteration number, wireframe pass, explicit landmarks file
... run_iteration.py --char jay --blend path\to\head.blend --iter 3 --wireframe `
  --landmarks path\to\landmarks.json

# Lock framing (recommended for apples-to-apples contact sheets across iterations)
... run_iteration.py --char jay --center 0 -0.0515 1.4296 --ortho-scale 0.2747

# Replace an existing iteration (only inside runs/<char>/)
... run_iteration.py --char jay --iter 1 --force

# Inspect commands without writing anything
... run_iteration.py --char jay --dry-run
```

Without `--center` / `--ortho-scale`, each run **auto-frames** the isolated
head + hair geometry. That guarantees the whole head/hair region fits even when
hair is added, but framing then changes with geometry. For strictly identical
crops across iterations, pass the centre/ortho scale from the first
`renders/render_meta.json` (fields `frame.center`, `frame.ortho_scale`) or set a
fixed frame in `qa_config.json` (`center`, `ortho_scale_m` under a character).

To test into a scratch area without touching `runs/`:

```powershell
& "F:\...\facefit-venv\Scripts\python.exe" reconstruction\qa\run_iteration.py `
  --char jay --blend "F:\jayhooncse\character-production\_scrapped-2026-12-24\blender-model\pixal3d_work\facefit-mpfb\out\jay\state_fitted.blend" `
  --out-root reconstruction\qa\_test\runs --quiet
```

### 2.2 Render only

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" `
  -b "F:\jayhooncse\character-production\blender-model\reconstruction\facefit\jay\state_fitted.blend" `
  --python-exit-code 1 -P "F:\jayhooncse\character-production\blender-model\reconstruction\qa\render_views.py" -- `
  --char jay --out "F:\jayhooncse\character-production\blender-model\reconstruction\qa\runs\jay\iter_01\renders"
```

`--python-exit-code 1` is important so a Python failure returns a non-zero exit
code. The blend can also be passed with `--blend PATH` instead of `-b PATH`.

Key `render_views.py` arguments (run with `-- --help` for all):

| Argument | Default | Meaning |
|---|---|---|
| `--char NAME` | parent dir / `head` | Prefix of output names: `{char}_{view}_clay.png` |
| `--out DIR` | required | PNG + `render_meta.json` destination |
| `--views LIST` | `front,threequarter,side,side_left,side_right,back` | Allowed views: those + `threequarter_left`, `threequarter_right` |
| `--center X Y Z` | auto | Head centre in world metres |
| `--ortho-scale S` | auto | Orthographic square side in metres (same for all views) |
| `--margin F` | 0.07 | Auto-frame empty border fraction per side |
| `--side-orientation auto\|left\|right` | auto | Canonical `side` / `threequarter` camera side |
| `--threequarter-angle DEG` | 35 | Yaw from front toward profile side |
| `--resolution N` / `--samples N` | 1024 / 32 | Output PNG size / Cycles samples |
| `--wireframe` | off | Also writes `{char}_{view}_wire.png` |
| `--no-body-clip` | off | Keep full-body geometry inside frame (floors/lights still ignored) |
| `--include OBJ` / `--exclude OBJ` / `--exclude-regex RE` | — | Manual object filtering overrides |
| `--clay-color r,g,b` / `--bg-grey G` | 0.63,0.58,0.53 / 0.46 | sRGB clay base / neutral background grey |
| `--engine auto\|cycles\|eevee`, `--device auto\|cpu\|gpu` | auto/cycles, auto | Engine/device override |

### 2.3 Compare only (existing renders)

```powershell
& "F:\...\facefit-venv\Scripts\python.exe" reconstruction\qa\compare.py `
  --char jay `
  --renders reconstruction\qa\runs\jay\iter_01\renders `
  --out reconstruction\qa\runs\jay\iter_01\compare `
  --json reconstruction\qa\runs\jay\iter_01\metrics.json `
  --contact-sheet reconstruction\qa\runs\jay\iter_01\contact_sheet.png `
  --landmarks landmarks\jay.json
```

If `--out` is omitted it defaults to `<renders>/compare`; `--json` and
`--contact-sheet` default to files inside `--out`. `--landmarks` defaults to
`landmarks/<char>.json`; a missing/invalid file is reported in
`metrics.json.warnings` and does **not** stop silhouette/edge evaluation.
`--views` defaults to `front,threequarter,side,back`. Other options:
`--work-size` (768), `--edge-tol` (2 px), `--edge-low/--edge-high` (45/120),
`--no-contact-sheet`.

---

## 3. `render_views.py` details

**Scene isolation** (done on in-memory evaluated copies; input blend is untouched):

1. Only mesh objects are evaluated (old cameras/lights/empties are ignored and
   listed in `render_meta.json.isolation.excluded_objects`).
2. Mesh names matching floor / ground / backdrop / backplate / background /
   studio / cyclorama / wall / platform / plane / stage / room / environment /
   shadowcatcher, or giant thin slabs (≥2.5 m and ≤2.5 cm thick) are excluded.
3. A mesh that extends below the head (full-body MPFB `Human` mesh) is clipped:
   * a **clean planar neck cut** with `bmesh.ops.bisect_plane`, derived only
     from the body mesh: `neck_cut_z = body_zmax - 2.05 * R_body`;
   * a **vertical head cylinder** around the body head centre with radius
     `R_body` (99th percentile radial distance in the top 20 cm × 1.15), which
     removes torso/arms/shoulders outside the neck.
   * `R_body` and `neck_cut_z` are computed from the body mesh alone, so a
     separate hair mesh or a tall crown cannot shift the neck cut.
4. Separate head/hair/eyes/brow/etc. meshes are kept whole. Non-body meshes
   whose bounding box is farther than `max(0.35 m, 4*R)` from the head anchor
   are dropped as unrelated props.
5. Old materials (including textures) are discarded; every remaining object gets
   the same **matte warm-grey clay** material (Principled BSDF, sRGB
   0.63/0.58/0.53, roughness 0.72, specular IOR level 0.32, no metallic).
6. **Auto framing** (default): the isolated geometry (head + neck stub + all
   separate hair/accessory meshes) is fitted in one square orthographic frame
   shared by every view. `auto_ortho = max(max(X span, Y span), Z span) /
   (1 - 2*margin)`; centre is the bbox centre. This is why a long hair mesh
   lowers the frame bottom and widens the frame automatically. Explicit
   `--center` / `--ortho-scale` override it. `render_meta.json` always records
   both requested and auto values.
7. **Lighting**: neutral grey world seen by camera rays (default sRGB grey
   0.46 = 117/255); separate uniform ambient light for illumination; a
   soft three-point **area-light rig that rotates with the camera**: key 40 W
   from viewer upper-left, fill 11 W from viewer right, rim 30 W behind, powers
   scaled by `(ortho_scale / 0.34)^2` and sizes by `ortho_scale` so exposure is
   independent of framing. Look: Standard view transform, exposure 0, gamma 1.
8. **Camera**: orthographic, horizontal (no elevation), clip 0.01–100 m,
   distance `max(3 m, 10*ortho_scale)` from the head centre.
9. **Wireframe** (`--wireframe`): same view/lighting with a dark 1.15-pixel
   Wireframe-node mix over the clay shader → `{char}_{view}_wire.png`.

Output `render_meta.json` contains blend path, character, frame mode/centre/scale,
side convention, per-view camera vectors, included/excluded objects and
reasons, body-clip parameters, removed vertex counts, light powers/sizes,
engine/device, per-view timings and argv.

Known limits: auto isolation is heuristic. Rename/flags are needed for
non-standard object names (e.g. a floor named `Foam`), a mesh mixing head and
costume, particle/curve hair (only mesh objects are evaluated), or scenery that
is larger than half the frame. `--center/--ortho-scale/--include/--exclude`
always win.

---

## 4. `compare.py` metrics (definitions)

### 4.1 Common canvas and segmentation

* Every reference is **padded (never stretched)** to a centred square with its
  border-median grey, and every clay PNG is padded the same way, then both are
  resized to **768×768** (`--work-size`). Original aspect ratios are preserved;
  the reference crops are 825×780, 765×735, 735×780, 780×720 for jay.
* **Reference silhouette**: a quadratic surface is fitted per Lab channel to
  the image border with robust iterated reweighting (models the smooth grey
  studio gradient); the residual threshold is `max(15 Lab, median + 6*MAD)` of
  the background border pixels; 3×3 open, 9×9 close, hole fill, then connected
  components smaller than 20% of the largest component (and <0.15% of the
  image) are dropped. This removes detached corner props such as the guitar
  neck; props touching the subject remain. Colors are **not** used to identify
  skin, so hair, clothes and attached accessories are part of the silhouette.
* **Clay silhouette**: the world background is a flat known grey; pixels whose
  RGB distance from the 4% border median exceeds 14 (relaxed to 8 if needed)
  are foreground; 3×3 open, 7×7 close, hole fill, keep components ≥20% of the
  largest. No original materials/textures are involved.
* Segmentation is computed at original image resolution, before padding/resizing.

### 4.2 Silhouette alignment — contour/silhouette matching

Scale + translation **only** (no rotation, shear or mirror):
`p_ref_common = s * p_clay_common + (tx_px, ty_px)`.

1. Initial scale `s0 = sqrt(area_ref / area_clay)` from binary mask moments;
   bbox width/height ratios are extra candidates.
2. Coarse multi-start search on 256² masks: 21 scales in `[0.62, 1.62] * s0`
   plus bbox candidates; 3×3 grid of small x/y offsets around centroid
   alignment. Score = soft IoU on warped float masks.
3. Up to four distinct best starts are refined at 768² with SciPy Nelder–Mead
   maximizing soft IoU (if SciPy is missing a coordinate pattern-search fallback
   is used; recorded in `alignment.optimizer`).
4. Reported alignment is the best refined transform; reported **IoU** is computed
   from the binary warped clay mask (threshold 0.5) against the binary
   reference mask. The same 2×3 matrix is applied to the clay RGB image for the
   overlay, to the clay silhouette/edges and to clay landmarks. For the 50%
   overlay, warped clay pixels outside the aligned clay silhouette are replaced
   by the reference background pixel, so the background is not dimmed and only
   subject pixels are blended 50/50.

Metrics per view (`views.<view>.silhouette`):

* `iou = |R ∩ C| / |R ∪ C|` after alignment (primary)
* `dice = 2|R ∩ C| / (|R| + |C|)`
* intersection/union/area pixels, area fractions, area ratio
  `|C_aligned| / |R|`
* diagnostics in `alignment`: `scale`, `tx_px`, `ty_px`,
  `matrix_clay_to_ref_px`, `initial_scale_from_area`, `iou_final_binary`,
  `iou_unaligned` (identity transform on the common canvas) and
  `iou_area_centroid_init` (before refinement).

**Interpretation caveat:** because scale/translation are optimized per view, IoU
is mostly a shape/outline score, and a featureless bald head against a hairstyle
reference still scores ≈0.8–0.9 (see test results). `alignment.scale` tells you
how much rescaling was needed (a scale far from 1 or inconsistent between
iterations means framing/size changed); look at `front_silhouette.png` and
`front_overlay50.png` as well.

### 4.3 Canny edge comparison

Computed on the common canvas, reference vs **silhouette-aligned** clay, inside
a dilated subject ROI (union of both masks dilated by a 13-px ellipse) so
padding seams/background noise do not count:

* grayscale → Gaussian blur σ=1.2 → Canny thresholds 45/120 (L2 gradient).
* match tolerance **2 px** (`--edge-tol`), evaluated symmetrically with L2
  distance transforms to the nearest edge pixel.
* `precision` = fraction of clay edge pixels within tolerance of a reference edge.
* `recall` = fraction of reference edge pixels within tolerance of a clay edge.
* `f1 = 2*P*R/(P+R)`.
* `chamfer_mean_px` = mean over both directions of the distance (px) to the
  nearest edge pixel in the other image; also `ref→clay`, `clay→ref` means
  and 95th percentiles.
* Visual `{view}_edges.png`: dark background; **red/orange** = reference edge
  only, **cyan** = clay edge only, **white** = matched within tolerance.

Edges are expected to be **low** for smooth clay against textured/painted
references: reference hair strands, skin shading, earrings, plaid, crown gems
and guitar strings produce many edges the clay cannot have. It is useful as a
relative trend and for spotting gross feature misplacement, not as a beauty
score.

### 4.4 Landmark error (uses `landmarks/<char>.json`)

`landmarks/jay.json` and `landmarks/sunghoon.json` now exist in the repository
(created by the reference-landmark worker). They are **reference annotation
datasets**: each view has a named `points` dict plus `point_meta` notes, and do
not carry clay/render coordinates. `compare.py` handles two cases:

**A. The JSON has both reference and clay point sets** (explicit pairs), e.g.:

```json
{
  "views": {
    "front": {
      "reference": [[x, y], ...]  |  {"left_eye": [x, y], ...},
      "clay":      [[x, y], ...]  |  {"left_eye": [x, y], ...},
      "reference_width": 825, "reference_height": 780,
      "clay_width": 1024, "clay_height": 1024,
      "coordinate_space": "original_pixels",
      "interocular_px": 123.4
    }
  }
}
```

* A top-level `{"reference": ..., "clay": ...}` pair (also `landmarks_px` +
  one of `fitted_landmarks_px`, `clay_landmarks_px`, `render_landmarks_px`,
  `model_landmarks_px`) is treated as the **front** view.
* Arrays are matched by index; named maps/lists of `{"name", "x", "y"}` are
  matched by name. Lists may contain 2D or 3D points.
* Default coordinate space is **original image pixels** of
  `ref_head_{view}.png` and `{char}_{view}_clay.png`; both are mapped through
  the same pad/resize as the images, then clay points are transformed by that
  view's silhouette alignment matrix. Explicit `coordinate_space`:
  `"common"`/`"canvas"` (already aligned common-canvas pixels),
  `"normalized"`/`"unit"` (0–1 of the original image), or a per-view
  `width/height` / `reference_width...` correction is also supported.

**B. Reference-only annotations (the current `landmarks/jay.json` /
`landmarks/sunghoon.json` schema), with automatic front fallback.**
`compare.py` automatically runs **MediaPipe Face Landmarker** (`478` points
including iris; model `tools/facefit-mpfb/testdata/face_landmarker.task`, CPU)
on the **raw clay front render**, then compares the subset of reference points
that `point_meta` marks as `method="auto-facemesh"` and whose note contains
`MP #<index>`:

* Current files: 63 named reference points per front view; **26 core-face
  points** map to MediaPipe indices (glabella, eye centres/inners/outers/lids,
  nasion, bridge, alae, nostrils, subnasale, mouth corners, Cupid's bow, lip
  top/seam/lower, menton). Manual hair/brow/ear/jaw/silhouette points and
  `manual-corrected-auto` points (e.g. nose tip) are deliberately excluded.
* The detected clay points are mapped through the same pad/resize and that
  view's silhouette alignment matrix before error computation. Only the front
  view has this automatic fallback; `threequarter`, `side`, `back` report
  `status="reference_landmarks_only"`.
* If MediaPipe is missing, the model is absent, no face is detected, or no
  reference points carry MediaPipe indices, the view reports
  `status="reference_landmarks_only"` with the reason; the pipeline still
  finishes. If the landmark file itself is missing/unreadable, the status is
  `landmarks_file_missing` / `landmarks_file_unreadable`.
* Caveat: MediaPipe on a clay render is a proxy. It can lock onto eye sockets
  or brows differently when eyeballs/brows are absent or covered (e.g. the
  current bald sunghoon base without eye meshes gives a very large error);
  read `front_landmarks.png` to confirm the detected points are sensible.

**Iod (interocular distance)**, in common-canvas px, is chosen in this order:

1. declared `interocular_common_px`, or `interocular_px` (assumed original
   reference pixels, scaled to common canvas; for `"common"` space used as-is);
2. named maps containing a left/right eye-centre or eye pair:
   `eye_center_R`/`eye_center_L`, `left_eye`/`right_eye`, etc. (the current
   landmark files give `eye_center_R`–`eye_center_L`, matching their own
   `derived_metrics.front.interocular_px` after mapping);
3. 478-point MediaPipe FaceMesh: distance between **iris centres 468 and 473**;
4. 386–477 MediaPipe points: distance between eye-contour midpoints
   (33,133) and (362,263);
5. 68-point dlib: distance between means of eye contours 36–41 and 42–47.

If none applies, normalized errors are `null` and pixel errors are still
reported.

* Per-point error = Euclidean distance between reference point and aligned clay
  point. Reported: mean / RMS / median / p95 / max in **common-canvas pixels**
  and **normalized by IOD** (e.g. `0.035` = mean error is 3.5% of interocular
  distance). Fields: `landmark_source`, `n_points_ref_in_file`,
  `n_points_clay_in_file`, `n_points_matched`, `clay_alignment_applied`,
  `interocular_px_common`, `interocular_source`, `mean/rms/median/max/p95_error_px`,
  `mean/rms/median/max/p95_error_norm_iod`; for ≤80 matched points also
  `per_point_error_px`, `per_point_error_norm_iod`, `point_names`; automatic
  fallback adds `auto_fallback` with the MediaPipe index map.
* Visual `{view}_landmarks.png`: dimmed reference/aligned-clay overlay, green
  dots = reference, magenta crosses = aligned clay, thin lines = point error;
  header shows n, mean px, mean/RMS IOD, IOD px.

---

## 5. Test evidence (from `reconstruction/qa/_test/`)

**Example blend** (the task's head-only sample,
`_scrapped-2026-12-24/.../facefit-mpfb/out/jay/state_fitted.blend` with old
camera/lights + full MPFB body + eyes helper), run through
`run_iteration.py --char jay --out-root reconstruction/qa/_test/runs --quiet`:

* `_test/runs/jay/iter_01/`: 6 clay PNGs (front/threequarter/side/side_left/
  side_right/back) + 4 reference comparisons. Auto frame: centre
  `(0.0, -0.051459, 1.429559)`, ortho scale `0.274734 m`. Body mesh `Human`
  clipped (planar neck cut + head cylinder), old `FaceFitCam`/lights ignored.
* Mean silhouette IoU **0.8611** (front 0.829, threequarter 0.847, side 0.909,
  back 0.859) and mean Dice 0.9251.
* Mean Canny edge F1 **0.0545** (precision 0.1546, recall 0.0340) — very low
  because the bald smooth clay has few edges versus the textured hair/skin/
  guitar reference. Mean edge chamfer 74 px is similarly dominated by missing
  hair/texture edges.
* With the now-present `landmarks/jay.json` (reference-only schema, automatic
  front fallback): **26 matched MediaPipe-mapped points**, IOD 155.18 px in
  common canvas, mean error **0.3260 IOD** (50.59 px), RMS **0.3425 IOD**,
  max 0.5202 IOD. `front_landmarks.png` shows the clay's eyes/nose/mouth
  sitting above the reference positions; the other three views correctly
  report `reference_landmarks_only`.
* When the landmark file was temporarily absent (earlier run and
  `_test/example_auto/`), warnings recorded that landmark errors were skipped;
  normalised landmark summary fields were `null` while IoU/edges still worked.
  `_test/landmark_bad_compare/` verifies malformed JSON also degrades gracefully
  (`landmarks_file_unreadable`, exit 0).
* Explicit-pair landmark check (synthetic): 478-point
  `_test/landmarks_test_478.json` gave mean **0.012339 IOD**, RMS 0.012877 IOD,
  IOD 155.15 px, matching the pre-computed expected values exactly; named
  6-point `_test/landmarks_test_named.json` also evaluated (mean 0.3626 IOD on
  deliberately rough hand-entered points).
* Synthetic multi-object blend `_test/multi_head_test.blend` (`Hair_Cap`,
  `Hair_Fringe`, `Ground`, `StudioBackdrop`, far `Guitar_Prop` + old
  camera/lights created from the example) rendered correctly:
  `_test/multi_head_out/render_meta.json` lists included `Human`,
  `Human.high-poly`, `Hair_Cap`, `Hair_Fringe` and excludes ground, backdrop
  and far prop; auto frame expands to ortho scale 0.3488 m to fit the hair.
* Wireframe pass verified in `_test/runs/jay/iter_02/renders/jay_threequarter_wire.png`.
* The automatic landmark fallback was also checked on the hair-stage renders in
  `reconstruction/qa/runs/jay/iter_01/renders` (a real many-mesh head blend
  produced by another worker via this `run_iteration.py`): front mean error
  **0.1246 IOD** (19.34 px, RMS 0.1420 IOD, 26 points), IoU 0.842, edge F1
  0.192. Output copy in `_test/stage3_auto_landmark_compare/`.

**Sanity check on the current new FaceFit base head for sunghoon**
(`reconstruction/facefit/sunghoon/state_fitted.blend`, still bald, no eye
meshes; `landmarks/sunghoon.json` now present), output in
`_test/runs/sunghoon/iter_01/`:

* Left-side convention verified visually: `sunghoon_side_clay.png` faces image
  left like `ref_head_side.png`; three-quarter also faces left.
* Mean silhouette IoU **0.8222** (front 0.790, threequarter 0.824, side 0.869,
  back 0.806), mean Canny F1 **0.0577** (precision 0.2532, recall 0.0327).
* Auto landmark fallback: 26 points, IOD 132.06 px common (matches
  `149.6 px * 768/870`), mean error **0.7600 IOD** (100.36 px), RMS 0.7645 IOD.
  This huge value is honest: the bald base has dark eye sockets and no brows/
  hair/eyes, and the silhouette alignment scales the featureless head up to the
  crown+hair mass, so the clay's facial features sit far from the reference
  positions. `front_landmarks.png` makes this obvious.
* The crown and hair in the reference add red reference-only silhouette in
  `*_silhouette.png`, expected while the model is bald.

These numbers are diagnostics for the bald base/example test blends. They are
**not** a judgment that a likeness is good or approved; the contact sheets make
the missing hair/eyes and the rough feature match obvious.

---

## 6. Known caveats and maintenance notes

* **Silhouette IoU is inflated by alignment.** A generic bald head scaled to
  the reference blob scores 0.79–0.91 against hairstyle references. Use it for
  relative change across iterations plus visual inspection; do not present it
  as likeness accuracy.
* **Side orientation matters.** If `--side-orientation` is wrong (or the head is
  rotated), `side`/`threequarter` are compared against the opposite profile.
  `compare.py` adds a warning when `render_meta.json` disagrees with the
  known jay=right / sunghoon=left reference convention.
* **Reference crops contain non-head content** (collar, guitar, crown, hands at
  the frame edge in the side view). Detached large props are dropped by the
  connected-component filter; attached ones remain part of the silhouette, and
  they also create reference edges. This is honest but makes absolute scores
  crop-dependent.
* **Auto framing changes with hair/accessories.** For strict iteration-to-
  iteration visual consistency, lock `--center` + `--ortho-scale` (from the first
  `render_meta.json` or `qa_config.json`). Silhouette alignment still
  normalises scale/translation for metrics.
* **Auto isolation heuristics** (name lists, giant thin slab test, neck cut /
  cylinder from the body mesh, far-prop distance) are aimed at MPFB/FaceFit
  blends and similar head scenes. Check `render_meta.json.isolation` after any
  pipeline change; use `--include/--exclude/--no-body-clip/--center/--ortho-scale`
  explicitly if the heuristic misclassifies something. Only mesh objects are
  converted; particle/curve hair needs converting to mesh first.
* **The example blend's face mesh** has a non-anatomical closed-mouth crease and
  no separate visible eye surfaces in the clay; the renderer is faithful to the
  geometry it is given, it does not fix mesh problems.
* **Landmark data is optional and schema-flexible by design.**
  `landmarks/jay.json` and `landmarks/sunghoon.json` are reference-only
  annotation datasets; compare.py adds an automatic MediaPipe Face Landmarker
  detection on the raw clay front render and compares the 26 reference points
  whose `point_meta` maps them to `MP #index`. That fallback is a proxy:
  check `front_landmarks.png` (especially with missing eyes/brows, occlusion or
  extreme yaw). Other views report `reference_landmarks_only`; to get landmark
  errors there, provide explicit reference+clay point pairs in the JSON (or use
  `--views front`). `reconstruction/facefit/<char>/ref_landmarks.json` (raw 478
  reference points only) is not enough by itself. Verify `coordinate_space` and
  dimensions for any hand-authored JSON; wrong assumptions show up immediately
  in `front_landmarks.png` and the error values.
* The test output directory `_test/` is scratch evidence and is safe to delete.
* Re-run commands after editing any QA script; compare with
  `reconstruction/qa/_test/` results to confirm nothing regressed.
