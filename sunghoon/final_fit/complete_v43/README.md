# Sunghoon Complete V43 — postural alignment fix (torso/shoulder girdle forward)

Built on V41 (`Sunghoon_Complete_V41.blend` chain from V32). V43 adds the
sagittal posture correction after which the neck, shoulders and back line up
on the anatomical plumb line.

## Research basis (human standing stature)

- Neutral standing sagittal alignment: a plumb line passes through the
  **external auditory meatus (ear canal) → acromion (shoulder) → slightly
  posterior to the hip joint → slightly anterior to the knee → lateral
  malleolus** (Kendall standard; Hasegawa 2017: acoustic meati offset from
  gravity line ≈ 0.0 cm; hip axis 1.4 cm anterior).
- Thoracic kyphosis apex T7 sits ~5 cm posterior to the gravity line; normal
  craniovertebral angle 47–55°; cervical lordosis 30–50°, thoracic kyphosis
  20–50°.

## Measured defect in V41

- Ear plumb line at y ≈ +0.006.
- Upper-torso centre at z 1.30–1.36 was +0.048…+0.061 (≈ 5 cm behind the ear
  line) and shoulders at +0.067…+0.079 (≈ 7 cm behind) — the whole upper
  torso and shoulder girdle were sheared posteriorly (pushed-back back and
  shoulders, hunched look). Hips/knees/ankles were correctly on the plumb
  line (y ≈ −0.004…−0.008).

## Fix (V43)

- Posterior upper torso + shoulder girdle shifted forward with a smooth
  falloff: Δy = −0.055 · smoothstep(1.02→1.30 in z) · smoothstep(0.005→0.045
  in y) on `Body_TRELLIS2_Costume`; chest front (y < 0.005), hips, legs and
  head/neck untouched.
- Result: torso centre at z 1.36 ≈ +0.006 (on ear plumb), shoulders ≈ +0.024
  (≈1.8 cm behind ear plumb ≈ anatomical acromion position), back surface at
  z 1.30–1.36 ≈ +0.12 (≈11.6 cm behind ear plumb ≈ normal thoracic skin
  position), straight upright back line from shoulders to hips.
- Keeps all V41 neck work: in-place Skin neck reshape (cervicomental slope,
  thyroid contour, SCM, nape), body stub removed, collar at neck base.

## Preserved

- V32's 50 mm head lowering, face (Skin verts ≥ 1.505 bit-identical), hair,
  crown, brooch/placket, costume construction.

## Validation

- Whole-figure front, side_left, side_right, back, threequarter + underside,
  neck closeups, clay renders, reference_vs_final sheet.
- Posture probe confirms ear/shoulder/hip/knee/ankle alignment on plumb line.
- GLB export and re-import verified.

## Remaining limitations

- Collar atlas blotch and stylized larynx bump at closeup remain.
- Arms keep their relaxed bent pose (V32 scepter hand placement unchanged).
