# Source Integrity — SHA256 of copied sources

Generated: 2026-12-24 · Auditor: same-model subagent (DeepSeek V4.1 Flash 1214)

## Purpose and method

* The directive expected sources under `F:\jayhooncse\character-production\blender-model\model\`. That path **did not exist** at session start; the prior working tree had been moved to `F:\jayhooncse\character-production\_scrapped-2026-12-24\` (`model\`, `flow-production\`, `blender-model\`). The scrapped tree was left untouched. Sources were copied to `design-source\model\{jay,sunghoon,out}` before this audit.
* Hashes: SHA-256 via PowerShell `Get-FileHash` (`reconstruction\audit\hash_sources.ps1`); raw table `reconstruction\audit\hash_list.tsv` (210 rows: label, role, bytes, sha256, mtime, absolute path); parsed JSON `reconstruction\audit\hash_results.json`.
* **Verification result: 91 copied files compared against their originals in `_scrapped-2026-12-24\` — 0 mismatches.** This covers 8 Jay + 15 Sunghoon Python scripts, 12 files in `out\` (blends, GLBs, reports) and 56 textures.

## 1. Copied procedural scripts — `design-source\model\jay\*.py` (identical to `_scrapped-2026-12-24\model\jay\*.py`)

| File | Bytes | SHA-256 | Note |
|---|---|---|---|
| `jay/build_jay.py` | 22,314 | `df1cb4dcfb7bffc7fbcaf105fd499612c5ec0c84785c736b644b6c0dc9a69b57` | entry point of the procedural Jay builder |
| `jay/geolib.py` | 31,162 | `3e82c1df5775a4873d4a2b847602be3008dc5f00705c1f82158d649b625cbe43` |  |
| `jay/jay_body.py` | 12,050 | `4d346da9cc30394614e9fe8322b1b07cd8f4bea6385c7b80d6b19b68faeaef24` |  |
| `jay/jay_guitar.py` | 19,002 | `a23fb864edc90c0a44cbb1f85c53c2d38e420c32444723d220648bb436780856` |  |
| `jay/jay_head.py` | 45,056 | `db6c0faf3da0a41b528f8f0770765e07a51c1a41319f32fe01110dd27e00c556` |  |
| `jay/jay_outfit.py` | 40,640 | `27a6fa873d338de3274c8ccbbed5d6ae7a80c1a501f15fb01eb3f8860f17a3eb` |  |
| `jay/render_jay.py` | 9,344 | `3f8f6aefc31f063cdbb5107b467d729299391f8956bab85501e25126830b6ea9` |  |
| `jay/texgen.py` | 11,155 | `209effb7e4da6cd49672be41cd8baa8d1160221649038f0f47f0e544d7bb89f5` |  |

## 2. Copied procedural scripts — `design-source\model\sunghoon\*.py` (identical to `_scrapped-2026-12-24\model\sunghoon\*.py`)

| File | Bytes | SHA-256 | Note |
|---|---|---|---|
| `sunghoon/actions.py` | 14,300 | `3415a29803b5f76839766d9fb807fefa72b822d147ce515cbb38e47d96ab5c72` |  |
| `sunghoon/build_core.py` | 23,345 | `0b619eadaa43de972ddcb97b55023d025ded56488ff6a4ce717a22363a57f828` |  |
| `sunghoon/build_sunghoon.py` | 6,122 | `67fe8aa3f2e0abbf671072893df2800892b24797aa7a9cb57bdc2de1dc107fe6` | entry point of the procedural Sunghoon builder |
| `sunghoon/compress_textures.py` | 860 | `c2b66ddef65a41259ccaca465d36304a66a75d103e9f9e96a870da91119093b5` |  |
| `sunghoon/costume.py` | 47,129 | `2111b02e731e429886f3db3f625d162339bddd336f856ad438350cb80db7a100` |  |
| `sunghoon/diagnose.py` | 1,245 | `5cacd0b2545837bb6876def5e5363f75d3b784451b5c6f6159399da2ba4028a0` |  |
| `sunghoon/face.py` | 21,287 | `786f0e534f7e88d17ff33227c46938fe184e47b198a545e22bf9dbb8da2e90d3` |  |
| `sunghoon/final_audit.py` | 2,943 | `5a04bc1dac412e984f42c55c3534862980bb2df6a5c5369c5973f2cd1791c699` |  |
| `sunghoon/gen_backdrop.py` | 1,876 | `c128017ab09a467f197560c7b5a0e42b5d5a8d32880c195ad21b366429997fe7` |  |
| `sunghoon/gen_textures.py` | 11,357 | `20a085f0e6144f1a994a97f3886566946b10db4e8511fe261fe585695c72c43d` |  |
| `sunghoon/hair.py` | 11,625 | `cb46623f0cd5433be11aaa56ad6f887f5aff3064ee46d8a7568667e7f73bfb77` |  |
| `sunghoon/props.py` | 18,342 | `f3e4c19b0e08ec49e9f2f2d2e7e93e86d174d909ef8be493b2d1891a2a75bd8d` |  |
| `sunghoon/render_sunghoon.py` | 7,314 | `7973cb4dd2a26fb9edc41ff694d4db7a22488215bb08b0e3078b06357fd8ba08` |  |
| `sunghoon/skeleton.py` | 10,725 | `2188d3582997eb76c8a5a1a1e6dc538909730eff02b97718505c82d7bf7ba65a` |  |
| `sunghoon/validate_glb.py` | 4,898 | `565ae9fc26b85fbd0c20762fcf42ae425a7e49afdcdbcc5524c7a549a439801e` |  |

## 3. Copied `out\` files (identical to `_scrapped-2026-12-24\model\out\`)

| File | Bytes | SHA-256 | Note |
|---|---|---|---|
| `out/jay.blend` | 29,148,968 | `a79ecd51deef513d6a221c2f559c4af4c5b4270499934059e48e0719e8641414` | Flow build == flow-production/jay/jay_flow.blend == _scrapped model/out/jay.blend |
| `out/jay.glb` | 21,295,640 | `ee504e88172e27bbf3fae1a5a1211831e312a676b708a59ca197c42d264b2928` | Flow export == flow-production/jay/jay_flow.glb; equals jay_flow_build_report glb_sha256 |
| `out/jay.blend1` | 6,722,071 | `1a1bb2e09ee6f7f50c07b6cc97ed57fef231289419b2e0120efa77bc4a3b1f6d` | Blender backup of the earlier PROCEDURAL build (not Flow); audited in PHASE0_AUDIT section 6 |
| `out/sunghoon.blend` | 21,328,086 | `559cb4bbff86dd6df67444e3eb3e990b9ea04534857436c67119e254c09b91b1` | Flow build == flow-production/sunghoon/sunghoon_flow.blend == _scrapped model/out/sunghoon.blend |
| `out/sunghoon.glb` | 18,317,404 | `303ecaad25eed7ce09835e1fecca5ff934d3265ed9e9520b1dfe3675d2e6e438` | Flow export == flow-production/sunghoon/sunghoon_flow.glb; equals build_stats.json glb_sha256 |
| `out/sunghoon.blend1` | 5,566,621 | `db8fef44f97e8438e692ad575dc9da69e3e7a882791503844fe71f5a271914d5` | Blender backup of the earlier PROCEDURAL build (not Flow); audited in PHASE0_AUDIT section 6 |
| `out/blend_audit.json` | 9,215 | `a301b20cd01844ecfd0e9669e88e0f3c8259cf319b1da992461190366388a1f5` | STALE: 13-mesh procedural audit (249,246 tris, 6,551,241 B blend) matches no current blend |
| `out/build_stats.json` | 1,224 | `334bd518826c547e2b75abf25545e8aba68f485224d43d08906d5c5a9dd9096b` | GLB hashes current; 'authored_vertices' 60,211/49,093 are raw split-vertex counts |
| `out/jay_manifest.json` | 311 | `49743e251ce3c9b8cf3b56167dea4d553129f96236cf590afdf1fa651be9d1eb` | STALE: 182,474 tris / 6,357,976 B blend; matches neither jay.blend nor jay.blend1 |
| `out/jay_flow_build_report.json` | 15,649 | `d70c1959a15ef3c2339a31384dc45173716bf78030678a48db02f7931ea0d4a9` | claims blend_sha256 a79ecd51… and glb_sha256 ee504e88… — both match measured hashes |
| `out/sunghoon_flow_build_report.json` | 9,934 | `4bc233f98c22f28d4f8b7448c578410d1a1f60a6202188578a2404e22be9bbbb` | same content as flow-production/sunghoon/build_report.json |
| `out/glb_validation.json` | 39,126 | `3cc7fe00b3a0e35c0b7cb3d8c814efdaf1bc07c524d2144e908a2a638fcfbeac` |  |

Cross-checks (all **equal = true**, computed in `hash_results.json`):

* `out\jay.blend` = `_scrapped\model\out\jay.blend` = `_scrapped\flow-production\jay\jay_flow.blend` → `a79ecd51deef513d6a221c2f559c4af4c5b4270499934059e48e0719e8641414`
* `out\sunghoon.blend` = `_scrapped\model\out\sunghoon.blend` = `_scrapped\flow-production\sunghoon\sunghoon_flow.blend` → `559cb4bbff86dd6df67444e3eb3e990b9ea04534857436c67119e254c09b91b1`
* `out\jay.glb` = `_scrapped\flow-production\jay\jay_flow.glb` → `ee504e88172e27bbf3fae1a5a1211831e312a676b708a59ca197c42d264b2928`
* `out\sunghoon.glb` = `_scrapped\flow-production\sunghoon\sunghoon_flow.glb` → `303ecaad25eed7ce09835e1fecca5ff934d3265ed9e9520b1dfe3675d2e6e438`
* `out\jay.blend1` (`1a1bb2e09ee6f7f50c07b6cc97ed57fef231289419b2e0120efa77bc4a3b1f6d`) and `out\sunghoon.blend1` (`db8fef44f97e8438e692ad575dc9da69e3e7a882791503844fe71f5a271914d5`) are **not** equal to the Flow `.blend` files — they are procedural backups.

## 4. Textures copied under `design-source\model\{jay,sunghoon}\textures\` (identical to `_scrapped\model\...`)

| Set | Files | Total bytes | Per-file SHA-256 |
|---|---|---|---|
| `jay\textures\*.jpg` | 24 | 1,891,060 | listed in `hash_results.json` (rows `copy:jay/textures/*`) |
| `sunghoon\textures\*.jpg` | 32 | 1,832,015 | listed in `hash_results.json` (rows `copy:sunghoon/textures/*`) |

## 5. Flow-production builders and outputs that actually produced `out\{jay,sunghoon}.{blend,glb}` (originals, read-only, in `_scrapped-2026-12-24\flow-production\`; not copied into `design-source\`)

| File | Bytes | SHA-256 |
|---|---|---|
| `flow-production/jay/build_jay_flow.py` | 55,268 | `e0b3765ff5b55b1f7122c9d623ff5a27426ed301c3e9fd42d661772230bf34ec` |
| `flow-production/sunghoon/build_sunghoon_flow.py` | 13,381 | `64bee9715c95085da2048568d07415bfaf708a14485eabbac1d71ac1da5c19a6` |
| `flow-production/sunghoon/morphs.py` | 20,997 | `e401c66fccdb26b6f8678ab8eeb645594a80acc23a02ba8a39ff0c2d8a197c74` |
| `flow-production/sunghoon/skinweights.py` | 17,602 | `aded18d740f0ed9e69cb94822da33feb4c6f561dadfc5c9b9424b242c1fb4ff8` |
| `flow-production/sunghoon/rigdef.py` | 6,151 | `433f2c2f9f14c1226febdace3f2e733ac64b0ac0c8c002f848872432e574bbf0` |
| `flow-production/sunghoon/posing.py` | 4,157 | `e451560b7a637a8d161f67b5ddf2876b67f28ec8ab0fd4f78a5f74fd4982791a` |
| `flow-production/sunghoon/animations.py` | 14,685 | `93cfcca0e7ff8b74f8913f17811bd577f73445f19d183b21c832ac0398532335` |
| `flow-production/jay/jay_flow.blend` | 29,148,968 | `a79ecd51deef513d6a221c2f559c4af4c5b4270499934059e48e0719e8641414` |
| `flow-production/jay/jay_flow.glb` | 21,295,640 | `ee504e88172e27bbf3fae1a5a1211831e312a676b708a59ca197c42d264b2928` |
| `flow-production/sunghoon/sunghoon_flow.blend` | 21,328,086 | `559cb4bbff86dd6df67444e3eb3e990b9ea04534857436c67119e254c09b91b1` |
| `flow-production/sunghoon/sunghoon_flow.glb` | 18,317,404 | `303ecaad25eed7ce09835e1fecca5ff934d3265ed9e9520b1dfe3675d2e6e438` |
| `flow-production/jay/jay_flow_build_report.json` | 15,649 | `d70c1959a15ef3c2339a31384dc45173716bf78030678a48db02f7931ea0d4a9` |
| `flow-production/sunghoon/build_report.json` | 9,934 | `4bc233f98c22f28d4f8b7448c578410d1a1f60a6202188578a2404e22be9bbbb` |

## 6. Blockout sources (only in `_scrapped-2026-12-24\blender-model\`; not part of `design-source\`)

| File | Bytes | SHA-256 |
|---|---|---|
| `_scrapped/blender-model/jay_blockout.blend` | 11,281,593 | `23f26fedbb2059530c7fcf9c26a468bea2c25fd02c85513d3f7a92e8c1efebd6` |
| `_scrapped/blender-model/sunghoon_blockout.blend` | 13,151,913 | `2c4894f6873550cc37f6177a669836f40b57a7a64e109d191de4da137b4b357d` |
| `_scrapped/blender-model/build_flow_blockout.py` | 30,514 | `476a4c39f7e34dcafc4aa1e85176d7d01a2f661c9c01d1868135893ce6442f1a` |

## 7. Facefit `state_fitted.blend` files (two non-identical sets)

| File | Bytes | SHA-256 |
|---|---|---|
| `tools/facefit-mpfb/out/jay/state_fitted.blend` | 7,136,785 | `d9f2156fdf8320fd4015bb7700aa0e160aa0ea281937bdb738fdb83386e75808` |
| `reconstruction/facefit/jay/state_fitted.blend` | 7,039,562 | `d3706bf1979d8f22f8ab1288b127db801c5e5992a55ad71dd0b3cead941e7ffd` |
| `tools/facefit-mpfb/out/sunghoon/state_fitted.blend` | 14,078,459 | `1a09ae6fb605bc0821602f51713a06478e7ce28ee3c778dd49af80bef76a8790` |
| `reconstruction/facefit/sunghoon/state_fitted.blend` | 13,738,425 | `f3d927b9fab936af6d7a1f7813975e4f4360fc22d4befbd0ca4d509c13be59cb` |

The two sets are not copies of each other (see PHASE0_AUDIT section 7 for the measured state differences).

## 8. Facefit tooling and MPFB base blends (reference)

| File | Bytes | SHA-256 |
|---|---|---|
| `tools/facefit-mpfb/facefit/fit.py` | 8,685 | `738afd46b541863d6b8ad5ec8f318332baa9213cc9770f6f47d3a3710126ae92` |
| `tools/facefit-mpfb/facefit/refine.py` | 11,998 | `95019cbbbcc636377cb9251bff200803f3fcd239f1284388a1c3b0be79368ba5` |
| `tools/facefit-mpfb/facefit/session.py` | 20,398 | `234db16dcd191dda643a9e291c51200f02b6d176595db3c5d794552a93649cb5` |
| `tools/facefit-mpfb/facefit/texture.py` | 11,816 | `c31b543f8e0049782a658ce947083557eaa322b20e6759b78fd5997ac4b071e5` |
| `tools/facefit-mpfb/facefit/mcp_server.py` | 7,085 | `9f09154bfb5c186f0f20787aa32b4041f64a986cafb9ecad9c510f36eb48ed42` |
| `tools/facefit-mpfb/data/mp_to_mpfb.json` | 2,635 | `9c348cb5d59d36fd94d5eff423d5f102517651053ad19b84eec90c0dee102be5` |
| `base-mpfb/mpfb/jay_base.blend` | 932,887 | `f3d3f4a98b3133087c0dcc83254903ad4bf6183b8df39b722db642b92565e448` |
| `base-mpfb/mpfb/sunghoon_base.blend` | 930,274 | `f4467ca491dddc39514feeb3eb4fc22989479890104e8a30d52da3d1ab9880f2` |

## 9. Notes and caveats

* `design-source\living_characters.md` is **not** a byte copy of `_scrapped-2026-12-24\living_characters.md`: it is an updated version (2,741 B, SHA-256 `26b09f5977b4174333f02155f22f1e0941975e5213b31fe57944debf72008713`) describing the Flow builds as authoritative; it was placed in `design-source\` by the parent session, not generated here.
* All copies under `design-source\model\` were verified hash-equal to the originals in `_scrapped-2026-12-24\model\`. The `_scrapped-2026-12-24\` tree itself was only read.
* No file outside `reconstruction\reports\` and `reconstruction\audit\` was created or modified by this audit.
* The `model\` path named in the directive still does not exist; `design-source\model\` is the restored working copy.
