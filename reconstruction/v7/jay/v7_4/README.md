# reconstruction/v7/jay/v7_4 — Jay likeness integration (Milestone 03.4)

Branch `v7-jay-organic-blockout`. Started from `v7_3/jay_head_blockout_v7_3.blend`; v7.1 and v7.3 (all checkpoints) preserved untouched. **Visual acceptance remains PENDING.**

## Verdict
- **Priority 1 (eyes/orbit): constructed, expressive eyes + cleaner lids/brow.** New eye assemblies with real geometry: sclera (sphere with limbal opening), separate corneal dome, spherical-cap iris, pupil; converged 6° nasal gaze. 19 GUI strokes refined the upper-lid rim (less puffy/thick), fold→brow transition, lower lid/tear trough, canthi and reduced the heavy brow shelf/glabella. Side close-up shows the globe properly recessed behind brow/lids.
- **Priority 2 (proportions): corrected.** Ears pinned 40% toward the skull, 10% shorter, shifted 4 mm back; crown lowered, upper face/temples narrowed; brow projection reduced; alar flare reduced + dorsum convexity shaved + tip defined; jaw sides/chin slightly widened (less pointed lower face); cheeks smoothed/filled; upper/lower lip volume & cupid's bow reinforced; chin pad/mentolabial refined. Improved v7.1 profile preserved (see `review/final_profile_overlay.png`).
- **Priority 3 (hair blockout): built.** 55 editable mesh parts in collection `JAY_v74_Hair`: scalp-following cap + 54 swept, tapered lock ribbons — centre part, 6 crown/sweep volumes per side + part/top fills, curtain bangs (3 per side + inner wisps + forehead fill), temple/over-ear side layers, sideburns, rear mass and nape locks. Darker neutral clay. Reads as Jay's centre-parted, voluminous, layered hairstyle in front/TQ/side/back; it is a stylised lock blockout (thick leaf-like locks), not fibers.
- **Priority 4 (asymmetry):** 5 controlled asymmetric GUI strokes (X symmetry OFF), following the reference: subject-left (+X) outer brow slightly higher/arched, −X upper lid slightly lower (slightly narrower eye opening), +X mouth corner slightly lifted, +X cheekbone slightly fuller, brow-tail blend.
- **Priority 5 (topology/occlusion):** hidden old-socket boundary loops (90/40 per eye) **closed** (4 n-gon fill faces): body boundary loops are now only the neck cut (216) and the two natural palpebral margins (72 each); 0 non-manifold edges. Gaze-range occlusion test: 55 poses per eye (yaw ±25°, pitch ±15°): **0 eyeball-through-lid pokes**. Not production-rig-ready (collar triangles around orbit; eyelid shell deformation limits untested).

## Visual acceptance criteria — self-assessment
1. Constructed, expressive eyes (not blank spheres in thick rings): **YES, largely** — sclera/iris/pupil/cornea geometry + gaze; eyes read as real eyes; lid refinement basic but no longer thick rings.
2. More natural brow/eyelid relationship: **improved** (brow shelf reduced, lids thinner, fold defined).
3. Improved profile retained: **YES** (calibrated side overlay).
4. More accurate forehead/cheek/nose/chin/ear proportions: **improved** — ears much less prominent, cranium lower/narrower, brow lighter, nose refined, lower face less pinched; still a clay-level face.
5. Recognizable approximation of Jay's hairstyle: **YES as a blockout** — centre-parted voluminous layered hair with bangs/side/rear masses reads as the reference style; lock shapes are stylised.
6. Substantially closer to Jay in front/three-quarter: **clearly closer than v7.3** in structure and hairstyle; still a stylised clay character rather than a convincing Jay likeness.
7. Clean geometry without visible intersections/floating hair: **improved** — hair locks rooted on/inside the cap; no visible detached locks; some locks intersect each other by design (layering), bangs sit close over forehead; no eyeball pokes.

**Remaining biggest discrepancies:** hair locks read as thick "banana/leaf" ribbons (need finer layered locks / more natural flow, hairline at the part still shows small cap gaps); eyes are slightly wide/staring (iris size vs opening; upper lid could hood the iris a bit more); brow still soft; nose tip still rounded from three-quarter; cheek/jaw planes still softer than reference; face remains more symmetric than the reference illustration. No lashes/iris texture/hair fibers yet (per stage scope).

## Files (`reconstruction/v7/jay/v7_4/`)
- `jay_head_blockout_v7_4.blend` (= `checkpoints/v74_s3_final.blend`), `checkpoints/v74_s1_eyelids.blend`, `v74_s2_proportions.blend`, `v74_s3_final.blend`
- `renders/`: `p0_eyes_ears`, `s1_eyelids`, `h1/h2` (hair iterations), `final` (4 calibrated clay views), `final_hi` (3×), `hair2x` (2× framed), `topology/` (orbit 3× wires, hair 2× wires, full wire)
- `comparisons/final/` (framed side-by-side, 50% overlay, silhouette overlay, 4-view sheets, framing metrics — silhouettes fit the canvas)
- `review/`: `final_clay_4view.png`, `final_ref_vs_clay_4view.png`, `final_orbit_closeups.png`, `final_orbit_{front,threequarter,side}.png`, `final_profile_overlay.png`, `final_topology_orbit.png`, `final_hair_4view.png`, `final_topology_hair.png`, `before_after_v73_v74_4view.png`, `evolution_threequarter_strip.png`
- `screens/` (live GUI before/after), `logs/` (raw GUI logs s1/s2, `eye_parameters.json`, `verification_prep.json`, `verification.json`), `scripts/` (`prep_v74.py`, `build_eyes_v74.py`, `build_hair_v74.py`, `sculpt_s1_eyelids.py`, `sculpt_s2_proportions.py`, `render_v7_4.py`, `render_topology_v74.py`, `make_review_v74.py`, helpers)
- `DISCREPANCY_REPORT_v7_4.md`, `OPERATION_LOG_v7_4.md`

## Automated vs GUI
- Automated geometry construction (headless, deterministic): `prep_v74.py` (hidden-loop closure + ear pin/shrink), `build_eyes_v74.py` (sclera/cornea/iris/pupil meshes), `build_hair_v74.py` (cap + 54 lock meshes).
- Real GUI sculpting: 59 viewport strokes (57 mesh-changed, 2 logged misses) — s1: 19 (front 13 / TQ 6, all symmetric); s2: 40 (front 21 / side 7 / TQ 12; 35 symmetric + 5 asymmetric). Total 59; the eyes and hair are separate objects untouched by body sculpting.
