"""build_orbital_v73.py (v3) - scripted anatomical construction of the orbital region, welded + clean grid.

For each eye (mirrored, calibrated positions):
  1. pre-samples the v7.1 face surface depth around the orbit;
  2. cuts an elliptical orbital window in JAY_Blockout (removes the old socket slot/shelf) and relaxes the
     hole boundary loop into a smooth oval rim;
  3. builds a clean parametric eyelid quad grid (72 columns x 15 rows):
        row 0  = aperture margin, hugging the eyeball sphere (R_lid = R_eye + 1.1 mm);
        rows   = tarsal surface -> upper-lid crease groove + fold ridge (upper half) / lower-lid sulcus;
        row 14 = orbital ring on the original face plane (inside the cut window);
  4. fills the collar between the 72-vertex orbital ring and the 158-vertex face hole boundary with a clean
     angular bridge (welded into JAY_Blockout: face + eyelids become one continuous surface);
  5. adds a separate eyeball volume (UV sphere R = 12.5 mm) behind the lids.
Reference-derived eye targets are in logs/orbital_parameters.json."""
import bpy, bmesh, math, json, numpy as np
from pathlib import Path
from mathutils import Vector
HERE = Path(__file__).resolve().parent; V73 = HERE.parent
def find_root(p):
    p = Path(p).resolve()
    for q in [p] + list(p.parents):
        if (q / 'references' / 'views' / 'jay').exists(): return q
    raise RuntimeError('root')
ROOT = find_root(HERE); V71 = ROOT / 'reconstruction/v7/jay/v7_1'
SRC = V71 / 'jay_head_blockout_v7_1.blend'; OUT = V73 / 'work/jay_v7_3_work.blend'
bpy.ops.wm.open_mainfile(filepath=str(SRC))
body = bpy.data.objects['JAY_Blockout']; me = body.data
mat = bpy.data.materials['V7_Clay']; mat.diffuse_color = (0.72, 0.69, 0.66, 1.0)
try: next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.72, 0.68, 0.64, 1.0)
except Exception: pass
eye_mat = bpy.data.materials.get('V73_EyeClay') or bpy.data.materials.new('V73_EyeClay')
eye_mat.diffuse_color = (0.47, 0.47, 0.50, 1.0)
if eye_mat.node_tree:
    try: next(n for n in eye_mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.47, 0.47, 0.50, 1.0)
    except Exception: pass
col_o = bpy.data.collections.get('JAY_v73_Orbit') or bpy.data.collections.new('JAY_v73_Orbit')
if col_o.name not in [c.name for c in bpy.context.scene.collection.children]: bpy.context.scene.collection.children.link(col_o)

# ---------------- parameters (metres) ----------------
Xc, Zc = 0.0330, 1.4344
Cy = -0.1175; R_EYE = 0.0125; T_LID = 0.0011; R_LID = R_EYE + T_LID
U_IN, U_OUT = -0.0162, 0.0168
V_IN, V_OUT = -0.0041, -0.0020
A_UP, A_LOW = 0.0068, 0.0029
A_CUT, B_CUT, ZC_CUT = 0.0240, 0.0166, 1.4346
A_RING, B_RING, ZC_RING = 0.0220, 0.0148, 1.4347
ROWS = np.array([0.0, 0.02, 0.05, 0.09, 0.14, 0.20, 0.27, 0.35, 0.45, 0.56, 0.68, 0.80, 0.90, 0.96, 1.0])
NR = len(ROWS); NU, NL = 36, 36; NCOL = NU + NL

def smoothstep(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)

# ---- pre-cut face depth sampler (original v7.1 surface around the orbit)
co0 = np.array([list(v.co) for v in me.vertices]); front0 = co0[co0[:, 1] < -0.06]
def y_face_orig(x, z, fallback=-0.130):
    # tight local query: true face depth at the orbital ring position (may be a recessed temple hollow laterally)
    r = 0.0028; m = (np.abs(front0[:, 0] - x) < r) & (np.abs(front0[:, 2] - z) < r)
    if not m.any(): return fallback
    ys = front0[m, 1]; ys = ys[(ys > -0.146) & (ys < -0.090)]
    # FRONT-MOST surface (minimum y): ignores recessed old socket-bowl interior verts at the same (x,z)
    # while still following genuine local depth (recessed lateral temple hollow at the outer canthus)
    return float(np.min(ys)) if len(ys) else fallback

