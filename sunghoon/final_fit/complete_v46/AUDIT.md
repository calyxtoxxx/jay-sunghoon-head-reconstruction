# V46 material/texture audit

Source: `complete_v45/Sunghoon_Complete_V45.blend` (83 objects). Full data:
`audit/audit.json`.

## Findings

- `Body_TRELLIS2_Costume` — 61,243 verts / 121,746 polys, one material
  `MAT_Sunghoon_TRELLIS2_PBR`, one UV layer `UVMap` (365,238 loops, full
  0–1 range). Base Color from `Sunghoon_BaseColor_Graded.png` (2048×2048);
  Metallic/Roughness from `Image_1` channels.
- `Collar_stand_V32_neckfix` — 1,152 verts / 1,152 polys, two materials
  (`MAT_Sunghoon_TRELLIS2_PBR` 648 polys, `Collar cream lining V32` 504
  polys) sharing one tiny UV rect (0.302–0.326 × 0.334–0.357). Rect pixel
  stats before repair: mean (52, 6, 45) with green outliers (g max 136) —
  the greenish blotch source. Lining material is untextured cream
  (0.80, 0.72, 0.57), roughness 0.85.
- `Skin` — 37,280 verts / 73,840 polys, material `Skin`: Base Color from
  `sunghoon_skin_v3.png`, Roughness from `occlusion-roughness` green,
  Normal from `normal`; Subsurface Weight was 0, Specular IOR Level 0.5
  (waxy). Adjusted unlinked inputs only.
- Sleeve UVs are scattered across the whole atlas (sampled bounds ≈ 0–1
  for every body region), so sleeve repair is color-based, not rect-based.

## Repairs (measured)

| Target | Method | Measured effect |
|---|---|---|
| Red smears | hue<25° / sat>0.5 / value>110 → pink shift + neighbor blend | 14,780 px, PSNR 51.8 dB |
| Collar rect | purple gradient repaint, feathered edge | rect mean (52, 6, 45) → (55, 7, 47), g median 4 → 7 |
| Skin | subsurface 0.18, specular IOR 0.38 | face/neck close-up diffs, MAE < 0.5 |
| Body | specular IOR 0.45 | full-view diffs 1.4–2.9 % |

Geometry fingerprints before/after: identical (`audit/v46_build_report.json`).
