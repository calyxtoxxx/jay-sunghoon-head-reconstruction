# Phase 0 Baseline Audit — Jay & Sunghoon

Generated: 2026-12-24 (local) · Auditor: same-model subagent (DeepSeek V4.1 Flash 1214) · Companion data: `reconstruction/reports/phase0_audit.json`

All figures below were measured by opening each `.blend` headless in Blender 5.3.1 and inspecting the files directly; source scripts were read as text. Scripts live in `reconstruction/audit/`, raw per-file results in `reconstruction/audit/results/`. No source asset was modified and nothing was installed. Items that could not be verified are flagged.

---

## 1. Path note and provenance (read this first)

* The directive's expected path `F:\jayhooncse\character-production\blender-model\model\{jay,sunghoon,out}` **did not exist at session start**. Prior work had been moved to `F:\jayhooncse\character-production\_scrapped-2026-12-24\` (`model\`, `flow-production\`, `blender-model\`). The scrapped tree was left untouched; sources were copied to `design-source\model\{jay,sunghoon,out}` and copy integrity verified (`reconstruction/reports/SOURCE_INTEGRITY.md`).
* **The scripts and the blends do not belong to the same generation.**
  * `design-source\model\jay\*.py` and `design-source\model\sunghoon\*.py` are **procedural** builders (multi-part parametric geometry). Their current outputs are not in `out/`; the earlier procedural builds survive only as Blender backup files `out\jay.blend1` and `out\sunghoon.blend1` (audited in Section 6).
  * `design-source\model\out\jay.blend`, `jay.glb`, `sunghoon.blend`, `sunghoon.glb` are **Flow-derived Hunyuan r384 reconstructions** re-rigged by `_scrapped-2026-12-24\flow-production\jay\build_jay_flow.py` and `...\sunghoon\build_sunghoon_flow.py` (byte-identical to `flow-production\{jay\jay_flow,sunghoon\sunghoon_flow}.{blend,glb}`; hashes match the Flow build reports). They are single-mesh, single-albedo characters.
  * `design-source\living_characters.md` confirms the Flow builds are the "authoritative" assets and calls the procedural rigs superseded.
* Stale side artifacts in `out/`: `blend_audit.json` (13-mesh/54-bone procedural Sunghoon-style audit, 249,246 tris, no matching blend) and `jay_manifest.json` (182,474 tris / 6,357,976 B blend, matches neither current `jay.blend` nor `jay.blend1`) do not describe the files now in `out/`. `build_stats.json` hashes match the current GLBs.

---

## 2. Environment inventory

