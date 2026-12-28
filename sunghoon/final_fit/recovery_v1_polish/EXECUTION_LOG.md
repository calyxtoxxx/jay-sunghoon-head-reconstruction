# Recovery V1 Polish — execution log

All work done on branch `recovery/sunghoon-face-v1-polish` (base `c2caaf2` = Recovery V1). Recovery V1 folder and the original
source blend were never written to (hashes re-verified at the end: V1 blend `F616…C93B`, V1 GLB `7E8E…D889B`, source `FB81…E20F`).

## Tools actually used
Blender 5.3.1 (headless, Python API: bmesh free, BVHTree ray casting / visibility probing, EEVEE renders, glTF export, data hashes),
Python 3.12 venv (numpy, scipy, opencv, Pillow, MediaPipe landmarks from V1 stage), git / GitHub CLI. Working dirs: `F:/jhcse/recovery_work`
(V1 pipeline) and `F:/jhcse/recovery_work/polish` (this pass). No destructive global mesh operation was applied to the delivered master.

## 1. Inspection (what was actually wrong in Recovery V1)
- Custom close-up render rig (12 views: front, temples, ears 3/4 + side + back, jaw, neck) on the V1 master + identical clay renders.
- V1 defects catalogued: pale crinkled "fan curl" ribbons in front of both ears; sawtooth pale/dark hairline at temples; rectangular
  ear-box beige fill over the relief around the ears; brown under-lobe wash; soft ear; black blobs under the ears; jagged torn edge under the chin.
- BVH ray probes proved the pale ribbons are small relief shells (islands 16-271 polys) standing 2-5 mm off the cheek; the relief wraps
  from the temple hairline down in front of the ear (stylised sideburn curls), and the surrounding relief behind them is crinkled hair root.

## 2. Attempts (kept / reverted)
| Step | Change | Outcome |
|---|---|---|
| p1a | recolour 469 small pale "curl" islands dark + two-sided feathering (skin<->hair band) | curls darkened but pale halos on hair edges; flat beige fill on relief around ears -> rejected |
| p2a | **geometry experiment**: delete 469 curl islands (15,419 polys) + bake without them + ear-island domain | ribbons gone, but ray probes returned MISS inside the fan area: grey blocky holes = interior/backfaces exposed (the fan bridges a real gap) -> **reverted** (final master keeps all geometry) |
| p3a | no deletion; hair-colour plate for all small relief shells in temple/ear-front band (936 islands / 29,164 polys), ear-island domain from tight silhouette raycast, one-sided feathering toward original colours | pale ribbons now dark sideburn curls; ear surrounded by original dark relief; no grey holes |
| p3b | feather target near hair changed to dark hair colour | dark smudges under ears/neck (hair-fade radius 6 mm too wide) -> refined |
| p3c | hair-fade limited to z > 1.465 m, radius 3.5 mm | smudges gone; black under-ear blobs remained (pure-black original polygons) |
| p4a | black under-jaw shells -> skin, island-bbox filter | black slivers remained where islands extended outside the filter -> broadened |
| p4b | black under-jaw shells -> skin, per-polygon rule (2,884 polys) | under-ear black blobs gone; maroon flecks and black dots visible on neck close-ups |
| p4c/p4d | predominantly-skin islands (>=80% skin) get their garbage-texel polygons overwritten (507 polys, incl. maroon/black flecks) | neck/jaw close-ups clean (`qc/closeups/FLK_*.jpg`) -> **locked as Polish** |
| plates | side plate: ellipse (734,443,29,39) drops under-lobe shadow wash, ear unsharp mask, hair plate export | cleaner ear surround, slightly crisper ear |

## 3. Final build
- Final atlas `polish/bake/atlas_polish_rgb.png` -> JPEG q91 4:4:4 `SUNGHOON_POLISH_SKIN_ATLAS.jpg` (4,628,413 B).
- Master built from the untouched source blend + new atlas only (`make_blend.py`), then `finalize_blend2.py` -> 88,111,375 B,
  SHA-256 `F19483008D15E2869E76485EB2E1A015DDF79A9B9C4C0D605C865EB7D3D411B4`. No geometry, UV, material or other image change.
- GLB exported from that exact master -> 80,078,172 B, SHA-256 `C82A093DC2665A36F835DC8D0FB6EA061FF0A84E3D9D88B60345BE3D98AED484`.
- Independent re-import: head 699,822 tris, body 607,057 tris, neck 476 tris, same 3 materials, 5 embedded images, QC renders match.
- Comparisons rendered with identical rigs from the delivered V1 blend and the Polish master.

## 4. What improved (seen in `comparisons/`)
- Ear front / sideburn: pale torn ribbons -> dark sideburn curls hugging the ear; ear surrounded by dark hair relief instead of a beige cutout.
- Temples/hairline: hard sawtooth replaced by a soft fade from skin into dark hair; no pale halo; dark fringe/strands preserved.
- Ear: cleaner contour, no dark wash blob below the lobe, slightly crisper detail.
- Jaw/neck: torn under-chin edge softened; black under-ear blobs, maroon flecks and black dots removed; collar wedges/gold-purple collar/black braids untouched.
- Facial features (eyes, brows, nose, mouth, expression) unchanged (same closeup plate and geometry).

## 5. Remaining defects (honest)
- Ear is still soft (low-res approved side photo); a few thin pale slivers at lower curl tips / relief edges in extreme close-up.
- Left ear/cheek still uses the approved right-profile plate mirrored.
- Garment pieces (white inner-collar wedges, collar shards, braids) remain original geometry/texture by design.
- Profile silhouette remains the Flow silhouette, slightly fuller than `side.jpg`.
- Atlas not bit-preserved: 11.13% texels re-baked (skin/side/ear/hair-plate zones) and JPEG compressed; the rest is the 2x upscaled original atlas.
