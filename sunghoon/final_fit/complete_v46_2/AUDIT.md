# V46.2 audit — final integrated master

**Overall verdict: PASS.** Geometry remains frozen at V46/V45, original UV data is intact, all four material repairs are present in one master, and the GLB passes fresh-process re-import validation. Visual QC found no new defect; residual pre-existing issues are listed below.

## Source integrity

- Integrated source: `sunghoon/final_fit/complete_v46_1/Sunghoon_Complete_V46_1.blend`
- Source SHA-256 before / after build: `e598d36ffaa127a4ac46b91dc39cbde1bc9dc8d224c699d8ea8cb3bd5ad338c0`
- Source changed during build: **false**
- V45/V46/V46.1 and every `work/` blend: not saved, not modified
- Stage Two UV cache source hash: `983864016766e86c24283208717f273fedf49a35cb580bdfb8ab277789125564`
- No git add/commit/push was performed.

## Geometry / transform freeze — PASS

`audit/geometry_fingerprints.json` compares quantized vertex coordinates, polygon topology, polygon vertex indices and world transforms for every object.

| Comparison | Objects | Matched | Mismatched | Missing |
|---|---:|---:|---:|---:|
| V46.2 vs V46 | 83 | 83 | 0 | 0 |
| V46.2 vs V46.1 | 83 | 83 | 0 | 0 |
| V46.2 vs V45 | 83 | 83 | 0 | 0 |
| V46.1 vs V46 | 83 | 83 | 0 | 0 |

Verdict in report: **PASS**. `Body_TRELLIS2_Costume`: 61,243 vertices / 121,746 polygons. Scene object count remains 83.

## Original UVs — PASS

For every mesh, every pre-existing UV layer is coordinate-for-coordinate unchanged in the saved master:

- `UVMap`: unchanged
- `SleeveUV`: unchanged
- All UV layers on all 69 meshes: unchanged

New layers added deliberately: `SleeveUV_V46_2` (body only) and `CollarUV_V46_2` (collar only). Non-puff loops on the new sleeve layer remain parked at `(-10,-10)`; non-puff material assignments and edge seams are restored exactly.

## Material assignment — PASS

`audit/material_assignments.json` contains original/new slot names, polygon counts per material, exact changed polygon indices and region descriptions.

### Body, `Body_TRELLIS2_Costume`

| Material | Final faces | Purpose / verdict |
|---|---:|---|
| `MAT_Sunghoon_TRELLIS2_PBR` | 81,563 | Body/coat faces and unchanged slot-0 faces; repaired coat atlas on `UVMap` |
| `MAT_Sunghoon_Sleeve_PBR` | 16,696 | Original non-puff sleeve-material faces, including assigned hand/cuff/lower-arm regions |
| `MAT_Sunghoon_PuffSleeve_V46_2` | 23,487 | Exactly the two puff face sets; repaired base colour / ORM on `SleeveUV_V46_2` |

Programmatic checks from the saved master:

- New sleeve material outside puff sets: **0**
- Puff faces without new material: **0**
- Non-puff material-index mismatches: **0**
- Hand faces: **5,029**; hand material-index mismatches: **0**
- Full-object override: **no** — three material slots remain in active use

### Collar, `Collar_stand_V32_neckfix`

| Material | Faces | Verdict |
|---|---:|---|
| `MAT_Sunghoon_Collar_V46_2` | 648 | Repaired purple outer/rims on `CollarUV_V46_2` |
| `Collar cream lining V32` | 504 | Unchanged |

The shared body material is independent; no repaired texture bypasses the dedicated sleeve material.

## Individual repairs

| Repair | Integrated evidence | Result |
|---|---|---|
| Sleeve | `audit/build_report.json` → `1_sleeves`; `audit/sleeve_uv_stage_report.json`; repaired texture SHA in `textures/` | PASS. Repaired puff charts only; stage report records 1,053,283 changed pixels, 0 outside sleeve islands and 0 on clean pixels. |
| Coat | `audit/coat_texture_repair_report.json`; masks under `masks/` | PASS. 17,716 pixels changed in the 124,340-pixel coat UV union; **0** protected-gold pixels changed; **0** pixels changed outside owned mask. |
| Collar | `audit/collar_isolation_report.json`; saved-master graph | PASS. Repaired base + ORM, 648 purple / 504 cream faces, original UV unchanged. |
| Face | `audit/skin_material_decision.json`; `audit/skin_material_receipt.json` | PASS. Verdict C values above; graph links and texture bindings unchanged. |

## GLB export / re-import — PASS

- GLB: `Sunghoon_Complete_V46_2.glb`, 38,583,264 bytes, SHA-256 `dfeba68073ba39519b838add42817789b10fb38371625b0ce6281e02132ea72c`
- Generator: Khronos glTF Blender I/O v5.3.43
- Export scope: 68 meshes (all master meshes except `Studio floor`); cameras/lights/animations excluded
- GLB structure: 68 nodes / 68 meshes / 18 materials / 14 images / 0 animations

Fresh Blender process re-import (`audit/glb_verification.json`):

| Check | Verdict |
|---|---|
| Fresh-process import | PASS |
| All 68 mesh objects | PASS |
| Geometry matches master | PASS — bounds within 2×10⁻⁵ m and exact sorted triangle-corner signatures at 10⁻⁵ m for body, collar and skin |
| Material assignments match | PASS — compared by material triangle count to account for glTF triangulation of quads |
| Key counts | PASS — body puff 23,487; original sleeve 16,696; collar 1,296 purple triangles / 1,008 cream triangles |
| Required textures assigned | PASS — coat, repaired sleeve base/ORM, collar base/ORM and skin maps |
| Appearance renders | PASS — six re-import renders in `renders/glb_reimport/` |

