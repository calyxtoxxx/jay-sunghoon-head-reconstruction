const base = 'F:/jayhooncse/character-production';
await ba.session.open({path: base + '/character-models/clean/jay_full_refined_head.blend'});
const s = await ba.render.contact_sheet({path: base + '/character-models/previews/inspect_merge_neck_clay.png', preset: 'workbench', tile_width: 520, tile_height: 520, views: [
  {label: 'neck front', location: [0, -0.42, 1.57], target: [0, 0, 1.56], lens: 90},
  {label: 'neck 3q', location: [0.28, -0.32, 1.58], target: [0, 0, 1.56], lens: 90},
  {label: 'neck side', location: [0.42, 0, 1.57], target: [0, 0, 1.56], lens: 90},
  {label: 'neck low', location: [0, -0.34, 1.46], target: [0, 0, 1.57], lens: 90}
]});
return {path: s.path};