// Proper integration: weld UV seams, cut both solids along measured neck planes, bridge the two boundary loops into one continuous mesh.
const repo = 'F:/jayhooncse/character-production/merge-work/pixal3d-face-refinement';
const bodySrc = 'F:/jayhooncse/character-production/character-models/clean/jay_body_3view_00001_clean.glb';
const headSrc = repo + '/models/jay_head_dark_refined.glb';
const S = 1.40, TOP = 1.79, CUT_HEAD_Y = 0.094, CUT_BODY_Z = 1.505, X_OFF = 0.009, Y_OFF = -0.0486;
const Z_OFF = TOP - 0.30 * S;
const headCutZ = TOP + (CUT_HEAD_Y - 0.30) * S;
await ba.session.reset({width: 900, height: 1200});
bpy.ops.import_scene.gltf({filepath: bodySrc});
const body = [...D.objects].filter(o => o.type === 'MESH')[0]; body.name = 'Jay_body';
bpy.ops.object.select_all({action: 'DESELECT'}); body.select_set(true); C.view_layer.objects.active = body;
bpy.ops.object.transform_apply({location: false, rotation: true, scale: true});
bpy.ops.object.mode_set({mode: 'EDIT'}); bpy.ops.mesh.select_all({action: 'SELECT'});
bpy.ops.mesh.remove_doubles({threshold: 0.00001});
bpy.ops.mesh.bisect({plane_co: [0, 0, CUT_BODY_Z], plane_no: [0, 0, 1], clear_outer: true, clear_inner: false, use_fill: false});
bpy.ops.object.mode_set({mode: 'OBJECT'});
const beforeNames = new Set([...D.objects].map(o => o.name));
bpy.ops.import_scene.gltf({filepath: headSrc});
const head = [...D.objects].find(o => !beforeNames.has(o.name) && o.type === 'MESH'); head.name = 'Jay_head_bust';
bpy.ops.object.select_all({action: 'DESELECT'}); head.select_set(true); C.view_layer.objects.active = head;
bpy.ops.object.transform_apply({location: false, rotation: true, scale: true});
// transform head vertices directly in mesh data (object transforms proved unreliable here)
for (const v of head.data.vertices) { v.co.x = v.co.x * S + X_OFF; v.co.y = v.co.y * S + Y_OFF; v.co.z = v.co.z * S + Z_OFF; }
head.data.update();
bpy.ops.object.mode_set({mode: 'EDIT'}); bpy.ops.mesh.select_all({action: 'SELECT'});
bpy.ops.mesh.remove_doubles({threshold: 0.00001});
bpy.ops.mesh.bisect({plane_co: [0, 0, headCutZ], plane_no: [0, 0, 1], clear_outer: false, clear_inner: true, use_fill: false});
// bridge the two open loops before joining: join, then select non-manifold boundary edges and bridge
bpy.ops.object.mode_set({mode: 'OBJECT'});
bpy.ops.object.select_all({action: 'DESELECT'}); body.select_set(true); head.select_set(true); C.view_layer.objects.active = body;
bpy.ops.object.join();
bpy.ops.object.mode_set({mode: 'EDIT'});
bpy.ops.mesh.select_all({action: 'DESELECT'});
bpy.ops.mesh.select_non_manifold({extend: false, use_boundary: true, use_multi_face: false, use_non_contiguous: false, use_verts: false});
bpy.ops.object.mode_set({mode: 'OBJECT'});
// boundary edges are the currently selected ones; keep only the two neck/collar loops
const me = body.data;
const bnd = [];
for (const e of me.edges) if (e.select) bnd.push(e.index);
for (const v of me.vertices) v.select = false;
for (const e of me.edges) e.select = false;
let nSel = 0, nHead = 0, nCol = 0;
for (const ei of bnd) {
  const e = me.edges[ei];
  const a = me.vertices[e.vertices[0]].co, b = me.vertices[e.vertices[1]].co;
  const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, mz = (a.z + b.z) / 2;
  const nearHead = Math.abs(mz - headCutZ) < 0.03 && Math.abs(mx - X_OFF) < 0.075 && Math.abs(my - Y_OFF) < 0.10;
  const nearCollar = Math.abs(mz - CUT_BODY_Z) < 0.02 && Math.abs(mx - 0.01) < 0.13 && Math.abs(my - 0.0) < 0.10;
  if (nearHead || nearCollar) {
    e.select = true; me.vertices[e.vertices[0]].select = true; me.vertices[e.vertices[1]].select = true;
    if (nearHead) nHead++; if (nearCollar) nCol++; nSel++;
  }
}
bpy.ops.object.mode_set({mode: 'EDIT'});
const fBefore = body.data.polygons.length;
const bridged = bpy.ops.mesh.bridge_edge_loops({});
// cap any remaining open loops (strap cut, pinhole) so the mesh is closed
bpy.ops.mesh.select_all({action: 'DESELECT'});
bpy.ops.mesh.select_non_manifold({extend: false, use_boundary: true, use_multi_face: false, use_non_contiguous: false, use_verts: false});
const filled = bpy.ops.mesh.fill_holes({sides: 0});
bpy.ops.mesh.select_all({action: 'SELECT'});
bpy.ops.mesh.remove_doubles({threshold: 0.00001});
bpy.ops.mesh.normals_make_consistent({inside: false});
bpy.ops.object.mode_set({mode: 'OBJECT'});
// give the bridge faces a plain skin material (UVs on bridged faces are inherited/stretched)
const skinMat = D.materials.new('BridgeSkin'); skinMat.use_nodes = true;
const bsdf = skinMat.node_tree.nodes.get('Principled BSDF');
bsdf.inputs['Base Color'].default_value = [0.60, 0.47, 0.38, 1.0]; bsdf.inputs['Roughness'].default_value = 0.62;
body.data.materials.append(skinMat);
const newSlot = body.data.materials.length - 1;
let nNew = 0;
for (let i = fBefore; i < body.data.polygons.length; i++) { body.data.polygons[i].material_index = newSlot; nNew++; }
body.name = 'Jay_full_refined_head'; body.data.name = 'Jay_full_refined_head';
const hz = head ? 0 : 0;
const bb = body.data.vertices; let zmin = 1e9, zmax = -1e9; for (const v of bb) { if (v.co.z < zmin) zmin = v.co.z; if (v.co.z > zmax) zmax = v.co.z; }
const stats = {zmin, zmax, bridged: bridged ? bridged : null, polys: body.data.polygons.length, verts: body.data.vertices.length, mats: body.data.materials.map(m => m ? m.name : null), headCutZ, bridgeFaces: nNew, bndTotal: bnd.length, nSel, nHead, nCol};
C.scene.render.engine = 'BLENDER_EEVEE'; C.scene.eevee.taa_render_samples = 24; C.scene.view_settings.view_transform = 'Standard';
const w = D.worlds.new('StudioWorld'); w.use_nodes = true; const bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = [0.55,0.55,0.55,1]; bg.inputs[1].default_value = 0.5; C.scene.world = w;
function area(nm, loc, energy, size) { const l = D.lights.new(nm, 'AREA'); l.energy = energy; l.size = size; const o = D.objects.new(nm, l); C.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = Vector([0,0,1.1]).sub(Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o; }
area('Key', [-2.5, -3.5, 3.0], 600, 2.5); area('Fill', [3.0, -2.5, 1.5], 250, 3.0); area('Rim', [1.0, 3.0, 2.5], 350, 2.0);
bpy.ops.wm.save_as_mainfile({filepath: repo + '/models/jay_full_refined_head_bridge.blend'});
bpy.ops.export_scene.gltf({filepath: repo + '/models/jay_full_refined_head_bridge.glb', export_format: 'GLB', use_selection: false, export_apply: true});
return stats;
