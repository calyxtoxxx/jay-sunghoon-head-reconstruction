const out={};
for(const name of ['MAT_Sunghoon_TRELLIS2_PBR','Skin','Collar cream lining V32']){
  const m=D.materials.get(name); if(!m){out[name]=null;continue;}
  const nt=m.node_tree; const nodes=nt.nodes.map(n=>({name:n.name, type:n.bl_idname, label:n.label, image:n.bl_idname==='ShaderNodeTexImage'&&n.image?n.image.name:undefined, uv:n.bl_idname==='ShaderNodeUVMap'?n.uv_map:undefined, inputs:n.inputs?Object.fromEntries(n.inputs.map(i=>[i.name, i.default_value&&i.default_value.length?Array.from(i.default_value):i.default_value])):undefined}));
  const links=nt.links.map(l=>({from:l.from_node.name+'.'+l.from_socket.name, to:l.to_node.name+'.'+l.to_socket.name}));
  out[name]={nodes,links};
}
return out;