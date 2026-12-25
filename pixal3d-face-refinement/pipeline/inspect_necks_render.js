const base = 'F:/jayhooncse/character-production';
await ba.session.reset({width: 900, height: 900});
bpy.ops.import_scene.gltf({filepath: base + '/character-models/clean/jay_body_3view_00001_clean150k.glb'});
const s1 = await ba.render.contact_sheet({path: base + '/character-models/previews/inspect_body_neck.png', preset: 'workbench', tile_width: 450, tile_height: 550, views: [
  {label: 'body neck front', location: [0.02, -0.55, 1.60], target: [0.02, 0, 1.58], lens: 85},
  {label: 'body neck side', location: [0.55, 0.02, 1.60], target: [0.02, 0, 1.58], lens: 85}
]});
await ba.session.reset({width: 900, height: 900});
bpy.ops.import_scene.gltf({filepath: base + '/face-models/clean/jay_clay_front_00001_clean150k.glb'});
const s2 = await ba.render.contact_sheet({path: base + '/face-models/previews/inspect_bust_neck.png', preset: 'workbench', tile_width: 450, tile_height: 550, views: [
  {label: 'bust neck front', location: [0, -0.55, 0.10], target: [0, 0, 0.10], lens: 85},
  {label: 'bust neck side', location: [0.55, 0, 0.10], target: [0, 0, 0.10], lens: 85}
]});
return {a: s1.path, b: s2.path};