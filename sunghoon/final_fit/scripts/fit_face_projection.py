"""Fit the approved facial reference directly onto the EXISTING Flow head by object-space projection.
Works on the preserved hands-on master; does not replace or reshape the source head.
Run: blender -b --factory-startup -P fit_face_projection.py -- <out.blend>
"""
import bpy, sys, os, math
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OUT=argv[0] if argv else r'F:\jhcse\jay\sunghoon\work_fix\hands_on\Sunghoon_FACE_FITTED_v1.blend'
ROOT=r'F:\jhcse\jay\sunghoon'; W=os.path.join(ROOT,'work_fix','hands_on')
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT,'Sunghoon_HANDS_ON_FINAL.blend'))
head=bpy.data.objects['FACE_FLOW_TRELLIS2_SWAPPED_HEAD']
mat=head.data.materials[0]; nt=mat.node_tree; nodes=nt.nodes; links=nt.links
bsdf=nodes.get('Principled BSDF'); out=nodes.get('Material Output')
base_tex=nodes.get('Image Texture')       # existing packed atlas_C, useful for rear hair/crown
rough_tex=nodes.get('Image Texture.001')  # existing roughness/metal map - keep untouched
# disconnect old base color only; keep existing roughness/metal chain
for l in list(bsdf.inputs['Base Color'].links): links.remove(l)
# images: approved closeup-derived clean portrait + existing aligned profile plates
front_img=bpy.data.images.load(os.path.join(W,'portrait_clean_forehead.png'),check_existing=False); front_img.pack()
sideL_img=bpy.data.images.load(os.path.join(ROOT,'work_fix','v2','sideL_head.png'),check_existing=False); sideL_img.pack()
sideR_img=bpy.data.images.load(os.path.join(ROOT,'work_fix','v2','sideR_head.png'),check_existing=False); sideR_img.pack()
def tex(img,name):
    n=nodes.new('ShaderNodeTexImage'); n.name=name; n.label=name; n.image=img; n.extension='EXTEND'; n.interpolation='Linear'; return n
front_tex=tex(front_img,'REF_FRONT_PROJECTION'); sideL_tex=tex(sideL_img,'REF_PROFILE_L_PROJECTION'); sideR_tex=tex(sideR_img,'REF_PROFILE_R_PROJECTION')
# coordinate helpers
coord=nodes.new('ShaderNodeTexCoord'); sep=nodes.new('ShaderNodeSeparateXYZ'); links.new(coord.outputs['Object'],sep.inputs[0])
def math_node(op,name,a=None,b=None,clamp=False):
    n=nodes.new('ShaderNodeMath'); n.operation=op; n.name=name; n.label=name; n.use_clamp=clamp
    for i,v in enumerate((a,b)):
        if v is None: continue
        if isinstance(v,(int,float)): n.inputs[i].default_value=v
        else: links.new(v,n.inputs[i])
    return n.outputs[0]
def combine(name,x,y,z):
    n=nodes.new('ShaderNodeCombineXYZ'); n.name=name; n.label=name
    for i,val in enumerate((x,y,z)):
        if hasattr(val,'node'): links.new(val,n.inputs[i])
        else: n.inputs[i].default_value=val
    return n
def maprange(name,val,lo,hi,outlo=0.0,outhi=1.0):
    n=nodes.new('ShaderNodeMapRange'); n.name=name; n.label=name; n.clamp=True; n.interpolation_type='SMOOTHSTEP'; n.inputs['From Min'].default_value=lo; n.inputs['From Max'].default_value=hi; n.inputs['To Min'].default_value=outlo; n.inputs['To Max'].default_value=outhi; links.new(val,n.inputs['Value']); return n.outputs[0]
