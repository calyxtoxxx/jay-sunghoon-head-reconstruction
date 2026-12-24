# Head landmark datasets — Jay & Sunghoon

Editable, source-referenced 2D facial / cranial landmark datasets measured on the 3× head crops of the
authoritative turnarounds (`F:\jayhooncse\character-production\flow-output\model-references\selected\jay_model_turnaround.jpg`
and `sunghoon_model_turnaround.jpg`, 2720×1530, four views each: front, 3/4, side, back).

## Deliverables

| File | What it is |
|---|---|
| `jay.json`, `sunghoon.json` | Final datasets: per-view points in pixel coordinates, per-point metadata, bounding boxes, derived metrics and normalized ratios |
| `manual_annotations.json` | The editable source of truth for every manual coordinate (and the two MediaPipe corrections). Edit here, then re-run the script |
| `extract_landmarks.py` | Rebuilds everything: runs MediaPipe Face Landmarker for the front-view central face, merges manual annotations, validates, computes metrics, writes JSON + overlays |
| `overlays/<char>_<view>_grid.png` | Base coordinate grids (25 px minor / 100 px major, labelled every 50 px) used for annotation and re-annotation |
| `overlays/<char>_<view>_annotated.png` | Final verification overlays at 1.8× with all points plotted and key landmarks labelled (yellow = skull/hair, orange-red = brow, cyan = eye/glabella, green = nose, magenta = mouth, red = chin/jaw, blue = ear). Filled dot = key visible landmark, hollow dot + `~` = occluded or projected landmark, small diamond / tilted cross = secondary landmark |

Rebuild (the only Python with OpenCV/MediaPipe on this machine):

```powershell
& 'F:\jayhooncse\character-production\_scrapped-2026-12-24\blender-model\pixal3d_work\facefit-venv\Scripts\python.exe' landmarks\extract_landmarks.py
```

Options: `--char jay`, `--no-overlays`, `--check`. The script is idempotent; it never modifies the reference images.

## Method (what was actually measured vs. inferred)

