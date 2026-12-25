const base = 'F:/jayhooncse/character-production';
await ba.session.reset({width: 900, height: 900});
bpy.ops.import_scene.gltf({filepath: base + '/character-models/clean/jay_body_3view_00001_clean150k.glb'});
const s = await ba.render.contact_sheet({path: base + '/character-models/previews/inspect_body_collar.png', preset: 'workbench', tile_width: 450, tile_height: 450, views: [
  {label: 'body front z1.47', location: [0, -0.60, 1.47], target: [0, 0, 1.47], lens: 85},
  {label: 'body side z1.47', location: [0.60, 0, 1.47], target: [0, 0, 1.47], lens: 85}
]});
return {path: s.path};