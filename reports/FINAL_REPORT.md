# Jay & Sunghoon — v5 Reference-Driven Head Reconstruction

**Date:** 2026-12-25  
**Working directory:** F:\jayhooncse\character-production\blender-model  
**Status: FIRST-PASS CANDIDATES — LIKENESS GATE NOT PASSED — NOT RUNTIME-INTEGRATED**

Two new, independently built, editable Blender 5.3 head projects were produced from the approved Flow turnarounds using local tools only. They replace the previous procedural/mannequin approach with reference-measured sculpts, separate detailed facial geometry, and dense all-mesh hairstyles. The pipeline is reproducible, the deliverables are real, and the remaining gaps are documented honestly. **Neither head is declared artistically complete or approved**, and no existing runtime asset was overwritten.

> Geometric QA metrics below are relative trend indicators only. Silhouette IoU is inflated by best-fit scale/translation alignment; Canny edge F1 is naturally low for smooth clay against textured, haired references. They are not identity certification.

## 1. Outcome at a glance

| Character | Final editable project | Mean silhouette IoU (4 views) | Mean edge F1 | Front landmark QA (auto, IOD-normalized) | Status |
|---|---|---|---|---|---|
| Jay | <code>reconstruction/jay/jay_head_v5.blend</code> | 0.827 | 0.104 | mean 0.170 IOD / RMS 0.180 | WIP, not approved |
| Sunghoon | <code>reconstruction/sunghoon/sunghoon_head_v5.blend</code> | 0.820 | 0.173 | mean 0.184 IOD / RMS 0.186 | WIP, not approved |

What improved:
- No projected portraits, no fused shells, no Hunyuan. Every facial feature is modelled geometry with only procedural materials.
- Faces were individually measured and sculpted (different parameter sets, topology refinements, features, hair and accessories for each).
- Landmark datasets with 181 verified points per character across four views.
- A repeatable Blender + OpenCV iteration pipeline (clay render → overlay/edges/silhouette/landmark metrics → report).

What still fails the creative brief:
- Recognition is approximate. Both heads read as stylized young men with the right styling cues, not as faithful likenesses of the specific reference faces.
- Hair is the biggest gap: lofted lock meshes read as sculpted bundles/helmet shapes rather than natural strand-driven hair.
- Eyelid folds, lash detail, brow hair strokes, iris fibre detail and nose/lip micro-forms remain simplified.

## 2. Path and preservation note

At session start, the directive's expected <code>character-production/blender-model/model/...</code> paths did not exist. Prior work had been moved by an earlier process into <code>character-production/_scrapped-2026-12-24/</code> (including the prior <code>model/</code>, <code>blender-model/</code>, <code>baku-head/</code>, <code>v2/</code>, <code>tripo-heads/</code> etc.). We:
- created a fresh <code>blender-model/</code> working directory;
- copied the prior <code>model/</code> tree to <code>design-source/model/</code> (91 files hash-compared against originals, 0 mismatches) and left <code>_scrapped-2026-12-24</code> and runtime assets untouched;
- kept versioned backups of every new head revision under <code>backups/versions/</code>.

The original <code>jay.blend</code>/<code>sunghoon.blend</code> in <code>design-source/model/out/</code> are Flow-derived Hunyuan r384 reconstructions re-rigged for runtime, not the procedural scripts' outputs. The procedural scripts survive with only <code>out/*.blend1</code> backups. Earlier experimental head passes (V3/V4, baku-head, pixal3d) remain preserved in <code>_scrapped-2026-12-24</code>. See <code>reports/PHASE0_AUDIT.md</code> for the complete audit.

## 3. Environment (Phase 0)

- Blender 5.3.1 (commit 6dba84d904e6), bundled Python 3.13.13, numpy 2.3.4; engines EEVEE, Workbench, Cycles; RTX 5060 Ti (CUDA/OptiX) used by Cycles QA.
- MPFB 2.0.18 extension installed (full targets/rigs) — used only as an anatomical base/topology source, then sculpted.
- Existing FaceFit tool + virtualenv (Python 3.12; OpenCV 5.1, numpy 2.5.5, Pillow, SciPy, MediaPipe 1.5, onnxruntime) reused from <code>_scrapped.../pixal3d_work</code>. No system Python; no large installs.
- No ffmpeg/node on PATH required. No API image generation or reconstruction credits used.

