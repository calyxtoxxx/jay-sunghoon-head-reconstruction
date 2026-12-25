import numpy as np, trimesh, os
from PIL import Image
from trimesh.visual.texture import TextureVisuals
from trimesh.visual.material import PBRMaterial
from scipy.ndimage import distance_transform_edt
D = r'F:\jayhooncse\character-production\face-models\refined'
BODY = r'F:\jayhooncse\character-production\character-models\clean\jay_body_3view_00001_clean.glb'
p = os.path.join(D, 'jay_clay_front_00001_full_refined.glb')
g = list(trimesh.load(p, process=False).geometry.values())[0]
mat = g.visual.material
alb = np.array(mat.baseColorTexture.convert('RGB')).astype(np.float32) / 255.0
cov = np.array(Image.open(os.path.join(D, 'jay_clay_front_00001_full_coverage.png')).convert('L')).astype(np.float32) / 255.0
cov = np.clip(cov * 1.6, 0, 1)
# tone-match projected skin to body's skin tone
bmat = list(trimesh.load(BODY, process=False).geometry.values())[0].visual.material
balb = np.array(bmat.baseColorTexture.convert('RGB')).astype(np.float32) / 255.0
B = balb.reshape(-1, 3)
bskin = B[(B[:,0] > B[:,1]) & (B[:,1] > B[:,2]) & ((B[:,0]-B[:,2]) > 0.05) & (B[:,0] > 0.55) & (B[:,1] > 0.4)]
target = bskin.mean(0) if len(bskin) > 100 else np.array([0.82, 0.72, 0.64], np.float32)
print('body skin mean', target.round(3), 'n', len(bskin))
P = alb[(cov > 0.5)]
pskin = P[(P[:,0] > P[:,1]) & (P[:,1] > P[:,2]) & ((P[:,0]-P[:,2]) > 0.06) & (P[:,0] > 0.45)]
srcmean = pskin.mean(0) if len(pskin) > 100 else np.array([0.62, 0.5, 0.42], np.float32)
print('face skin mean', srcmean.round(3), 'n', len(pskin))
scale = np.clip(target / np.maximum(srcmean, 1e-3), 0.75, 1.35) * 0.97
print('tone scale', scale.round(3))
alb_t = np.clip(alb * scale[None, None, :], 0, 1)
# keep dark hair from being over-brightened: only apply tone scale on covered skin-ish pixels
skinmask = (cov > 0.05) & (alb[...,0] > alb[...,1]) & (alb[...,1] > alb[...,2]) & ((alb[...,0]-alb[...,2]) > 0.04)
alb = np.where(skinmask[..., None], alb_t, alb)
# nearest-colour dilation from covered texels into uncovered (hair/side skin) with fade to charcoal
masksrc = cov > 0.25
dist, (iy, ix) = distance_transform_edt(~masksrc, return_distances=True, return_indices=True)
near = alb[iy, ix]
L = alb.mean(2, keepdims=True)
dark = np.clip(0.20 * L + 0.035, 0, 1) * np.array([0.95, 0.97, 1.02], np.float32)
fillw = np.clip((110.0 - dist) / 90.0, 0, 1)
fillw = np.maximum(fillw, (cov > 0.25).astype(np.float32))
neckmask_p = os.path.join(D, 'jay_clay_front_00001_full_neckmask.png')
neck = np.array(Image.open(neckmask_p).convert('L')).astype(np.float32) / 255.0 if os.path.exists(neckmask_p) else np.zeros(cov.shape, np.float32)
# neck fallback colour: face skin mean (slightly darkened under-chin)
neck_col = (np.array([0.60, 0.48, 0.40], np.float32) * np.clip(scale, 0.9, 1.1)).astype(np.float32)
fallback = dark * (1 - neck[..., None]) + neck_col[None, None, :] * neck[..., None]
out = fallback * (1 - fillw[..., None]) + near * fillw[..., None]
# for covered pixels keep projected exactly
out = np.where((cov > 0.25)[..., None], alb, out)
im = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB')
_mf = getattr(mat, 'metallicFactor', None); _rf = getattr(mat, 'roughnessFactor', None)
m2 = PBRMaterial(name=getattr(mat, 'name', None) or 'Material_0', baseColorTexture=im,
                 metallicFactor=(0.0 if _mf is None else float(_mf)), roughnessFactor=(0.8 if _rf is None else float(_rf)), doubleSided=bool(getattr(mat, 'doubleSided', False)))
for attr in ('normalTexture', 'occlusionTexture', 'metallicRoughnessTexture'):
    v = getattr(mat, attr, None)
    if v is not None: setattr(m2, attr, v)
outg = g.copy(); outg.visual = TextureVisuals(uv=np.asarray(g.visual.uv), material=m2)
op = os.path.join(D, 'jay_head_dark_refined.glb'); outg.export(op)
print('WROTE', op, os.path.getsize(op)//1024, 'KB')
