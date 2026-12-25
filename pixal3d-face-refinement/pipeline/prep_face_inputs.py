import os, numpy as np
from PIL import Image
import rembg
SEL = r'F:\jayhooncse\character-production\flow-output\face-references\jay\selected'
OUT = r'F:\AI\ComfyUI\ComfyUI_windows_portable\ComfyUI\input\pixal3d_face'
os.makedirs(OUT, exist_ok=True)
session = rembg.new_session('u2net')
names = ['jay_face_front','jay_face_threequarter_right','jay_face_threequarter_left','jay_face_profile_right',
         'jay_clay_front','jay_clay_threequarter_right','jay_clay_threequarter_left','jay_clay_profile_right']
def make_square(rgba, size=1024, pad=1.08):
    arr = np.array(rgba); alpha = arr[...,3]
    ys, xs = np.where(alpha > 204)
    y0,y1 = ys.min(), ys.max(); x0,x1 = xs.min(), xs.max()
    cx = (x0+x1)/2.0; cy = (y0+y1)/2.0
    bw = x1-x0+1; bh = y1-y0+1
    crop = int(max(bw,bh)*pad); half = crop/2.0
    x1c = int(round(cx-half)); y1c = int(round(cy-half)); x2c = x1c+crop; y2c = y1c+crop
    H,W = alpha.shape
    canvas = np.zeros((crop, crop, 3), dtype=np.uint8)
    sx1=max(0,x1c); sy1=max(0,y1c); sx2=min(W,x2c); sy2=min(H,y2c)
    sub = arr[sy1:sy2, sx1:sx2, :3].astype(np.float32); a = arr[sy1:sy2, sx1:sx2, 3:4].astype(np.float32)/255.0
    canvas[sy1-y1c:sy2-y1c, sx1-x1c:sx2-x1c] = (sub*a).clip(0,255).astype(np.uint8)
    return Image.fromarray(canvas).resize((size,size), Image.LANCZOS)
for n in names:
    im = Image.open(os.path.join(SEL, n + '.jpg')).convert('RGB')
    cut = rembg.remove(im, session=session)
    cut = np.array(cut) if isinstance(cut, Image.Image) else np.frombuffer(cut, np.uint8).reshape((im.height, im.width, 4))
    rgba = Image.fromarray(cut)
    rgba.save(os.path.join(OUT, n + '_rgba.png'))
    sq = make_square(rgba)
    sq.save(os.path.join(OUT, n + '.png'))
    print(n, im.size, 'alpha px', int((np.array(cut)[...,3]>204).sum()))