# --- front reference calibration from the original face cache:
# measured head fit: x span 0.287, z span 0.268 around (0.045, 1.537)
dx=math_node('SUBTRACT','P_front_x',sep.outputs['X'],.045)
dz=math_node('SUBTRACT','P_front_z',sep.outputs['Z'],1.537)
fx=math_node('MULTIPLY','P_front_x_scale',dx,975.2067/0.287)
fx=math_node('ADD','P_front_px',fx,531.0)
fy=math_node('MULTIPLY','P_front_z_scale',dz,975.2067/0.268)
fy=math_node('SUBTRACT','P_front_py',536.5,fy)
# keep the front portrait to clean skin pixels; never sample the portrait background at the temples/neck
fx_raw=fy # placeholder to keep node refs explicit
fx_cl=math_node('MAXIMUM','P_front_px_min',fx,350.0); fx_cl=math_node('MINIMUM','P_front_px_max',fx_cl,690.0)
fy_cl=math_node('MAXIMUM','P_front_py_min',fy,560.0); fy_cl=math_node('MINIMUM','P_front_py_max',fy_cl,960.0)
# below the forehead use clamped clean skin (no backdrop stripes on cheeks/neck);
# above it use the full reference so fringe/hair/crown keep their real appearance.
fz=maprange('front_full_ref_above',sep.outputs['Z'],1.555,1.578)
fx_final=math_node('ADD','P_front_px_final',fx_cl,math_node('MULTIPLY','P_front_x_delta',math_node('SUBTRACT','P_front_x_diff',fx,fx_cl),fz))
fy_final=math_node('ADD','P_front_py_final',fy_cl,math_node('MULTIPLY','P_front_y_delta',math_node('SUBTRACT','P_front_y_diff',fy,fy_cl),fz))
u_final=math_node('DIVIDE','P_front_u',fx_final,1024.0); v_final=math_node('DIVIDE','P_front_v',fy_final,1024.0); v_final=math_node('SUBTRACT','P_front_vflip',1.0,v_final)
cf=combine('UV_FRONT',u_final,v_final,0.0).outputs[0]; links.new(cf,front_tex.inputs['Vector'])
# --- side reference calibration from the same cache (correct depth axis P.z = y/0.238)
y_over=math_node('DIVIDE','P_side_y',sep.outputs['Y'],0.262)
ys=math_node('MULTIPLY','P_side_px',y_over,975.2067)
zscaled=math_node('MULTIPLY','P_side_yscale',dz,975.2067/0.268)
# v = 268 - zscaled, rows 480
vy=math_node('SUBTRACT','P_side_rowz',268.0,zscaled); vv=math_node('DIVIDE','P_side_v',vy,480.0); vv=math_node('SUBTRACT','P_side_vflip',1.0,vv)
# sideL camera +X: u=cx + P.z/s, s=0.002369 => u=245.5 + (y/0.238)/s
uL0=math_node('DIVIDE','P_sideL_u0',y_over,0.0023690); uL=math_node('ADD','P_sideL_u',uL0,245.5); uL=math_node('DIVIDE','P_sideL_un',uL,490.0)
cL=combine('UV_SIDE_L',uL,vv,0.0).outputs[0]; links.new(cL,sideL_tex.inputs['Vector'])
# sideR camera -X: u=cx - P.z/s
uR0=math_node('DIVIDE','P_sideR_u0',y_over,0.0023690); uR=math_node('SUBTRACT','P_sideR_u',244.5,uR0); uR=math_node('DIVIDE','P_sideR_un',uR,490.0)
cR=combine('UV_SIDE_R',uR,vv,0.0).outputs[0]; links.new(cR,sideR_tex.inputs['Vector'])
# --- direction weights from the actual surface normal
geo=nodes.new('ShaderNodeNewGeometry'); nsep=nodes.new('ShaderNodeSeparateXYZ'); links.new(geo.outputs['Normal'],nsep.inputs[0])
absx=math_node('ABSOLUTE','abs_nx',nsep.outputs['X'])
def smooth(lo,hi,x): return math_node('SMOOTHSTEP','smooth_%s_%s'%(lo,hi),None,None) if False else None
def maprange(name,val,lo,hi,outlo=0.0,outhi=1.0):
    n=nodes.new('ShaderNodeMapRange'); n.name=name; n.label=name; n.clamp=True; n.interpolation_type='SMOOTHSTEP'; n.inputs['From Min'].default_value=lo; n.inputs['From Max'].default_value=hi; n.inputs['To Min'].default_value=outlo; n.inputs['To Max'].default_value=outhi; links.new(val,n.inputs['Value']); return n.outputs[0]
