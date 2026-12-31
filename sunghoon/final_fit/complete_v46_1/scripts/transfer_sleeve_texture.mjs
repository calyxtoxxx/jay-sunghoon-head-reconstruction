import fs from 'node:fs';
import { decodePNG, encodePNG } from './pnglib.mjs';
const base='F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_1/';
const src=decodePNG(base+'textures/source/Sunghoon_BaseColor_Graded_packed.png');
const orm=decodePNG(base+'textures/source/Image_1_packed.png');
const W=2048,H=2048;
const baseRGB=Buffer.alloc(W*H*3,0), ormRGB=Buffer.alloc(W*H*3,0), cov=new Uint8Array(W*H);
function sampleBilinear(img,u,v){ const x=Math.min(img.width-1.001,Math.max(0,u*img.width-0.5)); const y=Math.min(img.height-1.001,Math.max(0,(1-v)*img.height-0.5)); const x0=Math.floor(x),y0=Math.floor(y); const dx=x-x0,dy=y-y0; const ch=img.channels; const vals=[0,0,0]; for(let c=0;c<3;c++){ const a=img.data[(y0*img.width+x0)*ch+c], b=img.data[(y0*img.width+x0+1)*ch+c], cc=img.data[((y0+1)*img.width+x0)*ch+c], d=img.data[((y0+1)*img.width+x0+1)*ch+c]; vals[c]=a*(1-dx)*(1-dy)+b*dx*(1-dy)+cc*(1-dx)*dy+d*dx*dy; } return vals; }
function rasterFace(face){
  const u=face.u, v=face.v; // source UV, dest UV
  for(let i=1;i<u.length-1;i++){
    const A=v[0],B=v[i],Cc=v[i+1];
    const sa=u[0],sb=u[i],sc=u[i+1];
    const px=A.concat(B,Cc).map(q=>q);
    const minx=Math.max(0,Math.floor(Math.min(A[0],B[0],Cc[0])*W)), maxx=Math.min(W-1,Math.ceil(Math.max(A[0],B[0],Cc[0])*W));
    const miny=Math.max(0,Math.floor(Math.min(1-A[1],1-B[1],1-Cc[1])*H)), maxy=Math.min(H-1,Math.ceil(Math.max(1-A[1],1-B[1],1-Cc[1])*H));
    const d=(B[1]-Cc[1])*(A[0]-Cc[0])+(Cc[0]-B[0])*(A[1]-Cc[1]); if(Math.abs(d)<1e-12) continue;
    for(let y=miny;y<=maxy;y++) for(let x=minx;x<=maxx;x++){
      const pxp=(x+0.5)/W, pyp=1-(y+0.5)/H;
      const w0=((B[1]-Cc[1])*(pxp-Cc[0])+(Cc[0]-B[0])*(pyp-Cc[1]))/d;
      const w1=((Cc[1]-A[1])*(pxp-Cc[0])+(A[0]-Cc[0])*(pyp-Cc[1]))/d;
      const w2=1-w0-w1; if(w0<0||w1<0||w2<0) continue;
      const su=sa[0]*w0+sb[0]*w1+sc[0]*w2, sv=sa[1]*w0+sb[1]*w1+sc[1]*w2;
      const col=sampleBilinear(src,su,sv); const o=sampleBilinear(orm,su,sv); const idx=(y*W+x)*3;
      baseRGB[idx]=Math.round(col[0]); baseRGB[idx+1]=Math.round(col[1]); baseRGB[idx+2]=Math.round(col[2]);
      ormRGB[idx]=Math.round(o[0]); ormRGB[idx+1]=Math.round(o[1]); ormRGB[idx+2]=Math.round(o[2]);
      cov[y*W+x]=1;
    }
  }
}
const faces=[]; for(let i=0;i<3;i++) faces.push(...JSON.parse(fs.readFileSync(base+'audit/sleeve_uv_faces_'+String(i).padStart(2,'0')+'.json','utf8')));
for(const f of faces) rasterFace(f);
// dilate uncovered border pixels 3 passes using average of covered neighbors
for(let pass=0; pass<3; pass++){
  const add=[];
  for(let y=0;y<H;y++) for(let x=0;x<W;x++){ const i=y*W+x; if(cov[i]) continue; let sr=0,sg=0,sb=0,or0=0,og=0,ob=0,n=0; for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; if(!cov[ny*W+nx]) continue; const j=(ny*W+nx)*3; sr+=baseRGB[j];sg+=baseRGB[j+1];sb+=baseRGB[j+2];or0+=ormRGB[j];og+=ormRGB[j+1];ob+=ormRGB[j+2];n++; } if(n) add.push([i,Math.round(sr/n),Math.round(sg/n),Math.round(sb/n),Math.round(or0/n),Math.round(og/n),Math.round(ob/n)]); }
  for(const [i,r,g,b,a,b2,c] of add){ const j=i*3; baseRGB[j]=r;baseRGB[j+1]=g;baseRGB[j+2]=b;ormRGB[j]=a;ormRGB[j+1]=b2;ormRGB[j+2]=c;cov[i]=1; }
}
encodePNG(base+'textures/Sunghoon_Sleeve_BaseColor_raw.png',W,H,baseRGB,3);
encodePNG(base+'textures/Sunghoon_Sleeve_ORM_raw.png',W,H,ormRGB,3);
const covPNG=Buffer.alloc(W*H*3); for(let i=0;i<W*H;i++){ const v=cov[i]?255:0; covPNG[i*3]=v;covPNG[i*3+1]=v;covPNG[i*3+2]=v; }
encodePNG(base+'masks/sleeve_texture_coverage.png',W,H,covPNG,3);
console.log('faces',faces.length,'covered',cov.reduce((a,b)=>a+b,0));