| Item | Measured value |
|---|---|
| Blender | **5.3.1**, build hash `6dba84d904e6` (2026-12-08), exe `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (not on PATH) |
| Blender bundled Python | **3.13.13** (MSC v.1944, 64-bit) at `...\Blender 5.3\5.3\python\bin\python.exe` |
| Modules inside Blender | numpy 2.3.4, requests 2.32.3, mathutils / bmesh / bpy_extras. **Not available:** cv2, PIL, scipy, mediapipe, onnxruntime |
| Render engines (assignable) | `BLENDER_EEVEE` (default), `BLENDER_WORKBENCH`, `CYCLES` (Blender 5.3 enum lists only BLENDER_EEVEE; others assign successfully) |
| Cycles devices | Device types NONE, CUDA, OPTIX, HIP, ONEAPI. Devices: **NVIDIA GeForce RTX 5060 Ti** (CUDA + OptiX), AMD Radeon(TM) Graphics (HIP), AMD Ryzen 7 7700 (CPU) |
| Add-ons (user profile enabled) | `io_scene_gltf2` 5.3.43 (glTF import/export ops present), `io_scene_fbx` 5.15.0, `cycles`, `io_anim_bvh`, `io_curve_svg`, `io_mesh_uv_layout`, `pose_library`, `bl_pkg`, **`bl_ext.user_default.mpfb` (MPFB 2.0.18**; manifest min Blender 4.2.0; `bpy.ops.mpfb.create_human` present; repo `user_default`), `bl_ext.user_default.vrm`, `blender_mcp` (legacy third-party BlenderMCP add-on in user `scripts/addons`) |
| Video / image | Blender image formats include `FFMPEG`, but **no ffmpeg/ffprobe binary on PATH**; no ImageMagick, node, bun on PATH; git present (`C:\Program Files\Git\cmd\git.exe`) |
| System Python | **Not installed.** `python.exe`/`python3.exe` on PATH are WindowsApps Store stubs ("Python was not found…") |
| Image venv | `_scrapped-2026-12-24\blender-model\pixal3d_work\facefit-venv\Scripts\python.exe` — **Python 3.12.14**; numpy 2.5.5, opencv-contrib-python 5.1.0.95 + opencv-python-headless 5.1.0.95, pillow 13.0.0, scipy 1.18.1, mediapipe 1.5.0, onnxruntime 1.32.0 (**CPUExecutionProvider** + AzureExecutionProvider; device CPU — no CUDA/TensorRT/DirectML provider), matplotlib 3.11.2, protobuf 7.37.1, sounddevice 0.5.6, absl-py 2.5.1, flatbuffers 25.12.19. **No** torch, trimesh, scikit-image, requests |
| Hardware | GPU: NVIDIA RTX 5060 Ti + AMD Radeon iGPU; CPU: AMD Ryzen 7 7700 8-core / 16 threads; RAM 31.1 GB |
| Disk | C: 169.7 GB used / **294.9 GB free**; F: 415.4 GB used / **516.1 GB free** |
| Facefit assets | `tools\facefit-mpfb\models\bisenet_resnet_34.onnx` (93.6 MB), `testdata\face_landmarker.task` (3.76 MB), `out\{jay,sunghoon}\textures_v3\` (photo_clean.png 1752×2336, eyes_iris_photo.png, lash_mask.png, proj.npz) |
| MPFB base blends | `base-mpfb\mpfb\{jay,sunghoon}_base.blend` (~0.93 MB each; MPFB human, 13,380 body verts / 13,378 faces; `jay_base_info.json` records macro + 11 face targets and a 163-bone rig) |

Environment probe outputs: `_env_blender.json`, `_env_venv.json` in this folder.

---

## 3. Current authoritative builds — Flow-derived characters

### 3.1 Jay — `design-source\model\out\jay.blend` (29,148,968 B, file version [5, 3, 31])

| Property | Value |
|---|---|
| Objects | **2**: `Jay_Flow` (MESH, parent of armature) and `Jay_Flow_Armature` (ARMATURE). No collections, camera, world, lights |
| Scene | "Scene", frame range 0–96 @24 fps, current frame 0, EEVEE, metric 1.0 |
| Geometry | **60,211 verts / 96,602 tris** (100 % triangles, 0 ngons), 1 material slot, 1 UV layer `UVMap` |
| Bounds (world) | min (-0.4595, -0.2480, -0.0001) → max (0.4500, 0.2566, 1.9960) m; **0.909 × 0.505 × 1.996 m**; surface area 3.785 m² |
| Modifiers | one `ARMATURE` modifier (`Jay_Flow_Skin` → `Jay_Flow_Armature`); no subsurf/mask/etc. |
| Material / image | `Jay_Flow_Albedo`: Principled BSDF + 1 Image Texture. Image `Jay_Flow_Albedo_4096`, 4096×4096, **packed** in the .blend (no external dependency). No libraries, node groups, text blocks |

**Topology**

* Raw imported topology (glTF-style split vertices at UV/normal seams): **832 connected components**, 22,938 boundary edges, 0 edges with >2 faces, 258 non-manifold verts, 6,454 valence-3 verts, 27,493 verts with valence >5. Component sizes: 572 patches of 1–9 verts, 113 of 10–49, 82 of 50–199, 52 of 200–999, 13 of 1,000+. No component is closed in raw topology.
* **After welding coincident vertices (1e-5 m = 10 µm tolerance): 48,285 verts, 144,903 edges, 1 connected component, 0 boundary edges, 0 edges with >2 faces, 0 collapsed faces, 0 duplicate faces.** So the raw "832 components" are seam splits, not 832 objects: the character is **one closed, edge-manifold single shell** — hair, face, clothes, hands and prop are fused into one continuous surface (the typical image-to-3D reconstruction output). Vertex pinching after weld was not counted (limitation).
* **Head topology / facial geometry:** there is no separate head, eye, mouth or hair object. Using a geometric zone (patches whose bbox reaches z ≥ 1.50 m): **242 raw patches, 23,370 verts, 38,010 tris, 8,560 boundary edges (raw)**; 230 of those patches lie fully inside the zone. Largest fully-in-head patches: 968 v / 1,736 t (z 1.58–1.99, x 0.11…0.43), 724 v / 1,112 t, 701 v / 1,217 t (y −0.19…0.003), 565 v / 1,004 t, 484 v / 809 t, 446 v / 674 t, 437 v / 737 t, 430 v / 695 t. Anatomically this means eyes, eyelids, lips, teeth and hair are **sculpted/baked into the single shell and its 4096 albedo texture**, not separate riggable geometry.
* Raw mirror symmetry (coarse grid-hash test, indicative only): 0.44 % of vertices have a mirrored partner within 1 mm, 3.6 % within 3 mm.

**Rig, weights, morphs**

* Armature `Jay_Flow_Armature`: **53 bones** = `root` (non-deform) + 52 deform: pelvis, spine, chest, neck, head; clavicle/upper_arm/forearm/hand + thumb/index/middle/ring/pinky ×3 per side; thigh/shin/foot/toe per side; `prop_guitar` (parent chest). Note there are no jaw/eye bones.
* Weights: 52 vertex groups, all used; **0 unweighted verts**, max **4 influences**, all sums normalized (1.0 ± 1e-3). Weight mass is heavily dominated by the prop: `prop_guitar` 19,291 weight-sum over 19,682 verts (>0.01) = ~32 % of the whole mesh's weight; `head` 7,206 / 8,116 v; `chest` 5,593 / 8,995 v; `shin.R` 2,768, `shin.L` 2,730; `spine` 2,599; `thigh.R` 2,308, `thigh.L` 2,280; `neck` 1,996; `pelvis` 1,892; `upper_arm.L` 1,608; `forearm.L` 1,275. Fingers are weighted (e.g. `index.03.L` 349, `middle.03.L` 200).
* Shape keys: **25 blocks = Basis + 24 targets** (`blink, happy, sad, angry, surprised, smile, frown, jawOpen, mouthWide, mouthRound, mouthPucker, mouthSmile, eyebrowsUp, eyebrowsDown, eyesLeft, eyesRight, viseme_AA, viseme_E, viseme_I, viseme_O, viseme_U, viseme_rest, lookUp, lookDown`), all slider 0–1, no drivers, no animation on keys. All 24 have real displacement (Basis→key, max over verts): `jawOpen` 17.8 mm (1,309 verts), `viseme_O` 17.1 mm, `viseme_AA` 16.7 mm, `surprised` 12.7 mm, `eyebrowsUp` 11.8 mm, `viseme_E` 11.3 mm, `angry`/`eyebrowsDown` 11.0 mm, `mouthSmile` 10.1 mm, `blink` 9.8 mm (278 verts), `sad` 9.3 mm, `viseme_U` 9.2 mm (16 mm-scale deformations on a 2 m figure); `viseme_rest` is only 0.5 mm. Values at save: all 0.
* Actions (**13**, all fake-user): Guitar 0–96, Idle 0–72, Laugh 0–39, Nod 0–31, Point 0–47, Run 0–24, ShakeHead 0–31, Shrug 0–39, Sit 0–96, Surprise 0–35, Talk 0–48, Walk 0–32, Wave 0–47 (frames, 24 fps). Active action on save: `Idle` (slot `OBJay_Flow_Armature`), frame 0; 7 pose bones are non-identity and the evaluated mesh differs from rest by up to 20.2 mm — i.e. **the saved file is posed at Idle frame 0, not in rest pose**.
* Object-level intersections: **not applicable** (one mesh object); BVH object-pair test reports 0 pairs. Self-intersections inside the fused shell were not tested (limitation).

### 3.2 Sunghoon — `design-source\model\out\sunghoon.blend` (21,328,086 B, file version [5, 3, 31])

| Property | Value |
|---|---|
| Objects | **2**: `Sunghoon_Flow_Mesh` (MESH, parent of armature) and `Sunghoon_Flow_Rig` (ARMATURE). No collections, camera, world, lights |
| Scene | "Scene", frame range 1–49 @24 fps, current frame 1, EEVEE, metric 1.0 |
| Geometry | **49,093 verts / 81,434 tris** (100 % triangles), 1 material, 1 UV layer `UVMap` |
| Bounds (world) | min (-0.4294, -0.2053, -0.0003) → max (0.4294, 0.1863, 1.9949) m; **0.859 × 0.392 × 1.995 m**; area 2.978 m² |
| Modifiers | one `ARMATURE` modifier ("Armature" → `Sunghoon_Flow_Rig`) |
| Material / image | `sunghoon_flow_r384_face_final_flow_face_final_albedo` (Principled + 1 Image Texture); image `Image_0`, 4096×4096, **packed**. No external dependencies |

**Topology**

* Raw: **350 components**, 16,170 boundary edges, 0 edges >2 faces, 39 non-manifold verts, 4,521 valence-3 verts, 24,162 verts valence >5. Sizes: 125 patches of 1–9, 75 of 10–49, 75 of 50–199, 71 of 200–999, 4 of 1,000+. No closed component in raw topology.
* **After welding at 1e-5 m: 40,709 verts, 122,151 edges, 1 component, 0 boundary edges, 0 non-manifold (>2) edges, 0 collapsed faces, 0 duplicate faces** — again one closed, edge-manifold single shell.
* **Head zone** (patches with bbox reaching z ≥ 1.50 m): **130 raw patches, 21,208 verts, 35,445 tris, 6,749 boundary edges (raw)**; 108 patches fully inside. Largest fully-inside patches: 780 v / 1,369 t (x −0.05…0.085, y −0.07…0.16), 730 v / 1,296 t (x 0.09…0.21), 677 v / 1,174 t, 639 v / 1,124 t, 376 v / 654 t, 360 v / 560 t. No separate eyes/mouth/hair geometry: facial detail is fused + textured. Note the raw patch boxes are skewed (e.g. head-local patches reach x 0.21 and y 0.16) — the saved rest stance is a posed reconstruction, not a symmetrical T-pose.
* Raw mirror symmetry (coarse, indicative only): 0.21 % within 1 mm, 1.42 % within 3 mm.

**Rig, weights, morphs**

* Armature `Sunghoon_Flow_Rig`: **54 bones** = `root` (non-deform) + 53 deform: same body chain as Jay, plus `prop_crown` (parent head) and `prop_scepter` (parent hand.R); fingers 3 bones each.
* Weights: 53 vertex groups, **43 carry weight; 10 groups are empty (zero weight): `clavicle.L/R`, `forearm.L/R`, `thigh.L/R`, `foot.L/R`, `toe.L/R`.** 0 unweighted verts, max 4 influences, all normalized. Weight sums / verts (>0.01): `shin.L` 7,212 / 8,232, `shin.R` 7,228 / 8,422 (the whole legs incl. boots are driven by the shin bones), `upper_arm.L` 4,983 / 6,021, `upper_arm.R` 5,066 / 5,946 (elbows/forearms have no separate weights), `prop_scepter` 4,343 / 4,343, `head` 4,327 / 5,179, `pelvis` 3,573 / 5,551, `chest` 3,457 / 7,162, `prop_crown` 2,916 / 3,227, `spine` 2,283 / 4,671, `neck` 1,288 / 2,050, `hand.R` 593 / 765, `hand.L` 252 / 361; finger groups 6–174 each. This matches the Flow build report's own `group_vertices_above_0.01` (forearm/thigh/foot/toe = 0). **Rig defect: forearm, thigh, foot, toe and clavicle bones are non-functional in skinning.**
* Shape keys: **25 blocks = Basis + 24 targets** (same 24 names as Jay, different order), all slider 0–1, no drivers. Max displacement: `jawOpen` 20.1 mm (431 verts), `viseme_AA` 17.5 mm, `surprised` 16.0 mm, `viseme_O` 13.9 mm, `viseme_U` 12.5 mm, `mouthPucker` 11.6 mm, `blink` 9.5 mm (260 verts), `happy` 8.7 mm, `smile`/`mouthSmile` 8.5 mm, `mouthRound` 7.4 mm; eye/gaze keys are tiny and local: `eyesLeft/Right` 2.9 mm on **23 verts**, `lookUp/Down` 2.5 mm on 23 verts; **`viseme_rest` has zero displacement (0 moved verts)**. Values at save: all 0.
* Actions (**13**, fake-user): Idle 1–49, Laugh 1–25, Nod 1–31, Point 1–47, Regal 1–73, Run 1–17, ShakeHead 1–35, Shrug 1–28, Sit 1–92, Surprise 1–31, Talk 1–49, Walk 1–25, Wave 1–53. Active action on save: `Idle` (slot `OBSunghoon_Flow_Rig`), frame 1; 4 pose bones non-identity; evaluated-vs-rest delta 26.2 mm.
* Object-level intersections: none applicable (single mesh).

---

## 4. Side-by-side summary (current Flow builds)

| Metric | Jay | Sunghoon |
|---|---|---|
| File size | 29,148,968 B | 21,328,086 B |
| Mesh objects / armatures | 1 / 1 | 1 / 1 |
| Verts / tris (raw) | 60,211 / 96,602 | 49,093 / 81,434 |
| Welded verts (1e-5 m) | 48,285 | 40,709 |
| Connected components raw → welded | 832 → **1** | 350 → **1** |
| Boundary edges raw → welded | 22,938 → **0** | 16,170 → **0** |
| Non-manifold edges >2 raw → welded | 0 → 0 | 0 → 0 |
| Height (m) | 1.996 | 1.995 |
| Materials / images | 1 / 1 packed 4096² | 1 / 1 packed 4096² |
| Bones (deform) | 53 (52) | 54 (53) |
| VGs with weight / empty | 52 / 0 | 43 / 10 |
| Max influences | 4 | 4 |
| Shape keys (excl. Basis) | 24 | 24 |
| Actions | 13 | 13 |
| Head-zone raw patches / verts / tris | 242 / 23,370 / 38,010 | 130 / 21,208 / 35,445 |
| Saved state | Idle frame 0, posed | Idle frame 1, posed |

---

## 5. What the prior procedural source code defines (pre-Flow generation)

### 5.1 Jay (procedural): `build_jay.py` + `jay_head.py`, `jay_body.py`, `jay_outfit.py`, `jay_guitar.py`, `geolib.py`

* `build_jay.py` (454 lines) builds 10 mesh objects (`Jay_Face, Jay_Hair, Jay_Neck, Jay_Arms, Jay_Hands, Jay_Shirt, Jay_Jeans, Jay_Shoes, Jay_Guitar, Jay_Strap`), a 53-bone armature, 13 actions, packs images, saves `out/jay.blend` and exports `out/jay.glb`.
* `build.log` (this script's run): **192,978 tris** total; e.g. `Jay_Face` 20,214 v / 38,196 t / 13 material slots; `Jay_Hair` 23,730 v / 46,936 t / 3 slots; `Jay_Guitar` 12,198 v / 21,244 t / 12 slots; `Jay_Shoes` 15,926 v / 29,416 t / 11 slots; 20 packed textures; GLB 21,871,908 B; blend 11,808,210 B.
* `jay_head.py` (902 lines): face = lofted superellipse skull (`PROFILE` table + `superpt`/`face_disp`/`nose_bump` displacement fields) + parametric ears, eyes (`eye_disc` + lids), **layered strand-tube eyebrows** with core ribbon, separate upper/lower lip rings, dark mouth cavity, "small subtle fang hints", a beauty mark/mole; 24 facial shape keys (`KEY_NAMES`, incl. `viseme_*`, `lookUp/lookDown`). Hair = fitted scalp cap + **87 `lock()` swept strands**: top layers 16 specs ×2 sides, curtain fringe 9 ×2, wispy strands 3 ×2, side layers 4 ×2, 13 back/nape, crown quiff 5 ×2; the flyaway loop is `range(0)` (inactive).
* `jay_body.py`: forearms + hands with 5 articulated finger chains (3 segments each, 34 vertex groups; `bone_table()` supplies finger bones).
* `jay_outfit.py`: shirt (loft, collar stand/leaves, placket, buttons, pocket, back yoke/pleat, sleeves with cuffs), jeans (pelvis, belt + buckle, fly stitch, scoop/back pockets, rivets, legs), sneakers (multi-layer sole, upper, overlays, laces as curves in blockout).
* `jay_guitar.py`: axe-shaped bass guitar from an extruded outline + tubes/boxes (11 `tube`, 11 `extrude_poly`, 4 `box` calls) and a strap.

### 5.2 Sunghoon (procedural): `build_sunghoon.py` + `build_core.py`, `face.py`, `hair.py`, `costume.py`, `skeleton.py`, `props.py`, `actions.py`

* `build_sunghoon.py` (147 lines) builds **13 mesh objects** (`Sunghoon_Face, _Neck, _Hair, _TunicBodice, _RoyalTrim, _Trousers, _Boots, _Undersleeves, _PuffSleeves, _Cuffs, _Hands, _Crown, _Scepter`) + `Sunghoon_Rig`, 24 shape keys on the Face, 13 actions. `build.log`: **248,262 tris** (244,446 before modifiers), 130,191 verts, 54 bones, 25 packed images, GLB 14,325,852 B. Export log warns 6 meshes are "not valid" and tangents cannot be calculated (non-triangulated ngons).
* `face.py` (434 lines): head = parametric `head_point(theta, phi)` closed-form sculpted surface on an 88×68 grid; ears as 6 orbs (outer/inner/lobe); eyes per side = sclera orb, iris orb, pupil orb, 2 catchlight orbs, plus 11 swept bands (upper/lower lids, lash line, 2 outer lashes, lower lash, crease); brows = swept tapered band + 2 ridge sweeps per side; lips = swept upper/lower ribbons + mouth crease + inner mouth orb; nostril orbs; **4 beauty-mark orbs** (under-eye, left cheek, right cheek, forehead); 24 shape keys via `build_face_shapes`.
* `hair.py` (168 lines): fitted scalp shell (120×22 grid, off-centre parting) + **43 `hair_lock()` swept, grooved, tapered locks** (10 quiff/front waves, 4 short-side locks, 5 per side in the mirrored side-curtain loop = 10, 4 crown-to-back, 2 top ridge, 7 nape, 6 flyaways).
* `costume.py` (757 lines): tunic bodice (closed loft), overlays (yoke, standing collar, lappet fans, placket/buttons, hero brooch, belt/piping/tassels, hem embroidery), trousers, cavalier boots, arms (undersleeves, puff sleeves, ornate bell cuffs), hands (left open, right curled around scepter); 34 `tube`, 9 `orb`, 7 `sweep`, 3 `vloft` calls plus `build_core` primitives (loft, sweep, tube, torus, gem, box_poly).
* `props.py`: crown (circlet, prongs/leaves, sapphires, pearls) + scepter (shaft, wrapped grip, faceted pommel, finial cage, bands, petals, gems); 13 `orb`, 8 `gem3`, 4 `sweep` calls.
* `skeleton.py`: explicit `bone_list()` (root non-deform, pelvis, spine, chest, neck, head, prop_crown, limbs, 3 phalanges ×5 fingers per hand, thigh/shin/foot/toe, prop_scepter under hand.R), weight functions `w_torso`, `w_neck`, `w_leg`, `w_arm_path`, `w_arm`, `w_finger`.

---

## 6. Procedural backup builds actually measured (`out\*.blend1`)

These are real, openable procedural characters (Blender backup files of the earlier generation); useful as geometry-ceiling reference.

| Metric | `out\jay.blend1` (6,722,071 B) | `out\sunghoon.blend1` (5,566,621 B) |
|---|---|---|
| Objects | 10 meshes + `Jay_Armature` (53 bones, 52 deform) | 13 meshes + `Sunghoon_Rig` (54 bones) |
| Verts / tris | 100,909 / **189,926** | 140,099 / **268,902** |
| Materials / images | 47 / 20 (all packed) | 27 / 25 (**not packed**, relative `//..\sunghoon\textures\*.jpg`, all 25 resolve/exist) |
| Actions | 13 (Guitar, Idle, Laugh, Nod, Point, Run, ShakeHead, Shrug, Sit, Surprise, Talk, Walk, Wave) | 13 (Idle, Laugh, Nod, Point, Regal, Run, ShakeHead, Shrug, Sit, Surprise, Talk, Walk, Wave) |
| Shape keys | 25 on `Jay_Face` | 25 on `Sunghoon_Face` |
| Skin | armature modifier on all meshes; 0 unweighted; normalized | same |
| Face object | 20,785 v / 38,816 t (18,700 quads + 1,416 tris), 78 raw comps; welded 77 comps, 868 boundary edges | 12,058 v / 23,144 t (11,388 quads + 368 tris), 41 raw comps; **158 zero-area faces**; welded: 162 collapsed faces, 14 nm edges, 7 dup faces, 344 boundary edges |
| Hair object | 21,827 v / 43,352 t, 88 comps | 20,461 v / 40,424 t, 95 comps |
| Coarse count vs log | 189,926 vs 192,978 tris → backup is from a slightly different procedural run | 268,902 vs 248,262 tris → likewise |

