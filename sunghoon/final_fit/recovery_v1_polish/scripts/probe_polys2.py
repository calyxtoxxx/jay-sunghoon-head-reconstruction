"""Probe polygons visible at given pixels of custom views. Run:
blender -b --factory-startup -P probe_polys.py -- <blend> <specs.json>
specs: [{"view":"ear_L_side","az":90,"ortho":0.12,"tx":0.045,"ty":0.0,"tz":1.49,"px":[[100,250],...]}, ...] (800px res)
"""
import bpy, sys, os, math, json, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
blend, specf = argv[0], argv[1]
specs = json.load(open(specf))
bpy.ops.wm.open_mainfile(filepath=blend)
ob = bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']
dg = bpy.context.evaluated_depsgraph_get()
bvh = BVHTree.FromObject(ob, dg)
me = ob.data
R = 800
out = []
for s in specs:
    az = math.radians(s['az']); el = math.radians(s.get('el', 0.0)); cd = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); right = Vector((math.cos(az), math.sin(az), 0.0)); up = cd.cross(right) * -1.0
    if up.z < 0: up = -up
    tgt = Vector((s['tx'], s['ty'], s['tz'])); origin = tgt + cd * 3.0
    for (px, py) in s['px']:
        u = ((px + 0.5) / R - 0.5) * s['ortho']; v = (0.5 - (py + 0.5) / R) * s['ortho']
        p = origin + right * u + up * v
        loc, nor, idx, dist = bvh.ray_cast(p, -cd)
        if idx is None:
            print('MISS', s['view'], px, py); continue
        poly = me.polygons[idx]
        c = poly.center
        print('%s px(%d,%d) -> poly %d hit(%.4f,%.4f,%.4f) normal(%.2f,%.2f,%.2f) area_mm2 %.2f' % (s['view'], px, py, idx, loc.x, loc.y, loc.z, poly.normal.x, poly.normal.y, poly.normal.z, poly.area * 1e6))
