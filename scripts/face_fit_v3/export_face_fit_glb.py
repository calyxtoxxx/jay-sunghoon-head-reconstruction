"""Export the final baked V3 master to GLB.
Run: blender -b --factory-startup -P scripts/face_fit_v3/export_face_fit_glb.py
"""
import bpy, os, sys, json, hashlib, time
def find_root():
    env = os.environ.get('FACE_FIT_ROOT')
    if env and os.path.isdir(env): return env
    here = os.path.dirname(os.path.abspath(__file__))
    for up in ('..', os.path.join('..', '..'), os.path.join('..', '..', '..')):
        cand = os.path.abspath(os.path.join(here, up))
        if os.path.exists(os.path.join(cand, 'Sunghoon_HANDS_ON_FINAL.blend')): return cand
    raise RuntimeError('cannot locate project root; set FACE_FIT_ROOT')
ROOT = find_root(); HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, 'config.json'), encoding='utf-8'))
WORK = os.path.join(ROOT, CFG['work_dir'])
master = os.path.join(ROOT, 'Sunghoon_FACE_FIT_V3_FINAL.blend')
glb = os.path.join(ROOT, 'Sunghoon_FACE_FIT_V3_FINAL.glb')
bpy.ops.wm.open_mainfile(filepath=master)
t0 = time.time()
kw = dict(filepath=glb, export_format='GLB', use_selection=False, export_apply=False, export_texcoords=True, export_normals=True,
          export_materials='EXPORT', export_image_format='AUTO', export_cameras=False, export_lights=False, export_yup=True)
try:
    bpy.ops.export_scene.gltf(**kw, export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6)
    print('GLB_DRACO enabled')
except Exception as e:
    print('GLB_DRACO unavailable, falling back:', e)
    bpy.ops.export_scene.gltf(**kw)
info = {'master': master, 'master_sha256': hashlib.sha256(open(master, 'rb').read()).hexdigest(), 'master_bytes': os.path.getsize(master),
        'glb': glb, 'glb_sha256': hashlib.sha256(open(glb, 'rb').read()).hexdigest(), 'glb_bytes': os.path.getsize(glb), 'export_secs': time.time()-t0}
json.dump(info, open(os.path.join(WORK, 'glb_export_report.json'), 'w'), indent=1)
print('GLB_EXPORT_DONE', json.dumps({'glb_mb': round(info['glb_bytes']/1048576, 2), 'glb_sha256': info['glb_sha256'][:16]}))