## 4. Phase map

| Phase | Result | Where |
|---|---|---|
| 0 Environment + prior audit | Complete | <code>reports/PHASE0_AUDIT.md</code>, <code>phase0_audit.json</code>, <code>SOURCE_INTEGRITY.md</code>, <code>reconstruction/audit/</code> |
| 1 Reference extraction + landmarks | Complete | <code>references/views/{jay,sunghoon}/ref_head_*.png</code> (3× crops of the two authoritative turnarounds), <code>landmarks/{jay,sunghoon}.json</code> (181 pts each), <code>landmarks/manual_annotations.json</code>, <code>landmarks/extract_landmarks.py</code>, 16 overlays, <code>landmarks/README.md</code> |
| 2 Head silhouette reconstruction | First pass complete | Baked FaceFit/MPFB base; numpy sculpts for profile depth, chin/jaw, nose, lips, brow ridge, eye aperture, cheek, ear, neck; <code>reconstruction/jay/build_jay_v5.py</code>, <code>reconstruction/sunghoon/build_sunghoon_v5.py</code> |
| 3 Facial likeness | Partial — gate not passed | Procedural eyeballs/iris shader/catchlights, mesh brows/lashes, lip/blush/nostril material accents over geometry; clay and material previews; corrections listed in §7 |
| 4 Hair | First pass complete | All-mesh volume + lofted lock geometry: Jay <code>jay_hair.py</code>; Sunghoon <code>sunghoon_hair.py</code> (136 lock ribbons + optional crown) |
| 5 Automated comparison | Complete | <code>reconstruction/qa/render_views.py</code>, <code>compare.py</code>, <code>run_iteration.py</code>, <code>README.md</code>; runs under <code>reconstruction/qa/runs/</code> |
| 6 Quality gates | Not passed | Human review says stylized likeness remains short of reference; no approval claimed |
| 7 Second character | First pass built independently | <code>reconstruction/sunghoon/</code> + <code>NOTES.md</code>; not copied/rescaled from Jay |
| 8 Integration | Deliberately not done | Gate not passed; prior runtime and body/costume systems untouched |

## 5. Reference measurements (from <code>landmarks/{char}.json</code>)

| Metric | Jay | Sunghoon |
|---|---|---|
| Front head bbox W × H (px) | 553 × 629.6 | 470 × 541.3 (crown hides vertex) |
| Head width / height | 0.88 | 0.87 |
| Interocular (iris centres, px) | 166.7 | 149.6 |
| Interocular / head height | 0.265 | 0.276 |
| Eye width / IOD | 0.44 | 0.41 |
| Eye aspect R / L | 0.34 / 0.33 | 0.35 / 0.34 |
| Mouth width / IOD | 0.80 | 0.74 |
| Nose width / IOD | 0.48 | 0.47 |
| Face height (trichion–menton) / IOD | 2.75 | 2.88 |
| Face height / head height | 0.73 | 0.80 |
| Lower face (subnasale–menton) / IOD | 0.91 | 0.96 |
| Brow length / IOD | 0.60 | 0.77 |
| Ear height / IOD | 0.76 | 0.88 |
| Side head depth (hair-back to nose-tip) / side head height | 0.90 | 0.93 |
| Nasal projection / head depth | 0.08 | 0.08 |

Sunghoon's measured proportions are broader/fuller in the lower face, brows and ears and longer in face height than Jay's, which guided distinct sculpt choices. Confidence/occlusion notes: skull points are hair-outline estimates (bone hidden); crown hides Sunghoon's vertex; profile brow/gonion values are low/medium confidence. Full tables and caveats are in <code>landmarks/README.md</code>.

## 6. Final automated QA

**Jay — iteration 06** (<code>reconstruction/qa/runs/jay/iter_06</code>):

| View | Silhouette IoU | Canny edge F1 | Landmark error |
|---|---|---|---|
| front | 0.824 | 0.141 | mean 0.170 IOD / RMS 0.180 IOD (26.4 px) |
| three-quarter | 0.803 | 0.082 | reference-only landmarks |
| side (right) | 0.852 | 0.101 | reference-only landmarks |
| back | 0.828 | 0.092 | reference-only landmarks |
| **mean** | **0.827** | **0.104** | — |

