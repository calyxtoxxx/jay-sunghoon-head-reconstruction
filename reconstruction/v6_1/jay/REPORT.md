# Jay — V6.1 custom facial topology prototype v1

## Status: **visual acceptance NOT passed. Prototype only, no human approval.**

This milestone stops treating the MPFB mesh as the final face. It builds a **new voxel-remeshed quad face shell** from a custom-sculpted volume guide and adds **new explicit loop geometry** for eyelids, lips and nostrils, plus 3D brow/lash/iris geometry. The deliverable is editable and the topology approach is real, but the visual result is still a stylised, uncanny prototype, **not a convincing Jay likeness**. See “Remaining defects” below.

## Files

- <code>jay_face_topology_v1.blend</code> — final editable prototype (17.7 MB). Collections: JAY_v61_Face, Eyelids, Eyes, Mouth, Nose, Brows, Lashes, Guides (hidden).
- <code>scripts/build_jay_master.py</code> — guide sculpt, guide repair, clean voxel quad shell, neck clean cut.
- <code>scripts/build_jay_face_v1.py</code> — full facial feature/loop geometry builder.
- <code>scripts/render_v61.py</code> — fixed calibrated-camera Workbench renderer (MATERIAL = sculpt/clay with feature materials; <code>--mono</code> = single-colour clay).
- <code>renders/final/</code> — mandatory checkpoints: four-view clay, reference comparison sheet (reference | render | 50% overlay ×4 views), individual overlays, eyes close-up, nose/mouth close-up, three-quarter eye close-up, monochrome four-view sheet.
- <code>renders/iter11/</code> — final raw calibrated front/three-quarter/side/back renders; <code>renders/closeup_src/</code> — 2× source renders used for close-ups.
- <code>topology_meta.json</code>, <code>work/master_meta.json</code> — object/inventory metadata.

## What is custom (not the MPFB mesh)

1. **Guide volume only:** <code>reconstruction/v6/optimization/work/jay_final_ffd.npz</code> (v6 FFD skin) is deformed by a custom sculpt pass (cheekbone, buccal hollow, jaw/goinion, chin cleft/projection, brow ridge, philtrum, flattened guide lip mound), cleaned (weld, normals, hole fill, triangulate) and voxel-remeshed at 1.2–1.6 mm into a **new ~164k-quad shell**. No MPFB vertices/edges/faces or topology survive in the final face shell.
2. **Eye/mouth/nostril windows** are cut into that shell and replaced by:
   - **Eyelids:** explicit radial quad patches, 63 angular columns × 12 radial contour loops per eye (lid margin loop, lid-thickness crest, upper double-eyelid groove + soft fold ridge, orbital blend ring). Geometry conforms around separate eyeballs (R=13.7 mm) with real lid volume/thickness.
   - **Lips:** explicit perioral quad-loop patch, 66 angular columns × 14 radial loops (2 rolled inner wet-lip rows, margin, lip crest/vermilion bulge, tuck-under ring). Upper/lower heights from Jay's landmark proportions (upper ≈5.6 mm, lower ≈10.5 mm, mouth half-width ≈23 mm), cupid's bow, corner-lift smile curve, volumetric bulge.
   - **Nostrils:** radial quad bowl loops (36 angular × 8 rings), outer rings skin, inner recessed cavity rings dark, cut windows beneath.
   - **Eyes:** separate eyeball spheres + **iris and pupil as spherical-cap geometry** + catchlight beads.
   - **Brows:** solid tapered brow pad + 680 3D hair strands per side fitted to the brow curve.
   - **Lashes:** 38 curved upper lash strands per eye.
   - **Dentition:** upper teeth strip + two small fang tips + mouth cavity behind the lip loops.
3. **Render mode:** clay checkpoints use Workbench MATERIAL colours (skin = neutral clay; lip = slightly darker clay; brows/eyes/iris/pupil/cavity keep non-textured material colours so identity/geometry can be evaluated without painted textures). A pure single-colour mono clay pass is also included.

## What improved over v6

