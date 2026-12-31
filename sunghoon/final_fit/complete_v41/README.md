# Sunghoon Complete V41 — anatomical neck (in-place skin reshape + collar at neck base)

Built from `complete_v32/Sunghoon_Complete_V32.blend`. Unlike V33-V38 (which
layered a separate neck shell around the head), V41 reshapes the **Skin mesh's
own neck in place**, so the neck is the same continuous surface as the jaw —
no seam under the chin — and places the collar at the base of the neck as
clothing.

## What was wrong before

- V32: collar top at jaw level (z≈1.48), thin ragged Skin neck slab (1–2 cm
  deep), crude coat-textured body stub (r≈0.04, up to z≈1.49) hidden inside
  the collar. Side profile showed no neck.
- V33–V37: separate neck lofts either poked through the collar or were shrunk
  inside it — profile had no cervical anatomy.
- V38: separate cylinder with a visible jaw seam and flat plate covering the
  brooch.

## What V41 does

1. **Skin neck reshaped in place** (verts below z 1.505 only; face/jaw ≥1.505
   untouched): cross-sections expanded from the thin slab into anatomical
   neck sections — taut submental slope from the chin, subtle larynx/thyroid
   contour, anterior slope back into the suprasternal notch, lateral
   sternocleidomastoid ridge (mastoid → sternoclavicular), and a rounded nape.
2. **Ragged back-bottom Skin boundary smoothed** (below hair; 170 verts) —
   removes the sawtooth/flutes.
3. **Body's crude coat-textured neck stub removed** (660 verts, z>1.43,
   r<0.06) — it was a leftover primitive hidden by the old collar height and
   is replaced by the real neck.
4. **Collar lowered to the neck base** (Δz −0.040 → z 1.348–1.440) and
   widened (x×1.05, front ×1.28, back ×1.85) to wrap the reshaped neck —
   keeps its V opening, cream lining and costume material.

## Preserved

- V32's 50 mm rigid head group lowering.
- Facial geometry (all Skin verts ≥ z 1.505 bit-identical to V32).
- Hair, crown, costume proportions, brooch/placket visible at the collar V.

## Validation

- Whole-figure front, side_left, side_right, back, threequarter rendered and
  inspected: visible natural neck length (~4–5 cm above collar in profile),
  proper cervicomental slope, no turkey-throat fold, no giraffe cylinder,
  collar at neck base, nape clean, brooch visible.
- Underside, neck closeups (front/side/back) and neutral clay renders
  (front/side/back) + reference_vs_final sheet.
- GLB export and re-import verified.

## Remaining limitations

- Subtle larynx bump is modest stylization; collar top back corners slightly
  visible beside the nape at closeup.
- Collar still carries the fragmented TRELLIS atlas texture (faint blotch at
  closeup); brooch remains the original painted one.
