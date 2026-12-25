const base = 'F:/jayhooncse/character-production';
await ba.session.reset({width: 900, height: 1200});
bpy.ops.import_scene.gltf({filepath: base + '/character-models/clean/jay_body_3view_00001_clean.glb'});
const body = [...D.objects].filter(o => o.type === 'MESH')[0];
bpy.ops.object.select_all({action: 'DESELECT'}); body.select_set(true); C.view_layer.objects.active = body;
bpy.ops.object.transform_apply({location: false, rotation: true, scale: true});
function cut(ob, loc, dims, label) {
  bpy.ops.object.select_all({action: 'DESELECT'});
  bpy.ops.mesh.primitive_cube_add({size: 1, location: loc});
  const cutter = C.view_layer.objects.active;
  cutter.name = label; cutter.scale = dims;
  bpy.ops.object.select_all({action: 'DESELECT'}); cutter.select_set(true); C.view_layer.objects.active = cutter;
  bpy.ops.object.transform_apply({location: false, rotation: false, scale: true});
  bpy.ops.object.select_all({action: 'DESELECT'}); ob.select_set(true); C.view_layer.objects.active = ob;
  const mod = ob.modifiers.new('cut', 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = cutter;
  bpy.ops.object.modifier_apply({modifier: mod.name});
  bpy.data.objects.remove(cutter, {do_unlink: true});
}
cut(body, [0, 0, 3.005], [4, 4, 3.0], 'cutUpper'); // cut at z=1.505: just above collar top, below old chin bottom
const beforeNames = new Set([...D.objects].map(o => o.name));
bpy.ops.import_scene.gltf({filepath: base + '/face-models/refined/jay_head_dark_refined.glb'});
const head = [...D.objects].find(o => !beforeNames.has(o.name) && o.type === 'MESH');
bpy.ops.object.select_all({action: 'DESELECT'}); head.select_set(true); C.view_layer.objects.active = head;
bpy.ops.object.transform_apply({location: false, rotation: true, scale: true});
cut(head, [0, 0, -1.385], [4, 4, 3.0], 'cutLower'); // remove bust below z=0.115 (just under chin)
const s = 1.58; // measured: match body original head height 0.29m & width 0.23m -> 0.178*1.58=0.281, 0.15*1.58=0.237
head.scale = [s, s, s]; head.location = [0, -0.004, 1.49 - 0.100 * s]; // neck base->1.49 (1.5cm inside collar 1.505); top ~1.806, chin ~1.525 // 1.5cm deeper into collar so rim hides open neck base // seat bust neck down into body collar (was floating ~4.5cm)
bpy.ops.object.select_all({action: 'DESELECT'}); head.select_set(true); C.view_layer.objects.active = head;
bpy.ops.object.transform_apply({location: true, rotation: false, scale: true});
bpy.ops.object.select_all({action: 'DESELECT'}); body.select_set(true); head.select_set(true); C.view_layer.objects.active = body;
bpy.ops.object.join();
body.name = 'Jay_full_refined_head'; body.data.name = 'Jay_full_refined_head';
C.scene.render.engine = 'BLENDER_EEVEE'; C.scene.eevee.taa_render_samples = 24; C.scene.view_settings.view_transform = 'Standard';
const w = D.worlds.new('W'); w.use_nodes = true; const bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = [0.55, 0.55, 0.55, 1]; bg.inputs[1].default_value = 0.5; C.scene.world = w;
function area(nm, loc, energy, size) { const l = D.lights.new(nm, 'AREA'); l.energy = energy; l.size = size; const o = D.objects.new(nm, l); C.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = Vector([0, 0, 1.1]).sub(Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o; }
area('Key', [-2.5, -3.5, 3.0], 600, 2.5); area('Fill', [3.0, -2.5, 1.5], 250, 3.0); area('Rim', [1.0, 3.0, 2.5], 350, 2.0);
bpy.ops.wm.save_as_mainfile({filepath: base + '/character-models/clean/jay_full_refined_head.blend'});
bpy.ops.export_scene.gltf({filepath: base + '/character-models/clean/jay_full_refined_head.glb', export_format: 'GLB', use_selection: false, export_apply: true});
const sheet = await ba.render.contact_sheet({path: base + '/character-models/previews/jay_full_refined_head.png', preset: 'scene', tile_width: 480, tile_height: 640, views: [
  {label: 'front', location: [0, -4.4, 1.0], target: [0, 0, 0.95], lens: 80},
  {label: 'bust', location: [0, -1.3, 1.62], target: [0, 0, 1.62], lens: 85},
  {label: '3q bust', location: [0.8, -1.05, 1.64], target: [0, 0, 1.62], lens: 85},
  {label: 'profile', location: [4.4, 0.0, 1.0], target: [0, 0, 0.95], lens: 80}
]});
return {polys: body.data.polygons.length, verts: body.data.vertices.length, preview: sheet.path || null};