1. **Coordinate grids.** Each `ref_head_*.png` was overlaid with a labelled 25/100 px grid; 3–9× zoomed crops with 5/10 px grids were cut for every region (brows, eyes, nostrils, lips, chin, ears, hairline, nape, silhouette edges).
2. **Front view, central face = automated starting point.** MediaPipe Face Landmarker 478 (`tools/facefit-mpfb/testdata/face_landmarker.task`, includes iris landmarks) is run live on `ref_head_front.png`. 26 points are kept auto (eyes/iris, lids, canthi, nasion, mid-bridge, alar outer points, nostril bottoms, subnasale, mouth corners, Cupid's bow peaks, upper/lower vermilion centre, lip seam, menton, glabella) and were **visually verified** on 4–6× zoomed overlays.
3. **Two corrections to auto points** (`manual-corrected-auto` in `point_meta`):
   * Jay `nose_tip`: MP #4 sits on the upper tip (517), MP #1 on the columella (533) → moved to the centre of the tip ball (393.4, 523.0).
   * Sunghoon `nose_tip`: MP #4 sits on the supratip (573.6), MP #1 on the tip/columella junction (588.6) → centre of the tip ball (498.0, 587.0).
4. **Everything else is manual** (coordinates read from the gridded zooms and confirmed on overlay zooms): all 36 remaining front points, the entire side views (42 pts), all 3/4 points (59 pts) and all back points (17 pts).
5. **Overlay verification loop.** Every point was re-projected onto 4–6× QA crops and the annotated overlays; ~40 coordinates were corrected after inspection (e.g. profile `nose_subnasale` was moved from the anterior columella to the true nasolabial-angle apex at the philtrum junction; `nose_bridge_mid`, `eye_outer`, `chin_menton`, TQ eye centres, brows, ear helix points, etc.).
6. **Derived metrics** are computed by the script from the stored points only — no value is typed by hand.

Per character: **181 points** = front 63 (26 auto + 1 corrected + 36 manual), threequarter 59 manual, side 42 manual, back 17 manual.

## Conventions (read before using coordinates)

* **Units / origin:** pixels of each view's own `ref_head_*.png` (the images are 3× upscales of the turnaround, so 1 px is comparable across views and characters). Origin = top-left, +x right, +y down. Image sizes are stored per view.
  * Jay: front 825×780, threequarter 765×735, side 735×780, back 780×720.
  * Sunghoon: front 870×750, threequarter 765×690, side 690×765, back 840×720.
* **Left/right naming is anatomical.** `_R` = subject's right, `_L` = subject's left.
  * Front & 3/4: viewer-left is `_R`; viewer-right is `_L`.
  * Back: viewer-left is `_L` (mirror of front).
  * Side: no R/L suffix. **Jay faces right** (+x = anterior, visible side = his right side, shown ear = right ear); **Sunghoon faces left** (−x = anterior, visible side = his left side, shown ear = left ear). TQ: Jay is yawed toward viewer-right (visible near ear = right ear, `_R`); Sunghoon is yawed toward viewer-left (visible ear on viewer-right = left ear, `_L`).
* **Hairline side names:** `hairline_R` / `hairline_L` = subject's right / left forehead-dome corners; `hairline_temple_R/L` = lower end of visible forehead skin at the temples (usually where a hair curtain starts, not the anatomical hairline).
* **BBox** `[x0, y0, x1, y1]`: observed head silhouette **including hair** — front/TQ from hair top (`skull_top`) to chin bottom (`chin_menton`) and hair extremes (`skull_left/right`); side from hair top to chin bottom and back hair extreme to nose tip; back from visible hair top to central nape hairline and hair extremes. Earrings, neck, clothing, guitar and crown (Sunghoon) are excluded. Each view records `bbox_meaning`.
* **Point metadata** (`point_meta[name]`): `method` ∈ {`auto-facemesh`, `manual-corrected-auto`, `manual`}; `confidence` ∈ {`high`, `medium`, `low`}; `status` ∈ {`visible`, `observed-hair`, `occluded-approx`, `projected-approx`}; `note` = what was measured / why it is approximate.
  * `observed-hair` = measured on the hair silhouette (outer boundary of the visible head), **not** bone.
  * `occluded-approx` = hidden under hair/crown/earrings/collar; best estimate.
  * `projected-approx` = estimated bony/3D point projected into this view (e.g. `skull_*_est`, side `jaw_gonion`, front `chin_pogonion`).
* Confidence totals — Jay 84 high / 52 medium / 45 low; Sunghoon 77 / 68 / 36.
* Points whose status is not `visible` are listed per view in `occluded_or_approximate_points` (Jay: front 17, TQ 11, side 12, back 11; Sunghoon: front 11, TQ 10, side 9, back 14).

## Landmark set

**Front & threequarter (63 / 59 points):**
`skull_top`, `skull_top_est`, `skull_left`, `skull_left_est`, `skull_right`, `skull_right_est`;
`hairline_center` (trichion / visible skin apex), `hairline_R`, `hairline_L`, `hairline_temple_R/L`, `glabella`;
eyes per side: `eye_center_R/L` (iris centre), `eye_inner_R/L`, `eye_outer_R/L`, `eye_upper_lid_R/L`, `eye_lower_lid_R/L`;
brows per side: `brow_inner_upper_R/L`, `brow_inner_lower_R/L`, `brow_peak_upper_R/L`, `brow_peak_lower_R/L`, `brow_outer_upper_R/L`, `brow_outer_lower_R/L`, `brow_tail_R/L`;
nose: `nose_nasion`, `nose_bridge_mid`, `nose_tip`, `nose_alar_R/L`, `nostril_bottom_R/L`, `nose_subnasale`;
mouth: `mouth_corner_R/L`, `cupid_bow_R/L`, `lip_upper_top_center`, `lip_seam_center`, `lip_lower_bottom_center`;
chin/jaw: `chin_pogonion`, `chin_menton`, `jaw_gonion_R/L`;
ears per side: `ear_top_R/L`, `ear_outer_R/L`, `ear_tragus_R/L`, `ear_lobe_R/L`.
(3/4 views omit the hidden ear: Jay TQ lacks all `*_L` ear points; Sunghoon TQ lacks all `*_R` ear points.)

**Side (42 points):**
`skull_top`, `skull_top_est`, `skull_front` (forehead skin contour), `skull_back`, `skull_back_est`, `hairline_center_est`, `hairline_temple`, `glabella`;
`brow_inner_upper`, `brow_inner_lower`, `brow_peak_upper`, `brow_peak_lower`, `brow_outer_upper`, `brow_outer_lower`, `brow_tail`;
`eye_center`, `eye_inner`, `eye_outer`, `eye_upper_lid`, `eye_lower_lid`;
`nose_nasion`, `nose_bridge_mid`, `nose_tip`, `nostril_anterior`, `nostril_posterior`, `nostril_top`, `nostril_bottom`, `nose_alar_base`, `nose_subnasale`;
`mouth_corner` (near side), `lip_upper_top_center`, `cupid_bow_center`, `lip_seam_center`, `lip_lower_bottom_center`;
`chin_pogonion`, `chin_menton`, `jaw_gonion`;
`ear_top`, `ear_outer`, `ear_tragus`, `ear_lobe`; `nape_hairline`.
(Inner/outer brow ends = toward nose / toward ear; the far-side mouth corner and far eye are occluded and not invented.)

**Back (17 points):**
`skull_top`, `skull_top_est`, `skull_left`, `skull_right`, `skull_left_est`, `skull_right_est`, `crown_center`, `occiput_center`,
`nape_hairline_center`, `nape_hairline_left`, `nape_hairline_right`, `ear_top_L`, `ear_outer_L`, `ear_lobe_L`, `ear_top_R`, `ear_outer_R`, `ear_lobe_R`.

## Occlusions and approximations per view

| View | Jay | Sunghoon |
|---|---|---|
| Front | Hair curtains cover both temples and outer brow ends; both ears partly hidden (tragus under hair, L ear behind earrings); `skull_*` are hair silhouette; `skull_*_est`, `hairline_temple_*`, `chin_pogonion` are projections | Crown covers vertex and upper hair (hair top taken where hair emerges below the crown rim at (478,205)); outer R brow tail under fringe; `ear_tragus_R/L` behind hair locks; `skull_*_est` projected |
| Threequarter | Far-side (L) ear hidden; right brow outer end under hair lock; far-side gonion on silhouette; `glabella` and `chin_pogonion` projected | Crown rim hides vertex (`skull_top` at tuft/crown junction (285,72)); far-side (R) ear hidden, R outer brow at face contour; far gonion on silhouette |
| Side | Fringe covers frontal hairline and parts of forehead/brow; a dangling strand crosses the profile edge at y≈340–390; far-side mouth corner and far eye hidden; `jaw_gonion`, `cupid_bow_center`, `skull_*_est` are projections | Crown hides vertex (visible hair top = front tuft (250,186)); fringe hides frontal hairline; high gold collar hides neck and the nape hairline (hair tips meet collar at ~(575,642)); `jaw_gonion`, `cupid_bow_center`, `skull_*_est` projected |
| Back | Hair strands over both ears; L lobe behind hoop earrings; Hairs asymmetrical silhouette | Crown covers top of head (only hair below its rim visible, top point at lower-right rim (452,214), vertex hidden); hair covers most of left ear; high collar hides central nape hairline; most back points are approximate |

## Key measurements (pixels; same 3× scale in all views)

### Front view — face design

| Metric | Jay | Sunghoon |
|---|---|---|
| Head bbox (hair incl.) [x0,y0,x1,y1] | [115, 68, 668, 697.6] | [266, 205, 736, 746.3] |
| Head height (hair top → menton) | 629.6 | 541.3 (crown-truncated top) |
| Head width (hair extremes) | 553.0 | 470.0 |
| Width / height | 0.88 | 0.87 |
| Estimated bony skull width (`skull_*_est`) | 446.0 | 395.0 |
| Face height (visible trichion → menton) | 457.6 (0.73 × head H) | 431.3 (0.80 × head H) |
| **Interocular (iris centre → iris centre)** | **166.7** | **149.6** |
| IOD / head height · head height / IOD | 0.26 · 3.78 | 0.28 · 3.62 |
| Eye width (outer→inner canthus), mean | 73.1 (R 72.6 / L 73.7) | 61.9 (R 62.0 / L 61.8) |
| Eye width / IOD | 0.44 | 0.41 |
| Eye aspect (lid height / width) | R 0.34, L 0.33 | R 0.35, L 0.34 |
| Intercanthal distance / IOD / eye width | 94.3 / 0.57 / 1.29 | 85.9 / 0.57 / 1.39 |
| Outer canthal distance | 238.6 | 208.4 |
| **Face thirds** (trichion→glabella : glabella→subnasale : subnasale→menton) | 135.7 : 171.0 : 150.9 = **29.7 : 37.4 : 33.0 %** | 127.4 : 160.5 : 143.4 = **29.5 : 37.2 : 33.3 %** |
| Lower face (subnasale→seam : seam→lower lip : lower lip→menton) | 48.3 : 25.9 : 76.8 = 32.0 : 17.2 : 50.9 % | 48.5 : 27.3 : 67.6 = 33.8 : 19.0 : 47.2 % |
| Philtrum · upper lip · lower lip | 32.6 · 15.7 · 25.9 | 29.9 · 18.6 · 27.3 |
| Mouth width (corner→corner) | 132.9 | 110.5 |
| Nose width (alar→alar) | 80.8 | 70.8 |
| Mouth / nose width | 1.64 | 1.56 |
| Mouth / IOD · nose / IOD | 0.80 · 0.48 | 0.74 · 0.47 |
| Nose length nasion→tip (front) | 104.9 | 104.4 |
| Brow length (R / L, lower contour) | 113.7 / 87.8 (L tail hidden) | 102.7 / 127.2 |
| Brow thickness at peak R / L | 22.1 / 25.1 | 18.1 / 15.0 |
| Brow-to-upper-lid gap R / L | 28.9 / 27.9 | 26.5 / 33.7 |
| Ear height front R / L | 120 (top estimated) / 135 | 130 / 134 |
| Facial midline x · iris offsets R/L | 393.5 · 84.0 / 82.7 | 501.0 · 75.0 / 74.6 |
| Mouth corner offsets R/L · vertical diff | 63.2 / 69.7 · 1.0 | 54.5 / 56.0 · 3.2 |

The face-thirds split is dominated by the middle third on both characters, but note the upper third starts at the **visible** skin apex; a real hairline under the fringe would raise the upper third by roughly 5–15 px (~1–2 % share).

### Side view — profile

| Metric | Jay (faces right) | Sunghoon (faces left) |
|---|---|---|
| Head bbox [x0,y0,x1,y1] | [68, 60, 616, 671] | [177, 186, 680, 726] |
| Head height (hair top → menton) | 611.0 (0.97 × front) | 540.0 (1.00 × front) |
| Head depth (back hair extreme → nose tip) | 548.0 (0.90 × head H) | 503.0 (0.93 × head H) |
| Back hair → forehead contour | 512.0 | 474.0 |
| Estimated bony depth (`skull_back_est` → `skull_front`) | 484.0 | 446.0 |
| Nasal projection (nasion → tip, horizontal) | 43.0 | 39.0 |
| Nasal projection / head depth · / nasion–tip height | 0.08 · 0.43 | 0.08 · 0.41 |
| Nose length along dorsum | 110.1 | 102.1 |
| Nasofrontal angle (glabella–nasion–tip) | 146.5° | 147.3° |
| Nasolabial angle (tip–subnasale–upper vermilion) | 129.6° | 112.5° |
| Facial convexity (glabella–subnasale–pogonion) | 162.0° | 170.3° |
| Upper lip vs subnasale (anterior +) | −2.0 (level) | +4.0 (ahead) |
| Pogonion vs subnasale | −28.0 (behind) | −23.0 |
| Pogonion vs upper vermilion top | −26.0 (behind) | −27.0 (behind) |
| Pogonion vs lower vermilion bottom | −2.0 | −11.0 |
| Ear height · width · H/W | 135.0 · 71.0 · 1.90 | 124.0 · 71.0 · 1.75 |
| Ear top relative to eye centre (y) | −31 (above) | −57 (above) |
| Nape hairline → menton (vertical) | 29 (hair ends just above chin level) | 84 (hair ends at collar) |

Jay's profile shows a strongly protruding, slightly upturned nose tip ahead of a recessed lip/chin line (nasolabial 130°); Sunghoon's nose is straighter with a smaller nasolabial angle (112°) and a straighter facial convexity (170°).

### Threequarter & back

| Metric | Jay | Sunghoon |
|---|---|---|
| TQ bbox | [95, 46, 643, 662] | [160, 72, 650, 632] |
| TQ head height · width | 616 · 548 | 560 · 490 |
| TQ / front head height | 0.98 | 1.03 |
| Projected IOD / front IOD | 147.1 / 0.88 → apparent yaw ≈ 28° | 138.0 / 0.92 → apparent yaw ≈ 23° |
| Near-eye width / far-eye width | 84.3 (R) / 62.6 (L) = 1.35 | 79.1 (L) / 55.1 (R) = 1.44 |
| TQ projected mouth width / front | 0.84 | 0.96 |
| Back bbox | [100, 84, 647, 688] | [69, 214, 545, 650] |
| Back hair width | 547 (0.99 × front width) | 476 (1.01 × front width) |
| Back hair top → central nape hairline | 604 (0.96 × front head H) | 436 (crown truncated) |
| Back ear outer-rim span | 454 | 428 |

TQ widths are foreshortened by the yaw; the near/far eye-width ratio and the IOD ratio give a practical yaw estimate. Use front + side values for metric work.

### Normalized ratios for 3D reconstruction

Divided by **head height (front, hair top → menton)** / by **interocular distance**:

| Quantity | Jay ÷ H | Jay ÷ IOD | Sunghoon ÷ H | Sunghoon ÷ IOD |
|---|---|---|---|---|
| Interocular | 0.265 | 1.00 | 0.276 | 1.00 |
| Eye width (mean) | 0.116 | 0.44 | 0.114 | 0.41 |
| Intercanthal | 0.150 | 0.57 | 0.159 | 0.57 |
| Outer canthal | 0.379 | 1.43 | 0.385 | 1.39 |
| Nose width (alar) | 0.128 | 0.48 | 0.131 | 0.47 |
| Nose length (nasion→tip) | 0.167 | 0.63 | 0.193 | 0.70 |
| Philtrum | 0.052 | 0.20 | 0.055 | 0.20 |
| Upper lip height | 0.025 | 0.09 | 0.034 | 0.12 |
| Lower lip height | 0.041 | 0.16 | 0.050 | 0.18 |
| Lower lip → menton | 0.122 | 0.46 | 0.125 | 0.45 |
| Subnasale → menton | 0.240 | 0.91 | 0.265 | 0.96 |
| Trichion → menton (face height) | 0.727 | 2.75 | 0.797 | 2.88 |
| Upper third (trichion→glabella) | 0.215 | 0.81 | 0.235 | 0.85 |
| Middle third (glabella→subnasale) | 0.272 | 1.03 | 0.297 | 1.07 |
| Mouth width | 0.211 | 0.80 | 0.204 | 0.74 |
| Brow length (mean) | 0.160 | 0.60 | 0.212 | 0.77 |
| Ear height (mean) | 0.202 | 0.76 | 0.244 | 0.88 |

Side-view proportions (÷ side head height): Jay — depth 0.90, back-hair→forehead 0.84, nasal projection 0.07, ear H 0.22 / W 0.12; Sunghoon — depth 0.93, back-hair→forehead 0.88, nasal projection 0.07, ear H 0.23 / W 0.13. Full lists for both `by_head_height` and `by_interocular` are in `derived_metrics.normalized`.

## Remaining uncertainties (be aware when using for fitting)

1. **Hair vs. skull.** All outer silhouettes (`skull_top/left/right/back`, `skull_front`) are hair boundaries. Bony skull points (`*_est`) are low-confidence visual estimates of hair thickness (~25–35 px), not measurements. Do not fit bone directly to the hair contour.
2. **Sunghoon's crown** hides the vertex in every view. His `skull_top` is the topmost *visible* hair (under the crown rim in front, front tuft in side, tuft/crown junction in 3/4 and back). His front `head_height_px` (541.3) and all head-height-normalized values are therefore lower-bound-based; the true vertex-to-chin height is larger (probably ~+20–35 px) and the upper third / face-height ratio correspondingly underestimated.
3. **Front `chin_pogonion`** is a projection of a 3D point; use side `chin_pogonion` for the projection and front only for symmetry/width. Same for `glabella` in 3/4 and side `cupid_bow_center`.
4. **Brows in profile** are soft-edged, partly behind the fringe, and labelled low/medium confidence; the 3/4 outer ends overlap hair locks.
5. **Side-view `jaw_gonion`** is a soft shadow-edge estimate (±8–12 px); `nose_alar_base`/`subnasale` are ±2–3 px on blurred edges. Side `chin_menton` is the lowest chin contour against background, with soft submental shading, so it can differ by a few pixels from a radiographically defined menton.
6. **Ears** on front/back views are partly occluded by hair, earrings (Jay's left ear has three hoops) and for Sunghoon by hair over the left ear; `ear_tragus` and `ear_lobe` are flagged accordingly. Side-view ear measurements (Jay 135×71 px, Sunghoon 124×71 px) are the reliable ones.
7. **Back view hairline** for Sunghoon lies at the gold collar; the anatomical nape hairline is hidden. His back-landmark set is mostly low confidence by design.
8. **3/4 view** is fully manual and subject to foreshortening; `apparent_yaw_deg` derived from IOD ratio assumes the same interocular as the front view.
9. **Left/right asymmetry is real** (slight, ~1–3 px for eyes/mouth corners). Do not average it away blindly; per-side points are stored separately.
