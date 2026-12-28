# Material & texture correction report — Polish 02

## Material structure: unchanged
- `MAT_FACE_SOURCE_HEADCROWN_RETEXTURED` on `FACE_FLOW_TRELLIS2_SWAPPED_HEAD`: same Principled BSDF graph, roughness/metallic mask `Image_1.001` untouched; only the packed base-colour image is replaced (datablock name kept `SUNGHOON_RECOVERY_SKIN_ATLAS`, content = Polish 02 atlas 4096² JPEG q91 4:4:4, 4,619,764 B).
- `MAT_SKIN_NECK_CLEAN`, `MAT_SUNGHOON_REMAKE_BODY_PROJECTED_PBR`, `Image_0`, `Image_1`, `Image_1.001`, `Image_2`: unchanged.
- UV layers unchanged (`UVMap`).

## Localized atlas patches (on top of the Polish atlas, not a full re-bake)
| Patch | Polygons | Texels written | What |
|---|---|---|---|
| P1 collar lining fabric | 2,430 (8 wing islands) | 191,673 | Cream lining gradient (shadow 0.36,0.315,0.275 → lit 0.80,0.735,0.655 by z over 1.383–1.412 m) with soft irregular pleat folds; replaces flat white + blue-bleed stripes |
| P2 forehead/hairline ramp | 5,689 (skin polys z > 1.490 m within 4.5 mm of non-plated polys) | 225,261 | Per-texel barycentric blend from plate skin to the original warm forehead / hair-root texels (0..4.5 mm ramp); removes rectangular staircase |
Total overwritten 416,934 texels ≈ 2.5 % of 4096². The remaining texels are the Polish atlas (itself 88.87 % 2× upscaled original atlas + 11.13 % Polish skin bake) re-encoded JPEG q91 — not bit-preserved. Script: `scripts/patch_atlas.py`, `scripts/set_atlas.py`; before/after PNGs in `reports/atlas_polish_before_patch.png` / `atlas_polish02_after_patch.png`.
