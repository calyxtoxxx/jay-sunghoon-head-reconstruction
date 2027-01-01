# V46.2 Stage Four — deterministic royal-coat region isolation from the frozen V46.1 blend.
# Usage:
#   blender -b <source.blend> --python isolate_coat_regions.py -- --out <output_dir>
# or pass --blend.  This script reads geometry/UVs/textures and writes masks only.
import bpy, os, sys, json, argparse
import numpy as np
from mathutils.bvhtree import BVHTree
import OpenImageIO as oiio

BLEND_DEFAULT = r"F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_1/Sunghoon_Complete_V46_1.blend"
OUT_DEFAULT = r"F:/jhcse/jay-sunghoon-head-reconstruction/sunghoon/final_fit/complete_v46_2/work/coat"
OBJECT_NAME = "Body_TRELLIS2_Costume"
UV_NAME = "UVMap"
ATLAS_SIZE = (2048, 2048)

# Mantle-to-front/rear lower boundary, fitted to the visible gold trim in the V46.1 blend.
# Absolute |world x| in metres -> world z.
MANTLE_XP = np.array([0.000, 0.020, 0.040, 0.060, 0.080, 0.100, 0.120, 0.140, 0.160], dtype=np.float64)
MANTLE_ZP = np.array([1.222, 1.223, 1.228, 1.240, 1.249, 1.257, 1.264, 1.272, 1.283], dtype=np.float64)
BELT_Z_BOTTOM = 0.988
BELT_Z_TOP = 1.044
LOWER_SKIRT_Z_MIN = 0.772

GROUPS = [
    (1, "COAT_FRONT_PANEL_V462"),
    (2, "COAT_SHOULDER_MANTLE_V462"),
    (3, "COAT_REAR_PANEL_V462"),
    (4, "COAT_LOWER_PANEL_V462"),
    (5, "COAT_WAIST_DECORATION_V462"),
]
EXCLUDED = {6: "SLEEVE_MATERIAL_FACES", 7: "SEPARATE_HAND_COMPONENT", 8: "PANTS_BOOTS_BODY"}
COLORS = {
    "COAT_FRONT_PANEL_V462": np.array([0.10, 0.90, 0.30], dtype=np.float32),
    "COAT_SHOULDER_MANTLE_V462": np.array([1.00, 0.82, 0.10], dtype=np.float32),
    "COAT_REAR_PANEL_V462": np.array([0.20, 0.45, 1.00], dtype=np.float32),
    "COAT_LOWER_PANEL_V462": np.array([1.00, 0.25, 0.15], dtype=np.float32),
    "COAT_WAIST_DECORATION_V462": np.array([0.70, 0.25, 1.00], dtype=np.float32),
}
GOLD_H = (28.0, 65.0)
GOLD_S = 0.20
GOLD_V = 0.25

def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--")+1:] if "--" in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", default=BLEND_DEFAULT)
    ap.add_argument("--out", default=OUT_DEFAULT)
    return ap.parse_args(argv)

def open_blend_if_needed(path):
    current = bpy.context.blend_data.filepath
    if current and os.path.abspath(current) == os.path.abspath(path):
        return
    bpy.ops.wm.open_mainfile(filepath=path)

def get_face_arrays(ob):
    me = ob.data
    nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons)
    if nf == 0 or nl != 3*nf:
        raise RuntimeError(f"Expected triangulated mesh with 3 loops per face: {nf=} {nl=}")
    co = np.empty(nv*3, dtype=np.float64)
    me.vertices.foreach_get("co", co)
    co = co.reshape(nv,3).astype(np.float64)
    M = np.array(ob.matrix_world, dtype=np.float64)
    co = co @ M[:3,:3].T + M[:3,3]
    tri = np.empty(nl, dtype=np.int32)
    me.loops.foreach_get("vertex_index", tri)
    tri = tri.reshape(nf,3).astype(np.int32)
    mi = np.empty(nf, dtype=np.int32)
    me.polygons.foreach_get("material_index", mi)
    uv_layer = next((x for x in me.uv_layers if x.name == UV_NAME), None)
    if uv_layer is None:
        uv_layer = me.uv_layers.active
    if uv_layer is None:
        raise RuntimeError("No UV layer")
    uva = np.empty(nl*2, dtype=np.float64)
    uv_layer.data.foreach_get("uv", uva)
    uvs = uva.reshape(nf,3,2).astype(np.float64)
    return co, tri, mi, uvs, uv_layer.name

