[CmdletBinding()]
param(
  [string]$Blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe',
  [string]$Ba = 'ba',
  [string]$Node = 'node',
  [string]$Session = 'v462-build'
)
& (Join-Path $PSScriptRoot 'scripts\run_v46_2.ps1') -Blender $Blender -Ba $Ba -Node $Node -Session $Session
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }