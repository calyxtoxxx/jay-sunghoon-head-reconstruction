# Milestone 03.1 — v7.1 Jay organic blockout refinement report

**Branch:** `v7-jay-organic-blockout` (continues from v1; v1 files and checkpoints untouched)
**Base / approved working file:** `reconstruction/v7/jay/jay_head_blockout_v1.blend`
**Final v7.1 project:** `reconstruction/v7/jay/v7_1/jay_head_blockout_v7_1.blend` (= `checkpoints/v71_s5_final.blend`)
**Date:** 2026-12-25

## Verdict

- **Improvement is real and verified.** v7.1 is sculpted from the existing v1 sculpt through **92 additional real GUI viewport strokes (84 mesh-changed; 8 deliberate misses recorded)**: 43 in the calibrated **side** view, **38 in the calibrated three-quarter view (new: actual TQ sculpting)** and 8 in the front view, plus 3 in TQ-side-front combined session. Comparing GUI-saved v1 → v7.1: **27,558 vertices (39.2%) changed > 0.05 mm, max 10.48 mm, mean 0.41 mm**, X-symmetry correlation 1.000.
- **Profile silhouette is now close.** Objective row-by-row side-silhouette comparison against the original reference over the visible skin band (rows 400–672): mean |error| **5.7 → 3.8 px (≈2.1 → 1.4 mm)**, RMS 7.4 → 4.9 px, worst sculpt-behind error 15 → 12 px (5.7 → 4.5 mm), worst sculpt-ahead error 19 → 13 px (7.2 → 4.9 mm). Nose tip now at the reference tip coordinate (delta +0.2 px), forehead upper/mid within 1.2–1.4 px of the hand targets, brow/glabella pulled back ~6–8 px.
- **Three-quarter and upper-face forms are improved** (actual TQ sculpting: cheek hollow, zygomatic prominence, midface support, jaw transition, temple width, crown dome) and the perioral regression temporarily created by the side-view profile strokes was repaired with TQ Smooth/Draw.
- **Visual acceptance remains PENDING and is NOT claimed.** The head is still a hairless, eyelid-less blockout and does not yet read as a convincing Jay likeness: lidless open eye sockets, missing hair, a residual near-side temple/forehead ridge in three-quarter, a slightly gaunt cheek hollow, modest lip volume and a still-round cranium keep it below "recognizable Jay". Silhouette numbers alone are not treated as success.

## 1. Priority 1 — Profile (side reference)

### 1a. Evidence-based reinterpretation of the v1 discrepancy table
Before sculpting, the v1 "hand target" table was checked against the objective reference **silhouette** (foreground edge of the reference photo row by row; `scripts/silhouette_profile.py`) and a 4× grid crop of the side reference with the sculpt contour. Two findings changed the plan:

1. The v1 "subnasale at u=560, 12 mm too shallow" target was an **internal** landmark (hidden behind the alar wing), not the profile silhouette. The reference silhouette under the nose runs from tip (u≈614, v 496–502) through alar base (u≈597, v 520) to upper lip (u≈574–579, v 532–556). In v1 the sculpt receded ~11–15 px too early at rows 520–532 — i.e. the nasal base / upper lip region sat **behind** the reference contour, not in front.
2. The v1 hand target for the upper lip (u≈554) was the inner lip-contact line; the visible reference lip contour is at u≈578–579 (v 550–562). v1's centre-line lip already sat ≈574 there (only ≈2 mm behind the silhouette).

Because the milestone also asked to move the upper lip ≈5 mm backward, session P1a first did that (≈2 mm centre-line) and pulled the nasal base back — this made the silhouette worse at the lips. From P1e onward the sculpt was steered by the **calibrated silhouette + visual comparison**, bringing the nasal base, upper-lip root, upper lip, mouth corner and lower lip forward onto the reference contour, and tucking the lower chin contour back. The **brow/glabella reduction** requested in the brief is supported by the visible brow skin edge under the bangs and was performed (δ ≈ 6–8 px back at rows 320–345).

