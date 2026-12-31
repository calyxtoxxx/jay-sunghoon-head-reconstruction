# Sunghoon Complete V46 — material/texture recovery on V45 geometry

Built on the approved V45 baseline (commit `b341542`). **Geometry is untouched**:
world-space vertex fingerprints (hash of all mesh vertex coordinates, before vs
after) match for every mesh object — see `audit/v46_build_report.json`.

## What changed (materials/textures only)

- **Sleeve/coat red smears** — `scripts/repair_texture.mjs` (Node, decode/repair/
  re-encode PNG) shifts only pure-red pixels (hue < 25°, saturation > 0.5,
  value > 110) toward pink/blush with a 3×3 non-flagged-neighbor blend:
  **14,780 px** changed, PSNR 51.8 dB vs the source atlas, global means
  unchanged. Gold (hue ~40+) and purple/magenta (hue > 270°) are untouched.
  Result: `textures/Sunghoon_BaseColor_Graded_V46.png`.
- **Collar blotch** — `scripts/paint_collar_rect.mjs` repaints the collar
  TRELLIS UV rect (48×50 px, UV 0.302–0.326 × 0.334–0.357) to a consistent
  purple gradient (55, 7, 47), removing the greenish outlier pixels that
  interpolated into the patch. The cream lining material is untextured
  (0.80, 0.72, 0.57), so it was already cream; UVs were left unchanged.
- **Skin (waxy fix)** — unlinked Principled inputs only: Subsurface Weight
  0 → 0.18, Radius (1.0, 0.22, 0.11), Scale 0.01, Specular IOR Level
  0.5 → 0.38. Texture-linked Base Color / Roughness / Normal / Metallic
  untouched.
- **Body material** — Specular IOR Level 0.5 → 0.45, Subsurface Weight 0.
- No geometry, pose, hand, scepter, collar position or UV changes (except
  none). Hands/pose remain reserved for V47.

## Validation

- Fingerprints: all mesh hashes match V45 (`audit/v46_build_report.json`).
- GLB re-import: 68 meshes, Skin 37280 verts (`scripts/verify_glb.js`).
- Renders: V46 `renders/` (front/threequarter/side/back 900×1400, plus
  face_front/neck_front 900×900) and V45 saved-camera renders in `audit/`
  (`v45_*_savedcam.png`, `v45_*_900.png`), same cameras/lighting/settings.
  Saved-camera diffs: back 1.38 %, side 2.33 %, threequarter 2.85 %,
  front 2.66 % (PSNR ~59–62 dB); face_front 13.7 % and neck_front 26.8 %
  changed pixels (subsurface acting on skin in close-ups, MAE < 0.5).
  Note: the stored `complete_v45/renders/` were made with transient
  session-only camera transforms; the `audit/` saved-camera renders are the
  true identical-camera before/after set.
- Audit: `audit/audit.json` (objects/materials/images/UV stats/fingerprints),
  `audit/sleeve_bounds.json`, `audit/texture_repair_report.json`,
  `scripts/audit_sunghoon_v46_materials.js`.

## Remaining limitations

- Texture repair is conservative by design (pure-red pixels only); deeper
  TRELLIS fragmentation remains, and the sleeves still rely on the original
  atlas — a full re-bake is a separate pass.
- Hands small/stiff; arms keep the V32 pose (reserved for V47).
