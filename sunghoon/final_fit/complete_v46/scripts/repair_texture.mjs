import fs from 'node:fs';
import zlib from 'node:zlib';
const SRC = 'F:/jhcse/sunghoon_production/export/Sunghoon_BaseColor_Graded.png';
const OUT = 'F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46/textures/Sunghoon_BaseColor_Graded_V46.png';
const buf = fs.readFileSync(SRC);
let off = 8; const idats = []; let W, H;
while (off < buf.length) { const len = buf.readUInt32BE(off); const type = buf.slice(off+4, off+8).toString(); if (type==='IHDR') { W=buf.readUInt32BE(off+8); H=buf.readUInt32BE(off+12); } if (type==='IDAT') idats.push(buf.subarray(off+8, off+8+len)); if (type==='IEND') break; off += 12+len; }
const raw = zlib.inflateSync(Buffer.concat(idats)); const stride = W*3; const img = Buffer.alloc(stride*H);
function paeth(a,b,c){ const p=a+b-c; const pa=Math.abs(p-a), pb=Math.abs(p-b), pc=Math.abs(p-c); return (pa<=pb&&pa<=pc)?a:(pb<=pc?b:c); }
let p=0;
for (let y=0;y<H;y++){ const f=raw[p++]; const row=raw.subarray(p,p+stride); p+=stride; const dst=img.subarray(y*stride,(y+1)*stride); const prev=y>0?img.subarray((y-1)*stride,y*stride):null;
  for (let x=0;x<stride;x++){ const a=x>=3?dst[x-3]:0; const b=prev?prev[x]:0; const c=(x>=3&&prev)?prev[x-3]:0; let v; if(f===0) v=row[x]; else if(f===1) v=(row[x]+a)&255; else if(f===2) v=(row[x]+b)&255; else if(f===3) v=(row[x]+((a+b)>>1))&255; else v=(row[x]+paeth(a,b,c))&255; dst[x]=v; } }
function hue(r,g,b){ const mx=Math.max(r,g,b), mn=Math.min(r,g,b); if(mx===mn) return 0; let h; if(mx===r) h=((g-b)/(mx-mn)+(g<b?6:0))*60; else if(mx===g) h=((b-r)/(mx-mn)+2)*60; else h=((r-g)/(mx-mn)+4)*60; return h; }
function flagged(r,g,b){ const mx=Math.max(r,g,b), mn=Math.min(r,g,b); if(mx<110||mx===mn) return false; return ((mx-mn)/mx)>0.5 && hue(r,g,b)<25; }
let repaired=0;
for (let y=0;y<H;y++) for (let x=0;x<W;x++){ const i=(y*W+x)*3; const r=img[i],g=img[i+1],b=img[i+2]; if(!flagged(r,g,b)) continue;
  let ng=g+0.45*(r-g); if(ng>0.62*r) ng=0.62*r; let nb=b+0.45*(r-b); if(nb>0.55*r) nb=0.55*r;
  let sr=0,sg=0,sb=0,nn=0; for(let dy=-1;dy<=1;dy++) for(let dx=-1;dx<=1;dx++){ const nx=x+dx,ny=y+dy; if(nx<0||ny<0||nx>=W||ny>=H) continue; const j=(ny*W+nx)*3; const nr=img[j],ng2=img[j+1],nb2=img[j+2]; if(flagged(nr,ng2,nb2)) continue; sr+=nr; sg+=ng2; sb+=nb2; nn++; }
  let nr2=r,ng2=ng,nb2=nb; if(nn){ nr2=0.6*r+0.4*(sr/nn); ng2=0.6*ng+0.4*(sg/nn); nb2=0.6*nb+0.4*(sb/nn); }
  img[i]=Math.round(nr2); img[i+1]=Math.round(ng2); img[i+2]=Math.round(nb2); repaired++; }
const enc=Buffer.alloc(H*(1+stride));
for(let y=0;y<H;y++){ enc[y*(1+stride)]=0; img.copy(enc,y*(1+stride)+1,y*stride,(y+1)*stride); }
const comp=zlib.deflateSync(enc,{level:9});
const crcTable=[]; for(let n=0;n<256;n++){ let c=n; for(let k=0;k<8;k++) c=(c&1)?0xEDB88320^(c>>>1):(c>>>1); crcTable[n]=c>>>0; }
function crc32(d){ let c=0xFFFFFFFF; for(const byte of d) c=crcTable[(c^byte)&255]^(c>>>8); return (c^0xFFFFFFFF)>>>0; }
function chunk(type,data){ const len=Buffer.alloc(4); len.writeUInt32BE(data.length); const body=Buffer.concat([Buffer.from(type),data]); const crc=Buffer.alloc(4); crc.writeUInt32BE(crc32(body)); return Buffer.concat([len,body,crc]); }
const ihdr=Buffer.alloc(13); ihdr.writeUInt32BE(W,0); ihdr.writeUInt32BE(H,4); ihdr[8]=8; ihdr[9]=2;
const outBuf=Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',ihdr),chunk('IDAT',comp),chunk('IEND',Buffer.alloc(0))]);
fs.mkdirSync('F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46/textures',{recursive:true});
fs.writeFileSync(OUT,outBuf);
fs.writeFileSync('F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46/audit/texture_repair_report.json',JSON.stringify({source:SRC,output:OUT,size:[W,H],repaired_pixels:repaired,rule:'hue<25deg, saturation>0.5, value>110 -> pink/blush shift + 3x3 non-flagged neighbor blend; gold (hue~40+) and purple/magenta (hue>270) untouched'},null,2));
console.log('repaired',repaired,'bytes',outBuf.length);
