import bpy, bmesh, math, os
from mathutils import Vector
ROOT = 'F:/jhcse/jay-sunghoon-head-reconstruction'
V32 = ROOT + '/sunghoon/final_fit/complete_v32/Sunghoon_Complete_V32.blend'
DEST = ROOT + '/sunghoon/final_fit/complete_v45'
OUT = DEST + '/renders'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=V32)
sc = bpy.context.scene

sk = bpy.data.objects['Skin']
col = bpy.data.objects['Collar_stand_V32_neckfix']
tube = bpy.data.objects.get('Neck_completion_tube_V32')
if tube:
    me_tube = tube.data
    bpy.data.objects.remove(tube, do_unlink=True)
    if me_tube and me_tube.users == 0:
        bpy.data.meshes.remove(me_tube)

cx = 0.001
mw = sk.matrix_world; sinv = mw.inverted()
def smoothstep(a, b, x):
    t = 0.0 if x <= a else (1.0 if x >= b else (x - a) / (b - a))
    return t*t*(3-2*t)

# Current skin cross-sections (from probe): y_front, y_back, rx
CUR = [
    (1.340, -0.022, -0.010, 0.040),
    (1.380, -0.021, -0.002, 0.045),
    (1.410, -0.024,  0.001, 0.048),
    (1.440, -0.032,  0.014, 0.050),
    (1.470, -0.060,  0.025, 0.054),
    (1.490, -0.092,  0.033, 0.057),
    (1.510, -0.100,  0.041, 0.060),
]
# Target anatomical cross-sections: taut submental slope, larynx, suprasternal notch
TGT = [
    (1.340, -0.025,  0.065, 0.080),
    (1.380, -0.032,  0.052, 0.062),
    (1.410, -0.044,  0.046, 0.057),
    (1.440, -0.056,  0.042, 0.056),
    (1.470, -0.072,  0.040, 0.055),
    (1.490, -0.092,  0.035, 0.057),
    (1.510, -0.100,  0.041, 0.060),
]
def interp(tbl, z):
    if z <= tbl[0][0]: return tbl[0][1:]
    for i in range(len(tbl)-1):
        z0, z1 = tbl[i][0], tbl[i+1][0]
        if z0 <= z <= z1:
            t = (z - z0) / (z1 - z0)
            t = t*t*(3-2*t)
            return tuple(tbl[i][j+1] + (tbl[i+1][j+1] - tbl[i][j+1])*t for j in range(3))
    return tbl[-1][1:]

def gauss(aa, mu, sig):
    d = (aa - mu + 180) % 360 - 180
    return math.exp(-0.5 * (d / sig)**2)

# ---- 1) Reshape the Skin neck in place (z < 1.50 only; face/jaw untouched)
bm = bmesh.new(); bm.from_mesh(sk.data)
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
changed = 0; max_move = 0.0
for v in bm.verts:
    p = mw @ v.co
    z = p.z
    if z >= 1.505 or z < 1.330:
        continue
    w = 1.0 - smoothstep(1.465, 1.505, z)   # 1 below 1.465, 0 at jaw
    if w < 0.001: continue
    yf_c, yb_c, rx_c = interp(CUR, z)
    yf_t, yb_t, rx_t = interp(TGT, z)
    cy_c = 0.5*(yf_c + yb_c); ry_c = 0.5*(yb_c - yf_c)
    cy_t = 0.5*(yf_t + yb_t); ry_t = 0.5*(yb_t - yf_t)
    # normalized position in current cross-section
    nx = (p.x - cx) / max(rx_c, 1e-4)
    ny = (p.y - cy_c) / max(ry_c, 1e-4)
    tx = cx + nx * rx_t
    ty = cy_t + ny * ry_t
    # SCM oblique ridge from mastoid(top) to sternoclavicular(bottom)
    a = math.degrees(math.atan2(p.y - cy_c, p.x - cx)) % 360
    t_scm = max(0.0, min(1.0, (1.49 - z)/(1.49 - 1.37)))
    scm_r = 25.0 - 90.0*t_scm
    scm_l = 180.0 - scm_r
    dr = 0.0030 * (gauss(a, scm_r, 20.0) + gauss(a, scm_l, 20.0))
    tx += dr * math.cos(math.radians(a)); ty += dr * math.sin(math.radians(a))
    newp = Vector((p.x + (tx - p.x)*w, p.y + (ty - p.y)*w, z))
    max_move = max(max_move, (newp - p).length)
    v.co = sinv @ newp
    changed += 1
print('Skin neck verts reshaped:', changed, 'max move %.4f m' % max_move)

# ---- 2) Smooth the ragged back-bottom boundary of Skin (below hair, face untouched)
edges_b = [e for e in bm.edges if len(e.link_faces) != 2]
boundary = set()
for e in edges_b:
    boundary.add(e.verts[0].index); boundary.add(e.verts[1].index)
back_b = [i for i in boundary if (mw @ bm.verts[i].co).z < 1.56 and (mw @ bm.verts[i].co).y > -0.010]
adj_b = {i: [] for i in back_b}
for e in edges_b:
    a_, b_ = e.verts[0].index, e.verts[1].index
    if a_ in adj_b and b_ in adj_b:
        adj_b[a_].append(b_); adj_b[b_].append(a_)
