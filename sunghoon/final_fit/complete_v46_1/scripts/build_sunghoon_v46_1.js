import { Vector } from 'mathutils';
const DEST = 'F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_1';
function hashStr(s){ let h=2166136261>>>0; for(let i=0;i<s.length;i++){ h ^= s.charCodeAt(i); h = Math.imul(h,16777619)>>>0; } return h.toString(16).padStart(8,'0'); }
function fingerprint(){ const fp={}; for(const ob of C.scene.objects){ if(ob.type!=='MESH') continue; let s=''; for(const v of ob.data.vertices){ const p=ob.matrix_world.matmul(v.co); s+=p.x.toFixed(6)+','+p.y.toFixed(6)+','+p.z.toFixed(6)+';'; } fp[ob.name]={verts:ob.data.vertices.length, polys:ob.data.polygons.length, hash:hashStr(s)}; } return fp; }
const before = fingerprint();
// ---- sleeve UV + material assignment
const ob = D.objects.get('Body_TRELLIS2_Costume'); const me = ob.data;
let uv = me.uv_layers.get('SleeveUV'); if(!uv) uv = me.uv_layers.new('SleeveUV');
me.uv_layers.active = uv;
function isSleeve(c){ return (c[2]>1.05 && c[2]<1.36 && c[0]<-0.14) || (c[2]>1.05 && c[2]<1.36 && c[0]>0.14); }
bpy.ops.object.select_all({action:'DESELECT'}); ob.select_set(true); C.view_layer.objects.active = ob;
bpy.ops.object.mode_set({mode:'EDIT'}); bpy.ops.mesh.select_mode({type:'FACE'}); bpy.ops.mesh.select_all({action:'DESELECT'});
for(const p of me.polygons){ let cx=0,cy=0,cz=0; for(const vi of p.vertices){ const q=ob.matrix_world.matmul(me.vertices[vi].co); cx+=q.x; cy+=q.y; cz+=q.z; } const n=p.loop_total; p.select = isSleeve([cx/n,cy/n,cz/n]); }
bpy.ops.uv.smart_project({angle_limit:1.15, island_margin:0.02, correct_aspect:true, scale_to_bounds:true});
bpy.ops.object.mode_set({mode:'OBJECT'});
// ---- new sleeve material
const baseMat = D.materials.get('MAT_Sunghoon_TRELLIS2_PBR');
let sleeveMat = D.materials.get('MAT_Sunghoon_Sleeve_PBR'); if(!sleeveMat){ sleeveMat = D.materials.new('MAT_Sunghoon_Sleeve_PBR'); sleeveMat.use_nodes = true; }
const nt = sleeveMat.node_tree; nt.nodes.clear(); nt.links.clear();
const out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location=[600,0];
const bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled'); bsdf.location=[300,0]; bsdf.inputs['Specular IOR Level'].default_value = 0.45; bsdf.inputs['Subsurface Weight'].default_value = 0;
nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface']);
const uvNode = nt.nodes.new('ShaderNodeUVMap'); uvNode.location=[-500,0]; uvNode.uv_map = 'SleeveUV';
const baseTex = nt.nodes.new('ShaderNodeTexImage'); baseTex.location=[-250,150]; baseTex.label='SLEEVE BASE COLOR'; baseTex.image = D.images.load(DEST + '/textures/Sunghoon_Sleeve_BaseColor_V46_1.png', {check_existing:true}); baseTex.image.colorspace_settings.name='sRGB';
const ormTex = nt.nodes.new('ShaderNodeTexImage'); ormTex.location=[-250,-150]; ormTex.label='SLEEVE ORM'; ormTex.image = D.images.load(DEST + '/textures/Sunghoon_Sleeve_ORM_V46_1.png', {check_existing:true}); ormTex.image.colorspace_settings.name='Non-Color';
const sep = nt.nodes.new('ShaderNodeSeparateColor'); sep.location=[0,-150];
nt.links.new(uvNode.outputs['UV'], baseTex.inputs['Vector']); nt.links.new(uvNode.outputs['UV'], ormTex.inputs['Vector']);
nt.links.new(baseTex.outputs['Color'], bsdf.inputs['Base Color']);
nt.links.new(ormTex.outputs['Color'], sep.inputs['Color']);
nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic']); nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness']);
const globalImg = D.images.load(DEST + '/textures/Sunghoon_BaseColor_Graded_V46_1.png', {check_existing:true}); globalImg.colorspace_settings.name='sRGB';
const bodyBaseNode = baseMat.node_tree.nodes.get('Image Texture'); bodyBaseNode.image = globalImg;
const bodyOrmNode = baseMat.node_tree.nodes.get('Image Texture.001');
let bodyUv = baseMat.node_tree.nodes.get('UVMap'); if(!bodyUv){ bodyUv = baseMat.node_tree.nodes.new('ShaderNodeUVMap'); bodyUv.uv_map='UVMap'; bodyUv.location=[-500,0]; baseMat.node_tree.links.new(bodyUv.outputs['UV'], bodyBaseNode.inputs['Vector']); if(bodyOrmNode) baseMat.node_tree.links.new(bodyUv.outputs['UV'], bodyOrmNode.inputs['Vector']); }
me.materials.clear(); me.materials.append(baseMat); me.materials.append(sleeveMat);
let sleeveFaces = 0;
for(const p of me.polygons){ let cx=0,cy=0,cz=0; for(const vi of p.vertices){ const q=ob.matrix_world.matmul(me.vertices[vi].co); cx+=q.x; cy+=q.y; cz+=q.z; } const n=p.loop_total; if(isSleeve([cx/n,cy/n,cz/n])){ p.material_index = 1; sleeveFaces++; } }
// ---- global base color repair
globalImg.pack();
for(const im of [baseTex.image, ormTex.image]) im.pack();
const img = D.images.get('Sunghoon_BaseColor_Graded.png');
if(img && img.users === 0) D.images.remove(img);
// ---- skin shader refinement
const skin = D.materials.get('Skin');
const sbsdf = skin.node_tree.nodes.find(n=>n.bl_idname==='ShaderNodeBsdfPrincipled');
sbsdf.inputs['Subsurface Weight'].default_value = 0.22;
sbsdf.inputs['Subsurface Radius'].default_value = [1.0,0.24,0.12];
sbsdf.inputs['Subsurface Scale'].default_value = 0.012;
sbsdf.inputs['Specular IOR Level'].default_value = 0.28;
const normNode = skin.node_tree.nodes.get('Normal Map'); if(normNode) normNode.inputs['Strength'].default_value = 1.15;
const after = fingerprint();
const mismatches = Object.keys(before).filter(k => before[k].hash !== after[k].hash);
bpy.ops.wm.save_as_mainfile({ filepath: DEST + '/Sunghoon_Complete_V46_1.blend' });
bpy.ops.object.select_all({action:'DESELECT'});
for(const o of C.scene.objects){ if(o.type==='MESH' && o.name!=='Studio floor') o.select_set(true); }
bpy.ops.export_scene.gltf({ filepath: DEST + '/Sunghoon_Complete_V46_1.glb', export_format:'GLB', export_apply:true, use_selection:true, export_cameras:false, export_lights:false });
fs.write('audit/v461_build_report.json', JSON.stringify({ sleeveFaces, image_new_path: globalImg.filepath, images_packed: [globalImg.name, baseTex.image.name, ormTex.image.name].map(n=>D.images.get(n).name), fingerprints_match: mismatches.length===0, mismatches, before, after }, null, 2));
return { sleeveFaces, fingerprints_match: mismatches.length===0, mismatches, saved: DEST + '/Sunghoon_Complete_V46_1.blend', glb: DEST + '/Sunghoon_Complete_V46_1.glb' };