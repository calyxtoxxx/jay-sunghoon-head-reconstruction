import { decodePNG, hsv } from './pnglib.mjs';
function stats(p){ const img=decodePNG(p); const W=img.width,H=img.height,C=img.channels; let warm=0,pink=0,gold=0,tot=0; for(let i=0;i<W*H;i++){ const r=img.data[i*C],g=img.data[i*C+1],b=img.data[i*C+2]; const [h,s,v]=hsv(r,g,b); if(s<0.25||v<0.15) continue; tot++; if(h>=8&&h<32&&s>0.32&&v>0.18) warm++; else if((h>=315||h<8)&&s>0.18&&v>0.25) pink++; else if(h>=34&&h<55&&s>0.25&&v>0.3) gold++; } return {p,tot,warm,pink,gold}; }
for(const p of process.argv.slice(2)) console.log(JSON.stringify(stats(p)));
