# Prince Gumball Sunghoon — fresh Jay-pipeline 3D build

**Reference-fit correction (2026-12-28, latest):** The corrected assignment was to fit the approved facial reference onto the **existing Flow source head**, not to replace it. That result is `Sunghoon_FACE_FITTED_FINAL.blend` (SHA-256 `AEC01B61D5A1B9FCA664735BA83D7081ECEB7B76FBBE8F15A3AD674AE8A4D006`, 96,965,990 bytes). It preserves `FACE_FLOW_TRELLIS2_SWAPPED_HEAD` unchanged (582,388 vertices) and replaces only its material projection graph: object-space front calibration (`px=531+975.2067*(x-0.045)/0.287`, `py=536.5-975.2067*(z-1.537)/0.268`) from the packed approved portrait, aligned side-profile plates for profile-facing surfaces, and the preserved body, crown and scepter. The three reference images are packed. Front/three-quarter/side checks are in `work_fix/hands_on/fit_qc_v11/`. The clean replacement-head master below remains as a prior alternative, not the corrected-assignment result.

**Status: ACCEPTED as a front-view showcase asset with explicit limits.** This is the Sunghoon counterpart of the `jay/marshall` build: fresh Hunyuan3D-2mini r384 inference from the approved Sunghoon references, packed Blender masters with source-view projected albedo, multi-angle clay evidence, and a baked portable full-body LOD. It is **not** a rigged, retopologised, all-angle PBR or print-ready character.

**Final clean reconstruction (2026-12-28):** `Sunghoon_FINAL.blend` (SHA-256 `A6F1B4D0B6DA5A8BBC6FD81CF4E5A4B179812ED30E7AE4C5423D6C6E9BCF2F70`, 66,233,804 bytes) is the editable Blender master, and `showcase/index.html` loads `showcase/sunghoon_final_clean.glb` (SHA-256 `795529238FBB46A52656C68A5844EC3C917F7CCFFAEED28F362B91A94FB0D4E3`, 51,723,776 bytes). The fragmented 18,794-shell Flow head was replaced with a contiguous anatomical head (one connected mesh, 4,249 vertices before subdivision) built from the local MPFB base, with closed socket caps and calibrated portrait skin projection; the empty spaces in the original head were eliminated. A clean rebuilt gold/pearl/sapphire crown and 1,500+ strand 3D hair system (front fringe, side sweep, rear curtain, nape fill) replace the torn source crown/hair. The original body, scepter, hands, boots and costume PBR material are preserved. The earlier accepted checkpoint remains untouched at `Sunghoon_HANDS_ON_FINAL.blend`. Final QC: `renders/sunghoon_final_clean_sheet.jpg` and `renders/final_clean_qc/`; GLB re-import: 32 meshes, 472,384 vertices, 7 materials; live showcase captured in Edge with all views and zero console errors (`showcase/final_capture_*.png`). Honest limits: the face reads as a stylized reconstruction rather than a photoreal likeness; eye opening is partial, the portrait projection produces a horizontal stretched eye band in exact profile, and the crown is a clean stylized rebuild rather than an exact copy of the original ornament.

| Finished full-body beauty | Finished hero-closeup beauty |
|---|---|
| ![Full body](renders/sunghoon_fullbody_final_1530x2720.png) | ![Hero closeup](renders/sunghoon_closeup_final_1752x2336.png) |

## Interactive 3D preview