### 1b. What was actually sculpted in the side view (43 strokes)
| Session | Strokes (changed) | Content | Checkpoint |
|---|---|---|---|
| P1a | 9 (9) | Grab: nasal base pull-back ×2, nose tip forward, upper lip back ×2, philtrum, lower lip; Smooth nasal-base/lip transitions | `v71_p1a_profile_nasal_lip.blend` |
| P1b | 9 (6) | Grab: nose tip forward, tip underside, alar base (missed), upper-lip top, upper lip forward, lower lip (missed), lower chin tuck ×2; Smooth | `v71_p1b_profile_silhouette.blend` |
| P1c | 11 (10) | Grab: tip forward, underside forward, alar base (missed), mouth corner, lower lip, brow/glabella back ×2, forehead mid back; Smooth forehead-brow-glabella, brow-nasion, nasal-base-lip | `v71_p1c_profile.blend` |
| P1d | 4 (1) | Grab/Draw attempts started outside the clay (missed; logged); Smooth blend | (not a milestone checkpoint) |
| P1e | 5 (5) | Grab started ON the current surface: nasal base/upper-lip root forward, upper-lip top forward, upper lip/mouth corner forward, columella underside forward; Smooth | `v71_p1e_profile.blend` |
| P1f | 5 (5) | Grab: brow/glabella back (large pass ×2), frontal brow-top back; Smooth forehead-brow-glabella and brow-nasion blends | `v71_p1f_profile.blend` |

The "missed" strokes are kept in the operation log for honesty: Grab/Draw only affect the mesh when the cursor starts on the clay; 8 strokes did not. All other strokes are checksum-verified.

### 1c. Final profile numbers (calibrated projections of GUI-saved checkpoints, mm)
| Landmark (side ref row v) | v1 | v7.1 | Reference silhouette / hand target | v7.1 vs reference silhouette |
|---|---|---|---|---|
| forehead top (245) | 565.5 | 563.0 | 568* | +5.0 px behind (hair-covered row*) |
| forehead up (270) | 576.5 | 571.2 | 570* | −1.2 px |
| forehead mid (291) | 584.2 | 576.4 | 575* | −1.4 px |
| brow top (320) | 595.9 | 586.8 | ~578* | −8.8 px (−3.3 mm) |
| glabella (345) | 594.8 | 588.8 | ~574–580* | −14.8 px vs hand target (−5.6 mm) |
| nose tip (496) | 607 | 612 | 614 | −2 px (−0.8 mm) |
| nose tip (497) | 608.3 | 612.8 | 613–614 | −0.2 px |
| tip underside (508) | 599 | 603 | 611 | +8 px behind (3.0 mm) |
| alar base (520) | 582 | 589 | 597 | +8 px behind (3.0 mm) |
| nasal base notch (526) | 565 | 575 | 579 | +4 px behind (1.5 mm) |
| upper lip (550 / 556) | 574 / 573 | 576 / 576 | 577 / 579 | +1 / +3 px |
| mouth (574) | 563 | 572 | 567 | −5 px ahead |
| lower lip (592) | 555 | 560 | 564 | +4 px behind |
| chin front (616–628) | 548–549 | 548 | 548 | 0 px |
| chin bottom (658 / 670) | 552 / 545 | 548 / 539 | 541 / 526 | −7 / −13 px ahead (2.6 / 4.9 mm) |

*Rows above the brow are covered by hair in the reference; targets there are soft estimates (not used as acceptance evidence).

## 2. Priority 2 — Three-quarter sculpting (mandatory; now actually done)

The calibrated three-quarter camera (yaw +27.64°, 765×735) is now an active sculpting view with its original reference aligned behind the clay; the viewport alignment is now correct (previously the portrait side reference was scaled 5.8% too small; see §4 and `FRAMING_QA_REPORT.md`).

- **P2a (10 strokes, TQ):** Smooth ×7 across lips/muzzle, philtrum line, nasolabial grooves, chin; Draw SUBTRACT buccal hollow ×2; Inflate zygomatic. **This repaired a real regression**: the side-view profile strokes had left the perioral region puckered/ridged in front/TQ (see `comparisons/p1f/threequarter_side_by_side_framed.png`); after P2a the mouth is clean again (`comparisons/p2a`).
- **P2b (15 strokes, TQ):** Grab ×4 (temple width ×2, upper-cranium side rounding ×2); Draw SUBTRACT ×3 (buccal hollow ×2, jaw-side plane); Draw ADD ×5 (midface support, mandibular border, chin pad, upper lip, lower lip); Inflate zygomatic; Smooth chin notch + lip line. Result: defined zygomatic prominence, leaner cheek with visible hollow, firmer jawline transition, slightly narrower temples.
- **P3 / P4 (TQ parts, 13 strokes):** Smooth the temple/forehead ridge and forehead dome, Grab crown top down, Draw ADD cheek-top support, cheek-plane blend.
- Total three-quarter strokes: **38** (P2a 10, P2b 15, P3 7, P4 6) — all checksum-verified.