* Object-level BVH intersections (across objects): **Jay 18 AABB-overlapping pairs, 10 intersecting, 11,755 triangle-pair overlaps** — Face×Hair 7,560 (hair cap/locks penetrating the head/face shells by design of the buffer), Jeans×Shirt 1,029, Jeans×Shoes 664, Arms×Shirt 592, Neck×Shirt 443, Guitar×Shirt 438, Shirt×Strap 332, Face×Neck 269, Arms×Hands 220, Jeans×Strap 208. **Sunghoon 36 AABB pairs, 18 intersecting, 22,558 overlaps** — RoyalTrim×TunicBodice 6,196 (overlays sit on the bodice), Crown×Hair 2,981, Hands×Scepter 2,323, Face×Hair 1,819, PuffSleeves×TunicBodice 1,738, Trousers×TunicBodice 1,417, Cuffs×Hands 1,211, Boots×Trousers 984, PuffSleeves×RoyalTrim 705, Hands×Undersleeves 525, PuffSleeves×Undersleeves 489, RoyalTrim×Trousers 436.
* Welded topology of procedural parts shows genuine construction defects beyond intended overlaps: `Sunghoon_PuffSleeves` 904 non-manifold edges + 480 duplicate faces after weld, `Sunghoon_Crown` 528 nm edges + 448 dup faces, `Sunghoon_Boots` 42 nm edges + 44 dup faces, `Jay_Jeans` 2 nm edges. Most parts are open shells (boundary edges, e.g. `Sunghoon_RoyalTrim` 778, `Sunghoon_Cuffs` 800, `Jay_Shoes` 540, `Jay_Guitar` 544, `Jay_Shirt` 468), while `Jay_Neck`, `Sunghoon_TunicBodice`, `Undersleeves`, `Hands`, `Strap` are closed.