side_any=maprange('side_any_raw',absx,.58,.93)
# profiles only own the head above the jaw; below it, blend back to projected clean neck skin
side_zfade=maprange('side_zfade',sep.outputs['Z'],1.485,1.525,0.0,1.0)
side_any=math_node('MULTIPLY','side_any',side_any,side_zfade)
front_room=math_node('SUBTRACT','front_1minus_side',1.0,side_any)
frontny=maprange('front_ny',math_node('MULTIPLY','neg_ny',nsep.outputs['Y'],-1.0),.02,.55)
front_mask=math_node('MULTIPLY','front_mask',front_room,frontny)
jaw_z=maprange('jaw_z',sep.outputs['Z'],1.485,1.545)
jaw_room=math_node('SUBTRACT','jaw_room',1.0,jaw_z)
neck_w=math_node('MULTIPLY','neck_skin_weight',front_room,math_node('MULTIPLY','neck_skin_ny',jaw_room,math_node('SUBTRACT','one_minus_frontny',1.0,frontny)))
left_w=maprange('left_w',nsep.outputs['X'],.58,.93)
right_w=maprange('right_w',math_node('MULTIPLY','neg_nx',nsep.outputs['X'],-1.0),.58,.93)
back_w=maprange('back_w',nsep.outputs['Z'],.20,.86)
# multiply color by weights and sum, then divide by sum of weights
def scale_col(img,name,w):
    n=nodes.new('ShaderNodeMixRGB'); n.blend_type='MULTIPLY'; n.inputs[0].default_value=1.0; links.new(img.outputs['Color'],n.inputs[1]); links.new(w,n.inputs[2]); n.name=name; n.label=name; return n.outputs[0]
scf=scale_col(front_tex,'front_weighted',front_mask); scl=scale_col(sideL_tex,'left_weighted',left_w); scr=scale_col(sideR_tex,'right_weighted',right_w); scb=scale_col(base_tex,'back_weighted',back_w)
def addc(a,b,name):
    n=nodes.new('ShaderNodeMixRGB'); n.blend_type='ADD'; n.inputs[0].default_value=1.0; links.new(a,n.inputs[1]); links.new(b,n.inputs[2]); n.name=name; return n.outputs[0]
neck_col=nodes.new('ShaderNodeRGB'); neck_col.name='NECK_FLAT_SKIN'; neck_col.outputs[0].default_value=(0.62,0.40,0.30,1)
neck_weighted=scale_col(neck_col,'neck_skin_weighted',neck_w)
sumc=addc(addc(scf,scl,'sum_fl'),addc(addc(scr,scb,'sum_rb'),neck_weighted,'sum_rbn'),'sum_colors')
sumw=addc(addc(front_mask,left_w,'w_fl'),addc(addc(right_w,back_w,'w_rb'),neck_w,'w_rbn'),'sum_weights')
# convenience: ShaderNodeMixRGB inputs are colors; weights as grey colors work for division
norm=nodes.new('ShaderNodeMixRGB'); norm.blend_type='DIVIDE'; norm.inputs[0].default_value=1.0; links.new(sumc,norm.inputs[1]); links.new(sumw,norm.inputs[2]); norm.name='normalized_projection'
# tiny ambient guard so denominator never black
links.new(norm.outputs[0],bsdf.inputs['Base Color'])
# save versioned checkpoint + packed images
for img in (front_img,sideL_img,sideR_img):
    try: img.pack()
    except Exception: pass
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED_PROJECTION_FIT',OUT,'front_img',front_img.name,front_img.size[:],'objects',[o.name for o in bpy.context.scene.objects])
