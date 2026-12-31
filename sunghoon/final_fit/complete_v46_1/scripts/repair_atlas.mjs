import fs from 'node:fs';
import { decodePNG, encodePNG, hsv } from './pnglib.mjs';
const base='F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_1/';
const img=decodePNG(base+'textures/source/Sunghoon_BaseColor_Graded_packed.png');
const W=img.width,H=img.height,C=img.channels; const data=Buffer.from(img.data);
const coatMask=decodePNG(base+'masks/coat_uv_mask.png');
function px(x,y){ return (y*W+x)*C; }
// ---- collar repair: target purple gradient from nearby purple fabric, feathered edge
const x0=614,x1=671,y0=1310,y1=1367;
let sr=0,sg=0,sb=0,n=0;
for(let y=1290;y<=1390;y++) for(let x=560;x<=720;x++){ if(x>=x0&&x<=x1&&y>=y0&&y<=y1) continue; const i=px(x,y); const r=data[i],g=data[i+1],b=data[i+2]; const [h,s,v]=hsv(r,g,b); if(h>=280&&h<360&&s>0.25&&v>0.08&&g<r*0.75){ sr+=r;sg+=g;sb+=b;n++; } }
const tr=Math.round(sr/n), tg=Math.round(sg/n), tb=Math.round(sb/n);
let collarPixels=0;
for(let y=y0;y<=y1;y++) for(let x=x0;x<=x1;x++){ const edge=Math.min(x-x0,x1-x,y-y0,y1-y); const w=edge<2?(edge+1)/3:1.0; const t=(y-y0)/(y1-y0); const i=px(x,y); const tr2=Math.round(tr+6*t), tg2=Math.round(tg+2*t), tb2=Math.round(tb+5*t); data[i]=Math.round(w*tr2+(1-w)*data[i]); data[i+1]=Math.round(w*tg2+(1-w)*data[i+1]); data[i+2]=Math.round(w*tb2+(1-w)*data[i+2]); collarPixels++; }
// ---- coat warm inpainting within coat mask
const coat=new Uint8Array(W*H); for(let i=0;i<W*H;i++) coat[i]=coatMask.data[i*coatMask.channels]>128?1:0;
const anomaly=new Uint8Array(W*H); let warm=0,gold=0;
for(let i=0;i<W*H;i++){ if(!coat[i]) continue; const r=data[i*C],g=data[i*C+1],b=data[i*C+2]; const [h,s,v]=hsv(r,g,b); if(h>=34&&h<55&&s>0.25&&v>0.3) gold++; if(h>=8&&h<32&&s>0.32&&v>0.18){ anomaly[i]=1; warm++; } }
function bfsFill(){
  const nearest=new Int32Array(W*H).fill(-1), dist=new Int32Array(W*H).fill(-1), q=new Int32Array(W*H); let qh=0,qt=0;
  for(let i=0;i<W*H;i++){ if(coat[i]&&!anomaly[i]){ nearest[i]=i; dist[i]=0; q[qt++]=i; } }
  while(qh<qt){ const i=q[qh++]; const y=(i/W)|0,x=i-y*W; for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx; if(dist[ni]!==-1) continue; dist[ni]=dist[i]+1; nearest[ni]=nearest[i]; q[qt++]=ni; } }
  let filled=0; for(let i=0;i<W*H;i++){ if(!anomaly[i]) continue; const src=nearest[i]; if(src<0) continue; const j=i*C,k=src*C; data[j]=img.data[k]; data[j+1]=img.data[k+1]; data[j+2]=img.data[k+2]; filled++; }
  return filled;
}
const filled=bfsFill();
// smoothing on filled anomaly pixels only
const finalBuf=Buffer.from(data);
for(let i=0;i<W*H;i++){ if(!anomaly[i]) continue; const y=(i/W)|0,x=i-y*W; let s0=0,s1=0,s2=0,cnt=0; for(let dy=-1;dy<=1;dy++) for(let dx=-1;dx<=1;dx++){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx; if(!coat[ni]||anomaly[ni]) continue; const k=ni*C; s0+=data[k];s1+=data[k+1];s2+=data[k+2];cnt++; } if(cnt){ const j=i*C; finalBuf[j]=Math.round(0.65*data[j]+0.35*s0/cnt); finalBuf[j+1]=Math.round(0.65*data[j+1]+0.35*s1/cnt); finalBuf[j+2]=Math.round(0.65*data[j+2]+0.35*s2/cnt); } }
// residual warm check
let warmAfter=0; for(let i=0;i<W*H;i++){ if(!coat[i]) continue; const r=finalBuf[i*C],g=finalBuf[i*C+1],b=finalBuf[i*C+2]; const [h,s,v]=hsv(r,g,b); if(h>=8&&h<32&&s>0.32&&v>0.18) warmAfter++; }
encodePNG(base+'textures/Sunghoon_BaseColor_Graded_V46_1.png',W,H,finalBuf,C);
// overlays
const an=Buffer.alloc(W*H*3), coatOv=Buffer.alloc(W*H*3);
for(let i=0;i<W*H;i++){ const j=i*3; if(anomaly[i]){an[j]=255;an[j+1]=0;an[j+2]=0;} else if(coat[i]){an[j]=80;an[j+1]=80;an[j+2]=80;} }
for(let i=0;i<W*H;i++){ const j=i*3; if(coat[i]){ coatOv[j]=60;coatOv[j+1]=60;coatOv[j+2]=60; } }
encodePNG(base+'masks/coat_anomaly_mask.png',W,H,an,3);
encodePNG(base+'masks/coat_uv_mask_overlay.png',W,H,coatOv,3);
const report={collar:{rect:[x0,y0,x1,y1],pixels:collarPixels,target:[tr,tg,tb],source_sample_count:n}, coat:{mask_pixels:coat.reduce((a,b)=>a+b,0), warm_pixels_detected:warm, warm_pixels_filled:filled, warm_after:warmAfter, gold_pixels_preserved:gold, rule:'coat UV-masked hue 8..32 deg, saturation>0.32, value>0.18 -> nearest clean fabric within coat mask + local blend; gold hue 34..55 untouched'}};
fs.writeFileSync(base+'audit/atlas_repair_report.json',JSON.stringify(report,null,2));
console.log(JSON.stringify(report,null,2));
