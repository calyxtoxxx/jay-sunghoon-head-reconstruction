const ob = D.objects.get('Body_TRELLIS2_Costume');
return {
  keys: Object.keys(ob.data),
  uv_layers: [...ob.data.uv_layers].map(u => ({name: u.name, active: u.active})) ,
  mats: ob.data.materials.map(m => m ? m.name : null),
  verts: ob.data.vertices.length,
  polys: ob.data.polygons.length,
  first_loop_uv: (() => { try { const l = ob.data.loops[0]; return {uv: l.uv ? [l.uv.x, l.uv.y] : null}; } catch(e){ return String(e); } })(),
  mesh_keys_sample: (() => { try { return Object.keys(ob.data).slice(0,40); } catch(e){ return String(e); } })(),
};
