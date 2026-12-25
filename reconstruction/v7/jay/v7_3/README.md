# reconstruction/v7/jay/v7_3 — Jay facial structure construction (Milestone 03.3)

Branch `v7-jay-organic-blockout`. Started from `v7_1/jay_head_blockout_v7_1.blend` (untouched); v7.1 and all its checkpoints preserved. No hair, no eyelashes/iris decoration/elaborate materials, no Sunghoon. Visual acceptance remains **PENDING**.

## Verdict
- **Priority 1 orbital construction: DONE with real topology.** Both eyeballs are actual UV-sphere volumes (R = 12.5 mm at reference-calibrated positions); both eyelids are a 72-column × 15-row radial quad grid wrapping the eyeball sphere (lid margin → tarsal surface → upper-lid crease + fold ridge → orbital ring on the face plane), welded to `JAY_Blockout` via a clean 230-triangle collar into a 158-vertex elliptical orbital rim. Face + eyelids are one continuous surface; no floating geometry, no goggle ring, no gaps.
- **Priorities 2–5: refined through 87 additional real GUI sculpt strokes** (86 mesh-changed; 1 recorded miss) in calibrated side / front / three-quarter views: brow shelf and glabella, upper orbital hood, infraorbital support, cranium/forehead, nose dorsum/ala/columella, cheek lumps/hollow/zygomatic plane, lips, chin pad, mentolabial crease, mandible border, gonial angle.
- **Result:** the head no longer reads as a lidless mannequin — it now has eyes, eyelids, a brow shelf and a more constructed face, and the improved v7.1 profile is retained (see `review/final_profile_overlay.png`). It is still a stylised clay blockout, not a convincing likeness of Jay: plain spherical eyeballs without iris/lash styling, a rounded cranium, soft remaining cheek/jaw planes, an over-strong brow shelf, and no hair keep visual acceptance open.

## What was built (automated scripted construction — `scripts/build_orbital_v73.py`)
Reference measurements (front reference eye landmarks → calibrated world, stored in `logs/orbital_parameters.json`): iris centres ±0.033–0.036 m (IPD ≈ 66–73 px asymmetry in the reference), eye height Z ≈ 1.4344 m, cornea apex Y ≈ −0.130 m, aperture ≈ 33 mm wide × 9.7 mm tall, outer canthus ≈ 2 mm higher than inner canthus.

| Element | Geometry |
|---|---|
| `JAY_Eyeball_L/R` (separate volumes) | UV sphere 64×32, R = 0.0125 m, centres (±0.0330, −0.1175, 1.4344); material `V73_EyeClay` (slightly darker neutral clay — no iris/pupil/texture). 1,986 verts / 2,048 polys each. |
| Eyelid grid (welded into `JAY_Blockout`) | per eye 72 columns (36 upper + 36 lower) × 15 rows = 1,008 quads. Row 0 = aperture margin hugging the eyeball (R_lid = R_eye + 1.1 mm); canthal floor keeps corners ≈ 7 mm in front of eye-centre depth; supratarsal crease groove (row s≈0.20) + soft fold ridge (s≈0.31); subtle lower-lid sulcus + fullness; row 14 = orbital ring on the original face plane (A 22.0 × 14.8 mm ellipse). |
| Orbital window + collar | the old v7.1 socket slot/shelf is cut out (9,012 faces per eye, elliptical window 24.0 × 16.6 mm); its 158-vertex boundary loop is relaxed into a smooth oval rim and bridged to the 72-vertex orbital ring with 230 angular-merge triangles (the only triangles in the body: 460 total). |
| Topology result | `JAY_Blockout` 54,679 verts / 54,596 polys (54,136 quads + 460 tris), 0 non-manifold non-boundary edges; boundary loops = neck cut 216, aperture margins 72 × 2 (natural free lid margins), hidden old socket-bowl rims 90 × 2 and 40 × 2 (inside, behind the eyeballs). |

Construction iterations and defects fixed (all during this milestone, logged in scripts + report): v1 flange patch → "goggle ring"; v2 welded radial patch → saw-tooth canthal folds; v3 clean grid + collar → three bugs found via ray-casts and fixed: bowl-interior contamination of the ring depth samples (holes), canthi 12 mm too deep (lateral fin), 15th-percentile depth estimate mixing bowl/front verts (upper-lid hole).

