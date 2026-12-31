import { decodePNG, hsv, hueDist } from './pnglib.mjs';
const p=process.argv[2]; const cols=+(process.argv[3]||64), rows=+(process.argv[4]||64);
const img=decodePNG(p); const W=img.width,H=img.height,C=img.channels;
function classify(r,g,b){ const [h,s,v]=hsv(r,g,b);
  if (s<0.12){ if(v<0.08) return '#'; if(v<0.25) return 'd'; if(v<0.55) return 'g'; return 'W'; }
  if (hueDist(h,45)<22 && v>0.35 && s>0.25) return 'G';
  if (hueDist(h,35)<25 && v>0.55 && s>0.25) return 'g';
  if (hueDist(h,0)<18 && v>0.55 && s>0.55) return 'R';
  if (hueDist(h,0)<35 && v>0.55 && s>0.35) return 'r';
  if (hueDist(h,325)<35 && s>0.3) return v>0.35?'P':'p';
  if (hueDist(h,355)<35 && s>0.15 && v>0.5) return 'K';
  if (hueDist(h,15)<30 && s>0.2 && v>0.45) return 'S';
  if (hueDist(h,200)<40) return 'B';
  if (hueDist(h,280)<30) return 'V';
  return '?';
}
for(let gy=0;gy<rows;gy++){ let line=''; for(let gx=0;gx<cols;gx++){ const counts={}; let n=0; for(let y=Math.floor(gy*H/rows); y<Math.floor((gy+1)*H/rows); y+=2) for(let x=Math.floor(gx*W/cols); x<Math.floor((gx+1)*W/cols); x+=2){ const i=(y*W+x)*C; const c=classify(img.data[i],img.data[i+1],img.data[i+2]); counts[c]=(counts[c]||0)+1; n++; } let best='.',bc=0; for(const [k,v] of Object.entries(counts)){ if(v>bc){bc=v;best=k;} } line+=best; } console.log(line); }
