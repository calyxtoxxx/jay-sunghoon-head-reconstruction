"""Export the baked FaceFit/MPFB base skin mesh for v6 calibration/optimization.
Run inside Blender: blender -b --factory-startup -P reconstruction/v6/optimization/export_base.py -- <char>
Writes reconstruction/v6/optimization/work/<char>_base.npz with verts, faces, mp mapping (new vertex indices), and per-vertex normals.
"""
import bpy, os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
V6 = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(V6))
sys.path.insert(0, os.path.join(ROOT, 'reconstruction', 'shared'))
import head_common as H

def main(char):
    base = os.path.join(ROOT, 'reconstruction', 'facefit', char, 'state_sculpt_base.blend')
    data = H.bake_mpfb_base(base, z_min=1.265)
    co = data['coords']; faces = data['faces']
    # vertex normals from faces
    vn = np.zeros_like(co)
    for f in faces:
        v0, v1, v2 = co[f[0]], co[f[1]], co[f[2]]
        n = np.cross(v1 - v0, v2 - v0)
        for i in f: vn[i] += n
    ln = np.linalg.norm(vn, axis=1, keepdims=True); vn = vn / (ln + 1e-12)
    # face array padded to quads/tris? keep list; also store triangulated faces for rasterizer
    tris = []
    for f in faces:
        if len(f) == 3: tris.append(f)
        elif len(f) == 4:
            tris.append((f[0], f[1], f[2])); tris.append((f[0], f[2], f[3]))
    mp_names = np.array([str(p['mp']) for p in json.load(open(os.path.join(ROOT, 'tools', 'facefit-mpfb', 'data', 'mp_to_mpfb.json')))['pairs']])
    # use mp2new mapping from bake (actual MP->new vertex)
    mp_ids = list(data['mp2new'].keys()); mp_vidx = list(data['mp2new'].values())
    outdir = os.path.join(V6, 'optimization', 'work'); os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, f'{char}_base.npz')
    np.savez_compressed(out, verts=co.astype(np.float64), faces=np.array(faces, dtype=object), tris=np.array(tris, dtype=np.int32), normals=vn,
                        mp_point_ids=np.array(mp_ids, dtype=np.int32), mp_vertex_idx=np.array(mp_vidx, dtype=np.int32))
    print('EXPORTED', out, 'verts', len(co), 'faces', len(faces), 'tris', len(tris), 'mp pairs', len(mp_ids))

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['jay']
    main(argv[0])

