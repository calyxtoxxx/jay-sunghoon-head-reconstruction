# Jay v5 — status, measurements, and remaining visual discrepancies

## Honest status

**Likeness gate: NOT PASSED / human approval pending.** Jay v5 is a reference-driven first-pass reconstruction built as real geometry (sculpted MPFB/FaceFit base + separate eyes, brows, lashes, layered lofted hair). It is **not** a finished, portfolio-grade likeness. The technical pipeline works and every iteration improved geometry and silhouette alignment, but artistic recognition still falls short of the approved Flow turnaround.

No projected portrait/texture is used. No fused image-to-3D shell, no Hunyuan, no image textures on the face. The only material masks are smooth procedural shader tints for lips, blush, and nostril/AO accents; clay renders judge the geometry separately.

## What was built

| File | Purpose |
|---|---|
| `reconstruction/jay/jay_head_v5.blend` | Final editable Blender project (collections JAY_v5_Head/Eyes/Brows/Lashes/Hair) |
| `reconstruction/jay/build_jay_v5.py` | Reproducible build script from `reconstruction/facefit/jay/state_sculpt_base.blend` (run with `blender -b --factory-startup -P build_jay_v5.py -- stage3`) |
| `reconstruction/jay/jay_hair.py` | Hair cap + 167 lofted lock/wisp ribbon meshes |
| `reconstruction/jay/jay_stage1/2/3.blend` | Iteration checkpoints (stage1 macro sculpt; stage2 + eyes/brows/lashes; stage3 + hair) |
| `backups/versions/jay_head_v5_r1..r5.blend` | Versioned backups; original prior models remain untouched under `design-source/model` and `_scrapped-2026-12-24` |
| `reconstruction/qa/runs/jay/iter_06/` | Final automated render + comparison iteration |
| `reconstruction/jay/previews/` | Clay and Eevee beauty previews, zoom crops, comparison sheets |

## Source base and landmarks

- Baked from `reconstruction/facefit/jay/state_sculpt_base.blend` (FaceFit/MPFB 2.0.18, 2D landmark RMS 1.51% IOD after RBF refine; not a likeness by itself).
- Reference measurements: `landmarks/jay.json` (front/three-quarter/side/back, 63/59/42/17 points), annotated overlays in `landmarks/overlays/jay_*`.
- Key reference proportions (from landmarks): head height 629.6 px, width 553 px, W/H 0.88; outer-canthal IOD 238.6 px; interocular/head height 0.26; eye width/IOD 0.44; eye aspect 0.34 (R) / 0.33 (L); mouth width/IOD 0.80; nose width/IOD 0.48; face height (trichion–menton)/head height 0.73; profile head depth/height 0.90.
- Landmark-derived profile facts guided sculpting: reduced back-of-skull depth (~20 mm compressed behind y=0), stronger chin projection, nose bridge projection, brow ridge, cheek hollow, lower-face taper, ear size reduction, slimmer neck.

## Final automated metrics (QA iteration 06; geometric only, NOT artistic approval)

See `reconstruction/qa/runs/jay/iter_06/metrics.json`.

| View | Silhouette IoU | Canny edge F1 | Landmark error |
|---|---|---|---|
| front | 0.824 | 0.141 | mean 0.170 IOD (RMS 0.180 IOD; 26.4 px) from MediaPipe re-detect on the clay render |
| three-quarter | 0.803 | 0.082 | reference-only landmarks |
| side (right) | 0.852 | 0.101 | reference-only landmarks |
| back | 0.828 | 0.092 | reference-only landmarks |
| **mean** | **0.827** | **0.104** | — |

- QA caveat (from the pipeline README): silhouette IoU is inflated by best scale+translation alignment and measures head-like mass overlap, not likeness; edge F1 is naturally low for smooth clay against textured, haired reference images. Treat them as relative iteration trends alongside the contact sheets only.
- The QA landmark figure uses MediaPipe auto-detection on the **clay render after silhouette alignment** and compares mapped auto facemesh points. It is much larger than the construction fit error (1.51% IOD) because (a) the alignment is silhouette-based rather than landmark-based, (b) hair hides parts of the forehead/brows, and (c) the stylised clay render is not detected at identical positions. Report both honestly; neither is a likeness proof.
- Earlier documented iterations: iter_01 mean IoU 0.840/edge 0.109/landmark n/a; iter_02 0.837/0.097/0.149 IOD; iter_03 0.832/0.107/0.154; iter_05 0.830/0.104/0.169; iter_06 0.827/0.104/0.170. Metrics are flat-to-slightly-down while human-judged shape/expression improved (slimmer jaw, less blocky chin, more open almond eyes); silhouette IoU is dominated by hair mass.

## Remaining visual discrepancies (ranked)

1. **Overall likeness is still stylized/generic, not a faithful portrait.** The model reads as a stylized East Asian young man with Jay's hairstyle and styling cues, but the bone structure and soft-tissue detail do not yet carry a strong individual likeness.
2. **Hair is the largest gap.** Lofted ribbon locks read as smooth sculpted leaves/bunches; fine strand breakup, natural wispiness, irregular flyaway ends, and soft specular sheen of the reference are missing. The crown top is slightly double-lobed with a mild top-centre pinch/top-knot look; temple/side layers end more bluntly than the reference's flicks; side profile lacks the reference's back-top volume; back layers are parallel and spiky at the bottom.
3. **Eyes/lids.** Almond aperture and canthal lift are closer, but eyes are still less open/lively than reference; upper-lid crease (double eyelid fold) is not modelled as a distinct fold; lashes are simple tapered ribbons; iris is a procedural radial ramp without radial fibre texture/a prominent limbal ring; there is no tear-line/wetline geometry.
4. **Brows.** Thick dark ribbons sit on the brow ridge but lack hair-stroke direction; outer tails are slightly too uniform/symmetric and can look applied rather than grown.
5. **Nose.** Tip is still a little bulbous; nostril openings are shallow dimples plus shaded spots rather than deep, crisp openings; alar crease/wing definition and columella are soft compared with the reference.
6. **Mouth/lips.** Lip volume, cupid's bow and vermilion border are smoother/subtler than the reference; the mouth-corner smirk is modest; lip color is a smooth procedural mask (not a UV texture) and lacks micro-detail.
7. **Face shape.** Final version slimmed the lower face and jaw; it is still slightly softer/rounder in the cheeks and less chiselled at the zygomatic arch/jawline than the reference. Chin is now firm but its bottom is simpler. Ears are simplified (no earrings/piercings).
8. **Neck / bust.** Neck is slightly thicker than reference; bust cut at z=1.275 leaves an open bottom and no shoulders/body, no armature or shape keys.
9. **Production topology.** MPFB quad head topology is preserved at the skin level, but vertex groups/UVs/shape keys/rig are not carried into the final head; no multires sculpt layer. Hair is 167 separate mesh objects (editable, not joined/welded). No GLB export or runtime integration was attempted because the likeness gate is not passed.
10. **No body/costume integration, rigging, morphs or runtime validation** for v5. Existing working runtime assets were deliberately left untouched.
