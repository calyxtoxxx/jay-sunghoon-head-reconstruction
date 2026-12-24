"""Export an optimized FFD stage (.npz) to a Blender mesh (skin only for geometry inspection)."""
import bpy, os, sys, argparse
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
V6 = HERE.parent; ROOT = V6.parents[1]
sys.path.insert(0, str(ROOT / 'reconstruction' / 'shared'))
import head_common as H

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser(); ap.add_argument('--char', required=True); ap.add_argument('--stage', default='final'); ap.add_argument('--out', required=True); ap.add_argument('--blend', default=None)
a = ap.parse_args(argv)
base_path = ROOT / 'reconstruction' / 'v6' / 'optimization' / 'work' / f'{a.char}_base.npz'
stage_path = ROOT / 'reconstruction' / 'v6' / 'optimization' / 'work' / (a.stage if a.stage.endswith('.npz') else f'{a.char}_{a.stage}.npz')
d = np.load(base_path, allow_pickle=True); co0 = d['verts']; faces = [tuple(int(x) for x in f) for f in d['faces']]
st = np.load(stage_path, allow_pickle=True)
co = st['verts'] if 'verts' in st else co0 + 0.0
if a.blend:
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a.blend))
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
H.clear_scene_keep_materials()
col = H.get_collection('V6_Head')
mat = H.skin_material('Skin_V6_Preview', base='#d0a58b', rough=0.5, sss=0.10)
ob = H.make_mesh_object(f'{a.char.upper()}_V6_Skin_{a.stage}', co, faces, col, smooth=True, mat=mat)
print('EXPORTED_BLEND', a.out, 'verts', len(co), 'faces', len(faces))
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.out))