## GUI sculpting after construction (real viewport strokes; guided by original references)
| Stage | Checkpoint | Views (strokes) | Content |
|---|---|---|---|
| s1 | `v73_s1_orbital.blend` | — (scripted construction) | orbital windows, welded eyelids, eyeballs; first render/compare |
| s2 | `v73_s2_brow_orbit.blend` | front 9, TQ 3 (12) | Draw ADD brow shelf ×3, upper orbital hood, infraorbital support, glabella; Smooth blends; TQ brow arch |
| s3 | `v73_s3_cranium_forehead.blend` | side 4, front 8, TQ 6 (18, 17 changed) | crown dome down/back (Grab + Smooth); upper-face width & temple grabs; soft temporal line (Draw + Smooth); forehead plane blend; TQ cranium/temple rounding + blends. 1 miss: side front-top dome grab. |
| s4 | `v73_s4_nose_cheeks.blend` | TQ 14, front 9 (23) | TQ temple-cranium ridge blend (Smooth ×4 + Draw fill + Smooth), cheek-lump smoothing ×3, hollow softening, zygomatic lower border + Inflate, alar wing, cheek-to-nose blend; front dorsum ridge ×2, lateral nasal walls, tip, columella, alar wings, nose-side + temple blends |
| s5 | `v73_s5_jaw_chin_lips.blend` | front 9, side 4, TQ 9 (22) | lips (upper with cupid's bow, lower, mouth corners), chin pad, mandible border, nasolabial/buccal transition, mentolabial soften, jaw/cheek blend, TQ mandible border, gonial angle, lip volume, jowl SUBTRACT + blends |
| s6 | `v73_s6_final.blend` = `jay_head_blockout_v7_3.blend` | TQ 7, front 3, side 2 (12) | final Smooth/Draw polish of the residual temple-cranium groove, crown bumps, temple & forehead-crown blends |

**Totals: 87 GUI strokes (86 changed), 39 three-quarter / 38 front / 10 side.** Sculpt edits vs v7.1: 17,023 body verts moved > 0.1 mm from the nearest v7.1 vertex, max 5.51 mm (`logs/verification.json`).

## Acceptance criteria check
1. **Eye volumes and eyelids properly constructed — YES (construction):** real sphere volumes inside welded eyelid shells with margins, crease and canthi; see `review/final_orbit_closeups.png` and `review/final_topology_orbit.png`. Eyelid refinement (lash line, fold asymmetry, tear trough) is still basic.
2. **Recognizable orbital structure from three-quarter — PARTLY:** TQ now shows brow shelf, upper/lower lids, crease, canthi and recessed eyeballs; it reads as a humanoid orbital region rather than an empty socket, but plain grey spheres without iris/lash styling keep it stylised.
3. **Improved side profile retained — YES:** `review/final_profile_overlay.png` — outline still covers reference forehead/brow/nose/lips/chin; nose tip, lips, chin unchanged in silhouette except small S5 lip/chin volume tuning.
4. **More accurate forehead/cranium proportions — PARTLY:** crown lowered/flattened in side & front, upper-face width and temples reduced, temporal line added, forehead blended; the cranium remains rounder/larger than ideal and a faint TQ temple-cranium groove persists.
5. **Defined but natural cheek/jaw planes — PARTLY:** cheek lumps smoothed, hollow softened, zygomatic plane and mandible border added, gonial angle suggested; the TQ near cheek/jaw still shows lumpy softness and the brow shelf reads heavy from three-quarter.
6. **No floating geometry / visible intersections / artifacts — IMPROVED:** eyelids welded (no seam ring/float); known residuals: hidden inner socket rims behind eyeballs (not visible), collar triangles, residual TQ temple-cranium groove line, slightly puffy upper-lid rims, small lid-edge irregular creases at the outer canthus.
7. **Materially closer to Jay — PARTLY:** clearly closer in construction than v7.1 (eyes, lids, brow structure, nose dorsum, lips) but not yet a convincing likeness (no hair, stylised eyes, cranium).

## Files (`reconstruction/v7/jay/v7_3/`)
- `jay_head_blockout_v7_3.blend` (= `checkpoints/v73_s6_final.blend`), `checkpoints/v73_s1_orbital … v73_s6_final.blend`
- `renders/s1_orbital…s6/final/final_hi/topology/` — calibrated neutral-clay renders (1× native + framed) + 3× hi-res + wire renders
- `comparisons/s1_orbital…final/` — framed side-by-side, 50% overlay, silhouette overlay, 4-view sheets, framing metrics
- `review/` — `final_clay_4view.png`, `final_ref_vs_clay_4view.png`, `final_orbit_closeups.png`, `final_orbit_{front,threequarter,side}.png`, `final_profile_overlay.png`, `final_topology_orbit.png`, `final_topology_orbit_{front,threequarter,side}.png`, `evolution_threequarter_strip.png`
- `screens/` — live GUI session screenshots (before/after)
- `logs/` — raw GUI controller logs (`s2…s6.json`), `orbital_parameters.json`, `verification.json`
- `scripts/` — `build_orbital_v73.py`, `render_v7_3.py`, `render_topology_v73.py`, `make_compare_v7_1.py` (copy), `make_review_v73.py`, `sculpt_s2…s6.py`, `v7lib.py`, `gui_ctl_v7.py`, `live_helper.py`
- `DISCREPANCY_REPORT_v7_3.md`, `OPERATION_LOG_v7_3.md`

## Reproduce
```powershell
blender -b --factory-startup -P scripts/build_orbital_v73.py            # scripted orbital construction on a copy of v7.1
python scripts/sculpt_s2_brow.py ; ... sculpt_s3_cranium.py ; sculpt_s4_nose_cheeks.py ; sculpt_s5_jaw_lips.py ; sculpt_s6_polish.py   # live GUI
blender -b --factory-startup -P scripts/render_v7_3.py -- --blend jay_head_blockout_v7_3.blend --out renders/final --tag jay_v73_final
python scripts/make_compare_v7_1.py --stage final --render-dir renders/final --tag jay_v73_final --out comparisons
blender -b --factory-startup -P scripts/render_topology_v73.py -- jay_head_blockout_v7_3.blend renders/topology jay_v73
python scripts/make_review_v73.py
```
