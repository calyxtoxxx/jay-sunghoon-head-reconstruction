import fs from 'node:fs';
import zlib from 'node:zlib';
export function decodePNG(path) {
  const buf = fs.readFileSync(path);
  let off = 8; const idats = []; let W, H, bitDepth, colorType, interlace;
  while (off < buf.length) {
    const len = buf.readUInt32BE(off); const type = buf.slice(off+4, off+8).toString();
    if (type === 'IHDR') { W = buf.readUInt32BE(off+8); H = buf.readUInt32BE(off+12); bitDepth = buf[off+16]; colorType = buf[off+17]; interlace = buf[off+20]; }
    if (type === 'IDAT') idats.push(buf.subarray(off+8, off+8+len));
    if (type === 'IEND') break;
    off += 12 + len;
  }
  if (bitDepth !== 8 || interlace !== 0) throw new Error('unsupported PNG bitDepth/interlace: ' + bitDepth + '/' + interlace);
  const channels = colorType === 2 ? 3 : colorType === 6 ? 4 : colorType === 0 ? 1 : colorType === 4 ? 2 : 0;
  if (!channels) throw new Error('unsupported colorType ' + colorType);
  const raw = zlib.inflateSync(Buffer.concat(idats));
  const stride = W * channels; const data = Buffer.alloc(stride * H);
  function paeth(a,b,c){ const p=a+b-c; const pa=Math.abs(p-a), pb=Math.abs(p-b), pc=Math.abs(p-c); return (pa<=pb&&pa<=pc)?a:(pb<=pc?b:c); }
  let p = 0;
  for (let y = 0; y < H; y++) {
    const f = raw[p++]; const row = raw.subarray(p, p + stride); p += stride;
    const dst = data.subarray(y * stride, (y+1) * stride);
    const prev = y > 0 ? data.subarray((y-1)*stride, y*stride) : null;
    for (let x = 0; x < stride; x++) {
      const a = x >= channels ? dst[x-channels] : 0; const b = prev ? prev[x] : 0; const c = (x >= channels && prev) ? prev[x-channels] : 0;
      let v; if (f===0) v=row[x]; else if (f===1) v=(row[x]+a)&255; else if (f===2) v=(row[x]+b)&255; else if (f===3) v=(row[x]+((a+b)>>1))&255; else v=(row[x]+paeth(a,b,c))&255;
      dst[x]=v;
    }
  }
  return { width: W, height: H, channels, data, colorType };
}
const crcTable = []; for (let n=0;n<256;n++){ let c=n; for(let k=0;k<8;k++) c=(c&1)?0xEDB88320^(c>>>1):(c>>>1); crcTable[n]=c>>>0; }
function crc32(d){ let c=0xFFFFFFFF; for(const byte of d) c=crcTable[(c^byte)&255]^(c>>>8); return (c^0xFFFFFFFF)>>>0; }
function chunk(type,data){ const len=Buffer.alloc(4); len.writeUInt32BE(data.length); const body=Buffer.concat([Buffer.from(type),data]); const crc=Buffer.alloc(4); crc.writeUInt32BE(crc32(body)); return Buffer.concat([len,body,crc]); }
export function encodePNG(path, width, height, rgb, channels = 3) {
  if (channels !== 3 && channels !== 4) throw new Error('encode supports RGB/RGBA only');
  const stride = width * channels; const raw = Buffer.alloc(height * (1 + stride));
  for (let y = 0; y < height; y++) { raw[y*(1+stride)] = 0; Buffer.from(rgb.buffer, rgb.byteOffset + y*stride, stride).copy(raw, y*(1+stride)+1); }
  const comp = zlib.deflateSync(raw, { level: 9 });
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(width,0); ihdr.writeUInt32BE(height,4); ihdr[8]=8; ihdr[9]=channels===4?6:2;
  fs.mkdirSync(path.replace(/[\\/][^\\/]*$/, ''), { recursive: true });
  fs.writeFileSync(path, Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]), chunk('IHDR', ihdr), chunk('IDAT', comp), chunk('IEND', Buffer.alloc(0))]));
}
export function rgbAt(img, x, y) { const i = (y * img.width + x) * img.channels; return [img.data[i], img.data[i+1], img.data[i+2]]; }
export function setRGB(img, x, y, r, g, b) { const i = (y * img.width + x) * img.channels; img.data[i]=r; img.data[i+1]=g; img.data[i+2]=b; }
export function toRGB(img) { if (img.channels === 3) return img.data; const out = Buffer.alloc(img.width * img.height * 3); for (let i=0,j=0;i<img.data.length;i+=img.channels,j+=3){ out[j]=img.data[i]; out[j+1]=img.data[i+1]; out[j+2]=img.data[i+2]; } return out; }
export function hsv(r,g,b){ r/=255; g/=255; b/=255; const mx=Math.max(r,g,b), mn=Math.min(r,g,b), d=mx-mn; let h=0; if(d>0){ if(mx===r) h=((g-b)/d+(g<b?6:0))*60; else if(mx===g) h=((b-r)/d+2)*60; else h=((r-g)/d+4)*60; } return [h, mx===0?0:d/mx, mx]; }
export function hueDist(h, center){ const d = Math.abs(h - center) % 360; return d > 180 ? 360 - d : d; }
