"""Build a coherent replacement head from the clean local MPFB anatomical mesh.
Saves an experiment only; never overwrites the preserved master.
Run: blender -b --factory-startup -P build_clean_head.py -- <out.blend>
"""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
OUT=argv[0] if argv else r'F:\jhcse\jay\sunghoon\work_fix\hands_on\clean_head_v1.blend'
ROOT=r'F:\jhcse\jay\sunghoon'
# --- clean anatomical base
bpy.ops.wm.open_mainfile(filepath=r'F:\jhcse\jay\mpfb\Jay_AnatomicalBase.blend')
sc=bpy.context.scene
eval_obj=bpy.data.objects['Human'].evaluated_get(bpy.context.evaluated_depsgraph_get())
me_orig=bpy.data.meshes.new_from_object(eval_obj)
eye_src=None; eye_eval_mesh=None; eye_src_mat=None
bm=bmesh.new(); bm.from_mesh(me_orig)
# keep the head, ears and a short neck (MPFB authored coordinates: crown ~1.67)
dele=[]
for f in bm.faces:
    c=f.calc_center_median()
    head = c.z > 1.405 and abs(c.x) < .18
    if not head: dele.append(f)
bmesh.ops.delete(bm, geom=dele, context='FACES')
loose=[v for v in bm.verts if not v.link_faces]
if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
# Close the empty anatomical eye sockets into continuous skin caps. The calibrated portrait
# projection supplies the open eyes on these caps, so there are no rim/glasses artifacts.
bound=[e for e in bm.edges if e.is_boundary]
if bound: bmesh.ops.holes_fill(bm, edges=bound, sides=0)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
# remove original UVs; we author calibrated projection UVs below
for l in list(bm.loops.layers.uv): bm.loops.layers.uv.remove(l)
uv=bm.loops.layers.uv.new('FaceUV')
SX,SY,SZ=.99,.88,1.147; TX,TY,TZ=.045,-.003,-.213
for v in bm.verts:
    x,y,z=v.co; v.co=Vector((x*SX+TX,y*SY+TY,z*SZ+TZ))
me=bpy.data.meshes.new('GEO_Head_Clean_mesh'); bm.to_mesh(me); bm.free(); bm=None
# projection mapping: approved clean portrait square (1024), crown row 30 -> z1.70, chin row 960 -> z1.45
# clamp above the forehead hairline so no painted fringe lands on the scalp.
uvd = me.uv_layers.active.data
for poly in me.polygons:
    for li in poly.loop_indices:
        co=me.vertices[me.loops[li].vertex_index].co
        u=512+(co.x-TX)/.0002688
        row=30+(1.70-co.z)/.0002688
        row=max(545.0,min(972.0,row)); u=max(390.0,min(635.0,u))
        uvd[li].uv=(u/1024.0,1.0-row/1024.0)
for p in me.polygons: p.use_smooth=True
head=bpy.data.objects.new('GEO_Head_Clean',me); sc.collection.objects.link(head)
# face + plain skin materials
clean_tex=os.path.join(ROOT,'work_fix','hands_on','portrait_clean_forehead.png')
tex=bpy.data.images.load(clean_tex if os.path.exists(clean_tex) else os.path.join(ROOT,'work_fix','v2','portrait_square_skin.png')); tex.pack()
face_mat=bpy.data.materials.new('MAT_FACE_PROJECTED_CLEAN'); face_mat.use_nodes=True
bs=face_mat.node_tree.nodes.get('Principled BSDF'); bs.inputs['Roughness'].default_value=.58; bs.inputs['Specular IOR Level'].default_value=.28
tx=face_mat.node_tree.nodes.new('ShaderNodeTexImage'); tx.image=tex; tx.extension='EXTEND'; face_mat.node_tree.links.new(tx.outputs['Color'],bs.inputs['Base Color'])
skin_mat=bpy.data.materials.new('MAT_SKIN_CLEAN'); skin_mat.use_nodes=True; sb=skin_mat.node_tree.nodes.get('Principled BSDF'); sb.inputs['Base Color'].default_value=(.63,.44,.34,1); sb.inputs['Roughness'].default_value=.60; sb.inputs['Specular IOR Level'].default_value=.25
me.materials.append(face_mat); me.materials.append(skin_mat)
# projected face material covers the entire front hemisphere (including outer cheeks);
# the back of the head/nape uses plain skin so no facial features can wrap onto the back.
for p in me.polygons:
    p.material_index=1 if p.center.y > -0.010 else 0
