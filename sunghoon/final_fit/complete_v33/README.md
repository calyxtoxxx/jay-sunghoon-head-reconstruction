# Sunghoon Complete V33 — anatomical neck reconstruction

Deliverable for the Sunghoon neck fix. Built from the V32 master
(`sunghoon/final_fit/complete_v32/Sunghoon_Complete_V32.blend`) by replacing
the V32 separate `Neck_completion_tube_V32` primitive with an anatomically
shaped neck loft welded to the existing skin bottom boundary.

## What was wrong with the V32 neck

- The neck completion was a separate primitive tube (`Neck_completion_tube_V32`)
  with an independently generated surface, limited cross-section resolution,
  a tapered upper edge and its own material — it did not establish anatomical
  continuity with the head or body.
- Side view: the neck existed only as a thin front throat strip; the back of
  the neck below the hair was slab-thin/missing, so the collar showed through
  and the silhouette read as an open front strip rather than a complete neck.
- Visible defects: a small grey facet on the back side of the neck below the
  ear, and a faint grey texture patch on the front side of the collar.

## What was replaced / reconstructed

- Removed `Neck_completion_tube_V32` and its `Neck skin completion` material.
- Built `Neck_anatomical_V33`: a loft between the exact skin bottom boundary
  (welded vertex-for-vertex to the `Skin` mesh — zero gap, shared boundary
  loop) and a bottom ring that sits just inside the collar bottom edge so it
  is hidden by the collar.
- Top ring follows the actual skin bottom boundary per angle: front throat
  pit z≈1.339 r≈0.011; sides below ears z≈1.45–1.51 r≈0.05–0.074; nape/back
  z≈1.48–1.557 r≈0.06–0.084. Angular gaps in the back (above the collar,
  hidden by hair) are filled with a gentle synthetic dome.
- Bottom ring per angle: front throat r≈0.028 z≈z_top−0.025; sides r just
  inside the collar inner wall; back/nape widens to r≈0.165 z≈1.348, blending
  into the body's upper back/trapezius region (body surface r0.15–0.22 at
  z1.25–1.45).
- 6 longitudinal levels, smooth shading, auto-smooth 60°.

## How the new neck was integrated

- Welded to the skin bottom boundary loop (exact shared vertices, zero gap).
- Bottom ring tucked inside the collar bottom edge (clearance +8 mm, no
  outward overlap) so the collar hides the join.
- Bottom back ring sits at the body upper-back surface (body ray-cast
  proximity confirmed) for a continuous visual transition into the torso.
- Skin geometry is completely untouched (37280 verts, identical to V32).
- Head group position preserved: V32 rigid 50 mm lowering remains in place.
- Face, jaw, eyes, nose, mouth, hair, crown, costume proportions unchanged.
- The V32 short collar band (front V opening, cream lining, body material,
  general height) remains recognizable; only the neck below it changed.

## Materials and textures reused

- `Neck_anatomical_V33` uses the existing `Skin` material exactly (same node
  tree, same `sunghoon_skin_v3.png` 2560×1824 sRGB albedo, `occlusion-roughness`
  and `normal` maps) — no arbitrary RGB value, no separate skin material.
- UVs propagated from the skin boundary loop UVs down the loft, so the texture
  continues from the head skin onto the neck.
- Collar keeps its V32 material (`MAT_Sunghoon_TRELLIS2_PBR` + `Collar cream
  lining V32`).

## What was deliberately preserved

- V32 head group positioning incl. the 50 mm rigid translation.
- Facial geometry and likeness (skin verts bit-identical to V32).
- Hair silhouette, crown positioning, overall head scale.
- Costume construction and proportions.
- Collar front V opening, cream lining, general height, costume material.

## Validation checks performed

- Skin verts unchanged vs V32: 37280 verts, bit-identical.
- Neck top ring welded to skin bottom boundary: max distance 0.000000 m.
- Neck bottom ring inside collar hollow: clearance +8.0 mm, no overlap.
- Neck vs body/collar: sub-mm grazing contact only where neck meets collar
  (expected); no penetrating intersections.
- Bottom ring vs body surface: proximity confirmed at the back (trapezius
  blend into body upper back).
- GLB re-import verified: mesh, vertex counts, materials, images and the
  `Neck_anatomical_V33` object survive export.
- Renders produced: front, side_left, side_right, back, threequarter,
  underside, neck closeups (front/side/back), neck clay renders
  (front/side/back), reference_vs_final sheet.

## Remaining limitations

- Back of neck above collar top (z≈1.48–1.56) is covered by the back hair
  cap; synthetic dome fill there is not directly visible.
- Faint texture variations may remain on the collar atlas sampling at closeup
  (pre-existing V32 condition; not part of the neck reconstruction).
- Brooch is the original painted geometry; no gold collar trim added.