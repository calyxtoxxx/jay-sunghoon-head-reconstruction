import fs from 'node:fs';
import { decodePNG, encodePNG, hsv, hueDist } from './pnglib.mjs';
const base='F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_1/';
const faces=[]; for(let i=0;i<7;i++) faces.push(...JSON.parse(fs.readFileSync(base+'audit/body_faces_'+String(i).padStart(2,'0')+'.json','utf8')));
const W=2048,H=2048;
const masks={left:new Uint8Array(W*H), right:new Uint8Array(W*H), torso:new Uint8Array(W*H)};
const counts={left:0,right:0,torso:0}; const faceCounts={left:0,right:0,torso:0};
function raster(tri, mask){ // tri [[u,v]x3] in 0..1, pixel y = (1-v)*H? Blender UV origin bottom-left; image row 0 top -> y=(1-v)*H
  const pts=tri.map(q=>[q[0]*W, (1-q[1])*H]);
  const minx=Math.max(0,Math.floor(Math.min(pts[0][0],pts[1][0],pts[2][0]))), maxx=Math.min(W-1,Math.ceil(Math.max(pts[0][0],pts[1][0],pts[2][0])));
  const miny=Math.max(0,Math.floor(Math.min(pts[0][1],pts[1][1],pts[2][1]))), maxy=Math.min(H-1,Math.ceil(Math.max(pts[0][1],pts[1][1],pts[2][1])));
  const [a,b,c]=pts; const d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]); if(Math.abs(d)<1e-9) return;
  for(let y=miny;y<=maxy;y++) for(let x=minx;x<=maxx;x++){ const px=x+0.5, py=y+0.5;
    const w0=((b[1]-c[1])*(px-c[0])+(c[0]-b[0])*(py-c[1]))/d; const w1=((c[1]-a[1])*(px-c[0])+(a[0]-c[0])*(py-c[1]))/d; const w2=1-w0-w1;
    if(w0>=-1e-6&&w1>=-1e-6&&w2>=-1e-6) mask[y*W+x]=1;
  }
}
for(const f of faces){ const c=f.c; let cls=null; if(c[2]>1.05&&c[2]<1.36&&c[0]<-0.14) cls='left'; else if(c[2]>1.05&&c[2]<1.36&&c[0]>0.14) cls='right'; else if(c[2]>1.05&&c[2]<1.36) cls='torso'; if(!cls) continue; faceCounts[cls]++; const u=f.u; for(let i=1;i<u.length-1;i++) raster([u[0],u[i],u[i+1]], masks[cls]); }
for(const k of ['left','right','torso']){ let n=0; for(const v of masks[k]) n+=v; counts[k]=n; }
// write mask PNGs (white=region)
for(const k of ['left','right']){ const rgb=Buffer.alloc(W*H*3); for(let i=0;i<W*H;i++){ const v=masks[k][i]?255:0; rgb[i*3]=v; rgb[i*3+1]=v; rgb[i*3+2]=v; } encodePNG(base+'masks/sleeve_'+k+'_uv_mask.png', W,H,rgb,3); }
// combined overlay: red=left, blue=right, green=torso
{ const rgb=Buffer.alloc(W*H*3); for(let i=0;i<W*H;i++){ if(masks.left[i]){rgb[i*3]=255;} if(masks.right[i]){rgb[i*3+2]=255;} if(masks.torso[i]){rgb[i*3+1]=255;} } encodePNG(base+'masks/sleeve_uv_mask_overlay.png', W,H,rgb,3); }
// stats on V46 atlas inside masks
const img=decodePNG('F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46/textures/Sunghoon_BaseColor_Graded_V46.png');
const W2=img.width,H2=img.height,C=img.channels;
const stats={};
for(const k of ['left','right','torso']){ const hist=new Array(36).fill(0); let n=0,sr=0,sg=0,sb=0; let brightRed=0, deep=0; const samples=[];
  for(let y=0;y<H2;y++) for(let x=0;x<W2;x++){ if(!masks[k][y*W+x]) continue; const i=(y*W2+x)*C; const r=img.data[i],g=img.data[i+1],b=img.data[i+2]; const [h,s,v]=hsv(r,g,b); n++; sr+=r;sg+=g;sb+=b; if(s>0.3&&v>0.12) hist[Math.floor(h/10)%36]++; if(v>0.55&&s>0.55&&hueDist(h,0)<25) brightRed++; if(v<0.25) deep++; if(samples.length<15 && v>0.5) samples.push([x,y,r,g,b,Math.round(h),+s.toFixed(2),+v.toFixed(2)]); }
  stats[k]={pixels:n,mean:[Math.round(sr/n),Math.round(sg/n),Math.round(sb/n)],brightRed,deepPct:+(deep/n*100).toFixed(1),hue:hist.map((c,i)=>c?((i*10)+':'+c):'').filter(Boolean).join(' '),samples};
}
fs.writeFileSync(base+'audit/sleeve_mask_stats.json', JSON.stringify({faceCounts,counts,stats},null,2));
console.log(JSON.stringify({faceCounts,counts,stats},null,2));
