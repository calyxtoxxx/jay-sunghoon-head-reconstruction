import { decodePNG, hsv } from './pnglib.mjs';
const p='F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_1/textures/source/Sunghoon_BaseColor_Graded_packed.png';
const img=decodePNG(p); const W=img.width,H=img.height,C=img.channels;
function stats(x0,x1,y0,y1,label){ let n=0,sr=0,sg=0,sb=0; let green=0,purple=0,dark=0; for(let y=y0;y<=y1;y++) for(let x=x0;x<=x1;x++){ const i=(y*W+x)*C; const r=img.data[i],g=img.data[i+1],b=img.data[i+2]; const [h,s,v]=hsv(r,g,b); n++;sr+=r;sg+=g;sb+=b; if(g>60&&g>r*0.8&&g>b*1.1) green++; if(h>=280&&h<360&&s>0.3&&v>0.1) purple++; if(v<0.2) dark++; } console.log(label,{x0,x1,y0,y1,n,mean:[Math.round(sr/n),Math.round(sg/n),Math.round(sb/n)],green,purple,dark}); }
stats(618,667,1314,1363,'collar rect');
stats(600,685,1300,1380,'padded');
stats(560,720,1290,1390,'outer');
