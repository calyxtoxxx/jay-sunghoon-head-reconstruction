function statsForRect(img, x0,y0,x1,y1, step) {
  const W=img.size[0], H=img.size[1], px=img.pixels;
  const ix0=Math.max(0,Math.floor(x0*W)), ix1=Math.min(W-1,Math.floor(x1*W)), iy0=Math.max(0,Math.floor(y0*H)), iy1=Math.min(H-1,Math.floor(y1*H));
  let n=0, sr=0,sg=0,sb=0, red=0, greenish=0, dark=0, bright=0;
  for(let y=iy0;y<=iy1;y+=step) for(let x=ix0;x<=ix1;x+=step){ const i=(y*W+x)*4; const r=px[i],g=px[i+1],b=px[i+2]; n++; sr+=r;sg+=g;sb+=b; if(r>0.55 && r>g+0.15 && r>b+0.15) red++; if(g>r && g>b && g>0.25) greenish++; if(r<0.25&&g<0.25&&b<0.25) dark++; if(r>0.85&&g>0.85&&b>0.85) bright++; }
  return { rect:[x0,y0,x1,y1], sampled:n, mean:[n?sr/n:0,n?sg/n:0,n?sb/n:0], pct_red: n?red/n:0, pct_greenish: n?greenish/n:0, pct_dark: n?dark/n:0, pct_bright: n?bright/n:0 };
}
function polyCentroid(ob, poly) { const me=ob.data; let sx=0,sy=0,sz=0; for(const vi of poly.vertices){ const p=ob.matrix_world.matmul(me.vertices[vi].co); sx+=p.x; sy+=p.y; sz+=p.z; } const k=poly.vertices.length; return [sx/k, sy/k, sz/k]; }
const body=D.objects.get('Body_TRELLIS2_Costume'); const uv=body.data.uv_layers[0].data;
const classes={};
function cls(x,y,z){ if(Math.abs(x)>0.22 && z>0.80 && z<1.50) return x>0?'sleeve_right':'sleeve_left'; if(z>1.05 && z<1.45 && y<-0.03) return 'chest_front'; if(z>1.05 && z<1.45 && y>0.03) return 'back_upper'; if(z>0.85 && z<1.10 && y<-0.02) return 'waist_front'; if(z>0.85 && z<1.10 && y>0.02) return 'waist_back'; if(z>0.30 && z<0.85) return 'lower_coat'; return 'other'; }
for(const poly of body.data.polygons){ const c=polyCentroid(body,poly); const k=cls(c[0],c[1],c[2]); if(!classes[k]) classes[k]={count:0, mnx:1,mny:1,mxx:0,mxy:0}; classes[k].count++; for(let i=0;i<poly.loop_total;i++){ const u=uv[poly.loop_start+i].uv; classes[k].mnx=Math.min(classes[k].mnx,u.x); classes[k].mny=Math.min(classes[k].mny,u.y); classes[k].mxx=Math.max(classes[k].mxx,u.x); classes[k].mxy=Math.max(classes[k].mxy,u.y); } }
const base=D.images.get('Sunghoon_BaseColor_Graded.png');
const regions={};
for(const [k,v] of Object.entries(classes)){ regions[k]={ polys:v.count, uv_rect:[v.mnx,v.mny,v.mxx,v.mxy], tex: statsForRect(base, v.mnx, v.mny, v.mxx, v.mxy, 4) }; }
const collar=D.objects.get('Collar_stand_V32_neckfix'); const cuv=collar.data.uv_layers[0].data; let cr={mnx:1,mny:1,mxx:0,mxy:0}; for(const d of cuv){ cr.mnx=Math.min(cr.mnx,d.uv.x); cr.mny=Math.min(cr.mny,d.uv.y); cr.mxx=Math.max(cr.mxx,d.uv.x); cr.mxy=Math.max(cr.mxy,d.uv.y); }
regions.collar={ uv_rect:[cr.mnx,cr.mny,cr.mxx,cr.mxy], tex: statsForRect(base, cr.mnx, cr.mny, cr.mxx, cr.mxy, 2), tex_neighbor: statsForRect(base, cr.mnx-0.02, cr.mny-0.02, cr.mxx+0.02, cr.mxy+0.02, 2) };
const skin=D.objects.get('Skin'); const suv=skin.data.uv_layers[0].data; let sr2={mnx:1,mny:1,mxx:0,mxy:0}; for(const d of suv){ sr2.mnx=Math.min(sr2.mnx,d.uv.x); sr2.mny=Math.min(sr2.mny,d.uv.y); sr2.mxx=Math.max(sr2.mxx,d.uv.x); sr2.mxy=Math.max(sr2.mxy,d.uv.y); }
regions.skin_uv_rect=[sr2.mnx,sr2.mny,sr2.mxx,sr2.mxy];
regions.skin_base = statsForRect(D.images.get('sunghoon_skin_v3.png'), sr2.mnx, sr2.mny, sr2.mxx, sr2.mxy, 4);
regions.skin_roughness_green = statsForRect(D.images.get('occlusion-roughness'), sr2.mnx, sr2.mny, sr2.mxx, sr2.mxy, 4);
fs.write('audit/regions.json', JSON.stringify(regions, null, 2));
return regions;
