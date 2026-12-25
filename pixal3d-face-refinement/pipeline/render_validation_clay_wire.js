const repo = 'F:/jayhooncse/character-production/merge-work/pixal3d-face-refinement';
await ba.session.open({path: repo + '/models/jay_full_refined_head_bridge.blend'});
const clay = await ba.render.contact_sheet({path: repo + '/previews/validate_clay.png', preset: 'workbench', tile_width: 480, tile_height: 640, views: [
  {label: 'clay front', location: [0, -4.4, 1.0], target: [0, 0, 0.95], lens: 80},
  {label: 'clay 3q', location: [2.6, -3.6, 1.1], target: [0, 0, 0.95], lens: 80},
  {label: 'clay neck', location: [0.3, -0.55, 1.53], target: [0, 0, 1.51], lens: 90}
]});
const wire = await ba.render.contact_sheet({path: repo + '/previews/validate_wireframe_neck.png', preset: 'wireframe', tile_width: 520, tile_height: 520, views: [
  {label: 'wire neck front', location: [0, -0.62, 1.54], target: [0, 0, 1.52], lens: 90},
  {label: 'wire neck side', location: [0.62, 0, 1.54], target: [0, 0, 1.52], lens: 90}
]});
return {clay: clay.path, wire: wire.path};