"""Probe visible polygons at custom-view pixels on a blend. Run:
blender -b --factory-startup -P probe_custom.py -- <blend> <specs.json>
specs: [{"view":"neck","az":0,"el":-10,"ortho":0.18,"tx":0.045,"ty":0.0,"tz":1.41,"px":[[215,405],...]}, ...] (800px renders, same camera math as qc_custom.py)
prints JSON lines to stdout prefixed PROBE
"""
import bpy, sys, os, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
blend, specf = argv[0], argv[1]
specs = json.load(open(specf))
bpy.ops.wm.open_mainfile(filepath=blend)
out = {}
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(o, dg)
    out[o.name] = (bvh, o, len(o.data.polygons))
order = sorted(out.keys(), key=lambda k: -out[k][2])  # head first (largest)
R = 800
for s in specs:
    az = math.radians(s['az']); el = math.radians(s.get('el', 0.0)); RO = 4.0
    t = Vector((s.get('tx', 0.045), s.get('ty', 0.0), s.get('tz', 1.515)))
    off = Vector((math.sin(az) * math.cos(el) * RO, -math.cos(az) * math.cos(el) * RO, math.sin(el) * RO))
    origin = t + off; fwd = (t - origin).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized(); up = right.cross(fwd).normalized()
    for (px, py) in s['px']:
        u = ((px + 0.5) / R - 0.5) * s['ortho']; v = (0.5 - (py + 0.5) / R) * s['ortho']
        p = origin + right * u + up * v
        hit = None
        for name in order:
            bvh, o, n = out[name]
            loc, nor, idx, dist = bvh.ray_cast(p, fwd)
            if idx is not None:
                hit = (name, idx, loc, nor); break
        if hit is None:
            print('PROBE %s px(%d,%d) MISS' % (s['view'], px, py)); continue
        name, idx, loc, nor = hit
        print('PROBE %s px(%d,%d) obj=%s poly=%d loc=(%.4f,%.4f,%.4f) n=(%.2f,%.2f,%.2f)' % (s['view'], px, py, name, idx, loc.x, loc.y, loc.z, nor.x, nor.y, nor.z))