def edge_component_faces(mask, tri):
    """Return a boolean marking the largest component joined through shared triangle edges."""
    sel = np.where(mask)[0]
    if not len(sel): return np.zeros(len(tri), dtype=bool)
    parent = np.arange(len(sel), dtype=np.int32)
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    def union(a,b):
        a,b = find(a),find(b)
        if a != b: parent[b] = a
    edge_owner = {}
    for local,f in enumerate(sel):
        t = tri[f]
        for a,b in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0])):
            key = (min(a,b),max(a,b))
            if key in edge_owner: union(local, edge_owner[key])
            else: edge_owner[key] = local
    roots = np.array([find(i) for i in range(len(sel))], dtype=np.int32)
    sizes = np.bincount(roots)
    best_root = roots[np.argmax(sizes)]
    out = np.zeros(len(tri), dtype=bool)
    out[sel[roots == best_root]] = True
    return out

def classifiable_body_faces(co, tri, mi):
    slot0 = mi == 0
    main = edge_component_faces(slot0, tri)
    other_slot0 = slot0 & ~main
    sleeve = mi == 1
    return main, other_slot0, sleeve

def radially_hidden_faces(co, tri, main, lower_mask):
    """Faces under another main-body shell when viewed outward in XY (separates skirt from hidden pants)."""
    V = co[tri]
    C = V.mean(1)
    dirs = np.column_stack([C[:,0], C[:,1], np.zeros(len(C))])
    dirs /= np.maximum(np.linalg.norm(dirs, axis=1, keepdims=True), 1e-12)
    bvh = BVHTree.FromPolygons(co.tolist(), tri[main].tolist())
    hidden = np.zeros(len(tri), dtype=bool)
    for f in np.where(lower_mask)[0]:
        hit = bvh.ray_cast(C[f] + dirs[f]*0.0012, dirs[f], 0.14)
        if hit[0] is not None: hidden[f] = True
    return hidden

def make_labels(co, tri, mi):
    V = co[tri]
    C = V.mean(1)
    main, hand, sleeve = classifiable_body_faces(co, tri, mi)
    lower_candidate = main & (C[:,2] < BELT_Z_BOTTOM)
    hidden = radially_hidden_faces(co, tri, main, lower_candidate)
    labels = np.zeros(len(tri), dtype=np.uint8)
    labels[sleeve] = 6
    labels[hand] = 7
    labels[main & (C[:,2] >= BELT_Z_BOTTOM) & (C[:,2] <= BELT_Z_TOP)] = 5
    # Mantle curves, front and rear use the same fitted trim curve.
    mantle_z = np.interp(np.abs(C[:,0]), MANTLE_XP, MANTLE_ZP)
    front = C[:,1] < 0.0
    mantle = main & (C[:,2] >= mantle_z)
    labels[mantle] = 2
    # Above-belt main panels below the mantle trim.
    upper_panel = main & (labels == 0) & (C[:,2] >= BELT_Z_TOP)
    labels[upper_panel & front] = 1
    labels[upper_panel & ~front] = 3
    # Lower outer skirt shell: radially visible and above hem/underside transition.
    skirt = main & lower_candidate & (~hidden) & (C[:,2] > LOWER_SKIRT_Z_MIN)
    labels[skirt & (labels == 0)] = 4
    labels[main & (labels == 0)] = 8
    return labels, hidden

