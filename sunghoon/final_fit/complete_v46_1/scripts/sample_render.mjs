import { decodePNG, hsv } from './pnglib.mjs';
const [p, x0,y0,x1,y1] = [process.argv[2], +process.argv[3],+process.argv[4],+process.argv[5],+process.argv[6]];
const img=decodePNG(p); const W=img.width,C=img.channels; const hist={}; let n=0,sr=0,sg=0,sb=0; const samples=[];
for(let y=y0;y<=y1;y++) for(let x=x0;x<=x1;x++){ const i=(y*W+x)*C; const r=img.data[i],g=img.data[i+1],b=img.data[i+2]; const [h,s,v]=hsv(r,g,b); sr+=r;sg+=g;sb+=b;n++; if(s>0.3&&v>0.15){ const k=Math.floor(h/10)*10; hist[k]=(hist[k]||0)+1; } if(samples.length<10&&s>0.5&&v>0.5) samples.push([x,y,r,g,b,Math.round(h),+s.toFixed(2),+v.toFixed(2)]); }
console.log(JSON.stringify({box:[x0,y0,x1,y1],n,mean:[Math.round(sr/n),Math.round(sg/n),Math.round(sb/n)],hist,samples}));
