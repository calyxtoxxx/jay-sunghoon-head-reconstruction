const ob=D.objects.get('Body_TRELLIS2_Costume'); const me=ob.data;
function emat(name,r,g,b){ const m=D.materials.new(name); m.use_nodes=true; const nt=m.node_tree; nt.nodes.clear(); const e=nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=[r,g,b,1]; e.inputs[1].default_value=1; const o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0]); return m; }
const gray=emat('diag_gray',0.2,0.2,0.2), red=emat('diag_red',1,0,0), blue=emat('diag_blue',0,0,1), green=emat('diag_green',0,1,0);
me.materials.clear(); me.materials.append(gray); me.materials.append(red); me.materials.append(blue); me.materials.append(green);
let nl=0,nr=0,no=0;
for(const p of me.polygons){ let cx=0,cz=0,cy=0; for(const vi of p.vertices){ const q=ob.matrix_world.matmul(me.vertices[vi].co); cx+=q.x; cy+=q.y; cz+=q.z; } const n=p.loop_total; cx/=n;cy/=n;cz/=n;
  if(cz>1.05&&cz<1.36&&cx<-0.14){ p.material_index=1; nl++; }
  else if(cz>1.05&&cz<1.36&&cx>0.14){ p.material_index=2; nr++; }
  else if(cz>1.05&&cz<1.36){ p.material_index=3; no++; }
}
return {nl,nr,no};