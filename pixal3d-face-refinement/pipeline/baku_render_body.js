const glb = 'F:/jayhooncse/character-production/character-models/clean/jay_body_3view_00001_clean.glb';
await ba.session.reset({width: 900, height: 1200});
bpy.ops.import_scene.gltf({filepath: glb});
C.scene.render.engine = 'BLENDER_EEVEE'; C.scene.eevee.taa_render_samples = 24; C.scene.view_settings.view_transform = 'Standard';
const w = D.worlds.new('W'); w.use_nodes = true; const bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = [0.55, 0.55, 0.55, 1]; bg.inputs[1].default_value = 0.5; C.scene.world = w;
function area(nm, loc, energy, size) { const l = D.lights.new(nm, 'AREA'); l.energy = energy; l.size = size; const o = D.objects.new(nm, l); C.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = Vector([0, 0, 1.0]).sub(Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o; }
area('Key', [-2.5, -3.5, 3.0], 600, 2.5); area('Fill', [3.0, -2.5, 1.5], 250, 3.0); area('Rim', [1.0, 3.0, 2.5], 350, 2.0);
const tgt = [0, 0, 0.95];
const sheet = await ba.render.contact_sheet({path: 'F:/jayhooncse/character-production/character-models/previews/jay_body_3view_00001_clean_tex.png', preset: 'scene', tile_width: 480, tile_height: 640, views: [
  {label: 'front', location: [0, -4.4, 1.0], target: tgt, lens: 80},
  {label: '3q right', location: [2.6, -3.6, 1.1], target: tgt, lens: 80},
  {label: '3q left', location: [-2.6, -3.6, 1.1], target: tgt, lens: 80},
  {label: 'profile', location: [4.4, 0.0, 1.0], target: tgt, lens: 80}
]});
return {path: sheet.path || null};