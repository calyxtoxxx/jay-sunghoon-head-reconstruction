import { Vector } from 'mathutils';
const ob=D.objects.get('Body_TRELLIS2_Costume'); const me=ob.data; const uv=me.uv_layers.active.data;
const faces=[];
for(const poly of me.polygons){
  const pts=[]; const uvs=[]; let cx=0,cy=0,cz=0;
  for(let li=poly.loop_start; li<poly.loop_start+poly.loop_total; li++){ const vi=me.loops[li].vertex_index; const p=ob.matrix_world.matmul(me.vertices[vi].co); pts.push([+p.x.toFixed(5),+p.y.toFixed(5),+p.z.toFixed(5)]); const u=uv[li].uv; uvs.push([+u.x.toFixed(6),+u.y.toFixed(6)]); cx+=p.x;cy+=p.y;cz+=p.z; }
  const n=pts.length; faces.push({c:[+(cx/n).toFixed(4),+(cy/n).toFixed(4),+(cz/n).toFixed(4)],p:pts,u:uvs,mi:poly.material_index});
}
const CH=20000; const files=[];
for(let i=0;i<faces.length;i+=CH){ const f='audit/body_faces_'+String(i/CH).padStart(2,'0')+'.json'; fs.write(f, JSON.stringify(faces.slice(i,i+CH))); files.push(f); }
return {n:faces.length, files};