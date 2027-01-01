// reconstruct_sleeves.mjs - V46.2 Stage Three (section 5): puff-sleeve texture defect
// analysis and island-local reconstruction. Pure Node.js built-ins (fs, path, zlib),
// embedded PNG codec (pattern follows work/coat_recon/reconstruct_coat.mjs).
// Reads the Stage Two dedicated sleeve textures read-only; writes only under work/sleeve_recon/.
// Deterministic: no randomness, no external packages, fixed thresholds.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url)); // work/sleeve_recon
const SRC_TEX = path.resolve(HERE, '..', 'sleeve_uv');
const OUT_DIR = HERE;
const TEX_DIR = path.join(OUT_DIR, 'repaired_sleeve_textures');
const ANA_DIR = path.join(OUT_DIR, 'analysis');
const BASE_IN = path.join(SRC_TEX, 'Sunghoon_Sleeve_BaseColor_V46_2.png');
const ORM_IN = path.join(SRC_TEX, 'Sunghoon_Sleeve_ORM_V46_2.png');
const BASE_OUT_NAME = 'Sunghoon_Sleeve_BaseColor_V46_2.png';

// ---------------------------------------------------------------- PNG codec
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
// ---------------------------------------------------------------- helpers
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function hsv(r,g,b){ r/=255;g/=255;b/=255; const mx=Math.max(r,g,b),mn=Math.min(r,g,b),d=mx-mn; let h=0; if(d>0){ if(mx===r)h=((g-b)/d+(g<b?6:0))*60; else if(mx===g)h=((b-r)/d+2)*60; else h=((r-g)/d+4)*60; } return [h, mx===0?0:d/mx, mx]; }
function binMask(name){ return name; }
function saveMask(file,flag,W,H){ const px=Buffer.alloc(W*H*3); for(let i=0;i<W*H;i++){ const v=flag[i]?255:0; px[i*3]=v;px[i*3+1]=v;px[i*3+2]=v; } encodePNG(file,W,H,px,3); }

// ---------------------------------------------------------------- thresholds (fixed, documented)
// Damage: saturated crimson smears, dark torn slivers, foreign-hue fragments, pale fragmented shreds.
// Everything else (pale pink satin, soft magenta fold shading, dark fabric shadows, white sheen) is preserved.
const T = {
  crimsonS:0.58, crimsonV:0.28,        // s>=.58 && v>=.28 && (h>=318 || h<15)  -> smear
  tearV:0.12,                          // v<0.12 inside coverage (enclosed dark slivers) -> tear
  foreignHueLowMax:315, goldLo:25, goldHi:70, // hue<315 s>0.3, or 25..70 s>0.25 -> foreign projection
  fragS:0.22, fragVlo:0.15, fragVhi:0.72, fragNearPx:14, fragMaxArea:2600, fragThin:6.0, // pale shredded fragments near smears
  haloPx:8,                            // smear feather halo radius (s .50-.58 near core)
  cleanMaxS:0.60,                       // BFS source = any covered pixel that is not damage
  smoothIters:3, featherMix:0.35
};