- New face topology shell + explicit quad-loop patches around both eyes, mouth and nostrils instead of carrying MPFB edge flow.
- Real volumetric upper/lower eyelids around eyeballs (no sphere-as-eyelid substitute), visible double-eyelid groove, lid margin loops and lash strands.
- Separate iris/pupil caps make eye direction and expression readable without texture.
- Full upper+lower lip loop surface (an earlier bug with radial origin created only upper lip + black opening; fixed) with a closed mouth seam, cupid's bow and smile curve.
- 3D eyebrows with pads + strand geometry give a stronger masculine brow line.
- Cheekbone/buccal hollow/jaw/chin adjustments on the guide plus cleaner skull smoothing.

## Remaining defects (critical visual review)

1. **Overall cannot be called recognizable Jay.** The result reads as a stylised/cartoonish mannequin with strong brows and large eyes; Jay's specific subtle facial character, expression and refined styling are not achieved. Human visual acceptance is **not passed**.
2. **Face shell is still lumpy/faceted** (voxel-block silhouette in places on forehead, temples, cheeks and neck; large pores of topology). QuadriFlow in Blender 5.3.1 refused this voxel shell (CANCELLED: not manifold/consistent normals) even after cleanup/normal repair/decimation; UNSUBDIV produced a triangle-heavy mesh and was discarded. So the base shell is dense voxel quads, not a clean animation retopology; only the added loop patches have clean hand-designed edge loops. A real retopology pass (manual or external local retopo) is still required.
3. **Lower eyelids read as separate pads/flaps** under the eyes; the orbital patch rim is visible in close-up. Eyeballs are a bit too exposed/staring; upper-lid fold and canthal shape do not match Jay's narrower, sharper almond eyes. Lash strands look like spikes/sticks.
4. **Brows are too thick, straight and dark**, look like blocks above the eyes and sit slightly too high; hair stroke direction is too uniform. Reference brows are thick but more naturally arched/tapered.
5. **Nostrils are misplaced/shaped wrong.** The dark openings appear as two round/leaf-shaped marks on the front of the nose instead of oblique openings under the alar wings; alar wing volume is under-defined and the nose tip/bridge remain soft/generic. Nostril cuts + bowl need to move to the underside/lateral alar base and be elongated.
6. **Mouth/lips:** the closed smile curve is present but lips are flat/thin in profile, with visible row/ribbing artefacts from the radial patch and no convincing vermilion border/cupid's bow in clay. Corners/lip projection, philtrum and chin relationship need further sculpting. Teeth/fangs are essentially hidden in the closed mouth.
7. **Face proportions:** face is still too wide/round and long-oval; jawline lacks Jay's lean, crisp mandibular line; cheekbones/hollows too subtle; ears have helper-hole artefacts inside; neck cut still shows a jagged seam line.
8. **Materials:** real procedural skin/eye material preview has not been refined; clay-with-colour is used for evaluation. Workbench MATERIAL mode is not a final render pipeline.
9. No scalp hair (per instruction), no Sunghoon work, no runtime/rig/UV/GLB. V6 files were not modified (the temporary v6 renderer tweak was reverted before commit).

## Mandatory checkpoints reproduced

From repository root:

    blender -b --factory-startup -P reconstruction/v6_1/jay/scripts/build_jay_master.py
    blender -b --factory-startup -P reconstruction/v6_1/jay/scripts/build_jay_face_v1.py
    blender -b --factory-startup -P reconstruction/v6_1/jay/scripts/render_v61.py -- --blend reconstruction/v6_1/jay/jay_face_topology_v1.blend --char jay --out reconstruction/v6_1/jay/renders/iter11 --tag jay_v61 --views front,threequarter,side,back --mode clay

Close-ups are crops of a 2× calibrated front/three-quarter render in <code>renders/closeup_src/</code>.

## Verdict

- Could this be considered a successful topology prototype? **Partially:** custom shell + explicit loop patches + volumetric features exist and are editable.
- Does it pass strict visual acceptance (recognisable Jay, coherent all views, constructed lids/nose/lips, preserves proportions without textures)? **No.** Do not proceed to Sunghoon or hair until this prototype is revised.
