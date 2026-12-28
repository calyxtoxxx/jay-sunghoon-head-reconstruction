# Execution log — Polish 02

1. Verified repo/checkpoints (Polish blend F1948…, Polish GLB C82A…, V1 blend F616…, source FB81…), branched `recovery/sunghoon-face-v1-polish-02` from `08212cc`, copied baseline to `recovery_work/polish02/blends/p02_base.blend`.
2. Rendered baseline close-ups (12 custom views + 4 neck views) and clay/highlight diagnostics. Ray-probed every remaining defect → identified exact objects/islands (table in README): white wedges = collar-lining islands 6520/6985/10271/10918/13009/13524/13726/13545 on `FACE_FLOW_TRELLIS2_SWAPPED_HEAD`; hairline staircase = texture cut inside face shells 11682/11697/4180; ear-root slivers = crinkled rim of cheek shells 14875/15245 + ear shells.
3. Geometry edit A (kept): `edit_wings.py` compress/symmetrise wing tops to z 1.4115 m + radial tuck. First trial with Laplacian smoothing (w1) produced grey/blue veins at wing base → smoothing dropped (w1c: compression only).
4. Geometry edit B/C (rejected, reverted): curl-relief smoothing (`edit_curls.py`) opened pale cracks; rim smoothing (`edit_rim.py`, `edit_rim2.py`) collapsed shell 15245 into grey cracks.
5. Localized atlas patches: P1 wing fabric (first trial too bright/stripey → tuned shadow/lit & fold amplitudes), P2 forehead ramp (first trial blended toward dark-hair colour → dark zipper line at forehead; changed to original warm texels only → smooth).
6. Final master built: `p02_a3.blend` → `Sunghoon_Recovery_FaceFit_Polish02.blend` (88,102,824 B). verify_blend, geom_diff, GLB export + fresh-scene re-import + QC renders (master, zoom, closeups, neck, GLB), comparison sheets.
7. Hashes: blend 778A7B54E8A639B26347919D4487EAF5A717A256237F9E80E4E75274297D9F7B; GLB FED56FE63C7D83B0359138377B9F50F7DEA4C429499C0319A87D5B7F065CB635; atlas 436A5E7B3FCF16AB1F136F46E834ADD7899F84223B0AED88DCDE6B9476E13292.
8. Pushed branch; `main` left at `c2caaf2`.

Remaining defects: ear softness, mirrored right-profile plate on left ear/cheek, ragged dark curl relief in extreme ear close-ups, coarse original garment shards around the collar, Flow profile silhouette.
