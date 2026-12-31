const before = C.scene.objects.length;
bpy.ops.import_scene.gltf({ filepath: 'F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46/Sunghoon_Complete_V46.glb' });
let meshes = 0, skinVerts = null; const mats = new Set();
for (const o of C.scene.objects) { if (o.type === 'MESH') { meshes++; if (o.name.includes('Skin')) skinVerts = o.data.vertices.length; for (const m of o.data.materials) if (m) mats.add(m.name); } }
return { objects_before: before, objects_after: C.scene.objects.length, mesh_objects: meshes, skin_verts: skinVerts, materials: [...mats].slice(0, 20) };
