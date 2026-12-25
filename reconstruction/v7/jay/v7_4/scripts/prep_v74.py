"""prep_v74.py - v7.4 preparation on a copy of the approved v7.3 blend (no overwrite of v7.3):
  1. closes the hidden old-socket boundary loops (90 & 40 verts per eye) left inside the head behind the
     eyeballs -> only the neck cut (216) and the two natural palpebral aperture margins (72 each) remain open;
  2. pins and shrinks the oversized ears toward the skull (smooth x/y/z warp on ear geometry only);
  3. removes the old blank v7.3 eyeball objects (replaced by constructed eyes in build_eyes_v74.py).
Writes work/jay_v7_4_work.blend and logs/verification_prep.json.  No facial sculpting happens here."""
import bpy, bmesh, math, json, numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent; V74 = HERE.parent
def find_root(p):
    p = Path(p).resolve()
    for q in [p] + list(p.parents):
        if (q / 'references' / 'views' / 'jay').exists(): return q
ROOT = find_root(HERE); V73 = ROOT / 'reconstruction/v7/jay/v7_3'
SRC = V73 / 'jay_head_blockout_v7_3.blend'; OUT = V74 / 'work/jay_v7_4_work.blend'
bpy.ops.wm.open_mainfile(filepath=str(SRC))
body = bpy.data.objects['JAY_Blockout']; me = body.data
def smoothstep(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
# ---- 1) close hidden socket loops
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
bedges = [e for e in bm.edges if e.is_boundary]
adj = {}
for e in bedges:
    a, b = e.verts; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
# connected components
seen = set(); comps = []
for v0 in list(adj):
    if v0 in seen: continue
    stack = [v0]; comp = []; seen.add(v0)
    while stack:
        c = stack.pop(); comp.append(c)
        for n in adj[c]:
            if n not in seen: seen.add(n); stack.append(n)
    comps.append(comp)
report = {'loops_before': [len(c) for c in comps], 'filled_loops': []}
for comp in comps:
    n = len(comp)
    if n in (216, 72): continue          # neck cut + natural eyelid margins stay open
    cset = set(comp)
    le = [e for e in bedges if e.verts[0] in cset and e.verts[1] in cset]
    res = bmesh.ops.holes_fill(bm, edges=le, sides=0)
    newf = [g for g in res.get('faces', []) if isinstance(g, bmesh.types.BMFace)]
    report['filled_loops'].append({'n': n, 'faces_created': len(newf)})
    if not newf:
        # fallback: triangle fill
        res2 = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=le)
        report['filled_loops'][-1]['faces_created'] = len(res2.get('geom', []))
bm.normal_update()
bm.to_mesh(me); bm.free(); me.update()
# verify
bm = bmesh.new(); bm.from_mesh(me); be = [e for e in bm.edges if e.is_boundary]; nm = [e for e in bm.edges if (not e.is_manifold) and (not e.is_boundary)]
report['after_fill'] = {'boundary_edges': len(be), 'nonmanifold_nonboundary_edges': len(nm)}
bm.free()
# ---- 2) ear pin / reduction (warp on ear vertices only)
co = np.array([list(v.co) for v in me.vertices]); orig = co.copy()
EX = 0.0665                       # skull attachment threshold |x|
for i in range(len(co)):
    x, y, z = orig[i]; ax = abs(x); sgn = 1.0 if x >= 0 else -1.0
    if ax <= EX: continue
    r2 = ((z - 1.424) / 0.030) ** 2 + ((y + 0.014) / 0.036) ** 2
    if z < 1.385 or z > 1.462 or y < -0.062 or y > 0.035: continue
    wyz = 1.0 - smoothstep(0.95, 1.45, r2)
    wx = smoothstep(EX, EX + 0.010, ax)
    w = wx * wyz
    if w <= 0: continue
    # pin outward projection by 40% (x beyond EX scaled 0.60), shrink ear height 10% about z=1.424, shift back +4mm
    nx = sgn * (EX + (ax - EX) * (1.0 - 0.40 * w))
    nz = 1.424 + (z - 1.424) * (1.0 - 0.10 * w)
    ny = y + 0.004 * w
    me.vertices[i].co = (nx, ny, nz)
me.update()
co2 = np.array([list(v.co) for v in me.vertices])
report['ears'] = {'xmax_before_mm': round(float(np.abs(orig[:, 0]).max()) * 1000, 1),
                  'ear_region_xmax_before_mm': round(float(np.abs(orig[(orig[:, 2] > 1.39) & (orig[:, 2] < 1.46), 0]).max()) * 1000, 1),
                  'ear_region_xmax_after_mm': round(float(np.abs(co2[(co2[:, 2] > 1.39) & (co2[:, 2] < 1.46), 0]).max()) * 1000, 1),
                  'verts_moved_gt_0.1mm': int((np.linalg.norm(co2 - orig, axis=1) * 1000 > 0.1).sum())}
# ---- 3) remove old blank eyeballs (replaced by constructed eyes)
for o in list(bpy.data.objects):
    if o.name.startswith('JAY_Eyeball_'): bpy.data.objects.remove(o, do_unlink=True)
(V74 / 'logs').mkdir(exist_ok=True); json.dump(report, open(V74 / 'logs/verification_prep.json', 'w'), indent=1)
print('PREP', json.dumps(report))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT)); print('SAVED', OUT)
