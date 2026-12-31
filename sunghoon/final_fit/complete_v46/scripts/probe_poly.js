const ob = D.objects.get('Body_TRELLIS2_Costume');
const p = ob.data.polygons[0];
let verts = null; try { verts = [...p.vertices]; } catch(e){ verts = String(e); }
return { loop_start: p.loop_start, loop_total: p.loop_total, verts, normal: p.normal ? [p.normal.x,p.normal.y,p.normal.z] : null, material_index: p.material_index };
