const glb = fs.read('current.txt').trim();
const name = glb.split('/').pop().replace('.glb','');
const base = 'F:/jayhooncse/character-production/face-models';
await ba.session.reset({width: 1024, height: 1024});
bpy.ops.import_scene.gltf({filepath: glb});
const objs = [...D.objects].filter(o => o.type === 'MESH');
C.scene.render.engine = 'BLENDER_EEVEE'; C.scene.eevee.taa_render_samples = 24; C.scene.view_settings.view_transform = 'Standard';
const w = D.worlds.new('StudioWorld'); w.use_nodes = true;
const bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = [0.55, 0.55, 0.55, 1]; bg.inputs[1].default_value = 0.45; C.scene.world = w;
function area(nm, loc, energy, size) {
  const l = D.lights.new(nm, 'AREA'); l.energy = energy; l.size = size; l.color = [1, 0.97, 0.94];
  const o = D.objects.new(nm, l); C.scene.collection.objects.link(o); o.location = loc;
  o.rotation_euler = Vector([0, 0, 0.15]).sub(Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o;
}
area('Key', [-0.45, -0.65, 0.45], 12, 0.6); area('Fill', [0.55, -0.45, 0.25], 5, 0.7); area('Rim', [0.15, 0.55, 0.45], 8, 0.5);
const tgt = [0, 0, 0.15];
const sheet = await ba.render.contact_sheet({path: base + '/previews_refined/' + name + '.png', preset: 'scene', tile_width: 512, tile_height: 512, views: [
  {label: 'front', location: [0, -0.62, 0.16], target: tgt, lens: 80},
  {label: '3q right', location: [0.38, -0.50, 0.18], target: tgt, lens: 80},
  {label: '3q left', location: [-0.38, -0.50, 0.18], target: tgt, lens: 80},
  {label: 'profile', location: [0.62, 0, 0.16], target: tgt, lens: 80}
]});
return {path: sheet.path || null};
