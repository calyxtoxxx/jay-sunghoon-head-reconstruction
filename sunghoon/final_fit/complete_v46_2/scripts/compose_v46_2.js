const P=typeof params!=='undefined'&&params?params:{};
const ROOT=P.root||'F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_2';
const cams=JSON.parse(fs.read(ROOT+'/renders/cameras.json'));
const made=[];
async function sheet(name,images,labels,cols=2,tw=600,th=600,title=null){
  const path=ROOT+'/renders/'+name;
  await ba.render.contact_sheet({path,images,labels,cols,tile_width:tw,tile_height:th,title:title||undefined,label_position:'above'});
  made.push(path);
}
for(const [key,v] of Object.entries(cams.views)){
  await sheet('comparisons/'+key+'.png',[ROOT+'/work/baseline_v46_1/'+v.file,ROOT+'/renders/v46_2/'+v.file],['V46.1 baseline','V46.2'],2,600,600,key+' : V46.1 left / V46.2 right');
}
const groups={
 full_body:['full_body_front','full_body_left','full_body_right','full_body_back','full_body_threequarter'],
 sleeves:['sleeve_left_front','sleeve_left_rear','sleeve_right_front','sleeve_right_rear'],
 coat:['coat_chest_embroidery','coat_front_mantle','coat_front_lower_panels','coat_rear_mantle','coat_rear_decorative_panels'],
 collar:['collar_front','collar_threequarter','collar_side','collar_rear'],
 face:['face_front','face_threequarter']
};
for(const [name,keys] of Object.entries(groups))await sheet('comparison_'+name+'.png',keys.map(k=>ROOT+'/renders/comparisons/'+k+'.png'),keys,2,900,450,'V46.2 '+name+' comparison review');
for(const [key,v] of Object.entries(cams.views)){
  await sheet('isolated_comparisons/'+key+'.png',[ROOT+'/renders/v46_1_current/'+v.file,ROOT+'/renders/v46_2/'+v.file],['V46.1 current re-render','V46.2'],2,600,600,key+' : current V46.1 left / V46.2 right');
}
for(const [name,keys] of Object.entries(groups))await sheet('isolated_comparison_'+name+'.png',keys.map(k=>ROOT+'/renders/isolated_comparisons/'+k+'.png'),keys,2,900,450,'V46.2 '+name+' isolated current-V46.1 comparison');
await sheet('uv/sleeve_uv_review.png',[ROOT+'/renders/uv/SleeveUV_V46_2_layout.png',ROOT+'/masks/sleeve_defect_mask.png',ROOT+'/textures/Sunghoon_Sleeve_BaseColor_V46_2.png',ROOT+'/textures/Sunghoon_Sleeve_ORM_V46_2.png'],['SleeveUV V46.2 layout','Defect mask','Repaired base colour','ORM'],2,640,640,'Sleeve UV / defect / repaired texture');
await sheet('uv/coat_uv_review.png',[ROOT+'/renders/uv/coat_regions_atlas_overlay.png',ROOT+'/renders/uv/coat_embroidery_protection.png',ROOT+'/renders/uv/coat_damage_map.png',ROOT+'/textures/Sunghoon_BaseColor_CoatRepaired_V46_2.png'],['Coat UV regions','Embroidery protection','Damage map','Repaired coat atlas'],2,640,640,'Coat UV masks and embroidery protection');
await sheet('uv/collar_uv_review.png',[ROOT+'/renders/uv/CollarUV_V46_2_inspection.png',ROOT+'/textures/Sunghoon_Collar_BaseColor_V46_2.png',ROOT+'/textures/Sunghoon_Collar_ORM_V46_2.png'],['CollarUV inspection','Collar base colour','Collar ORM'],3,512,512,'Collar UV inspection');
const review=['full_body_front','sleeve_left_front','sleeve_right_front','coat_chest_embroidery','collar_front','face_front'];
await sheet('final_material_review.png',review.map(k=>ROOT+'/renders/comparisons/'+k+'.png'),review,2,900,450,'V46.2 final material review - supplied V46.1 baseline left / V46.2 right');
await sheet('final_material_isolated_review.png',review.map(k=>ROOT+'/renders/isolated_comparisons/'+k+'.png'),review,2,900,450,'V46.2 final isolated review - current V46.1 left / V46.2 right');
await sheet('v46_2_contact_sheet.png',Object.values(cams.views).map(v=>ROOT+'/renders/v46_2/'+v.file),Object.keys(cams.views),4,360,360,'V46.2 final 20-view render set');
await sheet('glb_reimport_review.png',review.map(k=>ROOT+'/renders/glb_reimport/'+cams.views[k].file),review.map(k=>'GLB '+k),3,450,450,'GLB fresh re-import appearance');
return {sheets:made};