---

## 7. Facefit geometry test — `state_fitted.blend` (4 files)

Two non-identical sets exist:

| | tools copy: `tools\facefit-mpfb\out\{jay,sunghoon}\state_fitted.blend` | reconstruction copy: `reconstruction\facefit\{jay,sunghoon}\state_fitted.blend` |
|---|---|---|
| Size / mtime | Jay 7,136,785 B (12-24 02:59); Sunghoon 14,078,459 B (12-24 03:01) | Jay 7,039,562 B (12-24 21:19); Sunghoon 13,738,425 B (12-24 21:20) |
| Engine | CYCLES + FaceFitCam + 3 lights (ff_key/ff_fill/ff_rim) | BLENDER_WORKBENCH + FaceFitCam only, no lights |
| Mesh objects | `Human` + `Human.high-poly` eyes (552 v / 530 quads / 2 comps / 40 boundary edges / mat `facefit_eyes`) | `Human` only (no eyes mesh) |
| Materials / images | `facefit_face`, `facefit_eyes` + `Material`; 5 images **not packed** (relative `//textures_v3\...` + one absolute MPFB `brown_eye.png`; all resolve/exist) | 1 untextured `Material`, 0 images |
| UV layers | `UVMap`, `facefit_proj` | `UVMap` only |
| Shape keys incl. Basis | **310** (307 with data; nonzero at save: Jay 79, Sunghoon 78) | **311** (308 with data; nonzero: Jay 81, Sunghoon 77); adds `$md-$ma-$ch-$av$mu-min$wg-$id$pr`, order differs |
| `facefit_refine` | value 1; max displacement **37.75 mm** (Jay, 5,804 verts) / **36.48 mm** (Sunghoon, 5,808 verts) | value 1; **33.75 mm** (Jay, 5,800 verts) / **31.15 mm** (Sunghoon, 5,768 verts) |
| Fit params example `$md-$as-$ma-$ch` | 0.2535 | 0.2963 |

