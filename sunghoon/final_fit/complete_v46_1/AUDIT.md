# V46.1 material/texture audit

## Source
- Starting blend: `complete_v46/Sunghoon_Complete_V46.blend`
- Packed source textures extracted to `textures/source/`

## Findings
- `Body_TRELLIS2_Costume`: 61,243 verts / 121,746 polys, one material, UVs scattered across the whole atlas.
- `Collar_stand_V32_neckfix`: 1,152 verts / 1,152 polys, two materials sharing one tiny UV rect (u 0.302–0.326, v 0.334–0.357).
- `Skin`: 37,280 verts / 73,840 polys, base color `sunghoon_skin_v3.png`, roughness `occlusion-roughness`, normal `normal`.

## Repair measurements
| Target | Method | Pixels / regions |
|---|---|---|
| Sleeves | Dedicated SleeveUV + UV transfer + nearest-fabric inpainting | 28,582 px / 232 regions |
| Collar | Feathered purple rect repaint + repack | 3,364 px |
| Coat | UV-masked warm-streak inpainting | 26,048 px / 1,702 regions |
| Skin | Subsurface/specular/normal refinement | shader-only |

## Validation
- Geometry fingerprints match V46 for every mesh.
- GLB re-import: 68 meshes, Skin 37,280 verts, sleeve faces 40,178.
- Before/after comparison sheets in `renders/`.
