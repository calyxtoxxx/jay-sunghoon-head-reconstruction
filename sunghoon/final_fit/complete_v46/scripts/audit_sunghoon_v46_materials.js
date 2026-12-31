import { Vector } from 'mathutils';
function hashStr(s){ let h=2166136261>>>0; for(let i=0;i<s.length;i++){ h ^= s.charCodeAt(i); h = Math.imul(h,16777619)>>>0; } return h.toString(16).padStart(8,'0'); }
function safe(fn){ try { return fn(); } catch(e){ return null; } }
const out = { source: C.scene.filepath || '', objects: [], materials: [], images: [], fingerprints: {} };
for (const img of D.images) {
  out.images.push({ name: img.name, filepath: safe(()=> img.filepath), size: safe(()=> [img.size[0], img.size[1]]), colorspace: safe(()=> img.colorspace_settings.name), packed: safe(()=> img.packed_file ? true : false), users: safe(()=> img.users) });
}
const seenMat = new Set();
for (const ob of C.scene.objects) {
  if (ob.type !== 'MESH') continue;
  const me = ob.data;
  const uvLayers = [...me.uv_layers].map(u => u.name);
  let uvStats = null;
  if (me.uv_layers.length) {
    const d = me.uv_layers[0].data; let mnx=Infinity,mny=Infinity,mxx=-Infinity,mxy=-Infinity,outside=0;
    for (let i=0;i<d.length;i++){ const uv=d[i].uv; if(uv.x<mnx)mnx=uv.x; if(uv.y<mny)mny=uv.y; if(uv.x>mxx)mxx=uv.x; if(uv.y>mxy)mxy=uv.y; if(uv.x<0||uv.x>1||uv.y<0||uv.y>1) outside++; }
    uvStats = { layer: me.uv_layers[0].name, loops: d.length, min: [mnx,mny], max: [mxx,mxy], outside01: outside };
  }
  let fpStr = '';
  for (const v of me.vertices) { const p = ob.matrix_world.matmul(v.co); fpStr += p.x.toFixed(6)+','+p.y.toFixed(6)+','+p.z.toFixed(6)+';'; }
  out.fingerprints[ob.name] = { verts: me.vertices.length, polys: me.polygons.length, hash: hashStr(fpStr), bbox_world: safe(()=> { let mn=[1e9,1e9,1e9], mx=[-1e9,-1e9,-1e9]; for(const v of me.vertices){ const p=ob.matrix_world.matmul(v.co); mn=[Math.min(mn[0],p.x),Math.min(mn[1],p.y),Math.min(mn[2],p.z)]; mx=[Math.max(mx[0],p.x),Math.max(mx[1],p.y),Math.max(mx[2],p.z)]; } return {min:mn,max:mx}; }) };
  const mats = [];
  for (let i=0;i<me.materials.length;i++){ const m=me.materials[i]; if(!m) continue; mats.push(m.name); if(!seenMat.has(m.name)){ seenMat.add(m.name); const md={ name:m.name, use_nodes:m.use_nodes, nodes:[] };
    if (m.node_tree) { for (const n of m.node_tree.nodes) { const nd={ type:n.bl_idname, name:n.name }; if(n.bl_idname==='ShaderNodeTexImage') nd.image = safe(()=> n.image ? n.image.name : null);
      if(n.bl_idname==='ShaderNodeBsdfPrincipled'){ nd.inputs={}; for(const inp of n.inputs){ nd.inputs[inp.name]= safe(()=> inp.default_value); } }
      nd.links_in = safe(()=> [...(n.inputs||[])].filter(inp=> inp.links.length).map(inp=> ({input: inp.name, from: inp.links[0].from_node.name + '.' + inp.links[0].from_socket.name})));
      md.nodes.push(nd); }
    } out.materials.push(md); }
  }
  out.objects.push({ name: ob.name, verts: me.vertices.length, polys: me.polygons.length, materials: mats, uv_layers: uvLayers, uv_stats: uvStats });
}
fs.write('audit/audit.json', JSON.stringify(out, null, 2));
return { objects: out.objects.length, materials: out.materials.length, images: out.images.length, focus: out.objects.filter(o=> ['Body_TRELLIS2_Costume','Collar_stand_V32_neckfix','Skin'].includes(o.name)), image_names: out.images.map(i=>i.name), material_names: out.materials.map(m=>m.name) };
