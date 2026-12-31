import fs from 'node:fs';
const base='F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_1/audit/';
const faces=[]; for(let i=0;i<7;i++) faces.push(...JSON.parse(fs.readFileSync(base+'body_faces_'+String(i).padStart(2,'0')+'.json','utf8')));
function uvArea(f){ let a=0; const u=f.u; for(let i=1;i<u.length-1;i++){ a += Math.abs((u[i][0]-u[0][0])*(u[i+1][1]-u[0][1])-(u[i+1][0]-u[0][0])*(u[i][1]-u[0][1]))/2; } return a; }
function stats(pred,label){ let n=0,area=0,u0=1,u1=0,v0=1,v1=0,sumu=0,sumv=0; let z0=9,z1=-9,x0=9,x1=-9,y0=9,y1=-9; const bins=new Map();
  for(const f of faces){ const c=f.c; if(!pred(c)) continue; n++; area+=uvArea(f); for(const q of f.u){u0=Math.min(u0,q[0]);u1=Math.max(u1,q[0]);v0=Math.min(v0,q[1]);v1=Math.max(v1,q[1]);sumu+=q[0];sumv+=q[1];} z0=Math.min(z0,c[2]);z1=Math.max(z1,c[2]);x0=Math.min(x0,c[0]);x1=Math.max(x1,c[0]);y0=Math.min(y0,c[1]);y1=Math.max(y1,c[1]); const key=Math.floor(f.u.reduce((s,q)=>s+q[0],0)/f.u.length*16)+','+Math.floor(f.u.reduce((s,q)=>s+q[1],0)/f.u.length*16); bins.set(key,(bins.get(key)||0)+1); }
  const top=[...bins.entries()].sort((a,b)=>b[1]-a[1]).slice(0,12).map(([k,v])=>k+':'+v).join(' ');
  console.log(label,JSON.stringify({n,area:+area.toFixed(4),uv:[u0,v0,u1,v1].map(v=>+v.toFixed(3)),meanUV:[+(sumu/(n*4)).toFixed(3),+(sumv/(n*4)).toFixed(3)],bbox:[x0,y0,z0,x1,y1,z1].map(v=>+v.toFixed(2)),top}));
}
stats(c=>c[0]<-0.14 && c[2]>1.05 && c[2]<1.35,'left broad');
stats(c=>c[0]>0.14 && c[2]>1.05 && c[2]<1.35,'right broad');
stats(c=>c[0]<-0.20 && c[2]>1.08 && c[2]<1.32,'left tight');
stats(c=>c[0]>0.20 && c[2]>1.08 && c[2]<1.32,'right tight');
stats(c=>Math.abs(c[0])<=0.14 && c[2]>1.05 && c[2]<1.35,'center torso');
for(let z=0.95; z<1.36; z+=0.05){ stats(c=>c[0]<-0.16 && c[2]>=z && c[2]<z+0.05,'L z '+z.toFixed(2)); }
