import bpy, numpy as np, sys
argv=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=argv[0])
o=bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']; m=o.data
co=np.empty(len(m.vertices)*3,dtype=np.float32); m.vertices.foreach_get('co',co); co=co.reshape(-1,3)
np.savez(argv[1],co=co)
print('EXPORTED',co.shape)