**Common facts (measured on all four):**

* `Human` is the **MPFB base human**: 19,158 raw verts / 18,486 quads (36,972 tris), 154 components (visible body 13,380 v + hidden helper geometry such as tights 2,674 v, teeth/tongue/eye helpers), 784 boundary edges, 0 edges >2 faces, **152 vertex groups** (helper/joint/body groups), 0 unweighted, max 4 influences, groups are *not* normalized (weights exceed 1) and **no armature** in any state file (`groups_matching_armature_bones = 0`). `MASK` modifier "Hide helpers" reduces the evaluated mesh to **13,380 verts / 13,378 polys** (validated: evaluated verts = 13,380).
* Rest bbox (Human, raw): x ±0.497, y −0.326…0.110, z −0.027…1.667 → height **1.694 m** (MPFB default scale; the Flow characters are ~2.0 m). Evaluated bbox after helper mask: tools Jay x ±0.5044, y −0.3258…0.0898, z −0.0008…1.5477 (the face keys and refine shift the surface; height cut at 1.55 because hair/helper geometry is hidden).
* **Facial geometry:** fitted head is a proper quad-topology MPFB body; face detail comes from ~79–81 non-zero MPFB target keys (macro targets such as `$md-$as-$ma-$yn` 0.539/0.545, `$md-universal-$ma-$yn-$av$mu-$av$wg` 0.435/0.374, `$md-$as-$ma-$ch` 0.253/0.296, plus regional head/eye/nose/mouth/chin keys) and the `facefit_refine` displacement key. Eyes exist only in the tools copies as a separate 2-component eyeball mesh.
* **Intersections (tools copies only):** `Human` × `Human.high-poly` (eyes) = **486** (Jay) / **515** (Sunghoon) overlapping triangle pairs — eyeballs embedded in the eye-socket region (expected contact; not visually checked). Reconstruction copies: no second mesh → none.
* **Fit error** (`reconstruction\facefit\*\fit_error.json`): Jay RMS **3.60 px** (mean 3.27, max 7.62; RMS 1.51 % of inter-ocular distance); Sunghoon RMS **4.41 px** (mean 3.50, **max 18.43 px outlier**; RMS 2.12 % IOD).
* **Unverified:** which set is the authoritative current fit (files differ; reconstruction copies are newer but stripped of materials/lights/eyes and re-saved in Workbench). Treat the tools copies as the only ones with lookdev/texture setup.

