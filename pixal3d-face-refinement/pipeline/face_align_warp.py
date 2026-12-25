import os, json, numpy as np, cv2
import mediapipe as mp
from mediapipe.tasks import python as mpp
from mediapipe.tasks.python import vision as mpv
from PIL import Image

TASK = r'F:\jayhooncse\character-production\blender-model\tools\facefit-mpfb\testdata\face_landmarker.task'
SRC = r'F:\AI\ComfyUI\ComfyUI_windows_portable\ComfyUI\input\pixal3d_refined\jay_refined2_face_front_rgba.png'
TGT = r'F:\jayhooncse\character-production\face-models\flat\jay_clay_front_flat.png'
OUT = r'F:\jayhooncse\character-production\face-models\flat'
W = H = 1024
opts = mpv.FaceLandmarkerOptions(base_options=mpp.BaseOptions(model_asset_path=TASK), output_face_blendshapes=False, output_facial_transformation_matrixes=False, num_faces=1, running_mode=mpv.RunningMode.IMAGE)
lm = mpv.FaceLandmarker.create_from_options(opts)
def detect(path, rgba=False):
    im = np.array(Image.open(path).convert('RGBA' if rgba else 'RGB'))
    rgb = np.ascontiguousarray(im[..., :3])
    h, w = rgb.shape[:2]
    r = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not r.face_landmarks: raise RuntimeError('no face: ' + path)
    pts = np.array([[p.x * w, p.y * h] for p in r.face_landmarks[0]], np.float64)
    return pts, im, (w, h)
sp, sim, (sw, sh) = detect(SRC, True)
tp, tim, (tw, th) = detect(TGT, False)
print('src face pts', sp.shape, 'tgt', tp.shape)
# robust landmark set (FaceMesh 468 indices)
idx = [1, 4, 6, 8, 9, 10, 151, 152, 33, 133, 362, 263, 159, 145, 386, 374, 70, 105, 107, 334, 300, 296, 61, 291, 13, 14, 17, 0, 234, 454, 127, 356, 172, 397, 136, 365, 150, 379, 149, 378]
S = sp[idx]; T = tp[idx]
# fit affine S -> T (least squares, with mild normalisation)
A = np.hstack([S, np.ones((len(S), 1))])
M, res, rank, sv = np.linalg.lstsq(A, T, rcond=None)
M = M.T  # 2x3
pred = A @ M.T
err = np.linalg.norm(pred - T, axis=1)
print('affine M', M.round(3).tolist(), 'mean err px', round(float(err.mean()), 2), 'max', round(float(err.max()), 2))
# warp source RGBA into target flat canvas (premultiplied alpha -> no dark fringe)
Mfull = np.vstack([M, [0, 0, 1]])
sa = sim[..., 3].astype(np.float32) / 255.0
spre = sim[..., :3].astype(np.float32) * sa[..., None]
wpre = cv2.warpAffine(spre, Mfull[:2], (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
wa = np.clip(cv2.warpAffine(sa, Mfull[:2], (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0), 0, 1)
rgb_w = np.clip(wpre / np.maximum(wa[..., None], 1e-3), 0, 255).astype(np.uint8)
warped = np.dstack([rgb_w, (wa * 255).astype(np.uint8)])
# face mask from target landmarks oval hull (indices for face oval)
oval = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
hull = cv2.convexHull(tp[oval].astype(np.int32))
mask = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(mask, hull, 255)
# extend mask slightly down to include neck a bit: dilate + soft blur
mask = cv2.dilate(mask, np.ones((25, 25), np.uint8), iterations=2)
mask = cv2.GaussianBlur(mask.astype(np.float32) / 255.0, (0, 0), 18)
mask = np.clip(mask * 1.15, 0, 1)
# alpha from warped source
al = warped[..., 3].astype(np.float32) / 255.0
al = cv2.GaussianBlur(al, (0, 0), 2.0)
wgt = np.clip(mask * np.clip((al - 0.85) / 0.12, 0, 1), 0, 1)
out = np.dstack([warped[..., :3], (wgt * 255).astype(np.uint8)])
Image.fromarray(out, 'RGBA').save(os.path.join(OUT, 'aligned_face_front.png'))
Image.fromarray((wgt * 255).astype(np.uint8)).save(os.path.join(OUT, 'aligned_face_mask.png'))
# debug: blended preview on target flat render
timf = tim.astype(np.float32) / 255.0
comp = timf * (1 - wgt[..., None]) + (warped[..., :3].astype(np.float32) / 255.0) * wgt[..., None]
Image.fromarray((np.clip(comp, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, 'alignment_check.jpg'), quality=92)
json.dump({'M': M.tolist(), 'ortho_scale': 0.34, 'cam_center_z': 0.15, 'size': [W, H]}, open(os.path.join(OUT, 'alignment.json'), 'w'))
print('saved aligned_face_front.png / alignment_check.jpg')
