# v7.1 QA framing & reference-alignment report

## 1. Why every silhouette touched the bottom boundary

Diagnostic: `scripts/profile_metrics.py` / the headless projection analysis (`logs` + summary below) projected all 70,253 vertices of the v1 sculpt through the four frozen calibrated cameras and compared them with the reference crop rectangles.

| View | Crop W×H | Mesh v_max (px) | px below crop | vertices below | Z range of overflow (m) | chin centre-line lowest Z (m) |
|---|---|---|---|---|---|---|
| front | 825×780 | 884.3 | 104.3 | 2,422 | 1.266 – 1.304 | 1.336 (≈ v 690, inside crop) |
| threequarter | 765×735 | 870.8 | 135.8 | 2,917 | 1.266 – 1.316 | 1.336 |
| side | 735×780 | 847.6 | 67.6 | 1,293 | 1.266 – 1.290 | 1.336 |
| back | 780×720 | 891.1 | 171.1 | 4,469 | 1.266 – 1.332 | 1.336 |

**Conclusion:** the chin and all facial geometry are inside every calibrated crop. The geometry that crosses the bottom boundary is only the **neck base / shoulder shelf** (the sculpt's cut base at Z = 1.266 m and the collar/shoulder surface up to Z ≈ 1.33 m). The four original reference images are themselves cropped through the neck/shoulders at the bottom edge, so with the calibrated crop the sculpt silhouette necessarily continues past the same boundary. The old QA canvas had no room below the reference crop, so the silhouette mask appeared to "touch the boundary" in every view.

## 2. Framing correction (consistent, no per-view resizing)

- Every view is rendered on a canvas **W × (H + 200 px)** with the **same calibrated orthographic camera scale (px/m) and the same principal point (cx, cy)** as the native reference crop. Rows 0…H−1 are pixel-identical to the native calibrated render; rows H…H+199 contain only sculpt geometry. No view is scaled, cropped or re-centred; the 200 px bottom pad is identical for all four views.
- `scripts/render_v7_1.py` writes `<tag>_<view>_framed.png` / `_framed_alpha.png` + `framing_<tag>.json` (and unchanged native-crop renders).
- `scripts/make_compare_v7_1.py` builds side-by-side, 50% overlay and silhouette overlay on the framed canvas. The original reference is pasted at rows 0…H−1; rows below the dashed line are a neutral "beyond original reference crop — sculpt-only" panel (no reference pixels are invented). `framing_metrics.json` records mask bbox, margins and boundary contact.
- Every v7.1 stage comparison was regenerated with this pipeline (`comparisons/<stage>/`).

### Final v7.1 framing metrics

| View | Canvas | Mask bbox (x0,y0,x1,y1) | Extent below reference crop | Bottom margin to canvas edge | Left / right margin | Touches canvas edge |
|---|---|---|---|---|---|---|
| front | 825×980 | 22,165,781,884 | 104 px | 96 px | 22 / 44 px | **no** |
| threequarter | 765×935 | 4,149,685,871 | 136 px | 64 px | 4 / 80 px | **no** |
| side | 735×980 | 52,136,613,848 | 68 px | 132 px | 52 / 122 px | **no** |
| back | 780×920 | 18,201,752,891 | 171 px | 29 px | 18 / 28 px | **no** |

(Three-quarter left margin is 4 px because the ear touches near the left crop edge in the native reference frame — inside the canvas, not clipped.)

## 3. Viewport reference-overlay scale bug found and fixed

- In v7.0 the reference image empties were created with `empty_display_size = ortho_width`. Blender sizes an image empty by its **larger image dimension**, so the portrait side reference (735×780) was displayed 735/780 = **0.942× too small** relative to the calibrated camera frame (and the side-view reference→screen mapping used for stroke placement was 5.8 % off).
- Fix (`scripts/align_refs_v71.py`): for portrait references the empty display size is set to `ortho_width × (H/W)` so that the **displayed width always equals the calibrated orthographic width**. All four views now detect camera frames at viewport zoom 25 with identical height (≈724 px) and width = height × reference aspect: front 766 px, threequarter 754 px, side 682 px (before: 638–641 px), back 784 px.
- This affected only the v7.0 *viewport overlay/stroke mapping*, never the delivered v1 renders or silhouette comparisons (those use the calibrated camera math of `render_v7.py`). v7.1 sculpting started from a fresh copy of `jay_head_blockout_v1.blend` (`work/jay_v7_1_work.blend`) with corrected alignment.
