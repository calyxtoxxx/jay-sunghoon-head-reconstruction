import { decodePNG, hsv, hueDist } from './pnglib.mjs';
for (const p of process.argv.slice(2)) {
  const img = decodePNG(p); const W=img.width,H=img.height,C=img.channels;
  const bins = new Array(36).fill(0); const vbins = new Array(8).fill(0); let sat=0, bright=0;
  for(let y=0;y<H;y+=2) for(let x=0;x<W;x+=2){ const i=(y*W+x)*C; const [h,s,v]=hsv(img.data[i],img.data[i+1],img.data[i+2]); if(s>0.35&&v>0.15){ bins[Math.floor(h/10)%36]++; sat++; if(v>0.5) bright++; } if(v>0.5&&s>0.5&&hueDist(h,0)<40) vbins[Math.min(7,Math.floor(v*8))]++; }
  console.log('\n'+p);
  console.log('hue bins (10deg, saturated):', bins.map((n,i)=>n?((i*10)+':'+n):'').filter(Boolean).join(' '));
  console.log('sat',sat,'bright',bright,'bright red val bins',vbins);
}
