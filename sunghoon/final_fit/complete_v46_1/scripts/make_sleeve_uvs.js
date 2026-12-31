import { Vector } from 'mathutils';
const ob=D.objects.get('Body_TRELLIS2_Costume'); const me=ob.data;
// ensure new UV layer
let uv=me.uv_layers.get('SleeveUV'); if(!uv) uv=me.uv_layers.new('SleeveUV');
me.uv_layers.active=uv;
const src=me.uv_layers.get('UVMap').data;
function pred(c){ return (c[2]>1.05&&c[2]<1.36&&c[0]<-0.14)||(c[2]>1.05&&c[2]<1.36&&c[0]>0.14); }
bpy.ops.object.select_all({action:'DESELECT'}); ob.select_set(true); C.view_layer.objects.active=ob;
bpy.ops.object.mode_set({mode:'EDIT'}); bpy.ops.mesh.select_mode({type:'FACE'}); bpy.ops.mesh.select_all({action:'DESELECT'});
for(const p of me.polygons){ let cx=0,cy=0,cz=0; for(const vi of p.vertices){ const q=ob.matrix_world.matmul(me.vertices[vi].co); cx+=q.x; cy+=q.y; cz+=q.z; } const n=p.loop_total; p.select = pred([cx/n,cy/n,cz/n]); }
bpy.ops.uv.smart_project({angle_limit:1.15, island_margin:0.02, correct_aspect:true, scale_to_bounds:true});
bpy.ops.object.mode_set({mode:'OBJECT'});
// dump per sleeve face: centroid, old uv, new uv
const dst=uv.data; const faces=[]; let n=0;
for(const poly of me.polygons){ let cx=0,cy=0,cz=0; for(const vi of poly.vertices){ const q=ob.matrix_world.matmul(me.vertices[vi].co); cx+=q.x;cy+=q.y;cz+=q.z; } const cn=poly.loop_total; cx/=cn;cy/=cn;cz/=cn; if(!pred([cx,cy,cz])) continue; n++;
  const old=[],neu=[]; for(let li=poly.loop_start; li<poly.loop_start+poly.loop_total; li++){ old.push([+src[li].uv.x.toFixed(6),+src[li].uv.y.toFixed(6)]); neu.push([+dst[li].uv.x.toFixed(6),+dst[li].uv.y.toFixed(6)]); }
  faces.push({c:[+cx.toFixed(4),+cy.toFixed(4),+cz.toFixed(4)],u:old,v:neu,mi:poly.material_index});
}
const CH=20000; const files=[]; for(let i=0;i<faces.length;i+=CH){ const f='audit/sleeve_uv_faces_'+String(i/CH).padStart(2,'0')+'.json'; fs.write(f, JSON.stringify(faces.slice(i,i+CH))); files.push(f); }
return {selected:n, files, uvBounds:[Math.min(...faces.map(f=>Math.min(...f.v.map(q=>q[0])))), Math.min(...faces.map(f=>Math.min(...f.v.map(q=>q[1])))), Math.max(...faces.map(f=>Math.max(...f.v.map(q=>q[0])))), Math.max(...faces.map(f=>Math.max(...f.v.map(q=>q[1]))))].map(v=>+v.toFixed(3))};