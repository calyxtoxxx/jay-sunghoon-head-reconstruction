import { decodePNG, hsv, hueDist } from './pnglib.mjs';
const p = process.argv[2];
const img = decodePNG(p); const W=img.width,H=img.height,C=img.channels;
const bins = new Array(36).fill(0); let sat=0; let redPts=[];
for(let y=0;y<H;y++) for(let x=0;x<W;x++){ const i=(y*W+x)*C; const r=img.data[i],g=img.data[i+1],b=img.data[i+2]; const [h,s,v]=hsv(r,g,b); if(s>0.35&&v>0.12){ bins[Math.floor(h/10)%36]++; sat++; if(v>0.35&&s>0.5&&(hueDist(h,0)<35)) redPts.push([x,y,r,g,b,h,s,v]); } }
console.log(p, W,H,C, 'sat',sat);
console.log('hue bins:', bins.map((n,i)=>n?((i*10)+':'+n):'').filter(Boolean).join(' '));
console.log('red pixels', redPts.length);
if(redPts.length){ let x0=W,x1=0,y0=H,y1=0; for(const q of redPts){x0=Math.min(x0,q[0]);x1=Math.max(x1,q[0]);y0=Math.min(y0,q[1]);y1=Math.max(y1,q[1]);} console.log('red bbox',[x0,y0,x1,y1]);
  // 32x32 map
  const G=32; const rows=[]; for(let gy=0;gy<G;gy++){let row=''; for(let gx=0;gx<G;gx++){let n=0; for(let y=Math.floor(gy*H/G);y<Math.floor((gy+1)*H/G);y++) for(let x=Math.floor(gx*W/G);x<Math.floor((gx+1)*W/G);x++){const i=(y*W+x)*C; const [h,s,v]=hsv(img.data[i],img.data[i+1],img.data[i+2]); if(v>0.35&&s>0.5&&hueDist(h,0)<35) n++;} row += n>30?'#':n>8?'+':n>2?'-':'.';} rows.push(row);} console.log(rows.join('\n'));
}
