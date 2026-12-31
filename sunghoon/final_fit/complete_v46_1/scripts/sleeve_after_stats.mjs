import { decodePNG, hsv, hueDist } from './pnglib.mjs';
const base='F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_1/';
for(const p of ['textures/Sunghoon_Sleeve_BaseColor_raw.png','textures/Sunghoon_Sleeve_BaseColor_V46_1.png']){
 const img=decodePNG(base+p); const W=img.width,H=img.height,C=img.channels; const cov=decodePNG(base+'masks/sleeve_texture_coverage.png'); const hist=new Array(36).fill(0); let n=0,warm=0,gold=0,pink=0;
 for(let i=0;i<W*H;i++){ if(!cov.data[i*cov.channels]) continue; n++; const r=img.data[i*C],g=img.data[i*C+1],b=img.data[i*C+2]; const [h,s,v]=hsv(r,g,b); if(s>0.3&&v>0.12) hist[Math.floor(h/10)%36]++; if(h>=8&&h<32&&s>0.32&&v>0.18) warm++; if(h>=34&&h<55&&s>0.25&&v>0.3) gold++; if((h>=315||h<8)&&s>0.15&&v>0.25) pink++; }
 console.log(p,JSON.stringify({n,warm,gold,pink,hue:hist.map((c,i)=>c?((i*10)+':'+c):'').filter(Boolean).join(' ')}));
}