import { Vector } from 'mathutils';
const ob=D.objects.get('Body_TRELLIS2_Costume'); const me=ob.data;
const W=72,H=60; const grid=Array.from({length:H},()=>new Array(W).fill(0));
const xmin=-0.45,xmax=0.45,zmin=0,zmax=1.45;
for(const v of me.vertices){ const p=ob.matrix_world.matmul(v.co); const gx=Math.floor((p.x-xmin)/(xmax-xmin)*W), gy=Math.floor((zmax-p.z)/(zmax-zmin)*H); if(gx>=0&&gx<W&&gy>=0&&gy<H) grid[gy][gx]++; }
const rows=grid.map(r=>r.map(n=>n===0?' ':n<3?'.':n<10?':':n<30?'o':'#').join(''));
// side view y-z
const grid2=Array.from({length:H},()=>new Array(W).fill(0)); const ymin=-0.4,ymax=0.3;
for(const v of me.vertices){ const p=ob.matrix_world.matmul(v.co); const gy=Math.floor((zmax-p.z)/(zmax-zmin)*H), gx=Math.floor((p.y-ymin)/(ymax-ymin)*W); if(gx>=0&&gx<W&&gy>=0&&gy<H) grid2[gy][gx]++; }
const rows2=grid2.map(r=>r.map(n=>n===0?' ':n<3?'.':n<10?':':n<30?'o':'#').join(''));
// z-band x/y extents
const bands=[]; for(let k=0;k<15;k++){ const z0=k*0.1,z1=(k+1)*0.1; let n=0,x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,left=0,right=0; for(const v of me.vertices){ const p=ob.matrix_world.matmul(v.co); if(p.z>=z0&&p.z<z1){n++;x0=Math.min(x0,p.x);x1=Math.max(x1,p.x);y0=Math.min(y0,p.y);y1=Math.max(y1,p.y); if(p.x<0)left++; else right++;} } bands.push({z:[+z0.toFixed(1),+z1.toFixed(1)],n,x:[+x0.toFixed(3),+x1.toFixed(3)],y:[+y0.toFixed(3),+y1.toFixed(3)],left,right}); }
return {front:rows, side:rows2, bands};