# ---- aperture boundary (clean parametrisation): upper inner->outer, lower outer->inner
def aperture_boundary():
    bnd = []
    for i in range(NU):
        t = i / (NU - 1.0); u = U_IN + (U_OUT - U_IN) * t; line = V_IN + (V_OUT - V_IN) * t
        v = line + A_UP * (math.sin(math.pi * t) ** 0.88) * (1.0 + 0.06 * (t - 0.5)); bnd.append((u, v, True, t))
    for i in range(NL):
        t = 1.0 - i / (NL - 1.0); u = U_IN + (U_OUT - U_IN) * t; line = V_IN + (V_OUT - V_IN) * t
        v = line - A_LOW * (math.sin(math.pi * t) ** 0.94) * (1.0 - 0.04 * (t - 0.5)); bnd.append((u, v, False, t))
    return bnd
BND = aperture_boundary()
# ring positions
RING = []
for (u, v, up, t) in BND:
    th = math.atan2(v, u); ct, st = math.cos(th), math.sin(th)
    r_r = 1.0 / math.sqrt((ct / A_RING) ** 2 + (st / B_RING) ** 2 + 1e-12)
    RING.append((r_r * ct, r_r * st))
def local_angle(u, v): return math.atan2(v, u)

report = {'parameters': {'eye_centre_abs_x': Xc, 'eye_centre_z': Zc, 'eyeball_centre_y': Cy, 'eyeball_radius': R_EYE, 'lid_thickness': T_LID,
                          'aperture_u_in': U_IN, 'aperture_u_out': U_OUT, 'aperture_v_in': V_IN, 'aperture_v_out': V_OUT, 'A_up': A_UP, 'A_low': A_LOW,
                          'cut_ellipse_a': A_CUT, 'cut_ellipse_b': B_CUT, 'ring_ellipse_a': A_RING, 'ring_ellipse_b': B_RING, 'rows': ROWS.tolist(), 'columns': NCOL}, 'sides': {}}