pos = {i: mw @ bm.verts[i].co for i in back_b}
for _ in range(10):
    np_ = dict(pos)
    for i in back_b:
        nbs = adj_b[i]
        if len(nbs) == 2:
            np_[i] = 0.5*pos[i] + 0.25*(pos[nbs[0]] + pos[nbs[1]])
    pos = np_
for i in back_b:
    bm.verts[i].co = sinv @ pos[i]
bm.normal_update()
bm.to_mesh(sk.data)
bm.free(); sk.data.update()
print('back boundary smoothed:', len(back_b), 'verts')

# ---- 3) Collar: lower to neck base and widen to wrap expanded neck
DZ = -0.040
cmw = col.matrix_world; cinv = cmw.inverted(); cme = col.data
for v in cme.vertices:
    p = cmw @ v.co
    x = p.x * 1.05
    y = p.y * (1.28 if p.y < 0 else 1.85)
    v.co = cinv @ Vector((x, y, p.z + DZ))
cme.update()
# delete the crude coat-textured body neck stub above the coat neckline (replaced by real neck)
bd = sc.objects['Body_TRELLIS2_Costume']; bmw = bd.matrix_world; binv = bmw.inverted()
bbm = bmesh.new(); bbm.from_mesh(bd.data); bbm.verts.ensure_lookup_table()
kill = [v for v in bbm.verts if (bmw @ v.co).z > 1.43 and math.hypot((bmw @ v.co).x, (bmw @ v.co).y + 0.011) < 0.060]
print('body stub verts to remove:', len(kill))
bmesh.ops.delete(bbm, geom=kill, context='VERTS')
bbm.to_mesh(bd.data); bbm.free(); bd.data.update()

# ---- posture fix: upper torso & shoulder girdle sit ~5-7 cm too far back vs ear plumb line
#      (anatomical plumb: ear -> acromion -> slightly behind hip). Shift posterior upper torso
#      and shoulders forward; chest front (y<0.015), hips, legs untouched.
bbm = bmesh.new(); bbm.from_mesh(bd.data); bbm.verts.ensure_lookup_table()
moved = 0
for v in bbm.verts:
    p = bmw @ v.co
    if p.z < 1.02 or p.y < 0.005:
        continue
    fz = smoothstep(1.02, 1.30, p.z)
    gy = smoothstep(0.005, 0.045, p.y)
    dy = -0.055 * fz * gy
    if abs(dy) < 1e-5:
        continue
    v.co = binv @ Vector((p.x, p.y + dy, p.z))
    moved += 1
bbm.to_mesh(bd.data); bbm.free(); bd.data.update()
print('posture shift: torso/shoulder verts moved forward:', moved)

# ---- proportions (V45): puff sleeves slimmer, shoulders sloped/narrower, head -6%
bbm = bmesh.new(); bbm.from_mesh(bd.data); bbm.verts.ensure_lookup_table()
pc = 0
for v in bbm.verts:
    p = bmw @ v.co
    z = p.z
    if not (1.05 < z < 1.42) or abs(p.x) < 0.145:
        continue
    ax = abs(p.x)
    t_z = smoothstep(1.05, 1.12, z) * (1.0 - smoothstep(1.36, 1.42, z))
    t_x = smoothstep(0.145, 0.19, ax)
    w = t_z * t_x
    if w < 0.001:
        continue
    nx = 0.145 + (ax - 0.145) * (1.0 - 0.24 * w)
    ny = 0.02 + (p.y - 0.02) * (1.0 - 0.16 * w)
    nz = z
    # shoulder slope: drop outer tips
    w2 = smoothstep(0.10, 0.22, ax) * smoothstep(1.26, 1.36, z)
    nx *= (1.0 - 0.05 * w2)
    nz -= 0.020 * w2
    v.co = binv @ Vector((math.copysign(nx, p.x), ny, nz))
    pc += 1
bbm.to_mesh(bd.data); bbm.free(); bd.data.update()
print('proportion pass: sleeve/shoulder verts adjusted:', pc)

# head group -6% about neck pivot (face verts above z 1.48, blend into neck)
PIV = Vector((0.0, -0.011, 1.475)); S_HEAD = 0.94
H_OBJ = ['Eyes','Eyebrow left','Eyebrow right','Eyelashes left','Eyelashes right','Teeth','Gums','Socket',
         'Sunghoon hair front shell','Sunghoon hair back cap']
for nm in H_OBJ:
    o = sc.objects.get(nm)
    if o is None: continue
    omw = o.matrix_world; oinv = omw.inverted()
    for v in o.data.vertices:
        p = omw @ v.co
        v.co = oinv @ (PIV + (p - PIV) * S_HEAD)
    o.data.update()
