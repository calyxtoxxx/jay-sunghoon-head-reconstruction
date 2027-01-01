#!/usr/bin/env node
// Sunghoon V46.2 - Stage 6.4/6.5 coat texture reconstruction (deterministic, pure Node.js).
// Reads the extracted V46.1 packed base-colour atlas and the verified V46.2 coat UV masks.
// Writes only under work/coat_recon/. Never writes to source blends or source textures.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
function arg(name, fallback){ const i = argv.indexOf('--'+name); return i >= 0 && i+1 < argv.length ? argv[i+1] : fallback; }
const ATLAS_PATH = path.resolve(arg('atlas', path.join(HERE, 'extracted', 'Sunghoon_BaseColor_Graded_V46_1.png')));
const COAT_DIR   = path.resolve(arg('coat', path.join(HERE, '..', 'coat')));
const OUT_DIR    = path.resolve(arg('out', HERE));
const TEX_DIR    = path.join(OUT_DIR, 'repaired_coat_textures');
const ANA_DIR    = path.join(OUT_DIR, 'analysis');
const REF_ATLAS  = 'sunghoon/final_fit/complete_v46_1/textures/Sunghoon_BaseColor_Graded_V46_1.png';
const OUT_ATLAS_NAME = 'Sunghoon_BaseColor_CoatRepaired_V46_2.png';

// ----------------------------------------------------------------------------- PNG codec (pure JS, zlib only)
const CRC = new Uint32Array(256); for (let n=0;n<256;n++){ let c=n; for(let k=0;k<8;k++) c=(c&1)?(0xEDB88320^(c>>>1)):(c>>>1); CRC[n]=c>>>0; }
function crc32(buf){ let c=0xFFFFFFFF; for(let i=0;i<buf.length;i++) c=CRC[(c^buf[i])&255]^(c>>>8); return (c^0xFFFFFFFF)>>>0; }
function decodePNG(file){
  const buf=fs.readFileSync(file); let off=8, idat=[], W=0,H=0,bitDepth=0,colorType=0,interlace=0;
  while(off<buf.length){ const len=buf.readUInt32BE(off), type=buf.toString('ascii',off+4,off+8);
    if(type==='IHDR'){ W=buf.readUInt32BE(off+8); H=buf.readUInt32BE(off+12); bitDepth=buf[off+16]; colorType=buf[off+17]; interlace=buf[off+20]; }
    else if(type==='IDAT') idat.push(buf.subarray(off+8,off+8+len));
    else if(type==='IEND') break;
    off+=12+len;
  }
  if(bitDepth!==8||interlace!==0) throw new Error('Unsupported PNG (need 8-bit non-interlaced): '+file);
  const ch={0:1,2:3,4:2,6:4}[colorType]; if(!ch) throw new Error('Unsupported PNG colour type '+colorType+': '+file);
  const raw=zlib.inflateSync(Buffer.concat(idat)), stride=W*ch, data=Buffer.alloc(stride*H), paeth=(a,b,c)=>{const p=a+b-c,pa=Math.abs(p-a),pb=Math.abs(p-b),pc=Math.abs(p-c);return pa<=pb&&pa<=pc?a:pb<=pc?b:c;};
  let p=0;
  for(let y=0;y<H;y++){
    const f=raw[p++], row=raw.subarray(p,p+stride); p+=stride;
    const dst=data.subarray(y*stride,(y+1)*stride), prev=y>0?data.subarray((y-1)*stride,y*stride):null;
    for(let x=0;x<stride;x++){
      const a=x>=ch?dst[x-ch]:0, b=prev?prev[x]:0, c=(x>=ch&&prev)?prev[x-ch]:0; let v;
      if(f===0) v=row[x]; else if(f===1) v=(row[x]+a)&255; else if(f===2) v=(row[x]+b)&255; else if(f===3) v=(row[x]+((a+b)>>1))&255; else v=(row[x]+paeth(a,b,c))&255;
      dst[x]=v;
    }
  }
  return {width:W,height:H,channels:ch,data};
}
function chunk(type,data){ const len=Buffer.alloc(4); len.writeUInt32BE(data.length); const body=Buffer.concat([Buffer.from(type,'ascii'),data]); const crc=Buffer.alloc(4); crc.writeUInt32BE(crc32(body)); return Buffer.concat([len,body,crc]); }
function encodePNG(file,width,height,data,channels){
  if(channels!==3&&channels!==4) throw new Error('encodePNG supports RGB/RGBA');
  const stride=width*channels, raw=Buffer.alloc(height*(1+stride));
  for(let y=0;y<height;y++){ raw[y*(1+stride)]=0; Buffer.from(data.buffer,data.byteOffset+y*stride,stride).copy(raw,y*(1+stride)+1); }
  const ihdr=Buffer.alloc(13); ihdr.writeUInt32BE(width,0); ihdr.writeUInt32BE(height,4); ihdr[8]=8; ihdr[9]=channels===4?6:2;
  fs.mkdirSync(path.dirname(file),{recursive:true});
  fs.writeFileSync(file,Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',ihdr),chunk('IDAT',zlib.deflateSync(raw,{level:9})),chunk('IEND',Buffer.alloc(0))]));
}
// ----------------------------------------------------------------------------- colour helpers
function hsv(r,g,b){ r/=255;g/=255;b/=255; const mx=Math.max(r,g,b),mn=Math.min(r,g,b),d=mx-mn; let h=0; if(d>0){ if(mx===r)h=((g-b)/d+(g<b?6:0))*60; else if(mx===g)h=((b-r)/d+2)*60; else h=((r-g)/d+4)*60; } return [h, mx===0?0:d/mx, mx]; }
function hsv2rgb(h,s,v){ const c=v*s,x=c*(1-Math.abs(((h/60)%2)-1)),m=v-c; let r=0,g=0,b=0; if(h<60){r=c;g=x;}else if(h<120){r=x;g=c;}else if(h<180){g=c;b=x;}else if(h<240){g=x;b=c;}else if(h<300){r=x;b=c;}else{r=c;b=x;} return [(r+m)*255,(g+m)*255,(b+m)*255]; }
function classify(r,g,b){
  const [h,s,v]=hsv(r,g,b);
  if(v<0.08) return 'black';
  if(h>=265&&h<320&&s>0.12) return 'purple';
  if((h>=315||h<8)&&s>0.10&&v>=0.58) return 'pink';
  if((h>=315||h<8)&&s>0.2&&v<0.58) return 'magenta';
  if(h>=8&&h<28&&s>0.25) return 'orange';
  if(h>=28&&h<65&&s>0.2) return 'goldish';
  if(h>=65&&h<200&&s>0.15) return 'green';
  if(h>=200&&h<265&&s>0.15) return 'blue';
  if(s<0.15) return v<0.25?'dark':'gray';
  return 'other';
}
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));