def atlas_rgb(path):
    buf = oiio.ImageBuf(path)
    if buf.has_error: raise RuntimeError(f"Could not read atlas {path}: {buf.geterror()}")
    arr = buf.get_pixels(oiio.FLOAT)
    if arr.ndim != 3 or arr.shape[2] < 3: raise RuntimeError(f"Unexpected atlas pixel shape {arr.shape}")
    return arr[...,:3].astype(np.float32), buf.spec().width, buf.spec().height

def rgb_to_hsv(rgb):
    r,g,b = rgb[...,0],rgb[...,1],rgb[...,2]
    mx = rgb.max(2); mn = rgb.min(2); diff = mx-mn
    s = np.divide(diff, mx, out=np.zeros_like(mx), where=mx>1e-6)
    h = np.zeros_like(mx)
    valid = diff > 1e-6
    rm = (mx == r) & valid; gm = (mx == g) & valid & ~rm; bm = (mx == b) & valid & ~rm & ~gm
    h[rm] = np.mod((g[rm]-b[rm])/diff[rm], 6.0)
    h[gm] = (b[gm]-r[gm])/diff[gm] + 2.0
    h[bm] = (r[bm]-g[bm])/diff[bm] + 4.0
    h *= 60.0
    return h,s,mx

def raster_uv_faces(uv, face_ids, W, H, out=None):
    if out is None: out = np.zeros((H,W), dtype=bool)
    P = np.stack([uv[face_ids,:,0]*W, (1.0-uv[face_ids,:,1])*H], axis=2).astype(np.float64)
    for p in P:
        x0=max(0,int(np.floor(p[:,0].min()))); x1=min(W-1,int(np.ceil(p[:,0].max())))
        y0=max(0,int(np.floor(p[:,1].min()))); y1=min(H-1,int(np.ceil(p[:,1].max())))
        if x1<x0 or y1<y0: continue
        a,b,c = p
        den = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1])
        if abs(den) < 1e-12: continue
        xs=np.arange(x0,x1+1,dtype=np.float64)+0.5; ys=np.arange(y0,y1+1,dtype=np.float64)+0.5
        X,Y=np.meshgrid(xs,ys)
        w0=((b[1]-c[1])*(X-c[0])+(c[0]-b[0])*(Y-c[1]))/den
        w1=((c[1]-a[1])*(X-c[0])+(a[0]-c[0])*(Y-c[1]))/den
        w2=1.0-w0-w1
        inside=(w0>=-1e-5)&(w1>=-1e-5)&(w2>=-1e-5)
        if inside.any(): out[y0:y1+1,x0:x1+1] |= inside
    return out

def save_rgb(path, arr):
    h,w,_ = arr.shape
    out = oiio.ImageBuf(oiio.ImageSpec(w,h,3,oiio.UINT8))
    out.set_pixels(oiio.ROI(0,w,0,h,0,1,0,3), np.clip(arr*255.0+0.5, 0.0, 255.0).astype(np.uint8))
    if out.has_error: raise RuntimeError(f"Could not write {path}: {out.geterror()}")
    out.write(path)

def save_mask(path, mask):
    rgb = np.repeat(mask[...,None].astype(np.float32), 3, axis=2)
    save_rgb(path, rgb)

def mask_edge(mask):
    er = mask.copy()
    for dx,dy in ((-1,0),(1,0),(0,-1),(0,1)):
        sh = np.zeros_like(mask)
        ys0,ys1 = max(0,dy), min(mask.shape[0],mask.shape[0]+dy)
        xs0,xs1 = max(0,dx), min(mask.shape[1],mask.shape[1]+dx)
        # simple valid shifted AND
        src=mask[max(0,-dy):mask.shape[0]-max(0,dy), max(0,-dx):mask.shape[1]-max(0,dx)]
        sh[max(0,dy):mask.shape[0]-max(0,-dy), max(0,dx):mask.shape[1]-max(0,-dx)] = src
        er &= sh
    return mask & ~er