# Skin: scale head part (z>1.42 blend), neck below untouched
skm = sk.matrix_world; skinv = skm.inverted()
for v in sk.data.vertices:
    p = skm @ v.co
    if p.z <= 1.42: continue
    w = smoothstep(1.42, 1.48, p.z)
    f = 1.0 - (1.0 - S_HEAD) * w
    v.co = skinv @ (PIV + (p - PIV) * f)
sk.data.update()
# crown empty (children follow)
emp = sc.objects.get('Tilted crown')
if emp is not None:
    loc = emp.matrix_world.translation.copy()
    newloc = PIV + (loc - PIV) * S_HEAD
    emp.location = emp.location + (newloc - loc)
    emp.scale = emp.scale * S_HEAD
    print('crown empty scaled', tuple(round(x,3) for x in emp.scale))
print('head scaled by', S_HEAD)

# ---- body scale up (V45): widen/deepen the whole body ~8% relative to the head
S_BODY = 1.08
bbm = bmesh.new(); bbm.from_mesh(bd.data); bbm.verts.ensure_lookup_table()
nb = 0
for v in bbm.verts:
    p = bmw @ v.co
    v.co = binv @ Vector((p.x * S_BODY, p.y * S_BODY, p.z))
    nb += 1
bbm.to_mesh(bd.data); bbm.free(); bd.data.update()
print('body scaled x%.2f y%.2f: verts %d' % (S_BODY, S_BODY, nb))
# keep the scepter in the hand: scale its world-space geometry the same way (all parts consistently)
for o in sc.objects:
    if o.type != 'MESH': continue
    if ('Scepter' in o.name or 'Royal scepter' in o.name or 'Gold star' in o.name or 'Faceted sapphire' in o.name):
        omw = o.matrix_world; oinv = omw.inverted()
        for v in o.data.vertices:
            q = omw @ v.co
            v.co = oinv @ Vector((q.x * S_BODY, q.y * S_BODY, q.z))
        o.data.update()
print('collar z range %.3f..%.3f' % (min((cmw@v.co).z for v in cme.vertices), max((cmw@v.co).z for v in cme.vertices)))

bpy.ops.wm.save_as_mainfile(filepath=DEST + '/Sunghoon_Complete_V45.blend')
bpy.ops.object.select_all(action='DESELECT')
for o in sc.objects:
    if o.type == 'MESH' and o.name != 'Studio floor': o.select_set(True)
bpy.ops.export_scene.gltf(filepath=DEST + '/Sunghoon_Complete_V45.glb', export_format='GLB',
                          export_apply=True, use_selection=True, export_cameras=False, export_lights=False)

# ---- 4) Renders
sc.render.engine = 'CYCLES'
def shot(name, loc, target, scale, rx, ry):
    cam = bpy.data.objects.get(name)
    if cam is None:
        cd = bpy.data.cameras.new(name); cam = bpy.data.objects.new(name, cd); sc.collection.objects.link(cam)
    cam.location = loc; cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = scale
    sc.camera = cam
    sc.render.resolution_x = rx; sc.render.resolution_y = ry
    sc.render.filepath = OUT + '/' + name + '.png'
    bpy.ops.render.render(write_still=True)
for nm, loc, tgt, sca, rx, ry in [
    ('front', (0.0,-6.0,1.00), (0.0,0.0,1.00), 2.05, 900, 1400),
    ('side_left', (-6.0,0.0,1.00), (0.0,0.0,1.00), 2.05, 900, 1400),
    ('side_right', (6.0,0.0,1.00), (0.0,0.0,1.00), 2.05, 900, 1400),
    ('back', (0.0,6.0,1.00), (0.0,0.0,1.00), 2.05, 900, 1400),
    ('threequarter', (3.2,-5.2,1.20), (0.0,0.0,0.96), 2.05, 900, 1400),
    ('underside', (0.0,-4.6,1.20), (0.0,-0.01,1.40), 0.40, 900, 1400),
    ('neck_front_closeup', (0.0,-3.0,1.44), (0.0,-0.01,1.44), 0.34, 900, 900),
    ('neck_side_closeup', (3.0,0.0,1.44), (0.0,0.0,1.44), 0.34, 900, 900),
    ('neck_back_closeup', (0.0,3.0,1.44), (0.0,0.0,1.44), 0.34, 900, 900)]:
    shot(nm, loc, tgt, sca, rx, ry)
clay = bpy.data.materials.new('Clay'); clay.use_nodes = True
bs = clay.node_tree.nodes['Principled BSDF']
bs.inputs['Base Color'].default_value = (0.72,0.70,0.66,1.0)
bs.inputs['Roughness'].default_value = 0.85
sc.view_layers[0].material_override = clay
for nm, loc, tgt, sca, rx, ry in [
    ('neck_clay_front', (0.0,-3.0,1.44), (0.0,-0.01,1.44), 0.34, 900, 900),
    ('neck_clay_side', (3.0,0.0,1.44), (0.0,0.0,1.44), 0.34, 900, 900),
    ('neck_clay_back', (0.0,3.0,1.44), (0.0,0.0,1.44), 0.34, 900, 900)]:
    shot(nm, loc, tgt, sca, rx, ry)
sc.view_layers[0].material_override = None
print('V45 DONE')
