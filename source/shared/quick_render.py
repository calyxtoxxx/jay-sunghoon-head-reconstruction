"""Quick orthographic clay previews for head-only or full bust blends.
Usage: blender -b -P quick_render.py -- --blend X.blend --out DIR --tag jay [--zcenter 1.43] [--scale 0.38] [--views front,threequarter,side,back] [--res 900] [--objects Prefix1,Prefix2]
"""
import bpy, sys, os, math, argparse
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
ap=argparse.ArgumentParser(); ap.add_argument('--blend',required=True); ap.add_argument('--out',required=True); ap.add_argument('--tag',default='head'); ap.add_argument('--zcenter',type=float,default=1.43); ap.add_argument('--scale',type=float,default=0.38); ap.add_argument('--res',type=int,default=900); ap.add_argument('--views',default='front,threequarter,side,back'); ap.add_argument('--objects',default=''); ap.add_argument('--mode',default='workbench'); ap.add_argument('--color',default='single')
a=ap.parse_args(argv)
bpy.ops.wm.open_mainfile(filepath=a.blend)
sc=bpy.context.scene
sc.render.engine='BLENDER_WORKBENCH'
sc.render.resolution_x=a.res; sc.render.resolution_y=a.res; sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'; sc.render.film_transparent=False
sh=sc.display.shading
sh.light='STUDIO'; sh.studio_light='paint.sl'
try:
    sh.color_type='MATERIAL' if a.color=='material' else 'SINGLE'
except Exception: pass
sh.single_color=(0.72,0.69,0.66)
sh.show_shadows=True; sh.shadow_intensity=0.35
sh.show_cavity=True; sh.cavity_type='BOTH'; sh.cavity_ridge_factor=1.0; sh.cavity_valley_factor=1.2
sh.show_specular_highlight=True; sh.show_object_outline=False
sh.background_type='VIEWPORT'; sh.background_color=(0.18,0.18,0.19)
sc.display.render_aa='16'
sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=0; sc.view_settings.gamma=1
# manage visible objects
prefixes=[p.strip() for p in a.objects.split(',') if p.strip()]
if prefixes:
    for o in bpy.data.objects:
        if o.type=='MESH': o.hide_render=not any(o.name.startswith(p) for p in prefixes)
# remove existing cameras from render visibility? just add new
for o in list(bpy.data.objects):
    if o.type=='CAMERA': o.hide_render=True
camd=bpy.data.cameras.new('QuickCam'); cam=bpy.data.objects.new('QuickCam',camd); sc.collection.objects.link(cam); sc.camera=cam
camd.type='ORTHO'; camd.ortho_scale=a.scale; camd.lens=50; camd.clip_start=0.05; camd.clip_end=50
center=Vector((0,0,a.zcenter))
def look(pos, target=center, roll=0):
    cam.location=pos
    d=(target-Vector(pos)); cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    cam.rotation_euler.rotate_axis('Z', roll)
views={
 'front':(0,-3,0,0),
 'threequarter':(-3*math.sin(math.radians(32)),-3*math.cos(math.radians(32)),0,0),
 'threequarter_r':(3*math.sin(math.radians(32)),-3*math.cos(math.radians(32)),0,0),
 'side':(-3,0,0,0),
 'side_r':(3,0,0,0),
 'back':(0,3,0,0),
}
os.makedirs(a.out,exist_ok=True)
for v in [x.strip() for x in a.views.split(',') if x.strip()]:
    dx,dy,dz,roll=views[v]; look((dx,dy,a.zcenter+dz), center, roll)
    sc.render.filepath=os.path.join(a.out,f'{a.tag}_{v}_clay.png')
    bpy.ops.render.render(write_still=True)
    print('RENDERED',sc.render.filepath)

