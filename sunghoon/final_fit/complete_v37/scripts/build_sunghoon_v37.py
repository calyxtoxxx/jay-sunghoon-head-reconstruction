import bpy, bmesh, math, os
from mathutils import Vector
ROOT = r"F:/jhcse/jay-sunghoon-head-reconstruction"
V32 = ROOT + "/sunghoon/final_fit/complete_v32/Sunghoon_Complete_V32.blend"
DEST = ROOT + "/sunghoon/final_fit/complete_v37"
OUT = DEST + "/renders"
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

mw = sk.matrix_world
cx, cy = 0.001, -0.011
def ang(p): return math.degrees(math.atan2(p.y - cy, p.x - cx)) % 360.0
def ang_diff(a, b): return abs((a - b + 180) % 360 - 180)

# ---- 1) Boundary references from untouched Skin (no skin edits)
bm = bmesh.new(); bm.from_mesh(sk.data)
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
edges_b = [e for e in bm.edges if len(e.link_faces) != 2]
vert_idx = set()
for e in edges_b:
    vert_idx.add(e.verts[0].index); vert_idx.add(e.verts[1].index)
uv_layer = bm.loops.layers.uv.active
vert_uv = {}
for f in bm.faces:
    for l in f.loops:
        vi = l.vert.index
        if vi not in vert_uv:
            vert_uv[vi] = Vector((l[uv_layer].uv.x, l[uv_layer].uv.y))
bw = {i: mw @ bm.verts[i].co for i in vert_idx}
SEG = 144
refs = []
for k in range(SEG):
    a = 360.0 * k / SEG
    cands = [i for i in vert_idx if ang_diff(ang(bw[i]), a) <= 6.0]
    if cands:
        i0 = min(cands, key=lambda i: bw[i].z)
        p = bw[i0]
        refs.append((ang(p), math.hypot(p.x - cx, p.y - cy), p.z, vert_uv.get(i0, Vector((0.0, 0.0)))))
    else:
        refs.append((a, None, None, None))
# fill back gaps smoothly
for i in range(SEG):
    if refs[i][1] is not None: continue
    j0 = i
    while refs[j0 % SEG][1] is None: j0 -= 1
    j0 %= SEG
    j1 = i
    while refs[j1 % SEG][1] is None: j1 += 1
    j1 %= SEG
    span = (j1 - j0) % SEG
    f = ((i - j0) % SEG) / span if span else 0.5
    r0, z0 = refs[j0][1], refs[j0][2]
    r1, z1 = refs[j1][1], refs[j1][2]
    dome = math.sin(f * math.pi)
    refs[i] = (360.0 * i / SEG, r0 + (r1 - r0) * f + 0.002 * dome,
               z0 + (z1 - z0) * f + 0.004 * dome, refs[j0][3])

# ---- 2) Strong smoothing of top ring (removes sawtooth & vertical flutes)
r_arr = [r[1] for r in refs]; z_arr = [r[2] for r in refs]
for _ in range(14):
    nr = list(r_arr); nz = list(z_arr)
    for k in range(SEG):
        km = (k - 1) % SEG; kp = (k + 1) % SEG
        nr[k] = 0.5 * r_arr[k] + 0.25 * (r_arr[km] + r_arr[kp])
        nz[k] = 0.5 * z_arr[k] + 0.25 * (z_arr[km] + z_arr[kp])
    r_arr, z_arr = nr, nz
# cap the back radius so it never reaches the collar's back wall
for k in range(SEG):
    a = 360.0 * k / SEG
    if math.sin(math.radians(a)) > 0.2:   # back half
        r_arr[k] = min(r_arr[k], 0.050)
r_top = [r + 0.001 for r in r_arr]
z_top = [z + 0.003 for z in z_arr]
print("top r range %.3f..%.3f z range %.3f..%.3f" % (min(r_top), max(r_top), min(z_top), max(z_top)))