# subsurf smooth
sub=head.modifiers.new('Head_Smooth','SUBSURF'); sub.levels=1; sub.render_levels=1
# hide/remove everything else from MPFB scene
for o in list(sc.objects):
    if o is not head: bpy.data.objects.remove(o,do_unlink=True)
# --- keep the anatomical eyeballs so the sockets are real 3D eyes from every angle
if eye_eval_mesh:
    eyes=bpy.data.objects.new('GEO_Eyes_Clean',eye_eval_mesh); sc.collection.objects.link(eyes)
    for v in eye_eval_mesh.vertices:
        x,y,z=v.co; v.co=Vector((x*SX+TX,y*SY+TY,z*SZ+TZ))
    for p in eye_eval_mesh.polygons: p.use_smooth=True
    if eye_src_mat:
        eye_eval_mesh.materials.clear(); eye_eval_mesh.materials.append(eye_src_mat)
# --- build a clean sculpted hair mass with strand tubes
hair_mat=bpy.data.materials.new('MAT_HAIR_CLEAN'); hair_mat.use_nodes=True; hb=hair_mat.node_tree.nodes.get('Principled BSDF'); hb.inputs['Base Color'].default_value=(.030,.021,.016,1); hb.inputs['Roughness'].default_value=.62; hb.inputs['Specular IOR Level'].default_value=.22
def ss(a,b,x):
    t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)
# cap: skull-following base hair volume, tucked under strand layer
bm=bmesh.new(); nphi=64; nv=22; maxphi=math.radians(130); rows=[]
for j in range(nv+1):
    t=j/nv; ring=[]
    for i in range(nphi+1):
        u=-1+2*i/nphi; phi=u*maxphi
        zlo=1.565+0.045*ss(.55,1.0,abs(u))  # hairline at forehead high, drops at temples
        zhi=1.706
        z=zlo+(zhi-zlo)*t
        zn=(z-1.615)/.105; prof=math.sqrt(max(.03,1-.55*zn*zn))
        rx=.100*prof; ry=.098*prof
        relief=.0020*math.sin(phi*17+z*27)
        ring.append(bm.verts.new((TX+(rx+relief)*math.sin(phi),.010+(ry+relief)*math.cos(phi),z)))
    rows.append(ring)
for a,b in zip(rows[:-1],rows[1:]):
    for i in range(nphi): bm.faces.new((a[i],a[i+1],b[i+1],b[i]))
