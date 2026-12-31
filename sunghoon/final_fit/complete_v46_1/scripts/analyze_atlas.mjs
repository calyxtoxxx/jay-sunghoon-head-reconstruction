import { decodePNG, hsv, hueDist } from './pnglib.mjs';
const src = process.argv[2] || 'F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46/textures/Sunghoon_BaseColor_Graded_V46.png';
const img = decodePNG(src);
const W = img.width, H = img.height, C = img.channels;
const cls = new Uint8Array(W*H); // 0 other,1 red,2 gold,3 purple/magenta,4 pink
const counts = [0,0,0,0,0];
const redPts = [];
for (let y=0;y<H;y++) for(let x=0;x<W;x++){
  const i=(y*W+x)*C; const r=img.data[i],g=img.data[i+1],b=img.data[i+2]; const [h,s,v]=hsv(r,g,b);
  let c=0;
  if (v>0.18 && s>0.42 && (hueDist(h,0)<32 || hueDist(h,0)>0)) { if (hueDist(h,0)<32) c=1; }
  if (hueDist(h,0)<32 && v>0.18 && s>0.42) c=1;
  else if (hueDist(h,45)<18 && v>0.45 && s>0.35) c=2;
  else if ((hueDist(h,315)<38) && v>0.16 && s>0.35) c=3;
  else if (hueDist(h,350)<25 && v>0.45 && s>0.18 && s<=0.42) c=4;
  cls[y*W+x]=c; counts[c]++;
  if (c===1) redPts.push([x,y,r,g,b,h,s,v]);
}
console.log('size',W,H,'channels',C);
console.log('counts other/red/gold/purple/pink', counts);
// connected components of red pixels
const seen = new Uint8Array(W*H); const comps=[]; const stack=new Int32Array(W*H);
for(let idx=0; idx<W*H; idx++){ if(cls[idx]!==1||seen[idx]) continue; let sp=0; stack[sp++]=idx; seen[idx]=1; let n=0,x0=W,x1=0,y0=H,y1=0,sr=0,sg=0,sb=0;
  while(sp>0){ const q=stack[--sp]; const y=(q/W)|0, x=q-y*W; n++; if(x<x0)x0=x; if(x>x1)x1=x; if(y<y0)y0=y; if(y>y1)y1=y; const j=q*C; sr+=img.data[j]; sg+=img.data[j+1]; sb+=img.data[j+2];
    for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx, ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx; if(cls[ni]===1&&!seen[ni]){seen[ni]=1; stack[sp++]=ni;} }
  }
  comps.push({n,bbox:[x0,y0,x1,y1],mean:[Math.round(sr/n),Math.round(sg/n),Math.round(sb/n)]});
}
comps.sort((a,b)=>b.n-a.n);
console.log('red components', comps.length, 'top', JSON.stringify(comps.slice(0,25)));
// 64x64 occupancy map
const G=64; const rows=[];
for(let gy=0; gy<G; gy++){ let row=''; for(let gx=0; gx<G; gx++){ let cc=[0,0,0,0,0]; for(let y=Math.floor(gy*H/G); y<Math.floor((gy+1)*H/G); y+=2) for(let x=Math.floor(gx*W/G); x<Math.floor((gx+1)*W/G); x+=2) cc[cls[y*W+x]]++; const m=Math.max(...cc); if(m===0){row+='.';continue;} const k=cc.indexOf(m); row += k===1?'R':k===2?'G':k===3?'P':k===4?'p':'.'; } rows.push(row); }
console.log(rows.join('\n'));
