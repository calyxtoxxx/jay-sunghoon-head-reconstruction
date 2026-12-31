import { Vector } from 'mathutils';
const ob = D.objects.get('Body_TRELLIS2_Costume'); const me = ob.data;
const nv = me.vertices.length;
const parent = new Int32Array(nv); for(let i=0;i<nv;i++) parent[i]=i;
function find(a){ while(parent[a]!==a){ parent[a]=parent[parent[a]]; a=parent[a]; } return a; }
function union(a,b){ a=find(a); b=find(b); if(a!==b) parent[b]=a; }
for(const e of me.edges) union(e.vertices[0], e.vertices[1]);
const comps = new Map();
for(let i=0;i<nv;i++){ const r=find(i); if(!comps.has(r)) comps.set(r,{verts:[], polys:0, u0:1, u1:0, v0:1, v1:0, x0:1e9,x1:-1e9,y0:1e9,y1:-1e9,z0:1e9,z1:-1e9, sumUV:[0,0], nUV:0}); const c=comps.get(r); c.verts.push(i); const p=ob.matrix_world.matmul(me.vertices[i].co); c.x0=Math.min(c.x0,p.x);c.x1=Math.max(c.x1,p.x);c.y0=Math.min(c.y0,p.y);c.y1=Math.max(c.y1,p.y);c.z0=Math.min(c.z0,p.z);c.z1=Math.max(c.z1,p.z); }
const uv = me.uv_layers.active.data;
for(const poly of me.polygons){ const c=comps.get(find(poly.vertices[0])); c.polys++; for(let li=poly.loop_start; li<poly.loop_start+poly.loop_total; li++){ const u=uv[li].uv; c.u0=Math.min(c.u0,u.x);c.u1=Math.max(c.u1,u.x);c.v0=Math.min(c.v0,u.y);c.v1=Math.max(c.v1,u.y); c.sumUV[0]+=u.x; c.sumUV[1]+=u.y; c.nUV++; } }
const arr=[...comps.values()].map(c=>({verts:c.verts.length, polys:c.polys, bbox:[c.x0,c.y0,c.z0,c.x1,c.y1,c.z1].map(v=>+v.toFixed(3)), uv:[c.u0,c.v0,c.u1,c.v1].map(v=>+v.toFixed(3)), meanUV:[c.sumUV[0]/c.nUV,c.sumUV[1]/c.nUV].map(v=>+v.toFixed(3))}));
arr.sort((a,b)=>b.verts-a.verts);
return {ncomp:arr.length, comps:arr.slice(0,80)};