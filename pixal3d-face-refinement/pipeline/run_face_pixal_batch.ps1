$py = 'F:\jayhooncse\character-production\_scrapped-2026-12-24\reconstruction\venv\Scripts\python.exe'
$w = 'F:\jayhooncse\character-production\flow-worker\run_face_pixal.py'
$names = @('jay_face_threequarter_right','jay_face_threequarter_left','jay_face_profile_right','jay_clay_front','jay_clay_threequarter_right','jay_clay_threequarter_left','jay_clay_profile_right')
foreach ($n in $names) {
  & $py $w $n *>> 'F:\jayhooncse\character-production\flow-worker\pixal3d_face_batch.log'
  Add-Content 'F:\jayhooncse\character-production\flow-worker\pixal3d_face_batch.log' ("=== DONE " + $n + " " + (Get-Date -Format o))
}
Add-Content 'F:\jayhooncse\character-production\flow-worker\pixal3d_face_batch.log' 'FACE_PIXAL_BATCH_DONE'
