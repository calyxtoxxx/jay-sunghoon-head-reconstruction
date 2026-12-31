const img = D.images.get('Sunghoon_BaseColor_Graded.png');
const sz = [img.size[0], img.size[1]];
let px = null; let err = null;
try { px = img.pixels; } catch(e){ err = String(e); }
let sample = null;
if (px) { try { sample = [px[0], px[1], px[2], px[3], px[sz[0]], px[sz[0]+1]]; } catch(e){ err = String(e); } }
return { size: sz, err, sample, filepath: img.filepath, colorspace: img.colorspace_settings.name };
