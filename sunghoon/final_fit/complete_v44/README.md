# Sunghoon Complete V44 — proportions pass on top of V43

Built on the V43 chain (V32 base + V41 in-place skin neck reshape + V43 posture
fix). V44 addresses the doll-like proportions seen against the reference
full-body sheet.

## Measured proportion gaps (V43 front vs reference front at equal height)

- **Puff sleeves / shoulders**: model puff outer edge reached ±0.288 m from
  centreline against a ±0.15 m torso (balloon arms, boxy horizontal shoulder
  tips). Reference puff is slimmer with a soft shoulder slope.
- **Head size**: model head (crown top→chin) ≈ 0.165 of figure height vs
  ≈ 0.155 in reference (~6 % oversized).

## V44 changes

1. **Puff sleeves slimmed**: body verts z 1.05–1.42 with |x| > 0.145 pulled in
   radially — outer edge limited to 0.145 + (|x|−0.145)·0.76 (up to 24 %
   reduction at the widest point), y-depth compressed 16 % about the arm axis.
2. **Shoulder slope**: outer shoulder tips (|x| 0.10–0.22, z 1.26–1.36)
   narrowed 5 % and dropped 20 mm → natural sloped shoulder line instead of
   square tips.
3. **Head scaled 0.94** about the neck pivot (0, −0.011, 1.475): all head
   parts — Eyes, Eyebrows, Eyelashes, Teeth, Gums, Socket, both hair meshes,
   Crown (via `Tilted crown` empty: location rescaled + scale ×0.94), and
   Skin above z 1.42 with smooth blend into the neck — so the face/neck
   remain one continuous surface and the chin stays attached.

## Preserved

- V43 posture alignment (ear→shoulder→hip plumb line), V41 neck reshape
  (cervicomental slope, SCM, nape, collar at neck base), V32 50 mm head
  lowering, face likeness, hair/crown/costume materials, brooch/placket.

## Validation

- Equal-height side-by-side front sheet vs reference: head ratio, sleeve
  volume and shoulder slope now close to reference.
- Whole-figure front / side_left / side_right / back / threequarter +
  underside + neck closeups + clay renders regenerated.
- GLB export and re-import verified (Skin verts unchanged 37280).

## Remaining limitations

- Sleeves keep the fragmented TRELLIS pink/red smear texture.
- Hands still small/stiff; arms keep the V32 pose; collar atlas blotch.
