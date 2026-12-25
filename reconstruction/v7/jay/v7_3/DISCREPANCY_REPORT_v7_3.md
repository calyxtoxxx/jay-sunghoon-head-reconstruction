# v7.3 discrepancy report — Jay facial structure construction

## Starting point
v7.1 final (`v7_1/jay_head_blockout_v7_1.blend`, 70,253 verts, open lidless sockets, brow/cranium/cheek/jaw issues). The v7.1 review verdict (profile improved, three-quarter mannequin-like, no orbital anatomy) drove all corrections. Original Jay references only (`references/views/jay`), frozen calibrated cameras, neutral clay.

## Visual loop (save → render → compare → inspect → correct)
1. **s1 orbital construction** — rendered front/TQ/side: first welded attempt v1 had a goggle ring; v2 radial weld had saw-tooth canthal folds; v3 grid+collar had missing-lid holes (ray-scan diagnostics: bowl-interior depth contamination, canthi 12 mm too deep, percentile depth error). Final construction (v3 + canthal floor + front-most depth sampling) passes close inspection from front, TQ and side: eyeballs sit behind lids, no gaps/fins/poke-through.
2. **s2 brow shelf** — after s1 the upper orbit was blank and eyes read flat; brow ridge, glabella, upper hood and infraorbital support built with Draw + Smooth in front and TQ → brows now overhang the eyes; new defect: brow shelf slightly heavy in TQ (accepted, noted).
3. **s3 cranium/forehead** — front/side still showed a tall spherical cranium and wide upper face; crown lowered/flattened (side Grab + Smooth, front Grab), temples & upper-face width reduced, temporal line + plane blends added → front silhouette narrower, crown lower; new defect introduced: TQ temple-cranium groove line.
4. **s4 nose + cheeks + temple fix** — TQ cheek lumps, gaunt hollow, undefined zygomatic plane and the s3 groove were the top three; Smooth/Draw/Inflate pass in TQ + nose dorsum/walls/tip/columella/ala in front → groove reduced (not fully gone), cheek plane smoother, nose dorsum highlight visible; residual: faint TQ groove, soft jaw/cheek lumps.
5. **s5 jaw/chin/lips** — lips thin/flat, chin pad weak, mandible border & gonial angle soft, jowl plane; Draw/Smooth in front, side, TQ → lips fuller with cupid's bow, chin pad and mandible border added, mentolabial crease softened, jowl SUBTRACT; residual: TQ near cheek/jaw still soft.
6. **s6 polish** — extra TQ Smooth/Draw on residual groove + crown/temple/forehead blends → groove lighter; residual faint line persists.

## Remaining largest discrepancies (before any detailing / hair)
1. **Eyeballs are plain spheres (no iris/pupil/lash line)** — the orbital anatomy exists and wraps correctly, but with uniform grey eyeballs the gaze/character is generic and slightly doll-like; eyelids still basic (puffy upper rim, small outer-canthus creases).
2. **Cranium/temple:** residual TQ near-side temple-cranium groove; dome still rounder/taller than Jay's head framed by hair; upper-face width only modestly reduced (limited by hair-covered reference).
3. **Midface/jaw:** TQ near cheek still has soft lumpy transitions and a slightly gaunt hollow; mandibular border and gonial angle readable but soft; brow shelf heavy from TQ; nose bridge still slightly convex, alar/columella definition basic; lips improved but still simpler than reference.
4. **No hair** (per instructions) — scalp/hairline foundation exists as a bald cranium; recognisability will remain limited until hairstyle is allowed.

## Metrics / verification (read-only, headless)
- Body `JAY_Blockout`: 54,679 verts, 54,596 polys (54,136 quads + 460 collar tris), 0 non-manifold non-boundary edges; boundary loops 216 neck, 72×2 aperture, 90×2 + 40×2 hidden inner socket.
- Eyeballs: 1,986 verts / 2,048 polys each; centres (±0.0330, −0.1175, 1.4344), R 0.0125; bounds x 0.0205–0.0455, y −0.130…−0.105, z 1.4219–1.4469.
- GUI sculpt: 87 strokes / 86 changed (front 38, three-quarter 39, side 10); vs v7.1: 17,023 body verts moved > 0.1 mm, max 5.51 mm.
- Side profile preserved: see `review/final_profile_overlay.png` (silhouette still covers reference forehead/brow/nose/lips/chin; tiny reference slivers remain at nasal base underside and lip-corner).
- Framed QA canvas: silhouettes do not touch the canvas edge; metrics in `comparisons/final/framing_metrics.json`.

## Verdict
Orbital anatomy is constructed and integrated; the face now reads as an eyed humanoid blockout retaining the v7.1 profile, and is materially closer to Jay than v7.1 in construction. Visual acceptance is **NOT claimed** — the head is still stylised and not yet a convincing Jay likeness; review of the actual renders is required before detailing/hair/Sunghoon.