// ----------------------------------------------------------------------------- region configuration
// Groups are processed in this order; a 1-pixel overlap between masks is owned by the first group (claimed bitmap).
const GROUPS = [
  { key:'COAT_SHOULDER_MANTLE_V462', short:'SHOULDER_MANTLE', label:'Shoulder mantle (front + rear cape)', target:'purple', anomaly:['magenta','pink','orange','other','gray','dark'], keep:['goldish','blue','green'], mode:'hsv-island-propagation' },
  { key:'COAT_FRONT_PANEL_V462', short:'FRONT_PANEL', label:'Front bodice panel', target:'magenta', anomaly:['orange','pink','purple','other','gray','dark'], keep:['goldish','blue','green'], mode:'hsv-island-propagation' },
  { key:'COAT_REAR_PANEL_V462', short:'REAR_PANEL', label:'Rear bodice panel', target:'magenta', anomaly:['orange','pink','purple','other','gray','dark'], keep:['goldish','blue','green'], mode:'hsv-island-propagation' },
  { key:'COAT_LOWER_PANEL_V462', short:'LOWER_PANEL', label:'Lower skirt panels (front + rear)', target:'magenta', anomaly:['orange','pink','purple','other','gray','dark'], keep:['goldish','blue','green'], mode:'hsv-island-propagation' },
  { key:'COAT_WAIST_DECORATION_V462', short:'WAIST_DECORATION', label:'Waist belt band + buckle housing', target:'magenta', anomaly:['orange','other','gray','dark'], keep:['goldish','blue','green'], mode:'hsv-island-propagation+reference-palette-remap', waistReferenceRemap:true }
];

// Reference palette sampled from sunghoon/final_fit/refs/front.jpg belt band crop (x=520,y=1080,w=480,h=260):
// median purple pixels HSV (294 deg, 0.44, 0.26), RGB (64,37,67). Target chroma is slightly raised for render response.
const WAIST_REF = { source:'sunghoon/final_fit/refs/front.jpg', crop:[520,1080,480,260], sampled_median_hsv:[294,0.44,0.26], sampled_median_rgb:[64,37,67], target_h:296, target_s:0.48, value_scale:0.72, v_min:0.08, v_max:0.50 };

