#!/usr/bin/env node
// Pixel metrics and 4x absolute RGB difference images for V46.1 -> V46.2 and master -> GLB.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { decodePNG, encodePNG, toRGB } from './pnglib.mjs';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const cams=JSON.parse(fs.readFileSync(path.join(ROOT,'renders','cameras.json'),'utf8'));
function compare(aPath,bPath,outPath){
  const a=decodePNG(aPath),b=decodePNG(bPath);
  if(a.width!==b.width||a.height!==b.height)throw new Error('Size mismatch: '+aPath+' / '+bPath);
  const ar=toRGB(a),br=toRGB(b),n=a.width*a.height,diff=Buffer.alloc(n*3);
  let sum=0,sq=0,max=0,changed2=0,changed10=0;
  for(let i=0;i<n;i++){
    let pixelMax=0;
    for(let c=0;c<3;c++){
      const d=Math.abs(ar[i*3+c]-br[i*3+c]);sum+=d;sq+=d*d;if(d>max)max=d;if(d>pixelMax)pixelMax=d;
      diff[i*3+c]=Math.min(255,d*4);
    }
    if(pixelMax>2)changed2++;if(pixelMax>10)changed10++;
  }
  encodePNG(outPath,a.width,a.height,diff,3);
  const mse=sq/(n*3);
  return {before:aPath,after:bPath,difference:outPath,width:a.width,height:a.height,
    mae_rgb_0_255:sum/(n*3),rmse_rgb_0_255:Math.sqrt(mse),psnr_db:mse?10*Math.log10(255*255/mse):null,
    max_channel_delta:max,changed_fraction_max_channel_gt2:changed2/n,changed_fraction_max_channel_gt10:changed10/n,
    difference_amplification:4};
}
const primary=[],current=[],glb=[];
for(const [key,v] of Object.entries(cams.views)){
  const before=path.join(ROOT,'work','baseline_v46_1',v.file);
  const after=path.join(ROOT,'renders','v46_2',v.file);
  const diff=path.join(ROOT,'renders','comparisons','diff_'+v.file);
  primary.push({view:key,...compare(before,after,diff)});
  const currentBefore=path.join(ROOT,'renders','v46_1_current',v.file);
  const currentDiff=path.join(ROOT,'renders','isolated_comparisons','diff_'+v.file);
  if(fs.existsSync(currentBefore))current.push({view:key,...compare(currentBefore,after,currentDiff)});
  const reimport=path.join(ROOT,'renders','glb_reimport',v.file);
  if(fs.existsSync(reimport))glb.push({view:key,...compare(after,reimport,path.join(ROOT,'renders','glb_reimport','diff_'+v.file))});
}
const out={schema:'sunghoon.v46_2.render_comparisons/1',primary_note:'Supplied work/baseline_v46_1 LEFT versus V46.2 RIGHT; standalone diffs are absolute RGB amplified 4x.',isolated_note:'Current V46.1 re-render versus V46.2 controls for the ten reused/stale baseline tiles.',primary,isolated_current_v46_1:current,glb_master_vs_reimport:glb};
fs.writeFileSync(path.join(ROOT,'audit','render_comparison_metrics.json'),JSON.stringify(out,null,2)+'\n');
console.log(JSON.stringify({primary:primary.length,glb:glb.length,output:'audit/render_comparison_metrics.json'},null,2));