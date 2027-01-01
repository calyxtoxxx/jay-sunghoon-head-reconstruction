[CmdletBinding()]
param(
  [string]$Blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe',
  [string]$Ba = 'ba',
  [string]$Node = 'node',
  [string]$Session = 'v462-build'
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Audit = Join-Path $Root 'audit'
$Scripts = Join-Path $Root 'scripts'
New-Item -ItemType Directory -Force -Path $Audit | Out-Null
function Run-Step([string]$Name, [scriptblock]$Command) {
  Write-Host "`n=== $Name ===" -ForegroundColor Cyan
  & $Command
  if ($LASTEXITCODE -ne 0) { throw "$Name failed with exit code $LASTEXITCODE" }
}
function Set-RenderMode([string]$Mode, [bool]$Resume = $false) {
  $dir = Join-Path $Root 'work\final_build'
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  @{ mode = $Mode; resume = $Resume } | ConvertTo-Json -Compress | Set-Content -LiteralPath (Join-Path $dir 'render_mode.json') -Encoding utf8
}

Run-Step '1. Build all four repairs in one master and export GLB' {
  & $Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $Scripts 'build_v46_2.py') 2>&1 | Tee-Object -FilePath (Join-Path $Audit 'build.log')
}
Run-Step '2. Audit V45/V46/V46.1/V46.2 geometry and transforms' {
  & $Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $Scripts 'audit_v46_2.py') 2>&1 | Tee-Object -FilePath (Join-Path $Audit 'audit_v46_2.log')
}
Run-Step '3. Validate saved master, original UVs, materials and GLB structure' {
  & $Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $Scripts 'verify_v46_2.py') 2>&1 | Tee-Object -FilePath (Join-Path $Audit 'verify_master.log')
}
Run-Step '4. Render 20 V46.2 views with the exact baseline cameras/settings' {
  Set-RenderMode 'master' $false
  & $Ba --session $Session script (Join-Path $Scripts 'render_v46_2.js') --timeout_ms 600000 --root $Root 2>&1 | Tee-Object -FilePath (Join-Path $Audit 'render_master.log')
}
Run-Step '5. Render current V46.1 isolated-reference views' {
  Set-RenderMode 'source' $false
  & $Ba --session $Session script (Join-Path $Scripts 'render_v46_2.js') --timeout_ms 600000 --root $Root 2>&1 | Tee-Object -FilePath (Join-Path $Audit 'render_source_v46_1.log')
}
Run-Step '6. Re-import GLB and render six appearance checks with master lighting' {
  Set-RenderMode 'glb' $false
  & $Ba --session $Session script (Join-Path $Scripts 'render_v46_2.js') --timeout_ms 600000 --root $Root 2>&1 | Tee-Object -FilePath (Join-Path $Audit 'render_glb.log')
}
Run-Step '7. Generate pixel metrics and difference images' {
  & $Node (Join-Path $Scripts 'compare_renders.mjs') 2>&1 | Tee-Object -FilePath (Join-Path $Audit 'compare_renders.log')
}
Run-Step '8. Compose comparison, UV/mask and final review sheets' {
  & $Ba --session $Session script (Join-Path $Scripts 'compose_v46_2.js') --timeout_ms 600000 --root $Root 2>&1 | Tee-Object -FilePath (Join-Path $Audit 'compose.log')
}
Run-Step '9. Verify GLB in a separate fresh Blender process' {
  & $Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python (Join-Path $Scripts 'verify_v46_2.py') -- --glb 2>&1 | Tee-Object -FilePath (Join-Path $Audit 'verify_glb.log')
}

$Files = Get-ChildItem -LiteralPath $Root -Recurse -File | Where-Object { $_.FullName -notlike (Join-Path $Root 'work') + '*' } | ForEach-Object {
  [pscustomobject]@{ path = $_.FullName.Substring($Root.Length + 1).Replace('\','/'); bytes = $_.Length }
}
$Files | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath (Join-Path $Audit 'deliverable_files.json') -Encoding utf8
Write-Host "`nV46.2 pipeline complete: $Root" -ForegroundColor Green