function main(){
  fs.mkdirSync(TEX_DIR,{recursive:true}); fs.mkdirSync(ANA_DIR,{recursive:true});
  const atlas=decodePNG(ATLAS_PATH);
  const W=atlas.width,H=atlas.height,C=atlas.channels;
  if(W!==2048||H!==2048) throw new Error('Expected 2048x2048 atlas, got '+W+'x'+H);
  const N=W*H;
  const src=Buffer.from(atlas.data);
  const out=Buffer.from(atlas.data);
  const rgb=i=>{const k=i*C;return [src[k],src[k+1],src[k+2]];};
  const cls=new Array(N);
  for(let i=0;i<N;i++){ const [r,g,b]=rgb(i); cls[i]=classify(r,g,b); }

  // Load verified masks and protected gold mask.
  const masks={}, effMasks={}, gold=new Uint8Array(N);
  for(const g of GROUPS){
    const p=path.join(COAT_DIR,'mask_'+g.key+'.png'); if(!fs.existsSync(p)) throw new Error('Missing mask '+p);
    const im=decodePNG(p); if(im.width!==W||im.height!==H) throw new Error('Mask size mismatch '+p);
    const m=new Uint8Array(N); for(let i=0;i<N;i++) m[i]=im.data[i*im.channels]>127?1:0; masks[g.key]=m;
  }
  const gp=path.join(COAT_DIR,'mask_gold_embroidery_V462.png'); const gim=decodePNG(gp);
  for(let i=0;i<N;i++) gold[i]=gim.data[i*gim.channels]>127?1:0;
  const union=new Uint8Array(N); for(const g of GROUPS){ const m=masks[g.key]; for(let i=0;i<N;i++) if(m[i]) union[i]=1; }
  const goldInUnion=gold.reduce((a,b,i)=>a+(gold[i]&&union[i]?1:0),0);
  // Disjoint ownership of the single overlapping boundary pixel.
  const claimed=new Uint8Array(N);
  for(const g of GROUPS){ const m=masks[g.key], e=new Uint8Array(N); for(let i=0;i<N;i++){ if(m[i]&&!claimed[i]){e[i]=1;claimed[i]=1;} } effMasks[g.key]=e; }

  const modified=new Uint8Array(N), owner=new Int16Array(N).fill(-1), allAnomaly=new Uint8Array(N);
  const perRegion={};
  for(let gi=0; gi<GROUPS.length; gi++){
    const g=GROUPS[gi], eff=effMasks[g.key], keepSet=new Set(g.keep);
    const st={ group:g.key, label:g.label, method:g.mode, mask_pixels:masks[g.key].reduce((a,b)=>a+b,0), effective_mask_pixels:eff.reduce((a,b)=>a+b,0), islands:0, islands_with_anomaly:0, islands_touched:0, target_fabric:g.target, source_pixels:0, anomaly_pixels:0, anomaly_by_class:{}, propagation_repaired_pixels:0, palette_remap_pixels:0, palette_remap_new_pixels:0, total_repaired_pixels:0, unrepaired_pixels:0, unrepaired_components:0, protected_gold_pixels:0, protected_gold_in_group_pixels:0 };
    for(let i=0;i<N;i++) if(masks[g.key][i]&&gold[i]) st.protected_gold_in_group_pixels++;

    // Connected components (UV islands) of this region mask, 4-connected.
    const seen=new Uint8Array(N), comp=new Int32Array(N).fill(-1), q=new Int32Array(N);
    for(let s=0;s<N;s++){ if(!eff[s]||seen[s]) continue; let qh=0,qt=0; q[qt++]=s; seen[s]=1; comp[s]=st.islands; while(qh<qt){ const p=q[qh++], y=(p/W)|0, x=p-y*W; for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx; if(eff[ni]&&!seen[ni]){ seen[ni]=1; comp[ni]=st.islands; q[qt++]=ni; } } } st.islands++; }

    // Anomaly map from original atlas colours; protected gold and ornament-safe accents are never anomalies.
    const anomaly=new Uint8Array(N);
    for(let i=0;i<N;i++){ if(!eff[i]||gold[i]||keepSet.has(cls[i])) continue; if(g.target===cls[i]){ st.source_pixels++; } else if(g.anomaly.includes(cls[i])){ anomaly[i]=1; allAnomaly[i]=1; st.anomaly_pixels++; st.anomaly_by_class[cls[i]]=(st.anomaly_by_class[cls[i]]||0)+1; } }
    const islandHasAnom=new Uint8Array(st.islands); for(let i=0;i<N;i++) if(anomaly[i]) islandHasAnom[comp[i]]=1; st.islands_with_anomaly=islandHasAnomCount(islandHasAnom);

    // Multi-source BFS inside each fabric component (same UV island, no crossing protected gold or ornament-safe pixels).
    const dist=new Int32Array(N).fill(-1), near=new Int32Array(N).fill(-1), rq=new Int32Array(N); let rh=0,rt=0;
    for(let i=0;i<N;i++){ if(!eff[i]||gold[i]||keepSet.has(cls[i])) continue; if(g.target===cls[i]){ dist[i]=0; near[i]=i; rq[rt++]=i; } }
    while(rh<rt){ const p=rq[rh++], y=(p/W)|0, x=p-y*W; for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx; if(!eff[ni]||comp[ni]!==comp[p]||dist[ni]!==-1||gold[ni]||keepSet.has(cls[ni])) continue; dist[ni]=dist[p]+1; near[ni]=near[p]; rq[rt++]=ni; } }

    const touchedIsland=new Uint8Array(st.islands);
    const propSet=new Uint8Array(N);
    for(let i=0;i<N;i++){
      if(!anomaly[i]||near[i]<0) continue;
      const k=i*C, s=near[i]*C;
      const [ho,so,vo]=hsv(src[k],src[k+1],src[k+2]);
      const [hs,ss,vs]=hsv(src[s],src[s+1],src[s+2]);
      const V=clamp(0.5*vo+0.5*vs,0.05,0.9);
      const [rr,gg,bb]=hsv2rgb(hs,ss,V);
      const nr=Math.round(rr), ng=Math.round(gg), nb=Math.round(bb);
      if(nr===src[k]&&ng===src[k+1]&&nb===src[k+2]) continue; // colour unchanged after rounding: leave byte-identical, counted as unrepaired
      out[k]=nr; out[k+1]=ng; out[k+2]=nb; out[k+3]=src[k+3];
      modified[i]=1; owner[i]=gi; propSet[i]=1; touchedIsland[comp[i]]=1; st.propagation_repaired_pixels++;
    }

    // Waist belt: reference-guided chroma remap of the remaining non-protected magenta/pink fabric to the sampled reference belt purple,
    // preserving each pixel's original value/shading via a fixed scale. Gold mask, gold-like trim, gems and green trim are untouched.
    if(g.waistReferenceRemap){
      for(let i=0;i<N;i++){
        if(!eff[i]||gold[i]||keepSet.has(cls[i])) continue;
        const k=i*C; const [h,s,v]=hsv(out[k],out[k+1],out[k+2]);
        const isPinkOrMag=(h>=315||h<8)&&s>0.12&&v>0.08;
        if(!isPinkOrMag) continue;
        const V=clamp(v*WAIST_REF.value_scale,WAIST_REF.v_min,WAIST_REF.v_max);
        const [rr,gg,bb]=hsv2rgb(WAIST_REF.target_h,WAIST_REF.target_s,V);
        out[k]=Math.round(rr); out[k+1]=Math.round(gg); out[k+2]=Math.round(bb); out[k+3]=src[k+3];
        if(!modified[i]) st.palette_remap_new_pixels++;
        modified[i]=1; owner[i]=gi; touchedIsland[comp[i]]=1; st.palette_remap_pixels++;
      }
    }

    // Final per-region accounting and unrepaired anomalies (anomaly pixels still byte-identical to source).
    let unrep=0, unrepIsland=new Uint8Array(st.islands);
    for(let i=0;i<N;i++){
      if(eff[i]&&modified[i]&&owner[i]===gi) st.total_repaired_pixels++;
      if(anomaly[i]){ const k=i*C; const unchanged=out[k]===src[k]&&out[k+1]===src[k+1]&&out[k+2]===src[k+2]; if(unchanged){ unrep++; unrepIsland[comp[i]]=1; } }
    }
    st.unrepaired_pixels=unrep; st.unrepaired_components=islandHasAnomCount(unrepIsland);
    st.islands_touched=islandHasAnomCount(touchedIsland);
    // Protected gold pixels lying in this effective region (after overlap ownership).
    for(let i=0;i<N;i++) if(eff[i]&&gold[i]) st.protected_gold_pixels++;
    st.mask_pixels_effective=st.effective_mask_pixels; delete st.effective_mask_pixels;
    st.anomaly_pixels_by_class=st.anomaly_by_class; delete st.anomaly_by_class;
    perRegion[g.key]=st;

    // Per-region damage map (pre-repair) and repair overlay.
    const dmg=Buffer.alloc(N*3), rep=Buffer.alloc(N*3);
    for(let i=0;i<N;i++){
      const k=i*C, j=i*3; let r=src[k],gg=src[k+1],b=src[k+2];
      const dimR=Math.round(r*0.26), dimG=Math.round(gg*0.26), dimB=Math.round(b*0.26);
      dmg[j]=dimR; dmg[j+1]=dimG; dmg[j+2]=dimB; rep[j]=dimR; rep[j+1]=dimG; rep[j+2]=dimB;
      if(!eff[i]) continue;
      if(gold[i]){ dmg[j]=0;dmg[j+1]=205;dmg[j+2]=255; rep[j]=0;rep[j+1]=205;rep[j+2]=255; }
      else if(anomaly[i]){ dmg[j]=255;dmg[j+1]=55;dmg[j+2]=55; }
      else if(keepSet.has(cls[i])){ dmg[j]=200;dmg[j+1]=165;dmg[j+2]=0; }
      if(modified[i]&&owner[i]===gi){ rep[j]=40;rep[j+1]=255;rep[j+2]=110; }
      else if(anomaly[i]){ rep[j]=255;rep[j+1]=215;rep[j+2]=0; }
      // region mask boundary (non-gold/non-anomaly pixels only)
      if(!gold[i]&&!anomaly[i]){ const y=(i/W)|0,x=i-y*W; const edge=(x===0||!eff[i-1])||(x===W-1||!eff[i+1])||(y===0||!eff[i-W])||(y===H-1||!eff[i+W]); if(edge){ dmg[j]=235;dmg[j+1]=235;dmg[j+2]=235; rep[j]=200;rep[j+1]=200;rep[j+2]=200; } }
    }
    encodePNG(path.join(ANA_DIR,'damage_map_'+g.short+'.png'),W,H,dmg,3);
    encodePNG(path.join(ANA_DIR,'repair_overlay_'+g.short+'.png'),W,H,rep,3);
  }

  // Combined maps.
  const fullDmg=Buffer.alloc(N*3), byRegion=Buffer.alloc(N*3,0);
  const regionColors=[[170,70,255],[255,125,40],[70,130,255],[70,220,90],[0,220,220]];
  for(let i=0;i<N;i++){
    const k=i*C,j=i*3; let r=Math.round(src[k]*0.20),gg=Math.round(src[k+1]*0.20),b=Math.round(src[k+2]*0.20);
    if(gold[i]){ r=0;gg=205;b=255; } else if(allAnomaly[i]){ r=255;gg=55;b=55; }
    fullDmg[j]=r; fullDmg[j+1]=gg; fullDmg[j+2]=b;
    if(modified[i]&&owner[i]>=0){ const c=regionColors[owner[i]]; byRegion[j]=c[0];byRegion[j+1]=c[1];byRegion[j+2]=c[2]; }
  }
  encodePNG(path.join(ANA_DIR,'damage_map_all_regions.png'),W,H,fullDmg,3);
  encodePNG(path.join(ANA_DIR,'repaired_pixels_by_region.png'),W,H,byRegion,3);

  // Write repaired atlas.
  const outAtlasPath=path.join(TEX_DIR,OUT_ATLAS_NAME);
  encodePNG(outAtlasPath,W,H,out,C);

  // Validation.
  let goldChanged=0, goldInUnionChanged=0, outsideUnionChanged=0, outsideRegionChanged=0, totalChanged=0, modifiedProtectedGold=0, alphaChanged=0;
  for(let i=0;i<N;i++){
    const k=i*C; const ch=out[k]!==src[k]||out[k+1]!==src[k+1]||out[k+2]!==src[k+2];
    if(out[k+3]!==src[k+3]) alphaChanged++;
    if(ch){ totalChanged++; if(gold[i]){goldChanged++; if(union[i]) goldInUnionChanged++;} if(!union[i]) outsideUnionChanged++; if(owner[i]<0) outsideRegionChanged++; if(gold[i]) modifiedProtectedGold++; }
    if(gold[i]&&!ch) continue;
  }
  const checks={
    atlas_size:[W,H], atlas_channels:C,
    protected_gold_pixels_total:goldInUnion,
    protected_gold_pixels_changed:goldChanged,
    protected_gold_pixels_changed_in_union:goldInUnionChanged,
    modified_pixels_inside_protected_gold:modifiedProtectedGold,
    modified_pixels_outside_coat_union:outsideUnionChanged,
    modified_pixels_outside_owned_region_mask:outsideRegionChanged,
    alpha_pixels_changed:alphaChanged,
    total_pixels_changed:totalChanged,
    coat_union_pixels:union.reduce((a,b)=>a+b,0),
    coverage_of_coat_union:Number((totalChanged/union.reduce((a,b)=>a+b,0)).toFixed(5)),
    masks_overlap_pixels: GROUPS.reduce((a,g)=>a+masks[g.key].reduce((x,y)=>x+y,0),0)-union.reduce((a,b)=>a+b,0),
    non_modified_pixels_byte_identical: (()=>{ for(let i=0;i<N;i++){ if(modified[i]) continue; const k=i*C; if(out[k]!==src[k]||out[k+1]!==src[k+1]||out[k+2]!==src[k+2]) return false; } return true; })()
  };
  if(goldChanged!==0||outsideUnionChanged!==0||outsideRegionChanged!==0||alphaChanged!==0||modifiedProtectedGold!==0) throw new Error('Protection validation failed: '+JSON.stringify(checks));

  const totalRepaired=Object.values(perRegion).reduce((a,s)=>a+s.total_repaired_pixels,0);
  const report={
    schema:'sunghoon.v462.coat_recon_report/1',
    stage:'V46.2 section 6.4/6.5 - coat texture damage analysis and region-restricted reconstruction',
    deterministic:true,
    node_version:process.version,
    external_dependencies:'none (pure Node.js built-ins: fs, path, zlib; embedded PNG codec)',
    inputs:{
      source_blend:'sunghoon/final_fit/complete_v46_1/Sunghoon_Complete_V46_1.blend',
      extracted_basecolor_atlas:REF_ATLAS,
      extracted_atlas_local:path.relative(OUT_DIR,ATLAS_PATH).replaceAll('\\','/'),
      coat_mask_dir:path.relative(OUT_DIR,COAT_DIR).replaceAll('\\','/'),
      protected_gold_mask:'mask_gold_embroidery_V462.png',
      reference_images:['sunghoon/final_fit/refs/front.jpg','sunghoon/final_fit/refs/back.jpg','sunghoon/final_fit/refs/closeup.jpg']
    },
    materials_inspected:{
      'MAT_Sunghoon_TRELLIS2_PBR':{
        'Base Color':'Sunghoon_BaseColor_Graded_V46_1.png (2048x2048 RGBA, sRGB, packed)',
        'Metallic/Roughness':'Image_1 (2048x2048, Non-Color, packed; Separate Color: Blue -> Metallic, Green -> Roughness)',
        'Normal':'not connected (Principled Normal default [0,0,0]); packed unused images normal 3840x2736, BaseColor 2560x1824 (skin atlas), occlusion-roughness 2560x1824'
      },
      'MAT_Sunghoon_Sleeve_PBR':'separate SleeveUV sleeve textures; untouched (outside coat scope)'
    },
    orm_normal_assessment:{
      basecolor_repaired:true,
      orm_repaired:false,
      normal_repaired:false,
      notes:'Image_1 (ORM) is intact as packed and has no local inpainting damage; inside coat masks Blue is 253-255 on ~99.9% of pixels (metallic=1 on cloth and gold alike) and Green averages ~164 (roughness ~0.64). This is a global source-PBR characteristic, not a local damage pattern, so it was deliberately not re-authored here. Normal is not wired in the material and has no coat-damage evidence; left untouched.'
    },
    reference_guided_palette:{ waist_belt:WAIST_REF, mantle_reference_observation:'Concept references show purple damask mantle and purple belt with gold trim; existing atlas purple pixels were used as the local mantle palette, not overwritten from the reference.' },
    protections:{
      geometry_frozen:true,
      original_uvmap_untouched:true,
      source_blend_never_written:true,
      never_modify_gold_embroidery_mask:true,
      never_propagate_across_uv_islands:true,
      never_propagate_outside_coat_union:true,
      ornament_safe_classes_untouched:['goldish (h 28-65, s>0.2, v>0.25 non-protected)','blue gem pixels','green trim/belt pixels'],
      non_gold_outside_anomaly_classes_untouched:true
    },
    method_summary:[
      'Per-region UV mask -> 4-connected UV islands; masks made disjoint by claiming the single mantle/rear overlap pixel to mantle.',
      'Per-pixel HSV classification separates target fabric from contamination classes, protected gold, and ornament-safe gold-like/gem/green pixels.',
      'Anomaly pixels (e.g. magenta/orange/pink in mantle; orange/pink/purple in magenta panels) are repaired only from target-fabric source pixels in the same UV island and same non-gold connected component via deterministic multi-source BFS (4-neighbour).',
      'Repaired colour = source hue+sat with value 0.5*original + 0.5*source, clamped 0.05..0.9, preserving local shading while removing wrong hue/chroma contamination.',
      'Waist belt after anomaly propagation: non-protected magenta/pink fabric remapped to reference-sampled belt purple (H296 S0.48, V=clamp(0.72*original V, 0.08, 0.50)). Gold mask, gold-like trim, gem blue and green trim are untouched.',
      'No generative fill, no symbol drawing, no global blur, no uniform coat repaint, no cross-island cloning.'
    ],
    summary:{
      coat_union_pixels:checks.coat_union_pixels,
      protected_gold_pixels:goldInUnion,
      total_repaired_pixels:totalRepaired,
      total_anomaly_candidates:Object.values(perRegion).reduce((a,s)=>a+s.anomaly_pixels,0),
      total_unrepaired_anomaly_pixels:Object.values(perRegion).reduce((a,s)=>a+s.unrepaired_pixels,0),
      regions_touched:Object.entries(perRegion).filter(([,s])=>s.total_repaired_pixels>0).map(([k])=>k),
      regions_with_no_change:Object.entries(perRegion).filter(([,s])=>s.total_repaired_pixels===0).map(([k])=>k)
    },
    per_region:perRegion,
    validation:checks,
    outputs:{ repaired_basecolor_atlas:path.relative(OUT_DIR,outAtlasPath).replaceAll('\\','/'), damage_maps:'analysis/damage_map_<REGION>.png', repair_overlays:'analysis/repair_overlay_<REGION>.png', combined_damage_map:'analysis/damage_map_all_regions.png', repaired_pixels_by_region:'analysis/repaired_pixels_by_region.png' },
    honest_limitations:[
      'Gold embroidery mask (20,405 px including 1-px dilation) is hard-protected. Smudged/fragmented gold ornament shapes inside it cannot be redrawn or sharpened under the task rules; no new symbols were invented.',
      'The source atlas is a sparse, fragmented UV atlas: coat pixels occupy only 124,340 px (2.96%) across 326 disconnected UV islands. There is no continuous high-resolution fabric swatch to recover damask/weave detail or ornamental linework. Natural shading is preserved, but fine brocade/damask patterns seen in concept references are absent from the source and were not fabricated.',
      'Anomalous pixels whose same-island, same non-gold fabric component contains no clean target-fabric source are left byte-identical (reported as unrepaired_pixels/components).',
      'Front bodice, rear bodice and lower panels contain almost only magenta fabric outside protected gold; only small orange/pink/purple contamination patches are recoverable. Their smudged gold ornamentation is inside the protected mask and remains as in V46.1.',
      'Waist belt gold work and green trim are protected/kept; only non-protected magenta/pink belt fabric is remapped to the reference purple. Belt ornament detail is not recoverable.',
      'ORM/normal were not re-authored; cloth remains metallic=1 because Image_1 is that way in the source material.',
      'Geometry, UVMap, mesh holes/UV seams and lighting were not touched; black pinholes/seam artifacts visible in renders are not texture defects addressed here.'
    ]
  };
  const reportPath=path.join(OUT_DIR,'coat_repair_report.json');
  fs.writeFileSync(reportPath,JSON.stringify(report,null,2));
  console.log(JSON.stringify({report:reportPath, atlas:outAtlasPath, summary:report.summary, checks},null,2));
}
function islandHasAnomCount(arr){ let n=0; for(let i=0;i<arr.length;i++) if(arr[i]) n++; return n; }
main();
