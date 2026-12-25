$node = 'C:\node\node-v24.24.0-win-x64\node.exe'
$dir = 'F:\jayhooncse\character-production\flow-worker'
$log = "$dir\refined-flow-batch.log"
$names = @('jay_refined_face_front','jay_refined_face_3q_right','jay_refined_face_3q_left','jay_refined_face_grid_2x2')
foreach ($n in $names) {
  & $node "$dir\make.mjs" "$dir\jobs\$n.json" *>> $log
  Add-Content $log ("=== DONE " + $n + " " + (Get-Date -Format o))
}
Add-Content $log 'REFINED_FLOW_DONE'
