"""Quick Eevee material/beauty previews (not the QA clay pipeline). Usage: blender -b -P quick_studio.py -- --blend X --out DIR --tag jay --zcenter 1.45 --scale 0.42 --views front,threequarter,side,back [--res 900] [--samples 32]"""
import bpy, sys, os, math, argparse
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ap=argparse.ArgumentParser(); ap.add_argument('--blend',required=True); ap.add_argument('--out',required=True); ap.add_argument('--tag',default='head'); ap.add_argument('--zcenter',type=float,default=1.45); ap.add_argument('--scale',type=float,default=0.42); ap.add_argument('--res',type=int,default=900); ap.add_argument('--views',default='front,threequarter,side,back'); ap.add_argument('--samples',type=int,default=32); ap.add_argument('--bg',default='0.33,0.33,0.34')
a=ap.parse_args(argv)
bpy.ops.wm.open_mainfile(filepath=a.blend)
sc=bpy.context.scene
try: sc.render.engine='BLENDER_EEVEE_NEXT'
except Exception:
    try: sc.render.engine='BLENDER_EEVEE'
    except Exception as e: print('ENGINE ERR',e)
print('ENGINE',sc.render.engine)
sc.render.resolution_x=a.res; sc.render.resolution_y=a.res; sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'; sc.render.film_transparent=False
try:
    sc.eevee.taa_render_samples=a.samples
    sc.eevee.use_raytracing=False
except Exception: pass
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=0.0
bg=[float(x) for x in a.bg.split(',')]
w=bpy.data.worlds.new('StudioWorld'); sc.world=w; w.use_nodes=True
bgn=w.node_tree.nodes.get('Background'); bgn.inputs['Color'].default_value=(bg[0],bg[1],bg[2],1); bgn.inputs['Strength'].default_value=0.36
# hide old cameras/lights
for o in bpy.data.objects:
    if o.type in ('CAMERA','LIGHT'): o.hide_render=True
# lights parented near head coordinate (static studio around head)
def add_area(name, loc, energy, size, color=(1,1,1), target=(0,-0.02,1.44)):
    ld=bpy.data.lights.new(name,'AREA'); ld.energy=energy; ld.shape='DISK'; ld.size=size; ld.color=color
    lo=bpy.data.objects.new(name,ld); sc.collection.objects.link(lo); lo.location=loc
    d=Vector(target)-Vector(loc); lo.rotation_euler=d.to_track_quat('-Z','Y').to_euler(); return lo
add_area('Key',(-0.72,-1.05,1.85), 42, 0.7, (1.0,0.95,0.90))
add_area('Fill',(0.85,-0.9,1.55), 10, 1.0, (0.88,0.93,1.0))
add_area('Rim',(0.25,0.9,1.85), 30, 0.6, (0.96,0.97,1.0))
add_area('Top',(0.0,-0.1,2.25), 8, 0.8, (1.0,1.0,1.0))
camd=bpy.data.cameras.new('StudioCam'); cam=bpy.data.objects.new('StudioCam',camd); sc.collection.objects.link(cam); sc.camera=cam
camd.type='ORTHO'; camd.ortho_scale=a.scale; camd.clip_start=0.05; camd.clip_end=50
center=Vector((0,0,a.zcenter))
views={'front':(0,-3),'threequarter':(-3*math.sin(math.radians(32)),-3*math.cos(math.radians(32))),'threequarter_r':(3*math.sin(math.radians(32)),-3*math.cos(math.radians(32))),'side':(-3,0),'side_r':(3,0),'back':(0,3)}
os.makedirs(a.out,exist_ok=True)
for v in [x.strip() for x in a.views.split(',') if x.strip()]:
    dx,dy=views[v]; cam.location=(dx,dy,a.zcenter)
    cam.rotation_euler=(center-Vector(cam.location)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=os.path.join(a.out,f'{a.tag}_{v}.png')
    bpy.ops.render.render(write_still=True); print('RENDERED',sc.render.filepath)

