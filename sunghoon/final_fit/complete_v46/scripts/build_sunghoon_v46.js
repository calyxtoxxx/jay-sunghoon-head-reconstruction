// V46 build: material/texture recovery only. Geometry untouched.
// Run in a ba session opened on complete_v45/Sunghoon_Complete_V45.blend.
// Texture: scripts/repair_texture.mjs (hue<25 red->pink, 14,780 px) + scripts/paint_collar_rect.mjs
//   (collar TRELLIS rect -> consistent purple gradient). Then repoint the image datablock,
//   tweak unlinked Principled inputs only, fingerprint-check, save .blend, export .glb.
const DEST = 'F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46';
function hashStr(s){ let h=2166136261>>>0; for(let i=0;i<s.length;i++){ h ^= s.charCodeAt(i); h = Math.imul(h,16777619)>>>0; } return h.toString(16).padStart(8,'0'); }
function fingerprint(){ const fp={}; for(const ob of C.scene.objects){ if(ob.type!=='MESH') continue; let s=''; for(const v of ob.data.vertices){ const p=ob.matrix_world.matmul(v.co); s+=p.x.toFixed(6)+','+p.y.toFixed(6)+','+p.z.toFixed(6)+';'; } fp[ob.name]={verts:ob.data.vertices.length, polys:ob.data.polygons.length, hash:hashStr(s)}; } return fp; }
const before = fingerprint();
const img = D.images.get('Sunghoon_BaseColor_Graded.png');
const oldPath = img.filepath;
img.filepath = DEST + '/textures/Sunghoon_BaseColor_Graded_V46.png';
let reloaded = false;
try { img.reload(); reloaded = true; } catch(e) { reloaded = String(e); }
function setUnlinked(matName, vals){ const m = D.materials.get(matName); for(const n of m.node_tree.nodes){ if(n.bl_idname==='ShaderNodeBsdfPrincipled'){ for(const [k,v] of Object.entries(vals)){ const inp = n.inputs.get(k); if(inp && !inp.links.length) inp.default_value = v; } } } }
setUnlinked('Skin', { 'Subsurface Weight':0.18, 'Subsurface Radius':[1.0,0.22,0.11], 'Subsurface Scale':0.01, 'Specular IOR Level':0.38 });
setUnlinked('MAT_Sunghoon_TRELLIS2_PBR', { 'Specular IOR Level':0.45, 'Subsurface Weight':0 });
const after = fingerprint();
const mismatches = Object.keys(before).filter(k => before[k].hash !== after[k].hash);
bpy.ops.wm.save_as_mainfile({ filepath: DEST + '/Sunghoon_Complete_V46.blend' });
bpy.ops.object.select_all({ action:'DESELECT' });
for(const o of C.scene.objects){ if(o.type==='MESH' && o.name!=='Studio floor') o.select_set(true); }
bpy.ops.export_scene.gltf({ filepath: DEST + '/Sunghoon_Complete_V46.glb', export_format:'GLB', export_apply:true, use_selection:true, export_cameras:false, export_lights:false });
fs.write('audit/v46_build_report.json', JSON.stringify({ image_old_path: oldPath, image_new_path: img.filepath, reloaded, fingerprints_match: mismatches.length===0, mismatches, before, after }, null, 2));
return { reloaded, fingerprints_match: mismatches.length===0, mismatches, saved: DEST + '/Sunghoon_Complete_V46.blend', glb: DEST + '/Sunghoon_Complete_V46.glb' };
