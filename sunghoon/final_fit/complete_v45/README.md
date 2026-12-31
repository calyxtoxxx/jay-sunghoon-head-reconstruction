# Sunghoon Complete V45 — bigger body relative to the head

Built on the V44 chain (V32 base → V41 in-place skin neck → V43 posture shift →
V44 puff/shoulder/head pass). V44's 6 % head shrink alone was too subtle; V45
scales the body itself up so the head/body ratio changes read clearly.

## V45 change

- **Body scaled ×1.08 in width and depth** (x, y about the body axis; z
  untouched so the feet stay on the floor, the head height and the collar fit
  are unchanged): torso, shoulders, arms, sleeves, legs and boots all get 8 %
  broader/deeper.
- **Scepter scaled with the body**: every scepter/star mesh is scaled ×1.08 in
  world x/y (vertex-level, so the `.back` sapphire star with its baked offset
  stays aligned with the gold frame and remains in the right hand).

## Preserved from earlier passes

- V44: puff sleeves slimmed, shoulders sloped/narrowed, head group scaled 0.94
  about the neck pivot (Skin ≥z1.42 blended, eyes/brows/lashes/teeth/gums/
  socket/hair/crown).
- V43: upper torso + shoulder girdle moved forward 5.5 cm onto the
  ear→shoulder→hip plumb line.
- V41: in-place Skin neck reshape (cervicomental slope, throat
  contour, SCM ridge, nape), coat-textured body stub removed, collar lowered
  to the neck base (V opening, cream lining, material kept).
- V32: 50 mm rigid head lowering, face likeness, hair, crown, costume.

## Validation

- Whole-figure front / side_left / side_right / back / threequarter + underside
  + neck closeups + clay renders regenerated; reference_vs_final sheet.
- Scepter star/frame/hand alignment confirmed in front and side renders.
- GLB export and re-import verified (68 meshes, Skin 37280 verts).

## Remaining limitations

- Fragmented TRELLIS sleeve/coat textures (red smears), collar atlas blotch.
- Hands small/stiff; arms keep the V32 pose.
