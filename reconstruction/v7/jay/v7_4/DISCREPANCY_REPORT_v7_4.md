# v7.4 discrepancy report

## Starting point
v7.3 final (approved foundation; visual acceptance pending): constructed but mechanical eyes (blank grey spheres, thick lids, heavy brow), blank-socket history, oversized ears, round cranium, stylised face proportions, no hair.

## Correction loop (save → render → compare → inspect → correct)
| Stage | Checkpoint | Three largest issues found after previous render | Correction made |
|---|---|---|---|
| p0 | (work) | eyes blank; ears oversized & projecting; lids thick | `prep_v74`: closed 4 hidden socket loops; pinned ears 40%/shortened 10%/shifted back 4 mm; `build_eyes_v74`: sclera + corneal dome + iris + pupil meshes, 6° convergence. Verified in 3× eye close-ups. |
| s1 | `v74_s1_eyelids` | upper-lid rim puffy; brow shelf/glabella heavy; canthi sharp | 19 GUI strokes: Draw SUBTRACT rim/brow/glabella, Draw ADD fold ridge + tear-trough support, Smooth rim/brow/lids/canthi in front + TQ. |
| h1→h2→final | — | temple/forehead gaps; petal-like sparse back; hair exceeded side crop envelope (touched QA boundary) | `build_hair_v74`: added temple/forehead/part/back/nape fill locks (40 → 55 parts), silhouette fit (x×0.94, crown 0.72×, back 0.58×) → silhouette inside all calibrated crops. |
| s2 | `v74_s2_proportions`, `v74_s3_final` | crown still tall/wide; brow/alar/tip shape; lower face pinched; cheek hollows; lips thin; asymmetry absent | 40 GUI strokes (35 symmetric + 5 asymmetric): crown/temple/upper-face Grabs, brow SUBTRACT, alar SUBTRACT, dorsum convexity shave, tip point, jaw/chin slight widen, cheek hollow fill, lips ADD, mandible/gonion/jowl, zygomatic Inflate; 5 controlled asymmetric strokes. |
| final | `jay_head_blockout_v7_4.blend` | hair "banana" regularity, slightly staring eyes, soft cheek/jaw planes remain | documented as remaining; renders + comparisons + overlays + topology sheets produced. |

## Verification (headless reads; `logs/verification.json`, `logs/verification_prep.json`)
- Scene: 64 mesh objects — `JAY_Blockout` (54,679 v / 54,600 f: 54,136 quads + 460 collar tris + 4 hidden-loop n-gons), eyes: Sclera ×2 (4,466 v), Cornea ×2 (1,282), Iris ×2 (1,282), Pupil ×2 (578); hair: 55 parts (16,645 v / 17,076 f).
- Body boundary loops: **[216 neck, 72, 72 aperture margins]** — hidden 90/40 loops closed (prep report); non-manifold non-boundary edges 0.
- Ears: ear-region max |x| 89.9 → 80.5 mm; x-projection −40%, height −10%, back +4 mm.
- Eye occlusion: 55 poses per eye (yaw ±25°, pitch ±15°, orbit lateral grid 61×43 @1 mm): worst-pose poke cells **0**, poses with pokes 0.
- Gaze/aperture: iris ⌀ 11.4 mm, pupil ⌀ 4.0 mm, cornea cap R 8.2 mm apex 1.1 mm proud, iris 1.65 mm behind cornea; gaze yaw 6° nasal, pitch 1.5° down.
- GUI: 59 strokes / 57 changed (front 34, three-quarter 18, side 7; 54 symmetric, 5 asymmetric).
- Framing: framed QA canvas clean for all 4 views (silhouettes do not touch canvas edges).

## Remaining discrepancies (ranked, for the next loop)
1. **Hair lock quality:** locks are thick, smooth, banana/leaf-like ribbons; transitions between crown, temple and back layers still show small cap gaps near the part and regular symmetrical repetition. Next: more numerous, slimmer and longer overlapping locks with varied curl/sweep, broken symmetry, subtler root flattening, forehead/bang flow closer to the reference (swept curtain bangs with pointed tips at brow level, side locks grazing cheekbones).
2. **Eyes read slightly wide/staring:** upper lid could cover ~0.5–1 mm more of the iris top (slight hooding), lower lid margin could be 0.2 mm higher, iris could be a touch larger (12.0 mm) with limbal ring; medial canthus/caruncle shape still simple. No lashes/iris texture yet (out of scope here).
3. **Face planes:** brow still soft from TQ; nose tip still rounded and alar definition soft; near-cheek/jaw still lacks crisp zygomatic/mandibular plane breaks; mouth corners/cupid bow subtle; forehead/temple transition still slightly uneven on the TQ near side.
4. Not production-rig-ready: orbit collar triangles; eyelid shell deformation (blink) untested beyond static/gaze-range occlusion; no facial rig.

## Acceptance verdict
Material, visible improvement over v7.3 in the eyes, brow/eyelid relationship, ears, nose/lower-face proportions and especially the presence of Jay's centre-parted voluminous hair; profile preserved. Still a stylised clay character blockout — **visual acceptance NOT claimed**; renders are presented for review.
