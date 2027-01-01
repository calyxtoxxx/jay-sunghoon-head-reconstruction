const P = typeof params !== 'undefined' && params ? params : {};
const ROOT = P.root || 'F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_2';
let mode = P.mode || 'master';
let resume = P.resume === true;
// PowerShell external-argument quoting is unreliable across hosts; a mode file
// keeps the orchestrator dependency-free.
const modeFile = ROOT + '/work/final_build/render_mode.json';
if(!P.mode && fs.exists(modeFile)){ const mf = JSON.parse(fs.read(modeFile)); mode = mf.mode || 'master'; if(mf.resume === true) resume = true; }
const master = ROOT + '/Sunghoon_Complete_V46_2.blend';
const openPath = mode === 'source' ? ROOT + '/../complete_v46_1/Sunghoon_Complete_V46_1.blend' : master;
await ba.session.open({path:openPath});
if(mode === 'glb'){
  for(const ob of Array.from(C.scene.objects)){
    if(!['CAMERA','LIGHT'].includes(ob.type)) D.objects.remove(ob,{do_unlink:true});
  }
  for(const me of Array.from(D.meshes)) if(me.users===0) D.meshes.remove(me);
  for(const mat of Array.from(D.materials)) D.materials.remove(mat);
  bpy.ops.import_scene.gltf({filepath:ROOT+'/Sunghoon_Complete_V46_2.glb'});
}
const cams=JSON.parse(fs.read(ROOT+'/renders/cameras.json'));
const rs=cams.render_settings, sc=C.scene;
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=rs.samples;
sc.cycles.use_denoising=rs.use_denoising;
sc.render.resolution_x=rs.width; sc.render.resolution_y=rs.height;
sc.render.resolution_percentage=rs.resolution_percentage;
sc.render.film_transparent=false; sc.render.image_settings.file_format='PNG';
sc.render.image_settings.color_mode=rs.color_mode; sc.render.image_settings.color_depth=rs.color_depth;
sc.view_settings.view_transform=rs.view_transform; sc.view_settings.look=rs.look;
sc.view_settings.exposure=rs.exposure; sc.view_settings.gamma=rs.gamma; sc.frame_set(rs.frame);
const glbViews=new Set(['full_body_front','sleeve_left_front','sleeve_right_front','coat_chest_embroidery','collar_front','face_front']);
const outRoot = mode === 'glb' ? '/renders/glb_reimport/' : mode === 'source' ? '/renders/v46_1_current/' : '/renders/v46_2/';
const results=[];
for(const [key,v] of Object.entries(cams.views)){
  if(mode==='glb'&&!glbViews.has(key))continue;
  const out=ROOT+outRoot+v.file;
  if(resume && fs.exists(out)){ results.push({view:key,file:v.file,path:out,resumed:true}); continue; }
  const opts={path:out,attach:'none',frame:rs.frame};
  if(v.camera_source==='saved')opts.camera=v.camera;else opts.view=v.view;
  const r=await ba.render.frame(opts);
  results.push({view:key,file:v.file,path:r.path,width:r.width,height:r.height,engine:r.engine,device:r.device,samples:r.samples,mean_luma:r.stats?.mean_luma,warnings:r.warnings||[]});
}
fs.write(ROOT+'/audit/render_manifest_'+(mode==='glb'?'glb':mode==='source'?'source_v46_1':'master')+'.json',JSON.stringify({mode,cameras:'renders/cameras.json',settings:rs,renders:results},null,2));
return {mode,count:results.length,renders:results.map(r=>({view:r.view,path:r.path,mean_luma:r.mean_luma,warnings:r.warnings}))};