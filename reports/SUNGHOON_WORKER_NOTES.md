# Sunghoon v5 head reconstruction — NOTES (first acceptable pass, NOT approved)

## Deliverables
- `build_sunghoon_v5.py` — runnable: `blender -b --factory-startup -P build_sunghoon_v5.py -- full` (or `stage1`/`stage2`/`stage3`).
  Produces `sunghoon_stage1.blend` (skin bust), `sunghoon_stage2.blend` (+ eyes/brows/lashes), `sunghoon_stage3.blend` (+ hair + crown) and final `sunghoon_head_v5.blend`.
- `sunghoon_hair.py` — hair volume cap + lock families + crown (imported by the build).
- `previews/`: `sunghoon_front_clay.png`, `sunghoon_threequarter_clay.png`, `sunghoon_side_clay.png`, `sunghoon_back_clay.png`
  (Workbench clay, 900², ortho scale 0.44, z-center 1.470); `sunghoon_front.png`, `sunghoon_threequarter.png`, `sunghoon_side.png`
  (+ bonus `sunghoon_back.png`) Eevee beauty; `compare_sheet.png` = 4 views × (reference crop | clay | beauty) made with cv2.
  Side/threequarter cameras are the ones that match the reference orientation (camera on character's left, face pointing left).
- Final blend collections (207 mesh objects total):
  - `SUNGHOON_v5_Head` (1): sculpted skin bust, z 1.2755..1.5330, clean horizontal cut at z = 1.2755 with the bottom hole capped.
  - `SUNGHOON_v5_Eyes` (4): 2 procedural eyeballs + 2 catchlights. Balls r = 0.0142 m at (±0.0295, −0.1212, 1.4308); iris angle 30.2°, pupil 9.0°, dark-brown iris with dark limbal ring, sclera #e2d9cf.
  - `SUNGHOON_v5_Brows` (2): thick straight dark-brown ribbon brows fitted on the skin BVH (inner x ±0.010, z ≈ 1.4456; mild peak z ≈ 1.4487–1.4491 near x ±0.034–0.040; outer end x ≈ ±0.0508; half-width up to 4.0 mm on the character's right brow, 3.5 mm on the left — slightly asymmetric like the photo).
  - `SUNGHOON_v5_Lashes` (4): upper + subtle outer-lower lash ribbons fitted to the eyelid rim on the skin BVH.
  - `SUNGHOON_v5_Hair` (137): scalp-cap hair volume (1795 verts / 1636 faces) + **136 lofted lock ribbons** (no cards, no alpha textures).
  - `SUNGHOON_v5_Crown` (59): optional, separate collection — elliptical gold band + 2 rim rings + 8 pointed arches with pearl tips, valley pearls, blue oval gems (band + arch base) and gold beads; tilted 10° toward +X and 5° back, resting on the hair (top ≈ z 1.62).

## What was done
1. Baked `reconstruction/facefit/sunghoon/state_sculpt_base.blend` (MPFB Human, 4412 verts / 4384 faces above z = 1.265) with `head_common.bake_mpfb_base`.
2. Reference measurements: calibrated the 478 MediaPipe landmarks of `ref_landmarks.json` to the base (0.389 mm/px; residuals mean 1.1 mm x / 0.5 mm z), and measured front traits from the image directly (brow extents by darkness scan, lip bounds by redness, hair/skin silhouette per row, eye luminance profiles) plus the side profile silhouette.
3. `deform_sunghoon()` (numpy, before subdivision; max 27.3 mm, mean 1.40 mm, 2780 verts moved > 0.5 mm):
   - **Back skull**: everything behind the ear plane compressed — occiput y_back from +0.051 → ≈ +0.024–0.025 (hair adds ~0.018 back, hair back y_max ≈ +0.042 on the cap).
   - **Mouth**: FaceFit's folded lip corners healed by local Laplacian smoothing; mouth narrowed ~17.5% in x (corners were ~5 mm too wide per side vs landmarks); fuller lower lip (+2.1 mm, +0.8 mm centre bulge), upper lip slightly forward with cupid's bow, philtrum, mentolabial sulcus.
   - **Jaw/chin**: soft widening of the lower cheek/jaw (+8% x in a band peaking at z ≈ 1.3525, fading by z 1.385) instead of a square block; modest chin projection (+2.8 mm) and slight chin-pad rounding.
   - **Cheeks**: cheek-apple push (+3.2 mm x / −1.2 mm y around z 1.400) and lower-cheek fullness — softer/fuller than Jay's lean midface; brow ridge shelf softened.
   - **Nose**: bridge fill, rounder and more projected tip (+4.6 mm, slightly lower), alar wings pulled in ~10%, wing-front definition, nostril indentations, columella, alar crease.
   - **Eyes**: apertures enlarged/rounded (x ×1.165 about ±0.0298; z compressed 12% and centred at 1.4313 for a rounder, more open eye), outer corners slightly upturned, inner canthus extended toward the bridge. Applied Subdivision (level 1, applied) → 17 555 verts / 17 499 faces, then a post-subdivision eye sculpt: the deep FaceFit socket pocket is collapsed to a hidden shell just behind the eyeball front (smooth y blend, lid rims untouched), so the eyeballs fill the openings with no socket tube / dark holes. Effective opening ≈ 23.2 × 9.8 mm.
   - **Ears**: protrusion −16% (anchored at |x| = 0.066), height ×0.86 and top lowered 4 mm (keeps ears visible, less protruding than the base).
4. Features built as separate geometry on the final subdivided skin BVH: eyeballs + catchlights, brows, upper/lower lash ribbons (analytic aperture ellipse), hair, crown.
5. Hair: a smooth skull-following **hair volume cap** (hairline z table: front 1.4955, temples dropping to sideburn 1.412 at 86°, rising above the ear to 1.448, nape 1.3535; thickness envelope tuned to the reference silhouette) is the under-layer; all locks are placed **relative to the cap surface** (radial shell around a head centre, so they always sit 2–9 mm proud of the volume). Families: QuiffL (6, big lifted viewer-left swoop from the part with flicked tips), QuiffR (6), QuiffOver (6 thin overlays), Top (18: front hairline → up over the pole → down the upper back, each staying on its own side of the centre part at x ≈ +0.005), BackOuter (11), BackMid (10), BackNape (9), BackSide (20, back-side quadrant cover), BackTop (6), Side (20), SideBehind (6), Sideburn (4 pointed strands in front of the ears), TempleFlick (4), WispF (3 thin strands falling on the forehead), Fly* (7 flyaways). One family (3rd temple flick) was removed because it curled around the ear.
   - Material: dark brown-black with warm brown highlights (`#100b09` → `#2c1f19`, rough 0.50).
   - Measured: cap z_max 1.5608, ±x 0.0948, y_max 0.0420; whole hair group bounds x[−0.105, +0.103], y[−0.142, +0.052], z[1.362, 1.566] (flick tips slightly exceed the 0.094–0.100 half-width target; top hair ≈ 1.566 vs target 1.565–1.572).
6. Materials: skin #c9977c (fair-warm, rough 0.47, sss 0.10, subtle noise tone variation) with an elliptical lip mask (#a65f58, line #63302c, cz 1.3670, rx 0.0230, rz 0.0106, corner lift) and soft cheek blush; brown noisy brow/lash shader (not pure black); procedural eye shader; hair shader; gold/gem/pearl crown shaders.
7. Previews rendered with the shared `quick_render.py` (Workbench) and `quick_studio.py` (Eevee); `compare_sheet.png` assembled with cv2 in the image python.

## What matches (as seen in previews / sheet)
- Overall concept and read: young East Asian male bust, fair skin, dark brown-black hair swept back/up off a fully exposed forehead, short tapered back, gold crown resting on top; identifiable against `ref_head_*` at thumbnail size.
- Front hairline height/centre part position, forehead exposure, side volume reaching ±0.095 around z 1.47–1.50, top ≈ 1.566, ears visible, hair back depth ≈ 0.042, neck/nape hair ends ≈ 1.36.
- Face proportions inherited from FaceFit + corrections: cheekbones/jaw widths, narrowed corrected mouth, fuller lips with defined Cupid's bow and clear rose lip colour, thicker straight low brows (inner ends lower, mild outer-third peak), rounder/larger eyes than the base with immediate eyeball fill, slimmer alae and more projected rounder nose tip, softer cheeks than Jay.
- Crown silhouette in front/3q: tilted band, 8 pearl-tipped points, blue gems, pearls on the valleys; separate collection so the face is judgeable without it.

## Remaining gaps (honest)
1. **Hair still looks like a stylized helmet, not the reference's loose swept-back style.** The Top locks fan out as a regular chevron/fishbone pattern from a hard centre part, and the layered ribbons show leaf-like overlaps, especially at the front and temples. The reference has a bigger asymmetric viewer-left quiff wave, a softer right sweep, pointed flicks at the temples and a clear V-taper at the nape; ours is a rounded bob-like mass at the back (see compare_sheet row 4). Sideburn/temple locks near the ears read as round curls in some views. Lock geometry would need a redesign (fewer, larger, more curved sweeping locks + better root blending) to move beyond "first pass".
2. **Eye region is simplified.** Because the MPFB base has no real eyelid anatomy around a separate eyeball, the lids are just the base rims wrapping the spheres: there is no true double-eyelid fold, no caruncle and only a thin ribbon lash line. In beauty renders the eyes look smaller/harder and a little staring compared with the reference's large soft double-lidded eyes; brow ribbons read as clean dark bars rather than feathered brow hair.
3. **Face sculpt is still close to the smooth generic MPFB head.** Nose tip in profile is a little too pointed, nostril wings and philtrum are simplified, cheeks lack the reference's soft apple/infraorbital modelling, the jaw-to-neck/chin underside is heavy, and skin is a plain procedural shader (no pore/texture detail). The crown arches are simple triangular petals (not baroque curved arches) and the crown is more upright and uniform than the reference.
- These are the top gaps; none of this should be treated as approved likeness — it is a reference-driven skeleton with the right proportions, colours and hair/crown massing that now needs a modelling/lookdev pass on hair flow, eyelids/brows and nose/cheek micro-forms.

## Notes on files / repo hygiene
- Temp analysis scripts are in `_work/`; `_alt/`, `sunghoon_hair_fallback.py` and `_alt_build.py` were created by another concurrent worker touching this folder during the session (a fallback hair experiment, clearly worse — pineapple-like cap with jester-spike arches; it is NOT imported by `build_sunghoon_v5.py`). `sunghoon_hair_fallback.py` can be deleted.
- During that concurrent edit the hair envelope constants were briefly changed by the other worker; final `sunghoon_hair.py` / `sunghoon_head_v5.blend` (01:05) are the primary version described above.
- The shared QA iteration script was not run by me; `previews/compare_sheet.png` is the visual evidence delivered.
