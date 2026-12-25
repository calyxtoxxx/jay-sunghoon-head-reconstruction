"""render_topology_v74.py - wireframe / topology inspection renders for v7.4 (headless, read-only).
  * orbital region (body quad grid + eyelid shells + collar + eyeball sclera/iris/pupil wires) at 3x, front/TQ/side
  * hair blockout wires (cap + every lock object) at 2x, front/TQ/side/back
  * full head wire, front 1x
Writes RGBA wire renders (dark lines on transparent film) to <out>/<tag>_wire_*.png"""
import bpy, bmesh, sys, json, math
from pathlib import Path
import numpy as np
from mathutils import Matrix, Vector
HERE = Path(__file__).resolve().parent
def find_root(p):
    p = Path(p).resolve()
    for q in [p] + list(p.parents):
        if (q / 'references' / 'views' / 'jay').exists(): return q
argv = sys.argv[sys.argv.index('--') + 1:]
BLEND, OUT, TAG = argv[0], Path(argv[1]), argv[2]; OUT.mkdir(parents=True, exist_ok=True)
ROOT = find_root(HERE); cams = json.loads((ROOT / 'reconstruction/v6/camera_calibration/cameras_jay.json').read_text())
D2R = math.pi / 180.0
def rotmat(yaw, pitch, roll):
    th, ph, rh = yaw * D2R, pitch * D2R, roll * D2R
    r = np.array([math.cos(th), -math.sin(th), 0.0]); up = np.array([0, 0, 1.0]); d = np.array([math.sin(th), math.cos(th), 0.0])
    rb = np.stack([r, -up, d], axis=0); rp = np.array([[1, 0, 0], [0, math.cos(ph), math.sin(ph)], [0, -math.sin(ph), math.cos(ph)]]); rr = np.array([[math.cos(rh), -math.sin(rh), 0], [math.sin(rh), math.cos(rh), 0], [0, 0, 1]])
    return rr @ rp @ rb
bpy.ops.wm.open_mainfile(filepath=BLEND); sc = bpy.context.scene
mat_wire = bpy.data.materials.new('TOPO_Wire'); mat_wire.diffuse_color = (0.02, 0.025, 0.035, 1.0); mat_wire.use_nodes = True
try: next(n for n in mat_wire.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.02, 0.025, 0.035, 1.0)
except Exception: pass
def make_wire_copy(src_obj, region=None, thickness=0.00011, name=None):
    dg = bpy.context.evaluated_depsgraph_get(); ev = src_obj.evaluated_get(dg); me = ev.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); ev.to_mesh_clear()
    if region is not None:
        kill = [f for f in bm.faces if not region(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=kill, context='FACES')
    nm = bpy.data.meshes.new(name or (src_obj.name + '_wire')); bm.to_mesh(nm); bm.free()
    ob = bpy.data.objects.new(name or (src_obj.name + '_wire'), nm); sc.collection.objects.link(ob); nm.materials.clear(); nm.materials.append(mat_wire)
    mod = ob.modifiers.new('Wire', 'WIREFRAME'); mod.thickness = thickness; mod.use_replace = True; mod.use_even_offset = True; mod.offset = 0.0
    return ob
for o in bpy.data.objects:
    if o.type == 'MESH': o.hide_render = True
body = bpy.data.objects['JAY_Blockout']
wire_src = [o for o in bpy.data.objects if o.type == 'MESH' and o is not body and o.name.startswith('JAY_v74_') and 'Cornea' not in o.name]
hair_src = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('HAIR_')]
def region_orbit(c): return (abs(c.x) < 0.070) and (1.408 < c.z < 1.462) and (c.y < -0.02)
w_orbit = [make_wire_copy(body, region_orbit, 0.00010, 'WIRE_body_orbit')] + [make_wire_copy(e, None, 0.00007, 'WIRE_' + e.name) for e in wire_src]
w_hair = [make_wire_copy(h, None, 0.00012, 'WIRE_' + h.name) for h in hair_src]
w_full = [make_wire_copy(body, None, 0.00006, 'WIRE_body_full')]
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading
sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_shadows = False; sh.show_cavity = False; sh.show_specular_highlight = False; sh.show_object_outline = False
sc.display.render_aa = '16'; sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
camd = bpy.data.cameras.new('TOPO_Cam'); cam = bpy.data.objects.new('TOPO_Cam', camd); sc.collection.objects.link(cam); sc.camera = cam
camd.type = 'ORTHO'; camd.sensor_fit = 'HORIZONTAL'; camd.clip_start = 0.05; camd.clip_end = 50.0
def render(view, res_scale, name, wire_objects):
    wset = set(wire_objects)
    for o in bpy.data.objects:
        if o.type == 'MESH': o.hide_render = o not in wset
    cv = cams['views'][view]; sel = cv['selected']; W = int(round(cv['width'] * res_scale)); H = int(round(cv['height'] * res_scale))
    sc.render.resolution_x = W; sc.render.resolution_y = H; s = sel['scale'] * res_scale; cx = sel['cx'] * res_scale; cy = sel['cy'] * res_scale
    R = rotmat(sel['yaw'], sel['pitch'], sel['roll']); r, down, fwd = R[0], R[1], R[2]; T = np.array(sel.get('target', cams['target']), float)
    Tp = T - ((cx - W / 2.0) / s) * r - ((cy - H / 2.0) / s) * down
    cam.location = Vector(Tp - fwd * 3.0); cam.rotation_euler = Matrix(np.stack([r, -down, -fwd], axis=1).tolist()).to_euler(); camd.ortho_scale = W / s
    sc.render.filepath = str(OUT / name); bpy.ops.render.render(write_still=True); print('WROTE', OUT / name, W, H, flush=True)
for v in ('front', 'threequarter', 'side'): render(v, 3.0, '%s_wire_orbit_%s.png' % (TAG, v), w_orbit)
for v in ('front', 'threequarter', 'side', 'back'): render(v, 2.0, '%s_wire_hair_%s.png' % (TAG, v), w_hair)
render('front', 1.0, '%s_wire_full_front.png' % TAG, w_full)
print('TOPO_DONE')
