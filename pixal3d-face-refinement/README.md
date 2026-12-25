# Pixal3D / Flow face refinement for Marshall Lee (Jay)

Adds the Google Flow face-reference + Pixal3D + Blender refinement pass for Jay
(Marshall Lee) on top of the existing head reconstruction repository.

Branch: `pixal3d-face-refinement`.

## Pipeline

1. **Google Flow references** (`pipeline/make.mjs`, `_build_face_jobs.mjs`, `_build_refined_jobs.mjs`)
   - 8 ultra-detailed face references from the approved closeup (front, 3/4 left/right,
     profile, 2x2 head-turn grid, eye macro, mouth/fang macro, untextured clay 2x2 grid).
   - `jay_refined2_face_front_v1.jpg`: identity-locked refinement using the real source
     portrait (`references-2026/jay_base.jpg`) with explicit small/narrow eye constraints.
   - Outputs are in `references/`.
2. **Pixal3D single-image head generation** (`pipeline/run_face_pixal.py`, `run_refined_pixal.py`)
   - ComfyUI 0.49.0 native Pixal3D nodes, 1024 resolution, 400k target faces, 12/8/8 steps.
   - Inputs are rembg-matted, squared 1024 px views (`pipeline/prep_face_inputs.py`).
3. **Blender cleanup** (`pipeline/baku_cleanup_glb.js`, `baku_cleanup_body.js`)
   - Loose geometry removed, verts welded, degenerate faces dissolved, normals consistent,
     smooth shading, normalised to 0.30 m (bust) / 1.80 m (body), base at Z=0.
4. **Landmark-aligned face texture bake** (`face_align_warp.py`, `full_align_warp.py`,
   `bake_aligned_face.py`, `build_dark_head.py`)
   - MediaPipe 478-landmark affine fit aligns the refined front reference to the clay bust
     (mean error ~3.9 px at 1024).
   - Orthographic projection with camera z-buffer + depth-gradient gate onto the clay
     mesh's existing UV atlas; unprojected neck texels get a skin fallback, back hair is
     filled to charcoal.
5. **Body multi-view pass** (`run_pixal3d.py jay 3view` from the earlier pipeline)
   - 3-view Pixal3D (front/back/side approved turnarounds): 90 s, 700k tris, PBR, 1.80 m.
6. **Head + body merge** (`baku_merge_head.js`)
   - Body cut at z = 1.505 m (collar top / old-chin split); bust cut at y = 0.100,
     scaled 1.58x to match the body's original head height/width, neck base seated at
     1.49 m inside the collar, top ~1.806 m.

## Deliverables

| File | What |
|---|---|
| `models/jay_clay_front_00001_full_refined.glb` | Refined clay-front bust with aligned source face + hair/shirt projection |
| `models/jay_clay_front_00001_aligned_refined.glb` | Face-only aligned projection variant |
| `models/jay_head_dark_refined.glb` | Head-only texture variant used for the merge (skin fallback on neck, charcoal back hair) |
| `models/jay_body_3view_00001_clean150k.glb` | Cleaned 150k body, 1.80 m (original soft head still present) |
| `models/jay_full_refined_head.glb` | Full character: refined head merged onto the body |
| `references/` | New Flow face references + selected 1024 px views + refined v2 front |
| `previews/` | Colour/clay renders and neck inspection close-ups |

## Known limitations

- Planar face projection only covers frontal surfaces: 3/4 far cheek/ear and profile
  retain clay/approximate texture.
- The body has no real neck geometry (old head sits on the collar), so the refined head
  is seated into the collar; a thin collar-rim line is still visible in extreme close-up.
- Merged result is static, unrigged, ~825k tris.

## Reproduce

Requires the working tree on the build machine at
`F:\jayhooncse\character-production` (Flow headless Edge profile on CDP 9333, ComfyUI
0.49.0 on 8188, Baku/Blender 5.3, and the TripoSR/reconstruction venv for the Python
bake scripts). Scripts are copied as-run.
