const ob=D.objects.get('Collar_stand_V32_neckfix'); const me=ob.data; const uv=me.uv_layers.active.data;
const out={name:ob.name, mats:me.materials.map(m=>m?m.name:null), groups:{}};
for(let mi=0; mi<me.materials.length; mi++){
  let polys=0; let u0=1,u1=0,v0=1,v1=0; const us=new Set(), vs=new Set(); let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,z0=1e9,z1=-1e9;
  for(const p of me.polygons){ if(p.material_index!==mi) continue; polys++; for(let li=p.loop_start; li<p.loop_start+p.loop_total; li++){ const q=uv[li].uv; u0=Math.min(u0,q.x);u1=Math.max(u1,q.x);v0=Math.min(v0,q.y);v1=Math.max(v1,q.y); us.add(+q.x.toFixed(5)); vs.add(+q.y.toFixed(5)); } const vi=me.loops[p.loop_start].vertex_index; const w=ob.matrix_world.matmul(me.vertices[vi].co); x0=Math.min(x0,w.x);x1=Math.max(x1,w.x);y0=Math.min(y0,w.y);y1=Math.max(y1,w.y);z0=Math.min(z0,w.z);z1=Math.max(z1,w.z); }
  out.groups[mi]={mat:me.materials[mi]?me.materials[mi].name:null, polys, uv:[u0,v0,u1,v1], uniqueU:us.size, uniqueV:vs.size, us:[...us].sort((a,b)=>a-b).slice(0,12), vs:[...vs].sort((a,b)=>a-b).slice(0,12), bbox:[x0,y0,z0,x1,y1,z1]};
}
return out;