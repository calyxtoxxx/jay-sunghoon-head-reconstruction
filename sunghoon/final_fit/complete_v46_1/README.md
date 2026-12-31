# Sunghoon Complete V46.1 — region-aware texture reconstruction

Built on the approved V46 baseline (commit `d06b89d`). **Geometry is frozen**: world-space vertex fingerprints match V46 for every mesh object, and no pose/hand/scepter/collar geometry was changed.

## What actually changed

### Sleeves
The original TRELLIS2 UV layout scatters sleeve triangles across the entire atlas, so a color-only atlas filter cannot reliably repair the sleeves. V46.1 instead:

1. Classified the puff-sleeve faces by world-space position (left/right, z 1.05–1.36, |x| > 0.14).
2. Created a dedicated `SleeveUV` layer via Smart UV Project.
3. Transferred the original packed base-color and ORM textures into a dedicated 2048×2048 sleeve texture by UV-aware rasterization.
4. Detected warm red/orange streak pixels inside the sleeve texture (hue 5–34°, saturation > 0.30, value > 0.18) and reconstructed them from nearest clean fabric pixels within the same UV patch, with a local blend. Gold (hue 34–55°) was preserved.

**Sleeve pixels repaired: 28,582** (232 connected anomaly regions). After repair, only 407 warm pixels remain in the sleeve texture.

### Collar
The collar uses `MAT_Sunghoon_TRELLIS2_PBR` and samples a tiny atlas rect (u 0.302–0.326, v 0.334–0.357). The V46 repaint was not applied because the packed image was stale. V46.1:

- Extracted the packed V46 source texture.
- Repainted the collar rect (614–671, 1310–1367) to a clean purple gradient sampled from surrounding purple fabric, with a feathered edge.
- Loaded the repaired atlas as a new image datablock and packed it, so the render actually uses the repaired pixels.

**Collar pixels corrected: 3,364.**

### Coat / embroidery
The coat shares the same atlas. V46.1 built a non-sleeve costume UV mask and reconstructed warm red/orange streak pixels (hue 8–32°, saturation > 0.32, value > 0.18) from nearest clean fabric within the coat mask, preserving gold (hue 34–55°).

**Coat pixels reconstructed: 26,048** across 1,702 connected anomaly regions. Gold pixels preserved: 16,266.

### Face / skin
The skin material uses `sunghoon_skin_v3.png` for base color, `occlusion-roughness` for roughness, and `normal` for normal. V46.1 refined the unlinked Principled inputs:

- Subsurface Weight 0.18 → 0.22
- Subsurface Radius (1.0, 0.22, 0.11) → (1.0, 0.24, 0.12)
- Subsurface Scale 0.01 → 0.012
- Specular IOR Level 0.38 → 0.28
- Normal Map Strength 1.0 → 1.15

No base-color, roughness, or normal image textures were replaced.

## Verification

- **Geometry fingerprints:** all mesh vertex hashes match V46 (`audit/v461_build_report.json`).
- **GLB re-import:** 68 meshes, Skin 37,280 verts, sleeve material assignment preserved (`scripts/verify_glb_v46_1.js`).
- **Before/after renders:** `renders/comparison_sleeves.png`, `comparison_collar.png`, `comparison_coat.png`, `comparison_face.png`, `comparison_full.png`.
- **UV inspection:** `renders/uv_inspection.png` (sleeve UV mask, coat UV mask, sleeve anomaly overlay, sleeve texture coverage).
- **Collar UV diagnostic:** `audit/collar_uv_diagnostic_texture.png` and `audit/collar_uv_diagnostic_render.png`.

## Reproducible build

Run `scripts/run_v46_1.ps1`. It orchestrates the Blender/ba scripts and Node texture tools in order: dump faces → make sleeve UVs → extract packed textures → build masks → transfer sleeve textures → repair sleeve/coat/collar → build/save/export → render comparisons.

Dependencies: `ba` (Blender 5.3 via Baku), Node.js 24+.

## Remaining limitations

- The sleeve texture is reconstructed from the original scattered UV data, so some fine detail is still limited by the source atlas.
- The coat repair is conservative and region-masked; deeper TRELLIS fragmentation may need a separate re-bake pass.
- Hands/pose remain reserved for V47.
