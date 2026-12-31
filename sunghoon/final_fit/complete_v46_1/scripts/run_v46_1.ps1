$ErrorActionPreference = 'Stop'
$root = 'F:\jhcse\jay-sunghoon-head-reconstruction\sunghoon\final_fit\complete_v46_1'
$src = 'F:\jhcse\jay-sunghoon-head-reconstruction\sunghoon\final_fit\complete_v46\Sunghoon_Complete_V46.blend'
$session = 'v461build'

function Run-BaScript($name) {
  ba --session $session script --root $root --timeout_ms 300000 "$root\scripts\$name" 2>&1 | Select-Object -First 3
}

function Run-Node($name) {
  node "$root\scripts\$name"
}

# 1. Open V46 baseline and extract packed textures / mesh data
ba --session $session session.open --path $src 2>&1 | Select-Object -First 1
Run-BaScript 'dump_body_faces.js'
Run-BaScript 'make_sleeve_uvs.js'
Run-BaScript 'extract_textures.js'

# 2. Build masks and reconstruct textures
Run-Node 'build_sleeve_masks.mjs'
Run-Node 'transfer_sleeve_texture.mjs'
Run-Node 'repair_sleeve_texture.mjs'
Run-Node 'build_coat_mask.mjs'
Run-Node 'repair_atlas.mjs'

# 3. Build V46.1 blend and GLB
Run-BaScript 'build_sunghoon_v46_1.js'

# 4. Verify GLB re-import
ba --session v461glb session.open --path $src 2>&1 | Select-Object -First 1
Run-BaScript 'verify_glb_v46_1.js'

# 5. Render final comparisons (see renders/ and audit/v46_baseline/)
Write-Host 'V46.1 build complete. Render comparisons are in renders/.'
