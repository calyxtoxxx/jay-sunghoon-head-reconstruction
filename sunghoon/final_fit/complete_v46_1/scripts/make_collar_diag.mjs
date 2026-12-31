import { decodePNG, encodePNG } from './pnglib.mjs';
const base='F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_1/';
const img=decodePNG(base+'textures/Sunghoon_BaseColor_Graded_V46_1.png'); const W=img.width,H=img.height,C=img.channels;
for(let y=1310;y<=1367;y++) for(let x=614;x<=671;x++){ const i=(y*W+x)*C; img.data[i]=0; img.data[i+1]=255; img.data[i+2]=0; }
encodePNG(base+'audit/collar_uv_diagnostic_texture.png',W,H,img.data,C);
console.log('written');
