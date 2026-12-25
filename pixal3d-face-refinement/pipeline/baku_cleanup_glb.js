// Cleanup one Pixal3D GLB -> cleaned GLB (full + 150k), .blend, stats
const name = fs.read('current.txt').trim();
const src = 'F:/AI/ComfyUI/ComfyUI_windows_portable/ComfyUI/output/3d/face_ref/' + name + '.glb';
const outDir = 'F:/jayhooncse/character-production/face-models/clean';
const prevDir = 'F:/jayhooncse/character-production/face-models/previews';
await ba.session.reset({width: 1024, height: 1024});
bpy.ops.import_scene.gltf({filepath: src});
const meshes = [...D.objects].filter(o => o.type === 'MESH');
if (!meshes.length) throw new Error('no mesh in ' + src);
const ob = meshes[0];
if (meshes.length > 1) { // join any extra meshes into the first
  bpy.ops.object.select_all({action: 'DESELECT'});
  for (const m of meshes) m.select_set(true);
  C.view_layer.objects.active = ob;
  bpy.ops.object.join();
}
bpy.ops.object.select_all({action: 'DESELECT'});
ob.select_set(true); C.view_layer.objects.active = ob;
bpy.ops.object.transform_apply({location: false, rotation: true, scale: true});
if (name.includes('profile')) { // rotate -90deg about Z: face the model toward -Y (front camera)
  for (const v of ob.data.vertices) { const x = v.co[0], y = v.co[1]; v.co[0] = y; v.co[1] = -x; }
  ob.data.update();
}
const before = {verts: ob.data.vertices.length, polys: ob.data.polygons.length};
// cleanup
bpy.ops.object.mode_set({mode: 'EDIT'});
bpy.ops.mesh.select_all({action: 'SELECT'});
bpy.ops.mesh.delete_loose({use_verts: true, use_edges: true, use_faces: false});
bpy.ops.mesh.remove_doubles({threshold: 0.00005});
bpy.ops.mesh.dissolve_degenerate({threshold: 0.00001});
bpy.ops.mesh.normals_make_consistent({inside: false});
bpy.ops.object.mode_set({mode: 'OBJECT'});
// smooth shading
const smooth = new Array(ob.data.polygons.length).fill(true);
ob.data.polygons.forEach((p) => { p.use_smooth = true; });
// normalize: centre XY, feet/base at Z=0, height 0.30 m
let mn = [1e9,1e9,1e9], mx = [-1e9,-1e9,-1e9];
for (const v of ob.data.vertices) { const c = v.co; for (let i=0;i<3;i++){ if (c[i]<mn[i]) mn[i]=c[i]; if (c[i]>mx[i]) mx[i]=c[i]; } }
const size = [mx[0]-mn[0], mx[1]-mn[1], mx[2]-mn[2]];
const s = 0.30 / size[2];
ob.location = [-(mn[0]+mx[0])/2*s, -(mn[1]+mx[1])/2*s, -mn[2]*s];
ob.scale = [s, s, s];
bpy.ops.object.transform_apply({location: true, rotation: false, scale: true});
const after = {verts: ob.data.vertices.length, polys: ob.data.polygons.length};
ob.name = 'Jay_' + name; ob.data.name = 'Jay_' + name;
bpy.ops.wm.save_as_mainfile({filepath: outDir + '/' + name + '.blend'});
bpy.ops.export_scene.gltf({filepath: outDir + '/' + name + '_clean.glb', export_format: 'GLB', use_selection: false, export_apply: true});
// decimated lightweight copy
const target = 150000;
const ratio = Math.min(1, target / Math.max(1, ob.data.polygons.length));
const dup = ob.copy(); dup.data = ob.data.copy(); C.scene.collection.objects.link(dup);
bpy.ops.object.select_all({action: 'DESELECT'}); dup.select_set(true); C.view_layer.objects.active = dup;
const mod = dup.modifiers.new('dec', 'DECIMATE'); mod.ratio = ratio; mod.decimate_type = 'COLLAPSE';
bpy.ops.object.modifier_apply({modifier: mod.name});
bpy.ops.export_scene.gltf({filepath: outDir + '/' + name + '_clean150k.glb', export_format: 'GLB', use_selection: true, export_apply: true});
const lowPolys = dup.data.polygons.length;
D.objects.remove(dup, {do_unlink: true});
// preview render of cleaned full model (workbench studio)
ob.select_set(true); C.view_layer.objects.active = ob;
const tgt = [0, 0, 0.15];
const sheet = await ba.render.contact_sheet({path: prevDir + '/' + name + '_clean.png', preset: 'workbench', tile_width: 480, tile_height: 480, views: [
  {label: 'front', location: [0, -0.62, 0.16], target: tgt, lens: 70},
  {label: '3q right', location: [0.38, -0.50, 0.18], target: tgt, lens: 70},
  {label: '3q left', location: [-0.38, -0.50, 0.18], target: tgt, lens: 70},
  {label: 'profile', location: [0.62, 0.0, 0.16], target: tgt, lens: 70}
]});
return {name, before, after, lowPolys, height_m: 0.30, preview: sheet.path || null};
