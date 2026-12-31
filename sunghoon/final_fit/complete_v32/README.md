
# Sunghoon Complete V32

Full-body model (Complete lineage, built in `F:\jhcse\flow-character-rebuild`): SnapHead V5 head/hair grafted on the TRELLIS2 costume body, based on Sunghoon_Complete_V13.

## Neck fix (V27-V32)

- Whole head group lowered rigidly by 50 mm (face geometry untouched, verified vertex-exact vs V13) — the head was sitting too high (chin-to-shoulder ~0.74x head height vs ~0.55x in reference).
- Short collar band only: front V opening, cream inner lining, body material with atlas-rectangle UVs, back superellipse following the neck.
- Neck completion tube (skin-toned, tapered top buried in skin) filling the back of the neck, which is slab-thin/missing in the SnapHead skin below the jaw — side profile now complete all the way round.
- Verified: rigid translation exact, skin-vs-collar clearance -1.5 mm, GLB re-import OK (69 meshes).

## Files

- `Sunghoon_Complete_V32.blend` / `.glb` — master deliverable
- `renders/` — front/side/back/threequarter, face front, neck front/side, reference-vs-final sheet
- `scripts/fix_sunghoon_v27..v32.py` — build chain (starts from Sunghoon_Complete_V13.blend in flow-character-rebuild, not included here)

## Remaining minor flaws

- Faint grey texture patch on collar front-side in close-up (atlas rect variation).
- Small grey facet at back-side of neck below ear in close-up (tube taper facet).
- Brooch is the original painted one; no gold trim tube on collar edges.