---

## 8. Blockout files (brief; only under `_scrapped-2026-12-24\blender-model`)

| | `jay_blockout.blend` (11,281,593 B) | `sunghoon_blockout.blend` (13,151,913 B) |
|---|---|---|
| Scene | "Jay — Flow-reference model", CYCLES, camera CAM_Flow_Portrait, Studio_World, frames 1–250 | "Sunghoon — Flow-reference model", CYCLES, same camera/world |
| Collections | `MODEL — clean editable parts` (112 objs), `REFERENCES — selected Flow turnaround` (2) | `MODEL — clean editable parts` (106), `REFERENCES…` (2) |
| Objects | **95 meshes + 24 non-mesh** (12 curve objects: boot laces, brows, guitar strap, hair curtain locks; camera, 3 lights, 2 empties) | **83 meshes + 30 non-mesh** (curves: brows, gold piping/scroll trims, hair swept locks, sceptre petals; camera, 3 lights, 2 empties) |
| Verts / tris | 174,772 / **349,128** | 223,362 / **446,442** |
| Materials / images | 17 materials, 2 packed reference images (2720×1530) | 14 materials, 2 packed reference images (2720×1530) |
| Rig / shape keys / modifiers | none | none |
| Main sculpted parts | Head_RefinedSkinSculpt 21,910 v/43,816 t (1 closed comp), Hands 15,728/31,448 (2 comps), Boots 27,456/54,904 (2), Jeans 45,972/91,940 (1), Shirt 49,414/98,824 (1); hair is 8 small closed meshes (Hair_Crown 546 v, Hair_Back 314 v, Hair_Temple/SideMass) + 12 curve locks; 61 Bass_* primitives | Boots 44,476/88,944, PuffSleeves 30,760/61,512, Trousers 42,560/85,116, Tunic 52,758/105,520, Head 21,690/43,376; many small crown/sceptre/belt/brooch primitives; hair 3 closed meshes + 5 curve locks |
| Object-level intersections | 157 AABB pairs, **108 intersecting**, 13,268 tri-pair overlaps. Top: Jeans×Shirt 837, Boots×Jeans 727, Hair_Back×Head 559, Hair_Crown×Head 546, Head×Shirt 522, Boot_Sole×Boots 434/432, Hair_SideMass×Head 349/342, Hair_Temple×Head 334/333, Forearm×Shirt 194/188, Forearm×Forearm cap 188/186, Forearm cap×Hands 184/182 | 178 AABB pairs, **121 intersecting**, 25,453 tri-pair overlaps. Top: Boots×Trousers 2,483, PuffSleeves×Tunic 2,030, Belt×Tunic 952, Trousers×Tunic 944, Tunic×Yoke 816, PuffSleeves×Yoke 721, Collar_Standing×Head 670, Boot gold trim×Boots 602, Hair_Back×Head 561, Hair_Crown×Head 546, Boot trim×Trousers 510 |

