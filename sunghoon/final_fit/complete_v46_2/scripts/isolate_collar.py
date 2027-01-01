#!/usr/bin/env python3
"""Reproduce V46.2 collar isolation through headless Blender 5.3 / Baku.

By default, copies the untouched V46.1 source into the output directory, runs
the deterministic UV transfer, saves the work blend and textures, and renders
validation views.  No source blend or source texture is opened for writing.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

DEFAULT_SOURCE = Path(r"F:\jhcse\jay-sunghoon-head-reconstruction\sunghoon\final_fit\complete_v46_1\Sunghoon_Complete_V46_1.blend")
DEFAULT_OUTPUT = Path(__file__).resolve().parent
WORK_NAME = "Sunghoon_Collar_V46_2_work.blend"

JS = r'''const ROOT = 'F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_2/work/collar';
const WORK = ROOT + '/Sunghoon_Collar_V46_2_work.blend';
const COLLAR = 'Collar_stand_V32_neckfix';
const ORIGINAL_UV = 'UVMap';
const NEW_UV = 'CollarUV_V46_2';
const PURPLE = 'MAT_Sunghoon_TRELLIS2_PBR';
const CREAM = 'Collar cream lining V32';
const FINAL_MAT = 'MAT_Sunghoon_Collar_V46_2';
const SIZE = 2048;
const skipRenders = (typeof params !== 'undefined' && params && params.skipRenders) === true;
const ob = D.objects.get(COLLAR);
if (!ob) throw new Error('Missing collar object');
const me = ob.data;
const originalPurple = D.materials.get(PURPLE);
const cream = D.materials.get(CREAM);
if (!originalPurple || !cream) throw new Error('Missing source materials');
if (me.uv_layers.get(NEW_UV)) throw new Error('Target UV already exists; start from a fresh V46.1 copy');

function hashInit(){return 2166136261;}
function hashNum(h,n){const q=Math.round(n*1000000000);h=Math.imul(h^(q&0xffffffff),16777619);h=Math.imul(h^((q/4294967296)&0xffffffff),16777619);return h>>>0;}
function hashStr(h,s){for(let i=0;i<s.length;i++)h=Math.imul(h^s.charCodeAt(i),16777619);return h>>>0;}
function captureIntegrity(){
  const objects={};
  for(const o of Array.from(D.objects).filter(o=>o.type==='MESH').sort((a,b)=>a.name<b.name?-1:1)){
    let h=hashInit();h=hashStr(h,o.name);
    for(const row of o.matrix_world)for(const n of row)h=hashNum(h,n);
    for(const v of o.data.vertices)for(const n of v.co)h=hashNum(h,n);
    for(const p of o.data.polygons){h=hashNum(h,p.material_index);for(const vi of p.vertices)h=hashNum(h,vi);}
    for(const layer of o.data.uv_layers){h=hashStr(h,layer.name);for(const d of layer.data){h=hashNum(h,d.uv.x);h=hashNum(h,d.uv.y);}}
    for(const m of o.data.materials)h=hashStr(h,m?.name||'');
    objects[o.name]={hash:h.toString(16).padStart(8,'0'),vertices:o.data.vertices.length,polygons:o.data.polygons.length,materials:Array.from(o.data.materials).map(m=>m?.name),uv_layers:Array.from(o.data.uv_layers).map(u=>u.name)};
  }
  const images={};
  for(const name of ['Sunghoon_BaseColor_Graded_V46_1.png','Image_1']){
    const im=D.images.get(name);const a=new Float32Array(im.size[0]*im.size[1]*4);im.pixels.foreach_get(a);let h=hashInit();for(const n of a)h=hashNum(h,n);images[name]={hash:h.toString(16).padStart(8,'0'),size:Array.from(im.size),packed:!!im.packed_file};
  }
  const nt=originalPurple.node_tree;
  const matGraph={nodes:Array.from(nt.nodes).map(n=>[n.name,n.bl_idname,n.image?.name||'',n.uv_map||'']),links:Array.from(nt.links).map(l=>[l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name])};
  return {objects,images,shared_purple_material:matGraph};
}
function geometrySnapshot(){
  return {object:ob.name,vertices:Array.from(me.vertices).map(v=>Array.from(v.co)),polygons:Array.from(me.polygons).map(p=>({vertices:Array.from(p.vertices),material_index:p.material_index})),matrix_world:Array.from(ob.matrix_world).map(r=>Array.from(r)),uv_layers:Array.from(me.uv_layers).map(u=>({name:u.name,active_render:u.active_render}))};
}
const views={
  front:{location:[0,-0.52,1.43],target:[0,0,1.392],lens:65,clip_start:0.01},
  threequarter:{location:[0.32,-0.42,1.46],target:[0,0,1.392],lens:65,clip_start:0.01},
  side:{location:[0.52,0,1.43],target:[0,0,1.392],lens:65,clip_start:0.01},
  rear:{location:[0,0.52,1.43],target:[0,0,1.392],lens:65,clip_start:0.01},
  transition:{location:[0.28,-0.48,1.35],target:[0,0,1.345],lens:55,clip_start:0.01}
};
async function renderSet(prefix){
  const paths={};
  for(const [name,view] of Object.entries(views)){
    const path=ROOT+'/validation/'+prefix+'_'+name+'.png';
    const r=await ba.render.frame({path,view,width:800,height:800,samples:48,attach:'none'});
    paths[name]=r.path;
  }
  return paths;
}
const beforeIntegrity=captureIntegrity();
const sourceGeometry=geometrySnapshot();
fs.write('source_scene_integrity.json',JSON.stringify(beforeIntegrity,null,2));
fs.write('source_collar_geometry.json',JSON.stringify(sourceGeometry));
const original=me.uv_layers.get(ORIGINAL_UV);
const originalUV=Array.from(original.data).map(d=>[d.uv.x,d.uv.y]);
let beforeRenderPaths={};
for(const name of Object.keys(views))beforeRenderPaths[name]=ROOT+'/validation/before_'+name+'.png';
if(!skipRenders && !Object.values(beforeRenderPaths).every(p=>fs.exists(p)))beforeRenderPaths=await renderSet('before');

const added=me.uv_layers.new({name:NEW_UV});
original.active_render=false;
added.active_render=true;
me.uv_layers.active_index=me.uv_layers.length-1;
const islands={
  purple_outer:{u0:0.01,v0:0.02,u1:0.66,v1:0.98},
  cream_inner:{u0:0.68,v0:0.02,u1:0.99,v1:0.58},
  purple_rim_bottom:{u0:0.68,v0:0.62,u1:0.99,v1:0.76},
  purple_rim_top:{u0:0.68,v0:0.80,u1:0.99,v1:0.94}
};
function setQuad(p,rect,i,level,levels){
  const lis=Array.from(p.loop_indices);
  if(lis.length!==4)throw new Error('Expected quad at face '+p.index);
  const u0=rect.u0+(rect.u1-rect.u0)*i/72;
  const u1=rect.u0+(rect.u1-rect.u0)*(i+1)/72;
  const v0=rect.v0+(rect.v1-rect.v0)*level/levels;
  const v1=rect.v0+(rect.v1-rect.v0)*(level+1)/levels;
  const coords=[[u0,v0],[u1,v0],[u1,v1],[u0,v1]];
  for(let k=0;k<4;k++)added.data[lis[k]].uv=coords[k];
}
for(const p of me.polygons){
  const f=p.index;
  if(f<504){const local=f;setQuad(p,islands.purple_outer,local%72,Math.floor(local/72),7);}
  else if(f<1008){const local=f-504;setQuad(p,islands.cream_inner,local%72,Math.floor(local/72),7);}
  else {const local=f-1008;setQuad(p,local<72?islands.purple_rim_bottom:islands.purple_rim_top,local%72,0,1);}
}
me.update();
for(let i=0;i<originalUV.length;i++){
  const d=original.data[i].uv;
  if(d.x!==originalUV[i][0]||d.y!==originalUV[i][1])throw new Error('Original UVMap changed');
}

if(C.object&&C.object.mode!=='OBJECT')bpy.ops.object.mode_set({mode:'OBJECT'});
bpy.ops.object.select_all({action:'DESELECT'});
ob.select_set(true);
C.view_layer.objects.active=ob;
C.scene.render.engine='CYCLES';
C.scene.render.bake.margin=16;
C.scene.render.bake.use_clear=true;
function makeBakeMaterial(name,source,target){
  const m=D.materials.new(name);m.use_nodes=true;
  const nt=m.node_tree;nt.nodes.clear();
  const uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map=ORIGINAL_UV;uv.location=[-600,0];
  const tex=nt.nodes.new('ShaderNodeTexImage');tex.image=source;tex.location=[-380,0];
  const emit=nt.nodes.new('ShaderNodeEmission');emit.location=[-120,0];emit.inputs.get('Strength').default_value=1;
  const out=nt.nodes.new('ShaderNodeOutputMaterial');out.location=[120,0];
  nt.links.new(uv.outputs.get('UV'),tex.inputs.get('Vector'));
  nt.links.new(tex.outputs.get('Color'),emit.inputs.get('Color'));
  nt.links.new(emit.outputs.get('Emission'),out.inputs.get('Surface'));
  const dest=nt.nodes.new('ShaderNodeTexImage');dest.name='BAKE_TARGET';dest.image=target;dest.location=[-360,-260];
  for(const n of nt.nodes)n.select=false;
  dest.select=true;nt.nodes.active=dest;
  return m;
}
function newImage(name,colorspace){
  const im=D.images.new(name,{width:SIZE,height:SIZE,alpha:false,float_buffer:false});
  im.colorspace_settings.name=colorspace;
  return im;
}
async function savePacked(im,filename){
  const path=ROOT+'/'+filename;
  await ba.image.save({image:im.name,path,raw:true,bit_depth:8});
  im.pack();im.filepath='//'+filename;
  return path;
}
function bakeTransfer(source,target,label){
  const a=makeBakeMaterial('TEMP_COLLAR_'+label+'_PURPLE',source,target);
  const b=makeBakeMaterial('TEMP_COLLAR_'+label+'_CREAM',source,target);
  me.materials[0]=a;me.materials[1]=b;
  bpy.ops.object.bake({type:'EMIT'});
  me.materials[0]=originalPurple;me.materials[1]=cream;
  D.materials.remove(a);D.materials.remove(b);
}
const base=newImage('Sunghoon_Collar_BaseColor_V46_2','sRGB');
bakeTransfer(D.images.get('Sunghoon_BaseColor_Graded_V46_1.png'),base,'BASE');
const basePath=await savePacked(base,'Sunghoon_Collar_BaseColor_V46_2.png');
const orm=newImage('Sunghoon_Collar_ORM_V46_2','Non-Color');
bakeTransfer(D.images.get('Image_1'),orm,'ORM');
const ormPath=await savePacked(orm,'Sunghoon_Collar_ORM_V46_2.png');

const finalMat=originalPurple.copy();finalMat.name=FINAL_MAT;
const nt=finalMat.node_tree;
nt.nodes.get('UV Map').uv_map=NEW_UV;
nt.nodes.get('Image Texture').image=base;
nt.nodes.get('Image Texture.001').image=orm;
me.materials[0]=finalMat;
me.materials[1]=cream;
me.uv_layers.active_index=me.uv_layers.length-1;
original.active_render=false;added.active_render=true;

const S=1024;
const pixels=new Float32Array(S*S*4);
for(let i=0;i<S*S;i++){pixels[i*4]=0.018;pixels[i*4+1]=0.022;pixels[i*4+2]=0.03;pixels[i*4+3]=1;}
function xy(uv){return [Math.round(uv.x*(S-1)),Math.round(uv.y*(S-1))];}
function px(x,y,c){if(x<0||y<0||x>=S||y>=S)return;const k=(y*S+x)*4;pixels[k]=c[0];pixels[k+1]=c[1];pixels[k+2]=c[2];pixels[k+3]=1;}
function line(a,b,c){let x0=a[0],y0=a[1];const x1=b[0],y1=b[1];const dx=Math.abs(x1-x0),sx=x0<x1?1:-1,dy=-Math.abs(y1-y0),sy=y0<y1?1:-1;let err=dx+dy;for(;;){px(x0,y0,c);if(x0===x1&&y0===y1)break;const e2=2*err;if(e2>=dy){err+=dy;x0+=sx;}if(e2<=dx){err+=dx;y0+=sy;}}}
for(const p of me.polygons){
  const q=Array.from(p.loop_indices).map(li=>xy(added.data[li].uv));
  const xs=q.map(v=>v[0]),ys=q.map(v=>v[1]);
  const c=p.material_index===0?[0.26,0.075,0.42]:[0.8,0.72,0.57];
  for(let y=Math.min(...ys);y<=Math.max(...ys);y++)for(let x=Math.min(...xs);x<=Math.max(...xs);x++)px(x,y,c);
}
for(const p of me.polygons){
  const q=Array.from(p.loop_indices).map(li=>xy(added.data[li].uv));
  for(let i=0;i<q.length;i++)line(q[i],q[(i+1)%q.length],[0.82,0.88,0.95]);
}
const inspection=D.images.new('CollarUV_V46_2_Inspection',{width:S,height:S,alpha:true,float_buffer:false});
inspection.pixels.foreach_set(pixels);
await ba.image.save({image:inspection.name,path:ROOT+'/CollarUV_V46_2_inspection.png',raw:true,bit_depth:8});
D.images.remove(inspection);

await ba.session.save({path:WORK});

const afterIntegrity=captureIntegrity();
const changedObjects=[];
for(const name of Object.keys(beforeIntegrity.objects)){
  if(name===COLLAR)continue;
  if(beforeIntegrity.objects[name].hash!==afterIntegrity.objects[name].hash)changedObjects.push(name);
}
const currentGeometry=geometrySnapshot();
const geometryExact=JSON.stringify(currentGeometry.vertices)===JSON.stringify(sourceGeometry.vertices)&&JSON.stringify(currentGeometry.polygons)===JSON.stringify(sourceGeometry.polygons)&&JSON.stringify(currentGeometry.matrix_world)===JSON.stringify(sourceGeometry.matrix_world);
let originalUVExact=originalUV.length===original.data.length;
for(let i=0;i<originalUV.length;i++){const d=original.data[i].uv;if(d.x!==originalUV[i][0]||d.y!==originalUV[i][1])originalUVExact=false;}
const sharedImagesUnchanged=Object.keys(beforeIntegrity.images).every(n=>beforeIntegrity.images[n].hash===afterIntegrity.images[n].hash);
const sharedMaterialUnchanged=JSON.stringify(beforeIntegrity.shared_purple_material)===JSON.stringify(afterIntegrity.shared_purple_material);
const faceIndices={};
for(const p of me.polygons){const n=me.materials[p.material_index].name;if(!faceIndices[n])faceIndices[n]=[];faceIndices[n].push(p.index);}
const uvBounds={};
for(const p of me.polygons){
  const n=me.materials[p.material_index].name;
  if(!uvBounds[n])uvBounds[n]={min:[Infinity,Infinity],max:[-Infinity,-Infinity]};
  const b=uvBounds[n];
  for(const li of p.loop_indices){const t=added.data[li].uv;b.min[0]=Math.min(b.min[0],t.x);b.min[1]=Math.min(b.min[1],t.y);b.max[0]=Math.max(b.max[0],t.x);b.max[1]=Math.max(b.max[1],t.y);}
}
let afterRenderPaths={};
for(const name of Object.keys(views))afterRenderPaths[name]=ROOT+'/validation/after_'+name+'.png';
if(!skipRenders){
  afterRenderPaths=await renderSet('after');
  await ba.render.contact_sheet({path:ROOT+'/validation/after_contact_sheet.png',images:Object.values(afterRenderPaths),tile_width:400,tile_height:400});
  await ba.render.contact_sheet({path:ROOT+'/validation/before_after_contact_sheet.png',images:[...Object.values(beforeRenderPaths),...Object.values(afterRenderPaths)],tile_width:320,tile_height:320});
}
const report={
  object:COLLAR,material:FINAL_MAT,uv_map:NEW_UV,resolution:[SIZE,SIZE],
  textures:{base_color:basePath,orm:ormPath,uv_inspection:ROOT+'/CollarUV_V46_2_inspection.png'},
  work_blend:WORK,face_counts:Object.fromEntries(Object.entries(faceIndices).map(([n,a])=>[n,a.length])),face_indices:faceIndices,
  uv_bounds:uvBounds,islands:islands,original_uv_coordinates_unchanged:originalUVExact,geometry_exact:geometryExact,
  shared_atlas_images_unchanged:sharedImagesUnchanged,shared_purple_material_unchanged:sharedMaterialUnchanged,
  non_collar_objects_unchanged:changedObjects.length===0,changed_non_collar_objects:changedObjects,
  body_unchanged:beforeIntegrity.objects['Body_TRELLIS2_Costume'].hash===afterIntegrity.objects['Body_TRELLIS2_Costume'].hash,
  validation_renders:{before:beforeRenderPaths,after:afterRenderPaths,contact_sheet:skipRenders?null:ROOT+'/validation/after_contact_sheet.png',before_after_contact_sheet:skipRenders?null:ROOT+'/validation/before_after_contact_sheet.png'}
};
fs.write('collar_isolation_report.json',JSON.stringify(report,null,2));
return {work_blend:WORK,material:FINAL_MAT,face_counts:report.face_counts,uv_bounds:uvBounds,geometry_exact:geometryExact,original_uv_coordinates_unchanged:originalUVExact,shared_atlas_images_unchanged:sharedImagesUnchanged,shared_purple_material_unchanged:sharedMaterialUnchanged,non_collar_objects_unchanged:report.non_collar_objects_unchanged,changed_non_collar_objects:changedObjects,validation_renders:report.validation_renders};'''

def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--session", default="v462-collar")
    parser.add_argument("--no-copy", action="store_true", help="Use the existing scratch work copy")
    parser.add_argument("--skip-renders", action="store_true")
    args = parser.parse_args()
    source = args.source.resolve()
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "validation").mkdir(exist_ok=True)
    work = out / WORK_NAME
    if source == work.resolve():
        raise RuntimeError("Refusing to use the source blend as the work output")
    source_hash_before = sha256(source)
    if not args.no_copy:
        shutil.copyfile(source, work)
    if not work.exists():
        raise FileNotFoundError(work)
    runtime = out / "_isolate_collar_runtime.js"
    runtime.write_text(JS, encoding="utf-8")
    ba = shutil.which("ba") or shutil.which("ba.cmd")
    if not ba:
        raise FileNotFoundError("ba CLI not found on PATH")
    command = [ba, "--session", args.session, "script", str(runtime),
               "--timeout_ms", "600000", "--root", str(out),
               "--params", json.dumps({"skipRenders": args.skip_renders})]
    subprocess.run(command, cwd=out, check=True, shell=(os.name == "nt"))
    source_hash_after = sha256(source)
    if source_hash_after != source_hash_before:
        raise RuntimeError("Source blend hash changed")
    receipt = {"source": str(source), "source_sha256_before": source_hash_before,
               "source_sha256_after": source_hash_after, "work_blend": str(work),
               "baku_session": args.session}
    (out / "reproduction_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