cen=bm.verts.new((TX,.010,1.710)); top=rows[-1]
for i in range(nphi): bm.faces.new((top[i],top[i+1],cen))
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
cme=bpy.data.meshes.new('GEO_Hair_Base_mesh'); bm.to_mesh(cme); bm.free()
for p in cme.polygons: p.use_smooth=True
cap=bpy.data.objects.new('GEO_Hair_Base',cme); sc.collection.objects.link(cap); cme.materials.append(hair_mat)
# strand tubes around scalp (swept from crown/part to hairline/nape)
def tube(bm, pts, radii, sides=4):
    rings=[]
    for j,p in enumerate(pts):
        # tangent
        t=(pts[min(j+1,len(pts)-1)]-pts[max(j-1,0)]).normalized()
        up=Vector((0,0,1)); n=t.cross(up)
        if n.length<1e-4: n=Vector((1,0,0))
        n.normalize(); b=t.cross(n).normalized(); r=radii[j]
        ring=[]
        for k in range(sides):
            a=2*math.pi*k/sides; ring.append(bm.verts.new(p+(n*math.cos(a)+b*math.sin(a))*r))
        rings.append(ring)
    for a,b in zip(rings[:-1],rings[1:]):
        for k in range(sides): bm.faces.new((a[k],a[(k+1)%sides],b[(k+1)%sides],b[k]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
bm=bmesh.new()
import random
random.seed(12)
# side/back sweeping strands traced along ellipsoid meridians from the crown to the hairline
for s in range(1200):
    side=-1 if s%2 else 1
    phi=math.radians(random.uniform(22,178))*side
    cz=1.596; rz=.110; endz=random.uniform(1.505,1.605)
    theta_end=math.acos(max(-.98,min(.98,(endz-cz)/rz)))
    theta0=random.uniform(.03,.22)
    phi0=random.uniform(-.35,.35); endr=1+random.uniform(.03,.075)
    pts=[]; rad=[]
    for j in range(11):
        t=j/10
        sm=t*t*(3-2*t)
        ang=phi0+(phi-phi0)*sm
        th=theta0+(theta_end-theta0)*sm
        rr=endr+ .012*math.sin(t*math.pi*2.0+s*.7)
        x=TX+ .106*math.sin(th)*math.sin(ang)*rr
        y=.010+ .104*math.sin(th)*math.cos(ang)*rr
        z=cz+rz*math.cos(th)*rr
        pts.append(Vector((x,y,z))); rad.append(.0019*math.sin(math.pi*(.08+.86*t))+.0006)
    tube(bm,pts,rad,4)
# dedicated back/nape curtain so hair hangs down over the exposed rear scalp instead of
# tucking inward at the nape
for s in range(340):
    # rear curtain lives around phi=0 (cos positive = +Y back); spread across the nape
    side=-1 if s%2 else 1
    phi=math.radians(random.uniform(-46,46))
    xe=TX+.095*math.sin(phi); ye=.010+.098*math.cos(phi); ze=random.uniform(1.495,1.565)
    x0=TX+random.uniform(-.030,.030); y0=.014+random.uniform(-.020,.025); z0=random.uniform(1.700,1.708)
    c1=Vector((TX+.070*math.sin(phi),.010+.078*math.cos(phi),1.684))
    c2=Vector((xe*1.02-.45*TX,.010+.104*math.cos(phi),1.595))
    p0=Vector((x0,y0,z0)); p3=Vector((xe,ye,ze))
    pts=[]; rad=[]
    for j in range(13):
        t=j/12; om=1-t
        p=om**3*p0+3*om*om*t*c1+3*om*t*t*c2+t**3*p3
        p.y+=.006*math.sin(t*math.pi*2+s*.8)
        pts.append(p)
        rad.append(.0019*math.sin(math.pi*(.08+.86*t))+.0006)
    tube(bm,pts,rad,4)
# fringe locks: curves from parting toward forehead/temples
for s in range(120):
    side=-1 if s%2 else 1
    jitter=random.uniform(-.008,.008)
    endx=TX+side*random.uniform(.042,.090)
    endz=random.uniform(1.590,1.615)
    endy=-.102+abs(endx-TX)*.25+random.uniform(-.008,.006)
    zlift=random.uniform(.0,.010)
    pts=[]; rad=[]
    r0=random.uniform(.003,.0065)
    for j in range(11):
        t=j/10
        x=TX+side*.01*(1-t)+(endx-TX)*ss(0,.95,t)+jitter*math.sin(math.pi*t)
        z=1.702*(1-t)+endz*t+zlift*math.sin(math.pi*t)
        y=.01*(1-t)+endy*t-.050*math.sin(math.pi*t)
        pts.append(Vector((x,y,z))); rad.append(r0*(1-.72*t)*math.sin(math.pi*(.12+.82*t))+.0005)
    tube(bm,pts,rad,5)
# remove the single stray strand that hangs down the centre-left forehead like a crack
stray=[v for v in bm.verts if .021<v.co.x<.045 and v.co.y<-.080 and 1.582<v.co.z<1.678]
if stray: bmesh.ops.delete(bm, geom=stray, context='VERTS')
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
hme=bpy.data.meshes.new('GEO_Hair_Strands_mesh'); bm.to_mesh(hme); bm.free()
for p in hme.polygons: p.use_smooth=True
strands=bpy.data.objects.new('GEO_Hair_Strands',hme); sc.collection.objects.link(strands); hme.materials.append(hair_mat)
# organize a collection
col=bpy.data.collections.new('COL_SUNGHOON_CLEAN_HEAD'); sc.collection.children.link(col)
for o in [head,cap,strands]:
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
# basic lighting/camera for quick QC in saved experiment
world=bpy.data.worlds.new('W_QC'); sc.world=world; world.use_nodes=True; world.node_tree.nodes['Background'].inputs['Color'].default_value=(.07,.075,.09,1); world.node_tree.nodes['Background'].inputs['Strength'].default_value=.65
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('SAVED',OUT,'head verts',len(me.vertices),'hair verts',len(hme.vertices),'objects',[o.name for o in col.objects])