Jay history: iter_01 0.840 IoU / 0.109 edge / n/a; iter_02 0.837 / 0.097 / 0.149 IOD; iter_03 0.832 / 0.107 / 0.154; iter_04 0.830 / 0.104 / 0.167; iter_05 0.830 / 0.104 / 0.169; iter_06 0.827 / 0.104 / 0.170. Perceived shape improved (slimmer jaw, less blocky chin, more open almond eyes, darker hair) while IoU stayed roughly flat because it is dominated by hair mass. Final Jay: 4,412 skin verts / 4,384 faces, 167 hair/cap objects, separate eyes/brows/lashes.

**Sunghoon — iteration 04** (<code>reconstruction/qa/runs/sunghoon/iter_04</code>):

| View | Silhouette IoU | Canny edge F1 | Landmark error |
|---|---|---|---|
| front | 0.809 | 0.181 | mean 0.184 IOD / RMS 0.186 IOD (24.3 px mean) |
| three-quarter | 0.824 | 0.175 | reference-only landmarks |
| side (left) | 0.832 | 0.178 | reference-only landmarks |
| back | 0.814 | 0.160 | reference-only landmarks |
| **mean** | **0.820** | **0.173** | — |

Sunghoon history: iter_01 0.809 / 0.142 / 0.136 IOD; iter_02 0.807 / 0.177 / 0.149; iter_03 0.820 / 0.174 / 0.186; iter_04 0.820 / 0.173 / 0.184. Final Sunghoon: 17,555 skin verts / 17,499 faces (one applied subdivision for detail), 137 hair objects, 59 crown objects, 2 eyes+2 catchlights, 2 brows, 4 lashes (207 mesh objects total).

Metric caveats: the QA landmark figure re-detects MediaPipe points on the **untextured clay render after silhouette alignment** and matches 26 reference points carrying MP indices. It is not the construction 2D fit (FaceFit refine: Jay 1.51% IOD, Sunghoon 2.12% IOD) and is inflated by hairline occlusion, stylization, and silhouette-vs-landmark alignment. Only front view has auto landmarks. Every iteration produces <code>contact_sheet.png</code> with reference, raw clay, 50% aligned overlay, Canny edges, and silhouette comparison, plus per-view sheets and metrics JSON.

## 7. Remaining visual discrepancies (summary; full lists in the two character files)

1. **Likeness gate not met.** Both heads are readable stylized characters with the right general styling, but not faithful individual portraits. Human visual approval is pending/not requested.
2. **Hair (largest gap).**
   - Jay: smooth lofted locks read as sculpted leaves/bunches; crown top is slightly double-lobed; lacks fine wispy strand breakup, irregular flyaway ends, softer flow, fuller side-profile back/top volume.
   - Sunghoon: cap + 136 lock ribbons read as a stylized helmet/bob with a regular chevron part; the asymmetric lifted quiff wave is underplayed, back is rounded rather than V-tapered, some temple/sideburn strands read as curls. Crown is a simplified geometric stand-in (gold band, 8 petal arches, pearls, gems; no filigree/fleur-de-lis detail) kept in a separate collection.
