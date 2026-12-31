import fs from 'node:fs'; import zlib from 'node:zlib';
const IN = 'F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46/textures/Sunghoon_BaseColor_Graded_V46.png';
const buf = fs.readFileSync(IN);
let off = 8; const idats = []; let W, H;
while (off < buf.length) { const len = buf.readUInt32BE(off); const type = buf.slice(off+4, off+8).toString(); if (type==='IHDR') { W=buf.readUInt32BE(off+8); H=buf.readUInt32BE(off+12); } if (type==='IDAT') idats.push(buf.subarray(off+8, off+8+len)); if (type==='IEND') break; off += 12+len; }
const raw = zlib.inflateSync(Buffer.concat(idats)); const stride = W*3; const img = Buffer.alloc(stride*H);
function paeth(a,b,c){ const p=a+b-c; const pa=Math.abs(p-a), pb=Math.abs(p-b), pc=Math.abs(p-c); return (pa<=pb&&pa<=pc)?a:(pb<=pc?b:c); }
let p=0;
for (let y=0;y<H;y++){ const f=raw[p++]; const row=raw.subarray(p,p+stride); p+=stride; const dst=img.subarray(y*stride,(y+1)*stride); const prev=y>0?img.subarray((y-1)*stride,y*stride):null;
  for (let x=0;x<stride;x++){ const a=x>=3?dst[x-3]:0; const b=prev?prev[x]:0; const c=(x>=3&&prev)?prev[x-3]:0; let v; if(f===0) v=row[x]; else if(f===1) v=(row[x]+a)&255; else if(f===2) v=(row[x]+b)&255; else if(f===3) v=(row[x]+((a+b)>>1))&255; else v=(row[x]+paeth(a,b,c))&255; dst[x]=v; } }
const x0=618, x1=667, y0=1314, y1=1363;
for (let y=y0;y<=y1;y++) for (let x=x0;x<=x1;x++) { const t=(y-y0)/(y1-y0); const edge=Math.min(x-x0, x1-x, y-y0, y1-y); const w = edge<1 ? 0.5 : 1.0;
  const i=(y*W+x)*3; const tr=52+6*t, tg=6+2*t, tb=45+5*t;
  img[i]=Math.round(w*tr+(1-w)*img[i]); img[i+1]=Math.round(w*tg+(1-w)*img[i+1]); img[i+2]=Math.round(w*tb+(1-w)*img[i+2]); }
const enc=Buffer.alloc(H*(1+stride));
for(let y=0;y<H;y++){ enc[y*(1+stride)]=0; img.copy(enc,y*(1+stride)+1,y*stride,(y+1)*stride); }
const comp=zlib.deflateSync(enc,{level:9});
const crcTable=[]; for(let n=0;n<256;n++){ let c=n; for(let k=0;k<8;k++) c=(c&1)?0xEDB88320^(c>>>1):(c>>>1); crcTable[n]=c>>>0; }
function crc32(d){ let c=0xFFFFFFFF; for(const byte of d) c=crcTable[(c^byte)&255]^(c>>>8); return (c^0xFFFFFFFF)>>>0; }
function chunk(type,data){ const len=Buffer.alloc(4); len.writeUInt32BE(data.length); const body=Buffer.concat([Buffer.from(type),data]); const crc=Buffer.alloc(4); crc.writeUInt32BE(crc32(body)); return Buffer.concat([len,body,crc]); }
const ihdr=Buffer.alloc(13); ihdr.writeUInt32BE(W,0); ihdr.writeUInt32BE(H,4); ihdr[8]=8; ihdr[9]=2;
fs.writeFileSync(IN, Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]), chunk('IHDR',ihdr), chunk('IDAT',comp), chunk('IEND',Buffer.alloc(0))]));
console.log('collar rect painted', (x1-x0+1)*(y1-y0+1), 'px');
