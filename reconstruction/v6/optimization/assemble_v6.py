"""Assemble the v6 final head project: v6 FFD-optimized skin + features + hair/crown (hair baseline imported read-only from v5 as a separate WIP stage).
Run: blender -b --factory-startup -P reconstruction/v6/optimization/assemble_v6.py -- --char jay
Output: reconstruction/v6/<char>/<char>_head_v6.blend
"""
import bpy, os, sys, math, json, argparse, importlib.util
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; V6 = HERE.parent; ROOT = V6.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / 'reconstruction' / 'shared'))
import v6_common as C
import head_common as H

def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path)); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod

def build(char):
    base = C.load_base(char); co0 = base['verts']; faces = [tuple(int(i) for i in f) for f in base['faces']]
    st = np.load(HERE / 'work' / f'{char}_final_ffd.npz', allow_pickle=True); co = st['verts']
    anchors = C.AnchorLibrary(char, base)
    def anc(name):
        idx, w, off = anchors.specs[name]; return w @ co[idx] + off
    H.clear_scene_keep_materials()
    bpy.context.scene.unit_settings.system = 'METRIC'
    col_head = H.get_collection(f'{char.upper()}_V6_Head'); col_eyes = H.get_collection(f'{char.upper()}_V6_Eyes')
    col_brows = H.get_collection(f'{char.upper()}_V6_Brows'); col_lash = H.get_collection(f'{char.upper()}_V6_Lashes'); col_hair = H.get_collection(f'{char.upper()}_V6_Hair')
    col_crown = H.get_collection(f'{char.upper()}_V6_Crown') if char == 'sunghoon' else None
    if char == 'jay':
        mats = dict(skin=H.skin_material('Jay_V6_Skin', base='#c99b80', rough=0.5, sss=0.10,
                    lip=dict(color='#9b5a53', line='#4f2926', line_z=1.3688, cz=1.3688, rx=0.0262, rz=0.0088, corner_lift=0.0022, line_thickness=0.00068),
                    blush=dict(color='#cf8a7a', cx=0.046, cz=1.405, rx=0.020, rz=0.014, strength=0.14),
                    spots=[dict(cx=0.0068, cz=1.3855, rx=0.0034, rz=0.0020, color='#2e1812', strength=0.96), dict(cx=0.0, cz=1.3815, rx=0.012, rz=0.0016, color='#7a5040', strength=0.42, mirror=False)]),
                eye=H.eye_material('Jay_V6_Eye', iris_outer='#0e0604', iris_mid='#23130c', iris_inner='#49301f', iris_angle_deg=31.0, pupil_deg=8.8, sclera='#d6cfc5', blood='#c08e82'),
                brow=H.brow_material('Jay_V6_Brow', base='#0c0908'), lash=H.brow_material('Jay_V6_Lash', base='#070505'),
                hair=H.hair_material('Jay_V6_HairBase_v5Adapted', base='#080708', highlight='#151113', rough=0.52))
        eye_r = 0.0138
    else:
        mats = dict(skin=H.skin_material('Sunghoon_V6_Skin', base='#c9977c', rough=0.47, sss=0.10, variation=0.075,
                    lip=dict(color='#a65f58', line='#63302c', line_z=1.3686, cz=1.3672, rx=0.0236, rz=0.0106, corner_lift=0.0016, line_thickness=0.00080),
                    blush=dict(color='#d48c80', cx=0.047, cz=1.402, rx=0.021, rz=0.014, strength=0.13)),
                eye=H.eye_material('Sunghoon_V6_Eye', iris_outer='#150c08', iris_mid='#40281b', iris_inner='#6f4a31', iris_angle_deg=30.6, pupil_deg=9.0, sclera='#e4dbd1', blood='#d0a094'),
                brow=H.brow_material('Sunghoon_V6_Brow', base='#17100d'), lash=H.brow_material('Sunghoon_V6_Lash', base='#0c0807'),
                hair=H.hair_material('Sunghoon_V6_HairBase_v5Adapted', base='#0c0807', highlight='#221813', rough=0.50))
        eye_r = 0.0140
    skin = H.make_mesh_object(f'{char.upper()}_V6_Head_Sculpt', co, faces, col_head, smooth=True, mat=mats['skin'])
    surf = H.FrontSurface(co, faces)
    # ---- eyeballs + catchlights
    clmat = H._principled(f'{char}_V6_Catchlight', '#ffffff', rough=0.1, spec=0.5)
    bs = next(n for n in clmat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Emission Color'].default_value = (1.0, 0.96, 0.9, 1.0); bs.inputs['Emission Strength'].default_value = 2.2
    for side, k in (('R', -1), ('L', 1)):
        p = anc(f'eye_center_{side}')
        cen = (float(p[0]), float(p[1]) + 0.0042, float(p[2]) + 0.0006)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=eye_r, location=cen)
        ob = bpy.context.view_layer.objects.active; ob.name = f'{char.upper()}_V6_Eye_{side}'; ob.rotation_euler = (math.radians(90), 0, 0); ob.data.materials.append(mats['eye'])
        for pl in ob.data.polygons: pl.use_smooth = True
        for c in list(ob.users_collection): c.objects.unlink(ob)
        col_eyes.objects.link(ob)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=eye_r * 0.085, location=(cen[0] + eye_r * 0.28, cen[1] - eye_r * 0.97, cen[2] + eye_r * 0.30))
        c2 = bpy.context.view_layer.objects.active; c2.name = f'{char.upper()}_V6_Eye_{side}_Catchlight'; c2.data.materials.append(clmat)
        for c in list(c2.users_collection): c.objects.unlink(c2)
        col_eyes.objects.link(c2)
    # ---- brows from deformed anchors / skin surface
    def brow_curve(side):
        keys = [('inner', f'brow_inner_upper_{side}', f'brow_inner_lower_{side}'), ('peak', f'brow_peak_upper_{side}', f'brow_peak_lower_{side}'),
                ('outer', f'brow_outer_upper_{side}', f'brow_outer_lower_{side}')]
        top = []; bot = []
        for nm, ua, la in keys:
            pu = anc(ua); pl = anc(la); top.append((pu[0], pu[2])); bot.append((pl[0], pl[2]))
        tail = anc(f'brow_tail_{side}'); top.append((tail[0], tail[2] + 0.0008)); bot.append((tail[0], tail[2] - 0.0008))
        # order from inner to outer (x sign side R negative, L positive)
        if (side == 'R' and top[0][0] > top[-1][0]) or (side == 'L' and top[0][0] < top[-1][0]):
            top = top[::-1]; bot = bot[::-1]
        return np.array(top), np.array(bot)
    def make_brow(side):
        top, bot = brow_curve(side); n = 46; u = np.linspace(0, 1, n)
        kx = np.linspace(0, 1, len(top)); xs = np.interp(u, kx, 0.5 * (top[:, 0] + bot[:, 0])); zt = np.interp(u, kx, top[:, 1]); zb = np.interp(u, kx, bot[:, 1])
        zc = 0.5 * (zt + zb); hw = 0.5 * (zt - zb)
        # smooth ends to zero slightly
        env = np.minimum(1.0, np.minimum(u, 1 - u) * 14 + 0.12); hw = hw * env
        pts = []; widths = []; thick = []
        for i in range(n):
            ys = surf.y_at(float(xs[i]), float(zc[i]), fallback=-0.13)
            pts.append((float(xs[i]), float(ys - 0.0009), float(zc[i])))
            widths.append(float(max(0.0003, hw[i]))); thick.append(float(0.0010 * env[i] + 0.0003))
        P = H.catmull_rom(pts, n)
        W = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, n), widths); T = np.array(thick)
        verts, fcs = H.ribbon_mesh(P, W, T, up=(0, -1, 0), cross=7, ridge=0.3, taper=False)
        ob = H.make_mesh_object(f'{char.upper()}_V6_Brow_{side}', verts, fcs, col_brows, smooth=True, mat=mats['brow']); H.add_subsurf(ob, 1)
    make_brow('R'); make_brow('L')
    # ---- upper lash lines
    def make_lash(side):
        pin = anc(f'eye_inner_{side}'); pup = anc(f'eye_upper_lid_{side}'); pout = anc(f'eye_outer_{side}'); pcen = anc(f'eye_center_{side}')
        s = 1 if side == 'L' else -1
        x_in = pin[0]; x_out = pout[0] + s * 0.0035
        ctrl = [(x_in, pin[2] + 0.0010), (0.5 * (x_in + x_out), max(pup[2] + 0.0010, pin[2] + 0.0045)), (x_out, pout[2] + 0.0018)]
        n = 28; u = np.linspace(0, 1, n)
        xs = np.interp(u, [0, 0.5, 1], [c[0] for c in ctrl]); zs = np.interp(u, [0, 0.5, 1], [c[1] for c in ctrl])
        pts = []; w = []
        for i in range(n):
            ys = surf.y_at(float(xs[i]), float(zs[i]), fallback=pcen[1] - 0.008)
            pts.append((float(xs[i]), float(ys - 0.0012), float(zs[i])))
            w.append(0.00035 + 0.00075 * math.sin(math.pi * min(1.0, max(0.0, u[i]))) ** 0.7)
        P = H.catmull_rom(pts, n); W = np.array(w); T = np.full(n, 0.00045)
        verts, fcs = H.ribbon_mesh(P, W, T, up=(0, -1, 0), cross=5, ridge=0.4, taper=False)
        ob = H.make_mesh_object(f'{char.upper()}_V6_Lash_{side}', verts, fcs, col_lash, smooth=True, mat=mats['lash']); H.add_subsurf(ob, 1)
    make_lash('R'); make_lash('L')
    # ---- hair baseline (separate hair stage; v5 hair generators imported read-only and evaluated on the v6 optimized skin)
    if char == 'jay':
        mod = load_module('v6_import_jay_hair', ROOT / 'reconstruction' / 'jay' / 'jay_hair.py'); hair_objs = mod.build_hair(co, faces, col_hair, mats['hair'])
    else:
        mod = load_module('v6_import_sunghoon_hair', ROOT / 'reconstruction' / 'sunghoon' / 'sunghoon_hair.py'); hair_objs = mod.build_hair(co, faces, col_hair, mats['hair'], col_crown)
    outdir = V6 / char; outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / f'{char}_head_v6.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    meta = dict(character=char, schema='v6-head-project-v1', skin_verts=int(len(co)), skin_faces=int(len(faces)), hair_objects=len(hair_objs),
                skin_source=f'reconstruction/v6/optimization/work/{char}_final_ffd.npz', features='v6 eyes/brows/lashes generated from deformed anchors + skin BVH',
                hair_status='WIP baseline: v5 hair generators imported read-only and rebuilt on the v6 optimized head; dedicated v6 silhouette-fit hair redesign pending',
                collections={k: len([o for o in bpy.data.objects if o.users_collection and o.users_collection[0].name == k]) for k in
                             ([f'{char.upper()}_V6_Head', f'{char.upper()}_V6_Eyes', f'{char.upper()}_V6_Brows', f'{char.upper()}_V6_Lashes', f'{char.upper()}_V6_Hair'] + ([f'{char.upper()}_V6_Crown'] if char == 'sunghoon' else []))})
    json.dump(meta, open(outdir / 'head_v6_meta.json', 'w'), indent=1)
    print('SAVED_V6', out, meta['collections'])

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser(); ap.add_argument('--char', required=True); a = ap.parse_args(argv); build(a.char)

