const col=D.objects.get('Collar_stand_V32_neckfix');
for(const o of C.scene.objects){ if(o.type==='MESH') o.hide_render = (o!==col); }
function emat(name,r,g,b){ const m=D.materials.new(name); m.use_nodes=true; const nt=m.node_tree; nt.nodes.clear(); const e=nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=[r,g,b,1]; e.inputs[1].default_value=1; const o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0]); return m; }
col.data.materials.clear(); col.data.materials.append(emat('collar_trellis_diag',1,0,0)); col.data.materials.append(emat('collar_lining_diag',0,1,0));
for(const p of col.data.polygons) p.material_index = p.material_index; // keep
return {mats: col.data.materials.map(m=>m.name)};