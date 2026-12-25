import os, sys, time, json
import numpy as np, cv2, trimesh
from PIL import Image
from trimesh.visual.texture import TextureVisuals
from trimesh.visual.material import PBRMaterial
MODEL = 'jay_clay_front_00001'
CLEAN = r'F:\jayhooncse\character-production\face-models\clean'
OUT = r'F:\jayhooncse\character-production\face-models\refined'
FLAT = r'F:\jayhooncse\character-production\face-models\flat'
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
scene = trimesh.load(os.path.join(CLEAN, MODEL + '_clean.glb'), process=False)
g = list(scene.geometry.values())[0]
V = np.asarray(g.vertices, np.float64); F = np.asarray(g.faces, np.int64); uv = np.asarray(g.visual.uv, np.float64)
mat = g.visual.material
old = np.asarray(mat.baseColorTexture.convert('RGB'), np.float32) / 255.0
H, W = old.shape[:2]
SRC_NAME = sys.argv[1] if len(sys.argv) > 1 else 'aligned_face_front.png'
OUT_TAG = sys.argv[2] if len(sys.argv) > 2 else 'source'
al = np.array(Image.open(os.path.join(FLAT, SRC_NAME)).convert('RGBA')).astype(np.float32) / 255.0
rgbimg = cv2.cvtColor(al[..., :3], cv2.COLOR_RGB2BGR); alpng = al[..., 3].astype(np.float32)
ORTHO = 0.34; CZ = 0.15; S = 1024.0; gain = 0.97
def to_px(P):
    return (S * 0.5 + P[..., 0] / ORTHO * S).astype(np.float32), (S * 0.5 - (P[..., 1] - CZ) / ORTHO * S).astype(np.float32)
# ---- front z-buffer in flat camera frame (visibility)
PV = V[F]
zbuf = np.full((int(S), int(S)), -1e9, np.float32)
fx, fy = to_px(PV)
for ti in range(len(F)):
    t = np.stack([fx[ti], fy[ti]], 1)
    xa = max(0, int(np.floor(t[:, 0].min()))); xb = min(int(S) - 1, int(np.ceil(t[:, 0].max())))
    ya = max(0, int(np.floor(t[:, 1].min()))); yb = min(int(S) - 1, int(np.ceil(t[:, 1].max())))
    if xb <= xa or yb <= ya: continue
    ax, ay = t[0]; bx_, by_ = t[1]; cx_, cy_ = t[2]
    den = (by_ - cy_) * (ax - cx_) + (cx_ - bx_) * (ay - cy_)
    if abs(den) < 1e-12: continue
    gx, gy = np.meshgrid(np.arange(xa, xb + 1, dtype=np.float32), np.arange(ya, yb + 1, dtype=np.float32))
    l0 = ((by_ - cy_) * (gx - cx_) + (cx_ - bx_) * (gy - cy_)) / den
    l1 = ((cy_ - ay) * (gx - cx_) + (ax - cx_) * (gy - cy_)) / den
    ins = (l0 >= -1e-4) & (l1 >= -1e-4) & (l0 + l1 <= 1 + 1e-4)
    if not ins.any(): continue
    z = l0 * PV[ti, 0, 2] + l1 * PV[ti, 1, 2] + (1 - l0 - l1) * PV[ti, 2, 2]
    yy, xx = np.nonzero(ins); np.maximum.at(zbuf, (ya + yy, xa + xx), z[yy, xx])