# ---- 3) Collar geometry: bottom samples + outer radius vs z
cmw = col.matrix_world
cpts = [cmw @ v.co for v in col.data.vertices]
collar_bottom = {}
outer_by_z = {}
for p in cpts:
    r = math.hypot(p.x - cx, p.y - cy)
    if r > 0.14: continue
    a = ang(p); key = round(a / 4.0) * 4.0
    if key not in collar_bottom or p.z < collar_bottom[key].z:
        collar_bottom[key] = p
    kz = round(p.z * 80) / 80.0
    if kz not in outer_by_z or r > outer_by_z[kz]:
        outer_by_z[kz] = r
cangs = sorted(collar_bottom.keys())
zbands = sorted(outer_by_z.keys())
def collar_at(a):
    best = min(cangs, key=lambda ca: abs((ca - a + 180) % 360 - 180))
    return collar_bottom[best]
def collar_outer_r(z):
    if z <= zbands[0]: return outer_by_z[zbands[0]]
    if z >= zbands[-1]: return outer_by_z[zbands[-1]]
    for i in range(len(zbands) - 1):
        if zbands[i] <= z <= zbands[i+1]:
            f = (z - zbands[i]) / (zbands[i+1] - zbands[i])
            return outer_by_z[zbands[i]] + (outer_by_z[zbands[i+1]] - outer_by_z[zbands[i]]) * f
    return outer_by_z[zbands[-1]]

# ---- 4) Uniform skin UV from the front throat boundary (matches visible face/neck skin)
throat_uv = min([refs[k] for k in range(SEG) if 250 < 360*k/SEG < 290],
                key=lambda r: r[2])[3]
print("throat UV:", throat_uv)

# ---- 5) Build neck loft strictly inside the collar at the back
LEVELS = [0.0, 0.14, 0.30, 0.46, 0.62, 0.78, 0.90, 1.0]
verts = []; uvs = []
for t in LEVELS:
    for k in range(SEG):
        a = 360.0 * k / SEG
        va = math.radians(a)
        rc = collar_at(a)
        rc_r = math.hypot(rc.x - cx, rc.y - cy)
        zc = rc.z
        r_b = max(0.012, rc_r - 0.010)
        if math.sin(va) > 0.2:
            r_b = min(r_b, 0.028)
        z_b = zc - 0.003
        r = (1.0 - t) * r_top[k] + t * r_b
        z = (1.0 - t) * z_top[k] + t * z_b
        # strictly inside collar wall within collar z span (no poking through back)
        if z > zc - 0.008:
            r = min(r, collar_outer_r(z) - 0.016)
            if math.sin(va) > 0.2:
                r = min(r, 0.028)
        r = max(r, 0.012)
        verts.append((cx + r * math.cos(va), cy + r * math.sin(va), z))
        uvs.append((throat_uv.x, throat_uv.y))

faces = []
for li in range(len(LEVELS) - 1):
    for i in range(SEG):
        j = (i + 1) % SEG
        faces.append((li * SEG + i, li * SEG + j, (li + 1) * SEG + j, (li + 1) * SEG + i))

nme = bpy.data.meshes.new('Neck_anatomical_V37')
nme.from_pydata(verts, [], faces)
nme.update()
for f in nme.polygons: f.use_smooth = True
uvl = nme.uv_layers.new()
for lp in nme.loops:
    uvl.data[lp.index].uv = uvs[lp.vertex_index]
neck = bpy.data.objects.new('Neck_anatomical_V37', nme)
sc.collection.objects.link(neck)
nme.materials.append(bpy.data.materials['Skin'])
print("neck V37 verts:", len(nme.vertices), "faces:", len(nme.polygons))
print("skin verts untouched:", len(sk.data.vertices))

bpy.ops.wm.save_as_mainfile(filepath=DEST + '/Sunghoon_Complete_V37.blend')
bpy.ops.object.select_all(action='DESELECT')
for o in sc.objects:
    if o.type == 'MESH' and o.name != 'Studio floor': o.select_set(True)
bpy.ops.export_scene.gltf(filepath=DEST + '/Sunghoon_Complete_V37.glb', export_format='GLB',
                          export_apply=True, use_selection=True, export_cameras=False, export_lights=False)

# ---- 6) Renders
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
print("V37 DONE")
EOF