## 3. Priority 3 — Cranium & forehead

- **Side view:** forehead upper and mid pulled back 5 px each (hand targets 570/575 now hit within 1.2–1.4 px), forehead-brow-glabella blends with Smooth; crown top-down Grab missed (cursor above crown) — the TQ crown Grab succeeded instead.
- **Three-quarter view:** crown dome lowered (Grab), upper cranium side rounding reduced, forehead dome horizontally blended, temple-forehead ridge blended; temple width reduced with two Grabs (X symmetry mirrors both sides).
- **Front view:** temple transition blended with Smooth, slight soft Inflate for convexity, lips re-balanced (+2 Draw ADD, blend Smooth).
- **Result:** upper-face silhouette in front and TQ is slightly narrower and the dome reads less spherical; however the cranium remains rounder than ideal and the TQ near-side temple still shows a faint ridge (see §5). No back-of-head detail was invented: the back reference is hair-covered and was used for observation only.

## 4. Priority 4 — QA framing investigation and fix

**Finding:** the silhouette touched the bottom boundary in every view because **the sculpt's neck base / shoulder shelf extends 68–171 px below the calibrated reference crop bottom** (front 104 px, three-quarter 136 px, side 68 px, back 171 px; overflow vertices are all in Z 1.266–1.332 m). The **chin is not clipped**: lowest chin centre-line Z ≈ 1.336 m (≈ 690 px, ~90 px above the front crop bottom). The original reference images are themselves cut by the crop at the neck/shoulders, so the calibrated crop edge is a reference-crop limit, not a camera clipping error.

**Fix (consistent for all views, no per-view resizing):** `scripts/render_v7_1.py` renders every view onto a canvas `W × (H + 200)` with the **same calibrated camera scale (px/m) and the same principal point**; the original reference crop occupies rows 0…H-1 at the identical pixel grid, and the +200 bottom rows show sculpt-only geometry. `scripts/make_compare_v7_1.py` rebuilds side-by-side, 50% overlay and silhouette overlays on these canvases with a dashed "reference crop ends here" line and `framing_metrics.json`.

| View | Ref crop (W×H) | Overflow below crop (px) | v7.1 mask bottom margin on framed canvas (px) | Touches canvas edge |
|---|---|---|---|---|
| front | 825×780 | 104 | 96 | no |
| threequarter | 765×735 | 136 | 64 | no |
| side | 735×780 | 68 | 132 | no |
| back | 780×720 | 171 | 29 | no |

