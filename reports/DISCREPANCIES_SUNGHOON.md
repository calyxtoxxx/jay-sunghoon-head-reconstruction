# Sunghoon v5 — status, measurements, and remaining visual discrepancies

## Honest status

**Likeness gate: NOT PASSED / human approval pending.** Sunghoon v5 is an independently built, reference-driven first-pass reconstruction: a sculpted MPFB/FaceFit base, separate eyeballs, brows and lashes, an all-mesh layered swept-back hairstyle and an optional constructed gold crown. It is **not** a finished likeness of the approved Flow turnaround. The model has Sunghoon's costume/royal cues (swept-up dark hair, fuller lips, straight thick brows, pearl-and-sapphire crown) and reasonable silhouette overlap in QA, but it still reads as a stylized mannequin rather than a faithful portrait.

No projected textures, no fused image-to-3D shell, no Hunyuan. The face is geometry; lips/blush are smooth procedural material masks only and are ignored in clay QA.

## What was built

| File | Purpose |
|---|---|
| `reconstruction/sunghoon/sunghoon_head_v5.blend` | Final editable Blender project; collections SUNGHOON_v5_Head / Eyes / Brows / Lashes / Hair / Crown |
| `reconstruction/sunghoon/build_sunghoon_v5.py` | Reproducible builder from `reconstruction/facefit/sunghoon/state_sculpt_base.blend` (`blender -b --factory-startup -P build_sunghoon_v5.py -- stage3`) |
| `reconstruction/sunghoon/sunghoon_hair.py` | All-mesh hair volume (scalp-cap + 136 lofted lock ribbons) and optional 59-object crown with pearls/gems; final blend has 207 mesh objects across 6 collections |
| `reconstruction/sunghoon/sunghoon_stage1/2/3.blend` | Stage checkpoints (sculpt; + face features; + hair/crown = final) |
| `backups/versions/sunghoon_head_v5_agent_r1.blend`, `sunghoon_hair_agent.py` etc. | Versioned backups; previous models untouched |
| `reconstruction/qa/runs/sunghoon/iter_*/ ` | Archived QA iterations (clay renders, overlays, edges, silhouettes, metrics) |
| `reconstruction/sunghoon/previews/` | Clay + Eevee beauty previews |

Jay and Sunghoon are separate meshes, separate sculpt parameter sets, separate hair designs and separate feature placements; no head was copied or rescaled to make the other.

## Reference measurements

`landmarks/sunghoon.json` (181 points across 4 views; annotated overlays in `landmarks/overlays/sunghoon_*`). Key front ratios: head width/height 0.87; interocular/head height 0.276; eye width/IOD 0.41; eye aspect 0.35/0.34; mouth width/IOD 0.74; face height (trichion–menton)/head height 0.80; side head depth/head height 0.93; head width/height shares Sunghoon's broader, longer face than Jay (face height/IOD 2.88 vs Jay 2.75; lower-face subnasale–menton/IOD 0.96 vs 0.91; brow length/IOD 0.77 vs 0.60; mouth width/IOD 0.74 vs 0.80; ear height/IOD 0.88 vs 0.76). The crown hides the vertex, so height-normalized figures are lower bounds.

## Final automated metrics (QA iteration 04; geometric only, NOT artistic approval)

See `reconstruction/qa/runs/sunghoon/iter_04/metrics.json`.

| View | Silhouette IoU | Canny edge F1 | Landmark error |
|---|---|---|---|
| front | 0.809 | 0.181 | mean 0.184 IOD / RMS 0.186 IOD (24.3 px mean) from MediaPipe re-detect on the clay render |
| three-quarter | 0.824 | 0.175 | reference-only landmarks |
| side (left) | 0.832 | 0.178 | reference-only landmarks |
| back | 0.814 | 0.160 | reference-only landmarks |
| **mean** | **0.820** | **0.173** | — |

Earlier iterations: iter_01 mean IoU 0.809 / edge 0.142 / landmark 0.136 IOD; iter_02 0.807 / 0.177 / 0.149; iter_03 0.820 / 0.174 / 0.186; iter_04 0.820 / 0.173 / 0.184. QA caveats: silhouette IoU is inflated by best scale+translation alignment; edge F1 is low for smooth clay; landmark error re-detects MediaPipe points on the untextured clay after silhouette alignment and compares 26 auto points, so it is not directly comparable to the construction fit (FaceFit 2D refine 2.12% IOD).

## Remaining visual discrepancies (ranked)

1. **Likeness is only approximate.** The face still reads as a stylized generic young man; Sunghoon's specific soft full cheeks, jaw taper, eye expressions and nose/lip character are not yet captured precisely.
2. **Hair is the biggest gap.** Hair is real mesh (cap + 136 lofted lock ribbons) with a centre-parted swept-back direction and fuller volume, but it still reads as a heavy stylized helmet / bob. The Top locks fan into a regular chevron/fishbone pattern from a hard centre part; the big asymmetric quiff wave is underplayed; lock overlaps look leaf/feather-like; the back is rounded rather than V-tapered at the nape; some sideburn/temple strands read as curls near the ears. The reference has a loose swept-up quiff, softer side waves, and natural strand breakup.
3. **Crown.** The optional crown (59 mesh objects; separate collection so the face can be judged without it) is a simplified geometric stand-in: elliptical gold band, two rim rings, 8 pointed petal arches with pearl tips/valley pearls, blue cabochons and gold beads. It lacks the reference's open filigree scrollwork, pointed fleur-de-lis crests, precise pearl/gem pattern and metallic micro-detail; its arches are more upright/uniform than the tilted baroque reference.
4. **Eyes/brows.** Eyeballs use the same procedural iris approach as Jay (brown radial shader + catchlight). Apertures are somewhat rounder than Jay but lack Sunghoon's clear double-eyelid fold, lash thickness/curve, iris fibre detail and warm lively expression. Brows are thick ribbons sitting close to the eyes, lacking individual hair strokes and finer tapering.
5. **Nose/mouth.** Straight nose and fuller rose lips are present, but the nose tip/wings are soft and the lips lack crisp vermilion border/cupid's bow and subtle asymmetry; lip color is a smooth material mask.
6. **Cheeks/jaw/chin.** Current sculpt is slightly too lean/long through the lower cheeks compared with the reference's softer, fuller oval; cheek and jaw silhouette can still be refined.
7. **Neck/bust.** Neck is thick and simple; bust cut at z≈1.2755 leaves an open bottom edge; no shoulders, costume, scepter or body.
8. **Topology/rig/export.** The build applies one level of subdivision to the sculpt for detail (17,555 skin verts / 17,499 faces vs Jay's 4,412/4,384); vertex groups/UVs/rig/shape keys are not carried into the final head; no armature or facial morphs; no GLB/runtime export. With 207 mesh objects (137 hair, 59 crown) the asset is editable but not production-optimized or joined.
9. **Runtime/integration not attempted** because the likeness gate is not passed. Prior working runtime models were not modified.