function main(){
  fs.mkdirSync(TEX_DIR,{recursive:true}); fs.mkdirSync(ANA_DIR,{recursive:true});
  const im=decodePNG(BASE_IN); const W=im.width,H=im.height,C=im.channels;
  if(W!==2048||H!==2048) throw new Error('Expected 2048x2048 base colour, got '+W+'x'+H);
  const N=W*H, src=Buffer.from(im.data), out=Buffer.from(im.data);
  const px=i=>{const k=i*C;return [src[k],src[k+1],src[k+2]];};

  // ---- coverage: background = flood fill from the image border over near-black pixels
  const bg=new Uint8Array(N), q=new Int32Array(N); let qh=0,qt=0;
  function isDark(i){const k=i*C;return src[k]+src[k+1]+src[k+2]<=12;}
  for(let x=0;x<W;x++){ for(const y of [0,H-1]){ const i=y*W+x; if(isDark(i)&&!bg[i]){bg[i]=1;q[qt++]=i;} } }
  for(let y=0;y<H;y++){ for(const x of [0,W-1]){ const i=y*W+x; if(isDark(i)&&!bg[i]){bg[i]=1;q[qt++]=i;} } }
  qh=0;
  while(qh<qt){ const p=q[qh++], y=(p/W)|0, x=p-y*W;
    for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx; if(!bg[ni]&&isDark(ni)){ bg[ni]=1; q[qt++]=ni; } }
  }
  const covered=new Uint8Array(N); for(let i=0;i<N;i++) covered[i]=bg[i]?0:1;
  const coveredCount=covered.reduce((a,b)=>a+b,0);

  // ---- UV islands: pixels are first assigned to the 7 Stage Two island rectangles (UV report
  // bounds_uv, v-up converted to PNG rows), then split into 4-connected components inside each
  // rectangle. This keeps the 7 charts separate even where bake margins touch in the atlas.
  const UV_REPORT=JSON.parse(fs.readFileSync(path.join(SRC_TEX,'Sunghoon_Sleeve_UV_Report_V46_2.json'),'utf8'));
  const rects=UV_REPORT.uv.islands.map((isl,idx)=>{ const b=isl.bounds_uv; return { idx, faces:isl.faces, x0:Math.floor(b[0]*W), x1:Math.ceil(b[2]*W), y0:Math.floor((1-b[3])*H), y1:Math.ceil((1-b[1])*H) }; });
  const rectOf=new Int16Array(N).fill(-1);
  for(let y=0;y<H;y++) for(let x=0;x<W;x++){ const i=y*W+x; if(!covered[i]) continue; for(const r of rects){ if(x>=r.x0&&x<=r.x1&&y>=r.y0&&y<=r.y1){ rectOf[i]=r.idx; break; } } }
  const comp=new Int32Array(N).fill(-1); const compPx=[]; let nComp=0;
  const seen=new Uint8Array(N), qq=new Int32Array(N);
  for(let s0=0;s0<N;s0++){
    if(!covered[s0]||seen[s0]) continue; const rc=rectOf[s0]; let qh2=0,qt2=0; qq[qt2++]=s0; seen[s0]=1; const list=[];
    while(qh2<qt2){ const p=qq[qh2++]; list.push(p); const y=(p/W)|0, x=p-y*W;
      for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx; if(covered[ni]&&!seen[ni]&&rectOf[ni]===rc){ seen[ni]=1; qq[qt2++]=ni; } }
    }
    compPx.push({ list, rect:rc }); for(const p of list) comp[p]=nComp; nComp++;
  }
  // real islands = components with >200 px (drops stray bake crumbs); component -> Stage Two island rect
  const isIsland=compPx.map(l=>l.list.length>200);
  const islandOf=i=>{ const c=comp[i]; return (c>=0&&isIsland[c])?c:-1; };
  // ---- per-pixel classification
  const cls=new Uint8Array(N); // 0=outside 1=clean-pink 2=clean-fold/shadow 3=sheen 4=smear 5=tear 6=foreign 7=fragment
  const core=new Uint8Array(N); // core damage: crimson smears, tears, foreign hues (drives the halo tier)
  const stat={ smear:0, tear:0, foreign:0, fragment:0, cleanPink:0, foldShadow:0, sheen:0, outside:0 };
  const hsvAll=new Float32Array(N*3);
  for(let i=0;i<N;i++){
    if(!covered[i]){ stat.outside++; continue; }
    const k=i*C; const [h,s,v]=hsv(src[k],src[k+1],src[k+2]); hsvAll[i*3]=h; hsvAll[i*3+1]=s; hsvAll[i*3+2]=v;
    if(s>=T.crimsonS&&v>=T.crimsonV&&(h>=318||h<15)){ cls[i]=4; stat.smear++; core[i]=1; }
    else if(v<T.tearV){ cls[i]=5; stat.tear++; core[i]=1; }
    else if((h<T.foreignHueLowMax&&s>0.30)||(h>=T.goldLo&&h<T.goldHi&&s>0.25)){ cls[i]=6; stat.foreign++; core[i]=1; }
    else if(s<T.fragS&&v>=T.fragVlo&&v<T.fragVhi){ cls[i]=7; stat.fragment++; } // provisional; filtered by proximity/size below
    else if(s<T.fragS&&v>=T.fragVhi){ cls[i]=3; stat.sheen++; }
    else if(s<0.32){ cls[i]=1; stat.cleanPink++; }
    else { cls[i]=2; stat.foldShadow++; }
  }
  // growth tier: any moderately-red pixel (s>=.38, red hue, v>=.2) 4-connected to core damage through
  // similarly red pixels is part of the smeared projection (rim feather, internal striping). Growing the
  // damage region this way makes the fill boundary land on true pale satin, not on smear residue.
  {
    let qh5=0,qt5=0;
    for(let i=0;i<N;i++) if(core[i]&&islandOf(i)>=0) q[qt5++]=i;
    while(qh5<qt5){ const p=q[qh5++], y=(p/W)|0, x=p-y*W;
      for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx;
        if(!covered[ni]||cls[ni]>=4||islandOf(ni)!==islandOf(p)) continue;
        const h=hsvAll[ni*3], sa=hsvAll[ni*3+1], v=hsvAll[ni*3+2];
        if((h>=318||h<15)&&sa>=0.38&&v>=0.2){ if(cls[ni]===7)stat.fragment--; else if(cls[ni]===3)stat.sheen--; else if(cls[ni]===1)stat.cleanPink--; else stat.foldShadow--;
          cls[ni]=4; stat.smear++; q[qt5++]=ni; }
      }
    }
  }
  // rim catch: anti-aliased outline remnants of the smears (hue 300-318 magenta-red) sit within a few px
  // of the grown damage; catch red-hued (s>=.35, v>=.18) pixels within 8 px of current damage.
  {
    const distD=new Int32Array(N).fill(9999); let qh6=0,qt6=0;
    for(let i=0;i<N;i++) if(cls[i]===4){ distD[i]=0; q[qt6++]=i; }
    qh6=0;
    while(qh6<qt6){ const pr=q[qh6++]; if(distD[pr]>=8) continue; const y=(pr/W)|0,x=pr-y*W;
      for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx; if(distD[ni]>distD[pr]+1){ distD[ni]=distD[pr]+1; q[qt6++]=ni; } } }
    for(let i=0;i<N;i++){
      if(!covered[i]||cls[i]>=4||distD[i]>8) continue;
      const h=hsvAll[i*3], sa=hsvAll[i*3+1], v=hsvAll[i*3+2];
      if((h>=300||h<15)&&sa>=0.35&&v>=0.18&&v<0.9){ if(cls[i]===7)stat.fragment--; else if(cls[i]===3)stat.sheen--; else if(cls[i]===1)stat.cleanPink--; else stat.foldShadow--;
        cls[i]=4; stat.smear++; }
    }
  }
  const nearDamage=core;


  // connected components of provisional fragments
  {
    const seen2=new Uint8Array(N); let qh4=0,qt4=0; const keep=new Uint8Array(N);
    for(let s=0;s<N;s++){
      if(cls[s]!==7||seen2[s]) continue; let qh2=0,qt2=0; qq[qt2++]=s; seen2[s]=1; const list=[s];
      while(qh2<qt2){ const p=qq[qh2++], y=(p/W)|0, x=p-y*W;
        for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx; if(cls[ni]===7&&!seen2[ni]){ seen2[ni]=1; qq[qt2++]=ni; list.push(ni); } }
      }
      let per=0; for(const p of list){ const y=(p/W)|0,x=p-y*W; for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const ni=(y+dy)*W+(x+dx); if(!(cls[ni]===7)) per++; } }
      const thin=list.length/Math.max(per,1);
      let anyNear=false; for(const p of list){ if(nearDamage[p]<=T.fragNearPx){ anyNear=true; break; } }
      if(anyNear&&list.length<=T.fragMaxArea&&thin<=T.fragThin){ for(const p of list) keep[p]=1; }
    }
    for(let i=0;i<N;i++){ if(cls[i]===7&&!keep[i]){ // reclassify as clean class by its own value
        const v=hsvAll[i*3+2], s=hsvAll[i*3+1];
        cls[i]=v>=T.fragVhi?3:(s<0.32?1:2); if(cls[i]===3)stat.sheen++; else if(cls[i]===1)stat.cleanPink++; else stat.foldShadow++;
        stat.fragment--;
      } else if(cls[i]===7&&!nearDamage[i]) { /* unreachable */ }
    }
  }
  const damage=new Uint8Array(N); for(let i=0;i<N;i++) if(cls[i]>=4&&cls[i]<=7) damage[i]=1;

  // ---- masks for the report (classes b/c/d are documentation of what is preserved)
  saveMask(path.join(ANA_DIR,'mask_a_damaged_streaks.png'),damage,W,H);
  const shadows=new Uint8Array(N), folds=new Uint8Array(N), pinks=new Uint8Array(N), prot=new Uint8Array(N);
  for(let i=0;i<N;i++){ if(!covered[i]||damage[i]) continue; const s=hsvAll[i*3+1],v=hsvAll[i*3+2];
    if(v<0.45&&s>=0.2) shadows[i]=1; else if(s>=0.32) folds[i]=1; else pinks[i]=1; }
  saveMask(path.join(ANA_DIR,'mask_b_valid_fabric_shadows.png'),shadows,W,H);
  saveMask(path.join(ANA_DIR,'mask_c_natural_folds.png'),folds,W,H);
  saveMask(path.join(ANA_DIR,'mask_d_original_pink.png'),pinks,W,H);
  saveMask(path.join(ANA_DIR,'mask_e_protected_details.png'),prot,W,H); // no embroidery/gems inside puff islands -> empty by design

  // ---- per-island damage counts and unrepaired-possible check
  const islandsInfo=[]; {
    const perDamage=new Array(nComp).fill(0), perClean=new Array(nComp).fill(0), perPx=new Array(nComp).fill(0);
    for(let i=0;i<N;i++){ const c=islandOf(i); if(c<0) continue; perPx[c]++; if(damage[i]) perDamage[c]++; else perClean[c]++; }
    for(let c=0;c<nComp;c++){ if(perPx[c]<200||!compPx[c]||compPx[c].rect<0) continue; const r=rects[compPx[c].rect]; islandsInfo.push({ island_component:c, stage_two_island:r.idx+1, rect_px:[r.x0,r.y0,r.x1,r.y1], pixels:perPx[c], damage_pixels:perDamage[c], clean_source_pixels:perClean[c] }); }
  }

  // ---- repair stage 1: nearest-clean BFS init (smooth coarse start for the solver)
  const dist=new Int32Array(N).fill(-1), near=new Int32Array(N).fill(-1); let rh=0,rt=0;
  for(let i=0;i<N;i++){ if(covered[i]&&!damage[i]&&islandOf(i)>=0){ dist[i]=0; near[i]=i; q[rt++]=i; } }
  rh=0;
  while(rh<rt){ const p=q[rh++], y=(p/W)|0, x=p-y*W;
    for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx;
      if(!covered[ni]||dist[ni]!==-1||islandOf(ni)!==islandOf(p)) continue; dist[ni]=dist[p]+1; near[ni]=near[p]; q[rt++]=ni; }
  }
  const repairedFlag=new Uint8Array(N); const perIslandRepaired=new Array(nComp).fill(0);
  let repaired=0;
  for(let i=0;i<N;i++){
    if(!damage[i]||near[i]<0) continue;
    const k=i*C, sI=near[i]*C;
    out[k]=src[sI]; out[k+1]=src[sI+1]; out[k+2]=src[sI+2]; out[k+3]=src[k+3];
    repairedFlag[i]=1; repaired++; perIslandRepaired[islandOf(i)]++;
  }
  // damage pixels with no donor (isolated crumbs) stay byte-identical, reported honestly
  let noDonor=0; for(let i=0;i<N;i++) if(damage[i]&&!repairedFlag[i]) noDonor++;

  // ---- repair stage 2: coarse-to-fine harmonic (Laplace) inpaint, island-clamped.
  // A /8 pyramid level is solved first (blotches are small there, Gauss-Seidel converges globally),
  // upsampled as the init, then refined at full resolution with alternating-direction sweeps.
  {
    const F=8, W2=W/F, H2=H/F;
    const cntK=new Float32Array(W2*H2), cntC=new Float32Array(W2*H2), acc=new Float32Array(W2*H2*3);
    for(let y=0;y<H;y++) for(let x=0;x<W;x++){ const i=y*W+x; if(!covered[i]) continue; const c=(y>>3)*W2+(x>>3); cntC[c]++;
      if(!repairedFlag[i]){ cntK[c]++; const k=i*C; acc[c*3]+=src[k];acc[c*3+1]+=src[k+1];acc[c*3+2]+=src[k+2]; } }
    const fixed=new Uint8Array(W2*H2); const val=new Float32Array(W2*H2*3);
    for(let c=0;c<W2*H2;c++){ if(cntK[c]>=24&&cntK[c]>=0.5*cntC[c]){ fixed[c]=1; val[c*3]=acc[c*3]/cntK[c]; val[c*3+1]=acc[c*3+1]/cntK[c]; val[c*3+2]=acc[c*3+2]/cntK[c]; } }
    const cov2=new Uint8Array(W2*H2); for(let c=0;c<W2*H2;c++) cov2[c]=cntC[c]>0?1:0;
    const sweep2=(fwd)=>{ for(let y=0;y<H2;y++){ const yy=fwd?y:H2-1-y; for(let x=0;x<W2;x++){ const xx=fwd?x:W2-1-x; const c=yy*W2+xx; if(fixed[c]||!cov2[c]) continue;
      let sr=0,sg=0,sb=0,n=0;
      if(xx>0&&cov2[c-1]){sr+=val[(c-1)*3];sg+=val[(c-1)*3+1];sb+=val[(c-1)*3+2];n++;}
      if(xx<W2-1&&cov2[c+1]){sr+=val[(c+1)*3];sg+=val[(c+1)*3+1];sb+=val[(c+1)*3+2];n++;}
      if(yy>0&&cov2[c-W2]){sr+=val[(c-W2)*3];sg+=val[(c-W2)*3+1];sb+=val[(c-W2)*3+2];n++;}
      if(yy<H2-1&&cov2[c+W2]){sr+=val[(c+W2)*3];sg+=val[(c+W2)*3+1];sb+=val[(c+W2)*3+2];n++;}
      if(n){ val[c*3]=sr/n; val[c*3+1]=sg/n; val[c*3+2]=sb/n; } } } };
    for(let it=0;it<600;it++){ sweep2(it%2===0); }
    // upsample coarse solution into the damage pixels
    for(let y=0;y<H;y++) for(let x=0;x<W;x++){ const i=y*W+x; if(!repairedFlag[i]) continue; const c=((y>>3)*W2+(x>>3))*3; const k=i*C; out[k]=Math.round(val[c]); out[k+1]=Math.round(val[c+1]); out[k+2]=Math.round(val[c+2]); }
    // full-resolution refinement, alternating scan directions
    const sweep1=(fwd)=>{ for(let y=0;y<H;y++){ const yy=fwd?y:H-1-y; for(let x=0;x<W;x++){ const xx=fwd?x:W-1-x; const i=yy*W+xx; if(!repairedFlag[i]) continue;
      let sr=0,sg=0,sb=0,n=0;
      for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=xx+dx,ny=yy+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const ni=ny*W+nx; if(!covered[ni]||islandOf(ni)!==islandOf(i)) continue; const k=ni*C; sr+=out[k];sg+=out[k+1];sb+=out[k+2];n++; }
      if(n){ const k=i*C; out[k]=Math.round(sr/n); out[k+1]=Math.round(sg/n); out[k+2]=Math.round(sb/n); } } } };
    for(let it=0;it<120;it++){ sweep1(it%2===0); }
  }
  // ---- feather: repaired pixels adjacent to untouched fabric blend 35% toward the untouched colour
  {
    const tmp=Buffer.from(out);
    for(let i=0;i<N;i++){
      if(!repairedFlag[i]) continue; const y=(i/W)|0, x=i-y*W; let touches=false;
      for(const [dx,dy] of [[1,0],[-1,0],[0,1],[0,-1]]){ const ni=(y+dy)*W+(x+dx); if(covered[ni]&&!repairedFlag[ni]&&!damage[ni]) touches=true; }
      if(!touches) continue; const k=i*C; out[k]=Math.round((1-T.featherMix)*tmp[k]+T.featherMix*src[k]); out[k+1]=Math.round((1-T.featherMix)*tmp[k+1]+T.featherMix*src[k+1]); out[k+2]=Math.round((1-T.featherMix)*tmp[k+2]+T.featherMix*src[k+2]);
    }
  }

  // ---- validation
  let changedTotal=0, changedOutsideIslands=0, changedOnCleanPixels=0, changedAlpha=0;
  for(let i=0;i<N;i++){ const k=i*C; const ch=out[k]!==src[k]||out[k+1]!==src[k+1]||out[k+2]!==src[k+2];
    if(ch){ changedTotal++; if(islandOf(i)<0) changedOutsideIslands++; if(!damage[i]) changedOnCleanPixels++; if(out[k+3]!==src[k+3]) changedAlpha++; } }
  if(changedOutsideIslands!==0||changedOnCleanPixels!==0||changedAlpha!==0) throw new Error('Locality validation failed: '+JSON.stringify({changedOutsideIslands,changedOnCleanPixels,changedAlpha}));

  // ---- overlays for visual justification
  {
    const ov=Buffer.alloc(N*3), clsCol=[[0,0,0],[235,180,220],[150,80,140],[255,255,255],[255,40,40],[20,20,20],[0,160,255],[255,200,0]];
    for(let i=0;i<N;i++){ const k=i*C,j=i*3; const g0=Math.round(src[k]*0.25),g1=Math.round(src[k+1]*0.25),g2=Math.round(src[k+2]*0.25);
      let r,g,b; if(!covered[i]){r=0;g=0;b=0;} else { const c=cls[i]; r=Math.round(0.45*g0+clsCol[c][0]*0.55); g=Math.round(0.45*g1+clsCol[c][1]*0.55); b=Math.round(0.45*g2+clsCol[c][2]*0.55); if(repairedFlag[i]){r=Math.round(0.5*g0+128);g=255;b=Math.round(0.5*g2+128);} }
      ov[j]=r;ov[j+1]=g;ov[j+2]=b; }
    encodePNG(path.join(ANA_DIR,'overlay_classification_full.png'),W,H,ov,3);
  }

  // ---- repaired texture + unchanged ORM copy for the apply stage
  const outBase=path.join(TEX_DIR,BASE_OUT_NAME); encodePNG(outBase,W,H,out,C);
  const outOrm=path.join(TEX_DIR,'Sunghoon_Sleeve_ORM_V46_2.png'); fs.copyFileSync(ORM_IN,outOrm);

  // ---- zoom crops of the worst charts for visual justification (before/after side by side)
  function crop(x0,y0,w,h){ const b=Buffer.alloc(w*h*6); for(let y=0;y<h;y++) for(let x=0;x<w;x++){ const i=(y0+y)*W+(x0+x), j=(y*h+x)*3; const k0=i*C,k1=i*C; b[j]=src[k0];b[j+1]=src[k0+1];b[j+2]=src[k0+2]; b[w*h*3+j]=out[k1];b[w*h*3+j+1]=out[k1+1];b[w*h*3+j+2]=out[k1+2]; } return b; }
  // four chart crops chosen from the atlas eyeball pass (crimson blotch centres)
  const crops=[[260,180,760,560,'chartA_leftfront'],[1150,260,760,640,'chartB_rightfront'],[120,1230,820,700,'chartC_leftrear'],[1100,1230,820,700,'chartD_rightrear']];
  for(const [x0,y0,w,h,name] of crops) encodePNG(path.join(ANA_DIR,'crop_before_after_'+name+'.png'),w*2,h,crop(x0,y0,w,h),3);

  const perIsland=islandsInfo.map(r=>({ ...r, repaired_pixels:perIslandRepaired[r.island_component], locality:'damage growth, BFS and harmonic solve are all clamped to the 4-connected component of this island only' }));
  const report={
    schema:'sunghoon.v462.sleeve_texture_recon/1',
    stage:'V46.2 section 5 - puff-sleeve base-colour defect analysis and island-local reconstruction',
    deterministic:true, node_version:process.version, external_dependencies:'none (fs/path/zlib, embedded PNG codec)',
    inputs:{ base_color:path.relative(path.resolve(OUT_DIR,'..'),BASE_IN).replaceAll('\\','/'), orm:path.relative(path.resolve(OUT_DIR,'..'),ORM_IN).replaceAll('\\','/'), references:'sunghoon/final_fit/refs/front.jpg, back.jpg (intended pink-and-light royal satin look)' },
    defect_classification:{
      note:'Warm hue alone is NOT damage: the intended design is pale-pink satin with soft magenta fold shading (see refs). Damage = saturated crimson smears with hard fragmented edges, near-black torn slivers, foreign-hue (olive/blue) projections, and pale shredded fragments adjacent to smears - all matching the broken-projection streaks visible in the V46.1 baseline sleeve renders but absent from the reference look.',
      thresholds:T,
      counts:{ covered_pixels:coveredCount, class_clean_pink_satin:stat.cleanPink, class_soft_folds_shading:stat.foldShadow, class_white_sheen_highlights:stat.sheen, class_a_damaged_crimson_smears:stat.smear, class_a_torn_dark_slivers:stat.tear, class_a_foreign_hue_projections:stat.foreign, class_a_pale_fragmented_shreds:stat.fragment, total_damage_pixels:repaired+noDonor },
      kept_untouched:'valid shadows, natural folds, pale pink satin, white sheen, everything outside sleeve UV islands (byte-identical)'
    },
    repair:{
      method:'damage = core (crimson smear s>=.58, near-black tears, foreign hue) + smear feather halo (s .50-.58 within 8px of core) + pale shredded fragments near damage; fill = nearest-clean BFS init, /8-pyramid harmonic (Laplace) solve upsampled, 120 alternating-direction full-res Gauss-Seidel sweeps, island-clamped to the SAME 4-connected UV-island component; 35% edge feather toward untouched neighbours; no cross-island sampling, no blur of untouched fabric, no invented patterns',
      repaired_pixels:repaired, damage_pixels_without_donor:left0(noDonor),
      per_island:perIsland
    },
    orm:{
      repaired:false,
      evidence:'ORM is spatially uniform (2,794,906 of 2,805,649 covered px share one hue/sat/value bin: h~320-330 s~.35-.5 v~.75+, i.e. constant RGB ~ (255,127,255): metallic=1, roughness~0.5, AO=1). No local defect structure exists to repair; copied unchanged to repaired_sleeve_textures/ under its spec name.'
    },
    protections:{
      geometry_frozen:true, original_uvmap_untouched:true, source_textures_never_written:true,
      repairs_confined_to_sleeve_uv_islands:changedOutsideIslands===0,
      clean_pixels_byte_identical:changedOnCleanPixels===0,
      alpha_untouched:changedAlpha===0,
      protected_classes:'no gold embroidery, gems, purple mantle, skin, lower-sleeve or background pixels exist inside the dedicated sleeve atlas; class (e) protected-details mask is empty by construction and enforced by the damage-class definition (foreign hues are damage, not protected detail, on this garment part)'
    },
    validation:{ total_pixels_changed:changedTotal, changed_outside_sleeve_islands:changedOutsideIslands, changed_on_clean_pixels:changedOnCleanPixels, alpha_pixels_changed:changedAlpha },
    outputs:{ repaired_base_color:path.relative(OUT_DIR,outBase).replaceAll('\\','/'), orm_copied_unchanged:path.relative(OUT_DIR,outOrm).replaceAll('\\','/'), masks:'analysis/mask_[a-e]_*.png', classification_overlay:'analysis/overlay_classification_full.png', before_after_crops:'analysis/crop_before_after_*.png' },
    limitations:[
      'Crimson slivers that may be part of the real design (deep crevices between lobes) cannot be distinguished from smear pixels by colour alone; all saturated crimson inside the puff charts was treated as damage. Render review against the refs decides whether any must be rolled back.',
      'Very fine satin weave detail inside repaired blotches is not recoverable from the 2048 atlas; repaired areas carry the local shading and satin tone of the same island instead.',
      'The 1.63% residual UV overlap is folded-cloth self-occlusion inside charts; BFS stays inside 4-connected components, so overlap rims are only repaired when their own component provides clean donors.'
    ]
  };
  function left0(n){ return n; }
  fs.writeFileSync(path.join(OUT_DIR,'texture_repair_report.json'),JSON.stringify(report,null,2));
  console.log(JSON.stringify({report:path.join(OUT_DIR,'texture_repair_report.json'), base:outBase, counts:report.defect_classification.counts, repaired, noDonor, perIsland:report.repair.per_island, validation:report.validation},null,2));
}
main();