bm = bmesh.new(); bm.from_mesh(me)
for side, name in ((1, 'L'), (-1, 'R')):
    cx = side * Xc
    # ---- 1) cut window
    kill = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.y > -0.045: continue
        if ((c.x - cx) / A_CUT) ** 2 + ((c.z - ZC_CUT) / B_CUT) ** 2 < 1.0: kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    # ---- 2) front boundary loop of the hole, relaxed
    bedges = [e for e in bm.edges if e.is_boundary and all(v.co.y < -0.075 for v in e.verts)
              and all(side * v.co.x > 0.003 for v in e.verts) and all(1.40 < v.co.z < 1.47 for v in e.verts)]
    adj = {}
    for e in bedges:
        a, b = e.verts; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    seen = set(); loops = []
    for v0 in list(adj):
        if v0 in seen: continue
        comp = []; prev = None; cur = v0
        while True:
            comp.append(cur); seen.add(cur)
            nxts = [n for n in adj[cur] if n is not prev]
            nxt = nxts[0] if nxts else None
            if nxt is None or nxt is v0 or nxt in seen: break
            prev, cur = cur, nxt
        if len(comp) >= 8: loops.append(comp)
    loop = min(loops, key=lambda L: float(np.mean([v.co.y for v in L]))); M = len(loop)
    for it in range(3):
        newco = [0.5 * loop[j].co + 0.25 * (loop[(j - 1) % M].co + loop[(j + 1) % M].co) for j in range(M)]
        for j in range(M): loop[j].co = newco[j]
    # sort boundary loop by local angle (CCW)
    loop = sorted(loop, key=lambda v: local_angle(side * (v.co.x - cx), v.co.z - Zc))
    thB = [local_angle(side * (v.co.x - cx), v.co.z - Zc) for v in loop]
    # ---- 3) clean eyelid grid
    w_end = []; grid = []
    colinfo = []
    for ci, (u, v, up, t) in enumerate(BND):
        uo, vo = RING[ci]; th = local_angle(u, v)
        ym = y_face_orig(cx + side * uo, ZC_RING + vo)
        s0 = 0.06; uu0 = u * (1 - s0) + uo * s0; vv0 = v * (1 - s0) + vo * s0
        w_start = math.sqrt(max(R_LID * R_LID - (uu0 * uu0 + vv0 * vv0), 0.0))
        env = math.sin(math.pi * t) ** 0.60
        rr_ap = u * u + v * v
        w_floor = 0.0070 * (1.0 - smoothstep((R_LID + 0.0005) ** 2, (R_LID + 0.0042) ** 2, rr_ap))
        colinfo.append({'uo': uo, 'vo': vo, 'ym': ym, 'w_start': w_start, 'w_end': Cy - ym, 'env': env, 'up': up, 'th': th, 'w_floor': w_floor})
    for ri, srel in enumerate(ROWS):
        srel = float(srel); row = []
        for ci, (u, v, up, t) in enumerate(BND):
            c = colinfo[ci]; uo, vo = c['uo'], c['vo']
            uu = u * (1 - srel) + uo * srel; vv = v * (1 - srel) + vo * srel
            if ri == NR - 1:
                w = c['w_end'] + 0.00005; x = cx + side * uo; z = ZC_RING + vo          # orbital ring on the face plane
            else:
                rr = uu * uu + vv * vv
                w_sph = math.sqrt(max(R_LID * R_LID - rr, 0.0))
                w_eff = max(w_sph, c['w_floor'] * (1.0 - smoothstep(0.10, 0.45, srel)))   # canthal floor: corners stay ~7 mm in front of eye centre
                if srel <= 0.06:
                    w = w_eff + 0.00012
                else:
                    # sphere-hugging shell at the CURRENT row radius, blended to the orbital ring plane
                    k2 = smoothstep(0.08, 0.85, srel)
                    w = w_eff * (1 - k2) + c['w_end'] * k2
                    fade = 1.0 - smoothstep(0.62, 0.92, srel)
                    if up:
                        w -= 0.00095 * c['env'] * math.exp(-((srel - 0.20) / 0.055) ** 2) * fade
                        w += 0.00055 * c['env'] * math.exp(-((srel - 0.31) / 0.07) ** 2) * fade
                    else:
                        w -= 0.00022 * c['env'] * math.exp(-((srel - 0.18) / 0.05) ** 2) * fade
                        w += 0.00030 * c['env'] * math.exp(-((srel - 0.36) / 0.08) ** 2) * fade
                x = cx + side * uu; z = Zc + vv
            row.append(bm.verts.new((x, Cy - w, z)))
        grid.append(row)
    ctr = Vector((cx, Cy, Zc)); newfaces = []
    for ri in range(NR - 1):
        a_row, b_row = grid[ri], grid[ri + 1]
        for j in range(NCOL):
            j2 = (j + 1) % NCOL
            verts_q = (a_row[j], a_row[j2], b_row[j2], b_row[j]) if side > 0 else (a_row[j], b_row[j], b_row[j2], a_row[j2])
            try: newfaces.append(bm.faces.new(verts_q))
            except ValueError: pass
    sdot = 0.0
    for f in newfaces:
        f.normal_update(); sdot += f.normal.dot(f.calc_center_median() - ctr)
    if sdot < 0: bmesh.ops.reverse_faces(bm, faces=newfaces)
    # ---- 4) collar bridge: orbital ring (NCOL, sorted CCW by angle) -> face hole loop (M, CCW)
    R = grid[NR - 1]
    order = sorted(range(NCOL), key=lambda j: local_angle(colinfo[j]['uo'], colinfo[j]['vo']))
    Rs = [R[j] for j in order]; thR = [local_angle(colinfo[j]['uo'], colinfo[j]['vo']) for j in order]
    # unwrap angles starting from the smallest
    def unwrap(sorted_thetas): return list(sorted_thetas)
    thR_u = thR + [thR[0] + 2 * math.pi] + [thR[k] + 2 * math.pi for k in range(1, NCOL)]
    thB_u = thB + [thB[0] + 2 * math.pi] + [thB[k] + 2 * math.pi for k in range(1, M)]
    # careful: thR/thB are in (-pi, pi]; rotate lists so they start at the minimum angle (already sorted ascending); the appended elements extend past 2pi for wrap
    def ext(thetas):
        base = thetas[0]; return thetas + [base + 2 * math.pi]
    def ext2(thetas):   # length n+1 covering one full turn
        base = thetas[0]; seq = list(thetas) + [base + 2 * math.pi]; return seq
    # For merge we need angular position of each vertex in [base, base+2pi]; duplicate arrays with wrap index
    def seqR(i): return thR[i % NCOL] + (2 * math.pi if i >= NCOL else 0.0)
    def seqB(k): return thB[k % M] + (2 * math.pi if k >= M else 0.0)
    I = NCOL; K = M; i = 0; k = 0; collar = []
    while i < I or k < K:
        # next angles
        a_next = seqR(i + 1) if i + 1 < I + 1 else None
        b_next = seqB(k + 1) if k + 1 < K + 1 else None
        if a_next is None and b_next is None: break
        if b_next is None or (a_next is not None and a_next <= b_next):
            v1 = Rs[(i + 1) % NCOL]; v2 = Rs[i % NCOL]; v3 = loop[k % M]
            collar.append((v2, v3, v1)); i += 1
        else:
            v1 = Rs[i % NCOL]; v2 = loop[(k + 1) % M]; v3 = loop[k % M]
            collar.append((v1, v3, v2)); k += 1
    cf = []
    for tri in collar:
        if len(set(tri)) < 3: continue
        try: cf.append(bm.faces.new(tri))
        except ValueError: pass
    # orient collar to the front (-Y)
    sy = 0.0
    for f in cf:
        f.normal_update(); sy += -f.normal.y
    if sy < 0: bmesh.ops.reverse_faces(bm, faces=cf)
    print('EYELID', name, 'ring cols', NCOL, 'rows', NR, 'grid faces', len(newfaces), 'collar tris', len(cf), 'boundary cols', M, 'orient', round(sdot, 2), round(sy, 2), flush=True)
    # ---- 5) eyeball volume
    bm3 = bmesh.new()
    try: bmesh.ops.create_uvsphere(bm3, u_segments=64, v_segments=32, radius=R_EYE)
    except TypeError: bmesh.ops.create_uvsphere(bm3, u_segments=64, v_segments=32, diameter=R_EYE)
    bmesh.ops.translate(bm3, verts=bm3.verts[:], vec=Vector((cx, Cy, Zc)))
    em = bpy.data.meshes.new('JAY_Eyeball_' + name); bm3.to_mesh(em); bm3.free()
    for pl in em.polygons: pl.use_smooth = True
    em.materials.clear(); em.materials.append(eye_mat)
    eb = bpy.data.objects.new('JAY_Eyeball_' + name, em); col_o.objects.link(eb)
    eb['anatomy'] = 'eyeball volume R=12.5mm, centre from calibrated reference eye landmarks'
    report['sides'][name] = {'ring_columns': NCOL, 'lid_rows': NR, 'grid_quads': len(newfaces), 'collar_tris': len(cf), 'boundary_columns': M, 'removed_body_faces': len(kill)}
bm.to_mesh(me); bm.free(); me.update()
for pl in me.polygons: pl.use_smooth = True
print('BODY after orbital construction: verts', len(me.vertices), 'faces', len(me.polygons))
bmx = bmesh.new(); bmx.from_mesh(me)
nb = sum(1 for e in bmx.edges if e.is_boundary); nm = sum(1 for e in bmx.edges if not e.is_manifold and not e.is_boundary); bmx.free()
print('BODY boundary edges:', nb, 'non-manifold-non-boundary edges:', nm)
(V73 / 'logs').mkdir(exist_ok=True); json.dump(report, open(V73 / 'logs/orbital_parameters.json', 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT)); print('SAVED', OUT)