gx = np.zeros_like(zbuf); gy = np.zeros_like(zbuf)
gx[:, 1:-1] = (zbuf[:, 2:] - zbuf[:, :-2]) / (2.0 * ORTHO / S)
gy[1:-1, :] = (zbuf[2:, :] - zbuf[:-2, :]) / (2.0 * ORTHO / S)
cosang = 1.0 / np.sqrt(1.0 + gx * gx + gy * gy)
front = np.clip((cosang - 0.12) / 0.30, 0, 1).astype(np.float32)
print('zbuf done', round(time.time() - t0, 1), 's', flush=True)
# ---- atlas raster
new = old.copy(); cov = np.zeros((H, W), np.float32); necktex = np.zeros((H, W), np.float32)
I = np.stack([uv[F[:, 0]], uv[F[:, 1]], uv[F[:, 2]]], axis=1)
I[:, :, 0] *= (W - 1); I[:, :, 1] = (1.0 - I[:, :, 1]) * (H - 1)  # trimesh V origin is bottom-left
for ti in range(len(F)):
    t = I[ti]
    xa = max(0, int(np.floor(t[:, 0].min()))); xb = min(W - 1, int(np.ceil(t[:, 0].max())) + 1)
    ya = max(0, int(np.floor(t[:, 1].min()))); yb = min(H - 1, int(np.ceil(t[:, 1].max())) + 1)
    if xb < xa or yb < ya: continue
    ax, ay = t[0]; bx_, by_ = t[1]; cx_, cy_ = t[2]
    den = (by_ - cy_) * (ax - cx_) + (cx_ - bx_) * (ay - cy_)
    if abs(den) < 1e-12: continue
    gx, gy = np.meshgrid(np.arange(xa, xb + 1, dtype=np.float32), np.arange(ya, yb + 1, dtype=np.float32))
    l0 = ((by_ - cy_) * (gx - cx_) + (cx_ - bx_) * (gy - cy_)) / den
    l1 = ((cy_ - ay) * (gx - cx_) + (ax - cx_) * (gy - cy_)) / den
    l2 = 1.0 - l0 - l1
    inside = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)
    if not inside.any(): continue
    P = l0[..., None] * PV[ti, 0] + l1[..., None] * PV[ti, 1] + l2[..., None] * PV[ti, 2]
    px = (S * 0.5 + P[..., 0] / ORTHO * S).astype(np.float32); py = (S * 0.5 - (P[..., 1] - CZ) / ORTHO * S).astype(np.float32)
    ix = np.clip(px, 0, S - 1).astype(np.int32); iy = np.clip(py, 0, S - 1).astype(np.int32)
    vis = (P[..., 2] >= zbuf[iy, ix] - 0.004) & inside
    wgt = vis.astype(np.float32) * front[iy, ix]
    if wgt.max() < 0.5: continue
    rgb = np.ascontiguousarray(cv2.remap(rgbimg, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0)).astype(np.float32)[:, :, ::-1])
    a = cv2.remap(alpng, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    wgt = wgt * a * gain
    if wgt.max() <= 0: continue
    yy, xx = np.nonzero(inside); gyi = ya + yy; gxi = xa + xx; w_ = wgt[yy, xx][:, None]
    necktex[gyi, gxi] = np.where(P[yy, xx, 1] < 0.135, 1.0, 0.0)
    new[gyi, gxi] = new[gyi, gxi] * (1 - w_) + rgb[yy, xx] * w_
    cov[gyi, gxi] = np.maximum(cov[gyi, gxi], wgt[yy, xx])
print('raster', round(time.time() - t0, 1), 's covered', int((cov > 0.05).sum()), 'strong', int((cov > 0.5).sum()), flush=True)
alb = Image.fromarray((np.clip(new, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB')
alb.save(os.path.join(OUT, MODEL + '_' + OUT_TAG + '_albedo.png'))
Image.fromarray((np.clip(cov, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, MODEL + '_' + OUT_TAG + '_coverage.png'))
Image.fromarray((necktex * 255).astype(np.uint8)).save(os.path.join(OUT, MODEL + '_' + OUT_TAG + '_neckmask.png'))
_mf = getattr(mat, 'metallicFactor', None); _rf = getattr(mat, 'roughnessFactor', None)
newmat = PBRMaterial(name=getattr(mat, 'name', None) or 'Material_0', baseColorTexture=alb,
                     metallicFactor=(0.0 if _mf is None else float(_mf)), roughnessFactor=(0.8 if _rf is None else float(_rf)),
                     doubleSided=bool(getattr(mat, 'doubleSided', False)))
for attr in ('normalTexture', 'occlusionTexture', 'metallicRoughnessTexture'):
    im = getattr(mat, attr, None)
    if im is not None: setattr(newmat, attr, im)
outg = g.copy(); outg.visual = TextureVisuals(uv=uv, material=newmat)
outp = os.path.join(OUT, MODEL + '_' + OUT_TAG + '_refined.glb'); outg.export(outp)
print('WROTE', outp, os.path.getsize(outp) // 1024, 'KB', round(time.time() - t0, 1), 's')