def region_overlay(path, atlas, layers, border=False):
    ov = atlas * 0.22
    for mask,color in layers:
        ov[mask] = atlas[mask]*0.28 + color[None,:]*0.70
    if border:
        allmask = np.zeros_like(layers[0][0], dtype=bool)
        for m,_ in layers: allmask |= m
        ov[mask_edge(allmask)] = [1,1,1]
    save_rgb(path, ov)

def main():
    args = parse_args()
    os.makedirs(args.out, exist_ok=True)
    open_blend_if_needed(args.blend)
    ob = bpy.data.objects.get(OBJECT_NAME)
    if ob is None: raise RuntimeError(f"Missing object {OBJECT_NAME}")
    co,tri,mi,uvs,uv_name = get_face_arrays(ob)
    labels,hidden = make_labels(co,tri,mi)
    V=co[tri]; C=V.mean(1)

    # Find the slot-0 base-color image (the original TRELLIS2 atlas).
    image = None
    if me_ok := bool(ob.data.materials):
        m0 = ob.data.materials[0]
        if m0 and m0.use_nodes and m0.node_tree:
            for n in m0.node_tree.nodes:
                if n.bl_idname == "ShaderNodeTexImage" and n.image and n.image.size[0] == ATLAS_SIZE[0] and n.image.size[1] == ATLAS_SIZE[1]:
                    image = n.image; break
    if image is None:
        raise RuntimeError("Could not locate 2048×2048 base-color image in slot 0")
    atlas_path = bpy.path.abspath(image.filepath, library=image.library) if image.filepath else image.filepath_raw
    if not atlas_path or not os.path.exists(atlas_path):
        # Fallback: packed atlas loaded as datablock
        atlas_path = args.blend
        if not os.path.exists(atlas_path): raise RuntimeError(f"Atlas image file not found: {image.filepath}")
    atlas,W,H = atlas_rgb(atlas_path)

    # UV masks and overlays.
    masks={}
    group_meta={}
    for lab,name in GROUPS:
        ids=np.where(labels==lab)[0]
        mask=raster_uv_faces(uvs,ids,W,H)
        masks[name]=mask
        group_meta[name]={"polygon_indices": ids.tolist(), "polygon_count": int(len(ids))}
    coat_union=np.zeros((H,W),dtype=bool)
    for m in masks.values(): coat_union |= m

    # Embroidery: visible coat UV pixels plus a gold/decoration image criterion,
    # after 3D surface-region classification.  The final script does not classify by hue alone.
    hue,sat,val=rgb_to_hsv(atlas)
    gold=(hue>=GOLD_H[0])&(hue<=GOLD_H[1])&(sat>=GOLD_S)&(val>=GOLD_V)
    emb=gold&coat_union
    # Include 1 texel of anti-aliased edge around protected decoration, still within the coat UV mask.
    dil=emb.copy()
    for axis in (0,1):
        for shift in (1,-1):
            shifted=np.roll(emb,shift,axis=axis)
            if axis==0:
                if shift>0: shifted[0,:]=False
                else: shifted[-1,:]=False
            else:
                if shift>0: shifted[:,0]=False
                else: shifted[:,-1]=False
            dil |= shifted
    emb_final=dil&coat_union

    # Write masks.
    mask_paths={}; overlay_paths={}
    for name in masks:
        mp=os.path.join(args.out,f"mask_{name}.png"); op=os.path.join(args.out,f"overlay_{name}.png")
        save_mask(mp,masks[name])
        region_overlay(op,atlas,[(masks[name],COLORS[name])],border=True)
        mask_paths[name]=os.path.basename(mp); overlay_paths[name]=os.path.basename(op)
        group_meta[name]["mask_path"]=mask_paths[name]; group_meta[name]["overlay_path"]=overlay_paths[name]
        group_meta[name]["mask_pixels"]=int(masks[name].sum())
        p=C[group_meta[name]["polygon_indices"]]
        group_meta[name]["world_bounds_min"]=[float(x) for x in p.min(0)]; group_meta[name]["world_bounds_max"]=[float(x) for x in p.max(0)]
        uvv=uvs[group_meta[name]["polygon_indices"]].reshape(-1,2)
        group_meta[name]["uv_bounds_min"]=[float(x) for x in uvv.min(0)]; group_meta[name]["uv_bounds_max"]=[float(x) for x in uvv.max(0)]
    gold_mask_path=os.path.join(args.out,"mask_gold_embroidery_V462.png")
    gold_overlay_path=os.path.join(args.out,"overlay_gold_embroidery_V462.png")
    save_mask(gold_mask_path,emb_final)
    region_overlay(gold_overlay_path,atlas,[(emb_final,np.array([0.10,1.00,1.00],dtype=np.float32))],border=True)

    # Combined atlas overlay with all five coat groups.
    combined_path=os.path.join(args.out,"coat_regions_atlas_overlay.png")
    region_overlay(combined_path,atlas,[(masks[n],COLORS[n]) for _,n in GROUPS],border=False)

    # Metadata.
    overlap_pairs=[]
    names=[n for _,n in GROUPS]
    for i,a in enumerate(names):
        for b in names[i+1:]:
            n=int(np.sum(masks[a]&masks[b]))
            if n: overlap_pairs.append({"a":a,"b":b,"pixels":n})
    counts={"total":int(len(tri)), **{n:int(np.sum(labels==lab)) for lab,n in [(1,"COAT_FRONT_PANEL_V462"),(2,"COAT_SHOULDER_MANTLE_V462"),(3,"COAT_REAR_PANEL_V462"),(4,"COAT_LOWER_PANEL_V462"),(5,"COAT_WAIST_DECORATION_V462"),(6,"SLEEVE_MATERIAL_FACES"),(7,"SEPARATE_HAND_COMPONENT"),(8,"PANTS_BOOTS_BODY")]}}
    meta={
      "schema":"sunghoon.v462.coat_regions/1",
      "source_blend":os.path.abspath(bpy.context.blend_data.filepath or args.blend),
      "source_object":OBJECT_NAME,
      "uv_layer":uv_name,
      "atlas_image":{"datablock":image.name,"path":os.path.abspath(atlas_path),"width":int(W),"height":int(H)},
      "geometry_frozen":True,
      "method":{
        "face_classification":"slot-0 main edge-component + radial ray visibility + fitted gold-trim mantle boundary + belt band",
        "mantle_boundary":{"x_abs_m":MANTLE_XP.tolist(),"z_m":MANTLE_ZP.tolist()},
        "belt_band_z_m":[BELT_Z_BOTTOM,BELT_Z_TOP],
        "lower_skirt_min_z_m":LOWER_SKIRT_Z_MIN,
        "embroidery":"coat UV-region ∩ gold HSV (hue 28-65°, s>=0.20, v>=0.25), 1-pixel edge dilation within coat region; not a global hue interval",
        "texture_written":False,
        "uvmap_modified":False,
        "blend_saved":False,
      },
      "classification_counts":counts,
      "groups":group_meta,
      "embroidery":{"mask_path":os.path.basename(gold_mask_path),"overlay_path":os.path.basename(gold_overlay_path),"pixels":int(emb_final.sum()),"gold_pixels_before_dilation":int(emb.sum()),"coat_uv_pixels":int(coat_union.sum()),"coat_uv_pixel_fraction":float(coat_union.sum()/(W*H))},
      "uv_mask_overlaps":overlap_pairs,
    }
    json_path=os.path.join(args.out,"coat_regions_metadata.json")
    with open(json_path,"w",encoding="utf-8") as f: json.dump(meta,f,indent=2,ensure_ascii=False)
    print("COAT_REGIONS_DONE", json.dumps({"out":args.out,"counts":counts,"embroidery_pixels":int(emb_final.sum()),"coat_uv_pixels":int(coat_union.sum()),"json":json_path}))

if __name__ == "__main__":
    main()