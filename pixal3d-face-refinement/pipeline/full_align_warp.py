import os, json, numpy as np, cv2
from PIL import Image
FLAT = r'F:\jayhooncse\character-production\face-models\flat'
SRC = r'F:\AI\ComfyUI\ComfyUI_windows_portable\ComfyUI\input\pixal3d_refined\jay_refined2_face_front_rgba.png'
M = json.load(open(os.path.join(FLAT, 'alignment.json')))['M']
W = H = 1024
sim = np.array(Image.open(SRC).convert('RGBA'))
sa = sim[..., 3].astype(np.float32) / 255.0
spre = sim[..., :3].astype(np.float32) * sa[..., None]
Mfull = np.vstack([M, [0, 0, 1]]).astype(np.float32)
wpre = cv2.warpAffine(spre, Mfull[:2], (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
wa = np.clip(cv2.warpAffine(sa, Mfull[:2], (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0), 0, 1)
rgb = np.clip(wpre / np.maximum(wa[..., None], 1e-3), 0, 255).astype(np.uint8)
out = np.dstack([rgb, (wa * 255).astype(np.uint8)])
Image.fromarray(out, 'RGBA').save(os.path.join(FLAT, 'aligned_full.png'))
print('saved aligned_full.png', out.shape)
