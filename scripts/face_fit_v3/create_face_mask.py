"""Detect facial landmarks with the project's MediaPipe model and build the face-only mask.

Run: uv run --with mediapipe --with pillow --with numpy --with scipy python scripts/face_fit_v3/create_face_mask.py
Outputs in work_fix/face_fit_v3/: face_landmarks_*.json, face_mask.png, face_mask_preview.png
"""
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
import mediapipe as mp

def find_root():
    env = os.environ.get('FACE_FIT_ROOT')
    if env and os.path.isdir(env): return env
    here = os.path.dirname(os.path.abspath(__file__))
    for up in ('..', os.path.join('..','..')):
        cand = os.path.abspath(os.path.join(here, up))
        if os.path.exists(os.path.join(cand, 'Sunghoon_HANDS_ON_FINAL.blend')): return cand
    raise RuntimeError('cannot locate project root; set FACE_FIT_ROOT')

ROOT = find_root(); HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, 'config.json'), encoding='utf-8'))
WORK = os.path.join(ROOT, CFG['work_dir']); os.makedirs(WORK, exist_ok=True)
MODEL = os.path.join(ROOT, CFG['mediapipe_model'])
OVAL = CFG['face_oval_indices']

def detect(path):
    im = Image.open(path).convert('RGB'); arr = np.asarray(im)
    opts = mp.tasks.vision.FaceLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=MODEL),
        running_mode=mp.tasks.vision.RunningMode.IMAGE, num_faces=1,
        output_face_blendshapes=False, output_facial_transformation_matrixes=False,
        min_face_detection_confidence=0.2, min_face_presence_confidence=0.2, min_tracking_confidence=0.2)
    with mp.tasks.vision.FaceLandmarker.create_from_options(opts) as lm:
        res = lm.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=arr))
    if not res.face_landmarks:
        return im, None
    L = np.array([[q.x*im.width, q.y*im.height, q.z] for q in res.face_landmarks[0]], dtype=np.float64)
    return im, L

def save_lm(name, im, L, path):
    json.dump({'image': path, 'width': im.width, 'height': im.height, 'count': int(len(L)), 'landmarks': [[float(v) for v in row] for row in L]}, open(os.path.join(WORK, f'face_landmarks_{name}.json'), 'w'))

# ---- front reference: approved closeup ----
front_path = os.path.join(ROOT, CFG['references']['front'])
im, L = detect(front_path)
if L is None:
    raise RuntimeError('MediaPipe landmark detection FAILED on approved front reference: ' + front_path)
save_lm('front', im, L, front_path)
print('FRONT_LANDMARKS', im.size, len(L), 'oval x', round(float(L[OVAL,0].min()),1), round(float(L[OVAL,0].max()),1), 'y', round(float(L[OVAL,1].min()),1), round(float(L[OVAL,1].max()),1))

# face-only mask from the standard MediaPipe face-oval sequence, small feathered edge
W, H = im.size
mask = Image.new('L', (W, H), 0)
ImageDraw.Draw(mask).polygon([tuple(L[i, :2]) for i in OVAL], fill=255)
mask_np = ndi.gaussian_filter(np.asarray(mask).astype(np.float32)/255.0, sigma=float(CFG['warp']['mask_feather_sigma']))
mask_np = np.clip(mask_np, 0, 1)
Image.fromarray((mask_np*255+0.5).astype(np.uint8), 'L').save(os.path.join(WORK, 'face_mask.png'))

# preview: approved reference + tinted oval mask + outline
ov = np.asarray(im).astype(np.float32)/255.0
tint = np.array([1.0, 0.45, 0.05], np.float32)
comp = ov*(1-0.42*mask_np[...,None]) + tint[None,None,:]*(0.42*mask_np[...,None])
pim = Image.fromarray((np.clip(comp,0,1)*255+0.5).astype(np.uint8), 'RGB')
dr = ImageDraw.Draw(pim)
pts = [tuple(L[i, :2]) for i in OVAL]
dr.line(pts+[pts[0]], fill=(0,255,0), width=4)
for i in OVAL: dr.ellipse([L[i,0]-4, L[i,1]-4, L[i,0]+4, L[i,1]+4], fill=(255,0,0))
x0 = max(0, int(L[OVAL,0].min())-90); x1 = min(W, int(L[OVAL,0].max())+90)
y0 = max(0, int(L[OVAL,1].min())-90); y1 = min(H, int(L[OVAL,1].max())+90)
pim.crop((x0, y0, x1, y1)).save(os.path.join(WORK, 'face_mask_preview.png'))

# ---- profile references (approved head crops): landmarks are used for calibration and side-mask checks ----
for side in ('left', 'right'):
    p = os.path.join(ROOT, CFG['references'][side])
    sim, sL = detect(p)
    if sL is not None:
        save_lm('side_' + side, sim, sL, p)
        print('SIDE_LANDMARKS', side, sim.size, len(sL), 'nose_tip', [round(float(sL[4,0]),1), round(float(sL[4,1]),1)])
    else:
        print('SIDE_NO_FACE', side, p)
json.dump({'front': front_path, 'oval': OVAL, 'feather_sigma': CFG['warp']['mask_feather_sigma']}, open(os.path.join(WORK, 'face_mask_meta.json'), 'w'), indent=1)
print('FACE_MASK_DONE', os.path.join(WORK, 'face_mask.png'))
