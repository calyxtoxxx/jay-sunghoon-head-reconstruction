import fs from 'node:fs';
import { decodePNG, encodePNG, hsv, hueDist } from './pnglib.mjs';
const base='F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_1/';
const raw=decodePNG(base+'textures/Sunghoon_Sleeve_BaseColor_raw.png');
const covImg=decodePNG(base+'masks/sleeve_texture_coverage.png');
const W=raw.width,H=raw.height,C=raw.channels;
const data=Buffer.from(raw.data); const cov=new Uint8Array(W*H); for(let i=0;i<W*H;i++) cov[i]=covImg.data[i*covImg.channels]>128?1:0;
const anomaly=new Uint8Array(W*H); let anom=0, gold=0, pink=0;
for(let i=0;i<W*H;i++){ if(!cov[i]) continue; const r=data[i*C],g=data[i*C+1],b=data[i*C+2]; const [h,s,v]=hsv(r,g,b);
  if(h>=34&&h<55&&s>0.25&&v>0.3) gold++;
  if((h>=315||h<5)&&s>0.12&&v>0.25) pink++;
  // warm red/orange streak: hue 5..34, saturated, not dark shadow, not gold
  if(h>=5&&h<34&&s>0.30&&v>0.18){ anomaly[i]=1; anom++; }
}
// nearest-good BFS inside covered mask
const nearest=new Int32Array(W*H).fill(-1); const dist=new Int32Array(W*H).fill(-1); const q=new Int32Array(W*H); let qh=0,qt=0;
for(let i=0;i<W*H;i++){ if(cov[i]&&!anomaly[i]){ nearest[i]=i; dist[i]=0; q[qt++]=i; } }
while(qh<qt){ const i=q[qh++]; const y=(i/W)|0,x=i-y*W; for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx; if(!cov[ni]||dist[ni]!==-1) continue; dist[ni]=dist[i]+1; nearest[ni]=nearest[i]; q[qt++]=ni; } }
// second BFS through all pixels (incl. small uncovered gaps) to fill isolated warm islands
const nearest2=new Int32Array(W*H).fill(-1); const dist2=new Int32Array(W*H).fill(-1); const q2=new Int32Array(W*H); let q2h=0,q2t=0;
for(let i=0;i<W*H;i++){ if(cov[i]&&!anomaly[i]){ nearest2[i]=i; dist2[i]=0; q2[q2t++]=i; } }
while(q2h<q2t){ const i=q2[q2h++]; const y=(i/W)|0,x=i-y*W; for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx; if(dist2[ni]!==-1) continue; dist2[ni]=dist2[i]+1; nearest2[ni]=nearest2[i]; q2[q2t++]=ni; } }
let filled=0; const repaired=Buffer.from(data);
for(let i=0;i<W*H;i++){ if(!anomaly[i]) continue; let src=nearest[i]; if(src<0) src=nearest2[i]; if(src<0) continue; const j=i*C,k=src*C; repaired[j]=data[k]; repaired[j+1]=data[k+1]; repaired[j+2]=data[k+2]; filled++; }
// light smoothing pass over filled anomaly pixels only (average self 60% + covered neighbors 40%)
const finalBuf=Buffer.from(repaired);
for(let i=0;i<W*H;i++){ if(!anomaly[i]) continue; const y=(i/W)|0,x=i-y*W; let sr=0,sg=0,sb=0,n=0; for(let dy=-1;dy<=1;dy++) for(let dx=-1;dx<=1;dx++){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx; if(!cov[ni]||anomaly[ni]) continue; const k=ni*C; sr+=repaired[k];sg+=repaired[k+1];sb+=repaired[k+2];n++; } if(n){ const j=i*C; finalBuf[j]=Math.round(0.65*repaired[j]+0.35*sr/n); finalBuf[j+1]=Math.round(0.65*repaired[j+1]+0.35*sg/n); finalBuf[j+2]=Math.round(0.65*repaired[j+2]+0.35*sb/n); } }
encodePNG(base+'textures/Sunghoon_Sleeve_BaseColor_V46_1.png',W,H,finalBuf,C);
// anomaly mask and overlay
const maskPNG=Buffer.alloc(W*H*3); const ovPNG=Buffer.alloc(W*H*3);
for(let i=0;i<W*H;i++){ const v=anomaly[i]?255:0; maskPNG[i*3]=v;maskPNG[i*3+1]=v;maskPNG[i*3+2]=v; const j=i*3,k=i*C; if(anomaly[i]){ ovPNG[j]=255;ovPNG[j+1]=0;ovPNG[j+2]=0; } else if(cov[i]){ ovPNG[j]=data[k];ovPNG[j+1]=data[k+1];ovPNG[j+2]=data[k+2]; } else { ovPNG[j]=15;ovPNG[j+1]=15;ovPNG[j+2]=20; } }
encodePNG(base+'masks/sleeve_anomaly_mask.png',W,H,maskPNG,3);
encodePNG(base+'masks/sleeve_anomaly_overlay.png',W,H,ovPNG,3);
// stats after
let warmAfter=0; for(let i=0;i<W*H;i++){ if(!cov[i]) continue; const r=finalBuf[i*C],g=finalBuf[i*C+1],b=finalBuf[i*C+2]; const [h,s,v]=hsv(r,g,b); if(h>=5&&h<34&&s>0.30&&v>0.18) warmAfter++; }
const report={covered:cov.reduce((a,b)=>a+b,0), anomaly_pixels:anom, filled_pixels:filled, warm_after:warmAfter, gold_pixels_preserved:gold, pink_pixels_before:pink, rule:'covered sleeve texels with hue 5..34 deg, saturation>0.30, value>0.18 -> nearest clean fabric within same covered patch + local blend; gold hue 34..55 untouched'};
fs.writeFileSync(base+'audit/sleeve_repair_report.json', JSON.stringify(report,null,2));
console.log(JSON.stringify(report));
