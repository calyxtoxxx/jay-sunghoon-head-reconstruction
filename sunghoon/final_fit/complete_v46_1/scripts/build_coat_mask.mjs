import fs from 'node:fs';
import { decodePNG, encodePNG, hsv, hueDist } from './pnglib.mjs';
const base='F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_1/';
const faces=[]; for(let i=0;i<7;i++) faces.push(...JSON.parse(fs.readFileSync(base+'audit/body_faces_'+String(i).padStart(2,'0')+'.json','utf8')));
const W=2048,H=2048; const mask=new Uint8Array(W*H); const sleeve=new Uint8Array(W*H);
function raster(tri, arr){ const pts=tri.map(q=>[q[0]*W,(1-q[1])*H]); const minx=Math.max(0,Math.floor(Math.min(pts[0][0],pts[1][0],pts[2][0]))), maxx=Math.min(W-1,Math.ceil(Math.max(pts[0][0],pts[1][0],pts[2][0]))); const miny=Math.max(0,Math.floor(Math.min(pts[0][1],pts[1][1],pts[2][1]))), maxy=Math.min(H-1,Math.ceil(Math.max(pts[0][1],pts[1][1],pts[2][1]))); const [a,b,c]=pts; const d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]); if(Math.abs(d)<1e-9) return; for(let y=miny;y<=maxy;y++) for(let x=minx;x<=maxx;x++){ const px=x+0.5,py=y+0.5; const w0=((b[1]-c[1])*(px-c[0])+(c[0]-b[0])*(py-c[1]))/d; const w1=((c[1]-a[1])*(px-c[0])+(a[0]-c[0])*(py-c[1]))/d; const w2=1-w0-w1; if(w0>=-1e-6&&w1>=-1e-6&&w2>=-1e-6) arr[y*W+x]=1; } }
for(const f of faces){ const c=f.c; const isSleeve=(c[2]>1.05&&c[2]<1.36&&(c[0]<-0.14||c[0]>0.14)); for(let i=1;i<f.u.length-1;i++){ raster([f.u[0],f.u[i],f.u[i+1]], isSleeve?sleeve:mask); } }
const img=decodePNG(base+'textures/source/Sunghoon_BaseColor_Graded_packed.png'); const C=img.channels;
let n=0,warm=0,gold=0,pink=0,red=0; const cells=new Map();
for(let y=0;y<H;y++) for(let x=0;x<W;x++){ if(!mask[y*W+x]) continue; n++; const i=(y*W+x)*C; const r=img.data[i],g=img.data[i+1],b=img.data[i+2]; const [h,s,v]=hsv(r,g,b); const isWarm=h>=5&&h<34&&s>0.30&&v>0.18; if(isWarm) warm++; if(h>=34&&h<55&&s>0.25&&v>0.3) gold++; if((h>=315||h<5)&&s>0.12&&v>0.25) pink++; if(h<5&&s>0.5&&v>0.5) red++; const key=Math.floor(x/128)+','+Math.floor(y/128); if(!cells.has(key)) cells.set(key,{tot:0,warm:0}); const cc=cells.get(key); cc.tot++; if(isWarm) cc.warm++; }
const rgb=Buffer.alloc(W*H*3); for(let i=0;i<W*H;i++){ const v=mask[i]?255:0; rgb[i*3]=v;rgb[i*3+1]=v;rgb[i*3+2]=v; }
encodePNG(base+'masks/coat_uv_mask.png',W,H,rgb,3);
const overlay=Buffer.alloc(W*H*3); for(let i=0;i<W*H;i++){ const j=i*3; if(mask[i]){ overlay[j]=60;overlay[j+1]=60;overlay[j+2]=60; } }
const top=[...cells.entries()].sort((a,b)=>b[1].warm-a[1].warm).slice(0,25).map(([k,v])=>({cell:k,...v}));
fs.writeFileSync(base+'audit/coat_mask_stats.json',JSON.stringify({coat_pixels:n,warm,gold,pink,red,top},null,2));
console.log(JSON.stringify({coat_pixels:n,warm,gold,pink,red,top},null,2));
