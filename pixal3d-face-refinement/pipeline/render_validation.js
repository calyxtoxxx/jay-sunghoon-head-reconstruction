const repo = 'F:/jayhooncse/character-production/merge-work/pixal3d-face-refinement';
await ba.session.open({path: repo + '/models/jay_full_refined_head_bridge.blend'});
const pv = repo + '/previews';
const s1 = await ba.render.contact_sheet({path: pv + '/validate_color_views.png', preset: 'scene', tile_width: 480, tile_height: 640, views: [
  {label: 'front', location: [0, -4.4, 1.0], target: [0, 0, 0.95], lens: 80},
  {label: 'three-quarter', location: [2.6, -3.6, 1.1], target: [0, 0, 0.95], lens: 80},
  {label: 'side', location: [4.4, 0.0, 1.0], target: [0, 0, 0.95], lens: 80}
]});
const s2 = await ba.render.contact_sheet({path: pv + '/validate_neck_closeups.png', preset: 'scene', tile_width: 520, tile_height: 520, views: [
  {label: 'neck close-up front', location: [0, -0.62, 1.54], target: [0, 0, 1.52], lens: 90},
  {label: 'neck close-up side', location: [0.62, 0, 1.54], target: [0, 0, 1.52], lens: 90},
  {label: 'neck close-up 3q', location: [0.42, -0.45, 1.54], target: [0, 0, 1.52], lens: 90}
]});
return {a: s1.path || s1.result, b: s2.path || s2.result};