Blockouts are static multi-part "clay/reference-guided" baselines (sculpted head/hands/clothes + primitive accessories), not rigged and not textured beyond studio materials.

---

## 9. Top findings

1. **Provenance trap:** the requested `model/` directory was gone (moved to `_scrapped-2026-12-24`). The current `out\{jay,sunghoon}.blend` are **Flow-derived single-mesh reconstructions**, not outputs of the procedural `build_jay.py` / `build_sunghoon.py` sources that sit next to them. Procedural outputs survive only as `out\*.blend1`. Plan Phase 1 against the right lineage.
2. **Flow topology is a single closed shell, not 832 loose parts.** Raw glTF-style split vertices inflate the counts (832/350 components, 22.9k/16.2k boundary edges); welding at 10 µm collapses them to **1 component, 0 boundary edges, 0 non-manifold edges** (48,285 / 40,709 welded verts). All triangles (96,602 / 81,434), no quads/ngons, no collapsed or duplicate faces after weld.
3. **No separable facial/hair/clothing geometry or clean edge flow in the Flow builds.** Head-zone geometry is 23,370 / 21,208 raw verts (38,010 / 35,445 tris) fused into the shell; eyes, lips, teeth, hair are texture/sculpt only. There is no topology suitable for eyelid/eyeball articulation, and no edge-loop-based facial rig without retopology.
4. **Rig defects in Sunghoon Flow:** 10 of 53 deform vertex groups are empty (`clavicle.L/R`, `forearm.L/R`, `thigh.L/R`, `foot.L/R`, `toe.L/R`); legs are weighted to `shin.*` only, arms to `upper_arm.*` only. Jay's Flow rig uses all 52 deform groups.
5. **Morphs exist and deform, but are micro-scale and partly inert:** 24 keys per character (all with non-zero displacement except Sunghoon's `viseme_rest` = 0). Max displacement 17.8 mm (Jay `jawOpen`) / 20.1 mm (Sunghoon `jawOpen`). Eye-gaze keys move only 23 verts (Sunghoon `eyesLeft/Right/lookUp/lookDown`). Shape keys are on the whole fused mesh (jaw motion drags neighbours; no inner mouth/teeth geometry). Visual quality of morphs not judged in Phase 0.
6. **Materials/images are minimal and self-contained:** one Principled + one packed 4096² albedo per Flow character; no external texture dependencies, no node groups/libraries. The texture is doing all facial identity work.
7. **Saved Flow .blend states are posed** (Idle action active: Jay frame 0, Sunghoon frame 1; evaluated-vs-rest deltas 20.2 / 26.2 mm), so measurements/bboxes on save are of the posed state; rest bbox equals the same bounds to <3 mm.
8. **Facefit state is a clean MPFB quad body (13,380 visible verts) with 310–311 shape keys and a working `facefit_refine` delta (31–38 mm), but two non-identical copies exist** (tools: texturised, Cycles, with eyes mesh; reconstruction: untextured, Workbench, no eyes, extra key, smaller refine). Neither copy is rigged (152 MPFB helper/joint groups, no armature). Fit error: Jay 3.60 px RMS (1.51 % IOD), Sunghoon 4.41 px RMS with an 18.4 px max outlier.
9. **Prior procedural work had richer feature decomposition** (separate faces, hair locks, hands, garments, props, 189,926 / 268,902 tris, 47/27 materials) but its own defects: many open shells, non-manifold/duplicate faces (PuffSleeves 904 nm edges/480 dup faces, Crown 528/448, Boots 42/44, Face 158 zero-area faces), heavy intentional-ish interpenetration (11,755 / 22,558 tri-pair overlaps: hair/face, trim/bodice, hands/scepter, etc.).
10. **Blockouts are static multi-part clay baselines** (95 / 83 meshes, 24/30 curves+lights+camera; 349k / 446k tris; 108/121 intersecting object pairs; no rig, no morphs) built against packed Flow reference images.
11. **Stale reporting artifacts** in `out/` (`blend_audit.json`, `jay_manifest.json`) describe neither the Flow builds nor the procedural backups; do not use them as baseline numbers.
12. **Environment is adequate for image work but fragmented:** Blender 5.3.1 with RTX 5060 Ti Cycles (CUDA/OptiX) + MPFB 2.0.18 + glTF; image processing only via the separate Python 3.12 venv (OpenCV, MediaPipe, onnxruntime **CPU-only**); no system Python, no ffmpeg on PATH (Blender's internal FFMPEG format is available). ~295 GB free on C:, ~516 GB on F:.

## 10. Limitations / not verified

* Part-to-part self-intersections inside the fused Flow shells were not tested at triangle level (only object-pair BVH on multi-object files).
* Weld analysis proves edge-manifoldness/closedness after 10 µm welding; vertex-pinch non-manifold vertices, normal consistency, UV overlap quality and texel density were not analysed.
* "Head zone" is a geometric heuristic (bbox reaching z ≥ 1.50 m), not an anatomical segmentation.
* Mirror-symmetry numbers are coarse and indicative only; they do not prove asymmetry of the design.
* 24-morph visual quality, lip-sync readiness, rig deformation quality under animation, and visual likeness are out of Phase 0 scope (only measurable facts reported).
* Which facefit state copy is authoritative is unknown; the scrapped `_scrapped-2026-12-24\reconstruction\` folder (if it holds older facefit runs) was not explored beyond paths needed for this audit.
* Blockout/backup audits are lighter (no per-morph visuals, no sculpt review).

## 11. Artifacts

| Path | Content |
|---|---|
| `reconstruction\reports\phase0_audit.json` | machine-readable audit (environment, per-blend inventories, weights, morphs, weld stats, facefit, blockouts, hashes) |
| `reconstruction\reports\PHASE0_AUDIT.md` | this report |
| `reconstruction\reports\SOURCE_INTEGRITY.md` | copy-integrity report with SHA256 tables |
| `reconstruction\reports\_env_blender.json`, `_env_venv.json` | raw environment probe outputs |
| `reconstruction\audit\*.py`, `hash_sources.ps1` | audit scripts (read-only on sources) |
| `reconstruction\audit\results\*.json` | raw per-blend audit results (out_jay, out_sunghoon, out_*_blend1, ff_*, ffstate_*, blockout_*, flowhead_*, weld_*) |
| `reconstruction\audit\logs_*.txt` | Blender stdout logs of each audit run (each < 4 s) |
| `reconstruction\audit\hash_list.tsv`, `hash_results.json` | SHA256 hashes of 210 rows (design-source copies, scrapped originals, flow-production builders, blockouts, facefit states, tooling, MPFB bases) |
