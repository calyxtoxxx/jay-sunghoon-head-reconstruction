# Sunghoon Complete V37 — anatomical neck reconstruction

Final neck reconstruction, built from `complete_v32/Sunghoon_Complete_V32.blend`.
Replaces V32's separate `Neck_completion_tube_V32` primitive with an
anatomically shaped neck surface that follows the existing skin bottom
boundary and tucks cleanly inside the collar without poking through it.

## What was wrong with the V32 neck

- `Neck_completion_tube_V32` was an independent primitive with its own
  material, limited resolution and a tapered top — no continuity with head or
  body.
- Side profile showed only a thin front throat strip; the back of the neck
  below the hair was slab-thin/incomplete, with a grey facet beneath the ear.

## What was reconstructed

- Removed `Neck_completion_tube_V32` and its `Neck skin completion` material.
- Built `Neck_anatomical_V37` (144 radial × 8 vertical levels, smooth shaded):
  - Top ring follows the skin's bottom boundary per angle, strongly smoothed
    to remove the ragged sawtooth edge and vertical flutes; back-center gap
    filled with a smooth curve hidden under the hair.
  - Bottom ring sits just inside the collar bottom edge (8 mm clearance).
  - Back half radius capped strictly inside the collar's rear wall so no
    neck geometry pokes through the purple collar in back or profile views.
  - Front throat narrows naturally (r≈0.012–0.028); sides below ears
    r≈0.05–0.07; nape r≤0.05 tapering to ≤0.028 inside the collar.

## Materials, texture and preserved elements

- Reuses the existing `Skin` material exactly (same `sunghoon_skin_v3.png`
  albedo + roughness + normal maps); UVs use a uniform front-throat skin
  sample so there are no seams or vertical stripes.
- `Skin` mesh untouched (37280 verts, bit-identical to V32).
- V32's 50 mm rigid head group lowering, face/jaw/eyes/nose/mouth, hair
  silhouette, crown, costume proportions, and the short collar band with front
  V opening and cream lining are all preserved.

## Validation

- Whole-model front, side_left, side_right, back and threequarter renders
  inspected together against the reference — no collar poke-through, no
  profile triangle, correct head-to-shoulder proportion.
- Underside, neck closeups (front/side/back) and neutral clay renders
  (front/side/back) + reference_vs_final sheet produced.
- GLB export and re-import verified with `Neck_anatomical_V37` present and
  `Skin` verts unchanged.

## Remaining limitations

- Two small pale skin wedges peek below the front collar hem beside the
  brooch (pre-existing in V32).
- Collar still uses the fragmented TRELLIS atlas texture (faint blotch at
  closeup); brooch is the original painted one.