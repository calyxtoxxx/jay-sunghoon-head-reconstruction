// Proper head-bust -> body integration: weld UV seams, plane cuts with capping, measured placement, boolean union.
const repo = 'F:/jayhooncse/character-production/merge-work/pixal3d-face-refinement';
const bodySrc = 'F:/jayhooncse/character-production/character-models/clean/jay_body_3view_00001_clean.glb';
const headSrc = repo + '/models/jay_head_dark_refined.glb';
// measured parameters (metres / glTF Y-up units)
const S = 1.40;                 // refined head height 0.178 m -> 0.249 m (13.8% of 1.80 m body, ~7.2 heads)
const TOP = 1.79;               // head top target
const CUT_HEAD_Y = 0.094;       // bust cut: neck just above its own T-shirt collar
const CUT_BODY_Z = 1.505;       // body cut: collar top / old chin split
const X_OFF = 0.009;            // body neck centre x (slab 1.495-1.506)
const Y_OFF = -0.0486;          // body neck centre depth - scaled bust neck centre depth
const Z_OFF = TOP - 0.30 * S;   // bust local z=0 -> world z
await ba.session.reset({width: 900, height: 1200});
bpy.ops.import_scene.gltf({filepath: bodySrc});
const body = [...D.objects].filter(o => o.type === 'MESH')[0];
body.name = 'Jay_body';
bpy.ops.object.select_all({action: 'DESELECT'}); body.select_set(true); C.view_layer.objects.active = body;
bpy.ops.object.transform_apply({location: false, rotation: true, scale: true});
// weld UV-seam duplicate vertices (UVs preserved per loop)
bpy.ops.object.mode_set({mode: 'EDIT'}); bpy.ops.mesh.select_all({action: 'SELECT'});
bpy.ops.mesh.remove_doubles({threshold: 0.00001});
// cut old head, cap the neck opening
bpy.ops.mesh.bisect({plane_co: [0, 0, CUT_BODY_Z], plane_no: [0, 0, 1], clear_outer: true, clear_inner: false, use_fill: true});
bpy.ops.object.mode_set({mode: 'OBJECT'});
const beforeNames = new Set([...D.objects].map(o => o.name));
bpy.ops.import_scene.gltf({filepath: headSrc});
const head = [...D.objects].find(o => !beforeNames.has(o.name) && o.type === 'MESH');
head.name = 'Jay_head_bust';
bpy.ops.object.select_all({action: 'DESELECT'}); head.select_set(true); C.view_layer.objects.active = head;
bpy.ops.object.transform_apply({location: false, rotation: true, scale: true});
// place: scale, offset, then cut below neck line and cap
head.scale = [S, S, S]; head.location = [X_OFF, Y_OFF, Z_OFF];
bpy.ops.object.transform_apply({location: true, rotation: false, scale: true});
const headCutZ = TOP + (CUT_HEAD_Y - 0.30) * S;
bpy.ops.object.mode_set({mode: 'EDIT'}); bpy.ops.mesh.select_all({action: 'SELECT'});
bpy.ops.mesh.remove_doubles({threshold: 0.00001});
bpy.ops.mesh.bisect({plane_co: [0, 0, headCutZ], plane_no: [0, 0, 1], clear_outer: false, clear_inner: true, use_fill: true});
bpy.ops.object.mode_set({mode: 'OBJECT'});
// boolean union
bpy.ops.object.select_all({action: 'DESELECT'}); body.select_set(true); C.view_layer.objects.active = body;
const mod = body.modifiers.new('union', 'BOOLEAN'); mod.operation = 'UNION'; mod.object = head; mod.solver = 'EXACT';
try { mod.use_self = false; mod.material_mode = 'TRANSFER'; } catch (e) {}
bpy.ops.object.modifier_apply({modifier: mod.name});
D.objects.remove(head, {do_unlink: true});
// post-union weld + normals
bpy.ops.object.select_all({action: 'DESELECT'}); body.select_set(true); C.view_layer.objects.active = body;
bpy.ops.object.mode_set({mode: 'EDIT'}); bpy.ops.mesh.select_all({action: 'SELECT'});
bpy.ops.mesh.remove_doubles({threshold: 0.00001});
bpy.ops.mesh.normals_make_consistent({inside: false});
bpy.ops.object.mode_set({mode: 'OBJECT'});
body.name = 'Jay_full_refined_head'; body.data.name = 'Jay_full_refined_head';
const stats = {bodyCutZ: CUT_BODY_Z, headCutZ, scale: S, top: TOP, xoff: X_OFF, yoff: Y_OFF, zoff: Z_OFF, polys: body.data.polygons.length, verts: body.data.vertices.length, mats: body.data.materials.map(m => m ? m.name : null)};
// studio lighting + save
C.scene.render.engine = 'BLENDER_EEVEE'; C.scene.eevee.taa_render_samples = 24; C.scene.view_settings.view_transform = 'Standard';
const w = D.worlds.new('StudioWorld'); w.use_nodes = true; const bg = w.node_tree.nodes.get('Background'); bg.inputs[0].default_value = [0.55,0.55,0.55,1]; bg.inputs[1].default_value = 0.5; C.scene.world = w;
function area(nm, loc, energy, size) { const l = D.lights.new(nm, 'AREA'); l.energy = energy; l.size = size; const o = D.objects.new(nm, l); C.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = Vector([0,0,1.1]).sub(Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o; }
area('Key', [-2.5, -3.5, 3.0], 600, 2.5); area('Fill', [3.0, -2.5, 1.5], 250, 3.0); area('Rim', [1.0, 3.0, 2.5], 350, 2.0);
bpy.ops.wm.save_as_mainfile({filepath: repo + '/models/jay_full_refined_head_boolean.blend'});
bpy.ops.export_scene.gltf({filepath: repo + '/models/jay_full_refined_head_boolean.glb', export_format: 'GLB', use_selection: false, export_apply: true});
return stats;