(Exact values per stage are in each stage's `framing_metrics.json`; all v7.1 comparisons were recalculated on the corrected framing.)

**Additional alignment defect found & fixed:** Blender sizes an image empty by the larger image dimension, so the portrait side reference (735×780) was displayed **735/780 = 0.942× too small** relative to the calibrated camera frame in the v7.0 viewport overlay (and the side-view reference-to-screen mapping was 5.8% off). `scripts/align_refs_v71.py` sets each reference empty's display size so its displayed width equals the calibrated orthographic width; the side viewport overlay now fills the camera frame (detected frame at zoom 25: front 766×724, side 682×724, three-quarter 754×725, back 784×724; height identical, width = height × reference aspect). The delivered v1 QA renders/comparisons were never affected (they use their own calibrated camera math), and v7.1 sculpting started from a fresh copy of the v1 blend.

## 5. Priority 5 — Visual correction loop (summary)

| Loop | Stage | Three most significant discrepancies found | Action taken |
|---|---|---|---|
| 0 | v1 final | (from v1 report) muzzle/nasal base profile, brow projection, lidless/round midface | re-analysed with objective silhouette; see §1a |
| 1 | P1a/P1b (side) | nose tip/underside & nasal base behind reference contour; upper lip regressed behind silhouette after P1a; v1 profile had no clean nasal-base break | P1c–P1f: tip/underside/lip forward from the surface, chin bottom tuck, brow back + Smooth |
| 2 | P1f (three views) | **TQ regression**: perioral ridges/puckered lips from side strokes; chin lump; TQ temple ridge from first temple grabs | P2a TQ Smooth repair + initial hollow/zygomatic; P2b TQ shaping (hollow, zygomatic, midface, jaw, lips, chin, temple); P3/P4 blends |
| 3 | P3 | TQ temple-forehead crease persisted; cheek hollow slightly harsh; forehead dome still tall; front temple waist | P4: TQ Smooth ridge blends, cheek-plane blend, crown Grab, front lip volume + temple blend |
| 4 | final v7.1 | **remaining:** (1) still a bald, lidless blockout — empty sockets and missing hair dominate any "Jay" reading; (2) TQ near-side temple/forehead residual ridge and slightly gaunt cheek hollow; (3) nose underside/alar base still ~3 mm behind reference silhouette, bridge slightly convex (+7 px), brow ~3–6 mm forward vs visible skin target, chin bottom ~3–5 mm ahead; forehead/cranium still rounder/higher than ideal; lips still slightly thinner than reference | documented as pending; not hidden |

## 6. Before/after verification (v1 → v7.1)

- Geometry: 70,253 verts / 70,144 quads unchanged (editable dense sculpt mesh, not retopology). **27,558 verts (39.2%) changed > 0.05 mm vs v1, max 10.48 mm, mean 0.41 mm; vs original base: 51,505 verts (73.3%) moved > 0.05 mm; X-symmetry correlation 1.000, median L/R difference 0.000 mm** (`logs/verification_summary.json`, `logs/verification_vs_v1.json`).
- Side silhouette (face band rows 400–672): mean |err| 5.7 → 3.8 px; RMS 7.4 → 4.9 px; max behind 15 → 12 px; max ahead 19 → 13 px (`logs/silhouette_v1_before.txt`, `silhouette_v71_final.txt`).
- Front face half-widths unchanged within ±0.3 mm (v1 was already within +0.7…+2.5 mm): Z 1.37–1.43 final 54.9 / 59.9 / 64.1 / 66.2 / 67.8 / 69.3 / 71.5 mm.
- Visual before/after: `comparisons/before_after/before_after_4view.png`, `before_after_silhouette_pair.png`, `<view>_before_after.png`; final framed compares: `comparisons/final/`.

## 7. Remaining limitations / next steps

1. **Likeness blockers (unchanged):** no eyes/eyelids/lashes were allowed, so the sockets are empty apertures; no hair. These dominate the visual read and cannot be fixed by further silhouette tuning.
2. **TQ temple/forehead:** a faint ridge remains on the near side; needs another TQ Smooth/Grab pass with a lighter brush and render check. Cheek hollow could be filled ~1 mm (TQ Draw ADD / Inflate) to avoid a gaunt read.
3. **Profile residuals:** nose underside/alar base forward ~3 mm around rows 504–522; chin bottom back ~3 mm; nose bridge slightly convex; brow 3–6 mm forward vs the visible skin edge; forehead/cranium dome still tall/round in TQ.
4. Side-view Grab strokes on the mouth with X symmetry should be avoided for lip-depth tweaks (they distort the perioral surface in 3/4); use TQ Draw ADD/SUBTRACT with small radius instead.
5. No hair, decorative details, eyes/lashes, Sunghoon work, procedural replacement or displacement; final organic retopology still not started.

## 8. Files (all under `reconstruction/v7/jay/v7_1/`)

- `jay_head_blockout_v7_1.blend` — final editable project (copy of `checkpoints/v71_s5_final.blend`; work copy `work/jay_v7_1_work.blend`).
- `checkpoints/` — `v71_p1a_profile_nasal_lip`, `v71_p1b_profile_silhouette`, `v71_p1c_profile`, `v71_p1e_profile`, `v71_p1f_profile`, `v71_p2a_tq_repair`, `v71_p2b_tq_shape`, `v71_p3_cranium_forehead`, `v71_s5_final` (plus `v71_p1d_profile`).
- `renders/<stage>/` — `s0_v1_final`, `p1a`, `p1b`, `p1c`, `p1d`, `p1e`, `p1f`, `p2a`, `p2b`, `p3`, `final`: native clay/alpha, framed clay/alpha, framing json.
- `comparisons/<stage>/` — framed side-by-side, 50% overlay, silhouette overlay, 4-view sheets, framing_metrics.json; `comparisons/before_after/`.
- `screens/` — live GUI screenshots of each session (side/TQ/front viewport with reference overlay behind clay, brush headers).
- `logs/` — raw controller logs (`p1a…p4`), profile metrics (`metrics_*.json`), silhouette tables, verification JSONs.
- `scripts/` — v7.1 tools (align_refs_v71, v7lib, gui_ctl_v7, live_helper, render_v7_1, make_compare_v7_1, make_before_after_v71, silhouette_profile, profile_metrics, verify_v71, sculpt_p1a…sculpt_p4_polish).
- `FRAMING_QA_REPORT.md`, `OPERATION_LOG_v7_1.md`, `README.md`.
