const before = C.scene.objects.length;
bpy.ops.import_scene.gltf({ filepath: 'F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_1/Sunghoon_Complete_V46_1.glb' });
let meshes = 0, skinVerts = null, bodyVerts=null, sleeveFaces=null; const mats = new Set();
for (const o of C.scene.objects) { if (o.type === 'MESH') { meshes++; if (o.name.includes('Skin')) skinVerts = o.data.vertices.length; if (o.name.includes('Body_TRELLIS2_Costume')) { bodyVerts=o.data.vertices.length; sleeveFaces=o.data.polygons.filter(p=>p.material_index===1).length; } for (const m of o.data.materials) if (m) mats.add(m.name); } }
return { objects_before: before, objects_after: C.scene.objects.length, mesh_objects: meshes, skin_verts: skinVerts, body_verts: bodyVerts, sleeve_faces: sleeveFaces, materials: [...mats].slice(0, 30) };