3. **Eyes/lids/brows.** No true double-eyelid fold/tarsal crease geometry, no caruncle/tear line; lashes are simple tapered ribbons; procedural iris lacks radial fibre texture/limbal nuance; brows are smooth dark ribbons without individual hair strokes and look applied in close-up.
4. **Nose/mouth.** Nose tip/alar crease/columella are softer and more generic than the reference; nostril openings are shallow indentations plus small material accents. Lips have volume and color masks but lack crisp vermilion border, cupid's bow micro-form and natural texture. Jay's subtle smirk and Sunghoon's soft pout are only approximated.
5. **Skin/cheek/jaw detail.** Smooth procedural skin; no pores/micro-normal or UV texture; cheekbone and jaw modelling remains smoother and softer than the references. Sunghoon's face reads slightly too lean/long through the lower cheeks versus the reference's soft oval; Jay's profile retains a somewhat heavier chin/neck junction.
6. **Neck/bust/topology/export.** Thick simple neck; bust is cut open at z≈1.275 (Sunghoon's bottom hole is capped); no shoulders, garments, guitar, earrings, scepter or doublet. MPFB vertex groups, UVs, rigs, shape keys and multires layers are not carried over. No GLB export, no armature/morphs, no runtime validation. Hair/crown remain many editable objects (Jay 167; Sunghoon 196 incl. crown), not game-optimized.
7. **Integration deliberately skipped.** Because the likeness gate is not passed, Phase 8 integration with existing bodies/costumes/rigs was not attempted; prior runtime models and assets were left untouched.

## 8. Constraint compliance

- Original designs preserved; faces not replaced by generic anime proportions; Hunyuan/fused shells not used.
- No projected reference images/textures as facial geometry substitutes. Skin shading uses only smooth procedural color masks (lips, blush, nostril/AO spots); clay QA ignores materials.
- No painted trick hides missing geometry: eyes/brows/lashes are mesh; nose dimples, lips, brow ridge, chin, cheek hollow, ears are sculpted vertices.
- Previous working models/sources preserved, versioned backups kept.
- No unrelated assets generated; no API credits spent.

## 9. Reproduce (from <code>F:\jayhooncse\character-production\blender-model</code>)

<pre>
# Rebuild both heads (stage1/2/3 + final head_v5.blend)
&amp; "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -P reconstruction\jay\build_jay_v5.py -- stage3
&amp; "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -P reconstruction\sunghoon\build_sunghoon_v5.py -- full

# QA clay turnaround + comparisons (creates next numbered iteration; add --blend explicitly to pin a file)
&amp; "F:\jayhooncse\character-production\_scrapped-2026-12-24\blender-model\pixal3d_work\facefit-venv\Scripts\python.exe" reconstruction\qa\run_iteration.py --char jay --blend reconstruction\jay\jay_head_v5.blend --views front,threequarter,side,back --compare-views front,threequarter,side,back --resolution 900 --samples 24
&amp; "F:\jayhooncse\character-production\_scrapped-2026-12-24\blender-model\pixal3d_work\facefit-venv\Scripts\python.exe" reconstruction\qa\run_iteration.py --char sunghoon --blend reconstruction\sunghoon\sunghoon_head_v5.blend --views front,threequarter,side,back --compare-views front,threequarter,side,back --resolution 900 --samples 24

# Beauty previews (Eevee material check)
&amp; "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -P reconstruction\shared\quick_studio.py -- --blend reconstruction\jay\jay_head_v5.blend --out reconstruction\jay\previews --tag jay_final_beauty --zcenter 1.455 --scale 0.40 --views front,threequarter,side,back --res 900 --samples 32

# Regenerate deliverable folder + manifest
&amp; "F:\jayhooncse\character-production\_scrapped-2026-12-24\blender-model\pixal3d_work\facefit-venv\Scripts\python.exe" reconstruction\assemble_deliverables.py
</pre>

## 10. Deliverables map

- <code>deliverables/jay/</code>, <code>deliverables/sunghoon/</code>: final .blend, four-view clay renders + sheet, material previews + sheet, QA contact sheet, per-view comparison artifacts, metrics JSON.
- <code>deliverables/landmarks/</code>: reference landmark JSONs, annotations, README, overlays.
- <code>deliverables/reports/</code>: this report, Phase 0 audit + JSON, source integrity, per-character discrepancy lists, Sunghoon worker notes.
- <code>deliverables/source/</code>: Jay/Sunghoon build + hair scripts, shared head library, QA pipeline scripts/README.
- Working tree: <code>reconstruction/</code>, <code>landmarks/</code>, <code>references/</code>, <code>backups/versions/</code>. Script/working copies and a manifest are in <code>deliverables/</code>.

## 11. Recommended next steps to actually pass the gate

1. Redesign hair with fewer, larger, hand-shaped sweeping curves plus many fine strand cards/tubes (not cards with alpha if strict mesh-only is required, then micro-tube strands) driven by front/side/back silhouette curves; for Sunghoon build a lifted asymmetric quiff and V-tapered nape; for Jay soften the double-lobed crown and add irregular side flicks.
2. Add sculpted upper-lid folds/tarsal creases, caruncles, lash clusters and brow hair-stroke geometry; improve iris shader with radial fibre noise/limbal ring.
3. Refine nose tip/alar wings/columella and lip vermilion border/cupid's bow using high-resolution profile overlays; compare side-view profiles numerically (not only silhouette IoU).
4. Add skin micro-detail and UV unwrap; carry MPFB vertex groups/UVs and build an armature + ARKit-style blendshapes after sculpt freeze.
5. Human review against the references at front/3/4/profile, then skin/export/rig and only then Phase 8 integration with the existing body/costume/runtime systems.