## Render comparison and visual QC

All final views use the exact 20 cameras and settings recorded in `work/baseline_v46_1/cameras.json`: Cycles CPU, 64 samples, denoising, 900×900, AgX, look None, exposure 0, gamma 1, frame 0, unchanged Key/Fill/Rim and world.

- Required supplied-baseline pairs: `renders/comparisons/<view>.png`, left = `work/baseline_v46_1/<view>.png`, right = `renders/v46_2/<view>.png`
- Difference images: `renders/comparisons/diff_<view>.png`
- Pixel metrics: `audit/render_comparison_metrics.json`
- Final set: `renders/v46_2_contact_sheet.png`
- Review sheets: `renders/comparison_{full_body,sleeves,coat,collar,face}.png`
- UV / masks: `renders/uv/{sleeve,coat,collar}_uv_review.png`

### Visual QC verdict

- **Sleeves:** repaired puff surfaces are visibly free of their V46.1 crimson streaks. A green-material coverage probe confirmed that the remaining red/orange marks adjacent to the puffs are on the coat/mantle, not on the 23,487 puff faces.
- **Coat:** conservative repair is visible in the mantle/front/rear panels; gold embroidery and protected ornaments are not blurred or damaged.
- **Collar:** mottled V46.1 collar texture is replaced with the repaired clean purple material; cream lining is unchanged.
- **Face:** front and three-quarter likeness remain intact; no plastic shift or new surface artefact.
- **Hands:** no hand material/index change. Close-ups show that current V46.1 already has multicolour hand-texture artefacts; V46.2 reproduces them unchanged rather than introducing them.
- **No regression observed.** No new blotches, colour patches, damaged embroidery, or hand contamination beyond V46.1.

### Baseline caveat

The supplied `work/baseline_v46_1/` set reuses ten existing V46.1-audit tiles, as documented in that manifest and in the coat stage receipt. Those reused tiles differ from the current V46.1 master in non-coat areas, notably hand/cuff textures, and one view (`full_body_right`) has a large scene/background difference. For that reason, V46.2 also renders current V46.1 references from the same frozen source at `renders/v46_1_current/`, producing `renders/isolated_comparison_*.png`, `renders/isolated_comparisons/*` and `renders/final_material_isolated_review.png`. The supplied-baseline sheets are retained as required.

## §14 acceptance checklist

| # | Criterion | Verdict |
|---:|---|---|
| 1 | Geometry, topology and world transforms still match V46/V45 exactly | **PASS** — 83/83 objects all comparisons |
| 2 | Original UVMap and pre-existing UVs untouched | **PASS** — every original layer unchanged |
| 3 | Puff sleeve material only on the 23,487 puff faces | **PASS** — 0 outside, 0 missing |
| 4 | All 5,029 hand faces retain original material index | **PASS** — 0 mismatches |
| 5 | No full-object material override | **PASS** — three active body slots |
| 6 | Repaired sleeve base colour/ORM wired to dedicated UV/material | **PASS** — packed and render-visible |
| 7 | Repaired coat atlas wired to body material on original UVMap | **PASS** |
| 8 | Coat repair does not bypass sleeve material | **PASS** — sleeve texture remains independent |
| 9 | Gold/embroidery protected by coat mask | **PASS** — 0 protected pixels changed |
| 10 | Collar repaired on new UV/material | **PASS** — 648 purple / 504 cream |
| 11 | Collar cream lining preserved | **PASS** |
| 12 | Face verdict C applied exactly | **PASS** — normal strength 1.0 and V46.1 subsurface/specular |
| 13 | Master contains all four repairs | **PASS** |
| 14 | Master textures packed | **PASS** |
| 15 | GLB exported with 68 character meshes | **PASS** |
| 16 | Fresh GLB re-import geometry/material/texture validation | **PASS** |
| 17 | GLB re-import appearance renders present and reviewed | **PASS** |
| 18 | Required 20 baseline-camera comparisons and difference images | **PASS** |
| 19 | UV layout, defect mask, repaired texture, region masks and UV inspection included | **PASS** |
| 20 | Final material review sheet composed and visually inspected | **PASS** |
| 21 | Stage and integrated scripts / orchestrator included | **PASS** |
| 22 | Automated §11 validation run and output retained | **PASS** — `audit/verification.json`, `audit/glb_verification.json` |
| 23 | Sources, V45/V46/V46.1 and work blends unchanged | **PASS** |
| 24 | No git commit or push | **PASS** |

## Residual defects / limitations to disclose

1. **Coat projections are not fully eliminated.** Some red/orange projection patches remain near the mantle edge and around the sleeve/coat junction. The repair is conservative and mask-limited; this is inherited from V46.1, not new.
2. **Hands retain current V46.1 multicolour artefacts.** Geometry, UVs and material indices were deliberately unchanged. The supplied baseline's cleaner-looking hands come from reused, stale audit tiles.
3. **Supplied baseline is partly stale.** Ten of twenty baseline tiles are reused from an earlier V46.1 audit state; isolated current-V46.1 comparisons resolve this for visual review.
4. **Sleeve UV cache is a stage input.** For deterministic reproduction, the integrated builder extracts exact Stage Two chart coordinates from the verified read-only Stage Two work blend via a temporary `.npz` cache, rather than relying on a second live UV-operator run.
5. **GLB triangulates quads.** Material assignment is therefore compared by material triangle counts; body/collar/skin geometry signatures still match exactly.
6. **V46.1 sleeve textures remain for unchanged non-puff sleeve faces.** This is intentional: those faces are outside the 23,487-face repair scope and preserve hand/cuff/lower-arm appearance.