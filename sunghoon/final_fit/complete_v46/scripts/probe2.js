const ob = D.objects.get('Body_TRELLIS2_Costume');
const me = ob.data;
const poly = me.polygons[0];
const u = me.uv_layers[0];
let uvLen = null; let uvErr = null;
try { uvLen = u.data.length; } catch(e) { uvErr = String(e); }
let firstUv = null;
try { firstUv = [u.data[0].uv.x, u.data[0].uv.y]; } catch(e) { uvErr = String(e); }
return { attrs: [...me.attributes].map(a => ({name: a.name, domain: a.domain, type: a.data_type})), poly_loop_start: poly.loop_start, uvLen, uvErr, firstUv, uv_keys: Object.keys(u) };
