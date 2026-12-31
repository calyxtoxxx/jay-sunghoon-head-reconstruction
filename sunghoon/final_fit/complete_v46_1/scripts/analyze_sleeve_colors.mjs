import fs from 'node:fs';
import { decodePNG, hsv, hueDist } from './pnglib.mjs';
const base='F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_1/';
const img=decodePNG('F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46/textures/Sunghoon_BaseColor_Graded_V46.png'); const W=img.width,H=img.height,C=img.channels;
// load masks from PNGs
const ml=decodePNG(base+'masks/sleeve_left_uv_mask.png'), mr=decodePNG(base+'masks/sleeve_right_uv_mask.png');
function analyze(mask,name){ const cells=new Map(); let n=0; const hueBins={}; let warm=0;
  for(let y=0;y<H;y++) for(let x=0;x<W;x++){ if(!mask.data[(y*W+x)*mask.channels]) continue; n++; const i=(y*W+x)*C; const r=img.data[i],g=img.data[i+1],b=img.data[i+2]; const [h,s,v]=hsv(r,g,b); const isWarm=s>0.4&&v>0.25&&h>=8&&h<38; if(isWarm) warm++;
    const key=Math.floor(x/128)+','+Math.floor(y/128); if(!cells.has(key)) cells.set(key,{tot:0,warm:0,orange:0,gold:0,pink:0,red:0}); const c=cells.get(key); c.tot++; if(isWarm) c.warm++; if(isWarm&&h<20) c.orange++; else if(isWarm&&h<30) c.red++; else if(isWarm) c.gold++; if(s>0.15&&v>0.3&&(h>=320||h<8)) c.pink++;
  }
  const top=[...cells.entries()].filter(([k,c])=>c.tot>50).sort((a,b)=>b[1].warm-a[1].warm).slice(0,20).map(([k,c])=>({cell:k,...c}));
  console.log(name,'pixels',n,'warm',warm,'top warm cells',JSON.stringify(top));
  // 16x16 occupancy grid of warm fraction
  const G=16; const rows=[]; for(let gy=0;gy<G;gy++){ let row=''; for(let gx=0;gx<G;gx++){ const c=cells.get(gx+','+gy); if(!c||!c.tot){row+=' ';continue;} const f=c.warm/c.tot; row+=f>0.5?'R':f>0.25?'r':f>0.08?'+':'.'; } rows.push(row);} console.log(rows.join('\n'));
}
analyze(ml,'LEFT'); analyze(mr,'RIGHT');