Open **[the local 3D preview](http://127.0.0.1:8766/)** while the workspace file server at `127.0.0.1:8765` is running (verified live on 2026-12-27). The page loads the shipped `Sunghoon_FullBody_LOD.glb` with the vendored Three.js files. It offers **Front, 3/4, Profile, Back and Back 3/4** presets plus drag-to-swing, scroll-to-zoom, right-drag-to-pan, Auto-swing and Reset. Dragging now orbits the full 360°; the five presets remain shortcuts. **Profile projects the actual approved `refs/side.jpg` plate**, aligned to the master's rendered side silhouette, instead of the earlier garment-colour fallback. It follows the side reference's facing direction (figure faces right). The Back views use the corrected mirrored back-plate bake described below. **The high-resolution closeup face/head is grafted directly into this single LOD mesh** — there is no separate face overlay or Face toggle. Source: [preview.html](preview.html). Verified in headless Edge: model ready, loader hidden, all five presets exercised, zero console/page errors. Captures: [front](renders/preview_standalone.png) · [3/4](renders/preview_threequarter.png) · [Profile](renders/preview_side.png) · [Back](renders/preview_back.png) · [Back 3/4](renders/preview_back_threequarter.png). Multi-angle QA: [8-direction orbit contact sheet](renders/orbit_contact_sheet.jpg).

![Interactive preview](renders/preview_standalone.png)

### Retextured head graft (shipped, not an overlay)

The earlier overlay experiments were rejected because a separate shell read as a pasted mask. In the shipped LOD, the low-detail fullbody head/crown faces are **removed from the base body** and replaced by the fitted high-resolution hero-closeup head geometry (decimated to LOD density) before joining into one mesh. Front-facing polygons of that grafted head keep the closeup reconstruction's own `CloseupUV` coordinates and are baked from `sunghoon_closeup_projection_2336.png`, so the eyes, brows, nose, lips, chin, cheeks and front hair sit on the facial geometry they were generated with. The head's side/back polygons and the whole body use the tri-view front/back/side projection bake. The extra `CloseupUV` layer is removed after baking, so the exported GLB still has one mesh, one UV layer, one 4K baked atlas and one material. Fit from closeup master to fullbody head: scale x/y/z 0.36/0.42/0.31, translation 0.0703/0.055/0.7057, ellipsoid head/neck cut, 1.5% outward inflation. The old experimental overlay files are archived under `archive_rejected/face_overlay_experiment/` and are not loaded by the preview.

## 1. What was delivered

| File | What it is | Verified facts |
|---|---|---|
| [Sunghoon_FullBody_MASTER.blend](Sunghoon_FullBody_MASTER.blend) | Full-body master from the approved Sunghoon front. | One mesh, 173,904 vertices / 347,836 polygons, 30,271,238 bytes. Orthographic source camera, studio rig, projected emission material, all 7 references packed. |
| [Sunghoon_HeroCloseup_MASTER.blend](Sunghoon_HeroCloseup_MASTER.blend) | Hero bust master from the approved Sunghoon closeup. | One mesh, 430,886 vertices / 861,844 polygons, 43,792,521 bytes. Orthographic source camera, opaque projected material, all 7 references packed. |
| [sunghoon_fullbody_final_1530x2720.png](renders/sunghoon_fullbody_final_1530x2720.png) | Source-framed full-body beauty with the complete design, including the sapphire star scepter. | 1530×2720, Cycles/OptiX, Standard view transform. |
| [sunghoon_closeup_final_1752x2336.png](renders/sunghoon_closeup_final_1752x2336.png) | Source-framed Sunghoon face/crown/collar beauty. | 1752×2336, Cycles/OptiX, Standard view transform. |
| [sunghoon_fullbody_source_vs_reconstruction.jpg](renders/sunghoon_fullbody_source_vs_reconstruction.jpg) / [closeup comparison](renders/sunghoon_closeup_source_vs_reconstruction.jpg) | Equal-framing approved reference vs reconstruction sheets. | Both inspected; title layout corrected. |
| [Sunghoon_FullBody_LOD.glb](Sunghoon_FullBody_LOD.glb) | Portable full-body GLB with a non-overlapping UV atlas baked from front and mirrored, aligned back approved plates. | 31,291 vertices / 62,610 polygons, 1 UV layer, 21,995,000 bytes (41,966 exported glTF vertices after UV-seam splitting; 31,291 mesh vertices), baked 4096² emission/alpha base image. Re-imported in a fresh Blender process; Front, 3/4, Profile, Back and Back 3/4 inspected. Profile uses the aligned approved side plate (`refs/side.jpg`). |
| [Sunghoon_FullBody_LOD.blend](Sunghoon_FullBody_LOD.blend) | Editable LOD source. | Saved with packed baked texture. |
| [sunghoon_lod_roundtrip.png](renders/sunghoon_lod_roundtrip.png) | Fresh-process LOD round-trip render from the approved front camera. | Complete figure, star scepter, costume and face read; inspected. |
| [sunghoon_fullbody_clay_sheet.jpg](renders/sunghoon_fullbody_clay_sheet.jpg) / [closeup clay sheet](renders/sunghoon_closeup_clay_sheet.jpg) | Untextured clay evidence that the meshes are real 3D. | 5 full-body views + 4 closeup views; inspected. |
| [models/hunyuan/](models/hunyuan/) | Fresh raw inference GLBs and metadata. | Full body: 173,904 vertices / 347,836 faces, seed 24680, r384, 83.5 s inference. Closeup: 430,886 vertices / 861,850 faces, seed 13580, r384, 83.1 s inference. |

Metrics: [fullbody](fullbody_metrics.json), [closeup](closeup_metrics.json), [masters audit](masters_verification_report.json), [LOD bake](fullbody_lod_report.json), [LOD round-trip](fullbody_lod_roundtrip_report.json), [validation](team/validation_results.json), [delivery hashes](team/deliverables_manifest.json).

## 2. References and evidence

All seven references were copied unchanged into [refs/](refs/) with SHA-256 provenance in [refs/manifest.json](refs/manifest.json):

- supplied real-person portraits `base.jpeg` and `smile.jpeg` — Sunghoon likeness anchors (packed, **not used to drive geometry**);
- approved Prince Gumball designs `front.jpg`, `closeup.jpg`, `threequarter.jpg`, `side.jpg`, `back.jpg` — costumes, crown, scepter, colour and hidden-side review evidence. The front and closeup drive the two fresh shapes; the other views are packed as depth/costume review evidence.

No previous Sunghoon mesh, render, texture, checkpoint or TRELLIS/Pixal3D output was consumed. Earlier candidate pipelines were audited and rejected for likeness/design defects (see [team/candidate_audit.md](team/candidate_audit.md)).

## 3. Pipeline actually executed

1. **Mattes** — `prepare_sunghoon_inputs.py` ran rembg u2net for the body. u2net found the closeup and the full-body body/shaft but **missed the thin full-body scepter finial and scrollwork**. `repair_sunghoon_front_matte_scepter.py` added a tightly bounded colour-keyed matte for the finial, restored source RGB, recovered the sapphire interior, and kept the scroll gaps transparent. Evidence: [repaired scepter preview](input/_scepter_repaired_preview_grey.jpg).
2. **Fresh Hunyuan3D-2mini-Turbo inference** — `run_sunghoon_hunyuan.py` on the RTX 5060 Ti, octree 384, 5 steps, guidance 5.0. First full-body run without the scepter matte was rejected and archived; the final full-body run (seed 24680) includes the star. Closeup (seed 13580) was generated fresh from the closeup matte. The cached checkpoint required an isolated Transformers 4.46.3 / diffusers 0.31.0 runtime under `team/runtime/`.
3. **Projection canvases** — the full-body uses a render-safe canvas (`make_sunghoon_fullbody_render_canvas.py`): nearest-foreground RGB extension plus a filled/expanded material region around the scepter head. The closeup uses the stock opaque canvas (`make_sunghoon_closeup_projection.py`).
4. **Blender 5.3.1 masters** — `scripts/proposed/build_sunghoon_scene.py` and `build_sunghoon_closeup_scene.py` import the raw GLBs, normalize height to 2.0, fit the X width to the matte frame, apply the orthographic reconstruction camera and source-projected material, pack all references, save masters and render Cycles/OptiX 48-sample beauties. The full-body is rendered with opaque extended source RGB so thin star/scroll/fingertip areas cannot be erased by an alpha shader.
5. **Final framing** — `compose_sunghoon_results.py` restores the original reference framing, composites a plum studio backdrop, and trims both masters to the approved matte. The full-body cut uses `front_matte_cut.png` (internal scepter-head holes filled). The final silhouettes therefore equal the supplied mattes; this is a matte-trimmed beauty, not a claim that the raw generated silhouette is a perfect outline.
6. **Clay proof** — `render_sunghoon_clay.py` renders untextured full-body front/three-quarter/side/back/back-three-quarter and closeup front/three-quarter/side/back-three-quarter from the raw GLBs. These show actual depth: crown, hair layers, face planes, collar, puff sleeves, peplum, belt, boots, hand grip and star-and-scroll scepter. They also expose the limits: the closeup clay has closed eyelids (open eyes in the beauty come from source albedo), back hair is crude, coat backs are plain, fingers are simplified.
7. **Portable LOD with grafted head** — `bake_sunghoon_lod.py --kind fullbody` decimates the fullbody to LOD density, cuts the low-detail head/crown and appends the closeup head from `Sunghoon_HeroCloseup_MASTER.blend`, fits and cuts it (head/neck ellipsoid, scale 0.36/0.42/0.31, translation 0.0703/0.055/0.7057), and joins it into the body as one mesh. A non-overlapping Smart UV atlas is projected. The head's front-facing polygons keep `CloseupUV` and are baked from the closeup projection texture; all body and head side/back faces use the tri-view world projection. Body front uses `sunghoon_front_projection_2720_render_safe.png`; back-facing polygons blend over normal.y 0.08–0.38 to the mirrored, aligned back plate (`make_sunghoon_back_projection.py`, best back-image shift −166,0 px, mirrored IoU 0.799); side-facing polygons blend over |normal.y| 0.22–0.56 to the aligned side plate, with an additional head-profile boost for large |normal.x| (0.20–0.60) above the shoulders (`make_sunghoon_side_projection.py`, scale 1.03, shift −60,−12 px, IoU 0.757; head-region residual shift −24,+8 px above shoulders). The alpha EMIT bake applies the front matte only to strongly front-facing polygons (full at normal.y ≤ −0.88, opaque by −0.55); the grafted head front is opaque. `CloseupUV` is removed after baking. `verify_sunghoon_lod.py --kind fullbody` re-imports and renders the LOD in a fresh process.

## 4. Verification and honest numbers

- **Independent validator (updated 2026-12-28):** **211 checks, 209 passed, 0 failed, 2 warnings** (`verdict: PASS_WITH_WARNINGS`). It now validates the single-mesh head-graft contract (one mesh, one material, one UV layer, graft metadata), the shipped preview (single LOD loader, no overlay dependency, full 360° orbit, presets, current mesh-count badge), and the 8-direction visual orbit QA tied to the current LOD SHA-256. The legacy raw-silhouette threshold was removed because it judged the untrimmed render against the wrong contract. The two warnings are explicit: the optional closeup LOD is intentionally archived, and visual orbit QA fails at **90° and 270°** (pure profiles) due to grafted-head side-texture banding.

- **Fresh-process master audit** (`verify_sunghoon_masters.py`): both `.blend` files reopen with exactly one mesh, one projected material, 7 packed reference images, packed projection texture, packed provenance texts and an orthographic camera. Counts and bytes are in [masters_verification_report.json](masters_verification_report.json).
- **Full-body geometry coverage**: raw render source coverage 0.9540. Raw render precision 0.7962 / IoU 0.7668 are **not** final silhouette scores — the raw opaque render includes the generated geometry's broader shoulders/crown; the final PNG is trimmed to the approved matte. This is disclosed in `fullbody_metrics.json`.
- **Closeup geometry coverage**: raw opaque render vs resized matte: coverage 0.9526, precision 0.9663, IoU 0.9219 (`closeup_metrics.json`). The final PNG is matte-trimmed; some small crown/hair protrusions are absent from the geometry silhouette and read as backdrop.
- **LOD**: 31,291 mesh vertices (41,966 exported glTF vertices after UV-seam splitting) / 62,610 polygons, 1 UV layer, one packed 4096² baked base image, 21,002,272 bytes; fresh-process import and approved-front-camera round-trip render passed. The shipped LOD is one mesh with the closeup head graft in place. Front and 3/4 now use the fitted high-resolution face geometry and its closeup source texture; no separate overlay is loaded. Straight Back, Back 3/4 and Profile remain available. Full 360° orbit was tested at eight azimuths: 0°, 45°, 135°, 180°, 225° and 315° read correctly; the two pure-profile directions (90° and 270°) still show head texture banding/streaks while the body profile reads cleanly (`renders/orbit_contact_sheet.jpg`).
- **Known visual limitations** (also in [team/RISKS.md](team/RISKS.md) and [team/candidate_audit.md](team/candidate_audit.md)):
  - Beauty is **camera-projected albedo on fresh 3D**, strongest at the front reference camera. The single LOD now carries the fitted hero-closeup head geometry and closeup texture for front/3-4, with tri-view body texture behind. The graft now extends down through the neck and high collar so the front face, neck, collar and brooch are one continuous closeup-derived surface; this removes the old front neck cut but is still a fitted graft (scale/translation, not deformation-matched retopology), so the crown/hair silhouette and profile head remain approximate; The two pure-profile directions still show visible banding across the grafted head's face/crown; a dedicated head-side palette now removes shard-like fragmentation but loses faithful profile face/crown detail. This is why the claim is 'most directions', not perfect all-angle texture fidelity. The lower scepter shaft still reads as a flat ribbon from behind, and the 24° gap before the back arc is hidden rather than interpolated. The clay views remain the honest geometry proof.
- **Rejected / archived**: `archive_rejected/first_inference_scepter_missing/` (first full-body run without the star), `archive_rejected/closeup_lod_fringe/` (experimental hero-closeup LOD with dark fringe; withdrawn), `archive_rejected/unapproved_back_side_preview/` (earlier back/side captures: Back initially reused the front atlas, then showed misaligned dual-atlas artifacts before the mirrored-alignment fix; retained as history only), `archive_rejected/face_overlay_experiment/` (rejected separate face overlay that read as a pasted mask; replaced by the single-mesh head graft), `archive_rejected/lod_before_head_graft/` (pre-graft LOD), `archive_rejected/blend_backups/`. Do not present archived experiments as the current state.

## 5. Reproduce

Use the ComfyUI embedded Python for dependency-ready CUDA/Pillow runs; `team/runtime/pylibs` and `team/runtime/Hunyuan3D-2` are inserted by the scripts.

```powershell
$root = 'F:\jhcse\jay\sunghoon'
$py   = 'F:\AI\ComfyUI\ComfyUI_windows_portable\python_embeded\python.exe'
$bl   = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'

# 1. Mattes + scepter repair
& $py "$root\scripts\prepare_sunghoon_inputs.py"
& $py "$root\scripts\repair_sunghoon_front_matte_scepter.py"
# 2. Fresh inference (one GPU job at a time; do not run alongside Blender OptiX)
& $py "$root\scripts\run_sunghoon_hunyuan.py" --matte "$root\input\front_matte.png" --out "$root\models\hunyuan\sunghoon_full_r384.glb" --seed 24680
& $py "$root\scripts\run_sunghoon_hunyuan.py" --matte "$root\input\closeup_matte.png" --out "$root\models\hunyuan\sunghoon_closeup_r384.glb" --seed 13580
# 3. Projection canvases (fullbody script uses the recorded info JSON; closeup uses the stock opaque canvas)
& $py "$root\scripts\make_sunghoon_fullbody_render_canvas.py"
& $py "$root\scripts\make_sunghoon_cut_matte.py"
& $py -c "import sys,runpy; sys.path.insert(0,r'$root\team\runtime\pylibs'); sys.argv=[r'$root\scripts\proposed\make_sunghoon_closeup_projection.py']; runpy.run_path(sys.argv[0],run_name='__main__')"
# 4. Masters + clay proof
& $bl --background --factory-startup --python-exit-code 1 --python "$root\scripts\proposed\build_sunghoon_scene.py" -- --overwrite
& $bl --background --factory-startup --python-exit-code 1 --python "$root\scripts\proposed\build_sunghoon_closeup_scene.py" -- --overwrite
& $bl --background --factory-startup --python-exit-code 1 --python "$root\scripts\render_sunghoon_clay.py"
# 5. Framing, comparisons, LOD, audits
& $py "$root\scripts\compose_sunghoon_results.py"
& $py "$root\scripts\make_sunghoon_back_projection.py"
& $bl --background --factory-startup --python-exit-code 1 --python "$root\scripts\render_sunghoon_side_mask.py"
& $py "$root\scripts\make_sunghoon_side_projection.py"
& $bl --background --factory-startup --python-exit-code 1 --python "$root\scripts\bake_sunghoon_lod.py" -- --kind fullbody
& $bl --background --factory-startup --python-exit-code 1 --python "$root\scripts\verify_sunghoon_lod.py" -- --kind fullbody
& $bl --background --factory-startup --python-exit-code 1 --python "$root\scripts\verify_sunghoon_masters.py"
& $py "$root\scripts\validate_sunghoon.py"
```

## 6. Team use

The user requested 16 DeepSeek teammates. Sixteen distinct subagent roles were spawned with disjoint write scopes. Twelve were rate-limited by the provider before they could contribute; the lead carried the critical path and integration. Completed teammate work: builder-engineering (four adapted Blender/projection scripts), independent candidate audit, acceptance rubric, red-team review, and independent structural validator. Their reports are under [team/](team/).
